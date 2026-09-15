# Gap Analysis: Metodología WP-1 vs. Estado Actual del Código

Comparación entre lo que exige el documento **"WP-1 Text Mining Research Methodology"** (proyecto STRONG-YOUTH) y lo que realmente está implementado en este repositorio.

## Resumen ejecutivo

| # | Requisito del WP-1 | Estado |
|---|---|---|
| 1 | Scraping de noticias + etiquetado + análisis de sentimiento (3 clases) | ✅ Implementado |
| 2 | Topic modeling / clustering de noticias | ❌ No implementado (código eliminado, solo quedan restos huérfanos) |
| 3 | Framing de riesgo/responsabilidad/daño en noticias (más allá de sentimiento positivo/negativo/neutral) | ❌ No implementado |
| 4 | Recolección de YouTube vía Apify | ⚠️ Parcial — se usa otra arquitectura (YouTube Data API + Whisper), no Apify |
| 5 | Extracción de 7/9 dimensiones analíticas por transcript (LLM) | ❌ No implementado |
| 6 | Construcción temática (tema → video IDs) | ❌ No implementado |
| 7 | Clasificación de entidades en taxonomía de roles (ARCHITECT/OPERATOR/TARGET/...) | ❌ No implementado |

---

## Detalle por sección

### 2. News Analysis (Sección 2 del WP-1)

**2.1 Objetivo 1 — Text mining: keyword extraction, topic modeling, clustering**
- Keyword extraction: ✅ existe (`scripts/apply_manual_labels.sql`, extracción de keywords en Perplexity/Gemini).
- Topic modeling / clustering: ❌ **No implementado**. Hay restos de un sistema basado en BERTopic (columnas `articles.topic_id`, `topic_probability`, `topics_analyzed`, tabla `topics`/`article_topics`, comentario explícito a "BERTopic" en `scripts/clear_database.py`), pero el módulo `modules/topic_analyzer.py` ya no existe en el árbol de trabajo (solo queda el `.pyc` cacheado) y la página que lo exponía (`pages/5_🏷️_Temas.py`) fue eliminada. Ninguna dependencia de clustering (`sklearn`, `gensim`, `bertopic`) está en `requirements.txt`.

**2.2 Objetivo 2 — Tendencias temporales**
- ✅ Implementado: `pages/15_📈_Análisis_Temporal.py` cubre frecuencia y evolución en el tiempo de los artículos.

**2.3 Objetivo 3 — Sentimiento y lenguaje evaluativo (riesgo/responsabilidad/daño)**
- Sentimiento básico: ✅ implementado (`modules/sentiment_analyzer.py`, GPT-4o-mini, clasifica `positive/negative/neutral` + score + razonamiento).
- Framing específico de **riesgos, responsabilidad y daños** que pide el WP-1: ❌ no existe. Solo hay una columna huérfana `frame_analyzed` referenciada una vez en `modules/gemini_extractor.py:229` sin lógica de extracción, prompt ni UI asociada.
- *Nota:* el sistema de etiquetas viejo del proyecto (`victimization/responsibility/both/none`, ver memoria del proyecto) apuntaba justo a este tipo de framing y fue descontinuado en favor de `exploitation_type`. Podría reactivarse como base.

### 3. Online Video Analysis (Sección 3 del WP-1)

**3.2.1 Data Collection vía Apify**
- ❌ **No se usa Apify** en ningún punto del repo (sin `apify-client`, sin referencias). En su lugar: `modules/youtube_extractor.py` usa **YouTube Data API v3** + `youtube-transcript-api`, con fallback a `yt-dlp` + Whisper (`modules/whisper_transcriber.py`) para transcripción cuando no hay subtítulos.
- Campos requeridos (title, url, viewCount, channelName, commentsCount, duration, likes, date, subtitles): ⚠️ mayormente presentes en `youtube_videos` (`scripts/migrate_add_youtube.sql`), aunque el pipeline concreto es distinto al que describe el documento.
- Filtro de duración > 20 min: ✅ implementado (`min_duration_seconds=1200` en `search_videos()`).
- Tope de 250 videos por término de búsqueda: ❌ no aplicado — el límite es un campo libre en la UI (`pages/17_🎥_YouTube_Scraping.py`), sin techo forzado.
- **Conclusión:** el objetivo funcional (recolectar metadata + transcripts) está parcialmente logrado, pero con una arquitectura distinta a la especificada (Apify), lo cual puede ser un problema si el reporte final debe documentar el pipeline exacto del WP-1, o puede aceptarse como implementación equivalente si el objetivo real es el dato, no la herramienta.

**3.2.2 Análisis dimensional con LLM (7 dimensiones)**
- ❌ **No implementado**. No hay ninguna lógica que extraiga "Reason to Act", "Impact", "Youth-Related", "Duration", "Cognitive Mechanism", "First Entry", "Reason to Stop", "Entity and Role", "Platform and Role" de los transcripts de YouTube. Lo único que corre sobre videos de YouTube hoy es `OpenAIClassifier` para clasificar tipo de explotación (mismo esquema que noticias), no el análisis dimensional granular con quote + reasoning por dimensión.
- El precedente más cercano en el repo es `pages/13_📈_Análisis_Multidimensional.py` (4 dimensiones sobre **artículos**, no videos: relevance, tragedy_impact, economic_loss, youth_related) — útil como patrón de diseño a reutilizar, pero no cubre el requisito.

**3.2.3 Construcción temática (tema → video IDs)**
- ❌ No implementado. No hay tabla de `themes`, ni agregación de keywords/quotes por tema, ni mapeo tema→video_id.

**3.2.4 Clasificación de entidades en taxonomía de roles**
- ❌ No implementado. Cero referencias a ARCHITECT, OPERATOR, TARGET, RECRUITER, ENABLER, SUPPORT, ENFORCER (ni sus equivalentes en español) en todo el repo.

---

## Plan de implementación propuesto

### Fase 0 — Decisión de arquitectura (antes de codear nada)
- Definir si se migra la recolección de YouTube a **Apify** (como pide el WP-1 literalmente) o si se documenta la arquitectura actual (YouTube Data API + Whisper) como equivalente funcional aprobado. Migrar a Apify implica: cuenta/API key de Apify, dependencia `apify-client`, reescribir `youtube_extractor.py`, y reconciliar campos de salida con `youtube_videos`.
- Definir el modelo LLM a usar para las fases 2 y 3 de video (el doc especifica *Gemini 3.1 Flash Lite Preview*; ya existe integración Gemini en `modules/gemini_extractor.py` que puede extenderse).

### Fase 1 — Recolección de YouTube (cerrar brechas del pipeline actual)
1. Aplicar el tope de 250 videos por término en `search_videos()` / UI de `pages/17_🎥_YouTube_Scraping.py`.
2. Confirmar que todos los campos obligatorios de la Tabla 2.3 (`commentsCount`, `likes`, `duration`, `date`, `subtitles`) se persisten consistentemente en `youtube_videos`, incluyendo cuando el transcript viene del fallback Whisper.
3. (Si se decide migrar) Reemplazar la extracción actual por el actor Apify `youtube-scraper`, replicando la configuración de la Tabla 2.2.

### Fase 2 — Extracción de dimensiones analíticas (nuevo módulo)
1. Crear `modules/youtube_dimensional_analyzer.py`: para cada transcript, generar un prompt estructurado con las definiciones de las 7 (realmente 9, ver nota abajo) dimensiones y forzar salida JSON con `keyword`, `quote`, `reasoning` por instancia — mismo patrón que `sentiment_analyzer.py` (JSON forzado, `temperature=0`).
2. Nueva tabla en BD, ej. `youtube_dimension_extractions` (video_id FK, dimension, keyword, quote, reasoning, created_at).
3. Nueva página `pages/18_🧩_Dimensiones_YouTube.py` para lanzar el análisis y revisar extracciones incompletas/ambiguas (paso de validación manual que pide el doc en 3.2.2.5.4).
   > ⚠️ Nota para el reporte: el WP-1 dice "seven (7) analytical dimensions" pero la Tabla 2.4 lista **9** (incluye "Entity and Role" y "Platform and Role" además de las 7 nombradas antes). Aclarar con el equipo cuál es la lista correcta antes de construir el prompt.

### Fase 3 — Construcción temática
1. Módulo que agregue todas las extracciones de una dimensión (ej. todas las de `first_entry`) entre videos, arme el dataset con `keyword + quote + video_id`, y llame al LLM para inducir temas recurrentes con sus IDs de video de soporte.
2. Tabla `youtube_themes` (theme_label, dimension, verbatim_quotes, video_ids[]) o export a Excel replicando el formato de la Tabla 2.6.
3. Página de revisión/edición de temas generados (los temas inducidos por LLM casi siempre requieren curaduría humana).

### Fase 4 — Clasificación de entidades por rol
1. Módulo que compile entidades únicas de la dimensión "Entity and Role", agregue sus temas/razonamientos asociados por entidad, y llame al LLM con la taxonomía fija (ARCHITECT/OPERATOR/TARGET/RECRUITER/ENABLER/SUPPORT/ENFORCER) para asignar rol(es) con justificación.
2. Tabla `youtube_entity_roles` (entity_name, role, video_ids[], justification).
3. Vista de revisión (entidades pueden tener múltiples roles simultáneos según el doc).

### Fase 5 — Cerrar brechas de News Analysis
1. **Topic modeling/clustering**: recuperar o reconstruir `modules/topic_analyzer.py` (BERTopic u otra alternativa), reactivar la página de temas, y validar que las columnas ya existentes en `articles` (`topic_id`, `topic_probability`) se pueblen correctamente.
2. **Framing de riesgo/responsabilidad/daño**: diseñar un prompt nuevo (o reactivar el esquema viejo `victimization/responsibility/both/none` documentado en la memoria del proyecto, adaptado a los tres ejes que pide el WP-1: risks, responsibility, harms) y añadir columnas/página de visualización análoga a `16_😊_Análisis_Sentimientos.py`.

### Fase 6 — Documentación y trazabilidad
- Actualizar `CONTEXTO_PROYECTO.md` (ya señalado como desactualizado en memoria del proyecto) para reflejar qué partes del WP-1 están cubiertas y con qué arquitectura real, de cara a auditoría del consorcio STRONG-YOUTH.

---

## Prioridad sugerida

1. **Alta**: Fase 2–4 (pipeline de video completo) — es el 0% actual y es requisito central de la Sección 3 del WP-1.
2. **Alta**: Fase 5.1 (topic modeling) — ya hay schema y precedente, solo falta reconstruir el módulo eliminado.
3. **Media**: Fase 5.2 (framing) — hay un antecedente directo (`victimization/responsibility`) que se puede adaptar rápido.
4. **Media/Decisión de negocio**: Fase 0/1.3 (migración a Apify) — solo si el consorcio exige literalmente esa herramienta; si no, documentar la arquitectura actual como equivalente.
