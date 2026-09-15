"""
Módulo para extracción de videos y transcripciones de YouTube.

Usa YouTube Data API v3 + youtube-transcript-api para obtener:
- Metadata de videos (título, canal, views, likes, etc.)
- Transcripciones automáticas en español
- Comentarios (opcional)

Requisitos:
- pip install youtube-transcript-api google-api-python-client
- YouTube API Key (gratis en Google Cloud Console)
"""

import os
import re
from typing import Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv

try:
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api._errors import (
        TranscriptsDisabled,
        NoTranscriptFound,
        VideoUnavailable
    )
    TRANSCRIPT_AVAILABLE = True
except ImportError:
    TRANSCRIPT_AVAILABLE = False
    print("⚠️ youtube-transcript-api no instalada. Ejecuta: pip install youtube-transcript-api")

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    YOUTUBE_API_AVAILABLE = True
except ImportError:
    YOUTUBE_API_AVAILABLE = False
    print("⚠️ google-api-python-client no instalada. Ejecuta: pip install google-api-python-client")

load_dotenv()


class YouTubeExtractor:
    """Extractor de videos y transcripciones de YouTube"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: YouTube Data API v3 key (opcional, lee de .env)
        """
        self.api_key = api_key or os.getenv('YOUTUBE_API_KEY')

        if YOUTUBE_API_AVAILABLE and self.api_key:
            self.youtube = build('youtube', 'v3', developerKey=self.api_key)
        else:
            self.youtube = None

    def extract_video_id(self, url: str) -> Optional[str]:
        """
        Extrae el video ID de una URL de YouTube.

        Args:
            url: URL de YouTube (varios formatos soportados)

        Returns:
            video_id o None si no se puede extraer

        Ejemplos:
            https://www.youtube.com/watch?v=dQw4w9WgXcQ → dQw4w9WgXcQ
            https://youtu.be/dQw4w9WgXcQ → dQw4w9WgXcQ
            https://www.youtube.com/embed/dQw4w9WgXcQ → dQw4w9WgXcQ
        """
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})'
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    def get_video_metadata(self, video_id: str) -> Dict:
        """
        Obtiene metadata de un video usando YouTube Data API.

        Args:
            video_id: ID del video de YouTube

        Returns:
            Dict con metadata del video
        """
        if not YOUTUBE_API_AVAILABLE:
            return {
                'success': False,
                'error': 'google-api-python-client no instalada'
            }

        if not self.youtube:
            return {
                'success': False,
                'error': 'YouTube API key no configurada. Agrega YOUTUBE_API_KEY al .env'
            }

        try:
            # Solicitar metadata
            response = self.youtube.videos().list(
                part='snippet,statistics,contentDetails',
                id=video_id
            ).execute()

            if not response.get('items'):
                return {
                    'success': False,
                    'error': 'Video no encontrado'
                }

            item = response['items'][0]
            snippet = item['snippet']
            statistics = item.get('statistics', {})
            content_details = item.get('contentDetails', {})

            # Parsear duración ISO 8601 (PT1H2M3S → segundos)
            duration_str = content_details.get('duration', 'PT0S')
            duration_seconds = self._parse_duration(duration_str)

            return {
                'success': True,
                'video_id': video_id,
                'title': snippet.get('title'),
                'description': snippet.get('description'),
                'channel_id': snippet.get('channelId'),
                'channel_title': snippet.get('channelTitle'),
                'published_at': snippet.get('publishedAt'),
                'duration_seconds': duration_seconds,
                'views': int(statistics.get('viewCount', 0)),
                'likes': int(statistics.get('likeCount', 0)),
                'comments_count': int(statistics.get('commentCount', 0)),
                'tags': snippet.get('tags', []),
                'category_id': snippet.get('categoryId')
            }

        except HttpError as e:
            return {
                'success': False,
                'error': f'Error de YouTube API: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error: {str(e)[:100]}'
            }

    def get_transcript(self, video_id: str, languages: List[str] = ['es', 'es-419', 'es-ES']) -> Dict:
        """
        Obtiene la transcripción de un video.

        Args:
            video_id: ID del video
            languages: Lista de idiomas preferidos (orden de prioridad)

        Returns:
            Dict con transcripción y metadata
        """
        if not TRANSCRIPT_AVAILABLE:
            return {
                'success': False,
                'error': 'youtube-transcript-api no instalada'
            }

        try:
            # Obtener transcripción
            transcript_list = YouTubeTranscriptApi.get_transcript(
                video_id,
                languages=languages
            )

            # Unir todo el texto
            full_text = ' '.join([entry['text'] for entry in transcript_list])

            # Calcular duración total
            if transcript_list:
                last_entry = transcript_list[-1]
                total_duration = last_entry['start'] + last_entry.get('duration', 0)
            else:
                total_duration = 0

            return {
                'success': True,
                'video_id': video_id,
                'transcript': full_text,
                'transcript_entries': transcript_list,
                'language': transcript_list[0].get('language') if transcript_list else None,
                'duration_seconds': total_duration,
                'entry_count': len(transcript_list)
            }

        except TranscriptsDisabled:
            return {
                'success': False,
                'error': 'Transcripciones deshabilitadas para este video'
            }
        except NoTranscriptFound:
            return {
                'success': False,
                'error': f'No se encontró transcripción en idiomas: {languages}'
            }
        except VideoUnavailable:
            return {
                'success': False,
                'error': 'Video no disponible'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error: {str(e)[:100]}'
            }

    # Tope de videos por término de búsqueda (WP-1 Sección 3.2.1: Tabla 2.2)
    MAX_RESULTS_PER_QUERY = 250

    def search_videos(
        self,
        query: str,
        max_results: int = 10,
        min_duration_seconds: int = 1200,  # 20 minutos
        order: str = 'relevance'
    ) -> Dict:
        """
        Busca videos en YouTube, paginando automáticamente si max_results > 50
        (la API de YouTube solo permite 50 resultados por request).

        Args:
            query: Consulta de búsqueda
            max_results: Número máximo de resultados (tope duro: 250, según WP-1)
            min_duration_seconds: Duración mínima del video (default: 20 min)
            order: Orden de resultados (relevance, date, viewCount, rating)

        Returns:
            Dict con lista de videos encontrados
        """
        if not YOUTUBE_API_AVAILABLE:
            return {
                'success': False,
                'error': 'google-api-python-client no instalada'
            }

        if not self.youtube:
            return {
                'success': False,
                'error': 'YouTube API key no configurada'
            }

        # Aplicar tope duro de 250 videos/keyword (WP-1 Tabla 2.2)
        max_results = min(max_results, self.MAX_RESULTS_PER_QUERY)

        try:
            # videoDuration: long = >20min, medium = 4-20min, short = <4min
            duration_filter = 'long' if min_duration_seconds >= 1200 else 'medium'

            videos = []
            page_token = None

            while len(videos) < max_results:
                remaining = max_results - len(videos)
                page_size = min(50, remaining)  # 50 = máximo por request de la API

                request_kwargs = dict(
                    q=query,
                    part='id,snippet',
                    maxResults=page_size,
                    type='video',
                    videoDuration=duration_filter,
                    order=order,
                    relevanceLanguage='es'
                )
                if page_token:
                    request_kwargs['pageToken'] = page_token

                search_response = self.youtube.search().list(**request_kwargs).execute()

                for item in search_response.get('items', []):
                    video_id = item['id']['videoId']
                    snippet = item['snippet']

                    videos.append({
                        'video_id': video_id,
                        'title': snippet.get('title'),
                        'description': snippet.get('description'),
                        'channel_title': snippet.get('channelTitle'),
                        'published_at': snippet.get('publishedAt'),
                        'url': f'https://www.youtube.com/watch?v={video_id}'
                    })

                page_token = search_response.get('nextPageToken')
                if not page_token:
                    break  # No hay más resultados disponibles

            return {
                'success': True,
                'videos': videos,
                'total_results': len(videos)
            }

        except HttpError as e:
            return {
                'success': False,
                'error': f'Error de YouTube API: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error: {str(e)[:100]}'
            }

    def extract_full_video(self, video_id_or_url: str) -> Dict:
        """
        Extrae metadata + transcripción de un video completo.

        Args:
            video_id_or_url: ID del video o URL completa

        Returns:
            Dict con toda la información del video
        """
        # Extraer video_id si es URL
        if 'youtube.com' in video_id_or_url or 'youtu.be' in video_id_or_url:
            video_id = self.extract_video_id(video_id_or_url)
            if not video_id:
                return {
                    'success': False,
                    'error': 'No se pudo extraer video ID de la URL'
                }
        else:
            video_id = video_id_or_url

        # Obtener metadata
        metadata = self.get_video_metadata(video_id)

        if not metadata['success']:
            return metadata

        # Obtener transcripción
        transcript = self.get_transcript(video_id)

        # Combinar resultados
        return {
            'success': True,
            'video_id': video_id,
            'url': f'https://www.youtube.com/watch?v={video_id}',
            **{k: v for k, v in metadata.items() if k != 'success'},
            'transcript': transcript.get('transcript') if transcript['success'] else None,
            'transcript_available': transcript['success'],
            'transcript_error': transcript.get('error') if not transcript['success'] else None
        }

    def _parse_duration(self, duration_str: str) -> int:
        """
        Parsea duración ISO 8601 a segundos.

        Args:
            duration_str: Duración en formato ISO 8601 (ej: PT1H2M10S)

        Returns:
            Duración en segundos
        """
        # Extraer horas, minutos, segundos
        hours = re.search(r'(\d+)H', duration_str)
        minutes = re.search(r'(\d+)M', duration_str)
        seconds = re.search(r'(\d+)S', duration_str)

        total_seconds = 0

        if hours:
            total_seconds += int(hours.group(1)) * 3600
        if minutes:
            total_seconds += int(minutes.group(1)) * 60
        if seconds:
            total_seconds += int(seconds.group(1))

        return total_seconds

    def test_connection(self) -> bool:
        """Prueba la conexión con YouTube API"""
        if not YOUTUBE_API_AVAILABLE:
            print("✗ google-api-python-client no instalada")
            print("  Ejecuta: pip install google-api-python-client")
            return False

        if not TRANSCRIPT_AVAILABLE:
            print("✗ youtube-transcript-api no instalada")
            print("  Ejecuta: pip install youtube-transcript-api")
            return False

        if not self.youtube:
            print("✗ YouTube API key no configurada")
            print("  Agrega YOUTUBE_API_KEY al archivo .env")
            return False

        # Test simple
        try:
            test_response = self.youtube.videos().list(
                part='snippet',
                id='dQw4w9WgXcQ',  # Video de test conocido
                maxResults=1
            ).execute()

            print("✓ Conexión con YouTube API exitosa")
            return True

        except HttpError as e:
            print(f"✗ Error de YouTube API: {e}")
            return False
        except Exception as e:
            print(f"✗ Error: {e}")
            return False


if __name__ == "__main__":
    # Test básico
    extractor = YouTubeExtractor()

    if extractor.test_connection():
        print("\n--- Test de Metadata ---")
        metadata = extractor.get_video_metadata('dQw4w9WgXcQ')

        if metadata['success']:
            print(f"✓ Título: {metadata['title']}")
            print(f"  Canal: {metadata['channel_title']}")
            print(f"  Views: {metadata['views']:,}")
            print(f"  Duración: {metadata['duration_seconds']}s")

        print("\n--- Test de Transcripción ---")
        # Usa un video con transcripción en español
        transcript = extractor.get_transcript('dQw4w9WgXcQ')

        if transcript['success']:
            print(f"✓ Transcripción obtenida: {len(transcript['transcript'])} caracteres")
            print(f"  Idioma: {transcript['language']}")
            print(f"  Primeras 100 caracteres: {transcript['transcript'][:100]}...")
        else:
            print(f"✗ {transcript['error']}")
