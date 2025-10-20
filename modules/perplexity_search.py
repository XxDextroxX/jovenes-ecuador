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
        date_range: Optional[str] = None,
        validate_urls: bool = True
    ) -> Dict:
        """
        Busca URLs de noticias usando Perplexity API

        Args:
            query: Consulta de búsqueda (ej: "jóvenes criptomoneda")
            newspaper_domain: Dominio del periódico (ej: "elcomercio.com")
            max_results: Número máximo de resultados
            date_range: Rango de fechas (opcional, ej: "2023-2024")
            validate_urls: Si True, valida que las URLs existan (HTTP 200)

        Returns:
            Dict con resultados de la búsqueda
        """
        # Construir query con site: operator
        search_query = f"site:{newspaper_domain} {query}"
        if date_range:
            search_query += f" {date_range}"

        # Preparar payload para Perplexity API
        # Usar modelo sonar-pro para búsqueda en tiempo real
        # System prompt enfocado en devolver solo URLs REALES con citations
        system_prompt = """You are a precise web search assistant. Your task is to find REAL, EXISTING article URLs from specified news websites.
CRITICAL: Return ONLY URLs that you found through web search. DO NOT generate or invent URLs.
Use the citations from your web search results."""

        # User prompt directo pidiendo búsqueda web real
        date_filter = ""
        if date_range:
            date_filter = f" published between {date_range}"

        user_prompt = f"""Search the web for {max_results} real article URLs from {newspaper_domain} about: {query}{date_filter}

Requirements:
- Return ONLY URLs that actually exist on {newspaper_domain}
- Focus on articles about social/economic issues affecting young people in Ecuador
- List the URLs you found, one per line
- Include the citations/sources from your web search

DO NOT generate hypothetical URLs. Only return URLs from actual web search results."""

        # Usar solo modelo "sonar" (más económico)
        # sonar-pro consume 5x más créditos y tiene problemas con ciertos sitios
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
            "max_tokens": 1000,  # Reducido de 2000 para ahorrar créditos
            "temperature": 0.0,  # Temperatura 0 para respuestas determinísticas
            "return_citations": True,  # Solicitar citations explícitamente
        }

        # Agregar search_recency_filter si no hay date_range
        if not date_range:
            payload["search_recency_filter"] = "month"

        try:
            print(f"🔍 Buscando con Perplexity (modelo: sonar)")

            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()

            result = response.json()
            print(f"✅ Búsqueda exitosa")

        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            print(f"⚠️ Error en búsqueda: {error_msg[:100]}")

            return {
                'success': False,
                'query': search_query,
                'urls': [],
                'count': 0,
                'error': f"Error en búsqueda: {error_msg}",
                'timestamp': datetime.now().isoformat()
            }

        # Extraer URLs del contenido de la respuesta
        urls = []

        # Priorizar citations (estas son URLs verificadas)
        if 'citations' in result:
            urls.extend(result['citations'])

        # Extraer URLs del contenido del mensaje como backup
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0].get('message', {}).get('content', '')
            # Buscar URLs en el contenido
            import re
            found_urls = re.findall(r'https?://[^\s\)\]\>,]+', content)
            urls.extend(found_urls)

        # Filtrar solo URLs del dominio especificado
        filtered_urls = []
        for url in urls:
            if newspaper_domain in url:
                # Limpiar URL (remover puntuación final)
                cleaned_url = url.rstrip('.,;:')
                filtered_urls.append(cleaned_url)

        # Remover duplicados manteniendo el orden
        seen = set()
        unique_urls = []
        for url in filtered_urls:
            if url not in seen:
                seen.add(url)
                unique_urls.append(url)

        # Validar que las URLs existan realmente
        validated_urls = []
        if validate_urls and unique_urls:
            print(f"🔍 Validando {len(unique_urls)} URLs encontradas...")
            validated_urls = self._validate_urls(unique_urls)
            print(f"✅ {len(validated_urls)} URLs válidas de {len(unique_urls)} encontradas")
        else:
            validated_urls = unique_urls

        return {
            'success': True,
            'query': search_query,
            'urls': validated_urls,
            'count': len(validated_urls),
            'raw_response': result,
            'timestamp': datetime.now().isoformat(),
            'validated': validate_urls
        }

    def _validate_urls(self, urls: List[str], timeout: int = 5) -> List[str]:
        """
        Valida que las URLs existan haciendo requests HTTP

        Args:
            urls: Lista de URLs a validar
            timeout: Timeout en segundos para cada request

        Returns:
            Lista de URLs que retornan 200 OK
        """
        validated = []

        for url in urls:
            try:
                # Hacer HEAD request para verificar sin descargar contenido
                response = requests.head(
                    url,
                    timeout=timeout,
                    allow_redirects=True,
                    headers={'User-Agent': 'Mozilla/5.0 (compatible; NewsBot/1.0)'}
                )

                # Aceptar códigos 200-299
                if 200 <= response.status_code < 300:
                    validated.append(url)
                    print(f"  ✓ {url} ({response.status_code})")
                else:
                    print(f"  ✗ {url} ({response.status_code})")

            except requests.exceptions.RequestException as e:
                print(f"  ✗ {url} (Error: {str(e)[:50]})")
                continue

        return validated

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
