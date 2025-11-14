-- ============================================
-- Script de corrección de base de datos
-- Fecha: 2025-11-13
-- ============================================

-- 1. Asegurar que todas las columnas existen
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS frame TEXT,
ADD COLUMN IF NOT EXISTS frame_confidence REAL,
ADD COLUMN IF NOT EXISTS frame_analyzed BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS topic_id INTEGER,
ADD COLUMN IF NOT EXISTS topic_probability REAL,
ADD COLUMN IF NOT EXISTS topics_analyzed BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS content_hash TEXT,
ADD COLUMN IF NOT EXISTS duplicate_of INTEGER;

-- 2. Migrar etiquetas de training_framing a articles.frame
UPDATE articles a
SET frame = tf.frame_label,
    frame_confidence = CASE
        WHEN tf.confidence = 'high' THEN 0.9
        WHEN tf.confidence = 'medium' THEN 0.7
        WHEN tf.confidence = 'low' THEN 0.5
        ELSE 0.7
    END,
    frame_analyzed = TRUE
FROM training_framing tf
WHERE a.id = tf.article_id
  AND a.frame IS NULL;  -- Solo migrar si no tiene frame ya

-- 3. Resetear topics_analyzed para todos los artículos
-- (Para forzar re-análisis de todos juntos)
UPDATE articles
SET topics_analyzed = FALSE,
    topic_id = NULL,
    topic_probability = NULL
WHERE content IS NOT NULL;

-- 4. Crear índices si no existen
CREATE INDEX IF NOT EXISTS idx_articles_frame ON articles(frame);
CREATE INDEX IF NOT EXISTS idx_articles_frame_analyzed ON articles(frame_analyzed);
CREATE INDEX IF NOT EXISTS idx_articles_topic_id ON articles(topic_id);
CREATE INDEX IF NOT EXISTS idx_articles_topics_analyzed ON articles(topics_analyzed);
CREATE INDEX IF NOT EXISTS idx_articles_content_hash ON articles(content_hash);

-- 5. Verificar resultados
SELECT 'VERIFICACIÓN DE RESULTADOS:' as status;

SELECT
    COUNT(*) as total_articles,
    COUNT(*) FILTER (WHERE frame IS NOT NULL) as with_frame,
    COUNT(*) FILTER (WHERE frame IS NULL) as without_frame,
    COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as topics_analyzed,
    COUNT(*) FILTER (WHERE topics_analyzed = FALSE) as topics_pending
FROM articles
WHERE content IS NOT NULL;

-- Mostrar distribución de frames
SELECT
    frame,
    COUNT(*) as count
FROM articles
WHERE frame IS NOT NULL
GROUP BY frame
ORDER BY count DESC;
