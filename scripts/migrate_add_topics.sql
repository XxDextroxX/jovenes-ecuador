-- Migración: Agregar columnas para Topic Modeling
-- Fecha: 2025-11-13

-- Agregar columnas si no existen
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS topic_id INTEGER,
ADD COLUMN IF NOT EXISTS topic_probability FLOAT,
ADD COLUMN IF NOT EXISTS topics_analyzed BOOLEAN DEFAULT FALSE;

-- Crear índice para mejorar performance
CREATE INDEX IF NOT EXISTS idx_articles_topics_analyzed ON articles(topics_analyzed);
CREATE INDEX IF NOT EXISTS idx_articles_topic_id ON articles(topic_id);

-- Actualizar artículos existentes a topics_analyzed = FALSE
UPDATE articles
SET topics_analyzed = FALSE
WHERE topics_analyzed IS NULL;

-- Verificar
SELECT
    COUNT(*) as total_articles,
    COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as analyzed,
    COUNT(*) FILTER (WHERE topics_analyzed = FALSE OR topics_analyzed IS NULL) as pending
FROM articles
WHERE content IS NOT NULL AND content != '';
