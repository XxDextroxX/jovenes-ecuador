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
from modules.gemini_extractor import GeminiExtractor
from modules.gemini_filter import GeminiFilter
from modules.perplexity_extractor import PerplexityExtractor
from modules.perplexity_filter import PerplexityFilter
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


def save_perplexity_article(article_result, conn, newspaper, search_query):
    """
    Guarda artículo extraído con Perplexity en la BD con detección de duplicados

    Returns:
        int: article_id si se guardó exitosamente
        None: si es duplicado
        False: si hubo error
    """
    import hashlib

    try:
        cursor = conn.cursor()

        # Calcular hash del contenido
        content_hash = hashlib.md5(article_result['content'].encode()).hexdigest()

        # Verificar duplicados por URL
        cursor.execute("SELECT id FROM articles WHERE url = %s", (article_result['url'],))
        if cursor.fetchone():
            cursor.close()
            return None  # Es duplicado por URL

        # Verificar duplicados por contenido
        cursor.execute("SELECT id FROM articles WHERE content_hash = %s", (content_hash,))
        if cursor.fetchone():
            cursor.close()
            return None  # Es duplicado por contenido

        # Calcular word_count
        word_count = len(article_result['content'].split())

        # Insertar o actualizar pending_urls primero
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

        # Verificar si hay exploitation (etiquetado automático)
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

        # Insertar artículo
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
        print(f"Error al guardar artículo Perplexity: {e}")
        conn.rollback()
        return False


st.title("📰 Extracción de Contenido")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuración")

    selected_newspaper = st.selectbox(
        "📰 Seleccionar Periódico:",
        options=list(NEWSPAPERS.keys())
    )

    st.markdown("---")

    # Selector de método de extracción
    extraction_method = st.radio(
        "🔧 Método de extracción:",
        options=[
            "🤖 Gemini (Google AI - Recomendado)",
            "🔍 Perplexity (Mejor para web)",
            "⚡ OpenAI (Más rápido y económico)",
            "🌐 Web Scraping tradicional"
        ],
        index=0,
        help="Gemini: Gratis con límites\nPerplexity: Especializado en web\nOpenAI: $0.15/1M tokens (10x más barato)\nWeb Scraping: Rápido pero limitado"
    )

    use_gemini = "Gemini" in extraction_method
    use_perplexity = "Perplexity" in extraction_method
    use_openai = "OpenAI" in extraction_method
    use_ai = use_gemini or use_perplexity or use_openai

    st.markdown("---")

    # Verificar disponibilidad
    if use_gemini:
        st.info("🤖 Usando Gemini (Google AI)")
        st.caption("✓ Modelo: gemini-2.0-flash (gratuito)")
        st.caption("✓ Límites: ~15 RPM (requests por minuto)")
        st.caption("⚠️ Puede agotar cuota rápido")
    elif use_perplexity:
        st.info("🔍 Usando Perplexity AI")
        st.caption("✓ Especializado en leer contenido web")
        st.caption("✓ Más estable y confiable")
        st.caption("✓ Mejor para extracción masiva")
    elif use_openai:
        st.info("⚡ Usando OpenAI GPT-4o-mini")
        st.caption("✓ Modelo: gpt-4o-mini ($0.15/1M tokens)")
        st.caption("✓ 10x más barato que Perplexity")
        st.caption("✓ Rápido y confiable")
    else:
        if selected_newspaper in SCRAPERS:
            st.success(f"✅ Scraper tradicional disponible")
        else:
            st.warning(f"🚧 Scraper en construcción")
            st.info("💡 Tip: Usa Gemini, Perplexity u OpenAI para este periódico")

    st.markdown("---")

    # Checkbox para eliminar irrelevantes
    delete_irrelevant = st.checkbox(
        "🗑️ Eliminar irrelevantes de BD",
        value=False,
        help="Si está activado, elimina las URLs irrelevantes de la base de datos.\nSi NO está activado, solo las ignora (útil para pruebas)."
    )

    if delete_irrelevant:
        st.warning("⚠️ Modo PRODUCCIÓN: Se eliminarán URLs irrelevantes")
    else:
        st.info("ℹ️ Modo PRUEBA: Se ignorarán URLs irrelevantes sin eliminar")

    st.markdown("---")

    # Checkbox para etiquetado automático (solo con Perplexity)
    auto_label = False
    if use_perplexity:
        auto_label = st.checkbox(
            "🏷️ Etiquetar automáticamente (Recomendado)",
            value=True,
            help="Analiza el tipo de explotación durante la extracción (ahorra tiempo y costos).\n\n" +
                 "Si está activado: Extrae + Etiqueta en 1 paso (más rápido)\n" +
                 "Si NO está activado: Solo extrae (puedes etiquetar después)"
        )

        if auto_label:
            st.success("✅ Etiquetado automático activado (ahorra 50% de costos)")
        else:
            st.info("ℹ️ Solo extracción (podrás etiquetar manualmente después)")

        st.markdown("---")

    if st.button("🔄 Cargar URLs Pendientes", use_container_width=True):
        st.session_state.pending_urls_data = load_pending_urls(selected_newspaper)
        st.session_state.selected_scraping_urls = set()
        st.rerun()

# Área principal
if not use_ai and selected_newspaper not in SCRAPERS:
    st.warning("🚧 **Scraper Tradicional no Disponible**")
    st.info(f"El scraper para **{selected_newspaper}** aún no está implementado.")
    st.success("💡 **Solución**: Cambia al método '🤖 Gemini' o '🔍 Perplexity' en la barra lateral para extraer contenido de este periódico.")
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

        # Proceso de extracción (NUEVO FLUJO EN 2 FASES)
        if st.session_state.scraping_active and st.session_state.selected_scraping_urls:
            st.markdown("---")

            if use_ai:
                st.subheader("🤖 Proceso de Extracción con IA (2 Fases)")
            else:
                st.subheader("🔄 Proceso de Scraping Tradicional")

            # Inicializar extractores y filtros
            ai_filter = None
            if use_gemini:
                try:
                    extractor = GeminiExtractor()
                    ai_filter = GeminiFilter()
                    st.info("✓ Extractor y Filtro Gemini inicializados")
                except Exception as e:
                    st.error(f"❌ Error al inicializar Gemini: {e}")
                    st.session_state.scraping_active = False
                    st.stop()
            elif use_perplexity:
                try:
                    extractor = PerplexityExtractor()
                    ai_filter = PerplexityFilter()
                    st.info("✓ Extractor y Filtro Perplexity inicializados")
                except Exception as e:
                    st.error(f"❌ Error al inicializar Perplexity: {e}")
                    st.session_state.scraping_active = False
                    st.stop()
            elif use_openai:
                try:
                    extractor = OpenAIClassifier()
                    ai_filter = None  # OpenAI usa clasificación directa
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

            # Estadísticas mejoradas
            stats = {
                'guardados': 0,
                'ignorados': 0,
                'eliminados': 0,
                'duplicados': 0,
                'errores': 0
            }

            conn = get_db_connection()
            cursor = conn.cursor()

            for i, idx in enumerate(selected_indices):
                if not st.session_state.scraping_active:
                    with status_container:
                        st.warning("⏹️ Extracción interrumpida por el usuario")
                    break

                url_data = st.session_state.pending_urls_data[idx]

                # === FASE 1: FILTRO POR TÍTULO (solo con IA) ===
                if use_ai and ai_filter:
                    with status_container:
                        st.info(f"🔍 [{i+1}/{total}] Verificando relevancia de URL...")

                    # Primero hacer un fetch ligero para obtener SOLO el título
                    # (más barato que leer todo el contenido)
                    try:
                        import requests
                        from bs4 import BeautifulSoup

                        response = requests.get(url_data['url'], timeout=10, headers={
                            'User-Agent': 'Mozilla/5.0 (compatible; NewsBot/1.0)'
                        })

                        if response.status_code == 200:
                            soup = BeautifulSoup(response.content, 'html.parser')
                            title_tag = soup.find('title')
                            title = title_tag.text.strip() if title_tag else url_data.get('query', 'Sin título')
                        else:
                            title = url_data.get('query', 'Sin título')
                    except:
                        # Si falla, usar query como fallback
                        title = url_data.get('query', 'Sin título')

                    # Verificar relevancia del título
                    relevance = ai_filter.check_title_relevance(title)

                    if not relevance['is_relevant']:
                        # NO es relevante
                        stats['ignorados'] += 1

                        with status_container:
                            st.warning(f"⚠️ [{i+1}/{total}] Ignorado: {title[:50]}...")
                            st.caption(f"   Razón: {relevance['reason']}")

                        # Eliminar de BD si checkbox está activado
                        if delete_irrelevant:
                            try:
                                cursor.execute("DELETE FROM pending_urls WHERE id = %s", (url_data['id'],))
                                conn.commit()
                                stats['eliminados'] += 1
                                with status_container:
                                    st.caption(f"   🗑️ Eliminado de BD")
                            except Exception as e:
                                with status_container:
                                    st.caption(f"   ⚠️ Error al eliminar: {str(e)[:30]}")

                        progress_bar.progress((i + 1) / total)
                        time.sleep(0.3)
                        continue  # Saltar extracción de contenido

                # === FASE 2: EXTRACCIÓN DE CONTENIDO (solo si es relevante) ===
                with status_container:
                    if use_ai:
                        ai_name = "Gemini" if use_gemini else ("OpenAI" if use_openai else "Perplexity")
                        st.info(f"📰 [{i+1}/{total}] Extrayendo contenido con {ai_name}: {url_data['url'][:60]}...")
                    else:
                        st.info(f"🔄 [{i+1}/{total}] Scrapeando: {url_data['url'][:60]}...")

                # Extraer contenido
                if use_ai:
                    # Pasar auto_label si está usando Perplexity
                    if use_perplexity:
                        result = extractor.extract_article_content(url_data['url'], auto_label=auto_label)
                    elif use_openai:
                        # OpenAI usa Perplexity para extracción por ahora
                        # TODO: Implementar extractor nativo de OpenAI
                        temp_extractor = PerplexityExtractor()
                        result = temp_extractor.extract_article_content(url_data['url'], auto_label=False)
                        # Clasificar con OpenAI después
                        if result['success']:
                            classification = extractor.classify_exploitation(result['title'], result['content'])
                            if classification['success']:
                                result['exploitation'] = {
                                    'tipo': classification['exploitation_type'],
                                    'confianza': classification['confidence'],
                                    'justificacion': classification['justification'],
                                    'keywords_encontrados': classification.get('keywords', [])
                                }
                    else:
                        result = extractor.extract_article_content(url_data['url'])

                    if result['success']:
                        # Guardar con IA (incluye detección de duplicados)
                        if use_gemini:
                            article_id = extractor.save_article_to_db(
                                result,
                                conn,
                                selected_newspaper,
                                url_data['query'],
                                check_duplicates=True
                            )
                        else:
                            # Perplexity u OpenAI: guardar manualmente
                            article_id = save_perplexity_article(
                                result,
                                conn,
                                selected_newspaper,
                                url_data['query']
                            )

                        if article_id:
                            stats['guardados'] += 1
                            with status_container:
                                # Mensaje con o sin etiquetado
                                if (use_perplexity or use_openai) and 'exploitation' in result:
                                    exploitation_tipo = result['exploitation'].get('tipo', 'none')
                                    st.success(f"✅ [{i+1}/{total}] Guardado y etiquetado ({exploitation_tipo}): {result['title'][:40]}...")
                                else:
                                    st.success(f"✅ [{i+1}/{total}] Guardado: {result['title'][:50]}...")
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
                            st.error(f"❌ [{i+1}/{total}] Error: {result.get('error', 'Desconocido')[:40]}")
                else:
                    # Scraping tradicional (sin filtro)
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

            cursor.close()
            conn.close()
            st.session_state.scraping_active = False

            # === REPORTE FINAL DETALLADO ===
            with status_container:
                st.markdown("---")
                st.success(f"✅ **Proceso Completado!**")
                st.markdown("### 📊 Resumen de Extracción")

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("✅ Guardados", stats['guardados'], delta=None, delta_color="normal")
                with col2:
                    st.metric("⚠️ Ignorados", stats['ignorados'], delta=None)
                with col3:
                    st.metric("❌ Errores", stats['errores'], delta=None)

                if stats['duplicados'] > 0:
                    st.info(f"ℹ️ Duplicados detectados: {stats['duplicados']}")

                if stats['eliminados'] > 0:
                    st.warning(f"🗑️ Eliminados de BD: {stats['eliminados']}")

                # Porcentajes
                total_processed = sum(stats.values())
                if total_processed > 0:
                    st.markdown("### 📈 Estadísticas")
                    st.write(f"- **Tasa de éxito**: {(stats['guardados']/total_processed*100):.1f}%")
                    st.write(f"- **Tasa de rechazo**: {(stats['ignorados']/total_processed*100):.1f}%")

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
