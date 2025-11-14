"""
Módulo para filtrar URLs usando Perplexity API
Analiza títulos para determinar relevancia al contexto del proyecto
"""

import os
import json
import requests
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()


class PerplexityFilter:
    """Filtra artículos por relevancia usando Perplexity"""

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

        # Contexto del proyecto (problemáticas de jóvenes ecuatorianos)
        self.project_context = """
PROYECTO: Análisis de problemáticas socioeconómicas de jóvenes en ECUADOR

CRITERIOS ESTRICTOS DE RELEVANCIA:

1. DEBE SER DE ECUADOR (ciudades ecuatorianas: Quito, Guayaquil, Cuenca, Esmeraldas, Machala, etc.)
2. DEBE TRATAR PROBLEMÁTICAS SOCIOECONÓMICAS

PROBLEMÁTICAS SOCIOECONÓMICAS RELEVANTES:
✓ Usura, chulco, préstamos informales (afectan especialmente a jóvenes)
✓ Ludopatía, adicción al juego, juegos de azar (problemática social)
✓ Pirámides financieras, estafas, inversiones fraudulentas
✓ Desempleo juvenil, subempleo, falta de oportunidades laborales
✓ Pobreza, exclusión social, desigualdad
✓ Migración de jóvenes ecuatorianos por falta de oportunidades
✓ Violencia, delincuencia, inseguridad que afecta a jóvenes
✓ Embarazo adolescente, salud mental de jóvenes
✓ Discriminación, exclusión social de jóvenes
✓ Falta de acceso a vivienda, educación, salud
✓ Crédito informal, endeudamiento, problemas financieros

TEMAS NO RELEVANTES ✗:
- Criptomonedas, Bitcoin (economía general, no problemática social)
- Noticias de otros países sin conexión con Ecuador
- Logros deportivos, competencias, olimpiadas
- Entretenimiento, festivales, conciertos
- Startups exitosas, emprendimientos (casos de éxito)
- Turismo, gastronomía

⚠️ FILTRO ESTRICTO POR PAÍS:
RECHAZAR si el artículo trata SOLO sobre otros países:
✗ "Corte de México determina..." → NO (solo México)
✗ "EEUU sanciona..." → NO (solo Estados Unidos)
✗ "España aprueba ley..." → NO (solo España)
✗ "Brasil detiene..." → NO (solo Brasil)
✗ "Argentina enfrenta crisis..." → NO (solo Argentina)

ACEPTAR si menciona Ecuador:
✓ "Jóvenes ecuatorianos migran a España" → SÍ (habla de Ecuador)
✓ "Ecuador y Colombia coordinan..." → SÍ (incluye Ecuador)
✓ "Crisis en Ecuador similar a la de..." → SÍ (contexto ecuatoriano)

IMPORTANTE: NO necesita mencionar "jóvenes" explícitamente.
Si es una problemática socioeconómica en Ecuador, ES RELEVANTE.
"""

    def check_title_relevance(self, title: str) -> Dict:
        """
        Verifica relevancia usando SOLO el título

        Args:
            title: Título del artículo

        Returns:
            Dict con {
                'is_relevant': bool,
                'reason': str
            }
        """
        system_prompt = f"""{self.project_context}

Eres un experto en análisis de noticias sociales de Ecuador.
Analiza títulos de artículos y determina si tratan problemáticas socioeconómicas relevantes.
Sé FLEXIBLE: Si el título menciona Ecuador o ciudades ecuatorianas Y trata una problemática socioeconómica, ES RELEVANTE."""

        user_prompt = f"""Analiza este título y determina si es RELEVANTE:

Título: "{title}"

CRITERIOS (SER FLEXIBLE):
1. ¿Menciona Ecuador o ciudades ecuatorianas? (Quito, Guayaquil, Cuenca, Esmeraldas, etc.)
2. ¿Trata una problemática socioeconómica que afecta a la población?

PROBLEMÁTICAS INCLUYEN:
- Usura, chulco, préstamos informales
- Ludopatía, adicción al juego
- Pirámides financieras, estafas
- Desempleo, pobreza, exclusión social
- Violencia, delincuencia
- Migración, falta de oportunidades
- Crédito informal, endeudamiento

Responde SOLO en formato JSON:
{{
  "relevancia": "RELEVANTE" o "IRRELEVANTE",
  "razon": "Breve explicación en 1 línea"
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
            "max_tokens": 150,
            "temperature": 0.0,  # Respuestas determinísticas
        }

        try:
            import time
            # Delay para no agotar cuota
            time.sleep(0.3)

            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=15
            )
            response.raise_for_status()

            result = response.json()
            content = result['choices'][0]['message']['content'].strip()

            # Limpiar markdown
            content = content.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            parsed = json.loads(content)

            return {
                'is_relevant': parsed.get('relevancia') == 'RELEVANTE',
                'reason': parsed.get('razon', 'No especificada')
            }

        except requests.exceptions.RequestException as e:
            # Error de API
            return {
                'is_relevant': False,
                'reason': f'Error al analizar: {str(e)[:50]}'
            }
        except json.JSONDecodeError as e:
            # Error al parsear JSON
            return {
                'is_relevant': False,
                'reason': f'Error al parsear respuesta: {str(e)[:50]}'
            }
        except Exception as e:
            # Cualquier otro error
            return {
                'is_relevant': False,
                'reason': f'Error: {str(e)[:50]}'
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
    filter = PerplexityFilter()

    if filter.test_connection():
        print("\nProbando filtro de relevancia...")

        test_titles = [
            "Jóvenes ecuatorianos enfrentan crisis de desempleo en Quito",
            "Adicción al juego de azar afecta a familias",
            "Festival de música en Guayaquil",
            "Chulco y usura: problemática creciente en Ecuador"
        ]

        for title in test_titles:
            result = filter.check_title_relevance(title)
            status = "✓" if result['is_relevant'] else "✗"
            print(f"\n{status} {title}")
            print(f"   Razón: {result['reason']}")
