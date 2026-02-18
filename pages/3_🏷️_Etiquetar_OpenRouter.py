"""
Página 3: Etiquetar Exploitation con OpenRouter (3 modelos gratuitos)
"""

import streamlit as st
import psycopg2
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.openrouter_extractor import OpenRouterExtractor

load_dotenv()

st.set_page_config(
    page_title="Etiquetar con OpenRouter",
    page_icon="🏷️",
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


@st.cache_data(ttl=60)
def get_pending_counts():
    """Obtiene contadores REALES de artículos pendientes por modelo"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Total artículos con contenido
    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL")
    total = cursor.fetchone()[0]

    # Pendientes por modelo
    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL AND exploitation_xiaomi_analyzed = FALSE")
    xiaomi_pending = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL AND exploitation_nvidia_analyzed = FALSE")
    nvidia_pending = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL AND exploitation_allen_analyzed = FALSE")
    mistral_pending = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return {
        'total': total,
        'xiaomi': xiaomi_pending,
        'nvidia': nvidia_pending,
        'mistral': mistral_pending
    }


@st.cache_data(ttl=60)
def load_articles(filter_analyzed=False, model='all', limit=500):
    """Carga artículos con contenido"""
    conn = get_db_connection()

    # Construir WHERE según filtro
    where_clauses = ["a.content IS NOT NULL"]

    if filter_analyzed:
        if model == 'xiaomi':
            where_clauses.append("a.exploitation_xiaomi_analyzed = FALSE")
        elif model == 'nvidia':
            where_clauses.append("a.exploitation_nvidia_analyzed = FALSE")
        elif model == 'mistral':
            where_clauses.append("a.exploitation_allen_analyzed = FALSE")  # Usamos la misma columna
        elif model == 'all':
            where_clauses.append("""
                (a.exploitation_xiaomi_analyzed = FALSE
                 OR a.exploitation_nvidia_analyzed = FALSE
                 OR a.exploitation_allen_analyzed = FALSE)
            """)

    where_sql = " AND ".join(where_clauses)

    query = f"""
        SELECT
            a.id,
            a.newspaper,
            a.title,
            a.content,
            a.word_count,
            a.exploitation_xiaomi_analyzed,
            a.exploitation_nvidia_analyzed,
            a.exploitation_allen_analyzed
        FROM articles a
        WHERE {where_sql}
        ORDER BY a.date_scraped DESC
        LIMIT {limit}
    """

    import pandas as pd
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def save_analysis(article_id, model_name, result):
    """Guarda el análisis en la BD"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(f"""
            UPDATE articles
            SET
                exploitation_{model_name}_type = %s,
                exploitation_{model_name}_confidence = %s,
                exploitation_{model_name}_analyzed = TRUE,
                exploitation_{model_name}_justification = %s,
                exploitation_{model_name}_keywords = %s,
                exploitation_{model_name}_analyzed_at = %s
            WHERE id = %s
        """, (
            result['exploitation_type'],
            result['confidence'],
            result['justification'],
            result['keywords'],
            datetime.now(),
            article_id
        ))

        conn.commit()
        return True
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


# Título
st.title("🏷️ Etiquetar Exploitation con OpenRouter")
st.markdown("Etiqueta artículos usando los 3 modelos gratuitos de OpenRouter")
st.markdown("---")

# Verificar API key
if not os.getenv('OPENROUTER_API_KEY'):
    st.error("⚠️ OPENROUTER_API_KEY no encontrada en .env")
    st.info("Agrega tu API key de OpenRouter al archivo .env")
    st.stop()

# Inicializar extractor
try:
    extractor = OpenRouterExtractor()
except Exception as e:
    st.error(f"Error inicializando OpenRouter: {e}")
    st.stop()

# Filtros
st.sidebar.header("⚙️ Configuración")

filter_type = st.sidebar.radio(
    "Mostrar:",
    ["Solo pendientes", "Todos los artículos"]
)

model_filter = st.sidebar.selectbox(
    "Filtrar por modelo pendiente:",
    ["all", "xiaomi", "nvidia", "mistral"],
    format_func=lambda x: {
        'all': 'Cualquier modelo',
        'xiaomi': 'Xiaomi MiMo',
        'nvidia': 'Nvidia Nemotron',
        'mistral': 'Mistral Devstral'
    }[x]
)

# Límite de artículos a cargar
limit = st.sidebar.slider(
    "Artículos a cargar:",
    min_value=50,
    max_value=1000,
    value=500,
    step=50,
    help="Más artículos = más lento pero puedes procesar más en lote"
)

# Cargar artículos
filter_analyzed = (filter_type == "Solo pendientes")
df = load_articles(filter_analyzed, model_filter, limit)

if df.empty:
    st.info("📭 No hay artículos para etiquetar con los filtros seleccionados")
    st.stop()

# Obtener contadores REALES de toda la BD
counts = get_pending_counts()

# Métricas REALES
st.subheader("📊 Estado Global (toda la BD)")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total con Contenido", counts['total'])

with col2:
    st.metric("🟡 Xiaomi Pendientes", counts['xiaomi'])

with col3:
    st.metric("🟢 Nvidia Pendientes", counts['nvidia'])

with col4:
    st.metric("🔴 Mistral Pendientes", counts['mistral'])

# Mostrar cuántos se cargaron vs el total
st.info(f"📄 Se cargaron **{len(df)}** artículos de **{counts['total']}** totales (ajusta el límite en la barra lateral si necesitas más)")

st.markdown("---")

# ============================================
# ETIQUETADO MASIVO
# ============================================

st.header("🚀 Etiquetado Masivo")
st.markdown("Selecciona múltiples artículos y modelos para etiquetar en lote")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Modelos a usar:**")
    use_xiaomi = st.checkbox("🟡 Xiaomi MiMo", value=True, key="use_xiaomi")
    use_nvidia = st.checkbox("🟢 Nvidia Nemotron", value=True, key="use_nvidia")
    use_mistral = st.checkbox("🔴 Mistral Devstral", value=True, key="use_mistral")

with col2:
    st.markdown("**Cantidad de artículos:**")
    batch_size = st.number_input(
        "Cuántos artículos etiquetar:",
        min_value=1,
        max_value=min(50, len(df)),
        value=min(10, len(df)),
        help="Máximo 50 artículos por lote"
    )

with col3:
    st.markdown("**Delay entre peticiones:**")
    delay_seconds = st.slider(
        "Segundos de espera:",
        min_value=0.5,
        max_value=5.0,
        value=1.0,
        step=0.5,
        help="Tiempo entre cada petición para evitar rate limiting"
    )

# Seleccionar modelos
selected_models = []
if use_xiaomi:
    selected_models.append('xiaomi')
if use_nvidia:
    selected_models.append('nvidia')
if use_mistral:
    selected_models.append('mistral')

if not selected_models:
    st.warning("⚠️ Selecciona al menos un modelo")
    st.stop()

# Filtrar artículos que necesiten al menos UNO de los modelos seleccionados
def needs_any_model(row, models):
    """Retorna True si el artículo necesita al menos uno de los modelos"""
    for model in models:
        if model == 'xiaomi' and not row['exploitation_xiaomi_analyzed']:
            return True
        if model == 'nvidia' and not row['exploitation_nvidia_analyzed']:
            return True
        if model == 'mistral' and not row['exploitation_allen_analyzed']:
            return True
    return False

# Filtrar usando OR (al menos uno pendiente)
mask = df.apply(lambda row: needs_any_model(row, selected_models), axis=1)
pendientes_por_modelo = df[mask]

articles_to_process = pendientes_por_modelo.head(batch_size)

if len(articles_to_process) == 0:
    st.info("✅ No hay artículos pendientes para los modelos seleccionados")
    st.stop()

# Contar cuántos análisis se harán realmente
total_analyses = 0
for idx, row in articles_to_process.iterrows():
    for model in selected_models:
        if model == 'xiaomi' and not row['exploitation_xiaomi_analyzed']:
            total_analyses += 1
        elif model == 'nvidia' and not row['exploitation_nvidia_analyzed']:
            total_analyses += 1
        elif model == 'mistral' and not row['exploitation_allen_analyzed']:
            total_analyses += 1

# Mostrar resumen
st.info(f"""
📊 **Resumen del lote:**
- Artículos a procesar: **{len(articles_to_process)}**
- Modelos seleccionados: **{', '.join(selected_models).upper()}**
- Total de análisis a realizar: **{total_analyses}** (solo los pendientes)
- Tiempo estimado: **~{total_analyses * delay_seconds / 60:.1f} minutos**
""")

# Botón para iniciar
if st.button("🚀 Iniciar Etiquetado Masivo", type="primary", use_container_width=True):
    st.session_state.processing_batch = True
    st.rerun()

# Procesamiento
if 'processing_batch' in st.session_state and st.session_state.processing_batch:
    import time

    st.markdown("---")
    st.header("🔄 Procesando...")

    progress_bar = st.progress(0)
    status_text = st.empty()
    results_container = st.container()

    success_count = 0
    error_count = 0
    skipped_count = 0
    current_operation = 0

    for idx, row in articles_to_process.iterrows():
        for model in selected_models:
            # Verificar si ya está analizado
            if model == 'xiaomi' and row['exploitation_xiaomi_analyzed']:
                skipped_count += 1
                continue
            if model == 'nvidia' and row['exploitation_nvidia_analyzed']:
                skipped_count += 1
                continue
            if model == 'mistral' and row['exploitation_allen_analyzed']:
                skipped_count += 1
                continue

            current_operation += 1
            status_text.markdown(f"**[{current_operation}/{total_analyses}]** Analizando con **{model.upper()}**: {row['title'][:60]}...")

            try:
                result = extractor.analyze_exploitation(
                    row['title'],
                    row['content'],
                    model
                )

                if result['success']:
                    # Guardar usando el nombre correcto de modelo para la BD
                    model_name = 'allen' if model == 'mistral' else model

                    if save_analysis(row['id'], model_name, result):
                        with results_container:
                            st.success(f"✅ [{current_operation}/{total_analyses}] {model.upper()}: {row['title'][:60]} → {result['exploitation_type']}")
                        success_count += 1
                    else:
                        with results_container:
                            st.error(f"❌ Error guardando {model.upper()}: {row['title'][:60]}")
                        error_count += 1
                else:
                    with results_container:
                        st.error(f"❌ {model.upper()} falló: {row['title'][:60]}")
                        st.caption(f"Error: {result.get('error', 'Desconocido')}")
                    error_count += 1

            except Exception as e:
                with results_container:
                    st.error(f"❌ Excepción en {model.upper()}: {row['title'][:60]}")
                    st.caption(f"Error: {str(e)}")
                error_count += 1

            # Actualizar progreso
            progress_bar.progress(current_operation / total_analyses)

            # Delay entre peticiones
            if current_operation < total_analyses:
                time.sleep(delay_seconds)

    # Resumen final
    st.markdown("---")
    st.header("✅ Procesamiento Completado")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("✅ Exitosos", success_count)
    with col2:
        st.metric("❌ Errores", error_count)
    with col3:
        st.metric("⏭️ Omitidos", skipped_count)
    with col4:
        success_rate = (success_count / total_analyses * 100) if total_analyses > 0 else 0
        st.metric("📊 Tasa de éxito", f"{success_rate:.1f}%")

    # Limpiar estado
    st.session_state.processing_batch = False
    st.cache_data.clear()

    if st.button("🔄 Recargar página"):
        st.rerun()

st.markdown("---")

# ============================================
# ETIQUETADO INDIVIDUAL
# ============================================

st.header("📰 Etiquetado Individual")
st.markdown("Selecciona un artículo para etiquetar individualmente")

article_options = {
    f"{row['id']}: {row['title'][:80]}... ({row['newspaper']})": row['id']
    for _, row in df.iterrows()
}

selected_display = st.selectbox(
    "Artículo:",
    options=list(article_options.keys())
)

if selected_display:
    article_id = article_options[selected_display]
    article_data = df[df['id'] == article_id].iloc[0]

    # Mostrar artículo
    st.markdown("---")
    st.subheader("📄 Artículo Seleccionado")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown(f"**Título:** {article_data['title']}")
        st.markdown(f"**Periódico:** {article_data['newspaper']}")
        st.markdown(f"**Palabras:** {article_data['word_count']}")

    with col2:
        st.markdown("**Estado de Análisis:**")
        st.write(f"🤖 Xiaomi: {'✅ Analizado' if article_data['exploitation_xiaomi_analyzed'] else '⏳ Pendiente'}")
        st.write(f"🤖 Nvidia: {'✅ Analizado' if article_data['exploitation_nvidia_analyzed'] else '⏳ Pendiente'}")
        st.write(f"🤖 Mistral: {'✅ Analizado' if article_data['exploitation_allen_analyzed'] else '⏳ Pendiente'}")

    # Contenido en expander
    with st.expander("📖 Ver contenido completo"):
        st.text(article_data['content'][:2000] + "...")

    st.markdown("---")

    # Botones de etiquetado
    st.subheader("🏷️ Etiquetar con Modelos")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button("🤖 Etiquetar con Xiaomi", use_container_width=True, disabled=article_data['exploitation_xiaomi_analyzed']):
            with st.spinner("Analizando con Xiaomi..."):
                result = extractor.analyze_exploitation(
                    article_data['title'],
                    article_data['content'],
                    'xiaomi'
                )

                if result['success']:
                    if save_analysis(article_id, 'xiaomi', result):
                        st.success(f"✅ Xiaomi: {result['exploitation_type']} ({result['confidence']})")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error("Error guardando análisis")
                else:
                    st.error(f"Error: {result['error']}")

    with col2:
        if st.button("🤖 Etiquetar con Nvidia", use_container_width=True, disabled=article_data['exploitation_nvidia_analyzed']):
            with st.spinner("Analizando con Nvidia..."):
                result = extractor.analyze_exploitation(
                    article_data['title'],
                    article_data['content'],
                    'nvidia'
                )

                if result['success']:
                    if save_analysis(article_id, 'nvidia', result):
                        st.success(f"✅ Nvidia: {result['exploitation_type']} ({result['confidence']})")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error("Error guardando análisis")
                else:
                    st.error(f"❌ Nvidia Error: {result['error']}")
                    if 'raw_response' in result:
                        with st.expander("🔍 Ver respuesta cruda (debug)"):
                            st.code(result['raw_response'], language='text')

    with col3:
        if st.button("🤖 Etiquetar con Mistral", use_container_width=True, disabled=article_data['exploitation_allen_analyzed']):
            with st.spinner("Analizando con Mistral..."):
                result = extractor.analyze_exploitation(
                    article_data['title'],
                    article_data['content'],
                    'mistral'
                )

                if result['success']:
                    if save_analysis(article_id, 'allen', result):  # Usamos la columna allen
                        st.success(f"✅ Mistral: {result['exploitation_type']} ({result['confidence']})")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error("Error guardando análisis")
                else:
                    st.error(f"❌ Mistral Error: {result['error']}")
                    if 'raw_response' in result:
                        with st.expander("🔍 Ver respuesta cruda (debug)"):
                            st.code(result['raw_response'], language='text')

    with col4:
        pendientes = []
        if not article_data['exploitation_xiaomi_analyzed']:
            pendientes.append('xiaomi')
        if not article_data['exploitation_nvidia_analyzed']:
            pendientes.append('nvidia')
        if not article_data['exploitation_allen_analyzed']:
            pendientes.append('mistral')

        if st.button("🚀 Etiquetar con TODOS", use_container_width=True, disabled=len(pendientes)==0):
            progress_bar = st.progress(0)
            status_text = st.empty()

            total = len(pendientes)
            for i, model in enumerate(pendientes):
                status_text.text(f"Analizando con {model.upper()}...")
                progress_bar.progress((i + 1) / total)

                result = extractor.analyze_exploitation(
                    article_data['title'],
                    article_data['content'],
                    model
                )

                if result['success']:
                    save_analysis(article_id, model, result)

            st.cache_data.clear()
            st.success("✅ Todos los modelos completados!")
            st.rerun()

st.markdown("---")
st.caption("💡 Los modelos son gratuitos: Xiaomi MiMo, Nvidia Nemotron, Mistral Devstral")
