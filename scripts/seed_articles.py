"""
Script de llenado de artículos para ampliar el dataset.

Flujo EXACTO al de la app:
  1. PerplexitySearcher.search_news_urls() → citations reales + validación HTTP
  2. PerplexityExtractor.extract_article_content(url, auto_label=True) → contenido + label
  3. INSERT en articles con exploitation_* y manual_label (mapeado desde el tipo automático)

Uso (dentro del contenedor):
    docker exec news-streamlit python scripts/seed_articles.py

Periódicos: El Comercio, El Telégrafo, Primicias, El Universo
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

from modules.perplexity_search import PerplexitySearcher
from modules.perplexity_extractor import PerplexityExtractor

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

# Mapa exploitation_type → manual_label
# multiple e in_game_purchase no están en las 4 categorías → none
LABEL_MAP = {
    "investment_fraud": "investment_fraud",
    "online_loan":      "online_loan",
    "gambling":         "gambling",
    "none":             "none",
    "multiple":         "none",
    "in_game_purchase": "none",
}

# Periódicos disponibles
NEWSPAPERS = {
    "El Comercio":  "elcomercio.com",
    "El Telégrafo": "eltelegrafo.com.ec",
    "Primicias":    "primicias.ec",
    "El Universo":  "eluniverso.com",
}

# (query, periódico) — queries específicas por tema
SEARCH_PLAN = [
    # ── INVESTMENT FRAUD ──────────────────────────────────────
    ("estafa piramidal jóvenes",                 "El Comercio"),
    ("esquema Ponzi captación ilegal Ecuador",   "Primicias"),
    ("inversión fraudulenta criptomonedas",      "El Universo"),
    ("PipMaster Fortunario pirámide financiera", "El Comercio"),
    ("fraude inversión bitcoin jóvenes",         "El Telégrafo"),
    ("captación ilegal dinero Ecuador",          "Primicias"),

    # ── ONLINE LOAN ───────────────────────────────────────────
    ("chulco digital préstamo informal jóvenes", "El Comercio"),
    ("usura prestamista informal Ecuador",       "El Telégrafo"),
    ("chulco interés deuda jóvenes",             "Primicias"),
    ("préstamo online abusivo Ecuador",          "El Universo"),
    ("gota a gota crédito informal Ecuador",     "El Comercio"),

    # ── GAMBLING ──────────────────────────────────────────────
    ("apuestas online jóvenes adicción Ecuador", "El Comercio"),
    ("casino online Ecuador ludopatía",          "Primicias"),
    ("apuestas deportivas digitales jóvenes",    "El Universo"),
    ("tragamonedas juego azar Ecuador jóvenes",  "El Telégrafo"),

    # ── NONE (artículos contextuales para balance) ────────────
    ("empleo informal jóvenes Ecuador",          "El Comercio"),
    ("educación financiera jóvenes Ecuador",     "Primicias"),
    ("derechos laborales jóvenes Ecuador",       "El Universo"),
    ("economía jóvenes Ecuador",                 "El Telégrafo"),
]

MAX_URLS_PER_QUERY = 3    # Máximo de URLs reales por query
DELAY_SEARCH       = 2    # Segundos entre búsquedas
DELAY_EXTRACT      = 2    # Segundos entre extracciones


# ──────────────────────────────────────────────────────────────
# HELPERS BD
# ──────────────────────────────────────────────────────────────

def get_conn():
    return psycopg2.connect(**DB_CONFIG)


def url_exists(conn, url: str) -> bool:
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM articles WHERE url = %s LIMIT 1", (url,))
    exists = cur.fetchone() is not None
    cur.close()
    return exists


def save_article(conn, url: str, newspaper: str, query: str, result: dict) -> bool:
    """Guarda artículo extraído en articles con etiqueta automática y manual simulada."""
    expl       = result.get("exploitation", {})
    expl_type  = expl.get("tipo", "none")
    manual_lbl = LABEL_MAP.get(expl_type, "none")
    content    = result.get("content", "")
    word_count = len(content.split()) if content else 0

    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO articles (
                url, newspaper, title, author, date_published,
                content, word_count, search_query,
                exploitation_type, exploitation_confidence,
                exploitation_analyzed, exploitation_justification,
                exploitation_keywords, exploitation_analyzed_at,
                manual_label
            ) VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s,
                TRUE, %s,
                %s, %s,
                %s
            )
            ON CONFLICT (url) DO NOTHING
        """, (
            url,
            newspaper,
            result.get("title", "Sin título")[:500],
            result.get("author", "Redacción"),
            result.get("date"),
            content,
            word_count,
            query,
            expl_type,
            float(expl.get("confianza", 0.7)),
            expl.get("justificacion", ""),
            expl.get("keywords_encontrados", []),
            datetime.now(),
            manual_lbl,
        ))
        conn.commit()
        cur.close()
        return True
    except Exception as e:
        conn.rollback()
        cur.close()
        print(f"    ✗ Error BD: {e}")
        return False


# ──────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────

def main():
    print("=" * 62)
    print("  SEED ARTICLES — Perplexity search → extract → label")
    print("=" * 62)

    # Instanciar módulos (mismo que usa la app)
    searcher  = PerplexitySearcher()
    extractor = PerplexityExtractor()
    conn      = get_conn()

    total_saved = 0
    total_skip  = 0
    total_err   = 0
    all_urls    = []   # Para evitar duplicados dentro de esta sesión

    # ── FASE 1: Buscar URLs reales con citations + validación HTTP ──
    print(f"\n{'─'*62}")
    print("FASE 1 — Búsqueda de URLs con Perplexity (citations reales)")
    print(f"{'─'*62}")

    url_queue = []   # Lista de (url, newspaper, query)

    for query, newspaper in SEARCH_PLAN:
        domain = NEWSPAPERS[newspaper]
        print(f"\n🔍 [{newspaper}] {query}")

        result = searcher.search_news_urls(
            query=query,
            newspaper_domain=domain,
            max_results=MAX_URLS_PER_QUERY,
            validate_urls=True,          # Valida HTTP — igual que la app
        )

        urls_found = result.get("urls", [])
        print(f"   → {len(urls_found)} URLs válidas")

        for url in urls_found:
            url = url.strip().rstrip("/.,;:")
            # Eliminar sufijos tipo [1] [2] que Perplexity agrega a duplicados
            if '[' in url:
                url = url[:url.index('[')].rstrip("/.,;:")
            if not url.startswith("http"):
                continue
            if url in all_urls:
                print(f"   ↩ Duplicado en sesión: {url[:70]}")
                continue
            if url_exists(conn, url):
                print(f"   ↩ Ya en BD: {url[:70]}")
                total_skip += 1
                continue
            all_urls.append(url)
            url_queue.append((url, newspaper, query))
            print(f"   ✓ Cola: {url[:70]}")

        time.sleep(DELAY_SEARCH)

    # ── FASE 2: Extraer contenido + label con Perplexity ──────────
    print(f"\n{'─'*62}")
    print(f"FASE 2 — Extracción de {len(url_queue)} artículos")
    print(f"{'─'*62}")

    for i, (url, newspaper, query) in enumerate(url_queue, 1):
        print(f"\n[{i}/{len(url_queue)}] {url[:72]}")
        print(f"  Periódico : {newspaper}")

        extract = extractor.extract_article_content(url, auto_label=True)

        if not extract["success"]:
            print(f"  ✗ Error: {extract.get('error','?')[:80]}")
            total_err += 1
            time.sleep(DELAY_EXTRACT)
            continue

        expl      = extract.get("exploitation", {})
        expl_type = expl.get("tipo", "?")
        manual    = LABEL_MAP.get(expl_type, "none")
        words     = len(extract.get("content", "").split())

        print(f"  Título    : {extract.get('title','')[:70]}")
        print(f"  Tipo      : {expl_type}  →  manual: {manual}  (conf: {expl.get('confianza','?')})")
        print(f"  Palabras  : {words}")

        if save_article(conn, url, newspaper, query, extract):
            print(f"  ✓ Guardado")
            total_saved += 1
        else:
            total_err += 1

        time.sleep(DELAY_EXTRACT)

    conn.close()

    print(f"\n{'='*62}")
    print("  RESUMEN FINAL")
    print(f"{'='*62}")
    print(f"  Guardados   : {total_saved}")
    print(f"  Duplicados  : {total_skip}")
    print(f"  Errores     : {total_err}")
    print(f"  Total URLs  : {len(url_queue)}")
    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()
