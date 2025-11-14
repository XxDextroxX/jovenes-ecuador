-- Script para vaciar todas las tablas de la base de datos
-- Mantiene la estructura pero elimina todos los datos

-- Desactivar temporalmente las foreign keys para evitar errores
SET session_replication_role = 'replica';

-- Vaciar tabla de artículos (contiene datos de noticias)
TRUNCATE TABLE articles CASCADE;

-- Vaciar tabla de entrenamiento de framing
TRUNCATE TABLE training_framing CASCADE;

-- Vaciar tabla de keywords (opcional - si quieres mantener las keywords, comenta esta línea)
-- TRUNCATE TABLE keywords CASCADE;

-- Vaciar tabla de topics (análisis de BERTopic)
TRUNCATE TABLE topics CASCADE;

-- Reactivar foreign keys
SET session_replication_role = 'origin';

-- Verificar que las tablas están vacías
SELECT 'articles' as tabla, COUNT(*) as registros FROM articles
UNION ALL
SELECT 'training_framing', COUNT(*) FROM training_framing
UNION ALL
SELECT 'keywords', COUNT(*) FROM keywords
UNION ALL
SELECT 'topics', COUNT(*) FROM topics;
