"""
Módulo para integración con Perplexity API
Permite buscar URLs de noticias relacionadas con keywords específicas
"""

import os
import requests
import json
from typing import List, Dict, Optional
from datetime import datetime


class PerplexitySearcher:
    """Cliente para realizar búsquedas con Perplexity API"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Inicializa el cliente de Perplexity

        Args:
            api_key: API key de Perplexity. Si no se proporciona, se busca en variable de entorno
        """
        self.api_key = api_key or os.getenv('PERPLEXITY_API_KEY')
        if not self.api_key:
            raise ValueError("API key de Perplexity no proporcionada. Define PERPLEXITY_API_KEY en .env")

        self.base_url = "https://api.perplexity.ai"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def search_news_urls(
        self,
        query: str,
        newspaper_domain: str,
        max_results: int = 10,
        date_range: Optional[str] = None
    ) -> Dict:
        """
        Busca URLs de noticias usando Perplexity API

        Args:
            query: Consulta de búsqueda (ej: "jóvenes criptomoneda")
            newspaper_domain: Dominio del periódico (ej: "elcomercio.com")
            max_results: Número máximo de resultados
            date_range: Rango de fechas (opcional, ej: "2023-2024")

        Returns:
            Dict con resultados de la búsqueda
        """
        # Construir query con site: operator
        search_query = f"site:{newspaper_domain} {query}"
        if date_range:
            search_query += f" {date_range}"

        # Preparar payload para Perplexity API
        payload = {
            "model": "sonar",
            "messages": [
                {
                    "role": "system",
                    "content": "You are a helpful assistant that finds news article URLs. Return only URLs, one per line."
                },
                {
                    "role": "user",
                    "content": f"Find {max_results} news article URLs from {newspaper_domain} about: {query}"
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.2
        }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()

            result = response.json()

            # Extraer URLs del contenido de la respuesta
            urls = []
            if 'citations' in result:
                urls = result['citations']

            # Extraer URLs del contenido del mensaje
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0].get('message', {}).get('content', '')
                # Buscar URLs en el contenido
                import re
                found_urls = re.findall(r'https?://[^\s\)]+', content)
                urls.extend(found_urls)

            # Filtrar solo URLs del dominio especificado
            filtered_urls = []
            for url in urls:
                if newspaper_domain in url:
                    filtered_urls.append(url)

            # Remover duplicados
            urls = list(set(filtered_urls))

            return {
                'success': True,
                'query': search_query,
                'urls': urls,
                'count': len(urls),
                'raw_response': result,
                'timestamp': datetime.now().isoformat()
            }

        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'query': search_query,
                'urls': [],
                'count': 0,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def batch_search(
        self,
        queries: List[str],
        newspaper_domain: str,
        max_results_per_query: int = 10
    ) -> List[Dict]:
        """
        Realiza múltiples búsquedas en batch

        Args:
            queries: Lista de consultas
            newspaper_domain: Dominio del periódico
            max_results_per_query: Resultados máximos por query

        Returns:
            Lista de diccionarios con resultados
        """
        results = []

        for query in queries:
            print(f"Buscando: {query} en {newspaper_domain}")
            result = self.search_news_urls(
                query=query,
                newspaper_domain=newspaper_domain,
                max_results=max_results_per_query
            )
            results.append(result)

            # Pausa entre requests para evitar rate limiting
            import time
            time.sleep(1)

        return results

    def extract_urls_from_response(self, response: Dict) -> List[str]:
        """
        Extrae URLs limpias de la respuesta de Perplexity

        Args:
            response: Respuesta de la API

        Returns:
            Lista de URLs
        """
        urls = []

        if response.get('success') and 'urls' in response:
            urls = response['urls']

        # Filtrar URLs válidas
        valid_urls = []
        for url in urls:
            if isinstance(url, str) and url.startswith('http'):
                valid_urls.append(url)

        return valid_urls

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
    searcher = PerplexitySearcher()

    if searcher.test_connection():
        print("\nProbando búsqueda de ejemplo...")
        result = searcher.search_news_urls(
            query="jóvenes criptomoneda",
            newspaper_domain="elcomercio.com",
            max_results=5
        )

        print(f"\nResultados: {result['count']} URLs encontradas")
        for url in result.get('urls', []):
            print(f"  - {url}")
