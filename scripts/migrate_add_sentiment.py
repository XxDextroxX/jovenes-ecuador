"""
Script de migración: Agregar columnas de sentimiento a la tabla articles
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def migrate_add_sentiment_columns():
    """Agrega columnas de sentimiento a la tabla articles"""

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )

    cursor = conn.cursor()

    print("🔄 Agregando columnas de sentimiento...")

    try:
        # Agregar columnas si no existen
        cursor.execute("""
            ALTER TABLE articles
            ADD COLUMN IF NOT EXISTS sentiment TEXT,
            ADD COLUMN IF NOT EXISTS sentiment_score REAL,
            ADD COLUMN IF NOT EXISTS sentiment_analyzed BOOLEAN DEFAULT FALSE;
        """)

        conn.commit()
        print("✅ Columnas de sentimiento agregadas exitosamente")

        # Verificar
        cursor.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'articles'
        """)

        columns = [row[0] for row in cursor.fetchall()]
        print(f"\n📋 Columnas actuales en 'articles':")
        for col in columns:
            print(f"  - {col}")

        return True

    except Exception as e:
        conn.rollback()
        print(f"❌ Error: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    print("\n" + "="*60)
    print("MIGRACIÓN: Agregar columnas de sentimiento")
    print("="*60 + "\n")

    success = migrate_add_sentiment_columns()

    if success:
        print("\n✅ Migración completada exitosamente\n")
    else:
        print("\n❌ Migración falló\n")
