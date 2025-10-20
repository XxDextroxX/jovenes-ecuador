"""
Script de migración para agregar tabla training_framing para FASE 4
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def migrate():
    """Agrega tabla training_framing sin perder datos existentes"""

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST'),
        port=os.getenv('POSTGRES_PORT'),
        database=os.getenv('POSTGRES_DB'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD')
    )

    cursor = conn.cursor()

    try:
        print("🔧 Iniciando migración para FASE 4: Framing Analysis...")

        # Crear tabla de etiquetado manual
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS training_framing (
                id SERIAL PRIMARY KEY,
                article_id INTEGER REFERENCES articles(id) ON DELETE CASCADE,
                frame_label TEXT NOT NULL,
                labeled_by TEXT DEFAULT 'manual',
                labeled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                confidence TEXT DEFAULT 'high',
                notes TEXT,
                UNIQUE(article_id)
            );
        """)
        print("✅ Tabla training_framing creada")

        # Crear índices para tabla de entrenamiento
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_training_framing_article
            ON training_framing(article_id);
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_training_framing_label
            ON training_framing(frame_label);
        """)
        print("✅ Índices creados")

        # Verificar que columnas de framing existan en articles
        cursor.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'articles'
            AND column_name IN ('frame', 'frame_confidence', 'frame_analyzed');
        """)
        existing_cols = [row[0] for row in cursor.fetchall()]

        if 'frame' not in existing_cols:
            cursor.execute("ALTER TABLE articles ADD COLUMN frame TEXT;")
            print("✅ Columna 'frame' agregada a articles")

        if 'frame_confidence' not in existing_cols:
            cursor.execute("ALTER TABLE articles ADD COLUMN frame_confidence REAL;")
            print("✅ Columna 'frame_confidence' agregada a articles")

        if 'frame_analyzed' not in existing_cols:
            cursor.execute("ALTER TABLE articles ADD COLUMN frame_analyzed BOOLEAN DEFAULT FALSE;")
            print("✅ Columna 'frame_analyzed' agregada a articles")

        # Agregar comentarios
        cursor.execute("""
            COMMENT ON TABLE training_framing IS
            'Artículos etiquetados manualmente para entrenamiento del clasificador de framing';
        """)

        cursor.execute("""
            COMMENT ON COLUMN training_framing.frame_label IS
            'Etiqueta: victimization, responsibility, both, none';
        """)

        conn.commit()
        print("✅ Migración completada exitosamente")

        # Mostrar estadísticas
        cursor.execute("SELECT COUNT(*) FROM articles;")
        total_articles = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM training_framing;")
        labeled_articles = cursor.fetchone()[0]

        print(f"\n📊 Estadísticas:")
        print(f"   - Total artículos: {total_articles}")
        print(f"   - Artículos etiquetados: {labeled_articles}")

    except Exception as e:
        conn.rollback()
        print(f"❌ Error durante migración: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    migrate()
