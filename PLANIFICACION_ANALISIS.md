# 📊 Planificación de Módulo de Análisis

## 🎯 Objetivo General
Analizar cómo los periódicos ecuatorianos abordan las problemáticas socioeconómicas juveniles, identificando narrativas, sesgos y encuadres mediáticos.

---

## 📅 ROADMAP DE IMPLEMENTACIÓN

### ✅ **COMPLETADO**
- [x] Sistema de búsqueda de URLs con Perplexity API
- [x] Web Scraping de artículos (El Telégrafo implementado)
- [x] Base de datos con tablas `pending_urls` y `articles`
- [x] Interfaz multipage con Streamlit

---

## 🚀 **FASES DE ANÁLISIS**

### **FASE 1: Dashboard de Estadísticas Básicas** ⏳ EN PROGRESO
**Página:** `3_📊_Análisis_Básico.py`
**Duración estimada:** 1-2 días
**Estado:** 🟡 Iniciando

#### Visualizaciones:
- [x] Planificación completa
- [ ] 📈 **Cobertura temporal**: Artículos publicados por fecha
- [ ] 📰 **Distribución por periódico**: Comparativa de cantidad
- [ ] 🔤 **Palabras más frecuentes**: WordCloud + ranking top 20
- [ ] 📏 **Longitud de artículos**: Histograma de word_count
- [ ] 🏷️ **Keywords detectadas**: Frecuencia de términos clave
- [ ] 📊 **Métricas generales**: Total artículos, promedio palabras, etc.

#### Filtros interactivos:
- [ ] Rango de fechas
- [ ] Selección múltiple de periódicos
- [ ] Keywords específicas

#### Tecnologías:
```python
pandas              # Manipulación de datos
plotly              # Gráficos interactivos
wordcloud           # Nubes de palabras
collections.Counter # Conteo de palabras
```

---

### **FASE 2: Análisis de Sentimiento** 📋 PENDIENTE
**Página:** `4_💭_Sentimiento.py`
**Duración estimada:** 2-3 días
**Estado:** 🔴 No iniciado

#### Análisis:
- [ ] 😊😐😡 **Sentimiento por artículo** (Positivo/Neutral/Negativo)
- [ ] 📊 **Comparativa entre periódicos**: Distribución de sentimientos
- [ ] 📈 **Evolución temporal**: ¿Cambió el tono con el tiempo?
- [ ] 🎯 **Sentimiento por keyword**: Análisis por problemática
- [ ] 🔝 **Artículos más positivos/negativos**: Top 10 de cada categoría

#### Modelo sugerido:
```python
# Opción 1: pysentimiento (específico para español latinoamericano)
from pysentimiento import create_analyzer
analyzer = create_analyzer(task="sentiment", lang="es")

# Opción 2: transformers con modelo multilingüe
from transformers import pipeline
sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model="nlptown/bert-base-multilingual-uncased-sentiment"
)
```

#### Métricas a calcular:
- Score promedio por periódico
- Desviación estándar (consistencia)
- Distribución porcentual (pos/neu/neg)

#### Visualizaciones:
- Gráfico de barras apiladas por periódico
- Serie temporal de sentimiento promedio
- Scatter plot: sentimiento vs longitud del artículo
- Tabla clasificada con artículos

---

### **FASE 3: Topic Modeling** 📋 PENDIENTE
**Página:** `5_🏷️_Temas.py`
**Duración estimada:** 3-4 días
**Estado:** 🔴 No iniciado

#### Objetivo:
Identificar temas latentes en los artículos sin supervisión previa.

#### Análisis:
- [ ] 🧩 **Identificar temas latentes** (8-10 temas)
- [ ] 📊 **Visualización de temas**: WordCloud por tema
- [ ] 🗺️ **Distribución por periódico**: Heatmap tema x periódico
- [ ] 📈 **Evolución temporal**: ¿Qué temas crecen/decrecen?
- [ ] 🔍 **Artículos representativos**: Top 5 por tema

#### Modelos sugeridos:
```python
# Opción 1: BERTopic (recomendado - más moderno)
from bertopic import BERTopic
topic_model = BERTopic(
    language="spanish",
    nr_topics=8,
    min_topic_size=5
)

# Opción 2: LDA clásico
from gensim.models import LdaModel
from gensim.corpora import Dictionary
```

#### Temas esperados:
1. **Criptomonedas**: bitcoin, inversión, fraude, estafa
2. **Préstamos informales**: gota a gota, usura, deuda, interés
3. **Apuestas online**: casino, adicción, juego, riesgo
4. **Estafas piramidales**: ponzi, víctimas, dinero, promesa
5. **Educación financiera**: desconocimiento, formación, prevención
6. **Regulación**: ley, control, autoridad, fiscalización
7. **Casos específicos**: nombres, lugares, eventos
8. **Impacto social**: familia, jóvenes, consecuencias

#### Visualizaciones:
- Gráfico interactivo de temas (pyLDAvis o similar)
- Heatmap de distribución
- WordClouds por tema
- Red de co-ocurrencias

---

### **FASE 4: Análisis de Encuadre (Framing)** 📋 PENDIENTE
**Página:** `6_🎭_Encuadre.py`
**Duración estimada:** 4-5 días
**Estado:** 🔴 No iniciado

#### ⭐ CORE DEL PROYECTO
**Pregunta central:** ¿Los periódicos presentan a los jóvenes como **víctimas** o como **responsables**?

#### Proceso:

##### 1. **Etiquetado manual** (100-200 artículos)
Crear herramienta de anotación en Streamlit:
- [ ] Interface de etiquetado
- [ ] Categorías de frames:
  - `victimización`: "jóvenes engañados", "caen en trampa"
  - `responsabilidad_individual`: "irresponsables", "falta de criterio"
  - `problema_sistémico`: "fallo institucional", "falta de regulación"
  - `educación_financiera`: "falta de formación", "desconocimiento"
  - `tecnología_negativa`: "culpa a la tecnología", "redes sociales"
  - `neutral`: Sin frame claro

##### 2. **Entrenamiento de clasificador**
```python
# Opción 1: Clasificador clásico
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split

# Opción 2: BERT fine-tuned
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments
)
```

##### 3. **Clasificación automática**
- [ ] Aplicar modelo a todos los artículos
- [ ] Calcular score de confianza
- [ ] Revisar casos ambiguos

#### Análisis:
- [ ] Distribución de frames por periódico
- [ ] Evolución temporal de narrativas
- [ ] Frames por tipo de problemática
- [ ] Correlación frame x sentimiento
- [ ] Artículos representativos por frame

#### Visualizaciones:
- Gráfico de barras por periódico
- Serie temporal de frames
- Sankey diagram: periódico → frame → problemática
- Tabla de artículos clasificados

#### Métricas clave:
- % victimización vs % responsabilidad por periódico
- Índice de sesgo (custom metric)
- Consistency score (qué tan consistente es cada periódico)

---

### **FASE 5: Análisis Comparativo** 📋 PENDIENTE
**Página:** `7_⚖️_Comparativa.py`
**Duración estimada:** 2 días
**Estado:** 🔴 No iniciado

#### Comparaciones:
- [ ] 📰 **Periódico vs Periódico**: Matriz de diferencias
- [ ] 🏙️ **Quito vs Guayaquil**: ¿Enfoque diferente por ciudad?
- [ ] 📅 **Temporal**: Antes vs Después de eventos clave
- [ ] 💰 **Por problemática**: Criptos vs Préstamos vs Apuestas
- [ ] 🎭 **Frame dominante**: Quién victimiza más, quién responsabiliza más

#### Visualizaciones:
```python
# Radar charts para comparar periódicos
import plotly.graph_objects as go

# Heatmaps de correlaciones
import seaborn as sns

# Network graphs de co-ocurrencias
import networkx as nx
```

#### Análisis estadísticos:
- Chi-cuadrado para diferencias significativas
- ANOVA para comparar medias
- Correlaciones entre variables

---

### **FASE 6: Búsqueda y Exploración** 📋 PENDIENTE
**Página:** `8_🔎_Explorar_Artículos.py`
**Duración estimada:** 1 día
**Estado:** 🔴 No iniciado

#### Funcionalidades:
- [ ] 🔍 **Búsqueda fulltext** en títulos y contenido
- [ ] 🎚️ **Filtros avanzados**:
  - Periódico
  - Rango de fechas
  - Sentimiento
  - Tema (topic)
  - Frame
  - Keywords
  - Longitud mínima/máxima
- [ ] 📄 **Vista completa**: Mostrar artículo con todos sus metadatos
- [ ] 📊 **Métricas del artículo**: Badges con sentimiento, tema, frame
- [ ] 💾 **Exportar**: CSV, JSON, Excel
- [ ] 🔗 **Link al artículo original**

#### UI Features:
- Paginación
- Ordenamiento (por fecha, relevancia, sentimiento)
- Highlighting de términos buscados
- Modo lectura completa

---

## 🛠️ **STACK TECNOLÓGICO**

### **NLP & ML:**
```bash
# Análisis básico
pip install pandas numpy

# NLP en español
pip install spacy
python -m spacy download es_core_news_md

# Sentimiento
pip install pysentimiento
# o
pip install transformers torch

# Topic Modeling
pip install bertopic
pip install gensim

# Clasificación
pip install scikit-learn xgboost

# Embeddings
pip install sentence-transformers
```

### **Visualización:**
```bash
pip install plotly              # Gráficos interactivos
pip install wordcloud           # Nubes de palabras
pip install matplotlib seaborn  # Gráficos estáticos
pip install networkx            # Grafos
pip install pyLDAvis            # Visualización de LDA
```

### **Utilidades:**
```bash
pip install python-dateutil     # Manejo de fechas
pip install unidecode           # Normalización de texto
pip install nltk                # Toolkit NLP
```

---

## 📊 **CRONOGRAMA**

| Semana | Fase | Entregables |
|--------|------|-------------|
| **Semana 1** | FASE 1 + FASE 2 | Dashboard básico + Análisis de sentimiento |
| **Semana 2** | FASE 3 + Etiquetado | Topic Modeling + 100 artículos etiquetados |
| **Semana 3** | FASE 4 | Clasificador de frames + Análisis completo |
| **Semana 4** | FASE 5 + FASE 6 | Comparativa + Explorador + Reporte final |

---

## 🎯 **MÉTRICAS DE ÉXITO**

### Cuantitativas:
- ✅ Mínimo 500 artículos scrapeados
- ✅ Cobertura de 6+ periódicos
- ✅ Accuracy > 75% en clasificación de frames
- ✅ Identificación de 8+ temas distintos

### Cualitativas:
- ✅ Insights accionables sobre sesgos mediáticos
- ✅ Identificación de diferencias entre periódicos
- ✅ Respuesta clara a la pregunta: ¿Victimización o responsabilidad?
- ✅ Visualizaciones claras y comprensibles
- ✅ Código documentado y reutilizable

---

## 📝 **PREGUNTAS DE INVESTIGACIÓN A RESPONDER**

1. **¿Qué periódico cubre más estas problemáticas?**
2. **¿Cómo ha evolucionado la cobertura en el tiempo?**
3. **¿Qué sentimiento predomina? (positivo/negativo/neutral)**
4. **¿Qué temas emergen del análisis no supervisado?**
5. **¿Los periódicos victimizan o responsabilizan a los jóvenes?** ⭐
6. **¿Hay diferencias entre periódicos de Quito vs Guayaquil?**
7. **¿Qué problemática recibe más atención? (criptos/préstamos/apuestas)**
8. **¿Se cita a expertos, jóvenes o autoridades?**
9. **¿Existe correlación entre sentimiento y frame?**
10. **¿Qué narrativas son más consistentes en cada periódico?**

---

## 🚀 **PRÓXIMO PASO: FASE 1**

### Implementar Dashboard de Estadísticas Básicas

**Tareas inmediatas:**
1. [ ] Crear `pages/3_📊_Análisis_Básico.py`
2. [ ] Implementar función de carga de datos desde `articles`
3. [ ] Crear visualizaciones con Plotly
4. [ ] Generar WordCloud
5. [ ] Implementar filtros interactivos
6. [ ] Agregar métricas y KPIs
7. [ ] Testing con datos reales

**Tiempo estimado:** 4-6 horas

---

## 📚 **RECURSOS Y REFERENCIAS**

### Papers académicos:
- Entman, R. (1993) - "Framing: Toward Clarification of a Fractured Paradigm"
- Scheufele, D. & Tewksbury, D. (2007) - "Framing, Agenda Setting, and Priming"

### Tutoriales:
- BERTopic: https://maartengr.github.io/BERTopic/
- Pysentimiento: https://github.com/pysentimiento/pysentimiento
- Streamlit: https://docs.streamlit.io/

### Datasets de referencia:
- Corpus de noticias en español (TASS)
- Spanish Billion Words Corpus

---

**Última actualización:** 2025-10-16
**Versión:** 1.0
