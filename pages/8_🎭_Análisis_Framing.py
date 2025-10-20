"""
Página 8: Análisis de Framing
Permite analizar y visualizar el framing de artículos usando el modelo entrenado
"""
import streamlit as st
import psycopg2
import os
from dotenv import load_dotenv
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Agregar path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.framing_analyzer import FramingAnalyzer

load_dotenv()

st.set_page_config(
    page_title="Análisis Framing",
    page_icon="🎭",
    layout="wide"
)

# Función para conectar a la base de datos
@st.cache_resource
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST'),
        port=os.getenv('POSTGRES_PORT'),
        database=os.getenv('POSTGRES_DB'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD')
    )

@st.cache_resource
def load_framing_model(model_path):
    """Carga el modelo de framing (con cache)"""
    if not os.path.exists(model_path):
        return None
    return FramingAnalyzer(model_path=model_path)

def get_articles_for_analysis(conn, newspaper=None, limit=1000):
    """Obtiene artículos para análisis"""
    cursor = conn.cursor()

    query = """
        SELECT id, newspaper, title, content, date_published, word_count,
               frame, frame_confidence, frame_analyzed
        FROM articles
        WHERE content IS NOT NULL
        AND LENGTH(content) > 100
    """

    if newspaper and newspaper != 'Todos':
        query += " AND newspaper = %s"
        query += " ORDER BY date_scraped DESC LIMIT %s"
        cursor.execute(query, (newspaper, limit))
    else:
        query += " ORDER BY date_scraped DESC LIMIT %s"
        cursor.execute(query, (limit,))

    results = cursor.fetchall()
    cursor.close()

    return results

def save_framing_analysis(conn, article_id, frame, confidence):
    """Guarda resultado de análisis de framing"""
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE articles
            SET frame = %s,
                frame_confidence = %s,
                frame_analyzed = TRUE
            WHERE id = %s
        """, (frame, confidence, article_id))

        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        return False

def get_framing_stats(conn):
    """Obtiene estadísticas de framing"""
    cursor = conn.cursor()

    # Total artículos
    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL")
    total = cursor.fetchone()[0]

    # Analizados
    cursor.execute("SELECT COUNT(*) FROM articles WHERE frame_analyzed = TRUE")
    analyzed = cursor.fetchone()[0]

    # Por frame
    cursor.execute("""
        SELECT frame, COUNT(*) as count
        FROM articles
        WHERE frame_analyzed = TRUE
        GROUP BY frame
        ORDER BY count DESC
    """)
    by_frame = dict(cursor.fetchall())

    # Por periódico
    cursor.execute("""
        SELECT newspaper, frame, COUNT(*) as count
        FROM articles
        WHERE frame_analyzed = TRUE
        GROUP BY newspaper, frame
        ORDER BY newspaper, count DESC
    """)
    by_newspaper_frame = cursor.fetchall()

    cursor.close()

    return {
        'total': total,
        'analyzed': analyzed,
        'by_frame': by_frame,
        'by_newspaper_frame': by_newspaper_frame
    }

def get_newspapers(conn):
    """Obtiene lista de periódicos"""
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT newspaper FROM articles ORDER BY newspaper")
    newspapers = [row[0] for row in cursor.fetchall()]
    cursor.close()
    return newspapers

# =====================
# INTERFAZ PRINCIPAL
# =====================

st.title("🎭 Análisis de Framing")

st.markdown("""
Esta página permite analizar el framing de artículos usando el modelo entrenado
y visualizar los resultados de forma comparativa entre periódicos.
""")

# Conectar a base de datos
try:
    conn = get_db_connection()
except Exception as e:
    st.error(f"❌ Error al conectar con la base de datos: {e}")
    st.stop()

# Configuración del modelo
model_path = "models/framing_classifier"

# Pestañas
tab1, tab2, tab3 = st.tabs(["🔬 Analizar Artículos", "📊 Visualizaciones", "🔍 Explorar Artículos"])

# =====================
# TAB 1: ANALIZAR
# =====================

with tab1:
    st.subheader("Analizar Framing de Artículos")

    # Verificar si existe modelo
    if not os.path.exists(os.path.join(model_path, 'config.json')):
        st.error(f"""
        ❌ No se encontró un modelo entrenado en `{model_path}`

        **Pasos para resolver:**
        1. Ve a la página **"🏷️ Etiquetar Framing"** y etiqueta al menos 100 artículos
        2. Ve a la página **"🤖 Entrenar Framing"** y entrena el modelo
        3. Regresa aquí para analizar artículos
        """)
        st.stop()

    # Cargar modelo
    with st.spinner("Cargando modelo de framing..."):
        analyzer = load_framing_model(model_path)

        if analyzer is None:
            st.error("Error al cargar el modelo")
            st.stop()

        st.success("✅ Modelo cargado exitosamente")

    # Obtener estadísticas
    stats = get_framing_stats(conn)

    # Validar que haya artículos
    if stats['total'] == 0:
        st.warning("""
        ⚠️ No hay artículos en la base de datos todavía.

        **Pasos para comenzar:**
        1. Ve a la página **"🔍 Buscar URLs"** para encontrar artículos
        2. Ve a la página **"📰 Web Scraping"** para scrapear los artículos
        3. Etiqueta artículos en **"🏷️ Etiquetar Framing"**
        4. Entrena el modelo en **"🤖 Entrenar Framing"**
        5. Regresa aquí para analizar artículos
        """)
        st.stop()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Artículos", stats['total'])
    with col2:
        st.metric("Analizados", stats['analyzed'])
    with col3:
        progress = (stats['analyzed'] / stats['total'] * 100) if stats['total'] > 0 else 0
        st.metric("Progreso", f"{progress:.1f}%")

    st.divider()

    # Filtros
    col1, col2 = st.columns([2, 1])

    with col1:
        newspapers = ['Todos'] + get_newspapers(conn)
        selected_newspaper = st.selectbox("Periódico a analizar", newspapers)

    with col2:
        max_articles = st.number_input(
            "Máximo de artículos a procesar",
            min_value=10,
            max_value=1000,
            value=100,
            step=10
        )

    # Opción de re-analizar
    reanalyze = st.checkbox("Re-analizar artículos ya procesados", value=False)

    # Cargar artículos
    articles = get_articles_for_analysis(
        conn,
        newspaper=selected_newspaper if selected_newspaper != 'Todos' else None,
        limit=max_articles
    )

    # Filtrar según opción de re-analizar
    if not reanalyze:
        articles = [a for a in articles if not a[8]]  # frame_analyzed = False

    st.info(f"📰 Encontrados {len(articles)} artículos para analizar")

    # Botón de análisis
    if st.button("🚀 Analizar Framing", type="primary", disabled=len(articles) == 0):

        progress_bar = st.progress(0)
        status_text = st.empty()

        success_count = 0
        error_count = 0

        # Procesar en batches
        batch_size = 8

        for i in range(0, len(articles), batch_size):
            batch = articles[i:i+batch_size]

            # Extraer datos del batch
            batch_ids = [a[0] for a in batch]
            batch_titles = [a[2] or "" for a in batch]
            batch_contents = [a[3] for a in batch]

            try:
                # Predecir batch
                predictions = analyzer.predict_batch(batch_contents, batch_titles)

                # Guardar resultados
                for article_id, pred in zip(batch_ids, predictions):
                    if save_framing_analysis(conn, article_id, pred['frame'], pred['confidence']):
                        success_count += 1
                    else:
                        error_count += 1

            except Exception as e:
                st.error(f"Error en batch {i}-{i+batch_size}: {e}")
                error_count += len(batch)

            # Actualizar progreso
            progress = min((i + batch_size) / len(articles), 1.0)
            progress_bar.progress(progress)
            status_text.text(f"Procesados {min(i+batch_size, len(articles))} de {len(articles)} artículos...")

        progress_bar.progress(1.0)
        status_text.text("✅ Análisis completado")

        st.success(f"""
        🎉 Análisis completado
        - ✅ Exitosos: {success_count}
        - ❌ Errores: {error_count}
        """)

        # Mostrar resumen visual de resultados
        st.markdown("---")
        st.markdown("### 📊 Resumen de Resultados del Análisis")

        # Obtener estadísticas actualizadas
        updated_stats = get_framing_stats(conn)

        if updated_stats['by_frame']:
            col1, col2 = st.columns(2)

            with col1:
                # Tabla de resumen
                st.markdown("#### Distribución de Frames:")
                df_summary = pd.DataFrame([
                    {'Frame': frame, 'Cantidad': count}
                    for frame, count in updated_stats['by_frame'].items()
                ])
                st.dataframe(df_summary, use_container_width=True, hide_index=True)

            with col2:
                # Gráfico de pie
                fig = px.pie(
                    df_summary,
                    values='Cantidad',
                    names='Frame',
                    title="Distribución de Frames",
                    color='Frame',
                    color_discrete_map={
                        'victimization': '#FF6B6B',
                        'responsibility': '#4ECDC4',
                        'both': '#9D84B7',
                        'none': '#95A5A6'
                    }
                )
                st.plotly_chart(fig, use_container_width=True)

        st.info("💡 **Para ver análisis detallados y comparaciones por periódico, ve al tab '📊 Visualizaciones' arriba**")

        # Refrescar estadísticas
        # st.rerun()  # Comentado para que se vea el resumen

# =====================
# TAB 2: VISUALIZACIONES
# =====================

with tab2:
    st.subheader("Visualizaciones de Framing")

    # Obtener estadísticas actualizadas
    stats = get_framing_stats(conn)

    if stats['analyzed'] == 0:
        st.info("ℹ️ No hay artículos analizados todavía. Ve a la pestaña 'Analizar Artículos' primero.")
    else:
        # Distribución general de frames
        st.markdown("### 📊 Distribución General de Frames")

        if stats['by_frame']:
            df_frames = pd.DataFrame([
                {'Frame': frame, 'Cantidad': count}
                for frame, count in stats['by_frame'].items()
            ])

            col1, col2 = st.columns(2)

            with col1:
                fig = px.pie(
                    df_frames,
                    values='Cantidad',
                    names='Frame',
                    title="Distribución de Frames",
                    color='Frame',
                    color_discrete_map={
                        'victimization': '#FF6B6B',
                        'responsibility': '#4ECDC4',
                        'both': '#9D84B7',
                        'none': '#95A5A6'
                    }
                )
                st.plotly_chart(fig, use_container_width=True)

            with col2:
                fig = px.bar(
                    df_frames,
                    x='Frame',
                    y='Cantidad',
                    color='Frame',
                    title="Cantidad por Frame",
                    color_discrete_map={
                        'victimization': '#FF6B6B',
                        'responsibility': '#4ECDC4',
                        'both': '#9D84B7',
                        'none': '#95A5A6'
                    }
                )
                st.plotly_chart(fig, use_container_width=True)

        # Distribución por periódico
        st.markdown("### 📰 Distribución por Periódico")

        if stats['by_newspaper_frame']:
            df_newspaper_frame = pd.DataFrame(
                stats['by_newspaper_frame'],
                columns=['Periódico', 'Frame', 'Cantidad']
            )

            # Gráfico de barras apiladas
            fig = px.bar(
                df_newspaper_frame,
                x='Periódico',
                y='Cantidad',
                color='Frame',
                title="Distribución de Frames por Periódico",
                barmode='stack',
                color_discrete_map={
                    'victimization': '#FF6B6B',
                    'responsibility': '#4ECDC4',
                    'both': '#9D84B7',
                    'none': '#95A5A6'
                }
            )

            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

            # Calcular porcentajes manualmente
            df_percent = df_newspaper_frame.copy()
            totals = df_percent.groupby('Periódico')['Cantidad'].transform('sum')
            df_percent['Porcentaje'] = (df_percent['Cantidad'] / totals * 100).round(2)

            # Gráfico normalizado (porcentajes)
            fig_norm = px.bar(
                df_percent,
                x='Periódico',
                y='Porcentaje',
                color='Frame',
                title="Proporción de Frames por Periódico (%)",
                barmode='stack',
                text='Porcentaje',
                color_discrete_map={
                    'victimization': '#FF6B6B',
                    'responsibility': '#4ECDC4',
                    'both': '#9D84B7',
                    'none': '#95A5A6'
                }
            )

            fig_norm.update_traces(texttemplate='%{text:.1f}%', textposition='inside')
            fig_norm.update_layout(
                xaxis_tickangle=-45,
                yaxis_title="Porcentaje (%)"
            )
            st.plotly_chart(fig_norm, use_container_width=True)

        # Tabla resumen
        st.markdown("### 📋 Resumen por Periódico")

        # Crear pivot table
        if stats['by_newspaper_frame']:
            pivot_df = df_newspaper_frame.pivot(
                index='Periódico',
                columns='Frame',
                values='Cantidad'
            ).fillna(0)

            # Agregar total y porcentajes
            pivot_df['Total'] = pivot_df.sum(axis=1)

            # Ordenar por total
            pivot_df = pivot_df.sort_values('Total', ascending=False)

            st.dataframe(
                pivot_df.style.format("{:.0f}").background_gradient(cmap='Blues'),
                use_container_width=True
            )

# =====================
# TAB 3: EXPLORAR
# =====================

with tab3:
    st.subheader("Explorar Artículos por Framing")

    # Filtros
    col1, col2 = st.columns(2)

    with col1:
        frame_filter = st.selectbox(
            "Filtrar por Frame",
            options=['Todos', 'victimization', 'responsibility', 'both', 'none']
        )

    with col2:
        newspaper_filter = st.selectbox(
            "Filtrar por Periódico",
            options=['Todos'] + get_newspapers(conn),
            key='explore_newspaper'
        )

    # Cargar artículos analizados
    cursor = conn.cursor()

    query = """
        SELECT id, newspaper, title, content, frame, frame_confidence, date_published
        FROM articles
        WHERE frame_analyzed = TRUE
    """

    conditions = []
    params = []

    if frame_filter != 'Todos':
        conditions.append("frame = %s")
        params.append(frame_filter)

    if newspaper_filter != 'Todos':
        conditions.append("newspaper = %s")
        params.append(newspaper_filter)

    if conditions:
        query += " AND " + " AND ".join(conditions)

    query += " ORDER BY frame_confidence DESC LIMIT 100"

    cursor.execute(query, params)
    results = cursor.fetchall()
    cursor.close()

    st.info(f"📰 Encontrados {len(results)} artículos")

    # Mostrar artículos
    for idx, article in enumerate(results):
        article_id, newspaper, title, content, frame, confidence, date_pub = article

        # Color según frame
        frame_colors = {
            'victimization': '🔴',
            'responsibility': '🔵',
            'both': '🟣',
            'none': '⚪'
        }

        emoji = frame_colors.get(frame, '⚪')

        with st.expander(f"{emoji} [{newspaper}] {title[:100]}..."):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.write(f"**Frame:** {frame}")
            with col2:
                st.write(f"**Confianza:** {confidence:.3f}")
            with col3:
                st.write(f"**Fecha:** {date_pub}")

            st.markdown("**Contenido (preview):**")
            st.write(content[:1000] + "..." if len(content) > 1000 else content)

st.divider()

# Información adicional
st.markdown("""
### 📖 Interpretación de Frames

- **🔴 Victimización**: Artículos que enfatizan el sufrimiento, la injusticia y aspectos emocionales
- **🔵 Responsabilidad**: Artículos que enfatizan causas, responsables, soluciones y accountability
- **🟣 Ambos**: Artículos que contienen ambos marcos de forma significativa
- **⚪ Ninguno**: Artículos sin un marco narrativo claro (generalmente informativos)

### 💡 Consejos de Análisis

- Compara la distribución de frames entre diferentes periódicos
- Identifica sesgos narrativos en la cobertura de ciertos temas
- Usa el nivel de confianza para identificar artículos ambiguos
- Combina con análisis de sentimiento para insights más profundos
""")
