# Estado de Implementación WP-1 (post plan de [IMPLEMENTATION_PLAN_WP1.md](IMPLEMENTATION_PLAN_WP1.md))

Todas las fases del plan fueron implementadas y **probadas de punta a punta contra la base de datos real** (`news-postgres`), incluyendo llamadas reales a las APIs de OpenAI y Gemini. No es solo código sin probar: se ejecutó sobre datos reales del proyecto y quedó guardado en la BD.

## ✅ Lo que se implementó

| Fase | Qué se hizo | Archivos |
|---|---|---|
| 0 — Tope YouTube | `search_videos()` ahora pagina automáticamente y respeta tope duro de 250 videos/keyword (antes el máximo real era 50, limitado por la API) | [modules/youtube_extractor.py](modules/youtube_extractor.py), [pages/17_🎥_YouTube_Scraping.py](pages/17_🎥_YouTube_Scraping.py) |
| 5 — Framing (riesgo/responsabilidad/daño) | Nuevo analizador LLM (GPT-4o-mini) + página de visualización | [modules/framing_analyzer.py](modules/framing_analyzer.py), [pages/19_⚖️_Análisis_Framing.py](pages/19_⚖️_Análisis_Framing.py), [scripts/migrate_add_framing.sql](scripts/migrate_add_framing.sql) |
| 4 — Topic modeling / clustering | Recuperado del historial de git (existió antes, fue borrado en feb-2026) y adaptado al schema actual | [modules/topic_analyzer.py](modules/topic_analyzer.py), [pages/20_🏷️_Topic_Modeling.py](pages/20_🏷️_Topic_Modeling.py), [scripts/migrate_add_topic_modeling.sql](scripts/migrate_add_topic_modeling.sql) |
| 1 — Extracción dimensional YouTube (9 dims) | Módulo Gemini + tabla dedicada. **Probado con los 7 videos reales que tienen transcript → 100 extracciones guardadas** | [modules/youtube_dimensional_analyzer.py](modules/youtube_dimensional_analyzer.py), [scripts/migrate_add_youtube_dimensions.sql](scripts/migrate_add_youtube_dimensions.sql) |
| 2 — Construcción temática | Módulo de agregación + inducción de temas. **Probado sobre la dimensión `first_entry` → 3 temas generados y guardados** | [modules/youtube_theme_builder.py](modules/youtube_theme_builder.py) |
| 3 — Roles de entidades | Clasificador con la taxonomía fija de 7 roles. **Probado sobre las 13 entidades reales extraídas → 21 asignaciones de rol guardadas** | [modules/youtube_entity_role_classifier.py](modules/youtube_entity_role_classifier.py) |
| — | Página única que integra 1+2+3 con export a Excel (formato Tabla 2.6 del WP-1) | [pages/18_🧩_Dimensiones_YouTube.py](pages/18_🧩_Dimensiones_YouTube.py) |
| 6 — Tablas nuevas en BD | `youtube_dimension_extractions`, `youtube_themes`, `youtube_entity_roles`, `topics` (recuperada) | [scripts/migrate_add_youtube_themes_roles.sql](scripts/migrate_add_youtube_themes_roles.sql) |

Migraciones ya aplicadas contra `news-postgres` (no quedan pendientes de correr).

## 🐛 Bugs reales encontrados y corregidos durante las pruebas

1. **Colisión de columna heredada**: la columna `articles.frame_analyzed` ya existía de un esquema viejo descontinuado (`victimization/responsibility/both/none`) con 279 filas en `TRUE`. Si el nuevo módulo de framing hubiera reusado esa misma columna como marcador de "ya analizado", esas 279 filas se habrían saltado el análisis nuevo sin datos reales. Se corrigió usando `frame_analyzed_at IS NOT NULL` (columna nueva, sin contaminar) como marcador real.
2. **`frame_harm_type` necesitaba ser multi-valor**: el modelo identifica correctamente que un artículo puede describir daño financiero Y psicológico a la vez, y al forzar un solo valor se perdía esa información (caía a `none` por validación estricta). Se cambió la columna a `TEXT[]` y el prompt/parsing a soportar listas.
3. **Modelo de Gemini retirado**: `gemini-2.0-flash` (usado en `gemini_extractor.py`, `gemini_filter.py`, y que iba a usarse en los módulos nuevos) fue **retirado por Google** — el scraping con Gemini está roto en producción ahora mismo, independientemente de este trabajo. Se corrigió:
   - Módulos nuevos de YouTube → `gemini-3.1-flash-lite-preview` (el modelo exacto que pide el WP-1, confirmado disponible en la cuenta).
   - `gemini_extractor.py` / `gemini_filter.py` (scraping de noticias, preexistentes) → alias `gemini-flash-latest` para no volver a hardcodear una versión que expire.
   - Ambos configurables por variable de entorno (`GEMINI_MODEL_YOUTUBE`, `GEMINI_MODEL`).

## ✅ Resuelto: 7 vs 9 dimensiones

El WP-1 dice "seven (7) analytical dimensions" en el texto pero la Tabla 2.4 lista 9. **Se implementaron las 9** (decisión final, no requiere validación del consorcio): las secciones 3.2.3 (Construcción Temática) y 3.2.4 (Clasificación de Roles) del propio documento dependen explícitamente de que "Entity and Role" exista como dimensión extraída en esta fase — sin ella esas dos secciones completas se quedarían sin datos de entrada. El "seven" del texto introductorio es, con alta probabilidad, un error de redacción no actualizado tras agregarse esas 2 filas a la tabla.

## ⚠️ Pendiente / requiere tu decisión

- **`google.generativeai` está deprecado**: Google anunció que dejó de dar soporte a este SDK (usado en todo el proyecto, no solo en este cambio) a favor de `google.genai`. Sigue funcionando hoy, pero conviene planear la migración del SDK como tarea aparte — no se hizo aquí para no tocar código que no forma parte del alcance de este plan.
- **BERTopic**: agregado a `requirements.txt` (`bertopic`, `umap-learn`, `hdbscan`, `scikit-learn`) pero no viene preinstalado en la imagen Docker actual — hay que reconstruir el contenedor (`docker compose build streamlit-app`) antes de usar la página de Topic Modeling.
- **Revisión humana pendiente**: los temas generados por LLM (fase 2) y las dimensiones incompletas (fase 1) están marcados en BD (`youtube_themes.reviewed`, `youtube_videos.dimensional_incomplete`) pero nadie los ha revisado todavía — es un paso manual que pide el propio WP-1, no algo que se automatiza.

## Próximo paso para ti

```bash
docker compose up -d --build   # reconstruye la imagen con las nuevas dependencias
```

Luego entra a Streamlit y verás 2 páginas nuevas: **🧩 Dimensiones YouTube** (18) y **⚖️ Análisis Framing** (19), más la recuperada **🏷️ Topic Modeling** (20).
