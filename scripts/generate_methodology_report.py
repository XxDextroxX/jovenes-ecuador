"""
Genera docs/Informe_Metodologia_Sistema.pdf — informe tipo metodología del
sistema actual (post-poda): flujo de noticias, flujo de YouTube, herramientas
de soporte, y stack técnico (nivel moderado, no a profundidad de código).

Uso: python3 scripts/generate_methodology_report.py
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

OUT_PATH = Path(__file__).parent.parent / "docs" / "Informe_Metodologia_Sistema.pdf"

# ── Paleta ──────────────────────────────────────────────────────
NAVY = colors.HexColor("#1F3B5C")
BLUE = colors.HexColor("#2E6DB4")
TEAL = colors.HexColor("#1B8A8A")
AMBER = colors.HexColor("#B4762E")
GRAY = colors.HexColor("#5A6472")
LIGHT_BG = colors.HexColor("#F2F5F9")
BOX_NEWS = colors.HexColor("#DCE9F7")
BOX_VIDEO = colors.HexColor("#DCF2EF")
BOX_SUPPORT = colors.HexColor("#F4E9D8")
BOX_BORDER = colors.HexColor("#2E6DB4")
BOX_BORDER_V = colors.HexColor("#1B8A8A")
BOX_BORDER_S = colors.HexColor("#B4762E")


def wrapped_box(d, x, y, w, h, lines, fill, border, font_size=7.6):
    d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=fill, strokeColor=border, strokeWidth=1.1))
    n = len(lines)
    line_h = font_size + 2.0
    start_y = y + h / 2 + (n - 1) * line_h / 2
    for i, line in enumerate(lines):
        d.add(String(x + w / 2, start_y - i * line_h, line,
                      fontName="Helvetica-Bold" if i == 0 else "Helvetica",
                      fontSize=font_size, fillColor=NAVY, textAnchor="middle"))


def arrow_down(d, x, y_top, y_bottom, color):
    d.add(Line(x, y_top, x, y_bottom + 8, strokeColor=color, strokeWidth=1.5))
    d.add(Polygon(points=[x - 3.5, y_bottom + 8, x + 3.5, y_bottom + 8, x, y_bottom],
                   fillColor=color, strokeColor=color))


def build_pipeline_diagram(title, steps, fill, border, width=460, box_h=44, gap=16):
    n = len(steps)
    H = 30 + n * box_h + (n - 1) * gap
    d = Drawing(width, H)
    d.add(String(width / 2, H - 14, title, fontName="Helvetica-Bold",
                  fontSize=12, fillColor=border, textAnchor="middle"))
    x = (width - 300) / 2 if width > 300 else 10
    box_w = min(340, width - 20)
    x = (width - box_w) / 2
    top_y = H - 34
    y = top_y
    for i, lines in enumerate(steps):
        wrapped_box(d, x, y - box_h, box_w, box_h, lines, fill, border)
        if i < n - 1:
            arrow_down(d, x + box_w / 2, y - box_h, y - box_h - gap, border)
        y -= (box_h + gap)
    return d


def build_doc():
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle("TitleBig", parent=styles["Title"], fontName="Helvetica-Bold",
                                  fontSize=21, textColor=NAVY, spaceAfter=4, alignment=TA_CENTER)
    subtitle_style = ParagraphStyle("Subtitle", parent=styles["Normal"], fontName="Helvetica",
                                     fontSize=11.5, textColor=GRAY, spaceAfter=22, alignment=TA_CENTER)
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold",
                         fontSize=15, textColor=NAVY, spaceBefore=16, spaceAfter=8)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold",
                         fontSize=12, textColor=BLUE, spaceBefore=12, spaceAfter=5)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica",
                           fontSize=10, leading=14.5, textColor=colors.HexColor("#222222"),
                           alignment=TA_JUSTIFY, spaceAfter=7)
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=14, bulletIndent=2, spaceAfter=5)
    small = ParagraphStyle("Small", parent=styles["Normal"], fontName="Helvetica",
                            fontSize=8.7, leading=12, textColor=GRAY, alignment=TA_LEFT)
    caption = ParagraphStyle("Caption", parent=styles["Normal"], fontName="Helvetica-Oblique",
                              fontSize=8.7, textColor=GRAY, alignment=TA_CENTER, spaceBefore=6)

    story = []

    # ══════════════════════════════════════════════════════════
    # PORTADA
    # ══════════════════════════════════════════════════════════
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("Metodología del Sistema de Análisis", title_style))
    story.append(Paragraph("Explotación Económica Digital de Jóvenes — Ecuador", title_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Informe técnico-metodológico · Flujo actual, funcionalidades y stack de herramientas",
        subtitle_style
    ))
    story.append(Spacer(1, 1 * cm))

    story.append(Paragraph("1. Resumen", h1))
    story.append(Paragraph(
        "Este documento describe el flujo end-to-end del sistema tal como está implementado hoy: "
        "cómo se recolecta el contenido (noticias y videos de YouTube), cómo se etiqueta y valida, "
        "y cómo se analiza (sentimiento, framing, temas, dimensiones, roles de actores). También "
        "resume las herramientas y librerías usadas en cada etapa, sin entrar al detalle del código.",
        body
    ))
    story.append(Paragraph(
        "El sistema fue recientemente depurado: se retiraron páginas y módulos que ya no aportaban "
        "al flujo principal (experimentos de comparación de modelos, un dashboard con categorías "
        "obsoletas, y una página de keywords que estaba rota), y se simplificó el método de "
        "extracción de noticias para depender de un solo proveedor de IA además del scraping "
        "tradicional.", body
    ))

    # ══════════════════════════════════════════════════════════
    # 2. ARQUITECTURA GENERAL
    # ══════════════════════════════════════════════════════════
    story.append(Paragraph("2. Arquitectura general", h1))
    story.append(Paragraph(
        "La aplicación es un sitio Streamlit multi-página, con una base de datos PostgreSQL como "
        "única fuente de verdad, corriendo ambos en contenedores Docker separados "
        "(<b>news-streamlit</b> y <b>news-postgres</b>). Cada página del menú lateral corresponde a "
        "una etapa del flujo o a un panel de análisis/reporte.", body
    ))

    cell_style = ParagraphStyle("Cell", parent=body, fontSize=9, leading=12.5, alignment=TA_LEFT, spaceAfter=0)
    header_cell_style = ParagraphStyle("HeaderCell", parent=cell_style, textColor=colors.white, fontName="Helvetica-Bold")

    def P(text, header=False):
        return Paragraph(text, header_cell_style if header else cell_style)

    arch_data = [
        [P("Componente", True), P("Rol", True)],
        [P("Streamlit (news-streamlit)"), P("Interfaz web multi-página, cada archivo en pages/ es una pantalla")],
        [P("PostgreSQL (news-postgres)"), P("Base de datos única: artículos, videos, extracciones, temas, roles")],
        [P("Docker Compose"), P("Orquesta ambos contenedores; pages/ y modules/ están montados como volumen "
                                 "(los cambios de código no requieren reconstruir la imagen)")],
    ]
    tbl = Table(arch_data, colWidths=[5.5 * cm, 10 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C7D0DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(tbl)

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════
    # 3. FLUJO DE NOTICIAS
    # ══════════════════════════════════════════════════════════
    story.append(Paragraph("3. Flujo de Noticias", h1))
    story.append(Paragraph(
        "El flujo empieza buscando URLs relevantes en los periódicos ecuatorianos configurados, y "
        "termina en paneles de análisis (sentimiento, framing, temas, tendencias temporales). "
        "Son 7 etapas, cada una en su propia página:", body
    ))

    news_steps = [
        ["1. Buscar URLs", "Google Custom Search API + Perplexity Search"],
        ["2. Web Scraping", "OpenAI (gpt-4o-mini) extrae y clasifica, o", "scraper tradicional (BeautifulSoup)"],
        ["3. Etiquetar Exploitation", "Perplexity clasifica el tipo de riesgo"],
        ["4. Validar Exploitation", "Corrección manual por una persona"],
        ["5. Análisis Multidimensional", "4 dimensiones vía Perplexity (relevancia,", "tragedia, pérdida económica, jóvenes)"],
        ["6. Enriquecimiento", "Sentimiento + Framing (OpenAI) y", "Topic Modeling (BERTopic)"],
        ["7. Reportes y Tendencias", "Dashboards de resultados finales"],
    ]
    story.append(Spacer(1, 0.2 * cm))
    story.append(build_pipeline_diagram("NOTICIAS", news_steps, BOX_NEWS, BOX_BORDER, box_h=40, gap=14))

    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Detalle por etapa", h2))

    news_detail = [
        ("1. Buscar URLs (página 1)",
         "Combina dos fuentes de búsqueda: Google Custom Search API (con operador site: para acotar "
         "a cada dominio periodístico) y Perplexity Search como alternativa. El resultado son URLs "
         "candidatas guardadas en cola (pending_urls), no el contenido todavía."),
        ("2. Web Scraping (página 2)",
         "Con el método OpenAI: se descarga el HTML de la URL con una extracción genérica basada en "
         "reglas (título, autor, fecha, párrafos) y luego GPT-4o-mini clasifica el tipo de "
         "explotación sobre ese texto ya extraído — funciona con cualquiera de los 15 periódicos "
         "configurados. Con el método tradicional: scrapers a medida por sitio (solo El Telégrafo y "
         "El Comercio tienen uno hecho), sin costo de API."),
        ("3. Etiquetar Exploitation (página 10)",
         "Perplexity lee el artículo completo y asigna una categoría: investment_fraud, online_loan, "
         "gambling o none, con nivel de confianza y justificación."),
        ("4. Validar Exploitation (página 14)",
         "Pantalla de revisión artículo por artículo donde una persona confirma o corrige la "
         "etiqueta automática — este es el dato de verdad (manual_label) contra el que se mide todo "
         "lo demás."),
        ("5. Análisis Multidimensional (página 13)",
         "Corre por script en background (no en vivo desde la página) usando Perplexity, y evalúa 4 "
         "preguntas independientes por artículo: ¿es relevante?, ¿qué tipo de tragedia describe?, "
         "¿hay pérdida económica cuantificable?, ¿involucra jóvenes de 18-24? La página solo "
         "visualiza los resultados ya guardados."),
        ("6. Enriquecimiento (páginas 16, 19, 20)",
         "Tres análisis independientes sobre el mismo texto: sentimiento (positivo/negativo/neutral, "
         "OpenAI), framing (cómo se enmarca el riesgo, la responsabilidad y el daño, OpenAI), y "
         "agrupamiento temático no supervisado (BERTopic, sin usar ningún LLM — es clustering "
         "estadístico sobre embeddings de texto)."),
        ("7. Reportes y Tendencias (páginas 11, 15)",
         "Dashboards de solo lectura: evolución en el tiempo de la cobertura mediática, y reporte "
         "consolidado del estado de etiquetado."),
    ]

    for name, desc in news_detail:
        story.append(KeepTogether([
            Paragraph(name, h2),
            Paragraph(desc, body),
        ]))

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════
    # 4. FLUJO DE YOUTUBE
    # ══════════════════════════════════════════════════════════
    story.append(Paragraph("4. Flujo de YouTube", h1))
    story.append(Paragraph(
        "Un flujo separado, específico para video, que va de la recolección a un análisis mucho más "
        "granular que el de noticias: en vez de solo clasificar el video, extrae 9 aspectos "
        "estructurados de cada transcript, los agrupa en temas, y clasifica a cada persona/entidad "
        "mencionada según su rol en el esquema de explotación.", body
    ))

    video_steps = [
        ["1. Buscar y descargar videos", "YouTube Data API v3 + youtube-transcript-api", "(Whisper como respaldo sin subtítulos)"],
        ["2. Clasificar Exploitation", "OpenAI clasifica el tipo de riesgo del video"],
        ["3. Análisis Dimensional", "Gemini extrae 9 aspectos clave por transcript"],
        ["4. Construcción Temática", "Gemini agrupa las extracciones en temas"],
        ["5. Roles de Entidades", "Gemini asigna taxonomía de 7 roles fijos"],
        ["6. Revisión humana", "Curaduría manual antes del reporte final"],
    ]
    story.append(Spacer(1, 0.2 * cm))
    story.append(build_pipeline_diagram("VIDEOS DE YOUTUBE", video_steps, BOX_VIDEO, BOX_BORDER_V, box_h=42, gap=14))

    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Detalle por etapa", h2))

    video_detail = [
        ("1. Recolección (página 17)",
         "YouTube Data API v3 busca videos por keyword con paginación automática (hasta 250 por "
         "búsqueda) y filtro de duración >20 min. youtube-transcript-api descarga los subtítulos "
         "existentes sin costo; si un video no tiene subtítulos, se recurre a yt-dlp + Whisper "
         "(OpenAI) como respaldo, descargando el audio y transcribiéndolo — este es el único punto "
         "de todo el flujo de YouTube donde interviene OpenAI."),
        ("2. Clasificación (página 17)",
         "OpenAI clasifica el video (mismo esquema investment_fraud / online_loan / gambling / none "
         "que las noticias)."),
        ("3. Análisis Dimensional (página 18)",
         "Gemini (3.1 Flash Lite Preview) lee el transcript completo y extrae instancias de 9 "
         "dimensiones: motivo para actuar, impacto, relación con jóvenes, duración del esquema, "
         "mecanismo cognitivo de manipulación, punto de entrada, motivo para salir, entidades "
         "involucradas y plataformas usadas. Cada instancia incluye una cita textual del video y el "
         "razonamiento del modelo."),
        ("4. Construcción Temática (página 18)",
         "Agrega todas las extracciones de una dimensión (entre todos los videos procesados) y usa "
         "Gemini para inducir temas recurrentes, cada uno respaldado por las citas y los videos de "
         "origen."),
        ("5. Roles de Entidades (página 18)",
         "Compila las entidades únicas mencionadas y usa Gemini para asignarles uno o más roles de "
         "una taxonomía fija: Architect, Operator, Target, Recruiter, Enabler, Support, Enforcer."),
    ]

    for name, desc in video_detail:
        story.append(KeepTogether([
            Paragraph(name, h2),
            Paragraph(desc, body),
        ]))

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════
    # 5. HERRAMIENTAS DE SOPORTE
    # ══════════════════════════════════════════════════════════
    story.append(Paragraph("5. Herramientas de soporte", h1))
    story.append(Paragraph(
        "Tres páginas que no forman parte de ningún flujo de análisis, pero sostienen la operación "
        "del resto del sistema:", body
    ))

    support_items = [
        ("Keywords & Methodology Manager",
         "Administra las keywords de búsqueda y los periódicos fuente (outlets), y genera el "
         "documento de metodología en formato STRONG-YOUTH (tabla de keywords por categoría, "
         "outlets, estrategia de búsqueda, criterios de relevancia) — es el registro de "
         "reproducibilidad de las búsquedas."),
        ("Cargar Excel",
         "Permite importar artículos o videos ya recolectados desde un archivo Excel externo, sin "
         "pasar por el scraping en vivo."),
        ("Progreso de Análisis",
         "Panel de estado: cuánto contenido ya pasó por cada etapa (etiquetado, multidimensional, "
         "sentimiento, framing, temas) y cuánto queda pendiente."),
    ]
    for name, desc in support_items:
        story.append(Paragraph(f"<b>{name}.</b> {desc}", bullet, bulletText="•"))

    # ══════════════════════════════════════════════════════════
    # 6. STACK TÉCNICO
    # ══════════════════════════════════════════════════════════
    story.append(Paragraph("6. Herramientas y librerías", h1))
    story.append(Paragraph(
        "Resumen a nivel de qué se usa y para qué, sin profundizar en la implementación:", body
    ))

    cell_style2 = ParagraphStyle("Cell2", parent=body, fontSize=8.6, leading=11.8, alignment=TA_LEFT, spaceAfter=0)

    def P2(text, header=False):
        return Paragraph(text, header_cell_style if header else cell_style2)

    stack_rows = [
        ("Herramienta", "Uso en el sistema", True),
        ("OpenAI API — gpt-4o-mini", "Clasificación de exploitation, sentimiento, framing (noticias); clasificación de exploitation y transcripción de respaldo (Whisper) en YouTube", False),
        ("Google Gemini API — 3.1 Flash Lite Preview", "Análisis dimensional, construcción temática y roles de entidades (solo YouTube)", False),
        ("Perplexity API", "Búsqueda de URLs, extracción/clasificación de exploitation, análisis multidimensional (noticias)", False),
        ("Google Custom Search API", "Búsqueda de URLs por periódico", False),
        ("YouTube Data API v3", "Búsqueda y metadata de videos", False),
        ("youtube-transcript-api / yt-dlp", "Descarga de subtítulos / audio de YouTube", False),
        ("BeautifulSoup4 + requests", "Scraping tradicional y extracción genérica de HTML", False),
        ("BERTopic (+ UMAP, HDBSCAN, sentence-transformers)", "Agrupamiento no supervisado de temas en noticias — corre localmente, sin costo de API", False),
        ("Streamlit", "Interfaz web de todas las páginas", False),
        ("PostgreSQL + psycopg2", "Base de datos única del sistema", False),
        ("Pandas + Plotly", "Manipulación de datos y gráficos en los dashboards", False),
        ("Docker + Docker Compose", "Contenedores de la app y la base de datos", False),
    ]
    stack_data = [[P2(a, h), P2(b, h)] for a, b, h in stack_rows]
    tbl2 = Table(stack_data, colWidths=[6.3 * cm, 9.2 * cm])
    tbl2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C7D0DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(tbl2)

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════
    # 7. LO QUE SE RETIRÓ
    # ══════════════════════════════════════════════════════════
    story.append(Paragraph("7. Depuración reciente", h1))
    story.append(Paragraph(
        "Como parte de este trabajo se revisó cada página del sistema y se retiró lo que no aportaba "
        "al flujo real de investigación:", body
    ))

    removed_items = [
        "Análisis Básico — usaba categorías de explotación obsoletas (in_game_purchase, multiple) que ya no existen en el esquema actual, y era redundante con los dashboards de sentimiento, framing y temas.",
        "Etiquetar con OpenRouter + Comparación de Modelos — un experimento de benchmarking entre 3 modelos gratuitos (Xiaomi, Nvidia, Mistral) contra Perplexity y la etiqueta manual. No forma parte del flujo de investigación en sí, solo era una validación metodológica paralela.",
        "Gestión de Keywords (página 9) — estaba rota (dependía de un módulo eliminado hace meses) y duplicaba, de forma más pobre, lo que ya hace Keywords & Methodology Manager.",
        "Gemini y Perplexity como métodos de extracción en Web Scraping — se simplificó a un solo proveedor de IA (OpenAI) más el scraping tradicional, reduciendo la superficie de mantenimiento sin perder cobertura (OpenAI funciona con los 15 periódicos configurados, no solo los que tienen scraper dedicado).",
    ]
    for item in removed_items:
        story.append(Paragraph(item, bullet, bulletText="•"))

    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "Ningún dato histórico se perdió en esta depuración — las columnas de la base de datos "
        "ligadas a las páginas retiradas siguen intactas, solo se quitó la interfaz que las "
        "alimentaba.", caption
    ))

    return story


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PATH), pagesize=A4,
        topMargin=2.1 * cm, bottomMargin=1.9 * cm,
        leftMargin=2.1 * cm, rightMargin=2.1 * cm,
        title="Metodología del Sistema — Informe Técnico", author="Proyecto Jóvenes Ecuador"
    )
    doc.build(build_doc())
    print(f"✅ PDF generado: {OUT_PATH}")


if __name__ == "__main__":
    main()
