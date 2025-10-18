"""
Página de Web Scraping de Artículos
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd
import psycopg2
from datetime import datetime
import os
from dotenv import load_dotenv
import time

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.newspapers import NEWSPAPERS
from scrapers.el_telegrafo import ElTelegrafoScraper
from scrapers.el_comercio import ElComercioScraper

load_dotenv()

st.set_page_config(page_title="Web Scraping", page_icon="📰", layout="wide")

# Scrapers disponibles
SCRAPERS = {
    'El Telégrafo': ElTelegrafoScraper(),
    'El Comercio': ElComercioScraper()
}

# Session state
if 'scraping_active' not in st.session_state:
    st.session_state.scraping_active = False
if 'selected_scraping_urls' not in st.session_state:
    st.session_state.selected_scraping_urls = set()
if 'pending_urls_data' not in st.session_state:
    st.session_state.pending_urls_data = []


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def load_pending_urls(newspaper):
    """Carga URLs pendientes de scraping para un periódico"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, url, search_query, date_found
        FROM pending_urls
        WHERE newspaper = %s AND scraped = FALSE
        ORDER BY date_found DESC
    """, (newspaper,))

    results = cursor.fetchall()
    cursor.close()
    conn.close()

    return [{'id': r[0], 'url': r[1], 'query': r[2], 'date_found': r[3]} for r in results]


def save_article(url_id, url, newspaper, article_data, search_query):
    """Guarda artículo scrapeado en la BD"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Insertar artículo
        cursor.execute("""
            INSERT INTO articles (url_id, url, newspaper, title, author, date_published, content, word_count, search_query)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            url_id, url, newspaper,
            article_data['title'],
            article_data['author'],
            article_data['date_published'],
            article_data['content'],
            article_data['word_count'],
            search_query
        ))

        # Actualizar pending_urls
        cursor.execute("""
            UPDATE pending_urls
            SET scraped = TRUE, date_scraped = %s, status = 'completed'
            WHERE id = %s
        """, (datetime.now(), url_id))

        conn.commit()
        cursor.close()
        conn.close()
        return True

    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return False


st.title("📰 Web Scraping de Artículos")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuración")

    selected_newspaper = st.selectbox(
        "📰 Seleccionar Periódico:",
        options=list(NEWSPAPERS.keys())
    )

    st.markdown("---")

    # Verificar si hay scraper disponible
    if selected_newspaper in SCRAPERS:
        st.success(f"✅ Scraper disponible")
    else:
        st.warning(f"🚧 Scraper en construcción")

    st.markdown("---")

    if st.button("🔄 Cargar URLs Pendientes", use_container_width=True):
        st.session_state.pending_urls_data = load_pending_urls(selected_newspaper)
        st.session_state.selected_scraping_urls = set()
        st.rerun()

# Área principal
if selected_newspaper not in SCRAPERS:
    st.warning("🚧 **Scraper en Construcción**")
    st.info(f"El scraper para **{selected_newspaper}** aún no está implementado. Por favor selecciona otro periódico o espera a que esté disponible.")
    st.stop()

col1, col2 = st.columns([2, 1])

with col1:
    if not st.session_state.pending_urls_data:
        st.info("👆 Haz clic en 'Cargar URLs Pendientes' para ver las URLs disponibles")
    else:
        st.subheader(f"📋 URLs Pendientes ({len(st.session_state.pending_urls_data)})")

        # Botones de control
        btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)

        with btn_col1:
            if st.button("☑️ Seleccionar todas", use_container_width=True):
                st.session_state.selected_scraping_urls = set(range(len(st.session_state.pending_urls_data)))
                st.rerun()

        with btn_col2:
            if st.button("☐ Deseleccionar todas", use_container_width=True):
                st.session_state.selected_scraping_urls = set()
                st.rerun()

        with btn_col3:
            if st.button("▶️ Iniciar Scraping", disabled=st.session_state.scraping_active, use_container_width=True):
                st.session_state.scraping_active = True
                st.rerun()

        with btn_col4:
            if st.button("⏹️ Detener", disabled=not st.session_state.scraping_active, use_container_width=True):
                st.session_state.scraping_active = False
                st.warning("Scraping detenido")

        st.markdown("---")

        # Mostrar URLs
        df = pd.DataFrame(st.session_state.pending_urls_data)

        for idx, row in df.iterrows():
            col_check, col_url = st.columns([1, 9])

            with col_check:
                checked = st.checkbox(
                    "✓",
                    key=f"scrape_check_{idx}",
                    value=idx in st.session_state.selected_scraping_urls,
                    label_visibility="collapsed"
                )
                if checked and idx not in st.session_state.selected_scraping_urls:
                    st.session_state.selected_scraping_urls.add(idx)
                elif not checked and idx in st.session_state.selected_scraping_urls:
                    st.session_state.selected_scraping_urls.remove(idx)

            with col_url:
                st.markdown(f"**{row['query']}**")
                st.caption(f"🔗 {row['url']}")
                st.caption(f"📅 Encontrada: {row['date_found']}")

        # Proceso de scraping
        if st.session_state.scraping_active and st.session_state.selected_scraping_urls:
            st.markdown("---")
            st.subheader("🔄 Proceso de Scraping")

            scraper = SCRAPERS[selected_newspaper]
            progress_bar = st.progress(0)
            status_container = st.container()

            selected_indices = sorted(list(st.session_state.selected_scraping_urls))
            total = len(selected_indices)
            success_count = 0
            error_count = 0

            for i, idx in enumerate(selected_indices):
                if not st.session_state.scraping_active:
                    with status_container:
                        st.warning("⏹️ Scraping interrumpido por el usuario")
                    break

                url_data = st.session_state.pending_urls_data[idx]

                with status_container:
                    st.info(f"🔄 [{i+1}/{total}] Scrapeando: {url_data['url'][:80]}...")

                # Hacer scraping
                result = scraper.scrape(url_data['url'])

                if result['success']:
                    # Guardar en BD
                    saved = save_article(
                        url_data['id'],
                        url_data['url'],
                        selected_newspaper,
                        result,
                        url_data['query']
                    )

                    if saved:
                        with status_container:
                            st.success(f"✅ [{i+1}/{total}] Guardado: {result['title'][:60]}...")
                        success_count += 1
                    else:
                        with status_container:
                            st.error(f"❌ [{i+1}/{total}] Error al guardar en BD")
                        error_count += 1
                else:
                    with status_container:
                        st.error(f"❌ [{i+1}/{total}] Error: {result['error']}")
                    error_count += 1

                progress_bar.progress((i + 1) / total)
                time.sleep(0.5)  # Pausa para no saturar

            st.session_state.scraping_active = False

            with status_container:
                st.markdown("---")
                st.success(f"✅ **Scraping Completado!**")
                st.write(f"- ✅ Exitosos: {success_count}")
                st.write(f"- ❌ Errores: {error_count}")

            # Recargar URLs pendientes
            st.session_state.pending_urls_data = load_pending_urls(selected_newspaper)
            st.session_state.selected_scraping_urls = set()

with col2:
    st.header("📊 Estadísticas")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Total de artículos scrapeados
        cursor.execute("SELECT COUNT(*) FROM articles")
        total_articles = cursor.fetchone()[0]

        # Artículos por periódico
        cursor.execute("""
            SELECT newspaper, COUNT(*) as count
            FROM articles
            GROUP BY newspaper
            ORDER BY count DESC
        """)
        articles_by_newspaper = cursor.fetchall()

        # URLs pendientes
        cursor.execute("""
            SELECT COUNT(*) FROM pending_urls WHERE scraped = FALSE
        """)
        pending_count = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        st.metric("Total Artículos Scrapeados", total_articles)
        st.metric("URLs Pendientes", pending_count)

        st.markdown("---")
        st.subheader("Por Periódico")
        if articles_by_newspaper:
            df_articles = pd.DataFrame(articles_by_newspaper, columns=['Periódico', 'Artículos'])
            st.dataframe(df_articles, use_container_width=True, hide_index=True)
        else:
            st.info("No hay artículos aún")

    except Exception as e:
        st.error(f"Error al cargar estadísticas: {e}")
