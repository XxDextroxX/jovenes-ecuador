"""
Análisis de Sentimiento - FASE 2
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go
import os
from dotenv import load_dotenv
from datetime import datetime
import time

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.newspapers import NEWSPAPERS
from modules.sentiment_analyzer import SentimentAnalyzer

load_dotenv()

st.set_page_config(page_title="Análisis de Sentimiento", page_icon="💭", layout="wide")


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


@st.cache_data(ttl=300)
def load_articles():
    """Carga artículos con información de sentimiento"""
    conn = get_db_connection()

    query = """
        SELECT
            id,
            newspaper,
            title,
            content,
            word_count,
            date_scraped,
            sentiment,
            sentiment_score,
            sentiment_analyzed
        FROM articles
        ORDER BY date_scraped DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()

    if not df.empty:
        df['date_scraped'] = pd.to_datetime(df['date_scraped'])

    return df


def save_sentiment(article_id, sentiment, score):
    """Guarda el resultado del análisis de sentimiento en BD"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE articles
            SET sentiment = %s, sentiment_score = %s, sentiment_analyzed = TRUE
            WHERE id = %s
        """, (sentiment, score, article_id))

        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return False


def get_sentiment_color(sentiment):
    """Retorna color para cada sentimiento"""
    colors = {
        'positive': '#2ecc71',
        'neutral': '#95a5a6',
        'negative': '#e74c3c'
    }
    return colors.get(sentiment, '#95a5a6')


def get_sentiment_emoji(sentiment):
    """Retorna emoji para cada sentimiento"""
    emojis = {
        'positive': '😊',
        'neutral': '😐',
        'negative': '😡'
    }
    return emojis.get(sentiment, '😐')


# Título
st.title("💭 Análisis de Sentimiento")
st.markdown("Analiza el tono emocional de los artículos: positivo, neutral o negativo")
st.markdown("---")

# Cargar datos
with st.spinner("Cargando artículos..."):
    df = load_articles()

if df.empty:
    st.warning("⚠️ No hay artículos scrapeados. Ve a Web Scraping primero.")
    st.stop()

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuración")

    # Verificar cuántos artículos no tienen sentimiento
    pending_count = len(df[~df['sentiment_analyzed']])
    analyzed_count = len(df[df['sentiment_analyzed']])

    st.metric("Artículos Analizados", analyzed_count)
    st.metric("Artículos Pendientes", pending_count)

    st.markdown("---")

    # Botón para analizar artículos pendientes
    if pending_count > 0:
        st.subheader("🔄 Analizar Sentimiento")

        num_to_analyze = st.number_input(
            "Cantidad a analizar:",
            min_value=1,
            max_value=pending_count,
            value=min(10, pending_count)
        )

        if st.button("▶️ Iniciar Análisis", use_container_width=True):
            st.session_state.analyzing = True
            st.rerun()

    st.markdown("---")

    # Filtros
    st.subheader("🎚️ Filtros")

    # Filtro de análisis
    analysis_filter = st.radio(
        "Mostrar:",
        ["Todos", "Solo analizados", "Solo pendientes"]
    )

    # Filtro de periódicos
    newspapers_in_data = df['newspaper'].unique().tolist()
    selected_newspapers = st.multiselect(
        "Periódicos:",
        options=newspapers_in_data,
        default=newspapers_in_data
    )

    # Filtro de sentimiento
    if analyzed_count > 0:
        sentiments = ['Todos', 'positive', 'neutral', 'negative']
        selected_sentiment = st.selectbox("Sentimiento:", sentiments)

# Proceso de análisis
if 'analyzing' in st.session_state and st.session_state.analyzing:
    st.markdown("---")
    st.header("🔄 Analizando Sentimiento...")

    pending_articles = df[~df['sentiment_analyzed']].head(num_to_analyze)

    progress_bar = st.progress(0)
    status_text = st.empty()
    results_container = st.container()

    # Inicializar analizador
    with st.spinner("Cargando modelo de sentimiento..."):
        analyzer = SentimentAnalyzer()

    success_count = 0
    error_count = 0

    for i, (idx, row) in enumerate(pending_articles.iterrows()):
        status_text.write(f"🔄 Analizando [{i+1}/{len(pending_articles)}]: {row['title'][:60]}...")

        # Analizar
        result = analyzer.analyze(row['content'])

        # Guardar en BD
        if save_sentiment(row['id'], result['sentiment'], result['score']):
            with results_container:
                emoji = get_sentiment_emoji(result['sentiment'])
                st.success(f"{emoji} [{i+1}] {result['sentiment'].upper()} ({result['score']:.2f}): {row['title'][:80]}")
            success_count += 1
        else:
            with results_container:
                st.error(f"❌ Error guardando: {row['title'][:80]}")
            error_count += 1

        progress_bar.progress((i + 1) / len(pending_articles))
        time.sleep(0.1)

    st.session_state.analyzing = False
    status_text.success(f"✅ Análisis completado! Exitosos: {success_count} | Errores: {error_count}")

    time.sleep(2)
    st.cache_data.clear()
    st.rerun()

# Aplicar filtros
df_filtered = df.copy()

if analysis_filter == "Solo analizados":
    df_filtered = df_filtered[df_filtered['sentiment_analyzed']]
elif analysis_filter == "Solo pendientes":
    df_filtered = df_filtered[~df_filtered['sentiment_analyzed']]

if selected_newspapers:
    df_filtered = df_filtered[df_filtered['newspaper'].isin(selected_newspapers)]

if 'selected_sentiment' in locals() and selected_sentiment != 'Todos':
    df_filtered = df_filtered[df_filtered['sentiment'] == selected_sentiment]

# Mostrar solo artículos analizados para visualizaciones
df_analyzed = df_filtered[df_filtered['sentiment_analyzed']].copy()

if df_analyzed.empty:
    st.info("📊 No hay artículos analizados con los filtros seleccionados. Ejecuta el análisis primero.")
    st.stop()

# Métricas generales
st.header("📊 Distribución General de Sentimientos")

col1, col2, col3, col4 = st.columns(4)

total_analyzed = len(df_analyzed)
positive_count = len(df_analyzed[df_analyzed['sentiment'] == 'positive'])
neutral_count = len(df_analyzed[df_analyzed['sentiment'] == 'neutral'])
negative_count = len(df_analyzed[df_analyzed['sentiment'] == 'negative'])

with col1:
    st.metric("Total Analizados", total_analyzed)

with col2:
    pct = (positive_count / total_analyzed * 100) if total_analyzed > 0 else 0
    st.metric("😊 Positivos", f"{positive_count} ({pct:.1f}%)")

with col3:
    pct = (neutral_count / total_analyzed * 100) if total_analyzed > 0 else 0
    st.metric("😐 Neutrales", f"{neutral_count} ({pct:.1f}%)")

with col4:
    pct = (negative_count / total_analyzed * 100) if total_analyzed > 0 else 0
    st.metric("😡 Negativos", f"{negative_count} ({pct:.1f}%)")

st.markdown("---")

# Gráfico de distribución general
st.header("📊 Distribución de Sentimientos")

col1, col2 = st.columns(2)

with col1:
    # Pie chart
    sentiment_counts = df_analyzed['sentiment'].value_counts()
    colors_map = {
        'positive': '#2ecc71',
        'neutral': '#95a5a6',
        'negative': '#e74c3c'
    }

    fig = go.Figure(data=[go.Pie(
        labels=[f"{s.capitalize()}" for s in sentiment_counts.index],
        values=sentiment_counts.values,
        marker=dict(colors=[colors_map.get(s, '#95a5a6') for s in sentiment_counts.index]),
        hole=0.4
    )])
    fig.update_layout(title="Distribución de Sentimientos")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Bar chart
    fig = px.bar(
        x=sentiment_counts.index,
        y=sentiment_counts.values,
        labels={'x': 'Sentimiento', 'y': 'Cantidad'},
        title='Cantidad por Sentimiento',
        color=sentiment_counts.index,
        color_discrete_map=colors_map
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# Sentimiento por periódico
st.header("📰 Sentimiento por Periódico")

sentiment_by_newspaper = df_analyzed.groupby(['newspaper', 'sentiment']).size().reset_index(name='count')

fig = px.bar(
    sentiment_by_newspaper,
    x='newspaper',
    y='count',
    color='sentiment',
    title='Distribución de Sentimientos por Periódico',
    barmode='group',
    color_discrete_map=colors_map
)
st.plotly_chart(fig, use_container_width=True)

# Tabla de promedios por periódico
st.subheader("Promedio de Score por Periódico")

avg_by_newspaper = df_analyzed.groupby('newspaper')['sentiment_score'].agg(['mean', 'std', 'count']).reset_index()
avg_by_newspaper.columns = ['Periódico', 'Score Promedio', 'Desviación Estándar', 'Artículos']
avg_by_newspaper = avg_by_newspaper.sort_values('Score Promedio', ascending=False)
avg_by_newspaper['Score Promedio'] = avg_by_newspaper['Score Promedio'].round(3)
avg_by_newspaper['Desviación Estándar'] = avg_by_newspaper['Desviación Estándar'].round(3)

st.dataframe(avg_by_newspaper, use_container_width=True, hide_index=True)

st.markdown("---")

# Evolución temporal
st.header("📈 Evolución Temporal del Sentimiento")

if not df_analyzed['date_scraped'].isna().all():
    df_analyzed['date_only'] = df_analyzed['date_scraped'].dt.date

    # Sentimiento promedio por día
    daily_sentiment = df_analyzed.groupby('date_only')['sentiment_score'].mean().reset_index()
    daily_sentiment.columns = ['Fecha', 'Score Promedio']

    fig = px.line(
        daily_sentiment,
        x='Fecha',
        y='Score Promedio',
        title='Evolución del Sentimiento Promedio',
        markers=True
    )
    fig.add_hline(y=0.5, line_dash="dash", line_color="gray", annotation_text="Neutral")
    fig.update_traces(line_color='#3498db')
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# Top artículos
st.header("🏆 Top Artículos")

col1, col2 = st.columns(2)

with col1:
    st.subheader("😊 Más Positivos")
    top_positive = df_analyzed.nlargest(5, 'sentiment_score')[['newspaper', 'title', 'sentiment_score']]
    for idx, row in top_positive.iterrows():
        st.success(f"**{row['newspaper']}** ({row['sentiment_score']:.2f})")
        st.caption(row['title'])
        st.markdown("---")

with col2:
    st.subheader("😡 Más Negativos")
    top_negative = df_analyzed.nsmallest(5, 'sentiment_score')[['newspaper', 'title', 'sentiment_score']]
    for idx, row in top_negative.iterrows():
        st.error(f"**{row['newspaper']}** ({row['sentiment_score']:.2f})")
        st.caption(row['title'])
        st.markdown("---")

st.markdown("---")

# Tabla de artículos
st.header("📄 Artículos Analizados")

display_df = df_analyzed[['newspaper', 'title', 'sentiment', 'sentiment_score']].copy()
display_df['sentiment_emoji'] = display_df['sentiment'].apply(get_sentiment_emoji)
display_df = display_df[['newspaper', 'sentiment_emoji', 'sentiment', 'sentiment_score', 'title']]
display_df.columns = ['Periódico', '😊', 'Sentimiento', 'Score', 'Título']
display_df['Score'] = display_df['Score'].round(3)

st.dataframe(display_df.head(50), use_container_width=True, hide_index=True)

# Exportar
st.markdown("---")
col1, col2, col3 = st.columns(3)

with col2:
    # Agregar BOM (Byte Order Mark) para que Excel detecte UTF-8 correctamente
    csv = '\ufeff' + df_analyzed.to_csv(index=False)
    csv_bytes = csv.encode('utf-8')
    st.download_button(
        label="📥 Exportar Análisis (CSV)",
        data=csv_bytes,
        file_name=f'sentimiento_analisis_{datetime.now().strftime("%Y%m%d")}.csv',
        mime='text/csv',
        use_container_width=True
    )
