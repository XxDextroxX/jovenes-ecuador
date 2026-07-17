-- Migración: Agregar soporte para videos de YouTube
-- Fecha: 2026-03-05

-- Tabla para videos de YouTube
CREATE TABLE IF NOT EXISTS youtube_videos (
    id SERIAL PRIMARY KEY,
    video_id TEXT UNIQUE NOT NULL,
    url TEXT NOT NULL,
    title TEXT,
    description TEXT,
    channel_id TEXT,
    channel_title TEXT,
    published_at TIMESTAMP,
    duration_seconds INTEGER,
    views INTEGER,
    likes INTEGER,
    comments_count INTEGER,
    tags TEXT[],
    category_id TEXT,

    -- Transcripción
    transcript TEXT,
    transcript_language TEXT,
    transcript_available BOOLEAN DEFAULT FALSE,

    -- Clasificación (igual que articles)
    manual_label TEXT,  -- investment_fraud, online_loan, gambling, none

    exploitation_type TEXT,
    exploitation_confidence REAL,
    exploitation_justification TEXT,
    exploitation_analyzed BOOLEAN DEFAULT FALSE,
    exploitation_analyzed_at TIMESTAMP,

    -- Análisis multidimensional
    relevance BOOLEAN,
    relevance_reason TEXT,
    tragedy_impact VARCHAR(50),
    tragedy_reason TEXT,
    economic_loss BOOLEAN,
    economic_loss_reason TEXT,
    youth_related BOOLEAN,
    youth_reason TEXT,
    multidim_analyzed BOOLEAN DEFAULT FALSE,
    multidim_analyzed_at TIMESTAMP,

    -- Sentiment
    sentiment TEXT,
    sentiment_score REAL,
    sentiment_analyzed BOOLEAN DEFAULT FALSE,

    -- Metadata
    date_scraped TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para búsqueda y filtrado
CREATE INDEX IF NOT EXISTS idx_youtube_video_id ON youtube_videos(video_id);
CREATE INDEX IF NOT EXISTS idx_youtube_channel ON youtube_videos(channel_title);
CREATE INDEX IF NOT EXISTS idx_youtube_published ON youtube_videos(published_at);
CREATE INDEX IF NOT EXISTS idx_youtube_manual_label ON youtube_videos(manual_label);
CREATE INDEX IF NOT EXISTS idx_youtube_exploitation_type ON youtube_videos(exploitation_type);
CREATE INDEX IF NOT EXISTS idx_youtube_multidim_analyzed ON youtube_videos(multidim_analyzed) WHERE multidim_analyzed = FALSE;
CREATE INDEX IF NOT EXISTS idx_youtube_relevance ON youtube_videos(relevance) WHERE relevance = TRUE;
CREATE INDEX IF NOT EXISTS idx_youtube_youth ON youtube_videos(youth_related) WHERE youth_related = TRUE;

-- Comentarios
COMMENT ON TABLE youtube_videos IS 'Videos de YouTube scrapeados y analizados';
COMMENT ON COLUMN youtube_videos.video_id IS 'ID único del video en YouTube (11 caracteres)';
COMMENT ON COLUMN youtube_videos.transcript IS 'Transcripción completa del video en texto';
COMMENT ON COLUMN youtube_videos.manual_label IS 'Etiqueta manual: investment_fraud, online_loan, gambling, none';
COMMENT ON COLUMN youtube_videos.multidim_analyzed IS 'Si el video fue analizado con sistema multidimensional';
