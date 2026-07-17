"""
Módulo de transcripción de videos usando Whisper de OpenAI

Descarga el audio de YouTube y lo transcribe usando Whisper API.
Más confiable que youtube-transcript-api.

Requisitos:
- pip install yt-dlp openai
- OPENAI_API_KEY en .env

Costo: ~$0.006 por minuto de audio
"""

import os
import tempfile
from typing import Dict, Optional
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class WhisperTranscriber:
    """Transcriptor de videos usando Whisper de OpenAI"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: OpenAI API key (opcional, lee de .env)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')

        if not self.api_key:
            raise ValueError("OpenAI API key no configurada")

        self.client = OpenAI(api_key=self.api_key)

    def download_audio(self, video_url: str, output_dir: Optional[str] = None) -> Dict:
        """
        Descarga el audio de un video de YouTube

        Args:
            video_url: URL del video de YouTube
            output_dir: Directorio de salida (usa temp si no se especifica)

        Returns:
            Dict con resultado
        """
        try:
            import yt_dlp
        except ImportError:
            return {
                'success': False,
                'error': 'yt-dlp no instalado. Ejecuta: pip install yt-dlp'
            }

        try:
            # Configurar directorio de salida
            if output_dir is None:
                output_dir = tempfile.gettempdir()

            output_template = os.path.join(output_dir, '%(id)s.%(ext)s')

            # Opciones de descarga (bitrate reducido para evitar límite de 25MB)
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '64',  # Reducido de 192 a 64kbps (suficiente para voz)
                }],
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
            }

            # Descargar
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(video_url, download=True)
                video_id = info['id']

                # Construir path del archivo
                audio_file = os.path.join(output_dir, f"{video_id}.mp3")

                return {
                    'success': True,
                    'audio_file': audio_file,
                    'video_id': video_id,
                    'duration': info.get('duration', 0),
                    'title': info.get('title', '')
                }

        except Exception as e:
            return {
                'success': False,
                'error': f'Error al descargar audio: {str(e)}'
            }

    def split_audio(self, audio_file: str, chunk_duration: int = 600) -> list:
        """
        Divide un archivo de audio en chunks más pequeños

        Args:
            audio_file: Path al archivo de audio
            chunk_duration: Duración de cada chunk en segundos (default 10 min)

        Returns:
            Lista de paths a los chunks
        """
        try:
            import subprocess

            # Obtener duración total
            cmd = [
                'ffprobe', '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                audio_file
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            total_duration = float(result.stdout.strip())

            # Calcular número de chunks
            num_chunks = int(total_duration / chunk_duration) + 1

            chunks = []
            base_name = os.path.splitext(audio_file)[0]

            for i in range(num_chunks):
                start_time = i * chunk_duration
                chunk_file = f"{base_name}_chunk_{i}.mp3"

                # Extraer chunk con ffmpeg
                cmd = [
                    'ffmpeg', '-i', audio_file,
                    '-ss', str(start_time),
                    '-t', str(chunk_duration),
                    '-acodec', 'copy',
                    '-y',  # Sobrescribir
                    chunk_file
                ]

                subprocess.run(cmd, capture_output=True, timeout=60)

                if os.path.exists(chunk_file):
                    chunks.append(chunk_file)

            return chunks

        except Exception as e:
            print(f"Error dividiendo audio: {e}")
            return []

    def transcribe_audio(self, audio_file: str, language: str = 'es') -> Dict:
        """
        Transcribe un archivo de audio usando Whisper
        Si el archivo es >25MB, lo divide en chunks

        Args:
            audio_file: Path al archivo de audio
            language: Código de idioma (es, en, etc.)

        Returns:
            Dict con transcripción
        """
        try:
            # Verificar que el archivo existe
            if not os.path.exists(audio_file):
                return {
                    'success': False,
                    'error': f'Archivo no encontrado: {audio_file}'
                }

            # Verificar tamaño
            file_size = os.path.getsize(audio_file)
            max_size = 25 * 1024 * 1024

            # Si es muy grande, dividir en chunks
            if file_size > max_size:
                print(f"⚠️ Archivo grande ({file_size / 1024 / 1024:.1f}MB), dividiendo en chunks...")

                chunks = self.split_audio(audio_file)

                if not chunks:
                    return {
                        'success': False,
                        'error': f'No se pudo dividir el archivo de {file_size / 1024 / 1024:.1f}MB'
                    }

                # Transcribir cada chunk
                all_text = []
                total_duration = 0

                for i, chunk_file in enumerate(chunks):
                    print(f"  Transcribiendo chunk {i+1}/{len(chunks)}...")

                    with open(chunk_file, 'rb') as audio:
                        transcript = self.client.audio.transcriptions.create(
                            model="whisper-1",
                            file=audio,
                            language=language,
                            response_format="verbose_json"
                        )

                    all_text.append(transcript.text)
                    total_duration += transcript.duration

                    # Limpiar chunk
                    try:
                        os.remove(chunk_file)
                    except:
                        pass

                return {
                    'success': True,
                    'text': ' '.join(all_text),
                    'language': language,
                    'duration': total_duration,
                    'segments': [],
                    'chunks_processed': len(chunks)
                }

            # Transcribir normalmente si es <25MB
            with open(audio_file, 'rb') as audio:
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio,
                    language=language,
                    response_format="verbose_json"
                )

            return {
                'success': True,
                'text': transcript.text,
                'language': transcript.language,
                'duration': transcript.duration,
                'segments': transcript.segments if hasattr(transcript, 'segments') else []
            }

        except Exception as e:
            return {
                'success': False,
                'error': f'Error al transcribir: {str(e)}'
            }

    def transcribe_youtube_video(self, video_url: str, cleanup: bool = True) -> Dict:
        """
        Transcribe un video de YouTube completo

        Args:
            video_url: URL del video
            cleanup: Si eliminar el audio después de transcribir

        Returns:
            Dict con transcripción completa
        """
        try:
            # Descargar audio
            download_result = self.download_audio(video_url)

            if not download_result['success']:
                return download_result

            audio_file = download_result['audio_file']

            # Transcribir
            transcribe_result = self.transcribe_audio(audio_file)

            # Limpiar archivo temporal
            if cleanup and os.path.exists(audio_file):
                try:
                    os.remove(audio_file)
                except Exception as e:
                    print(f"⚠️ No se pudo eliminar {audio_file}: {e}")

            if not transcribe_result['success']:
                return transcribe_result

            return {
                'success': True,
                'video_id': download_result['video_id'],
                'title': download_result['title'],
                'transcript': transcribe_result['text'],
                'language': transcribe_result['language'],
                'duration': transcribe_result['duration']
            }

        except Exception as e:
            return {
                'success': False,
                'error': f'Error: {str(e)}'
            }


# Test
if __name__ == "__main__":
    transcriber = WhisperTranscriber()

    # Test con video corto
    result = transcriber.transcribe_youtube_video(
        'https://www.youtube.com/watch?v=xIQmN5soKss'
    )

    if result['success']:
        print("✅ Transcripción exitosa")
        print(f"  Video: {result['title']}")
        print(f"  Duración: {result['duration']:.1f}s")
        print(f"  Idioma: {result['language']}")
        print(f"  Texto ({len(result['transcript'])} chars):")
        print(f"    {result['transcript'][:200]}...")
    else:
        print(f"❌ Error: {result['error']}")
