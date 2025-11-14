"""
Página 6: Etiquetado Manual de Framing
Permite etiquetar artículos manualmente para crear dataset de entrenamiento
"""
import streamlit as st
import psycopg2
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime
import time

# Agregar directorio raíz al path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.perplexity_extractor import PerplexityExtractor

load_dotenv()

st.set_page_config(
    page_title="Etiquetar Framing",
    page_icon="🏷️",
    layout="wide"
)

# Función para conectar a la base de datos
@st.cache_resource
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST'),
        port=os.getenv('POSTGRES_PORT'),
        database=os.getenv('POSTGRES_DB'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD')
    )

def get_unlabeled_articles(conn, newspaper=None, limit=100):
    """Obtiene artículos sin etiquetar"""
    cursor = conn.cursor()

    query = """
        SELECT a.id, a.newspaper, a.title, a.content, a.date_published, a.word_count
        FROM articles a
        LEFT JOIN training_framing tf ON a.id = tf.article_id
        WHERE tf.id IS NULL
        AND a.content IS NOT NULL
        AND LENGTH(a.content) > 100
    """

    if newspaper:
        query += " AND a.newspaper = %s"
        query += " ORDER BY a.date_scraped DESC LIMIT %s"
        cursor.execute(query, (newspaper, limit))
    else:
        query += " ORDER BY a.date_scraped DESC LIMIT %s"
        cursor.execute(query, (limit,))

    results = cursor.fetchall()
    cursor.close()

    return results

def get_labeled_articles(conn, frame_label=None):
    """Obtiene artículos ya etiquetados"""
    cursor = conn.cursor()

    query = """
        SELECT
            a.id, a.newspaper, a.title, a.content,
            tf.frame_label, tf.labeled_at, tf.confidence, tf.notes
        FROM training_framing tf
        JOIN articles a ON tf.article_id = a.id
    """

    if frame_label:
        query += " WHERE tf.frame_label = %s"
        query += " ORDER BY tf.labeled_at DESC"
        cursor.execute(query, (frame_label,))
    else:
        query += " ORDER BY tf.labeled_at DESC"
        cursor.execute(query)

    results = cursor.fetchall()
    cursor.close()

    return results

def save_label(conn, article_id, frame_label, confidence='high', notes=''):
    """Guarda etiqueta de framing en training_framing Y en articles.frame"""
    cursor = conn.cursor()

    try:
        # 1. Guardar en training_framing (para dataset de entrenamiento)
        cursor.execute("""
            INSERT INTO training_framing (article_id, frame_label, confidence, notes)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (article_id)
            DO UPDATE SET
                frame_label = EXCLUDED.frame_label,
                confidence = EXCLUDED.confidence,
                notes = EXCLUDED.notes,
                labeled_at = CURRENT_TIMESTAMP
        """, (article_id, frame_label, confidence, notes))

        # 2. Actualizar también articles.frame para que sea visible en la tabla
        # Mapear confidence text a float
        confidence_map = {'high': 0.9, 'medium': 0.7, 'low': 0.5}
        confidence_value = confidence_map.get(confidence, 0.7)

        cursor.execute("""
            UPDATE articles
            SET frame = %s,
                frame_confidence = %s,
                frame_analyzed = TRUE
            WHERE id = %s
        """, (frame_label, confidence_value, article_id))

        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        st.error(f"Error al guardar etiqueta: {e}")
        return False

def delete_label(conn, article_id):
    """Elimina etiqueta de un artículo de training_framing Y de articles.frame"""
    cursor = conn.cursor()

    try:
        # 1. Eliminar de training_framing
        cursor.execute("DELETE FROM training_framing WHERE article_id = %s", (article_id,))

        # 2. Limpiar también de articles.frame
        cursor.execute("""
            UPDATE articles
            SET frame = NULL,
                frame_confidence = NULL,
                frame_analyzed = FALSE
            WHERE id = %s
        """, (article_id,))

        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        st.error(f"Error al eliminar etiqueta: {e}")
        return False

def get_labeling_stats(conn):
    """Obtiene estadísticas de etiquetado"""
    cursor = conn.cursor()

    # Total artículos
    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL AND LENGTH(content) > 100")
    total_articles = cursor.fetchone()[0]

    # Total etiquetados
    cursor.execute("SELECT COUNT(*) FROM training_framing")
    total_labeled = cursor.fetchone()[0]

    # Por categoría
    cursor.execute("""
        SELECT frame_label, COUNT(*) as count
        FROM training_framing
        GROUP BY frame_label
        ORDER BY count DESC
    """)
    by_label = cursor.fetchall()

    cursor.close()

    return {
        'total_articles': total_articles,
        'total_labeled': total_labeled,
        'total_unlabeled': total_articles - total_labeled,
        'by_label': dict(by_label)
    }

# =====================
# INTERFAZ PRINCIPAL
# =====================

st.title("🏷️ Etiquetado Manual de Framing")

st.markdown("""
Esta página permite etiquetar artículos (manual o automáticamente) para crear un dataset de entrenamiento
para el clasificador de framing.

### 📋 Tipos de Framing (4 categorías):

1. **🔴 Victimización** (`victimization`)
   - Presenta a los jóvenes como **víctimas** de circunstancias externas
   - Sin agencia, pasivos, afectados por el sistema/sociedad
   - Ejemplo: "Jóvenes caen en las garras del chulco por falta de empleo"

2. **🔵 Responsabilidad** (`responsibility`)
   - Presenta a los jóvenes como **responsables/culpables** de su situación
   - Con agencia, activos, tomadores de decisiones
   - Ejemplo: "Jóvenes se endeudan por consumo irresponsable"

3. **🟣 Mixto** (`both`)
   - Combina **ambos enfoques** en el mismo artículo
   - Ejemplo: "Crisis empuja a jóvenes al chulco, pero algunos lo normalizan"

4. **⚪ Ninguno** (`none`)
   - No presenta ningún encuadre claro
   - Puramente informativo, sin marco narrativo
   - Ejemplo: "Estadísticas de desempleo en Ecuador 2024"
""")

# Conectar a base de datos
try:
    conn = get_db_connection()
except Exception as e:
    st.error(f"❌ Error al conectar con la base de datos: {e}")
    st.stop()

# Obtener estadísticas
stats = get_labeling_stats(conn)

# Mostrar estadísticas
st.subheader("📊 Estadísticas de Etiquetado")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Artículos", stats['total_articles'])

with col2:
    st.metric("Etiquetados", stats['total_labeled'])

with col3:
    st.metric("Pendientes", stats['total_unlabeled'])

with col4:
    progress = (stats['total_labeled'] / stats['total_articles'] * 100) if stats['total_articles'] > 0 else 0
    st.metric("Progreso", f"{progress:.1f}%")

# Distribución por etiqueta
if stats['by_label']:
    st.markdown("**Distribución por Etiqueta:**")
    col1, col2, col3, col4 = st.columns(4)

    labels_info = {
        'victimization': ('Victimización', col1, '🔴'),
        'responsibility': ('Responsabilidad', col2, '🔵'),
        'both': ('Ambos', col3, '🟣'),
        'none': ('Ninguno', col4, '⚪')
    }

    for label_key, (label_name, col, emoji) in labels_info.items():
        count = stats['by_label'].get(label_key, 0)
        with col:
            st.metric(f"{emoji} {label_name}", count)

st.divider()

# Pestañas
tab1, tab2, tab3 = st.tabs([
    "📝 Etiquetar Manual",
    "🤖 Etiquetar Automático (Perplexity)",
    "📋 Revisar Etiquetados"
])

# =====================
# TAB 1: ETIQUETAR
# =====================

with tab1:
    st.subheader("Etiquetar Artículos Nuevos")

    # Verificar si hay artículos en la base de datos
    if stats['total_articles'] == 0:
        st.warning("""
        ⚠️ No hay artículos en la base de datos todavía.

        **Pasos para comenzar:**
        1. Ve a la página **"🔍 Buscar URLs"** para encontrar artículos
        2. Ve a la página **"📰 Web Scraping"** para scrapear los artículos
        3. Regresa aquí para etiquetar los artículos
        """)
        st.stop()

    # Filtros
    col1, col2 = st.columns([2, 1])

    with col1:
        # Obtener lista de periódicos
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT newspaper FROM articles ORDER BY newspaper")
        newspapers_result = cursor.fetchall()
        cursor.close()

        newspapers = ['Todos'] + [row[0] for row in newspapers_result] if newspapers_result else ['Todos']
        selected_newspaper = st.selectbox("Filtrar por periódico", newspapers)

    with col2:
        articles_to_load = st.number_input("Artículos a cargar", min_value=10, max_value=500, value=50)

    # Cargar artículos sin etiquetar
    newspaper_filter = None if selected_newspaper == 'Todos' else selected_newspaper
    unlabeled = get_unlabeled_articles(conn, newspaper_filter, articles_to_load)

    if not unlabeled:
        st.info("✅ ¡Todos los artículos han sido etiquetados!")
    else:
        st.success(f"📰 Encontrados {len(unlabeled)} artículos sin etiquetar")

        # Inicializar índice en session_state
        if 'current_article_idx' not in st.session_state:
            st.session_state.current_article_idx = 0

        # Asegurar que el índice esté en rango válido
        if st.session_state.current_article_idx >= len(unlabeled):
            st.session_state.current_article_idx = 0

        # Controles de navegación
        col1, col2, col3 = st.columns([1, 2, 1])

        with col1:
            if st.button("⬅️ Anterior", disabled=st.session_state.current_article_idx == 0):
                st.session_state.current_article_idx -= 1
                st.rerun()

        with col2:
            st.write(f"Artículo {st.session_state.current_article_idx + 1} de {len(unlabeled)}")

        with col3:
            if st.button("➡️ Siguiente", disabled=st.session_state.current_article_idx >= len(unlabeled) - 1):
                st.session_state.current_article_idx += 1
                st.rerun()

        # Mostrar artículo actual
        article = unlabeled[st.session_state.current_article_idx]
        article_id, newspaper, title, content, date_pub, word_count = article

        st.markdown("---")

        # Información del artículo
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**Periódico:** {newspaper}")
        with col2:
            st.write(f"**Fecha:** {date_pub}")
        with col3:
            st.write(f"**Palabras:** {word_count}")

        # Título
        st.markdown(f"### {title}")

        # Contenido (truncado si es muy largo)
        content_preview = content[:3000] + "..." if len(content) > 3000 else content
        st.markdown(f"**Contenido:**\n\n{content_preview}")

        if len(content) > 3000:
            with st.expander("📄 Ver contenido completo"):
                st.write(content)

        st.markdown("---")

        # Formulario de etiquetado
        st.subheader("Asignar Etiqueta de Framing")

        col1, col2 = st.columns([3, 1])

        with col1:
            frame_label = st.radio(
                "Selecciona el framing predominante:",
                options=['victimization', 'responsibility', 'both', 'none'],
                format_func=lambda x: {
                    'victimization': '🔴 Victimización - Enfatiza sufrimiento, injusticia, emociones',
                    'responsibility': '🔵 Responsabilidad - Enfatiza causas, responsables, soluciones',
                    'both': '🟣 Ambos - Contiene ambos marcos significativamente',
                    'none': '⚪ Ninguno - No se identifica claramente un marco'
                }[x],
                horizontal=False
            )

        with col2:
            confidence = st.select_slider(
                "Confianza:",
                options=['low', 'medium', 'high'],
                value='high'
            )

        notes = st.text_area("Notas adicionales (opcional):", height=80)

        # Botones de acción
        col1, col2, col3 = st.columns([1, 1, 2])

        with col1:
            if st.button("💾 Guardar Etiqueta", type="primary", use_container_width=True):
                if save_label(conn, article_id, frame_label, confidence, notes):
                    st.success("✅ Etiqueta guardada exitosamente")

                    # Avanzar al siguiente si hay más
                    if st.session_state.current_article_idx < len(unlabeled) - 1:
                        st.session_state.current_article_idx += 1

                    st.rerun()

        with col2:
            if st.button("⏭️ Omitir", use_container_width=True):
                if st.session_state.current_article_idx < len(unlabeled) - 1:
                    st.session_state.current_article_idx += 1
                    st.rerun()

# =====================
# TAB 2: ETIQUETAR AUTOMÁTICO
# =====================

with tab2:
    st.subheader("🤖 Etiquetado Automático con Perplexity")

    st.markdown("""
    Esta función usa **Perplexity AI** para analizar automáticamente el framing de artículos.

    **Ventajas:**
    - ✅ Rápido: Etiqueta decenas de artículos en minutos
    - ✅ Consistente: Usa los mismos criterios para todos
    - ✅ Económico: ~$0.001 por artículo

    **Nota:** Las etiquetas automáticas se guardan con confianza "medium" para que puedas revisarlas después.
    """)

    # Verificar si hay API key
    perplexity_api_key = os.getenv('PERPLEXITY_API_KEY')
    if not perplexity_api_key:
        st.error("""
        ❌ No se encontró PERPLEXITY_API_KEY en el archivo .env

        Agrega tu API key de Perplexity:
        ```
        PERPLEXITY_API_KEY=tu_api_key_aqui
        ```
        """)
        st.stop()

    # Filtros
    col1, col2 = st.columns(2)

    with col1:
        # Obtener lista de periódicos
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT newspaper FROM articles ORDER BY newspaper")
        newspapers_result = cursor.fetchall()
        cursor.close()

        newspapers = ['Todos'] + [row[0] for row in newspapers_result] if newspapers_result else ['Todos']
        selected_newspaper_auto = st.selectbox(
            "Filtrar por periódico",
            newspapers,
            key="newspaper_auto"
        )

    with col2:
        max_articles = st.number_input(
            "Máximo de artículos a etiquetar",
            min_value=1,
            max_value=100,
            value=10,
            help="Para evitar gastos excesivos, limita la cantidad"
        )

    # Cargar artículos sin etiquetar
    newspaper_filter_auto = None if selected_newspaper_auto == 'Todos' else selected_newspaper_auto
    unlabeled_auto = get_unlabeled_articles(conn, newspaper_filter_auto, max_articles)

    if not unlabeled_auto:
        st.info("✅ ¡Todos los artículos han sido etiquetados!")
    else:
        st.success(f"📰 Encontrados {len(unlabeled_auto)} artículos sin etiquetar")

        # Mostrar preview de artículos a etiquetar
        with st.expander("👁️ Ver artículos que se etiquetarán"):
            for idx, article in enumerate(unlabeled_auto[:10], 1):  # Mostrar solo primeros 10
                article_id, newspaper, title, content, date_pub, word_count = article
                st.write(f"**{idx}.** [{newspaper}] {title[:100]}...")

            if len(unlabeled_auto) > 10:
                st.write(f"... y {len(unlabeled_auto) - 10} más")

        st.divider()

        # Botón para etiquetar
        col1, col2 = st.columns([1, 3])

        with col1:
            start_labeling = st.button(
                "🚀 Etiquetar con Perplexity",
                type="primary",
                use_container_width=True
            )

        with col2:
            st.info(f"**Costo estimado:** ~${len(unlabeled_auto) * 0.001:.2f} USD")

        if start_labeling:
            # Inicializar Perplexity
            try:
                extractor = PerplexityExtractor()
            except Exception as e:
                st.error(f"❌ Error al inicializar Perplexity: {e}")
                st.stop()

            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()
            results_container = st.container()

            # Contadores
            labeled_count = 0
            error_count = 0
            results = []

            # Etiquetar cada artículo
            for idx, article in enumerate(unlabeled_auto, 1):
                article_id, newspaper, title, content, date_pub, word_count = article

                # Actualizar progreso
                progress = idx / len(unlabeled_auto)
                progress_bar.progress(progress)
                status_text.write(f"🔄 Etiquetando {idx}/{len(unlabeled_auto)}: {title[:50]}...")

                # Analizar framing con Perplexity
                result = extractor.analyze_framing_only(title, content)

                if result['success']:
                    # Guardar etiqueta
                    frame_type = result['framing']['tipo']
                    justification = result['framing']['justificacion']

                    if save_label(conn, article_id, frame_type, confidence='medium', notes=f"Auto-etiquetado por Perplexity: {justification}"):
                        labeled_count += 1
                        results.append({
                            'status': 'success',
                            'title': title,
                            'frame': frame_type,
                            'justification': justification
                        })
                    else:
                        error_count += 1
                        results.append({
                            'status': 'error',
                            'title': title,
                            'error': 'Error al guardar en BD'
                        })
                else:
                    error_count += 1
                    results.append({
                        'status': 'error',
                        'title': title,
                        'error': result.get('error', 'Error desconocido')
                    })

                # Delay para no exceder rate limit (Perplexity: ~60 RPM)
                time.sleep(1.2)

            # Completar progreso
            progress_bar.progress(1.0)
            status_text.write("✅ Etiquetado completado")

            # Mostrar resumen
            st.divider()
            st.subheader("📊 Resultados del Etiquetado Automático")

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("✅ Etiquetados", labeled_count)
            with col2:
                st.metric("❌ Errores", error_count)
            with col3:
                tasa_exito = (labeled_count / len(unlabeled_auto) * 100) if unlabeled_auto else 0
                st.metric("Tasa de éxito", f"{tasa_exito:.1f}%")

            # Mostrar detalles
            with st.expander("📋 Ver detalles de cada artículo"):
                for idx, result in enumerate(results, 1):
                    if result['status'] == 'success':
                        st.success(f"""
                        **{idx}.** {result['title'][:80]}...
                        - **Framing:** {result['frame']}
                        - **Justificación:** {result['justification']}
                        """)
                    else:
                        st.error(f"""
                        **{idx}.** {result['title'][:80]}...
                        - **Error:** {result['error']}
                        """)

            # Botón para recargar
            if st.button("🔄 Recargar página para ver estadísticas actualizadas"):
                st.rerun()

# =====================
# TAB 3: REVISAR
# =====================

with tab3:
    st.subheader("Revisar Artículos Etiquetados")

    # Filtro por etiqueta
    filter_label = st.selectbox(
        "Filtrar por etiqueta:",
        options=['Todas', 'victimization', 'responsibility', 'both', 'none']
    )

    label_filter = None if filter_label == 'Todas' else filter_label
    labeled_articles = get_labeled_articles(conn, label_filter)

    if not labeled_articles:
        st.info("No hay artículos etiquetados todavía.")
    else:
        st.success(f"📋 Total de artículos etiquetados: {len(labeled_articles)}")

        # Mostrar artículos etiquetados
        for idx, article in enumerate(labeled_articles):
            article_id, newspaper, title, content, frame_label, labeled_at, confidence, notes = article

            with st.expander(f"**{idx+1}. [{newspaper}]** {title[:100]}..."):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**Etiqueta:** {frame_label}")
                with col2:
                    st.write(f"**Confianza:** {confidence}")
                with col3:
                    st.write(f"**Fecha etiquetado:** {labeled_at}")

                if notes:
                    st.write(f"**Notas:** {notes}")

                st.markdown("**Contenido (preview):**")
                st.write(content[:500] + "..." if len(content) > 500 else content)

                # Botón para eliminar etiqueta
                if st.button(f"🗑️ Eliminar etiqueta", key=f"delete_{article_id}"):
                    if delete_label(conn, article_id):
                        st.success("Etiqueta eliminada")
                        st.rerun()

st.divider()

# Recomendaciones
st.markdown("""
### 💡 Recomendaciones para Etiquetado

**Para obtener un modelo preciso, se recomienda:**
- Etiquetar mínimo **100-200 artículos por categoría**
- Mantener balance entre categorías (similar cantidad de ejemplos)
- Ser consistente en los criterios de clasificación
- Usar la confianza 'low' cuando hay dudas (para revisar después)
- Agregar notas cuando el artículo tenga características especiales

**Criterios de clasificación:**
- **Victimización**: Palabras emocionales, descripción de sufrimiento, víctimas sin agencia
- **Responsabilidad**: Identificación de causas, menciones a actores responsables, llamados a acción
- **Ambos**: Cuando ambos marcos están presentes de forma significativa
- **Ninguno**: Artículos meramente informativos, sin marco narrativo claro
""")
