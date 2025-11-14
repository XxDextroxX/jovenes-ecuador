"""
Módulo para búsqueda de URLs usando Google Custom Search API
Alternativa más confiable y económica a Perplexity para ciertos dominios
"""

import os
import requests
from typing import List, Dict, Optional
from datetime import datetime


class GoogleSearcher:
    """Cliente para realizar búsquedas con Google Custom Search API"""

    def __init__(self, api_key: Optional[str] = None, search_engine_id: Optional[str] = None):
        """
        Inicializa el cliente de Google Custom Search

        Args:
            api_key: API key de Google Cloud. Si no se proporciona, se busca en variable de entorno
            search_engine_id: ID del motor de búsqueda personalizado
        """
        self.api_key = api_key or os.getenv('GOOGLE_API_KEY')
        self.search_engine_id = search_engine_id or os.getenv('GOOGLE_SEARCH_ENGINE_ID')

        if not self.api_key:
            raise ValueError("API key de Google no proporcionada. Define GOOGLE_API_KEY en .env")

        if not self.search_engine_id:
            raise ValueError("Search Engine ID no proporcionado. Define GOOGLE_SEARCH_ENGINE_ID en .env")

        self.base_url = "https://www.googleapis.com/customsearch/v1"

    def search_news_urls(
        self,
        query: str,
        newspaper_domain: str,
        max_results: int = 10,
        date_range: Optional[str] = None,
        validate_urls: bool = False
    ) -> Dict:
        """
        Busca URLs de noticias usando Google Custom Search API

        Args:
            query: Consulta de búsqueda (ej: "jóvenes criptomoneda")
            newspaper_domain: Dominio del periódico (ej: "elcomercio.com")
            max_results: Número máximo de resultados (máx 10 por request)
            date_range: Rango de fechas (opcional, ej: "2023-2024")
            validate_urls: Si True, valida que las URLs existan (HTTP 200)

        Returns:
            Dict con resultados de la búsqueda
        """
        # Construir query con site: operator
        search_query = f"site:{newspaper_domain} {query}"

        # Agregar filtro temporal si se especifica
        date_restrict = None
        if date_range:
            # Convertir "2023-2024" a formato de Google (ej: "d365" para último año)
            try:
                start_year, end_year = date_range.split('-')
                # Calcular años hacia atrás desde hoy
                current_year = datetime.now().year
                years_back = current_year - int(start_year)
                if years_back > 0:
                    date_restrict = f"y{years_back}"  # y1, y2, y3, etc
            except:
                pass

        all_urls = []
        all_items = []

        # Google permite máximo 10 resultados por request
        # Para obtener más, hacer múltiples requests con start_index
        num_requests = (max_results + 9) // 10  # Redondear hacia arriba

        for i in range(num_requests):
            start_index = i * 10 + 1

            params = {
                'key': self.api_key,
                'cx': self.search_engine_id,
                'q': search_query,
                'num': min(10, max_results - len(all_urls)),
                'start': start_index,
            }

            if date_restrict:
                params['dateRestrict'] = date_restrict

            try:
                print(f"🔍 Buscando con Google: {query} (página {i+1})")

                response = requests.get(
                    self.base_url,
                    params=params,
                    timeout=10
                )
                response.raise_for_status()

                result = response.json()

                # Extraer URLs de los resultados
                if 'items' in result:
                    for item in result['items']:
                        url = item.get('link')
                        if url and newspaper_domain in url:
                            all_urls.append(url)
                            all_items.append({
                                'url': url,
                                'title': item.get('title', ''),
                                'snippet': item.get('snippet', ''),
                                'description': item.get('snippet', ''),  # Alias para compatibilidad
                                'pagemap': item.get('pagemap', {})
                            })

                # Si no hay más resultados, salir
                if 'items' not in result or len(result['items']) < 10:
                    break

            except requests.exceptions.RequestException as e:
                print(f"⚠️ Error en búsqueda de Google: {str(e)[:100]}")
                break

        # Remover duplicados
        unique_urls = list(dict.fromkeys(all_urls))

        # Validar URLs si se solicita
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
            'items': all_items,
            'timestamp': datetime.now().isoformat(),
            'validated': validate_urls,
            'source': 'google'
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

    def test_connection(self) -> bool:
        """
        Prueba la conexión con Google Custom Search API

        Returns:
            True si la conexión es exitosa
        """
        try:
            params = {
                'key': self.api_key,
                'cx': self.search_engine_id,
                'q': 'test',
                'num': 1
            }

            response = requests.get(
                self.base_url,
                params=params,
                timeout=10
            )
            response.raise_for_status()

            print("✓ Conexión con Google Custom Search API exitosa")
            return True

        except Exception as e:
            print(f"✗ Error conectando con Google API: {e}")
            return False


if __name__ == "__main__":
    # Test básico
    try:
        searcher = GoogleSearcher()

        if searcher.test_connection():
            print("\nProbando búsqueda de ejemplo...")
            result = searcher.search_news_urls(
                query="jóvenes criptomoneda",
                newspaper_domain="elcomercio.com",
                max_results=5
            )

            print(f"\nResultados: {result['count']} URLs encontradas")
            for item in result.get('items', []):
                print(f"  - {item['title']}")
                print(f"    {item['url']}")
    except ValueError as e:
        print(f"⚠️ {e}")
        print("\nPara usar Google Search, configura en .env:")
        print("GOOGLE_API_KEY=tu_api_key")
        print("GOOGLE_SEARCH_ENGINE_ID=tu_search_engine_id")
