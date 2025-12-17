# Documentación de Integración Perplexity API

## Resumen del Proyecto

Este proyecto de análisis de noticias sobre jóvenes ecuatorianos utiliza Perplexity API para:
1. **Buscar URLs** de noticias en periódicos específicos
2. **Filtrar contenido** por relevancia temática
3. **Extraer contenido** estructurado de artículos

---

## Credenciales API

### API Key Actual
```
PERPLEXITY_API_KEY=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
```

### Obtener nueva API Key
1. Visita: https://www.perplexity.ai/settings/api
2. Crea una cuenta o inicia sesión
3. Genera una nueva API key
4. Agrega al archivo `.env`:
   ```
   PERPLEXITY_API_KEY=pplx-tu_nueva_key_aqui
   ```

---

## Arquitectura de la Integración

### Endpoint Base
```
https://api.perplexity.ai/chat/completions
```

### Modelo Utilizado
- **Modelo:** `sonar` (modelo económico)
- **Alternativa:** `sonar-pro` (5x más créditos, más preciso)

### Estructura de Headers
```python
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}
```

---

## Módulos Implementados

### 1. PerplexitySearcher (`modules/perplexity_search.py`)

**Propósito:** Buscar URLs de noticias en dominios específicos

**Características:**
- Búsqueda con operador `site:` para filtrar por dominio
- Validación HTTP de URLs encontradas
- Extracción de citations (URLs verificadas)
- Rate limiting para evitar sobrecarga

**Ejemplo de uso:**
```python
from modules.perplexity_search import PerplexitySearcher

searcher = PerplexitySearcher()

result = searcher.search_news_urls(
    query="jóvenes criptomoneda",
    newspaper_domain="elcomercio.com",
    max_results=10,
    validate_urls=True
)

print(f"URLs encontradas: {result['count']}")
for url in result['urls']:
    print(f"  - {url}")
```

**Payload de ejemplo:**
```python
{
    "model": "sonar",
    "messages": [
        {
            "role": "system",
            "content": "You are a precise web search assistant..."
        },
        {
            "role": "user",
            "content": "Search the web for 10 real article URLs from elcomercio.com about: jóvenes criptomoneda"
        }
    ],
    "max_tokens": 1000,
    "temperature": 0.0,
    "return_citations": True,
    "search_recency_filter": "month"
}
```

---

### 2. PerplexityFilter (`modules/perplexity_filter.py`)

**Propósito:** Filtrar artículos por relevancia temática

**Características:**
- Análisis de títulos para determinar relevancia
- Contexto del proyecto (problemáticas socioeconómicas de Ecuador)
- Respuesta en formato JSON estructurado
- Temperatura 0.0 para consistencia

**Ejemplo de uso:**
```python
from modules.perplexity_filter import PerplexityFilter

filter = PerplexityFilter()

result = filter.check_title_relevance(
    title="Jóvenes ecuatorianos enfrentan crisis de desempleo en Quito"
)

print(f"Relevante: {result['is_relevant']}")
print(f"Razón: {result['reason']}")
```

**Contexto del proyecto:**
```
PROYECTO: Análisis de problemáticas socioeconómicas de jóvenes en ECUADOR

CRITERIOS ESTRICTOS DE RELEVANCIA:
1. DEBE SER DE ECUADOR
2. DEBE TRATAR PROBLEMÁTICAS SOCIOECONÓMICAS

PROBLEMÁTICAS RELEVANTES:
✓ Usura, chulco, préstamos informales
✓ Ludopatía, adicción al juego
✓ Pirámides financieras, estafas
✓ Desempleo juvenil, subempleo
✓ Pobreza, exclusión social
✓ Migración de jóvenes
✓ Violencia, delincuencia
...
```

---

### 3. PerplexityExtractor (`modules/perplexity_extractor.py`)

**Propósito:** Extraer contenido estructurado de artículos

**Características:**
- Extracción de título, fecha, autor, contenido
- Generación de resumen y keywords
- Análisis de framing (victimización vs responsabilidad)
- Clasificación de tipos de explotación digital
- Respuesta en JSON limpio

**Ejemplo de uso:**
```python
from modules.perplexity_extractor import PerplexityExtractor

extractor = PerplexityExtractor()

result = extractor.extract_article_content(
    url="https://www.elcomercio.com/actualidad/negocios/chulco-cobro-interes-anual-prestamos-informales/",
    auto_label=True  # Incluye análisis de framing y exploitation
)

if result['success']:
    print(f"Título: {result['title']}")
    print(f"Fecha: {result['date']}")
    print(f"Keywords: {result['keywords']}")
    print(f"Framing: {result['framing']['tipo']}")
    print(f"Exploitation: {result['exploitation']['tipo']}")
```

**Respuesta JSON:**
```json
{
  "success": true,
  "title": "Chulco: cobro de interés anual en préstamos informales",
  "date": "2024-03-15",
  "author": "Redacción El Comercio",
  "content": "El chulco es una práctica de préstamo informal...",
  "summary": "Análisis de la problemática del chulco en Ecuador...",
  "keywords": ["chulco", "préstamos informales", "usura", "Ecuador"],
  "framing": {
    "tipo": "victimization",
    "justificacion": "El artículo presenta a los jóvenes como víctimas..."
  },
  "exploitation": {
    "tipo": "online_loan",
    "justificacion": "Trata sobre préstamos informales...",
    "keywords_encontrados": ["préstamo", "deuda", "interés"]
  }
}
```

---

## Dependencias

### Python (requirements.txt)
```
requests>=2.31.0
python-dotenv>=1.0.0
```

### Instalación
```bash
pip install requests python-dotenv
```

---

## Configuración de Variables de Entorno

### Archivo `.env`
```env
# Perplexity API
PERPLEXITY_API_KEY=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

# PostgreSQL (opcional, para almacenamiento)
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=newsdb
POSTGRES_USER=newsuser
POSTGRES_PASSWORD=newspass123
```

---

## Flujo Completo de Uso

### Script de Búsqueda (`scripts/search_urls_perplexity.py`)

**Funcionalidad:**
1. Genera queries combinando keywords demográficas y financieras
2. Busca URLs en periódicos ecuatorianos
3. Valida que las URLs existan (HTTP 200)
4. Almacena en PostgreSQL
5. Evita duplicados

**Keywords utilizadas:**
```python
KEYWORDS_FINANCIAL = [
    'criptomoneda', 'préstamo informal', 'estafa piramidal',
    'apuesta online', 'bitcoin', 'deuda', 'usura', 'fraude financiero'
]

KEYWORDS_DEMOGRAPHIC = [
    'jóvenes', 'adolescentes', 'juventud', 'estudiantes', 'gen z'
]
```

**Periódicos configurados:**
```python
NEWSPAPERS = {
    'El Comercio': 'elcomercio.com',
    'El Universo': 'eluniverso.com',
    'Primicias': 'primicias.ec',
    'Expreso': 'expreso.ec',
    'La Hora': 'lahora.com.ec',
    'El Telégrafo': 'eltelegrafo.com.ec'
}
```

---

## Guía para Next.js

### 1. Instalación de Dependencias

```bash
npm install axios dotenv
# o
yarn add axios dotenv
```

### 2. Configuración de Variables de Entorno

Crea archivo `.env.local`:
```env
PERPLEXITY_API_KEY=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
NEXT_PUBLIC_API_URL=http://localhost:3000
```

### 3. Cliente de Perplexity (lib/perplexity.ts)

```typescript
// lib/perplexity.ts
import axios from 'axios';

interface PerplexityMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

interface PerplexityRequest {
  model: string;
  messages: PerplexityMessage[];
  max_tokens?: number;
  temperature?: number;
  return_citations?: boolean;
  search_recency_filter?: string;
}

interface PerplexityResponse {
  id: string;
  model: string;
  choices: Array<{
    index: number;
    message: {
      role: string;
      content: string;
    };
    finish_reason: string;
  }>;
  citations?: string[];
}

export class PerplexityClient {
  private apiKey: string;
  private baseURL: string = 'https://api.perplexity.ai';

  constructor(apiKey?: string) {
    this.apiKey = apiKey || process.env.PERPLEXITY_API_KEY || '';
    if (!this.apiKey) {
      throw new Error('PERPLEXITY_API_KEY no encontrada en variables de entorno');
    }
  }

  async chat(request: PerplexityRequest): Promise<PerplexityResponse> {
    try {
      const response = await axios.post<PerplexityResponse>(
        `${this.baseURL}/chat/completions`,
        request,
        {
          headers: {
            'Authorization': `Bearer ${this.apiKey}`,
            'Content-Type': 'application/json',
          },
          timeout: 30000, // 30 segundos
        }
      );

      return response.data;
    } catch (error) {
      if (axios.isAxiosError(error)) {
        throw new Error(`Error de Perplexity API: ${error.message}`);
      }
      throw error;
    }
  }

  async searchNewsUrls(params: {
    query: string;
    newspaperDomain: string;
    maxResults?: number;
    dateRange?: string;
  }): Promise<{ urls: string[]; count: number }> {
    const { query, newspaperDomain, maxResults = 10, dateRange } = params;

    const searchQuery = `site:${newspaperDomain} ${query}`;
    const dateFilter = dateRange ? ` published between ${dateRange}` : '';

    const systemPrompt = `You are a precise web search assistant. Your task is to find REAL, EXISTING article URLs from specified news websites.
CRITICAL: Return ONLY URLs that you found through web search. DO NOT generate or invent URLs.
Use the citations from your web search results.`;

    const userPrompt = `Search the web for ${maxResults} real article URLs from ${newspaperDomain} about: ${query}${dateFilter}

Requirements:
- Return ONLY URLs that actually exist on ${newspaperDomain}
- Focus on articles about social/economic issues affecting young people in Ecuador
- List the URLs you found, one per line
- Include the citations/sources from your web search

DO NOT generate hypothetical URLs. Only return URLs from actual web search results.`;

    const response = await this.chat({
      model: 'sonar',
      messages: [
        { role: 'system', content: systemPrompt },
        { role: 'user', content: userPrompt },
      ],
      max_tokens: 1000,
      temperature: 0.0,
      return_citations: true,
      search_recency_filter: dateRange ? undefined : 'month',
    });

    // Extraer URLs de citations y contenido
    let urls: string[] = [];

    // Priorizar citations
    if (response.citations) {
      urls.push(...response.citations);
    }

    // Extraer URLs del contenido
    const content = response.choices[0]?.message?.content || '';
    const urlRegex = /https?:\/\/[^\s\)\]\>,]+/g;
    const foundUrls = content.match(urlRegex) || [];
    urls.push(...foundUrls);

    // Filtrar solo URLs del dominio especificado
    const filteredUrls = urls
      .filter(url => url.includes(newspaperDomain))
      .map(url => url.replace(/[.,;:]+$/, '')) // Limpiar puntuación final
      .filter((url, index, self) => self.indexOf(url) === index); // Eliminar duplicados

    return {
      urls: filteredUrls,
      count: filteredUrls.length,
    };
  }

  async extractArticleContent(url: string): Promise<{
    success: boolean;
    title?: string;
    date?: string;
    author?: string;
    content?: string;
    summary?: string;
    keywords?: string[];
    error?: string;
  }> {
    const systemPrompt = `Eres un experto extractor de contenido de artículos periodísticos.
Extrae información estructurada de artículos de noticias en español.
Devuelve SOLO el JSON solicitado, sin texto adicional.`;

    const userPrompt = `Lee este artículo y extrae la siguiente información:

URL: ${url}

Extrae:
1. **Título** del artículo
2. **Fecha** de publicación (formato YYYY-MM-DD, si no está disponible usa "desconocida")
3. **Autor** (si está disponible, sino "Redacción")
4. **Contenido completo** del artículo (texto limpio, sin HTML ni scripts)
5. **Resumen** en 2-3 oraciones del contenido principal
6. **Keywords** (5-7 palabras clave que describan el tema)

Responde SOLO en formato JSON (sin markdown, sin comentarios):
{
  "titulo": "título del artículo",
  "fecha": "YYYY-MM-DD",
  "autor": "nombre del autor",
  "contenido": "texto completo del artículo...",
  "resumen": "resumen en 2-3 oraciones",
  "keywords": ["palabra1", "palabra2", "palabra3"]
}`;

    try {
      const response = await this.chat({
        model: 'sonar',
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt },
        ],
        max_tokens: 4000,
        temperature: 0.0,
      });

      const content = response.choices[0]?.message?.content || '';

      // Limpiar markdown
      const cleanContent = content.replace(/```json\n?/g, '').replace(/```/g, '').trim();

      // Parsear JSON
      const parsed = JSON.parse(cleanContent);

      if (!parsed.titulo || !parsed.contenido) {
        return {
          success: false,
          error: 'Respuesta incompleta: falta título o contenido',
        };
      }

      return {
        success: true,
        title: parsed.titulo,
        date: parsed.fecha === 'desconocida' ? new Date().toISOString().split('T')[0] : parsed.fecha,
        author: parsed.autor || 'Redacción',
        content: parsed.contenido,
        summary: parsed.resumen || '',
        keywords: parsed.keywords || [],
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Error desconocido',
      };
    }
  }

  async checkRelevance(title: string): Promise<{
    isRelevant: boolean;
    reason: string;
  }> {
    const projectContext = `PROYECTO: Análisis de problemáticas socioeconómicas de jóvenes en ECUADOR

CRITERIOS ESTRICTOS DE RELEVANCIA:
1. DEBE SER DE ECUADOR (ciudades ecuatorianas: Quito, Guayaquil, Cuenca, etc.)
2. DEBE TRATAR PROBLEMÁTICAS SOCIOECONÓMICAS

PROBLEMÁTICAS RELEVANTES:
✓ Usura, chulco, préstamos informales
✓ Ludopatía, adicción al juego
✓ Pirámides financieras, estafas
✓ Desempleo juvenil, subempleo
✓ Pobreza, exclusión social
✓ Migración de jóvenes`;

    const systemPrompt = `${projectContext}

Eres un experto en análisis de noticias sociales de Ecuador.
Analiza títulos de artículos y determina si tratan problemáticas socioeconómicas relevantes.`;

    const userPrompt = `Analiza este título y determina si es RELEVANTE:

Título: "${title}"

Responde SOLO en formato JSON:
{
  "relevancia": "RELEVANTE" o "IRRELEVANTE",
  "razon": "Breve explicación en 1 línea"
}`;

    try {
      const response = await this.chat({
        model: 'sonar',
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt },
        ],
        max_tokens: 150,
        temperature: 0.0,
      });

      const content = response.choices[0]?.message?.content || '';
      const cleanContent = content.replace(/```json\n?/g, '').replace(/```/g, '').trim();
      const parsed = JSON.parse(cleanContent);

      return {
        isRelevant: parsed.relevancia === 'RELEVANTE',
        reason: parsed.razon || 'No especificada',
      };
    } catch (error) {
      return {
        isRelevant: false,
        reason: error instanceof Error ? error.message : 'Error al analizar',
      };
    }
  }

  async testConnection(): Promise<boolean> {
    try {
      await this.chat({
        model: 'sonar',
        messages: [{ role: 'user', content: 'test' }],
        max_tokens: 10,
      });
      return true;
    } catch {
      return false;
    }
  }
}
```

### 4. API Route para Búsqueda (app/api/search/route.ts)

```typescript
// app/api/search/route.ts
import { NextRequest, NextResponse } from 'next/server';
import { PerplexityClient } from '@/lib/perplexity';

export async function POST(request: NextRequest) {
  try {
    const { query, newspaperDomain, maxResults } = await request.json();

    if (!query || !newspaperDomain) {
      return NextResponse.json(
        { error: 'Missing required parameters' },
        { status: 400 }
      );
    }

    const client = new PerplexityClient();
    const result = await client.searchNewsUrls({
      query,
      newspaperDomain,
      maxResults: maxResults || 10,
    });

    return NextResponse.json(result);
  } catch (error) {
    console.error('Error en búsqueda:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Error desconocido' },
      { status: 500 }
    );
  }
}
```

### 5. API Route para Extracción (app/api/extract/route.ts)

```typescript
// app/api/extract/route.ts
import { NextRequest, NextResponse } from 'next/server';
import { PerplexityClient } from '@/lib/perplexity';

export async function POST(request: NextRequest) {
  try {
    const { url } = await request.json();

    if (!url) {
      return NextResponse.json(
        { error: 'Missing URL parameter' },
        { status: 400 }
      );
    }

    const client = new PerplexityClient();
    const result = await client.extractArticleContent(url);

    return NextResponse.json(result);
  } catch (error) {
    console.error('Error en extracción:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Error desconocido' },
      { status: 500 }
    );
  }
}
```

### 6. Componente de Ejemplo (app/search/page.tsx)

```typescript
'use client';

import { useState } from 'react';

export default function SearchPage() {
  const [query, setQuery] = useState('');
  const [domain, setDomain] = useState('elcomercio.com');
  const [results, setResults] = useState<{ urls: string[]; count: number } | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSearch = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query,
          newspaperDomain: domain,
          maxResults: 10,
        }),
      });

      const data = await response.json();
      setResults(data);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <h1 className="text-3xl font-bold mb-6">Buscar Noticias con Perplexity</h1>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">Query</label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="jóvenes criptomoneda"
            className="w-full p-2 border rounded"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">Dominio del Periódico</label>
          <select
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            className="w-full p-2 border rounded"
          >
            <option value="elcomercio.com">El Comercio</option>
            <option value="eluniverso.com">El Universo</option>
            <option value="primicias.ec">Primicias</option>
          </select>
        </div>

        <button
          onClick={handleSearch}
          disabled={loading || !query}
          className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700 disabled:bg-gray-400"
        >
          {loading ? 'Buscando...' : 'Buscar'}
        </button>
      </div>

      {results && (
        <div className="mt-8">
          <h2 className="text-xl font-semibold mb-4">
            Resultados: {results.count} URLs encontradas
          </h2>
          <ul className="space-y-2">
            {results.urls.map((url, index) => (
              <li key={index} className="p-3 border rounded hover:bg-gray-50">
                <a href={url} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
                  {url}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
```

---

## Mejores Prácticas

### 1. Rate Limiting
```typescript
// Implementar delay entre requests
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

// Usar en loops
for (const query of queries) {
  await client.searchNewsUrls({ query, newspaperDomain });
  await delay(1000); // 1 segundo entre requests
}
```

### 2. Manejo de Errores
```typescript
try {
  const result = await client.extractArticleContent(url);
  if (!result.success) {
    console.error('Error:', result.error);
  }
} catch (error) {
  console.error('Error fatal:', error);
}
```

### 3. Caché de Resultados
```typescript
// Usar Redis o base de datos para cachear resultados
const cacheKey = `perplexity:${query}:${domain}`;
const cached = await redis.get(cacheKey);

if (cached) {
  return JSON.parse(cached);
}

const result = await client.searchNewsUrls({ query, newspaperDomain: domain });
await redis.set(cacheKey, JSON.stringify(result), 'EX', 3600); // 1 hora
```

---

## Costos y Límites

### Modelo Sonar
- **Costo:** ~5-10 créditos por request
- **Tokens:** Hasta 4000 tokens de salida
- **Rate Limit:** Depende del plan (verificar en dashboard)

### Optimizaciones
1. Usar `temperature: 0.0` para respuestas consistentes
2. Limitar `max_tokens` al mínimo necesario
3. Implementar caché para evitar requests duplicados
4. Usar `search_recency_filter` en vez de date ranges complejos

---

## Troubleshooting

### Error: "Unauthorized"
- Verificar que la API key esté correcta en `.env`
- Verificar que la key no haya expirado

### Error: "Timeout"
- Aumentar el timeout (default: 30s)
- Verificar conexión a internet
- Intentar con modelo más rápido

### URLs no válidas
- Habilitar `validate_urls: true` para verificar HTTP 200
- Algunos sitios bloquean HEAD requests, usar GET como fallback

### Respuestas en formato incorrecto
- Usar `temperature: 0.0` para consistencia
- Agregar instrucciones más específicas en el prompt
- Limpiar markdown (```json) antes de parsear

---

## Referencias

- **Documentación oficial:** https://docs.perplexity.ai/
- **Pricing:** https://www.perplexity.ai/settings/api
- **Modelos disponibles:** https://docs.perplexity.ai/docs/model-cards

---

## Contacto y Soporte

Si tienes problemas con la integración:
1. Revisa los logs de error
2. Verifica las credenciales
3. Consulta la documentación oficial de Perplexity
4. Revisa los ejemplos en este proyecto
