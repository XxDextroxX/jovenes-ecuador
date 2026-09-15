"""
Análisis dimensional de transcripts de YouTube (WP-1 Sección 3.2.2, Tabla 2.4)

Extrae dimensiones analíticas estructuradas de un transcript usando un LLM
(Gemini). Para cada instancia identificada, el modelo debe devolver:
  - keyword: el valor extraído de la dimensión
  - quote: la cita textual (verbatim) del transcript que sustenta la extracción
  - reasoning: por qué se atribuyó ese contenido a la dimensión

NOTA — 7 vs 9 dimensiones: el párrafo introductorio del WP-1 dice "seven (7)
analytical dimensions" pero la Tabla 2.4 lista 9 (incluye "Entity and Role" y
"Platform and Role"). Se decidió implementar las 9: las secciones 3.2.3
(Construcción Temática) y 3.2.4 (Clasificación de Roles) del propio WP-1
dependen explícitamente de que "Entity and Role" exista como dimensión
extraída en esta fase — sin ella, esas dos secciones completas del documento
se quedarían sin datos de entrada. El "seven" del texto introductorio es, con
alta probabilidad, un error de redacción no actualizado tras agregar esas 2
filas a la tabla.

Modelo: el WP-1 especifica "Gemini 3.1 Flash Lite Preview". Se usa el modelo
configurado en GEMINI_MODEL_YOUTUBE (.env) con fallback a gemini-3.1-flash-lite-preview (el modelo que pide el WP-1),
que es el mismo ya usado en modules/gemini_extractor.py. Actualiza la
variable de entorno cuando confirmes el nombre exacto del modelo disponible
en tu cuenta de Google AI Studio.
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


# Definiciones y guía de extracción — Tabla 2.4 del WP-1
DIMENSIONS: Dict[str, Dict[str, str]] = {
    "reason_to_act": {
        "label": "Reason to Act",
        "definition": "Factores, disparadores o eventos que llevan a la persona a realizar la acción.",
        "guidance": "Identifica el motivo detrás de unirse/participar en la acción."
    },
    "impact": {
        "label": "Impact",
        "definition": "Las condiciones derivadas de las acciones.",
        "guidance": "Identifica las condiciones después de que la persona fue explotada."
    },
    "youth_related": {
        "label": "Youth-Related",
        "definition": "Contenido que referencia, apunta a, o involucra desproporcionadamente a jóvenes (18-24 años).",
        "guidance": "Identifica menciones de grupo de edad, etapa de vida, condición de estudiante, "
                     "inexperiencia, o plataformas/lenguaje orientado a jóvenes."
    },
    "duration": {
        "label": "Duration",
        "definition": "Aspectos temporales de la explotación: cuánto dura el proceso, qué tan rápido se "
                       "capta a las víctimas, o el ciclo de vida del esquema.",
        "guidance": "Extrae referencias a marcos temporales, hitos, etapas o fases de involucramiento."
    },
    "cognitive_mechanism": {
        "label": "Cognitive Mechanism",
        "definition": "Mecanismos psicológicos y cognitivos usados para atraer, retener o manipular "
                       "personas (ej. miedo a quedarse fuera, urgencia falsa, prueba social, costo hundido).",
        "guidance": "Identifica tácticas de persuasión, sesgos cognitivos explotados, manipulación "
                     "emocional y presiones de toma de decisión."
    },
    "first_entry": {
        "label": "First Entry",
        "definition": "El punto o método inicial mediante el cual las personas son reclutadas o atraídas al esquema.",
        "guidance": "Extrae descripciones de canales de reclutamiento, narrativas de onboarding y métodos "
                     "de contacto inicial."
    },
    "reason_to_stop": {
        "label": "Reason to Stop",
        "definition": "Factores, disparadores o eventos que llevan a las personas a salir o discontinuar "
                       "su involucramiento en el esquema.",
        "guidance": "Identifica disparadores de desenganche reportados, umbrales de pérdida, "
                     "intervenciones externas, o momentos de realización."
    },
    "entity_and_role": {
        "label": "Entity and Role",
        "definition": "Los actores presentes en el contenido, incluyendo su función declarada o implícita "
                       "dentro de la estructura de explotación.",
        "guidance": "Identifica todas las partes nombradas o descritas (individuos, organizaciones, "
                     "plataformas) y su rol aparente."
    },
    "platform_and_role": {
        "label": "Platform and Role",
        "definition": "Las plataformas digitales o físicas implicadas en facilitar la explotación, y la "
                       "función que cumple cada una.",
        "guidance": "Extrae todas las referencias a plataformas y caracteriza si sirven como canales de "
                     "reclutamiento, canales de transacción, herramientas de comunicación, o medios "
                     "promocionales."
    },
}


class YouTubeDimensionalAnalyzer:
    """Extrae las dimensiones analíticas del WP-1 de un transcript de YouTube"""

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai no está instalado")

        api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY no encontrada. Agrega GEMINI_API_KEY=tu_api_key al archivo .env"
            )

        genai.configure(api_key=api_key)
        self.model_name = model_name or os.getenv('GEMINI_MODEL_YOUTUBE', 'gemini-3.1-flash-lite-preview')
        self.model = genai.GenerativeModel(self.model_name)

    def _build_prompt(self, transcript: str) -> str:
        dims_block = "\n\n".join(
            f"### {key} — \"{d['label']}\"\n"
            f"Definición: {d['definition']}\n"
            f"Guía de extracción: {d['guidance']}"
            for key, d in DIMENSIONS.items()
        )

        dims_json_example = ",\n".join(
            f'  "{key}": [{{"keyword": "...", "quote": "cita textual del transcript", "reasoning": "..."}}]'
            for key in DIMENSIONS
        )

        return f"""Eres un analista de investigación que extrae dimensiones estructuradas de transcripts \
de video sobre explotación económica digital de jóvenes.

Analiza el siguiente transcript y extrae instancias para cada una de las 9 dimensiones definidas abajo. \
Si una dimensión no tiene evidencia clara en el transcript, devuelve una lista vacía [] para esa dimensión. \
Puede haber MÚLTIPLES instancias por dimensión si el transcript menciona el tema varias veces.

Para cada instancia, usa SOLO texto que exista literalmente en el transcript para el campo "quote" \
(no inventes ni parafrasees la cita).

{dims_block}

---
TRANSCRIPT:
{transcript}
---

Responde SOLO en formato JSON válido (sin markdown, sin comentarios), con esta estructura exacta:
{{
{dims_json_example}
}}"""

    def analyze_transcript(
        self,
        video_id: str,
        transcript: str,
        max_transcript_chars: int = 20000
    ) -> Dict:
        """
        Extrae las 9 dimensiones de un transcript.

        Args:
            video_id: ID del video de YouTube (para trazabilidad, no se envía al modelo)
            transcript: Texto completo del transcript
            max_transcript_chars: Trunca transcripts muy largos para controlar costo/contexto

        Returns:
            {
                'success': bool,
                'video_id': str,
                'extractions': [
                    {'dimension': str, 'keyword': str, 'quote': str, 'reasoning': str}, ...
                ],
                'error': str (opcional)
            }
        """
        if not transcript or len(transcript.strip()) < 50:
            return {'success': False, 'video_id': video_id, 'error': 'Transcript vacío o demasiado corto'}

        transcript_trimmed = transcript[:max_transcript_chars]

        try:
            prompt = self._build_prompt(transcript_trimmed)
            response = self.model.generate_content(
                prompt,
                generation_config={"temperature": 0.0, "response_mime_type": "application/json"}
            )

            result_text = response.text.strip()
            result_text = result_text.replace('```json', '').replace('```', '').strip()
            parsed = json.loads(result_text)

            extractions = []
            incomplete_dimensions = []

            for dim_key in DIMENSIONS:
                instances = parsed.get(dim_key)
                if instances is None:
                    incomplete_dimensions.append(dim_key)
                    continue

                for inst in instances:
                    if not isinstance(inst, dict):
                        continue
                    extractions.append({
                        'dimension': dim_key,
                        'keyword': inst.get('keyword', '').strip(),
                        'quote': inst.get('quote', '').strip(),
                        'reasoning': inst.get('reasoning', '').strip(),
                    })

            return {
                'success': True,
                'video_id': video_id,
                'extractions': extractions,
                'incomplete_dimensions': incomplete_dimensions,  # para revisión manual (WP-1 3.2.2.5.4)
            }

        except json.JSONDecodeError as e:
            return {'success': False, 'video_id': video_id, 'error': f'Error al parsear JSON: {str(e)[:150]}'}
        except Exception as e:
            return {'success': False, 'video_id': video_id, 'error': f'Error: {str(e)[:150]}'}


if __name__ == "__main__":
    analyzer = YouTubeDimensionalAnalyzer()

    test_transcript = """
    Todo empezó porque un amigo me invitó a un grupo de WhatsApp donde prometían
    ganancias del 20% mensual invirtiendo en criptomonedas. Al principio parecía
    real, hasta recibí pagos los primeros dos meses. Después de 6 meses ya no
    pude retirar mi dinero y me di cuenta que era una estafa piramidal. Perdí
    $3000 dólares que eran mis ahorros de toda la universidad.
    """

    result = analyzer.analyze_transcript("TEST123", test_transcript)
    print(json.dumps(result, indent=2, ensure_ascii=False))
