# Guía de Instalación Limpia

## ✅ Lo que se ELIMINÓ del proyecto:

### Páginas removidas:
- ❌ 4_💭_Sentimiento.py
- ❌ 5_🏷️_Temas.py
- ❌ 6_🏷️_Etiquetar_Framing.py
- ❌ 7_🤖_Entrenar_Framing.py
- ❌ 8_🎭_Análisis_Framing.py
- ❌ 8_📊_Reporte_Framing.py
- ❌ 12_📈_Tendencias_Temporales.py

### Módulos removidos:
- ❌ modules/sentiment_analyzer.py
- ❌ modules/topic_analyzer.py
- ❌ modules/framing_analyzer.py
- ❌ modules/keyword_extractor.py
- ❌ modules/deduplication.py

### Dependencias removidas (13GB → 500MB):
- ❌ torch (3GB)
- ❌ transformers (2GB)
- ❌ bertopic
- ❌ umap-learn
- ❌ hdbscan
- ❌ sentence-transformers
- ❌ accelerate
- ❌ datasets
- ❌ wordcloud
- ❌ matplotlib
- ❌ numpy
- ❌ scikit-learn
- ❌ sentencepiece
- ❌ google-generativeai

---

## ✅ Lo que QUEDÓ (solo exploitation):

### Páginas activas:
1. **1_🔍_Buscar_URLs.py** - Buscar noticias con Google/Perplexity
2. **2_📰_Web_Scraping.py** - Extraer contenido de URLs
3. **3_🏷️_Etiquetar_OpenRouter.py** - Etiquetar con 3 modelos GRATIS (Xiaomi, Nvidia, Allen)
4. **9_🔑_Keywords.py** - Gestionar keywords de búsqueda
5. **10_🏷️_Etiquetar_Exploitation.py** - Etiquetar con Perplexity
6. **11_📊_Reporte_Exploitation.py** - Reportes y exportación CSV
7. **13_🔑_Keywords_Manager.py** - Administrador de keywords
8. **14_✅_Validar_Exploitation.py** - Validación de etiquetado

### Módulos activos:
- ✅ modules/openrouter_extractor.py (NUEVO - 3 modelos gratis)
- ✅ modules/perplexity_search.py
- ✅ modules/perplexity_filter.py
- ✅ modules/perplexity_extractor.py
- ✅ modules/google_search.py
- ✅ modules/gemini_extractor.py
- ✅ modules/gemini_filter.py

### Dependencias finales (solo 9):
```txt
requests>=2.31.0
python-dotenv>=1.0.0
psycopg2-binary>=2.9.0
streamlit>=1.28.0
pandas>=2.0.0
beautifulsoup4>=4.12.0
lxml>=4.9.0
plotly>=5.18.0
python-dateutil>=2.8.0
```

---

## 🚀 Instalación desde cero:

```bash
# 1. Clonar/navegar al proyecto
cd jovenes-ecuador

# 2. Limpiar instalaciones anteriores
rm -rf venv __pycache__ **/__pycache__
docker-compose down -v  # Opcional: limpia BD

# 3. Crear entorno virtual limpio
python3 -m venv venv
source venv/bin/activate

# 4. Instalar SOLO dependencias necesarias
pip install --no-cache-dir -r requirements.txt

# 5. Levantar servicios
docker-compose up -d postgres

# 6. Ejecutar migración (SOLO UNA VEZ)
python scripts/migrate_add_openrouter_models.py

# 7. Iniciar aplicación
streamlit run app.py
```

---

## 📊 Comparación de tamaño:

| Antes | Después | Reducción |
|-------|---------|-----------|
| 13 GB | 500 MB | 96% menos |
| 23 dependencias | 9 dependencias | 61% menos |
| 14 páginas | 8 páginas | 43% menos |

---

## 🎯 Funcionalidades mantenidas:

✅ Búsqueda de URLs (Google + Perplexity)
✅ Web scraping
✅ Etiquetado de exploitation (4 modelos)
✅ Comparación de modelos
✅ Exportación de datos
✅ Gestión de keywords

❌ Análisis de sentimiento (removido)
❌ Topic modeling (removido)
❌ Análisis de framing (removido)
❌ Tendencias temporales (removido)

---

## 💡 Modelos disponibles:

### OpenRouter (GRATIS):
1. Xiaomi MiMo V2 Flash
2. Nvidia Nemotron 3 Nano
3. AllenAI Olmo 3.1 32B

### Perplexity (Pago):
4. Perplexity Sonar

**Total:** 4 modelos para comparar resultados
