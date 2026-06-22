"""Light access control via a PIN.

This is intentionally lightweight (a deterrent, not real security). The PIN is stored
as a SHA-256 hash in a file under the records directory; on first run it is initialised
from config.DEFAULT_PIN. It can be changed at runtime via set_pin().
"""
from __future__ import annotations
import hashlib
from pathlib import Path

from app import config


def _hash(pin: str) -> str:
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def _ensure_initialised() -> None:
    path = Path(config.PIN_FILE)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_hash(config.DEFAULT_PIN), encoding="utf-8")


def verify_pin(pin: str) -> bool:
    _ensure_initialised()
    try:
        stored = Path(config.PIN_FILE).read_text(encoding="utf-8").strip()
    except Exception:
        stored = _hash(config.DEFAULT_PIN)
    return _hash(pin) == stored


def set_pin(new_pin: str) -> None:
    path = Path(config.PIN_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_hash(new_pin), encoding="utf-8")
