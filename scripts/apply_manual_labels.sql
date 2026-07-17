-- ============================================
-- SCRIPT DE ETIQUETADO MANUAL - manual_label
-- Etiquetas: investment_fraud, online_loan, gambling, none
-- Análisis realizado por Claude AI (etiquetado inicial)
-- El investigador puede corregir estas etiquetas manualmente
-- ============================================

-- PASO 1: Gambling (más específico, tiene pocas palabras clave clave)
UPDATE articles SET manual_label = 'gambling'
WHERE content IS NOT NULL AND manual_label IS NULL
AND (
    title ILIKE '%apuesta%online%' OR
    title ILIKE '%casino%online%' OR
    title ILIKE '%juego%azar%' OR
    title ILIKE '%ludopatí%' OR
    title ILIKE '%tragamoneda%' OR
    title ILIKE '%hipódromo%' OR
    title ILIKE '%sala%juego%' OR
    title ILIKE '%casa%apuesta%' OR
    title ILIKE '%bet%online%' OR
    title ILIKE '%apuesta%deport%' OR
    content ILIKE '%ludopatí%' OR
    (content ILIKE '%apuesta%online%' AND title ILIKE '%apuesta%') OR
    (content ILIKE '%casino%online%' AND title ILIKE '%casino%') OR
    (content ILIKE '%tragamoneda%' AND title ILIKE '%tragamoneda%') OR
    (content ILIKE '%juego%azar%' AND title ILIKE '%juego%')
);

-- PASO 2: Online Loan - Chulco, usura, préstamos informales, predatory lending
UPDATE articles SET manual_label = 'online_loan'
WHERE content IS NOT NULL AND manual_label IS NULL
AND (
    title ILIKE '%chulco%' OR
    title ILIKE '%usura%' OR
    title ILIKE '%usurero%' OR
    title ILIKE '%chulquero%' OR
    title ILIKE '%préstamo%informal%' OR
    title ILIKE '%crédito%informal%' OR
    title ILIKE '%prestamista%informal%' OR
    title ILIKE '%gota a gota%' OR
    title ILIKE '%préstamo%online%' OR
    title ILIKE '%paylater%' OR
    title ILIKE '%buy now pay later%' OR
    title ILIKE '%usura digital%' OR
    title ILIKE '%chulco digital%' OR
    title ILIKE '%préstamo%rápido%' OR
    title ILIKE '%préstamo%fácil%' OR
    title ILIKE '%interés%abusivo%' OR
    title ILIKE '%tasa%abusiv%' OR
    title ILIKE '%captación%informal%'
);

-- PASO 3: Investment Fraud - pirámides, Ponzi, estafas de inversión
UPDATE articles SET manual_label = 'investment_fraud'
WHERE content IS NOT NULL AND manual_label IS NULL
AND (
    title ILIKE '%pirámide%financier%' OR
    title ILIKE '%estafa%piramidal%' OR
    title ILIKE '%esquema%piramidal%' OR
    title ILIKE '%ponzi%' OR
    title ILIKE '%captación ilegal%' OR
    title ILIKE '%inversión%fraudulen%' OR
    title ILIKE '%fraude%inversión%' OR
    title ILIKE '%red de inversiones%' OR
    title ILIKE '%inversiones fraudulen%' OR
    title ILIKE '%trading piramidal%' OR
    title ILIKE '%estafa masiva%' OR
    title ILIKE '%estafa%bitcoin%' OR
    title ILIKE '%estafa%cripto%' OR
    title ILIKE '%estafa%inversión%' OR
    title ILIKE '%plataforma%inversión%' OR
    title ILIKE '%entidad%financier%false%' OR
    title ILIKE '%criptomoneda%estafa%' OR
    title ILIKE '%fraude financiero%'
);

-- PASO 4: Todo lo que quede → none
UPDATE articles SET manual_label = 'none'
WHERE content IS NOT NULL AND manual_label IS NULL;

-- Verificación final
SELECT manual_label, COUNT(*) as total
FROM articles
WHERE content IS NOT NULL
GROUP BY manual_label
ORDER BY total DESC;
