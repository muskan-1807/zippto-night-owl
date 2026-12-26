
from pathlib import Path
from xml.sax.saxutils import escape
from tempfile import TemporaryDirectory

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    PageBreak, Preformatted
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from pypdf import PdfWriter

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"

styles = getSampleStyleSheet()

styles["Title"].textColor = colors.HexColor("#142B45")
styles["Heading1"].textColor = colors.HexColor("#142B45")
styles["Heading2"].textColor = colors.HexColor("#176B78")
styles["BodyText"].fontSize = 10
styles["BodyText"].leading = 15

mono = ParagraphStyle(
    "CodeBlock",
    fontName="Courier",
    fontSize=7.5,
    leading=11,
    textColor=colors.HexColor("#24364B"),
    backColor=colors.HexColor("#F0F4F8"),
    spaceAfter=5
)

story = []


def add_markdown(filename):
    content = (REPORTS / filename).read_text(
        encoding="utf-8-sig"
    )

    in_code = False

    for line in content.splitlines():
        line = line.rstrip()

        if line.strip().startswith("```"):
            in_code = not in_code
            continue

        if in_code or line.startswith("|"):
            story.append(
                Preformatted(
                    line,
                    mono,
                    maxLineLength=100
                )
            )
        elif line.startswith("# "):
            story.append(
                Paragraph(escape(line[2:]), styles["Title"])
            )
        elif line.startswith("## "):
            story.append(
                Paragraph(escape(line[3:]), styles["Heading1"])
            )
        elif line.startswith("### "):
            story.append(
                Paragraph(escape(line[4:]), styles["Heading2"])
            )
        elif line.strip():
            story.append(
                Paragraph(escape(line), styles["BodyText"])
            )
        else:
            story.append(Spacer(1, 5))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.line(40, 42, A4[0] - 40, 42)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(
        40, 28, "ZIP P TO NIGHT OWL | INDIA AI OPEN"
        .replace("ZIP P TO", "ZIP P TO".replace(" ", ""))
    )
    canvas.drawRightString(
        A4[0] - 40, 28, str(doc.page)
    )
    canvas.restoreState()


story.append(Spacer(1, 100))
story.append(Paragraph("ZIP P TO NIGHT OWL".replace(
    "ZIP P TO", "ZIPPTO"
), styles["Title"]))

story.append(Paragraph(
    "Business Analytics and AI Intelligence",
    styles["Heading1"]
))

story.append(Spacer(1, 20))
story.append(Paragraph(
    "Final Analytical Report | India AI Open",
    styles["Heading2"]
))
story.append(Paragraph(
    "Muskan | BIT Mesra",
    styles["BodyText"]
))

story.append(Spacer(1, 30))
story.append(Paragraph(
    "Unit Economics | SQL | Experimentation | "
    "Forecasting | Business Intelligence | AI Copilot",
    styles["BodyText"]
))

for filename in [
    "FINAL_REPORT.md",
    "business_questions_answers.md",
    "daytime_spillover_notes.md",
    "forecast_methodology.md"
]:
    story.append(PageBreak())
    add_markdown(filename)

with TemporaryDirectory() as temp:
    intermediate = Path(temp) / "analysis.pdf"

    doc = SimpleDocTemplate(
        str(intermediate),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=45,
        bottomMargin=55,
        title="Zippto Night Owl - Final Analytical Report",
        author="Muskan"
    )

    doc.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    writer = PdfWriter()

    writer.append(str(intermediate))

    writer.append(str(
        REPORTS / "Zippto_CFO_Decision_Memo.pdf"
    ))

    writer.append(str(
        REPORTS / "Zippto_AI_Judgment_Report.pdf"
    ))

    output = REPORTS / "Zippto_Final_Submission_Report.pdf"

    writer.add_metadata({
        "/Title": "Zippto Night Owl - Final Submission Report",
        "/Author": "Muskan"
    })

    with output.open("wb") as f:
        writer.write(f)

    print("Final PDF created:", output)
    print("Total pages:", len(writer.pages))
