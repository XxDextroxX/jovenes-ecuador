-- ============================================
-- SCHEMA COMPLETO - Base de Datos de Análisis Mediático
-- Última actualización: 2025-10-16
-- ============================================

-- Tabla para URLs pendientes de scraping
CREATE TABLE IF NOT EXISTS pending_urls (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    search_query TEXT NOT NULL,
    newspaper TEXT NOT NULL,
    date_found TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    scraped BOOLEAN DEFAULT FALSE,
    date_scraped TIMESTAMP NULL,
    status TEXT DEFAULT 'pending',
    error_message TEXT NULL,
    retry_count INTEGER DEFAULT 0
);

-- Tabla para artículos scrapeados
CREATE TABLE IF NOT EXISTS articles (
    id SERIAL PRIMARY KEY,
    url_id INTEGER REFERENCES pending_urls(id),
    url TEXT NOT NULL UNIQUE,
    newspaper TEXT NOT NULL,
    title TEXT,
    author TEXT,
    date_published TEXT,
    date_scraped TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    content TEXT,
    word_count INTEGER,
    search_query TEXT,
    -- Columnas de sentimiento (FASE 2)
    sentiment TEXT,
    sentiment_score REAL,
    sentiment_analyzed BOOLEAN DEFAULT FALSE,
    -- Columnas de topic modeling (FASE 3)
    topic_id INTEGER,
    topic_probability REAL,
    topics_analyzed BOOLEAN DEFAULT FALSE,
    -- Columnas de framing (FASE 4)
    frame TEXT,
    frame_confidence REAL,
    frame_analyzed BOOLEAN DEFAULT FALSE
);

-- Tabla para almacenar temas (topics) identificados
CREATE TABLE IF NOT EXISTS topics (
    id SERIAL PRIMARY KEY,
    topic_number INTEGER NOT NULL UNIQUE,
    topic_name TEXT,
    keywords TEXT[], -- Array de palabras clave del tema
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla para relación muchos a muchos: artículos y temas
CREATE TABLE IF NOT EXISTS article_topics (
    id SERIAL PRIMARY KEY,
    article_id INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    topic_id INTEGER REFERENCES topics(id) ON DELETE CASCADE,
    probability REAL,
    UNIQUE(article_id, topic_id)
);

-- Tabla para etiquetado manual de framing (FASE 4)
CREATE TABLE IF NOT EXISTS training_framing (
    id SERIAL PRIMARY KEY,
    article_id INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    frame_label TEXT NOT NULL,
    labeled_by TEXT DEFAULT 'manual',
    labeled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confidence TEXT DEFAULT 'high',
    notes TEXT,
    UNIQUE(article_id)
);

-- Tabla para keywords dinámicas
CREATE TABLE IF NOT EXISTS keywords (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    category TEXT DEFAULT 'general',
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP NULL
);

-- Insertar keywords por defecto
INSERT INTO keywords (keyword, category, created_by) VALUES
-- Problemáticas financieras
('criptomoneda', 'financiero', 'system'),
('bitcoin', 'financiero', 'system'),
('préstamo informal', 'financiero', 'system'),
('gota a gota', 'financiero', 'system'),
('estafa piramidal', 'financiero', 'system'),
('pirámide financiera', 'financiero', 'system'),
('apuesta online', 'financiero', 'system'),
('casino online', 'financiero', 'system'),
('juego de azar', 'financiero', 'system'),
('deuda', 'financiero', 'system'),
('usura', 'financiero', 'system'),
('fraude financiero', 'financiero', 'system'),
('inversión fraudulenta', 'financiero', 'system'),
('esquema ponzi', 'financiero', 'system'),
-- Grupos demográficos
('jóvenes', 'demográfico', 'system'),
('adolescentes', 'demográfico', 'system'),
('juventud', 'demográfico', 'system'),
('estudiantes', 'demográfico', 'system'),
('millennials', 'demográfico', 'system'),
('generación z', 'demográfico', 'system'),
('gen z', 'demográfico', 'system'),
('universitarios', 'demográfico', 'system')
ON CONFLICT (keyword) DO NOTHING;

-- Índices para optimizar consultas
CREATE INDEX IF NOT EXISTS idx_pending_urls_status ON pending_urls(status);
CREATE INDEX IF NOT EXISTS idx_pending_urls_newspaper ON pending_urls(newspaper);
CREATE INDEX IF NOT EXISTS idx_pending_urls_scraped ON pending_urls(scraped);

CREATE INDEX IF NOT EXISTS idx_articles_newspaper ON articles(newspaper);
CREATE INDEX IF NOT EXISTS idx_articles_url_id ON articles(url_id);
CREATE INDEX IF NOT EXISTS idx_articles_sentiment ON articles(sentiment);
CREATE INDEX IF NOT EXISTS idx_articles_sentiment_analyzed ON articles(sentiment_analyzed);
CREATE INDEX IF NOT EXISTS idx_articles_topic_id ON articles(topic_id);
CREATE INDEX IF NOT EXISTS idx_articles_topics_analyzed ON articles(topics_analyzed);
CREATE INDEX IF NOT EXISTS idx_articles_frame ON articles(frame);
CREATE INDEX IF NOT EXISTS idx_articles_frame_analyzed ON articles(frame_analyzed);
CREATE INDEX IF NOT EXISTS idx_articles_date_scraped ON articles(date_scraped);

CREATE INDEX IF NOT EXISTS idx_article_topics_article ON article_topics(article_id);
CREATE INDEX IF NOT EXISTS idx_article_topics_topic ON article_topics(topic_id);

CREATE INDEX IF NOT EXISTS idx_training_framing_article ON training_framing(article_id);
CREATE INDEX IF NOT EXISTS idx_training_framing_label ON training_framing(frame_label);

CREATE INDEX IF NOT EXISTS idx_keywords_active ON keywords(active);
CREATE INDEX IF NOT EXISTS idx_keywords_category ON keywords(category);
CREATE INDEX IF NOT EXISTS idx_keywords_keyword ON keywords(keyword);

-- ============================================
-- VISTAS ÚTILES
-- ============================================

-- Vista de artículos con información completa de análisis
CREATE OR REPLACE VIEW v_articles_analysis AS
SELECT
    a.id,
    a.url,
    a.newspaper,
    a.title,
    a.author,
    a.date_published,
    a.date_scraped,
    a.word_count,
    a.sentiment,
    a.sentiment_score,
    a.sentiment_analyzed,
    a.topic_id,
    t.topic_name,
    t.keywords as topic_keywords,
    a.topic_probability,
    a.topics_analyzed,
    a.frame,
    a.frame_confidence,
    a.frame_analyzed
FROM articles a
LEFT JOIN topics t ON a.topic_id = t.id;

-- Vista de estadísticas por periódico
CREATE OR REPLACE VIEW v_newspaper_stats AS
SELECT
    newspaper,
    COUNT(*) as total_articles,
    AVG(word_count) as avg_word_count,
    COUNT(*) FILTER (WHERE sentiment_analyzed = TRUE) as sentiment_analyzed_count,
    COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as topics_analyzed_count,
    COUNT(*) FILTER (WHERE frame_analyzed = TRUE) as frame_analyzed_count,
    AVG(sentiment_score) FILTER (WHERE sentiment_analyzed = TRUE) as avg_sentiment,
    COUNT(*) FILTER (WHERE sentiment = 'positive') as positive_count,
    COUNT(*) FILTER (WHERE sentiment = 'neutral') as neutral_count,
    COUNT(*) FILTER (WHERE sentiment = 'negative') as negative_count
FROM articles
GROUP BY newspaper;

-- ============================================
-- COMENTARIOS
-- ============================================

COMMENT ON TABLE pending_urls IS 'URLs encontradas por Perplexity API pendientes de scraping';
COMMENT ON TABLE articles IS 'Artículos scrapeados con análisis de sentimiento, topics y framing';
COMMENT ON TABLE topics IS 'Temas identificados mediante topic modeling (BERTopic/LDA)';
COMMENT ON TABLE article_topics IS 'Relación muchos a muchos entre artículos y temas';
COMMENT ON TABLE training_framing IS 'Artículos etiquetados manualmente para entrenamiento del clasificador de framing';
COMMENT ON TABLE keywords IS 'Keywords dinámicas para búsqueda de noticias';

COMMENT ON COLUMN articles.sentiment IS 'Sentimiento: positive, neutral, negative';
COMMENT ON COLUMN articles.sentiment_score IS 'Score de sentimiento (0-1)';
COMMENT ON COLUMN articles.topic_id IS 'ID del tema principal asignado';
COMMENT ON COLUMN articles.frame IS 'Frame detectado: victimization, responsibility, both, none';
COMMENT ON COLUMN articles.frame_confidence IS 'Confianza del clasificador de frames (0-1)';
COMMENT ON COLUMN training_framing.frame_label IS 'Etiqueta manual: victimization, responsibility, both, none';
COMMENT ON COLUMN keywords.active IS 'Si la keyword está activa para búsquedas';
COMMENT ON COLUMN keywords.usage_count IS 'Número de veces que se ha usado en búsquedas';
