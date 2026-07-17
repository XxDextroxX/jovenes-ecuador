"""
Página 16: Análisis de Sentimientos

Análisis avanzado de cómo se enmarcan las noticias sobre explotación
digital. Identifica patrones de sentimiento positivo, negativo y neutral
en la cobertura mediática.
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import sys
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

st.set_page_config(
    page_title="Análisis de Sentimientos",
    page_icon="😊",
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


def load_sentiment_data():
    """Carga artículos con análisis de sentimientos"""
    conn = get_db_connection()

    query = """
        SELECT
            id,
            title,
            newspaper,
            date_published,
            manual_label,
            sentiment,
            sentiment_score,
            exploitation_type,
            content
        FROM articles
        WHERE sentiment IS NOT NULL
          AND sentiment_analyzed = TRUE
        ORDER BY date_published DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()

    # Convertir a datetime y filtrar fechas válidas
    if not df.empty:
        df['date_published'] = pd.to_datetime(df['date_published'], errors='coerce')
        df = df[df['date_published'].notna()].copy()
        df['year_month'] = df['date_published'].dt.strftime('%Y-%m')

    return df


def get_pending_count():
    """Obtiene cantidad de artículos sin análisis de sentimientos"""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT COUNT(*)
        FROM articles
        WHERE (sentiment IS NULL OR sentiment_analyzed = FALSE)
          AND content IS NOT NULL
          AND LENGTH(content) > 100
    """)

    count = cur.fetchone()[0]

    cur.close()
    conn.close()

    return count


def analyze_pending_sentiments(limit=50):
    """Analiza sentimientos de artículos pendientes"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Obtener artículos pendientes
        cur.execute("""
            SELECT id, title, content
            FROM articles
            WHERE (sentiment IS NULL OR sentiment_analyzed = FALSE)
              AND content IS NOT NULL
              AND LENGTH(content) > 100
            ORDER BY date_published DESC
            LIMIT %s
        """, (limit,))

        articles = []
        for row in cur.fetchall():
            articles.append({
                'id': row[0],
                'title': row[1],
                'content': row[2]
            })

        cur.close()
        conn.close()

        if not articles:
            return {'success': True, 'processed': 0, 'message': 'No hay artículos pendientes'}

        # Analizar con OpenAI
        try:
            from modules.sentiment_analyzer import SentimentAnalyzer
            analyzer = SentimentAnalyzer()
        except Exception as e:
            return {'success': False, 'error': f'Error al inicializar OpenAI: {e}'}

        # Analizar artículo por artículo
        conn = get_db_connection()
        cur = conn.cursor()

        success_count = 0
        error_count = 0

        for i, article in enumerate(articles):
            try:
                result = analyzer.analyze_sentiment(
                    title=article['title'],
                    content=article['content']
                )

                if result['success']:
                    cur.execute("""
                        UPDATE articles
                        SET sentiment = %s,
                            sentiment_score = %s,
                            sentiment_analyzed = TRUE
                        WHERE id = %s
                    """, (
                        result['sentiment'],
                        result['score'],
                        article['id']
                    ))
                    conn.commit()
                    success_count += 1
                else:
                    error_count += 1
                    print(f"Error en artículo {article['id']}: {result.get('error')}")

            except Exception as e:
                error_count += 1
                print(f"Excepción en artículo {article['id']}: {e}")

        cur.close()
        conn.close()

        return {
            'success': True,
            'processed': success_count,
            'errors': error_count,
            'total': len(articles),
            'message': f'✅ {success_count}/{len(articles)} artículos analizados'
        }

    except Exception as e:
        return {'success': False, 'error': f'Error general: {str(e)}'}


def get_sentiment_color(sentiment):
    """Retorna color según el sentimiento"""
    colors = {
        'positive': '#00CC96',
        'neutral': '#FFA15A',
        'negative': '#EF553B'
    }
    return colors.get(sentiment, '#888888')


def get_sentiment_icon(sentiment):
    """Retorna emoji según el sentimiento"""
    icons = {
        'positive': '😊',
        'neutral': '😐',
        'negative': '😔'
    }
    return icons.get(sentiment, '❓')


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("😊 Análisis de Sentimientos")
st.markdown("Análisis de cómo se enmarcan las noticias sobre explotación digital")
st.markdown("---")

# Cargar datos
with st.spinner("Cargando análisis de sentimientos..."):
    df = load_sentiment_data()

if df.empty:
    st.warning("⚠️ No hay artículos con análisis de sentimientos disponible")
    st.info("""
💡 **Para habilitar el análisis de sentimientos:**

Los artículos deben tener la columna `sentiment` y `sentiment_score` pobladas.
Actualmente el análisis de sentimientos está en la base de datos pero no se está
generando automáticamente.
    """)
    st.stop()

# Estadísticas generales
st.header("📊 Resumen General")

col1, col2, col3, col4 = st.columns(4)

total = len(df)
positive = (df['sentiment'] == 'positive').sum()
neutral = (df['sentiment'] == 'neutral').sum()
negative = (df['sentiment'] == 'negative').sum()

with col1:
    st.metric("Total Analizados", total)

with col2:
    st.metric(
        "😊 Positivos",
        positive,
        delta=f"{positive/total*100:.1f}%"
    )

with col3:
    st.metric(
        "😐 Neutrales",
        neutral,
        delta=f"{neutral/total*100:.1f}%"
    )

with col4:
    st.metric(
        "😔 Negativos",
        negative,
        delta=f"{negative/total*100:.1f}%"
    )

# Botón para analizar pendientes
pending_count = get_pending_count()

if pending_count > 0:
    st.info(f"📊 Hay **{pending_count} artículos** sin análisis de sentimientos")

    col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 2])

    with col_btn2:
        if st.button(f"🤖 Analizar 50 Pendientes", type="primary", use_container_width=True):
            progress_placeholder = st.empty()
            status_placeholder = st.empty()

            with st.spinner(f"Analizando hasta 50 artículos con OpenAI..."):
                progress_placeholder.progress(0, text="Iniciando análisis...")

                result = analyze_pending_sentiments(limit=50)

                if result['success']:
                    progress_placeholder.progress(100, text="¡Completado!")
                    status_placeholder.success(f"✅ {result['processed']} artículos analizados correctamente")

                    # Esperar 2 segundos para que vea el mensaje
                    import time
                    time.sleep(2)

                    # Recargar página
                    st.rerun()
                else:
                    status_placeholder.error(f"❌ {result.get('error', 'Error desconocido')}")

st.markdown("---")

# ── Filtros ──────────────────────────────────────────────────
st.sidebar.header("🔍 Filtros")

# Filtro por periódico
newspapers = ['Todos'] + sorted(df['newspaper'].dropna().unique().tolist())
selected_newspaper = st.sidebar.selectbox("Periódico:", newspapers)

# Filtro por tipo de explotación
exploitation_types = ['Todos'] + sorted(df['manual_label'].dropna().unique().tolist())
selected_type = st.sidebar.selectbox("Tipo de Explotación:", exploitation_types)

# Filtro por sentimiento
sentiments = ['Todos', 'positive', 'neutral', 'negative']
selected_sentiment = st.sidebar.selectbox("Sentimiento:", sentiments)

# Aplicar filtros
df_filtered = df.copy()

if selected_newspaper != 'Todos':
    df_filtered = df_filtered[df_filtered['newspaper'] == selected_newspaper]

if selected_type != 'Todos':
    df_filtered = df_filtered[df_filtered['manual_label'] == selected_type]

if selected_sentiment != 'Todos':
    df_filtered = df_filtered[df_filtered['sentiment'] == selected_sentiment]

st.info(f"📊 Mostrando {len(df_filtered)} artículos de {len(df)} totales")

# ══════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Distribución",
    "📈 Evolución Temporal",
    "🔍 Por Categoría",
    "📰 Por Periódico"
])

# ══════════════════════════════════════════════════════════════
# TAB 1: DISTRIBUCIÓN
# ══════════════════════════════════════════════════════════════
with tab1:
    st.header("📊 Distribución de Sentimientos")

    # Gráfico de pie
    sent_counts = df_filtered['sentiment'].value_counts().reset_index()
    sent_counts.columns = ['Sentimiento', 'Cantidad']

    # Mapear a español
    sent_map = {
        'positive': '😊 Positivo',
        'neutral': '😐 Neutral',
        'negative': '😔 Negativo'
    }
    sent_counts['Sentimiento'] = sent_counts['Sentimiento'].map(sent_map)

    col1, col2 = st.columns(2)

    with col1:
        fig1 = px.pie(
            sent_counts,
            values='Cantidad',
            names='Sentimiento',
            title='Distribución General de Sentimientos',
            color='Sentimiento',
            color_discrete_map={
                '😊 Positivo': '#00CC96',
                '😐 Neutral': '#FFA15A',
                '😔 Negativo': '#EF553B'
            }
        )

        fig1.update_traces(textposition='inside', textinfo='percent+label')

        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        # Gráfico de barras
        fig2 = px.bar(
            sent_counts,
            x='Sentimiento',
            y='Cantidad',
            title='Cantidad por Sentimiento',
            color='Sentimiento',
            color_discrete_map={
                '😊 Positivo': '#00CC96',
                '😐 Neutral': '#FFA15A',
                '😔 Negativo': '#EF553B'
            }
        )

        fig2.update_layout(showlegend=False)

        st.plotly_chart(fig2, use_container_width=True)

    # Distribución de scores
    st.subheader("📉 Distribución de Scores de Sentimiento")

    fig3 = px.histogram(
        df_filtered,
        x='sentiment_score',
        nbins=50,
        title='Distribución de Sentiment Scores',
        labels={'sentiment_score': 'Score', 'count': 'Frecuencia'},
        color='sentiment',
        color_discrete_map={
            'positive': '#00CC96',
            'neutral': '#FFA15A',
            'negative': '#EF553B'
        }
    )

    st.plotly_chart(fig3, use_container_width=True)

    # Estadísticas de scores
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Score Promedio", f"{df_filtered['sentiment_score'].mean():.3f}")

    with col2:
        st.metric("Score Mediano", f"{df_filtered['sentiment_score'].median():.3f}")

    with col3:
        st.metric("Desv. Estándar", f"{df_filtered['sentiment_score'].std():.3f}")

# ══════════════════════════════════════════════════════════════
# TAB 2: EVOLUCIÓN TEMPORAL
# ══════════════════════════════════════════════════════════════
with tab2:
    st.header("📈 Evolución Temporal de Sentimientos")

    # Sentimientos por mes
    monthly_sent = df_filtered.groupby(['year_month', 'sentiment']).size().reset_index(name='count')
    monthly_sent['year_month'] = pd.to_datetime(monthly_sent['year_month'])

    # Gráfico de líneas
    fig4 = px.line(
        monthly_sent,
        x='year_month',
        y='count',
        color='sentiment',
        title='Evolución de Sentimientos por Mes',
        labels={
            'year_month': 'Fecha',
            'count': 'Número de Artículos',
            'sentiment': 'Sentimiento'
        },
        color_discrete_map={
            'positive': '#00CC96',
            'neutral': '#FFA15A',
            'negative': '#EF553B'
        }
    )

    fig4.update_layout(
        hovermode='x unified',
        xaxis_title='',
        yaxis_title='Artículos'
    )

    st.plotly_chart(fig4, use_container_width=True)

    # Gráfico de barras apiladas
    st.subheader("📊 Distribución Mensual Apilada")

    fig5 = px.bar(
        monthly_sent,
        x='year_month',
        y='count',
        color='sentiment',
        title='Sentimientos por Mes (Apilado)',
        labels={
            'year_month': 'Fecha',
            'count': 'Artículos',
            'sentiment': 'Sentimiento'
        },
        color_discrete_map={
            'positive': '#00CC96',
            'neutral': '#FFA15A',
            'negative': '#EF553B'
        }
    )

    fig5.update_layout(
        barmode='stack',
        xaxis_title='',
        yaxis_title='Artículos'
    )

    st.plotly_chart(fig5, use_container_width=True)

    # Gráfico 100% stacked
    st.subheader("📈 Proporción de Sentimientos (100%)")

    # Calcular proporciones
    monthly_sent_pct = monthly_sent.copy()
    monthly_totals = monthly_sent_pct.groupby('year_month')['count'].sum().reset_index()
    monthly_totals.columns = ['year_month', 'total']
    monthly_sent_pct = monthly_sent_pct.merge(monthly_totals, on='year_month')
    monthly_sent_pct['percentage'] = (monthly_sent_pct['count'] / monthly_sent_pct['total']) * 100

    fig6 = px.bar(
        monthly_sent_pct,
        x='year_month',
        y='percentage',
        color='sentiment',
        title='Proporción de Sentimientos por Mes (100% Apilado)',
        labels={
            'year_month': 'Fecha',
            'percentage': 'Porcentaje (%)',
            'sentiment': 'Sentimiento'
        },
        color_discrete_map={
            'positive': '#00CC96',
            'neutral': '#FFA15A',
            'negative': '#EF553B'
        }
    )

    fig6.update_layout(
        barmode='stack',
        xaxis_title='',
        yaxis_title='Porcentaje (%)'
    )

    st.plotly_chart(fig6, use_container_width=True)

# ══════════════════════════════════════════════════════════════
# TAB 3: POR CATEGORÍA
# ══════════════════════════════════════════════════════════════
with tab3:
    st.header("🔍 Sentimientos por Categoría de Explotación")

    # Filtrar solo artículos con categoría
    df_cat = df_filtered[df_filtered['manual_label'].notna()].copy()

    if df_cat.empty:
        st.warning("No hay artículos con categoría definida")
    else:
        # Sentimientos por categoría
        cat_sent = df_cat.groupby(['manual_label', 'sentiment']).size().reset_index(name='count')

        # Gráfico de barras agrupadas
        fig7 = px.bar(
            cat_sent,
            x='manual_label',
            y='count',
            color='sentiment',
            title='Sentimientos por Tipo de Explotación',
            labels={
                'manual_label': 'Tipo de Explotación',
                'count': 'Número de Artículos',
                'sentiment': 'Sentimiento'
            },
            color_discrete_map={
                'positive': '#00CC96',
                'neutral': '#FFA15A',
                'negative': '#EF553B'
            },
            barmode='group'
        )

        st.plotly_chart(fig7, use_container_width=True)

        # Heatmap: Categoría × Sentimiento
        st.subheader("🔥 Heatmap: Categoría × Sentimiento")

        heatmap_data = cat_sent.pivot(
            index='manual_label',
            columns='sentiment',
            values='count'
        ).fillna(0)

        fig8 = px.imshow(
            heatmap_data,
            labels=dict(x="Sentimiento", y="Tipo de Explotación", color="Artículos"),
            title="Distribución de Sentimientos por Categoría",
            color_continuous_scale='YlOrRd',
            aspect='auto'
        )

        st.plotly_chart(fig8, use_container_width=True)

        # Tabla resumen
        st.subheader("📋 Resumen por Categoría")

        summary = df_cat.groupby('manual_label').agg({
            'sentiment': lambda x: x.value_counts().index[0],
            'sentiment_score': 'mean',
            'id': 'count'
        }).reset_index()

        summary.columns = ['Tipo', 'Sentimiento Predominante', 'Score Promedio', 'Total Artículos']

        st.dataframe(
            summary,
            use_container_width=True,
            hide_index=True
        )

# ══════════════════════════════════════════════════════════════
# TAB 4: POR PERIÓDICO
# ══════════════════════════════════════════════════════════════
with tab4:
    st.header("📰 Sentimientos por Periódico")

    # Sentimientos por periódico
    news_sent = df_filtered.groupby(['newspaper', 'sentiment']).size().reset_index(name='count')

    # Gráfico de barras apiladas
    fig9 = px.bar(
        news_sent,
        x='newspaper',
        y='count',
        color='sentiment',
        title='Sentimientos por Periódico (Apilado)',
        labels={
            'newspaper': 'Periódico',
            'count': 'Artículos',
            'sentiment': 'Sentimiento'
        },
        color_discrete_map={
            'positive': '#00CC96',
            'neutral': '#FFA15A',
            'negative': '#EF553B'
        },
        barmode='stack'
    )

    fig9.update_layout(xaxis_tickangle=-45)

    st.plotly_chart(fig9, use_container_width=True)

    # Heatmap: Periódico × Sentimiento
    st.subheader("🔥 Heatmap: Periódico × Sentimiento")

    heatmap_news = news_sent.pivot(
        index='newspaper',
        columns='sentiment',
        values='count'
    ).fillna(0)

    fig10 = px.imshow(
        heatmap_news,
        labels=dict(x="Sentimiento", y="Periódico", color="Artículos"),
        title="Distribución de Sentimientos por Periódico",
        color_continuous_scale='Viridis',
        aspect='auto'
    )

    st.plotly_chart(fig10, use_container_width=True)

    # Tabla resumen por periódico
    st.subheader("📋 Estadísticas por Periódico")

    news_summary = df_filtered.groupby('newspaper').agg({
        'sentiment': lambda x: x.value_counts().index[0],
        'sentiment_score': 'mean',
        'id': 'count'
    }).reset_index()

    news_summary.columns = ['Periódico', 'Sent. Predominante', 'Score Promedio', 'Total']
    news_summary = news_summary.sort_values('Total', ascending=False)

    # Agregar emoji
    news_summary['Sent. Predominante'] = news_summary['Sent. Predominante'].apply(
        lambda x: f"{get_sentiment_icon(x)} {x}"
    )

    st.dataframe(
        news_summary,
        use_container_width=True,
        hide_index=True
    )

st.markdown("---")
st.caption("💡 Los gráficos son interactivos: zoom, hover y filtra usando la leyenda")
