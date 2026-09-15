"""
Página 19: Análisis de Framing (WP-1 Sección 2, Objetivo 3)

Analiza cómo los medios enmarcan (framing) el riesgo, la responsabilidad
y el daño en la cobertura de explotación económica digital de jóvenes.
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import sys
import time
from pathlib import Path
import plotly.express as px
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

st.set_page_config(page_title="Análisis de Framing", page_icon="⚖️", layout="wide")


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def load_framing_data():
    conn = get_db_connection()
    query = """
        SELECT id, title, newspaper, date_published, manual_label, exploitation_type,
               frame_risk_level, frame_risk_reason,
               frame_responsibility, frame_responsibility_reason,
               frame_harm_type, frame_harm_severity, frame_harm_reason
        FROM articles
        WHERE frame_analyzed_at IS NOT NULL
        ORDER BY date_published DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    if not df.empty:
        df['date_published'] = pd.to_datetime(df['date_published'], errors='coerce')
    return df


def get_pending_count():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE frame_analyzed_at IS NULL
          AND content IS NOT NULL AND LENGTH(content) > 100
    """)
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count


def analyze_pending_framing(limit=50):
    try:
        from modules.framing_analyzer import FramingAnalyzer
        analyzer = FramingAnalyzer()
    except Exception as e:
        return {'success': False, 'error': f'Error al inicializar el analizador: {e}'}

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, content FROM articles
        WHERE frame_analyzed_at IS NULL
          AND content IS NOT NULL AND LENGTH(content) > 100
        ORDER BY date_published DESC
        LIMIT %s
    """, (limit,))
    articles = [{'id': r[0], 'title': r[1], 'content': r[2]} for r in cur.fetchall()]
    cur.close()
    conn.close()

    if not articles:
        return {'success': True, 'processed': 0, 'message': 'No hay artículos pendientes'}

    conn = get_db_connection()
    cur = conn.cursor()
    success_count = 0
    error_count = 0

    for article in articles:
        try:
            result = analyzer.analyze_framing(title=article['title'], content=article['content'])
            if result['success']:
                cur.execute("""
                    UPDATE articles
                    SET frame_risk_level = %s, frame_risk_reason = %s,
                        frame_responsibility = %s, frame_responsibility_reason = %s,
                        frame_harm_type = %s, frame_harm_severity = %s, frame_harm_reason = %s,
                        frame_analyzed = TRUE, frame_analyzed_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                """, (
                    result['risk_level'], result['risk_reason'],
                    result['responsibility'], result['responsibility_reason'],
                    result['harm_type'], result['harm_severity'], result['harm_reason'],
                    article['id']
                ))
                conn.commit()
                success_count += 1
            else:
                error_count += 1
        except Exception as e:
            error_count += 1
            print(f"Error en artículo {article['id']}: {e}")

    cur.close()
    conn.close()

    return {
        'success': True,
        'processed': success_count,
        'errors': error_count,
        'total': len(articles),
        'message': f'✅ {success_count}/{len(articles)} artículos analizados'
    }


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("⚖️ Análisis de Framing")
st.markdown("Cómo los medios enmarcan el **riesgo**, la **responsabilidad** y el **daño** "
            "en la cobertura de explotación económica digital de jóvenes (WP-1, Sección 2.3)")
st.markdown("---")

pending_count = get_pending_count()

if pending_count > 0:
    st.info(f"📊 Hay **{pending_count} artículos** sin análisis de framing")
    col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 2])
    with col_btn2:
        if st.button("🤖 Analizar 50 Pendientes", type="primary", use_container_width=True):
            with st.spinner("Analizando con GPT-4o-mini..."):
                result = analyze_pending_framing(limit=50)
                if result['success']:
                    st.success(result['message'])
                    time.sleep(1.5)
                    st.rerun()
                else:
                    st.error(f"❌ {result.get('error', 'Error desconocido')}")

st.markdown("---")

with st.spinner("Cargando análisis de framing..."):
    df = load_framing_data()

if df.empty:
    st.warning("⚠️ Todavía no hay artículos con análisis de framing. Usa el botón de arriba para procesar los pendientes.")
    st.stop()

st.header("📊 Resumen General")
col1, col2, col3 = st.columns(3)
col1.metric("Total Analizados", len(df))
col2.metric("Con Daño Severo", (df['frame_harm_severity'] == 'severe').sum())
col3.metric("Responsabilidad Sistémica", (df['frame_responsibility'] == 'systemic').sum())

tab1, tab2, tab3 = st.tabs(["⚠️ Riesgo", "👤 Responsabilidad", "💥 Daño"])

RISK_COLORS = {'high': '#EF553B', 'medium': '#FFA15A', 'low': '#FFE083', 'none': '#888888'}
RESP_COLORS = {'individual': '#636EFA', 'institutional': '#EF553B', 'systemic': '#AB63FA', 'none': '#888888'}
HARM_COLORS = {'financial': '#00CC96', 'psychological': '#EF553B', 'social': '#FFA15A', 'legal': '#636EFA', 'none': '#888888'}

with tab1:
    st.subheader("Distribución de Nivel de Riesgo")
    counts = df['frame_risk_level'].value_counts().reset_index()
    counts.columns = ['Nivel', 'Cantidad']
    fig = px.pie(counts, values='Cantidad', names='Nivel', color='Nivel', color_discrete_map=RISK_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    if 'manual_label' in df.columns and df['manual_label'].notna().any():
        st.subheader("Riesgo por Tipo de Explotación")
        cross = df.dropna(subset=['manual_label']).groupby(['manual_label', 'frame_risk_level']).size().reset_index(name='count')
        fig2 = px.bar(cross, x='manual_label', y='count', color='frame_risk_level',
                      color_discrete_map=RISK_COLORS, barmode='group',
                      labels={'manual_label': 'Tipo de Explotación', 'count': 'Artículos', 'frame_risk_level': 'Riesgo'})
        st.plotly_chart(fig2, use_container_width=True)

with tab2:
    st.subheader("Distribución de Atribución de Responsabilidad")
    counts = df['frame_responsibility'].value_counts().reset_index()
    counts.columns = ['Tipo', 'Cantidad']
    fig = px.pie(counts, values='Cantidad', names='Tipo', color='Tipo', color_discrete_map=RESP_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Evolución Temporal de Responsabilidad")
    df_time = df.dropna(subset=['date_published']).copy()
    if not df_time.empty:
        df_time['year_month'] = df_time['date_published'].dt.strftime('%Y-%m')
        monthly = df_time.groupby(['year_month', 'frame_responsibility']).size().reset_index(name='count')
        fig3 = px.bar(monthly, x='year_month', y='count', color='frame_responsibility',
                      color_discrete_map=RESP_COLORS, barmode='stack',
                      labels={'year_month': 'Fecha', 'count': 'Artículos', 'frame_responsibility': 'Responsabilidad'})
        st.plotly_chart(fig3, use_container_width=True)

with tab3:
    st.subheader("Tipo de Daño")
    st.caption("Un artículo puede describir varios tipos de daño simultáneamente (ej. financiero + psicológico)")

    # frame_harm_type es multi-valor (lista por fila) — explotar antes de contar
    harm_exploded = df['frame_harm_type'].dropna().explode()
    harm_exploded = harm_exploded[harm_exploded.astype(bool)]  # descarta listas vacías (sin daño)

    if harm_exploded.empty:
        st.info("No hay tipos de daño registrados en los artículos filtrados.")
    else:
        counts = harm_exploded.value_counts().reset_index()
        counts.columns = ['Tipo', 'Cantidad']
        fig = px.pie(counts, values='Cantidad', names='Tipo', color='Tipo', color_discrete_map=HARM_COLORS)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Severidad del Daño")
    severity_order = ['severe', 'moderate', 'mild', 'none']
    sev_counts = df['frame_harm_severity'].value_counts().reindex(severity_order).fillna(0).reset_index()
    sev_counts.columns = ['Severidad', 'Cantidad']
    fig4 = px.bar(sev_counts, x='Severidad', y='Cantidad', color='Severidad',
                  color_discrete_map={'severe': '#EF553B', 'moderate': '#FFA15A', 'mild': '#FFE083', 'none': '#888888'})
    st.plotly_chart(fig4, use_container_width=True)

st.markdown("---")
st.subheader("📋 Detalle de Artículos")
st.dataframe(
    df[['title', 'newspaper', 'frame_risk_level', 'frame_responsibility', 'frame_harm_type', 'frame_harm_severity']],
    use_container_width=True, hide_index=True
)
