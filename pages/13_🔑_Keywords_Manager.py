# -*- coding: utf-8 -*-
"""
Página 13: Keywords & Methodology Manager
Gestión de keywords y outlets para metodología STRONG-YOUTH
"""

import streamlit as st
import psycopg2
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

st.set_page_config(
    page_title="Keywords Manager",
    page_icon="🔑",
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
def load_keywords():
    """Carga keywords de la BD"""
    conn = get_db_connection()
    query = "SELECT * FROM keywords ORDER BY category, keyword"
    df = pd.read_sql(query, conn)
    conn.close()
    return df


@st.cache_data(ttl=300)
def load_outlets():
    """Carga outlets de la BD"""
    conn = get_db_connection()
    query = "SELECT * FROM research_outlets ORDER BY type, name"
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def add_keyword(keyword, category):
    """Agrega un nuevo keyword"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO keywords (keyword, category, created_by)
            VALUES (%s, %s, 'user')
            ON CONFLICT (keyword) DO NOTHING
        """, (keyword, category))
        conn.commit()
        st.cache_data.clear()
        return True
    except Exception as e:
        conn.rollback()
        st.error(f"Error: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def add_outlet(name, url, outlet_type, region=None):
    """Agrega un nuevo outlet"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO research_outlets (name, url, type, region)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (name) DO NOTHING
        """, (name, url, outlet_type, region))
        conn.commit()
        st.cache_data.clear()
        return True
    except Exception as e:
        conn.rollback()
        st.error(f"Error: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def generate_strong_youth_format():
    """Genera formato para documento STRONG-YOUTH"""

    df_keywords = load_keywords()
    df_outlets = load_outlets()

    # Mapear categorías actuales a STRONG-YOUTH
    category_mapping = {
        'financiero': {
            'online_loan': ['préstamo', 'paylater', 'buy now pay later', 'crédito digital', 'crédito express',
                           'préstamo rápido', 'dinero urgente', 'microcrédito online', 'deuda digital',
                           'compre ahora pague después', 'préstamo informal', 'gota a gota', 'usura', 'deuda'],
            'gambling': ['apuesta', 'casino', 'juego de azar', 'betplay', 'codere', 'rushbet', 'wplay',
                        'bet365', 'tragamonedas', 'slots', 'ludopatía'],
            'investment_fraud': ['estafa', 'pirámide', 'ponzi', 'fraude', 'inversión fraudulenta',
                                'esquema ponzi', 'criptomoneda', 'bitcoin', 'trading falso',
                                'multinivel fraudulento', 'inversión no regulada']
        },
        'tecnología': {
            'in_game_purchase': ['free fire', 'diamantes free fire', 'robux', 'v-bucks', 'loot boxes',
                                'gacha', 'pase de batalla', 'skins juego', 'microtransacciones',
                                'compras in-app', 'pay to win', 'gasto excesivo gaming']
        }
    }

    # Generar tabla de keywords
    keywords_by_strong_youth = {
        'online_loan': [],
        'gambling': [],
        'investment_fraud': [],
        'in_game_purchase': []
    }

    for _, row in df_keywords.iterrows():
        keyword = row['keyword']
        category = row['category']

        # Buscar en qué categoría STRONG-YOUTH cae
        for cat, subcats in category_mapping.items():
            for strong_cat, keyword_list in subcats.items():
                if any(k.lower() in keyword.lower() for k in keyword_list):
                    keywords_by_strong_youth[strong_cat].append(keyword)
                    break

    # Generar texto formateado
    output = []
    output.append("# TABLA DE KEYWORDS PARA ECUADOR (STRONG-YOUTH)")
    output.append("")
    output.append("| No | Category | Ecuador |")
    output.append("|----|----------|---------|")

    strong_youth_categories = [
        ('1', 'Online loan', keywords_by_strong_youth['online_loan']),
        ('2', 'Online Gambling', keywords_by_strong_youth['gambling']),
        ('3', 'Investment fraud', keywords_by_strong_youth['investment_fraud']),
        ('4', 'In-game purchase', keywords_by_strong_youth['in_game_purchase'])
    ]

    for num, cat_name, keywords in strong_youth_categories:
        keywords_str = ', '.join(keywords) if keywords else '[VACÍO]'
        output.append(f"| {num} | {cat_name} | {keywords_str} |")

    output.append("")
    output.append("---")
    output.append("")

    # Generar tabla de outlets
    output.append("# TABLA DE OUTLETS PARA ECUADOR (STRONG-YOUTH)")
    output.append("")
    output.append("| Aspect | Ecuador |")
    output.append("|--------|---------|")

    national_outlets = df_outlets[df_outlets['type'] == 'national']
    regional_outlets = df_outlets[df_outlets['type'] == 'regional']

    national_names = ', '.join(national_outlets['name'].tolist())
    regional_names = ', '.join(regional_outlets['name'].tolist())

    output.append(f"| National Outlet | {national_names} |")
    output.append(f"| Regional Outlet | {regional_names} |")

    output.append("")
    output.append("---")
    output.append("")

    # Search Strategy
    output.append("# SEARCH STRATEGY")
    output.append("")
    output.append("**URL Patterns:**")
    for _, row in national_outlets.head(3).iterrows():
        output.append(f"- {row['name']}: {row['url']}")

    output.append("")
    output.append("**Keyword Combination Strategy:**")
    output.append("- Primary: Category keyword (e.g., 'préstamo online')")
    output.append("- Secondary: + 'jóvenes' OR 'juventud' OR 'estudiantes'")
    output.append("- Tertiary: + 'Ecuador' (for disambiguation)")
    output.append("")
    output.append("Example query: 'préstamo online jóvenes Ecuador'")

    output.append("")
    output.append("---")
    output.append("")

    # Relevance Criteria
    output.append("# RELEVANCE CRITERIA")
    output.append("")
    output.append("An article is considered **relevant** if it meets ≥3 of these criteria:")
    output.append("")
    output.append("1. **Age Group Mention** - Mentions 'jóvenes', 'estudiantes', or age 18-24")
    output.append("2. **Exploitation Type** - Contains keywords from ≥1 category")
    output.append("3. **Geographic Context** - Published in Ecuador or mentions Ecuadorian context")
    output.append("4. **Digital Context** - Mentions online/digital platforms or apps")
    output.append("5. **Economic Impact** - Discusses financial loss, debt, or payments")
    output.append("")
    output.append("**Exclusion Criteria:**")
    output.append("- General youth news without exploitation theme")
    output.append("- Articles about other countries without Ecuador connection")
    output.append("- Duplicate articles")
    output.append("")
    output.append("**Minimum Word Count:** 100 words")

    return '\n'.join(output)


# ============================================
# UI
# ============================================

st.title("🔑 Keywords & Methodology Manager")
st.markdown("Gestión de keywords y outlets para metodología STRONG-YOUTH")
st.markdown("---")

tabs = st.tabs(["📊 Vista General", "➕ Agregar Keywords", "🏢 Agregar Outlets", "📤 Exportar STRONG-YOUTH"])

# ============================================
# TAB 1: VISTA GENERAL
# ============================================

with tabs[0]:
    st.header("📊 Vista General")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔑 Keywords")

        df_keywords = load_keywords()

        if not df_keywords.empty:
            # Estadísticas
            total = len(df_keywords)
            by_category = df_keywords['category'].value_counts()

            st.metric("Total Keywords", total)

            st.markdown("**Por categoría:**")
            for cat, count in by_category.items():
                st.write(f"- **{cat}:** {count} keywords")

            st.markdown("---")

            # Tabla
            st.dataframe(
                df_keywords[['keyword', 'category', 'created_by']].rename(columns={
                    'keyword': 'Keyword',
                    'category': 'Categoría',
                    'created_by': 'Creado por'
                }),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No hay keywords registrados")

    with col2:
        st.subheader("🏢 Outlets")

        df_outlets = load_outlets()

        if not df_outlets.empty:
            # Estadísticas
            total = len(df_outlets)
            national = len(df_outlets[df_outlets['type'] == 'national'])
            regional = len(df_outlets[df_outlets['type'] == 'regional'])

            st.metric("Total Outlets", total)
            st.metric("Nacionales", national)
            st.metric("Regionales", regional)

            st.markdown("---")

            # Tabla
            st.dataframe(
                df_outlets[['name', 'type', 'region']].rename(columns={
                    'name': 'Nombre',
                    'type': 'Tipo',
                    'region': 'Región'
                }),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No hay outlets registrados")

# ============================================
# TAB 2: AGREGAR KEYWORDS
# ============================================

with tabs[1]:
    st.header("➕ Agregar Keyword")

    with st.form("add_keyword_form"):
        keyword = st.text_input("Keyword", placeholder="Ej: préstamo online")

        category = st.selectbox("Categoría", [
            "financiero",
            "demográfico",
            "tecnología",
            "general"
        ])

        submitted = st.form_submit_button("Agregar Keyword", type="primary", use_container_width=True)

        if submitted:
            if keyword:
                if add_keyword(keyword, category):
                    st.success(f"✅ Keyword '{keyword}' agregado exitosamente")
                    st.rerun()
            else:
                st.error("Por favor ingresa un keyword")

# ============================================
# TAB 3: AGREGAR OUTLETS
# ============================================

with tabs[2]:
    st.header("🏢 Agregar Outlet")

    with st.form("add_outlet_form"):
        name = st.text_input("Nombre del Outlet", placeholder="Ej: El Comercio")
        url = st.text_input("URL", placeholder="https://www.elcomercio.com")

        col1, col2 = st.columns(2)

        with col1:
            outlet_type = st.selectbox("Tipo", ["national", "regional"])

        with col2:
            region = st.text_input("Región (opcional)", placeholder="Ej: Guayas")

        submitted = st.form_submit_button("Agregar Outlet", type="primary", use_container_width=True)

        if submitted:
            if name and url:
                region_val = region if region else None
                if add_outlet(name, url, outlet_type, region_val):
                    st.success(f"✅ Outlet '{name}' agregado exitosamente")
                    st.rerun()
            else:
                st.error("Por favor ingresa nombre y URL")

# ============================================
# TAB 4: EXPORTAR
# ============================================

with tabs[3]:
    st.header("📤 Exportar para Documento STRONG-YOUTH")

    st.info("""
    Esta sección genera el contenido formateado para copiar/pegar directamente
    en tu documento de metodología STRONG-YOUTH.
    """)

    if st.button("🔄 Generar Formato", type="primary"):
        with st.spinner("Generando formato..."):
            formatted_text = generate_strong_youth_format()

            st.success("✅ Formato generado exitosamente")

            st.markdown("### 📋 Contenido para copiar:")

            # Mostrar en text area para fácil copia
            st.text_area(
                "Copia este contenido a tu documento:",
                formatted_text,
                height=600
            )

            # Botón de descarga
            st.download_button(
                label="📥 Descargar como TXT",
                data=formatted_text,
                file_name="strong_youth_methodology_ecuador.txt",
                mime="text/plain",
                use_container_width=True
            )
