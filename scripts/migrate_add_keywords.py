"""
Script de migración para crear tabla keywords con keywords por defecto
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def migrate():
    """Crea tabla keywords e inserta keywords por defecto"""

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST'),
        port=os.getenv('POSTGRES_PORT'),
        database=os.getenv('POSTGRES_DB'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD')
    )

    cursor = conn.cursor()

    try:
        print("🔧 Iniciando migración para tabla keywords...")

        # Crear tabla de keywords
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS keywords (
                id SERIAL PRIMARY KEY,
                keyword TEXT NOT NULL UNIQUE,
                category TEXT DEFAULT 'general',
                active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT DEFAULT 'system',
                usage_count INTEGER DEFAULT 0,
                last_used TIMESTAMP NULL
            );
        """)
        print("✅ Tabla keywords creada")

        # Crear índices
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_keywords_active
            ON keywords(active);
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_keywords_category
            ON keywords(category);
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_keywords_keyword
            ON keywords(keyword);
        """)
        print("✅ Índices creados")

        # Insertar keywords por defecto
        keywords_default = [
            # Problemáticas financieras
            ('criptomoneda', 'financiero'),
            ('bitcoin', 'financiero'),
            ('préstamo informal', 'financiero'),
            ('gota a gota', 'financiero'),
            ('estafa piramidal', 'financiero'),
            ('pirámide financiera', 'financiero'),
            ('apuesta online', 'financiero'),
            ('casino online', 'financiero'),
            ('juego de azar', 'financiero'),
            ('deuda', 'financiero'),
            ('usura', 'financiero'),
            ('fraude financiero', 'financiero'),
            ('inversión fraudulenta', 'financiero'),
            ('esquema ponzi', 'financiero'),
            # Grupos demográficos
            ('jóvenes', 'demográfico'),
            ('adolescentes', 'demográfico'),
            ('juventud', 'demográfico'),
            ('estudiantes', 'demográfico'),
            ('millennials', 'demográfico'),
            ('generación z', 'demográfico'),
            ('gen z', 'demográfico'),
            ('universitarios', 'demográfico'),
        ]

        inserted_count = 0
        for keyword, category in keywords_default:
            try:
                cursor.execute("""
                    INSERT INTO keywords (keyword, category, created_by)
                    VALUES (%s, %s, 'system')
                    ON CONFLICT (keyword) DO NOTHING
                """, (keyword, category))
                if cursor.rowcount > 0:
                    inserted_count += 1
            except Exception as e:
                print(f"⚠️ Error insertando '{keyword}': {e}")

        print(f"✅ {inserted_count} keywords insertadas")

        # Agregar comentarios
        cursor.execute("""
            COMMENT ON TABLE keywords IS
            'Keywords dinámicas para búsqueda de noticias';
        """)

        cursor.execute("""
            COMMENT ON COLUMN keywords.active IS
            'Si la keyword está activa para búsquedas';
        """)

        cursor.execute("""
            COMMENT ON COLUMN keywords.usage_count IS
            'Número de veces que se ha usado en búsquedas';
        """)

        conn.commit()
        print("✅ Migración completada exitosamente")

        # Mostrar estadísticas
        cursor.execute("SELECT COUNT(*) FROM keywords")
        total_keywords = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM keywords WHERE active = TRUE")
        active_keywords = cursor.fetchone()[0]

        cursor.execute("""
            SELECT category, COUNT(*) as count
            FROM keywords
            GROUP BY category
            ORDER BY count DESC
        """)
        by_category = cursor.fetchall()

        print(f"\n📊 Estadísticas:")
        print(f"   - Total keywords: {total_keywords}")
        print(f"   - Keywords activas: {active_keywords}")
        print(f"\n   Por categoría:")
        for category, count in by_category:
            print(f"   - {category}: {count}")

    except Exception as e:
        conn.rollback()
        print(f"❌ Error durante migración: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    migrate()
