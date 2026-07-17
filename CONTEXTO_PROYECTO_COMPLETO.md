# 📋 Contexto Completo del Proyecto: Jóvenes Ecuador

## 🎯 Objetivo del Proyecto

Análisis de medios ecuatorianos sobre **explotación económica digital** de jóvenes (18-24 años). Identificar, clasificar y analizar artículos periodísticos que hablan sobre:

- 🏦 **Préstamos online/chulco digital** (online_loan)
- 🎰 **Apuestas online** (gambling)
- 💰 **Fraude de inversión** (investment_fraud)
- ⚪ **Ninguno** (none)

---

## 🏗️ Arquitectura del Sistema

### Stack Tecnológico
```
├── Docker Compose
│   ├── news-postgres (PostgreSQL 13)
│   └── news-streamlit (Python 3.11 + Streamlit)
├── PostgreSQL Database: newsdb
├── Streamlit Multi-página
└── APIs: Perplexity, OpenRouter (Xiaomi, Nvidia, Mistral)
```

### Base de Datos Principal: `articles`

**Columnas clave:**
```sql
-- Información básica
id, url, newspaper, title, author, date_published, content, word_count

-- Etiquetas de Exploitation (4 modelos)
exploitation_type                    -- Perplexity
exploitation_xiaomi_type            -- Xiaomi MiMo
exploitation_nvidia_type            -- Nvidia Nemotron
exploitation_allen_type             -- Mistral (llamado "allen" en BD)
manual_label                        -- Etiqueta manual del investigador

-- Análisis Multidimensional (sistema Ganna adaptado)
relevance, relevance_reason         -- ¿Es relevante al tema?
tragedy_impact, tragedy_reason      -- Tipo de tragedia (Debt, Scam, Theft, etc.)
economic_loss, economic_loss_reason -- ¿Hubo pérdida económica?
youth_related, youth_reason         -- ¿Involucra jóvenes 18-24?
multidim_analyzed, multidim_analyzed_at

-- Otros análisis (implementados pero sin UI)
sentiment, sentiment_score          -- Análisis de sentimientos
frame, frame_confidence             -- Framing analysis
topic_id, topic_probability         -- Topic modeling
```

---

## 📁 Estructura del Proyecto

```
/home/dextrox/development/jovenes-ecuador/
├── database/
│   └── schema.sql                    # Esquema completo de la BD
├── modules/
│   ├── perplexity_search.py          # Búsqueda de URLs con Perplexity
│   ├── perplexity_extractor.py       # Extracción y clasificación
│   ├── perplexity_multidim.py        # Análisis multidimensional
│   └── openrouter_*.py               # Xiaomi, Nvidia, Mistral
├── pages/                            # Páginas Streamlit
│   ├── 1_🔍_Buscar_URLs.py
│   ├── 2_📰_Web_Scraping.py
│   ├── 3_📊_Análisis_Básico.py
│   ├── 4_📊_Comparación_Modelos.py
│   ├── 10_🏷️_Etiquetar_Exploitation.py
│   ├── 12_📤_Cargar_Excel.py
│   ├── 13_📈_Análisis_Multidimensional.py
│   └── 14_⚙️_Progreso_Análisis.py
├── scripts/
│   ├── migrate_add_multidim.sql
│   ├── apply_manual_labels.sql
│   ├── backfill_multidim_labels.py   # Procesar artículos existentes
│   ├── backfill_all_auto.py          # Versión automática completa
│   └── export_complete_report.py     # Exportar Excel/CSV
└── .env                              # API keys
```

---

## 🔄 Flujo de Trabajo

### 1. Búsqueda de URLs
- **Página:** `1_🔍_Buscar_URLs.py`
- Usa Perplexity API con citations
- Valida URLs con HTTP HEAD
- Guarda en tabla `pending_urls`

### 2. Extracción de Artículos
- **Página:** `2_📰_Web_Scraping.py`
- Scraping con requests + BeautifulSoup
- Guarda en tabla `articles`
- Detección de duplicados por hash

### 3. Clasificación de Exploitation
- **Página:** `10_🏷️_Etiquetar_Exploitation.py`
- **4 modelos automáticos:**
  1. Perplexity (modelo principal)
  2. Xiaomi MiMo (vía OpenRouter)
  3. Nvidia Nemotron (vía OpenRouter)
  4. Mistral (vía OpenRouter, llamado "allen")
- **Etiquetado manual:** Investigador puede corregir

### 4. Análisis Multidimensional
- **Módulo:** `modules/perplexity_multidim.py`
- **Sistema Ganna adaptado** al contexto ecuatoriano
- **4 dimensiones independientes:**
  1. **Relevancia:** ¿Es relevante al tema?
  2. **Tragedia:** Debt, Scam, Theft, Violence, etc.
  3. **Pérdida económica:** ¿Hubo pérdida real cuantificable?
  4. **Jóvenes:** ¿Involucra jóvenes 18-24 o estudiantes?
- Cada dimensión incluye: valor + razón/justificación

### 5. Comparación y Validación
- **Página:** `4_📊_Comparación_Modelos.py`
- Tab 1: Comparación entre modelos
- Tab 2: Modelos vs Etiqueta Manual
- Matriz de confusión, accuracy, heatmaps

---

## 🎨 Páginas Streamlit Disponibles

| # | Página | Función |
|---|--------|---------|
| 1 | 🔍 Buscar URLs | Búsqueda con Perplexity + validación HTTP |
| 2 | 📰 Web Scraping | Extracción de contenido de URLs |
| 3 | 📊 Análisis Básico | Estadísticas generales |
| 4 | 📊 Comparación Modelos | Comparar 4 modelos + manual |
| 10 | 🏷️ Etiquetar Exploitation | Clasificar artículos (auto + manual) |
| 12 | 📤 Cargar Excel | Subir URLs desde Excel |
| 13 | 📈 Análisis Multidimensional | Dashboard de 4 dimensiones |
| 14 | ⚙️ Progreso Análisis | Monitor + descarga de reportes |

---

## 🤖 Modelos y APIs Utilizados

### APIs de Clasificación
| Modelo | API | Uso |
|--------|-----|-----|
| **Perplexity Sonar** | Perplexity API | Búsqueda, extracción, clasificación principal |
| **Xiaomi MiMo** | OpenRouter | Clasificación complementaria |
| **Nvidia Nemotron** | OpenRouter | Clasificación complementaria |
| **Mistral** | OpenRouter | Clasificación complementaria |

### Sistema Multidimensional
- **Perplexity Sonar** con prompt adaptado al contexto ecuatoriano
- Inspirado en investigación de Ganna (Indonesia)
- Adaptaciones:
  - "mahasiswa" → "estudiante universitario"
  - "pinjol" → "chulco digital", "préstamo online"
  - "judi online" → "apuestas online"

---

## 📊 Datos Actuales (Marzo 2026)

- **Total artículos:** 530
- **Con contenido válido:** 530
- **Etiquetados (exploitation):** 530 (100%)
- **Con etiqueta manual:** 530 (100%)
- **Con análisis multidimensional:** ~220+ (en proceso)
- **Periódicos:** El Comercio, El Universo, Primicias, Extra, El Telégrafo, La Gaceta, El Diario, Expreso

---

## 🔑 Conceptos Clave

### Etiquetas de Exploitation
- **investment_fraud:** Esquemas Ponzi, pirámides, estafas cripto
- **online_loan:** Chulco digital, préstamos informales, usura
- **gambling:** Casinos online, apuestas deportivas
- **none:** No relevante al tema

### Sistema Multidimensional
- Cada artículo se evalúa en **4 dimensiones independientes**
- No es clasificación mutualmente excluyente
- Ejemplo: un artículo puede ser:
  - Relevante: SÍ
  - Tragedia: Debt
  - Pérdida económica: SÍ ($5,000)
  - Jóvenes: SÍ (estudiante 22 años)

---

## 🚀 Comandos Útiles

### Docker
```bash
# Levantar servicios
docker-compose up -d

# Ver logs
docker-compose logs -f news-streamlit

# Ejecutar migraciones SQL
docker exec -i news-postgres psql -U newsuser -d newsdb < database/schema.sql
```

### Scripts de Procesamiento
```bash
# Procesar todos los artículos pendientes (análisis multidimensional)
docker exec news-streamlit python scripts/backfill_all_auto.py

# Exportar reporte completo
docker exec news-streamlit python scripts/export_complete_report.py

# Aplicar etiquetas manuales por keywords
docker exec -i news-postgres psql -U newsuser -d newsdb < scripts/apply_manual_labels.sql
```

### Base de Datos
```bash
# Conectar a PostgreSQL
docker exec -it news-postgres psql -U newsuser -d newsdb

# Ver estructura de tabla articles
\d articles

# Contar artículos por etiqueta
SELECT manual_label, COUNT(*) FROM articles GROUP BY manual_label;

# Ver progreso del análisis multidimensional
SELECT COUNT(*) FROM articles WHERE multidim_analyzed = TRUE;
```

---

## ⚠️ Notas Importantes

1. **CONTEXTO_PROYECTO.md está desactualizado** - No refleja el estado actual
2. **Modelo "Allen" en BD = Mistral en UI** - Es el mismo modelo
3. **Manual label vs Exploitation type:**
   - `manual_label`: Etiqueta corregida por investigador
   - `exploitation_type`: Etiqueta automática de Perplexity
4. **Análisis multidimensional:**
   - Solo aplicado a artículos con contenido válido
   - Procesamiento asíncrono (puede tomar horas)
   - Costo: ~$0.003 USD por artículo
5. **API Keys en .env:**
   - `PERPLEXITY_API_KEY`
   - `OPENROUTER_API_KEY`

---

## 🎓 Referencias Académicas

- **Sistema Ganna:** Framework de análisis multidimensional de explotación digital (Indonesia)
- **Adaptación Ecuador:** Contexto local de chulco digital, estafas piramidales, apuestas online
- **Investigación:** Jóvenes 18-24 años como grupo vulnerable

---

## 📞 Contacto y Acceso

- **Puerto Streamlit:** 8501
- **PostgreSQL:** localhost:5432
- **Base de datos:** newsdb
- **Usuario:** newsuser
- **Password:** newspass123

---

**Última actualización:** Marzo 2026
**Estado del proyecto:** En desarrollo activo
**Próximas funcionalidades:** Análisis temporal, sentiment analysis mejorado, topic modeling
