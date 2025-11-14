#!/usr/bin/env python3
"""
Script para vaciar la base de datos PostgreSQL
Mantiene la estructura de las tablas pero elimina todos los datos
"""

import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def clear_database():
    """Vacía todas las tablas de la base de datos"""

    # Conectar a PostgreSQL
    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', 5432),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )

    cursor = conn.cursor()

    try:
        print("🗑️  Vaciando base de datos...")
        print("=" * 60)

        # Desactivar foreign keys temporalmente
        cursor.execute("SET session_replication_role = 'replica';")

        # Vaciar tablas en orden (de dependientes a principales)
        tables = [
            ('training_framing', 'Etiquetas de entrenamiento de framing'),
            ('topics', 'Análisis de topics (BERTopic)'),
            ('articles', 'Artículos de noticias'),
            # ('keywords', 'Keywords') # Comentado para mantener las keywords
        ]

        for table_name, description in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            count_before = cursor.fetchone()[0]

            cursor.execute(f"TRUNCATE TABLE {table_name} CASCADE;")

            print(f"✓ {table_name:20} - {description:40} ({count_before} registros eliminados)")

        # Reactivar foreign keys
        cursor.execute("SET session_replication_role = 'origin';")

        conn.commit()

        print("=" * 60)
        print("✅ Base de datos vaciada exitosamente")
        print()
        print("📊 Estado actual:")

        # Verificar estado final
        for table_name, description in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            count = cursor.fetchone()[0]
            print(f"   {table_name:20} - {count} registros")

        # Verificar keywords (no se eliminan por defecto)
        cursor.execute("SELECT COUNT(*) FROM keywords;")
        keywords_count = cursor.fetchone()[0]
        print(f"   {'keywords':20} - {keywords_count} registros (mantenidos)")

    except Exception as e:
        conn.rollback()
        print(f"❌ Error al vaciar base de datos: {e}")
        raise

    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    import sys

    # Pedir confirmación
    print("⚠️  ADVERTENCIA: Este script eliminará TODOS los datos de las tablas:")
    print("   - articles (artículos de noticias)")
    print("   - training_framing (etiquetas de entrenamiento)")
    print("   - topics (análisis de topics)")
    print()
    print("   Las keywords se mantendrán intactas.")
    print()

    respuesta = input("¿Estás seguro de continuar? (escribe 'SI' para confirmar): ")

    if respuesta.strip().upper() == 'SI':
        clear_database()
    else:
        print("❌ Operación cancelada")
        sys.exit(1)
