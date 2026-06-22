"""Grad-CAM heatmap generation for the chest X-ray CNN.

Uses the pytorch-grad-cam library when available, with a lightweight fallback
implemented with forward/backward hooks so the feature still works offline if the
library is missing. The target convolutional layer is selected per architecture.
"""
from __future__ import annotations
import numpy as np


def _target_layers(model, arch: str):
    if arch.startswith("densenet"):
        return [model.features[-1]]
    if arch.startswith("resnet"):
        return [model.layer4[-1]]
    if arch.startswith("efficientnet"):
        return [model.conv_head]
    import torch.nn as nn
    convs = [m for m in model.modules() if isinstance(m, nn.Conv2d)]
    return [convs[-1]]


def generate_cam(model, arch, input_tensor, rgb_float, target_class: int) -> np.ndarray:
    """Return an RGB uint8 overlay (H, W, 3) of the Grad-CAM on rgb_float [0..1]."""
    layers = _target_layers(model, arch)
    try:
        from pytorch_grad_cam import GradCAM
        from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
        from pytorch_grad_cam.utils.image import show_cam_on_image
        cam = GradCAM(model=model, target_layers=layers)
        grayscale = cam(input_tensor=input_tensor,
                        targets=[ClassifierOutputTarget(target_class)])[0]
        return show_cam_on_image(rgb_float, grayscale, use_rgb=True)
    except Exception:
        return _manual_cam(model, layers[0], input_tensor, rgb_float, target_class)


def _manual_cam(model, layer, input_tensor, rgb_float, target_class):
    import torch
    import cv2
    activations, grads = {}, {}

    def fwd(_, __, out): activations["v"] = out.detach()
    def bwd(_, gin, gout): grads["v"] = gout[0].detach()

    h1 = layer.register_forward_hook(fwd)
    h2 = layer.register_full_backward_hook(bwd)
    try:
        model.zero_grad()
        out = model(input_tensor)
        out[0, target_class].backward()
        act = activations["v"][0]                  # C,H,W
        grad = grads["v"][0]                        # C,H,W
        weights = grad.mean(dim=(1, 2))             # C
        cam = torch.relu((weights[:, None, None] * act).sum(0)).cpu().numpy()
    finally:
        h1.remove(); h2.remove()
    cam = cam - cam.min()
    if cam.max() > 0:
        cam = cam / cam.max()
    cam = cv2.resize(cam, (rgb_float.shape[1], rgb_float.shape[0]))
    heat = cv2.applyColorMap((cam * 255).astype("uint8"), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB).astype("float32") / 255.0
    overlay = 0.4 * heat + 0.6 * rgb_float
    return (overlay / overlay.max() * 255).astype("uint8")
