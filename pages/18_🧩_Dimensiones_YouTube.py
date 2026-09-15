"""
Página 18: Análisis Dimensional de YouTube (WP-1 Sección 3.2.2 – 3.2.4)

Pipeline completo sobre transcripts de video:
  1. Extracción de 9 dimensiones analíticas por video (LLM)
  2. Construcción temática (tema → video IDs) por dimensión
  3. Clasificación de entidades en la taxonomía de roles
"""

import streamlit as st
import pandas as pd
import psycopg2
import os
import sys
import io
from pathlib import Path
from collections import defaultdict
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.youtube_dimensional_analyzer import DIMENSIONS

load_dotenv()

st.set_page_config(page_title="Dimensiones YouTube", page_icon="🧩", layout="wide")


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


st.title("🧩 Análisis Dimensional de YouTube")
st.caption("WP-1 Sección 3.2.2–3.2.4 · Dimensiones analíticas · Construcción temática · Roles de entidades")
st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs([
    "1️⃣ Extracción Dimensional", "2️⃣ Construcción Temática", "3️⃣ Roles de Entidades", "📤 Exportar"
])

# ══════════════════════════════════════════════════════════════
# TAB 1: EXTRACCIÓN DIMENSIONAL
# ══════════════════════════════════════════════════════════════
with tab1:
    st.header("Extracción de las 9 Dimensiones Analíticas")
    st.caption("El WP-1 dice \"seven (7) dimensions\" en el texto pero la Tabla 2.4 lista 9. Se usan las 9: "
               "las secciones 3.2.3 y 3.2.4 del propio documento dependen de \"Entity and Role\" como "
               "dimensión extraída aquí, así que el \"seven\" es un error de redacción, no una opción real.")

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM youtube_videos
        WHERE transcript IS NOT NULL AND transcript_available = TRUE
          AND (dimensional_analyzed = FALSE OR dimensional_analyzed IS NULL)
    """)
    pending = cur.fetchone()[0]
    cur.execute("""
        SELECT COUNT(*) FROM youtube_videos WHERE dimensional_analyzed = TRUE
    """)
    analyzed = cur.fetchone()[0]
    cur.close()
    conn.close()

    col1, col2 = st.columns(2)
    col1.metric("Videos analizados", analyzed)
    col2.metric("Videos pendientes (con transcript)", pending)

    if pending > 0:
        batch_size = st.number_input("Videos a procesar en este lote:", min_value=1, max_value=100, value=10)

        if st.button("🤖 Ejecutar Extracción Dimensional", type="primary"):
            try:
                from modules.youtube_dimensional_analyzer import YouTubeDimensionalAnalyzer
                analyzer = YouTubeDimensionalAnalyzer()
            except Exception as e:
                st.error(f"❌ Error al inicializar el analizador: {e}")
                st.stop()

            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT video_id, transcript FROM youtube_videos
                WHERE transcript IS NOT NULL AND transcript_available = TRUE
                  AND (dimensional_analyzed = FALSE OR dimensional_analyzed IS NULL)
                LIMIT %s
            """, (batch_size,))
            videos = cur.fetchall()
            cur.close()
            conn.close()

            progress = st.progress(0)
            status = st.empty()
            success_count = 0
            error_count = 0

            conn = get_db_connection()
            cur = conn.cursor()

            for i, (video_id, transcript) in enumerate(videos):
                status.text(f"Analizando {video_id} ({i+1}/{len(videos)})...")
                result = analyzer.analyze_transcript(video_id, transcript)

                if result['success']:
                    try:
                        for ext in result['extractions']:
                            cur.execute("""
                                INSERT INTO youtube_dimension_extractions
                                    (video_id, dimension, keyword, quote, reasoning)
                                VALUES (%s, %s, %s, %s, %s)
                            """, (video_id, ext['dimension'], ext['keyword'], ext['quote'], ext['reasoning']))

                        cur.execute("""
                            UPDATE youtube_videos
                            SET dimensional_analyzed = TRUE,
                                dimensional_analyzed_at = CURRENT_TIMESTAMP,
                                dimensional_incomplete = %s
                            WHERE video_id = %s
                        """, (result.get('incomplete_dimensions', []), video_id))
                        conn.commit()
                        success_count += 1
                    except Exception as e:
                        conn.rollback()
                        error_count += 1
                        st.warning(f"⚠️ Error al guardar {video_id}: {e}")
                else:
                    error_count += 1
                    st.warning(f"⚠️ {video_id}: {result.get('error')}")

                progress.progress((i + 1) / len(videos))

            cur.close()
            conn.close()
            status.empty()
            st.success(f"✅ {success_count} videos analizados, {error_count} con error")
            st.rerun()

    st.markdown("---")
    st.subheader("📋 Extracciones registradas")

    conn = get_db_connection()
    df_ext = pd.read_sql("""
        SELECT video_id, dimension, keyword, quote, reasoning, created_at
        FROM youtube_dimension_extractions
        ORDER BY created_at DESC LIMIT 200
    """, conn)
    conn.close()

    if df_ext.empty:
        st.info("Aún no hay extracciones registradas.")
    else:
        selected_dim = st.selectbox("Filtrar por dimensión:", ['Todas'] + list(DIMENSIONS.keys()))
        df_show = df_ext if selected_dim == 'Todas' else df_ext[df_ext['dimension'] == selected_dim]
        st.dataframe(df_show, use_container_width=True, hide_index=True)

    # Videos con dimensiones incompletas (revisión manual, WP-1 3.2.2.5.4)
    conn = get_db_connection()
    df_incomplete = pd.read_sql("""
        SELECT video_id, title, dimensional_incomplete
        FROM youtube_videos
        WHERE dimensional_incomplete IS NOT NULL AND array_length(dimensional_incomplete, 1) > 0
    """, conn)
    conn.close()

    if not df_incomplete.empty:
        st.warning(f"⚠️ {len(df_incomplete)} videos con dimensiones incompletas — requieren revisión manual")
        st.dataframe(df_incomplete, use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════
# TAB 2: CONSTRUCCIÓN TEMÁTICA
# ══════════════════════════════════════════════════════════════
with tab2:
    st.header("Construcción Temática (tema → video IDs)")

    dimension_choice = st.selectbox("Dimensión a tematizar:", list(DIMENSIONS.keys()), key="theme_dim")

    conn = get_db_connection()
    df_dim = pd.read_sql("""
        SELECT video_id, keyword, quote, reasoning
        FROM youtube_dimension_extractions
        WHERE dimension = %(dim)s
    """, conn, params={'dim': dimension_choice})
    conn.close()

    st.info(f"📊 {len(df_dim)} extracciones disponibles para la dimensión **{dimension_choice}**")

    if len(df_dim) >= 3 and st.button("🧠 Generar Temas", type="primary"):
        try:
            from modules.youtube_theme_builder import YouTubeThemeBuilder
            builder = YouTubeThemeBuilder()
        except Exception as e:
            st.error(f"❌ Error al inicializar: {e}")
            st.stop()

        with st.spinner("Induciendo temas con LLM..."):
            extractions = df_dim.to_dict('records')
            result = builder.build_themes(dimension_choice, extractions)

        if result['success']:
            conn = get_db_connection()
            cur = conn.cursor()
            for theme in result['themes']:
                cur.execute("""
                    INSERT INTO youtube_themes (dimension, theme_label, verbatim_quotes, video_ids)
                    VALUES (%s, %s, %s, %s)
                """, (dimension_choice, theme['theme_label'], theme.get('verbatim_quotes', []), theme['video_ids']))
            conn.commit()
            cur.close()
            conn.close()
            st.success(f"✅ {len(result['themes'])} temas generados y guardados")
            st.rerun()
        else:
            st.error(f"❌ {result.get('error')}")

    st.markdown("---")
    st.subheader(f"📋 Temas guardados — {dimension_choice}")

    conn = get_db_connection()
    df_themes = pd.read_sql("""
        SELECT id, theme_label, verbatim_quotes, video_ids, reviewed, created_at
        FROM youtube_themes WHERE dimension = %(dim)s ORDER BY created_at DESC
    """, conn, params={'dim': dimension_choice})
    conn.close()

    if df_themes.empty:
        st.info("Aún no hay temas generados para esta dimensión.")
    else:
        for _, row in df_themes.iterrows():
            with st.expander(f"📌 {row['theme_label']} ({len(row['video_ids'])} videos)"):
                st.write("**Videos de soporte:**", ", ".join(row['video_ids']))
                st.write("**Quotes verbatim:**")
                for q in (row['verbatim_quotes'] or []):
                    st.caption(f"“{q}”")
                reviewed = st.checkbox("Revisado/curado manualmente", value=row['reviewed'], key=f"rev_{row['id']}")
                if reviewed != row['reviewed']:
                    conn = get_db_connection()
                    cur = conn.cursor()
                    cur.execute("UPDATE youtube_themes SET reviewed = %s WHERE id = %s", (reviewed, row['id']))
                    conn.commit()
                    cur.close()
                    conn.close()

# ══════════════════════════════════════════════════════════════
# TAB 3: ROLES DE ENTIDADES
# ══════════════════════════════════════════════════════════════
with tab3:
    st.header("Clasificación de Entidades en Taxonomía de Roles")
    st.caption("ARCHITECT · OPERATOR · TARGET · RECRUITER · ENABLER · SUPPORT · ENFORCER")

    conn = get_db_connection()
    df_entities = pd.read_sql("""
        SELECT video_id, keyword, quote, reasoning
        FROM youtube_dimension_extractions
        WHERE dimension = 'entity_and_role' AND keyword IS NOT NULL AND keyword != ''
    """, conn)
    conn.close()

    # Entidades ya clasificadas (para no repetir)
    conn = get_db_connection()
    df_classified = pd.read_sql("SELECT DISTINCT entity_name FROM youtube_entity_roles", conn)
    conn.close()
    classified_names = set(df_classified['entity_name']) if not df_classified.empty else set()

    unique_entities = sorted(set(df_entities['keyword']) - classified_names) if not df_entities.empty else []

    st.info(f"📊 {len(unique_entities)} entidades únicas sin clasificar de {df_entities['keyword'].nunique() if not df_entities.empty else 0} totales")

    if unique_entities and st.button("🏷️ Clasificar Entidades Pendientes", type="primary"):
        try:
            from modules.youtube_entity_role_classifier import YouTubeEntityRoleClassifier
            classifier = YouTubeEntityRoleClassifier()
        except Exception as e:
            st.error(f"❌ Error al inicializar: {e}")
            st.stop()

        entities_evidence = defaultdict(list)
        for _, row in df_entities[df_entities['keyword'].isin(unique_entities)].iterrows():
            entities_evidence[row['keyword']].append({
                'video_id': row['video_id'], 'quote': row['quote'], 'reasoning': row['reasoning']
            })

        progress = st.progress(0)
        status = st.empty()
        conn = get_db_connection()
        cur = conn.cursor()
        saved = 0

        items = list(entities_evidence.items())
        for i, (entity_name, evidence) in enumerate(items):
            status.text(f"Clasificando: {entity_name} ({i+1}/{len(items)})")
            result = classifier.classify_entity(entity_name, evidence)

            if result['success']:
                for role in result['roles']:
                    cur.execute("""
                        INSERT INTO youtube_entity_roles (entity_name, role, video_ids, justification)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (entity_name, role) DO UPDATE
                        SET video_ids = EXCLUDED.video_ids, justification = EXCLUDED.justification
                    """, (entity_name, role, result['video_ids'], result['justification']))
                conn.commit()
                saved += 1

            progress.progress((i + 1) / len(items))

        cur.close()
        conn.close()
        status.empty()
        st.success(f"✅ {saved}/{len(items)} entidades clasificadas")
        st.rerun()

    st.markdown("---")
    st.subheader("📋 Entidades Clasificadas")

    conn = get_db_connection()
    df_roles = pd.read_sql("""
        SELECT entity_name, role, video_ids, justification, reviewed
        FROM youtube_entity_roles ORDER BY entity_name
    """, conn)
    conn.close()

    if df_roles.empty:
        st.info("Aún no hay entidades clasificadas.")
    else:
        role_filter = st.selectbox("Filtrar por rol:", ['Todos'] + list(df_roles['role'].unique()))
        df_show = df_roles if role_filter == 'Todos' else df_roles[df_roles['role'] == role_filter]
        st.dataframe(df_show, use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════
# TAB 4: EXPORTAR
# ══════════════════════════════════════════════════════════════
with tab4:
    st.header("📤 Exportar a Excel (formato Tabla 2.6 del WP-1)")
    st.caption("Una hoja por dimensión: Theme | Verbatim quote | Theme source (video IDs)")

    if st.button("Generar Excel"):
        conn = get_db_connection()
        df_all_themes = pd.read_sql("SELECT * FROM youtube_themes ORDER BY dimension, theme_label", conn)
        df_all_roles = pd.read_sql("SELECT * FROM youtube_entity_roles ORDER BY entity_name, role", conn)
        conn.close()

        if df_all_themes.empty and df_all_roles.empty:
            st.warning("No hay temas ni roles generados todavía.")
        else:
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                for dim in df_all_themes['dimension'].unique() if not df_all_themes.empty else []:
                    sheet_df = df_all_themes[df_all_themes['dimension'] == dim][
                        ['theme_label', 'verbatim_quotes', 'video_ids']
                    ].copy()
                    sheet_df['verbatim_quotes'] = sheet_df['verbatim_quotes'].apply(
                        lambda x: ' || '.join(x) if isinstance(x, list) else x)
                    sheet_df['video_ids'] = sheet_df['video_ids'].apply(
                        lambda x: ', '.join(x) if isinstance(x, list) else x)
                    sheet_df.columns = ['Theme', 'Verbatim quote', 'Theme source']
                    sheet_df.to_excel(writer, sheet_name=dim[:31], index=False)

                if not df_all_roles.empty:
                    roles_export = df_all_roles.copy()
                    roles_export['video_ids'] = roles_export['video_ids'].apply(
                        lambda x: ', '.join(x) if isinstance(x, list) else x)
                    roles_export.to_excel(writer, sheet_name='entity_roles', index=False)

            st.download_button(
                "⬇️ Descargar Excel",
                data=buffer.getvalue(),
                file_name="youtube_wp1_analysis.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
