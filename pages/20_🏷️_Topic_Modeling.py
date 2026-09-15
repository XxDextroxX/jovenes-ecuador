"""
Página 20: Topic Modeling (WP-1 Sección 2, Objetivo 1)

Identificación de temas latentes en las noticias usando BERTopic
(keyword extraction + clustering no supervisado).

Nota: este módulo/página existió antes en el proyecto y fue eliminado;
se recuperó del historial de git y se adaptó al schema actual.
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
    except Exception as e:
        conn.rollback()
        st.error(f"❌ Error al guardar artículo {article_id}: {e}")
        import traceback
        traceback.print_exc()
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

    # Botón para limpiar caché manualmente
    if st.button("🔄 Recargar Datos", use_container_width=True, help="Limpia el caché y recarga datos frescos de la base de datos"):
        st.cache_data.clear()
        st.rerun()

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

    # IMPORTANTE: Limpiar caché para cargar datos frescos de la BD
    st.cache_data.clear()
    df = load_articles()

    pending_articles = df[~df['topics_analyzed']].copy()

    st.info(f"📊 Procesando {len(pending_articles)} artículos pendientes...")

    with st.spinner("Entrenando modelo BERTopic (esto puede tardar varios minutos)..."):
        try:
            analyzer = TopicAnalyzer(
                n_topics=st.session_state.n_topics,
                min_topic_size=st.session_state.min_docs
            )

            documents = pending_articles['content'].tolist()
            topics, probs = analyzer.fit_transform(documents)

            st.success(f"✅ Modelo entrenado! Temas encontrados: {len(set(topics))}")

            # Guardar resultados (optimizado con una sola conexión)
            st.info("💾 Guardando resultados en la base de datos...")
            progress_bar = st.progress(0)
            status_text = st.empty()

            conn = get_db_connection()
            cursor = conn.cursor()

            saved_count = 0
            error_count = 0

            try:
                for i, (idx, row) in enumerate(pending_articles.iterrows()):
                    # Usar SAVEPOINT para que un error no aborte toda la transacción
                    cursor.execute("SAVEPOINT save_article")

                    try:
                        # Extraer valores directamente (pueden ser numpy arrays o escalares)
                        import numpy as np

                        topic_val = topics[i]
                        prob_val = probs[i]

                        # Convertir numpy arrays/escalares a tipos Python nativos
                        if isinstance(topic_val, np.ndarray):
                            topic_val = int(topic_val[0])
                        else:
                            topic_val = int(topic_val)

                        if isinstance(prob_val, np.ndarray):
                            prob_val = float(prob_val[0])
                        else:
                            prob_val = float(prob_val)

                        # Limitar valores extremos de probability
                        # PostgreSQL REAL tiene rango aproximado: 1E-37 a 1E+37
                        if prob_val < 1e-30:
                            prob_val = 0.0  # Valor extremadamente pequeño → 0
                        elif prob_val > 1.0:
                            prob_val = 1.0  # Por si acaso

                        cursor.execute("""
                            UPDATE articles
                            SET topic_id = %s, topic_probability = %s, topics_analyzed = TRUE
                            WHERE id = %s
                        """, (topic_val, prob_val, row['id']))

                        cursor.execute("RELEASE SAVEPOINT save_article")
                        saved_count += 1

                    except Exception as e:
                        cursor.execute("ROLLBACK TO SAVEPOINT save_article")
                        error_count += 1
                        st.warning(f"⚠️ Error al guardar artículo {row['id']}: {str(e)[:100]}")

                    # Actualizar progreso
                    progress = (i + 1) / len(pending_articles)
                    progress_bar.progress(progress)
                    status_text.text(f"Guardando {i + 1}/{len(pending_articles)}...")

                # Commit todos los cambios de una vez
                conn.commit()
                st.success(f"✅ Guardados {saved_count} artículos exitosamente!")

                if error_count > 0:
                    st.warning(f"⚠️ {error_count} artículos tuvieron errores al guardar")

            except Exception as e:
                conn.rollback()
                st.error(f"❌ Error crítico al guardar: {e}")
            finally:
                cursor.close()
                conn.close()
                status_text.empty()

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

# Crear diccionario de keywords por tema
topic_keywords_dict = {}
for topic_num, keywords in topics_data:
    if keywords and len(keywords) > 0:
        # Tomar las 3 primeras keywords para la interpretación
        topic_keywords_dict[topic_num] = ', '.join(keywords[:3])
    else:
        topic_keywords_dict[topic_num] = "Sin keywords"

# Función para generar interpretación
def get_interpretation(row):
    topic_id = row['topic_id']
    prob = row['topic_probability']

    # Nombre del tema
    if topic_id == -1:
        topic_name = "Outlier (no clasificado)"
    else:
        keywords = topic_keywords_dict.get(topic_id, "")
        topic_name = f"Tema {topic_id}: {keywords}"

    # Nivel de confianza
    if prob == 0 or prob < 0.1:
        confidence = "muy baja"
        emoji = "⚪"
    elif prob < 0.3:
        confidence = "baja"
        emoji = "🔵"
    elif prob < 0.5:
        confidence = "moderada"
        emoji = "🟡"
    elif prob < 0.8:
        confidence = "alta"
        emoji = "🟠"
    else:
        confidence = "muy alta"
        emoji = "🟢"

    return f"{emoji} {topic_name} (confianza {confidence}: {prob:.1%})"

# Agregar columna de interpretación
df_display = df_analyzed[['newspaper', 'title', 'topic_id', 'topic_probability']].head(50).copy()
df_display['interpretacion'] = df_display.apply(get_interpretation, axis=1)

# Mostrar tabla con interpretación
st.dataframe(
    df_display[['newspaper', 'title', 'interpretacion']],
    use_container_width=True,
    hide_index=True,
    column_config={
        "newspaper": "Periódico",
        "title": "Título",
        "interpretacion": "Interpretación del Tema"
    }
)
