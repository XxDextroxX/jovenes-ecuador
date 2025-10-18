# Propuesta Técnica: Análisis de Cobertura Mediática sobre Problemáticas Socioeconómicas de Jóvenes Ecuatorianos

## 📋 Objetivo del Proyecto

Analizar cómo los principales periódicos ecuatorianos abordan las problemáticas socioeconómicas que afectan a la juventud ecuatoriana, específicamente:
- Estafas piramidales
- Préstamos informales
- Criptomonedas y fraudes financieros
- Juegos de apuestas online
- Adicciones financieras

---

## 🎯 Palabras Clave Definidas

### Keywords Base (Extraídas con NLP)
```python
['criptomoneda', 'informal', 'préstamo', 'persona', 'dinero', 'comerciante',
'banco', 'financiero', 'tasa', 'juego', 'apuesta', 'riesgo', 'video', 'apostar',
'pago', 'préstamo informal', 'cripto', 'formal', 'interés', 'adicción']
```

### Keywords Complementarias (Enfoque en Jóvenes)
```python
['jóvenes', 'adolescentes', 'juventud', 'estudiantes', 'millennials',
'generación z', 'gen z', 'universitarios', 'menores de edad', 'joven']
```

### Keywords Combinadas para Búsqueda
```python
# Estrategia: Combinar keywords financieras + demográficas
ejemplos = [
    'jóvenes criptomoneda',
    'adolescentes préstamo informal',
    'juventud estafa piramidal',
    'estudiantes apuestas online',
    # etc.
]
```

---

## 🏗️ Arquitectura del Sistema (Modular)

```
proyecto_analisis_medios/
│
├── config/
│   ├── __init__.py
│   ├── keywords.py          # Keywords y configuraciones
│   ├── newspapers.py        # URLs y configs de periódicos
│   └── settings.py          # Parámetros generales
│
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py      # Clase abstracta base
│   ├── elcomercio.py        # Scraper específico
│   ├── eluniverso.py
│   ├── primicias.py
│   └── generic_scraper.py   # Para sitios similares
│
├── data_processing/
│   ├── __init__.py
│   ├── cleaner.py           # Limpieza de texto
│   ├── validator.py         # Validación de datos
│   └── deduplicator.py      # Eliminar duplicados
│
├── storage/
│   ├── __init__.py
│   ├── file_manager.py      # Guardar en txt/json
│   ├── database.py          # SQLite/PostgreSQL
│   └── export.py            # Exportar resultados
│
├── analysis/
│   ├── __init__.py
│   ├── sentiment.py         # Análisis de sentimiento
│   ├── topic_modeling.py    # LDA/NMF para temas
│   ├── bias_detection.py    # Detección de sesgo
│   ├── framing_analysis.py  # Análisis de encuadre
│   └── stats.py             # Estadísticas descriptivas
│
├── ml_models/
│   ├── __init__.py
│   ├── classifier.py        # Clasificación de noticias
│   ├── embeddings.py        # BERT/Word2Vec embeddings
│   └── clustering.py        # Agrupación de artículos
│
├── visualization/
│   ├── __init__.py
│   ├── plots.py             # Gráficos con matplotlib
│   ├── dashboard.py         # Dashboard con Streamlit
│   └── reports.py           # Generación de informes
│
├── utils/
│   ├── __init__.py
│   ├── logger.py            # Sistema de logs
│   ├── helpers.py           # Funciones auxiliares
│   └── rate_limiter.py      # Control de requests
│
├── data/
│   ├── raw/                 # Datos crudos (HTML, JSON)
│   ├── processed/           # Textos limpios
│   ├── analyzed/            # Resultados de análisis
│   └── models/              # Modelos ML entrenados
│
├── tests/
│   ├── test_scrapers.py
│   ├── test_analysis.py
│   └── test_storage.py
│
├── notebooks/
│   ├── exploratory_analysis.ipynb
│   └── visualization.ipynb
│
├── main.py                  # Punto de entrada principal
├── requirements.txt
├── README.md
└── .env                     # Variables de entorno
```

---

## 🔧 Pipeline de Procesamiento Propuesto

### **FASE 1: Web Scraping y Recolección**

#### 1.1 Búsqueda de URLs
```python
# Estrategias de búsqueda:
# Opción A: Usar buscador interno del sitio (si existe)
# Opción B: Google Custom Search API
# Opción C: Sitemap.xml + filtrado

# Ejemplo con Google Search API
query = "site:elcomercio.com jóvenes criptomoneda"
```

#### 1.2 Extracción de Contenido
```python
# Para cada URL encontrada:
1. Descargar HTML (requests + headers)
2. Parsear con BeautifulSoup/Scrapy
3. Extraer metadatos (JSON-LD, OpenGraph)
4. Extraer contenido principal
5. Limpiar HTML (remove ads, scripts)
```

#### 1.3 Almacenamiento Inicial
**Formato recomendado: JSON + TXT**

```json
{
  "id": "uuid-generado",
  "url": "https://...",
  "newspaper": "El Comercio",
  "title": "Título de la noticia",
  "subtitle": "Subtítulo si existe",
  "author": "Nombre del autor",
  "date_published": "2024-10-15",
  "date_scraped": "2025-10-15",
  "section": "Economía",
  "keywords": ["jóvenes", "criptomoneda"],
  "content": "Texto completo...",
  "content_html": "<div>HTML crudo</div>",
  "image_url": "https://...",
  "word_count": 850,
  "search_keywords": ["jóvenes", "criptomoneda"]
}
```

**Ventajas JSON vs TXT:**
- JSON: Metadatos estructurados, fácil de procesar
- TXT: Simple, buen para análisis de texto puro
- **Recomendación:** JSON principal + TXT del contenido en carpeta separada

---

### **FASE 2: Procesamiento y Limpieza**

```python
# Pasos:
1. Eliminar duplicados (por URL o contenido)
2. Validar fechas (filtrar fuera de rango)
3. Limpiar texto (HTML residual, caracteres especiales)
4. Normalizar encoding (UTF-8)
5. Detectar idioma (español)
6. Verificar relevancia (contiene keywords)
```

---

### **FASE 3: Análisis (Aquí viene lo interesante)**

#### 3.1 **Análisis de Sentimiento**
**Técnica:** NLP con modelos pre-entrenados
```python
# Opciones:
from transformers import pipeline

# Modelo en español
sentiment = pipeline("sentiment-analysis",
                     model="nlptown/bert-base-multilingual-uncased-sentiment")

# Clasificación:
# - Positivo: Noticias que presentan soluciones
# - Negativo: Enfoque alarmista/victimización
# - Neutral: Informativo sin sesgo evidente
```

**Pregunta a responder:** ¿Los medios presentan a los jóvenes como víctimas o como responsables?

---

#### 3.2 **Análisis de Encuadre (Framing Analysis)**
**Técnica:** Clasificación con Machine Learning

```python
# Categorías de encuadre:
frames = [
    "victimización",           # Jóvenes como víctimas
    "responsabilidad_individual",  # Culpa a los jóvenes
    "problema_sistémico",      # Fallo de instituciones
    "educación_financiera",    # Falta de formación
    "regulación",              # Necesidad de leyes
    "tecnología_negativa",     # Culpa a la tecnología
]

# Modelo: BERT fine-tuned o clasificador tradicional (SVM, Random Forest)
```

**Pregunta a responder:** ¿Qué narrativas predominan en cada periódico?

---

#### 3.3 **Modelado de Temas (Topic Modeling)**
**Técnica:** LDA o BERTopic

```python
from bertopic import BERTopic

# BERTopic es superior a LDA para este caso
model = BERTopic(language="spanish", nr_topics=8)
topics, probs = model.fit_transform(documents)

# Identifica subtemas automáticamente:
# - Criptomonedas específicas (Bitcoin, etc.)
# - Plataformas de apuestas
# - Casos de estafas específicas
```

**Pregunta a responder:** ¿Qué aspectos específicos se cubren más?

---

#### 3.4 **Análisis de Cobertura Temporal**
**Técnica:** Series de tiempo

```python
import pandas as pd
import matplotlib.pyplot as plt

# ¿Cuándo se habla más del tema?
# ¿Hay picos de cobertura? (correlación con eventos)
# ¿La cobertura es sostenida o reactiva?
```

---

#### 3.5 **Análisis Comparativo entre Periódicos**
**Técnica:** Estadística descriptiva + visualización

```python
# Métricas:
- Cantidad de artículos por periódico
- Promedio de palabras por artículo
- Distribución de sentimientos
- Frames predominantes por medio
- Frecuencia de actualización
```

---

#### 3.6 **Análisis de Sesgo (Bias Detection)**
**Técnica:** NLP avanzado

```python
# Detectar:
1. Lenguaje polarizado (palabras cargadas)
2. Uso de fuentes (¿se citan expertos, jóvenes, instituciones?)
3. Balance en la presentación (pros y contras)
4. Omisiones significativas
```

---

#### 3.7 **Extracción de Entidades (NER)**
**Técnica:** SpaCy NER

```python
import spacy
nlp = spacy.load("es_core_news_md")

# Extraer:
- ORGANIZACIONES mencionadas (bancos, plataformas)
- PERSONAS citadas (víctimas, expertos, políticos)
- LUGARES (ciudades afectadas)
- LEYES y regulaciones mencionadas
```

---

### **FASE 4: Machine Learning / Deep Learning**

#### **4.1 Clasificador Automático de Noticias**
**Modelo:** BERT o DistilBERT fine-tuned

```python
from transformers import AutoModelForSequenceClassification, Trainer

# Clasificar en:
# - Relevante / No relevante
# - Tipo de problemática (criptos, préstamos, apuestas, etc.)
# - Nivel de urgencia (alto, medio, bajo)

# Ventaja: Automatizar análisis de nuevas noticias
```

---

#### **4.2 Embeddings para Similitud Semántica**
**Modelo:** Sentence-BERT

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

# Encontrar:
- Artículos similares entre periódicos
- Cobertura duplicada
- Narrativas compartidas
```

---

#### **4.3 Clustering de Artículos**
**Técnica:** K-Means sobre embeddings

```python
from sklearn.cluster import KMeans

# Agrupar artículos por similitud
# Identificar "storylines" o narrativas recurrentes
```

---

#### **4.4 Predicción de Impacto**
**Modelo:** Regresión / Clasificación

```python
# Si tienes datos de engagement (comentarios, shares):
# Predecir qué tipo de artículos generan más impacto

# Variables:
# - Sentimiento
# - Frame
# - Longitud
# - Presencia de multimedia
# - Hora de publicación
```

---

## 🛠️ Stack Tecnológico Recomendado

### **Web Scraping**
```python
# Básico
- requests + BeautifulSoup4
- lxml (parser rápido)

# Avanzado (si hay JavaScript dinámico)
- Selenium (automatización de navegador)
- Playwright (moderno, más rápido)
- Scrapy (framework robusto)

# Manejo de rate limiting
- time.sleep() + random intervals
- requests-cache (cachear responses)
- rotating proxies (si es necesario)
```

### **Almacenamiento**
```python
# Opción 1: Archivos (simple, rápido inicio)
- JSON para metadatos
- TXT para contenido
- Organización por fecha/periódico

# Opción 2: Base de datos (escalable)
- SQLite (local, sin servidor)
- PostgreSQL (producción)
- MongoDB (flexible, NoSQL)

# Recomendación inicial: JSON + SQLite
```

### **Análisis NLP**
```python
- spaCy (pipelines NLP)
- transformers (Hugging Face - BERT, etc.)
- nltk (toolkit clásico)
- textblob (análisis simple)
- gensim (topic modeling)
- BERTopic (topic modeling moderno)
```

### **Machine Learning**
```python
- scikit-learn (modelos clásicos)
- xgboost (gradient boosting)
- pytorch/tensorflow (deep learning)
- sentence-transformers (embeddings)
```

### **Visualización**
```python
- matplotlib + seaborn (gráficos estáticos)
- plotly (interactivos)
- streamlit (dashboard web)
- wordcloud (nubes de palabras)
```

---

## 📊 Propuestas de Análisis Específicas

### **Análisis 1: Mapa de Cobertura**
**Objetivo:** Visualizar qué periódico cubre más cada tema

```python
# Output: Heatmap
#               Criptos  Préstamos  Apuestas  Pirámides
# El Comercio      45        32        18         25
# El Universo      38        28        22         15
# Primicias        52        15        10         30
```

---

### **Análisis 2: Evolución Temporal de Narrativas**
**Objetivo:** ¿Cómo ha cambiado el enfoque con el tiempo?

```python
# Gráfico de líneas:
# X: Tiempo (meses)
# Y: % de artículos con frame "victimización" vs "responsabilidad"
# Color: Por periódico
```

---

### **Análisis 3: Red de Co-ocurrencias**
**Objetivo:** ¿Qué términos aparecen juntos frecuentemente?

```python
# Network graph:
# Nodos: Términos clave
# Aristas: Co-ocurrencia
# Identifica asociaciones (ej: "jóvenes" + "deuda" + "desesperación")
```

---

### **Análisis 4: Análisis de Citas**
**Objetivo:** ¿A quién se cita más?

```python
# Categorías:
# - Expertos académicos
# - Funcionarios gubernamentales
# - Jóvenes afectados
# - Empresas/plataformas
# - ONGs

# Pregunta: ¿Se da voz a los jóvenes o solo se habla de ellos?
```

---

## 📅 Planificación de Implementación

### **SPRINT 1: Setup y Web Scraping (2 semanas)**
**Tareas:**
1. Configurar estructura de carpetas y entorno virtual
2. Crear archivo de configuración con keywords y URLs
3. Implementar scraper base (clase abstracta)
4. Desarrollar scrapers específicos para 3 periódicos principales
5. Implementar sistema de almacenamiento (JSON + SQLite)
6. Probar con 100 artículos por periódico
7. Implementar rate limiting y manejo de errores
8. Crear logs de actividad

**Entregables:**
- Scripts de scraping funcionales
- Base de datos inicial con ~300 artículos
- Documentación de uso

---

### **SPRINT 2: Limpieza y Procesamiento (1 semana)**
**Tareas:**
1. Implementar deduplicación
2. Limpieza de texto (HTML, caracteres especiales)
3. Validación de datos (fechas, contenido)
4. Normalización de texto
5. Extracción de metadatos adicionales
6. Crear pipeline de procesamiento automatizado

**Entregables:**
- Datos limpios y validados
- Scripts de procesamiento reutilizables

---

### **SPRINT 3: Análisis Exploratorio (1 semana)**
**Tareas:**
1. Estadísticas descriptivas
2. Análisis de frecuencias
3. Visualizaciones básicas
4. Identificación de patrones iniciales
5. Wordclouds y gráficos de keywords
6. Análisis temporal básico

**Entregables:**
- Notebook de análisis exploratorio
- Primeros insights documentados

---

### **SPRINT 4: NLP Básico (2 semanas)**
**Tareas:**
1. Implementar análisis de sentimiento
2. Topic modeling con LDA
3. Extracción de entidades (NER)
4. Análisis de co-ocurrencias
5. Crear visualizaciones de resultados

**Entregables:**
- Modelos de topic modeling entrenados
- Análisis de sentimiento por artículo
- Reporte de entidades extraídas

---

### **SPRINT 5: Análisis Avanzado (2 semanas)**
**Tareas:**
1. Implementar framing analysis
2. Detección de sesgos
3. Análisis de citas y fuentes
4. Comparativa entre periódicos
5. Embeddings con BERT
6. Clustering de artículos

**Entregables:**
- Clasificación de frames
- Análisis comparativo completo
- Visualizaciones avanzadas

---

### **SPRINT 6: Machine Learning (2 semanas)**
**Tareas:**
1. Preparar dataset etiquetado (manual o semi-supervisado)
2. Entrenar clasificador de relevancia
3. Fine-tune BERT para clasificación de frames
4. Implementar sistema de similitud semántica
5. Validar modelos (accuracy, F1-score)

**Entregables:**
- Modelos ML entrenados
- Métricas de evaluación
- Sistema de clasificación automatizado

---

### **SPRINT 7: Visualización y Dashboard (1-2 semanas)**
**Tareas:**
1. Crear dashboard con Streamlit
2. Gráficos interactivos con Plotly
3. Reportes automáticos
4. Exportación de resultados
5. Documentación de hallazgos

**Entregables:**
- Dashboard web funcional
- Reporte final de investigación
- Visualizaciones publicables

---

## 🎓 Posibles Hallazgos de Investigación

### **Hipótesis a Validar:**

1. **H1:** Los periódicos presentan mayormente a los jóvenes como víctimas pasivas, no como agentes activos

2. **H2:** La cobertura es reactiva (picos tras escándalos) en lugar de preventiva/educativa

3. **H3:** Existe diferencia significativa en el enfoque entre periódicos de Quito vs Guayaquil

4. **H4:** Se cita más a autoridades que a jóvenes afectados

5. **H5:** El lenguaje usado es alarmista y estigmatizante

6. **H6:** Falta de cobertura sobre soluciones o educación financiera

---

## 📈 Métricas de Éxito del Proyecto

**Cuantitativas:**
- ✅ Mínimo 500 artículos recolectados
- ✅ Cobertura de al menos 6 periódicos
- ✅ Rango temporal de mínimo 2 años
- ✅ Accuracy > 80% en clasificación ML
- ✅ Identificación de al menos 5 frames distintos

**Cualitativas:**
- ✅ Insights accionables para comunicadores
- ✅ Identificación de gaps en cobertura
- ✅ Recomendaciones para mejor periodismo
- ✅ Visualizaciones claras y comprensibles
- ✅ Código reutilizable y documentado

---

## 🚀 Próximos Pasos Inmediatos

### **ACCIÓN 1: Configuración Inicial**
```bash
# Crear estructura de carpetas
mkdir -p config scrapers data/{raw,processed,analyzed} ml_models

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o: venv\Scripts\activate  # Windows

# Instalar dependencias
pip install requests beautifulsoup4 selenium scrapy pandas \
            spacy transformers scikit-learn gensim bertopic \
            matplotlib seaborn plotly streamlit sqlalchemy
```

---

### **ACCIÓN 2: Archivo de Keywords Mejorado**
```python
# config/keywords.py
KEYWORDS_FINANCIAL = [
    'criptomoneda', 'cripto', 'bitcoin', 'préstamo informal',
    'estafa piramidal', 'pirámide financiera', 'apuesta online',
    'casino online', 'deuda', 'usura', 'gota a gota'
]

KEYWORDS_DEMOGRAPHIC = [
    'jóvenes', 'adolescentes', 'juventud', 'estudiantes',
    'millennials', 'gen z', 'generación z', 'universitarios'
]

# Combinaciones prioritarias
SEARCH_QUERIES = [
    f"{demo} {fin}"
    for demo in KEYWORDS_DEMOGRAPHIC
    for fin in KEYWORDS_FINANCIAL[:5]  # Top 5
]
```

---

### **ACCIÓN 3: Scraper Base**
Crear `scrapers/base_scraper.py` con clase abstracta para reutilizar código

---

## 💡 Recomendaciones Finales

### **Almacenamiento:**
**Recomiendo JSON + SQLite:**
- JSON para respaldo completo y portabilidad
- SQLite para queries rápidas y análisis
- TXT opcional para procesar con herramientas externas

### **Análisis Prioritario:**
1. **Sentimiento** (fácil, impacto alto)
2. **Topic Modeling** (revela subtemas)
3. **Framing Analysis** (core de la investigación)
4. **Análisis Temporal** (muestra evolución)

### **Machine Learning:**
- Empezar con clasificadores simples (SVM, Random Forest)
- Avanzar a BERT solo si hay suficientes datos etiquetados
- Considerar active learning para etiquetar eficientemente

### **Escalabilidad:**
- Diseñar desde el inicio para procesar miles de artículos
- Usar multiprocessing para scraping paralelo
- Cachear resultados intermedios

---

## 📚 Referencias y Recursos

**Papers Relevantes:**
- Entman, R. (1993) - Framing Analysis
- Thelwall, M. - Sentiment Analysis en noticias
- Blei, D. - Topic Modeling con LDA

**Herramientas:**
- Newspaper3k (extracción de noticias)
- Trafilatura (extracción de texto web)
- Hugging Face Transformers (modelos NLP)

---

**¿Listo para empezar?** 🚀

Podemos comenzar implementando la estructura modular y el primer scraper. ¿Por qué periódico quieres empezar?
