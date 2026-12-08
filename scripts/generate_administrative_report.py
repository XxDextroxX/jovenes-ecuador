"""
Genera docs/Informe_Administrativo_Proyecto.pdf — informe narrativo (no
técnico en profundidad) para la parte administrativa del proyecto: qué se
hizo, para qué, y cómo, en prosa continua, sin diagramas ni detalle de código.

Uso: python3 scripts/generate_administrative_report.py
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether

OUT_PATH = Path(__file__).parent.parent / "docs" / "Informe_Administrativo_Proyecto.pdf"

NAVY = colors.HexColor("#1F3B5C")
BLUE = colors.HexColor("#2E6DB4")
GRAY = colors.HexColor("#5A6472")


def build_doc():
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle("TitleBig", parent=styles["Title"], fontName="Helvetica-Bold",
                                  fontSize=21, textColor=NAVY, spaceAfter=4, alignment=TA_CENTER)
    subtitle_style = ParagraphStyle("Subtitle", parent=styles["Normal"], fontName="Helvetica",
                                     fontSize=11.5, textColor=GRAY, spaceAfter=22, alignment=TA_CENTER)
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold",
                         fontSize=14.5, textColor=NAVY, spaceBefore=18, spaceAfter=9)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica",
                           fontSize=10.3, leading=15.5, textColor=colors.HexColor("#222222"),
                           alignment=TA_JUSTIFY, spaceAfter=10)
    caption = ParagraphStyle("Caption", parent=styles["Normal"], fontName="Helvetica-Oblique",
                              fontSize=9, textColor=GRAY, alignment=TA_CENTER, spaceBefore=10)

    story = []

    # ── Portada ──────────────────────────────────────────────
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("Informe Administrativo del Proyecto", title_style))
    story.append(Paragraph("Sistema de Análisis de Explotación Económica Digital de Jóvenes", title_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Noviembre de 2026", subtitle_style))
    story.append(Spacer(1, 1 * cm))

    # ── 1. Antecedentes ──────────────────────────────────────
    story.append(Paragraph("Antecedentes y propósito del trabajo", h1))
    story.append(Paragraph(
        "El proyecto cuenta con un sistema propio, construido sobre los últimos meses, para recolectar "
        "y analizar noticias y videos relacionados con la explotación económica digital de jóvenes en "
        "Ecuador: préstamos abusivos, apuestas online, fraude de inversión y compras excesivas dentro de "
        "videojuegos. Este sistema forma parte de un esfuerzo más amplio, el proyecto internacional "
        "STRONG-YOUTH, que también involucra equipos de investigación en otros países y que define, en un "
        "documento de metodología compartido (identificado como WP-1), qué debe lograr este tipo de "
        "análisis y con qué nivel de detalle.", body
    ))
    story.append(Paragraph(
        "El trabajo que se describe en este informe partió de una necesidad concreta: confirmar si la "
        "herramienta que ya se venía usando realmente cumplía con todo lo que ese documento de metodología "
        "exige, y, en caso de no cumplirlo, completar lo que faltara. No se trataba de construir algo "
        "nuevo desde cero, sino de auditar lo existente contra un estándar externo, cerrar las brechas "
        "encontradas, y dejar el sistema en condiciones de producir resultados que puedan sostenerse frente "
        "al resto del consorcio internacional.", body
    ))
    story.append(Paragraph(
        "A partir de ese punto de partida, el trabajo se extendió naturalmente hacia una segunda "
        "necesidad: una vez que se revisó a fondo cada parte del sistema, quedó en evidencia que no todo lo "
        "que existía aportaba al mismo objetivo. Algunas secciones habían quedado obsoletas, otras estaban "
        "rotas sin que nadie lo hubiera notado todavía, y otras respondían a experimentos puntuales que ya "
        "habían cumplido su propósito. Por eso el trabajo terminó cubriendo tanto la incorporación de lo "
        "que faltaba como la depuración de lo que ya no correspondía mantener.", body
    ))

    # ── 2. Diagnóstico ───────────────────────────────────────
    story.append(Paragraph("Diagnóstico frente a la metodología del proyecto", h1))
    story.append(Paragraph(
        "El primer paso fue comparar, punto por punto, lo que pide el documento de metodología contra lo "
        "que el sistema realmente hacía en ese momento. Del lado de las noticias, la herramienta ya "
        "cubría bien la recolección, el etiquetado por tipo de riesgo y el análisis de sentimiento, pero "
        "carecía de dos piezas que la metodología exige de forma explícita: un mecanismo para agrupar "
        "automáticamente las noticias por temas en común (lo que en investigación se conoce como modelado "
        "de tópicos), y un análisis que mostrara no solo si una noticia es positiva o negativa, sino cómo "
        "el medio enmarca el riesgo, a quién le atribuye la responsabilidad del problema, y qué tan grave "
        "presenta el daño causado. Esto último, llamado framing en la literatura de comunicación, es "
        "justamente uno de los tres objetivos que el documento de metodología fija para el análisis de "
        "noticias.", body
    ))
    story.append(Paragraph(
        "Del lado de los videos de YouTube, la brecha era más profunda. El sistema ya era capaz de "
        "recolectar videos y transcribirlos, pero el análisis se quedaba en una simple clasificación del "
        "tipo de riesgo, cuando la metodología pide un nivel de detalle mucho mayor: identificar, dentro "
        "de cada transcripción, por qué la persona entró al esquema, cómo la reclutaron, cuánto duró el "
        "engaño, qué mecanismos psicológicos se usaron para convencerla, por qué salió (cuando lo hizo), y "
        "quiénes son los actores involucrados y qué rol cumple cada uno dentro de la estructura de "
        "explotación. Ninguna de estas dimensiones estaba implementada todavía, así que esta fue la parte "
        "de mayor desarrollo dentro de todo el trabajo.", body
    ))
    story.append(Paragraph(
        "También se revisó la forma en que se recolectaban los videos. La metodología original del "
        "consorcio contempla el uso de una herramienta externa de pago (Apify) para esa tarea. Se evaluó "
        "esa alternativa frente a lo que el proyecto ya tenía resuelto de forma gratuita a través de las "
        "APIs oficiales de YouTube, y se decidió mantener el enfoque gratuito: cumple el mismo objetivo "
        "funcional, ya estaba probado, y evita un gasto recurrente que no aportaba una ventaja real para "
        "el volumen de datos que maneja el proyecto. Esta fue una decisión deliberada, no una omisión, y "
        "quedó documentada como tal para que el equipo pueda sustentarla si en algún momento se le "
        "pregunta por qué no se usó exactamente la herramienta que menciona el documento original.", body
    ))

    # ── 3. Desarrollo ─────────────────────────────────────────
    story.append(Paragraph("Desarrollo de las funcionalidades faltantes", h1))
    story.append(Paragraph(
        "Para cerrar la brecha de los videos, se construyó un flujo de tres etapas que corre después de "
        "que un video ya fue transcrito. En la primera etapa, un modelo de inteligencia artificial de "
        "Google (Gemini) lee la transcripción completa y extrae, como evidencia concreta, las nueve "
        "dimensiones que pide la metodología, citando siempre el fragmento exacto del video que respalda "
        "cada extracción junto con el razonamiento detrás de esa decisión. En la segunda etapa, el sistema "
        "junta todas esas extracciones a lo largo de los distintos videos procesados y le pide al mismo "
        "modelo que identifique patrones recurrentes entre ellas, generando así temas que agrupan videos "
        "distintos bajo una misma idea (por ejemplo, un tema que agrupe a todos los casos donde el primer "
        "contacto fue a través de un conocido o familiar). En la tercera etapa, se compilan todas las "
        "personas, organizaciones o plataformas mencionadas a lo largo de los videos y se las clasifica "
        "dentro de una tabla de siete roles posibles —quien diseña el esquema, quien lo opera día a día, "
        "quien recluta, quien facilita la operación sin ser el responsable directo, quien resulta víctima, "
        "quien apoya a la víctima, y quien interviene para detener el esquema—, de modo que una misma "
        "entidad pueda aparecer con más de un rol si la evidencia así lo sustenta.", body
    ))
    story.append(Paragraph(
        "Del lado de las noticias, la pieza de modelado de tópicos había existido antes en el proyecto, "
        "pero se perdió en una limpieza de código anterior sin que quedara ningún reemplazo. Se recuperó "
        "del historial del propio repositorio, se adaptó para que funcionara con la estructura actual de "
        "la base de datos, y se validó corriéndola sobre el conjunto completo de noticias ya recolectadas, "
        "confirmando que agrupa los artículos en categorías temáticas coherentes sin intervención manual. "
        "Esta pieza usa una técnica de agrupamiento estadístico sobre el contenido del texto, y no depende "
        "de ningún modelo de lenguaje de pago para funcionar, lo que la hace económicamente sostenible para "
        "correr sobre volúmenes grandes de artículos.", body
    ))
    story.append(Paragraph(
        "El análisis de framing, en cambio, se construyó enteramente nuevo. Se diseñó un mecanismo que le "
        "presenta cada noticia a un modelo de lenguaje de OpenAI y le pide que evalúe tres aspectos "
        "independientes entre sí: qué tan grave se presenta el riesgo descrito, a quién atribuye el "
        "artículo la responsabilidad del problema (a la persona afectada, a las instituciones que debieron "
        "regular el esquema, o a un problema estructural más amplio), y qué tipo y severidad de daño se "
        "describe. Este último punto resultó más complejo de lo previsto: un mismo artículo puede describir "
        "más de un tipo de daño a la vez —por ejemplo, pérdida económica y afectación emocional en el "
        "mismo caso— y el diseño tuvo que ajustarse para reconocer esa posibilidad en lugar de forzar una "
        "única categoría.", body
    ))

    story.append(KeepTogether([
        Paragraph("Verificación con datos reales", h1),
        Paragraph(
            "Cada una de estas piezas se probó directamente contra información real del proyecto antes de "
            "darla por terminada, no solo contra datos de ejemplo. Esa verificación resultó en tres "
            "hallazgos concretos que se corrigieron en el momento: primero, que una columna heredada de un "
            "esquema de análisis anterior —ya descontinuado— podía confundirse con la nueva, haciendo "
            "creer al sistema que cientos de noticias ya estaban analizadas cuando en realidad nunca habían "
            "pasado por el nuevo proceso; segundo, el caso ya mencionado de artículos con más de un tipo de "
            "daño simultáneo, que inicialmente se estaba perdiendo; y tercero, el hallazgo de que el "
            "proveedor de inteligencia artificial de Google había retirado de forma unilateral la versión "
            "del modelo que el proyecto usaba para leer noticias, lo cual ya estaba interrumpiendo esa "
            "parte del sistema en producción desde antes de este trabajo, sin que nadie lo hubiera "
            "detectado todavía. Los tres casos se corrigieron y se dejó el sistema configurado para que un "
            "cambio de modelo futuro por parte del proveedor no vuelva a pasar inadvertido.", body
        ),
    ]))

    # ── 4. Depuración ─────────────────────────────────────────
    story.append(Paragraph("Racionalización del sistema", h1))
    story.append(Paragraph(
        "Una vez completadas las funcionalidades pendientes, se revisó una por una cada sección del "
        "sistema para confirmar que siguiera aportando al flujo real de trabajo del proyecto. De esa "
        "revisión se concluyó que varias secciones ya no correspondía mantenerlas. Una pantalla de "
        "análisis básico mostraba categorías de clasificación que habían quedado obsoletas desde que el "
        "proyecto simplificó su esquema de etiquetado, y además duplicaba información que otras pantallas "
        "ya mostraban de forma más completa y actualizada. Un conjunto de dos pantallas dedicadas a "
        "comparar el desempeño de distintos modelos de inteligencia artificial gratuitos frente al modelo "
        "de pago que usa el proyecto se identificó como un experimento de validación metodológica paralelo, "
        "útil en su momento, pero ajeno al flujo de investigación que efectivamente alimenta los resultados "
        "del proyecto. Y una pantalla de gestión de palabras clave llevaba meses sin funcionar por una "
        "dependencia de código que ya no existía, duplicando además, de forma más limitada, lo que otra "
        "pantalla del sistema ya resolvía mejor, incluyendo la generación del propio documento de "
        "metodología que el consorcio exige para justificar las búsquedas realizadas.", body
    ))
    story.append(Paragraph(
        "En ningún caso esta depuración implicó pérdida de información: lo que se retiró fueron pantallas "
        "de interfaz y el código que las sostenía, nunca los datos ya guardados en la base de datos del "
        "proyecto, que permanecen intactos y disponibles si en el futuro se decide retomar alguna de esas "
        "líneas de trabajo.", body
    ))
    story.append(Paragraph(
        "En paralelo, se simplificó también la forma en que el sistema extrae el contenido de las "
        "noticias. Antes existían tres caminos posibles para esa tarea, cada uno dependiente de un "
        "proveedor de inteligencia artificial distinto, lo que multiplicaba el mantenimiento necesario sin "
        "una ganancia clara. Se consolidó en un solo camino basado en OpenAI, complementado con la "
        "extracción tradicional ya existente para los dos periódicos que cuentan con un mecanismo dedicado. "
        "Para que esta simplificación no implicara perder cobertura sobre el resto de los periódicos del "
        "proyecto, se incorporó un mecanismo propio de lectura de páginas web que no depende de ningún "
        "proveedor externo para extraer el texto, y que solo recurre a la inteligencia artificial para la "
        "clasificación final del contenido ya extraído. Esta pieza también se validó contra un artículo "
        "real de uno de los periódicos del proyecto antes de incorporarla.", body
    ))

    # ── 5. Documentación ──────────────────────────────────────
    story.append(Paragraph("Documentación generada", h1))
    story.append(Paragraph(
        "Como parte de este trabajo se produjeron, además del presente informe, otros tres documentos "
        "pensados para públicos distintos: una explicación en lenguaje sencillo de qué cambió y qué permite "
        "hacer ahora el sistema, disponible en español e inglés para facilitar su uso frente a los otros "
        "equipos del consorcio internacional; y un informe de metodología con mayor nivel de detalle "
        "técnico, que describe paso a paso el flujo actual de recolección y análisis, tanto para noticias "
        "como para videos, junto con el listado de herramientas empleadas en cada etapa. Todos estos "
        "documentos, junto con el presente, se entregan en formato PDF.", body
    ))

    # ── 6. Ampliación ─────────────────────────────────────────
    story.append(Paragraph("Ampliación de la recolección de datos", h1))
    story.append(Paragraph(
        "Por último, se preparó un mecanismo para incorporar al sistema videos de YouTube que hayan sido "
        "identificados y transcritos por fuera de la aplicación —por ejemplo, mediante una búsqueda "
        "asistida por otra herramienta de inteligencia artificial— sin necesidad de repetir el proceso de "
        "recolección en vivo. Esto incluyó definir con precisión qué información mínima debe traer cada "
        "registro para poder incorporarse de forma confiable (identificador del video, título, canal, "
        "fecha, métricas básicas y la transcripción completa, entre otros datos), y una guía de búsqueda "
        "que enmarca explícitamente el propósito de investigación del proyecto, de modo que la selección "
        "de videos responda a los mismos criterios de relevancia que ya rigen el resto del sistema y no a "
        "un criterio genérico de popularidad o entretenimiento. El mecanismo de carga correspondiente se "
        "probó de extremo a extremo, incluyendo el caso de registros que se actualizan en lugar de "
        "duplicarse cuando el mismo video se vuelve a cargar más de una vez.", body
    ))

    # ── 7. Cierre ──────────────────────────────────────────────
    story.append(Paragraph("Estado actual", h1))
    story.append(Paragraph(
        "Al cierre de este trabajo, el sistema cubre de forma verificada cada uno de los objetivos que "
        "fija el documento de metodología del proyecto, tanto para noticias como para videos, y quedó "
        "además más liviano de mantener que al inicio, con menos piezas duplicadas o fuera de uso. Lo que "
        "resta de aquí en adelante no es trabajo de desarrollo, sino de operación: seguir alimentando el "
        "sistema con más contenido recolectado, dejar correr los análisis ya construidos sobre ese "
        "contenido, y que una persona del equipo revise y confirme los temas y las clasificaciones que la "
        "inteligencia artificial propone antes de que se usen como resultado definitivo en cualquier "
        "reporte de investigación —ese paso de revisión humana está contemplado a propósito dentro del "
        "diseño, no es un pendiente que haya quedado sin resolver.", body
    ))

    return story


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PATH), pagesize=A4,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        leftMargin=2.3 * cm, rightMargin=2.3 * cm,
        title="Informe Administrativo del Proyecto", author="Proyecto Jóvenes Ecuador"
    )
    doc.build(build_doc())
    print(f"✅ PDF generado: {OUT_PATH}")


if __name__ == "__main__":
    main()
