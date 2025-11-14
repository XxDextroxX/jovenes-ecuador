"""
Módulo para detección de duplicados en artículos
Usa múltiples estrategias para detectar duplicados:
1. URL exacta (UNIQUE constraint en DB)
2. Hash del contenido (SHA-256)
3. Similitud del título (fuzzy matching)
"""

import hashlib
from typing import Dict, Optional, List
import psycopg2
from difflib import SequenceMatcher


class DuplicateDetector:
    """Detecta artículos duplicados usando múltiples estrategias"""

    def __init__(self, conn):
        """
        Args:
            conn: Conexión a PostgreSQL
        """
        self.conn = conn

    @staticmethod
    def calculate_content_hash(content: str) -> str:
        """
        Calcula SHA-256 hash del contenido normalizado

        Args:
            content: Texto del artículo

        Returns:
            Hash SHA-256 en hexadecimal
        """
        # Normalizar contenido: minúsculas, sin espacios extras
        normalized = ' '.join(content.lower().strip().split())

        # Calcular SHA-256
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()

    def check_url_exists(self, url: str) -> Optional[int]:
        """
        Verifica si una URL ya existe en la base de datos

        Args:
            url: URL del artículo

        Returns:
            ID del artículo si existe, None si no existe
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id FROM articles WHERE url = %s LIMIT 1
        """, (url,))

        result = cursor.fetchone()
        cursor.close()

        return result[0] if result else None

    def check_content_hash_exists(self, content_hash: str) -> Optional[Dict]:
        """
        Verifica si un hash de contenido ya existe

        Args:
            content_hash: SHA-256 hash del contenido

        Returns:
            Dict con info del artículo duplicado o None
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, url, title, newspaper, date_published
            FROM articles
            WHERE content_hash = %s
            LIMIT 1
        """, (content_hash,))

        result = cursor.fetchone()
        cursor.close()

        if result:
            return {
                'id': result[0],
                'url': result[1],
                'title': result[2],
                'newspaper': result[3],
                'date_published': result[4]
            }
        return None

    def find_similar_titles(self, title: str, threshold: float = 0.85) -> List[Dict]:
        """
        Busca títulos similares usando fuzzy matching

        Args:
            title: Título del artículo
            threshold: Umbral de similitud (0-1), por defecto 0.85

        Returns:
            Lista de artículos con títulos similares
        """
        cursor = self.conn.cursor()

        # Obtener todos los artículos recientes (últimos 1000)
        cursor.execute("""
            SELECT id, url, title, newspaper, date_published
            FROM articles
            ORDER BY date_scraped DESC
            LIMIT 1000
        """)

        results = cursor.fetchall()
        cursor.close()

        similar = []
        title_lower = title.lower()

        for row in results:
            article_id, url, article_title, newspaper, date_pub = row

            if not article_title:
                continue

            # Calcular similitud
            similarity = SequenceMatcher(
                None,
                title_lower,
                article_title.lower()
            ).ratio()

            if similarity >= threshold:
                similar.append({
                    'id': article_id,
                    'url': url,
                    'title': article_title,
                    'newspaper': newspaper,
                    'date_published': date_pub,
                    'similarity': similarity
                })

        # Ordenar por similitud descendente
        similar.sort(key=lambda x: x['similarity'], reverse=True)
        return similar

    def is_duplicate(self, url: str, title: str, content: str,
                     check_url: bool = True,
                     check_content: bool = True,
                     check_title: bool = True,
                     title_threshold: float = 0.90) -> Dict:
        """
        Verifica si un artículo es duplicado usando todas las estrategias

        Args:
            url: URL del artículo
            title: Título del artículo
            content: Contenido del artículo
            check_url: Si True, verifica por URL
            check_content: Si True, verifica por hash de contenido
            check_title: Si True, verifica por similitud de título
            title_threshold: Umbral para similitud de título

        Returns:
            Dict con resultado:
            {
                'is_duplicate': bool,
                'reason': str,
                'duplicate_of': Dict or None,
                'confidence': str  # 'high', 'medium', 'low'
            }
        """
        # 1. Verificar por URL (más confiable)
        if check_url:
            existing_id = self.check_url_exists(url)
            if existing_id:
                return {
                    'is_duplicate': True,
                    'reason': 'URL exacta ya existe',
                    'duplicate_of': {'id': existing_id, 'url': url},
                    'confidence': 'high',
                    'method': 'url'
                }

        # 2. Verificar por hash de contenido (muy confiable)
        if check_content and content:
            content_hash = self.calculate_content_hash(content)
            duplicate = self.check_content_hash_exists(content_hash)
            if duplicate:
                return {
                    'is_duplicate': True,
                    'reason': 'Contenido idéntico detectado',
                    'duplicate_of': duplicate,
                    'confidence': 'high',
                    'method': 'content_hash'
                }

        # 3. Verificar por título similar (menos confiable)
        if check_title and title:
            similar = self.find_similar_titles(title, threshold=title_threshold)
            if similar:
                # Solo considerar duplicado si similitud > 0.95 (muy similar)
                if similar[0]['similarity'] >= 0.95:
                    return {
                        'is_duplicate': True,
                        'reason': f"Título muy similar ({similar[0]['similarity']:.2%})",
                        'duplicate_of': similar[0],
                        'confidence': 'medium',
                        'method': 'title_similarity'
                    }

        # No es duplicado
        return {
            'is_duplicate': False,
            'reason': 'Artículo único',
            'duplicate_of': None,
            'confidence': 'high',
            'method': None
        }


def test_deduplication():
    """Test básico del detector de duplicados"""
    import os
    from dotenv import load_dotenv

    load_dotenv()

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', 5432),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )

    detector = DuplicateDetector(conn)

    # Test 1: Calcular hash
    content = "Este es un artículo de prueba sobre jóvenes en Ecuador"
    hash1 = detector.calculate_content_hash(content)
    hash2 = detector.calculate_content_hash("  ESTE  es un   artículo de  PRUEBA sobre jóvenes en Ecuador  ")

    print(f"Hash 1: {hash1}")
    print(f"Hash 2: {hash2}")
    print(f"Hashes iguales: {hash1 == hash2}")

    # Test 2: Verificar duplicados
    result = detector.is_duplicate(
        url="https://test.com/article1",
        title="Jóvenes ecuatorianos enfrentan crisis económica",
        content=content
    )

    print(f"\nResultado: {result}")

    conn.close()


def check_duplicate(conn, url: str, title: str, content: str) -> Dict:
    """
    Función auxiliar para verificar duplicados (wrapper de DuplicateDetector)

    Args:
        conn: Conexión a PostgreSQL
        url: URL del artículo
        title: Título del artículo
        content: Contenido del artículo

    Returns:
        Dict con:
            - is_duplicate: bool
            - reason: str
            - content_hash: str (hash SHA-256 del contenido)
    """
    detector = DuplicateDetector(conn)

    # Calcular hash del contenido
    content_hash = detector.calculate_content_hash(content)

    # Verificar duplicados
    result = detector.is_duplicate(url, title, content)

    # Agregar content_hash al resultado
    result['content_hash'] = content_hash

    return result


if __name__ == "__main__":
    test_deduplication()
