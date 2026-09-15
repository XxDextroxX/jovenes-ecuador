"""
Clasificación de entidades en taxonomía de roles (WP-1 Sección 3.2.4)

Toma las entidades únicas extraídas bajo la dimensión "entity_and_role" y,
para cada una, agrega sus quotes/razonamientos asociados y usa un LLM para
asignarle uno o más roles de la taxonomía fija del WP-1 (Tabla 2.7).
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


# Taxonomía de roles — Tabla 2.7 del WP-1
ROLE_TAXONOMY: Dict[str, str] = {
    "ARCHITECT": "Diseña, construye o controla el sistema de explotación en su totalidad. Inicia y "
                 "controla la estructura completa del esquema; define reglas y mecanismos de recompensa; "
                 "típicamente ocupa la cúspide de la jerarquía; puede operar de forma encubierta.",
    "OPERATOR": "Opera el sistema de explotación en el día a día. Gestiona la ejecución rutinaria del "
                "esquema; interactúa directamente con los Targets y participantes de menor nivel; puede "
                "tener conocimiento parcial del diseño general.",
    "TARGET": "La víctima u objeto de la explotación económica. Caracterizado por factores de "
              "vulnerabilidad (necesidad financiera, juventud, inexperiencia, aislamiento social); puede "
              "no ser consciente de su explotación; puede transicionar a otros roles bajo presión o incentivo.",
    "RECRUITER": "Recluta, invita o dirige víctimas hacia el sistema de explotación. Inicia contacto "
                 "activo con potenciales Targets; usa persuasión, prueba social, narrativas aspiracionales "
                 "o relaciones personales; puede haber sido un Target anteriormente.",
    "ENABLER": "Facilita o permite directamente el acto de explotación contra la víctima, "
               "consciente o inconscientemente. Excluye partes que supervisan o regulan formalmente el "
               "sistema. Puede incluir procesadores de pago, plataformas digitales, herramientas de "
               "comunicación o proveedores de servicios externos.",
    "SUPPORT": "Asiste o acompaña positivamente a la víctima durante su experiencia. Provee asistencia "
               "emocional, financiera, legal o social a los Targets; actúa en el interés de la víctima; "
               "puede incluir familia, pares, consejeros u organizaciones de apoyo a víctimas.",
    "ENFORCER": "Previene, detiene o combate activamente la explotación mediante regulación, aplicación "
                "de la ley o intervención directa. Incluye organismos gubernamentales que bloquean, "
                "procesan o regulan formalmente el esquema (policía, reguladores financieros, moderación "
                "de plataformas).",
}


class YouTubeEntityRoleClassifier:
    """Clasifica entidades extraídas en la taxonomía de roles del WP-1"""

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai no está instalado")

        api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY no encontrada. Agrega GEMINI_API_KEY=tu_api_key al archivo .env")

        genai.configure(api_key=api_key)
        self.model_name = model_name or os.getenv('GEMINI_MODEL_YOUTUBE', 'gemini-3.1-flash-lite-preview')
        self.model = genai.GenerativeModel(self.model_name)

    def classify_entity(self, entity_name: str, evidence: List[Dict]) -> Dict:
        """
        Args:
            entity_name: nombre/identificador de la entidad (keyword de la dimensión entity_and_role)
            evidence: lista de dicts {'video_id', 'quote', 'reasoning'} asociados a esa entidad

        Returns:
            {
                'success': bool,
                'entity_name': str,
                'roles': [str, ...],       # uno o más de ROLE_TAXONOMY
                'video_ids': [str, ...],
                'justification': str,
                'error': str (opcional)
            }
        """
        if not evidence:
            return {'success': False, 'entity_name': entity_name, 'error': 'Sin evidencia asociada'}

        roles_block = "\n".join(f"- **{role}**: {desc}" for role, desc in ROLE_TAXONOMY.items())
        evidence_block = "\n".join(
            f"- [{e['video_id']}] {e.get('quote', '')} — (razonamiento original: {e.get('reasoning', '')})"
            for e in evidence
        )
        video_ids = sorted(set(e['video_id'] for e in evidence))

        prompt = f"""Eres un analista que clasifica actores mencionados en transcripts sobre explotación \
económica digital de jóvenes, según una taxonomía de roles fija.

TAXONOMÍA DE ROLES:
{roles_block}

ENTIDAD A CLASIFICAR: "{entity_name}"

EVIDENCIA (quotes y razonamientos extraídos previamente sobre esta entidad):
{evidence_block}

Tarea: Basándote en la preponderancia de la evidencia, asigna UNO O MÁS roles de la taxonomía a esta \
entidad (una entidad puede cumplir varios roles simultáneamente, ej. un actor que es ENFORCER en unos \
videos y SUPPORT en otros).

Responde SOLO en formato JSON válido (sin markdown):
{{
  "roles": ["ROLE1", "ROLE2"],
  "justification": "Breve justificación referenciando la evidencia (2-4 líneas)"
}}"""

        try:
            response = self.model.generate_content(
                prompt,
                generation_config={"temperature": 0.0, "response_mime_type": "application/json"}
            )

            result_text = response.text.strip().replace('```json', '').replace('```', '').strip()
            parsed = json.loads(result_text)

            roles = [r for r in parsed.get('roles', []) if r in ROLE_TAXONOMY]
            if not roles:
                return {'success': False, 'entity_name': entity_name, 'error': 'El modelo no devolvió roles válidos'}

            return {
                'success': True,
                'entity_name': entity_name,
                'roles': roles,
                'video_ids': video_ids,
                'justification': parsed.get('justification', '')
            }

        except json.JSONDecodeError as e:
            return {'success': False, 'entity_name': entity_name, 'error': f'Error al parsear JSON: {str(e)[:150]}'}
        except Exception as e:
            return {'success': False, 'entity_name': entity_name, 'error': f'Error: {str(e)[:150]}'}

    def classify_batch(self, entities: Dict[str, List[Dict]], progress_callback=None) -> List[Dict]:
        """
        Args:
            entities: dict {entity_name: [evidence dicts]} — ver classify_entity()
            progress_callback: función opcional (i, total) para reportar progreso

        Returns:
            Lista de resultados de classify_entity()
        """
        results = []
        items = list(entities.items())

        for i, (entity_name, evidence) in enumerate(items):
            if progress_callback:
                progress_callback(i + 1, len(items))
            results.append(self.classify_entity(entity_name, evidence))

        return results
