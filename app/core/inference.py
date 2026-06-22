"""Inference orchestration for the full multimodal pipeline.

Loads (lazily, once) the Module 1 CNN, the Module 2 clinical *type* classifier, and
the Module 3 fusion MLP, then runs a single patient through:
    image -> CNN softmax (+ Grad-CAM)
    clinical features -> clinical softmax
    fuse -> final type + confidence
Severity is computed separately (CRB-65). If model files are absent and
ALLOW_STUB_INFERENCE is True, deterministic placeholder predictions are returned so
the UI remains demonstrable; otherwise a clear error is raised.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

from app import config
from app.core import image_loader, gradcam


@dataclass
class InferenceResult:
    cnn_softmax: list[float]
    clinical_softmax: list[float]
    fused_softmax: list[float]
    predicted_type: str
    confidence: float
    atypical: bool
    gradcam_rgb: object = None              # np.uint8 HxWx3 or None
    display_rgb: object = None
    stub: bool = False
    notes: list[str] = field(default_factory=list)


class InferencePipeline:
    def __init__(self):
        self._cnn = None
        self._clinical = None
        self._fusion = None
        self._loaded = False
        self.stub = False
        self.load_errors: list[str] = []

    # -- model loading ----------------------------------------------------
    def _resolve(self, primary, patterns, label):
        """Return the configured path if it exists, else the first glob match in MODELS_DIR."""
        p = Path(primary)
        if p.exists():
            return p
        for pat in patterns:
            matches = sorted(Path(config.MODELS_DIR).glob(pat))
            if matches:
                self.load_errors.append(
                    f"{label}: configured file '{p.name}' not found; using '{matches[0].name}' instead.")
                return matches[0]
        return None

    @staticmethod
    def _unwrap_state(obj):
        """Pull a state_dict out of a training checkpoint, and strip DataParallel prefixes."""
        if isinstance(obj, dict):
            for key in ("state_dict", "model_state_dict", "model", "net", "weights"):
                if key in obj and isinstance(obj[key], dict):
                    obj = obj[key]
                    break
        if isinstance(obj, dict):
            obj = {k[7:] if k.startswith("module.") else k: v for k, v in obj.items()}
        return obj

    def load(self):
        if self._loaded:
            return
        self._loaded = True

        # ---- CNN ----
        try:
            import torch, timm
            cnn_path = self._resolve(config.CNN_CHECKPOINT,
                                     [f"*{config.CNN_ARCH}*.pt*", "*densenet*.pt*", "*.pt", "*.pth"], "CNN")
            if cnn_path is None:
                self.load_errors.append(f"CNN checkpoint not found in {config.MODELS_DIR}")
            else:
                obj = torch.load(cnn_path, map_location="cpu")
                if isinstance(obj, torch.nn.Module):
                    self._cnn = obj.eval()
                else:
                    self._cnn = self._build_and_load_cnn(self._unwrap_state(obj), torch, timm)
        except Exception as e:
            self.load_errors.append(f"CNN load failed: {type(e).__name__}: {e}")

        # ---- clinical (XGBoost type classifier) ----
        try:
            import xgboost as xgb
            clin_path = self._resolve(config.CLINICAL_TYPE_MODEL,
                                      ["*xgb*.json", "*type*.json", "*clinical*.json", "*.json"], "Clinical")
            if clin_path is None:
                self.load_errors.append(f"Clinical model not found in {config.MODELS_DIR}")
            else:
                clf = xgb.XGBClassifier()
                clf.load_model(str(clin_path))
                self._clinical = clf
        except Exception as e:
            # fall back to a pickled sklearn-style model if present
            try:
                import joblib
                self._clinical = joblib.load(str(clin_path))
            except Exception:
                self.load_errors.append(f"Clinical model load failed: {type(e).__name__}: {e}")

        # ---- fusion (optional; weighted-average fallback if absent) ----
        try:
            import torch, torch.nn as nn
            fus_path = self._resolve(config.FUSION_MODEL, ["*fusion*.pt*", "*mlp*.pt*"], "Fusion")
            if fus_path is None:
                self.load_errors.append("Fusion model not found (using weighted-average fallback).")
            else:
                obj = torch.load(fus_path, map_location="cpu")
                fusion = nn.Sequential(nn.Linear(6, 16), nn.ReLU(), nn.Dropout(0.3), nn.Linear(16, 3))
                sd = obj.state_dict() if isinstance(obj, nn.Module) else self._unwrap_state(obj)
                fusion.load_state_dict(sd)
                self._fusion = fusion.eval()
        except Exception as e:
            self.load_errors.append(f"Fusion load failed (using weighted-average fallback): {type(e).__name__}: {e}")

        self.stub = self._cnn is None or self._clinical is None
        if self.stub and not config.ALLOW_STUB_INFERENCE:
            raise RuntimeError("Required models are missing:\n" + "\n".join(self.load_errors))

    def _build_and_load_cnn(self, sd, torch, timm):
        """Load a state_dict into whichever DenseNet-121 implementation matches it best."""
        candidates = []
        try:
            m = timm.create_model(config.CNN_ARCH, pretrained=False, num_classes=3)
            res = m.load_state_dict(sd, strict=False)
            candidates.append(("timm", m, len(res.missing_keys)))
        except Exception as e:
            self.load_errors.append(f"timm build failed: {e}")
        try:
            import torchvision
            tvm = torchvision.models.densenet121(weights=None)
            tvm.classifier = torch.nn.Linear(tvm.classifier.in_features, 3)
            res = tvm.load_state_dict(sd, strict=False)
            candidates.append(("torchvision", tvm, len(res.missing_keys)))
        except Exception as e:
            self.load_errors.append(f"torchvision build failed: {e}")
        if not candidates:
            raise RuntimeError("could not instantiate a DenseNet-121 to load weights into")
        candidates.sort(key=lambda c: c[2])           # fewest missing keys wins
        name, model, missing = candidates[0]
        if missing > 5:
            self.load_errors.append(
                f"CNN weights only partially matched (best: {name}, {missing} missing keys) — "
                "verify CNN_ARCH matches how the checkpoint was trained.")
        return model.eval()

    # -- per-modality -----------------------------------------------------
    def _cnn_softmax(self, image_path):
        import torch
        tensor, disp01, _ = image_loader.preprocess(image_path)
        with torch.no_grad():
            probs = torch.softmax(self._cnn(tensor), 1)[0].numpy()
        return probs, tensor, disp01

    def _clinical_softmax(self, features: dict):
        x = np.array([[float(features[f]) for f in config.CLINICAL_FEATURES]])
        return self._clinical.predict_proba(x)[0]

    def _fuse(self, cnn_p, clin_p):
        if self._fusion is not None:
            import torch
            x = torch.tensor(np.concatenate([cnn_p, clin_p])[None, :], dtype=torch.float32)
            with torch.no_grad():
                return torch.softmax(self._fusion(x), 1)[0].numpy()
        # weighted-average fallback (equal weights) if fusion MLP absent
        return (cnn_p + clin_p) / 2.0

    # -- stub -------------------------------------------------------------
    def _stub(self, features: dict):
        """Deterministic placeholder so the UI is demonstrable without models."""
        rng = np.random.default_rng(int(features.get("respiratory_rate", 20)) +
                                    int(features.get("temperature", 37) * 10))
        base = rng.dirichlet([2, 3, 2])
        res = InferenceResult(
            cnn_softmax=base.round(3).tolist(),
            clinical_softmax=base.round(3).tolist(),
            fused_softmax=base.round(3).tolist(),
            predicted_type=config.TYPE_LABELS[int(base.argmax())],
            confidence=float(base.max()),
            atypical=bool(base.max() < config.ATYPICAL_THRESHOLD),
            stub=True,
            notes=["STUB MODE: the trained models could not be loaded, so predictions are "
                   "placeholders."] + (self.load_errors or
                   ["No specific load error was recorded."]),
        )
        return res

    # -- public API -------------------------------------------------------
    def run(self, image_path, features: dict) -> InferenceResult:
        self.load()
        if self.stub:
            return self._stub(features)

        cnn_p, tensor, disp01 = self._cnn_softmax(image_path)
        clin_p = self._clinical_softmax(features)
        fused = self._fuse(cnn_p, clin_p)
        pred = int(fused.argmax())

        cam_img = None
        try:
            cam_img = gradcam.generate_cam(self._cnn, config.CNN_ARCH, tensor, disp01, int(cnn_p.argmax()))
        except Exception:
            cam_img = (disp01 * 255).astype("uint8")

        return InferenceResult(
            cnn_softmax=cnn_p.round(3).tolist(),
            clinical_softmax=clin_p.round(3).tolist(),
            fused_softmax=fused.round(3).tolist(),
            predicted_type=config.TYPE_LABELS[pred],
            confidence=float(fused[pred]),
            atypical=bool(fused[pred] < config.ATYPICAL_THRESHOLD),
            gradcam_rgb=cam_img,
            display_rgb=(disp01 * 255).astype("uint8"),
        )
