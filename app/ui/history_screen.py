"""Patient Records screen: browse, search, view, and re-export past assessments."""
from __future__ import annotations
from types import SimpleNamespace

import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
                             QAbstractItemView, QScrollArea, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QImage

from app.ui.widgets import Card, heading, muted, Pill
from app.ui.theme import COLORS
from app.core import db, report


class HistoryScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(14)

        head = QHBoxLayout()
        head.addWidget(heading("Patient Records"))
        head.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by patient ID or type...")
        self.search.setFixedWidth(260)
        self.search.textChanged.connect(self.refresh)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("Secondary")
        self.refresh_btn.clicked.connect(self.refresh)
        head.addWidget(self.search)
        head.addWidget(self.refresh_btn)
        outer.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(16)

        # Left: table of records
        left = Card()
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Date", "Patient", "Type", "Severity", "Referral"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet(
            "QTableWidget{background:white;border:none;} "
            "QHeaderView::section{background:#F2F6FB;border:none;padding:8px;font-weight:600;}")
        self.table.itemSelectionChanged.connect(self._on_select)
        left.layout().addWidget(self.table)
        self.empty = muted("No records yet. Completed assessments will appear here.")
        left.layout().addWidget(self.empty)

        # Right: detail
        right = Card()
        right.layout().addWidget(heading("Details", "H2"))
        self.cam = QLabel("Select a record")
        self.cam.setAlignment(Qt.AlignCenter)
        self.cam.setMinimumSize(260, 260)
        self.cam.setStyleSheet("background:#0E1726;border-radius:8px;color:#7E8AA0;")
        right.layout().addWidget(self.cam)
        self.urow = QHBoxLayout()
        right.layout().addLayout(self.urow)
        self.detail = QLabel("")
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.RichText)
        right.layout().addWidget(self.detail)
        right.layout().addStretch(1)
        self.pdf_btn = QPushButton("Export PDF report")
        self.pdf_btn.clicked.connect(self._export_pdf)
        self.pdf_btn.setEnabled(False)
        right.layout().addWidget(self.pdf_btn)

        body.addWidget(left, 3)
        body.addWidget(right, 2)
        outer.addLayout(body, 1)

    # ------------------------------------------------------------------
    def refresh(self):
        try:
            rows = db.list_assessments(self.search.text().strip())
        except Exception as e:
            rows = []
            QMessageBox.warning(self, "Records", f"Could not read records:\n{e}")
        self.empty.setVisible(not rows)
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            values = [r["created_at"].replace("T", "  "), r["patient_id"] or "—",
                      r["predicted_type"], r["severity"], r["referral_urgency"]]
            for j, v in enumerate(values):
                item = QTableWidgetItem(str(v))
                if j == 0:
                    item.setData(Qt.UserRole, r["id"])
                self.table.setItem(i, j, item)

    def _on_select(self):
        items = self.table.selectedItems()
        if not items:
            return
        rec_id = self.table.item(self.table.currentRow(), 0).data(Qt.UserRole)
        rec = db.get_assessment(int(rec_id))
        if not rec:
            return
        self._current = rec
        self.pdf_btn.setEnabled(True)
        self._render(rec)

    def _render(self, rec: dict):
        arr = db.gradcam_array(rec)
        if arr is not None:
            arr = np.ascontiguousarray(arr.astype("uint8"))
            h, w, _ = arr.shape
            qimg = QImage(arr.data, w, h, 3 * w, QImage.Format_RGB888)
            self.cam.setPixmap(QPixmap.fromImage(qimg).scaled(
                260, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.cam.setText("No image stored")

        while self.urow.count():
            it = self.urow.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        ucolor = {"ROUTINE": COLORS["routine"], "PROMPT": COLORS["prompt"],
                  "EMERGENCY": COLORS["emergency"]}.get(rec["referral_urgency"], COLORS["muted"])
        self.urow.addWidget(Pill(rec["referral_urgency"], ucolor))
        self.urow.addStretch(1)

        conf = f"{(rec['confidence'] or 0)*100:.1f}%"
        prim = rec.get("primary") or []
        alts = rec.get("alternatives") or []

        def drug_line(d):
            return (f"&nbsp;&nbsp;• <b>{d['drug']}</b> "
                    f"<span style='color:{COLORS['muted']}'>({d['aware']})</span> "
                    f"{d['route']} {d['dose']} {d['duration']}").rstrip()

        html = [
            f"<b>Patient:</b> {rec['patient_id'] or '—'} &nbsp; "
            f"(Age {rec['age']}, {rec['sex_label']})<br>",
            f"<b>Date:</b> {rec['created_at'].replace('T', '  ')}<br>",
            f"<b>Type:</b> {rec['predicted_type']} ({conf})"
            + ("  <span style='color:#C62828'>· ATYPICAL</span>" if rec['atypical'] else "") + "<br>",
            f"<b>CRB-65:</b> {rec['crb65_score']} → {rec['severity']}<br>",
            f"<b>HIV:</b> {rec['hiv_label']} &nbsp; <b>Prior antibiotics:</b> {rec['prior_label']}<br>",
            f"<b>Allergies:</b> {rec['allergies_text'] or 'none recorded'}<br><br>",
            "<b>Primary regimen</b><br>" + ("<br>".join(drug_line(d) for d in prim) or "—"),
        ]
        if alts:
            html.append("<br><br><b>Alternatives / additions</b><br>"
                        + "<br>".join(drug_line(d) for d in alts))
        if rec.get("stub"):
            html.append("<br><br><span style='color:#C62828'>Recorded in stub mode "
                        "(no trained models loaded at the time).</span>")
        self.detail.setText("".join(html))

    # ------------------------------------------------------------------
    def _export_pdf(self):
        rec = self._current
        if not rec:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF report",
            f"report_{rec['patient_id'] or rec['id']}.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            patient = {
                "patient_id": rec["patient_id"], "age": rec["age"],
                "sex_label": rec["sex_label"], "hiv_label": rec["hiv_label"],
                "prior_label": rec["prior_label"], "allergies_text": rec["allergies_text"],
            }
            inference = SimpleNamespace(
                predicted_type=rec["predicted_type"], confidence=rec["confidence"] or 0,
                atypical=bool(rec["atypical"]), stub=bool(rec["stub"]),
                cnn_softmax=rec.get("cnn") or [], clinical_softmax=rec.get("clinical") or [],
                fused_softmax=rec.get("fused") or [], gradcam_rgb=db.gradcam_array(rec))
            severity = SimpleNamespace(
                score=rec["crb65_score"], tier_label=rec["severity"],
                components=rec.get("crb65_components") or {})
            drugs = lambda lst: [SimpleNamespace(**d) for d in (lst or [])]
            recommendation = SimpleNamespace(
                referral_urgency=rec["referral_urgency"], referral_action=rec["referral_action"],
                primary_regimen=drugs(rec.get("primary")), alternatives=drugs(rec.get("alternatives")),
                rationale=rec.get("rationale") or "", clinical_notes=rec.get("notes") or [],
                disclaimer="")
            report.build_report(path, patient=patient, inference=inference,
                                severity=severity, recommendation=recommendation,
                                gradcam_rgb=inference.gradcam_rgb)
            QMessageBox.information(self, "Report saved", f"Saved to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
