"""
Módulo de clasificación usando OpenAI GPT-4o-mini.

Reemplazo más económico de Perplexity para clasificación de artículos.
Mantiene la misma interfaz que PerplexityExtractor pero usa OpenAI.

Costo: ~$0.15 por 1M tokens (vs $1-3/1M de Perplexity)
"""

import os
import json
import requests
from typing import Dict, Optional
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class OpenAIClassifier:
    """Clasificador de artículos usando OpenAI GPT-4o-mini"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: OpenAI API key (opcional, lee de .env)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError(
                "OPENAI_API_KEY no encontrada. "
                "Agrega OPENAI_API_KEY=tu_api_key al archivo .env"
            )

        self.client = OpenAI(api_key=self.api_key)
        self.model = "gpt-4o-mini"  # Modelo económico y rápido

    def classify_exploitation(self, title: str, content: str, timeout: int = 30) -> Dict:
        """
        Clasifica un artículo por tipo de explotación económica digital.

        Args:
            title: Título del artículo
            content: Contenido completo del artículo
            timeout: Timeout en segundos

        Returns:
            Dict con:
                - success: bool
                - exploitation_type: str (investment_fraud, online_loan, gambling, none)
                - confidence: float (0-1)
                - justification: str
                - keywords: list
                - error: str (si hay error)
        """
        system_prompt = """Eres un experto en análisis de explotación económica digital en Ecuador.
Clasifica artículos periodísticos ecuatorianos en una de estas categorías:

- **investment_fraud**: Esquemas Ponzi, pirámides financieras, estafas con criptomonedas, inversiones fraudulentas
- **online_loan**: Préstamos online, chulco digital, paylater, usura, préstamos informales
- **gambling**: Casinos online, apuestas deportivas, juegos de azar por internet
- **none**: No es relevante a explotación económica digital

Devuelve SOLO el JSON solicitado, sin markdown ni texto adicional."""

        user_prompt = f"""Clasifica este artículo periodístico ecuatoriano:

**Título:** {title}

**Contenido:** {content[:4000]}

---

Analiza y devuelve un JSON con:
- exploitation_type: una de (investment_fraud, online_loan, gambling, none)
- confidence: nivel de confianza 0.0-1.0
- justification: explicación breve (2-3 líneas)
- keywords: lista de palabras clave encontradas

Formato JSON:
{{
  "exploitation_type": "tipo",
  "confidence": 0.95,
  "justification": "razón breve",
  "keywords": ["palabra1", "palabra2"]
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,  # Determinístico
                max_tokens=500,
                timeout=timeout
            )

            content_result = response.choices[0].message.content.strip()

            # Limpiar markdown si viene
            content_result = content_result.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            parsed = json.loads(content_result)

            # Validar campos requeridos
            required_fields = ['exploitation_type', 'confidence', 'justification', 'keywords']
            for field in required_fields:
                if field not in parsed:
                    return {
                        'success': False,
                        'error': f'Respuesta incompleta: falta campo {field}'
                    }

            # Validar tipo
            valid_types = ['investment_fraud', 'online_loan', 'gambling', 'none']
            if parsed['exploitation_type'] not in valid_types:
                return {
                    'success': False,
                    'error': f'Tipo inválido: {parsed["exploitation_type"]}'
                }

            return {
                'success': True,
                'exploitation_type': parsed['exploitation_type'],
                'confidence': float(parsed['confidence']),
                'justification': parsed['justification'],
                'keywords': parsed.get('keywords', [])
            }

        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Error al parsear JSON: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error de API: {str(e)[:100]}'
            }

    def analyze_multidimensional(self, title: str, content: str, timeout: int = 30) -> Dict:
        """
        Análisis multidimensional usando OpenAI (reemplazo de Perplexity).

        Args:
            title: Título del artículo
            content: Contenido completo
            timeout: Timeout en segundos

        Returns:
            Dict con análisis de 4 dimensiones
        """
        system_prompt = """Eres un experto en análisis de explotación económica digital de jóvenes en Ecuador.
Analiza artículos con criterio riguroso y contextualizado.
Devuelve SOLO el JSON solicitado, sin texto adicional."""

        user_prompt = f"""Analiza este artículo ecuatoriano según 4 dimensiones:

**Título:** {title}

**Contenido:** {content[:3000]}

---

**DIMENSIÓN 1 - RELEVANCIA:**
¿Es relevante al tema de explotación económica digital de jóvenes?
Temas: juegos con compras, inversión fraudulenta, préstamos online/chulco, apuestas online
Responde: true/false + razón breve

**DIMENSIÓN 2 - TIPO DE TRAGEDIA:**
¿Qué impacto negativo ocurrió?
Opciones: Theft, Debt, Scam, Violence, Suicide, Depression, Murder, Accident, Other, No
Responde: categoría + razón breve

**DIMENSIÓN 3 - PÉRDIDA ECONÓMICA:**
¿Menciona pérdida económica real y cuantificable?
Ejemplos válidos: "Perdió $5,000", "Deuda de $10,000"
Responde: true/false + razón breve (incluir monto si hay)

**DIMENSIÓN 4 - RELACIONADO CON JÓVENES:**
¿Involucra jóvenes (18-24 años) o estudiantes universitarios?
Indicadores: edad 18-24, "estudiante universitario", "jóvenes", contexto estudiantil
Responde: true/false + razón breve

Responde SOLO en JSON:
{{
  "relevance": true/false,
  "relevance_reason": "razón breve",
  "tragedy_impact": "Theft|Debt|Scam|Violence|Suicide|Depression|Murder|Accident|Other|No",
  "tragedy_reason": "razón breve",
  "economic_loss": true/false,
  "economic_loss_reason": "razón breve con monto si hay",
  "youth_related": true/false,
  "youth_reason": "razón breve"
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,
                max_tokens=600,
                timeout=timeout
            )

            content_result = response.choices[0].message.content.strip()
            content_result = content_result.replace('```json', '').replace('```', '').strip()

            parsed = json.loads(content_result)

            # Validar campos
            required = [
                'relevance', 'relevance_reason',
                'tragedy_impact', 'tragedy_reason',
                'economic_loss', 'economic_loss_reason',
                'youth_related', 'youth_reason'
            ]

            for field in required:
                if field not in parsed:
                    return {'success': False, 'error': f'Falta campo {field}'}

            return {
                'success': True,
                **parsed
            }

        except json.JSONDecodeError as e:
            return {'success': False, 'error': f'Error JSON: {str(e)[:100]}'}
        except Exception as e:
            return {'success': False, 'error': f'Error: {str(e)[:100]}'}

    def test_connection(self) -> bool:
        """Prueba la conexión con OpenAI API"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=10,
                timeout=10
            )

            print("✓ Conexión con OpenAI API exitosa")
            print(f"  Modelo: {self.model}")
            return True

        except Exception as e:
            print(f"✗ Error conectando con OpenAI: {e}")
            return False


if __name__ == "__main__":
    # Test básico
    classifier = OpenAIClassifier()

    if classifier.test_connection():
        print("\nProbando clasificación...")

        test_title = "Estudiante pierde $5,000 en estafa piramidal"
        test_content = """Un estudiante universitario de 22 años perdió $5,000 dólares
        en un esquema Ponzi de inversión en Bitcoin. El joven cayó en depresión."""

        result = classifier.classify_exploitation(test_title, test_content)

        if result['success']:
            print(f"\n✓ Clasificación exitosa:")
            print(f"  Tipo: {result['exploitation_type']}")
            print(f"  Confianza: {result['confidence']}")
            print(f"  Justificación: {result['justification']}")
            print(f"  Keywords: {result['keywords']}")
        else:
            print(f"\n✗ Error: {result['error']}")

        # Test multidimensional
        print("\nProbando análisis multidimensional...")
        result_multi = classifier.analyze_multidimensional(test_title, test_content)

        if result_multi['success']:
            print(f"\n✓ Análisis multidimensional exitoso:")
            print(f"  Relevancia: {result_multi['relevance']}")
            print(f"  Tragedia: {result_multi['tragedy_impact']}")
            print(f"  Pérdida económica: {result_multi['economic_loss']}")
            print(f"  Jóvenes: {result_multi['youth_related']}")
        else:
            print(f"\n✗ Error: {result_multi['error']}")
