"""
Módulo de Análisis de Framing (WP-1 Sección 2, Objetivo 3)

Analiza cómo los medios enmarcan (framing) la explotación económica digital
de jóvenes en tres ejes independientes:
  - RIESGO: ¿qué tan grave se presenta el riesgo/peligro descrito?
  - RESPONSABILIDAD: ¿a quién atribuye el artículo la responsabilidad?
  - DAÑO: ¿qué tipo y severidad de daño se describe?

Usa OpenAI GPT-4o-mini (mismo modelo y patrón que sentiment_analyzer.py:
JSON forzado, temperature=0, contenido truncado a 3000 caracteres).
"""

import os
import json
from typing import Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class FramingAnalyzer:
    """Analiza el framing de riesgo, responsabilidad y daño de un artículo"""

    RISK_LEVELS = ['high', 'medium', 'low', 'none']
    RESPONSIBILITY_TYPES = ['individual', 'institutional', 'systemic', 'none']
    HARM_TYPES = ['financial', 'psychological', 'social', 'legal']  # harm_type es multi-valor; lista vacía = sin daño
    HARM_SEVERITIES = ['severe', 'moderate', 'mild', 'none']

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: OpenAI API key (opcional, usa .env si no se provee)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')

        if not self.api_key:
            raise ValueError("OpenAI API key no configurada")

        self.client = OpenAI(api_key=self.api_key)
        self.model = "gpt-4o-mini"

    def analyze_framing(self, title: str, content: str, timeout: int = 30) -> Dict:
        """
        Analiza el framing de riesgo/responsabilidad/daño de un artículo.

        Args:
            title: Título del artículo
            content: Contenido completo
            timeout: Timeout en segundos

        Returns:
            {
                'success': bool,
                'risk_level': 'high'|'medium'|'low'|'none',
                'risk_reason': str,
                'responsibility': 'individual'|'institutional'|'systemic'|'none',
                'responsibility_reason': str,
                'harm_type': ['financial', 'psychological', ...] (lista, puede estar vacía),
                'harm_severity': 'severe'|'moderate'|'mild'|'none',
                'harm_reason': str,
                'error': str (opcional)
            }
        """
        try:
            max_content_length = 3000
            content_trimmed = content[:max_content_length] if len(content) > max_content_length else content

            prompt = f"""Analiza el framing narrativo del siguiente artículo de noticias sobre explotación económica digital de jóvenes.

**Título:** {title}

**Contenido:** {content_trimmed}

**Instrucciones:** Evalúa el artículo en 3 ejes INDEPENDIENTES:

**EJE 1 - RIESGO:** ¿Qué tan grave presenta el artículo el riesgo/peligro descrito?
- high: riesgo inminente, urgente, presentado como grave amenaza
- medium: riesgo mencionado pero no enfatizado como urgente
- low: riesgo mencionado de forma tangencial o hipotética
- none: no hay enmarcado de riesgo

**EJE 2 - RESPONSABILIDAD:** ¿A quién atribuye el artículo la responsabilidad del problema?
- individual: se enfatiza la responsabilidad/decisión personal de la víctima o del estafador individual
- institutional: se enfatiza la falta de regulación, control o acción de instituciones/empresas/plataformas
- systemic: se enfatiza un problema estructural o social más amplio (pobreza, falta de educación financiera, etc.)
- none: no hay atribución clara de responsabilidad

**EJE 3 - DAÑO:** ¿Qué tipo y severidad de daño se describe?
- harm_type: puede tener UNO O VARIOS de estos valores simultáneamente (ej. un artículo puede describir daño financiero Y psicológico a la vez): financial (pérdida de dinero/deuda), psychological (angustia, depresión, ansiedad), social (aislamiento, ruptura familiar), legal (consecuencias legales/penales). Usa [] (lista vacía) si no hay daño descrito.
- harm_severity: severe (daño grave/irreversible, ej. suicidio, quiebra total), moderate (daño significativo pero recuperable), mild (daño menor), none (sin daño)

**Responde EXACTAMENTE en este formato JSON:**
{{
  "risk_level": "high|medium|low|none",
  "risk_reason": "Breve explicación (1-2 líneas)",
  "responsibility": "individual|institutional|systemic|none",
  "responsibility_reason": "Breve explicación (1-2 líneas)",
  "harm_type": ["financial", "psychological"],
  "harm_severity": "severe|moderate|mild|none",
  "harm_reason": "Breve explicación (1-2 líneas)"
}}

IMPORTANTE: "harm_type" debe ser SIEMPRE una lista JSON (array), aunque tenga un solo elemento o esté vacía. \
No uses strings con "|" ni valores fuera de la lista: financial, psychological, social, legal."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un experto en análisis de framing mediático (media framing analysis). "
                                   "Respondes siempre en formato JSON válido."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.0,
                max_tokens=350,
                timeout=timeout,
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content.strip()
            result = json.loads(result_text)

            risk_level = result.get('risk_level', '').lower()
            responsibility = result.get('responsibility', '').lower()
            harm_severity = result.get('harm_severity', '').lower()

            # harm_type es multi-valor: normalmente una lista, pero por robustez
            # también acepta un string suelto o separado por "|"/"," (por si el
            # modelo no respeta el formato de lista pedido en el prompt)
            raw_harm_type = result.get('harm_type', [])
            if isinstance(raw_harm_type, str):
                raw_harm_type = [h.strip() for h in raw_harm_type.replace('|', ',').split(',') if h.strip()]
            elif not isinstance(raw_harm_type, list):
                raw_harm_type = []

            harm_type = [h.lower() for h in raw_harm_type if h.lower() in self.HARM_TYPES]

            if risk_level not in self.RISK_LEVELS:
                risk_level = 'none'
            if responsibility not in self.RESPONSIBILITY_TYPES:
                responsibility = 'none'
            if harm_severity not in self.HARM_SEVERITIES:
                harm_severity = 'none'

            return {
                'success': True,
                'risk_level': risk_level,
                'risk_reason': result.get('risk_reason', ''),
                'responsibility': responsibility,
                'responsibility_reason': result.get('responsibility_reason', ''),
                'harm_type': harm_type,
                'harm_severity': harm_severity,
                'harm_reason': result.get('harm_reason', '')
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def analyze_batch(self, articles: list, progress_callback=None) -> list:
        """
        Analiza múltiples artículos.

        Args:
            articles: Lista de dicts con 'id', 'title', 'content'
            progress_callback: Función opcional para reportar progreso

        Returns:
            Lista de resultados con 'id' y análisis
        """
        results = []

        for i, article in enumerate(articles):
            if progress_callback:
                progress_callback(i + 1, len(articles))

            result = self.analyze_framing(
                title=article.get('title', ''),
                content=article.get('content', '')
            )

            results.append({
                'id': article.get('id'),
                **result
            })

        return results


if __name__ == "__main__":
    analyzer = FramingAnalyzer()

    result = analyzer.analyze_framing(
        title="Joven pierde $8,000 en esquema Ponzi de criptomonedas por falta de regulación",
        content="Un estudiante universitario de 21 años perdió sus ahorros en una plataforma "
                "de inversión fraudulenta que operaba sin ningún control de la Superintendencia. "
                "Tras perder el dinero cayó en depresión y tuvo que abandonar sus estudios."
    )

    print("✅ Test de análisis de framing:")
    print(f"  Riesgo: {result.get('risk_level')} - {result.get('risk_reason')}")
    print(f"  Responsabilidad: {result.get('responsibility')} - {result.get('responsibility_reason')}")
    print(f"  Daño: {result.get('harm_type')}/{result.get('harm_severity')} - {result.get('harm_reason')}")
