# Pneumonia Clinical Decision Support System (SO4)

An offline desktop application that combines the project's chest X-ray CNN (SO1),
clinical classifier (SO2), and late-fusion model (SO3) with a **rule-based treatment
engine** to produce a pneumonia type, a CRB-65 severity tier, model attention
(Grad-CAM), and a WHO AWaRe-aligned treatment recommendation with a three-tier
referral urgency — exportable as a PDF.

> **Clinical disclaimer.** This is a decision-support *prototype* to assist trained
> clinicians. It does not replace clinical judgement. Every drug, dose, and referral
> decision must be verified against the current Cameroon MoPH Standard Treatment
> Guidelines and WHO AWaRe guidance before use.

## Project structure

```
pneumonia_cdss/
├── main.py                       # entry point
├── requirements.txt
├── pneumonia_cdss.spec           # PyInstaller build spec
├── models/                       # place trained model files here (see below)
├── assets/
└── app/
    ├── config.py                 # paths, constants, feature order, disclaimer
    ├── core/
    │   ├── image_loader.py       # JPEG/PNG/DICOM load + CLAHE preprocessing
    │   ├── severity.py           # CRB-65 rule
    │   ├── inference.py          # CNN + clinical + fusion orchestration (+ stub mode)
    │   ├── gradcam.py            # Grad-CAM (library + manual fallback)
    │   ├── treatment_engine.py   # JSON-driven rule engine
    │   └── report.py             # reportlab PDF
    ├── data/treatment_rules.json # editable clinical rule base
    ├── workers/analysis_worker.py# QThread worker
    └── ui/                       # theme + 4 screens + main window
```

## Models

Copy your trained artifacts into `models/` (names configurable in `app/config.py`):

| File | From | Purpose |
|------|------|---------|
| `best_densenet121.pt` | Module 1 | CNN type classifier (set `CNN_ARCH` to match) |
| `m2_type_xgb.json` | Module 2/3 combined | clinical *type* classifier (XGBoost) |
| `m3_fusion_mlp.pt` | Module 3 | late-fusion MLP (input 6 → 16 → 3) |

If models are missing, the app runs in **stub mode** (deterministic placeholder
predictions) so the interface is still demonstrable. Set `ALLOW_STUB_INFERENCE = False`
in `config.py` to require real models.

## Setup & run

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Access PIN and patient records

On launch the app shows a **PIN lock screen** (light access control, not strong
security). The default PIN is `1234`; it is stored as a SHA-256 hash in
`records/access.pin` on first run and can be changed via `app.core.auth.set_pin(...)`
or by editing `DEFAULT_PIN` in `config.py` and deleting the existing hash file. The
sidebar has a **Lock** button to re-lock without quitting.

Every completed assessment is saved automatically to a local **SQLite database**
(`records/assessments.db` by default; override with the `PCDSS_RECORDS_DIR`
environment variable). The **Patient records** sidebar action opens a searchable list
of past assessments; selecting one shows the full details and the stored Grad-CAM
image, and lets you re-export its PDF report. No data leaves the machine.

## Workflow

1. **Sign in** with the access PIN.
2. **Patient Intake** — demographics, vitals, history (12 clinical features + allergies).
2. **Chest X-ray** — upload JPEG/PNG/DICOM; CLAHE preview.
3. **Processing** — runs CNN → clinical → fusion → CRB-65 → treatment on a background thread.
4. **Results** — fused type + confidence, CRB-65 severity, Grad-CAM, treatment plan with
   AWaRe tags and referral urgency; **Export PDF**.

## Editing the treatment rules

All clinical content lives in `app/data/treatment_rules.json` (regimens by type and
severity, AWaRe tags, modifiers, referral tiers). Replace the placeholder doses with
the official Cameroon MoPH protocol — no code changes required.

## Packaging for offline Windows deployment

```bash
pip install pyinstaller
pyinstaller pneumonia_cdss.spec
# -> dist/PneumoniaCDSS/PneumoniaCDSS.exe
```

The spec bundles `app/data/treatment_rules.json` and the `models/` folder. Building a
Windows `.exe` must be done on Windows (PyInstaller is not a cross-compiler).
