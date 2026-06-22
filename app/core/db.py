"""SQLite storage for patient assessments.

A single self-contained file database (no server) suitable for offline clinic use.
Each completed assessment is stored as one row, including the Grad-CAM image as a PNG
blob, so a past record can be fully re-displayed and its PDF re-exported.
"""
from __future__ import annotations
import io
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np

from app import config

_SCHEMA = """
CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    patient_id TEXT,
    age INTEGER,
    sex_label TEXT,
    hiv_label TEXT,
    prior_label TEXT,
    allergies_text TEXT,
    features_json TEXT,
    predicted_type TEXT,
    confidence REAL,
    atypical INTEGER,
    stub INTEGER,
    cnn_json TEXT,
    clinical_json TEXT,
    fused_json TEXT,
    crb65_score INTEGER,
    severity TEXT,
    crb65_components_json TEXT,
    referral_urgency TEXT,
    referral_action TEXT,
    primary_json TEXT,
    alternatives_json TEXT,
    rationale TEXT,
    notes_json TEXT,
    gradcam_png BLOB
);
"""


def _connect() -> sqlite3.Connection:
    Path(config.RECORDS_DIR).mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(_SCHEMA)


def _png_bytes(rgb) -> bytes | None:
    if rgb is None:
        return None
    try:
        from PIL import Image
        buf = io.BytesIO()
        Image.fromarray(np.asarray(rgb).astype("uint8")).save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def _drugs_to_list(drugs) -> list[dict]:
    out = []
    for d in drugs or []:
        out.append({"drug": d.drug, "route": d.route, "dose": d.dose,
                    "duration": d.duration, "aware": d.aware})
    return out


def save_assessment(session: dict, payload: dict) -> int:
    """Persist one assessment built from the intake session and the result payload."""
    init_db()
    inf = payload["inference"]
    sev = payload["severity"]
    rec = payload["recommendation"]
    row = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "patient_id": session.get("patient_id", ""),
        "age": session.get("features", {}).get("age"),
        "sex_label": session.get("sex_label", ""),
        "hiv_label": session.get("hiv_label", ""),
        "prior_label": session.get("prior_label", ""),
        "allergies_text": session.get("allergies_text", ""),
        "features_json": json.dumps(session.get("features", {})),
        "predicted_type": inf.predicted_type,
        "confidence": float(inf.confidence),
        "atypical": int(bool(inf.atypical)),
        "stub": int(bool(inf.stub)),
        "cnn_json": json.dumps(list(inf.cnn_softmax)),
        "clinical_json": json.dumps(list(inf.clinical_softmax)),
        "fused_json": json.dumps(list(inf.fused_softmax)),
        "crb65_score": int(sev.score),
        "severity": sev.tier_label,
        "crb65_components_json": json.dumps(sev.components),
        "referral_urgency": rec.referral_urgency,
        "referral_action": rec.referral_action,
        "primary_json": json.dumps(_drugs_to_list(rec.primary_regimen)),
        "alternatives_json": json.dumps(_drugs_to_list(rec.alternatives)),
        "rationale": rec.rationale,
        "notes_json": json.dumps(list(rec.clinical_notes)),
        "gradcam_png": _png_bytes(inf.gradcam_rgb),
    }
    cols = ", ".join(row.keys())
    placeholders = ", ".join(["?"] * len(row))
    with _connect() as conn:
        cur = conn.execute(f"INSERT INTO assessments ({cols}) VALUES ({placeholders})",
                           list(row.values()))
        return int(cur.lastrowid)


def list_assessments(search: str = "") -> list[dict]:
    """Return summary rows (newest first), optionally filtered by patient id / type."""
    init_db()
    q = ("SELECT id, created_at, patient_id, predicted_type, severity, referral_urgency "
         "FROM assessments")
    params: list = []
    if search:
        q += " WHERE patient_id LIKE ? OR predicted_type LIKE ?"
        params += [f"%{search}%", f"%{search}%"]
    q += " ORDER BY id DESC"
    with _connect() as conn:
        return [dict(r) for r in conn.execute(q, params).fetchall()]


def get_assessment(assessment_id: int) -> dict | None:
    """Return the full record for one assessment, with JSON fields decoded."""
    init_db()
    with _connect() as conn:
        r = conn.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
    if r is None:
        return None
    rec = dict(r)
    for k in ("features_json", "cnn_json", "clinical_json", "fused_json",
              "crb65_components_json", "primary_json", "alternatives_json", "notes_json"):
        try:
            rec[k.replace("_json", "")] = json.loads(rec[k]) if rec[k] else None
        except Exception:
            rec[k.replace("_json", "")] = None
    return rec


def gradcam_array(rec: dict):
    """Decode the stored PNG blob back to an RGB numpy array (or None)."""
    blob = rec.get("gradcam_png")
    if not blob:
        return None
    try:
        from PIL import Image
        return np.array(Image.open(io.BytesIO(blob)).convert("RGB"))
    except Exception:
        return None
