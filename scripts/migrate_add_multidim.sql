-- ============================================
-- MIGRACIÓN: Etiquetado Multidimensional
-- Sistema mejorado estilo Ganna para análisis profundo
-- Solo aplica a Perplexity (modelo de pago más confiable)
-- ============================================

-- Agregar columnas para análisis multidimensional
ALTER TABLE articles ADD COLUMN IF NOT EXISTS relevance BOOLEAN;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS relevance_reason TEXT;

ALTER TABLE articles ADD COLUMN IF NOT EXISTS tragedy_impact VARCHAR(50);
ALTER TABLE articles ADD COLUMN IF NOT EXISTS tragedy_reason TEXT;

ALTER TABLE articles ADD COLUMN IF NOT EXISTS economic_loss BOOLEAN;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS economic_loss_reason TEXT;

ALTER TABLE articles ADD COLUMN IF NOT EXISTS youth_related BOOLEAN;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS youth_reason TEXT;

ALTER TABLE articles ADD COLUMN IF NOT EXISTS multidim_analyzed BOOLEAN DEFAULT FALSE;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS multidim_analyzed_at TIMESTAMP;

-- Índices para performance en queries de filtrado
CREATE INDEX IF NOT EXISTS idx_articles_relevance
  ON articles(relevance) WHERE relevance = TRUE;

CREATE INDEX IF NOT EXISTS idx_articles_youth_related
  ON articles(youth_related) WHERE youth_related = TRUE;

CREATE INDEX IF NOT EXISTS idx_articles_tragedy_impact
  ON articles(tragedy_impact) WHERE tragedy_impact IS NOT NULL AND tragedy_impact != 'No';

CREATE INDEX IF NOT EXISTS idx_articles_economic_loss
  ON articles(economic_loss) WHERE economic_loss = TRUE;

CREATE INDEX IF NOT EXISTS idx_articles_multidim_analyzed
  ON articles(multidim_analyzed) WHERE multidim_analyzed = FALSE;

-- Comentarios descriptivos
COMMENT ON COLUMN articles.relevance IS
  'Análisis multidimensional: ¿Es relevante al tema? (Game/Invest/OnlineLoan/Gambling)';

COMMENT ON COLUMN articles.tragedy_impact IS
  'Tipo de tragedia: Theft, Debt, Scam, Violence, Suicide, Depression, Murder, Accident, Other, o "No"';

COMMENT ON COLUMN articles.economic_loss IS
  'Análisis multidimensional: ¿Hay pérdida económica real?';

COMMENT ON COLUMN articles.youth_related IS
  'Análisis multidimensional: ¿Involucra a jóvenes 18-24 o estudiantes?';

COMMENT ON COLUMN articles.multidim_analyzed IS
  'Indica si el artículo ya fue analizado con el sistema multidimensional';
