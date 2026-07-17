"""
Script de prueba para procesar UN SOLO BATCH (50 artículos)
del análisis multidimensional, sin confirmación.

Uso:
    docker exec news-streamlit python scripts/backfill_batch_test.py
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


def get_pending_articles(conn, limit: int = 50):
    cur = conn.cursor()
    query = """
        SELECT id, title, content, newspaper
        FROM articles
        WHERE content IS NOT NULL
          AND content != ''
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
        print(f"    ✗ Error guardando: {e}")
        return False


def main():
    print("=" * 70)
    print("  BATCH TEST - Análisis Multidimensional (50 artículos)")
    print("=" * 70)

    conn = get_conn()

    # Contar pendientes
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM articles
        WHERE content IS NOT NULL AND content != ''
          AND (multidim_analyzed IS NULL OR multidim_analyzed = FALSE)
    """)
    pending = cur.fetchone()[0]
    cur.close()

    print(f"\n📊 Artículos pendientes: {pending}")
    print(f"   Procesando batch de: {min(BATCH_SIZE, pending)}")
    print(f"   Costo estimado: ${min(BATCH_SIZE, pending) * 0.003:.2f} USD\n")

    # Inicializar analizador
    try:
        analyzer = PerplexityMultidimAnalyzer()
        print("✅ Conexión con Perplexity API establecida\n")
    except Exception as e:
        print(f"❌ Error: {e}")
        conn.close()
        return

    # Obtener batch
    articles = get_pending_articles(conn, BATCH_SIZE)

    if not articles:
        print("✅ No hay artículos pendientes")
        conn.close()
        return

    print(f"{'─'*70}")
    print(f"PROCESANDO {len(articles)} ARTÍCULOS")
    print(f"{'─'*70}\n")

    success = 0
    errors = 0

    for i, (art_id, title, content, newspaper) in enumerate(articles, 1):
        print(f"[{i}/{len(articles)}] ID: {art_id} | {newspaper}")
        print(f"  Título: {title[:70]}")

        result = analyzer.analyze_article(title, content)

        if not result.get('success'):
            print(f"  ✗ Error: {result.get('error', '?')[:80]}")
            errors += 1
            time.sleep(DELAY)
            continue

        print(f"  Relevancia    : {result['relevance']}")
        print(f"  Tragedia      : {result['tragedy_impact']}")
        print(f"  Pérd. Económ. : {result['economic_loss']}")
        print(f"  Jóvenes       : {result['youth_related']}")

        if save_multidim_analysis(conn, art_id, result):
            print(f"  ✓ Guardado\n")
            success += 1
        else:
            errors += 1

        time.sleep(DELAY)

    # Resumen
    print(f"{'='*70}")
    print(f"  RESUMEN")
    print(f"{'='*70}")
    print(f"  Exitosos : {success}")
    print(f"  Errores  : {errors}")
    print(f"{'='*70}\n")

    conn.close()


if __name__ == "__main__":
    main()
