"""
Página 13: Análisis Multidimensional

Dashboard para visualizar y analizar los resultados del
sistema de etiquetado multidimensional (4 dimensiones):

1. Relevancia: ¿Es relevante al tema?
2. Impacto de tragedia: ¿Qué tipo de tragedia?
3. Pérdida económica: ¿Hubo pérdida económica?
4. Relacionado con jóvenes: ¿Involucra a jóvenes 18-24?
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Análisis Multidimensional",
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
def load_multidim_data():
    """Carga artículos con análisis multidimensional"""
    conn = get_db_connection()

    query = """
        SELECT
            id, title, newspaper, date_published,
            relevance, relevance_reason,
            tragedy_impact, tragedy_reason,
            economic_loss, economic_loss_reason,
            youth_related, youth_reason,
            manual_label,
            exploitation_type
        FROM articles
        WHERE multidim_analyzed = TRUE
        ORDER BY date_published DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()

    return df


@st.cache_data(ttl=300)
def get_stats():
    """Obtiene estadísticas del análisis multidimensional"""
    conn = get_db_connection()
    cur = conn.cursor()

    stats = {}

    # Total de artículos
    cur.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL")
    stats['total'] = cur.fetchone()[0]

    # Analizados
    cur.execute("SELECT COUNT(*) FROM articles WHERE multidim_analyzed = TRUE")
    stats['analyzed'] = cur.fetchone()[0]

    # Relevantes
    cur.execute("SELECT COUNT(*) FROM articles WHERE relevance = TRUE")
    stats['relevant'] = cur.fetchone()[0]

    # Con pérdida económica
    cur.execute("SELECT COUNT(*) FROM articles WHERE economic_loss = TRUE")
    stats['economic_loss'] = cur.fetchone()[0]

    # Relacionados con jóvenes
    cur.execute("SELECT COUNT(*) FROM articles WHERE youth_related = TRUE")
    stats['youth'] = cur.fetchone()[0]

    # Con tragedia (no "No")
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE multidim_analyzed = TRUE
          AND tragedy_impact IS NOT NULL
          AND tragedy_impact != 'No'
    """)
    stats['with_tragedy'] = cur.fetchone()[0]

    # Distribución de tragedias
    cur.execute("""
        SELECT tragedy_impact, COUNT(*) as count
        FROM articles
        WHERE multidim_analyzed = TRUE
          AND tragedy_impact IS NOT NULL
          AND tragedy_impact != 'No'
        GROUP BY tragedy_impact
        ORDER BY count DESC
    """)
    stats['tragedy_dist'] = cur.fetchall()

    # Análisis cruzado: relevantes + jóvenes + pérdida económica
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE relevance = TRUE
          AND youth_related = TRUE
          AND economic_loss = TRUE
    """)
    stats['critical_cases'] = cur.fetchone()[0]

    cur.close()
    conn.close()

    return stats


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("📈 Análisis Multidimensional")
st.markdown("Dashboard de análisis multidimensional de artículos (sistema Ganna adaptado)")
st.markdown("---")

# ── Cargar datos ──────────────────────────────────────────────
with st.spinner("Cargando datos..."):
    stats = get_stats()
    df = load_multidim_data()

if stats['analyzed'] == 0:
    st.warning("""
⚠️ **No hay artículos analizados con el sistema multidimensional**

Para analizar artículos, ejecuta:
```bash
docker exec news-streamlit python scripts/backfill_multidim_labels.py
```
    """)
    st.stop()

# ── Métricas generales ────────────────────────────────────────
st.header("📊 Métricas Generales")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "Total Analizados",
        stats['analyzed'],
        f"{stats['analyzed']/stats['total']*100:.1f}% del total"
    )

with col2:
    st.metric(
        "✅ Relevantes",
        stats['relevant'],
        f"{stats['relevant']/stats['analyzed']*100:.1f}%" if stats['analyzed'] > 0 else "0%"
    )

with col3:
    st.metric(
        "💸 Pérdida Económica",
        stats['economic_loss'],
        f"{stats['economic_loss']/stats['analyzed']*100:.1f}%" if stats['analyzed'] > 0 else "0%"
    )

with col4:
    st.metric(
        "👨‍🎓 Relacionados Jóvenes",
        stats['youth'],
        f"{stats['youth']/stats['analyzed']*100:.1f}%" if stats['analyzed'] > 0 else "0%"
    )

with col5:
    st.metric(
        "⚠️ Con Tragedia",
        stats['with_tragedy'],
        f"{stats['with_tragedy']/stats['analyzed']*100:.1f}%" if stats['analyzed'] > 0 else "0%"
    )

# Caso críticos (todas las dimensiones)
st.markdown("---")
st.info(f"""
🔴 **Casos Críticos:** {stats['critical_cases']} artículos cumplen las 3 condiciones:
Relevante + Jóvenes + Pérdida Económica
""")

st.markdown("---")

# ── Gráficos de distribución ──────────────────────────────────
st.header("📊 Distribución por Dimensión")

tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Relevancia",
    "⚠️ Tipo de Tragedia",
    "💸 Pérdida Económica",
    "👨‍🎓 Jóvenes"
])

# Tab 1: Relevancia
with tab1:
    rel_counts = df['relevance'].value_counts().reset_index()
    rel_counts.columns = ['Relevancia', 'Cantidad']
    rel_counts['Relevancia'] = rel_counts['Relevancia'].map({
        True: 'Relevante',
        False: 'No Relevante',
        None: 'N/A'
    })

    fig_rel = px.pie(
        rel_counts,
        values='Cantidad',
        names='Relevancia',
        title='Distribución de Relevancia',
        color='Relevancia',
        color_discrete_map={
            'Relevante': '#00CC96',
            'No Relevante': '#EF553B',
            'N/A': '#888888'
        }
    )
    st.plotly_chart(fig_rel, use_container_width=True)

    # Tabla
    st.dataframe(rel_counts, use_container_width=True, hide_index=True)

# Tab 2: Tipo de Tragedia
with tab2:
    if stats['tragedy_dist']:
        tragedy_df = pd.DataFrame(stats['tragedy_dist'], columns=['Tipo', 'Cantidad'])

        fig_tragedy = px.bar(
            tragedy_df,
            x='Tipo',
            y='Cantidad',
            title='Distribución por Tipo de Tragedia',
            color='Cantidad',
            color_continuous_scale='Reds'
        )
        fig_tragedy.update_layout(showlegend=False)
        st.plotly_chart(fig_tragedy, use_container_width=True)

        # Tabla con porcentajes
        tragedy_df['Porcentaje'] = (tragedy_df['Cantidad'] / tragedy_df['Cantidad'].sum() * 100).round(1)
        tragedy_df['Porcentaje'] = tragedy_df['Porcentaje'].astype(str) + '%'
        st.dataframe(tragedy_df, use_container_width=True, hide_index=True)
    else:
        st.info("No hay artículos con tragedias registradas")

# Tab 3: Pérdida Económica
with tab3:
    econ_counts = df['economic_loss'].value_counts().reset_index()
    econ_counts.columns = ['Pérdida Económica', 'Cantidad']
    econ_counts['Pérdida Económica'] = econ_counts['Pérdida Económica'].map({
        True: 'Con Pérdida',
        False: 'Sin Pérdida',
        None: 'N/A'
    })

    fig_econ = px.pie(
        econ_counts,
        values='Cantidad',
        names='Pérdida Económica',
        title='Distribución de Pérdida Económica',
        color='Pérdida Económica',
        color_discrete_map={
            'Con Pérdida': '#EF553B',
            'Sin Pérdida': '#00CC96',
            'N/A': '#888888'
        }
    )
    st.plotly_chart(fig_econ, use_container_width=True)

    # Tabla
    st.dataframe(econ_counts, use_container_width=True, hide_index=True)

# Tab 4: Jóvenes
with tab4:
    youth_counts = df['youth_related'].value_counts().reset_index()
    youth_counts.columns = ['Relacionado con Jóvenes', 'Cantidad']
    youth_counts['Relacionado con Jóvenes'] = youth_counts['Relacionado con Jóvenes'].map({
        True: 'Jóvenes',
        False: 'No Jóvenes',
        None: 'N/A'
    })

    fig_youth = px.pie(
        youth_counts,
        values='Cantidad',
        names='Relacionado con Jóvenes',
        title='Distribución Relacionado con Jóvenes',
        color='Relacionado con Jóvenes',
        color_discrete_map={
            'Jóvenes': '#636EFA',
            'No Jóvenes': '#888888',
            'N/A': '#DDDDDD'
        }
    )
    st.plotly_chart(fig_youth, use_container_width=True)

    # Tabla
    st.dataframe(youth_counts, use_container_width=True, hide_index=True)

st.markdown("---")

# ── Análisis Cruzado ──────────────────────────────────────────
st.header("🔀 Análisis Cruzado de Dimensiones")

# Crear matriz de combinaciones
cross_data = []

for _, row in df.iterrows():
    cross_data.append({
        'Relevante': 'Sí' if row['relevance'] else 'No',
        'Jóvenes': 'Sí' if row['youth_related'] else 'No',
        'Pérd. Econ.': 'Sí' if row['economic_loss'] else 'No',
        'Tragedia': 'Sí' if (row['tragedy_impact'] and row['tragedy_impact'] != 'No') else 'No'
    })

df_cross = pd.DataFrame(cross_data)

# Heatmap de correlaciones
st.subheader("📊 Matriz de Correlación")

col1, col2 = st.columns(2)

with col1:
    # Tabla de contingencia: Relevancia vs Jóvenes
    ct_rel_youth = pd.crosstab(
        df_cross['Relevante'],
        df_cross['Jóvenes'],
        margins=True
    )

    st.markdown("**Relevancia vs Jóvenes**")
    st.dataframe(ct_rel_youth, use_container_width=True)

with col2:
    # Tabla de contingencia: Jóvenes vs Pérdida Económica
    ct_youth_econ = pd.crosstab(
        df_cross['Jóvenes'],
        df_cross['Pérd. Econ.'],
        margins=True
    )

    st.markdown("**Jóvenes vs Pérdida Económica**")
    st.dataframe(ct_youth_econ, use_container_width=True)

st.markdown("---")

# ── Distribución por Periódico ────────────────────────────────
st.header("📰 Distribución por Periódico")

newspaper_stats = df.groupby('newspaper').agg({
    'relevance': lambda x: (x == True).sum(),
    'youth_related': lambda x: (x == True).sum(),
    'economic_loss': lambda x: (x == True).sum(),
    'id': 'count'
}).reset_index()

newspaper_stats.columns = ['Periódico', 'Relevantes', 'Jóvenes', 'Pérd. Econ.', 'Total']

fig_newspaper = go.Figure()

fig_newspaper.add_trace(go.Bar(
    name='Relevantes',
    x=newspaper_stats['Periódico'],
    y=newspaper_stats['Relevantes'],
    marker_color='#00CC96'
))

fig_newspaper.add_trace(go.Bar(
    name='Jóvenes',
    x=newspaper_stats['Periódico'],
    y=newspaper_stats['Jóvenes'],
    marker_color='#636EFA'
))

fig_newspaper.add_trace(go.Bar(
    name='Pérd. Econ.',
    x=newspaper_stats['Periódico'],
    y=newspaper_stats['Pérd. Econ.'],
    marker_color='#EF553B'
))

fig_newspaper.update_layout(
    barmode='group',
    title='Artículos por Periódico y Dimensión',
    xaxis_title='Periódico',
    yaxis_title='Cantidad'
)

st.plotly_chart(fig_newspaper, use_container_width=True)

# Tabla
st.dataframe(newspaper_stats, use_container_width=True, hide_index=True)

st.markdown("---")

# ── Tabla Exploratoria ────────────────────────────────────────
st.header("🔍 Explorador de Artículos")

# Filtros
col1, col2, col3, col4 = st.columns(4)

with col1:
    filter_rel = st.selectbox(
        "Relevancia:",
        options=['Todos', 'Relevantes', 'No Relevantes'],
        key='filter_relevance'
    )

with col2:
    filter_youth = st.selectbox(
        "Jóvenes:",
        options=['Todos', 'Sí', 'No'],
        key='filter_youth'
    )

with col3:
    filter_econ = st.selectbox(
        "Pérdida Económica:",
        options=['Todos', 'Sí', 'No'],
        key='filter_econ'
    )

with col4:
    filter_tragedy = st.selectbox(
        "Tragedia:",
        options=['Todos', 'Con tragedia', 'Sin tragedia'],
        key='filter_tragedy'
    )

# Aplicar filtros
df_filtered = df.copy()

if filter_rel != 'Todos':
    df_filtered = df_filtered[df_filtered['relevance'] == (filter_rel == 'Relevantes')]

if filter_youth != 'Todos':
    df_filtered = df_filtered[df_filtered['youth_related'] == (filter_youth == 'Sí')]

if filter_econ != 'Todos':
    df_filtered = df_filtered[df_filtered['economic_loss'] == (filter_econ == 'Sí')]

if filter_tragedy != 'Todos':
    if filter_tragedy == 'Con tragedia':
        df_filtered = df_filtered[
            (df_filtered['tragedy_impact'].notna()) &
            (df_filtered['tragedy_impact'] != 'No')
        ]
    else:
        df_filtered = df_filtered[
            (df_filtered['tragedy_impact'].isna()) |
            (df_filtered['tragedy_impact'] == 'No')
        ]

st.info(f"📊 Mostrando {len(df_filtered)} artículos de {len(df)} totales")

# Tabla
if not df_filtered.empty:
    # Preparar columnas para mostrar
    df_display = df_filtered[['title', 'newspaper', 'relevance', 'youth_related',
                               'economic_loss', 'tragedy_impact']].copy()

    df_display.columns = ['Título', 'Periódico', 'Relevante', 'Jóvenes',
                          'Pérd. Econ.', 'Tragedia']

    # Formatear booleanos
    df_display['Relevante'] = df_display['Relevante'].map({True: '✅', False: '❌', None: '⚪'})
    df_display['Jóvenes'] = df_display['Jóvenes'].map({True: '✅', False: '❌', None: '⚪'})
    df_display['Pérd. Econ.'] = df_display['Pérd. Econ.'].map({True: '✅', False: '❌', None: '⚪'})
    df_display['Título'] = df_display['Título'].str[:80] + '...'

    st.dataframe(
        df_display,
        use_container_width=True,
        hide_index=True,
        column_config={
            'Título': st.column_config.TextColumn('Título', width='large'),
            'Periódico': st.column_config.TextColumn('Periódico', width='medium'),
            'Relevante': st.column_config.TextColumn('Rel.', width='small'),
            'Jóvenes': st.column_config.TextColumn('Jóv.', width='small'),
            'Pérd. Econ.': st.column_config.TextColumn('P.E.', width='small'),
            'Tragedia': st.column_config.TextColumn('Tragedia', width='medium')
        }
    )

    # Exportar a CSV
    if st.button("📥 Descargar CSV", use_container_width=False):
        csv = df_filtered.to_csv(index=False)
        st.download_button(
            label="💾 Guardar como CSV",
            data=csv,
            file_name="analisis_multidimensional.csv",
            mime="text/csv"
        )

else:
    st.warning("No hay artículos que coincidan con los filtros seleccionados")
