"""Screen 1 — Patient intake form (demographics, vitals, history)."""
from __future__ import annotations
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLineEdit,
                             QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit,
                             QPushButton, QScrollArea)
from PyQt5.QtCore import Qt, pyqtSignal

from app.ui.widgets import Card, Field, heading, muted


class IntakeScreen(QWidget):
    submitted = pyqtSignal(dict)        # emits the collected feature dict

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(16)
        outer.addWidget(heading("Patient Intake"))
        outer.addWidget(muted("Enter the patient's demographics, vital signs, and history. "
                              "These feed the clinical model and the CRB-65 severity score."))

        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        card = Card()
        grid = QGridLayout(); grid.setHorizontalSpacing(20); grid.setVerticalSpacing(14)

        self.patient_id = QLineEdit(); self.patient_id.setPlaceholderText("e.g. CMR-00123")
        self.age = QSpinBox(); self.age.setRange(0, 120); self.age.setValue(40)
        self.sex = QComboBox(); self.sex.addItems(["Female", "Male"])
        self.rr = QSpinBox(); self.rr.setRange(5, 80); self.rr.setValue(18)
        self.sbp = QSpinBox(); self.sbp.setRange(40, 260); self.sbp.setValue(120)
        self.dbp = QSpinBox(); self.dbp.setRange(20, 160); self.dbp.setValue(78)
        self.gcs = QSpinBox(); self.gcs.setRange(3, 15); self.gcs.setValue(15)
        self.temp = QDoubleSpinBox(); self.temp.setRange(33.0, 43.0); self.temp.setSingleStep(0.1); self.temp.setValue(37.0)
        self.spo2 = QSpinBox(); self.spo2.setRange(40, 100); self.spo2.setValue(97)
        self.duration = QSpinBox(); self.duration.setRange(0, 60); self.duration.setValue(3)
        self.hiv = QComboBox(); self.hiv.addItems(["Negative / unknown", "Positive"])
        self.prior_abx = QComboBox(); self.prior_abx.addItems(["No", "Yes"])
        self.vaccinated = QComboBox(); self.vaccinated.addItems(["No / unknown", "Yes"])
        self.allergies = QPlainTextEdit(); self.allergies.setPlaceholderText(
            "Comma-separated, e.g. penicillin"); self.allergies.setMaximumHeight(60)

        fields = [
            ("Patient ID", self.patient_id), ("Age (years)", self.age), ("Sex", self.sex),
            ("Respiratory rate (/min)", self.rr), ("Systolic BP (mmHg)", self.sbp),
            ("Diastolic BP (mmHg)", self.dbp), ("GCS (3-15)", self.gcs),
            ("Temperature (\u00B0C)", self.temp), ("SpO\u2082 (%)", self.spo2),
            ("Symptom duration (days)", self.duration), ("HIV status", self.hiv),
            ("Prior antibiotic use", self.prior_abx), ("Pneumonia vaccination", self.vaccinated),
            ("Known allergies", self.allergies),
        ]
        for i, (lbl, w) in enumerate(fields):
            grid.addWidget(Field(lbl, w), i // 2, i % 2)

        card.layout().addLayout(grid)
        scroll.setWidget(card)
        outer.addWidget(scroll, 1)

        row = QHBoxLayout(); row.addStretch(1)
        self.next_btn = QPushButton("Continue to X-ray  \u2192")
        self.next_btn.clicked.connect(self._submit)
        row.addWidget(self.next_btn)
        outer.addLayout(row)

    def _submit(self):
        self.submitted.emit(self.collect())

    def collect(self) -> dict:
        return {
            "patient_id": self.patient_id.text().strip() or "—",
            "features": {
                "age": self.age.value(),
                "sex": self.sex.currentIndex(),                 # 0 F, 1 M
                "respiratory_rate": self.rr.value(),
                "systolic_bp": self.sbp.value(),
                "diastolic_bp": self.dbp.value(),
                "gcs": self.gcs.value(),
                "temperature": self.temp.value(),
                "spo2": self.spo2.value(),
                "hiv_status": self.hiv.currentIndex(),
                "symptom_duration": self.duration.value(),
                "prior_antibiotic_use": self.prior_abx.currentIndex(),
                "vaccination_status": self.vaccinated.currentIndex(),
            },
            "sex_label": self.sex.currentText(),
            "hiv_label": self.hiv.currentText(),
            "prior_label": self.prior_abx.currentText(),
            "allergies": [a.strip() for a in self.allergies.toPlainText().split(",") if a.strip()],
            "allergies_text": self.allergies.toPlainText().strip(),
        }

    def reset(self):
        """Restore all inputs to defaults so a new patient starts from a blank form."""
        self.patient_id.clear()
        self.age.setValue(40)
        self.sex.setCurrentIndex(0)
        self.rr.setValue(18)
        self.sbp.setValue(120)
        self.dbp.setValue(78)
        self.gcs.setValue(15)
        self.temp.setValue(37.0)
        self.spo2.setValue(97)
        self.duration.setValue(3)
        self.hiv.setCurrentIndex(0)
        self.prior_abx.setCurrentIndex(0)
        self.vaccinated.setCurrentIndex(0)
        self.allergies.clear()
