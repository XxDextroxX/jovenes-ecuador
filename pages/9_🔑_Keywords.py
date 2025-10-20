"""
Página 9: Gestión de Keywords
CRUD completo + extracción automática desde artículos
"""
import streamlit as st
import psycopg2
import os
from dotenv import load_dotenv
import sys
import pandas as pd
from datetime import datetime

# Agregar path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.keyword_extractor import extract_keywords_from_db, get_keywords_dataframe

load_dotenv()

st.set_page_config(
    page_title="Gestión de Keywords",
    page_icon="🔑",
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

def get_all_keywords(conn, active_only=False):
    """Obtiene todas las keywords"""
    cursor = conn.cursor()

    query = """
        SELECT id, keyword, category, active, created_at, created_by, usage_count, last_used
        FROM keywords
    """

    if active_only:
        query += " WHERE active = TRUE"

    query += " ORDER BY category, keyword"

    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()

    return results

def add_keyword(conn, keyword, category='general', created_by='manual'):
    """Agrega una nueva keyword"""
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO keywords (keyword, category, created_by)
            VALUES (%s, %s, %s)
            RETURNING id
        """, (keyword.lower().strip(), category, created_by))

        conn.commit()
        new_id = cursor.fetchone()[0]
        cursor.close()
        return True, new_id
    except psycopg2.IntegrityError:
        conn.rollback()
        cursor.close()
        return False, "La keyword ya existe"
    except Exception as e:
        conn.rollback()
        cursor.close()
        return False, str(e)

def update_keyword(conn, keyword_id, keyword=None, category=None, active=None):
    """Actualiza una keyword"""
    cursor = conn.cursor()

    try:
        updates = []
        params = []

        if keyword is not None:
            updates.append("keyword = %s")
            params.append(keyword.lower().strip())

        if category is not None:
            updates.append("category = %s")
            params.append(category)

        if active is not None:
            updates.append("active = %s")
            params.append(active)

        if not updates:
            return True

        params.append(keyword_id)

        query = f"UPDATE keywords SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(query, params)

        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        return False

def delete_keyword(conn, keyword_id):
    """Elimina una keyword"""
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM keywords WHERE id = %s", (keyword_id,))
        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        conn.rollback()
        cursor.close()
        return False

def get_keywords_stats(conn):
    """Obtiene estadísticas de keywords"""
    cursor = conn.cursor()

    # Total keywords
    cursor.execute("SELECT COUNT(*) FROM keywords")
    total = cursor.fetchone()[0]

    # Activas
    cursor.execute("SELECT COUNT(*) FROM keywords WHERE active = TRUE")
    active = cursor.fetchone()[0]

    # Por categoría
    cursor.execute("""
        SELECT category, COUNT(*) as count
        FROM keywords
        GROUP BY category
        ORDER BY count DESC
    """)
    by_category = dict(cursor.fetchall())

    # Más usadas
    cursor.execute("""
        SELECT keyword, usage_count
        FROM keywords
        WHERE usage_count > 0
        ORDER BY usage_count DESC
        LIMIT 10
    """)
    most_used = cursor.fetchall()

    cursor.close()

    return {
        'total': total,
        'active': active,
        'by_category': by_category,
        'most_used': most_used
    }

def get_articles_count(conn):
    """Obtiene número de artículos"""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL AND LENGTH(content) > 200")
    count = cursor.fetchone()[0]
    cursor.close()
    return count

# =====================
# INTERFAZ PRINCIPAL
# =====================

st.title("🔑 Gestión de Keywords")

st.markdown("""
Esta página permite gestionar las keywords usadas para buscar noticias en Perplexity API.
Puedes agregar, editar, eliminar keywords y extraer nuevas desde los artículos scrapeados.
""")

# Conectar a base de datos
try:
    conn = get_db_connection()
except Exception as e:
    st.error(f"❌ Error al conectar con la base de datos: {e}")
    st.stop()

# Estadísticas
stats = get_keywords_stats(conn)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Keywords", stats['total'])

with col2:
    st.metric("Activas", stats['active'])

with col3:
    inactive = stats['total'] - stats['active']
    st.metric("Inactivas", inactive)

with col4:
    categories = len(stats['by_category'])
    st.metric("Categorías", categories)

st.divider()

# Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Lista de Keywords",
    "➕ Agregar Keywords",
    "🤖 Extraer Automáticamente",
    "📊 Estadísticas"
])

# =====================
# TAB 1: LISTA
# =====================

with tab1:
    st.subheader("Lista de Keywords")

    # Filtros
    col1, col2, col3 = st.columns(3)

    with col1:
        filter_active = st.selectbox(
            "Filtrar por estado",
            options=['Todas', 'Activas', 'Inactivas']
        )

    with col2:
        categories = ['Todas'] + list(stats['by_category'].keys())
        filter_category = st.selectbox("Filtrar por categoría", categories)

    with col3:
        search_term = st.text_input("🔍 Buscar keyword", "")

    # Obtener keywords
    keywords = get_all_keywords(conn)

    if not keywords:
        st.info("No hay keywords en la base de datos todavía.")
    else:
        # Aplicar filtros
        filtered_keywords = []

        for kw in keywords:
            kid, keyword, category, active, created_at, created_by, usage_count, last_used = kw

            # Filtro por estado
            if filter_active == 'Activas' and not active:
                continue
            if filter_active == 'Inactivas' and active:
                continue

            # Filtro por categoría
            if filter_category != 'Todas' and category != filter_category:
                continue

            # Filtro por búsqueda
            if search_term and search_term.lower() not in keyword.lower():
                continue

            filtered_keywords.append(kw)

        st.info(f"Mostrando {len(filtered_keywords)} de {len(keywords)} keywords")

        # Mostrar keywords en tabla editable
        if filtered_keywords:
            # Crear DataFrame
            df_display = pd.DataFrame(filtered_keywords, columns=[
                'ID', 'Keyword', 'Categoría', 'Activa', 'Creada', 'Creada por', 'Usos', 'Último uso'
            ])

            # Formatear fechas
            df_display['Creada'] = pd.to_datetime(df_display['Creada']).dt.strftime('%Y-%m-%d')
            df_display['Último uso'] = df_display['Último uso'].apply(
                lambda x: pd.to_datetime(x).strftime('%Y-%m-%d') if pd.notna(x) and x is not None else 'Nunca'
            )

            # Mostrar tabla
            st.dataframe(
                df_display,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("---")
            st.subheader("Editar/Eliminar Keywords")

            # Selector de keyword para editar
            selected_kw = st.selectbox(
                "Selecciona keyword para editar/eliminar",
                options=[(k[0], k[1]) for k in filtered_keywords],
                format_func=lambda x: x[1]
            )

            if selected_kw:
                kw_id, kw_text = selected_kw

                # Buscar datos completos
                kw_data = next(k for k in filtered_keywords if k[0] == kw_id)
                _, current_keyword, current_category, current_active, _, _, _, _ = kw_data

                col1, col2 = st.columns(2)

                with col1:
                    new_keyword = st.text_input("Keyword", value=current_keyword, key=f"edit_kw_{kw_id}")
                    new_category = st.text_input("Categoría", value=current_category, key=f"edit_cat_{kw_id}")

                with col2:
                    new_active = st.checkbox("Activa", value=current_active, key=f"edit_active_{kw_id}")

                col1, col2, col3 = st.columns(3)

                with col1:
                    if st.button("💾 Guardar Cambios", type="primary", key=f"save_{kw_id}"):
                        if update_keyword(conn, kw_id, new_keyword, new_category, new_active):
                            st.success("✅ Keyword actualizada")
                            st.rerun()
                        else:
                            st.error("❌ Error al actualizar keyword")

                with col2:
                    if st.button("🗑️ Eliminar", type="secondary", key=f"delete_{kw_id}"):
                        if delete_keyword(conn, kw_id):
                            st.success("✅ Keyword eliminada")
                            st.rerun()
                        else:
                            st.error("❌ Error al eliminar keyword")

# =====================
# TAB 2: AGREGAR
# =====================

with tab2:
    st.subheader("Agregar Nueva Keyword")

    col1, col2 = st.columns(2)

    with col1:
        new_kw_text = st.text_input("Keyword *", placeholder="Ej: criptomoneda")

    with col2:
        new_kw_category = st.text_input(
            "Categoría",
            value="general",
            placeholder="Ej: financiero, demográfico, general"
        )

    if st.button("➕ Agregar Keyword", type="primary"):
        if not new_kw_text:
            st.error("❌ La keyword no puede estar vacía")
        else:
            success, result = add_keyword(conn, new_kw_text, new_kw_category, 'manual')

            if success:
                st.success(f"✅ Keyword '{new_kw_text}' agregada exitosamente (ID: {result})")
                st.rerun()
            else:
                st.error(f"❌ Error: {result}")

    st.divider()

    st.markdown("### Agregar Múltiples Keywords")

    st.markdown("""
    Ingresa una keyword por línea. Opcionalmente, especifica la categoría separada por coma:

    ```
    criptomoneda, financiero
    bitcoin
    préstamo informal, financiero
    ```
    """)

    bulk_keywords = st.text_area("Keywords (una por línea)", height=150, placeholder="keyword1, categoría\nkeyword2\nkeyword3, categoría")

    if st.button("➕ Agregar Todas", type="primary", key="bulk_add"):
        if not bulk_keywords:
            st.error("❌ No ingresaste ninguna keyword")
        else:
            lines = bulk_keywords.strip().split('\n')
            added = 0
            skipped = 0
            errors = []

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                parts = [p.strip() for p in line.split(',')]
                kw = parts[0]
                cat = parts[1] if len(parts) > 1 else 'general'

                success, result = add_keyword(conn, kw, cat, 'manual')

                if success:
                    added += 1
                elif "ya existe" in str(result):
                    skipped += 1
                else:
                    errors.append(f"{kw}: {result}")

            st.success(f"✅ {added} keywords agregadas, {skipped} omitidas (ya existían)")

            if errors:
                st.warning("⚠️ Errores encontrados:")
                for error in errors:
                    st.write(f"- {error}")

            if added > 0:
                st.rerun()

# =====================
# TAB 3: EXTRAER AUTOMÁTICAMENTE
# =====================

with tab3:
    st.subheader("Extraer Keywords Automáticamente desde Artículos")

    # Verificar si hay artículos
    articles_count = get_articles_count(conn)

    if articles_count == 0:
        st.warning("""
        ⚠️ No hay artículos en la base de datos todavía.

        **Pasos para comenzar:**
        1. Ve a la página **"🔍 Buscar URLs"** para encontrar artículos
        2. Ve a la página **"📰 Web Scraping"** para scrapear los artículos
        3. Regresa aquí para extraer keywords automáticamente
        """)
    else:
        st.success(f"✅ Hay {articles_count} artículos disponibles para analizar")

        st.markdown("""
        Esta función analiza los artículos scrapeados usando **TF-IDF** y extrae las palabras clave
        más relevantes. Puedes revisar los resultados y seleccionar cuáles agregar a la base de datos.
        """)

        col1, col2 = st.columns(2)

        with col1:
            num_articles = st.number_input(
                "Número de artículos a analizar",
                min_value=10,
                max_value=500,
                value=min(100, articles_count),
                step=10
            )

        with col2:
            top_n = st.number_input(
                "Número de keywords a extraer",
                min_value=10,
                max_value=100,
                value=50,
                step=10
            )

        if st.button("🤖 Extraer Keywords", type="primary"):

            with st.spinner("Analizando artículos y extrayendo keywords..."):
                try:
                    # Extraer keywords
                    keywords = extract_keywords_from_db(conn, limit=num_articles, top_n=top_n)

                    if not keywords:
                        st.error("❌ No se pudieron extraer keywords. Verifica que haya artículos con contenido.")
                    else:
                        # Guardar en session state
                        st.session_state['extracted_keywords'] = keywords

                        st.success(f"✅ Se extrajeron {len(keywords)} keywords")

                except Exception as e:
                    st.error(f"❌ Error durante extracción: {e}")

        # Mostrar keywords extraídas si existen
        if 'extracted_keywords' in st.session_state and st.session_state['extracted_keywords']:

            st.markdown("---")
            st.subheader("Keywords Extraídas")

            keywords = st.session_state['extracted_keywords']

            # Convertir a DataFrame
            df = get_keywords_dataframe(keywords)

            # Agregar columna de selección
            df['Agregar'] = True

            # Verificar cuáles ya existen en BD
            existing_keywords = [k[1].lower() for k in get_all_keywords(conn)]

            df['Ya existe'] = df['keyword'].apply(lambda x: '✅' if x.lower() in existing_keywords else '')

            # Mostrar tabla editable
            st.dataframe(
                df[['Agregar', 'keyword', 'score', 'count', 'Ya existe']].rename(columns={
                    'keyword': 'Keyword',
                    'score': 'Score TF-IDF',
                    'count': 'Artículos'
                }),
                use_container_width=True,
                hide_index=True
            )

            st.markdown("---")

            col1, col2 = st.columns(2)

            with col1:
                default_category = st.text_input(
                    "Categoría para nuevas keywords",
                    value="auto-extraída",
                    help="Todas las keywords seleccionadas se agregarán con esta categoría"
                )

            # Checkboxes para selección
            st.markdown("**Seleccionar keywords a agregar:**")

            selected_keywords = []

            cols = st.columns(3)
            for idx, kw in enumerate(keywords):
                col_idx = idx % 3
                with cols[col_idx]:
                    kw_text = kw['keyword']
                    already_exists = kw_text.lower() in existing_keywords

                    if already_exists:
                        st.checkbox(
                            f"{kw_text} (ya existe)",
                            value=False,
                            disabled=True,
                            key=f"kw_{idx}"
                        )
                    else:
                        if st.checkbox(
                            f"{kw_text} (score: {kw['score']:.2f})",
                            value=True,
                            key=f"kw_{idx}"
                        ):
                            selected_keywords.append(kw_text)

            st.markdown("---")

            if selected_keywords:
                st.info(f"Seleccionadas: {len(selected_keywords)} keywords")

                if st.button("💾 Guardar Keywords Seleccionadas", type="primary"):
                    added = 0
                    errors = []

                    for kw in selected_keywords:
                        success, result = add_keyword(conn, kw, default_category, 'auto-extracted')

                        if success:
                            added += 1
                        elif "ya existe" not in str(result):
                            errors.append(f"{kw}: {result}")

                    st.success(f"✅ {added} keywords agregadas a la base de datos")

                    if errors:
                        st.warning("⚠️ Algunos errores:")
                        for error in errors[:5]:
                            st.write(f"- {error}")

                    # Limpiar session state
                    del st.session_state['extracted_keywords']

                    st.rerun()
            else:
                st.info("ℹ️ No has seleccionado ninguna keyword para agregar")

# =====================
# TAB 4: DASHBOARD DE ANÁLISIS
# =====================

with tab4:
    st.subheader("📊 Dashboard de Análisis de Keywords")

    # Métricas principales en cards
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Keywords", stats['total'])

    with col2:
        st.metric("Activas", stats['active'], delta=f"{stats['active']/stats['total']*100:.0f}%" if stats['total'] > 0 else "0%")

    with col3:
        total_uses = sum([u[1] for u in stats['most_used']]) if stats['most_used'] else 0
        st.metric("Total Usos", total_uses)

    with col4:
        avg_uses = total_uses / stats['total'] if stats['total'] > 0 else 0
        st.metric("Promedio Usos", f"{avg_uses:.1f}")

    st.divider()

    # =============================
    # SECCIÓN 1: DISTRIBUCIÓN
    # =============================
    st.markdown("### 📂 Distribución de Keywords")

    if stats['by_category']:
        df_cat = pd.DataFrame([
            {'Categoría': cat, 'Cantidad': count}
            for cat, count in stats['by_category'].items()
        ])

        col1, col2 = st.columns(2)

        with col1:
            import plotly.express as px

            # Pie chart
            fig = px.pie(
                df_cat,
                values='Cantidad',
                names='Categoría',
                title='Distribución por Categoría',
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set3
            )
            fig.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Bar chart
            fig = px.bar(
                df_cat,
                x='Categoría',
                y='Cantidad',
                title='Keywords por Categoría',
                color='Categoría',
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # Tabla detallada
        st.dataframe(
            df_cat.style.background_gradient(cmap='Blues', subset=['Cantidad']),
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    # =============================
    # SECCIÓN 2: ANÁLISIS DE USO
    # =============================
    st.markdown("### 📈 Análisis de Uso")

    if stats['most_used']:
        df_used = pd.DataFrame(stats['most_used'], columns=['Keyword', 'Usos'])

        col1, col2 = st.columns(2)

        with col1:
            # Top 10 más usadas
            st.markdown("**Top 10 Keywords Más Usadas**")

            fig = px.bar(
                df_used.head(10),
                x='Usos',
                y='Keyword',
                orientation='h',
                title='Top 10 Keywords por Uso',
                color='Usos',
                color_continuous_scale='Blues'
            )
            fig.update_layout(yaxis={'categoryorder':'total ascending'})
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Treemap de uso
            st.markdown("**Visualización Jerárquica**")

            # Obtener categoría de cada keyword
            cursor = conn.cursor()
            cursor.execute("""
                SELECT keyword, category, usage_count
                FROM keywords
                WHERE usage_count > 0
                ORDER BY usage_count DESC
                LIMIT 20
            """)
            treemap_data = cursor.fetchall()
            cursor.close()

            if treemap_data:
                df_tree = pd.DataFrame(treemap_data, columns=['Keyword', 'Categoría', 'Usos'])

                fig = px.treemap(
                    df_tree,
                    path=['Categoría', 'Keyword'],
                    values='Usos',
                    title='Keywords por Categoría y Uso',
                    color='Usos',
                    color_continuous_scale='Viridis'
                )
                st.plotly_chart(fig, use_container_width=True)

        # Tabla completa con todos los usos
        st.markdown("**Todas las Keywords con Uso**")

        # Agregar columna de categoría
        cursor = conn.cursor()
        cursor.execute("""
            SELECT keyword, category, usage_count, last_used
            FROM keywords
            WHERE usage_count > 0
            ORDER BY usage_count DESC
        """)
        all_usage = cursor.fetchall()
        cursor.close()

        if all_usage:
            df_all_usage = pd.DataFrame(all_usage, columns=['Keyword', 'Categoría', 'Usos', 'Último Uso'])
            df_all_usage['Último Uso'] = pd.to_datetime(df_all_usage['Último Uso']).dt.strftime('%Y-%m-%d %H:%M')

            st.dataframe(
                df_all_usage.style.background_gradient(cmap='YlOrRd', subset=['Usos']),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("ℹ️ Aún no hay keywords que se hayan usado en búsquedas")

    else:
        st.info("ℹ️ Aún no hay keywords que se hayan usado en búsquedas")

    st.divider()

    # =============================
    # SECCIÓN 3: ANÁLISIS TEMPORAL
    # =============================
    st.markdown("### 📅 Análisis Temporal")

    # Keywords creadas por fecha
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DATE(created_at) as fecha, COUNT(*) as cantidad
        FROM keywords
        GROUP BY DATE(created_at)
        ORDER BY fecha DESC
        LIMIT 30
    """)
    temporal_data = cursor.fetchall()
    cursor.close()

    if temporal_data:
        df_temporal = pd.DataFrame(temporal_data, columns=['Fecha', 'Nuevas Keywords'])

        col1, col2 = st.columns(2)

        with col1:
            # Gráfico de línea
            fig = px.line(
                df_temporal,
                x='Fecha',
                y='Nuevas Keywords',
                title='Keywords Creadas por Día (Últimos 30 días)',
                markers=True
            )
            fig.update_traces(line_color='#1f77b4', line_width=3)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Gráfico de área
            fig = px.area(
                df_temporal,
                x='Fecha',
                y='Nuevas Keywords',
                title='Acumulado de Nuevas Keywords',
                color_discrete_sequence=['#2ca02c']
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # =============================
    # SECCIÓN 4: ANÁLISIS DE ACTIVIDAD
    # =============================
    st.markdown("### 🎯 Análisis de Actividad")

    col1, col2 = st.columns(2)

    with col1:
        # Estado de keywords
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                CASE WHEN active THEN 'Activas' ELSE 'Inactivas' END as estado,
                COUNT(*) as cantidad
            FROM keywords
            GROUP BY active
        """)
        status_data = cursor.fetchall()
        cursor.close()

        if status_data:
            df_status = pd.DataFrame(status_data, columns=['Estado', 'Cantidad'])

            fig = px.bar(
                df_status,
                x='Estado',
                y='Cantidad',
                title='Keywords por Estado',
                color='Estado',
                color_discrete_map={'Activas': '#28a745', 'Inactivas': '#dc3545'}
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Origen de keywords
        cursor = conn.cursor()
        cursor.execute("""
            SELECT created_by as origen, COUNT(*) as cantidad
            FROM keywords
            GROUP BY created_by
            ORDER BY cantidad DESC
        """)
        origin_data = cursor.fetchall()
        cursor.close()

        if origin_data:
            df_origin = pd.DataFrame(origin_data, columns=['Origen', 'Cantidad'])

            fig = px.pie(
                df_origin,
                values='Cantidad',
                names='Origen',
                title='Keywords por Origen',
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # =============================
    # SECCIÓN 5: KEYWORDS SIN USO
    # =============================
    st.markdown("### 💤 Keywords Sin Uso")

    cursor = conn.cursor()
    cursor.execute("""
        SELECT keyword, category, created_at, created_by
        FROM keywords
        WHERE usage_count = 0
        ORDER BY created_at DESC
        LIMIT 20
    """)
    unused = cursor.fetchall()
    cursor.close()

    if unused:
        df_unused = pd.DataFrame(unused, columns=['Keyword', 'Categoría', 'Creada', 'Origen'])
        df_unused['Creada'] = pd.to_datetime(df_unused['Creada']).dt.strftime('%Y-%m-%d')

        st.warning(f"⚠️ Hay {len(unused)} keywords que nunca se han usado en búsquedas")

        st.dataframe(
            df_unused,
            use_container_width=True,
            hide_index=True
        )

        st.caption("💡 Considera revisar estas keywords y desactivar o eliminar las que no sean útiles")
    else:
        st.success("✅ ¡Todas las keywords han sido usadas al menos una vez!")

    st.divider()

    # =============================
    # SECCIÓN 6: RECOMENDACIONES
    # =============================
    st.markdown("### 💡 Recomendaciones Inteligentes")

    recommendations = []

    # Recomendación 1: Keywords inactivas con alto uso
    cursor = conn.cursor()
    cursor.execute("""
        SELECT keyword, usage_count
        FROM keywords
        WHERE active = FALSE AND usage_count > 5
    """)
    inactive_used = cursor.fetchall()

    if inactive_used:
        recommendations.append({
            'tipo': '🔄 Reactivar',
            'mensaje': f"Hay {len(inactive_used)} keywords inactivas que han sido usadas frecuentemente. Considera reactivarlas.",
            'accion': 'Ve a Tab 1 y actívalas'
        })

    # Recomendación 2: Muchas keywords sin uso
    cursor.execute("SELECT COUNT(*) FROM keywords WHERE usage_count = 0")
    unused_count = cursor.fetchone()[0]

    if unused_count > stats['total'] * 0.3:  # Más del 30% sin uso
        recommendations.append({
            'tipo': '🧹 Limpiar',
            'mensaje': f"{unused_count} keywords ({unused_count/stats['total']*100:.0f}%) nunca se han usado. Considera revisar y eliminar las innecesarias.",
            'accion': 'Revisa la sección "Keywords Sin Uso" arriba'
        })

    # Recomendación 3: Pocas categorías
    if len(stats['by_category']) < 3:
        recommendations.append({
            'tipo': '📂 Organizar',
            'mensaje': f"Solo tienes {len(stats['by_category'])} categorías. Considera organizar mejor tus keywords.",
            'accion': 'Edita keywords y asigna categorías más específicas'
        })

    # Recomendación 4: Extraer más keywords
    articles_count = get_articles_count(conn)
    if articles_count > 50 and stats['total'] < 30:
        recommendations.append({
            'tipo': '🤖 Extraer',
            'mensaje': f"Tienes {articles_count} artículos pero solo {stats['total']} keywords. Extrae más keywords automáticamente.",
            'accion': 'Ve a Tab 3: Extraer Automáticamente'
        })

    cursor.close()

    if recommendations:
        for rec in recommendations:
            st.info(f"""
            **{rec['tipo']}**

            {rec['mensaje']}

            👉 {rec['accion']}
            """)
    else:
        st.success("✅ ¡Todo se ve bien! No hay recomendaciones en este momento.")

st.divider()

st.markdown("""
### 💡 Consejos

- **Categorías**: Usa categorías para organizar tus keywords (Ej: financiero, demográfico, político)
- **Activas/Inactivas**: Desactiva keywords temporalmente sin eliminarlas
- **Extracción automática**: Analiza artículos periódicamente para descubrir nuevas keywords relevantes
- **Combinaciones**: En "Buscar URLs", podrás combinar múltiples keywords activas
""")
