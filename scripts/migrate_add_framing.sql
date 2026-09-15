-- ============================================
-- MIGRACIÓN: Análisis de Framing (WP-1 Sección 2, Objetivo 3)
-- Riesgo / Responsabilidad / Daño
-- ============================================

ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_risk_level VARCHAR(20);
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_risk_reason TEXT;

ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_responsibility VARCHAR(20);
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_responsibility_reason TEXT;

-- harm_type es multi-valor (un artículo puede describir daño financiero Y psicológico a la vez)
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_harm_type TEXT[];
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_harm_severity VARCHAR(20);
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_harm_reason TEXT;

-- NOTA: la columna "frame_analyzed" YA EXISTÍA en la BD (esquema viejo de
-- victimization/responsibility/both/none, hoy descontinuado) y puede tener
-- TRUE en filas que NO tienen los campos frame_risk_level/etc. poblados.
-- Por eso el módulo/página de framing usa frame_analyzed_at IS NOT NULL
-- (columna nueva, sin datos previos) como marcador real de completitud,
-- no el booleano frame_analyzed.
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_analyzed BOOLEAN DEFAULT FALSE;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS frame_analyzed_at TIMESTAMP;

-- Índices
CREATE INDEX IF NOT EXISTS idx_articles_frame_analyzed ON articles(frame_analyzed) WHERE frame_analyzed = FALSE;
CREATE INDEX IF NOT EXISTS idx_articles_frame_risk ON articles(frame_risk_level);
CREATE INDEX IF NOT EXISTS idx_articles_frame_responsibility ON articles(frame_responsibility);
CREATE INDEX IF NOT EXISTS idx_articles_frame_harm ON articles(frame_harm_type);

-- Comentarios
COMMENT ON COLUMN articles.frame_risk_level IS 'Nivel de riesgo enmarcado: high, medium, low, none';
COMMENT ON COLUMN articles.frame_responsibility IS 'A quién atribuye responsabilidad: individual, institutional, systemic, none';
COMMENT ON COLUMN articles.frame_harm_type IS 'Tipo(s) de daño enmarcado(s), multi-valor: financial, psychological, social, legal (array vacío = sin daño)';
COMMENT ON COLUMN articles.frame_harm_severity IS 'Severidad del daño: severe, moderate, mild, none';

-- Verificar (usa frame_analyzed_at, no el frame_analyzed heredado)
SELECT
    COUNT(*) as total_articles,
    COUNT(*) FILTER (WHERE frame_analyzed_at IS NOT NULL) as analyzed,
    COUNT(*) FILTER (WHERE frame_analyzed_at IS NULL) as pending
FROM articles
WHERE content IS NOT NULL AND content != '';
