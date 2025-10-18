"""
Script de migración completa: Actualiza el schema a la versión más reciente
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def migrate_full_schema():
    """Migra la base de datos a la estructura completa"""

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )

    cursor = conn.cursor()

    print("\n" + "="*60)
    print("MIGRACIÓN COMPLETA DE SCHEMA")
    print("="*60 + "\n")

    try:
        # 1. Agregar columnas de sentimiento
        print("📝 Agregando columnas de sentimiento...")
        cursor.execute("""
            ALTER TABLE articles
            ADD COLUMN IF NOT EXISTS sentiment TEXT,
            ADD COLUMN IF NOT EXISTS sentiment_score REAL,
            ADD COLUMN IF NOT EXISTS sentiment_analyzed BOOLEAN DEFAULT FALSE;
        """)
        print("✅ Columnas de sentimiento agregadas")

        # 2. Agregar columnas de topic modeling
        print("\n📝 Agregando columnas de topic modeling...")
        cursor.execute("""
            ALTER TABLE articles
            ADD COLUMN IF NOT EXISTS topic_id INTEGER,
            ADD COLUMN IF NOT EXISTS topic_probability REAL,
            ADD COLUMN IF NOT EXISTS topics_analyzed BOOLEAN DEFAULT FALSE;
        """)
        print("✅ Columnas de topic modeling agregadas")

        # 3. Agregar columnas de framing
        print("\n📝 Agregando columnas de framing...")
        cursor.execute("""
            ALTER TABLE articles
            ADD COLUMN IF NOT EXISTS frame TEXT,
            ADD COLUMN IF NOT EXISTS frame_confidence REAL,
            ADD COLUMN IF NOT EXISTS frame_analyzed BOOLEAN DEFAULT FALSE;
        """)
        print("✅ Columnas de framing agregadas")

        # 4. Crear tabla topics
        print("\n📝 Creando tabla topics...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS topics (
                id SERIAL PRIMARY KEY,
                topic_number INTEGER NOT NULL UNIQUE,
                topic_name TEXT,
                keywords TEXT[],
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        print("✅ Tabla topics creada")

        # 5. Crear tabla article_topics
        print("\n📝 Creando tabla article_topics...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS article_topics (
                id SERIAL PRIMARY KEY,
                article_id INTEGER REFERENCES articles(id) ON DELETE CASCADE,
                topic_id INTEGER REFERENCES topics(id) ON DELETE CASCADE,
                probability REAL,
                UNIQUE(article_id, topic_id)
            );
        """)
        print("✅ Tabla article_topics creada")

        # 6. Crear índices
        print("\n📝 Creando índices...")

        indices = [
            "CREATE INDEX IF NOT EXISTS idx_articles_sentiment ON articles(sentiment)",
            "CREATE INDEX IF NOT EXISTS idx_articles_sentiment_analyzed ON articles(sentiment_analyzed)",
            "CREATE INDEX IF NOT EXISTS idx_articles_topic_id ON articles(topic_id)",
            "CREATE INDEX IF NOT EXISTS idx_articles_topics_analyzed ON articles(topics_analyzed)",
            "CREATE INDEX IF NOT EXISTS idx_articles_frame ON articles(frame)",
            "CREATE INDEX IF NOT EXISTS idx_articles_frame_analyzed ON articles(frame_analyzed)",
            "CREATE INDEX IF NOT EXISTS idx_articles_date_scraped ON articles(date_scraped)",
            "CREATE INDEX IF NOT EXISTS idx_article_topics_article ON article_topics(article_id)",
            "CREATE INDEX IF NOT EXISTS idx_article_topics_topic ON article_topics(topic_id)"
        ]

        for idx_sql in indices:
            cursor.execute(idx_sql)

        print("✅ Índices creados")

        # 7. Crear vistas
        print("\n📝 Creando vistas...")

        cursor.execute("""
            CREATE OR REPLACE VIEW v_articles_analysis AS
            SELECT
                a.id,
                a.url,
                a.newspaper,
                a.title,
                a.author,
                a.date_published,
                a.date_scraped,
                a.word_count,
                a.sentiment,
                a.sentiment_score,
                a.sentiment_analyzed,
                a.topic_id,
                t.topic_name,
                t.keywords as topic_keywords,
                a.topic_probability,
                a.topics_analyzed,
                a.frame,
                a.frame_confidence,
                a.frame_analyzed
            FROM articles a
            LEFT JOIN topics t ON a.topic_id = t.id;
        """)

        cursor.execute("""
            CREATE OR REPLACE VIEW v_newspaper_stats AS
            SELECT
                newspaper,
                COUNT(*) as total_articles,
                AVG(word_count) as avg_word_count,
                COUNT(*) FILTER (WHERE sentiment_analyzed = TRUE) as sentiment_analyzed_count,
                COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as topics_analyzed_count,
                COUNT(*) FILTER (WHERE frame_analyzed = TRUE) as frame_analyzed_count,
                AVG(sentiment_score) FILTER (WHERE sentiment_analyzed = TRUE) as avg_sentiment,
                COUNT(*) FILTER (WHERE sentiment = 'positive') as positive_count,
                COUNT(*) FILTER (WHERE sentiment = 'neutral') as neutral_count,
                COUNT(*) FILTER (WHERE sentiment = 'negative') as negative_count
            FROM articles
            GROUP BY newspaper;
        """)

        print("✅ Vistas creadas")

        # Commit
        conn.commit()

        # Verificar
        print("\n📋 Verificando estructura de 'articles':")
        cursor.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'articles'
            ORDER BY ordinal_position
        """)

        columns = cursor.fetchall()
        for col_name, col_type in columns:
            print(f"  ✓ {col_name} ({col_type})")

        print("\n📋 Tablas en la base de datos:")
        cursor.execute("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
        """)

        tables = cursor.fetchall()
        for table in tables:
            print(f"  ✓ {table[0]}")

        print("\n" + "="*60)
        print("✅ MIGRACIÓN COMPLETADA EXITOSAMENTE")
        print("="*60 + "\n")

        return True

    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error en la migración: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    success = migrate_full_schema()
    exit(0 if success else 1)
