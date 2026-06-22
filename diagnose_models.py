"""Model-loading diagnostic for the Pneumonia CDSS.

Run from the project root (the folder containing main.py):

    python diagnose_models.py

It reports the exact paths the app looks at, what is actually present in the models
folder, and the precise reason each model does or does not load.
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import config


def line():
    print("-" * 70)


def main():
    line()
    print("RESOLVED PATHS")
    line()
    print(f"PROJECT_ROOT : {config.PROJECT_ROOT}")
    print(f"MODELS_DIR   : {config.MODELS_DIR}   (exists: {Path(config.MODELS_DIR).exists()})")
    print(f"CNN_ARCH     : {config.CNN_ARCH}")
    for label, p in [("CNN checkpoint", config.CNN_CHECKPOINT),
                     ("Clinical model", config.CLINICAL_TYPE_MODEL),
                     ("Fusion model", config.FUSION_MODEL)]:
        print(f"{label:15}: {p}   (exists: {Path(p).exists()})")

    line()
    print(f"FILES ACTUALLY IN {config.MODELS_DIR}")
    line()
    md = Path(config.MODELS_DIR)
    if md.exists():
        found = list(md.iterdir())
        if found:
            for f in sorted(found):
                size = f.stat().st_size / 1e6
                print(f"  {f.name}   ({size:.1f} MB)")
        else:
            print("  (folder is empty)")
    else:
        print("  (folder does not exist — create it and put your model files here)")

    line()
    print("INSPECTING THE CNN CHECKPOINT")
    line()
    cnn_path = Path(config.CNN_CHECKPOINT)
    if cnn_path.exists():
        try:
            import torch
            obj = torch.load(cnn_path, map_location="cpu")
            if isinstance(obj, dict):
                top = list(obj.keys())[:8]
                print(f"  Loaded a dict. Top-level keys (first 8): {top}")
                looks_like_sd = all(hasattr(v, "shape") for v in list(obj.values())[:3])
                print(f"  Looks like a raw state_dict: {looks_like_sd}")
                if not looks_like_sd:
                    print("  -> This is a training checkpoint, not a bare state_dict.")
                    print("     The updated loader unwraps 'state_dict'/'model_state_dict' automatically.")
            elif hasattr(obj, "state_dict"):
                print("  Loaded a full nn.Module object (torch.save(model)). Supported.")
            else:
                print(f"  Loaded object of type {type(obj)} — unexpected.")
        except Exception as e:
            print(f"  torch.load FAILED: {type(e).__name__}: {e}")
    else:
        print("  CNN checkpoint not found at the configured path (see above).")

    line()
    print("RUNNING THE ACTUAL PIPELINE LOADER")
    line()
    try:
        from app.core.inference import InferencePipeline
        p = InferencePipeline()
        p.load()
        print(f"  CNN loaded     : {p._cnn is not None}")
        print(f"  Clinical loaded: {p._clinical is not None}")
        print(f"  Fusion loaded  : {p._fusion is not None}")
        print(f"  STUB MODE      : {p.stub}")
        if p.load_errors:
            print("  Messages:")
            for m in p.load_errors:
                print(f"    - {m}")
        if not p.stub:
            print("\n  SUCCESS: real models loaded. The app will use them.")
    except Exception as e:
        print(f"  Pipeline load raised: {type(e).__name__}: {e}")

    line()
    print("If STUB MODE is still True, the messages above name the cause.")
    print("Most common fixes: rename files to match config.py, or point")
    print("PCDSS_MODELS_DIR / edit config.py to your models folder.")
    line()


if __name__ == "__main__":
    main()
