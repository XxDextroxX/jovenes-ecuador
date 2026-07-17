"""
Página 15: Análisis Temporal

Muestra la evolución de la cobertura mediática sobre explotación
digital en el tiempo. Permite identificar tendencias, picos de
eventos y patrones temporales.
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Análisis Temporal",
    page_icon="📈",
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


@st.cache_data(ttl=600)
def load_temporal_data():
    """Carga artículos con fechas para análisis temporal"""
    conn = get_db_connection()

    query = """
        SELECT
            id,
            title,
            newspaper,
            date_published,
            date_scraped,
            manual_label,
            exploitation_type,
            sentiment,
            multidim_analyzed,
            relevance,
            tragedy_impact,
            economic_loss,
            youth_related
        FROM articles
        WHERE date_published IS NOT NULL
          AND date_published >= '2000-01-01'  -- Filtrar fechas corruptas
        ORDER BY date_published ASC
    """

    df = pd.read_sql(query, conn)
    conn.close()

    # Convertir a datetime con manejo de formatos mixtos
    df['date_published'] = pd.to_datetime(df['date_published'], format='mixed', errors='coerce')

    # Filtrar fechas inválidas
    df = df[df['date_published'].notna()].copy()

    df['year'] = df['date_published'].dt.year
    df['month'] = df['date_published'].dt.to_period('M')
    df['year_month'] = df['date_published'].dt.strftime('%Y-%m')

    return df


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("📈 Análisis Temporal")
st.markdown("Evolución de la cobertura mediática sobre explotación digital")
st.markdown("---")

# Cargar datos
with st.spinner("Cargando datos temporales..."):
    df = load_temporal_data()

if df.empty:
    st.warning("⚠️ No hay artículos con fechas válidas para analizar")
    st.stop()

# Estadísticas generales
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Artículos", len(df))

with col2:
    st.metric("Fecha Más Antigua", df['date_published'].min().strftime('%Y-%m-%d'))

with col3:
    st.metric("Fecha Más Reciente", df['date_published'].max().strftime('%Y-%m-%d'))

with col4:
    years_span = df['year'].max() - df['year'].min() + 1
    st.metric("Años de Cobertura", years_span)

st.markdown("---")

# ── Filtros ──────────────────────────────────────────────────
st.sidebar.header("🔍 Filtros")

# Filtro por periódico
newspapers = ['Todos'] + sorted(df['newspaper'].dropna().unique().tolist())
selected_newspaper = st.sidebar.selectbox("Periódico:", newspapers)

# Filtro por tipo de explotación
exploitation_types = ['Todos'] + sorted(df['manual_label'].dropna().unique().tolist())
selected_type = st.sidebar.selectbox("Tipo de Explotación:", exploitation_types)

# Filtro por rango de fechas
min_date = df['date_published'].min().date()
max_date = df['date_published'].max().date()

date_range = st.sidebar.date_input(
    "Rango de Fechas:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Aplicar filtros
df_filtered = df.copy()

if selected_newspaper != 'Todos':
    df_filtered = df_filtered[df_filtered['newspaper'] == selected_newspaper]

if selected_type != 'Todos':
    df_filtered = df_filtered[df_filtered['manual_label'] == selected_type]

if len(date_range) == 2:
    start_date, end_date = date_range
    df_filtered = df_filtered[
        (df_filtered['date_published'].dt.date >= start_date) &
        (df_filtered['date_published'].dt.date <= end_date)
    ]

st.info(f"📊 Mostrando {len(df_filtered)} artículos de {len(df)} totales")

# ══════════════════════════════════════════════════════════════
# VISUALIZACIONES
# ══════════════════════════════════════════════════════════════

# ── Tab Navigation ────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Tendencias Generales",
    "📈 Por Categoría",
    "🔥 Heatmap",
    "📉 Análisis Avanzado"
])

# ══════════════════════════════════════════════════════════════
# TAB 1: TENDENCIAS GENERALES
# ══════════════════════════════════════════════════════════════
with tab1:
    st.header("📊 Tendencias Generales")

    # Agregación mensual
    monthly = df_filtered.groupby('year_month').size().reset_index(name='count')
    monthly['year_month'] = pd.to_datetime(monthly['year_month'])

    # Gráfico de línea
    fig1 = px.line(
        monthly,
        x='year_month',
        y='count',
        title='Artículos Publicados por Mes',
        labels={'year_month': 'Fecha', 'count': 'Número de Artículos'}
    )

    fig1.update_traces(line_color='#636EFA', line_width=3)
    fig1.update_layout(
        hovermode='x unified',
        xaxis_title='',
        yaxis_title='Artículos'
    )

    st.plotly_chart(fig1, use_container_width=True)

    # Agregación anual
    st.subheader("📅 Distribución Anual")

    yearly = df_filtered.groupby('year').size().reset_index(name='count')

    fig2 = px.bar(
        yearly,
        x='year',
        y='count',
        title='Artículos por Año',
        labels={'year': 'Año', 'count': 'Número de Artículos'},
        color='count',
        color_continuous_scale='Blues'
    )

    fig2.update_layout(showlegend=False)

    st.plotly_chart(fig2, use_container_width=True)

    # Tabla resumen
    st.subheader("📋 Resumen Anual")
    yearly_summary = df_filtered.groupby('year').agg({
        'id': 'count',
        'newspaper': 'nunique',
        'manual_label': lambda x: x.value_counts().index[0] if len(x) > 0 else 'N/A'
    }).reset_index()

    yearly_summary.columns = ['Año', 'Artículos', 'Periódicos', 'Tipo Predominante']

    st.dataframe(
        yearly_summary.sort_values('Año', ascending=False),
        use_container_width=True,
        hide_index=True
    )

# ══════════════════════════════════════════════════════════════
# TAB 2: POR CATEGORÍA
# ══════════════════════════════════════════════════════════════
with tab2:
    st.header("📈 Evolución por Categoría")

    # Filtrar solo artículos con categoría válida
    df_cat = df_filtered[df_filtered['manual_label'].notna()].copy()

    if df_cat.empty:
        st.warning("No hay artículos con categoría definida en el rango seleccionado")
    else:
        # Agregación mensual por categoría
        monthly_cat = df_cat.groupby(['year_month', 'manual_label']).size().reset_index(name='count')
        monthly_cat['year_month'] = pd.to_datetime(monthly_cat['year_month'])

        # Gráfico de líneas múltiples
        fig3 = px.line(
            monthly_cat,
            x='year_month',
            y='count',
            color='manual_label',
            title='Evolución Temporal por Tipo de Explotación',
            labels={
                'year_month': 'Fecha',
                'count': 'Número de Artículos',
                'manual_label': 'Tipo'
            }
        )

        fig3.update_layout(
            hovermode='x unified',
            xaxis_title='',
            yaxis_title='Artículos',
            legend=dict(
                title='Tipo de Explotación',
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01,
                bgcolor="rgba(255,255,255,0.8)"
            )
        )

        st.plotly_chart(fig3, use_container_width=True)

        # Barras apiladas por mes
        st.subheader("📊 Distribución Mensual Apilada")

        fig4 = px.bar(
            monthly_cat,
            x='year_month',
            y='count',
            color='manual_label',
            title='Artículos por Mes y Categoría (Apilado)',
            labels={
                'year_month': 'Fecha',
                'count': 'Artículos',
                'manual_label': 'Tipo'
            }
        )

        fig4.update_layout(
            barmode='stack',
            xaxis_title='',
            yaxis_title='Artículos'
        )

        st.plotly_chart(fig4, use_container_width=True)

        # Gráfico de área
        st.subheader("📈 Evolución Acumulada")

        fig5 = px.area(
            monthly_cat,
            x='year_month',
            y='count',
            color='manual_label',
            title='Evolución Acumulada por Categoría',
            labels={
                'year_month': 'Fecha',
                'count': 'Artículos',
                'manual_label': 'Tipo'
            }
        )

        fig5.update_layout(
            xaxis_title='',
            yaxis_title='Artículos'
        )

        st.plotly_chart(fig5, use_container_width=True)

# ══════════════════════════════════════════════════════════════
# TAB 3: HEATMAP
# ══════════════════════════════════════════════════════════════
with tab3:
    st.header("🔥 Heatmap: Periódico × Tiempo")

    # Heatmap por periódico y mes
    heatmap_data = df_filtered.groupby(['year_month', 'newspaper']).size().reset_index(name='count')
    heatmap_pivot = heatmap_data.pivot(index='newspaper', columns='year_month', values='count').fillna(0)

    fig6 = px.imshow(
        heatmap_pivot,
        labels=dict(x="Mes", y="Periódico", color="Artículos"),
        title="Cobertura por Periódico y Mes",
        color_continuous_scale='YlOrRd',
        aspect='auto'
    )

    fig6.update_xaxes(side="bottom")
    fig6.update_layout(height=500)

    st.plotly_chart(fig6, use_container_width=True)

    # Heatmap por categoría y año
    if 'manual_label' in df_filtered.columns and df_filtered['manual_label'].notna().any():
        st.subheader("📊 Heatmap: Categoría × Año")

        heatmap_cat = df_filtered[df_filtered['manual_label'].notna()].groupby(
            ['year', 'manual_label']
        ).size().reset_index(name='count')

        heatmap_cat_pivot = heatmap_cat.pivot(
            index='manual_label',
            columns='year',
            values='count'
        ).fillna(0)

        fig7 = px.imshow(
            heatmap_cat_pivot,
            labels=dict(x="Año", y="Tipo de Explotación", color="Artículos"),
            title="Distribución de Categorías por Año",
            color_continuous_scale='Viridis',
            aspect='auto'
        )

        fig7.update_layout(height=400)

        st.plotly_chart(fig7, use_container_width=True)

# ══════════════════════════════════════════════════════════════
# TAB 4: ANÁLISIS AVANZADO
# ══════════════════════════════════════════════════════════════
with tab4:
    st.header("📉 Análisis Avanzado")

    # Picos de actividad
    st.subheader("🎯 Detección de Picos")

    monthly_counts = df_filtered.groupby('year_month').size()
    mean_count = monthly_counts.mean()
    std_count = monthly_counts.std()
    threshold = mean_count + (2 * std_count)

    peaks = monthly_counts[monthly_counts > threshold].reset_index()
    peaks.columns = ['Mes', 'Artículos']
    peaks['Mes'] = pd.to_datetime(peaks['Mes']).dt.strftime('%Y-%m')
    peaks = peaks.sort_values('Artículos', ascending=False)

    if not peaks.empty:
        st.info(f"📊 Detectados {len(peaks)} meses con actividad inusualmente alta (>2 desviaciones estándar)")

        col1, col2 = st.columns([2, 1])

        with col1:
            st.dataframe(
                peaks,
                use_container_width=True,
                hide_index=True
            )

        with col2:
            st.metric("Promedio Mensual", f"{mean_count:.1f}")
            st.metric("Desv. Estándar", f"{std_count:.1f}")
            st.metric("Umbral de Pico", f"{threshold:.1f}")
    else:
        st.info("No se detectaron picos significativos en el período seleccionado")

    # Distribución por día de la semana
    st.subheader("📅 Distribución por Día de la Semana")

    df_weekday = df_filtered.copy()
    df_weekday['weekday'] = df_weekday['date_published'].dt.day_name()

    weekday_counts = df_weekday['weekday'].value_counts().reindex([
        'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'
    ]).reset_index()

    weekday_counts.columns = ['Día', 'Artículos']
    weekday_counts['Día'] = weekday_counts['Día'].map({
        'Monday': 'Lunes',
        'Tuesday': 'Martes',
        'Wednesday': 'Miércoles',
        'Thursday': 'Jueves',
        'Friday': 'Viernes',
        'Saturday': 'Sábado',
        'Sunday': 'Domingo'
    })

    fig8 = px.bar(
        weekday_counts,
        x='Día',
        y='Artículos',
        title='Artículos por Día de la Semana',
        color='Artículos',
        color_continuous_scale='Blues'
    )

    fig8.update_layout(showlegend=False)

    st.plotly_chart(fig8, use_container_width=True)

    # Tendencia lineal
    st.subheader("📈 Tendencia General")

    monthly_trend = df_filtered.groupby('year_month').size().reset_index(name='count')
    monthly_trend['year_month'] = pd.to_datetime(monthly_trend['year_month'])
    monthly_trend['month_num'] = range(len(monthly_trend))

    fig9 = px.scatter(
        monthly_trend,
        x='year_month',
        y='count',
        title='Distribución de Publicaciones Mensual',
        labels={'year_month': 'Fecha', 'count': 'Artículos'}
    )

    fig9.update_traces(marker=dict(size=8, color='#636EFA'))

    st.plotly_chart(fig9, use_container_width=True)

    # Correlación con análisis multidimensional
    if df_filtered['multidim_analyzed'].any():
        st.subheader("🔬 Evolución del Análisis Multidimensional")

        df_multi = df_filtered[df_filtered['multidim_analyzed'] == True].copy()

        if not df_multi.empty:
            multi_monthly = df_multi.groupby('year_month').agg({
                'relevance': lambda x: (x == True).sum(),
                'economic_loss': lambda x: (x == True).sum(),
                'youth_related': lambda x: (x == True).sum()
            }).reset_index()

            multi_monthly['year_month'] = pd.to_datetime(multi_monthly['year_month'])

            fig10 = go.Figure()

            fig10.add_trace(go.Scatter(
                x=multi_monthly['year_month'],
                y=multi_monthly['relevance'],
                mode='lines+markers',
                name='Relevantes',
                line=dict(color='#00CC96')
            ))

            fig10.add_trace(go.Scatter(
                x=multi_monthly['year_month'],
                y=multi_monthly['economic_loss'],
                mode='lines+markers',
                name='Pérdida Económica',
                line=dict(color='#EF553B')
            ))

            fig10.add_trace(go.Scatter(
                x=multi_monthly['year_month'],
                y=multi_monthly['youth_related'],
                mode='lines+markers',
                name='Relacionados Jóvenes',
                line=dict(color='#636EFA')
            ))

            fig10.update_layout(
                title='Evolución de Dimensiones (Análisis Multidimensional)',
                xaxis_title='',
                yaxis_title='Número de Artículos',
                hovermode='x unified'
            )

            st.plotly_chart(fig10, use_container_width=True)

st.markdown("---")
st.caption("💡 Los gráficos son interactivos: haz zoom, hover y filtra usando la leyenda")
