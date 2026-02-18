-- Script para agregar columnas faltantes a Perplexity
-- Ejecutar con: docker-compose exec -T postgres psql -U newsuser -d newsdb < scripts/add_perplexity_columns.sql

-- Agregar columna de justificación
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS exploitation_justification TEXT;

-- Agregar columna de keywords
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS exploitation_keywords TEXT[];

-- Agregar timestamp de análisis
ALTER TABLE articles
ADD COLUMN IF NOT EXISTS exploitation_analyzed_at TIMESTAMP;

-- Mensaje de confirmación
\echo '✅ Columnas de Perplexity agregadas correctamente'
