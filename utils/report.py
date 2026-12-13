from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def build_scorecard_pdf(name: str, role: str, evaluation: dict) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    pdf.setTitle("AI Interview Scorecard")

    pdf.setFillColorRGB(0.075, 0.12, 0.24)
    pdf.rect(0, height - 130, width, 130, fill=1, stroke=0)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(48, height - 62, "Interview Scorecard")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(48, height - 88, f"{name}  |  {role}")

    y = height - 170
    pdf.setFillColorRGB(0.1, 0.1, 0.12)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(48, y, f"Overall score: {evaluation['overall_score']}/100")
    y -= 34
    pdf.setFont("Helvetica", 11)
    pdf.drawString(
        48,
        y,
        f"Technical: {evaluation['technical_score']}  |  Communication: "
        f"{evaluation['communication_score']}  |  Resume alignment: "
        f"{evaluation.get('resume_alignment_score', 'N/A')}",
    )
    y -= 42

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(48, y, "Key strengths")
    y -= 24
    pdf.setFont("Helvetica", 11)
    for item in evaluation["strengths"]:
        pdf.drawString(58, y, f"- {item}")
        y -= 20

    y -= 18
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(48, y, "Areas for improvement")
    y -= 24
    pdf.setFont("Helvetica", 11)
    for item in evaluation["improvements"]:
        pdf.drawString(58, y, f"- {item}")
        y -= 20

    y -= 18
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(48, y, "Final verdict")
    y -= 24
    pdf.setFont("Helvetica", 11)
    verdict = evaluation["final_verdict"]
    while verdict:
        line = verdict[:90]
        verdict = verdict[90:]
        pdf.drawString(58, y, line)
        y -= 18

    pdf.save()
    return buffer.getvalue()
