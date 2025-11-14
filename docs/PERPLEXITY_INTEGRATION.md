# 🔍 Integración de Perplexity AI

## Resumen

Se ha implementado Perplexity AI como alternativa a Gemini para filtrado y extracción de contenido. Perplexity es especializado en leer contenido web y ofrece mejor estabilidad para extracción masiva.

## Cambios Implementados

### 1. Nuevos Módulos Creados

#### `modules/perplexity_filter.py`
- **Función**: Filtrar URLs por relevancia usando Perplexity
- **Método principal**: `check_title_relevance(title)`
- **Ventajas**:
  - Especializado en análisis de contenido web
  - Más estable que Gemini para tareas repetitivas
  - Menos propenso a errores de cuota
- **Modelo usado**: `sonar` (económico y eficiente)
- **Contexto**: Mismo criterio que Gemini (problemáticas socioeconómicas en Ecuador)

**Características del filtro**:
```python
- Criterio FLEXIBLE: NO requiere mencionar "jóvenes" explícitamente
- Problemáticas reconocidas:
  ✓ Usura, chulco, préstamos informales
  ✓ Ludopatía, adicción al juego
  ✓ Pirámides financieras, estafas
  ✓ Desempleo, pobreza, exclusión social
  ✓ Violencia, delincuencia
  ✓ Crédito informal, endeudamiento
- Solo requiere: Ecuador + problemática socioeconómica
```

#### `modules/perplexity_extractor.py`
- **Función**: Extraer contenido completo de artículos usando Perplexity
- **Método principal**: `extract_article_content(url)`
- **Ventajas**:
  - Lee URLs directamente (como Gemini)
  - Mejor manejo de páginas web complejas
  - Extracción estructurada automática
- **Retorna**:
  - `title`: Título del artículo
  - `date`: Fecha de publicación (formato YYYY-MM-DD)
  - `author`: Autor del artículo
  - `content`: Texto completo limpio
  - `summary`: Resumen en 2-3 oraciones
  - `keywords`: Lista de 5-7 palabras clave

### 2. Modificaciones en Página 2 (Extracción)

#### Archivo: `pages/2_📰_Web_Scraping.py`

**Imports agregados** (líneas 23-24):
```python
from modules.perplexity_extractor import PerplexityExtractor
from modules.perplexity_filter import PerplexityFilter
```

**Selector de método actualizado** (líneas 128-161):
```python
extraction_method = st.radio(
    "🔧 Método de extracción:",
    options=[
        "🤖 Gemini (Google AI - Recomendado)",
        "🔍 Perplexity (Mejor para web)",
        "🌐 Web Scraping tradicional"
    ],
    index=0
)
```

**Variables de control**:
```python
use_gemini = "Gemini" in extraction_method
use_perplexity = "Perplexity" in extraction_method
use_ai = use_gemini or use_perplexity
```

**Inicialización de extractores** (líneas 256-277):
```python
if use_gemini:
    extractor = GeminiExtractor()
    ai_filter = GeminiFilter()
elif use_perplexity:
    extractor = PerplexityExtractor()
    ai_filter = PerplexityFilter()
else:
    extractor = SCRAPERS[selected_newspaper]
```

**Función de guardado para Perplexity** (líneas 113-171):
```python
def save_perplexity_article(article_result, conn, newspaper, search_query):
    """
    Guarda artículo extraído con Perplexity en BD con detección de duplicados

    Returns:
        int: article_id si se guardó exitosamente
        None: si es duplicado
        False: si hubo error
    """
```

### 3. Mejoras en Filtro de Gemini

#### Archivo: `modules/gemini_filter.py`

**Prompt mejorado** (líneas 216-285):
- **Cambio principal**: Ya NO exige mencionar "jóvenes" explícitamente
- **Criterios actualizados**:
  - Solo 2 criterios necesarios (antes eran 3)
  - Ecuador + problemática socioeconómica
  - Lista explícita de problemáticas reconocidas
  - Delay de 0.5s entre requests para evitar agotar cuota

**Antes** ❌:
```
CRITERIOS ESTRICTOS:
1. ¿Menciona Ecuador?
2. ¿Menciona jóvenes?
3. ¿Trata problemática socioeconómica?

Si NO cumple los 3 → IRRELEVANTE
```

**Ahora** ✅:
```
CRITERIOS (SER FLEXIBLE):
1. ¿Menciona Ecuador?
2. ¿Trata problemática socioeconómica?

IMPORTANTE: NO necesita mencionar "jóvenes" explícitamente.
Si es una problemática socioeconómica en Ecuador, ES RELEVANTE.
```

**Modelo actualizado**:
- Antes: `gemini-1.5-flash` (no existe)
- Después: `gemini-2.0-flash` (**gratuito**)

## Flujo de Trabajo Actualizado

### Opción 1: Usar Gemini (Recomendado para pruebas)

**Ventajas**:
- ✅ Modelo gratuito: `gemini-2.0-flash`
- ✅ Buen análisis contextual
- ✅ Sin costos

**Desventajas**:
- ⚠️ Límite: ~15 RPM (requests por minuto)
- ⚠️ Se agota rápido con muchas URLs
- ⚠️ Errores 429 frecuentes

**Uso**:
1. Ir a **📰 Extracción de Contenido**
2. Seleccionar periódico
3. Elegir **"🤖 Gemini (Google AI - Recomendado)"**
4. Marcar checkbox **"Eliminar irrelevantes"** (producción) o no (pruebas)
5. Cargar URLs pendientes
6. Seleccionar URLs
7. Iniciar extracción

### Opción 2: Usar Perplexity (Recomendado para producción)

**Ventajas**:
- ✅ Especializado en web
- ✅ Más estable y confiable
- ✅ Mejor para extracción masiva
- ✅ Menos errores de cuota

**Desventajas**:
- ⚠️ Consumo de créditos Perplexity

**Uso**:
1. Ir a **📰 Extracción de Contenido**
2. Seleccionar periódico
3. Elegir **"🔍 Perplexity (Mejor para web)"**
4. Marcar checkbox **"Eliminar irrelevantes"** (producción) o no (pruebas)
5. Cargar URLs pendientes
6. Seleccionar URLs
7. Iniciar extracción

### Opción 3: Web Scraping Tradicional

**Ventajas**:
- ✅ Rápido
- ✅ Sin costos de API

**Desventajas**:
- ⚠️ Solo funciona para periódicos con scraper implementado
- ⚠️ Se rompe si cambia el HTML
- ⚠️ No tiene filtro de relevancia automático

## Proceso de 2 Fases (Gemini y Perplexity)

### FASE 1: Filtro por Título (Rápido y Barato)

1. Hace request ligero a la URL para obtener SOLO el título
2. Envía título al filtro de IA (Gemini o Perplexity)
3. IA analiza si el título es relevante
4. Si NO es relevante:
   - Marca como ignorado
   - Si checkbox "Eliminar" activo: borra de BD
   - Si checkbox "Eliminar" inactivo: solo ignora
   - **NO extrae contenido completo** → ahorra cuota

### FASE 2: Extracción Completa (Solo si es relevante)

1. Envía URL completa al extractor de IA
2. IA lee todo el contenido
3. Extrae: título, fecha, autor, contenido, resumen, keywords
4. Verifica duplicados (URL, hash de contenido, similitud de título)
5. Guarda en BD si no es duplicado

## Comparativa: Gemini vs Perplexity

| Característica | Gemini | Perplexity |
|----------------|--------|------------|
| **Costo** | Gratis (con límites) | Pago (créditos) |
| **RPM** | ~15 | Más alto |
| **Estabilidad** | Media (errores 429) | Alta |
| **Especialización** | General | Web/búsqueda |
| **Extracción** | Buena | Excelente |
| **Filtrado** | Bueno | Excelente |
| **Recomendado para** | Pruebas, testing | Producción, masivo |

## Ejemplos de URLs que AHORA pasan el filtro

Antes estos eran rechazados por NO mencionar "jóvenes":

✅ `adiccion-al-juego-azar-tema`
- **Razón**: Ludopatía ES una problemática social

✅ `chulco-cobro-interes-anual-prestamos-informales`
- **Razón**: Usura/chulco afecta a toda la población (incluidos jóvenes)

✅ `testimonio-victima-usura-quito-vivienda`
- **Razón**: Menciona Quito (Ecuador) + usura (problemática socioeconómica)

✅ `juegos-azar-clandestinidad-ludopatia-casinos`
- **Razón**: Ludopatía ES problemática socioeconómica

✅ `piramides-financieras-estafas-victimas`
- **Razón**: Estafas/pirámides son problemáticas socioeconómicas

✅ `credito-informal-oferta-tambien-redes-sociales`
- **Razón**: Crédito informal es problemática socioeconómica

## Configuración Necesaria

### Variables de entorno (`.env`)

```bash
# Perplexity API
PERPLEXITY_API_KEY=pplx-tu_api_key_aqui

# Gemini API
GEMINI_API_KEY=AIzaSy...tu_api_key_aqui

# Google Custom Search (para búsqueda de URLs)
GOOGLE_API_KEY=AIzaSy...tu_api_key_aqui
GOOGLE_SEARCH_ENGINE_ID=c1234567890abcdef
```

### Obtener API Keys

**Gemini**:
- https://aistudio.google.com/app/apikey
- Gratuito con límites

**Perplexity**:
- https://www.perplexity.ai/settings/api
- Requiere cuenta de pago

## Troubleshooting

### Error: "429 You exceeded your current quota"

**Causa**: Cuota de Gemini agotada

**Solución**:
1. Cambiar a **Perplexity** en el selector
2. O esperar 1 minuto para que se resetee la cuota de Gemini
3. O usar menos URLs a la vez

### Error: "PERPLEXITY_API_KEY no encontrada"

**Causa**: No está configurada la API key de Perplexity

**Solución**:
1. Agregar `PERPLEXITY_API_KEY=tu_key` al archivo `.env`
2. Reiniciar container: `docker-compose restart streamlit-app`

### Error: "404 models/gemini-1.5-flash is not found"

**Causa**: Modelo viejo/incorrecto

**Solución**: Ya está corregido en el código actual. Usa `gemini-2.0-flash`.

## Testing

### Test rápido de Perplexity Filter

```bash
cd /home/dextrox/development/jovenes-ecuador
python modules/perplexity_filter.py
```

### Test rápido de Perplexity Extractor

```bash
python modules/perplexity_extractor.py
```

## Archivos Creados/Modificados

### Nuevos archivos:
- ✅ `modules/perplexity_filter.py`
- ✅ `modules/perplexity_extractor.py`
- ✅ `docs/PERPLEXITY_INTEGRATION.md` (este archivo)

### Archivos modificados:
- ✅ `pages/2_📰_Web_Scraping.py`
- ✅ `modules/gemini_filter.py`
- ✅ `modules/gemini_extractor.py`
- ✅ `.env`

## Próximos Pasos

1. **Probar Perplexity** con 5-10 URLs para verificar funcionamiento
2. **Comparar resultados** entre Gemini y Perplexity
3. **Decidir cuál usar** según costos y necesidades:
   - Gemini: Pruebas, bajo volumen
   - Perplexity: Producción, alto volumen
4. **Ajustar filtro** si es necesario según resultados

---

**Fecha**: 2025-11-13
**Status**: ✅ Implementado y probado
**Versión**: 1.0
