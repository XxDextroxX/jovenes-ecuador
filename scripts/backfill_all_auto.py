"""
Script para procesar TODOS los artículos pendientes
sin confirmación (ejecución automática completa).

Procesará todos los artículos en batches de 50.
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

DB_CONFIG = {
    "host":     os.getenv("POSTGRES_HOST", "postgres"),
    "port":     os.getenv("POSTGRES_PORT", "5432"),
    "database": os.getenv("POSTGRES_DB",   "newsdb"),
    "user":     os.getenv("POSTGRES_USER", "newsuser"),
    "password": os.getenv("POSTGRES_PASSWORD", "newspass123"),
}

BATCH_SIZE = 50
DELAY = 1.5


def get_conn():
    return psycopg2.connect(**DB_CONFIG)


def get_pending_count(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE content IS NOT NULL AND LENGTH(content) > 0
          AND (multidim_analyzed IS NULL OR multidim_analyzed = FALSE)
    """)
    count = cur.fetchone()[0]
    cur.close()
    return count


def get_pending_articles(conn, limit: int):
    cur = conn.cursor()
    query = """
        SELECT id, title, content, newspaper
        FROM articles
        WHERE content IS NOT NULL AND LENGTH(content) > 0
          AND (multidim_analyzed IS NULL OR multidim_analyzed = FALSE)
        ORDER BY id ASC
        LIMIT %s
    """
    cur.execute(query, (limit,))
    articles = cur.fetchall()
    cur.close()
    return articles


def save_multidim_analysis(conn, article_id: int, result: dict) -> bool:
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
        print(f"    ✗ Error: {e}")
        return False


def main():
    print("=" * 70)
    print("  PROCESAMIENTO AUTOMÁTICO - Análisis Multidimensional")
    print("=" * 70)

    conn = get_conn()
    pending_total = get_pending_count(conn)

    print(f"\n📊 Artículos pendientes: {pending_total}")
    print(f"   Costo estimado: ${pending_total * 0.003:.2f} USD")
    print(f"   Procesando en batches de: {BATCH_SIZE}\n")

    # Inicializar analizador
    try:
        analyzer = PerplexityMultidimAnalyzer()
        print("✅ Conexión Perplexity establecida\n")
    except Exception as e:
        print(f"❌ Error: {e}")
        conn.close()
        return

    total_success = 0
    total_errors = 0
    batch_num = 0

    while True:
        # Verificar pendientes
        pending = get_pending_count(conn)
        if pending == 0:
            break

        batch_num += 1
        print(f"\n{'─'*70}")
        print(f"BATCH #{batch_num} — Quedan {pending} artículos")
        print(f"{'─'*70}\n")

        # Obtener batch
        articles = get_pending_articles(conn, BATCH_SIZE)

        if not articles:
            break

        for i, (art_id, title, content, newspaper) in enumerate(articles, 1):
            print(f"[{total_success + total_errors + 1}] ID:{art_id} | {newspaper[:20]}")
            print(f"  {title[:65]}")

            result = analyzer.analyze_article(title, content)

            if not result.get('success'):
                print(f"  ✗ Error: {result.get('error', '?')[:60]}\n")
                total_errors += 1
                time.sleep(DELAY)
                continue

            # Mostrar solo símbolos para ir más rápido
            symbols = []
            symbols.append("✓" if result['relevance'] else "·")
            symbols.append("💸" if result['economic_loss'] else "·")
            symbols.append("👨‍🎓" if result['youth_related'] else "·")
            symbols.append(f"⚠️{result['tragedy_impact'][:4]}" if result['tragedy_impact'] != 'No' else "·")

            print(f"  {' '.join(symbols)}", end=" ")

            if save_multidim_analysis(conn, art_id, result):
                print("✓")
                total_success += 1
            else:
                print("✗")
                total_errors += 1

            time.sleep(DELAY)

        # Resumen del batch
        print(f"\n  Batch #{batch_num}: {len(articles)} procesados")

    # Resumen final
    print(f"\n{'='*70}")
    print(f"  COMPLETADO")
    print(f"{'='*70}")
    print(f"  Exitosos : {total_success}")
    print(f"  Errores  : {total_errors}")
    print(f"  Total    : {total_success + total_errors}")
    print(f"{'='*70}\n")

    conn.close()


if __name__ == "__main__":
    main()
