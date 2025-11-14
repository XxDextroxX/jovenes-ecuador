-- ============================================
-- MIGRACIÓN: Agregar detección de duplicados por contenido
-- ============================================

-- 1. Agregar columna para hash del contenido
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS content_hash VARCHAR(64);

-- 2. Crear índice único en content_hash para evitar duplicados
CREATE UNIQUE INDEX IF NOT EXISTS idx_articles_content_hash
ON articles(content_hash)
WHERE content_hash IS NOT NULL;

-- 3. Agregar columna para tracking de duplicados detectados
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS duplicate_of INTEGER REFERENCES articles(id);

-- 4. Crear índice para búsquedas rápidas por title
CREATE INDEX IF NOT EXISTS idx_articles_title
ON articles(title);

-- 5. Comentarios
COMMENT ON COLUMN articles.content_hash IS 'SHA-256 hash del contenido para detectar duplicados exactos';
COMMENT ON COLUMN articles.duplicate_of IS 'ID del artículo original si este es un duplicado';

-- Verificar cambios
SELECT
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_name = 'articles'
AND column_name IN ('content_hash', 'duplicate_of');
