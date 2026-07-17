# 🗺️ Roadmap de Funcionalidades Faltantes

**Basado en comparación con proyecto STRONG-YOUTH (Indonesia)**

---

## 📊 Resumen Ejecutivo

| Componente | Estado Actual | Estado Objetivo | Prioridad |
|------------|---------------|-----------------|-----------|
| Scraping & Data | ✅ Completo | ✅ Completo | - |
| Classification | ✅ Completo | ✅ Completo | - |
| **Temporal Analysis** | ❌ Falta | ✅ Implementar | 🔴 ALTA |
| **Sentiment Analysis** | ⚠️ Datos sí, UI no | ✅ Dashboard completo | 🔴 ALTA |
| **Topic Modelling** | ⚠️ Básico | ✅ BERTopic avanzado | 🟠 MEDIA |
| **YouTube Analysis** | ❌ Falta | ✅ Nueva fuente | 🟡 BAJA |
| **Thematic Coding** | ❌ Falta | ✅ Framework cualitativo | 🟡 BAJA |
| **Entity-Role Network** | ❌ Falta | ✅ NER + Grafos | 🟡 BAJA |

---

## 🔴 PRIORIDAD ALTA (1-2 semanas)

### 1. 📈 Análisis Temporal Completo

**¿Qué es?**
Dashboard interactivo que muestra cómo evoluciona la cobertura mediática en el tiempo.

**Funcionalidades a implementar:**
- ✅ Agregación mensual/anual de artículos
- ✅ Gráficos de línea por categoría de exploitation
- ✅ Detección de picos de eventos
- ✅ Heatmap: periódico × mes
- ✅ Evolución de tipos de explotación
- ✅ Correlación con eventos externos
- ✅ Filtros por periódico y categoría

**Tecnología:**
- Plotly para gráficos interactivos
- Pandas para agregaciones
- SQL con `DATE_TRUNC` para agrupación mensual

**Datos disponibles:**
✅ `date_published`, `date_scraped`, `exploitation_type`, `newspaper`

**Archivos a crear:**
```
pages/15_📈_Análisis_Temporal.py
```

**Tiempo estimado:** 2-3 horas
**Complejidad:** 🟡 Media
**Costo:** $0 (datos ya existen)

**Visualizaciones:**
1. Línea temporal: artículos por mes
2. Barras apiladas: categorías por mes
3. Heatmap: periódico × fecha
4. Área: evolución acumulada
5. Scatter: picos de eventos

---

### 2. 😊 Dashboard de Análisis de Sentimientos

**¿Qué es?**
Análisis avanzado de cómo se enmarcan las noticias (positivo/negativo/neutral).

**Funcionalidades a implementar:**
- ✅ Distribución general de sentimientos
- ✅ Sentimientos por tipo de explotación
- ✅ Evolución temporal de sentimientos
- ✅ Sentimientos por periódico
- ✅ Palabras más positivas/negativas
- ✅ Gráficos 100% stacked
- ✅ Comparación cross-dimensional

**Tecnología:**
- Modelo actual: sentiment_score en BD
- Posible upgrade: Hugging Face transformers
- Alternativa: SpaCy con sentiment

**Datos disponibles:**
✅ `sentiment`, `sentiment_score`, `sentiment_analyzed`

**Archivos a crear:**
```
pages/16_😊_Análisis_Sentimientos.py
```

**Tiempo estimado:** 3-4 horas
**Complejidad:** 🟡 Media
**Costo:** $0 (datos ya existen)

**Mejoras opcionales:**
- Re-entrenar modelo con corpus ecuatoriano
- Análisis de palabras clave por sentimiento
- Detección de cambios de sentimiento en el tiempo

---

## 🟠 PRIORIDAD MEDIA (2-4 semanas)

### 3. 🏷️ Topic Modeling con BERTopic

**¿Qué es?**
Descubrimiento automático de temas/tópicos usando embeddings contextuales.

**Funcionalidades a implementar:**
- ✅ Clustering con BERTopic
- ✅ Embeddings multilingües (español)
- ✅ UMAP para reducción dimensional
- ✅ HDBSCAN para clustering
- ✅ Visualización de tópicos:
  - Mapa intertopic
  - Frecuencia de tópicos
  - Scatter de documentos
  - Jerarquía de tópicos
  - Evolución temporal
- ✅ Hyperparameter tuning por categoría
- ✅ c-TF-IDF para palabras clave

**Tecnología:**
```python
from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from umap import UMAP
from hdbscan import HDBSCAN
```

**Datos disponibles:**
⚠️ `topic_id`, `topic_probability` (básico)
❌ No tenemos BERTopic implementado

**Archivos a crear:**
```
pages/17_🏷️_Topic_Modeling.py
scripts/run_bertopic_analysis.py
models/bertopic_*.pkl
```

**Tiempo estimado:** 6-8 horas
**Complejidad:** 🔴 Alta
**Costo:** Computacional (local)

**Pasos de implementación:**
1. Instalar dependencias: `bertopic`, `sentence-transformers`, `umap-learn`, `hdbscan`
2. Preparar corpus (limpiar, tokenizar)
3. Generar embeddings con `paraphrase-multilingual-mpnet-base-v2`
4. Tunear UMAP (n_neighbors, n_components, min_dist)
5. Tunear HDBSCAN (min_cluster_size, min_samples)
6. Entrenar BERTopic por categoría
7. Visualizar resultados
8. Guardar modelos en pickle

---

### 4. 📊 Visualizaciones Avanzadas

**¿Qué es?**
Dashboards interactivos con análisis cruzados.

**Funcionalidades a implementar:**
- ✅ Sankey diagrams (flujos)
- ✅ Network graphs (relaciones)
- ✅ Sunburst charts (jerárquicos)
- ✅ Chord diagrams (co-ocurrencias)
- ✅ Timeline interactivo
- ✅ Word clouds dinámicos

**Tecnología:**
- Plotly
- D3.js (vía Streamlit components)
- NetworkX para grafos

**Tiempo estimado:** 4-6 horas
**Complejidad:** 🟠 Media-Alta

---

## 🟡 PRIORIDAD BAJA (1-2 meses)

### 5. 🎥 Análisis de YouTube

**¿Qué es?**
Nueva fuente de datos: videos, transcripciones, comentarios.

**Funcionalidades a implementar:**
- ✅ Scraping con Apify o YouTube API
- ✅ Extracción de transcripciones
- ✅ Filtro: videos >20 minutos
- ✅ Metadatos: likes, views, comentarios
- ✅ Análisis de sentimientos de comentarios
- ✅ Topic modeling en transcripciones
- ✅ Detección de influencers

**Tecnología:**
```python
from youtube_transcript_api import YouTubeTranscriptApi
from googleapiclient.discovery import build  # YouTube Data API
```

**Nueva tabla BD:**
```sql
CREATE TABLE youtube_videos (
    id SERIAL PRIMARY KEY,
    video_id TEXT UNIQUE,
    title TEXT,
    channel TEXT,
    transcript TEXT,
    views INTEGER,
    likes INTEGER,
    comments_count INTEGER,
    duration INTEGER,
    published_at TIMESTAMP,
    category TEXT,  -- judol, pinjol, invest
    analyzed BOOLEAN DEFAULT FALSE
);
```

**Archivos a crear:**
```
pages/18_🎥_YouTube_Analysis.py
scripts/scrape_youtube.py
modules/youtube_extractor.py
```

**Tiempo estimado:** 10-15 horas
**Complejidad:** 🔴 Alta
**Costo:** YouTube API quota

**Desafíos:**
- Límites de YouTube API (10,000 queries/día)
- Idioma español (transcripciones auto-generadas)
- Clasificación de relevancia
- Volumen de datos

---

### 6. 🎭 Thematic Coding (Análisis Cualitativo)

**¿Qué es?**
Framework estructurado para codificación cualitativa de narrativas.

**Funcionalidades a implementar:**

#### 9 Dimensiones Analíticas:
1. **Reason to Act** - ¿Por qué entran?
2. **Cognitive Mechanism** - ¿Qué los persuade?
3. **First Entry** - ¿Cómo conocieron?
4. **Duration** - ¿Cuánto tiempo?
5. **Impact** - ¿Qué consecuencias?
6. **Reason to Stop** - ¿Por qué paran?
7. **Youth-Related** - ¿Jóvenes involucrados?
8. **Entity and Role** - ¿Quién hace qué?
9. **Platform and Role** - ¿Plataformas involucradas?

#### Visualizaciones:
- ✅ Sankey journey map (First Entry → Reason → Mechanism → Impact → Stop)
- ✅ Network de temas
- ✅ Frecuencia de códigos
- ✅ Overlap matrix (co-ocurrencias)

**Tecnología:**
- Análisis cualitativo manual (investigador)
- NVivo o ATLAS.ti (opcional)
- Streamlit para visualización

**Nueva tabla BD:**
```sql
CREATE TABLE thematic_codes (
    id SERIAL PRIMARY KEY,
    article_id INTEGER REFERENCES articles(id),
    dimension TEXT,  -- reason_to_act, cognitive_mechanism, etc.
    code TEXT,
    quote TEXT,
    reasoning TEXT,
    coded_by TEXT,
    coded_at TIMESTAMP
);
```

**Archivos a crear:**
```
pages/19_🎭_Thematic_Coding.py
scripts/export_for_coding.py
```

**Tiempo estimado:** 15-20 horas
**Complejidad:** 🔴 Muy Alta
**Requiere:** Investigación cualitativa avanzada

---

### 7. 🕸️ Entity-Role Relationship Network

**¿Qué es?**
Mapeo de actores, roles y relaciones en el ecosistema de explotación.

**Funcionalidades a implementar:**

#### Taxonomía de Roles:
1. **ARCHITECT** - Diseña el sistema de explotación
2. **OPERATOR** - Ejecuta día a día
3. **TARGET** - Víctimas
4. **RECRUITER** - Fomenta participación
5. **ENABLER** - Proporciona infraestructura
6. **SUPPORT** - Asistencia/recuperación
7. **ENFORCER** - Previene/mitiga

#### Análisis:
- ✅ NER (Named Entity Recognition)
- ✅ Extracción de entidades (personas, orgs, lugares, plataformas)
- ✅ Asignación de roles
- ✅ Network graph interactivo
- ✅ Relaciones por co-mención
- ✅ Centralidad de actores

**Tecnología:**
```python
import spacy
nlp = spacy.load("es_core_news_lg")  # NER en español
from networkx import Graph
import plotly.graph_objects as go
```

**Nueva tabla BD:**
```sql
CREATE TABLE entities (
    id SERIAL PRIMARY KEY,
    name TEXT,
    type TEXT,  -- PERSON, ORG, PLATFORM, LOCATION
    role TEXT,  -- ARCHITECT, OPERATOR, TARGET, etc.
    frequency INTEGER
);

CREATE TABLE entity_mentions (
    id SERIAL PRIMARY KEY,
    article_id INTEGER REFERENCES articles(id),
    entity_id INTEGER REFERENCES entities(id),
    context TEXT
);

CREATE TABLE entity_relationships (
    id SERIAL PRIMARY KEY,
    entity1_id INTEGER REFERENCES entities(id),
    entity2_id INTEGER REFERENCES entities(id),
    relationship_type TEXT,
    strength REAL
);
```

**Archivos a crear:**
```
pages/20_🕸️_Entity_Network.py
scripts/extract_entities.py
scripts/build_network.py
modules/ner_extractor.py
```

**Tiempo estimado:** 20-25 horas
**Complejidad:** 🔴🔴 Muy Alta
**Requiere:** NLP avanzado + Graph theory

**Desafíos:**
- Desambiguación de entidades
- Asignación correcta de roles
- Relaciones implícitas vs explícitas
- Visualización de redes grandes

---

## 📋 Comparación con STRONG-YOUTH

| Funcionalidad | Jóvenes Ecuador | STRONG-YOUTH | Gap |
|--------------|-----------------|--------------|-----|
| **Data Collection** | ✅✅✅ | ✅✅✅ | Ninguno |
| **Classification** | ✅✅✅ (4 modelos) | ✅✅ (2 LLMs) | Ninguno |
| **Temporal Analysis** | ❌ | ✅✅✅ | 🔴 Grande |
| **Sentiment** | ⚠️ | ✅✅✅ | 🟠 Medio |
| **Topic Modelling** | ⚠️ | ✅✅✅ | 🔴 Grande |
| **YouTube** | ❌ | ✅✅✅ | 🔴 Muy Grande |
| **Thematic Coding** | ❌ | ✅✅✅ | 🔴 Muy Grande |
| **Entity-Role** | ❌ | ✅✅✅ | 🔴 Muy Grande |

---

## 🎯 Plan de Implementación Recomendado

### **Semana 1-2: Quick Wins**
- ✅ Análisis Temporal (15_📈_Análisis_Temporal.py)
- ✅ Dashboard Sentimientos (16_😊_Análisis_Sentimientos.py)

### **Semana 3-4: Medium Complexity**
- ✅ Topic Modeling con BERTopic (17_🏷️_Topic_Modeling.py)
- ✅ Visualizaciones avanzadas

### **Mes 2: Advanced Features**
- ⚠️ YouTube Integration (18_🎥_YouTube_Analysis.py)
- ⚠️ Thematic Coding Framework (19_🎭_Thematic_Coding.py)

### **Mes 3: Research-Level**
- ⚠️ Entity-Role Network (20_🕸️_Entity_Network.py)
- ⚠️ Análisis longitudinal completo
- ⚠️ Paper académico

---

## 💰 Estimación de Costos

| Componente | Costo |
|------------|-------|
| Temporal Analysis | $0 (datos existentes) |
| Sentiment Dashboard | $0 (datos existentes) |
| Topic Modeling | $0 (computacional local) |
| YouTube API | ~$0-50/mes (quota gratis suficiente) |
| Thematic Coding | $0 (trabajo manual) |
| Entity-Role | $0 (modelos open-source) |

**Total estimado:** $0-50/mes

---

## 📚 Dependencias a Instalar

```bash
# Para Topic Modeling
pip install bertopic sentence-transformers umap-learn hdbscan

# Para NER
pip install spacy
python -m spacy download es_core_news_lg

# Para YouTube
pip install youtube-transcript-api google-api-python-client

# Para Grafos
pip install networkx plotly

# Para visualizaciones avanzadas
pip install plotly-express wordcloud
```

---

## 🔗 Referencias

- **STRONG-YOUTH Project:** http://156.67.216.76:8888/
- **BERTopic:** https://github.com/MaartenGr/BERTopic
- **SpaCy NER:** https://spacy.io/usage/linguistic-features#named-entities
- **YouTube API:** https://developers.google.com/youtube/v3

---

**Última actualización:** Marzo 2026
**Prioridad actual:** Temporal Analysis + Sentiment Dashboard
