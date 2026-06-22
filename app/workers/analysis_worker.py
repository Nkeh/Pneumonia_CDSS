"""Background worker that runs the inference + severity + treatment pipeline.

Runs on a QThread so the UI stays responsive during model inference. Emits progress
updates and a final result payload (or an error message).
"""
from __future__ import annotations
from PyQt5.QtCore import QObject, pyqtSignal

from app.core.inference import InferencePipeline
from app.core.severity import compute_crb65
from app.core.treatment_engine import TreatmentEngine


class AnalysisWorker(QObject):
    progress = pyqtSignal(int, str)     # percent, message
    finished = pyqtSignal(dict)         # result payload
    failed = pyqtSignal(str)            # error message

    def __init__(self, image_path: str, features: dict, allergies: list[str]):
        super().__init__()
        self.image_path = image_path
        self.features = features
        self.allergies = allergies

    def run(self):
        try:
            self.progress.emit(10, "Loading models...")
            pipeline = InferencePipeline()
            pipeline.load()

            self.progress.emit(40, "Analysing chest X-ray...")
            inference = pipeline.run(self.image_path, self.features)

            self.progress.emit(70, "Scoring severity (CRB-65)...")
            severity = compute_crb65(
                age=self.features["age"], respiratory_rate=self.features["respiratory_rate"],
                systolic_bp=self.features["systolic_bp"], diastolic_bp=self.features["diastolic_bp"],
                gcs=self.features["gcs"], spo2=self.features["spo2"],
            )

            self.progress.emit(90, "Generating treatment recommendation...")
            engine = TreatmentEngine()
            recommendation = engine.recommend(
                inference.predicted_type, severity.tier_label,
                age=self.features["age"], hiv_status=self.features["hiv_status"],
                prior_antibiotic_use=self.features["prior_antibiotic_use"],
                allergies=self.allergies, spo2=self.features["spo2"],
            )

            self.progress.emit(100, "Done")
            self.finished.emit({
                "inference": inference,
                "severity": severity,
                "recommendation": recommendation,
            })
        except Exception as e:  # surface a clean message to the UI
            self.failed.emit(str(e))
