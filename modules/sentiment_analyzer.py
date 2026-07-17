"""
Módulo de Análisis de Sentimientos

Usa OpenAI GPT-4o-mini para analizar el sentimiento de artículos.
Clasifica en: positive, negative, neutral con score de confianza.
"""

import os
from typing import Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


class SentimentAnalyzer:
    def __init__(self, api_key: Optional[str] = None):
        """
        Inicializa el analizador de sentimientos

        Args:
            api_key: OpenAI API key (opcional, usa .env si no se provee)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')

        if not self.api_key:
            raise ValueError("OpenAI API key no configurada")

        self.client = OpenAI(api_key=self.api_key)
        self.model = "gpt-4o-mini"

    def analyze_sentiment(self, title: str, content: str, timeout: int = 30) -> Dict:
        """
        Analiza el sentimiento de un artículo

        Args:
            title: Título del artículo
            content: Contenido completo
            timeout: Timeout en segundos

        Returns:
            {
                'success': bool,
                'sentiment': str,  # 'positive', 'negative', 'neutral'
                'score': float,    # 0.0 - 1.0
                'reasoning': str,
                'error': str (opcional)
            }
        """
        try:
            # Limitar contenido para no exceder tokens
            max_content_length = 3000
            content_trimmed = content[:max_content_length] if len(content) > max_content_length else content

            prompt = f"""Analiza el sentimiento del siguiente artículo de noticias.

**Título:** {title}

**Contenido:** {content_trimmed}

**Instrucciones:**
1. Determina si el tono general es POSITIVO, NEGATIVO o NEUTRAL
2. Asigna un score de confianza (0.0 a 1.0)
3. Explica brevemente tu razonamiento

**Criterios:**
- POSITIVO: Enfoque esperanzador, soluciones, logros, resultados favorables
- NEGATIVO: Enfoque en problemas, víctimas, pérdidas, consecuencias negativas
- NEUTRAL: Objetivo, informativo, sin carga emocional clara

**Responde EXACTAMENTE en este formato JSON:**
{{
  "sentiment": "positive|negative|neutral",
  "score": 0.85,
  "reasoning": "Breve explicación aquí"
}}"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un experto analista de sentimientos en noticias. Respondes siempre en formato JSON válido."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.0,
                max_tokens=200,
                timeout=timeout,
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content.strip()

            # Parsear JSON
            import json
            result = json.loads(result_text)

            # Validar respuesta
            sentiment = result.get('sentiment', '').lower()
            if sentiment not in ['positive', 'negative', 'neutral']:
                return {
                    'success': False,
                    'error': f"Sentimiento inválido: {sentiment}"
                }

            score = float(result.get('score', 0.0))
            if not (0.0 <= score <= 1.0):
                score = max(0.0, min(1.0, score))

            return {
                'success': True,
                'sentiment': sentiment,
                'score': score,
                'reasoning': result.get('reasoning', '')
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def analyze_batch(self, articles: list, progress_callback=None) -> list:
        """
        Analiza múltiples artículos

        Args:
            articles: Lista de dicts con 'id', 'title', 'content'
            progress_callback: Función opcional para reportar progreso

        Returns:
            Lista de resultados con 'id' y análisis
        """
        results = []

        for i, article in enumerate(articles):
            if progress_callback:
                progress_callback(i + 1, len(articles))

            result = self.analyze_sentiment(
                title=article.get('title', ''),
                content=article.get('content', '')
            )

            results.append({
                'id': article.get('id'),
                **result
            })

        return results


# Test
if __name__ == "__main__":
    analyzer = SentimentAnalyzer()

    # Test simple
    result = analyzer.analyze_sentiment(
        title="Joven ecuatoriano crea startup exitosa",
        content="Un estudiante de 22 años desarrolló una aplicación que ayuda a pequeños comerciantes..."
    )

    print("✅ Test de análisis de sentimientos:")
    print(f"  Sentimiento: {result.get('sentiment')}")
    print(f"  Score: {result.get('score')}")
    print(f"  Razonamiento: {result.get('reasoning')}")
