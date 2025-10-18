"""
Script para inicializar la base de datos y crear tablas desde schema.sql
"""

import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

ROOT_DIR = Path(__file__).parent.parent


def init_database():
    """Inicializa la base de datos y crea las tablas"""

    # Configuración de PostgreSQL
    db_config = {
        'host': os.getenv('POSTGRES_HOST', 'postgres'),
        'port': os.getenv('POSTGRES_PORT', '5432'),
        'user': os.getenv('POSTGRES_USER', 'newsuser'),
        'password': os.getenv('POSTGRES_PASSWORD', 'newspass123')
    }

    db_name = os.getenv('POSTGRES_DB', 'newsdb')

    print(f"\n{'='*60}")
    print("INICIALIZANDO BASE DE DATOS")
    print(f"{'='*60}\n")

    try:
        # Conectar a PostgreSQL (sin especificar base de datos)
        print(f"Conectando a PostgreSQL en {db_config['host']}:{db_config['port']}...")
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database='postgres'  # Conectar a la BD por defecto
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Verificar si la base de datos existe
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
        exists = cursor.fetchone()

        if not exists:
            print(f"Creando base de datos '{db_name}'...")
            cursor.execute(f"CREATE DATABASE {db_name}")
            print(f"✓ Base de datos '{db_name}' creada exitosamente")
        else:
            print(f"✓ Base de datos '{db_name}' ya existe")

        cursor.close()
        conn.close()

        # Conectar a la base de datos específica
        print(f"\nConectando a base de datos '{db_name}'...")
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_name
        )
        cursor = conn.cursor()

        # Leer y ejecutar schema.sql
        schema_path = ROOT_DIR / 'database' / 'schema.sql'

        if schema_path.exists():
            print(f"Ejecutando schema.sql...")
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()

            cursor.execute(schema_sql)
            conn.commit()
            print("✓ Schema ejecutado exitosamente")

            # Verificar tablas creadas
            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
            """)
            tables = cursor.fetchall()

            print(f"\nTablas en la base de datos:")
            for table in tables:
                print(f"  - {table[0]}")
        else:
            print(f"⚠ Archivo schema.sql no encontrado en {schema_path}")

        cursor.close()
        conn.close()

        print(f"\n{'='*60}")
        print("✓ INICIALIZACIÓN COMPLETADA")
        print(f"{'='*60}\n")

        return True

    except Exception as e:
        print(f"\n✗ Error al inicializar base de datos: {e}")
        return False


if __name__ == "__main__":
    success = init_database()
    sys.exit(0 if success else 1)
