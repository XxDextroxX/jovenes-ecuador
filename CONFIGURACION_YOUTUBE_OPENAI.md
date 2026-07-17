# 🎥 Configuración YouTube API + OpenAI

Guía completa para configurar YouTube API y OpenAI en el proyecto.

---

## 1️⃣ Configurar YouTube API (GRATIS)

### **Paso 1: Crear Proyecto en Google Cloud**

1. Ve a: https://console.cloud.google.com/
2. Click en **"Select a project"** → **"New Project"**
3. Nombre del proyecto: `jovenes-ecuador-youtube`
4. Click **"Create"**

### **Paso 2: Habilitar YouTube Data API v3**

1. En el menú lateral: **APIs & Services** → **Library**
2. Busca: `YouTube Data API v3`
3. Click en **YouTube Data API v3**
4. Click **"Enable"**

### **Paso 3: Crear API Key**

1. En el menú lateral: **APIs & Services** → **Credentials**
2. Click **"+ Create Credentials"** → **"API Key"**
3. Se genera una API key automáticamente
4. **Copia la API key** (formato: `AIza...`)

### **Paso 4: (Opcional) Restringir API Key**

Para seguridad, restringe la API key:

1. Click en el ícono de lápiz junto a la API key
2. En **Application restrictions**:
   - Selecciona **"IP addresses"**
   - Agrega tu IP o `0.0.0.0/0` (cualquier IP, menos seguro)
3. En **API restrictions**:
   - Selecciona **"Restrict key"**
   - Marca solo **"YouTube Data API v3"**
4. Click **"Save"**

### **Paso 5: Agregar a .env**

Abre `/home/dextrox/development/jovenes-ecuador/.env` y agrega:

```bash
YOUTUBE_API_KEY=AIza...tu_api_key_aqui
```

---

## 2️⃣ Cuota de YouTube API

### **Límites GRATUITOS:**
- **10,000 unidades/día** (se resetea a medianoche PST)
- **Costo por operación:**
  - Búsqueda: 100 unidades
  - Metadata de video: 1 unidad
  - Comentarios: 1 unidad

### **¿Cuántos videos puedo procesar/día?**
- **Solo metadata:** ~10,000 videos/día
- **Solo búsquedas:** ~100 búsquedas/día
- **Mixto (búsqueda + metadata):** ~90 videos/día

### **Ejemplo:**
```python
# 1 búsqueda (10 videos) = 100 unidades
search_videos("estafa piramidal Ecuador", max_results=10)

# Obtener metadata de cada video = 10 × 1 = 10 unidades
for video_id in results:
    get_video_metadata(video_id)  # 1 unidad

# Total: 100 + 10 = 110 unidades usadas
# Quedan: 10,000 - 110 = 9,890 unidades
```

### **Monitorear uso:**
1. Google Cloud Console → **APIs & Services** → **Dashboard**
2. Ver gráfico de uso en tiempo real

---

## 3️⃣ OpenAI Ya Configurado ✅

Ya agregaste `OPENAI_API_KEY` al `.env`. Verifica que esté así:

```bash
OPENAI_API_KEY=sk-proj-...tu_api_key
```

### **Costo de OpenAI:**
- **GPT-4o-mini:** $0.15 / 1M tokens input, $0.60 / 1M tokens output
- **Estimado:** ~$0.001 por artículo clasificado
- **10x más barato** que Perplexity Sonar

---

## 4️⃣ Instalar Dependencias

Ejecuta dentro del contenedor Docker:

```bash
docker exec news-streamlit pip install youtube-transcript-api google-api-python-client
```

O agrega al `requirements.txt`:

```txt
youtube-transcript-api==0.6.1
google-api-python-client==2.108.0
```

---

## 5️⃣ Aplicar Migración SQL para YouTube

```bash
docker exec -i news-postgres psql -U newsuser -d newsdb < scripts/migrate_add_youtube.sql
```

Esto crea la tabla `youtube_videos` con:
- Metadata completa del video
- Transcripción
- Clasificación de exploitation
- Análisis multidimensional
- Sentiment analysis

---

## 6️⃣ Verificar Configuración

### **Test de YouTube API:**

```bash
docker exec news-streamlit python modules/youtube_extractor.py
```

**Salida esperada:**
```
✓ Conexión con YouTube API exitosa

--- Test de Metadata ---
✓ Título: Never Gonna Give You Up
  Canal: Rick Astley
  Views: 1,234,567,890
  Duración: 212s

--- Test de Transcripción ---
✓ Transcripción obtenida: 1234 caracteres
  Idioma: en
  Primeras 100 caracteres: Never gonna give you up...
```

### **Test de OpenAI:**

```bash
docker exec news-streamlit python modules/openai_classifier.py
```

**Salida esperada:**
```
✓ Conexión con OpenAI API exitosa
  Modelo: gpt-4o-mini

Probando clasificación...

✓ Clasificación exitosa:
  Tipo: investment_fraud
  Confianza: 0.95
  Justificación: El artículo describe una estafa piramidal...
  Keywords: ['estafa', 'pirámide', 'inversión']
```

---

## 7️⃣ Uso en Scripts

### **Buscar videos de YouTube:**

```python
from modules.youtube_extractor import YouTubeExtractor

extractor = YouTubeExtractor()

# Buscar videos
result = extractor.search_videos(
    query="estafa piramidal Ecuador",
    max_results=10,
    min_duration_seconds=1200  # 20 minutos
)

for video in result['videos']:
    print(f"- {video['title']}")
    print(f"  {video['url']}")
```

### **Extraer video completo:**

```python
# Extraer metadata + transcripción
video = extractor.extract_full_video('dQw4w9WgXcQ')

if video['success']:
    print(f"Título: {video['title']}")
    print(f"Transcripción: {video['transcript'][:100]}...")
```

### **Clasificar con OpenAI:**

```python
from modules.openai_classifier import OpenAIClassifier

classifier = OpenAIClassifier()

# Clasificar artículo
result = classifier.classify_exploitation(
    title="Estudiante pierde $5,000 en estafa",
    content="Un estudiante universitario..."
)

print(f"Tipo: {result['exploitation_type']}")
print(f"Confianza: {result['confidence']}")
```

---

## 8️⃣ Diferencias: Perplexity → OpenAI

| Característica | Perplexity | OpenAI |
|---------------|------------|--------|
| **Búsqueda web** | ✅ Integrada | ❌ Necesita Google/Bing API |
| **Clasificación** | ✅ Buena | ✅ Excelente |
| **Costo clasificación** | $1-3 / 1M tokens | $0.15 / 1M tokens |
| **Velocidad** | Media | Rápida |
| **Límites** | Pay-as-you-go | Pay-as-you-go |

### **Recomendación Híbrida:**

```
Google Search API → URLs
        ↓
Web Scraping → Texto
        ↓
OpenAI GPT-4o-mini → Clasificación
```

**Ventaja:** 100 búsquedas/día gratis + clasificación 10x más barata

---

## 9️⃣ Troubleshooting

### **Error: "YOUTUBE_API_KEY no configurada"**
- Verifica que `.env` tenga: `YOUTUBE_API_KEY=AIza...`
- Reinicia el contenedor: `docker-compose restart news-streamlit`

### **Error: "Quota exceeded"**
- Has usado las 10,000 unidades/día
- Espera hasta medianoche PST (reseteo automático)
- O habilita facturación en Google Cloud (sigue siendo gratis hasta 10k)

### **Error: "TranscriptsDisabled"**
- El video no tiene transcripciones habilitadas
- Busca otro video o habilita transcripciones automáticas

### **Error: "API key inválida"**
- Verifica que copiaste la key completa
- Revisa restricciones de IP en Google Cloud Console

---

## 🎯 Próximos Pasos

1. ✅ **Verificar tests:** Ejecuta los tests de ambos módulos
2. ✅ **Crear script de scraping YouTube**
3. ✅ **Crear página de análisis YouTube**
4. ✅ **Integrar OpenAI en páginas existentes**

---

**Última actualización:** Marzo 2026
