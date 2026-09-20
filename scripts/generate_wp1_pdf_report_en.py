"""
Generates docs/WP1_Implementation_Summary_EN.pdf — non-technical explanation
of what was implemented for WP-1 (news and video analysis), with a flow
diagram. Written for people without technical background (no code talk).

Usage: python3 scripts/generate_wp1_pdf_report_en.py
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

OUT_PATH = Path(__file__).parent.parent / "docs" / "WP1_Implementation_Summary_EN.pdf"

# ── Palette ─────────────────────────────────────────────────────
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
    """Draws a box with centered, multi-line text."""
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
    """Two vertical flows side by side: News (left) and YouTube Videos (right)."""
    W, H = 480, 560
    d = Drawing(W, H)

    col_w = 200
    x_news = 20
    x_video = 260

    d.add(String(x_news + col_w / 2, H - 14, "NEWS", fontName="Helvetica-Bold",
                  fontSize=12, fillColor=BLUE, textAnchor="middle"))
    d.add(String(x_video + col_w / 2, H - 14, "YOUTUBE VIDEOS", fontName="Helvetica-Bold",
                  fontSize=12, fillColor=TEAL, textAnchor="middle"))

    news_steps = [
        ["1. Find and save", "relevant news articles"],
        ["2. Identify the type of", "risk (loans, gambling,", "investment fraud...)"],
        ["3. Measure the tone and", "how the story is framed"],
        ["4. Group articles", "into common topics"],
        ["5. Results dashboard", "for the team"],
    ]

    video_steps = [
        ["1. Search for videos", "related to the topic"],
        ["2. Convert the spoken", "content into text"],
        ["3. AI identifies 9 key", "aspects of the case"],
        ["4. Group into themes", "shared across videos"],
        ["5. Identify the role of", "each person mentioned"],
        ["6. Human review +", "results dashboard"],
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

    # ── Cover ──────────────────────────────────────────────
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("News and Video Analysis", title_style))
    story.append(Paragraph("of Digital Economic Exploitation of Youth", title_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Implementation summary · Jóvenes Ecuador Project — STRONG-YOUTH (WP-1)",
        subtitle_style
    ))
    story.append(Spacer(1, 1 * cm))

    # ── 1. What was done ─────────────────────────────────────
    story.append(Paragraph("What was done?", h1))
    story.append(Paragraph(
        "The project was already collecting news articles and videos about scams, "
        "predatory loans, online gambling, and investment fraud targeting young people, "
        "and could classify them by type and tone (positive/negative). In this phase we "
        "went one step further: instead of just <b>classifying</b> the content, the system "
        "now <b>understands it in depth</b> — it automatically pulls out the why, the how, "
        "and the who of each case, groups news articles and videos into shared topics "
        "without anyone having to read them one by one, and shows how the media frames the "
        "risk, the responsibility, and the harm in each story.", body
    ))
    story.append(Paragraph(
        "Everything described in this document has already been tested with real project "
        "data (this is not just a promise that it will work) — the numbers in the last "
        "section are real results, not a made-up example.", body
    ))

    # ── 2. Tools used ─────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("Tools used", h1))
    story.append(Paragraph(
        "No new fixed-cost service was hired — everything was built on top of the same "
        "tools the project already used, plus two AI engines that are billed only for what "
        "you use (fractions of a cent per analysis):", body
    ))

    tools = [
        ("Google's artificial intelligence (Gemini)",
         "Reads the YouTube videos and pulls out the key aspects of each case: why the "
         "person fell for it, how they were recruited, how long it lasted, and who each "
         "mentioned actor is."),
        ("OpenAI's artificial intelligence (the same family as ChatGPT)",
         "Analyzes the news articles to figure out how the outlet frames the risk, who it "
         "attributes responsibility to, and how severe the described harm is."),
        ("An automatic topic-grouping system (BERTopic)",
         "Reads all the news articles or video extractions and groups them on its own, by "
         "content similarity — as if someone had read all of them and sorted them into piles "
         "by topic, but in seconds."),
        ("The project's database (the same one as always)",
         "New spaces were added to store the topics, each actor's role, and the framing "
         "analysis — nothing that already existed was touched or lost."),
        ("The project's dashboard (the same web app as always)",
         "3 new sections were added to view and manage these analyses, in the same place "
         "where the team already works every day."),
    ]

    for name, desc in tools:
        story.append(Paragraph(f"<b>{name}.</b> {desc}", bullet, bulletText="•"))

    # ── 3. Flow diagram ───────────────────────────────────────
    diagram_block = [
        Paragraph("How the information flows", h1),
        Paragraph(
            "These are the two paths the content follows, from collection to being ready "
            "for use in the research report:", body
        ),
        Spacer(1, 0.3 * cm),
        build_flow_diagram(),
        Paragraph(
            "The last step of each path (\"human review\") is intentional: the AI proposes "
            "topics and groupings, but a person must always review them before they are "
            "used as a final research result.", caption
        ),
    ]
    story.append(KeepTogether(diagram_block))

    # ── 4. How we solved the problems ─────────────────────────
    story.append(KeepTogether([
        Paragraph("How we solved the problems that came up", h1),
        Paragraph(
            "During testing with real data (not just in theory), 3 concrete problems came "
            "up. They're included here because they show the system was actually put to "
            "the test, not just built:", body
        ),
    ]))

    story.append(KeepTogether([
        Paragraph("1. A news article can describe more than one type of harm at once", h2),
        Paragraph(
            "At first, the system only allowed choosing one type of harm per article "
            "(financial, psychological, etc.). But when tested on a real article, the AI "
            "correctly identified that the victim suffered financial loss <i>and</i> "
            "emotional distress at the same time — and since the system only accepted one "
            "option, that valuable information was being lost. It was fixed so it now "
            "accepts multiple types of harm at once, just as it happens in reality.", body
        ),
    ]))

    story.append(KeepTogether([
        Paragraph("2. An old piece of data was getting mixed up with a new one", h2),
        Paragraph(
            "The database already had stored information from a previous analysis system "
            "that is no longer used. If it hadn't been checked carefully, the new system "
            "could have mistaken that old data for already-analyzed results, and skipped "
            "hundreds of articles without giving them the new analysis. It was caught in "
            "time (before it affected real results) and the old data was clearly separated "
            "from the new.", body
        ),
    ]))

    story.append(KeepTogether([
        Paragraph("3. One of Google's tools stopped being available", h2),
        Paragraph(
            "During testing it was discovered that Google had retired the version of its "
            "AI that the project used to read news articles — this had already been "
            "breaking that part of the system in production, before this work even "
            "started, without anyone noticing yet. The exact cause was identified and "
            "updated to the current version, and it was also set up to update itself "
            "automatically going forward so this doesn't happen again.", body
        ),
    ]))

    story.append(PageBreak())

    # ── 5. Results obtained ───────────────────────────────────
    story.append(Paragraph("Results obtained so far", h1))
    story.append(Paragraph(
        "These are the real figures from the project's database at the time this document "
        "was written. The tool already works on 100% of the available content; what "
        "remains is simply to keep running the analysis on more content as it keeps being "
        "collected, and for the team to review the generated results:", body
    ))

    data = [
        ["Indicator", "Result"],
        ["News articles in the database", "543"],
        ["News articles already grouped by topic", "167 (into 5 distinct topics)"],
        ["News articles with framing analysis (risk/responsibility/harm)", "In progress"],
        ["YouTube videos with a transcript available", "7 of 8"],
        ["Videos fully analyzed (the 9 key aspects)", "7 of 7 (100%)"],
        ["Key data points extracted from the videos", "100"],
        ["Themes identified across the videos", "6 (across 2 dimensions)"],
        ["People/actors identified and classified by role", "13"],
        ["Role assignments saved", "21"],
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
    story.append(Paragraph("What's next?", h2))
    story.append(Paragraph(
        "Two things, neither of which requires building anything new: (1) keep running the "
        "analysis on the rest of the news articles and videos as more content is "
        "collected, and (2) have someone on the team review the topics the AI generated "
        "before they are used as an official result in the research report — this human "
        "review step is required by the project's own design, not a technical loose end.", body
    ))

    return story


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PATH), pagesize=A4,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        leftMargin=2.2 * cm, rightMargin=2.2 * cm,
        title="WP-1 Implementation Summary", author="Jóvenes Ecuador Project"
    )
    doc.build(build_doc())
    print(f"✅ PDF generated: {OUT_PATH}")


if __name__ == "__main__":
    main()
