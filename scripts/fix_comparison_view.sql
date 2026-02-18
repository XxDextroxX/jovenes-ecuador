-- Script para corregir la vista de comparación
-- Ejecutar con: docker-compose exec postgres psql -U newsuser -d newsdb -f /scripts/fix_comparison_view.sql

-- Eliminar vista anterior si existe
DROP VIEW IF EXISTS v_model_comparison;

-- Crear vista corregida (sin exploitation_justification de Perplexity que no existe)
CREATE VIEW v_model_comparison AS
SELECT
    a.id,
    a.url,
    a.newspaper,
    a.title,
    a.date_published,
    a.word_count,
    a.content,
    -- Perplexity (sin justification porque no existe en BD original)
    a.exploitation_type as perplexity_type,
    a.exploitation_confidence as perplexity_confidence,
    a.exploitation_analyzed as perplexity_analyzed,
    NULL as perplexity_justification,
    -- Xiaomi
    a.exploitation_xiaomi_type as xiaomi_type,
    a.exploitation_xiaomi_confidence as xiaomi_confidence,
    a.exploitation_xiaomi_analyzed as xiaomi_analyzed,
    a.exploitation_xiaomi_justification as xiaomi_justification,
    -- Nvidia
    a.exploitation_nvidia_type as nvidia_type,
    a.exploitation_nvidia_confidence as nvidia_confidence,
    a.exploitation_nvidia_analyzed as nvidia_analyzed,
    a.exploitation_nvidia_justification as nvidia_justification,
    -- Allen (Mistral)
    a.exploitation_allen_type as mistral_type,
    a.exploitation_allen_confidence as mistral_confidence,
    a.exploitation_allen_analyzed as mistral_analyzed,
    a.exploitation_allen_justification as mistral_justification,
    -- Comparación
    CASE
        WHEN a.exploitation_type = a.exploitation_xiaomi_type
         AND a.exploitation_type = a.exploitation_nvidia_type
         AND a.exploitation_type = a.exploitation_allen_type
        THEN TRUE
        ELSE FALSE
    END as all_models_agree,
    -- Cuenta cuántos modelos han analizado
    (CASE WHEN a.exploitation_analyzed THEN 1 ELSE 0 END +
     CASE WHEN a.exploitation_xiaomi_analyzed THEN 1 ELSE 0 END +
     CASE WHEN a.exploitation_nvidia_analyzed THEN 1 ELSE 0 END +
     CASE WHEN a.exploitation_allen_analyzed THEN 1 ELSE 0 END) as models_analyzed_count
FROM articles a
WHERE a.content IS NOT NULL;

-- Mensaje de confirmación
\echo '✅ Vista v_model_comparison actualizada correctamente'
