"""Screen 4 — Results: AI assessment, Grad-CAM, treatment plan, and PDF export."""
from __future__ import annotations
import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                             QFrame, QScrollArea, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage

from app import config
from app.ui.widgets import Card, heading, muted, Pill
from app.ui.theme import COLORS
from app.core import report


class ResultsScreen(QWidget):
    restart = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._payload = None
        self._patient = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24); outer.setSpacing(14)

        head = QHBoxLayout()
        head.addWidget(heading("Assessment & Recommendation"))
        head.addStretch(1)
        self.new_btn = QPushButton("New patient"); self.new_btn.setObjectName("Secondary")
        self.new_btn.clicked.connect(self.restart.emit)
        self.pdf_btn = QPushButton("Export PDF report")
        self.pdf_btn.clicked.connect(self._export_pdf)
        head.addWidget(self.new_btn); head.addWidget(self.pdf_btn)
        outer.addLayout(head)

        self.banner = QFrame(); self.banner.setObjectName("Banner")
        bl = QVBoxLayout(self.banner); bl.setContentsMargins(12, 8, 12, 8)
        self.banner_lbl = QLabel(config.DISCLAIMER); self.banner_lbl.setWordWrap(True)
        self.banner_lbl.setObjectName("Muted")
        bl.addWidget(self.banner_lbl)
        outer.addWidget(self.banner)

        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        body = QWidget(); self.body = QHBoxLayout(body)
        self.body.setSpacing(16); self.body.setContentsMargins(0, 0, 0, 0)

        # Left: image + AI assessment
        self.left = Card()
        self.cam_label = QLabel("Grad-CAM"); self.cam_label.setAlignment(Qt.AlignCenter)
        self.cam_label.setMinimumSize(320, 320)
        self.cam_label.setStyleSheet("background:#0E1726;border-radius:8px;")
        self.left.layout().addWidget(heading("Imaging", "H2"))
        self.left.layout().addWidget(self.cam_label)
        self.cam_caption = muted("Model attention (Grad-CAM) on the predicted class.")
        self.left.layout().addWidget(self.cam_caption)
        self.assessment = QLabel(); self.assessment.setWordWrap(True)
        self.left.layout().addWidget(self.assessment)

        # Right: treatment
        self.right = Card()
        self.right.layout().addWidget(heading("Treatment", "H2"))
        self.urgency_row = QHBoxLayout()
        self.right.layout().addLayout(self.urgency_row)
        self.treatment = QLabel(); self.treatment.setWordWrap(True)
        self.treatment.setTextFormat(Qt.RichText)
        self.right.layout().addWidget(self.treatment)
        self.right.layout().addStretch(1)

        self.body.addWidget(self.left, 1)
        self.body.addWidget(self.right, 1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    # ------------------------------------------------------------------
    def show_result(self, payload: dict, patient: dict):
        self._payload, self._patient = payload, patient
        inf = payload["inference"]; sev = payload["severity"]; rec = payload["recommendation"]

        # Grad-CAM / image
        img = inf.gradcam_rgb if inf.gradcam_rgb is not None else inf.display_rgb
        if img is not None:
            img = np.ascontiguousarray(img.astype("uint8"))
            h, w, _ = img.shape
            qimg = QImage(img.data, w, h, 3 * w, QImage.Format_RGB888)
            self.cam_label.setPixmap(QPixmap.fromImage(qimg).scaled(
                360, 360, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.cam_label.setText("No image" if not inf.stub else "Stub mode — no image analysis")

        conf = f"{inf.confidence*100:.1f}%"
        flag = "  •  <b style='color:#C62828'>ATYPICAL — clinician review advised</b>" if inf.atypical else ""
        stub = ""
        if inf.stub:
            reasons = "<br>".join(f"&nbsp;&nbsp;• {n}" for n in (inf.notes or []))
            stub = (f"<br><span style='color:#C62828'>{reasons}</span>")
        self.assessment.setText(
            f"<b>Type (fused):</b> {inf.predicted_type} &nbsp; ({conf}){flag}<br>"
            f"<b>CRB-65:</b> {sev.score} → {sev.tier_label}<br>"
            f"<span style='color:{COLORS['muted']}'>CNN {self._fmt(inf.cnn_softmax)} · "
            f"Clinical {self._fmt(inf.clinical_softmax)} · Fused {self._fmt(inf.fused_softmax)}</span>{stub}")

        # urgency pill (clear previous safely: stretch items have no widget)
        while self.urgency_row.count():
            item = self.urgency_row.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        ucolor = {"ROUTINE": COLORS["routine"], "PROMPT": COLORS["prompt"],
                  "EMERGENCY": COLORS["emergency"]}.get(rec.referral_urgency, COLORS["muted"])
        self.urgency_row.addWidget(Pill(rec.referral_urgency, ucolor))
        self.urgency_row.addStretch(1)

        # treatment text
        def drug_line(d):
            return f"&nbsp;&nbsp;• <b>{d.drug}</b> <span style='color:{COLORS['muted']}'>({d.aware})</span> {d.route} {d.dose} {d.duration}".rstrip()
        html = [f"<span style='color:{COLORS['muted']}'>{rec.referral_action}</span><br><br>"]
        html.append("<b>Primary regimen</b><br>" + "<br>".join(drug_line(d) for d in rec.primary_regimen))
        if rec.alternatives:
            html.append("<br><br><b>Alternatives / additions</b><br>" +
                        "<br>".join(drug_line(d) for d in rec.alternatives))
        if rec.rationale:
            html.append(f"<br><br><span style='color:{COLORS['muted']}'>{rec.rationale}</span>")
        if rec.clinical_notes:
            html.append("<br><br><b>Clinical notes</b><br>" +
                        "<br>".join(f"&nbsp;&nbsp;• {n}" for n in rec.clinical_notes))
        self.treatment.setText("".join(html))

    def _fmt(self, vec):
        return "[" + ", ".join(f"{v:.2f}" for v in vec) + "]"

    def _export_pdf(self):
        if not self._payload:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF report", "report.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            inf = self._payload["inference"]
            report.build_report(
                path, patient=self._patient, inference=inf,
                severity=self._payload["severity"], recommendation=self._payload["recommendation"],
                gradcam_rgb=inf.gradcam_rgb)
            QMessageBox.information(self, "Report saved", f"Saved to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
