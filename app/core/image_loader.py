"""Image loading and preprocessing for chest X-rays.

Supports JPEG/PNG via OpenCV and DICOM via pydicom, then applies the same CLAHE +
resize + ImageNet normalisation used to train the Module 1 CNN, so inference matches
training. Returns both the model-ready tensor input and an 8-bit RGB image suitable
for display and Grad-CAM overlay.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import cv2

from app import config

try:
    import pydicom
    _HAVE_PYDICOM = True
except Exception:  # pragma: no cover - optional at runtime
    _HAVE_PYDICOM = False

DICOM_EXT = {".dcm", ".dicom"}
RASTER_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def _read_dicom_gray(path: Path) -> np.ndarray:
    if not _HAVE_PYDICOM:
        raise RuntimeError("pydicom is not installed; cannot read DICOM files.")
    ds = pydicom.dcmread(str(path))
    arr = ds.pixel_array.astype(np.float32)
    # Apply rescale slope/intercept if present.
    slope = float(getattr(ds, "RescaleSlope", 1.0))
    intercept = float(getattr(ds, "RescaleIntercept", 0.0))
    arr = arr * slope + intercept
    # MONOCHROME1 is inverted (white = low value).
    if str(getattr(ds, "PhotometricInterpretation", "")).upper() == "MONOCHROME1":
        arr = arr.max() - arr
    arr = arr - arr.min()
    if arr.max() > 0:
        arr = arr / arr.max()
    return (arr * 255).astype(np.uint8)


def load_grayscale(path: str | Path) -> np.ndarray:
    """Load any supported format as an 8-bit single-channel image."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in DICOM_EXT:
        return _read_dicom_gray(path)
    if ext in RASTER_EXT:
        img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise ValueError(f"Could not read image: {path}")
        return img
    # Fall back: try DICOM (some have no extension), then raster.
    if _HAVE_PYDICOM:
        try:
            return _read_dicom_gray(path)
        except Exception:
            pass
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Unsupported or unreadable file: {path}")
    return img


def apply_clahe_rgb(gray: np.ndarray) -> np.ndarray:
    """CLAHE on grayscale, stacked to 3 channels (uint8 RGB)."""
    clahe = cv2.createCLAHE(clipLimit=config.CLAHE_CLIP, tileGridSize=config.CLAHE_GRID)
    enhanced = clahe.apply(gray)
    return np.stack([enhanced] * 3, axis=-1)


def preprocess(path: str | Path):
    """Return (input_tensor[1,3,H,W] float32, display_rgb_float[0..1], display_uint8)."""
    import torch  # local import keeps non-GUI tooling light
    gray = load_grayscale(path)
    rgb = apply_clahe_rgb(gray)
    resized = cv2.resize(rgb, (config.IMG_SIZE, config.IMG_SIZE))
    disp01 = resized.astype(np.float32) / 255.0
    mean = np.array(config.IMAGENET_MEAN, dtype=np.float32)
    std = np.array(config.IMAGENET_STD, dtype=np.float32)
    norm = (disp01 - mean) / std
    tensor = torch.from_numpy(norm.transpose(2, 0, 1)).unsqueeze(0).contiguous()
    return tensor, disp01, resized.astype(np.uint8)
