"""
Página 17: Scraping de YouTube

Busca y procesa videos de YouTube sobre explotación digital.
Extrae transcripciones y metadata para análisis.
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.youtube_extractor import YouTubeExtractor
from modules.openai_classifier import OpenAIClassifier

load_dotenv()

st.set_page_config(
    page_title="YouTube Scraping",
    page_icon="🎥",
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


def get_youtube_stats():
    """Obtiene estadísticas de videos de YouTube"""
    conn = get_db_connection()
    cur = conn.cursor()

    stats = {}

    # Total videos
    cur.execute("SELECT COUNT(*) FROM youtube_videos")
    stats['total'] = cur.fetchone()[0]

    # Con transcripción
    cur.execute("SELECT COUNT(*) FROM youtube_videos WHERE transcript_available = TRUE")
    stats['con_transcript'] = cur.fetchone()[0]

    # Clasificados
    cur.execute("SELECT COUNT(*) FROM youtube_videos WHERE exploitation_type IS NOT NULL AND exploitation_type != ''")
    stats['clasificados'] = cur.fetchone()[0]

    cur.close()
    conn.close()

    return stats


def transcribe_selected_videos(video_ids: list, progress_callback=None):
    """
    Transcribe videos específicos por sus IDs

    Args:
        video_ids: Lista de video_ids a transcribir
        progress_callback: Callback para progreso

    Returns:
        Dict con resultado
    """
    try:
        from modules.whisper_transcriber import WhisperTranscriber

        # Obtener datos de videos seleccionados
        conn = get_db_connection()
        cur = conn.cursor()

        # Crear placeholders para IN clause
        placeholders = ','.join(['%s'] * len(video_ids))
        query = f"""
            SELECT video_id, url, title
            FROM youtube_videos
            WHERE video_id IN ({placeholders})
        """

        cur.execute(query, video_ids)
        videos = cur.fetchall()
        cur.close()
        conn.close()

        if not videos:
            return {'success': False, 'error': 'No se encontraron los videos seleccionados'}

        # Transcribir
        transcriber = WhisperTranscriber()
        classifier = OpenAIClassifier()

        success_count = 0
        error_count = 0

        for i, (video_id, url, title) in enumerate(videos, 1):
            try:
                if progress_callback:
                    progress_callback(i, len(videos))

                # Transcribir
                result = transcriber.transcribe_youtube_video(url)

                if not result['success']:
                    error_count += 1
                    continue

                transcript_text = result['transcript']
                transcript_lang = result['language']

                # Clasificar
                classification = classifier.classify_exploitation(title, transcript_text[:5000])

                if classification['success']:
                    exploitation_type = classification['exploitation_type']
                    exploitation_confidence = classification['confidence']
                    exploitation_justification = classification['justification']
                else:
                    exploitation_type = None
                    exploitation_confidence = None
                    exploitation_justification = None

                # Guardar
                conn = get_db_connection()
                cur = conn.cursor()

                cur.execute("""
                    UPDATE youtube_videos
                    SET transcript = %s,
                        transcript_language = %s,
                        transcript_available = TRUE,
                        exploitation_type = %s,
                        exploitation_confidence = %s,
                        exploitation_justification = %s,
                        exploitation_analyzed = TRUE,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE video_id = %s
                """, (
                    transcript_text,
                    transcript_lang,
                    exploitation_type,
                    exploitation_confidence,
                    exploitation_justification,
                    video_id
                ))

                conn.commit()
                cur.close()
                conn.close()

                success_count += 1

            except Exception as e:
                print(f"Error procesando {video_id}: {e}")
                error_count += 1
                continue

        return {
            'success': True,
            'processed': success_count,
            'errors': error_count,
            'total': len(videos)
        }

    except Exception as e:
        return {'success': False, 'error': str(e)}


def transcribe_pending_videos(limit=10, progress_callback=None, log_callback=None):
    """Transcribe videos pendientes usando Whisper"""

    def log(msg):
        """Helper para logging"""
        if log_callback:
            log_callback(msg)
        print(msg)

    try:
        log("🔍 Buscando videos pendientes...")

        # Obtener videos sin transcripción
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT video_id, url, title
            FROM youtube_videos
            WHERE transcript_available = FALSE OR transcript IS NULL
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))

        videos = cur.fetchall()
        cur.close()
        conn.close()

        if not videos:
            log("✅ No hay videos pendientes")
            return {'success': True, 'processed': 0, 'total': 0, 'message': 'No hay videos pendientes'}

        log(f"📋 Encontrados {len(videos)} videos pendientes")

        # Importar módulos
        log("📦 Importando módulos...")
        try:
            from modules.whisper_transcriber import WhisperTranscriber
            log("  ✅ WhisperTranscriber importado")
        except Exception as e:
            log(f"  ❌ Error importando WhisperTranscriber: {e}")
            return {'success': False, 'error': f'Error importando WhisperTranscriber: {e}'}

        try:
            transcriber = WhisperTranscriber()
            log("  ✅ Transcriber inicializado")
        except Exception as e:
            log(f"  ❌ Error inicializando transcriber: {e}")
            return {'success': False, 'error': f'Error inicializando transcriber: {e}'}

        try:
            classifier = OpenAIClassifier()
            log("  ✅ Classifier inicializado")
        except Exception as e:
            log(f"  ❌ Error inicializando classifier: {e}")
            return {'success': False, 'error': f'Error inicializando classifier: {e}'}

        success_count = 0
        error_count = 0

        for i, (video_id, url, title) in enumerate(videos, 1):
            try:
                log(f"\n[{i}/{len(videos)}] 📹 {title[:60]}...")

                if progress_callback:
                    progress_callback(i, len(videos))

                # Transcribir
                log(f"  ⏳ Descargando audio y transcribiendo...")
                result = transcriber.transcribe_youtube_video(url)

                if not result['success']:
                    log(f"  ❌ Error en transcripción: {result.get('error', 'Unknown')}")
                    error_count += 1
                    continue

                transcript_text = result['transcript']
                transcript_lang = result['language']
                log(f"  ✅ Transcripción: {len(transcript_text)} caracteres ({transcript_lang})")

                # Clasificar
                log(f"  ⏳ Clasificando con OpenAI...")
                classification = classifier.classify_exploitation(title, transcript_text[:5000])

                if classification['success']:
                    exploitation_type = classification['exploitation_type']
                    exploitation_confidence = classification['confidence']
                    exploitation_justification = classification['justification']
                    log(f"  ✅ Clasificado: {exploitation_type} ({exploitation_confidence:.2%})")
                else:
                    log(f"  ⚠️ No se pudo clasificar: {classification.get('error', 'Unknown')}")
                    exploitation_type = None
                    exploitation_confidence = None
                    exploitation_justification = None

                # Guardar
                log(f"  💾 Guardando en BD...")
                conn = get_db_connection()
                cur = conn.cursor()

                cur.execute("""
                    UPDATE youtube_videos
                    SET transcript = %s,
                        transcript_language = %s,
                        transcript_available = TRUE,
                        exploitation_type = %s,
                        exploitation_confidence = %s,
                        exploitation_justification = %s,
                        exploitation_analyzed = TRUE,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE video_id = %s
                """, (
                    transcript_text,
                    transcript_lang,
                    exploitation_type,
                    exploitation_confidence,
                    exploitation_justification,
                    video_id
                ))

                conn.commit()
                cur.close()
                conn.close()

                log(f"  ✅ Guardado correctamente")
                success_count += 1

            except Exception as e:
                log(f"  ❌ Error inesperado: {type(e).__name__}: {str(e)}")
                error_count += 1
                continue

        log(f"\n{'='*60}")
        log(f"✅ Completado: {success_count} éxitos, {error_count} errores")
        log(f"{'='*60}")

        return {
            'success': True,
            'processed': success_count,
            'errors': error_count,
            'total': len(videos)
        }

    except Exception as e:
        log(f"❌ Error fatal: {type(e).__name__}: {str(e)}")
        import traceback
        log(traceback.format_exc())
        return {'success': False, 'error': str(e)}


def save_video(video_data: dict, extract_transcript: bool = False, classify: bool = False):
    """
    Guarda video en BD con metadata básica

    Args:
        video_data: Dict con datos del video desde búsqueda
        extract_transcript: Si extraer transcripción (experimental)
        classify: Si clasificar con OpenAI (requiere transcripción)

    Returns:
        Dict con resultado
    """
    try:
        # Usar datos de búsqueda directamente (ya tenemos todo lo necesario)
        video_id = video_data['video_id']

        # Obtener transcripción si se solicita (EXPERIMENTAL - puede fallar)
        transcript_text = None
        transcript_lang = None
        transcript_available = False

        if extract_transcript:
            try:
                extractor = YouTubeExtractor()
                transcript_result = extractor.get_transcript(video_id)
                if transcript_result['success']:
                    transcript_text = transcript_result.get('transcript')
                    transcript_lang = transcript_result.get('language')
                    transcript_available = True
            except Exception as e:
                print(f"⚠️ No se pudo extraer transcripción: {e}")
                # Continuar guardando sin transcripción

        # Clasificar si se solicita Y tiene transcripción
        exploitation_type = None
        exploitation_confidence = None
        exploitation_justification = None
        exploitation_analyzed = False

        if classify and transcript_available and transcript_text:
            try:
                classifier = OpenAIClassifier()
                classification = classifier.classify_exploitation(
                    title=video_data['title'],
                    content=transcript_text[:5000]  # Limitar tokens
                )

                if classification['success']:
                    exploitation_type = classification['exploitation_type']
                    exploitation_confidence = classification['confidence']
                    exploitation_justification = classification['justification']
                    exploitation_analyzed = True

            except Exception as e:
                print(f"⚠️ Error al clasificar: {e}")

        # Guardar en BD con datos de búsqueda
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO youtube_videos (
                video_id,
                url,
                title,
                description,
                channel_id,
                channel_title,
                published_at,
                transcript,
                transcript_language,
                transcript_available,
                exploitation_type,
                exploitation_confidence,
                exploitation_justification,
                exploitation_analyzed
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s
            )
            ON CONFLICT (video_id) DO UPDATE
            SET
                transcript = EXCLUDED.transcript,
                transcript_available = EXCLUDED.transcript_available,
                exploitation_type = EXCLUDED.exploitation_type,
                exploitation_confidence = EXCLUDED.exploitation_confidence,
                exploitation_analyzed = EXCLUDED.exploitation_analyzed,
                updated_at = CURRENT_TIMESTAMP
        """, (
            video_data['video_id'],
            video_data['url'],
            video_data['title'],
            video_data.get('description', ''),
            video_data.get('channel_id', ''),
            video_data['channel_title'],
            video_data['published_at'],
            transcript_text,
            transcript_lang,
            transcript_available,
            exploitation_type,
            exploitation_confidence,
            exploitation_justification,
            exploitation_analyzed
        ))

        conn.commit()
        cur.close()
        conn.close()

        return {
            'success': True,
            'video_id': video_data['video_id'],
            'title': video_data['title'],
            'transcript_available': transcript_available,
            'classified': exploitation_analyzed,
            'exploitation_type': exploitation_type
        }

    except Exception as e:
        return {'success': False, 'error': str(e)}


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("🎥 YouTube Scraping")
st.markdown("Busca y analiza videos sobre explotación digital")
st.markdown("---")

# Estadísticas
stats = get_youtube_stats()

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Videos Guardados", stats['total'])

with col2:
    st.metric("Con Transcripción", stats['con_transcript'])

with col3:
    st.metric("Clasificados", stats['clasificados'])

st.markdown("---")

# Tabs
tab1, tab2, tab3 = st.tabs(["🔍 Buscar Videos", "📊 Videos Guardados", "📈 Análisis"])

# ══════════════════════════════════════════════════════════════
# TAB 1: BUSCAR VIDEOS
# ══════════════════════════════════════════════════════════════
with tab1:
    st.header("🔍 Buscar Videos en YouTube")

    # Inicializar session_state para videos
    if 'search_results' not in st.session_state:
        st.session_state.search_results = None
    if 'saved_videos' not in st.session_state:
        st.session_state.saved_videos = set()

    # Verificar API key
    youtube_key = os.getenv('YOUTUBE_API_KEY')

    if not youtube_key:
        st.error("⚠️ YouTube API Key no configurada")
        st.info("""
**Para configurar YouTube API:**

1. Ve a https://console.cloud.google.com/
2. Crea un proyecto
3. Habilita YouTube Data API v3
4. Crea una API Key
5. Agrégala al archivo .env:
   ```
   YOUTUBE_API_KEY=tu_api_key_aqui
   ```

Ver guía completa en: [CONFIGURACION_YOUTUBE_OPENAI.md](CONFIGURACION_YOUTUBE_OPENAI.md)
        """)
        st.stop()

    # Inicializar extractor
    try:
        extractor = YouTubeExtractor()
        st.success("✅ YouTube API conectada")
    except Exception as e:
        st.error(f"❌ Error al conectar con YouTube: {e}")
        st.stop()

    # Formulario de búsqueda
    col1, col2 = st.columns([3, 1])

    with col1:
        query = st.text_input(
            "Consulta de búsqueda:",
            placeholder="estafa piramidal Ecuador, apuestas online jóvenes, etc.",
            help="Busca videos relacionados con explotación digital"
        )

    with col2:
        max_results = st.number_input(
            "Videos a buscar:",
            min_value=1,
            max_value=250,
            value=10,
            help="Tope de 250 por búsqueda (WP-1 Tabla 2.2). Cada 50 videos consume "
                 "~100 unidades de la cuota diaria de YouTube API (10,000 unidades/día)."
        )

    col1, col2 = st.columns(2)

    with col1:
        min_duration = st.selectbox(
            "Duración mínima:",
            options=[
                ("Cualquiera", 0),
                ("Más de 4 minutos", 240),
                ("Más de 10 minutos", 600),
                ("Más de 20 minutos", 1200)
            ],
            index=3,
            format_func=lambda x: x[0]
        )[1]

    with col2:
        order = st.selectbox(
            "Ordenar por:",
            options=[
                ("Relevancia", "relevance"),
                ("Fecha", "date"),
                ("Vistas", "viewCount"),
                ("Rating", "rating")
            ],
            format_func=lambda x: x[0]
        )[1]

    # Botón de búsqueda
    if st.button("🔍 Buscar Videos", type="primary", use_container_width=True):
        if not query:
            st.warning("⚠️ Ingresa una consulta de búsqueda")
        else:
            with st.spinner(f"Buscando videos en YouTube..."):
                result = extractor.search_videos(
                    query=query,
                    max_results=max_results,
                    min_duration_seconds=min_duration,
                    order=order
                )

                if result['success']:
                    st.session_state.search_results = result['videos']
                    st.session_state.saved_videos = set()
                    st.success(f"✅ Encontrados {len(result['videos'])} videos")
                else:
                    st.error(f"❌ Error: {result['error']}")
                    st.session_state.search_results = None

    # Mostrar resultados guardados en session_state
    if st.session_state.search_results:
        videos = st.session_state.search_results

        st.markdown(f"**{len(videos)} videos encontrados**")

        for video in videos:
            video_id = video['video_id']
            is_saved = video_id in st.session_state.saved_videos

            with st.expander(
                f"{'✅ ' if is_saved else '📹 '}{video['title']}",
                expanded=False
            ):
                col1, col2 = st.columns([2, 1])

                with col1:
                    st.markdown(f"**Canal:** {video['channel_title']}")
                    st.markdown(f"**Publicado:** {video['published_at'][:10]}")
                    st.caption(video['description'][:200] + "...")

                with col2:
                    st.markdown(f"[▶️ Ver en YouTube]({video['url']})")

                    if is_saved:
                        st.success("✅ Ya guardado")
                    else:
                        if st.button(
                            "💾 Guardar Video",
                            key=f"save_{video_id}",
                            use_container_width=True
                        ):
                            with st.spinner("💾 Guardando video..."):
                                # Guardar sin transcripción (muy lento para UI)
                                save_result = save_video(video, extract_transcript=False, classify=False)

                                if save_result['success']:
                                    st.success(f"✅ Video guardado: **{save_result['title'][:50]}...**")
                                    st.info("💡 **Tip:** Usa el botón '🎙️ Transcribir Pendientes' en la pestaña 'Videos Guardados' para transcribir este video.")

                                    # Marcar como guardado
                                    st.session_state.saved_videos.add(video_id)

                                    # Recargar para actualizar UI
                                    st.rerun()
                                else:
                                    st.error(f"❌ Error: {save_result['error']}")
    elif st.session_state.search_results == []:
        st.info("No se encontraron videos con esos criterios")
    else:
        st.info("👆 Usa el formulario arriba para buscar videos")

# ══════════════════════════════════════════════════════════════
# TAB 2: VIDEOS GUARDADOS
# ══════════════════════════════════════════════════════════════
with tab2:
    st.header("📊 Videos Guardados")

    if stats['total'] == 0:
        st.info("📭 No hay videos guardados aún")
        st.markdown("Busca y guarda videos desde la pestaña **'🔍 Buscar Videos'**")
    else:
        # Selector de videos para transcribir
        pending_count = stats['total'] - stats['con_transcript']

        if pending_count > 0:
            st.subheader("🎙️ Transcribir Videos")

            # Obtener videos sin transcripción
            conn_pending = get_db_connection()
            query_pending = """
                SELECT video_id, title, channel_title, duration_seconds
                FROM youtube_videos
                WHERE transcript_available = FALSE OR transcript IS NULL
                ORDER BY created_at DESC
            """
            df_pending = pd.read_sql(query_pending, conn_pending)
            conn_pending.close()

            # Crear checkboxes para seleccionar
            st.markdown("**Selecciona videos a transcribir:**")

            selected_videos = []

            for idx, video in df_pending.iterrows():
                col1, col2 = st.columns([1, 5])

                with col1:
                    is_selected = st.checkbox(
                        "Seleccionar",
                        key=f"select_{video['video_id']}",
                        label_visibility="collapsed"
                    )

                with col2:
                    duration_min = int(video['duration_seconds']) // 60 if pd.notna(video['duration_seconds']) else 0
                    st.markdown(f"**{video['title']}** - {video['channel_title']} ({duration_min} min)")

                if is_selected:
                    selected_videos.append(video['video_id'])

            st.markdown("---")

            # Botón para transcribir seleccionados
            col1, col2, col3 = st.columns([2, 1, 2])

            with col2:
                if st.button(
                    f"🎙️ Transcribir ({len(selected_videos)})",
                    type="primary",
                    use_container_width=True,
                    disabled=len(selected_videos) == 0,
                    help=f"Transcribir {len(selected_videos)} video(s) seleccionado(s)"
                ):
                    if len(selected_videos) > 0:
                        # UI limpia con solo barra de progreso
                        progress_bar = st.progress(0)
                        status_text = st.empty()

                        def progress_callback(current, total):
                            """Actualizar progreso"""
                            progress = int((current / total) * 100)
                            progress_bar.progress(progress)

                            # Obtener título del video actual
                            current_video = df_pending[df_pending['video_id'] == selected_videos[current-1]]
                            if not current_video.empty:
                                title = current_video.iloc[0]['title']
                                status_text.text(f"⏳ Transcribiendo {current}/{total}: {title[:50]}...")

                        try:
                            # Modificar función para aceptar lista de video_ids
                            result = transcribe_selected_videos(
                                selected_videos,
                                progress_callback=progress_callback
                            )

                            if result.get('success'):
                                progress_bar.progress(100)
                                processed = result.get('processed', 0)
                                total = result.get('total', 0)
                                errors = result.get('errors', 0)

                                if processed > 0:
                                    st.success(f"✅ {processed}/{total} videos transcritos correctamente")
                                    if errors > 0:
                                        st.warning(f"⚠️ {errors} videos con errores")

                                    import time
                                    time.sleep(2)
                                    st.rerun()
                                else:
                                    st.error("⚠️ No se pudo transcribir ningún video")
                            else:
                                error_msg = result.get('error', 'Error desconocido')
                                st.error(f"❌ Error: {error_msg}")

                        except Exception as e:
                            st.error(f"❌ Error: {str(e)}")

            st.markdown("---")
        # Cargar videos
        conn = get_db_connection()

        query = """
            SELECT
                video_id,
                title,
                channel_title,
                views,
                likes,
                duration_seconds,
                published_at,
                transcript_available,
                transcript,
                transcript_language,
                manual_label,
                exploitation_type,
                exploitation_confidence,
                exploitation_justification
            FROM youtube_videos
            ORDER BY created_at DESC
            LIMIT 100
        """

        df = pd.read_sql(query, conn)
        conn.close()

        # Mostrar videos
        for _, video in df.iterrows():
            # Emoji según clasificación
            emoji = "🎥"
            if video['exploitation_type'] == 'investment_fraud':
                emoji = "💰"
            elif video['exploitation_type'] == 'online_loan':
                emoji = "💳"
            elif video['exploitation_type'] == 'gambling':
                emoji = "🎲"

            with st.expander(f"{emoji} {video['title']}", expanded=False):
                # Metadata básica
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.markdown(f"**Canal:** {video['channel_title']}")
                    st.markdown(f"**Publicado:** {str(video['published_at'])[:10]}")

                with col2:
                    if pd.notna(video['views']):
                        st.markdown(f"**Views:** {int(video['views']):,}")
                    if pd.notna(video['likes']):
                        st.markdown(f"**Likes:** {int(video['likes']):,}")

                with col3:
                    if pd.notna(video['duration_seconds']):
                        mins = int(video['duration_seconds']) // 60
                        st.markdown(f"**Duración:** {mins} min")

                    if video['transcript_available']:
                        st.success("✅ Transcripción")
                    else:
                        st.error("❌ Sin transcripción")

                st.markdown("---")

                # Análisis de clasificación
                if pd.notna(video['exploitation_type']) and video['exploitation_type']:
                    st.subheader("🤖 Análisis Automático")

                    col1, col2 = st.columns(2)

                    with col1:
                        # Traducir tipo
                        tipos = {
                            'investment_fraud': '💰 Fraude de Inversión',
                            'online_loan': '💳 Préstamo Online',
                            'gambling': '🎲 Apuestas',
                            'none': '✅ Ninguno'
                        }
                        tipo_texto = tipos.get(video['exploitation_type'], video['exploitation_type'])
                        st.metric("Tipo de Explotación", tipo_texto)

                    with col2:
                        if pd.notna(video['exploitation_confidence']):
                            confianza = float(video['exploitation_confidence'])
                            st.metric("Confianza", f"{confianza:.1%}")

                    # Justificación
                    if pd.notna(video['exploitation_justification']) and video['exploitation_justification']:
                        st.markdown("**Justificación:**")
                        st.info(video['exploitation_justification'])

                    st.markdown("---")

                # Transcripción
                if video['transcript_available'] and pd.notna(video['transcript']):
                    transcript_text = video['transcript']

                    st.subheader("📝 Transcripción")

                    # Estadísticas
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Caracteres", f"{len(transcript_text):,}")
                    with col2:
                        palabras = len(transcript_text.split())
                        st.metric("Palabras", f"{palabras:,}")

                    # Mostrar transcripción en expander
                    with st.expander("Ver transcripción completa", expanded=False):
                        st.text_area(
                            "Transcripción",
                            transcript_text,
                            height=300,
                            label_visibility="collapsed"
                        )

                # Link a YouTube
                st.markdown(f"[▶️ Ver en YouTube](https://youtube.com/watch?v={video['video_id']})")

# ══════════════════════════════════════════════════════════════
# TAB 3: ANÁLISIS
# ══════════════════════════════════════════════════════════════
with tab3:
    st.header("📈 Análisis de Transcripciones")

    # Verificar si hay videos con transcripción
    if stats['con_transcript'] == 0:
        st.info("📭 No hay videos con transcripción aún")
        st.markdown("Guarda videos y transcríbelos desde la pestaña **'📊 Videos Guardados'**")
    else:
        # Cargar videos con transcripción y clasificación
        conn = get_db_connection()

        query = """
            SELECT
                video_id,
                title,
                channel_title,
                transcript,
                exploitation_type,
                exploitation_confidence,
                LENGTH(transcript) as transcript_length
            FROM youtube_videos
            WHERE transcript_available = TRUE
              AND transcript IS NOT NULL
            ORDER BY created_at DESC
        """

        df_analysis = pd.read_sql(query, conn)
        conn.close()

        if df_analysis.empty:
            st.warning("No hay videos con transcripción disponibles")
        else:
            # Resumen general
            st.subheader("📊 Resumen General")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Videos Analizados", len(df_analysis))

            with col2:
                total_chars = df_analysis['transcript_length'].sum()
                st.metric("Total Caracteres", f"{total_chars:,}")

            with col3:
                avg_length = df_analysis['transcript_length'].mean()
                st.metric("Promedio Caracteres", f"{avg_length:,.0f}")

            with col4:
                classified = df_analysis['exploitation_type'].notna().sum()
                st.metric("Clasificados", classified)

            st.markdown("---")

            # Clasificación automática
            st.subheader("🤖 Clasificación Automática")

            # Conteo por tipo
            classification_counts = df_analysis['exploitation_type'].value_counts()

            if not classification_counts.empty:
                col1, col2 = st.columns(2)

                with col1:
                    # Gráfico de pastel
                    import plotly.express as px

                    tipos_es = {
                        'investment_fraud': 'Fraude de Inversión',
                        'online_loan': 'Préstamo Online',
                        'gambling': 'Apuestas',
                        'none': 'Ninguno'
                    }

                    df_plot = pd.DataFrame({
                        'Tipo': [tipos_es.get(k, k) for k in classification_counts.index],
                        'Cantidad': classification_counts.values
                    })

                    fig = px.pie(
                        df_plot,
                        values='Cantidad',
                        names='Tipo',
                        title='Distribución por Tipo de Explotación',
                        hole=0.4
                    )

                    st.plotly_chart(fig, use_container_width=True)

                with col2:
                    # Tabla de resumen
                    st.markdown("**Detalle por Categoría:**")

                    for tipo, count in classification_counts.items():
                        tipo_texto = tipos_es.get(tipo, tipo)
                        percentage = (count / len(df_analysis)) * 100

                        # Confianza promedio
                        avg_conf = df_analysis[df_analysis['exploitation_type'] == tipo]['exploitation_confidence'].mean()

                        if pd.notna(avg_conf):
                            st.metric(
                                tipo_texto,
                                f"{count} videos",
                                delta=f"{percentage:.1f}% | Conf: {avg_conf:.1%}"
                            )
                        else:
                            st.metric(tipo_texto, f"{count} videos", delta=f"{percentage:.1f}%")

                st.markdown("---")

                # Top videos por categoría
                st.subheader("📹 Videos por Categoría")

                # Filtro de categoría
                categorias_disponibles = ['Todos'] + [tipos_es.get(t, t) for t in classification_counts.index]

                selected_categoria = st.selectbox(
                    "Filtrar por categoría:",
                    categorias_disponibles
                )

                # Filtrar dataframe
                if selected_categoria != 'Todos':
                    # Mapeo inverso
                    tipo_en = [k for k, v in tipos_es.items() if v == selected_categoria][0]
                    df_filtered = df_analysis[df_analysis['exploitation_type'] == tipo_en]
                else:
                    df_filtered = df_analysis

                # Mostrar videos
                for _, video in df_filtered.iterrows():
                    with st.expander(f"📹 {video['title']}", expanded=False):
                        col1, col2 = st.columns(2)

                        with col1:
                            st.markdown(f"**Canal:** {video['channel_title']}")
                            tipo_texto = tipos_es.get(video['exploitation_type'], video['exploitation_type'])
                            st.markdown(f"**Clasificación:** {tipo_texto}")

                        with col2:
                            if pd.notna(video['exploitation_confidence']):
                                conf = float(video['exploitation_confidence'])
                                st.metric("Confianza", f"{conf:.1%}")

                            chars = int(video['transcript_length'])
                            palabras = chars // 5  # Aproximación
                            st.markdown(f"**Transcripción:** {chars:,} chars (~{palabras:,} palabras)")

                        st.markdown(f"[▶️ Ver en YouTube](https://youtube.com/watch?v={video['video_id']})")

            else:
                st.info("No hay videos clasificados aún")

st.markdown("---")
