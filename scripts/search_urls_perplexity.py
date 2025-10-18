"""
Script para buscar URLs de noticias usando Perplexity API
y almacenarlas en PostgreSQL
"""

import sys
import os
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Agregar el directorio raíz al path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modules.perplexity_search import PerplexitySearcher


# Configuración de keywords
KEYWORDS_FINANCIAL = [
    'criptomoneda',
    'préstamo informal',
    'estafa piramidal',
    'apuesta online',
    'bitcoin',
    'deuda',
    'usura',
    'fraude financiero'
]

KEYWORDS_DEMOGRAPHIC = [
    'jóvenes',
    'adolescentes',
    'juventud',
    'estudiantes',
    'gen z'
]

# Periódicos ecuatorianos
NEWSPAPERS = {
    'El Comercio': 'elcomercio.com',
    'El Universo': 'eluniverso.com',
    'Primicias': 'primicias.ec',
    'Expreso': 'expreso.ec',
    'La Hora': 'lahora.com.ec',
    'El Telégrafo': 'eltelegrafo.com.ec'
}


class URLSearcher:
    """Gestor de búsqueda y almacenamiento de URLs"""

    def __init__(self):
        """Inicializa el buscador de URLs y conexión a PostgreSQL"""
        self.db_config = {
            'host': os.getenv('POSTGRES_HOST', 'postgres'),
            'port': os.getenv('POSTGRES_PORT', '5433'),
            'database': os.getenv('POSTGRES_DB', 'newsdb'),
            'user': os.getenv('POSTGRES_USER', 'newsuser'),
            'password': os.getenv('POSTGRES_PASSWORD', 'newspass123')
        }
        self.searcher = PerplexitySearcher()
        self._test_connection()

    def _get_connection(self):
        """Obtiene conexión a PostgreSQL"""
        return psycopg2.connect(**self.db_config)

    def _test_connection(self):
        """Prueba la conexión a PostgreSQL"""
        try:
            conn = self._get_connection()
            conn.close()
            print("✓ Conexión a PostgreSQL exitosa")
        except Exception as e:
            print(f"✗ Error conectando a PostgreSQL: {e}")
            raise

    def generate_search_queries(self, combine: bool = True) -> list:
        """
        Genera queries combinando keywords demográficas y financieras

        Args:
            combine: Si True, combina keywords; si False, usa solo financieras

        Returns:
            Lista de queries
        """
        if combine:
            queries = [
                f"{demo} {fin}"
                for demo in KEYWORDS_DEMOGRAPHIC[:3]  # Top 3 demográficas
                for fin in KEYWORDS_FINANCIAL[:5]     # Top 5 financieras
            ]
        else:
            queries = KEYWORDS_FINANCIAL

        return queries

    def search_and_store(
        self,
        newspaper_name: str,
        max_results_per_query: int = 10,
        combine_keywords: bool = True
    ):
        """
        Busca URLs y las almacena en PostgreSQL

        Args:
            newspaper_name: Nombre del periódico
            max_results_per_query: Máximo de resultados por query
            combine_keywords: Si combinar keywords demográficas + financieras
        """
        if newspaper_name not in NEWSPAPERS: 
            print(f"✗ Periódico '{newspaper_name}' no encontrado")
            return

        domain = NEWSPAPERS[newspaper_name]
        queries = self.generate_search_queries(combine=combine_keywords)

        print(f"\n{'='*60}")
        print(f"Buscando en: {newspaper_name} ({domain})")
        print(f"Total de queries: {len(queries)}")
        print(f"{'='*60}\n")

        conn = self._get_connection()
        cursor = conn.cursor()

        total_urls_found = 0
        total_urls_stored = 0

        for i, query in enumerate(queries, 1):
            print(f"[{i}/{len(queries)}] Buscando: '{query}'")

            result = self.searcher.search_news_urls(
                query=query,
                newspaper_domain=domain,
                max_results=max_results_per_query
            )

            if result['success']:
                urls = self.searcher.extract_urls_from_response(result)
                total_urls_found += len(urls)

                # Almacenar URLs en PostgreSQL
                for url in urls:
                    try:
                        cursor.execute("""
                            INSERT INTO pending_urls (url, search_query, newspaper, date_found)
                            VALUES (%s, %s, %s, %s)
                        """, (url, query, newspaper_name, datetime.now()))

                        total_urls_stored += 1
                        print(f"  ✓ URL guardada: {url[:80]}...")

                    except psycopg2.IntegrityError:
                        # URL duplicada, ya existe
                        conn.rollback()
                        print(f"  ⊘ URL duplicada (ya existe)")
                    except Exception as e:
                        conn.rollback()
                        print(f"  ✗ Error: {e}")

                conn.commit()
                print(f"  → Encontradas: {len(urls)} URLs\n")

            else:
                print(f"  ✗ Error: {result.get('error', 'Unknown')}\n")

        cursor.close()
        conn.close()

        print(f"\n{'='*60}")
        print(f"RESUMEN:")
        print(f"  URLs encontradas: {total_urls_found}")
        print(f"  URLs almacenadas: {total_urls_stored}")
        print(f"  URLs duplicadas: {total_urls_found - total_urls_stored}")
        print(f"{'='*60}\n")

    def search_all_newspapers(self, max_results_per_query: int = 10):
        """
        Busca en todos los periódicos configurados

        Args:
            max_results_per_query: Máximo de resultados por query
        """
        for newspaper in NEWSPAPERS.keys():
            self.search_and_store(
                newspaper_name=newspaper,
                max_results_per_query=max_results_per_query
            )
            print("\n" + "="*60 + "\n")

    def get_stats(self):
        """Muestra estadísticas de URLs almacenadas"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Total de URLs
        cursor.execute("SELECT COUNT(*) FROM pending_urls")
        total = cursor.fetchone()[0]

        # URLs por periódico
        cursor.execute("""
            SELECT newspaper, COUNT(*) as count
            FROM pending_urls
            GROUP BY newspaper
            ORDER BY count DESC
        """)
        by_newspaper = cursor.fetchall()

        # URLs por estado
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM pending_urls
            GROUP BY status
        """)
        by_status = cursor.fetchall()

        cursor.close()
        conn.close()

        print("\n📊 ESTADÍSTICAS DE URLS")
        print("="*60)
        print(f"Total de URLs: {total}\n")

        print("Por periódico:")
        for newspaper, count in by_newspaper:
            print(f"  {newspaper}: {count}")

        print("\nPor estado:")
        for status, count in by_status:
            print(f"  {status}: {count}")
        print("="*60 + "\n")


def main():
    """Función principal"""
    print("\n🔍 BÚSQUEDA DE URLs CON PERPLEXITY API")
    print("="*60)

    # Inicializar base de datos
    from init_database import init_database
    if not init_database():
        print("✗ Error al inicializar base de datos")
        return

    # Inicializar
    searcher = URLSearcher()

    # Test de conexión
    print("\nProbando conexión con Perplexity API...")
    if not searcher.searcher.test_connection():
        print("✗ No se pudo conectar con Perplexity API")
        print("Verifica tu API key en el archivo .env")
        return

    # Menú interactivo
    print("\n¿Qué deseas hacer?")
    print("1. Buscar en un periódico específico")
    print("2. Buscar en todos los periódicos")
    print("3. Ver estadísticas")
    print("4. Salir")

    choice = input("\nOpción (1-4): ").strip()

    if choice == "1":
        print("\nPeriódicos disponibles:")
        for i, newspaper in enumerate(NEWSPAPERS.keys(), 1):
            print(f"{i}. {newspaper}")

        newspaper_idx = int(input("\nSelecciona periódico (número): ")) - 1
        newspaper = list(NEWSPAPERS.keys())[newspaper_idx]

        searcher.search_and_store(newspaper_name=newspaper)
        searcher.get_stats()

    elif choice == "2":
        confirm = input("¿Buscar en TODOS los periódicos? (s/n): ")
        if confirm.lower() == 's':
            searcher.search_all_newspapers()
            searcher.get_stats()

    elif choice == "3":
        searcher.get_stats()

    elif choice == "4":
        print("👋 Hasta luego!")

    else:
        print("Opción inválida")


if __name__ == "__main__":
    main()
