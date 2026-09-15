# Plan de Implementación — Brechas WP-1

Basado en [GAP_ANALYSIS_WP1.md](GAP_ANALYSIS_WP1.md). Decisión de arquitectura tomada: **se mantiene el pipeline actual de YouTube** (YouTube Data API + `youtube-transcript-api` + Whisper de respaldo) en vez de migrar a Apify — es gratis y ya funciona; solo se le cierran los huecos de configuración.

## Resumen de costos por componente

| Componente | ¿De pago? | Costo aproximado | Notas |
|---|---|---|---|
| YouTube Data API v3 (búsqueda + metadata) | 🟢 Gratis | $0 | Cuota diaria de 10,000 unidades (~100 búsquedas/día). Ya en uso. |
| `youtube-transcript-api` (subtítulos) | 🟢 Gratis | $0 | No oficial, sin key. Riesgo: puede bloquearse a alto volumen desde IPs de servidor. |
| Whisper (fallback sin subtítulos) | 🟡 Solo si se usa la API de OpenAI | ~$0.006/min de audio (~$0.36/hora) | Alternativa gratis: correr Whisper localmente (más lento, necesita CPU/GPU propia). |
| Apify `youtube-scraper` | 🔴 De pago | ~$2.40–$5.00 / 1,000 videos | **Descartado** en esta decisión — no se implementa. |
| Gemini API (análisis dimensional, temas, roles) | 🟡 Gratis con límites / pago sin límites | Free tier: ~15 req/min. Pago: Gemini Flash-Lite ≈ $0.25 input / $1.50 output por millón de tokens | Ya hay integración Gemini en el proyecto (`modules/gemini_extractor.py`). Para el volumen esperado, estimado **~$10–$15 USD total** para una corrida completa de análisis dimensional (ver cálculo abajo). |
| GPT-4o-mini (framing de noticias) | 🔴 De pago (ya se paga hoy) | $0.15 / millón de tokens | Mismo modelo que ya usa `sentiment_analyzer.py`; no es un costo nuevo, mismo esquema. |
| BERTopic + sentence-transformers (topic modeling noticias) | 🟢 Gratis | $0 | Librerías open-source, corren localmente (CPU). Sin llamadas a API externas si se usan embeddings locales. |
| PostgreSQL (nuevas tablas) | 🟢 Gratis | $0 | Ya corre en Docker (`news-postgres`), solo se agregan tablas. |

**Estimación de ejemplo** (10 keywords × 250 videos = 2,500 videos, transcript promedio ~20 min ≈ 9,000 tokens):
- Extracción dimensional con Gemini Flash-Lite: 2,500 × (9,000 in + 1,500 out) tokens ≈ 22.5M in + 3.75M out → **≈ $11 USD** en una sola corrida.
- Construcción temática (9 llamadas de agregación, una por dimensión): **< $2 USD**.
- Clasificación de entidades por rol (decenas de entidades únicas): **< $1 USD**.
- Whisper de respaldo (asumiendo ~20% de videos sin subtítulos, 500 videos × 20 min): **≈ $60 USD** si se usa la API de OpenAI, **$0** si se corre localmente.

Total aproximado de una corrida completa: **~$15–$75 USD** dependiendo de cuántos videos necesiten Whisper. Todo lo demás (recolección, topic modeling de noticias, BD) es gratis.

---

## Fase 0 — Cerrar huecos de configuración en YouTube (gratis, sin código nuevo relevante)

1. Agregar tope duro de 250 videos por término de búsqueda en `search_videos()` (`modules/youtube_extractor.py`) y en el input de `pages/17_🎥_YouTube_Scraping.py`.
2. Verificar que `youtube_videos` guarde consistentemente: `title`, `url`, `viewCount`, `channelName`, `commentsCount`, `duration`, `likes`, `date`, `subtitles` — incluso cuando el transcript viene del fallback Whisper.
3. Documentar en `CONTEXTO_PROYECTO.md` que la arquitectura de recolección es YouTube Data API + Whisper (no Apify), y por qué, para que quede trazable ante el consorcio.

**Costo**: $0. **Esfuerzo**: bajo (config + un par de columnas).

---

## Fase 1 — Extracción de dimensiones analíticas por transcript (LLM)

> ⚠️ El WP-1 dice "seven (7) dimensions" pero la Tabla 2.4 lista 9 (incluye "Entity and Role" y "Platform and Role"). **Antes de programar el prompt, confirmar con el equipo cuál lista usar** — este plan asume las 9.

1. Nueva tabla `youtube_dimension_extractions`:
   `id, video_id (FK), dimension (enum: reason_to_act, impact, youth_related, duration, cognitive_mechanism, first_entry, reason_to_stop, entity_and_role, platform_and_role), keyword, quote, reasoning, created_at`.
2. Nuevo módulo `modules/youtube_dimensional_analyzer.py`:
   - Prompt único con las 9 definiciones + guía de extracción de la Tabla 2.4.
   - Salida JSON forzada (mismo patrón que `sentiment_analyzer.py`: `temperature=0`, `response_format=json_object`).
   - Trunca/segmenta transcripts largos si exceden la ventana de contexto del modelo.
3. Nueva página `pages/18_🧩_Dimensiones_YouTube.py`:
   - Botón para correr el análisis sobre videos pendientes.
   - Vista de extracciones incompletas/ambiguas para revisión manual (paso que pide el WP-1 en 3.2.2.5.4).

**Costo**: ~$11 USD por corrida completa (ver estimación arriba) usando Gemini Flash-Lite de pago; **$0** si se corre lento respetando el free tier (15 req/min) — viable para lotes pequeños, impráctico para 2,500 videos de una sola vez.

---

## Fase 2 — Construcción temática (tema → video IDs)

1. Módulo que agregue, por dimensión, todos los `keyword + quote + video_id` extraídos en la Fase 1.
2. Un LLM induce temas recurrentes a partir de ese dataset agregado, generando: etiqueta de tema, quotes verbatim de soporte, y lista de `video_id` que lo sustentan.
3. Nueva tabla `youtube_themes`: `id, dimension, theme_label, verbatim_quotes (text[]), video_ids (text[]), created_at`.
4. Exportable a Excel replicando el formato de la Tabla 2.6 del WP-1 (hoja por dimensión).
5. Página de revisión/edición de temas (los temas inducidos por LLM casi siempre necesitan curaduría humana antes de reportarse).

**Costo**: < $2 USD por corrida (pocas llamadas, una por dimensión).

---

## Fase 3 — Clasificación de entidades en taxonomía de roles

1. Compilar entidades únicas desde la dimensión `entity_and_role` de la Fase 1.
2. Por entidad, agregar sus temas/razonamientos asociados (de la Fase 2) y pasarlos a un LLM junto con la taxonomía fija: `ARCHITECT, OPERATOR, TARGET, RECRUITER, ENABLER, SUPPORT, ENFORCER`.
3. Nueva tabla `youtube_entity_roles`: `id, entity_name, role, video_ids (text[]), justification, created_at`. Una entidad puede tener varios roles simultáneos (según el WP-1).
4. Página de revisión de asignaciones de rol.

**Costo**: < $1 USD (decenas de entidades, no miles).

---

## Fase 4 — Topic modeling / clustering de noticias

1. Reconstruir (o recuperar de historial git si existió) `modules/topic_analyzer.py` usando BERTopic + `sentence-transformers` (embeddings locales, sin costo de API) + UMAP/HDBSCAN para clustering.
2. Reactivar/crear página de temas de noticias (poblar `articles.topic_id`, `topic_probability`, que ya existen como columnas huérfanas).
3. Agregar `bertopic`, `sentence-transformers`, `umap-learn`, `hdbscan` a `requirements.txt`.

**Costo**: $0 (todo corre localmente). **Esfuerzo**: medio — depende de cuánto del código viejo se pueda recuperar del historial de git antes de reescribir desde cero.

---

## Fase 5 — Framing de riesgo/responsabilidad/daño en noticias

1. Diseñar prompt nuevo (o adaptar el esquema descontinuado `victimization/responsibility/both/none` que ya existía en el proyecto) para clasificar cada artículo en los tres ejes que pide el WP-1: **riesgos, responsabilidad, daños**.
2. Reutilizar la misma infraestructura de `sentiment_analyzer.py` (GPT-4o-mini, JSON forzado) — mismo costo que el análisis de sentimiento ya en producción, no es un gasto nuevo.
3. Agregar columnas a `articles` (o tabla separada `article_framing`) y una vista en una página nueva, análoga a `16_😊_Análisis_Sentimientos.py`.

**Costo**: mismo bracket que el análisis de sentimiento actual (ya presupuestado, GPT-4o-mini a $0.15/millón de tokens).

---

## Fase 6 — Documentación final

- Actualizar `CONTEXTO_PROYECTO.md` con el estado real de cobertura del WP-1 y la arquitectura usada en cada punto (especialmente la decisión de no usar Apify), para auditoría del consorcio STRONG-YOUTH.

**Costo**: $0.

---

## Orden de ejecución sugerido

1. **Fase 0** (config, gratis, rápida) — desbloquea todo lo demás.
2. **Fase 4** (topic modeling de noticias, gratis) — en paralelo, no depende del pipeline de YouTube.
3. **Fase 5** (framing de noticias, gratis en términos de costo nuevo) — en paralelo también.
4. **Fase 1 → 2 → 3** (pipeline de video) — son secuenciales entre sí (cada fase consume la salida de la anterior).
5. **Fase 6** al cierre.
