"""
Topic Modeling - FASE 3
Identificación de temas latentes con BERTopic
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
import os
from dotenv import load_dotenv
from datetime import datetime
import time
import pickle

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.topic_analyzer import TopicAnalyzer

load_dotenv()

st.set_page_config(page_title="Topic Modeling", page_icon="🏷️", layout="wide")


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


@st.cache_data(ttl=600)
def load_articles():
    conn = get_db_connection()
    query = """
        SELECT id, newspaper, title, content, word_count, date_scraped,
               topic_id, topic_probability, topics_analyzed
        FROM articles
        WHERE content IS NOT NULL AND content != ''
        ORDER BY date_scraped DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def save_topic_results(article_id, topic_id, probability):
    """Guarda resultado del topic modeling"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE articles
            SET topic_id = %s, topic_probability = %s, topics_analyzed = TRUE
            WHERE id = %s
        """, (int(topic_id), float(probability), article_id))
        conn.commit()
        return True
    except:
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


def save_topics_info(topics_dict):
    """Guarda información de temas en la tabla topics"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        for topic_num, keywords in topics_dict.items():
            kw_list = [kw[0] for kw in keywords[:10]]
            cursor.execute("""
                INSERT INTO topics (topic_number, keywords)
                VALUES (%s, %s)
                ON CONFLICT (topic_number) DO UPDATE
                SET keywords = EXCLUDED.keywords
            """, (int(topic_num), kw_list))
        conn.commit()
        return True
    except:
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


# Título
st.title("🏷️ Topic Modeling")
st.markdown("Identificación automática de temas latentes usando BERTopic")
st.markdown("---")

# Cargar datos
with st.spinner("Cargando artículos..."):
    df = load_articles()

if df.empty:
    st.warning("⚠️ No hay artículos. Ve a Web Scraping primero.")
    st.stop()

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuración")

    pending_count = len(df[~df['topics_analyzed']])
    analyzed_count = len(df[df['topics_analyzed']])

    st.metric("Analizados", analyzed_count)
    st.metric("Pendientes", pending_count)

    st.markdown("---")

    if pending_count >= 15:
        st.subheader("🔄 Analizar Temas")

        max_topics_allowed = min(10, pending_count // 5)
        n_topics = st.slider("Número de temas:", 2, max_topics_allowed, min(5, max_topics_allowed))
        min_docs = st.slider("Docs mínimos por tema:", 2, 5, 3)

        if st.button("▶️ Iniciar Análisis", use_container_width=True):
            st.session_state.analyzing_topics = True
            st.session_state.n_topics = n_topics
            st.session_state.min_docs = min_docs
            st.rerun()
    elif pending_count > 0:
        st.warning(f"⚠️ Se necesitan al menos 15 artículos para un análisis confiable.")
        st.info(f"📰 Tienes {pending_count} artículos. Ve a **Web Scraping** para scrapear más.")
        st.caption("BERTopic necesita suficientes documentos para identificar patrones significativos.")

# Análisis
if 'analyzing_topics' in st.session_state and st.session_state.analyzing_topics:
    st.header("🔄 Analizando Temas...")

    pending_articles = df[~df['topics_analyzed']].copy()

    with st.spinner("Entrenando modelo BERTopic (esto puede tardar varios minutos)..."):
        try:
            analyzer = TopicAnalyzer(
                n_topics=st.session_state.n_topics,
                min_topic_size=st.session_state.min_docs
            )

            documents = pending_articles['content'].tolist()
            topics, probs = analyzer.fit_transform(documents)

            st.success(f"✅ Modelo entrenado! Temas encontrados: {len(set(topics))}")

            # Guardar resultados
            progress_bar = st.progress(0)
            for i, (idx, row) in enumerate(pending_articles.iterrows()):
                save_topic_results(row['id'], topics[i], probs[i])
                progress_bar.progress((i + 1) / len(pending_articles))

            # Guardar info de topics
            topics_keywords = analyzer.get_all_topics_keywords(10)
            save_topics_info(topics_keywords)

            st.success("✅ Análisis completado y guardado!")

        except ValueError as e:
            st.error(f"❌ {str(e)}")
        except Exception as e:
            st.error(f"❌ Error inesperado: {e}")

    st.session_state.analyzing_topics = False
    time.sleep(2)
    st.cache_data.clear()
    st.rerun()

# Visualizaciones
df_analyzed = df[df['topics_analyzed']].copy()

if df_analyzed.empty:
    st.info("📊 No hay artículos analizados. Ejecuta el análisis primero.")
    st.stop()

# Métricas
st.header("📊 Distribución de Temas")

topic_counts = df_analyzed['topic_id'].value_counts().sort_index()

col1, col2 = st.columns([2, 1])

with col1:
    fig = px.bar(
        x=topic_counts.index,
        y=topic_counts.values,
        labels={'x': 'Tema', 'y': 'Artículos'},
        title='Artículos por Tema'
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.metric("Total Temas", len(topic_counts))
    st.metric("Artículos Analizados", len(df_analyzed))

st.markdown("---")

# Keywords por tema
st.header("🔤 Keywords por Tema")

conn = get_db_connection()
cursor = conn.cursor()
cursor.execute("SELECT topic_number, keywords FROM topics ORDER BY topic_number")
topics_data = cursor.fetchall()
cursor.close()
conn.close()

for topic_num, keywords in topics_data:
    if topic_num != -1:
        with st.expander(f"📌 Tema {topic_num} ({len(df_analyzed[df_analyzed['topic_id']==topic_num])} artículos)"):
            col1, col2 = st.columns([1, 2])

            with col1:
                st.markdown("**Top Keywords:**")
                for kw in keywords[:10]:
                    st.write(f"• {kw}")

            with col2:
                # Ejemplos de artículos
                examples = df_analyzed[df_analyzed['topic_id']==topic_num].head(3)
                st.markdown("**Ejemplos:**")
                for _, article in examples.iterrows():
                    st.caption(f"📰 {article['newspaper']}: {article['title'][:80]}...")

st.markdown("---")

# Distribución por periódico
st.header("📰 Temas por Periódico")

topic_by_newspaper = df_analyzed.groupby(['newspaper', 'topic_id']).size().reset_index(name='count')

fig = px.bar(
    topic_by_newspaper,
    x='newspaper',
    y='count',
    color='topic_id',
    title='Distribución de Temas por Periódico',
    barmode='stack'
)
st.plotly_chart(fig, use_container_width=True)

# Tabla
st.header("📄 Artículos con Temas Asignados")
st.dataframe(df_analyzed[['newspaper', 'title', 'topic_id', 'topic_probability']].head(50), use_container_width=True, hide_index=True)
