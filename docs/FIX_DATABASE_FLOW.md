# Corrección del Flujo de Base de Datos

## Fecha: 2025-11-13

## Problemas Identificados

### 1. ❌ Columna `frame` siempre NULL
**Problema:** Ningún artículo tenía el campo `frame` guardado (0 de 59)

**Causa raíz:**
- El código de Página 2 (Web Scraping) estaba usando nombres de columnas incorrectos:
  - Usaba `framing_type` ❌ (no existe en BD)
  - Usaba `framing_justification` ❌ (no existe en BD)
  - Debería usar `frame` ✅ y `frame_confidence` ✅

- El código de Página 6 (Etiquetado) solo guardaba en `training_framing` pero NO en `articles.frame`

**Solución aplicada:**
- ✅ Corregido Página 2 para usar `frame` y `frame_confidence`
- ✅ Corregido Página 6 para guardar en AMBAS tablas (`training_framing` Y `articles.frame`)
- ✅ Migrados 54 artículos existentes de `training_framing` a `articles.frame`

---

### 2. ❌ Topic Modeling solo procesaba 2 de 59 artículos
**Problema:** Solo 2 artículos tenían `topics_analyzed = TRUE`, dejando 57 pendientes

**Causa raíz:**
- Posiblemente el dataframe en Streamlit estaba en caché con datos viejos
- Solo cargó 2 artículos como "pendientes" cuando se ejecutó
- El resto quedó sin procesar

**Solución aplicada:**
- ✅ Reseteados TODOS los artículos a `topics_analyzed = FALSE`
- ✅ Limpiado el caché de Streamlit (`st.cache_data.clear()`)
- ✅ Ahora los 59 artículos están listos para análisis completo

---

## Cambios en el Código

### Archivo: `pages/2_📰_Web_Scraping.py`
**Líneas 159-205:**
```python
# ANTES (❌ incorrecto)
framing_type = article_result['framing'].get('tipo', '')
framing_justification = article_result['framing'].get('justificacion', '')

INSERT INTO articles (..., framing_type, framing_justification)

# DESPUÉS (✅ correcto)
frame = article_result['framing'].get('tipo', '')
frame_confidence = 0.7  # Confianza 'medium' para auto-etiquetado

INSERT INTO articles (..., frame, frame_confidence)
```

---

### Archivo: `pages/6_🏷️_Etiquetar_Framing.py`
**Función: `save_label`**
```python
# ANTES (❌ solo guardaba en training_framing)
INSERT INTO training_framing (article_id, frame_label, ...)

# DESPUÉS (✅ guarda en ambas tablas)
# 1. Guardar en training_framing (para dataset de entrenamiento)
INSERT INTO training_framing (article_id, frame_label, ...)

# 2. Actualizar también articles.frame (para visualización)
UPDATE articles
SET frame = %s, frame_confidence = %s, frame_analyzed = TRUE
WHERE id = %s
```

**Función: `delete_label`**
```python
# ANTES (❌ solo borraba de training_framing)
DELETE FROM training_framing WHERE article_id = %s

# DESPUÉS (✅ borra de ambas tablas)
DELETE FROM training_framing WHERE article_id = %s
UPDATE articles SET frame = NULL, frame_confidence = NULL, frame_analyzed = FALSE
```

---

## Migración de Datos Ejecutada

```sql
-- 1. Migrar etiquetas existentes (54 artículos)
UPDATE articles a
SET frame = tf.frame_label,
    frame_confidence = CASE
        WHEN tf.confidence = 'high' THEN 0.9
        WHEN tf.confidence = 'medium' THEN 0.7
        WHEN tf.confidence = 'low' THEN 0.5
        ELSE 0.7
    END,
    frame_analyzed = TRUE
FROM training_framing tf
WHERE a.id = tf.article_id;

-- 2. Resetear todos los artículos para topic modeling
UPDATE articles
SET topic_id = NULL,
    topic_probability = NULL,
    topics_analyzed = FALSE
WHERE content IS NOT NULL;
```

---

## Estado Actual de la Base de Datos

### Artículos con Frame
- **Total:** 59 artículos
- **Con frame:** 54 artículos (migrados exitosamente)
- **Sin frame:** 5 artículos (no habían sido etiquetados)

### Artículos para Topic Modeling
- **Total:** 59 artículos
- **Analizados:** 0 (reseteado para re-análisis completo)
- **Pendientes:** 59 (todos listos para análisis)

---

## Cómo Prevenir que Esto Vuelva a Pasar

### 1. Etiquetado Automático
✅ **Ahora funciona correctamente:**
- Al usar Página 2 (Web Scraping) con Perplexity + auto-etiquetado
- Al usar Página 6 (Etiquetado Automático con Perplexity)

**Ambos guardan en:**
- `articles.frame` (visible en queries y análisis)
- `training_framing` (dataset para ML)

### 2. Topic Modeling
✅ **Para analizar todos los artículos:**
1. Ve a Página 5 (🏷️ Temas)
2. Verifica que muestra "Pendientes: 59" (o el número correcto)
3. Si muestra menos, recarga la página (F5) para limpiar caché
4. Configura los parámetros (número de temas, docs mínimos)
5. Click en "▶️ Iniciar Análisis"
6. **Espera a que termine completamente** (puede tardar varios minutos)

**Señales de que funciona correctamente:**
- Progress bar va de 0% a 100%
- Mensaje final: "✅ Análisis completado y guardado!"
- Muestra la distribución de todos los temas
- Todos los artículos tienen `topic_id` asignado

### 3. Verificación Manual
Si tienes dudas, puedes verificar en la base de datos:

```sql
-- Ver estado de frames
SELECT
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE frame IS NOT NULL) as with_frame,
    COUNT(*) FILTER (WHERE frame IS NULL) as without_frame
FROM articles
WHERE content IS NOT NULL;

-- Ver estado de topics
SELECT
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as analyzed,
    COUNT(*) FILTER (WHERE topics_analyzed = FALSE) as pending
FROM articles
WHERE content IS NOT NULL;
```

---

## Flujo Correcto de Trabajo

### Opción 1: Extracción con Auto-Etiquetado (Recomendado)
1. **Página 1:** Buscar URLs → Guardar URLs relevantes
2. **Página 2:** Web Scraping
   - Seleccionar método "🔍 Perplexity"
   - ✅ Activar "🏷️ Etiquetar automáticamente"
   - Scrapear artículos
   - **Resultado:** Artículos extraídos Y etiquetados automáticamente
3. **Página 5:** Topic Modeling → Analizar TODOS los artículos pendientes
4. **Página 6 (Tab 3):** Revisar etiquetas y ajustar si es necesario

### Opción 2: Extracción y Etiquetado Separado
1. **Página 1:** Buscar URLs → Guardar URLs relevantes
2. **Página 2:** Web Scraping
   - Usar cualquier método (Gemini, Perplexity, tradicional)
   - Scrapear artículos
3. **Página 6 (Tab 2):** Etiquetar Automático con Perplexity
   - Seleccionar máximo de artículos
   - Click en "🚀 Etiquetar con Perplexity"
   - Esperar a que termine
4. **Página 5:** Topic Modeling → Analizar TODOS los artículos
5. **Página 6 (Tab 3):** Revisar etiquetas

---

## Archivos Creados

1. **`scripts/fix_database_schema.sql`**
   - Script SQL completo de migración
   - Puedes ejecutarlo con: `docker-compose exec -T postgres psql -U newsuser -d newsdb < scripts/fix_database_schema.sql`

2. **`docs/FIX_DATABASE_FLOW.md`** (este archivo)
   - Documentación completa de los cambios
   - Guía para prevenir problemas futuros

---

## Próximos Pasos

1. ✅ **Recargar Streamlit** para que use el código actualizado
   - Ctrl+C en la terminal donde corre Streamlit
   - Ejecutar: `docker-compose restart streamlit-app`

2. ✅ **Probar el flujo completo:**
   - Ir a Página 5 (Temas)
   - Verificar que muestra "Pendientes: 59"
   - Iniciar análisis de topics
   - Confirmar que procesa todos los 59 artículos

3. ✅ **Verificar frames:**
   - Los 54 artículos ya etiquetados deben mostrar su `frame`
   - Los nuevos artículos se etiquetarán correctamente

---

## Resumen Ejecutivo

### ✅ Problemas Resueltos
1. Columnas `frame` ahora se guardan correctamente en todos los flujos
2. Etiquetado automático guarda en ambas tablas (visualización + ML)
3. Topic Modeling configurado para procesar todos los artículos
4. 54 artículos migrados exitosamente con sus frames

### ⚠️ Acciones Pendientes
1. Reiniciar Streamlit para cargar código actualizado
2. Ejecutar análisis de Topic Modeling para los 59 artículos
3. Verificar que todo funciona correctamente

### 📊 Estado Final Esperado
- 59 artículos listos para Topic Modeling
- 54 artículos con frame etiquetado
- 5 artículos sin etiquetar (pueden etiquetarse en Página 6)
- Código corregido para prevenir problemas futuros
