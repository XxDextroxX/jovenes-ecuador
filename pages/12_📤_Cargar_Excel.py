"""
Página 12: Cargar URLs desde Excel

Permite cargar URLs desde un archivo Excel para evitar consumir
el límite de 100 búsquedas/día de Google Custom Search API.

Formato esperado del Excel:
- Columna 'URL' (obligatoria)
- Columna 'Periódico' (opcional)
- Columna 'Tema' (opcional)
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import requests
from urllib.parse import urlparse

load_dotenv()

st.set_page_config(
    page_title="Cargar URLs desde Excel",
    page_icon="📤",
    layout="wide"
)


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def validate_url(url: str) -> bool:
    """Valida que la URL tenga formato correcto"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def check_url_exists(conn, url: str) -> bool:
    """Verifica si la URL ya existe en la BD"""
    cur = conn.cursor()

    # Buscar en pending_urls
    cur.execute("SELECT 1 FROM pending_urls WHERE url = %s LIMIT 1", (url,))
    exists_pending = cur.fetchone() is not None

    # Buscar en articles
    cur.execute("SELECT 1 FROM articles WHERE url = %s LIMIT 1", (url,))
    exists_articles = cur.fetchone() is not None

    cur.close()
    return exists_pending or exists_articles


def validate_url_http(url: str, timeout: int = 5) -> tuple:
    """
    Valida que la URL exista haciendo un HEAD request

    Returns:
        (is_valid: bool, status_code: int, error_msg: str)
    """
    try:
        response = requests.head(
            url,
            timeout=timeout,
            allow_redirects=True,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; NewsBot/1.0)'}
        )

        if 200 <= response.status_code < 300:
            return (True, response.status_code, None)
        else:
            return (False, response.status_code, f"HTTP {response.status_code}")

    except requests.exceptions.Timeout:
        return (False, 0, "Timeout")
    except requests.exceptions.RequestException as e:
        return (False, 0, str(e)[:50])


def save_url_to_db(conn, url: str, newspaper: str, tema: str) -> tuple:
    """
    Guarda URL en pending_urls

    Returns:
        (success: bool, error_msg: str)
    """
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO pending_urls (url, search_query, newspaper, date_found)
            VALUES (%s, %s, %s, %s)
        """, (
            url,
            tema or 'Carga manual Excel',
            newspaper,
            datetime.now()
        ))
        conn.commit()
        cur.close()
        return (True, None)

    except psycopg2.IntegrityError:
        conn.rollback()
        cur.close()
        return (False, "URL duplicada")
    except Exception as e:
        conn.rollback()
        cur.close()
        return (False, str(e)[:100])


def process_excel_file(df: pd.DataFrame, validate_http: bool = False) -> dict:
    """
    Procesa el DataFrame del Excel y guarda las URLs

    Returns:
        dict con estadísticas del proceso
    """
    conn = get_db_connection()

    stats = {
        'total': len(df),
        'saved': 0,
        'duplicated': 0,
        'invalid_format': 0,
        'invalid_http': 0,
        'errors': 0,
        'details': []
    }

    progress_bar = st.progress(0)
    status_text = st.empty()

    for i, row in df.iterrows():
        url = str(row.get('URL', '')).strip()
        newspaper = str(row.get('Periódico', 'Desconocido')).strip()
        tema = str(row.get('Tema', '')).strip()

        status_text.write(f"Procesando {i+1}/{len(df)}: {url[:60]}...")

        # Validar formato
        if not validate_url(url):
            stats['invalid_format'] += 1
            stats['details'].append({
                'url': url,
                'status': '❌ Formato inválido',
                'newspaper': newspaper
            })
            progress_bar.progress((i + 1) / len(df))
            continue

        # Verificar duplicado
        if check_url_exists(conn, url):
            stats['duplicated'] += 1
            stats['details'].append({
                'url': url,
                'status': '⚠️ Ya existe en BD',
                'newspaper': newspaper
            })
            progress_bar.progress((i + 1) / len(df))
            continue

        # Validar HTTP si está habilitado
        if validate_http:
            is_valid, status_code, error = validate_url_http(url)
            if not is_valid:
                stats['invalid_http'] += 1
                stats['details'].append({
                    'url': url,
                    'status': f'❌ HTTP Error: {error}',
                    'newspaper': newspaper
                })
                progress_bar.progress((i + 1) / len(df))
                continue

        # Guardar en BD
        success, error = save_url_to_db(conn, url, newspaper, tema)

        if success:
            stats['saved'] += 1
            stats['details'].append({
                'url': url,
                'status': '✅ Guardada',
                'newspaper': newspaper
            })
        else:
            if error == "URL duplicada":
                stats['duplicated'] += 1
                stats['details'].append({
                    'url': url,
                    'status': '⚠️ Duplicada',
                    'newspaper': newspaper
                })
            else:
                stats['errors'] += 1
                stats['details'].append({
                    'url': url,
                    'status': f'❌ Error: {error}',
                    'newspaper': newspaper
                })

        progress_bar.progress((i + 1) / len(df))

    conn.close()
    progress_bar.progress(1.0)
    status_text.success("✅ Procesamiento completado")

    return stats


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("📤 Cargar URLs desde Excel")
st.markdown("---")

st.markdown("""
### 📋 Instrucciones

Sube un archivo Excel (`.xlsx` o `.xls`) con las URLs a cargar.

**Formato esperado:**

| URL | Periódico | Tema |
|-----|-----------|------|
| https://ejemplo.com/articulo1 | El Comercio | Estafa piramidal |
| https://ejemplo.com/articulo2 | El Universo | Apuestas online |

- **URL** (obligatorio): URL completa del artículo
- **Periódico** (opcional): Nombre del periódico
- **Tema** (opcional): Tema o query de búsqueda asociada

💡 **Tip:** Puedes exportar resultados de búsquedas manuales en Google a Excel
y subirlos aquí para evitar consumir el límite de 100 búsquedas/día.
""")

st.markdown("---")

# ── Upload de archivo ─────────────────────────────────────────
uploaded_file = st.file_uploader(
    "Selecciona archivo Excel",
    type=['xlsx', 'xls'],
    help="Formatos: .xlsx, .xls"
)

if uploaded_file is not None:
    try:
        # Leer Excel
        df = pd.read_excel(uploaded_file)

        st.success(f"✅ Archivo cargado: **{uploaded_file.name}** — {len(df)} filas")

        # Validar columnas
        if 'URL' not in df.columns:
            st.error("❌ El archivo debe tener una columna llamada 'URL'")
            st.stop()

        # Preview del archivo
        with st.expander("👁️ Vista previa del archivo", expanded=True):
            st.dataframe(df.head(20), use_container_width=True)

            if len(df) > 20:
                st.caption(f"_(mostrando las primeras 20 de {len(df)} filas)_")

        st.markdown("---")

        # Opciones de procesamiento
        st.subheader("⚙️ Opciones de Procesamiento")

        col1, col2 = st.columns(2)

        with col1:
            validate_http = st.checkbox(
                "✅ Validar URLs con HTTP",
                value=False,
                help="Hace un request HTTP para verificar que las URLs existan. Más lento pero más preciso."
            )

        with col2:
            st.metric("URLs a procesar", len(df))

        st.markdown("---")

        # Botón de procesamiento
        if st.button("🚀 Procesar y Guardar URLs", type="primary", use_container_width=True):
            st.markdown("### 🔄 Procesando...")

            with st.spinner("Procesando URLs..."):
                stats = process_excel_file(df, validate_http=validate_http)

            # Mostrar resultados
            st.markdown("---")
            st.markdown("### 📊 Resultados")

            col1, col2, col3, col4, col5 = st.columns(5)

            with col1:
                st.metric("✅ Guardadas", stats['saved'])
            with col2:
                st.metric("⚠️ Duplicadas", stats['duplicated'])
            with col3:
                st.metric("❌ Formato inv.", stats['invalid_format'])
            with col4:
                st.metric("❌ HTTP error", stats['invalid_http'])
            with col5:
                st.metric("❌ Otros errores", stats['errors'])

            # Tabla de detalles
            if stats['details']:
                st.markdown("---")
                st.markdown("### 📝 Detalle por URL")

                df_details = pd.DataFrame(stats['details'])

                # Filtros
                filter_status = st.multiselect(
                    "Filtrar por estado:",
                    options=['✅ Guardada', '⚠️ Ya existe en BD', '⚠️ Duplicada',
                             '❌ Formato inválido', '❌ HTTP Error'],
                    default=[]
                )

                if filter_status:
                    df_filtered = df_details[df_details['status'].str.contains('|'.join(filter_status))]
                else:
                    df_filtered = df_details

                st.dataframe(
                    df_filtered,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        'url': st.column_config.TextColumn('URL', width='large'),
                        'status': st.column_config.TextColumn('Estado', width='medium'),
                        'newspaper': st.column_config.TextColumn('Periódico', width='medium')
                    }
                )

            # Mensaje final
            if stats['saved'] > 0:
                st.success(f"""
✅ **Proceso completado exitosamente**

Se guardaron **{stats['saved']} URLs** en la base de datos.
Puedes procesarlas desde la página **2_📥_Extraer_Artículos**.
                """)
            elif stats['duplicated'] == stats['total']:
                st.info("ℹ️ Todas las URLs ya existían en la base de datos.")
            else:
                st.warning(f"""
⚠️ **Proceso completado con advertencias**

No se guardaron URLs nuevas. Revisa los detalles arriba.
                """)

    except Exception as e:
        st.error(f"❌ Error al leer el archivo: {e}")
        st.info("💡 Asegúrate de que el archivo sea un Excel válido (.xlsx o .xls)")

else:
    st.info("👆 Sube un archivo Excel para comenzar")

# ── Estadísticas de la BD ─────────────────────────────────────
st.markdown("---")
st.markdown("### 📊 Estadísticas de la Base de Datos")

try:
    conn = get_db_connection()
    cur = conn.cursor()

    # Total de URLs en pending_urls
    cur.execute("SELECT COUNT(*) FROM pending_urls")
    total_pending = cur.fetchone()[0]

    # URLs ya scrapeadas
    cur.execute("SELECT COUNT(*) FROM pending_urls WHERE scraped = TRUE")
    scraped = cur.fetchone()[0]

    # URLs pendientes de scrapear
    pending = total_pending - scraped

    # Total de artículos
    cur.execute("SELECT COUNT(*) FROM articles")
    total_articles = cur.fetchone()[0]

    cur.close()
    conn.close()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("URLs totales", total_pending)
    with col2:
        st.metric("✅ Scrapeadas", scraped)
    with col3:
        st.metric("⏳ Pendientes", pending)
    with col4:
        st.metric("📄 Artículos", total_articles)

except Exception as e:
    st.error(f"Error al cargar estadísticas: {e}")
