"""
Módulo para filtrar URLs usando Google Gemini
Analiza títulos y snippets para determinar relevancia al contexto del proyecto
"""

import os
import json
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("⚠️ google-generativeai no está instalado. Instala con: pip install google-generativeai")


class GeminiFilter:
    """Filtra artículos por relevancia usando Gemini"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: API key de Gemini (opcional, lee de .env)
        """
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai no está instalado")

        if not api_key:
            api_key = os.getenv('GEMINI_API_KEY')

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY no encontrada. "
                "Agrega GEMINI_API_KEY=tu_api_key al archivo .env"
            )

        genai.configure(api_key=api_key)
        # gemini-2.0-flash fue retirado por Google (sept. 2026); se usa el alias
        # "gemini-flash-latest" para no volver a hardcodear una versión que expire.
        self.model = genai.GenerativeModel(os.getenv('GEMINI_MODEL', 'gemini-flash-latest'))

        # Contexto del proyecto (problemáticas de jóvenes ecuatorianos)
        self.project_context = """
PROYECTO: Análisis de problemáticas socioeconómicas de jóvenes en ECUADOR

CRITERIOS ESTRICTOS DE RELEVANCIA:

1. DEBE SER DE ECUADOR (ciudades ecuatorianas: Quito, Guayaquil, Cuenca, etc.)
2. DEBE ENFOCARSE EN JÓVENES (15-29 años, adolescentes, juventud, estudiantes)
3. DEBE TRATAR PROBLEMÁTICAS SOCIOECONÓMICAS

TEMAS RELEVANTES ✓:
- Desempleo juvenil, subempleo, falta de trabajo para jóvenes en Ecuador
- Pobreza, exclusión social, desigualdad que afecta a jóvenes ecuatorianos
- Migración de jóvenes ecuatorianos por falta de oportunidades
- Falta de acceso a educación superior, deserción escolar en Ecuador
- Violencia, delincuencia, pandillas que afectan a juventud ecuatoriana
- Embarazo adolescente, salud mental de jóvenes en Ecuador
- Discriminación, exclusión social de jóvenes ecuatorianos
- Problemas de vivienda, falta de oportunidades para jóvenes

TEMAS NO RELEVANTES ✗:
- Criptomonedas, Bitcoin, tecnología blockchain (NO es problemática social juvenil)
- Noticias de otros países sin conexión con Ecuador
- Economía general, bancos, finanzas SIN enfoque en jóvenes
- Logros deportivos, competencias, olimpiadas
- Entretenimiento, festivales, conciertos, cultura
- Política sin mención específica de impacto en jóvenes
- Startups, emprendimientos exitosos (son casos de éxito, no problemáticas)
- Turismo, gastronomía, eventos sociales

⚠️ FILTRO ESTRICTO POR PAÍS:
RECHAZAR si el artículo trata SOLO sobre otros países:
✗ "Suprema Corte de México determina..." → NO (solo México)
✗ "EEUU sanciona..." → NO (solo Estados Unidos)
✗ "España aprueba ley..." → NO (solo España)
✗ "Brasil detiene..." → NO (solo Brasil)
✗ "Argentina enfrenta crisis..." → NO (solo Argentina)

ACEPTAR si menciona Ecuador:
✓ "Jóvenes ecuatorianos migran a España" → SÍ (habla de Ecuador)
✓ "Ecuador y Colombia coordinan..." → SÍ (incluye Ecuador)
✓ "Crisis en Ecuador similar a la de..." → SÍ (contexto ecuatoriano)

EJEMPLOS DE RECHAZO:
✗ "Criptomonedas superan tres billones" → NO relevante (economía general)
✗ "Bitcoin considerado alto riesgo" → NO relevante (finanzas, no jóvenes Ecuador)
✗ "EE.UU. sanciona plataforma cripto" → NO relevante (internacional)
✗ "Festival de música juvenil" → NO relevante (entretenimiento)

EJEMPLOS DE ACEPTACIÓN:
✓ "Jóvenes ecuatorianos enfrentan desempleo récord en Quito"
✓ "Migración juvenil: miles de jóvenes dejan Ecuador por falta de trabajo"
✓ "Embarazo adolescente aumenta en zonas rurales de Ecuador"
✓ "Deserción universitaria afecta a jóvenes de bajos recursos"
"""

    def filter_articles_by_relevance(
        self,
        articles: List[Dict],
        batch_size: int = 20,
        verbose: bool = True
    ) -> List[Dict]:
        """
        Filtra artículos por relevancia usando solo título + snippet

        Args:
            articles: Lista de [{'url', 'title', 'snippet'}, ...]
            batch_size: Artículos por request (default: 20, óptimo para costos)
            verbose: Si True, imprime progreso

        Returns:
            Lista filtrada con artículos relevantes + score
        """
        if not articles:
            return []

        filtered_results = []
        total_batches = (len(articles) + batch_size - 1) // batch_size

        for batch_idx in range(0, len(articles), batch_size):
            batch = articles[batch_idx:batch_idx + batch_size]
            batch_num = (batch_idx // batch_size) + 1

            if verbose:
                print(f"🔍 Filtrando batch {batch_num}/{total_batches} ({len(batch)} artículos)...")

            # Crear texto con todos los artículos del batch
            articles_text = self._format_batch_for_prompt(batch)

            # Prompt para Gemini
            prompt = f"""
{self.project_context}

Analiza estos {len(batch)} artículos periodísticos y determina cuáles son RELEVANTES.

IMPORTANTE:
- SOLO marca como RELEVANTE si cumple LOS 3 CRITERIOS: Ecuador + Jóvenes + Problemática social
- Si NO menciona Ecuador o ciudades ecuatorianas → IRRELEVANTE
- Si NO menciona jóvenes/adolescentes/juventud → IRRELEVANTE
- Si es sobre economía general, finanzas, criptomonedas → IRRELEVANTE
- Si es internacional (USA, China, etc.) → IRRELEVANTE

Artículos:
{articles_text}

Para cada artículo, clasifica como:
- RELEVANTE: SOLO si trata problemáticas socioeconómicas de jóvenes EN ECUADOR
- IRRELEVANTE: Todo lo demás (economía general, internacional, finanzas, entretenimiento, logros)

Responde SOLO en formato JSON válido (sin markdown, sin comentarios):
{{
  "resultados": [
    {{"id": 0, "relevancia": "RELEVANTE", "razon": "Trata sobre [problemática] de jóvenes en [ciudad Ecuador]"}},
    {{"id": 1, "relevancia": "IRRELEVANTE", "razon": "No cumple criterio: [razón específica]"}}
  ]
}}
"""

            try:
                # Generar respuesta con Gemini
                response = self.model.generate_content(prompt)
                result_text = response.text.strip()

                # Limpiar markdown si existe
                result_text = result_text.replace('```json', '').replace('```', '').strip()

                # Parsear JSON
                result = json.loads(result_text)

                # Filtrar solo los relevantes
                for item in result.get('resultados', []):
                    if item.get('relevancia') == 'RELEVANTE':
                        idx = item['id']
                        if 0 <= idx < len(batch):
                            article = batch[idx].copy()
                            article['relevance_score'] = 'RELEVANTE'
                            article['relevance_reason'] = item.get('razon', 'No especificada')
                            filtered_results.append(article)

                if verbose:
                    relevant_count = sum(1 for r in result.get('resultados', [])
                                       if r.get('relevancia') == 'RELEVANTE')
                    print(f"   ✓ {relevant_count}/{len(batch)} artículos relevantes en este batch")

            except json.JSONDecodeError as e:
                if verbose:
                    print(f"   ⚠️ Error al parsear JSON: {e}")
                    print(f"   Respuesta recibida: {result_text[:200]}...")
                # Fail-safe: incluir todos si falla el parsing
                filtered_results.extend(batch)

            except Exception as e:
                if verbose:
                    print(f"   ⚠️ Error en filtrado: {str(e)[:100]}")
                # Fail-safe: incluir todos si falla
                filtered_results.extend(batch)

        if verbose:
            print(f"\n✅ Filtrado completo: {len(filtered_results)}/{len(articles)} artículos relevantes")

        return filtered_results

    def _format_batch_for_prompt(self, batch: List[Dict]) -> str:
        """
        Formatea un batch de artículos para el prompt

        Args:
            batch: Lista de artículos

        Returns:
            String formateado para el prompt
        """
        lines = []
        for idx, article in enumerate(batch):
            title = article.get('title', 'Sin título')
            snippet = article.get('snippet', article.get('description', ''))

            lines.append(f"ID: {idx}")
            lines.append(f"Título: {title}")
            if snippet:
                lines.append(f"Resumen: {snippet}")
            lines.append("")  # Línea en blanco entre artículos

        return "\n".join(lines)

    def check_title_relevance(self, title: str) -> Dict:
        """
        Verifica relevancia RÁPIDA usando SOLO el título (más barato y rápido)

        Args:
            title: Título del artículo

        Returns:
            Dict con {
                'is_relevant': bool,
                'reason': str
            }
        """
        prompt = f"""
{self.project_context}

Analiza este título y determina si trata una PROBLEMÁTICA SOCIOECONÓMICA en Ecuador.

Título: "{title}"

CRITERIOS (SER FLEXIBLE):
1. ¿Menciona Ecuador o ciudades ecuatorianas? (Quito, Guayaquil, Cuenca, Esmeraldas, etc.)
2. ¿Trata una problemática socioeconómica que afecta a la población?

PROBLEMÁTICAS SOCIOECONÓMICAS INCLUYEN:
✓ Usura, chulco, préstamos informales (afectan especialmente a jóvenes con falta de acceso a crédito formal)
✓ Ludopatía, adicción al juego, juegos de azar (problemática social que afecta a jóvenes)
✓ Pirámides financieras, estafas, inversiones fraudulentas (jóvenes son víctimas frecuentes)
✓ Desempleo, subempleo, falta de oportunidades laborales
✓ Pobreza, exclusión social, desigualdad
✓ Migración por falta de oportunidades
✓ Violencia, delincuencia, inseguridad
✓ Falta de acceso a vivienda, educación, salud
✓ Crédito informal, endeudamiento, problemas financieros

NO SON PROBLEMÁTICAS:
✗ Logros deportivos, entretenimiento, turismo
✗ Noticias internacionales sin mención de Ecuador
✗ Economía general, bancos SIN problemática social
✗ Startups exitosas, emprendimientos (casos de éxito)

IMPORTANTE: NO necesita mencionar "jóvenes" explícitamente. Si es una problemática socioeconómica en Ecuador, ES RELEVANTE.

Responde SOLO en formato JSON (sin markdown):
{{
  "relevancia": "RELEVANTE" o "IRRELEVANTE",
  "razon": "Breve explicación"
}}
"""

        try:
            import time
            # Agregar delay para no agotar cuota
            time.sleep(0.5)

            response = self.model.generate_content(prompt)
            result_text = response.text.strip().replace('```json', '').replace('```', '').strip()
            result = json.loads(result_text)

            return {
                'is_relevant': result.get('relevancia') == 'RELEVANTE',
                'reason': result.get('razon', 'No especificada')
            }

        except Exception as e:
            # En caso de error, asumir que NO es relevante (fail-safe)
            return {
                'is_relevant': False,
                'reason': f'Error al analizar: {str(e)[:50]}'
            }

    def check_single_article(self, title: str, snippet: str = "") -> Dict:
        """
        Verifica relevancia de un solo artículo (más detallado con snippet)

        Args:
            title: Título del artículo
            snippet: Snippet/resumen (opcional)

        Returns:
            Dict con relevancia y razón
        """
        article = {'title': title, 'snippet': snippet}
        results = self.filter_articles_by_relevance([article], verbose=False)

        if results:
            return {
                'is_relevant': True,
                'reason': results[0].get('relevance_reason', 'Relevante al proyecto')
            }
        else:
            return {
                'is_relevant': False,
                'reason': 'No es relevante para las problemáticas socioeconómicas de jóvenes'
            }


def test_filter():
    """Test básico del filtro"""
    print("🧪 Testing GeminiFilter...")
    print("=" * 60)

    try:
        filter_obj = GeminiFilter()

        # Artículos de prueba
        test_articles = [
            {
                'url': 'https://test1.com',
                'title': 'Jóvenes ecuatorianos enfrentan desempleo récord',
                'snippet': 'El desempleo juvenil alcanzó 25% en el último trimestre'
            },
            {
                'url': 'https://test2.com',
                'title': 'Festival de música juvenil en Guayaquil',
                'snippet': 'Concierto gratuito atrae a miles de jóvenes'
            },
            {
                'url': 'https://test3.com',
                'title': 'Migración juvenil: la fuga de cerebros en Ecuador',
                'snippet': 'Cada año 50,000 jóvenes migran por falta de oportunidades'
            }
        ]

        print(f"\n📋 Probando con {len(test_articles)} artículos...\n")

        results = filter_obj.filter_articles_by_relevance(test_articles)

        print(f"\n📊 Resultados:")
        print(f"   Total: {len(test_articles)}")
        print(f"   Relevantes: {len(results)}")
        print()

        for art in results:
            print(f"✓ {art['title']}")
            print(f"  Razón: {art.get('relevance_reason', 'N/A')}")
            print()

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_filter()
