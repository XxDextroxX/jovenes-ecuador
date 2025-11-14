"""
Script para probar el guardado de URLs y detectar problemas
"""

import os
import sys
from pathlib import Path
import psycopg2
from datetime import datetime
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def test_save_urls_with_duplicates():
    """
    Simula el problema: 10 URLs donde algunas son duplicadas
    """
    print("=" * 60)
    print("TEST: Guardado de URLs con duplicados")
    print("=" * 60)

    # Datos de prueba: 10 URLs
    test_urls = [
        {'url': 'https://test.com/article-1', 'query': 'test query 1', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-2', 'query': 'test query 2', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-3', 'query': 'test query 3', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-1', 'query': 'test query 1', 'newspaper': 'Test News'},  # DUPLICADO
        {'url': 'https://test.com/article-4', 'query': 'test query 4', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-5', 'query': 'test query 5', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-2', 'query': 'test query 2', 'newspaper': 'Test News'},  # DUPLICADO
        {'url': 'https://test.com/article-6', 'query': 'test query 6', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-7', 'query': 'test query 7', 'newspaper': 'Test News'},
        {'url': 'https://test.com/article-8', 'query': 'test query 8', 'newspaper': 'Test News'},
    ]

    conn = get_db_connection()
    cursor = conn.cursor()

    # Limpiar URLs de prueba anteriores
    print("\n1. Limpiando URLs de prueba anteriores...")
    cursor.execute("DELETE FROM pending_urls WHERE url LIKE 'https://test.com/%'")
    conn.commit()
    print("   ✓ Limpieza completada")

    # Contar URLs antes
    cursor.execute("SELECT COUNT(*) FROM pending_urls WHERE url LIKE 'https://test.com/%'")
    count_before = cursor.fetchone()[0]
    print(f"\n2. URLs de prueba ANTES: {count_before}")

    # Simular guardado (con el código CORRECTO)
    print("\n3. Guardando 10 URLs (3 únicas, 2 duplicadas de las primeras)...")
    saved_count = 0
    duplicated_count = 0
    error_count = 0

    for i, url_info in enumerate(test_urls, 1):
        try:
            cursor.execute("""
                INSERT INTO pending_urls (url, search_query, newspaper, date_found)
                VALUES (%s, %s, %s, %s)
            """, (
                url_info['url'],
                url_info['query'],
                url_info['newspaper'],
                datetime.now()
            ))
            # COMMIT INMEDIATO (FIX)
            conn.commit()
            saved_count += 1
            print(f"   [{i}/10] ✓ Guardada: {url_info['url']}")
        except psycopg2.IntegrityError:
            conn.rollback()
            duplicated_count += 1
            print(f"   [{i}/10] ⚠ Duplicada: {url_info['url']}")
            continue
        except Exception as e:
            conn.rollback()
            error_count += 1
            print(f"   [{i}/10] ✗ Error: {str(e)[:50]}")
            continue

    # Contar URLs después
    cursor.execute("SELECT COUNT(*) FROM pending_urls WHERE url LIKE 'https://test.com/%'")
    count_after = cursor.fetchone()[0]

    print("\n" + "=" * 60)
    print("RESULTADOS:")
    print("=" * 60)
    print(f"URLs procesadas:  10")
    print(f"URLs guardadas:   {saved_count}")
    print(f"URLs duplicadas:  {duplicated_count}")
    print(f"Errores:          {error_count}")
    print(f"\nURLs en BD ANTES: {count_before}")
    print(f"URLs en BD AHORA: {count_after}")
    print(f"URLs NUEVAS:      {count_after - count_before}")

    # Verificación
    expected_saved = 8  # 10 - 2 duplicados
    if saved_count == expected_saved:
        print(f"\n✅ TEST PASADO: Se guardaron {expected_saved} URLs únicas de 10")
    else:
        print(f"\n❌ TEST FALLIDO: Se esperaban {expected_saved} URLs guardadas, pero solo se guardaron {saved_count}")
        print("   CAUSA: El rollback está borrando URLs anteriores")

    cursor.close()
    conn.close()


def check_current_db_stats():
    """
    Muestra estadísticas actuales de la BD
    """
    print("\n" + "=" * 60)
    print("ESTADÍSTICAS ACTUALES DE LA BASE DE DATOS")
    print("=" * 60)

    conn = get_db_connection()
    cursor = conn.cursor()

    # Total URLs pendientes
    cursor.execute("SELECT COUNT(*) FROM pending_urls")
    total_pending = cursor.fetchone()[0]

    # URLs por periódico
    cursor.execute("""
        SELECT newspaper, COUNT(*)
        FROM pending_urls
        GROUP BY newspaper
        ORDER BY COUNT(*) DESC
    """)
    by_newspaper = cursor.fetchall()

    # URLs scrapeadas vs pendientes
    cursor.execute("""
        SELECT
            CASE WHEN scraped THEN 'Scrapeadas' ELSE 'Pendientes' END as estado,
            COUNT(*)
        FROM pending_urls
        GROUP BY scraped
    """)
    by_status = cursor.fetchall()

    print(f"\n📊 Total URLs en pending_urls: {total_pending}")

    print("\n📰 URLs por periódico:")
    for newspaper, count in by_newspaper:
        print(f"   - {newspaper}: {count}")

    print("\n🔄 Estado de URLs:")
    for status, count in by_status:
        print(f"   - {status}: {count}")

    # Artículos guardados
    cursor.execute("SELECT COUNT(*) FROM articles")
    total_articles = cursor.fetchone()[0]
    print(f"\n📝 Artículos extraídos: {total_articles}")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    print("\n🔍 Diagnóstico de Guardado de URLs\n")

    # Mostrar estado actual
    check_current_db_stats()

    # Probar guardado con duplicados
    test_save_urls_with_duplicates()

    print("\n✅ Diagnóstico completado\n")
