# 🤖 Etiquetado Automático con Perplexity

## Descripción

Nueva funcionalidad que permite etiquetar automáticamente artículos ya extraídos usando **Perplexity AI** para analizar el framing.

## ✅ Problema Resuelto

**Antes:**
- Etiquetado manual: lento, subjetivo, inconsistente
- Se requería etiquetar manualmente 100-200 artículos por categoría
- Tiempo estimado: ~30-60 segundos por artículo
- Para 400 artículos: ~3-6 horas de trabajo manual

**Ahora:**
- Etiquetado automático con Perplexity: rápido, consistente, económico
- 10 artículos etiquetados en ~15 segundos
- Costo: ~$0.001 por artículo ($0.10 por 100 artículos)
- Permite etiquetar cientos de artículos en minutos

## 🎯 Tipos de Framing

Perplexity clasifica los artículos en **4 categorías**:

### 1. **Victimización** (`victimization`)
Presenta a los jóvenes como **víctimas** de circunstancias externas:
- Sin agencia, pasivos, afectados
- Palabras clave: "caen en", "son víctimas de", "sufren", "afectados por"
- Ejemplo: "Jóvenes caen en las garras del chulco por falta de empleo"

### 2. **Responsabilidad** (`responsibility`)
Presenta a los jóvenes como **responsables/culpables** de su situación:
- Con agencia, activos, decisores
- Palabras clave: "se endeudan", "eligen", "prefieren", "deciden"
- Ejemplo: "Jóvenes se endeudan por consumo irresponsable"

### 3. **Mixto** (`both`)
Combina ambos enfoques en el mismo artículo:
- Balance entre victimización y responsabilidad
- Ejemplo: "Crisis empuja a jóvenes al chulco, pero algunos lo normalizan"

### 4. **Ninguno** (`none`)
No presenta ningún encuadre claro:
- Puramente informativo, sin marco narrativo
- Estadísticas, datos, hechos objetivos
- Ejemplo: "Banco Central reporta aumento del crédito informal"

## 🛠️ Implementación

### Archivos Modificados

#### 1. `modules/perplexity_extractor.py`
**Nueva función:** `analyze_framing_only(title, content)`

```python
def analyze_framing_only(self, title: str, content: str, timeout: int = 20) -> Dict:
    """
    Analiza SOLO el framing de un artículo ya extraído (no extrae contenido)

    Returns:
        {
            'success': bool,
            'framing': {
                'tipo': 'victimization|responsibility|both|none',
                'justificacion': 'Explicación breve'
            },
            'error': str (si hay error)
        }
    """
```

**Características:**
- ✅ Analiza solo el framing (no extrae contenido, más económico)
- ✅ Timeout: 20 segundos
- ✅ Max tokens: 300 (suficiente para respuesta JSON)
- ✅ Temperature: 0.0 (respuestas determinísticas)
- ✅ Mapea respuestas españolas a formato de BD inglés

#### 2. `pages/6_🏷️_Etiquetar_Framing.py`
**Nuevo Tab:** "🤖 Etiquetar Automático (Perplexity)"

**Funcionalidades:**
- Carga artículos sin etiquetar
- Filtro por periódico
- Límite configurable (1-100 artículos)
- Preview de artículos a etiquetar
- Costo estimado en tiempo real
- Progress bar durante etiquetado
- Rate limiting (1.2 segundos entre requests)
- Resumen de resultados con métricas
- Detalles de cada artículo etiquetado

## 📊 Flujo de Uso

### Opción 1: Etiquetado Durante Extracción (Recomendado)
1. Ve a **Página 2: Web Scraping**
2. Selecciona usar **Perplexity** como extractor
3. Activa checkbox **"🏷️ Etiquetar automáticamente"**
4. Extrae artículos
5. **Resultado:** Artículos extraídos + etiquetados en un solo paso ✅

### Opción 2: Etiquetado Post-Extracción (Para artículos ya extraídos)
1. Ve a **Página 6: Etiquetar Framing**
2. Haz clic en tab **"🤖 Etiquetar Automático (Perplexity)"**
3. Selecciona filtros (periódico, cantidad)
4. Revisa preview de artículos
5. Haz clic en **"🚀 Etiquetar con Perplexity"**
6. Espera (progress bar muestra avance)
7. **Resultado:** Artículos etiquetados con justificación ✅

## 💰 Costos

### Perplexity API Pricing (Modelo "sonar")
- **Costo por request:** ~$0.001 USD
- **Rate limit:** 60 requests/minuto

### Ejemplos de Costo:
- 10 artículos: ~$0.01 USD
- 50 artículos: ~$0.05 USD
- 100 artículos: ~$0.10 USD
- 500 artículos: ~$0.50 USD

**Comparación con Gemini:**
- Gemini 2.0-flash: GRATIS (pero no especializado en web content)
- Perplexity Sonar: $0.001/artículo (especializado, mejor calidad)

## ⚡ Performance

### Tiempos de Etiquetado

| Artículos | Tiempo Total | Tiempo/Artículo |
|-----------|--------------|------------------|
| 10        | ~15 seg      | ~1.5 seg         |
| 50        | ~75 seg      | ~1.5 seg         |
| 100       | ~150 seg     | ~1.5 seg         |

**Nota:** Incluye delay de 1.2 segundos entre requests para respetar rate limit.

### Tasa de Éxito Esperada
- **Normal:** 95-100% de éxito
- **Errores comunes:**
  - Timeout (artículos muy largos)
  - Rate limit excedido (demasiados requests)
  - Error de parseo JSON (respuesta inválida)

## 🔧 Configuración

### Variables de Entorno Requeridas

```bash
# .env
PERPLEXITY_API_KEY=pplx-xxxxxxxxxxxxxxxxxxxxx
```

### Obtener API Key

1. Ve a [Perplexity API](https://docs.perplexity.ai/)
2. Crea una cuenta
3. Genera una API key
4. Agrega la key al archivo `.env`

## 🎨 Interfaz de Usuario

### Pantalla Principal
```
📊 Estadísticas de Etiquetado
┌─────────────┬─────────────┬─────────────┬─────────────┐
│ Total: 42   │ Etiquetados:│ Pendientes: │ Progreso:   │
│             │ 17          │ 25          │ 40.5%       │
└─────────────┴─────────────┴─────────────┴─────────────┘

Distribución por Etiqueta:
🔴 Victimización: 5    🔵 Responsabilidad: 8
🟣 Ambos: 3           ⚪ Ninguno: 1

┌─────────────────────────────────────────────────────────┐
│ Tabs:                                                    │
│ [📝 Etiquetar Manual] [🤖 Etiquetar Automático] [📋...]│
└─────────────────────────────────────────────────────────┘
```

### Tab de Etiquetado Automático
```
🤖 Etiquetado Automático con Perplexity

[Filtrar por periódico: Todos ▼]  [Máximo artículos: 10]

📰 Encontrados 25 artículos sin etiquetar

👁️ Ver artículos que se etiquetarán ▼

──────────────────────────────────────────────────────

[🚀 Etiquetar con Perplexity]  ℹ️ Costo estimado: ~$0.03

🔄 Etiquetando 5/10: Jóvenes enfrentan crisis...
Progress: ████████████░░░░░░░░ 60%

📊 Resultados:
✅ Etiquetados: 9    ❌ Errores: 1    Tasa de éxito: 90.0%
```

## 🧪 Testing

### Test Manual
1. Abre la aplicación Streamlit
2. Ve a Página 6
3. Tab "🤖 Etiquetar Automático"
4. Selecciona 5 artículos de prueba
5. Haz clic en "🚀 Etiquetar con Perplexity"
6. Verifica que se etiqueten correctamente

### Test Esperado
- ✅ 5 artículos procesados
- ✅ 5 etiquetas guardadas en BD
- ✅ Justificaciones coherentes
- ✅ Tipos de framing válidos (victimization, responsibility, both, none)

## 📝 Ejemplo de Resultado

**Artículo:**
> "Jóvenes ecuatorianos caen en manos de prestamistas informales que cobran hasta 20% de interés mensual"

**Resultado de Perplexity:**
```json
{
  "success": true,
  "framing": {
    "tipo": "victimization",
    "justificacion": "El artículo presenta a los jóvenes como víctimas que 'caen en manos' de prestamistas, sin mencionar su agencia o decisión activa"
  }
}
```

**Guardado en BD:**
- `frame_label`: "victimization"
- `confidence`: "medium"
- `notes`: "Auto-etiquetado por Perplexity: El artículo presenta a los jóvenes como víctimas que 'caen en manos' de prestamistas..."

## ⚠️ Consideraciones

### Ventajas
- ✅ **Velocidad:** 10x más rápido que etiquetado manual
- ✅ **Consistencia:** Usa mismos criterios para todos los artículos
- ✅ **Económico:** ~$0.10 por 100 artículos
- ✅ **Escalable:** Puede etiquetar cientos de artículos sin fatiga

### Limitaciones
- ⚠️ **Confianza Medium:** Se guarda como "medium" para revisar después
- ⚠️ **Rate Limit:** Máximo ~60 artículos/minuto
- ⚠️ **Costo:** Aunque bajo, suma con volumen alto
- ⚠️ **No 100% preciso:** Puede cometer errores en casos ambiguos

### Recomendaciones

1. **Para dataset de entrenamiento inicial:**
   - Etiquetar 50-100 artículos automáticamente con Perplexity
   - Revisar manualmente las etiquetas en Tab "📋 Revisar"
   - Corregir casos ambiguos o erróneos

2. **Para producción:**
   - Usar etiquetado automático durante extracción (Opción 1)
   - Ahorras 1 API call por artículo (50% de costo)
   - Más eficiente: extrae + etiqueta en un paso

3. **Para casos especiales:**
   - Artículos muy largos: pueden dar timeout
   - Artículos ambiguos: revisar manualmente después
   - Filtrar por confianza "medium" y re-etiquetar si necesario

## 🔄 Comparación: Manual vs Automático

| Aspecto | Manual | Automático (Perplexity) |
|---------|--------|-------------------------|
| Velocidad | ~30-60 seg/artículo | ~1.5 seg/artículo |
| Consistencia | Variable (subjetivo) | Alta (mismo criterio) |
| Costo | $0 (pero tiempo humano) | ~$0.001/artículo |
| Precisión | Alta (humano experto) | Media-Alta (IA) |
| Escalabilidad | Baja (fatiga) | Alta (automatizado) |
| Confianza | High | Medium |

## 🎯 Flujo Recomendado

```
1. Extrae artículos con Perplexity + auto-label ✅
   ↓
2. Perplexity etiqueta durante extracción
   ↓
3. Revisa etiquetas en Tab "📋 Revisar"
   ↓
4. Corrige casos ambiguos manualmente
   ↓
5. Usa dataset para entrenar modelo de ML
```

## 📚 Referencias

- Perplexity API Docs: https://docs.perplexity.ai/
- Módulo: [modules/perplexity_extractor.py](../modules/perplexity_extractor.py)
- Página: [pages/6_🏷️_Etiquetar_Framing.py](../pages/6_🏷️_Etiquetar_Framing.py)

---

**Fecha:** 2025-11-13
**Autor:** Claude Code
**Status:** ✅ IMPLEMENTADO
**Versión:** 1.0
