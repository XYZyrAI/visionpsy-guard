"""Pure bounding-box geometry and structured JSON parsing helpers."""

from __future__ import annotations

import json
import math
import re
from typing import Any

NORM_SCALE = 1000.0
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


def parse_json_object(raw_text: str) -> dict[str, Any] | None:
    """Parse a JSON object strictly from model output text."""
    if not isinstance(raw_text, str):
        return None
    text = raw_text.strip()
    if not text:
        return None
    candidates = [text]
    fenced = _JSON_FENCE_RE.search(text)
    if fenced:
        candidates.insert(0, fenced.group(1).strip())
    brace_start = text.find("{")
    brace_end = text.rfind("}")
    if brace_start != -1 and brace_end > brace_start:
        candidates.append(text[brace_start : brace_end + 1])

    for cand in candidates:
        try:
            obj = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


def _to_finite_float(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    fval = float(value)
    if not math.isfinite(fval):
        return None
    return fval


def parse_bbox_payload(raw_text: str) -> tuple[dict[str, Any] | None, tuple[float, float, float, float] | None]:
    """Parse `{"bbox_2d": [x1, y1, x2, y2], ...}` normalized to `[0, 1000]`."""
    obj = parse_json_object(raw_text)
    if obj is None:
        return None, None
    raw_box = obj.get("bbox_2d")
    if not isinstance(raw_box, list) or len(raw_box) != 4:
        return obj, None
    vals = [_to_finite_float(v) for v in raw_box]
    if any(v is None for v in vals):
        return obj, None
    x1, y1, x2, y2 = vals  # type: ignore[misc]
    if x2 <= x1 or y2 <= y1:
        return obj, None
    # Clamp slight over/under-shoots into [0, 1000], reject absurdly out-of-range boxes.
    if x1 < -50 or y1 < -50 or x2 > 1050 or y2 > 1050:
        return obj, None
    cx1 = max(0.0, min(NORM_SCALE, x1))
    cy1 = max(0.0, min(NORM_SCALE, y1))
    cx2 = max(0.0, min(NORM_SCALE, x2))
    cy2 = max(0.0, min(NORM_SCALE, y2))
    if cx2 <= cx1 or cy2 <= cy1:
        return obj, None
    return obj, (cx1, cy1, cx2, cy2)


def norm_bbox_to_px(
    norm_bbox: tuple[float, float, float, float],
    width: int,
    height: int,
) -> tuple[float, float, float, float]:
    """Convert `[0, 1000]` `[x1, y1, x2, y2]` box to pixel coordinates."""
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions ({width}, {height}).")
    x1, y1, x2, y2 = norm_bbox
    px1 = max(0.0, min(float(width), x1 * width / NORM_SCALE))
    py1 = max(0.0, min(float(height), y1 * height / NORM_SCALE))
    px2 = max(0.0, min(float(width), x2 * width / NORM_SCALE))
    py2 = max(0.0, min(float(height), y2 * height / NORM_SCALE))
    if px2 <= px1 or py2 <= py1:
        raise ValueError(f"Degenerate pixel bbox after conversion: {(px1, py1, px2, py2)}")
    return (px1, py1, px2, py2)


def compute_zoom_crop_box(
    coarse_px: tuple[float, float, float, float],
    img_w: int,
    img_h: int,
    *,
    pad_x: int = 120,
    pad_y: int = 56,
    min_crop_w: int = 240,
    min_crop_h: int = 120,
) -> tuple[int, int, int, int]:
    """Compute a clamped pure-pixel zoom region centered around a coarse bbox."""
    if img_w <= 0 or img_h <= 0:
        raise ValueError(f"Invalid image dimensions ({img_w}, {img_h}).")
    x1, y1, x2, y2 = coarse_px
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0

    crop_x1 = max(0, int(math.floor(x1 - pad_x)))
    crop_y1 = max(0, int(math.floor(y1 - pad_y)))
    crop_x2 = min(img_w, int(math.ceil(x2 + pad_x)))
    crop_y2 = min(img_h, int(math.ceil(y2 + pad_y)))

    # Ensure minimum context window while staying strictly inside viewport bounds.
    if (crop_x2 - crop_x1) < min(min_crop_w, img_w):
        half_w = min(min_crop_w, img_w) / 2.0
        crop_x1 = max(0, int(round(cx - half_w)))
        crop_x2 = min(img_w, crop_x1 + min(min_crop_w, img_w))
        crop_x1 = max(0, crop_x2 - min(min_crop_w, img_w))

    if (crop_y2 - crop_y1) < min(min_crop_h, img_h):
        half_h = min(min_crop_h, img_h) / 2.0
        crop_y1 = max(0, int(round(cy - half_h)))
        crop_y2 = min(img_h, crop_y1 + min(min_crop_h, img_h))
        crop_y1 = max(0, crop_y2 - min(min_crop_h, img_h))

    if crop_x2 <= crop_x1 or crop_y2 <= crop_y1:
        raise ValueError(f"Degenerate crop box: {(crop_x1, crop_y1, crop_x2, crop_y2)}")
    return (crop_x1, crop_y1, crop_x2, crop_y2)


def crop_bbox_to_full_px(
    crop_norm_bbox: tuple[float, float, float, float],
    crop_box: tuple[int, int, int, int],
) -> tuple[float, float, float, float]:
    """Map a `[0, 1000]` bbox predicted on a crop back to full-frame pixel coords."""
    crop_x1, crop_y1, crop_x2, crop_y2 = crop_box
    crop_w = crop_x2 - crop_x1
    crop_h = crop_y2 - crop_y1
    lx1, ly1, lx2, ly2 = norm_bbox_to_px(crop_norm_bbox, crop_w, crop_h)
    return (crop_x1 + lx1, crop_y1 + ly1, crop_x1 + lx2, crop_y1 + ly2)


def bbox_center_px(
    bbox_px: tuple[float, float, float, float],
    img_w: int,
    img_h: int,
) -> tuple[int, int]:
    """Return integer click center clamped strictly to `[0, w-1] x [0, h-1]`."""
    x1, y1, x2, y2 = bbox_px
    cx = int(round((x1 + x2) / 2.0))
    cy = int(round((y1 + y2) / 2.0))
    cx = max(0, min(img_w - 1, cx))
    cy = max(0, min(img_h - 1, cy))
    return (cx, cy)


def is_box_sane(
    bbox_px: tuple[float, float, float, float],
    img_w: int,
    img_h: int,
    *,
    min_w: float = 24.0,
    min_h: float = 14.0,
    max_w_ratio: float = 0.65,
    max_h_ratio: float = 0.25,
) -> bool:
    """Reject absurdly tiny or full-screen boxes before clicking."""
    bw = bbox_px[2] - bbox_px[0]
    bh = bbox_px[3] - bbox_px[1]
    if bw < min_w or bh < min_h:
        return False
    if bw > img_w * max_w_ratio or bh > img_h * max_h_ratio:
        return False
    return True
