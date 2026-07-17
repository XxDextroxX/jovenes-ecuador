"""
Módulo para análisis multidimensional de artículos usando Perplexity API.
Sistema estilo Ganna adaptado al contexto ecuatoriano.

Analiza 4 dimensiones independientes:
1. Relevancia: ¿Es relevante al tema de explotación digital?
2. Impacto de tragedia: ¿Qué tipo de tragedia ocurrió?
3. Pérdida económica: ¿Hubo pérdida económica real?
4. Relacionado con jóvenes: ¿Involucra a jóvenes 18-24 o estudiantes?
"""

import os
import json
import requests
from typing import Dict, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class PerplexityMultidimAnalyzer:
    """Analiza artículos con sistema multidimensional estilo Ganna"""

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

    def analyze_article(self, title: str, content: str, timeout: int = 30) -> Dict:
        """
        Analiza un artículo con el sistema multidimensional.

        Args:
            title: Título del artículo
            content: Contenido completo del artículo
            timeout: Timeout en segundos

        Returns:
            Dict con:
                - success: bool
                - relevance: bool (¿Es relevante?)
                - relevance_reason: str
                - tragedy_impact: str (Theft, Debt, Scam, Violence, Suicide, Depression, Murder, Accident, Other, No)
                - tragedy_reason: str
                - economic_loss: bool (¿Hubo pérdida económica?)
                - economic_loss_reason: str
                - youth_related: bool (¿Involucra jóvenes 18-24 o estudiantes?)
                - youth_reason: str
                - error: str (si hay error)
        """
        system_prompt = """Eres un experto en análisis de explotación económica digital de jóvenes en Ecuador.
Analiza artículos periodísticos ecuatorianos con criterio riguroso y contextualizado.
Devuelve SOLO el JSON solicitado, sin texto adicional."""

        # Adaptar prompt de Ganna al contexto ecuatoriano
        user_prompt = f"""Analiza este artículo periodístico ecuatoriano según 4 dimensiones independientes:

**Título:** {title}

**Contenido:** {content[:3000]}

---

**DIMENSIÓN 1 - RELEVANCIA:**
¿Es relevante al tema de explotación económica digital de jóvenes?

Temas relevantes:
- **Juegos online con compras**: Juegos móviles/PC con microtransacciones, loot boxes, gacha, adicción a juegos con compras in-app
- **Inversión fraudulenta**: Esquemas Ponzi, pirámides financieras, estafas con criptomonedas, trading falso, inversiones fraudulentas
- **Préstamos online/chulco digital**: Paylater, buy now pay later, crédito digital, préstamos informales (chulco, gota a gota), usura
- **Apuestas online**: Casinos digitales, apuestas deportivas online, juegos de azar por internet, ludopatía digital

Responde: true/false + razón breve

---

**DIMENSIÓN 2 - TIPO DE TRAGEDIA:**
¿Qué tipo de impacto negativo ocurrió en la historia?

Opciones:
- **Theft** (Robo): Robo de dinero, fraude, estafa
- **Debt** (Deuda): Endeudamiento, deudas acumuladas, problemas financieros
- **Scam** (Estafa): Estafa piramidal, esquema Ponzi, fraude de inversión
- **Violence** (Violencia): Agresión física, amenazas, extorsión
- **Suicide** (Suicidio): Suicidio o intento de suicidio
- **Depression** (Depresión): Depresión, ansiedad, problemas mentales
- **Murder** (Asesinato): Asesinato, homicidio
- **Accident** (Accidente): Accidente grave
- **Other** (Otro): Otro impacto negativo no listado
- **No**: No hay tragedia o impacto negativo en el artículo

Responde: categoría + razón breve

---

**DIMENSIÓN 3 - PÉRDIDA ECONÓMICA:**
¿El artículo menciona pérdida económica real y cuantificable?

Ejemplos válidos:
- "Perdió $5,000 dólares"
- "Deuda de $10,000"
- "Estafados por $50,000"
- "Gastó $2,000 en apuestas"

NO cuenta como pérdida económica:
- Menciones genéricas sin cifras
- Riesgos potenciales
- Preocupaciones económicas generales

Responde: true/false + razón breve (si true, menciona monto si está disponible)

---

**DIMENSIÓN 4 - RELACIONADO CON JÓVENES:**
¿El artículo involucra específicamente a jóvenes (18-24 años) o estudiantes universitarios?

Indicadores válidos:
- Mención explícita de edad 18-24
- "Estudiante universitario", "universitarios"
- "Jóvenes", "juventud" en contexto de víctimas/afectados
- Contexto claramente estudiantil

NO cuenta:
- Menciones genéricas de "personas"
- Adultos mayores de 25 sin contexto estudiantil
- Menores de 18 años

Responde: true/false + razón breve

---

**IMPORTANTE:**
- Analiza cada dimensión INDEPENDIENTEMENTE
- Sé riguroso: si no hay evidencia clara, responde false/No
- Contextualiza al Ecuador: "chulco" es préstamo informal, "estudiante" es universitario

Responde SOLO en formato JSON (sin markdown, sin comentarios):
{{
  "relevance": true/false,
  "relevance_reason": "razón breve (1-2 líneas)",
  "tragedy_impact": "Theft|Debt|Scam|Violence|Suicide|Depression|Murder|Accident|Other|No",
  "tragedy_reason": "razón breve (1-2 líneas)",
  "economic_loss": true/false,
  "economic_loss_reason": "razón breve con monto si está disponible",
  "youth_related": true/false,
  "youth_reason": "razón breve (1-2 líneas)"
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
            "max_tokens": 600,  # Suficiente para análisis estructurado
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
            content_result = result['choices'][0]['message']['content'].strip()

            # Limpiar markdown
            content_result = content_result.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            parsed = json.loads(content_result)

            # Validar campos requeridos
            required_fields = [
                'relevance', 'relevance_reason',
                'tragedy_impact', 'tragedy_reason',
                'economic_loss', 'economic_loss_reason',
                'youth_related', 'youth_reason'
            ]

            for field in required_fields:
                if field not in parsed:
                    return {
                        'success': False,
                        'error': f'Respuesta incompleta: falta campo {field}'
                    }

            return {
                'success': True,
                'relevance': parsed['relevance'],
                'relevance_reason': parsed['relevance_reason'],
                'tragedy_impact': parsed['tragedy_impact'],
                'tragedy_reason': parsed['tragedy_reason'],
                'economic_loss': parsed['economic_loss'],
                'economic_loss_reason': parsed['economic_loss_reason'],
                'youth_related': parsed['youth_related'],
                'youth_reason': parsed['youth_reason']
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
    analyzer = PerplexityMultidimAnalyzer()

    if analyzer.test_connection():
        print("\nProbando análisis multidimensional...")

        # Artículo de prueba
        test_title = "Estudiante pierde $5,000 en estafa piramidal de criptomonedas"
        test_content = """Un estudiante universitario de 22 años perdió $5,000 dólares
        en un esquema Ponzi de inversión en Bitcoin. El joven cayó en depresión
        tras perder sus ahorros."""

        result = analyzer.analyze_article(test_title, test_content)

        if result['success']:
            print(f"\n✓ Análisis exitoso:")
            print(f"  Relevance: {result['relevance']} - {result['relevance_reason']}")
            print(f"  Tragedy: {result['tragedy_impact']} - {result['tragedy_reason']}")
            print(f"  Economic Loss: {result['economic_loss']} - {result['economic_loss_reason']}")
            print(f"  Youth: {result['youth_related']} - {result['youth_reason']}")
        else:
            print(f"\n✗ Error: {result['error']}")
