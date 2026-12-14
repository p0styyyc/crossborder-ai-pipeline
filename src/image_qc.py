"""Main-image QC gate for AI-generated product images.

Amazon main images must sit on pure white (RGB 255,255,255). AI image
generators routinely produce near-white backgrounds (247-254) that look
white to the eye but fail the spec. This module measures the actual
corner pixels and rejects anything that is not exactly 255 — the check
threshold equals the spec, never a "close enough" approximation.

Generated images also require a human fidelity check against the real
product (shape, colour, details) before use. This gate covers the
machine-checkable half; it does not replace the human half.
"""
from PIL import Image


def check_main_image(path):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    corners = {
        "top_left": img.getpixel((0, 0)),
        "top_right": img.getpixel((w - 1, 0)),
        "bottom_left": img.getpixel((0, h - 1)),
        "bottom_right": img.getpixel((w - 1, h - 1)),
    }
    pure_white = all(v == (255, 255, 255) for v in corners.values())
    return {"path": path, "size": (w, h), "square": w == h,
            "corners": corners, "pure_white": pure_white,
            "pass": pure_white and w == h}
