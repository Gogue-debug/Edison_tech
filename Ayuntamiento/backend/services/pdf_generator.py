"""
Genera el PDF del borrador de resolución usando ReportLab.
El fichero se guarda en PDF_OUTPUT_DIR (.tmp/pdfs/ por defecto).
"""

import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    HRFlowable,
)

from backend.config import get_settings


def generar_pdf(solicitud_id: int, borrador_texto: str) -> str:
    """
    Genera el PDF y devuelve la ruta absoluta del fichero creado.
    """
    settings = get_settings()
    output_dir = settings.pdf_output_dir
    os.makedirs(output_dir, exist_ok=True)

    filename = f"borrador_{solicitud_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=3 * cm,
        rightMargin=2 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
    )

    styles = getSampleStyleSheet()
    story = []

    # Header
    header_style = ParagraphStyle(
        "Header",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.grey,
        spaceAfter=2,
    )
    story.append(Paragraph("AYUNTAMIENTO — PLATAFORMA DE ASISTENCIA COGNITIVA", header_style))
    story.append(Paragraph(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}", header_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Spacer(1, 0.5 * cm))

    # Watermark notice
    draft_style = ParagraphStyle(
        "Draft",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.red,
        fontName="Helvetica-Bold",
        spaceAfter=12,
    )
    story.append(Paragraph("⚠ BORRADOR — Pendiente de revisión y firma del funcionario competente", draft_style))

    # Body
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=16,
        spaceAfter=6,
    )

    # Split by newlines and render as paragraphs
    for line in borrador_texto.split("\n"):
        stripped = line.strip()
        if stripped:
            # Bold lines that look like section headers (ALL CAPS or start with digit+dot)
            if stripped.isupper() or (len(stripped) > 2 and stripped[0].isdigit() and stripped[1] == "."):
                story.append(Paragraph(f"<b>{stripped}</b>", body_style))
            else:
                story.append(Paragraph(stripped, body_style))
        else:
            story.append(Spacer(1, 0.3 * cm))

    # Footer
    story.append(Spacer(1, cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    footer_style = ParagraphStyle(
        "Footer",
        parent=styles["Normal"],
        fontSize=8,
        textColor=colors.grey,
        spaceAfter=2,
    )
    story.append(Paragraph(
        "Generado por Técnico Virtual Asistente — Ley 40/2015, art. 41. "
        "Este documento NO tiene validez jurídica hasta su firma por el funcionario competente.",
        footer_style,
    ))

    doc.build(story)
    return filepath
