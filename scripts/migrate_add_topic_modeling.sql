-- ============================================
-- MIGRACIÓN: Topic Modeling (WP-1 Sección 2, Objetivo 1)
-- Recuperada del historial de git (commit 029a9ab), adaptada al schema actual
-- ============================================

-- Columnas en articles para almacenar el resultado del topic modeling
ALTER TABLE articles ADD COLUMN IF NOT EXISTS topic_id INTEGER;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS topic_probability REAL;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS topics_analyzed BOOLEAN DEFAULT FALSE;

-- Tabla de temas identificados por BERTopic
CREATE TABLE IF NOT EXISTS topics (
    id SERIAL PRIMARY KEY,
    topic_number INTEGER NOT NULL UNIQUE,
    topic_name TEXT,
    keywords TEXT[],
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices
CREATE INDEX IF NOT EXISTS idx_articles_topic_id ON articles(topic_id);
CREATE INDEX IF NOT EXISTS idx_articles_topics_analyzed ON articles(topics_analyzed);

-- Normalizar valores existentes
UPDATE articles SET topics_analyzed = FALSE WHERE topics_analyzed IS NULL;

-- Comentarios
COMMENT ON TABLE topics IS 'Temas latentes identificados por BERTopic sobre el corpus de artículos';
COMMENT ON COLUMN articles.topic_id IS 'topic_number asignado por BERTopic (-1 = outlier/no clasificado)';
COMMENT ON COLUMN articles.topic_probability IS 'Probabilidad de pertenencia del artículo a su tema asignado';

-- Verificar
SELECT
    COUNT(*) as total_articles,
    COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as analyzed,
    COUNT(*) FILTER (WHERE topics_analyzed = FALSE) as pending
FROM articles
WHERE content IS NOT NULL AND content != '';
