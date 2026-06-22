"""Central configuration for the Pneumonia Clinical Decision Support System.

All tunable paths and constants live here so the rest of the codebase has a single
source of truth. Model files are resolved relative to the project root by default but
can be overridden with environment variables for deployment.
"""
from __future__ import annotations
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
MODELS_DIR = Path(os.environ.get("PCDSS_MODELS_DIR", PROJECT_ROOT / "models"))
DATA_DIR = APP_DIR / "data"
ASSETS_DIR = PROJECT_ROOT / "assets"
TREATMENT_RULES_PATH = DATA_DIR / "treatment_rules.json"

# Records database + light access control (written to a user-writable location).
RECORDS_DIR = Path(os.environ.get("PCDSS_RECORDS_DIR", PROJECT_ROOT / "records"))
DB_PATH = RECORDS_DIR / "assessments.db"
PIN_FILE = RECORDS_DIR / "access.pin"       # stores a SHA-256 hash of the access PIN
DEFAULT_PIN = "1234"                         # used on first run; change via the app or this value

# Model artifacts (place your trained files in MODELS_DIR).
CNN_CHECKPOINT = MODELS_DIR / "best_densenet121.pt"
CNN_ARCH = "densenet121"
CLINICAL_TYPE_MODEL = MODELS_DIR / "m2_type_xgb.json"      # XGBoost type classifier
FUSION_MODEL = MODELS_DIR / "m3_fusion_mlp.pt"            # late-fusion MLP

# If models are absent the app runs in STUB mode (deterministic placeholder
# predictions) so the UI remains demonstrable. Set False to require real models.
ALLOW_STUB_INFERENCE = True

# ---------------------------------------------------------------------------
# Clinical constants
# ---------------------------------------------------------------------------
TYPE_LABELS = ["Normal", "Bacterial Pneumonia", "Viral Pneumonia"]
SEVERITY_LABELS = ["Mild", "Moderate", "Severe/Critical"]

# Feature order MUST match the clinical model training order (Module 2).
CLINICAL_FEATURES = [
    "age", "sex", "respiratory_rate", "systolic_bp", "diastolic_bp", "gcs",
    "temperature", "spo2", "hiv_status", "symptom_duration",
    "prior_antibiotic_use", "vaccination_status",
]

# Image preprocessing (must match Module 1 training).
IMG_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
CLAHE_CLIP = 2.0
CLAHE_GRID = (8, 8)

# Confidence below which a prediction is flagged "Atypical / review" (Module 1).
ATYPICAL_THRESHOLD = 0.60

APP_NAME = "Pneumonia Clinical Decision Support System"
APP_VERSION = "1.0.0"
ORG_NAME = "Final Year Project"

DISCLAIMER = (
    "This software is a decision-support prototype intended to assist trained "
    "clinicians. It does not replace clinical judgement. All AI predictions are "
    "probabilistic, and every drug, dose, and referral decision must be verified "
    "against current Cameroon MoPH standard treatment guidelines and the WHO AWaRe "
    "guidance before use."
)
