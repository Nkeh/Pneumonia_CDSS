"""Small reusable UI building blocks."""
from __future__ import annotations
from PyQt5.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QLabel, QWidget,
                             QGraphicsDropShadowEffect)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

from app.ui.theme import COLORS


class Card(QFrame):
    """A white rounded panel with a soft shadow."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(31, 56, 100, 35))
        self.setGraphicsEffect(shadow)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(20, 20, 20, 20)
        self._layout.setSpacing(12)

    def layout(self):
        return self._layout

    def add(self, w):
        self._layout.addWidget(w)
        return w


def heading(text, level="H1"):
    lbl = QLabel(text)
    lbl.setObjectName(level)
    return lbl


def muted(text):
    lbl = QLabel(text)
    lbl.setObjectName("Muted")
    lbl.setWordWrap(True)
    return lbl


class Field(QWidget):
    """A labelled form input laid out vertically."""
    def __init__(self, label: str, widget: QWidget, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        cap = QLabel(label)
        cap.setObjectName("Muted")
        lay.addWidget(cap)
        lay.addWidget(widget)
        self.widget = widget


class Pill(QLabel):
    """A colored status pill, e.g. for referral urgency."""
    def __init__(self, text: str, color: str, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            f"background:{color}; color:white; border-radius:12px;"
            f"padding:6px 14px; font-weight:700;")
