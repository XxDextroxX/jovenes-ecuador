-- ============================================
-- MIGRACIÓN: Análisis Dimensional de Videos de YouTube (WP-1 Sección 3.2.2)
-- ============================================

CREATE TABLE IF NOT EXISTS youtube_dimension_extractions (
    id SERIAL PRIMARY KEY,
    video_id TEXT NOT NULL REFERENCES youtube_videos(video_id) ON DELETE CASCADE,
    dimension VARCHAR(30) NOT NULL CHECK (dimension IN (
        'reason_to_act', 'impact', 'youth_related', 'duration',
        'cognitive_mechanism', 'first_entry', 'reason_to_stop',
        'entity_and_role', 'platform_and_role'
    )),
    keyword TEXT,
    quote TEXT,
    reasoning TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_yt_dim_video_id ON youtube_dimension_extractions(video_id);
CREATE INDEX IF NOT EXISTS idx_yt_dim_dimension ON youtube_dimension_extractions(dimension);

-- Flags de progreso en youtube_videos
ALTER TABLE youtube_videos ADD COLUMN IF NOT EXISTS dimensional_analyzed BOOLEAN DEFAULT FALSE;
ALTER TABLE youtube_videos ADD COLUMN IF NOT EXISTS dimensional_analyzed_at TIMESTAMP;
ALTER TABLE youtube_videos ADD COLUMN IF NOT EXISTS dimensional_incomplete TEXT[];  -- dimensiones sin extracción, para revisión manual

CREATE INDEX IF NOT EXISTS idx_yt_dimensional_analyzed ON youtube_videos(dimensional_analyzed) WHERE dimensional_analyzed = FALSE;

COMMENT ON TABLE youtube_dimension_extractions IS
  'Instancias extraídas por LLM de las 9 dimensiones analíticas del WP-1 (Tabla 2.4) por video de YouTube';
COMMENT ON COLUMN youtube_videos.dimensional_incomplete IS
  'Dimensiones que el modelo no pudo extraer (null en la respuesta) - requieren revisión manual (WP-1 3.2.2.5.4)';

-- Verificar
SELECT
    COUNT(*) as total_videos_con_transcript,
    COUNT(*) FILTER (WHERE dimensional_analyzed = TRUE) as analyzed,
    COUNT(*) FILTER (WHERE dimensional_analyzed = FALSE OR dimensional_analyzed IS NULL) as pending
FROM youtube_videos
WHERE transcript IS NOT NULL AND transcript_available = TRUE;
