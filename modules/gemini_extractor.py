"""
Módulo para extraer contenido de artículos usando Google Gemini
Reemplaza web scraping tradicional con capacidad de Gemini para leer URLs
"""

import os
import json
from typing import Dict, Optional
from datetime import datetime
from dotenv import load_dotenv
import psycopg2

load_dotenv()

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class GeminiExtractor:
    """Extrae contenido de artículos usando Gemini"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: API key de Gemini (opcional, lee de .env)
        """
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai no está instalado")

        if not api_key:
            api_key = os.getenv('GEMINI_API_KEY')

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY no encontrada. "
                "Agrega GEMINI_API_KEY=tu_api_key al archivo .env"
            )

        genai.configure(api_key=api_key)
        # gemini-2.0-flash fue retirado por Google (sept. 2026); se usa el alias
        # "gemini-flash-latest" para no volver a hardcodear una versión que expire.
        self.model = genai.GenerativeModel(os.getenv('GEMINI_MODEL', 'gemini-flash-latest'))

    def extract_article_content(self, url: str, timeout: int = 30) -> Dict:
        """
        Extrae contenido de un artículo usando Gemini

        Gemini puede leer URLs directamente, no necesita scraping

        Args:
            url: URL del artículo
            timeout: Timeout en segundos

        Returns:
            Dict con contenido extraído:
            {
                'success': bool,
                'url': str,
                'title': str,
                'date': str (YYYY-MM-DD),
                'author': str,
                'content': str,
                'summary': str,
                'keywords': List[str],
                'word_count': int,
                'extraction_method': 'gemini',
                'error': str (si success=False)
            }
        """
        prompt = f"""
Lee esta URL y extrae la información del artículo periodístico:

URL: {url}

IMPORTANTE:
1. Extrae SOLO el contenido principal del artículo (sin menús, anuncios, comentarios)
2. La fecha debe estar en formato YYYY-MM-DD
3. Si no encuentras algún campo, usa valores por defecto

Extrae y devuelve en formato JSON válido (sin markdown):
{{
  "title": "Título completo del artículo",
  "date": "YYYY-MM-DD",
  "author": "Nombre del autor o 'Redacción'",
  "content": "Contenido completo del artículo (solo texto limpio)",
  "summary": "Resumen en 2-3 oraciones del tema principal",
  "keywords": ["palabra1", "palabra2", "palabra3", "palabra4", "palabra5"]
}}

Si la URL no carga o no es un artículo de noticias, responde:
{{"error": "No se pudo acceder al artículo"}}
"""

        try:
            # Generar respuesta con Gemini
            response = self.model.generate_content(prompt)

            result_text = response.text.strip()

            # Limpiar markdown si existe
            result_text = result_text.replace('```json', '').replace('```', '').strip()

            # Parsear JSON
            result = json.loads(result_text)

            # Si hay error en la respuesta
            if 'error' in result:
                return {
                    'success': False,
                    'url': url,
                    'error': result['error'],
                    'extraction_method': 'gemini'
                }

            # Validar campos requeridos
            if not result.get('title') or not result.get('content'):
                return {
                    'success': False,
                    'url': url,
                    'error': 'Contenido incompleto extraído',
                    'extraction_method': 'gemini'
                }

            # Calcular word count
            word_count = len(result['content'].split())

            # Construir respuesta exitosa
            return {
                'success': True,
                'url': url,
                'title': result.get('title', 'Sin título'),
                'date': result.get('date', datetime.now().strftime('%Y-%m-%d')),
                'author': result.get('author', 'Redacción'),
                'content': result['content'],
                'summary': result.get('summary', ''),
                'keywords': result.get('keywords', []),
                'word_count': word_count,
                'extraction_method': 'gemini',
                'extracted_at': datetime.now().isoformat()
            }

        except json.JSONDecodeError as e:
            return {
                'success': False,
                'url': url,
                'error': f'Error al parsear respuesta JSON: {str(e)}',
                'extraction_method': 'gemini'
            }

        except Exception as e:
            return {
                'success': False,
                'url': url,
                'error': f'Error en extracción: {str(e)}',
                'extraction_method': 'gemini'
            }

    def save_article_to_db(
        self,
        article_data: Dict,
        conn,
        newspaper: str,
        search_query: str = None,
        check_duplicates: bool = True
    ) -> Optional[int]:
        """
        Guarda artículo extraído en la base de datos

        Args:
            article_data: Dict retornado por extract_article_content()
            conn: Conexión a PostgreSQL
            newspaper: Nombre del periódico
            search_query: Query de búsqueda usada (opcional)
            check_duplicates: Si True, verifica duplicados antes de guardar

        Returns:
            ID del artículo guardado o None si falló
        """
        if not article_data.get('success'):
            print(f"⚠️ No se puede guardar: {article_data.get('error')}")
            return None

        # Detectar duplicados
        if check_duplicates:
            from modules.deduplication import DuplicateDetector
            detector = DuplicateDetector(conn)

            dup_check = detector.is_duplicate(
                url=article_data['url'],
                title=article_data['title'],
                content=article_data['content']
            )

            if dup_check['is_duplicate']:
                print(f"⚠️ Artículo duplicado (método: {dup_check['method']}): {article_data['title'][:50]}...")
                return None

            # Calcular content hash
            content_hash = detector.calculate_content_hash(article_data['content'])
        else:
            content_hash = None

        cursor = conn.cursor()

        try:
            # Insertar o actualizar en pending_urls primero
            cursor.execute("""
                INSERT INTO pending_urls (url, search_query, newspaper, scraped, date_scraped, status)
                VALUES (%s, %s, %s, TRUE, CURRENT_TIMESTAMP, 'completed')
                ON CONFLICT (url) DO UPDATE
                SET scraped = TRUE,
                    date_scraped = CURRENT_TIMESTAMP,
                    status = 'completed'
                RETURNING id
            """, (
                article_data['url'],
                search_query or '',
                newspaper
            ))

            url_id = cursor.fetchone()[0]

            # Insertar artículo
            cursor.execute("""
                INSERT INTO articles (
                    url_id, url, newspaper, title, author, date_published,
                    content, word_count, search_query, content_hash,
                    sentiment_analyzed, topics_analyzed, frame_analyzed
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE, FALSE, FALSE)
                ON CONFLICT (url) DO UPDATE
                SET title = EXCLUDED.title,
                    author = EXCLUDED.author,
                    date_published = EXCLUDED.date_published,
                    content = EXCLUDED.content,
                    word_count = EXCLUDED.word_count,
                    content_hash = EXCLUDED.content_hash
                RETURNING id
            """, (
                url_id,
                article_data['url'],
                newspaper,
                article_data['title'],
                article_data['author'],
                article_data['date'],
                article_data['content'],
                article_data['word_count'],
                search_query,
                content_hash
            ))

            article_id = cursor.fetchone()[0]
            conn.commit()

            print(f"✅ Artículo guardado (ID: {article_id}): {article_data['title'][:60]}...")
            return article_id

        except Exception as e:
            conn.rollback()
            print(f"❌ Error al guardar artículo: {e}")
            return None

        finally:
            cursor.close()


def test_extractor():
    """Test básico del extractor"""
    print("🧪 Testing GeminiExtractor...")
    print("=" * 60)

    try:
        extractor = GeminiExtractor()

        # URL de prueba (usar una URL real de El Comercio)
        test_url = "https://www.elcomercio.com/actualidad/ecuador/jovenes-desempleo-ecuador-2024.html"

        print(f"\n📰 Extrayendo contenido de:\n{test_url}\n")

        result = extractor.extract_article_content(test_url)

        if result['success']:
            print("✅ Extracción exitosa\n")
            print(f"Título: {result['title']}")
            print(f"Fecha: {result['date']}")
            print(f"Autor: {result['author']}")
            print(f"Palabras: {result['word_count']}")
            print(f"Keywords: {', '.join(result.get('keywords', []))}")
            print(f"\nResumen: {result.get('summary', 'N/A')}")
            print(f"\nContenido (primeros 200 chars):\n{result['content'][:200]}...")
        else:
            print(f"❌ Error: {result.get('error')}")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_extractor()
