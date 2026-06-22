"""PDF report generation using reportlab.

Produces a one/two-page clinical summary: patient details, the AI assessment (type +
confidence + severity), the Grad-CAM image, the treatment recommendation with AWaRe
tags and referral urgency, and the mandatory disclaimer footer.
"""
from __future__ import annotations
import io
from datetime import datetime
from pathlib import Path

import numpy as np

from app import config


def _rgb_to_reader(rgb: np.ndarray):
    from PIL import Image
    from reportlab.lib.utils import ImageReader
    buf = io.BytesIO()
    Image.fromarray(rgb.astype("uint8")).save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def build_report(out_path: str | Path, *, patient: dict, inference, severity,
                 recommendation, gradcam_rgb=None) -> Path:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas

    out_path = Path(out_path)
    c = canvas.Canvas(str(out_path), pagesize=A4)
    W, H = A4
    x = 18 * mm
    y = H - 20 * mm

    def line(txt, size=10, bold=False, dy=6 * mm, color=colors.black):
        nonlocal y
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, y, str(txt))
        y -= dy

    # Header band
    c.setFillColor(colors.HexColor("#1F3864"))
    c.rect(0, H - 16 * mm, W, 16 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(x, H - 11 * mm, config.APP_NAME)
    c.setFont("Helvetica", 8)
    c.drawRightString(W - 18 * mm, H - 11 * mm,
                      datetime.now().strftime("%Y-%m-%d %H:%M"))
    y = H - 24 * mm

    line("Patient", 11, bold=True)
    pid = patient.get("patient_id", "-")
    line(f"ID: {pid}    Age: {patient.get('age','-')}    Sex: {patient.get('sex_label','-')}")
    line(f"HIV status: {patient.get('hiv_label','-')}    Prior antibiotics: {patient.get('prior_label','-')}")
    line(f"Allergies: {patient.get('allergies_text') or 'none recorded'}", dy=8 * mm)

    line("AI Assessment", 11, bold=True)
    conf = f"{inference.confidence*100:.1f}%"
    flag = "  [ATYPICAL — clinician review advised]" if inference.atypical else ""
    line(f"Pneumonia type (fused): {inference.predicted_type}  (confidence {conf}){flag}")
    line(f"Severity (CRB-65 = {severity.score}): {severity.tier_label}")
    fired = ", ".join(k for k, v in severity.components.items() if v) or "none"
    line(f"CRB-65 criteria met: {fired}")
    if inference.stub:
        line("NOTE: stub predictions (no trained models loaded).", color=colors.red)
    y -= 2 * mm

    # Grad-CAM image (right column)
    if gradcam_rgb is not None:
        try:
            img = _rgb_to_reader(gradcam_rgb)
            size = 50 * mm
            c.drawImage(img, W - 18 * mm - size, y - size + 6 * mm, size, size,
                        preserveAspectRatio=True)
            c.setFont("Helvetica-Oblique", 7)
            c.drawString(W - 18 * mm - size, y - size + 2 * mm, "Grad-CAM (model attention)")
        except Exception:
            pass

    line("Treatment Recommendation", 11, bold=True)
    urg_color = {"ROUTINE": colors.HexColor("#2E7D32"),
                 "PROMPT": colors.HexColor("#E65100"),
                 "EMERGENCY": colors.HexColor("#C62828")}.get(recommendation.referral_urgency, colors.black)
    line(f"Referral urgency: {recommendation.referral_urgency}", bold=True, color=urg_color)
    line(recommendation.referral_action, 9)
    line("Primary regimen:", bold=True)
    for d in recommendation.primary_regimen:
        line(f"  - {d.drug} ({d.aware}) {d.route} {d.dose} {d.duration}".strip(), 9)
    if recommendation.alternatives:
        line("Alternatives / additions:", bold=True)
        for d in recommendation.alternatives:
            line(f"  - {d.drug} ({d.aware}) {d.route} {d.dose} {d.duration}".strip(), 9)
    if recommendation.clinical_notes:
        line("Clinical notes:", bold=True)
        for n in recommendation.clinical_notes:
            for chunk in _wrap(n, 105):
                line("  " + chunk, 8)

    # Disclaimer footer
    c.setStrokeColor(colors.grey)
    c.line(x, 20 * mm, W - 18 * mm, 20 * mm)
    c.setFont("Helvetica-Oblique", 7)
    c.setFillColor(colors.grey)
    ty = 17 * mm
    for chunk in _wrap(config.DISCLAIMER, 135):
        c.drawString(x, ty, chunk)
        ty -= 3.2 * mm

    c.showPage()
    c.save()
    return out_path


def _wrap(text: str, width: int):
    words, line, out = text.split(), "", []
    for w in words:
        if len(line) + len(w) + 1 > width:
            out.append(line); line = w
        else:
            line = (line + " " + w).strip()
    if line:
        out.append(line)
    return out
