"""
Interfaz web con Streamlit para búsqueda de URLs con Perplexity API
"""

import streamlit as st
import sys
from pathlib import Path
import time
import pandas as pd

# Agregar directorios al path
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

from modules.perplexity_search import PerplexitySearcher
from config.newspapers import NEWSPAPERS
from config.keywords import KEYWORDS_FINANCIAL, KEYWORDS_DEMOGRAPHIC, SEARCH_CONTEXT
from scripts.init_database import init_database
import psycopg2
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# Configuración de la página
st.set_page_config(
    page_title="Búsqueda de URLs - Análisis Mediático",
    page_icon="🔍",
    layout="wide"
)

# Inicializar session state
if 'urls_found' not in st.session_state:
    st.session_state.urls_found = []
if 'selected_urls' not in st.session_state:
    st.session_state.selected_urls = set()
if 'searching' not in st.session_state:
    st.session_state.searching = False
if 'db_initialized' not in st.session_state:
    st.session_state.db_initialized = False


def get_db_connection():
    """Obtiene conexión a PostgreSQL"""
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def save_urls_to_db(urls_data):
    """Guarda URLs seleccionadas en la base de datos"""
    if not urls_data:
        return 0

    conn = get_db_connection()
    cursor = conn.cursor()
    saved_count = 0

    for url_info in urls_data:
        try:
            cursor.execute("""
                INSERT INTO pending_urls (url, search_query, newspaper, date_found)
                VALUES (%s, %s, %s, %s)
            """, (
                url_info['url'],
                url_info['query'],
                url_info['newspaper'],
                datetime.now()
            ))
            saved_count += 1
        except psycopg2.IntegrityError:
            conn.rollback()
            continue
        except Exception as e:
            conn.rollback()
            st.error(f"Error guardando {url_info['url']}: {e}")
            continue

    conn.commit()
    cursor.close()
    conn.close()

    return saved_count


def main():
    st.title("🔍 Búsqueda de URLs - Análisis Mediático Juvenil")
    st.markdown("---")

    # Sidebar - Configuración
    with st.sidebar:
        st.header("⚙️ Configuración")

        # Inicializar BD
        if not st.session_state.db_initialized:
            with st.spinner("Inicializando base de datos..."):
                if init_database():
                    st.session_state.db_initialized = True
                    st.success("✓ Base de datos lista")
                else:
                    st.error("✗ Error al inicializar BD")
                    return

        st.markdown("---")

        # Selección de periódico
        st.subheader("📰 Seleccionar Periódico")

        selected_newspaper = st.selectbox(
            "Periódico:",
            options=list(NEWSPAPERS.keys()),
            format_func=lambda x: f"{x} ({NEWSPAPERS[x]['city']})"
        )

        if selected_newspaper:
            st.info(f"**{NEWSPAPERS[selected_newspaper]['description']}**")
            st.caption(f"🌐 {NEWSPAPERS[selected_newspaper]['domain']}")

        st.markdown("---")

        # Configuración de búsqueda
        st.subheader("🔎 Parámetros de Búsqueda")

        search_mode = st.radio(
            "Modo de búsqueda:",
            ["Combinado (demográfico + financiero)", "Solo problemáticas financieras"]
        )

        max_results = st.slider("URLs máximas por consulta:", 5, 20, 10)

        st.markdown("---")

        # Keywords seleccionadas
        with st.expander("📋 Ver Keywords"):
            st.write("**Demográficas:**")
            st.write(", ".join(KEYWORDS_DEMOGRAPHIC[:5]))
            st.write("**Financieras:**")
            st.write(", ".join(KEYWORDS_FINANCIAL[:8]))

    # Área principal
    col1, col2 = st.columns([2, 1])

    with col1:
        st.header("🔍 Búsqueda de URLs")

        # Botones de control
        btn_col1, btn_col2, btn_col3 = st.columns(3)

        with btn_col1:
            if st.button("▶️ Iniciar Búsqueda", disabled=st.session_state.searching, use_container_width=True):
                st.session_state.searching = True
                st.session_state.urls_found = []
                st.session_state.selected_urls = set()

        with btn_col2:
            if st.button("⏹️ Detener", disabled=not st.session_state.searching, use_container_width=True):
                st.session_state.searching = False
                st.warning("Búsqueda detenida")

        with btn_col3:
            if st.button("🗑️ Limpiar Resultados", use_container_width=True):
                st.session_state.urls_found = []
                st.session_state.selected_urls = set()
                st.rerun()

        # Proceso de búsqueda
        if st.session_state.searching:
            st.markdown("---")

            # Preparar búsqueda
            searcher = PerplexitySearcher()
            domain = NEWSPAPERS[selected_newspaper]['domain']

            # Generar queries
            if search_mode == "Combinado (demográfico + financiero)":
                queries = [
                    f"{demo} {fin}"
                    for demo in KEYWORDS_DEMOGRAPHIC[:3]
                    for fin in KEYWORDS_FINANCIAL[:5]
                ]
            else:
                queries = KEYWORDS_FINANCIAL[:8]

            # Barra de progreso
            progress_bar = st.progress(0)
            status_text = st.empty()

            # Contenedor para resultados en tiempo real
            results_container = st.container()

            # Realizar búsquedas
            for i, query in enumerate(queries):
                if not st.session_state.searching:
                    break

                status_text.write(f"🔎 Buscando: **{query}** [{i+1}/{len(queries)}]")

                result = searcher.search_news_urls(
                    query=query,
                    newspaper_domain=domain,
                    max_results=max_results
                )

                if result['success'] and result['urls']:
                    for url in result['urls']:
                        url_data = {
                            'url': url,
                            'query': query,
                            'newspaper': selected_newspaper,
                            'timestamp': datetime.now()
                        }
                        st.session_state.urls_found.append(url_data)

                    with results_container:
                        st.success(f"✓ Encontradas {len(result['urls'])} URLs para: {query}")

                progress_bar.progress((i + 1) / len(queries))
                time.sleep(1)  # Rate limiting

            st.session_state.searching = False
            status_text.success(f"✅ Búsqueda completada! Total: {len(st.session_state.urls_found)} URLs")

        # Mostrar resultados
        if st.session_state.urls_found:
            st.markdown("---")
            st.subheader(f"📊 Resultados ({len(st.session_state.urls_found)} URLs)")

            # Crear DataFrame
            df = pd.DataFrame(st.session_state.urls_found)

            # Botones de selección masiva
            col_select_all, col_deselect_all = st.columns(2)

            with col_select_all:
                if st.button("☑️ Seleccionar todas", use_container_width=True):
                    st.session_state.selected_urls = set(range(len(st.session_state.urls_found)))
                    st.rerun()

            with col_deselect_all:
                if st.button("☐ Deseleccionar todas", use_container_width=True):
                    st.session_state.selected_urls = set()
                    st.rerun()

            st.markdown("---")

            # Selector de URLs
            st.markdown("**Selecciona las URLs que deseas guardar:**")

            for idx, row in df.iterrows():
                col_check, col_url = st.columns([1, 9])

                with col_check:
                    checked = st.checkbox(
                        "✓",
                        key=f"check_{idx}",
                        value=idx in st.session_state.selected_urls,
                        label_visibility="collapsed"
                    )
                    if checked:
                        st.session_state.selected_urls.add(idx)
                    elif idx in st.session_state.selected_urls:
                        st.session_state.selected_urls.remove(idx)

                with col_url:
                    st.markdown(f"**{row['query']}**")
                    st.caption(f"🔗 {row['url']}")

            # Botón para guardar
            st.markdown("---")
            col_save, col_stats = st.columns(2)

            with col_save:
                if st.button(f"💾 Guardar {len(st.session_state.selected_urls)} URLs seleccionadas", use_container_width=True):
                    if st.session_state.selected_urls:
                        urls_to_save = [st.session_state.urls_found[i] for i in st.session_state.selected_urls]
                        saved = save_urls_to_db(urls_to_save)
                        st.success(f"✅ {saved} URLs guardadas en la base de datos")
                        st.session_state.selected_urls = set()
                    else:
                        st.warning("⚠️ No hay URLs seleccionadas")

            with col_stats:
                st.metric("URLs encontradas", len(st.session_state.urls_found))
                st.metric("URLs seleccionadas", len(st.session_state.selected_urls))

    with col2:
        st.header("📈 Estadísticas")

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Total de URLs
            cursor.execute("SELECT COUNT(*) FROM pending_urls")
            total_urls = cursor.fetchone()[0]

            # URLs por periódico
            cursor.execute("""
                SELECT newspaper, COUNT(*) as count
                FROM pending_urls
                GROUP BY newspaper
                ORDER BY count DESC
                LIMIT 10
            """)
            by_newspaper = cursor.fetchall()

            # URLs por estado
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM pending_urls
                GROUP BY status
            """)
            by_status = cursor.fetchall()

            cursor.close()
            conn.close()

            # Mostrar estadísticas
            st.metric("Total URLs en BD", total_urls)

            st.markdown("---")
            st.subheader("Por Periódico")
            if by_newspaper:
                df_newspapers = pd.DataFrame(by_newspaper, columns=['Periódico', 'URLs'])
                st.dataframe(df_newspapers, use_container_width=True, hide_index=True)
            else:
                st.info("No hay datos aún")

            st.markdown("---")
            st.subheader("Por Estado")
            if by_status:
                df_status = pd.DataFrame(by_status, columns=['Estado', 'Cantidad'])
                st.dataframe(df_status, use_container_width=True, hide_index=True)

        except Exception as e:
            st.error(f"Error al cargar estadísticas: {e}")

    # Footer
    st.markdown("---")
    st.caption("🎓 Proyecto de Análisis Mediático - Problemáticas Socioeconómicas Juveniles en Ecuador")


if __name__ == "__main__":
    main()
