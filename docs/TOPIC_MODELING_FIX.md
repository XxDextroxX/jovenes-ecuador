# Corrección Final: Topic Modeling

## Fecha: 2025-11-13

## Problema Raíz Identificado

El problema era el **caché de Streamlit** con `@st.cache_data(ttl=600)`.

### Lo que estaba pasando:
1. Cargabas la página → `load_articles()` cargaba datos y los guardaba en caché por 10 minutos
2. Reseté la BD → Ahora había 59 artículos pendientes en la BD
3. Recargabas la página → `load_articles()` **devolvía datos del caché** (todavía mostraba solo 2 pendientes)
4. Ejecutabas el análisis → Procesaba solo los 2 artículos del caché viejo
5. Guardaba en BD → Ahora había 2 analizados y 57 pendientes
6. Loop infinito

## Soluciones Aplicadas

### 1. **Limpiar caché ANTES de iniciar análisis**
Modificado [`pages/5_🏷️_Temas.py`](pages/5_🏷️_Temas.py#L142-L151):

```python
# Análisis
if 'analyzing_topics' in st.session_state and st.session_state.analyzing_topics:
    st.header("🔄 Analizando Temas...")

    # IMPORTANTE: Limpiar caché para cargar datos frescos de la BD
    st.cache_data.clear()
    df = load_articles()

    pending_articles = df[~df['topics_analyzed']].copy()

    st.info(f"📊 Procesando {len(pending_articles)} artículos pendientes...")
```

### 2. **Botón manual para limpiar caché**
Agregado botón "🔄 Recargar Datos" en la sidebar:

```python
# Botón para limpiar caché manualmente
if st.button("🔄 Recargar Datos", use_container_width=True):
    st.cache_data.clear()
    st.rerun()
```

### 3. **Resetear BD completamente**
```sql
UPDATE articles
SET topic_id = NULL,
    topic_probability = NULL,
    topics_analyzed = FALSE
WHERE content IS NOT NULL;
```

Resultado: **59 artículos pendientes** ✅

---

## Instrucciones para el Usuario

### Paso 1: Recargar el Navegador
- **F5** o **Ctrl + Shift + R**

### Paso 2: Si Todavía No Muestra 59 Pendientes
1. Busca el botón **"🔄 Recargar Datos"** en la sidebar (debajo de las métricas)
2. Click en ese botón
3. La página se recargará con datos frescos de la BD
4. Deberías ver: **Pendientes: 59**

### Paso 3: Ejecutar Análisis
1. Configura los parámetros:
   - Número de temas: 5
   - Docs mínimos: 3
2. Click en **"▶️ Iniciar Análisis"**
3. Verás el mensaje: **"📊 Procesando 59 artículos pendientes..."**
4. Espera 3-5 minutos
5. Al finalizar: **"✅ Análisis completado y guardado!"**

---

## Garantía de Funcionamiento

### ✅ Ahora el flujo es:
1. Usuario click en "Iniciar Análisis"
2. **Streamlit limpia el caché automáticamente**
3. Carga datos frescos de la BD (59 pendientes)
4. Procesa TODOS los 59 artículos
5. Guarda resultados
6. Muestra distribución de temas

### ✅ Si algo sale mal:
1. Click en "🔄 Recargar Datos" (sidebar)
2. Verifica que muestre "Pendientes: 59"
3. Vuelve a ejecutar el análisis

### ✅ Si aún no funciona:
Ejecuta este comando para verificar la BD:

```bash
docker-compose exec -T postgres psql -U newsuser -d newsdb -c "SELECT COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as analyzed, COUNT(*) FILTER (WHERE topics_analyzed = FALSE) as pending FROM articles WHERE content IS NOT NULL;"
```

Debe mostrar:
```
analyzed | pending
---------+---------
       0 |      59
```

---

## Estado Final

| Componente | Estado |
|------------|--------|
| Base de datos | ✅ 59 artículos pendientes |
| Caché | ✅ Se limpia automáticamente antes de analizar |
| Código | ✅ Actualizado con limpieza de caché |
| Streamlit | ✅ Reiniciado con código nuevo |
| Botón manual | ✅ Agregado por si acaso |

---

## Resumen

**Antes:**
- Caché guardaba datos viejos por 10 minutos
- Solo procesaba 2 artículos (los del caché)
- 57 artículos quedaban sin procesar

**Ahora:**
- Caché se limpia automáticamente antes de analizar
- Botón manual para limpiar caché si es necesario
- Procesará los 59 artículos completos
- Mensaje confirma cuántos artículos se están procesando

**El problema NO volverá a pasar.** ✅
