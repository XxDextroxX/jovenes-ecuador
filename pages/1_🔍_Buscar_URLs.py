"""
Página de Búsqueda de URLs con Perplexity API
"""

import streamlit as st
import sys
from pathlib import Path
import time
import pandas as pd

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.perplexity_search import PerplexitySearcher
from modules.google_search import GoogleSearcher
from config.newspapers import NEWSPAPERS
from scripts.init_database import init_database
import psycopg2
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Búsqueda de URLs", page_icon="🔍", layout="wide")

# Inicializar session state
if 'urls_found' not in st.session_state:
    st.session_state.urls_found = []
if 'selected_urls' not in st.session_state:
    st.session_state.selected_urls = set()
if 'searching' not in st.session_state:
    st.session_state.searching = False
if 'db_initialized' not in st.session_state:
    st.session_state.db_initialized = False
if 'select_all_trigger' not in st.session_state:
    st.session_state.select_all_trigger = False


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def get_active_keywords(conn):
    """Obtiene keywords activas desde la base de datos"""
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT id, keyword, category
            FROM keywords
            WHERE active = TRUE
            ORDER BY category, keyword
        """)
        results = cursor.fetchall()
        cursor.close()

        # Organizar por categoría
        keywords_by_category = {}
        for kid, keyword, category in results:
            if category not in keywords_by_category:
                keywords_by_category[category] = []
            keywords_by_category[category].append({'id': kid, 'keyword': keyword})

        return keywords_by_category
    except Exception as e:
        cursor.close()
        st.error(f"Error al cargar keywords: {e}")
        return {}


def update_keyword_usage(conn, keyword_ids):
    """Actualiza contador de uso de keywords"""
    cursor = conn.cursor()

    try:
        for kid in keyword_ids:
            cursor.execute("""
                UPDATE keywords
                SET usage_count = usage_count + 1,
                    last_used = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (kid,))

        conn.commit()
        cursor.close()
    except Exception as e:
        conn.rollback()
        cursor.close()
        print(f"Error al actualizar uso de keywords: {e}")


def save_urls_to_db(urls_data):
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
        except Exception:
            conn.rollback()
            continue

    conn.commit()
    cursor.close()
    conn.close()

    return saved_count


st.title("🔍 Búsqueda de URLs")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuración")

    if not st.session_state.db_initialized:
        with st.spinner("Inicializando base de datos..."):
            if init_database():
                st.session_state.db_initialized = True
                st.success("✓ Base de datos lista")
            else:
                st.error("✗ Error al inicializar BD")
                st.stop()

    st.markdown("---")

    selected_newspaper = st.selectbox(
        "📰 Periódico:",
        options=list(NEWSPAPERS.keys()),
        format_func=lambda x: f"{x} ({NEWSPAPERS[x]['city']})"
    )

    if selected_newspaper:
        st.info(f"**{NEWSPAPERS[selected_newspaper]['description']}**")
        st.caption(f"🌐 {NEWSPAPERS[selected_newspaper]['domain']}")

    st.markdown("---")

    # Cargar keywords desde BD
    conn = get_db_connection()
    keywords_by_cat = get_active_keywords(conn)
    conn.close()

    if not keywords_by_cat:
        st.warning("⚠️ No hay keywords activas. Ve a la página '🔑 Keywords' para agregar keywords.")
        st.stop()

    st.subheader("🔑 Seleccionar Keywords")

    # Inicializar selected_keywords en session_state
    if 'selected_keyword_ids' not in st.session_state:
        # Por defecto, todas seleccionadas
        all_ids = []
        for cat_keywords in keywords_by_cat.values():
            for kw in cat_keywords:
                all_ids.append(kw['id'])
        st.session_state.selected_keyword_ids = set(all_ids)

    # Mostrar keywords por categoría con checkboxes
    for category, keywords in keywords_by_cat.items():
        with st.expander(f"📂 {category.capitalize()} ({len(keywords)} keywords)", expanded=True):

            # Botones de selección rápida por categoría
            col1, col2 = st.columns(2)

            with col1:
                if st.button(f"☑️ Todas", key=f"all_{category}", use_container_width=True):
                    for kw in keywords:
                        st.session_state.selected_keyword_ids.add(kw['id'])
                    st.rerun()

            with col2:
                if st.button(f"☐ Ninguna", key=f"none_{category}", use_container_width=True):
                    for kw in keywords:
                        st.session_state.selected_keyword_ids.discard(kw['id'])
                    st.rerun()

            # Checkboxes para cada keyword
            for kw in keywords:
                is_selected = kw['id'] in st.session_state.selected_keyword_ids

                if st.checkbox(
                    kw['keyword'],
                    value=is_selected,
                    key=f"kw_{kw['id']}"
                ):
                    st.session_state.selected_keyword_ids.add(kw['id'])
                else:
                    st.session_state.selected_keyword_ids.discard(kw['id'])

    # Mostrar total seleccionadas
    total_selected = len(st.session_state.selected_keyword_ids)
    st.info(f"✓ {total_selected} keywords seleccionadas")

    st.markdown("---")

    st.subheader("⚙️ Configuración de Búsqueda")

    # Selector de motor de búsqueda
    search_engine = st.radio(
        "🔍 Motor de búsqueda:",
        options=["Google", "Perplexity"],
        index=0,  # Google por defecto
        help="Google: Más confiable para El Comercio, 100 búsquedas gratis/día\nPerplexity: Mejor para otros periódicos, consume créditos"
    )

    max_results = st.slider("URLs máximas por consulta:", 5, 20, 10)

    # Filtro de rango de fechas
    st.markdown("**📅 Rango de Fechas (opcional)**")

    enable_date_filter = st.checkbox("Filtrar por rango de fechas", value=False)

    date_range_str = None

    if enable_date_filter:
        col1, col2 = st.columns(2)

        with col1:
            start_year = st.selectbox(
                "Año inicio",
                options=list(range(2020, 2026)),
                index=2  # 2022 por defecto
            )

        with col2:
            end_year = st.selectbox(
                "Año fin",
                options=list(range(2020, 2026)),
                index=5  # 2025 por defecto
            )

        if start_year > end_year:
            st.error("⚠️ El año de inicio debe ser menor o igual al año de fin")
        else:
            date_range_str = f"{start_year}-{end_year}"
            st.success(f"✓ Buscará artículos publicados entre {start_year} y {end_year}")

    # Guardar en session state
    st.session_state['date_range'] = date_range_str if enable_date_filter else None

# Área principal
col1, col2 = st.columns([2, 1])

with col1:
    st.header("🔍 Búsqueda de URLs")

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

    if st.session_state.searching:
        st.markdown("---")

        # Validar que haya keywords seleccionadas
        if not st.session_state.selected_keyword_ids:
            st.error("❌ Debes seleccionar al menos una keyword")
            st.session_state.searching = False
            st.stop()

        # Inicializar el motor de búsqueda seleccionado
        try:
            if search_engine == "Google":
                searcher = GoogleSearcher()
                st.info("🔍 Usando Google Custom Search API")
            else:
                searcher = PerplexitySearcher()
                st.info("🔍 Usando Perplexity API")
        except ValueError as e:
            st.error(f"❌ Error al inicializar motor de búsqueda: {e}")
            if search_engine == "Google":
                st.warning("""
                **Para usar Google Search necesitas:**
                1. Crear un proyecto en Google Cloud Console
                2. Habilitar Custom Search API
                3. Obtener API Key y Search Engine ID
                4. Agregarlos al archivo .env:
                   ```
                   GOOGLE_API_KEY=tu_api_key
                   GOOGLE_SEARCH_ENGINE_ID=tu_search_engine_id
                   ```
                """)
            st.session_state.searching = False
            st.stop()

        domain = NEWSPAPERS[selected_newspaper]['domain']

        # Obtener keywords seleccionadas
        conn = get_db_connection()
        keywords_by_cat = get_active_keywords(conn)

        selected_keywords = []
        for cat_keywords in keywords_by_cat.values():
            for kw in cat_keywords:
                if kw['id'] in st.session_state.selected_keyword_ids:
                    selected_keywords.append(kw['keyword'])

        # Usar las keywords seleccionadas directamente como queries
        queries = selected_keywords

        # Actualizar contador de uso
        update_keyword_usage(conn, list(st.session_state.selected_keyword_ids))
        conn.close()

        # Obtener rango de fechas si está configurado
        date_range = st.session_state.get('date_range', None)

        progress_bar = st.progress(0)
        status_text = st.empty()
        results_container = st.container()

        # Mostrar información de búsqueda
        if date_range:
            st.info(f"📅 Filtrando por artículos publicados entre {date_range}")

        for i, query in enumerate(queries):
            if not st.session_state.searching:
                break

            status_text.write(f"🔎 Buscando con {search_engine}: **{query}** [{i+1}/{len(queries)}]")

            result = searcher.search_news_urls(
                query=query,
                newspaper_domain=domain,
                max_results=max_results,
                date_range=date_range,
                validate_urls=False  # Desactivar validación para ser más rápido
            )

            if result['success'] and result['urls']:
                for url in result['urls']:
                    st.session_state.urls_found.append({
                        'url': url,
                        'query': query,
                        'newspaper': selected_newspaper,
                        'timestamp': datetime.now()
                    })

                with results_container:
                    st.success(f"✓ Encontradas {len(result['urls'])} URLs para: {query}")

            progress_bar.progress((i + 1) / len(queries))
            time.sleep(1)

        st.session_state.searching = False
        status_text.success(f"✅ Búsqueda completada! Total: {len(st.session_state.urls_found)} URLs")

    if st.session_state.urls_found:
        st.markdown("---")
        st.subheader(f"📊 Resultados ({len(st.session_state.urls_found)} URLs)")

        df = pd.DataFrame(st.session_state.urls_found)

        col_select_all, col_deselect_all = st.columns(2)

        with col_select_all:
            if st.button("☑️ Seleccionar todas", use_container_width=True):
                st.session_state.selected_urls = set(range(len(st.session_state.urls_found)))
                st.session_state.select_all_trigger = True
                st.rerun()

        with col_deselect_all:
            if st.button("☐ Deseleccionar todas", use_container_width=True):
                st.session_state.selected_urls = set()
                st.session_state.select_all_trigger = False
                st.rerun()

        st.markdown("---")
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
                if checked and idx not in st.session_state.selected_urls:
                    st.session_state.selected_urls.add(idx)
                elif not checked and idx in st.session_state.selected_urls:
                    st.session_state.selected_urls.remove(idx)

            with col_url:
                st.markdown(f"**{row['query']}**")
                st.caption(f"🔗 {row['url']}")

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

        cursor.execute("SELECT COUNT(*) FROM pending_urls")
        total_urls = cursor.fetchone()[0]

        cursor.execute("""
            SELECT newspaper, COUNT(*) as count
            FROM pending_urls
            GROUP BY newspaper
            ORDER BY count DESC
            LIMIT 10
        """)
        by_newspaper = cursor.fetchall()

        cursor.execute("""
            SELECT
                CASE WHEN scraped THEN 'Scrapeado' ELSE 'Pendiente' END as estado,
                COUNT(*) as count
            FROM pending_urls
            GROUP BY scraped
        """)
        by_status = cursor.fetchall()

        cursor.close()
        conn.close()

        st.metric("Total URLs en BD", total_urls)

        st.markdown("---")
        st.subheader("Por Periódico")
        if by_newspaper:
            df_newspapers = pd.DataFrame(by_newspaper, columns=['Periódico', 'URLs'])
            st.dataframe(df_newspapers, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.subheader("Por Estado")
        if by_status:
            df_status = pd.DataFrame(by_status, columns=['Estado', 'Cantidad'])
            st.dataframe(df_status, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Error al cargar estadísticas: {e}")
