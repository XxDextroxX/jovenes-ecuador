"""
Construcción temática de videos de YouTube (WP-1 Sección 3.2.3)

Agrega todas las extracciones dimensionales de una dimensión (across todos
los videos procesados) y usa un LLM para inducir temas recurrentes, cada uno
respaldado por quotes verbatim y mapeado a los video_id que lo sustentan.
"""

import os
import json
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class YouTubeThemeBuilder:
    """Induce temas recurrentes a partir de extracciones dimensionales agregadas"""

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai no está instalado")

        api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY no encontrada. Agrega GEMINI_API_KEY=tu_api_key al archivo .env")

        genai.configure(api_key=api_key)
        self.model_name = model_name or os.getenv('GEMINI_MODEL_YOUTUBE', 'gemini-3.1-flash-lite-preview')
        self.model = genai.GenerativeModel(self.model_name)

    def build_themes(self, dimension: str, extractions: List[Dict], max_items: int = 500) -> Dict:
        """
        Args:
            dimension: nombre de la dimensión (ej. 'first_entry')
            extractions: lista de dicts {'video_id', 'keyword', 'quote'} — todas las
                         instancias extraídas de esa dimensión, de todos los videos
            max_items: tope de instancias a enviar en un solo prompt (controla costo/contexto)

        Returns:
            {
                'success': bool,
                'dimension': str,
                'themes': [
                    {'theme_label': str, 'verbatim_quotes': [str, ...], 'video_ids': [str, ...]},
                    ...
                ],
                'error': str (opcional)
            }
        """
        if not extractions:
            return {'success': False, 'dimension': dimension, 'error': 'No hay extracciones para esta dimensión'}

        items = extractions[:max_items]
        dataset_json = json.dumps([
            {'video_id': e['video_id'], 'keyword': e.get('keyword', ''), 'quote': e.get('quote', '')}
            for e in items
        ], ensure_ascii=False, indent=None)

        prompt = f"""Eres un analista cualitativo. Tienes un conjunto de extracciones de la dimensión \
"{dimension}" provenientes de múltiples transcripts de video sobre explotación económica digital de jóvenes.

Cada extracción incluye: video_id (identificador del video de origen), keyword (valor extraído) y quote \
(cita textual de soporte).

DATASET:
{dataset_json}

Tarea:
1. Identifica patrones conceptuales recurrentes entre los keywords y quotes.
2. Genera etiquetas de tema concisas para cada patrón identificado (en español).
3. Para cada tema, incluye las quotes verbatim relacionadas (toma las citas literalmente del dataset, no las inventes).
4. Mapea cada tema a TODOS los video_id cuyo contenido extraído contribuyó evidencia a ese tema.

Cada tema debe estar respaldado por al menos 1 video_id y estar fundamentado en keywords/quotes específicos \
del dataset.

Responde SOLO en formato JSON válido (sin markdown), con esta estructura exacta:
{{
  "themes": [
    {{
      "theme_label": "Nombre conciso del tema",
      "verbatim_quotes": ["cita 1 del dataset", "cita 2 del dataset"],
      "video_ids": ["id1", "id2", "..."]
    }}
  ]
}}"""

        try:
            response = self.model.generate_content(
                prompt,
                generation_config={"temperature": 0.2, "response_mime_type": "application/json"}
            )

            result_text = response.text.strip().replace('```json', '').replace('```', '').strip()
            parsed = json.loads(result_text)

            themes = parsed.get('themes', [])
            valid_themes = [
                t for t in themes
                if isinstance(t, dict) and t.get('theme_label') and t.get('video_ids')
            ]

            return {'success': True, 'dimension': dimension, 'themes': valid_themes}

        except json.JSONDecodeError as e:
            return {'success': False, 'dimension': dimension, 'error': f'Error al parsear JSON: {str(e)[:150]}'}
        except Exception as e:
            return {'success': False, 'dimension': dimension, 'error': f'Error: {str(e)[:150]}'}
