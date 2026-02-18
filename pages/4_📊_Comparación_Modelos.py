"""
Página 4: Comparación de Modelos de Etiquetado
Compara las etiquetas asignadas por los 4 modelos (Perplexity, Xiaomi, Nvidia, DeepSeek)
"""

import streamlit as st
import psycopg2
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Comparación de Modelos",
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
def load_comparison_data():
    """Carga artículos analizados por al menos 2 modelos"""
    conn = get_db_connection()

    query = """
        SELECT
            a.id,
            a.newspaper,
            a.title,
            a.date_published,
            a.word_count,
            -- Perplexity
            a.exploitation_type as perplexity_type,
            a.exploitation_confidence as perplexity_confidence,
            a.exploitation_justification as perplexity_justification,
            -- Xiaomi
            a.exploitation_xiaomi_type as xiaomi_type,
            a.exploitation_xiaomi_confidence as xiaomi_confidence,
            a.exploitation_xiaomi_justification as xiaomi_justification,
            -- Nvidia
            a.exploitation_nvidia_type as nvidia_type,
            a.exploitation_nvidia_confidence as nvidia_confidence,
            a.exploitation_nvidia_justification as nvidia_justification,
            -- Mistral (usando columnas allen)
            a.exploitation_allen_type as mistral_type,
            a.exploitation_allen_confidence as mistral_confidence,
            a.exploitation_allen_justification as mistral_justification,
            -- Conteo de modelos
            (CASE WHEN a.exploitation_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_xiaomi_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_nvidia_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_allen_analyzed THEN 1 ELSE 0 END) as models_count
        FROM articles a
        WHERE a.content IS NOT NULL
        AND (
            (CASE WHEN a.exploitation_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_xiaomi_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_nvidia_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_allen_analyzed THEN 1 ELSE 0 END) >= 2
        )
        ORDER BY a.date_scraped DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


# Título
st.title("📊 Comparación de Modelos de Etiquetado")
st.markdown("Compara las etiquetas de **Perplexity**, **Xiaomi**, **Nvidia** y **Mistral**")
st.markdown("---")

# Cargar datos
with st.spinner("Cargando comparaciones..."):
    df = load_comparison_data()

if df.empty:
    st.warning("⚠️ No hay artículos analizados por al menos 2 modelos")
    st.info("💡 Ve a la **Página 3 - Etiquetar OpenRouter** o **Página 10 - Etiquetar Exploitation** para analizar artículos primero")
    st.stop()

# Mapeo de tipos
type_labels = {
    'online_loan': '🏦 Préstamos Online',
    'gambling': '🎰 Apuestas Online',
    'investment_fraud': '💰 Fraude de Inversión',
    'in_game_purchase': '🎮 Compras en Juegos',
    'multiple': '🔀 Múltiple',
    'none': '⚪ Ninguno'
}

# ============================================
# MÉTRICAS GENERALES
# ============================================

st.header("📈 Estadísticas Generales")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Artículos", len(df))

with col2:
    # Artículos analizados por los 4 modelos
    all_4 = len(df[df['models_count'] == 4])
    st.metric("Analizados por 4 modelos", all_4)

with col3:
    # Concordancia total (los 4 modelos coinciden)
    if all_4 > 0:
        df_all4 = df[df['models_count'] == 4].copy()
        concordance = df_all4[
            (df_all4['perplexity_type'] == df_all4['xiaomi_type']) &
            (df_all4['perplexity_type'] == df_all4['nvidia_type']) &
            (df_all4['perplexity_type'] == df_all4['mistral_type'])
        ]
        concordance_pct = round(len(concordance) / all_4 * 100, 1)
        st.metric("Concordancia Total", f"{concordance_pct}%", f"{len(concordance)}/{all_4}")
    else:
        st.metric("Concordancia Total", "N/A")

with col4:
    # Promedio de confianza
    confidences = []
    for col in ['perplexity_confidence', 'xiaomi_confidence', 'nvidia_confidence', 'mistral_confidence']:
        confidences.extend(df[col].dropna().tolist())

    if confidences:
        avg_conf = round(sum(confidences) / len(confidences) * 100, 1)
        st.metric("Confianza Promedio", f"{avg_conf}%")
    else:
        st.metric("Confianza Promedio", "N/A")

st.markdown("---")

# ============================================
# COMPARACIÓN DE ETIQUETAS
# ============================================

st.header("🔍 Comparación de Etiquetas por Artículo")

# Filtros
col1, col2, col3 = st.columns(3)

with col1:
    filter_models = st.selectbox(
        "Filtrar por cantidad de modelos:",
        ["Todos", "4 modelos", "3 modelos", "2 modelos"]
    )

with col2:
    filter_agreement = st.selectbox(
        "Filtrar por concordancia:",
        ["Todos", "Todos coinciden", "Hay diferencias"]
    )

with col3:
    filter_type = st.selectbox(
        "Filtrar por tipo:",
        ["Todos"] + list(type_labels.values())
    )

# Aplicar filtros
df_filtered = df.copy()

if filter_models != "Todos":
    models_count = int(filter_models.split()[0])
    df_filtered = df_filtered[df_filtered['models_count'] == models_count]

if filter_agreement == "Todos coinciden":
    df_filtered = df_filtered[
        (df_filtered['perplexity_type'] == df_filtered['xiaomi_type']) &
        (df_filtered['perplexity_type'] == df_filtered['nvidia_type']) &
        (df_filtered['perplexity_type'] == df_filtered['mistral_type'])
    ]
elif filter_agreement == "Hay diferencias":
    df_filtered = df_filtered[
        ~((df_filtered['perplexity_type'] == df_filtered['xiaomi_type']) &
          (df_filtered['perplexity_type'] == df_filtered['nvidia_type']) &
          (df_filtered['perplexity_type'] == df_filtered['mistral_type']))
    ]

if filter_type != "Todos":
    type_key = [k for k, v in type_labels.items() if v == filter_type][0]
    df_filtered = df_filtered[
        (df_filtered['perplexity_type'] == type_key) |
        (df_filtered['xiaomi_type'] == type_key) |
        (df_filtered['nvidia_type'] == type_key) |
        (df_filtered['mistral_type'] == type_key)
    ]

st.subheader(f"📄 Artículos Filtrados ({len(df_filtered)} encontrados)")

if df_filtered.empty:
    st.info("No se encontraron artículos con los filtros seleccionados")
else:
    # Mostrar tabla comparativa
    for idx, row in df_filtered.iterrows():
        with st.expander(f"📰 {row['title'][:100]}... ({row['newspaper']})"):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"**Título:** {row['title']}")
                st.markdown(f"**Periódico:** {row['newspaper']}")
                st.markdown(f"**Palabras:** {row['word_count']}")

            with col2:
                st.markdown(f"**Modelos:** {row['models_count']}/4")

                # Verificar concordancia
                types = [row['perplexity_type'], row['xiaomi_type'], row['nvidia_type'], row['mistral_type']]
                types = [t for t in types if t is not None]

                if len(set(types)) == 1:
                    st.success("✅ Todos coinciden")
                else:
                    st.warning("⚠️ Hay diferencias")

            st.markdown("---")

            # Tabla de comparación
            st.markdown("### 🤖 Etiquetas por Modelo:")

            comparison_data = []

            if row['perplexity_type']:
                comparison_data.append({
                    'Modelo': '🔵 Perplexity',
                    'Tipo': type_labels.get(row['perplexity_type'], row['perplexity_type']),
                    'Confianza': f"{row['perplexity_confidence']*100:.0f}%" if row['perplexity_confidence'] else 'N/A',
                    'Justificación': row['perplexity_justification'][:100] + '...' if row['perplexity_justification'] else 'N/A'
                })

            if row['xiaomi_type']:
                comparison_data.append({
                    'Modelo': '🟡 Xiaomi',
                    'Tipo': type_labels.get(row['xiaomi_type'], row['xiaomi_type']),
                    'Confianza': f"{row['xiaomi_confidence']*100:.0f}%" if row['xiaomi_confidence'] else 'N/A',
                    'Justificación': row['xiaomi_justification'][:100] + '...' if row['xiaomi_justification'] else 'N/A'
                })

            if row['nvidia_type']:
                comparison_data.append({
                    'Modelo': '🟢 Nvidia',
                    'Tipo': type_labels.get(row['nvidia_type'], row['nvidia_type']),
                    'Confianza': f"{row['nvidia_confidence']*100:.0f}%" if row['nvidia_confidence'] else 'N/A',
                    'Justificación': row['nvidia_justification'][:100] + '...' if row['nvidia_justification'] else 'N/A'
                })

            if row['mistral_type']:
                comparison_data.append({
                    'Modelo': '🔴 Mistral',
                    'Tipo': type_labels.get(row['mistral_type'], row['mistral_type']),
                    'Confianza': f"{row['mistral_confidence']*100:.0f}%" if row['mistral_confidence'] else 'N/A',
                    'Justificación': row['mistral_justification'][:100] + '...' if row['mistral_justification'] else 'N/A'
                })

            comp_df = pd.DataFrame(comparison_data)
            st.dataframe(comp_df, use_container_width=True, hide_index=True)

st.markdown("---")

# ============================================
# ANÁLISIS DE CONCORDANCIA
# ============================================

st.header("📊 Análisis de Concordancia")

# Solo artículos con 4 modelos
df_complete = df[df['models_count'] == 4].copy()

if len(df_complete) > 0:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Concordancia por Tipo")

        # Calcular concordancia para cada tipo
        concordance_by_type = []

        for type_key, type_label in type_labels.items():
            # Artículos donde al menos un modelo dice ese tipo
            df_type = df_complete[
                (df_complete['perplexity_type'] == type_key) |
                (df_complete['xiaomi_type'] == type_key) |
                (df_complete['nvidia_type'] == type_key) |
                (df_complete['mistral_type'] == type_key)
            ]

            if len(df_type) > 0:
                # De esos, cuántos tienen concordancia total
                concordant = df_type[
                    (df_type['perplexity_type'] == type_key) &
                    (df_type['xiaomi_type'] == type_key) &
                    (df_type['nvidia_type'] == type_key) &
                    (df_type['mistral_type'] == type_key)
                ]

                pct = round(len(concordant) / len(df_type) * 100, 1)

                concordance_by_type.append({
                    'Tipo': type_label,
                    'Total': len(df_type),
                    'Concordantes': len(concordant),
                    'Porcentaje': pct
                })

        if concordance_by_type:
            conc_df = pd.DataFrame(concordance_by_type)

            fig = px.bar(
                conc_df,
                x='Tipo',
                y='Porcentaje',
                title='Porcentaje de Concordancia por Tipo',
                labels={'Porcentaje': 'Concordancia (%)'},
                color='Porcentaje',
                color_continuous_scale='greens'
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Matriz de Confusión")

        # Comparar Perplexity vs otros modelos
        st.markdown("**Perplexity vs Otros Modelos:**")

        models = {
            'Xiaomi': 'xiaomi_type',
            'Nvidia': 'nvidia_type',
            'Mistral': 'mistral_type'
        }

        for model_name, col_name in models.items():
            matches = len(df_complete[df_complete['perplexity_type'] == df_complete[col_name]])
            total = len(df_complete)
            pct = round(matches / total * 100, 1)

            st.metric(
                f"Perplexity vs {model_name}",
                f"{pct}%",
                f"{matches}/{total} coinciden"
            )
else:
    st.info("📊 No hay artículos analizados por los 4 modelos aún")

st.markdown("---")

# ============================================
# EXPORTAR DATOS
# ============================================

st.header("📥 Exportar Comparación")

col1, col2, col3 = st.columns(3)

with col2:
    # Preparar CSV con comparación
    export_df = df_filtered.copy()

    # Renombrar columnas para export
    export_df = export_df[[
        'id', 'newspaper', 'title', 'date_published', 'word_count',
        'perplexity_type', 'perplexity_confidence',
        'xiaomi_type', 'xiaomi_confidence',
        'nvidia_type', 'nvidia_confidence',
        'mistral_type', 'mistral_confidence',
        'models_count'
    ]]

    export_df.columns = [
        'ID', 'Periódico', 'Título', 'Fecha', 'Palabras',
        'Perplexity Tipo', 'Perplexity Confianza',
        'Xiaomi Tipo', 'Xiaomi Confianza',
        'Nvidia Tipo', 'Nvidia Confianza',
        'Mistral Tipo', 'Mistral Confianza',
        'Modelos Analizados'
    ]

    csv = '\ufeff' + export_df.to_csv(index=False)
    csv_bytes = csv.encode('utf-8')

    st.download_button(
        label="📥 Descargar Comparación (CSV)",
        data=csv_bytes,
        file_name=f'comparacion_modelos_{pd.Timestamp.now().strftime("%Y%m%d")}.csv',
        mime='text/csv',
        use_container_width=True
    )

st.markdown("---")
st.caption("💡 Compara las etiquetas de 4 modelos: Perplexity (pago) + Xiaomi, Nvidia, Mistral (gratis)")
