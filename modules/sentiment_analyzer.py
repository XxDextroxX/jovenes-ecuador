"""
Módulo de Análisis de Sentimiento
Usa modelo multilingüe pre-entrenado
"""

from transformers import pipeline
import torch


class SentimentAnalyzer:
    """Analizador de sentimiento para textos en español"""

    def __init__(self):
        """Inicializa el modelo de sentimiento"""
        print("Cargando modelo de sentimiento...")

        # Usar modelo multilingüe optimizado
        # Este modelo clasifica en: negative, neutral, positive
        self.analyzer = pipeline(
            "sentiment-analysis",
            model="nlptown/bert-base-multilingual-uncased-sentiment",
            device=0 if torch.cuda.is_available() else -1
        )

        print("✓ Modelo de sentimiento cargado")

    def analyze(self, text: str) -> dict:
        """
        Analiza el sentimiento de un texto

        Args:
            text: Texto a analizar

        Returns:
            Dict con sentiment (positive/neutral/negative) y score (0-1)
        """
        if not text or len(text.strip()) == 0:
            return {
                'sentiment': 'neutral',
                'score': 0.5,
                'label': 'neutral'
            }

        try:
            # Truncar texto si es muy largo (modelo tiene límite de tokens)
            text_truncated = text[:512]

            # Analizar
            result = self.analyzer(text_truncated)[0]

            # El modelo devuelve estrellas (1-5)
            # Mapear a sentimiento
            label = result['label']
            score = result['score']

            if '1 star' in label or '2 stars' in label:
                sentiment = 'negative'
                sentiment_score = 0.0 + (score * 0.4)  # 0.0-0.4
            elif '3 stars' in label:
                sentiment = 'neutral'
                sentiment_score = 0.4 + (score * 0.2)  # 0.4-0.6
            else:  # 4 or 5 stars
                sentiment = 'positive'
                sentiment_score = 0.6 + (score * 0.4)  # 0.6-1.0

            return {
                'sentiment': sentiment,
                'score': sentiment_score,
                'label': label,
                'confidence': score
            }

        except Exception as e:
            print(f"Error analizando sentimiento: {e}")
            return {
                'sentiment': 'neutral',
                'score': 0.5,
                'label': 'error',
                'error': str(e)
            }

    def analyze_batch(self, texts: list) -> list:
        """
        Analiza múltiples textos en batch

        Args:
            texts: Lista de textos

        Returns:
            Lista de resultados
        """
        results = []

        for text in texts:
            result = self.analyze(text)
            results.append(result)

        return results


# Función helper para uso rápido
def analyze_sentiment(text: str) -> dict:
    """
    Función rápida para analizar sentimiento sin instanciar clase

    Args:
        text: Texto a analizar

    Returns:
        Dict con sentiment y score
    """
    analyzer = SentimentAnalyzer()
    return analyzer.analyze(text)


if __name__ == "__main__":
    # Test
    analyzer = SentimentAnalyzer()

    test_texts = [
        "Los jóvenes fueron víctimas de una terrible estafa piramidal",
        "La educación financiera es clave para prevenir estos problemas",
        "Miles de estudiantes perdieron todo su dinero en criptomonedas"
    ]

    print("\nPruebas de sentimiento:\n")
    for text in test_texts:
        result = analyzer.analyze(text)
        print(f"Texto: {text[:60]}...")
        print(f"Sentimiento: {result['sentiment']} ({result['score']:.2f})")
        print()
