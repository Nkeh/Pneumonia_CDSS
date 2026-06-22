"""Main application window: sidebar navigation and the screen stack."""
from __future__ import annotations
from PyQt5.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame,
                             QStackedWidget, QPushButton, QLabel, QButtonGroup,
                             QMessageBox, QApplication, QDialog)
from PyQt5.QtCore import Qt

from app import config
from app.ui.intake_screen import IntakeScreen
from app.ui.upload_screen import UploadScreen
from app.ui.processing_screen import ProcessingScreen
from app.ui.results_screen import ResultsScreen
from app.ui.history_screen import HistoryScreen
from app.core import db

STEPS = ["Patient Intake", "Chest X-ray", "Processing", "Results"]
HISTORY_INDEX = 4


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{config.APP_NAME}  v{config.APP_VERSION}")
        self.resize(1140, 760)
        self.session = {}

        central = QWidget(); root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)

        # Sidebar
        sidebar = QWidget(); sidebar.setObjectName("Sidebar"); sidebar.setFixedWidth(236)
        sl = QVBoxLayout(sidebar); sl.setContentsMargins(0, 0, 0, 0); sl.setSpacing(0)
        brand = QLabel("Pneumonia\nCDSS"); brand.setObjectName("Brand")
        sl.addWidget(brand)

        # Workflow step indicators (disabled; act as progress markers)
        self.nav_group = QButtonGroup(self); self.nav_group.setExclusive(True)
        self.nav_buttons = []
        for i, name in enumerate(STEPS):
            b = QPushButton(f"{i+1}.  {name}"); b.setObjectName("NavItem")
            b.setCheckable(True); b.setEnabled(False)
            self.nav_group.addButton(b, i); sl.addWidget(b); self.nav_buttons.append(b)

        # Divider + always-available actions
        div = QFrame(); div.setObjectName("NavDivider"); div.setFixedHeight(1)
        sl.addSpacing(10); sl.addWidget(div); sl.addSpacing(6)
        self.new_action = QPushButton("+   New assessment"); self.new_action.setObjectName("NavAction")
        self.new_action.clicked.connect(self._reset)
        self.records_action = QPushButton("\u25A4   Patient records"); self.records_action.setObjectName("NavAction")
        self.records_action.clicked.connect(self._show_history)
        sl.addWidget(self.new_action); sl.addWidget(self.records_action)

        sl.addStretch(1)
        self.lock_action = QPushButton("\u26BF   Lock"); self.lock_action.setObjectName("NavAction")
        self.lock_action.clicked.connect(self._lock)
        sl.addWidget(self.lock_action)
        ver = QLabel(f"v{config.APP_VERSION}"); ver.setObjectName("Muted"); ver.setContentsMargins(18, 0, 0, 14)
        sl.addWidget(ver)

        # Stack
        self.stack = QStackedWidget()
        self.intake = IntakeScreen()
        self.upload = UploadScreen()
        self.processing = ProcessingScreen()
        self.results = ResultsScreen()
        self.history = HistoryScreen()
        for w in (self.intake, self.upload, self.processing, self.results, self.history):
            self.stack.addWidget(w)

        root.addWidget(sidebar); root.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        # Wiring
        self.intake.submitted.connect(self._on_intake)
        self.upload.back.connect(lambda: self._go(0))
        self.upload.analyse.connect(self._on_analyse)
        self.processing.done.connect(self._on_done)
        self.processing.error.connect(self._on_error)
        self.results.restart.connect(self._reset)

        try:
            db.init_db()
        except Exception as e:
            print(f"[db] init failed: {e}")

        self._go(0)

    # navigation -----------------------------------------------------------
    def _go(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, b in enumerate(self.nav_buttons):
            b.setChecked(i == index)

    def _show_history(self):
        self.history.refresh()
        self._go(HISTORY_INDEX)

    def _on_intake(self, data: dict):
        self.session.update(data)
        self._go(1)

    def _on_analyse(self, image_path: str):
        self.session["image_path"] = image_path
        self._go(2)
        self.processing.start(image_path, self.session["features"], self.session["allergies"])

    def _on_done(self, payload: dict):
        self.results.show_result(payload, self.session)
        self._go(3)
        # Persist the completed assessment (never let a DB issue break the UI).
        try:
            db.save_assessment(self.session, payload)
        except Exception as e:
            print(f"[db] could not save assessment: {e}")

    def _on_error(self, msg: str):
        QMessageBox.critical(self, "Analysis failed", msg)
        self._go(1)

    def _reset(self):
        self.session = {}
        if hasattr(self.intake, "reset"):
            self.intake.reset()
        self.upload.image_path = None
        self.upload.analyse_btn.setEnabled(False)
        self.upload.preview.setText("No image selected")
        self.upload.filename.setText("")
        self._go(0)

    def _lock(self):
        from app.ui.login_screen import LoginDialog
        self.hide()
        dlg = LoginDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            self.show()
        else:
            QApplication.instance().quit()
