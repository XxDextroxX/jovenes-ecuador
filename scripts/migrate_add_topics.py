"""
Migración: Agregar columnas para Topic Modeling
Agrega topic_id, topic_probability, topics_analyzed a la tabla articles
"""

import os
import sys
from pathlib import Path
import psycopg2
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


def run_migration():
    """Ejecuta la migración"""
    print("=" * 60)
    print("MIGRACIÓN: Agregar columnas para Topic Modeling")
    print("=" * 60)

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 1. Agregar columnas
        print("\n1. Agregando columnas...")
        cursor.execute("""
            ALTER TABLE articles
            ADD COLUMN IF NOT EXISTS topic_id INTEGER,
            ADD COLUMN IF NOT EXISTS topic_probability FLOAT,
            ADD COLUMN IF NOT EXISTS topics_analyzed BOOLEAN DEFAULT FALSE;
        """)
        conn.commit()
        print("   ✓ Columnas agregadas")

        # 2. Crear índices
        print("\n2. Creando índices...")
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_articles_topics_analyzed ON articles(topics_analyzed);
            CREATE INDEX IF NOT EXISTS idx_articles_topic_id ON articles(topic_id);
        """)
        conn.commit()
        print("   ✓ Índices creados")

        # 3. Actualizar artículos existentes
        print("\n3. Actualizando artículos existentes...")
        cursor.execute("""
            UPDATE articles
            SET topics_analyzed = FALSE
            WHERE topics_analyzed IS NULL;
        """)
        conn.commit()
        print("   ✓ Artículos actualizados")

        # 4. Verificar
        print("\n4. Verificando resultados...")
        cursor.execute("""
            SELECT
                COUNT(*) as total_articles,
                COUNT(*) FILTER (WHERE topics_analyzed = TRUE) as analyzed,
                COUNT(*) FILTER (WHERE topics_analyzed = FALSE OR topics_analyzed IS NULL) as pending
            FROM articles
            WHERE content IS NOT NULL AND content != '';
        """)

        result = cursor.fetchone()
        total, analyzed, pending = result

        print("\n" + "=" * 60)
        print("RESULTADOS:")
        print("=" * 60)
        print(f"Total artículos con contenido: {total}")
        print(f"Analizados para temas:        {analyzed}")
        print(f"Pendientes para análisis:     {pending}")
        print("=" * 60)

        if pending >= 15:
            print("\n✅ Hay suficientes artículos para Topic Modeling (mínimo 15)")
        elif pending > 0:
            print(f"\n⚠️  Solo hay {pending} artículos. Se necesitan al menos 15 para un análisis confiable.")
        else:
            print("\n✅ Todos los artículos ya han sido analizados")

        print("\n✅ Migración completada exitosamente")

    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error en la migración: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        cursor.close()
        conn.close()

    return True


if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
