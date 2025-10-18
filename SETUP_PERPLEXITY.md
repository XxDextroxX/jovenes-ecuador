# 🔍 Setup: Integración con Perplexity API

## 📋 Archivos creados

1. **`database/schema.sql`** - Esquema de base de datos con tabla `pending_urls`
2. **`modules/perplexity_search.py`** - Módulo de integración con Perplexity API
3. **`scripts/search_urls_perplexity.py`** - Script para buscar y almacenar URLs
4. **`.env.example`** - Template de variables de entorno
5. **`requirements.txt`** - Dependencias del proyecto

---

## ⚙️ Instalación

### 1. Instalar dependencias

```bash
pip install requests python-dotenv
```

### 2. Configurar API Key de Perplexity

1. Obtén tu API key en: https://www.perplexity.ai/settings/api
2. Copia el archivo de ejemplo:
   ```bash
   cp .env.example .env
   ```
3. Edita `.env` y agrega tu API key:
   ```
   PERPLEXITY_API_KEY=pplx-tu-api-key-aqui
   ```

---

## 🚀 Uso

### Test de conexión

```bash
python modules/perplexity_search.py
```

Esto ejecutará un test básico para verificar que la conexión con Perplexity API funciona correctamente.

### Buscar URLs de noticias

```bash
python scripts/search_urls_perplexity.py
```

El script te presentará un menú interactivo con opciones:

1. **Buscar en un periódico específico** - Busca URLs en un solo periódico
2. **Buscar en todos los periódicos** - Busca en todos los periódicos configurados
3. **Ver estadísticas** - Muestra estadísticas de URLs almacenadas
4. **Salir**

---

## 📊 Periódicos configurados

- El Comercio (elcomercio.com)
- El Universo (eluniverso.com)
- Primicias (primicias.ec)
- Expreso (expreso.ec)
- La Hora (lahora.com.ec)
- El Telégrafo (eltelegrafo.com.ec)

---

## 🔑 Keywords configuradas

### Keywords Financieras:
- criptomoneda
- préstamo informal
- estafa piramidal
- apuesta online
- bitcoin
- deuda
- usura
- fraude financiero

### Keywords Demográficas:
- jóvenes
- adolescentes
- juventud
- estudiantes
- gen z

El sistema combina automáticamente estas keywords para generar búsquedas como:
- "jóvenes criptomoneda"
- "adolescentes préstamo informal"
- "estudiantes estafa piramidal"
- etc.

---

## 🗄️ Base de datos

Las URLs encontradas se almacenan en `database/articles.db` con la siguiente estructura:

```sql
pending_urls (
    id,
    url,                  -- URL de la noticia
    search_query,         -- Query que encontró esta URL
    newspaper,            -- Nombre del periódico
    date_found,           -- Fecha de descubrimiento
    scraped,              -- Boolean: ¿Ya fue scrapeada?
    date_scraped,         -- Fecha de scraping
    status,               -- pending/scraped/failed
    error_message,        -- Mensaje de error (si aplica)
    retry_count           -- Número de reintentos
)
```

---

## 📝 Ejemplos de uso

### Ejemplo 1: Buscar en El Comercio

```python
from scripts.search_urls_perplexity import URLSearcher

searcher = URLSearcher()
searcher.search_and_store(
    newspaper_name="El Comercio",
    max_results_per_query=10
)
```

### Ejemplo 2: Buscar en todos los periódicos

```python
searcher = URLSearcher()
searcher.search_all_newspapers(max_results_per_query=10)
```

### Ejemplo 3: Ver estadísticas

```python
searcher = URLSearcher()
searcher.get_stats()
```

---

## 🔧 Personalización

### Agregar nuevos periódicos

Edita `scripts/search_urls_perplexity.py`:

```python
NEWSPAPERS = {
    'El Comercio': 'elcomercio.com',
    'Tu Periódico': 'tuperiodico.com',  # Agregar aquí
}
```

### Agregar nuevas keywords

```python
KEYWORDS_FINANCIAL = [
    'criptomoneda',
    'tu_keyword_aqui',  # Agregar aquí
]
```

---

## ⚠️ Consideraciones importantes

1. **Rate Limiting**: El script incluye pausas de 1 segundo entre requests para evitar sobrecargar la API
2. **URLs duplicadas**: El sistema detecta automáticamente URLs duplicadas y no las almacena dos veces
3. **Costo de API**: Perplexity API tiene límites y costos. Revisa tu plan en https://www.perplexity.ai/settings/api

---

## 🐛 Troubleshooting

### Error: "API key de Perplexity no proporcionada"
- Verifica que el archivo `.env` existe y contiene `PERPLEXITY_API_KEY`
- Asegúrate de que la API key es válida

### Error de conexión
- Verifica tu conexión a internet
- Confirma que la API key es correcta
- Revisa que no has excedido los límites de tu plan

### No se encuentran URLs
- Las keywords pueden ser muy específicas
- Intenta con keywords más generales
- Verifica que el dominio del periódico es correcto

---

## 📚 Próximos pasos

Una vez que tengas URLs almacenadas:

1. **Scraping**: Usar los scrapers para extraer el contenido de las URLs
2. **Análisis**: Aplicar NLP y machine learning a los textos
3. **Visualización**: Crear dashboards con los resultados

---

## 📞 Soporte

Para más información sobre Perplexity API:
- Documentación: https://docs.perplexity.ai/
- Dashboard: https://www.perplexity.ai/settings/api
