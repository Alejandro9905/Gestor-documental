import streamlit as st
import pandas as pd
import os
import sqlite3
from datetime import datetime
from io import BytesIO
from PIL import Image
from reportlab.pdfgen import canvas

# ---------------- CONFIGURACIÓN GENERAL ----------------
st.set_page_config(
    page_title="Gestor Documental - Notaría Séptima",
    layout="wide",
    initial_sidebar_state="collapsed",
    page_icon="🏛️"
)

# Rutas y archivos
CARPETA_DESTINO = "documentos_notaria"
BASE_DATOS = "base_notaria.db"

# Crear carpeta si no existe
if not os.path.exists(CARPETA_DESTINO):
    os.makedirs(CARPETA_DESTINO)

# ---------------- ESTILOS Y CSS ----------------
def aplicar_estilos():
    st.markdown("""
    <style>
    /* === COLORES PRINCIPALES === */
    :root {
        --color-primario: #0A75B7;       /* Azul principal */
        --color-fondo: #F8FAFC;          /* Fondo general */
        --color-tarjeta: #FFFFFF;        /* Fondo de filas */
        --color-borde: #E2E8F0;          /* Bordes */
        --color-texto: #0F172A;          /* Texto */
        --color-boton: #10B981;          /* Verde botón PDF */
        --color-peligro: #EF4444;        /* Rojo para borrar */
        --fuente-principal: 'Segoe UI', Roboto, sans-serif;
    }

    /* === ESTILOS GENERALES === */
    html, body, [class*="css"] {
        font-family: var(--fuente-principal);
        color: var(--color-texto);
        background-color: var(--color-fondo);
    }

    .stApp {
        background-color: var(--color-fondo);
    }

    /* === BARRA SUPERIOR === */
    .menu-superior {
        background-color: var(--color-primario);
        padding: 1rem 2rem;
        border-radius: 8px;
        margin-bottom: 2rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        color: white;
    }

    .menu-superior h2, .menu-superior p {
        margin: 0;
        color: white !important;
    }

    /* === ENCABEZADO DE TABLA - ORDEN EXACTO === */
    .encabezado-tabla {
        display: grid;
        grid-template-columns: 1fr 1.5fr 1fr 1fr 1fr 0.5fr 0.5fr;
        gap: 0px;
        background-color: var(--color-primario);
        color: white;
        font-weight: bold;
        border-radius: 8px 8px 0 0;
        padding: 0;
        overflow: hidden;
        width: 100%;
    }

    .encabezado-tabla > div {
        padding: 0.8rem 1rem;
        border-right: 1px solid rgba(255,255,255,0.2);
        white-space: nowrap;
        overflow: hidden;
        text-align: center;
    }
    .encabezado-tabla > div:last-child { border-right: none; }

    /* === FILAS DE DOCUMENTOS - ESTRUCTURA FIJA Y ALINEADA === */
    .fila-documento {
        display: grid;
        grid-template-columns: 1fr 1.5fr 1fr 1fr 1fr 0.5fr 0.5fr;
        gap: 0px;
        background-color: var(--color-tarjeta);
        border: 1px solid var(--color-borde);
        border-top: none;
        align-items: center;
        padding: 0;
        width: 100%;
    }

    .fila-documento > div {
        padding: 0.8rem 1rem;
        border-right: 1px solid var(--color-borde);
        min-height: 50px;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        text-transform: uppercase;
        text-align: center;
    }

    /* Últimas columnas (botones) sin borde */
    .fila-documento > div.col-accion { 
        border-right: none;
        display: flex;
        justify-content: center;
        align-items: center;
    }

    .fila-documento:last-child {
        border-radius: 0 0 8px 8px;
    }

    /* === BOTONES - TAMAÑO Y ALINEACIÓN PERFECTA === */
    .stButton > button, .stDownloadButton > button {
        border-radius: 6px;
        font-weight: 500;
        padding: 0.2rem 0.5rem;
        border: none;
        width: 32px !important;
        height: 32px !important;
        min-height: 32px !important;
        margin: 0 !important;
        box-shadow: none !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 14px !important;
    }

    .stDownloadButton > button {
        background-color: var(--color-boton);
        color: white;
    }
    .stDownloadButton > button:hover {
        background-color: #059669;
    }

    .boton-borrar > button {
        background-color: var(--color-peligro);
        color: white;
    }
    .boton-borrar > button:hover {
        background-color: #dc2626;
    }

    /*  === QUITAR ESPACIOS Y BORDES INDESEADOS === */
    .element-container, .stMarkdown, .stHorizontalBlock, .stDownloadButton, .stButton {
        margin: 0 !important;
        padding: 0 !important;
    }
    
    div.stDownloadButton, div.stButton {
        display: flex;
        justify-content: center;
        width: 100% !important;
    }

    /* 👉 HACER QUE LOS CAMPOS SE CONVIERTAN A MAYÚSCULAS MIENTRAS SE ESCRIBE */
    input {
        text-transform: uppercase !important;
    }

    /* === OTROS ESTILOS === */
    .stExpander {
        border: 1px solid var(--color-borde) !important;
        border-radius: 8px !important;
        background-color: var(--color-tarjeta) !important;
        margin-bottom: 1rem;
    }
    
    .dato-escritura {
        background-color: #eef2f7;
        padding: 10px;
        border-radius: 6px;
        margin: 5px 0;
    }
    </style>
    """, unsafe_allow_html=True)

# Aplicar estilos
aplicar_estilos()

# ---------------- BASE DE DATOS ----------------
def iniciar_base_datos():
    conn = sqlite3.connect(BASE_DATOS)
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS documentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_original TEXT,
        nombre_personalizado TEXT,
        tipo_documento TEXT,
        quien_solicita TEXT,
        numero_referencia TEXT,
        tipo_escritura TEXT,
        numero_escritura TEXT,
        anio_escritura TEXT,
        ruta_archivo TEXT,
        fecha_subida TEXT
    )
    ''')
    try:
        cursor.execute("ALTER TABLE documentos ADD COLUMN tipo_escritura TEXT;")
        cursor.execute("ALTER TABLE documentos ADD COLUMN numero_escritura TEXT;")
        cursor.execute("ALTER TABLE documentos ADD COLUMN anio_escritura TEXT;")
    except:
        pass
    conn.commit()
    conn.close()

iniciar_base_datos()

# 👇 FUNCIÓN: Borrar documento
def borrar_documento(doc_id, ruta_archivo):
    conn = sqlite3.connect(BASE_DATOS)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM documentos WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()
    try:
        if os.path.exists(ruta_archivo):
            os.remove(ruta_archivo)
    except:
        pass

# 👇 FUNCIÓN: Generar referencia automática
def generar_referencia():
    conn = sqlite3.connect(BASE_DATOS)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM documentos")
    total = cursor.fetchone()[0]
    conn.close()
    return f"NO-{str(total + 1).zfill(4)}"


def agregar_documento(nombre_original, nombre_personalizado, tipo, quien_solicita, referencia, tipo_escritura, numero_escritura, anio_escritura, ruta):
    conn = sqlite3.connect(BASE_DATOS)
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO documentos 
    (nombre_original, nombre_personalizado, tipo_documento, quien_solicita, numero_referencia, tipo_escritura, numero_escritura, anio_escritura, ruta_archivo, fecha_subida)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        nombre_original, 
        nombre_personalizado.upper(),
        tipo, 
        quien_solicita.upper() if quien_solicita else "",
        referencia,
        tipo_escritura.upper() if tipo_escritura else "",
        numero_escritura.upper() if numero_escritura else "",
        anio_escritura.upper() if anio_escritura else "",
        ruta, 
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    conn.commit()
    conn.close()

def buscar_documentos(termino="", tipo="Todos"):
    conn = sqlite3.connect(BASE_DATOS)
    query = "SELECT * FROM documentos WHERE 1=1"
    params = []
    if termino:
        termino = termino.upper()
        query += " AND (nombre_personalizado LIKE ? OR quien_solicita LIKE ? OR numero_referencia LIKE ? OR numero_escritura LIKE ?)"
        params.extend([f"%{termino}%", f"%{termino}%", f"%{termino}%", f"%{termino}%"])
    if tipo != "Todos":
        query += " AND tipo_documento = ?"
        params.append(tipo)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

# ---------------- CONVERTIR A PDF ----------------
def convertir_a_pdf(ruta_archivo):
    buffer = BytesIO()
    try:
        if ruta_archivo.lower().endswith(('.png', '.jpg', '.jpeg')):
            img = Image.open(ruta_archivo)
            ancho, alto = img.size
            ancho_pdf = ancho * 0.264583
            alto_pdf = alto * 0.264583
            c = canvas.Canvas(buffer, pagesize=(ancho_pdf, alto_pdf))
            c.drawImage(ruta_archivo, 0, 0, width=ancho_pdf, height=alto_pdf)
            c.save()
        elif ruta_archivo.lower().endswith('.pdf'):
            with open(ruta_archivo, "rb") as f:
                buffer.write(f.read())
        buffer.seek(0)
    except Exception as e:
        st.error(f"Error: {e}")
    return buffer

# ---------------- INTERFAZ PRINCIPAL ----------------

# Barra Superior
st.markdown("""
<div class="menu-superior">
    <div>
        <h2>🏛️ NOTARÍA SÉPTIMA</h2>
        <p>Sistema de gestión segura y eficiente de documentos.</p>
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------- SECCIÓN: SUBIR DOCUMENTO ----------------
st.subheader("📂 Gestión de Archivos")
with st.expander("📤 SUBIR NUEVO DOCUMENTO", expanded=False):
    archivo = st.file_uploader("Seleccione archivo", type=['pdf', 'png', 'jpg', 'jpeg'])
    if archivo:
        # 👇 ESCRITURA PÚBLICA PRIMERA EN LA LISTA 👇
        tipo = st.selectbox(
            "Tipo de Documento:", 
            [
                "Escritura Pública", 
                "Poder", 
                "Certificado", 
                "Declaración Juramentada", 
                "Autorización", 
                "Contrato", 
                "Solicitud de documento", 
                "Otro"
            ]
        )

        # 📋 FORMULARIO DINÁMICO
        if tipo == "Escritura Pública":
            st.markdown("<div class='dato-escritura'><h4>📝 Datos de la Escritura (TODO EN MAYÚSCULAS)</h4></div>", unsafe_allow_html=True)
            col1, col2, col3 = st.columns(3)
            with col1:
                # ✅ CAMPO AHORA LLAMADO "ACTO"
                tipo_escritura = st.text_input("Acto", placeholder="EJ: COMPRAVENTA, DONACIÓN, HIPOTECA...")
            with col2:
                numero_escritura = st.text_input("Número de Escritura")
            with col3:
                anio_escritura = st.text_input("Año", value=str(datetime.now().year))
            
            col_a, col_b = st.columns(2)
            with col_a:
                nombre_orig = archivo.name
                nombre_nuevo = st.text_input("Nombre / Descripción", value=f"ESCRITURA {numero_escritura} - {tipo_escritura}")
            with col_b:
                referencia_auto = generar_referencia()
                st.markdown(f"**📄 REFERENCIA Asignada:** `{referencia_auto}`")
                ext = os.path.splitext(nombre_orig)[1]
                nombre_guardar = f"ESCRITURA_{numero_escritura}_{anio_escritura}{ext}"
            
            quien_solicita = ""

        else:
            tipo_escritura = ""
            numero_escritura = ""
            anio_escritura = ""

            col1, col2 = st.columns(2)
            with col1:
                nombre_orig = archivo.name
                nombre_nuevo = st.text_input("Nombre / Descripción del documento:", value=nombre_orig.split('.')[0].upper())
                quien_solicita = st.text_input("❓ ¿Quién hace la solicitud?", placeholder="EJ: FISCALÍA GENERAL DE LA NACIÓN, JUZGADO...")
                
            with col2:
                referencia_auto = generar_referencia()
                st.markdown(f"**📄 REFERENCIA Asignada:** `{referencia_auto}`")
                ext = os.path.splitext(nombre_orig)[1]
                nombre_guardar = f"{nombre_nuevo}{ext}"

        # BOTÓN DE GUARDAR
        if st.button("✅ GUARDAR DOCUMENTO", type="primary"):
            ruta = os.path.join(CARPETA_DESTINO, nombre_guardar)
            with open(ruta, "wb") as f:
                f.write(archivo.getbuffer())
            agregar_documento(
                nombre_orig, nombre_nuevo, tipo, quien_solicita, referencia_auto,
                tipo_escritura, numero_escritura, anio_escritura, ruta
            )
            st.success(f"✅ Documento guardado. REFERENCIA N°: {referencia_auto}")
            st.rerun()

st.markdown("---")

# ---------------- SECCIÓN: CONSULTAR DOCUMENTOS ----------------
st.subheader("🔍 CONSULTAR Y DESCARGAR DOCUMENTOS")

# Filtros
filtro1, filtro2 = st.columns([1,3])
with filtro1: 
    tipo_filtro = st.selectbox(
        "Filtrar por tipo:", 
        [
            "Todos",
            "Escritura Pública", 
            "Poder", 
            "Certificado", 
            "Declaración Juramentada", 
            "Autorización", 
            "Contrato", 
            "Solicitud de documento", 
            "Otro"
        ]
    )
with filtro2: 
    busqueda = st.text_input("Buscar por nombre, solicitante, referencia o N° escritura:")

resultados = buscar_documentos(busqueda, tipo_filtro)

if not resultados.empty:
    st.write(f"📋 Se encontraron **{len(resultados)}** documentos:")

    # ✅ ENCABEZADO EXACTO COMO EN LA IMAGEN
    st.markdown("""
    <div class="encabezado-tabla">
        <div>REFERENCIA</div>
        <div>DESCRIPCIÓN</div>
        <div>TIPO</div>
        <div>QUIEN SOLICITA</div>
        <div>DATOS ESCRITURA</div>
        <div>DESC.</div>
        <div>ELIMINAR</div>
    </div>
    """, unsafe_allow_html=True)

    # ✅ FILAS Y BOTONES ALINEADOS DENTRO DE LA MISMA CAJA
    for _, fila in resultados.iterrows():
        solicitante = fila['quien_solicita'] if (fila['quien_solicita'] and fila['tipo_documento'] != "Escritura Pública") else '---'
        referencia = fila['numero_referencia'] if fila['numero_referencia'] else '---'
        
        if fila['tipo_documento'] == "Escritura Pública" and fila['numero_escritura']:
            datos_esc = f"N° {fila['numero_escritura']} / {fila['anio_escritura']}"
        else:
            datos_esc = "---"

        # INICIO FILA
        st.markdown(f"""
        <div class="fila-documento">
            <div><strong>{referencia}</strong></div>
            <div><strong>{fila['nombre_personalizado']}</strong></div>
            <div>{fila['tipo_documento']}</div>
            <div>{solicitante}</div>
            <div>{datos_esc}</div>
            <div class="col-accion">
        """, unsafe_allow_html=True)

        # Botón Descargar
        pdf = convertir_a_pdf(fila['ruta_archivo'])
        st.download_button(
            label="📄",
            data=pdf,
            file_name=f"{fila['nombre_personalizado']}_{referencia}.pdf",
            mime="application/pdf",
            key=f"dl_{fila['id']}",
            help="Descargar PDF"
        )

        st.markdown("</div><div class='col-accion boton-borrar'>", unsafe_allow_html=True)

        # Botón Borrar
        if st.button("🗑️", key=f"del_{fila['id']}", help="Eliminar este documento"):
            borrar_documento(fila['id'], fila['ruta_archivo'])
            st.rerun()

        # FIN FILA
        st.markdown("</div></div>", unsafe_allow_html=True)

else:
    st.info("ℹ️ No se encontraron documentos con los criterios de búsqueda.")