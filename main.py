"""Entry point for the Pneumonia Clinical Decision Support System.

Run with:  python main.py
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# CRITICAL (Windows): import torch BEFORE PyQt5 and OpenCV.
# torch loads native DLLs (c10.dll and dependencies). If PyQt5 or OpenCV (cv2)
# are imported first, torch's subsequent DLL initialisation can fail with
# "WinError 1114: A dynamic library (DLL) initialization routine failed".
# Importing torch first loads its DLLs into a clean process; the trivial tensor
# op forces full initialisation now, on the main thread.
# ---------------------------------------------------------------------------
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
try:
    import torch
    torch.zeros(1)
    import timm        # noqa: F401
    import xgboost     # noqa: F401
except Exception as _e:
    print(f"[startup] heavy-library pre-import warning: {_e}")

import sys
from PyQt5.QtWidgets import QApplication, QDialog

from app import config
from app.ui.theme import QSS
from app.ui.login_screen import LoginDialog
from app.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setOrganizationName(config.ORG_NAME)
    app.setStyleSheet(QSS)

    # Light access control: require the PIN before showing the app.
    if LoginDialog().exec_() != QDialog.Accepted:
        return 0

    win = MainWindow()
    win.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
