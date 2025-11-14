"""
Página 8: Reporte y Visualización de Framing
Análisis visual de los frames asignados a los artículos
"""

import streamlit as st
import psycopg2
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Agregar directorio raíz al path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

st.set_page_config(
    page_title="Reporte de Framing",
    page_icon="📊",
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


@st.cache_data(ttl=300)
def load_frames_data():
    """Carga artículos con frames asignados"""
    conn = get_db_connection()
    query = """
        SELECT
            a.id,
            a.newspaper,
            a.title,
            a.author,
            a.date_published,
            a.word_count,
            a.frame,
            a.frame_confidence,
            a.frame_analyzed,
            tf.confidence as manual_confidence,
            tf.notes,
            tf.labeled_at
        FROM articles a
        LEFT JOIN training_framing tf ON a.id = tf.article_id
        WHERE a.frame IS NOT NULL
        ORDER BY a.date_scraped DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


# Título
st.title("📊 Reporte de Análisis de Framing")
st.markdown("Visualización y análisis de los frames asignados a los artículos")
st.markdown("---")

# Cargar datos
with st.spinner("Cargando datos de framing..."):
    df = load_frames_data()

if df.empty:
    st.warning("⚠️ No hay artículos con frames asignados.")
    st.info("💡 Ve a la **Página 6 - Etiquetar Framing** para etiquetar artículos primero.")
    st.stop()

# ============================================
# MÉTRICAS GENERALES
# ============================================

st.header("📈 Estadísticas Generales")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Artículos", len(df))

with col2:
    avg_confidence = df['frame_confidence'].mean() * 100
    st.metric("Confianza Promedio", f"{avg_confidence:.1f}%")

with col3:
    most_common = df['frame'].value_counts().index[0]
    frame_names = {
        'victimization': 'Victimización',
        'responsibility': 'Responsabilidad',
        'both': 'Mixto',
        'none': 'Ninguno'
    }
    st.metric("Frame Más Común", frame_names.get(most_common, most_common))

with col4:
    newspapers_count = df['newspaper'].nunique()
    st.metric("Periódicos", newspapers_count)

st.markdown("---")

# ============================================
# DISTRIBUCIÓN DE FRAMES
# ============================================

st.header("🎯 Distribución de Frames")

col1, col2 = st.columns([2, 1])

with col1:
    # Gráfico de barras
    frame_counts = df['frame'].value_counts()

    # Mapear nombres en español
    frame_labels = {
        'victimization': '🔴 Victimización',
        'responsibility': '🔵 Responsabilidad',
        'both': '🟣 Mixto',
        'none': '⚪ Ninguno'
    }

    fig = px.bar(
        x=[frame_labels.get(f, f) for f in frame_counts.index],
        y=frame_counts.values,
        labels={'x': 'Tipo de Frame', 'y': 'Cantidad de Artículos'},
        title='Artículos por Tipo de Frame',
        color=frame_counts.values,
        color_continuous_scale='viridis'
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Gráfico de pastel
    fig = px.pie(
        values=frame_counts.values,
        names=[frame_labels.get(f, f) for f in frame_counts.index],
        title='Proporción de Frames',
        hole=0.4
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ============================================
# FRAMES POR PERIÓDICO
# ============================================

st.header("📰 Frames por Periódico")

# Tabla cruzada
frame_by_newspaper = df.groupby(['newspaper', 'frame']).size().reset_index(name='count')

col1, col2 = st.columns([3, 2])

with col1:
    # Gráfico de barras apiladas
    fig = px.bar(
        frame_by_newspaper,
        x='newspaper',
        y='count',
        color='frame',
        title='Distribución de Frames por Periódico',
        labels={'count': 'Cantidad', 'newspaper': 'Periódico', 'frame': 'Frame'},
        color_discrete_map={
            'victimization': '#ff4444',
            'responsibility': '#4444ff',
            'both': '#aa44ff',
            'none': '#aaaaaa'
        },
        barmode='stack'
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Tabla de resumen
    st.subheader("Resumen por Periódico")
    newspaper_summary = df.groupby('newspaper').agg({
        'id': 'count',
        'frame_confidence': 'mean'
    }).rename(columns={
        'id': 'Total',
        'frame_confidence': 'Confianza Promedio'
    })
    newspaper_summary['Confianza Promedio'] = (newspaper_summary['Confianza Promedio'] * 100).round(1).astype(str) + '%'
    st.dataframe(newspaper_summary, use_container_width=True)

st.markdown("---")

# ============================================
# NIVEL DE CONFIANZA
# ============================================

st.header("🎯 Distribución de Confianza")

col1, col2 = st.columns(2)

with col1:
    # Histograma de confianza
    # Convertir a porcentaje para visualización
    df_hist = df.copy()
    df_hist['confidence_pct'] = df_hist['frame_confidence'] * 100

    fig = px.histogram(
        df_hist,
        x='confidence_pct',
        nbins=20,
        title='Distribución de Niveles de Confianza',
        labels={'confidence_pct': 'Confianza (%)', 'count': 'Cantidad'},
        color_discrete_sequence=['#4CAF50']
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    # Box plot por frame
    # Convertir a porcentaje para visualización
    df_box = df.copy()
    df_box['confidence_pct'] = df_box['frame_confidence'] * 100

    fig = px.box(
        df_box,
        x='frame',
        y='confidence_pct',
        title='Confianza por Tipo de Frame',
        labels={'frame': 'Frame', 'confidence_pct': 'Confianza (%)'},
        color='frame',
        color_discrete_map={
            'victimization': '#ff4444',
            'responsibility': '#4444ff',
            'both': '#aa44ff',
            'none': '#aaaaaa'
        }
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ============================================
# FILTROS Y EXPLORACIÓN
# ============================================

st.header("🔍 Explorar Artículos por Frame")

# Filtros
col1, col2, col3 = st.columns(3)

with col1:
    selected_frame = st.selectbox(
        "Filtrar por Frame:",
        options=['Todos'] + list(df['frame'].unique()),
        format_func=lambda x: frame_labels.get(x, x) if x != 'Todos' else 'Todos'
    )

with col2:
    selected_newspaper = st.selectbox(
        "Filtrar por Periódico:",
        options=['Todos'] + list(df['newspaper'].unique())
    )

with col3:
    min_confidence = st.slider(
        "Confianza mínima:",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.1,
        format="%d%%"
    )

# Aplicar filtros
df_filtered = df.copy()

if selected_frame != 'Todos':
    df_filtered = df_filtered[df_filtered['frame'] == selected_frame]

if selected_newspaper != 'Todos':
    df_filtered = df_filtered[df_filtered['newspaper'] == selected_newspaper]

df_filtered = df_filtered[df_filtered['frame_confidence'] >= min_confidence]

# Mostrar resultados
st.subheader(f"📄 Artículos Filtrados ({len(df_filtered)} encontrados)")

if df_filtered.empty:
    st.info("No se encontraron artículos con los filtros seleccionados.")
else:
    # Preparar datos para mostrar
    df_display = df_filtered.copy()

    # Crear columna de interpretación
    def format_frame(row):
        frame_emoji = {
            'victimization': '🔴',
            'responsibility': '🔵',
            'both': '🟣',
            'none': '⚪'
        }
        frame_name = frame_labels.get(row['frame'], row['frame'])
        # Convertir manualmente a porcentaje para evitar problemas con sprintf
        confidence_pct = int(row['frame_confidence'] * 100)
        confidence = f"{confidence_pct}%"

        return f"{frame_emoji.get(row['frame'], '')} {frame_name} ({confidence})"

    df_display['frame_display'] = df_display.apply(format_frame, axis=1)

    # Mostrar tabla
    st.dataframe(
        df_display[['newspaper', 'title', 'frame_display', 'word_count']].rename(columns={
            'newspaper': 'Periódico',
            'title': 'Título',
            'frame_display': 'Frame y Confianza',
            'word_count': 'Palabras'
        }),
        use_container_width=True,
        hide_index=True
    )

st.markdown("---")

# ============================================
# ANÁLISIS TEMPORAL (si hay fechas)
# ============================================

if df['date_published'].notna().any():
    st.header("📅 Evolución Temporal")

    # Convertir fechas
    df_temporal = df.copy()
    df_temporal['date_published'] = pd.to_datetime(df_temporal['date_published'], errors='coerce')
    df_temporal = df_temporal[df_temporal['date_published'].notna()]

    if not df_temporal.empty:
        # Agrupar por mes y frame
        df_temporal['mes'] = df_temporal['date_published'].dt.to_period('M').astype(str)
        temporal_counts = df_temporal.groupby(['mes', 'frame']).size().reset_index(name='count')

        fig = px.line(
            temporal_counts,
            x='mes',
            y='count',
            color='frame',
            title='Evolución de Frames en el Tiempo',
            labels={'mes': 'Mes', 'count': 'Cantidad', 'frame': 'Frame'},
            color_discrete_map={
                'victimization': '#ff4444',
                'responsibility': '#4444ff',
                'both': '#aa44ff',
                'none': '#aaaaaa'
            }
        )
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ============================================
# INSIGHTS Y CONCLUSIONES
# ============================================

st.header("💡 Insights Principales")

col1, col2 = st.columns(2)

with col1:
    st.subheader("🔴 Victimización")
    vict_count = len(df[df['frame'] == 'victimization'])
    vict_pct = round(vict_count / len(df) * 100, 1)
    st.metric("Artículos", vict_count, f"{vict_pct}% del total")

    if vict_count > 0:
        vict_newspapers = df[df['frame'] == 'victimization']['newspaper'].value_counts()
        st.caption(f"**Periódico con más artículos:** {vict_newspapers.index[0]} ({vict_newspapers.values[0]})")

with col2:
    st.subheader("🔵 Responsabilidad")
    resp_count = len(df[df['frame'] == 'responsibility'])
    resp_pct = round(resp_count / len(df) * 100, 1)
    st.metric("Artículos", resp_count, f"{resp_pct}% del total")

    if resp_count > 0:
        resp_newspapers = df[df['frame'] == 'responsibility']['newspaper'].value_counts()
        st.caption(f"**Periódico con más artículos:** {resp_newspapers.index[0]} ({resp_newspapers.values[0]})")

# Comparación
st.markdown("---")

if vict_count > 0 and resp_count > 0:
    ratio = vict_count / resp_count
    if ratio > 2:
        st.success(f"📌 Los medios presentan a los jóvenes como **víctimas** {ratio:.1f}x más que como responsables.")
    elif ratio < 0.5:
        st.warning(f"📌 Los medios presentan a los jóvenes como **responsables** {1/ratio:.1f}x más que como víctimas.")
    else:
        st.info(f"📌 Hay un balance relativo entre victimización ({vict_count}) y responsabilidad ({resp_count}).")
