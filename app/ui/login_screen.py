"""Access PIN login (modal dialog) shown at startup and on lock."""
from __future__ import annotations
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
                             QPushButton, QLineEdit)
from PyQt5.QtCore import Qt

from app import config
from app.core import auth
from app.ui.theme import COLORS, QSS


class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{config.APP_NAME} — Sign in")
        self.setModal(True)
        self.setFixedSize(360, 460)
        self.setStyleSheet(QSS + f"QDialog{{background:{COLORS['bg']};}}")

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 28)
        root.setSpacing(10)

        brand = QLabel("Pneumonia CDSS")
        brand.setAlignment(Qt.AlignCenter)
        brand.setStyleSheet(f"font-size:20px;font-weight:700;color:{COLORS['primary']};")
        root.addWidget(brand)
        sub = QLabel("Enter access PIN")
        sub.setAlignment(Qt.AlignCenter)
        sub.setObjectName("Muted")
        root.addWidget(sub)

        self.display = QLineEdit()
        self.display.setEchoMode(QLineEdit.Password)
        self.display.setAlignment(Qt.AlignCenter)
        self.display.setReadOnly(True)
        self.display.setStyleSheet("font-size:26px;letter-spacing:8px;padding:12px;")
        root.addWidget(self.display)

        self.error = QLabel("")
        self.error.setAlignment(Qt.AlignCenter)
        self.error.setStyleSheet(f"color:{COLORS['emergency']};")
        root.addWidget(self.error)

        grid = QGridLayout()
        grid.setSpacing(8)
        keys = [("1", 0, 0), ("2", 0, 1), ("3", 0, 2),
                ("4", 1, 0), ("5", 1, 1), ("6", 1, 2),
                ("7", 2, 0), ("8", 2, 1), ("9", 2, 2),
                ("Clear", 3, 0), ("0", 3, 1), ("⌫", 3, 2)]
        for label, r, c in keys:
            b = QPushButton(label)
            b.setObjectName("Secondary")
            b.setFixedHeight(54)
            b.clicked.connect(lambda _, t=label: self._key(t))
            grid.addWidget(b, r, c)
        root.addLayout(grid)

        self.unlock_btn = QPushButton("Unlock")
        self.unlock_btn.setFixedHeight(46)
        self.unlock_btn.clicked.connect(self._submit)
        root.addWidget(self.unlock_btn)

    # ------------------------------------------------------------------
    def _key(self, t: str):
        self.error.setText("")
        if t == "Clear":
            self.display.clear()
        elif t == "⌫":
            self.display.setText(self.display.text()[:-1])
        else:
            if len(self.display.text()) < 12:
                self.display.setText(self.display.text() + t)

    def _submit(self):
        if auth.verify_pin(self.display.text()):
            self.accept()
        else:
            self.error.setText("Incorrect PIN")
            self.display.clear()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key_Return, Qt.Key_Enter):
            self._submit()
        elif key == Qt.Key_Backspace:
            self._key("⌫")
        elif Qt.Key_0 <= key <= Qt.Key_9:
            self._key(chr(key))
        else:
            super().keyPressEvent(event)
