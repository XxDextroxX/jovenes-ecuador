#!/usr/bin/env python3
"""
Aplica migración para agregar columnas de detección de duplicados
"""

import psycopg2
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

def run_migration():
    """Ejecuta la migración de content_hash"""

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
        print("🔄 Aplicando migración: Detección de duplicados")
        print("=" * 60)

        # Leer archivo SQL
        sql_file = Path(__file__).parent / 'migrate_add_content_hash.sql'

        if not sql_file.exists():
            print(f"❌ No se encontró {sql_file}")
            return

        with open(sql_file, 'r', encoding='utf-8') as f:
            sql = f.read()

        # Ejecutar migración
        cursor.execute(sql)
        conn.commit()

        print("✅ Migración aplicada exitosamente")
        print()
        print("📋 Columnas agregadas:")
        print("   - content_hash: VARCHAR(64) con índice único")
        print("   - duplicate_of: INTEGER (referencia al artículo original)")
        print()
        print("🔍 Verificando cambios...")

        # Verificar columnas
        cursor.execute("""
            SELECT
                column_name,
                data_type,
                is_nullable
            FROM information_schema.columns
            WHERE table_name = 'articles'
            AND column_name IN ('content_hash', 'duplicate_of')
            ORDER BY column_name
        """)

        results = cursor.fetchall()

        for col in results:
            print(f"   ✓ {col[0]:20} - {col[1]:15} - Nullable: {col[2]}")

        # Verificar índices
        cursor.execute("""
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE tablename = 'articles'
            AND indexname LIKE '%content_hash%'
        """)

        indexes = cursor.fetchall()
        if indexes:
            print()
            print("📊 Índices creados:")
            for idx in indexes:
                print(f"   ✓ {idx[0]}")

    except Exception as e:
        conn.rollback()
        print(f"❌ Error al aplicar migración: {e}")
        raise

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    run_migration()
