"""
Página 12: Análisis de Tendencias Temporales
Análisis avanzado de series temporales con detección de tendencias, predicciones y correlaciones
"""

import streamlit as st
import psycopg2
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from scipy import stats

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

st.set_page_config(
    page_title="Tendencias Temporales",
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


@st.cache_data(ttl=300)
def load_temporal_data():
    """Carga datos para análisis temporal"""
    conn = get_db_connection()
    query = """
        SELECT
            date_published,
            date_scraped,
            exploitation_type,
            exploitation_analyzed,
            frame,
            frame_analyzed,
            sentiment,
            sentiment_analyzed,
            newspaper
        FROM articles
        WHERE date_published IS NOT NULL
        ORDER BY date_published
    """
    df = pd.read_sql(query, conn)
    conn.close()

    df['date_published'] = pd.to_datetime(df['date_published'], errors='coerce')
    df = df[df['date_published'].notna()]

    return df


def detect_trend(series):
    """
    Detecta tendencia usando regresión lineal
    Returns: ('increasing'|'decreasing'|'stable', slope, r_squared)
    """
    if len(series) < 3:
        return 'stable', 0, 0

    x = np.arange(len(series))
    y = series.values

    # Regresión lineal
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    r_squared = r_value ** 2

    # Clasificar tendencia
    if abs(slope) < 0.1:  # Umbral de estabilidad
        trend = 'stable'
    elif slope > 0:
        trend = 'increasing'
    else:
        trend = 'decreasing'

    return trend, slope, r_squared


def simple_forecast(series, periods=3):
    """
    Predicción simple usando media móvil y tendencia lineal
    """
    if len(series) < 3:
        return [series.mean()] * periods

    # Usar últimos 3 meses para la tendencia
    recent = series.tail(3)
    x = np.arange(len(recent))
    y = recent.values

    slope, intercept, _, _, _ = stats.linregress(x, y)

    # Proyectar
    forecast = []
    last_x = len(recent) - 1
    for i in range(1, periods + 1):
        pred = intercept + slope * (last_x + i)
        # No permitir valores negativos
        pred = max(0, pred)
        forecast.append(pred)

    return forecast


def detect_anomalies(series, threshold=2):
    """
    Detecta anomalías usando desviación estándar
    Returns: índices de anomalías
    """
    if len(series) < 3:
        return []

    mean = series.mean()
    std = series.std()

    anomalies = []
    for idx, val in series.items():
        z_score = abs((val - mean) / std) if std > 0 else 0
        if z_score > threshold:
            anomalies.append(idx)

    return anomalies


# ============================================
# TÍTULO Y CARGA DE DATOS
# ============================================

st.title("📈 Análisis de Tendencias Temporales")
st.markdown("Detección de tendencias, predicciones y patrones en series temporales")
st.markdown("---")

with st.spinner("Cargando datos temporales..."):
    df = load_temporal_data()

if df.empty:
    st.warning("⚠️ No hay suficientes datos temporales para analizar.")
    st.info("💡 Asegúrate de tener artículos con fechas de publicación.")
    st.stop()

# Rango de fechas
min_date = df['date_published'].min()
max_date = df['date_published'].max()
date_range = (max_date - min_date).days

st.info(f"📅 Rango de datos: {min_date.strftime('%Y-%m-%d')} hasta {max_date.strftime('%Y-%m-%d')} ({date_range} días)")

if date_range < 30:
    st.warning("⚠️ El rango de fechas es menor a 30 días. Los análisis de tendencia serán limitados.")

# ============================================
# PREPARACIÓN DE DATOS MENSUALES
# ============================================

df['year_month'] = df['date_published'].dt.to_period('M')

# Conteos mensuales totales
monthly_total = df.groupby('year_month').size().reset_index(name='count')
monthly_total['year_month_str'] = monthly_total['year_month'].astype(str)

# ============================================
# TENDENCIA GENERAL
# ============================================

st.header("📊 Tendencia General de Publicaciones")

if len(monthly_total) >= 3:

    col1, col2 = st.columns([3, 1])

    with col1:
        # Gráfico con línea de tendencia
        fig = go.Figure()

        # Datos reales
        fig.add_trace(go.Scatter(
            x=monthly_total['year_month_str'],
            y=monthly_total['count'],
            mode='lines+markers',
            name='Artículos publicados',
            line=dict(color='#3498db', width=3),
            marker=dict(size=8)
        ))

        # Línea de tendencia
        x_numeric = np.arange(len(monthly_total))
        slope, intercept, _, _, _ = stats.linregress(x_numeric, monthly_total['count'])
        trend_line = slope * x_numeric + intercept

        fig.add_trace(go.Scatter(
            x=monthly_total['year_month_str'],
            y=trend_line,
            mode='lines',
            name='Tendencia lineal',
            line=dict(color='red', width=2, dash='dash')
        ))

        # Predicción (3 meses)
        forecast = simple_forecast(monthly_total['count'], periods=3)
        last_date = pd.Period(monthly_total['year_month'].iloc[-1])
        future_months = [str(last_date + i) for i in range(1, 4)]

        fig.add_trace(go.Scatter(
            x=future_months,
            y=forecast,
            mode='lines+markers',
            name='Predicción (3 meses)',
            line=dict(color='orange', width=2, dash='dot'),
            marker=dict(size=8, symbol='star')
        ))

        fig.update_layout(
            title='Evolución Temporal de Publicaciones',
            xaxis_title='Mes',
            yaxis_title='Cantidad de Artículos',
            hovermode='x unified',
            showlegend=True
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("📈 Análisis de Tendencia")

        trend, slope, r_squared = detect_trend(monthly_total['count'])

        # Emoji según tendencia
        trend_emoji = {
            'increasing': '↗️',
            'decreasing': '↘️',
            'stable': '→'
        }

        trend_names = {
            'increasing': 'Creciente',
            'decreasing': 'Decreciente',
            'stable': 'Estable'
        }

        trend_color = {
            'increasing': 'success',
            'decreasing': 'error',
            'stable': 'info'
        }

        # Mostrar métricas
        getattr(st, trend_color[trend])(f"{trend_emoji[trend]} **{trend_names[trend]}**")

        st.metric("Pendiente", f"{slope:.2f} art/mes")
        st.metric("R² (ajuste)", f"{r_squared:.3f}")

        # Cambio porcentual
        if len(monthly_total) >= 2:
            first_val = monthly_total['count'].iloc[0]
            last_val = monthly_total['count'].iloc[-1]
            pct_change = round((last_val - first_val) / first_val * 100, 1) if first_val > 0 else 0
            st.metric("Cambio total", f"{pct_change}%")

        st.markdown("---")

        st.subheader("🔮 Predicción (3 meses)")
        for i, (month, pred) in enumerate(zip(future_months, forecast), 1):
            st.write(f"**{month}:** ~{int(pred)} artículos")

else:
    st.warning("⚠️ Necesitas al menos 3 meses de datos para análisis de tendencia.")

st.markdown("---")

# ============================================
# ANÁLISIS POR TIPO DE EXPLOTACIÓN
# ============================================

df_exploitation = df[df['exploitation_analyzed'] == True].copy()

if not df_exploitation.empty and len(df_exploitation) >= 10:

    st.header("🏦 Tendencias por Tipo de Explotación")

    # Conteos mensuales por tipo
    monthly_by_type = df_exploitation.groupby(['year_month', 'exploitation_type']).size().reset_index(name='count')
    monthly_by_type['year_month_str'] = monthly_by_type['year_month'].astype(str)

    exploitation_labels = {
        'online_loan': '🏦 Préstamos Online',
        'gambling': '🎰 Apuestas',
        'investment_fraud': '💰 Fraude Inversión',
        'in_game_purchase': '🎮 Compras en Juegos',
        'multiple': '🔀 Múltiple',
        'none': '⚪ Ninguno'
    }

    # Gráfico de evolución
    fig = px.line(
        monthly_by_type,
        x='year_month_str',
        y='count',
        color='exploitation_type',
        title='Evolución de Tipos de Explotación',
        labels={'year_month_str': 'Mes', 'count': 'Cantidad', 'exploitation_type': 'Tipo'},
        markers=True
    )
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Análisis de tendencia por tipo
    st.subheader("📊 Análisis de Tendencia por Tipo")

    types_with_data = df_exploitation['exploitation_type'].unique()

    cols = st.columns(min(3, len(types_with_data)))

    for i, exp_type in enumerate(types_with_data):

        # Filtrar datos del tipo
        type_data = monthly_by_type[monthly_by_type['exploitation_type'] == exp_type].copy()

        if len(type_data) >= 3:

            with cols[i % 3]:
                st.markdown(f"### {exploitation_labels.get(exp_type, exp_type)}")

                trend, slope, r_squared = detect_trend(type_data.set_index('year_month')['count'])

                trend_emoji = {'increasing': '↗️', 'decreasing': '↘️', 'stable': '→'}
                trend_names = {'increasing': 'Creciente', 'decreasing': 'Decreciente', 'stable': 'Estable'}

                st.write(f"{trend_emoji[trend]} **{trend_names[trend]}**")
                st.caption(f"Pendiente: {slope:.2f} | R²: {r_squared:.2f}")

                # Cambio mes a mes
                if len(type_data) >= 2:
                    recent_change = type_data['count'].iloc[-1] - type_data['count'].iloc[-2]
                    st.metric("Último cambio", f"{recent_change:+d} artículos")

st.markdown("---")

# ============================================
# TASAS DE CAMBIO
# ============================================

st.header("📊 Tasas de Cambio Mensual")

if len(monthly_total) >= 2:

    monthly_total['change'] = monthly_total['count'].diff()
    monthly_total['pct_change'] = monthly_total['count'].pct_change() * 100

    col1, col2 = st.columns(2)

    with col1:
        # Cambio absoluto
        fig = go.Figure()

        colors = ['green' if x >= 0 else 'red' for x in monthly_total['change'].fillna(0)]

        fig.add_trace(go.Bar(
            x=monthly_total['year_month_str'],
            y=monthly_total['change'].fillna(0),
            marker_color=colors,
            name='Cambio mensual'
        ))

        fig.update_layout(
            title='Cambio Absoluto Mes a Mes',
            xaxis_title='Mes',
            yaxis_title='Cambio en cantidad',
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Cambio porcentual
        fig = go.Figure()

        colors = ['green' if x >= 0 else 'red' for x in monthly_total['pct_change'].fillna(0)]

        fig.add_trace(go.Bar(
            x=monthly_total['year_month_str'],
            y=monthly_total['pct_change'].fillna(0),
            marker_color=colors,
            name='% cambio'
        ))

        fig.update_layout(
            title='Cambio Porcentual Mes a Mes',
            xaxis_title='Mes',
            yaxis_title='Cambio (%)',
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ============================================
# DETECCIÓN DE ANOMALÍAS
# ============================================

st.header("🔍 Detección de Anomalías")

if len(monthly_total) >= 3:

    anomalies = detect_anomalies(monthly_total.set_index('year_month')['count'])

    if anomalies:
        st.warning(f"⚠️ Se detectaron {len(anomalies)} mes(es) con valores anómalos:")

        fig = go.Figure()

        # Datos normales
        fig.add_trace(go.Scatter(
            x=monthly_total['year_month_str'],
            y=monthly_total['count'],
            mode='lines+markers',
            name='Datos normales',
            line=dict(color='#3498db', width=2),
            marker=dict(size=8)
        ))

        # Marcar anomalías
        anomaly_data = monthly_total[monthly_total['year_month'].isin(anomalies)]

        fig.add_trace(go.Scatter(
            x=anomaly_data['year_month_str'],
            y=anomaly_data['count'],
            mode='markers',
            name='Anomalías',
            marker=dict(size=15, color='red', symbol='x')
        ))

        # Bandas de confianza
        mean = monthly_total['count'].mean()
        std = monthly_total['count'].std()

        fig.add_hline(y=mean, line_dash="dash", line_color="gray", annotation_text="Media")
        fig.add_hline(y=mean + 2*std, line_dash="dot", line_color="orange", annotation_text="+2σ")
        fig.add_hline(y=mean - 2*std, line_dash="dot", line_color="orange", annotation_text="-2σ")

        fig.update_layout(
            title='Detección de Anomalías (±2σ)',
            xaxis_title='Mes',
            yaxis_title='Cantidad de Artículos',
            showlegend=True
        )

        st.plotly_chart(fig, use_container_width=True)

        # Detalles de anomalías
        st.subheader("📋 Detalles de Anomalías")
        for anomaly_month in anomalies:
            anomaly_row = monthly_total[monthly_total['year_month'] == anomaly_month].iloc[0]
            month_str = str(anomaly_month)
            count = int(anomaly_row['count'])
            mean_val = monthly_total['count'].mean()
            deviation = count - mean_val

            st.write(f"- **{month_str}**: {count} artículos (desviación: {deviation:+.1f} de la media)")

    else:
        st.success("✅ No se detectaron anomalías significativas en los datos.")

else:
    st.info("💡 Se necesitan al menos 3 meses de datos para detectar anomalías.")

st.markdown("---")

# ============================================
# CORRELACIONES
# ============================================

if not df_exploitation.empty and len(df_exploitation['exploitation_type'].unique()) >= 2:

    st.header("🔗 Correlaciones entre Tipos de Explotación")

    # Crear tabla pivot
    pivot_data = monthly_by_type.pivot_table(
        index='year_month_str',
        columns='exploitation_type',
        values='count',
        fill_value=0
    )

    if len(pivot_data) >= 3 and len(pivot_data.columns) >= 2:

        # Calcular correlaciones
        correlation_matrix = pivot_data.corr()

        # Mapa de calor
        fig = go.Figure(data=go.Heatmap(
            z=correlation_matrix.values,
            x=[exploitation_labels.get(col, col) for col in correlation_matrix.columns],
            y=[exploitation_labels.get(col, col) for col in correlation_matrix.index],
            colorscale='RdBu',
            zmid=0,
            text=correlation_matrix.values.round(2),
            texttemplate='%{text}',
            textfont={"size": 12},
            colorbar=dict(title="Correlación")
        ))

        fig.update_layout(
            title='Matriz de Correlación entre Tipos de Explotación',
            xaxis_title='Tipo',
            yaxis_title='Tipo',
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

        # Interpretación
        st.subheader("📊 Interpretación")
        st.info("""
        **Cómo leer la matriz:**
        - **+1.0**: Correlación positiva perfecta (cuando uno sube, el otro sube)
        - **0.0**: Sin correlación
        - **-1.0**: Correlación negativa perfecta (cuando uno sube, el otro baja)

        **Valores significativos:**
        - > 0.7: Correlación positiva fuerte
        - < -0.7: Correlación negativa fuerte
        """)

        # Encontrar correlaciones interesantes
        strong_correlations = []
        for i in range(len(correlation_matrix.columns)):
            for j in range(i+1, len(correlation_matrix.columns)):
                corr_val = correlation_matrix.iloc[i, j]
                if abs(corr_val) > 0.7:
                    type1 = exploitation_labels.get(correlation_matrix.columns[i], correlation_matrix.columns[i])
                    type2 = exploitation_labels.get(correlation_matrix.columns[j], correlation_matrix.columns[j])
                    strong_correlations.append((type1, type2, corr_val))

        if strong_correlations:
            st.subheader("🔍 Correlaciones Fuertes Detectadas")
            for type1, type2, corr in strong_correlations:
                if corr > 0:
                    st.success(f"✅ **{type1}** y **{type2}**: Correlación positiva fuerte ({corr:.2f})")
                else:
                    st.warning(f"⚠️ **{type1}** y **{type2}**: Correlación negativa fuerte ({corr:.2f})")

st.markdown("---")

# ============================================
# RESUMEN EJECUTIVO
# ============================================

st.header("📋 Resumen Ejecutivo")

col1, col2 = st.columns(2)

with col1:
    st.subheader("🎯 Hallazgos Clave")

    if len(monthly_total) >= 3:
        trend, slope, r_squared = detect_trend(monthly_total['count'])

        trend_names = {'increasing': 'creciente', 'decreasing': 'decreciente', 'stable': 'estable'}

        st.write(f"1. **Tendencia general:** {trend_names[trend]}")

        if abs(slope) >= 0.5:
            direction = "aumento" if slope > 0 else "disminución"
            st.write(f"2. **Cambio mensual promedio:** {direction} de {abs(slope):.1f} artículos/mes")

        anomalies = detect_anomalies(monthly_total.set_index('year_month')['count'])
        if anomalies:
            st.write(f"3. **Anomalías detectadas:** {len(anomalies)} mes(es) atípico(s)")
        else:
            st.write("3. **Anomalías:** Ninguna detectada")

with col2:
    st.subheader("🔮 Proyección")

    if len(monthly_total) >= 3:
        forecast = simple_forecast(monthly_total['count'], periods=3)
        avg_forecast = int(np.mean(forecast))

        last_month_val = int(monthly_total['count'].iloc[-1])
        expected_change = avg_forecast - last_month_val

        st.write(f"**Próximos 3 meses (promedio):** ~{avg_forecast} artículos/mes")

        if expected_change > 0:
            st.success(f"↗️ Se espera un incremento de ~{expected_change} artículos")
        elif expected_change < 0:
            st.error(f"↘️ Se espera una disminución de ~{abs(expected_change)} artículos")
        else:
            st.info("→ Se espera mantener niveles similares")
