"""
Dashboard de Estadísticas Básicas - FASE 1
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import re
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.newspapers import NEWSPAPERS

load_dotenv()

st.set_page_config(page_title="Análisis Básico", page_icon="📊", layout="wide")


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
    """Carga todos los artículos de la BD"""
    conn = get_db_connection()

    query = """
        SELECT
            id,
            url,
            newspaper,
            title,
            author,
            date_published,
            date_scraped,
            content,
            word_count,
            search_query,
            sentiment_analyzed,
            frame_analyzed,
            frame,
            exploitation_analyzed,
            exploitation_type
        FROM articles
        ORDER BY date_scraped DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()

    # Procesar fechas
    if not df.empty:
        df['date_scraped'] = pd.to_datetime(df['date_scraped'])

    return df


def extract_keywords(text):
    """Extrae keywords relevantes del texto"""
    if not text or pd.isna(text):
        return []

    # Keywords a buscar
    keywords_financial = [
        'criptomoneda', 'bitcoin', 'préstamo', 'gota a gota', 'usura',
        'estafa', 'pirámide', 'fraude', 'apuesta', 'casino', 'deuda',
        'interés', 'dinero', 'inversión', 'ponzi'
    ]

    keywords_demographic = [
        'jóvenes', 'joven', 'adolescentes', 'adolescente', 'juventud',
        'estudiantes', 'estudiante', 'millennials', 'generación z', 'gen z'
    ]

    text_lower = text.lower()
    found = []

    for keyword in keywords_financial + keywords_demographic:
        if keyword in text_lower:
            found.append(keyword)

    return found


def get_top_words(texts, n=20, min_length=5):
    """Obtiene las palabras más frecuentes"""
    # Stopwords en español
    stopwords = set([
        'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'ser', 'se', 'no',
        'haber', 'por', 'con', 'su', 'para', 'como', 'estar', 'tener',
        'le', 'lo', 'todo', 'pero', 'más', 'hacer', 'o', 'poder', 'decir',
        'este', 'ir', 'otro', 'ese', 'la', 'si', 'me', 'ya', 'ver', 'porque',
        'dar', 'cuando', 'él', 'muy', 'sin', 'vez', 'mucho', 'saber', 'qué',
        'sobre', 'mi', 'alguno', 'mismo', 'yo', 'también', 'hasta', 'año',
        'dos', 'querer', 'entre', 'así', 'primero', 'desde', 'grande', 'eso',
        'ni', 'nos', 'llegar', 'pasar', 'tiempo', 'ella', 'tanto', 'sus',
        'les', 'algo', 'pues', 'eso', 'fue', 'han', 'son', 'del', 'los',
        'las', 'uno', 'una', 'unos', 'unas', 'al', 'esta', 'estos', 'estas'
    ])

    all_words = []
    for text in texts:
        if pd.isna(text):
            continue
        # Limpiar y tokenizar
        words = re.findall(r'\b[a-záéíóúñü]+\b', text.lower())
        # Filtrar
        words = [w for w in words if w not in stopwords and len(w) >= min_length]
        all_words.extend(words)

    # Contar
    word_counts = Counter(all_words)
    return word_counts.most_common(n)


# Título
st.title("📊 Análisis Básico de Artículos")
st.markdown("Estadísticas descriptivas y visualizaciones de los artículos scrapeados")

# Botón de exportar CSV
col1, col2, col3 = st.columns([3, 1, 3])

with col2:
    if st.button("📥 Exportar CSV", type="primary", use_container_width=True, help="Exporta todos los artículos con clasificación y análisis de sentimientos"):
        with st.spinner("Generando CSV..."):
            # Obtener datos completos
            conn = get_db_connection()

            query = """
                SELECT
                    id,
                    url,
                    newspaper,
                    title,
                    date_published,
                    date_scraped,
                    content,
                    exploitation_type,
                    exploitation_confidence,
                    exploitation_justification,
                    sentiment,
                    sentiment_score,
                    manual_label,
                    relevance,
                    tragedy_impact,
                    economic_loss,
                    youth_related
                FROM articles
                ORDER BY date_scraped DESC
            """

            df_export = pd.read_sql(query, conn)
            conn.close()

            # Convertir a CSV
            csv = df_export.to_csv(index=False, encoding='utf-8-sig')

            # Generar nombre de archivo con timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"jovenes_ecuador_completo_{timestamp}.csv"

            # Botón de descarga
            st.download_button(
                label="💾 Descargar CSV",
                data=csv,
                file_name=filename,
                mime="text/csv",
                use_container_width=True
            )

            st.success(f"✅ CSV generado: {len(df_export)} artículos")

            # Mostrar preview
            with st.expander("📋 Vista previa de datos exportados"):
                st.dataframe(df_export.head(10), use_container_width=True)

st.markdown("---")

# Cargar datos
with st.spinner("Cargando artículos..."):
    df = load_articles()

if df.empty:
    st.warning("⚠️ No hay artículos scrapeados aún. Ve a la página de Web Scraping para comenzar.")
    st.stop()

# Sidebar - Filtros
with st.sidebar:
    st.header("🎚️ Filtros")

    # Filtro de periódicos
    newspapers_in_data = df['newspaper'].unique().tolist()
    selected_newspapers = st.multiselect(
        "Periódicos:",
        options=newspapers_in_data,
        default=newspapers_in_data
    )

    # Filtro de fechas
    if not df['date_scraped'].isna().all():
        min_date = df['date_scraped'].min().date()
        max_date = df['date_scraped'].max().date()

        date_range = st.date_input(
            "Rango de fechas:",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    # Filtro de longitud
    st.subheader("Longitud de artículo")
    min_words = st.slider("Palabras mínimas:", 0, 5000, 0)

    st.markdown("---")

    if st.button("🔄 Actualizar datos", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# Aplicar filtros
df_filtered = df.copy()

if selected_newspapers:
    df_filtered = df_filtered[df_filtered['newspaper'].isin(selected_newspapers)]

if 'date_range' in locals() and len(date_range) == 2:
    df_filtered = df_filtered[
        (df_filtered['date_scraped'].dt.date >= date_range[0]) &
        (df_filtered['date_scraped'].dt.date <= date_range[1])
    ]

if min_words > 0:
    df_filtered = df_filtered[df_filtered['word_count'] >= min_words]

# Métricas principales
st.header("📈 Métricas Generales")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Artículos", len(df_filtered))

with col2:
    avg_words = df_filtered['word_count'].mean()
    st.metric("Promedio Palabras", f"{avg_words:.0f}")

with col3:
    total_words = df_filtered['word_count'].sum()
    st.metric("Total Palabras", f"{total_words:,}")

with col4:
    num_newspapers = df_filtered['newspaper'].nunique()
    st.metric("Periódicos", num_newspapers)

st.markdown("---")

# Métricas de Análisis Avanzado
st.header("🔬 Estado del Análisis Avanzado")

col1, col2, col3 = st.columns(3)

with col1:
    sentiment_count = len(df_filtered[df_filtered['sentiment_analyzed'] == True])
    sentiment_pct = round(sentiment_count / len(df_filtered) * 100, 1) if len(df_filtered) > 0 else 0
    st.metric("Sentimiento Analizado", f"{sentiment_count}/{len(df_filtered)}", f"{sentiment_pct}%")

with col2:
    frame_count = len(df_filtered[df_filtered['frame_analyzed'] == True])
    frame_pct = round(frame_count / len(df_filtered) * 100, 1) if len(df_filtered) > 0 else 0
    st.metric("Framing Analizado", f"{frame_count}/{len(df_filtered)}", f"{frame_pct}%")

with col3:
    exploitation_count = len(df_filtered[df_filtered['exploitation_analyzed'] == True])
    exploitation_pct = round(exploitation_count / len(df_filtered) * 100, 1) if len(df_filtered) > 0 else 0
    st.metric("Explotación Analizada", f"{exploitation_count}/{len(df_filtered)}", f"{exploitation_pct}%")

# Si hay artículos con exploitation analizado, mostrar distribución
if exploitation_count > 0:
    st.markdown("---")
    st.subheader("🏦 Distribución de Tipos de Explotación Digital")

    df_exploitation = df_filtered[df_filtered['exploitation_analyzed'] == True].copy()
    exploitation_counts = df_exploitation['exploitation_type'].value_counts()

    exploitation_labels = {
        'online_loan': '🏦 Préstamos Online',
        'gambling': '🎰 Apuestas Online',
        'investment_fraud': '💰 Fraude de Inversión',
        'in_game_purchase': '🎮 Compras en Juegos',
        'multiple': '🔀 Múltiple',
        'none': '⚪ Ninguno'
    }

    col1, col2 = st.columns([3, 2])

    with col1:
        # Gráfico de barras
        fig = px.bar(
            x=[exploitation_labels.get(t, t) for t in exploitation_counts.index],
            y=exploitation_counts.values,
            title='Artículos por Tipo de Explotación',
            labels={'x': 'Tipo', 'y': 'Cantidad'},
            color=exploitation_counts.values,
            color_continuous_scale='reds'
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Tabla de distribución
        exploitation_df = pd.DataFrame({
            'Tipo': [exploitation_labels.get(t, t) for t in exploitation_counts.index],
            'Cantidad': exploitation_counts.values,
            'Porcentaje': [f"{round(count / len(df_exploitation) * 100, 1)}%"
                          for count in exploitation_counts.values]
        })
        st.dataframe(exploitation_df, use_container_width=True, hide_index=True)

st.markdown("---")

# Distribución por periódico
st.header("📰 Distribución por Periódico")

col1, col2 = st.columns([2, 1])

with col1:
    newspaper_counts = df_filtered['newspaper'].value_counts().reset_index()
    newspaper_counts.columns = ['Periódico', 'Cantidad']

    fig = px.bar(
        newspaper_counts,
        x='Periódico',
        y='Cantidad',
        title='Artículos por Periódico',
        color='Cantidad',
        color_continuous_scale='Blues'
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.dataframe(
        newspaper_counts,
        use_container_width=True,
        hide_index=True,
        height=400
    )

st.markdown("---")

# Cobertura temporal
st.header("📅 Cobertura Temporal")

if not df_filtered['date_scraped'].isna().all():
    # Artículos por día
    df_filtered['date_only'] = df_filtered['date_scraped'].dt.date
    daily_counts = df_filtered.groupby('date_only').size().reset_index()
    daily_counts.columns = ['Fecha', 'Artículos']

    fig = px.line(
        daily_counts,
        x='Fecha',
        y='Artículos',
        title='Artículos Scrapeados por Día',
        markers=True
    )
    fig.update_traces(line_color='#1f77b4')
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No hay información de fechas disponible")

st.markdown("---")

# Longitud de artículos
st.header("📏 Análisis de Longitud")

col1, col2 = st.columns(2)

with col1:
    fig = px.histogram(
        df_filtered,
        x='word_count',
        nbins=30,
        title='Distribución de Longitud de Artículos',
        labels={'word_count': 'Número de Palabras', 'count': 'Frecuencia'},
        color_discrete_sequence=['#2ecc71']
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Estadísticas de longitud
    st.subheader("Estadísticas")
    stats_df = pd.DataFrame({
        'Métrica': ['Mínimo', 'Q1 (25%)', 'Mediana', 'Q3 (75%)', 'Máximo', 'Desv. Estándar'],
        'Palabras': [
            df_filtered['word_count'].min(),
            df_filtered['word_count'].quantile(0.25),
            df_filtered['word_count'].median(),
            df_filtered['word_count'].quantile(0.75),
            df_filtered['word_count'].max(),
            df_filtered['word_count'].std()
        ]
    })
    stats_df['Palabras'] = stats_df['Palabras'].round(0).astype(int)
    st.dataframe(stats_df, use_container_width=True, hide_index=True)

st.markdown("---")

# Análisis de palabras
st.header("🔤 Análisis de Palabras Frecuentes")

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Nube de Palabras")

    with st.spinner("Generando nube de palabras..."):
        # Combinar todos los contenidos
        all_text = ' '.join(df_filtered['content'].dropna().astype(str))

        if all_text:
            wordcloud = WordCloud(
                width=800,
                height=400,
                background_color='white',
                colormap='viridis',
                max_words=100
            ).generate(all_text)

            fig, ax = plt.subplots(figsize=(10, 5))
            ax.imshow(wordcloud, interpolation='bilinear')
            ax.axis('off')
            st.pyplot(fig)
        else:
            st.info("No hay suficiente contenido para generar la nube")

with col2:
    st.subheader("Top 20 Palabras")

    with st.spinner("Analizando palabras..."):
        top_words = get_top_words(df_filtered['content'].dropna(), n=20)

        if top_words:
            top_df = pd.DataFrame(top_words, columns=['Palabra', 'Frecuencia'])
            st.dataframe(top_df, use_container_width=True, hide_index=True, height=400)
        else:
            st.info("No hay palabras para mostrar")

st.markdown("---")

# Keywords detectadas
st.header("🏷️ Keywords Detectadas")

with st.spinner("Extrayendo keywords..."):
    # Extraer keywords de todos los artículos
    df_filtered['keywords'] = df_filtered['content'].apply(extract_keywords)

    # Contar todas las keywords
    all_keywords = []
    for kw_list in df_filtered['keywords']:
        all_keywords.extend(kw_list)

    keyword_counts = Counter(all_keywords)

    if keyword_counts:
        keyword_df = pd.DataFrame(
            keyword_counts.most_common(15),
            columns=['Keyword', 'Frecuencia']
        )

        col1, col2 = st.columns([2, 1])

        with col1:
            fig = px.bar(
                keyword_df,
                x='Frecuencia',
                y='Keyword',
                orientation='h',
                title='Keywords Más Frecuentes',
                color='Frecuencia',
                color_continuous_scale='Reds'
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.dataframe(keyword_df, use_container_width=True, hide_index=True, height=400)
    else:
        st.info("No se encontraron keywords en los artículos")

st.markdown("---")

# Tabla de artículos
st.header("📄 Artículos Recientes")

display_df = df_filtered[['newspaper', 'title', 'author', 'word_count', 'date_scraped']].copy()
display_df['date_scraped'] = display_df['date_scraped'].dt.strftime('%Y-%m-%d %H:%M')
display_df.columns = ['Periódico', 'Título', 'Autor', 'Palabras', 'Fecha']

st.dataframe(
    display_df.head(20),
    use_container_width=True,
    hide_index=True
)

# Botón de exportar
st.markdown("---")
col1, col2, col3 = st.columns(3)

with col2:
    # Agregar BOM (Byte Order Mark) para que Excel detecte UTF-8 correctamente
    csv = '\ufeff' + df_filtered.to_csv(index=False)
    csv_bytes = csv.encode('utf-8')
    st.download_button(
        label="📥 Exportar datos filtrados (CSV)",
        data=csv_bytes,
        file_name=f'articulos_analisis_{datetime.now().strftime("%Y%m%d")}.csv',
        mime='text/csv',
        use_container_width=True
    )
