"""
Módulo para extraer contenido de artículos usando Perplexity API
Perplexity puede leer URLs directamente y extraer información estructurada
"""

import os
import json
import requests
from typing import Dict, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class PerplexityExtractor:
    """Extrae contenido de artículos usando Perplexity"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: API key de Perplexity (opcional, lee de .env)
        """
        self.api_key = api_key or os.getenv('PERPLEXITY_API_KEY')
        if not self.api_key:
            raise ValueError(
                "PERPLEXITY_API_KEY no encontrada. "
                "Agrega PERPLEXITY_API_KEY=tu_api_key al archivo .env"
            )

        self.base_url = "https://api.perplexity.ai"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def extract_article_content(self, url: str, timeout: int = 30, auto_label: bool = False) -> Dict:
        """
        Extrae contenido de un artículo usando Perplexity

        Args:
            url: URL del artículo
            timeout: Timeout en segundos

        Returns:
            Dict con:
                - success: bool
                - title: str
                - date: str (ISO format)
                - author: str
                - content: str (texto completo)
                - summary: str (resumen en 2-3 oraciones)
                - keywords: list (5-7 keywords)
                - error: str (si hay error)
        """
        system_prompt = """Eres un experto extractor de contenido de artículos periodísticos.
Extrae información estructurada de artículos de noticias en español.
Devuelve SOLO el JSON solicitado, sin texto adicional."""

        if auto_label:
            # Prompt con etiquetado automático (framing + exploitation)
            user_prompt = f"""Lee este artículo y extrae la siguiente información:

URL: {url}

Extrae:
1. **Título** del artículo
2. **Fecha** de publicación (formato YYYY-MM-DD, si no está disponible usa "desconocida")
3. **Autor** (si está disponible, sino "Redacción")
4. **Contenido completo** del artículo (texto limpio, sin HTML ni scripts)
5. **Resumen** en 2-3 oraciones del contenido principal
6. **Keywords** (5-7 palabras clave que describan el tema)
7. **Análisis de Framing**: Analiza cómo el artículo presenta a los jóvenes:
   - **VICTIMIZACIÓN**: Los presenta como víctimas de circunstancias, sistema, sociedad
   - **RESPONSABILIDAD**: Los presenta como responsables de su situación, culpables
   - **MIXTO**: Combina ambos enfoques
   - **NINGUNO**: No aplica ningún encuadre claro
8. **Tipo de Explotación Digital**: Identifica si el artículo trata sobre explotación económica digital de jóvenes:
   - **online_loan**: Préstamos online, paylater, crédito digital, buy now pay later, deuda de consumo digital
   - **gambling**: Apuestas online, casinos digitales, juegos de azar por internet
   - **investment_fraud**: Fraude de inversión, esquemas Ponzi, estafas con criptomonedas, inversiones fraudulentas
   - **in_game_purchase**: Compras dentro de juegos, microtransacciones, loot boxes, adicción a juegos con compras
   - **multiple**: El artículo trata de varios tipos de explotación
   - **none**: No trata sobre explotación digital económica de jóvenes

Responde SOLO en formato JSON (sin markdown, sin comentarios):
{{
  "titulo": "título del artículo",
  "fecha": "YYYY-MM-DD",
  "autor": "nombre del autor",
  "contenido": "texto completo del artículo...",
  "resumen": "resumen en 2-3 oraciones",
  "keywords": ["palabra1", "palabra2", "palabra3"],
  "framing": {{
    "tipo": "victimizacion|responsabilidad|mixto|ninguno",
    "justificacion": "Breve explicación de 1-2 líneas"
  }},
  "exploitation": {{
    "tipo": "online_loan|gambling|investment_fraud|in_game_purchase|multiple|none",
    "justificacion": "Breve explicación de por qué se clasifica así",
    "keywords_encontrados": ["palabras clave relevantes del texto"]
  }}
}}"""
        else:
            # Prompt sin etiquetado
            user_prompt = f"""Lee este artículo y extrae la siguiente información:

URL: {url}

Extrae:
1. **Título** del artículo
2. **Fecha** de publicación (formato YYYY-MM-DD, si no está disponible usa "desconocida")
3. **Autor** (si está disponible, sino "Redacción")
4. **Contenido completo** del artículo (texto limpio, sin HTML ni scripts)
5. **Resumen** en 2-3 oraciones del contenido principal
6. **Keywords** (5-7 palabras clave que describan el tema)

Responde SOLO en formato JSON (sin markdown, sin comentarios):
{{
  "titulo": "título del artículo",
  "fecha": "YYYY-MM-DD",
  "autor": "nombre del autor",
  "contenido": "texto completo del artículo...",
  "resumen": "resumen en 2-3 oraciones",
  "keywords": ["palabra1", "palabra2", "palabra3"]
}}"""

        payload = {
            "model": "sonar",  # Modelo económico
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "max_tokens": 4000,  # Suficiente para artículo completo
            "temperature": 0.0,  # Respuestas determinísticas
        }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=timeout
            )
            response.raise_for_status()

            result = response.json()
            content = result['choices'][0]['message']['content'].strip()

            # Limpiar markdown
            content = content.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            parsed = json.loads(content)

            # Validar que tenga los campos mínimos
            if not parsed.get('titulo') or not parsed.get('contenido'):
                return {
                    'success': False,
                    'error': 'Respuesta incompleta: falta título o contenido',
                    'url': url
                }

            # Procesar fecha
            fecha_str = parsed.get('fecha', 'desconocida')
            if fecha_str == 'desconocida':
                fecha_str = datetime.now().strftime('%Y-%m-%d')

            result = {
                'success': True,
                'title': parsed.get('titulo', ''),
                'date': fecha_str,
                'author': parsed.get('autor', 'Redacción'),
                'content': parsed.get('contenido', ''),
                'summary': parsed.get('resumen', ''),
                'keywords': parsed.get('keywords', []),
                'url': url
            }

            # Agregar framing si existe (etiquetado automático)
            if 'framing' in parsed:
                result['framing'] = parsed['framing']

            # Agregar exploitation si existe (etiquetado automático)
            if 'exploitation' in parsed:
                result['exploitation'] = parsed['exploitation']

            return result

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': f'Timeout después de {timeout}s',
                'url': url
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Error de API: {str(e)[:100]}',
                'url': url
            }
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Error al parsear JSON: {str(e)[:100]}',
                'url': url
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error inesperado: {str(e)[:100]}',
                'url': url
            }

    def analyze_framing_only(self, title: str, content: str, timeout: int = 20) -> Dict:
        """
        Analiza SOLO el framing de un artículo ya extraído (no extrae contenido)

        Args:
            title: Título del artículo
            content: Contenido completo del artículo
            timeout: Timeout en segundos

        Returns:
            Dict con:
                - success: bool
                - framing: Dict con tipo y justificacion
                - error: str (si hay error)
        """
        system_prompt = """Eres un experto en análisis de encuadres (framing) periodísticos.
Analiza cómo el artículo presenta a los jóvenes.
Devuelve SOLO el JSON solicitado, sin texto adicional."""

        user_prompt = f"""Analiza el siguiente artículo y determina su FRAMING:

**Título:** {title}

**Contenido:** {content[:2000]}

**Análisis de Framing**: ¿Cómo presenta el artículo a los jóvenes?

- **victimizacion**: Los presenta como víctimas de circunstancias, sistema, sociedad (sin agencia, pasivos, afectados)
- **responsabilidad**: Los presenta como responsables de su situación, culpables, con agencia (activos, decisores)
- **mixto**: Combina ambos enfoques en el mismo artículo
- **ninguno**: No aplica ningún encuadre claro, puramente informativo

Responde SOLO en formato JSON (sin markdown, sin comentarios):
{{
  "tipo": "victimizacion|responsabilidad|mixto|ninguno",
  "justificacion": "Breve explicación de 1-2 líneas del porqué"
}}"""

        payload = {
            "model": "sonar",
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "max_tokens": 300,
            "temperature": 0.0,
        }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=timeout
            )
            response.raise_for_status()

            result = response.json()
            content_result = result['choices'][0]['message']['content'].strip()

            # Limpiar markdown
            content_result = content_result.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            parsed = json.loads(content_result)

            # Validar que tenga tipo
            if not parsed.get('tipo'):
                return {
                    'success': False,
                    'error': 'Respuesta incompleta: falta tipo de framing'
                }

            # Mapear tipos a formato de BD
            tipo_map = {
                'victimizacion': 'victimization',
                'responsabilidad': 'responsibility',
                'mixto': 'both',
                'ninguno': 'none'
            }

            tipo_bd = tipo_map.get(parsed['tipo'].lower(), parsed['tipo'].lower())

            return {
                'success': True,
                'framing': {
                    'tipo': tipo_bd,
                    'justificacion': parsed.get('justificacion', '')
                }
            }

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': f'Timeout después de {timeout}s'
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Error de API: {str(e)[:100]}'
            }
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Error al parsear JSON: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error inesperado: {str(e)[:100]}'
            }

    def analyze_exploitation_only(self, title: str, content: str, timeout: int = 20) -> Dict:
        """
        Analiza SOLO el tipo de explotación de un artículo ya extraído (no extrae contenido)

        Args:
            title: Título del artículo
            content: Contenido completo del artículo
            timeout: Timeout en segundos

        Returns:
            Dict con:
                - success: bool
                - exploitation: Dict con tipo, justificacion y keywords
                - error: str (si hay error)
        """
        system_prompt = """Eres un experto en análisis de explotación económica digital de jóvenes.
Identifica si el artículo trata sobre algún tipo de explotación digital.
Devuelve SOLO el JSON solicitado, sin texto adicional."""

        user_prompt = f"""Analiza el siguiente artículo y determina el TIPO DE EXPLOTACIÓN DIGITAL:

**Título:** {title}

**Contenido:** {content[:2000]}

**Tipo de Explotación Digital**: Identifica si trata sobre explotación económica digital de jóvenes (18-24 años):

- **online_loan**: Préstamos online, paylater, crédito digital, buy now pay later, deuda de consumo digital
- **gambling**: Apuestas online, casinos digitales, juegos de azar por internet, apuestas deportivas
- **investment_fraud**: Fraude de inversión, esquemas Ponzi, estafas con criptomonedas, inversiones fraudulentas
- **in_game_purchase**: Compras dentro de juegos, microtransacciones, loot boxes, adicción a juegos con compras
- **multiple**: El artículo trata de varios tipos de explotación simultáneamente
- **none**: No trata sobre explotación digital económica de jóvenes

Responde SOLO en formato JSON (sin markdown, sin comentarios):
{{
  "tipo": "online_loan|gambling|investment_fraud|in_game_purchase|multiple|none",
  "justificacion": "Breve explicación de 1-2 líneas del porqué",
  "keywords_encontrados": ["lista", "de", "palabras", "clave", "relevantes"]
}}"""

        payload = {
            "model": "sonar",
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "max_tokens": 400,
            "temperature": 0.0,
        }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=timeout
            )
            response.raise_for_status()

            result = response.json()
            content_result = result['choices'][0]['message']['content'].strip()

            # Limpiar markdown
            content_result = content_result.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            parsed = json.loads(content_result)

            # Validar que tenga tipo
            if not parsed.get('tipo'):
                return {
                    'success': False,
                    'error': 'Respuesta incompleta: falta tipo de exploitation'
                }

            return {
                'success': True,
                'exploitation': {
                    'tipo': parsed['tipo'],
                    'justificacion': parsed.get('justificacion', ''),
                    'keywords_encontrados': parsed.get('keywords_encontrados', [])
                }
            }

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': f'Timeout después de {timeout}s'
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Error de API: {str(e)[:100]}'
            }
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Error al parsear JSON: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error inesperado: {str(e)[:100]}'
            }

    def test_connection(self) -> bool:
        """
        Prueba la conexión con Perplexity API

        Returns:
            True si la conexión es exitosa
        """
        try:
            payload = {
                "model": "sonar",
                "messages": [
                    {
                        "role": "user",
                        "content": "test"
                    }
                ],
                "max_tokens": 10
            }

            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            response.raise_for_status()

            print("✓ Conexión con Perplexity API exitosa")
            return True

        except Exception as e:
            print(f"✗ Error conectando con Perplexity API: {e}")
            return False


if __name__ == "__main__":
    # Test básico
    extractor = PerplexityExtractor()

    if extractor.test_connection():
        print("\nProbando extracción de artículo...")

        # URL de prueba
        test_url = "https://www.elcomercio.com/actualidad/negocios/chulco-cobro-interes-anual-prestamos-informales/"

        result = extractor.extract_article_content(test_url)

        if result['success']:
            print(f"\n✓ Extracción exitosa:")
            print(f"  Título: {result['title']}")
            print(f"  Fecha: {result['date']}")
            print(f"  Autor: {result['author']}")
            print(f"  Contenido: {result['content'][:200]}...")
            print(f"  Keywords: {', '.join(result['keywords'])}")
        else:
            print(f"\n✗ Error: {result['error']}")
