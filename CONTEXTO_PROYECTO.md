# CONTEXTO DEL PROYECTO - Sistema de Análisis de Noticias Ecuatorianas

## INFORMACIÓN CRÍTICA ANTES DE HACER CUALQUIER CAMBIO

⚠️ **NUNCA SOBRESCRIBIR ARCHIVOS EXISTENTES SIN LEER PRIMERO**
- Este proyecto tiene configuración Docker funcional
- Siempre usar `Read` antes de `Write` o `Edit`
- Usar scripts de migración en lugar de recrear schemas
- Seguir EXACTAMENTE el código probado por el usuario cuando lo proporcione

## CONFIGURACIÓN DEL ENTORNO

### Docker & Base de Datos
- **Sistema**: Docker Compose con PostgreSQL + Streamlit
- **Puerto PostgreSQL**: 5433 (host) → 5432 (container)
- **Base de datos**: newsdb
- **Usuario**: newsuser
- **Password**: newspass123

### Variables de Entorno (.env)
```
PERPLEXITY_API_KEY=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
POSTGRES_HOST=postgres
POSTGRES_PORT=5432  # Puerto interno del container
POSTGRES_DB=newsdb
POSTGRES_USER=newsuser
POSTGRES_PASSWORD=newspass123
```

### Servicios Docker
1. **postgres**: Base de datos PostgreSQL 15-alpine
2. **perplexity-search**: Servicio de búsqueda de URLs
3. **streamlit-app**: Aplicación web Streamlit

## ARQUITECTURA DE LA BASE DE DATOS

### Tabla: pending_urls
- Almacena URLs encontradas por Perplexity API pendientes de scrapear
- Campos: id, newspaper, url, search_query, date_found, scraped, date_scraped, status

### Tabla: articles
- Almacena artículos scrapeados con análisis completo
- Campos principales:
  - url_id, url, newspaper, title, author, date_published, content, word_count, search_query
  - sentiment, sentiment_score, sentiment_analyzed (FASE 2)
  - topic_id, topic_probability, topics_analyzed (FASE 3)
  - frame, frame_confidence, frame_analyzed (FASE 4 - PENDIENTE)

### Tabla: topics
- Almacena temas identificados por BERTopic
- Campos: id, name, keywords, description, document_count

### Tabla: article_topics
- Relación many-to-many entre artículos y temas
- Campos: article_id, topic_id, probability

### Vistas Importantes
- **v_articles_analysis**: Vista completa con todos los análisis
- **v_newspaper_stats**: Estadísticas agregadas por periódico

## MÓDULOS Y FUNCIONALIDADES

### 1. Búsqueda de URLs con Perplexity API

**Archivo**: `modules/perplexity_search.py`

**Configuración Crítica**:
- Modelo: `"sonar"` (NO usar modelos antiguos como llama-3.1)
- Filtrado obligatorio por dominio del periódico
- Evitar URLs de YouTube u otros dominios

**Funcionamiento**:
```python
# Busca URLs relevantes para un tema en un periódico específico
search_urls(newspaper, query, num_results=10)
# Filtra URLs para asegurar que sean del dominio correcto
if newspaper_domain in url:
    filtered_urls.append(url)
```

### 2. Web Scraping

**Archivos**: `scrapers/`

**Scrapers Implementados**:
1. ✅ **El Telégrafo** (`scrapers/el_telegrafo.py`)
2. ✅ **El Comercio** (`scrapers/el_comercio.py`)

**Scrapers Pendientes** (13 periódicos):
- El Universo, Primicias, La Hora, Expreso, El Mercurio, etc.

**Estructura del Scraper**:
```python
class ScraperName:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0...',
            'Accept-Language': 'es-ES,es;q=0.5'
        }

    def scrape(self, url: str) -> dict:
        # Retorna:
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

**Consideraciones**:
- Usar `requests` con headers apropiados
- Parser: `BeautifulSoup` con `lxml`
- Timeout: 10 segundos
- `verify=False` para SSL (si es necesario)
- Filtrar ruido: "Más noticias", "foto:", "publicidad", etc.
- Múltiples selectores de respaldo para robustez

### 3. Aplicación Streamlit Multi-página

**Estructura de Páginas**:

#### Landing Page (`main.py`)
- Introducción al proyecto
- Navegación a otras páginas
- Resumen de capacidades

#### Página 1: 🔍 Buscar URLs (`pages/1_🔍_Buscar_URLs.py`)
- Seleccionar periódico de lista de 15 diarios ecuatorianos
- Ingresar consulta de búsqueda
- Ver resultados de Perplexity API
- Botones "Seleccionar todas" / "Deseleccionar todas" (funcionales con st.session_state)
- Guardar URLs seleccionadas a `pending_urls`

#### Página 2: 📰 Web Scraping (`pages/2_📰_Web_Scraping.py`)
- Cargar URLs pendientes por periódico
- Selección múltiple de URLs
- Botones: Iniciar/Detener scraping
- Barra de progreso y registro en tiempo real
- Guarda artículos en tabla `articles`
- Muestra estadísticas de artículos scrapeados

**Estado actual**: El Telégrafo y El Comercio disponibles, otros muestran "🚧 En construcción"

#### Página 3: 📊 Análisis Básico (`pages/3_📊_Análisis_Básico.py`)
**Estado**: ✅ COMPLETADA (FASE 1)

Funcionalidades:
- Selección de periódico y rango de fechas
- Nubes de palabras (WordCloud)
- Análisis de frecuencias de palabras
- Distribución de artículos por periódico
- Cobertura temporal (timeline)
- Extracción de keywords con TF-IDF
- Estadísticas: total artículos, promedio palabras, autores únicos

#### Página 4: 💭 Sentimiento (`pages/4_💭_Sentimiento.py`)
**Estado**: ✅ COMPLETADA (FASE 2)

Funcionalidades:
- Análisis de sentimiento con BERT multilingüe
- Modelo: `nlptown/bert-base-multilingual-uncased-sentiment`
- Clasificación: Positivo / Neutral / Negativo
- Score de confianza (0-1)
- Distribución de sentimientos por periódico
- Gráficos de barras y métricas
- Guarda en columnas: `sentiment`, `sentiment_score`, `sentiment_analyzed`

#### Página 5: 🏷️ Temas (`pages/5_🏷️_Temas.py`)
**Estado**: ✅ COMPLETADA (FASE 3)

Funcionalidades:
- Topic modeling con BERTopic
- Modelo embeddings: `paraphrase-multilingual-MiniLM-L12-v2`
- Requiere mínimo 15 documentos
- Ajuste automático de número de tópicos según cantidad de documentos
- Visualización de keywords por tema
- Distribución de temas por periódico
- Guarda en tabla `topics` y columnas `topic_id`, `topic_probability`

**Configuración BERTopic**:
```python
min_topic_size = max(3, len(valid_docs) // 10)
n_topics = max(3, min(10, len(valid_docs) // 8))

topic_model = BERTopic(
    embedding_model=sentence_model,
    min_topic_size=min_topic_size,
    nr_topics=n_topics,
    language='spanish',
    calculate_probabilities=True,
    vectorizer_model=CountVectorizer(
        stop_words=spanish_stopwords,
        min_df=1,
        max_df=0.95,
        ngram_range=(1, 2)
    )
)
```

## FASES DE DESARROLLO

### ✅ FASE 1: Dashboard Básico - COMPLETADA
- Integración Perplexity API
- Sistema de búsqueda y guardado de URLs
- Web scraping para El Telégrafo y El Comercio
- Análisis básico: WordCloud, frecuencias, distribución temporal
- Interface Streamlit multi-página funcional

### ✅ FASE 2: Análisis de Sentimiento - COMPLETADA
- Implementación de BERT multilingüe
- Clasificación positivo/neutral/negativo
- Visualizaciones por periódico
- Almacenamiento en base de datos

### ✅ FASE 3: Topic Modeling - COMPLETADA
- Implementación de BERTopic
- Extracción automática de temas
- Visualización de keywords
- Relación artículos-temas con probabilidades

### ⏳ FASE 4: Framing Analysis - PENDIENTE

**Objetivo**: Clasificar artículos según el enfoque narrativo

**Clasificación**:
1. **Marco de Victimización**: Enfatiza el sufrimiento, injusticia, aspectos emocionales
2. **Marco de Responsabilidad**: Enfatiza causas, responsables, soluciones, accountability

**Pasos a implementar**:

1. **Interface de Etiquetado Manual**:
   - Crear página para etiquetar manualmente una muestra de artículos
   - Mostrar título y contenido
   - Botones: "Victimización" / "Responsabilidad" / "Ambos" / "Ninguno"
   - Guardar en tabla `training_framing` con campos:
     - article_id, frame_label, labeled_by, labeled_at, confidence

2. **Preparación de Datos de Entrenamiento**:
   - Objetivo: Mínimo 100-200 artículos etiquetados por clase
   - Balancear clases si es necesario
   - Crear splits: train (70%), validation (15%), test (15%)

3. **Fine-tuning de BERT**:
   - Modelo base: `dccuchile/bert-base-spanish-wwm-uncased` o similar
   - Task: Clasificación binaria o multi-clase
   - Métricas: Accuracy, F1-score, Precision, Recall
   - Guardar modelo fine-tuneado en `models/framing_classifier/`

4. **Inferencia y Visualización**:
   - Aplicar modelo a todos los artículos
   - Guardar en columnas: `frame`, `frame_confidence`, `frame_analyzed`
   - Crear página `6_🎭_Framing.py` con:
     - Distribución de frames por periódico
     - Comparación entre periódicos
     - Ejemplos de artículos por frame
     - Análisis temporal de frames

5. **Análisis Comparativo**:
   - Comparar tratamiento del mismo tema entre periódicos
   - Identificar sesgos narrativos
   - Visualizaciones comparativas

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

## ERRORES COMUNES Y SOLUCIONES

### Error: "Column X does not exist"
**Causa**: Schema no actualizado en base de datos existente
**Solución**: Crear script de migración con `ALTER TABLE IF NOT EXISTS`
```python
cursor.execute("""
    ALTER TABLE articles
    ADD COLUMN IF NOT EXISTS sentiment TEXT,
    ADD COLUMN IF NOT EXISTS sentiment_score REAL;
""")
```

### Error: Perplexity API 400 Bad Request
**Causa**: Modelo antiguo o parámetros incorrectos
**Solución**: Usar modelo `"sonar"` con temperatura 0.2, max_tokens 2000

### Error: URLs de dominios incorrectos
**Causa**: Perplexity devuelve URLs de cualquier dominio
**Solución**: Filtrar URLs en `perplexity_search.py`:
```python
if newspaper_domain in url:
    filtered_urls.append(url)
```

### Error: BERTopic "max_df corresponds to < documents than min_df"
**Causa**: Muy pocos documentos para topic modeling
**Solución**:
- Requerir mínimo 15 documentos
- Ajustar `min_df=1`, `max_df=0.95`
- Calcular dinámicamente `min_topic_size` y `n_topics`

### Error: Port confusion (5433 vs 5432)
**Causa**: Confusión entre puerto host y puerto container
**Solución**: En `.env` usar `POSTGRES_PORT=5432` (puerto interno)

## SCRIPTS ÚTILES

### Migración completa de schema
```bash
python scripts/migrate_full_schema.py
```
Agrega todas las columnas de análisis sin perder datos.

### Búsqueda desde línea de comandos
```bash
python scripts/perplexity_search_standalone.py
```
Busca URLs y guarda en `pending_urls` sin usar Streamlit.

## DEPENDENCIAS PRINCIPALES

```
streamlit
psycopg2-binary
python-dotenv
requests
beautifulsoup4
lxml
pandas
numpy
transformers
torch
bertopic
sentence-transformers
wordcloud
matplotlib
plotly
scikit-learn
```

## COMANDOS DOCKER

### Iniciar servicios
```bash
docker-compose up -d
```

### Ver logs
```bash
docker-compose logs -f streamlit-app
docker-compose logs -f postgres
```

### Detener servicios
```bash
docker-compose down
```

### Reconstruir después de cambios
```bash
docker-compose up -d --build
```

### Acceder a PostgreSQL
```bash
docker exec -it <postgres-container-id> psql -U newsuser -d newsdb
```

## PRÓXIMOS PASOS INMEDIATOS

1. **Implementar scrapers restantes** (13 periódicos pendientes)
   - Probar manualmente cada sitio
   - Identificar selectores CSS correctos
   - Seguir estructura de `el_comercio.py`

2. **Comenzar FASE 4: Framing Analysis**
   - Crear interface de etiquetado manual
   - Recopilar 200+ ejemplos etiquetados
   - Fine-tune modelo BERT español

3. **Mejoras y optimización**
   - Cache de embeddings para topic modeling
   - Procesamiento batch de análisis
   - Exportación de datos (CSV, JSON)
   - Filtros avanzados en dashboard

4. **Testing y validación**
   - Probar scrapers con múltiples URLs
   - Validar calidad de análisis de sentimiento
   - Evaluar coherencia de topics

## NOTAS IMPORTANTES

- **Idioma**: Todo el NLP está configurado para español
- **Stopwords**: Usar lista española en análisis de texto
- **Encoding**: UTF-8 en todos los archivos
- **Timezone**: Considerar timezone de Ecuador (UTC-5)
- **Rate limiting**: Agregar delays en scraping para no saturar servidores
- **Error handling**: Todos los scrapers deben retornar error descriptivo
- **User-Agent**: Usar User-Agent realista para evitar bloqueos

## ESTRUCTURA DE DIRECTORIOS

```
code/
├── main.py                          # Landing page
├── docker-compose.yml               # Configuración Docker
├── Dockerfile                       # Imagen de Streamlit
├── requirements.txt                 # Dependencias Python
├── .env                            # Variables de entorno
├── config/
│   └── newspapers.py               # Configuración de periódicos
├── database/
│   └── schema.sql                  # Schema completo de BD
├── modules/
│   ├── perplexity_search.py       # Búsqueda de URLs
│   ├── sentiment_analyzer.py      # Análisis de sentimiento
│   └── topic_analyzer.py          # Topic modeling
├── scrapers/
│   ├── el_telegrafo.py           # ✅ Implementado
│   ├── el_comercio.py            # ✅ Implementado
│   └── [13 más pendientes]
├── pages/
│   ├── 1_🔍_Buscar_URLs.py       # ✅ FASE 1
│   ├── 2_📰_Web_Scraping.py      # ✅ FASE 1
│   ├── 3_📊_Análisis_Básico.py   # ✅ FASE 1
│   ├── 4_💭_Sentimiento.py       # ✅ FASE 2
│   ├── 5_🏷️_Temas.py             # ✅ FASE 3
│   └── [6_🎭_Framing.py]         # ⏳ FASE 4 pendiente
└── scripts/
    ├── migrate_full_schema.py     # Migración segura de schema
    └── perplexity_search_standalone.py

```

## FILOSOFÍA DE DESARROLLO

1. **No sobrescribir trabajo existente**: Siempre leer antes de escribir
2. **Seguir código probado**: Si el usuario da código que funciona, usarlo tal cual
3. **Migraciones seguras**: Nunca DROP TABLE, siempre ALTER TABLE IF NOT EXISTS
4. **Modularidad**: Cada scraper es independiente, fácil de mantener
5. **Robustez**: Manejo de errores en todos los puntos críticos
6. **User experience**: Progress bars, mensajes claros, interrupciones posibles

---

**Última actualización**: 2025-10-16
**Estado**: FASES 1-3 completadas, FASE 4 pendiente, 2/15 scrapers implementados
