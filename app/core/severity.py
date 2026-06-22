"""CRB-65 severity scoring (rule-based).

CRB-65 assigns one point each for Confusion, Respiratory rate >= 30/min, low Blood
pressure (systolic < 90 or diastolic <= 60 mmHg), and age >= 65 years
(Lim WS et al., Thorax 2003;58:377-382). Confusion is operationalised here as
GCS < 15. The total (0-4) maps to a three-tier severity used across the system.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class SeverityResult:
    score: int
    tier_index: int          # 0 Mild, 1 Moderate, 2 Severe/Critical
    tier_label: str
    components: dict          # which criteria fired


def compute_crb65(age: float, respiratory_rate: float, systolic_bp: float,
                  diastolic_bp: float, gcs: float, spo2: float | None = None) -> SeverityResult:
    """Return the CRB-65 result. SpO2 < 92% upgrades to at least Severe/Critical."""
    confusion = 1 if gcs is not None and gcs < 15 else 0
    resp = 1 if respiratory_rate is not None and respiratory_rate >= 30 else 0
    bp = 1 if (systolic_bp is not None and systolic_bp < 90) or \
              (diastolic_bp is not None and diastolic_bp <= 60) else 0
    aged = 1 if age is not None and age >= 65 else 0

    score = confusion + resp + bp + aged
    if score <= 1:
        tier = 0
    elif score == 2:
        tier = 1
    else:
        tier = 2

    # Hypoxaemia is an independent severity marker — never under-triage it.
    hypoxic = spo2 is not None and spo2 < 92
    if hypoxic:
        tier = max(tier, 2)

    labels = ["Mild", "Moderate", "Severe/Critical"]
    return SeverityResult(
        score=score,
        tier_index=tier,
        tier_label=labels[tier],
        components={
            "confusion (GCS<15)": bool(confusion),
            "respiratory_rate>=30": bool(resp),
            "low_blood_pressure": bool(bp),
            "age>=65": bool(aged),
            "spo2<92 (override)": bool(hypoxic),
        },
    )
