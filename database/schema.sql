-- ============================================
-- SCHEMA SIMPLIFICADO - Base de Datos de Análisis Mediático
-- SOLO EXPLOITATION - Última actualización: 2026-01-03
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

-- Tabla para artículos scrapeados (SIMPLIFICADA - SOLO EXPLOITATION)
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

    -- ============================================
    -- COLUMNAS DE EXPLOITATION - PERPLEXITY
    -- ============================================
    exploitation_type TEXT,
    exploitation_confidence REAL,
    exploitation_analyzed BOOLEAN DEFAULT FALSE,
    exploitation_justification TEXT,
    exploitation_keywords TEXT[],
    exploitation_analyzed_at TIMESTAMP,

    -- ============================================
    -- COLUMNAS DE EXPLOITATION - OPENROUTER XIAOMI
    -- ============================================
    exploitation_xiaomi_type TEXT,
    exploitation_xiaomi_confidence REAL,
    exploitation_xiaomi_analyzed BOOLEAN DEFAULT FALSE,
    exploitation_xiaomi_justification TEXT,
    exploitation_xiaomi_keywords TEXT[],
    exploitation_xiaomi_analyzed_at TIMESTAMP,

    -- ============================================
    -- COLUMNAS DE EXPLOITATION - OPENROUTER NVIDIA
    -- ============================================
    exploitation_nvidia_type TEXT,
    exploitation_nvidia_confidence REAL,
    exploitation_nvidia_analyzed BOOLEAN DEFAULT FALSE,
    exploitation_nvidia_justification TEXT,
    exploitation_nvidia_keywords TEXT[],
    exploitation_nvidia_analyzed_at TIMESTAMP,

    -- ============================================
    -- COLUMNAS DE EXPLOITATION - OPENROUTER ALLEN
    -- ============================================
    exploitation_allen_type TEXT,
    exploitation_allen_confidence REAL,
    exploitation_allen_analyzed BOOLEAN DEFAULT FALSE,
    exploitation_allen_justification TEXT,
    exploitation_allen_keywords TEXT[],
    exploitation_allen_analyzed_at TIMESTAMP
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
-- Problemáticas financieras digitales
('préstamo online', 'exploitation', 'system'),
('paylater', 'exploitation', 'system'),
('buy now pay later', 'exploitation', 'system'),
('chulco digital', 'exploitation', 'system'),
('apuesta online', 'exploitation', 'system'),
('casino online', 'exploitation', 'system'),
('juego de azar online', 'exploitation', 'system'),
('criptomoneda', 'exploitation', 'system'),
('bitcoin estafa', 'exploitation', 'system'),
('esquema ponzi', 'exploitation', 'system'),
('pirámide financiera', 'exploitation', 'system'),
('inversión fraudulenta', 'exploitation', 'system'),
('microtransacción', 'exploitation', 'system'),
('loot box', 'exploitation', 'system'),
('compras en juegos', 'exploitation', 'system'),
('gota a gota', 'exploitation', 'system'),
('usura digital', 'exploitation', 'system'),
-- Grupos demográficos
('jóvenes', 'demográfico', 'system'),
('adolescentes', 'demográfico', 'system'),
('juventud', 'demográfico', 'system'),
('estudiantes', 'demográfico', 'system'),
('generación z', 'demográfico', 'system'),
('gen z', 'demográfico', 'system'),
('millennials', 'demográfico', 'system')
ON CONFLICT (keyword) DO NOTHING;

-- Índices para optimizar consultas
CREATE INDEX IF NOT EXISTS idx_pending_urls_status ON pending_urls(status);
CREATE INDEX IF NOT EXISTS idx_pending_urls_newspaper ON pending_urls(newspaper);
CREATE INDEX IF NOT EXISTS idx_pending_urls_scraped ON pending_urls(scraped);

CREATE INDEX IF NOT EXISTS idx_articles_newspaper ON articles(newspaper);
CREATE INDEX IF NOT EXISTS idx_articles_url_id ON articles(url_id);
CREATE INDEX IF NOT EXISTS idx_articles_date_scraped ON articles(date_scraped);

-- Índices para exploitation - Perplexity
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_type ON articles(exploitation_type);
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_analyzed ON articles(exploitation_analyzed);

-- Índices para exploitation - Xiaomi
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_xiaomi_type ON articles(exploitation_xiaomi_type);
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_xiaomi_analyzed ON articles(exploitation_xiaomi_analyzed);

-- Índices para exploitation - Nvidia
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_nvidia_type ON articles(exploitation_nvidia_type);
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_nvidia_analyzed ON articles(exploitation_nvidia_analyzed);

-- Índices para exploitation - Allen
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_allen_type ON articles(exploitation_allen_type);
CREATE INDEX IF NOT EXISTS idx_articles_exploitation_allen_analyzed ON articles(exploitation_allen_analyzed);

CREATE INDEX IF NOT EXISTS idx_keywords_active ON keywords(active);
CREATE INDEX IF NOT EXISTS idx_keywords_category ON keywords(category);

-- ============================================
-- VISTAS ÚTILES
-- ============================================

-- Vista de comparación de modelos
CREATE OR REPLACE VIEW v_model_comparison AS
SELECT
    a.id,
    a.url,
    a.newspaper,
    a.title,
    a.date_published,
    a.word_count,
    -- Perplexity
    a.exploitation_type as perplexity_type,
    a.exploitation_confidence as perplexity_confidence,
    a.exploitation_analyzed as perplexity_analyzed,
    -- Xiaomi
    a.exploitation_xiaomi_type as xiaomi_type,
    a.exploitation_xiaomi_confidence as xiaomi_confidence,
    a.exploitation_xiaomi_analyzed as xiaomi_analyzed,
    -- Nvidia
    a.exploitation_nvidia_type as nvidia_type,
    a.exploitation_nvidia_confidence as nvidia_confidence,
    a.exploitation_nvidia_analyzed as nvidia_analyzed,
    -- Allen
    a.exploitation_allen_type as allen_type,
    a.exploitation_allen_confidence as allen_confidence,
    a.exploitation_allen_analyzed as allen_analyzed,
    -- Comparación
    CASE
        WHEN a.exploitation_type = a.exploitation_xiaomi_type
         AND a.exploitation_type = a.exploitation_nvidia_type
         AND a.exploitation_type = a.exploitation_allen_type
        THEN TRUE
        ELSE FALSE
    END as all_models_agree
FROM articles a
WHERE a.content IS NOT NULL;

-- Vista de estadísticas por periódico
CREATE OR REPLACE VIEW v_newspaper_stats AS
SELECT
    newspaper,
    COUNT(*) as total_articles,
    AVG(word_count) as avg_word_count,
    COUNT(*) FILTER (WHERE exploitation_analyzed = TRUE) as perplexity_analyzed,
    COUNT(*) FILTER (WHERE exploitation_xiaomi_analyzed = TRUE) as xiaomi_analyzed,
    COUNT(*) FILTER (WHERE exploitation_nvidia_analyzed = TRUE) as nvidia_analyzed,
    COUNT(*) FILTER (WHERE exploitation_allen_analyzed = TRUE) as allen_analyzed,
    COUNT(*) FILTER (WHERE exploitation_type = 'online_loan') as online_loan_count,
    COUNT(*) FILTER (WHERE exploitation_type = 'gambling') as gambling_count,
    COUNT(*) FILTER (WHERE exploitation_type = 'investment_fraud') as fraud_count
FROM articles
GROUP BY newspaper;

-- ============================================
-- COMENTARIOS
-- ============================================

COMMENT ON TABLE pending_urls IS 'URLs encontradas por Google/Perplexity API pendientes de scraping';
COMMENT ON TABLE articles IS 'Artículos scrapeados con análisis de exploitation por 4 modelos';
COMMENT ON TABLE keywords IS 'Keywords dinámicas para búsqueda de noticias';

COMMENT ON COLUMN articles.exploitation_type IS 'Tipo de exploitation detectado por Perplexity';
COMMENT ON COLUMN articles.exploitation_xiaomi_type IS 'Tipo de exploitation detectado por Xiaomi MiMo';
COMMENT ON COLUMN articles.exploitation_nvidia_type IS 'Tipo de exploitation detectado por Nvidia Nemotron';
COMMENT ON COLUMN articles.exploitation_allen_type IS 'Tipo de exploitation detectado by AllenAI Olmo';

-- ============================================
-- ETIQUETADO MANUAL (para comparación vs modelos automáticos)
-- ============================================

ALTER TABLE articles ADD COLUMN IF NOT EXISTS manual_label TEXT;

CREATE INDEX IF NOT EXISTS idx_articles_manual_label ON articles(manual_label);

COMMENT ON COLUMN articles.manual_label IS 'Etiqueta manual asignada por investigador. Valores: investment_fraud, online_loan, gambling, none. NULL para artículos no revisados aún.';
