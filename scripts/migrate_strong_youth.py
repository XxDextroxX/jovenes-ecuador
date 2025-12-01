# -*- coding: utf-8 -*-
"""
Migration: Actualizar keywords para STRONG-YOUTH y crear tabla outlets
"""

import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def migrate():
    """Actualiza keywords y crea tabla outlets"""

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )

    cursor = conn.cursor()

    try:
        print("= Iniciando migraci�n: STRONG-YOUTH keywords y outlets...")

        # Crear tabla de outlets
        print("  � Creando tabla research_outlets...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS research_outlets (
                id SERIAL PRIMARY KEY,
                name VARCHAR(200) NOT NULL UNIQUE,
                url VARCHAR(500),
                type VARCHAR(50) NOT NULL,
                region VARCHAR(100),
                scraping_enabled BOOLEAN DEFAULT TRUE,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Insertar keywords adicionales para STRONG-YOUTH
        print("  � Actualizando keywords para STRONG-YOUTH...")

        new_keywords = [
            # Online Loan
            ('paylater', 'financiero'),
            ('buy now pay later', 'financiero'),
            ('cr�dito digital', 'financiero'),
            ('cr�dito express', 'financiero'),
            ('pr�stamo r�pido', 'financiero'),
            ('dinero urgente', 'financiero'),
            ('microcr�dito online', 'financiero'),
            ('deuda digital', 'financiero'),
            ('compre ahora pague despu�s', 'financiero'),

            # Gambling
            ('betplay', 'financiero'),
            ('codere', 'financiero'),
            ('rushbet', 'financiero'),
            ('wplay', 'financiero'),
            ('bet365', 'financiero'),
            ('tragamonedas', 'financiero'),
            ('slots', 'financiero'),
            ('ludopat�a', 'financiero'),

            # Investment Fraud
            ('trading falso', 'financiero'),
            ('multinivel fraudulento', 'financiero'),
            ('inversi�n no regulada', 'financiero'),

            # In-game Purchase
            ('free fire', 'tecnolog�a'),
            ('diamantes free fire', 'tecnolog�a'),
            ('robux', 'tecnolog�a'),
            ('v-bucks', 'tecnolog�a'),
            ('loot boxes', 'tecnolog�a'),
            ('gacha', 'tecnolog�a'),
            ('pase de batalla', 'tecnolog�a'),
            ('skins juego', 'tecnolog�a'),
            ('microtransacciones', 'tecnolog�a'),
            ('compras in-app', 'tecnolog�a'),
            ('pay to win', 'tecnolog�a'),
            ('gasto excesivo gaming', 'tecnolog�a'),
        ]

        inserted_count = 0
        for keyword, category in new_keywords:
            cursor.execute("""
                INSERT INTO keywords (keyword, category, created_by)
                VALUES (%s, %s, 'strong-youth')
                ON CONFLICT (keyword) DO NOTHING
            """, (keyword, category))
            if cursor.rowcount > 0:
                inserted_count += 1

        print(f"   {inserted_count} nuevos keywords agregados")

        # Insertar outlets
        print("  � Insertando outlets...")

        outlets = [
            # Nacionales
            ('El Comercio', 'https://www.elcomercio.com', 'national', None),
            ('El Universo', 'https://www.eluniverso.com', 'national', None),
            ('El Tel�grafo', 'https://www.eltelegrafo.com.ec', 'national', None),
            ('Primicias', 'https://www.primicias.ec', 'national', None),
            ('GK', 'https://gk.city', 'national', None),
            ('Plan V', 'https://www.planv.com.ec', 'national', None),
            ('Expreso', 'https://www.expreso.ec', 'national', None),
            ('La Hora Nacional', 'https://www.lahora.com.ec', 'national', None),

            # Regionales
            ('El Mercurio - Cuenca', 'https://www.elmercurio.com.ec', 'regional', 'Azuay'),
            ('Diario Correo - Machala', 'https://www.diariocorreo.com.ec', 'regional', 'El Oro'),
            ('El Norte - Ibarra', 'https://www.elnorte.ec', 'regional', 'Imbabura'),
        ]

        outlets_inserted = 0
        for name, url, outlet_type, region in outlets:
            cursor.execute("""
                INSERT INTO research_outlets (name, url, type, region)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (name) DO NOTHING
            """, (name, url, outlet_type, region))
            if cursor.rowcount > 0:
                outlets_inserted += 1

        print(f"   {outlets_inserted} outlets insertados")

        conn.commit()

        # Resumen final
        cursor.execute("SELECT COUNT(*) FROM keywords")
        total_keywords = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM research_outlets")
        total_outlets = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM research_outlets WHERE type = 'national'")
        national_outlets = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM research_outlets WHERE type = 'regional'")
        regional_outlets = cursor.fetchone()[0]

        print(f"\n Migraci�n completada exitosamente!")
        print(f"=� Total keywords: {total_keywords}")
        print(f"=� Total outlets: {total_outlets}")
        print(f"   - Nacionales: {national_outlets}")
        print(f"   - Regionales: {regional_outlets}")

    except Exception as e:
        conn.rollback()
        print(f"L Error en la migraci�n: {e}")
        raise

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    migrate()
