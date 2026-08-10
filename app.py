import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import requests
import google.auth.transport.requests

CREDS_FILE = "training-app-505014-b24e2fd0ed6b.json"
SPREADSHEET_ID = "1barJWJvvvRWlxdr464zq2Y9ZSFYvmfyoXhZbEXyQfiA"

COLORES = {
    "ffb050": "verde", "00b050": "verde", "00b04f": "verde",
    "999999": "gris",  "d9d9d9": "gris",  "b7b7b7": "gris",
    "4285f4": "celeste","00b0f0": "celeste","9fc5e8": "celeste",
    "000000": "negro",  "1a1a2e": "negro",  "434343": "negro",
    "ff9900": "naranja","e69138": "naranja","f6b26b": "naranja",
    "ffff00": "amarillo","ffd966": "amarillo","ffe599": "amarillo",
}

ESTILOS = {
    "verde":    {"bg": "#e8f5e9", "color": "#2e7d32", "borde": "#a5d6a7"},
    "gris":     {"bg": "#fff3e0", "color": "#e65100", "borde": "#ffcc80"},
    "celeste":  {"bg": "#e3f2fd", "color": "#1565c0", "borde": "#90caf9"},
    "blanco":   {"bg": "#ffffff", "color": "#333333", "borde": "#eeeeee"},
}


def conectar_sheets():
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(CREDS_FILE, scopes=scope)
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID)

@st.cache_data(ttl=60)
def leer_config(_sheet):
    return _sheet.worksheet("Config").get_all_records()

def leer_colores_columna(nombre_hoja, col_num, max_filas=50):
    scope = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    creds = Credentials.from_service_account_file(CREDS_FILE, scopes=scope)
    request = google.auth.transport.requests.Request()
    creds.refresh(request)

    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}"
    params = {
        "includeGridData": "true",
        "ranges": f"'{nombre_hoja}'!A1:Z{max_filas}",
        "fields": "sheets.data.rowData.values.effectiveFormat.backgroundColor"
    }
    headers = {"Authorization": f"Bearer {creds.token}"}
    response = requests.get(url, params=params, headers=headers)

    colores = {}
    try:
        rows = response.json()["sheets"][0]["data"][0]["rowData"]
        for i, row in enumerate(rows):
            if "values" in row and len(row["values"]) >= col_num:
                cell = row["values"][col_num - 1]
                if "effectiveFormat" in cell:
                    bg = cell["effectiveFormat"].get("backgroundColor", {})
                    r = int(bg.get("red", 1) * 255)
                    g = int(bg.get("green", 1) * 255)
                    b = int(bg.get("blue", 1) * 255)
                    colores[i + 1] = f"{r:02x}{g:02x}{b:02x}"
    except:
        pass
    return colores

@st.cache_data(ttl=60)
def leer_dia(_sheet, nombre_hoja, col_letra):
    hoja = _sheet.worksheet(nombre_hoja)
    col_num = ord(col_letra.upper()) - ord('A') + 1
    col_num_b = col_num + 1
    celdas = hoja.get_all_values()
    colores = leer_colores_columna(nombre_hoja, col_num)

    filas = []
    for i, fila in enumerate(celdas[:50]):
        texto_a = fila[col_num - 1] if len(fila) >= col_num else ""
        texto_b = fila[col_num_b - 1] if len(fila) >= col_num_b else ""
        if texto_a.strip():
            hex_color = colores.get(i + 1, "ffffff")
            tipo = COLORES.get(hex_color, "blanco")
            filas.append({
                "fila": i + 1,
                "texto": texto_a.strip(),
                "reps": texto_b.strip(),
                "tipo": tipo,
                "hex": hex_color,
                    })
    return filas

def agrupar_bloques(filas):
    bloques = []
    bloque_actual = None


    for fila in filas:
        if fila["tipo"] == "blanco":
            if bloque_actual is None:
                bloque_actual = {"tipo": "blanco", "header": None, "ejercicios": []}
            bloque_actual["ejercicios"].append(fila)
        else:
            if bloque_actual and bloque_actual["ejercicios"]:
                bloques.append(bloque_actual)
            if bloques and bloques[-1]["tipo"] == fila["tipo"] and not bloques[-1]["ejercicios"]:
                bloques[-1]["headers"].append(fila["texto"])
            else:
                bloque_actual = {
                    "tipo": fila["tipo"],
                    "headers": [fila["texto"]],
                    "ejercicios": []
                }
                bloques.append(bloque_actual)
                bloque_actual = None

    if bloque_actual and bloque_actual["ejercicios"]:
        bloques.append(bloque_actual)

    return bloques

def render_bloque(bloque):
    if bloque["tipo"] == "blanco":
        for ej in bloque["ejercicios"]:
            reps = f"<span style='color:#888;font-size:12px;margin:0 8px;'>{ej['reps']}</span>" if ej["reps"] else ""
            st.markdown(f"""
                <div style='display:flex;justify-content:space-between;align-items:center;
                    padding:8px 4px;border-bottom:0.5px solid #eee;'>
                    <span style='font-size:13px;'>{ej['texto']}</span>
                    <span style='display:flex;align-items:center;gap:6px;'>
                        {reps}
                        <span style='background:#FF0000;color:white;padding:3px 8px;
                            border-radius:4px;font-size:11px;'>▶ Ver</span>
                    </span>
                </div>
            """, unsafe_allow_html=True)
    else:
        estilo = ESTILOS.get(bloque["tipo"], {"bg": "#f5f5f5", "color": "#333", "borde": "#ddd"})
        headers_html = "<br>".join(bloque.get("headers", []))
        st.markdown(
            f"""<div style="
                background:{estilo['bg']};
                color:{estilo['color']};
                border-left: 4px solid {estilo['borde']};
                padding: 8px 12px;
                border-radius: 6px;
                margin: 6px 0 2px;
                font-size: 13px;
                font-weight: 500;
                text-align: center;
            ">{headers_html}</div>""",
            unsafe_allow_html=True
        )
        for ej in bloque.get("ejercicios", []):
            reps = f"<span style='color:#888;font-size:12px;margin:0 8px;'>{ej['reps']}</span>" if ej["reps"] else ""
            st.markdown(f"""
                <div style='display:flex;justify-content:space-between;align-items:center;
                    padding:6px 4px 6px 12px;border-bottom:0.5px solid #eee;'>
                    <span style='font-size:12px;'>{ej['texto']}</span>
                    <span style='display:flex;align-items:center;gap:6px;'>
                        {reps}
                        <span style='background:#FF0000;color:white;padding:2px 7px;
                            border-radius:4px;font-size:10px;'>▶ Ver</span>
                    </span>
                </div>
            """, unsafe_allow_html=True)

def main():
    st.set_page_config(page_title="Training App", page_icon="🏋️", layout="centered")

    st.markdown("""
        <style>
        .stApp { max-width: 600px; margin: auto; }
        div[data-testid="column"] { padding: 2px 4px; }
        </style>
    """, unsafe_allow_html=True)

    try:
        sheet = conectar_sheets()
        config = leer_config(sheet)
        alumno = config[0]

        st.markdown(f"""
            <div style="background:#1a1a2e; color:white; padding:14px 16px; border-radius:10px; margin-bottom:16px;">
                <p style="font-size:18px; font-weight:500; margin:0 0 2px;">{alumno['Alumno']}</p>
                <p style="font-size:12px; color:#8892b0; margin:0;">Semana actual</p>
            </div>
        """, unsafe_allow_html=True)

        dias_disponibles = []
        for i in range(1, 7):
            col = alumno.get(f"dia {i}", "")
            if col:
                dias_disponibles.append((f"Día {i}", col))

        nombres_dias = [d[0] for d in dias_disponibles]
        dia_seleccionado = st.radio(
            "Seleccioná el día:",
            nombres_dias,
            horizontal=True,
            label_visibility="collapsed"
        )

        col_letra = dict(dias_disponibles)[dia_seleccionado]

        with st.spinner("Cargando..."):
            filas = leer_dia(sheet, alumno["hoja"], col_letra)
            bloques = agrupar_bloques(filas)

        

        st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)

        for bloque in bloques:
            render_bloque(bloque)

    except Exception as e:
        st.error(f"❌ Error: {e}")

if __name__ == "__main__":
    main()