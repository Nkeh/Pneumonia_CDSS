"""Screen 2 — Chest X-ray upload and preview (JPEG / PNG / DICOM)."""
from __future__ import annotations
import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
                             QFileDialog)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage

from app.ui.widgets import Card, heading, muted
from app.core import image_loader


class UploadScreen(QWidget):
    analyse = pyqtSignal(str)           # emits the chosen image path
    back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_path = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24); outer.setSpacing(16)
        outer.addWidget(heading("Chest X-ray"))
        outer.addWidget(muted("Upload a chest radiograph. Supported formats: JPEG, PNG, "
                              "and DICOM (.dcm). CLAHE enhancement is applied automatically."))

        card = Card()
        self.preview = QLabel("No image selected")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(360)
        self.preview.setStyleSheet("background:#0E1726; color:#7E8AA0; border-radius:8px;")
        card.layout().addWidget(self.preview)
        self.filename = muted("")
        card.layout().addWidget(self.filename)
        outer.addWidget(card, 1)

        row = QHBoxLayout()
        self.back_btn = QPushButton("\u2190  Back"); self.back_btn.setObjectName("Secondary")
        self.back_btn.clicked.connect(self.back.emit)
        self.choose_btn = QPushButton("Choose file..."); self.choose_btn.setObjectName("Secondary")
        self.choose_btn.clicked.connect(self._choose)
        self.analyse_btn = QPushButton("Run analysis  \u2192"); self.analyse_btn.setEnabled(False)
        self.analyse_btn.clicked.connect(lambda: self.analyse.emit(self.image_path))
        row.addWidget(self.back_btn); row.addStretch(1)
        row.addWidget(self.choose_btn); row.addWidget(self.analyse_btn)
        outer.addLayout(row)

    def _choose(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select chest X-ray", "",
            "Images (*.jpg *.jpeg *.png *.bmp *.dcm *.dicom);;All files (*)")
        if not path:
            return
        try:
            gray = image_loader.load_grayscale(path)
            rgb = image_loader.apply_clahe_rgb(gray)
            h, w, _ = rgb.shape
            qimg = QImage(np.ascontiguousarray(rgb).data, w, h, 3 * w, QImage.Format_RGB888)
            self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(
                self.preview.width(), self.preview.height(),
                Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.image_path = path
            self.filename.setText(path)
            self.analyse_btn.setEnabled(True)
        except Exception as e:
            self.preview.setText(f"Could not load image:\n{e}")
            self.analyse_btn.setEnabled(False)
