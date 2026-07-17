"""
Script para procesar artículos existentes con análisis multidimensional.

Analiza los 530 artículos en la BD con el nuevo sistema de 4 dimensiones:
1. Relevancia
2. Impacto de tragedia
3. Pérdida económica
4. Relacionado con jóvenes

Uso (dentro del contenedor):
    docker exec news-streamlit python scripts/backfill_multidim_labels.py

Costo estimado:
    - 530 artículos × $0.003 USD por análisis = $1.60 USD aprox.
    - Procesamiento en batches de 50 con pausas opcionales
"""

import os
import sys
import time
import psycopg2
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))
load_dotenv()

from modules.perplexity_multidim import PerplexityMultidimAnalyzer

# ──────────────────────────────────────────────────────────────
# CONFIGURACIÓN
# ──────────────────────────────────────────────────────────────

DB_CONFIG = {
    "host":     os.getenv("POSTGRES_HOST", "postgres"),
    "port":     os.getenv("POSTGRES_PORT", "5432"),
    "database": os.getenv("POSTGRES_DB",   "newsdb"),
    "user":     os.getenv("POSTGRES_USER", "newsuser"),
    "password": os.getenv("POSTGRES_PASSWORD", "newspass123"),
}

BATCH_SIZE = 50          # Artículos por batch
DELAY_BETWEEN = 1.5      # Segundos entre análisis (para evitar rate limit)


# ──────────────────────────────────────────────────────────────
# HELPERS BD
# ──────────────────────────────────────────────────────────────

def get_conn():
    return psycopg2.connect(**DB_CONFIG)


def get_pending_articles(conn, limit: int = None):
    """Obtiene artículos sin análisis multidimensional."""
    cur = conn.cursor()

    query = """
        SELECT id, title, content, newspaper
        FROM articles
        WHERE content IS NOT NULL
          AND content != ''
          AND (multidim_analyzed IS NULL OR multidim_analyzed = FALSE)
        ORDER BY id ASC
    """

    if limit:
        query += f" LIMIT {limit}"

    cur.execute(query)
    articles = cur.fetchall()
    cur.close()

    return articles


def save_multidim_analysis(conn, article_id: int, result: dict) -> bool:
    """Guarda resultados del análisis multidimensional."""
    cur = conn.cursor()

    try:
        cur.execute("""
            UPDATE articles
            SET
                relevance = %s,
                relevance_reason = %s,
                tragedy_impact = %s,
                tragedy_reason = %s,
                economic_loss = %s,
                economic_loss_reason = %s,
                youth_related = %s,
                youth_reason = %s,
                multidim_analyzed = TRUE,
                multidim_analyzed_at = %s
            WHERE id = %s
        """, (
            result.get('relevance'),
            result.get('relevance_reason'),
            result.get('tragedy_impact'),
            result.get('tragedy_reason'),
            result.get('economic_loss'),
            result.get('economic_loss_reason'),
            result.get('youth_related'),
            result.get('youth_reason'),
            datetime.now(),
            article_id
        ))

        conn.commit()
        cur.close()
        return True

    except Exception as e:
        conn.rollback()
        cur.close()
        print(f"    ✗ Error guardando análisis: {e}")
        return False


def get_stats(conn):
    """Obtiene estadísticas del análisis."""
    cur = conn.cursor()

    stats = {}

    # Total de artículos
    cur.execute("SELECT COUNT(*) FROM articles WHERE content IS NOT NULL AND content != ''")
    stats['total'] = cur.fetchone()[0]

    # Analizados
    cur.execute("SELECT COUNT(*) FROM articles WHERE multidim_analyzed = TRUE")
    stats['analyzed'] = cur.fetchone()[0]

    # Pendientes
    stats['pending'] = stats['total'] - stats['analyzed']

    # Por relevancia
    cur.execute("SELECT COUNT(*) FROM articles WHERE relevance = TRUE")
    stats['relevant'] = cur.fetchone()[0]

    # Con pérdida económica
    cur.execute("SELECT COUNT(*) FROM articles WHERE economic_loss = TRUE")
    stats['economic_loss'] = cur.fetchone()[0]

    # Relacionados con jóvenes
    cur.execute("SELECT COUNT(*) FROM articles WHERE youth_related = TRUE")
    stats['youth'] = cur.fetchone()[0]

    # Por tipo de tragedia
    cur.execute("""
        SELECT tragedy_impact, COUNT(*) as count
        FROM articles
        WHERE multidim_analyzed = TRUE
          AND tragedy_impact IS NOT NULL
          AND tragedy_impact != 'No'
        GROUP BY tragedy_impact
        ORDER BY count DESC
    """)
    stats['tragedies'] = cur.fetchall()

    cur.close()
    return stats


# ──────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("  BACKFILL - Análisis Multidimensional con Perplexity")
    print("=" * 70)

    # Conectar a BD
    conn = get_conn()

    # Mostrar estadísticas iniciales
    stats = get_stats(conn)
    print(f"\n📊 ESTADO ACTUAL:")
    print(f"   Total artículos : {stats['total']}")
    print(f"   Analizados      : {stats['analyzed']}")
    print(f"   Pendientes      : {stats['pending']}")

    if stats['pending'] == 0:
        print("\n✅ Todos los artículos ya fueron analizados.")
        conn.close()
        return

    # Costo estimado
    cost_estimate = stats['pending'] * 0.003
    print(f"\n💰 Costo estimado: ${cost_estimate:.2f} USD")
    print(f"   ({stats['pending']} artículos × $0.003 por análisis)")

    # Confirmación
    print(f"\n⚠️  Se procesarán {stats['pending']} artículos en batches de {BATCH_SIZE}")
    print(f"   Puedes pausar entre batches si lo deseas.")

    confirm = input("\n¿Continuar con el procesamiento? [y/N]: ").strip().lower()

    if confirm != 'y':
        print("❌ Cancelado por el usuario.")
        conn.close()
        return

    # Inicializar analizador
    try:
        analyzer = PerplexityMultidimAnalyzer()
        print("\n✅ Conexión con Perplexity API establecida")
    except Exception as e:
        print(f"\n❌ Error al inicializar Perplexity: {e}")
        conn.close()
        return

    # Procesar en batches
    print(f"\n{'─'*70}")
    print("INICIANDO PROCESAMIENTO")
    print(f"{'─'*70}")

    total_processed = 0
    total_success = 0
    total_errors = 0
    batch_num = 0

    while True:
        batch_num += 1

        # Obtener siguiente batch
        articles = get_pending_articles(conn, limit=BATCH_SIZE)

        if not articles:
            break

        print(f"\n🔄 BATCH #{batch_num} — {len(articles)} artículos")
        print(f"{'─'*70}")

        for i, (art_id, title, content, newspaper) in enumerate(articles, 1):
            total_processed += 1

            print(f"\n[{total_processed}] ID: {art_id} | {newspaper}")
            print(f"  Título: {title[:70]}")

            # Analizar
            result = analyzer.analyze_article(title, content)

            if not result.get('success'):
                print(f"  ✗ Error: {result.get('error', '?')[:80]}")
                total_errors += 1
                time.sleep(DELAY_BETWEEN)
                continue

            # Mostrar resultados
            print(f"  Relevancia    : {result['relevance']}")
            print(f"  Tragedia      : {result['tragedy_impact']}")
            print(f"  Pérd. Económ. : {result['economic_loss']}")
            print(f"  Jóvenes       : {result['youth_related']}")

            # Guardar
            if save_multidim_analysis(conn, art_id, result):
                print(f"  ✓ Guardado")
                total_success += 1
            else:
                total_errors += 1

            time.sleep(DELAY_BETWEEN)

        # Pausa entre batches (opcional)
        remaining = get_stats(conn)['pending']

        if remaining > 0:
            print(f"\n{'─'*70}")
            print(f"💡 Batch #{batch_num} completado.")
            print(f"   Procesados : {total_success} exitosos, {total_errors} errores")
            print(f"   Restantes  : {remaining} artículos")
            print(f"{'─'*70}")

            cont = input(f"\n¿Continuar con siguiente batch? [Y/n]: ").strip().lower()

            if cont == 'n':
                print("\n⏸️  Pausado por el usuario.")
                print("   Ejecuta el script nuevamente para continuar.")
                break
        else:
            break

    # Estadísticas finales
    final_stats = get_stats(conn)

    print(f"\n{'='*70}")
    print("  RESUMEN FINAL")
    print(f"{'='*70}")
    print(f"  Artículos procesados : {total_processed}")
    print(f"  Exitosos             : {total_success}")
    print(f"  Errores              : {total_errors}")
    print(f"\n  ESTADÍSTICAS GLOBALES:")
    print(f"  Total analizados     : {final_stats['analyzed']} / {final_stats['total']}")
    print(f"  Relevantes           : {final_stats['relevant']}")
    print(f"  Pérdida económica    : {final_stats['economic_loss']}")
    print(f"  Relacionados jóvenes : {final_stats['youth']}")

    if final_stats['tragedies']:
        print(f"\n  TIPOS DE TRAGEDIA:")
        for tragedy_type, count in final_stats['tragedies']:
            print(f"    {tragedy_type:20s} : {count}")

    print(f"{'='*70}\n")

    conn.close()


if __name__ == "__main__":
    main()
