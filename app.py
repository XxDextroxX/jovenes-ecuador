"""
Landing Page - Análisis de Cobertura Mediática
"""

import streamlit as st
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

st.set_page_config(
    page_title="Análisis Mediático - Problemáticas Juveniles",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Análisis de Cobertura Mediática")
st.subheader("Problemáticas Socioeconómicas de Jóvenes Ecuatorianos")

st.markdown("---")

# Descripción del proyecto
col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    ## 🎯 Objetivo del Proyecto

    Analizar cómo los principales periódicos ecuatorianos abordan las problemáticas
    socioeconómicas que afectan a la juventud ecuatoriana:

    - 💰 Estafas piramidales
    - 💸 Préstamos informales (gota a gota)
    - ₿ Criptomonedas y fraudes financieros
    - 🎲 Juegos de apuestas online
    - 📉 Adicciones financieras y deudas
    """)

with col2:
    st.markdown("""
    ## 📰 Periódicos Analizados

    El proyecto cubre **15 periódicos ecuatorianos**:

    - El Universo, El Comercio, El Telégrafo
    - Expreso, La Hora, Primicias
    - El Mercurio, Hoy, Extra
    - Y más...

    **Enfoque:** ¿Cómo presentan los medios estas problemáticas?
    ¿Victimización o responsabilidad individual?
    """)

st.markdown("---")

# Módulos disponibles
st.header("🚀 Módulos Disponibles")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    ### 🔍 Búsqueda de URLs

    Utiliza **Perplexity API** para encontrar artículos relevantes:

    - ✅ Selección de periódico
    - ✅ Búsqueda inteligente con keywords
    - ✅ Filtrado por dominio
    - ✅ Selección manual de URLs
    - ✅ Almacenamiento en PostgreSQL

    👉 [Ir a Búsqueda de URLs](1_🔍_Buscar_URLs)
    """)

with col2:
    st.markdown("""
    ### 📰 Web Scraping

    Extrae el contenido completo de los artículos:

    - ✅ Carga URLs pendientes de scraping
    - ✅ Scraping automático por lotes
    - ✅ Extracción de: título, autor, fecha, contenido
    - ✅ Interrupción en cualquier momento
    - ✅ Almacenamiento estructurado en BD

    👉 [Ir a Web Scraping](2_📰_Web_Scraping)
    """)

st.markdown("---")

# Flujo de trabajo
st.header("📋 Flujo de Trabajo")

st.markdown("""
1. **🔍 Buscar URLs**: Usa Perplexity API para encontrar artículos relevantes
2. **✅ Seleccionar**: Marca las URLs que quieres scrapear
3. **💾 Guardar**: Almacena las URLs en la base de datos
4. **📰 Scrapear**: Extrae el contenido completo de los artículos
5. **📊 Analizar**: (Próximamente) Análisis NLP, sentiment, topic modeling
""")

st.markdown("---")

# Footer
st.markdown("""
<div style='text-align: center'>
    <p>🎓 Proyecto de Análisis Mediático - Universidad de Ecuador</p>
    <p>💡 <strong>Tecnologías:</strong> Python | Streamlit | PostgreSQL | Perplexity API | BeautifulSoup | Docker</p>
</div>
""", unsafe_allow_html=True)
