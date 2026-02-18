"""
Módulo para etiquetar exploitation usando OpenRouter
Soporta múltiples modelos gratuitos simultáneamente
"""

import os
import json
import requests
from typing import Dict, Optional, List
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class OpenRouterExtractor:
    """Etiqueta exploitation usando modelos de OpenRouter"""

    # Modelos gratuitos disponibles
    FREE_MODELS = {
        'xiaomi': 'xiaomi/mimo-v2-flash:free',
        'nvidia': 'nvidia/nemotron-3-nano-30b-a3b:free',
        'mistral': 'mistralai/devstral-2512:free'  # Mistral es más rápido que DeepSeek
    }

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: API key de OpenRouter
        """
        self.api_key = api_key or os.getenv('OPENROUTER_API_KEY')
        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY no encontrada. "
                "Agrega OPENROUTER_API_KEY=tu_api_key al archivo .env"
            )

        self.base_url = "https://openrouter.ai/api/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/jovenes-ecuador",
            "X-Title": "Jovenes Ecuador Analysis"
        }

    def _generate(
        self,
        prompt: str,
        system_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 500
    ) -> str:
        """
        Genera respuesta usando OpenRouter

        Args:
            prompt: Prompt del usuario
            system_prompt: Prompt del sistema
            model: Modelo a usar
            temperature: Temperatura (0.0 = determinístico)
            max_tokens: Máximo de tokens

        Returns:
            Respuesta del modelo
        """
        try:
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": temperature,
                "max_tokens": max_tokens
            }

            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=90  # Aumentado a 90s para modelos lentos
            )
            response.raise_for_status()

            result = response.json()

            # Verificar que haya contenido en la respuesta
            if 'choices' not in result or len(result['choices']) == 0:
                raise Exception(f"Respuesta sin choices: {result}")

            content = result['choices'][0].get('message', {}).get('content', '')

            if not content:
                raise Exception(f"Respuesta vacía del modelo")

            return content

        except requests.exceptions.Timeout:
            raise Exception(f"Timeout del modelo {model} (90s)")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error en OpenRouter API: {str(e)}")

    def analyze_exploitation(
        self,
        title: str,
        content: str,
        model_name: str = 'xiaomi'
    ) -> Dict:
        """
        Analiza el tipo de explotación digital del artículo

        Args:
            title: Título del artículo
            content: Contenido del artículo
            model_name: Nombre del modelo ('xiaomi', 'nvidia', 'allen')

        Returns:
            Dict con tipo, confianza y justificación
        """
        if model_name not in self.FREE_MODELS:
            return {
                'success': False,
                'error': f'Modelo {model_name} no válido. Use: {list(self.FREE_MODELS.keys())}'
            }

        model = self.FREE_MODELS[model_name]

        system_prompt = """Eres un experto en análisis de explotación económica digital de jóvenes.
Identifica si el artículo trata sobre algún tipo de explotación digital.

CRITICAL: Responde SOLO con un objeto JSON válido. NO agregues explicaciones, NO uses markdown, NO agregues texto antes o después del JSON.
Tu respuesta DEBE empezar con { y terminar con }."""

        user_prompt = f"""Analiza el siguiente artículo y determina el TIPO DE EXPLOTACIÓN DIGITAL:

**Título:** {title}

**Contenido (primeros 2000 caracteres):**
{content[:2000]}

**Tipo de Explotación Digital**: Identifica si trata sobre explotación económica digital de jóvenes:

Opciones:
- "online_loan": Préstamos online, paylater, crédito digital, buy now pay later, deuda de consumo digital, chulco
- "gambling": Apuestas online, casinos digitales, juegos de azar por internet, apuestas deportivas
- "investment_fraud": Fraude de inversión, esquemas Ponzi, estafas con criptomonedas, inversiones fraudulentas, pirámides
- "in_game_purchase": Compras dentro de juegos, microtransacciones, loot boxes, adicción a juegos con compras
- "multiple": El artículo trata de varios tipos de explotación simultáneamente
- "none": No trata sobre explotación digital económica de jóvenes

**IMPORTANTE:**
- Confianza (0.0 a 1.0): Qué tan seguro estás de la clasificación
- 1.0 = Muy seguro (menciona explícitamente el tipo)
- 0.7-0.9 = Seguro (contexto claro)
- 0.4-0.6 = Moderado (indicios pero no explícito)
- 0.0-0.3 = Poco seguro (muy ambiguo)

CRITICAL: Tu respuesta DEBE ser SOLO este JSON (sin ```json, sin texto adicional, sin explicaciones):
{{
  "tipo": "online_loan",
  "confianza": 0.85,
  "justificacion": "Breve explicación",
  "keywords": ["palabra1", "palabra2"]
}}

Valores válidos para "tipo": online_loan, gambling, investment_fraud, in_game_purchase, multiple, none
Responde AHORA con SOLO el JSON:"""

        try:
            response = self._generate(
                user_prompt,
                system_prompt,
                model,
                temperature=0.0,
                max_tokens=500
            )

            # Verificar que la respuesta no esté vacía
            if not response or len(response.strip()) == 0:
                return {
                    'success': False,
                    'error': f'Respuesta vacía del modelo {model_name}',
                    'model': model_name
                }

            # Limpiar markdown y texto extra de manera más agresiva
            clean_response = response.strip()

            # Remover bloques de código markdown
            clean_response = clean_response.replace('```json', '').replace('```', '')

            # Buscar el JSON entre llaves si hay texto extra
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', clean_response, re.DOTALL)
            if json_match:
                clean_response = json_match.group(0)
            else:
                # Si no encontró JSON con llaves, intentar extraer manualmente
                return {
                    'success': False,
                    'error': 'No se encontró JSON válido en la respuesta',
                    'model': model_name,
                    'raw_response': response[:500]
                }

            clean_response = clean_response.strip()

            # Parsear JSON
            parsed = json.loads(clean_response)

            # Validar tipo
            tipo = parsed.get('tipo', '').lower()
            valid_types = ['online_loan', 'gambling', 'investment_fraud', 'in_game_purchase', 'multiple', 'none']

            if tipo not in valid_types:
                return {
                    'success': False,
                    'error': f'Tipo inválido: {tipo}',
                    'model': model_name
                }

            # Validar confianza
            confianza = float(parsed.get('confianza', 0.5))
            if not 0.0 <= confianza <= 1.0:
                confianza = 0.5

            return {
                'success': True,
                'model': model_name,
                'exploitation_type': tipo,
                'confidence': round(confianza, 2),
                'justification': parsed.get('justificacion', ''),
                'keywords': parsed.get('keywords', [])
            }

        except json.JSONDecodeError as e:
            # Intentar extraer información manualmente como fallback
            try:
                import re
                tipo_match = re.search(r'"tipo"\s*:\s*"([^"]+)"', response)
                conf_match = re.search(r'"confianza"\s*:\s*([\d.]+)', response)
                just_match = re.search(r'"justificacion"\s*:\s*"([^"]+)"', response)

                if tipo_match:
                    return {
                        'success': True,
                        'model': model_name,
                        'exploitation_type': tipo_match.group(1),
                        'confidence': float(conf_match.group(1)) if conf_match else 0.5,
                        'justification': just_match.group(1) if just_match else 'Extracción manual',
                        'keywords': []
                    }
            except:
                pass

            return {
                'success': False,
                'error': f'Error al parsear JSON: {str(e)}',
                'model': model_name,
                'raw_response': response[:300] if 'response' in locals() else ''
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error: {str(e)}',
                'model': model_name
            }

    def analyze_with_all_models(
        self,
        title: str,
        content: str
    ) -> Dict[str, Dict]:
        """
        Analiza con los 3 modelos gratuitos simultáneamente

        Args:
            title: Título del artículo
            content: Contenido del artículo

        Returns:
            Dict con resultados de cada modelo
        """
        results = {}

        for model_name in self.FREE_MODELS.keys():
            print(f"🤖 Analizando con {model_name}...")
            result = self.analyze_exploitation(title, content, model_name)
            results[model_name] = result

        return results

    def test_connection(self) -> bool:
        """
        Prueba la conexión con OpenRouter

        Returns:
            True si la conexión es exitosa
        """
        try:
            # Usar el modelo más pequeño para test
            response = self._generate(
                "test",
                "Responde 'ok'",
                self.FREE_MODELS['xiaomi'],
                max_tokens=10
            )

            print("✓ Conexión con OpenRouter exitosa")
            return True

        except Exception as e:
            print(f"✗ Error conectando con OpenRouter: {e}")
            return False


if __name__ == "__main__":
    # Test básico
    print("🧪 Probando conexión con OpenRouter...")
    extractor = OpenRouterExtractor()

    if extractor.test_connection():
        print("\n🧪 Probando análisis de exploitation...")

        test_title = "Jóvenes ecuatorianos caen en redes de préstamos informales"
        test_content = """
        Los jóvenes entre 18 y 24 años son las principales víctimas de los préstamos informales
        conocidos como 'chulco' en Ecuador. Estos préstamos tienen tasas de interés que pueden
        llegar hasta el 300% anual. Los jóvenes, sin acceso a crédito formal, recurren a estos
        prestamistas que operan principalmente por WhatsApp y redes sociales.
        """

        # Test con un modelo
        print("\n📊 Test con Xiaomi MiMo:")
        result = extractor.analyze_exploitation(test_title, test_content, 'xiaomi')

        if result['success']:
            print(f"  ✓ Tipo: {result['exploitation_type']}")
            print(f"  ✓ Confianza: {result['confidence']}")
            print(f"  ✓ Justificación: {result['justification']}")
        else:
            print(f"  ✗ Error: {result['error']}")

        # Test con todos los modelos
        print("\n📊 Test con TODOS los modelos:")
        all_results = extractor.analyze_with_all_models(test_title, test_content)

        for model_name, result in all_results.items():
            if result['success']:
                print(f"\n  🤖 {model_name.upper()}:")
                print(f"    Tipo: {result['exploitation_type']}")
                print(f"    Confianza: {result['confidence']}")
            else:
                print(f"\n  ✗ {model_name.upper()}: {result['error']}")
