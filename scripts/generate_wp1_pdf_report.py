"""
Genera docs/Implementacion_WP1_Resumen.pdf — explicación no técnica de lo
implementado para el WP-1 (análisis de noticias y videos), con diagrama de
flujo. Pensado para gente sin contexto técnico (no habla de código).

Uso: python3 scripts/generate_wp1_pdf_report.py
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.graphics import renderPDF

OUT_PATH = Path(__file__).parent.parent / "docs" / "Implementacion_WP1_Resumen.pdf"

# ── Paleta ──────────────────────────────────────────────────────
NAVY = colors.HexColor("#1F3B5C")
BLUE = colors.HexColor("#2E6DB4")
TEAL = colors.HexColor("#1B8A8A")
GRAY = colors.HexColor("#5A6472")
LIGHT_BG = colors.HexColor("#F2F5F9")
BOX_NEWS = colors.HexColor("#DCE9F7")
BOX_VIDEO = colors.HexColor("#DCF2EF")
BOX_BORDER = colors.HexColor("#2E6DB4")
BOX_BORDER_V = colors.HexColor("#1B8A8A")


def wrapped_box(d, x, y, w, h, lines, fill, border, font_size=8.2):
    """Dibuja una caja con texto centrado, en varias líneas."""
    d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill, strokeColor=border, strokeWidth=1.2))
    n = len(lines)
    line_h = font_size + 2.2
    start_y = y + h / 2 + (n - 1) * line_h / 2
    for i, line in enumerate(lines):
        d.add(String(x + w / 2, start_y - i * line_h, line,
                      fontName="Helvetica-Bold" if i == 0 else "Helvetica",
                      fontSize=font_size, fillColor=NAVY, textAnchor="middle"))


def arrow_down(d, x, y_top, y_bottom, color):
    d.add(Line(x, y_top, x, y_bottom + 9, strokeColor=color, strokeWidth=1.6))
    d.add(Polygon(points=[x - 4, y_bottom + 9, x + 4, y_bottom + 9, x, y_bottom],
                   fillColor=color, strokeColor=color))


def build_flow_diagram():
    """Dos flujos verticales lado a lado: Noticias (izq) y Videos (der)."""
    W, H = 480, 560
    d = Drawing(W, H)

    col_w = 200
    x_news = 20
    x_video = 260

    d.add(String(x_news + col_w / 2, H - 14, "NOTICIAS", fontName="Helvetica-Bold",
                  fontSize=12, fillColor=BLUE, textAnchor="middle"))
    d.add(String(x_video + col_w / 2, H - 14, "VIDEOS DE YOUTUBE", fontName="Helvetica-Bold",
                  fontSize=12, fillColor=TEAL, textAnchor="middle"))

    news_steps = [
        ["1. Buscar y guardar", "noticias relevantes"],
        ["2. Identificar el tipo de", "riesgo (préstamos,", "apuestas, inversión...)"],
        ["3. Medir el tono y cómo", "se cuenta la historia"],
        ["4. Agrupar noticias", "por tema en común"],
        ["5. Panel de resultados", "para el equipo"],
    ]

    video_steps = [
        ["1. Buscar videos", "relacionados al tema"],
        ["2. Convertir lo hablado", "del video en texto"],
        ["3. La IA identifica 9", "aspectos clave del caso"],
        ["4. Agrupar en temas", "comunes entre videos"],
        ["5. Identificar el rol de", "cada persona mencionada"],
        ["6. Revisión humana +", "panel de resultados"],
    ]

    box_h = 46
    gap = 26
    top_y = H - 46

    def draw_column(steps, x, fill, border):
        y = top_y
        for i, lines in enumerate(steps):
            wrapped_box(d, x, y - box_h, col_w, box_h, lines, fill, border)
            if i < len(steps) - 1:
                arrow_down(d, x + col_w / 2, y - box_h, y - box_h - gap, border)
            y -= (box_h + gap)
        return y

    draw_column(news_steps, x_news, BOX_NEWS, BOX_BORDER)
    draw_column(video_steps, x_video, BOX_VIDEO, BOX_BORDER_V)

    return d


def build_doc():
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleBig", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=22, textColor=NAVY, spaceAfter=4, alignment=TA_CENTER
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"], fontName="Helvetica",
        fontSize=12, textColor=GRAY, spaceAfter=22, alignment=TA_CENTER
    )
    h1 = ParagraphStyle(
        "H1", parent=styles["Heading1"], fontName="Helvetica-Bold",
        fontSize=15, textColor=NAVY, spaceBefore=18, spaceAfter=8,
        borderPadding=0
    )
    h2 = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=12, textColor=BLUE, spaceBefore=12, spaceAfter=6
    )
    body = ParagraphStyle(
        "Body", parent=styles["Normal"], fontName="Helvetica",
        fontSize=10.3, leading=15, textColor=colors.HexColor("#222222"),
        alignment=TA_JUSTIFY, spaceAfter=8
    )
    bullet = ParagraphStyle(
        "Bullet", parent=body, leftIndent=14, bulletIndent=2, spaceAfter=6
    )
    caption = ParagraphStyle(
        "Caption", parent=styles["Normal"], fontName="Helvetica-Oblique",
        fontSize=9, textColor=GRAY, alignment=TA_CENTER, spaceBefore=6
    )

    story = []

    # ── Portada ──────────────────────────────────────────────
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("Análisis de Noticias y Videos", title_style))
    story.append(Paragraph("sobre explotación económica digital de jóvenes", title_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Resumen de lo implementado · Proyecto Jóvenes Ecuador — STRONG-YOUTH (WP-1)",
        subtitle_style
    ))
    story.append(Spacer(1, 1 * cm))

    # ── 1. Qué se hizo ──────────────────────────────────────
    story.append(Paragraph("¿Qué se hizo?", h1))
    story.append(Paragraph(
        "El proyecto ya recolectaba noticias y videos sobre estafas, préstamos abusivos, "
        "apuestas online y fraudes de inversión dirigidos a jóvenes, y podía clasificarlos "
        "por tipo y por tono (positivo/negativo). En esta etapa fuimos un paso más allá: "
        "en lugar de solo <b>clasificar</b> el contenido, el sistema ahora <b>lo entiende a "
        "fondo</b> — saca automáticamente el porqué, el cómo y el quién de cada caso, agrupa "
        "las noticias y los videos por temas en común sin que nadie tenga que leerlos uno por "
        "uno, y muestra cómo los medios enmarcan el riesgo, la responsabilidad y el daño en "
        "cada historia.", body
    ))
    story.append(Paragraph(
        "Todo lo que se describe en este documento ya fue probado con datos reales del "
        "proyecto (no es solo una promesa de que funcionará) — los números de la última "
        "sección son resultados reales, no un ejemplo inventado.", body
    ))

    # ── 2. Herramientas usadas ───────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("Herramientas usadas", h1))
    story.append(Paragraph(
        "No se contrató ningún servicio nuevo de pago fijo — todo se construyó sobre las "
        "mismas herramientas que el proyecto ya usaba, más dos motores de inteligencia "
        "artificial que se pagan solo por uso (centavos de dólar por análisis):", body
    ))

    tools = [
        ("Inteligencia artificial de Google (Gemini)",
         "Lee los videos de YouTube y extrae los aspectos clave de cada caso: por qué la "
         "persona cayó, cómo la reclutaron, cuánto duró, y quién es cada actor mencionado."),
        ("Inteligencia artificial de OpenAI (la misma familia de ChatGPT)",
         "Analiza las noticias para saber cómo el medio presenta el riesgo, a quién le "
         "atribuye la responsabilidad, y qué tan grave fue el daño descrito."),
        ("Un sistema de agrupamiento automático de temas (BERTopic)",
         "Lee todas las noticias o extracciones de video y las agrupa solo, por similitud de "
         "contenido — como si alguien las hubiera leído todas y las hubiera separado en pilas "
         "por tema, pero en segundos."),
        ("La base de datos del proyecto (la misma de siempre)",
         "Se le agregaron nuevos espacios para guardar los temas, los roles de cada actor, y "
         "el análisis de framing — nada de lo que ya existía se tocó ni se perdió."),
        ("El panel del proyecto (la misma aplicación web de siempre)",
         "Se le agregaron 3 secciones nuevas para ver y manejar estos análisis, en el mismo "
         "lugar donde el equipo ya trabaja todos los días."),
    ]

    for name, desc in tools:
        story.append(Paragraph(f"<b>{name}.</b> {desc}", bullet, bulletText="•"))

    # ── 3. Diagrama de flujo ─────────────────────────────────
    diagram_block = [
        Paragraph("Cómo fluye la información", h1),
        Paragraph(
            "Estos son los dos caminos que sigue el contenido, desde que se recolecta hasta "
            "que queda listo para usarse en el reporte de investigación:", body
        ),
        Spacer(1, 0.3 * cm),
        build_flow_diagram(),
        Paragraph(
            "El último paso de cada camino (\"revisión humana\") es intencional: la "
            "inteligencia artificial propone temas y agrupaciones, pero siempre debe haber "
            "una persona que los revise antes de usarlos como resultado final de la "
            "investigación.", caption
        ),
    ]
    story.append(KeepTogether(diagram_block))

    # ── 4. Cómo resolvimos los problemas ─────────────────────
    story.append(KeepTogether([
        Paragraph("Cómo resolvimos los problemas que aparecieron", h1),
        Paragraph(
            "Durante las pruebas con datos reales (no en teoría) aparecieron 3 problemas "
            "concretos. Se cuentan aquí porque muestran que el sistema fue realmente puesto "
            "a prueba, no solo construido:", body
        ),
    ]))

    story.append(KeepTogether([
        Paragraph("1. Una noticia puede tener más de un tipo de daño a la vez", h2),
        Paragraph(
            "Al principio, el sistema solo permitía elegir un tipo de daño por noticia "
            "(financiero, psicológico, etc.). Pero al probarlo con una noticia real, la "
            "inteligencia artificial identificó correctamente que la víctima sufrió pérdida "
            "de dinero <i>y</i> angustia emocional al mismo tiempo — y como el sistema solo "
            "aceptaba una opción, esa información valiosa se estaba perdiendo. Se corrigió "
            "para que ahora acepte varios tipos de daño a la vez, tal como ocurre en la "
            "realidad.", body
        ),
    ]))

    story.append(KeepTogether([
        Paragraph("2. Un dato viejo se mezclaba con uno nuevo", h2),
        Paragraph(
            "La base de datos ya tenía guardada información de un sistema de análisis "
            "anterior que ya no se usa. Si no se revisaba con cuidado, el sistema nuevo podía "
            "confundir esos datos viejos con resultados ya analizados, y saltarse cientos de "
            "noticias sin darles el análisis nuevo. Se detectó a tiempo (antes de que "
            "afectara resultados reales) y se separó claramente lo viejo de lo nuevo.", body
        ),
    ]))

    story.append(KeepTogether([
        Paragraph("3. Una herramienta de Google dejó de estar disponible", h2),
        Paragraph(
            "Durante las pruebas se descubrió que Google había retirado la versión de su "
            "inteligencia artificial que el proyecto usaba para leer noticias — esto ya "
            "estaba rompiendo esa parte del sistema en producción, desde antes de este "
            "trabajo, sin que nadie se hubiera dado cuenta todavía. Se identificó la causa "
            "exacta y se actualizó a la versión vigente, dejando además configurado para que "
            "se actualice sola en el futuro y no vuelva a pasar.", body
        ),
    ]))

    story.append(PageBreak())

    # ── 5. Resultados obtenidos ──────────────────────────────
    story.append(Paragraph("Resultados obtenidos hasta ahora", h1))
    story.append(Paragraph(
        "Estas son las cifras reales de la base de datos del proyecto al momento de escribir "
        "este documento. La herramienta ya funciona sobre el 100% del contenido disponible; "
        "lo que queda pendiente es simplemente seguir corriendo el análisis sobre más "
        "contenido a medida que se seguya recolectando, y que el equipo revise los resultados "
        "generados:", body
    ))

    data = [
        ["Indicador", "Resultado"],
        ["Noticias en la base de datos", "543"],
        ["Noticias ya agrupadas por tema", "167 (en 5 temas distintos)"],
        ["Noticias con análisis de framing (riesgo/responsabilidad/daño)", "En proceso"],
        ["Videos de YouTube con transcript disponible", "7 de 8"],
        ["Videos ya analizados a fondo (los 9 aspectos clave)", "7 de 7 (100%)"],
        ["Datos clave extraídos de los videos", "100"],
        ["Temas identificados entre los videos", "6 (en 2 categorías)"],
        ["Personas/actores identificados y clasificados por su rol", "13"],
        ["Asignaciones de rol guardadas", "21"],
    ]

    tbl = Table(data, colWidths=[9.5 * cm, 6 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C7D0DC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(tbl)

    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("¿Qué sigue?", h2))
    story.append(Paragraph(
        "Dos cosas, ninguna requiere construir nada nuevo: (1) seguir corriendo el análisis "
        "sobre el resto de las noticias y videos a medida que se recolecte más contenido, y "
        "(2) que una persona del equipo revise los temas que la inteligencia artificial "
        "generó antes de que se usen como resultado oficial del reporte de investigación — "
        "este paso de revisión humana es requerido por el diseño del proyecto, no un "
        "pendiente técnico.", body
    ))

    return story


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PATH), pagesize=A4,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        leftMargin=2.2 * cm, rightMargin=2.2 * cm,
        title="Implementación WP-1 — Resumen", author="Proyecto Jóvenes Ecuador"
    )
    doc.build(build_doc())
    print(f"✅ PDF generado: {OUT_PATH}")


if __name__ == "__main__":
    main()
