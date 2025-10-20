"""
Página 6: Etiquetado Manual de Framing
Permite etiquetar artículos manualmente para crear dataset de entrenamiento
"""
import streamlit as st
import psycopg2
import os
from dotenv import load_dotenv
from datetime import datetime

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
    """Guarda etiqueta de framing"""
    cursor = conn.cursor()

    try:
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

        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        st.error(f"Error al guardar etiqueta: {e}")
        return False

def delete_label(conn, article_id):
    """Elimina etiqueta de un artículo"""
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM training_framing WHERE article_id = %s", (article_id,))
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
Esta página permite etiquetar artículos manualmente para crear un dataset de entrenamiento
para el clasificador de framing.

### Tipos de Framing:
- **Victimización**: Enfatiza el sufrimiento, la injusticia, aspectos emocionales
- **Responsabilidad**: Enfatiza causas, responsables, soluciones, accountability
- **Ambos**: El artículo contiene ambos marcos significativamente
- **Ninguno**: No se identifica claramente ninguno de los marcos anteriores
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
tab1, tab2 = st.tabs(["📝 Etiquetar Artículos", "📋 Revisar Etiquetados"])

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
# TAB 2: REVISAR
# =====================

with tab2:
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
