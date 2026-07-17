"""
Página 14: Monitor de Progreso del Análisis Multidimensional

Muestra en tiempo real el progreso del análisis de artículos
y permite exportar reportes completos.
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Progreso Análisis",
    page_icon="⚙️",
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


def get_progress_stats():
    """Obtiene estadísticas de progreso del análisis"""
    conn = get_db_connection()
    cur = conn.cursor()

    stats = {}

    # Total de artículos con contenido
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE content IS NOT NULL AND LENGTH(content) > 0
    """)
    stats['total'] = cur.fetchone()[0]

    # Analizados
    cur.execute("SELECT COUNT(*) FROM articles WHERE multidim_analyzed = TRUE")
    stats['analyzed'] = cur.fetchone()[0]

    # Pendientes
    stats['pending'] = stats['total'] - stats['analyzed']

    # Progreso porcentual
    stats['progress_pct'] = (stats['analyzed'] / stats['total'] * 100) if stats['total'] > 0 else 0

    # Último analizado (timestamp)
    cur.execute("""
        SELECT MAX(multidim_analyzed_at) FROM articles
        WHERE multidim_analyzed = TRUE
    """)
    last_analyzed = cur.fetchone()[0]
    stats['last_analyzed'] = last_analyzed

    # Análisis por minuto (últimos 5 minutos)
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE multidim_analyzed = TRUE
          AND multidim_analyzed_at >= NOW() - INTERVAL '5 minutes'
    """)
    stats['last_5min'] = cur.fetchone()[0]

    # Estadísticas del análisis multidimensional
    cur.execute("""
        SELECT
            SUM(CASE WHEN relevance = TRUE THEN 1 ELSE 0 END) as relevantes,
            SUM(CASE WHEN economic_loss = TRUE THEN 1 ELSE 0 END) as con_perdida,
            SUM(CASE WHEN youth_related = TRUE THEN 1 ELSE 0 END) as jovenes,
            SUM(CASE WHEN tragedy_impact IS NOT NULL AND tragedy_impact != 'No' THEN 1 ELSE 0 END) as con_tragedia
        FROM articles
        WHERE multidim_analyzed = TRUE
    """)
    result = cur.fetchone()
    stats['relevantes'] = result[0] or 0
    stats['con_perdida'] = result[1] or 0
    stats['jovenes'] = result[2] or 0
    stats['con_tragedia'] = result[3] or 0

    cur.close()
    conn.close()

    return stats


# ══════════════════════════════════════════════════════════════
# UI PRINCIPAL
# ══════════════════════════════════════════════════════════════

st.title("⚙️ Monitor de Progreso - Análisis Multidimensional")
st.markdown("---")

# Auto-refresh cada 5 segundos si está habilitado
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = False

col_refresh1, col_refresh2 = st.columns([3, 1])

with col_refresh1:
    auto_refresh = st.checkbox("🔄 Auto-actualizar cada 5 segundos", value=st.session_state.auto_refresh)
    st.session_state.auto_refresh = auto_refresh

with col_refresh2:
    if st.button("🔄 Actualizar ahora", use_container_width=True):
        st.rerun()

if auto_refresh:
    time.sleep(5)
    st.rerun()

st.markdown("---")

# Cargar estadísticas
with st.spinner("Cargando estadísticas..."):
    stats = get_progress_stats()

# ── Progreso general ──────────────────────────────────────────
st.header("📊 Progreso General")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Artículos",
        stats['total'],
        delta=None
    )

with col2:
    st.metric(
        "✅ Analizados",
        stats['analyzed'],
        delta=f"{stats['progress_pct']:.1f}%"
    )

with col3:
    st.metric(
        "⏳ Pendientes",
        stats['pending'],
        delta=None
    )

with col4:
    # Calcular velocidad (artículos/minuto)
    velocity = stats['last_5min'] / 5 if stats['last_5min'] > 0 else 0
    eta_minutes = stats['pending'] / velocity if velocity > 0 else 0

    st.metric(
        "⚡ Velocidad",
        f"{velocity:.1f} art/min",
        delta=f"ETA: {int(eta_minutes)} min" if velocity > 0 else "En pausa"
    )

# Barra de progreso
st.progress(stats['progress_pct'] / 100)

if stats['last_analyzed']:
    st.caption(f"Último análisis: {stats['last_analyzed'].strftime('%Y-%m-%d %H:%M:%S')}")

st.markdown("---")

# ── Resultados del análisis ───────────────────────────────────
st.header("📈 Resultados Actuales")

if stats['analyzed'] > 0:
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        pct = (stats['relevantes'] / stats['analyzed'] * 100) if stats['analyzed'] > 0 else 0
        st.metric(
            "✅ Relevantes",
            stats['relevantes'],
            delta=f"{pct:.1f}%"
        )

    with col2:
        pct = (stats['con_perdida'] / stats['analyzed'] * 100) if stats['analyzed'] > 0 else 0
        st.metric(
            "💸 Pérdida Económica",
            stats['con_perdida'],
            delta=f"{pct:.1f}%"
        )

    with col3:
        pct = (stats['jovenes'] / stats['analyzed'] * 100) if stats['analyzed'] > 0 else 0
        st.metric(
            "👨‍🎓 Jóvenes",
            stats['jovenes'],
            delta=f"{pct:.1f}%"
        )

    with col4:
        pct = (stats['con_tragedia'] / stats['analyzed'] * 100) if stats['analyzed'] > 0 else 0
        st.metric(
            "⚠️ Con Tragedia",
            stats['con_tragedia'],
            delta=f"{pct:.1f}%"
        )
else:
    st.info("Aún no hay artículos analizados")

st.markdown("---")

# ── Estado del procesamiento ──────────────────────────────────
st.header("🔄 Estado del Procesamiento")

if stats['pending'] == 0:
    st.success("""
✅ **¡Procesamiento completado!**

Todos los artículos han sido analizados con el sistema multidimensional.
    """)
elif stats['last_5min'] > 0:
    st.info(f"""
🔄 **Procesamiento en curso**

Se están analizando artículos en este momento.
Velocidad actual: **{stats['last_5min']} artículos** en los últimos 5 minutos.
    """)
else:
    st.warning("""
⏸️ **Procesamiento pausado**

No se han procesado artículos en los últimos 5 minutos.

Para reanudar el procesamiento, ejecuta:
```bash
docker exec news-streamlit python scripts/backfill_all_auto.py
```
    """)

st.markdown("---")

# ── Exportar reporte ──────────────────────────────────────────
st.header("📥 Exportar Reporte Completo")

st.markdown("""
Descarga un archivo con **TODAS las etiquetas** de cada artículo:
- Información básica (título, contenido, periódico, fecha)
- Etiquetas de exploitation (Perplexity, Xiaomi, Nvidia, Mistral)
- Etiqueta manual
- Análisis multidimensional completo (4 dimensiones + razones)
""")

col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    st.metric("Artículos a exportar", stats['total'])

with col2:
    # Botón para generar y descargar Excel
    if st.button("📊 Generar Excel", type="primary", use_container_width=True):
        with st.spinner("Generando archivo Excel..."):
            try:
                from io import BytesIO

                # Query completa
                query = """
                    SELECT
                        id, url, newspaper, title, author, date_published,
                        content, word_count, search_query,
                        exploitation_type AS perplexity_exploitation,
                        exploitation_confidence AS perplexity_confidence,
                        exploitation_justification AS perplexity_justification,
                        exploitation_xiaomi_type AS xiaomi_exploitation,
                        exploitation_xiaomi_confidence AS xiaomi_confidence,
                        exploitation_nvidia_type AS nvidia_exploitation,
                        exploitation_nvidia_confidence AS nvidia_confidence,
                        exploitation_allen_type AS mistral_exploitation,
                        exploitation_allen_confidence AS mistral_confidence,
                        manual_label,
                        relevance AS multidim_relevance,
                        relevance_reason AS multidim_relevance_reason,
                        tragedy_impact AS multidim_tragedy_type,
                        tragedy_reason AS multidim_tragedy_reason,
                        economic_loss AS multidim_economic_loss,
                        economic_loss_reason AS multidim_economic_loss_reason,
                        youth_related AS multidim_youth_related,
                        youth_reason AS multidim_youth_reason,
                        multidim_analyzed, multidim_analyzed_at,
                        date_scraped, exploitation_analyzed, exploitation_analyzed_at
                    FROM articles
                    WHERE content IS NOT NULL
                    ORDER BY id ASC
                """

                conn = get_db_connection()
                df = pd.read_sql(query, conn)
                conn.close()

                # Convertir booleanos
                df['multidim_relevance'] = df['multidim_relevance'].map({True: 'Sí', False: 'No', None: 'N/A'})
                df['multidim_economic_loss'] = df['multidim_economic_loss'].map({True: 'Sí', False: 'No', None: 'N/A'})
                df['multidim_youth_related'] = df['multidim_youth_related'].map({True: 'Sí', False: 'No', None: 'N/A'})
                df = df.fillna('')

                # Crear Excel en memoria
                output = BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, sheet_name='Reporte Completo', index=False)

                output.seek(0)

                # Guardar en session_state para descarga
                st.session_state['excel_data'] = output.getvalue()
                st.success("✅ Archivo Excel generado")
                st.rerun()

            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

with col3:
    # Botón para generar y descargar CSV
    if st.button("📄 Generar CSV", use_container_width=True):
        with st.spinner("Generando archivo CSV..."):
            try:
                # Query completa
                query = """
                    SELECT
                        id, url, newspaper, title, author, date_published,
                        content, word_count, search_query,
                        exploitation_type AS perplexity_exploitation,
                        exploitation_confidence AS perplexity_confidence,
                        exploitation_justification AS perplexity_justification,
                        exploitation_xiaomi_type AS xiaomi_exploitation,
                        exploitation_xiaomi_confidence AS xiaomi_confidence,
                        exploitation_nvidia_type AS nvidia_exploitation,
                        exploitation_nvidia_confidence AS nvidia_confidence,
                        exploitation_allen_type AS mistral_exploitation,
                        exploitation_allen_confidence AS mistral_confidence,
                        manual_label,
                        relevance AS multidim_relevance,
                        relevance_reason AS multidim_relevance_reason,
                        tragedy_impact AS multidim_tragedy_type,
                        tragedy_reason AS multidim_tragedy_reason,
                        economic_loss AS multidim_economic_loss,
                        economic_loss_reason AS multidim_economic_loss_reason,
                        youth_related AS multidim_youth_related,
                        youth_reason AS multidim_youth_reason,
                        multidim_analyzed, multidim_analyzed_at,
                        date_scraped, exploitation_analyzed, exploitation_analyzed_at
                    FROM articles
                    WHERE content IS NOT NULL
                    ORDER BY id ASC
                """

                conn = get_db_connection()
                df = pd.read_sql(query, conn)
                conn.close()

                # Convertir booleanos
                df['multidim_relevance'] = df['multidim_relevance'].map({True: 'Sí', False: 'No', None: 'N/A'})
                df['multidim_economic_loss'] = df['multidim_economic_loss'].map({True: 'Sí', False: 'No', None: 'N/A'})
                df['multidim_youth_related'] = df['multidim_youth_related'].map({True: 'Sí', False: 'No', None: 'N/A'})
                df = df.fillna('')

                # Convertir a CSV
                csv_data = df.to_csv(index=False, encoding='utf-8-sig')

                # Guardar en session_state
                st.session_state['csv_data'] = csv_data
                st.success("✅ Archivo CSV generado")
                st.rerun()

            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

# Botones de descarga (aparecen después de generar)
if 'excel_data' in st.session_state:
    st.download_button(
        label="⬇️ Descargar Excel",
        data=st.session_state['excel_data'],
        file_name=f"reporte_completo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

if 'csv_data' in st.session_state:
    st.download_button(
        label="⬇️ Descargar CSV",
        data=st.session_state['csv_data'],
        file_name=f"reporte_completo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        use_container_width=True
    )

st.markdown("---")

# ── Comandos útiles ───────────────────────────────────────────
with st.expander("💻 Comandos Útiles", expanded=False):
    st.markdown("""
### Procesar todos los artículos pendientes:
```bash
docker exec news-streamlit python scripts/backfill_all_auto.py
```

### Procesar solo un batch de 50:
```bash
docker exec news-streamlit python scripts/backfill_batch_test.py
```

### Exportar reporte completo:
```bash
docker exec news-streamlit python scripts/export_complete_report.py
```

### Ver progreso en terminal:
```bash
docker exec news-postgres psql -U newsuser -d newsdb -c \
  "SELECT COUNT(*) as analizados FROM articles WHERE multidim_analyzed = TRUE"
```
    """)
