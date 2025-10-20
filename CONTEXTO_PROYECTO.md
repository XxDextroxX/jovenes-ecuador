# CONTEXTO DEL PROYECTO - Sistema de Análisis de Noticias Ecuatorianas

**Última actualización**: 2025-10-19
**Estado**: FASES 1-4 ✅ COMPLETADAS | Keywords Dinámicas ✅ | Google Search ✅ | 2/15 scrapers implementados

---

## INFORMACIÓN CRÍTICA ANTES DE HACER CUALQUIER CAMBIO

⚠️ **NUNCA SOBRESCRIBIR ARCHIVOS EXISTENTES SIN LEER PRIMERO**
- Este proyecto tiene configuración Docker funcional
- Siempre usar `Read` antes de `Write` o `Edit`
- Usar scripts de migración en lugar de recrear schemas
- Seguir EXACTAMENTE el código probado por el usuario cuando lo proporcione

---

## CONFIGURACIÓN DEL ENTORNO

### Docker & Base de Datos
- **Sistema**: Docker Compose con PostgreSQL + Streamlit
- **Puerto PostgreSQL**: 5432 (host) → 5432 (container)
- **Base de datos**: newsdb
- **Usuario**: newsuser
- **Password**: newspass123

### Variables de Entorno (.env)
```env
# APIs de Búsqueda
PERPLEXITY_API_KEY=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
GOOGLE_API_KEY=AIzaSyAfnwx9Jl_KEHUluHlqHgRrSMLD3JkUqbs
GOOGLE_SEARCH_ENGINE_ID=d0ee0e23ef778466e

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=newsdb
POSTGRES_USER=newsuser
POSTGRES_PASSWORD=newspass123
```

### Servicios Docker
1. **postgres**: Base de datos PostgreSQL 15-alpine
2. **streamlit-app**: Aplicación web Streamlit

---

## ARQUITECTURA DE LA BASE DE DATOS

### Tabla: pending_urls
Almacena URLs encontradas pendientes de scrapear.

```sql
CREATE TABLE pending_urls (
    id SERIAL PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    search_query TEXT,
    newspaper VARCHAR(100),
    date_found TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    scraped BOOLEAN DEFAULT FALSE,
    date_scraped TIMESTAMP,
    status TEXT
);
```

### Tabla: articles
Almacena artículos scrapeados con todos los análisis.

```sql
CREATE TABLE articles (
    id SERIAL PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    newspaper VARCHAR(100),
    title TEXT,
    author VARCHAR(255),
    date_published DATE,
    date_scraped TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    content TEXT,
    word_count INTEGER,
    search_query TEXT,

    -- FASE 2: Análisis de Sentimiento
    sentiment VARCHAR(20),
    sentiment_confidence DECIMAL(5,4),
    sentiment_analyzed BOOLEAN DEFAULT FALSE,

    -- FASE 3: Topic Modeling
    topic_id INTEGER,
    topic_probability DECIMAL(5,4),
    topics_analyzed BOOLEAN DEFAULT FALSE,

    -- FASE 4: Framing Analysis
    frame VARCHAR(50),
    frame_confidence DECIMAL(5,4),
    frame_analyzed BOOLEAN DEFAULT FALSE
);
```

### Tabla: training_framing (⭐ NUEVA - FASE 4)
Almacena etiquetas manuales para entrenar el modelo de framing.

```sql
CREATE TABLE training_framing (
    id SERIAL PRIMARY KEY,
    article_id INTEGER UNIQUE REFERENCES articles(id),
    frame_label VARCHAR(50) NOT NULL,  -- victimization, responsibility, both, none
    confidence VARCHAR(20) DEFAULT 'high',  -- high, medium, low
    notes TEXT,
    labeled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    labeled_by VARCHAR(100) DEFAULT 'researcher'
);
```

### Tabla: keywords (⭐ NUEVA - Sistema Dinámico)
Almacena keywords configurables para búsquedas.

```sql
CREATE TABLE keywords (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    category TEXT DEFAULT 'general',  -- financiera, demográfica, general
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP NULL
);

-- Keywords por defecto (22 keywords):
-- Categoría Financiera (14):
--   bitcoin, criptomoneda, esquema ponzi, estafa piramidal,
--   préstamo informal, gota a gota, usura, chulco,
--   casino online, apuestas online, deuda, endeudamiento,
--   inversión fraudulenta, fraude financiero
-- Categoría Demográfica (8):
--   jóvenes, juventud, adolescentes, millennials,
--   gen z, generación z, estudiantes, universitarios
```

### Tabla: topics
Almacena temas identificados por BERTopic.

```sql
CREATE TABLE topics (
    id SERIAL PRIMARY KEY,
    name TEXT,
    keywords TEXT[],
    description TEXT,
    document_count INTEGER
);
```

---

## MÓDULOS Y FUNCIONALIDADES

### 1. Búsqueda de URLs (Dual API: Google + Perplexity)

#### **Módulo Google Search** ⭐ NUEVO
**Archivo**: `modules/google_search.py`

**¿Por qué Google?**
- Perplexity **no encuentra artículos de El Comercio** (anti-scraping agresivo)
- Perplexity **inventa URLs** que no existen (404)
- Google es más **confiable** y **económico** (100 búsquedas gratis/día)

**Configuración**:
```python
class GoogleSearcher:
    def __init__(self, api_key, search_engine_id):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        self.search_engine_id = os.getenv('GOOGLE_SEARCH_ENGINE_ID')

    def search_news_urls(self, query, newspaper_domain, max_results=10):
        # Búsqueda con site: operator
        search_query = f"site:{newspaper_domain} {query}"
        # Retorna URLs verificadas por Google
```

**Recomendaciones de uso**:
- **Google**: Para El Comercio, El Universo, periódicos grandes
- **Perplexity**: Para El Telégrafo, periódicos pequeños

#### **Módulo Perplexity Search** (Optimizado)
**Archivo**: `modules/perplexity_search.py`

**Optimizaciones recientes**:
- Cambio de `sonar-pro` → `sonar` (5x más económico)
- Reducción de `max_tokens` de 2000 → 1000
- Mejor prompt para evitar URLs inventadas
- Validación HTTP opcional

**Configuración Crítica**:
```python
payload = {
    "model": "sonar",  # NO sonar-pro (muy caro)
    "temperature": 0.0,
    "max_tokens": 1000,
    "return_citations": True
}
```

### 2. Web Scraping

**Archivo**: `scrapers/`

**Scrapers Implementados**:
1. ✅ **El Telégrafo** (`scrapers/el_telegrafo.py`)
2. ✅ **El Comercio** (`scrapers/el_comercio.py`)

**Scrapers Pendientes**: 13 periódicos

**Estructura del Scraper**:
```python
class ScraperName:
    def scrape(self, url: str) -> dict:
        return {
            'success': True/False,
            'title': str,
            'author': str,
            'date_published': datetime,
            'content': str,
            'word_count': int,
            'error': str (si success=False)
        }
```

### 3. Sistema de Keywords Dinámicas ⭐ NUEVO

**Módulo**: `modules/keyword_extractor.py`

**Funcionalidades**:

1. **CRUD de Keywords** (Página 9, Tab 1-2):
   - Agregar/editar/eliminar keywords manualmente
   - Activar/desactivar keywords
   - Categorización por tipo

2. **Extracción Automática con TF-IDF** (Página 9, Tab 3):
   ```python
   class KeywordExtractor:
       def extract_from_texts(self, texts, top_n=50):
           vectorizer = TfidfVectorizer(
               max_features=500,
               ngram_range=(1, 2),  # Unigramas y bigramas
               min_df=2,
               max_df=0.8,
               stop_words=spanish_stopwords
           )
           # Retorna keywords más relevantes
   ```

3. **Dashboard de Analytics** (Página 9, Tab 4):
   - Distribución por categoría (pie chart)
   - Top keywords usadas (bar chart)
   - Keywords sin uso
   - Evolución temporal (line chart)
   - Treemap de uso jerárquico
   - Recomendaciones inteligentes

**Integración con Búsqueda**:
- Página "🔍 Buscar URLs" carga keywords desde BD
- Actualiza `usage_count` y `last_used` automáticamente
- Permite selección por categorías

### 4. Análisis de Sentimientos (FASE 2)

**Módulo**: `modules/sentiment_analyzer.py`

**Modelo**: `pysentimiento/robertuito-sentiment-analysis`
- Basado en RoBERTa entrenado en español latinoamericano
- Clases: NEG (Negativo), NEU (Neutral), POS (Positivo)

**Proceso**:
```python
from transformers import pipeline

sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model="pysentimiento/robertuito-sentiment-analysis"
)

result = sentiment_pipeline(article_content)
# result = {'label': 'NEG', 'score': 0.87}
```

### 5. Topic Modeling (FASE 3)

**Módulo**: `modules/topic_analyzer.py`

**Modelo**: BERTopic con embeddings multilingües
- Embedding model: `paraphrase-multilingual-MiniLM-L12-v2`
- Requiere mínimo 15 documentos
- Ajuste automático de hiperparámetros

**Configuración**:
```python
topic_model = BERTopic(
    embedding_model=sentence_model,
    min_topic_size=max(3, len(docs) // 10),
    nr_topics=max(3, min(10, len(docs) // 8)),
    language='spanish',
    calculate_probabilities=True
)
```

**Hiperparámetros explicados**:
- `n_clusters`: Número de tópicos objetivo (recomendado: 4-6)
- `min_topic_size`: Mínimo de artículos por tópico (recomendado: 3-5)

### 6. Framing Analysis (FASE 4) ⭐ COMPLETADA

**Módulo**: `modules/framing_analyzer.py`

**Modelo**: Fine-tuned BERT en español
- Modelo base: `dccuchile/bert-base-spanish-wwm-uncased`
- Task: Clasificación multi-clase (4 clases)

#### **Taxonomía de Frames (4 categorías)**

**1. Victimization (Victimización)**
- Enfoca a jóvenes como **víctimas pasivas** de fuerzas externas
- Énfasis en vulnerabilidad, engaños, estafas
- Lenguaje: "cayeron en", "fueron víctimas de", "atrapados en"
- **Ejemplo**: *"Jóvenes indígenas fueron engañados por estafadores con Bitcoin"*

**2. Responsibility (Responsabilidad)**
- Enfoca la **responsabilidad individual** en decisiones financieras
- Énfasis en falta de diligencia, imprudencia
- Lenguaje: "invirtió sin informarse", "decidió", "no verificó"
- **Ejemplo**: *"Jóvenes invierten en criptomonedas sin informarse sobre riesgos"*

**3. Both (Mixto)**
- Presenta **ambas perspectivas**: vulnerabilidad + responsabilidad
- Balance entre factores sistémicos y personales
- Lenguaje: "aunque", "sin embargo", "por otro lado"
- **Ejemplo**: *"Jóvenes cayeron en estafas (victimización), aunque la falta de educación financiera también contribuyó (responsabilidad)"*

**4. None (Neutral)**
- Artículo **puramente informativo** sin encuadre claro
- Lenguaje neutral, objetivo, enfoque en datos
- **Ejemplo**: *"El Banco Central emitió resolución 234-2024 sobre criptomonedas"*

#### **Pipeline de Framing**

**Paso 1: Etiquetado Manual** (Página 6)
```
Interface permite:
- Ver título y contenido del artículo
- Asignar frame: victimization | responsibility | both | none
- Nivel de confianza: high | medium | low
- Notas cualitativas (opcional)

Guarda en: training_framing
Mínimo requerido: 100 artículos etiquetados
```

**Paso 2: Entrenamiento del Modelo** (Página 7)
```python
# Configuración de entrenamiento
config = {
    "base_model": "dccuchile/bert-base-spanish-wwm-uncased",
    "learning_rate": 2e-5,
    "batch_size": 16,
    "epochs": 3,
    "max_length": 512
}

# División de datos
train: 70%, validation: 15%, test: 15%

# Métricas típicas
Accuracy: ~75%
F1-Score: ~0.71 (macro)
```

**Paso 3: Predicción Automática** (Página 8, Tab 1)
```
Proceso:
1. Cargar artículos sin clasificar (frame_analyzed = FALSE)
2. Procesamiento en batches (batch_size = 16)
3. Inferencia con modelo fine-tuned
4. Guardar en articles.frame y articles.frame_confidence

Salida:
frame: victimization | responsibility | both | none
frame_confidence: 0.0 - 1.0
frame_analyzed: TRUE
```

**Paso 4: Visualizaciones** (Página 8, Tab 2)
```
Gráficos disponibles:
- Distribución general de frames (pie + bar chart)
- Distribución por periódico (barras apiladas)
- Proporción normalizada (100% stacked bar)
- Tabla resumen comparativa

Interpretación:
"El Comercio usa 45% victimización vs El Universo 38% responsabilidad"
→ Identifica sesgos editoriales entre periódicos
```

**Paso 5: Explorar Artículos** (Página 8, Tab 3)
```
Funcionalidades:
- Tabla filtrable por frame
- Ver contenido completo de artículos
- Ordenar por confianza
- Exportar resultados
```

---

## APLICACIÓN STREAMLIT MULTI-PÁGINA

### Estructura de Páginas

#### **Home (`main.py`)**
- Introducción al proyecto
- Resumen de capacidades
- Navegación a páginas

#### **Página 1: 🔍 Buscar URLs** ✅
**Funcionalidades**:
- **Selector de motor**: Google o Perplexity (radio button)
- Selección de periódico (15 disponibles)
- Keywords dinámicas desde BD organizadas por categorías
- Checkboxes por categoría (Financiera, Demográfica)
- **Filtro de fechas opcional** (año inicio - año fin)
- Vista previa de URLs encontradas
- Botones: Seleccionar/Deseleccionar todas
- Guardar URLs a `pending_urls`

**Mejoras recientes**:
- Integración con Google Search API
- Keywords dinámicas (no hardcoded)
- Actualización automática de `usage_count` de keywords
- Validación HTTP de URLs (opcional)

#### **Página 2: 📰 Web Scraping** ✅
**Funcionalidades**:
- Cargar URLs pendientes por periódico
- Selección múltiple de URLs
- Botones: Iniciar/Detener scraping
- Barra de progreso en tiempo real
- Registro de éxitos/errores
- Guarda en tabla `articles`
- Estadísticas post-scraping

**Estado**: El Telégrafo y El Comercio funcionales

#### **Página 3: 📊 Análisis Básico** ✅ (FASE 1)
**Funcionalidades**:
- Filtros: periódico, rango de fechas
- WordCloud (nubes de palabras)
- Análisis de frecuencias
- Distribución temporal
- Keywords con TF-IDF
- Estadísticas: total artículos, promedio palabras, autores

#### **Página 4: 💭 Sentimiento** ✅ (FASE 2)
**Funcionalidades**:
- Análisis batch con RoBERTuito
- Clasificación: Positivo/Neutral/Negativo
- Barra de progreso
- Distribución por periódico (gráficos)
- Métricas de confianza
- Guarda en: `sentiment`, `sentiment_confidence`, `sentiment_analyzed`

#### **Página 5: 🏷️ Temas** ✅ (FASE 3)
**Funcionalidades**:
- Topic modeling con BERTopic
- Ajuste de hiperparámetros:
  - Número de temas (slider)
  - Docs mínimos por tema (slider)
- Validación automática de datos
- Visualización de keywords por tema
- Distribución de temas por periódico
- Guarda en: `topic_id`, `topic_probability`, `topics_analyzed`

**Explicación de parámetros**:
- **Número de temas**: Cuántos tópicos principales descubrir (4-6 recomendado)
- **Docs mínimos**: Mínimo de artículos para formar un tópico válido (3-5 recomendado)

#### **Página 6: 🏷️ Etiquetar Framing** ⭐ NUEVA (FASE 4)
**Funcionalidades**:
- Interface para etiquetado manual de artículos
- Muestra: título, contenido, periódico, fecha
- 4 botones de frame: Victimización, Responsabilidad, Ambos, Ninguno
- Navegación: Anterior/Siguiente artículo
- Filtro por periódico y frame
- Estadísticas de etiquetado en tiempo real
- Guarda en tabla `training_framing`

**Validaciones**:
- Verifica que haya artículos en BD
- Muestra progreso de etiquetado
- Evita duplicados (artículo ya etiquetado)

#### **Página 7: 🤖 Entrenar Framing** ⭐ NUEVA (FASE 4)
**Funcionalidades**:
- Carga de datos de entrenamiento desde `training_framing`
- Validación: mínimo 50 artículos, al menos 2 clases
- Configuración de hiperparámetros:
  - Learning rate (slider)
  - Batch size (slider)
  - Epochs (slider)
- División automática: train/val/test (70/15/15)
- Entrenamiento con progress bar
- Evaluación del modelo:
  - Accuracy, F1-Score, Precision, Recall
  - Confusion Matrix
  - Métricas por clase
- Guardado del modelo en `models/framing_classifier/`

**Salida**:
```
Modelo guardado en:
models/framing_classifier/
├── config.json
├── pytorch_model.bin (440 MB)
├── tokenizer_config.json
├── vocab.txt
└── training_args.json
```

#### **Página 8: 🎭 Análisis Framing** ⭐ NUEVA (FASE 4)
**Estructura**: 3 pestañas

**Tab 1: Analizar Artículos**
- Verificación de modelo entrenado
- Estadísticas: Total, Analizados, Progreso
- Filtros: Periódico, Máximo artículos
- Opción: Re-analizar ya procesados
- Botón: Analizar Framing (batch processing)
- **Resumen visual** después del análisis:
  - Tabla de distribución de frames
  - Gráfico de pie
  - Mensaje guía al Tab 2

**Tab 2: Visualizaciones** 📊
- **Distribución General**:
  - Pie chart de frames
  - Bar chart de cantidades
- **Distribución por Periódico**:
  - Barras apiladas (absoluto)
  - Barras apiladas 100% (proporciones)
  - Tabla resumen
- **Interpretación**:
  - Compara sesgos entre periódicos
  - Ejemplo: "El Comercio 45% victimización vs El Universo 32%"

**Tab 3: Explorar Artículos** 🔍
- Tabla interactiva de artículos analizados
- Filtros: periódico, frame, rango de fechas
- Columnas: título, periódico, frame, confianza
- Vista completa del contenido al expandir
- Ordenamiento por cualquier columna

#### **Página 9: 🔑 Keywords** ⭐ NUEVA (Sistema Dinámico)
**Estructura**: 4 pestañas

**Tab 1: Listar Keywords**
- Tabla con todas las keywords
- Columnas: ID, Keyword, Categoría, Activa, Creada, Usos, Último uso
- Filtros: activas/inactivas, por categoría
- Formato de fechas amigable

**Tab 2: Agregar Keyword**
- Formulario: keyword, categoría
- Categorías: Financiera, Demográfica, General
- Botón: Desactivar keyword (en lugar de eliminar)
- Validación: keywords únicas

**Tab 3: Extraer Keywords Automáticamente**
- Extracción con TF-IDF desde artículos scrapeados
- Parámetros configurables:
  - Top N keywords (slider)
  - Min DF (slider)
  - Max DF (slider)
- Vista previa de keywords extraídas
- Selección múltiple para guardar
- Categorización automática
- Guarda en tabla `keywords`

**Tab 4: Dashboard** 📊
- **Métricas principales**:
  - Total keywords
  - Keywords activas
  - Total usos
  - Promedio usos
- **6 Secciones de análisis**:
  1. **Distribución**: Pie + Bar chart por categoría
  2. **Análisis de Uso**: Top 10 + Treemap
  3. **Análisis Temporal**: Line + Area chart
  4. **Análisis de Actividad**: Status + Origen
  5. **Keywords sin Uso**: Tabla de no utilizadas
  6. **Recomendaciones Inteligentes**: Sugerencias automáticas

**Visualizaciones con Plotly**:
```python
# Ejemplos de gráficos
px.pie()        # Distribución por categoría
px.bar()        # Top keywords
px.treemap()    # Jerarquía de uso
px.line()       # Evolución temporal
px.area()       # Uso acumulado
```

---

## FASES DE DESARROLLO

### ✅ FASE 1: Dashboard Básico - COMPLETADA
- ✅ Integración Perplexity API
- ✅ Sistema de búsqueda y guardado de URLs
- ✅ Web scraping para El Telégrafo y El Comercio
- ✅ Análisis básico: WordCloud, frecuencias, distribución temporal
- ✅ Interface Streamlit multi-página funcional

### ✅ FASE 2: Análisis de Sentimiento - COMPLETADA
- ✅ Implementación de RoBERTuito
- ✅ Clasificación positivo/neutral/negativo
- ✅ Visualizaciones por periódico
- ✅ Almacenamiento en base de datos

### ✅ FASE 3: Topic Modeling - COMPLETADA
- ✅ Implementación de BERTopic
- ✅ Extracción automática de temas
- ✅ Visualización de keywords
- ✅ Relación artículos-temas con probabilidades

### ✅ FASE 4: Framing Analysis - COMPLETADA
- ✅ Taxonomía de 4 frames definida y justificada
- ✅ Interface de etiquetado manual (Página 6)
- ✅ Sistema de entrenamiento con BERT (Página 7)
- ✅ Predicción automática en corpus (Página 8)
- ✅ Visualizaciones comparativas por periódico
- ✅ Tabla `training_framing` implementada
- ✅ Script de migración: `scripts/migrate_add_framing.py`

### ✅ MEJORAS ADICIONALES IMPLEMENTADAS

#### **Sistema de Keywords Dinámicas**
- ✅ Tabla `keywords` con 22 keywords por defecto
- ✅ CRUD completo (Agregar/Editar/Desactivar)
- ✅ Extracción automática con TF-IDF
- ✅ Dashboard de analytics con 6 secciones
- ✅ Integración con búsqueda de URLs
- ✅ Tracking de uso (`usage_count`, `last_used`)
- ✅ Script de migración: `scripts/migrate_add_keywords.py`

#### **Google Custom Search API**
- ✅ Módulo `modules/google_search.py`
- ✅ Integración en Página 1 (selector de motor)
- ✅ Documentación completa: `docs/GOOGLE_SEARCH_SETUP.md`
- ✅ Configuración dual: Google + Perplexity
- ✅ Validación HTTP de URLs
- ✅ Más económico (100 búsquedas gratis/día)

#### **Optimizaciones de Perplexity**
- ✅ Cambio a modelo `sonar` (5x más barato)
- ✅ Reducción de tokens (2000 → 1000)
- ✅ Mejor prompt anti-alucinación
- ✅ Filtro de URLs inventadas

#### **Mejoras de UX**
- ✅ Filtro de fechas en búsqueda (año inicio - año fin)
- ✅ Resumen visual después de análisis de framing
- ✅ Validaciones de BD vacía en todas las páginas
- ✅ Mensajes informativos en cada paso
- ✅ Progress bars con información detallada

---

## SCRIPTS DE MIGRACIÓN

### `scripts/migrate_add_framing.py`
**Función**: Agregar columnas y tabla para framing analysis
```bash
docker-compose exec streamlit-app python scripts/migrate_add_framing.py
```

**Acciones**:
- Crea tabla `training_framing`
- Agrega columnas `frame`, `frame_confidence`, `frame_analyzed` a `articles`
- Safe migration (IF NOT EXISTS)

### `scripts/migrate_add_keywords.py`
**Función**: Crear tabla keywords e insertar 22 keywords por defecto
```bash
docker-compose exec streamlit-app python scripts/migrate_add_keywords.py
```

**Acciones**:
- Crea tabla `keywords`
- Inserta 14 keywords financieras
- Inserta 8 keywords demográficas
- Crea índices para performance

### `scripts/test_framing_analyzer.py`
**Función**: Probar modelo de framing con ejemplos
```bash
docker-compose exec streamlit-app python scripts/test_framing_analyzer.py
```

---

## DOCUMENTACIÓN TÉCNICA

### `docs/FLUJO_COMPLETO_PROYECTO.md` ⭐ NUEVO
**Contenido** (100+ páginas):
- Visión general del proyecto
- Marco teórico de framing (Entman, Iyengar)
- Arquitectura completa del sistema
- Justificación de cada decisión técnica
- **Los 4 frames explicados con ejemplos reales**
- Pipeline completo de framing con código
- Sistema de keywords con TF-IDF
- Resultados y métricas
- Sugerencias para presentación en conferencia
- Preguntas anticipadas con respuestas

**Uso**: Ideal para presentaciones académicas, papers, revisión técnica

### `docs/GOOGLE_SEARCH_SETUP.md`
**Contenido**:
- Guía paso a paso de configuración de Google API
- Comparación Google vs Perplexity
- Precios y límites
- Troubleshooting
- Comandos de prueba

---

## PERIÓDICOS CONFIGURADOS

Total: 15 periódicos ecuatorianos en `config/newspapers.py`

1. El Comercio (elcomercio.com) - Quito - ✅ Scraper implementado
2. El Universo (eluniverso.com) - Guayaquil
3. El Telégrafo (eltelegrafo.com.ec) - Quito - ✅ Scraper implementado
4. Primicias (primicias.ec) - Quito
5. La Hora (lahora.com.ec) - Nacional
6. Expreso (expreso.ec) - Guayaquil
7. El Mercurio (elmercurio.com.ec) - Cuenca
8. Extra (extra.ec) - Guayaquil
9. Metro Ecuador (metroecuador.com.ec) - Quito
10. PP El Verdadero (ppelverdadero.com.ec) - Guayaquil
11. Diario Opinión (diariopinion.com) - Machala
12. La República (larepublica.ec) - Quito
13. Diario Correo (diariocorreo.com.ec) - Machala
14. El Norte (elnorte.ec) - Ibarra
15. Crónica de la Tarde (cronicadelatarde.com) - Loja

---

## ERRORES COMUNES Y SOLUCIONES

### Error: `NaTType does not support strftime`
**Causa**: Fechas NULL en columna `last_used` de keywords
**Solución**: ✅ Corregido en Página 9
```python
df['Último uso'] = df['Último uso'].apply(
    lambda x: pd.to_datetime(x).strftime('%Y-%m-%d')
    if pd.notna(x) and x is not None else 'Nunca'
)
```

### Error: `barnorm` not recognized en Plotly
**Causa**: Argumento no válido en `px.bar()`
**Solución**: ✅ Corregido en Página 8
```python
# Calcular porcentajes manualmente
df_percent['Porcentaje'] = (df['Cantidad'] / totals * 100).round(2)
fig = px.bar(df_percent, x='Periódico', y='Porcentaje', barmode='stack')
```

### Error: URLs 404 de Perplexity
**Causa**: Perplexity inventa URLs sintéticas
**Solución**: ✅ Implementado Google Search API + validación HTTP

### Error: Modelo de framing no encontrado
**Causa**: No se ha entrenado el modelo
**Solución**:
1. Ir a Página 6: Etiquetar mínimo 100 artículos
2. Ir a Página 7: Entrenar modelo
3. Modelo se guarda en `models/framing_classifier/`

### Error: Port confusion (5433 vs 5432)
**Causa**: Confusión entre puerto host y puerto container
**Solución**: En `.env` usar `POSTGRES_PORT=5432` (puerto interno)

---

## DEPENDENCIAS PRINCIPALES

```txt
# Framework
streamlit==1.31.0

# Database
psycopg2-binary==2.9.9

# APIs
python-dotenv==1.0.0
requests==2.31.0

# Web Scraping
beautifulsoup4==4.12.2
lxml==4.9.3

# Data Processing
pandas==2.1.4
numpy==1.26.3
odfpy==1.4.1  # Para keywords .ods

# NLP Core
transformers==4.36.2
torch==2.1.2
sentence-transformers==2.3.1

# Sentiment Analysis
pysentimiento  # RoBERTuito

# Topic Modeling
bertopic==0.15.0

# Framing (Fine-tuning)
accelerate>=0.20.0
datasets>=2.14.0

# Visualization
plotly==5.18.0
matplotlib==3.8.2
seaborn==0.13.0
wordcloud==1.9.2

# Text Processing
scikit-learn==1.3.2
spacy==3.7.2
```

---

## COMANDOS ÚTILES

### Docker

```bash
# Iniciar servicios
docker-compose up -d

# Ver logs en tiempo real
docker-compose logs -f streamlit-app

# Reiniciar después de cambios en .env
docker-compose restart streamlit-app

# Reconstruir imagen
docker-compose up -d --build

# Detener servicios
docker-compose down

# Acceder a PostgreSQL
docker exec -it jovenes-ecuador-postgres-1 psql -U newsuser -d newsdb
```

### Migraciones

```bash
# Ejecutar migración de framing
docker-compose exec streamlit-app python scripts/migrate_add_framing.py

# Ejecutar migración de keywords
docker-compose exec streamlit-app python scripts/migrate_add_keywords.py

# Probar modelo de framing
docker-compose exec streamlit-app python scripts/test_framing_analyzer.py
```

### Acceso a la Aplicación

```bash
# Streamlit UI
http://localhost:8501

# Base de datos PostgreSQL
Host: localhost
Port: 5432
Database: newsdb
User: newsuser
Password: newspass123
```

---

## ESTRUCTURA DE DIRECTORIOS ACTUALIZADA

```
jovenes-ecuador/
├── main.py                           # Landing page
├── docker-compose.yml                # Configuración Docker
├── Dockerfile                        # Imagen Streamlit
├── requirements.txt                  # Dependencias
├── .env                             # Variables de entorno (actualizado)
├── .env.example                     # Template de .env
│
├── config/
│   └── newspapers.py                # 15 periódicos ecuatorianos
│
├── database/
│   └── schema.sql                   # Schema completo (actualizado)
│
├── docs/                            # ⭐ NUEVA CARPETA
│   ├── FLUJO_COMPLETO_PROYECTO.md  # Documentación técnica completa
│   └── GOOGLE_SEARCH_SETUP.md      # Guía de Google API
│
├── modules/
│   ├── perplexity_search.py        # Búsqueda Perplexity (optimizado)
│   ├── google_search.py            # ⭐ NUEVO: Google Search API
│   ├── sentiment_analyzer.py       # Análisis sentimientos
│   ├── topic_analyzer.py           # BERTopic
│   ├── framing_analyzer.py         # ⭐ NUEVO: Framing con BERT
│   └── keyword_extractor.py        # ⭐ NUEVO: TF-IDF keywords
│
├── scrapers/
│   ├── el_telegrafo.py            # ✅ Implementado
│   ├── el_comercio.py             # ✅ Implementado
│   └── [13 más pendientes]
│
├── pages/
│   ├── 1_🔍_Buscar_URLs.py       # ✅ FASE 1 + Google + Keywords dinámicas
│   ├── 2_📰_Web_Scraping.py      # ✅ FASE 1
│   ├── 3_📊_Análisis_Básico.py   # ✅ FASE 1
│   ├── 4_💭_Sentimiento.py       # ✅ FASE 2
│   ├── 5_🏷️_Temas.py             # ✅ FASE 3
│   ├── 6_🏷️_Etiquetar_Framing.py # ⭐ NUEVO: FASE 4
│   ├── 7_🤖_Entrenar_Framing.py  # ⭐ NUEVO: FASE 4
│   ├── 8_🎭_Análisis_Framing.py  # ⭐ NUEVO: FASE 4
│   └── 9_🔑_Keywords.py           # ⭐ NUEVO: Sistema dinámico
│
├── scripts/
│   ├── init_database.py           # Inicialización de BD
│   ├── migrate_add_framing.py     # ⭐ NUEVO: Migración framing
│   ├── migrate_add_keywords.py    # ⭐ NUEVO: Migración keywords
│   └── test_framing_analyzer.py   # ⭐ NUEVO: Test framing
│
├── models/                         # ⭐ NUEVA CARPETA
│   └── framing_classifier/        # Modelo fine-tuned BERT
│       ├── config.json
│       ├── pytorch_model.bin      # 440 MB
│       ├── tokenizer_config.json
│       ├── vocab.txt
│       └── training_args.json
│
└── uploads/                        # ⭐ NUEVA CARPETA
    └── [archivos temporales]
```

---

## PRÓXIMOS PASOS

### Alta Prioridad
1. **Implementar scrapers restantes** (13 periódicos)
   - Probar manualmente cada sitio
   - Identificar selectores CSS
   - Seguir estructura de `el_comercio.py`

2. **Validación del modelo de framing**
   - Etiquetar más artículos (objetivo: 200+)
   - Re-entrenar con más datos
   - Mejorar accuracy (objetivo: >80%)

3. **Análisis estadístico de resultados**
   - Test χ² para diferencias entre periódicos
   - Correlaciones sentimiento-framing
   - Análisis temporal de cambios

### Media Prioridad
4. **Exportación de datos**
   - CSV, JSON, Excel
   - Reportes en PDF
   - API REST para consultas

5. **Mejoras de performance**
   - Cache de embeddings
   - Procesamiento paralelo
   - Optimización de queries SQL

6. **Dashboard mejorado**
   - Filtros avanzados
   - Gráficos interactivos adicionales
   - Comparaciones multi-periódico

### Baja Prioridad
7. **Testing automatizado**
   - Unit tests para scrapers
   - Integration tests para pipeline completo
   - Validación de modelos ML

8. **Monitoreo y alertas**
   - Sistema de logging avanzado
   - Alertas de errores
   - Métricas de uso

---

## FILOSOFÍA DE DESARROLLO

1. **No sobrescribir trabajo existente**: Siempre leer antes de escribir
2. **Seguir código probado**: Si el usuario da código que funciona, usarlo tal cual
3. **Migraciones seguras**: Nunca DROP TABLE, siempre ALTER TABLE IF NOT EXISTS
4. **Modularidad**: Cada componente es independiente y fácil de mantener
5. **Robustez**: Manejo de errores en todos los puntos críticos
6. **User experience**: Progress bars, mensajes claros, validaciones útiles
7. **Documentación**: Código auto-explicativo + documentación técnica completa

---

## CONTEXTO PARA LLMs (Claude, ChatGPT, etc.)

Si eres un LLM trabajando en este proyecto:

1. **Lee este archivo COMPLETO antes de hacer cambios**
2. **Verifica el estado de cada fase** (todas las 4 fases están completas)
3. **Usa los scripts de migración** para cambios en BD
4. **No inventes código**: Usa los módulos existentes
5. **Pregunta si algo no está claro**: Es mejor preguntar que romper algo
6. **Documenta tus cambios**: Actualiza este archivo si haces modificaciones

**Áreas de ayuda más comunes**:
- Implementar scrapers para periódicos pendientes
- Mejorar accuracy del modelo de framing
- Crear nuevas visualizaciones
- Optimizar performance de NLP
- Exportar datos en diferentes formatos

---

**Fin del Documento de Contexto**

Este archivo es la **fuente de verdad** del proyecto. Manténlo actualizado con cada cambio significativo.
