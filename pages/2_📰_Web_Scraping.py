"""
Página de Web Scraping de Artículos

Métodos de extracción disponibles:
- OpenAI (gpt-4o-mini): descarga el HTML de forma genérica y usa IA solo para
  clasificar el tipo de explotación (funciona con cualquiera de los periódicos
  configurados, no solo los que tienen scraper dedicado).
- Web Scraping tradicional: scrapers específicos por periódico (BeautifulSoup),
  sin costo de API, pero solo disponible para El Telégrafo y El Comercio.
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd
import psycopg2
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import os
from dotenv import load_dotenv
import time
import hashlib

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.newspapers import NEWSPAPERS
from scrapers.el_telegrafo import ElTelegrafoScraper
from scrapers.el_comercio import ElComercioScraper
from modules.openai_classifier import OpenAIClassifier

load_dotenv()

st.set_page_config(page_title="Extracción de Contenido", page_icon="📰", layout="wide")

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
    """Guarda artículo scrapeado (método tradicional) en la BD"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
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


def extract_generic_html(url, timeout=15):
    """
    Extracción genérica de contenido (sin IA) para cualquier periódico, usada
    por el método OpenAI. Descarga el HTML y aplica heurísticas simples
    (título en <h1>/<title>, contenido en <article>/<main>/<p>), sin depender
    de un scraper dedicado por sitio. OpenAI solo entra después, para
    clasificar el texto ya extraído.
    """
    try:
        response = requests.get(url, timeout=timeout, headers={
            'User-Agent': 'Mozilla/5.0 (compatible; NewsBot/1.0)'
        })
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        # Título
        title = None
        h1 = soup.find('h1')
        if h1 and h1.get_text(strip=True):
            title = h1.get_text(strip=True)
        elif soup.find('title'):
            title = soup.find('title').get_text(strip=True)
        title = title or 'Sin título'

        # Autor
        author = 'Redacción'
        author_meta = soup.find('meta', attrs={'name': 'author'}) or soup.find('meta', attrs={'property': 'article:author'})
        if author_meta and author_meta.get('content'):
            author = author_meta['content']

        # Fecha
        date_published = None
        date_meta = soup.find('meta', attrs={'property': 'article:published_time'}) or soup.find('time')
        if date_meta:
            date_published = date_meta.get('content') or date_meta.get('datetime') or date_meta.get_text(strip=True)
        date_published = date_published or datetime.now().strftime('%Y-%m-%d')

        # Contenido: se escanea TODO el documento por <p> largos, no solo
        # dentro de <article>/<main> — en varios sitios (ej. Primicias) el
        # cuerpo real de la noticia vive fuera de esas etiquetas semánticas,
        # y restringir la búsqueda ahí devolvía solo texto de banners/widgets.
        paragraphs = soup.find_all('p')
        content = ' '.join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 40)

        if not content or len(content) < 200:
            return {'success': False, 'error': 'No se pudo extraer contenido suficiente de la página'}

        return {
            'success': True,
            'url': url,
            'title': title,
            'author': author,
            'date': date_published,
            'content': content,
            'word_count': len(content.split())
        }

    except requests.exceptions.RequestException as e:
        return {'success': False, 'error': f'Error al descargar: {str(e)[:100]}'}
    except Exception as e:
        return {'success': False, 'error': f'Error al extraer: {str(e)[:100]}'}


def save_openai_article(article_result, conn, newspaper, search_query):
    """
    Guarda artículo extraído genéricamente + clasificado con OpenAI en la BD,
    con detección de duplicados (por URL y por hash de contenido).

    Returns:
        int: article_id si se guardó exitosamente
        None: si es duplicado
        False: si hubo error
    """
    try:
        cursor = conn.cursor()

        content_hash = hashlib.md5(article_result['content'].encode()).hexdigest()

        cursor.execute("SELECT id FROM articles WHERE url = %s", (article_result['url'],))
        if cursor.fetchone():
            cursor.close()
            return None

        cursor.execute("SELECT id FROM articles WHERE content_hash = %s", (content_hash,))
        if cursor.fetchone():
            cursor.close()
            return None

        word_count = len(article_result['content'].split())

        cursor.execute("""
            INSERT INTO pending_urls (url, search_query, newspaper, scraped, date_scraped, status)
            VALUES (%s, %s, %s, TRUE, CURRENT_TIMESTAMP, 'completed')
            ON CONFLICT (url) DO UPDATE
            SET scraped = TRUE,
                date_scraped = CURRENT_TIMESTAMP,
                status = 'completed'
            RETURNING id
        """, (
            article_result['url'],
            search_query or '',
            newspaper
        ))

        url_id = cursor.fetchone()[0]

        has_exploitation = 'exploitation' in article_result and article_result['exploitation']
        exploitation_type = None
        exploitation_confidence = None
        exploitation_analyzed = False
        exploitation_justification = None
        exploitation_keywords = None

        if has_exploitation:
            exploitation_data = article_result['exploitation']
            exploitation_type = exploitation_data.get('tipo', '')
            exploitation_confidence = exploitation_data.get('confianza', 0.7)
            exploitation_justification = exploitation_data.get('justificacion', '')
            exploitation_keywords = exploitation_data.get('keywords_encontrados', [])
            exploitation_analyzed = True

        cursor.execute("""
            INSERT INTO articles (
                url_id, url, newspaper, title, author, date_published,
                content, word_count, search_query, content_hash,
                exploitation_type, exploitation_confidence, exploitation_analyzed,
                exploitation_justification, exploitation_keywords, exploitation_analyzed_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (url) DO UPDATE
            SET title = EXCLUDED.title,
                author = EXCLUDED.author,
                date_published = EXCLUDED.date_published,
                content = EXCLUDED.content,
                word_count = EXCLUDED.word_count,
                content_hash = EXCLUDED.content_hash,
                exploitation_type = EXCLUDED.exploitation_type,
                exploitation_confidence = EXCLUDED.exploitation_confidence,
                exploitation_analyzed = EXCLUDED.exploitation_analyzed,
                exploitation_justification = EXCLUDED.exploitation_justification,
                exploitation_keywords = EXCLUDED.exploitation_keywords,
                exploitation_analyzed_at = EXCLUDED.exploitation_analyzed_at
            RETURNING id
        """, (
            url_id,
            article_result['url'],
            newspaper,
            article_result['title'],
            article_result['author'],
            article_result['date'],
            article_result['content'],
            word_count,
            search_query or '',
            content_hash,
            exploitation_type,
            exploitation_confidence,
            exploitation_analyzed,
            exploitation_justification,
            exploitation_keywords,
            datetime.now() if exploitation_analyzed else None
        ))

        article_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()

        return article_id

    except Exception as e:
        print(f"Error al guardar artículo: {e}")
        conn.rollback()
        return False


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("📰 Extracción de Contenido")
st.markdown("---")

# Selector de periódico: en el contenido principal (no en el sidebar)
selected_newspaper = st.selectbox(
    "📰 Periódico:",
    options=list(NEWSPAPERS.keys())
)

st.caption(NEWSPAPERS[selected_newspaper]['description'])
st.markdown("---")

# Sidebar: solo configuración del método de extracción
with st.sidebar:
    st.header("⚙️ Configuración")

    extraction_method = st.radio(
        "🔧 Método de extracción:",
        options=[
            "⚡ OpenAI (rápido y económico)",
            "🌐 Web Scraping tradicional"
        ],
        index=0,
        help="OpenAI: $0.15/1M tokens, funciona con cualquiera de los 15 periódicos.\n"
             "Web Scraping tradicional: gratis, pero solo disponible para El Telégrafo y El Comercio."
    )

    use_openai = "OpenAI" in extraction_method
    use_ai = use_openai

    st.markdown("---")

    if use_openai:
        st.info("⚡ Usando OpenAI GPT-4o-mini")
        st.caption("✓ Modelo: gpt-4o-mini ($0.15/1M tokens)")
        st.caption("✓ Extrae contenido de forma genérica + clasifica")
        st.caption("✓ Funciona con cualquiera de los periódicos configurados")
    else:
        if selected_newspaper in SCRAPERS:
            st.success("✅ Scraper tradicional disponible")
        else:
            st.warning("🚧 Scraper en construcción para este periódico")
            st.info("💡 Tip: Usa el método OpenAI para este periódico")

    st.markdown("---")

    if st.button("🔄 Cargar URLs Pendientes", use_container_width=True):
        st.session_state.pending_urls_data = load_pending_urls(selected_newspaper)
        st.session_state.selected_scraping_urls = set()
        st.rerun()

# Área principal
if not use_ai and selected_newspaper not in SCRAPERS:
    st.warning("🚧 **Scraper Tradicional no Disponible**")
    st.info(f"El scraper para **{selected_newspaper}** aún no está implementado.")
    st.success("💡 **Solución**: Cambia al método '⚡ OpenAI' en la barra lateral para extraer contenido de este periódico.")
    st.stop()

col1, col2 = st.columns([2, 1])

with col1:
    if not st.session_state.pending_urls_data:
        st.info("👆 Haz clic en 'Cargar URLs Pendientes' para ver las URLs disponibles")
    else:
        st.subheader(f"📋 URLs Pendientes ({len(st.session_state.pending_urls_data)})")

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

        # Proceso de extracción
        if st.session_state.scraping_active and st.session_state.selected_scraping_urls:
            st.markdown("---")

            if use_ai:
                st.subheader("🤖 Proceso de Extracción con OpenAI")
            else:
                st.subheader("🔄 Proceso de Scraping Tradicional")

            if use_openai:
                try:
                    classifier = OpenAIClassifier()
                    st.info("✓ Clasificador OpenAI inicializado")
                except Exception as e:
                    st.error(f"❌ Error al inicializar OpenAI: {e}")
                    st.session_state.scraping_active = False
                    st.stop()
            else:
                extractor = SCRAPERS[selected_newspaper]

            progress_bar = st.progress(0)
            status_container = st.container()

            selected_indices = sorted(list(st.session_state.selected_scraping_urls))
            total = len(selected_indices)

            stats = {
                'guardados': 0,
                'duplicados': 0,
                'errores': 0
            }

            conn = get_db_connection()

            for i, idx in enumerate(selected_indices):
                if not st.session_state.scraping_active:
                    with status_container:
                        st.warning("⏹️ Extracción interrumpida por el usuario")
                    break

                url_data = st.session_state.pending_urls_data[idx]

                with status_container:
                    if use_openai:
                        st.info(f"📰 [{i+1}/{total}] Extrayendo y clasificando: {url_data['url'][:60]}...")
                    else:
                        st.info(f"🔄 [{i+1}/{total}] Scrapeando: {url_data['url'][:60]}...")

                if use_openai:
                    result = extract_generic_html(url_data['url'])

                    if result['success']:
                        classification = classifier.classify_exploitation(result['title'], result['content'])
                        if classification['success']:
                            result['exploitation'] = {
                                'tipo': classification['exploitation_type'],
                                'confianza': classification['confidence'],
                                'justificacion': classification['justification'],
                                'keywords_encontrados': classification.get('keywords', [])
                            }

                        article_id = save_openai_article(result, conn, selected_newspaper, url_data['query'])

                        if article_id:
                            stats['guardados'] += 1
                            with status_container:
                                tipo = result.get('exploitation', {}).get('tipo', 'none')
                                st.success(f"✅ [{i+1}/{total}] Guardado y etiquetado ({tipo}): {result['title'][:40]}...")
                        elif article_id is None:
                            stats['duplicados'] += 1
                            with status_container:
                                st.warning(f"⚠️ [{i+1}/{total}] Duplicado detectado")
                        else:
                            stats['errores'] += 1
                            with status_container:
                                st.error(f"❌ [{i+1}/{total}] Error al guardar")
                    else:
                        stats['errores'] += 1
                        with status_container:
                            st.error(f"❌ [{i+1}/{total}] Error: {result.get('error', 'Desconocido')[:60]}")
                else:
                    result = extractor.scrape(url_data['url'])

                    if result['success']:
                        saved = save_article(
                            url_data['id'],
                            url_data['url'],
                            selected_newspaper,
                            result,
                            url_data['query']
                        )

                        if saved:
                            stats['guardados'] += 1
                            with status_container:
                                st.success(f"✅ [{i+1}/{total}] Guardado: {result['title'][:50]}...")
                        else:
                            stats['errores'] += 1
                            with status_container:
                                st.error(f"❌ [{i+1}/{total}] Error al guardar")
                    else:
                        stats['errores'] += 1
                        with status_container:
                            st.error(f"❌ [{i+1}/{total}] Error: {result['error'][:40]}")

                progress_bar.progress((i + 1) / total)
                time.sleep(0.5)

            conn.close()
            st.session_state.scraping_active = False

            with status_container:
                st.markdown("---")
                st.success("✅ **Proceso Completado!**")
                st.markdown("### 📊 Resumen de Extracción")

                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("✅ Guardados", stats['guardados'])
                with col_b:
                    st.metric("🔁 Duplicados", stats['duplicados'])
                with col_c:
                    st.metric("❌ Errores", stats['errores'])

                total_processed = sum(stats.values())
                if total_processed > 0:
                    st.markdown("### 📈 Estadísticas")
                    st.write(f"- **Tasa de éxito**: {(stats['guardados']/total_processed*100):.1f}%")

            st.session_state.pending_urls_data = load_pending_urls(selected_newspaper)
            st.session_state.selected_scraping_urls = set()

with col2:
    st.header("📊 Estadísticas")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM articles")
        total_articles = cursor.fetchone()[0]

        cursor.execute("""
            SELECT newspaper, COUNT(*) as count
            FROM articles
            GROUP BY newspaper
            ORDER BY count DESC
        """)
        articles_by_newspaper = cursor.fetchall()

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
