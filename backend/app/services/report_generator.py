"""
Report Generation service.
Produces professional AI Risk Assessment reports as PDF (reportlab) and DOCX
(python-docx) from an Analysis + RiskFinding dataset.
"""
import os
from datetime import datetime
from xml.sax.saxutils import escape

from app.config import settings


def _safe_list(value):
    return value if isinstance(value, list) else ([] if value is None else [value])


def _safe_text(value):
    return escape(str(value or "N/A"))


def generate_pdf_report(document, analysis, findings) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )

    filename = f"report_{document.id}.pdf"
    out_path = os.path.join(settings.REPORT_DIR, filename)

    doc = SimpleDocTemplate(out_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], textColor=colors.HexColor("#1F6F4E"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=colors.HexColor("#1F6F4E"))
    body = styles["BodyText"]

    story = []
    story.append(Paragraph("AI Contract & Legal Document Risk Report", title_style))
    story.append(Paragraph(f"Document: {document.filename}", body))
    story.append(Paragraph(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", body))
    story.append(Spacer(1, 12))

    if analysis:
        story.append(Paragraph("Overall Risk Score", h2))
        story.append(Paragraph(f"{analysis.overall_risk_score} / 100", body))
        story.append(Spacer(1, 8))

        story.append(Paragraph("Executive Summary", h2))
        story.append(Paragraph(_safe_text(analysis.executive_summary), body))
        story.append(Spacer(1, 8))

        story.append(Paragraph("Contract Details", h2))
        details = [
            ["Contract Type", analysis.contract_type or "N/A"],
            ["Parties", ", ".join(_safe_list(analysis.parties)) or "N/A"],
            ["Effective Date", analysis.effective_date or "N/A"],
            ["Expiry Date", analysis.expiry_date or "N/A"],
        ]
        table = Table(details, colWidths=[5 * cm, 10 * cm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8F5E9")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(table)
        story.append(Spacer(1, 8))

        story.append(Paragraph("Key Obligations", h2))
        for item in _safe_list(analysis.key_obligations):
            story.append(Paragraph(f"• {_safe_text(item)}", body))
        story.append(Spacer(1, 8))

        story.append(Paragraph("Clause Analysis", h2))
        clause_rows = [
            ["Payment Terms", _safe_text(analysis.payment_terms)],
            ["Renewal Clause", _safe_text(analysis.renewal_clause)],
            ["Confidentiality Clause", _safe_text(analysis.confidentiality_clause)],
            ["Termination Clause", _safe_text(analysis.termination_clause)],
            ["Responsibilities", _safe_text(analysis.responsibilities)],
        ]
        clause_table = Table(clause_rows, colWidths=[5 * cm, 10 * cm])
        clause_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F7F4")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(clause_table)
        story.append(Spacer(1, 8))

        story.append(Paragraph("Recommended Actions", h2))
        for item in _safe_list(analysis.recommended_actions):
            story.append(Paragraph(f"• {_safe_text(item)}", body))

    story.append(PageBreak())
    story.append(Paragraph("AI Risk Assessment — Detected Findings", h2))
    if findings:
        rows = [["Category", "Title", "Severity", "Confidence"]]
        for f in findings:
            rows.append([f.category, f.title, f.severity.upper(), f"{f.confidence:.0%}"])
        risk_table = Table(rows, colWidths=[4 * cm, 6 * cm, 3 * cm, 2.5 * cm])
        risk_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F6F4E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(risk_table)
        story.append(Spacer(1, 10))
        for f in findings:
            story.append(Paragraph(f"<b>{_safe_text(f.title)}</b> ({_safe_text(f.severity.upper())})", body))
            story.append(Paragraph(_safe_text(f.explanation or f.description), body))
            story.append(Spacer(1, 6))
    else:
        story.append(Paragraph("No significant risks detected.", body))

    doc.build(story)
    return out_path


def generate_docx_report(document, analysis, findings) -> str:
    import docx
    from docx.shared import Pt, RGBColor

    filename = f"report_{document.id}.docx"
    out_path = os.path.join(settings.REPORT_DIR, filename)

    d = docx.Document()
    title = d.add_heading("AI Contract & Legal Document Risk Report", level=0)
    title.runs[0].font.color.rgb = RGBColor(0x1F, 0x6F, 0x4E)

    d.add_paragraph(f"Document: {document.filename}")
    d.add_paragraph(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")

    if analysis:
        d.add_heading("Overall Risk Score", level=1)
        d.add_paragraph(f"{analysis.overall_risk_score} / 100")

        d.add_heading("Executive Summary", level=1)
        d.add_paragraph(analysis.executive_summary or "N/A")

        d.add_heading("Contract Details", level=1)
        d.add_paragraph(f"Contract Type: {analysis.contract_type or 'N/A'}")
        d.add_paragraph(f"Parties: {', '.join(_safe_list(analysis.parties)) or 'N/A'}")
        d.add_paragraph(f"Effective Date: {analysis.effective_date or 'N/A'}")
        d.add_paragraph(f"Expiry Date: {analysis.expiry_date or 'N/A'}")

        d.add_heading("Key Obligations", level=1)
        for item in _safe_list(analysis.key_obligations):
            d.add_paragraph(str(item), style="List Bullet")

        d.add_heading("Clause Analysis", level=1)
        for label, value in [
            ("Payment Terms", analysis.payment_terms),
            ("Renewal Clause", analysis.renewal_clause),
            ("Confidentiality Clause", analysis.confidentiality_clause),
            ("Termination Clause", analysis.termination_clause),
            ("Responsibilities", analysis.responsibilities),
        ]:
            p = d.add_paragraph()
            p.add_run(f"{label}: ").bold = True
            p.add_run(str(value or "N/A"))

        d.add_heading("Recommended Actions", level=1)
        for item in _safe_list(analysis.recommended_actions):
            d.add_paragraph(item, style="List Bullet")

    d.add_heading("AI Risk Assessment — Detected Findings", level=1)
    if findings:
        table = d.add_table(rows=1, cols=4)
        table.style = "Light Grid Accent 1"
        hdr = table.rows[0].cells
        hdr[0].text, hdr[1].text, hdr[2].text, hdr[3].text = "Category", "Title", "Severity", "Confidence"
        for f in findings:
            row = table.add_row().cells
            row[0].text, row[1].text = f.category, f.title
            row[2].text, row[3].text = f.severity.upper(), f"{f.confidence:.0%}"

        d.add_paragraph()
        for f in findings:
            p = d.add_paragraph()
            run = p.add_run(f"{f.title} ({f.severity.upper()})")
            run.bold = True
            d.add_paragraph(f.explanation or f.description)
    else:
        d.add_paragraph("No significant risks detected.")

    d.save(out_path)
    return out_path
