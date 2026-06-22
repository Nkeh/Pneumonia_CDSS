"""Screen 3 — Processing. Runs the AnalysisWorker on a QThread and shows progress."""
from __future__ import annotations
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PyQt5.QtCore import Qt, QThread, pyqtSignal

from app.ui.widgets import Card, heading, muted
from app.workers.analysis_worker import AnalysisWorker


class ProcessingScreen(QWidget):
    done = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread = None
        self._worker = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24); outer.setSpacing(16)
        outer.addStretch(1)
        card = Card(); card.setMaximumWidth(560)
        card.layout().addWidget(heading("Analysing", "H2"))
        self.status = muted("Starting...")
        card.layout().addWidget(self.status)
        self.bar = QProgressBar(); self.bar.setRange(0, 100); self.bar.setValue(0)
        self.bar.setTextVisible(False)
        card.layout().addWidget(self.bar)
        wrap = QVBoxLayout(); wrap.addWidget(card, 0, Qt.AlignHCenter)
        outer.addLayout(wrap)
        outer.addStretch(2)

    def start(self, image_path: str, features: dict, allergies: list):
        self.bar.setValue(0); self.status.setText("Starting...")
        self._thread = QThread()
        self._worker = AnalysisWorker(image_path, features, allergies)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._thread.start()

    def _on_progress(self, pct, msg):
        self.bar.setValue(pct); self.status.setText(msg)

    def _cleanup(self):
        if self._thread:
            self._thread.quit(); self._thread.wait()
            self._thread = None; self._worker = None

    def _on_finished(self, payload):
        self._cleanup(); self.done.emit(payload)

    def _on_failed(self, msg):
        self._cleanup(); self.error.emit(msg)
