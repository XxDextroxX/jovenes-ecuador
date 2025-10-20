# Configuración de Google Custom Search API

## 🎯 ¿Por qué usar Google Search?

Google Custom Search es **más confiable y económico** que Perplexity para ciertos periódicos:

| Característica | Google Search | Perplexity |
|---------------|---------------|------------|
| **Costo** | 100 búsquedas GRATIS/día<br>$5 por 1,000 búsquedas | Consume créditos por cada búsqueda |
| **Confiabilidad para El Comercio** | ✅ Excelente | ❌ No encuentra artículos |
| **Resultados reales** | ✅ 100% verificados por Google | ⚠️ A veces inventa URLs |
| **Límite de resultados** | 100 resultados/query | 10-20 resultados/query |

**Recomendación:**
- **Google**: Para El Comercio, El Universo, y periódicos grandes
- **Perplexity**: Para periódicos pequeños (El Telégrafo, etc.)

---

## 📋 Pasos para Configurar Google Custom Search API

### 1️⃣ **Crear Proyecto en Google Cloud Console**

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un nuevo proyecto:
   - Click en el selector de proyectos (arriba a la izquierda)
   - Click en "Nuevo Proyecto"
   - Nombre: `jovenes-ecuador-news` (o el que prefieras)
   - Click en "Crear"

### 2️⃣ **Habilitar Custom Search API**

1. En el menú lateral, ve a **"APIs y servicios" > "Biblioteca"**
2. Busca: `Custom Search API`
3. Click en **"Custom Search API"**
4. Click en **"Habilitar"**

### 3️⃣ **Crear API Key**

1. Ve a **"APIs y servicios" > "Credenciales"**
2. Click en **"Crear credenciales" > "Clave de API"**
3. Copia la **API Key** generada (ejemplo: `AIzaSyDxxx...`)
4. (Opcional) Restringe la API Key:
   - Click en la API Key creada
   - En "Restricciones de API", selecciona "Restringir clave"
   - Marca solo: **"Custom Search API"**
   - Guarda

### 4️⃣ **Crear Motor de Búsqueda Personalizado**

1. Ve a [Programmable Search Engine](https://programmablesearchengine.google.com/)
2. Click en **"Añadir"** (o "Add")
3. Configura tu motor de búsqueda:

   **Configuración básica:**
   ```
   Nombre del motor de búsqueda: Noticias Ecuador

   ¿Qué buscar?
   - Selecciona: "Buscar en toda la web"

   Configuración de búsqueda:
   - ✅ Activar "Búsqueda de imágenes": NO
   - ✅ Activar "Búsqueda segura": NO
   ```

4. Click en **"Crear"**

5. En la página de configuración del motor:
   - Ve a **"Configuración básica"**
   - Copia el **Search Engine ID** (ejemplo: `c1234567890abcdef`)

   **Configuraciones avanzadas recomendadas:**
   - **Sitios para buscar**: Puedes agregar dominios específicos si quieres limitar:
     ```
     elcomercio.com/*
     eluniverso.com/*
     eltelegrafo.com.ec/*
     ```
     O dejar en blanco para buscar en toda la web

### 5️⃣ **Agregar Credenciales al .env**

1. Abre el archivo `.env` en la raíz del proyecto

2. Agrega las siguientes líneas:

   ```env
   # Google Custom Search API
   GOOGLE_API_KEY=AIzaSyDxxx...  # Tu API Key del paso 3
   GOOGLE_SEARCH_ENGINE_ID=c1234567890abcdef  # Tu Search Engine ID del paso 4
   ```

3. Guarda el archivo

---

## 🧪 Probar la Configuración

### Opción 1: Desde Python

```bash
# Dentro del contenedor Docker
docker-compose exec streamlit-app python modules/google_search.py
```

Deberías ver:
```
✓ Conexión con Google Custom Search API exitosa

Probando búsqueda de ejemplo...
🔍 Buscando con Google: jóvenes criptomoneda (página 1)
Resultados: 5 URLs encontradas
  - Indígenas de Ecuador, endeudados por monedas virtuales
    https://www.elcomercio.com/actualidad/indigenas-endeudados-criptomonedas-estafa-prestamos.html
  ...
```

### Opción 2: Desde la Interfaz Web

1. Abre la aplicación Streamlit
2. Ve a **"🔍 Buscar URLs"**
3. En el sidebar, bajo "Configuración de Búsqueda":
   - Selecciona: **"Google"** como motor de búsqueda
4. Selecciona un periódico (ej: El Comercio)
5. Selecciona algunas keywords
6. Click en **"▶️ Iniciar Búsqueda"**

Deberías ver:
```
🔍 Usando Google Custom Search API
🔎 Buscando con Google: bitcoin [1/5]
✓ Encontradas 8 URLs para: bitcoin
...
```

---

## 💰 Costos y Límites

### Plan Gratuito:
- **100 búsquedas/día** GRATIS
- Suficiente para uso moderado del proyecto

### Plan de Pago:
- **$5 USD por cada 1,000 búsquedas**
- Sin límite diario
- Facturable mensualmente

**Ejemplo de costo:**

```
Si buscas 10 keywords × 3 veces/día × 30 días = 900 búsquedas/mes
Costo: GRATIS (dentro del límite de 100/día)

Si buscas 50 keywords × 5 veces/día × 30 días = 7,500 búsquedas/mes
Costo: $37.50 USD/mes (7,500 búsquedas × $0.005)
```

**💡 Tip:** Para reducir costos:
1. Usa Google solo para periódicos problemáticos (El Comercio)
2. Usa Perplexity para periódicos que funcionan bien (El Telégrafo)
3. Ajusta el número máximo de resultados según necesites

---

## 🔧 Solución de Problemas

### Error: "API key not valid"
- Verifica que copiaste correctamente la API Key
- Asegúrate de habilitar "Custom Search API" en Google Cloud Console
- Revisa que no haya espacios extras en el .env

### Error: "Search engine ID not valid"
- Verifica que copiaste correctamente el Search Engine ID
- Asegúrate de haber creado el motor de búsqueda en Programmable Search Engine

### No encuentra resultados:
- Verifica que el motor de búsqueda esté configurado para "Buscar en toda la web"
- Prueba la búsqueda directamente en https://programmablesearchengine.google.com/
- Asegúrate de que el dominio del periódico sea correcto

### Error 429: "Quota exceeded"
- Has excedido el límite de 100 búsquedas/día del plan gratuito
- Espera 24 horas o habilita la facturación en Google Cloud
- Considera usar Perplexity como alternativa temporal

---

## 📊 Comparación de Resultados

### Búsqueda en El Comercio con keyword "bitcoin":

**Con Perplexity:**
```
❌ 0 resultados encontrados
⚠️ URLs inventadas que no existen (404)
💰 Consumió 5-10 créditos
```

**Con Google:**
```
✅ 8 resultados encontrados
✅ Todas las URLs son reales y verificadas
💰 Consumió 1 búsqueda del cupo de 100/día
```

---

## 🚀 Uso Recomendado

### Estrategia Óptima:

```python
# En la interfaz de búsqueda:

if periódico == "El Comercio" or periódico == "El Universo":
    motor = "Google"  # Más confiable
else:
    motor = "Perplexity"  # Funciona bien y es gratis

# O simplemente usa Google para todo si tienes el API configurado
```

### Configuración en la UI:

1. **Para El Comercio, El Universo:**
   - Motor: **Google**
   - URLs máximas: 10
   - Validar URLs: ❌ (Google ya retorna URLs válidas)

2. **Para El Telégrafo, otros:**
   - Motor: **Perplexity**
   - URLs máximas: 10
   - Validar URLs: ✅ (para filtrar URLs inventadas)

---

## 📚 Recursos Adicionales

- [Documentación oficial de Custom Search API](https://developers.google.com/custom-search/v1/overview)
- [Precios de Custom Search API](https://developers.google.com/custom-search/v1/overview#pricing)
- [Programmable Search Engine Console](https://programmablesearchengine.google.com/)
- [Google Cloud Console](https://console.cloud.google.com/)

---

## ✅ Checklist de Configuración

- [ ] Crear proyecto en Google Cloud Console
- [ ] Habilitar Custom Search API
- [ ] Crear API Key
- [ ] Crear Motor de Búsqueda Personalizado
- [ ] Copiar API Key y Search Engine ID
- [ ] Agregar credenciales al archivo `.env`
- [ ] Reiniciar contenedor Docker: `docker-compose restart streamlit-app`
- [ ] Probar desde la interfaz web
- [ ] Verificar que encuentra artículos reales

---

**¿Problemas?** Revisa que:
1. ✅ El archivo `.env` tenga las variables correctas
2. ✅ Hayas reiniciado el contenedor después de editar `.env`
3. ✅ La API Key y Search Engine ID sean válidos
4. ✅ Custom Search API esté habilitada en Google Cloud
