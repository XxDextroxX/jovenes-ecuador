"""
Script para exportar reporte completo de artículos
con TODAS las etiquetas (exploitation + multidimensional).

Genera archivo Excel (.xlsx) con:
- Información del artículo (título, contenido, periódico, fecha)
- Etiquetas de exploitation (Perplexity, Xiaomi, Nvidia, Mistral)
- Etiqueta manual
- Análisis multidimensional (4 dimensiones con razones)

Uso:
    docker exec news-streamlit python scripts/export_complete_report.py
"""

import os
import sys
import psycopg2
import pandas as pd
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))
load_dotenv()

DB_CONFIG = {
    "host":     os.getenv("POSTGRES_HOST", "postgres"),
    "port":     os.getenv("POSTGRES_PORT", "5432"),
    "database": os.getenv("POSTGRES_DB",   "newsdb"),
    "user":     os.getenv("POSTGRES_USER", "newsuser"),
    "password": os.getenv("POSTGRES_PASSWORD", "newspass123"),
}

OUTPUT_DIR = ROOT_DIR / "exports"
OUTPUT_DIR.mkdir(exist_ok=True)


def get_conn():
    return psycopg2.connect(**DB_CONFIG)


def export_complete_report():
    """Exporta reporte completo con todas las etiquetas"""

    conn = get_conn()

    print("=" * 70)
    print("  EXPORTACIÓN DE REPORTE COMPLETO")
    print("=" * 70)
    print("\nCargando datos de la base de datos...")

    # Query completa con TODAS las columnas
    query = """
        SELECT
            id,
            url,
            newspaper,
            title,
            author,
            date_published,
            content,
            word_count,
            search_query,

            -- Etiquetas automáticas de exploitation
            exploitation_type AS perplexity_exploitation,
            exploitation_confidence AS perplexity_confidence,
            exploitation_justification AS perplexity_justification,

            exploitation_xiaomi_type AS xiaomi_exploitation,
            exploitation_xiaomi_confidence AS xiaomi_confidence,

            exploitation_nvidia_type AS nvidia_exploitation,
            exploitation_nvidia_confidence AS nvidia_confidence,

            exploitation_allen_type AS mistral_exploitation,
            exploitation_allen_confidence AS mistral_confidence,

            -- Etiqueta manual
            manual_label,

            -- Análisis multidimensional
            relevance AS multidim_relevance,
            relevance_reason AS multidim_relevance_reason,

            tragedy_impact AS multidim_tragedy_type,
            tragedy_reason AS multidim_tragedy_reason,

            economic_loss AS multidim_economic_loss,
            economic_loss_reason AS multidim_economic_loss_reason,

            youth_related AS multidim_youth_related,
            youth_reason AS multidim_youth_reason,

            multidim_analyzed,
            multidim_analyzed_at,

            -- Metadatos
            date_scraped,
            exploitation_analyzed,
            exploitation_analyzed_at

        FROM articles
        WHERE content IS NOT NULL
        ORDER BY id ASC
    """

    df = pd.read_sql(query, conn)
    conn.close()

    total = len(df)
    analyzed_expl = df['exploitation_analyzed'].sum()
    analyzed_multi = df['multidim_analyzed'].sum()
    labeled_manual = df['manual_label'].notna().sum()

    print(f"\n✅ Datos cargados:")
    print(f"   Total artículos          : {total}")
    print(f"   Con exploitation         : {analyzed_expl}")
    print(f"   Con análisis multidim.   : {analyzed_multi}")
    print(f"   Con etiqueta manual      : {labeled_manual}")

    # Convertir booleanos a texto legible
    df['multidim_relevance'] = df['multidim_relevance'].map({
        True: 'Sí', False: 'No', None: 'N/A'
    })
    df['multidim_economic_loss'] = df['multidim_economic_loss'].map({
        True: 'Sí', False: 'No', None: 'N/A'
    })
    df['multidim_youth_related'] = df['multidim_youth_related'].map({
        True: 'Sí', False: 'No', None: 'N/A'
    })

    # Limpiar valores None
    df = df.fillna('')

    # Generar nombre de archivo con timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"reporte_completo_{timestamp}.xlsx"
    filepath = OUTPUT_DIR / filename

    print(f"\n💾 Guardando archivo Excel...")
    print(f"   Ruta: {filepath}")

    # Exportar a Excel con formato
    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        # Hoja 1: Reporte completo
        df.to_excel(writer, sheet_name='Reporte Completo', index=False)

        # Hoja 2: Solo artículos con análisis multidimensional
        df_multi = df[df['multidim_analyzed'] == True].copy()
        df_multi.to_excel(writer, sheet_name='Con Análisis Multidim', index=False)

        # Hoja 3: Resumen estadístico
        stats_data = {
            'Métrica': [
                'Total artículos',
                'Con exploitation automático',
                'Con etiqueta manual',
                'Con análisis multidimensional',
                '',
                'Etiquetas exploitation:',
                '  - Perplexity',
                '  - Xiaomi',
                '  - Nvidia',
                '  - Mistral',
                '',
                'Análisis multidimensional:',
                '  - Relevantes',
                '  - Con pérdida económica',
                '  - Relacionados con jóvenes',
                '  - Con tragedia',
            ],
            'Cantidad': [
                total,
                analyzed_expl,
                labeled_manual,
                analyzed_multi,
                '',
                '',
                (df['perplexity_exploitation'] != '').sum(),
                (df['xiaomi_exploitation'] != '').sum(),
                (df['nvidia_exploitation'] != '').sum(),
                (df['mistral_exploitation'] != '').sum(),
                '',
                '',
                (df['multidim_relevance'] == 'Sí').sum(),
                (df['multidim_economic_loss'] == 'Sí').sum(),
                (df['multidim_youth_related'] == 'Sí').sum(),
                (df['multidim_tragedy_type'] != '').sum() - (df['multidim_tragedy_type'] == 'No').sum(),
            ]
        }

        df_stats = pd.DataFrame(stats_data)
        df_stats.to_excel(writer, sheet_name='Estadísticas', index=False)

    print(f"\n✅ Archivo generado exitosamente:")
    print(f"   📁 {filepath}")
    print(f"   📊 {total} artículos exportados")
    print(f"   📄 3 hojas: Reporte Completo, Con Análisis Multidim, Estadísticas")

    # También generar CSV para compatibilidad
    csv_filename = f"reporte_completo_{timestamp}.csv"
    csv_filepath = OUTPUT_DIR / csv_filename
    df.to_csv(csv_filepath, index=False, encoding='utf-8-sig')

    print(f"\n✅ También generado CSV:")
    print(f"   📁 {csv_filepath}")

    print(f"\n{'='*70}")
    print("  EXPORTACIÓN COMPLETADA")
    print(f"{'='*70}\n")

    return filepath, csv_filepath


if __name__ == "__main__":
    export_complete_report()
