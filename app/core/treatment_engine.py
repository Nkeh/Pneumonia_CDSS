"""Rule-based treatment recommendation engine.

Consumes the assessment (pneumonia type, severity tier, and patient factors) and the
JSON rule base, and produces a structured, AWaRe-tagged recommendation with a referral
urgency tier. The clinical content is data-driven (treatment_rules.json) so it can be
edited to match the official Cameroon MoPH protocol without touching code.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path

from app import config


@dataclass
class DrugRecommendation:
    drug: str
    route: str
    dose: str
    duration: str
    aware: str = "unclassified"


@dataclass
class TreatmentRecommendation:
    pneumonia_type: str
    severity: str
    referral_urgency: str          # ROUTINE | PROMPT | EMERGENCY
    referral_action: str
    primary_regimen: list[DrugRecommendation] = field(default_factory=list)
    alternatives: list[DrugRecommendation] = field(default_factory=list)
    rationale: str = ""
    clinical_notes: list[str] = field(default_factory=list)
    disclaimer: str = ""

    def to_dict(self) -> dict:
        return {
            "pneumonia_type": self.pneumonia_type,
            "severity": self.severity,
            "referral_urgency": self.referral_urgency,
            "referral_action": self.referral_action,
            "primary_regimen": [d.__dict__ for d in self.primary_regimen],
            "alternatives": [d.__dict__ for d in self.alternatives],
            "rationale": self.rationale,
            "clinical_notes": self.clinical_notes,
            "disclaimer": self.disclaimer,
        }


_URGENCY_RANK = {"ROUTINE": 0, "PROMPT": 1, "EMERGENCY": 2}


class TreatmentEngine:
    """Loads the JSON rule base once and evaluates patient assessments against it."""

    def __init__(self, rules_path: Path | None = None):
        self.rules_path = Path(rules_path or config.TREATMENT_RULES_PATH)
        with open(self.rules_path, "r", encoding="utf-8") as fh:
            self.rules = json.load(fh)
        self.aware = self.rules.get("aware", {})

    # -- helpers ----------------------------------------------------------
    def _tag(self, items: list[dict]) -> list[DrugRecommendation]:
        out = []
        for it in items:
            out.append(DrugRecommendation(
                drug=it.get("drug", ""), route=it.get("route", "-"),
                dose=it.get("dose", "-"), duration=it.get("duration", "-"),
                aware=self.aware.get(it.get("drug", ""), "unclassified"),
            ))
        return out

    def _escalate(self, current: str, candidate: str) -> str:
        return candidate if _URGENCY_RANK[candidate] > _URGENCY_RANK[current] else current

    # -- main API ---------------------------------------------------------
    def recommend(self, pneumonia_type: str, severity: str, *, age: float | None = None,
                  hiv_status: int = 0, prior_antibiotic_use: int = 0,
                  allergies: list[str] | None = None, spo2: float | None = None
                  ) -> TreatmentRecommendation:
        allergies = [a.lower() for a in (allergies or [])]
        regimens = self.rules["regimens"]
        modifiers = self.rules.get("modifiers", {})

        # Normal has only a single ("Mild") branch.
        type_block = regimens.get(pneumonia_type, regimens["Normal"])
        block = type_block.get(severity) or next(iter(type_block.values()))

        referral = block.get("referral", "ROUTINE")
        penicillin_allergic = any(k in allergies for k in ("penicillin", "amoxicillin", "beta-lactam"))

        primary = block.get("first_line", [])
        alternatives: list[dict] = []
        notes: list[str] = []

        # Penicillin allergy -> swap to the listed non-penicillin alternative.
        if penicillin_allergic and block.get("penicillin_allergy"):
            penicillin_drugs = {"amoxicillin", "amoxicillin-clavulanic acid", "ampicillin", "benzylpenicillin"}
            if any(d.get("drug") in penicillin_drugs for d in primary):
                alternatives = primary
                primary = block["penicillin_allergy"]
                notes.append("Penicillin allergy recorded — first-line switched to a non-beta-lactam alternative.")

        # Optional add-ons present in the rule block.
        for key, note in (("add_if_atypical", "If atypical pathogens are suspected, add:"),
                          ("add_if_influenza", "If influenza is suspected (and within the treatment window), add:"),
                          ("consider_bacterial_coinfection", "If bacterial co-infection is suspected, consider adding:")):
            if block.get(key):
                alternatives = alternatives + block[key]
                notes.append(note + " " + ", ".join(d["drug"] for d in block[key]) + ".")

        # Patient-factor modifiers.
        if hiv_status:
            notes.append(modifiers.get("hiv_positive", ""))
        if prior_antibiotic_use:
            notes.append(modifiers.get("prior_antibiotic_use", ""))
        if age is not None and age >= 65:
            notes.append(modifiers.get("elderly", ""))
            referral = self._escalate(referral, "PROMPT")
        if spo2 is not None and spo2 < 92:
            notes.append(modifiers.get("low_spo2", ""))
            referral = self._escalate(referral, "EMERGENCY")
        if severity == "Severe/Critical":
            referral = self._escalate(referral, "EMERGENCY")

        return TreatmentRecommendation(
            pneumonia_type=pneumonia_type,
            severity=severity,
            referral_urgency=referral,
            referral_action=self.rules["referral_urgency"].get(referral, ""),
            primary_regimen=self._tag(primary),
            alternatives=self._tag(alternatives),
            rationale=block.get("rationale", ""),
            clinical_notes=[n for n in notes if n],
            disclaimer=self.rules["_meta"]["disclaimer"],
        )
