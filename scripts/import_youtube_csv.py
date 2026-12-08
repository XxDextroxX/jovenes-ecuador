"""
Importa un CSV de videos de YouTube (metadata + transcript) a la tabla
youtube_videos. Pensado para cargar en bloque videos que una IA externa ya
buscó y transcribió, sin pasar por el scraping en vivo de la página 17.

Columnas esperadas en el CSV (ver docs/prompt de búsqueda):
video_id, url, title, description, channel_id, channel_title, published_at,
duration_seconds, views, likes, comments_count, tags, category_id, transcript,
transcript_language, transcript_available

Solo video_id, url, title y channel_title son estrictamente obligatorias;
el resto puede venir vacío.

Uso:
    python3 scripts/import_youtube_csv.py ruta/al/archivo.csv
    python3 scripts/import_youtube_csv.py ruta/al/archivo.csv --dry-run
"""

import sys
import os
import argparse
import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()

REQUIRED_COLUMNS = ['video_id', 'url', 'title', 'channel_title']
ALL_COLUMNS = [
    'video_id', 'url', 'title', 'description', 'channel_id', 'channel_title',
    'published_at', 'duration_seconds', 'views', 'likes', 'comments_count',
    'tags', 'category_id', 'transcript', 'transcript_language', 'transcript_available'
]


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5433'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def clean_row(row: pd.Series) -> dict:
    """Normaliza una fila del CSV al formato que espera la tabla"""
    data = {}

    data['video_id'] = str(row['video_id']).strip()
    data['url'] = str(row['url']).strip()
    data['title'] = str(row.get('title', '')).strip() or None
    data['description'] = str(row.get('description', '')).strip() or None
    data['channel_id'] = str(row.get('channel_id', '')).strip() or None
    data['channel_title'] = str(row.get('channel_title', '')).strip() or None
    data['category_id'] = str(row.get('category_id', '')).strip() or None

    # Fecha
    published_at = row.get('published_at')
    data['published_at'] = pd.to_datetime(published_at, errors='coerce') if pd.notna(published_at) else None

    # Enteros (pueden venir vacíos)
    for int_col in ['duration_seconds', 'views', 'likes', 'comments_count']:
        val = row.get(int_col)
        try:
            data[int_col] = int(val) if pd.notna(val) and str(val).strip() != '' else None
        except (ValueError, TypeError):
            data[int_col] = None

    # Tags: separados por ";" en el CSV -> array de Postgres
    tags_raw = row.get('tags')
    if pd.notna(tags_raw) and str(tags_raw).strip():
        data['tags'] = [t.strip() for t in str(tags_raw).split(';') if t.strip()]
    else:
        data['tags'] = None

    # Transcript
    transcript = row.get('transcript')
    data['transcript'] = str(transcript).strip() if pd.notna(transcript) and str(transcript).strip() else None
    data['transcript_language'] = str(row.get('transcript_language', '')).strip() or None

    # transcript_available: se recalcula en base al contenido real, sin
    # confiar ciegamente en lo que haya puesto el CSV
    data['transcript_available'] = bool(data['transcript'])

    return data


def import_csv(csv_path: str, dry_run: bool = False):
    df = pd.read_csv(csv_path, dtype=str, encoding='utf-8-sig')

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        print(f"❌ Faltan columnas obligatorias en el CSV: {missing}")
        sys.exit(1)

    print(f"📄 {len(df)} filas leídas de {csv_path}")

    # Quitar duplicados por video_id dentro del propio CSV (se queda la primera aparición)
    before = len(df)
    df = df.drop_duplicates(subset=['video_id'], keep='first')
    if len(df) < before:
        print(f"⚠️  {before - len(df)} filas duplicadas por video_id dentro del CSV, se ignoraron")

    if dry_run:
        print("🔍 Modo dry-run: no se escribe nada en la base de datos")
        for _, row in df.head(5).iterrows():
            print(" -", clean_row(row))
        print(f"... y {max(0, len(df) - 5)} filas más")
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    inserted = 0
    updated = 0
    errors = 0

    for _, row in df.iterrows():
        try:
            if not str(row['video_id']).strip():
                errors += 1
                continue

            data = clean_row(row)

            cursor.execute("""
                INSERT INTO youtube_videos (
                    video_id, url, title, description, channel_id, channel_title,
                    published_at, duration_seconds, views, likes, comments_count,
                    tags, category_id, transcript, transcript_language, transcript_available
                )
                VALUES (
                    %(video_id)s, %(url)s, %(title)s, %(description)s, %(channel_id)s, %(channel_title)s,
                    %(published_at)s, %(duration_seconds)s, %(views)s, %(likes)s, %(comments_count)s,
                    %(tags)s, %(category_id)s, %(transcript)s, %(transcript_language)s, %(transcript_available)s
                )
                ON CONFLICT (video_id) DO UPDATE SET
                    url = EXCLUDED.url,
                    title = EXCLUDED.title,
                    description = EXCLUDED.description,
                    channel_id = EXCLUDED.channel_id,
                    channel_title = EXCLUDED.channel_title,
                    published_at = EXCLUDED.published_at,
                    duration_seconds = EXCLUDED.duration_seconds,
                    views = EXCLUDED.views,
                    likes = EXCLUDED.likes,
                    comments_count = EXCLUDED.comments_count,
                    tags = EXCLUDED.tags,
                    category_id = EXCLUDED.category_id,
                    transcript = EXCLUDED.transcript,
                    transcript_language = EXCLUDED.transcript_language,
                    transcript_available = EXCLUDED.transcript_available,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING (xmax = 0) AS was_inserted
            """, data)

            was_inserted = cursor.fetchone()[0]
            if was_inserted:
                inserted += 1
            else:
                updated += 1

            conn.commit()

        except Exception as e:
            conn.rollback()
            errors += 1
            print(f"❌ Error en video_id={row.get('video_id')}: {e}")

    cursor.close()
    conn.close()

    print("\n✅ Importación completada")
    print(f"   Nuevos: {inserted}")
    print(f"   Actualizados: {updated}")
    print(f"   Errores: {errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Importa videos de YouTube desde un CSV")
    parser.add_argument("csv_path", help="Ruta al archivo CSV")
    parser.add_argument("--dry-run", action="store_true", help="Solo valida y muestra, no escribe en la BD")
    args = parser.parse_args()

    import_csv(args.csv_path, dry_run=args.dry_run)
