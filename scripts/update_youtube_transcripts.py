"""
Script para actualizar transcripciones de videos usando Whisper

Procesa videos que NO tienen transcripción y las agrega usando Whisper de OpenAI.
También clasifica los videos usando OpenAI.
"""

import sys
import os
from pathlib import Path

# Agregar directorio raíz al path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

import psycopg2
from modules.whisper_transcriber import WhisperTranscriber
from modules.openai_classifier import OpenAIClassifier
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


def update_video_transcripts(limit=10):
    """Actualiza transcripciones de videos sin transcripción"""

    print("🎥 Actualizando transcripciones de videos...")
    print()

    # Obtener videos sin transcripción
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT video_id, url, title
        FROM youtube_videos
        WHERE transcript_available = FALSE
           OR transcript IS NULL
        ORDER BY created_at DESC
        LIMIT %s
    """, (limit,))

    videos = cur.fetchall()
    cur.close()
    conn.close()

    if not videos:
        print("✅ Todos los videos ya tienen transcripción")
        return

    print(f"📋 Encontrados {len(videos)} videos sin transcripción\n")

    # Inicializar servicios
    transcriber = WhisperTranscriber()
    classifier = OpenAIClassifier()

    success_count = 0
    error_count = 0

    for i, (video_id, url, title) in enumerate(videos, 1):
        print(f"[{i}/{len(videos)}] {title[:60]}...")

        try:
            # Transcribir con Whisper
            print("  ⏳ Transcribiendo con Whisper...")
            result = transcriber.transcribe_youtube_video(url)

            if not result['success']:
                print(f"  ❌ Error: {result['error']}")
                error_count += 1
                continue

            transcript_text = result['transcript']
            transcript_lang = result['language']

            print(f"  ✅ Transcripción: {len(transcript_text)} caracteres")

            # Clasificar con OpenAI
            print("  ⏳ Clasificando con OpenAI...")
            classification = classifier.classify_exploitation(
                title=title,
                content=transcript_text[:5000]
            )

            if classification['success']:
                exploitation_type = classification['exploitation_type']
                exploitation_confidence = classification['confidence']
                exploitation_justification = classification['justification']
                print(f"  ✅ Clasificado: {exploitation_type} ({exploitation_confidence:.2f})")
            else:
                exploitation_type = None
                exploitation_confidence = None
                exploitation_justification = None
                print(f"  ⚠️ No se pudo clasificar")

            # Guardar en BD
            conn = get_db_connection()
            cur = conn.cursor()

            cur.execute("""
                UPDATE youtube_videos
                SET transcript = %s,
                    transcript_language = %s,
                    transcript_available = TRUE,
                    exploitation_type = %s,
                    exploitation_confidence = %s,
                    exploitation_justification = %s,
                    exploitation_analyzed = TRUE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE video_id = %s
            """, (
                transcript_text,
                transcript_lang,
                exploitation_type,
                exploitation_confidence,
                exploitation_justification,
                video_id
            ))

            conn.commit()
            cur.close()
            conn.close()

            print(f"  💾 Guardado\n")
            success_count += 1

        except Exception as e:
            print(f"  ❌ Error inesperado: {e}\n")
            error_count += 1

    print("=" * 60)
    print(f"✅ Completado: {success_count} éxitos, {error_count} errores")
    print("=" * 60)


if __name__ == "__main__":
    update_video_transcripts(limit=10)
