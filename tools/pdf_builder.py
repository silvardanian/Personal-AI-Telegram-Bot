from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_LEFT
from io import BytesIO


def build_pdf(title: str, audience: str, duration: int, summary: str,
              plan: str, links: list) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
                            leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                            topMargin=0.7 * inch, bottomMargin=0.7 * inch)

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, spaceAfter=8, spaceBefore=12)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=11, leading=15, alignment=TA_LEFT, spaceAfter=8)
    link_style = ParagraphStyle("Link", parent=body, textColor="blue")

    story = []
    story.append(Paragraph(title, h1))
    story.append(Paragraph(f"<b>Audience:</b> {audience}", body))
    story.append(Paragraph(f"<b>Duration:</b> {duration} minutes", body))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Summary", h2))
    for paragraph in summary.split("\n\n"):
        if paragraph.strip():
            story.append(Paragraph(paragraph.replace("\n", "<br/>"), body))

    story.append(Paragraph("Teaching Plan", h2))
    for paragraph in plan.split("\n\n"):
        if paragraph.strip():
            story.append(Paragraph(paragraph.replace("\n", "<br/>"), body))

    if links:
        story.append(Paragraph("Useful Links", h2))
        for link in links:
            title_text = link.get("title", "Resource")
            url = link.get("url", "")
            summ = link.get("summary", "")[:200]
            story.append(Paragraph(f'<b>{title_text}</b><br/><a href="{url}">{url}</a><br/>{summ}', link_style))
            story.append(Spacer(1, 6))

    doc.build(story)
    return buf.getvalue()