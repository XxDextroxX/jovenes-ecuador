"""
Script de migración para agregar columnas de OpenRouter (3 modelos)
Ejecutar SOLO UNA VEZ
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def migrate():
    """Agrega columnas para los 3 modelos de OpenRouter"""

    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )

    cursor = conn.cursor()

    print("🔄 Iniciando migración...")

    # Columnas a agregar para cada modelo
    models = ['xiaomi', 'nvidia', 'allen']

    for model in models:
        print(f"\n📊 Agregando columnas para {model.upper()}...")

        # Tipo de exploitation
        try:
            cursor.execute(f"""
                ALTER TABLE articles
                ADD COLUMN IF NOT EXISTS exploitation_{model}_type TEXT;
            """)
            print(f"  ✓ exploitation_{model}_type")
        except Exception as e:
            print(f"  ⚠️ exploitation_{model}_type: {e}")

        # Confianza
        try:
            cursor.execute(f"""
                ALTER TABLE articles
                ADD COLUMN IF NOT EXISTS exploitation_{model}_confidence REAL;
            """)
            print(f"  ✓ exploitation_{model}_confidence")
        except Exception as e:
            print(f"  ⚠️ exploitation_{model}_confidence: {e}")

        # Analyzed flag
        try:
            cursor.execute(f"""
                ALTER TABLE articles
                ADD COLUMN IF NOT EXISTS exploitation_{model}_analyzed BOOLEAN DEFAULT FALSE;
            """)
            print(f"  ✓ exploitation_{model}_analyzed")
        except Exception as e:
            print(f"  ⚠️ exploitation_{model}_analyzed: {e}")

        # Justificación
        try:
            cursor.execute(f"""
                ALTER TABLE articles
                ADD COLUMN IF NOT EXISTS exploitation_{model}_justification TEXT;
            """)
            print(f"  ✓ exploitation_{model}_justification")
        except Exception as e:
            print(f"  ⚠️ exploitation_{model}_justification: {e}")

        # Keywords
        try:
            cursor.execute(f"""
                ALTER TABLE articles
                ADD COLUMN IF NOT EXISTS exploitation_{model}_keywords TEXT[];
            """)
            print(f"  ✓ exploitation_{model}_keywords")
        except Exception as e:
            print(f"  ⚠️ exploitation_{model}_keywords: {e}")

        # Timestamp
        try:
            cursor.execute(f"""
                ALTER TABLE articles
                ADD COLUMN IF NOT EXISTS exploitation_{model}_analyzed_at TIMESTAMP;
            """)
            print(f"  ✓ exploitation_{model}_analyzed_at")
        except Exception as e:
            print(f"  ⚠️ exploitation_{model}_analyzed_at: {e}")

        # Índices
        try:
            cursor.execute(f"""
                CREATE INDEX IF NOT EXISTS idx_articles_exploitation_{model}_type
                ON articles(exploitation_{model}_type);
            """)
            print(f"  ✓ Índice exploitation_{model}_type")
        except Exception as e:
            print(f"  ⚠️ Índice: {e}")

        try:
            cursor.execute(f"""
                CREATE INDEX IF NOT EXISTS idx_articles_exploitation_{model}_analyzed
                ON articles(exploitation_{model}_analyzed);
            """)
            print(f"  ✓ Índice exploitation_{model}_analyzed")
        except Exception as e:
            print(f"  ⚠️ Índice: {e}")

    # Crear vista de comparación
    print("\n📊 Creando vista de comparación de modelos...")
    try:
        cursor.execute("""
            CREATE OR REPLACE VIEW v_model_comparison AS
            SELECT
                a.id,
                a.url,
                a.newspaper,
                a.title,
                a.date_published,
                a.word_count,
                a.content,
                -- Perplexity (sin justification porque no existe en BD original)
                a.exploitation_type as perplexity_type,
                a.exploitation_confidence as perplexity_confidence,
                a.exploitation_analyzed as perplexity_analyzed,
                NULL as perplexity_justification,
                -- Xiaomi
                a.exploitation_xiaomi_type as xiaomi_type,
                a.exploitation_xiaomi_confidence as xiaomi_confidence,
                a.exploitation_xiaomi_analyzed as xiaomi_analyzed,
                a.exploitation_xiaomi_justification as xiaomi_justification,
                -- Nvidia
                a.exploitation_nvidia_type as nvidia_type,
                a.exploitation_nvidia_confidence as nvidia_confidence,
                a.exploitation_nvidia_analyzed as nvidia_analyzed,
                a.exploitation_nvidia_justification as nvidia_justification,
                -- Allen (Mistral)
                a.exploitation_allen_type as mistral_type,
                a.exploitation_allen_confidence as mistral_confidence,
                a.exploitation_allen_analyzed as mistral_analyzed,
                a.exploitation_allen_justification as mistral_justification,
                -- Comparación
                CASE
                    WHEN a.exploitation_type = a.exploitation_xiaomi_type
                     AND a.exploitation_type = a.exploitation_nvidia_type
                     AND a.exploitation_type = a.exploitation_allen_type
                    THEN TRUE
                    ELSE FALSE
                END as all_models_agree,
                -- Cuenta cuántos modelos han analizado
                (CASE WHEN a.exploitation_analyzed THEN 1 ELSE 0 END +
                 CASE WHEN a.exploitation_xiaomi_analyzed THEN 1 ELSE 0 END +
                 CASE WHEN a.exploitation_nvidia_analyzed THEN 1 ELSE 0 END +
                 CASE WHEN a.exploitation_allen_analyzed THEN 1 ELSE 0 END) as models_analyzed_count
            FROM articles a
            WHERE a.content IS NOT NULL;
        """)
        print("  ✓ Vista v_model_comparison creada")
    except Exception as e:
        print(f"  ⚠️ Error creando vista: {e}")

    # Commit cambios
    conn.commit()
    cursor.close()
    conn.close()

    print("\n✅ Migración completada exitosamente!")
    print("\n📝 Resumen:")
    print(f"  • Agregadas {len(models)} modelos de OpenRouter")
    print(f"  • {len(models) * 6} nuevas columnas por modelo")
    print(f"  • Vista v_model_comparison creada")
    print("\n💡 Ahora puedes usar OpenRouter para etiquetar artículos")


if __name__ == "__main__":
    migrate()
