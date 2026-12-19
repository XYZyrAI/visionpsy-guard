"""Pure-pixel Pillow overlays: Stage 2c crosshair reticle & replay HUD frames."""

from __future__ import annotations

import io
from typing import Any

from PIL import Image, ImageDraw, ImageFont

# XYZyrAI brand accent palette (dark obsidian + emerald + violet).
BG_HUD = (11, 15, 26, 232)
BORDER_HUD = (45, 58, 86, 255)
EMERALD = (20, 241, 149, 255)
VIOLET = (153, 69, 255, 255)
AMBER = (245, 158, 11, 255)
CRIMSON = (244, 63, 94, 255)
TEXT_LIGHT = (241, 245, 249, 255)
TEXT_MUTED = (148, 163, 184, 255)


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\consolab.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\consola.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_dashed_rect(
    draw: ImageDraw.ImageDraw,
    box: tuple[float, float, float, float],
    color: tuple[int, int, int, int],
    *,
    width: int = 2,
    dash: int = 8,
    gap: int = 5,
) -> None:
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    step = dash + gap
    for x in range(x1, x2, step):
        draw.line([(x, y1), (min(x + dash, x2), y1)], fill=color, width=width)
        draw.line([(x, y2), (min(x + dash, x2), y2)], fill=color, width=width)
    for y in range(y1, y2, step):
        draw.line([(x1, y), (x1, min(y + dash, y2))], fill=color, width=width)
        draw.line([(x2, y), (x2, min(y + dash, y2))], fill=color, width=width)


def draw_crosshair_for_check(png_bytes: bytes, cx: int, cy: int) -> bytes:
    """Draw a high-visibility red reticle on a copy of the screenshot for Stage 2c self-check."""
    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    # Outer white halo so the red reticle pops equally on blue buttons and light backgrounds.
    halo = (255, 255, 255, 235)
    red = (239, 68, 68, 255)
    r = 14
    arm = 30
    gap = 4

    # Halo strokes
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=halo, width=5)
    for dx0, dy0, dx1, dy1 in (
        (-arm, 0, -gap, 0),
        (gap, 0, arm, 0),
        (0, -arm, 0, -gap),
        (0, gap, 0, arm),
    ):
        draw.line([(cx + dx0, cy + dy0), (cx + dx1, cy + dy1)], fill=halo, width=5)

    # Red reticle strokes
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=red, width=2)
    for dx0, dy0, dx1, dy1 in (
        (-arm, 0, -gap, 0),
        (gap, 0, arm, 0),
        (0, -arm, 0, -gap),
        (0, gap, 0, arm),
    ):
        draw.line([(cx + dx0, cy + dy0), (cx + dx1, cy + dy1)], fill=red, width=2)
    draw.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=red)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    return out.getvalue()


def _action_accent(action: str) -> tuple[int, int, int, int]:
    if action == "CLICK":
        return EMERALD
    if action == "DONE":
        return EMERALD
    if action == "STOP":
        return AMBER
    return CRIMSON


def render_annotated_step(
    raw_png: bytes,
    *,
    title: str,
    action: str,
    screen_state: str,
    pending_count: int | None,
    approved_count: int | None,
    latency_ms: float,
    coarse_px: tuple[float, float, float, float] | None = None,
    crop_box: tuple[int, int, int, int] | None = None,
    refined_px: tuple[float, float, float, float] | None = None,
    click_px: tuple[int, int] | None = None,
    note: str = "",
) -> bytes:
    """Render clean full-frame annotated PNG showing boxes, zoom crop, click reticle & HUD bar."""
    base = Image.open(io.BytesIO(raw_png)).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    font_bold = _load_font(13, bold=True)
    font_sm = _load_font(12, bold=False)

    # 1) Dashed violet zoom crop region
    if crop_box is not None:
        cx1, cy1, cx2, cy2 = crop_box
        draw.rectangle((cx1, cy1, cx2, cy2), fill=(153, 69, 255, 16))
        draw_dashed_rect(draw, (cx1, cy1, cx2, cy2), VIOLET, width=2, dash=8, gap=5)
        tag = "2b ZOOM CROP"
        draw.rounded_rectangle((cx1, max(44, cy1 - 20), cx1 + 102, max(62, cy1 - 2)), radius=4, fill=(11, 15, 26, 245), outline=VIOLET, width=1)
        draw.text((cx1 + 6, max(46, cy1 - 18)), tag, fill=VIOLET, font=font_sm)

    # 2) Amber coarse Stage 2a bbox
    if coarse_px is not None:
        draw_dashed_rect(draw, coarse_px, AMBER, width=2, dash=5, gap=4)

    # 3) Emerald refined Stage 2b bbox
    if refined_px is not None:
        rx1, ry1, rx2, ry2 = refined_px
        draw.rectangle((rx1, ry1, rx2, ry2), fill=(20, 241, 149, 28), outline=EMERALD, width=3)

    # 4) Click reticle + pixel label
    if click_px is not None:
        px, py = click_px
        draw.ellipse((px - 11, py - 11, px + 11, py + 11), outline=(255, 255, 255, 235), width=4)
        draw.ellipse((px - 11, py - 11, px + 11, py + 11), outline=EMERALD, width=2)
        draw.line([(px - 18, py), (px - 4, py)], fill=CRIMSON, width=2)
        draw.line([(px + 4, py), (px + 18, py)], fill=CRIMSON, width=2)
        draw.line([(px, py - 18), (px, py - 4)], fill=CRIMSON, width=2)
        draw.line([(px, py + 4), (px, py + 18)], fill=CRIMSON, width=2)
        draw.ellipse((px - 3, py - 3, px + 3, py + 3), fill=CRIMSON)

        coord_txt = f"({px}, {py})"
        box_w = 88
        lx = min(max(8, px - box_w // 2), w - box_w - 8)
        ly = py + 16 if py + 42 < h else max(46, py - 36)
        draw.rounded_rectangle((lx, ly, lx + box_w, ly + 22), radius=5, fill=(11, 15, 26, 248), outline=EMERALD, width=1)
        draw.text((lx + 9, ly + 3), coord_txt, fill=EMERALD, font=font_bold)

    # 5) Top HUD banner (opaque dark pill bg avoids Pillow RGBA alpha-overwrite punch-through).
    accent = _action_accent(action)
    pill_bg_map = {
        "CLICK": (12, 52, 42, 255),
        "DONE": (12, 52, 42, 255),
        "STOP": (58, 40, 12, 255),
    }
    pill_bg = pill_bg_map.get(action, (58, 18, 28, 255))
    bar_h = 34
    draw.rounded_rectangle((10, 6, w - 10, 6 + bar_h), radius=8, fill=(11, 15, 26, 248), outline=BORDER_HUD, width=1)
    # Action pill
    pill_w = 68
    draw.rounded_rectangle((16, 12, 16 + pill_w, 34), radius=5, fill=pill_bg, outline=accent, width=1)
    draw.text((28 if action != "CLICK" else 26, 15), action, fill=accent, font=font_bold)

    counts = f"pending={pending_count if pending_count is not None else '?'}  approved={approved_count if approved_count is not None else '?'}"
    hud_text = f"{title}   |   state={screen_state}   |   {counts}   |   {latency_ms:.0f} ms"
    draw.text((94, 15), hud_text, fill=TEXT_LIGHT, font=font_sm)

    # Bottom status note ribbon for STOP / DONE / check status
    if note:
        short_note = note if len(note) <= 118 else note[:115] + "..."
        draw.rounded_rectangle((10, h - 38, w - 10, h - 8), radius=7, fill=(11, 15, 26, 248), outline=accent, width=1)
        draw.text((20, h - 31), short_note, fill=TEXT_LIGHT, font=font_sm)

    composed = Image.alpha_composite(base, overlay).convert("RGB")
    out = io.BytesIO()
    composed.save(out, format="PNG")
    return out.getvalue()


def render_annotated_crop(
    crop_png: bytes,
    *,
    crop_norm_bbox: tuple[float, float, float, float] | None,
    crop_center_px: tuple[int, int] | None,
    full_click_px: tuple[int, int] | None,
    label: str = "",
) -> bytes:
    """Render annotated zoom-crop PNG showing refined `[0, 1000]` bbox and click center."""
    base = Image.open(io.BytesIO(crop_png)).convert("RGBA")
    cw, ch = base.size
    overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    font_bold = _load_font(12, bold=True)

    if crop_norm_bbox is not None:
        rx1 = crop_norm_bbox[0] * cw / 1000.0
        ry1 = crop_norm_bbox[1] * ch / 1000.0
        rx2 = crop_norm_bbox[2] * cw / 1000.0
        ry2 = crop_norm_bbox[3] * ch / 1000.0
        draw.rectangle((rx1, ry1, rx2, ry2), fill=(20, 241, 149, 28), outline=EMERALD, width=3)

    if crop_center_px is not None:
        px, py = crop_center_px
        draw.line([(px - 12, py), (px + 12, py)], fill=CRIMSON, width=2)
        draw.line([(px, py - 12), (px, py + 12)], fill=CRIMSON, width=2)
        draw.ellipse((px - 5, py - 5, px + 5, py + 5), outline=EMERALD, width=2)

    # Dark obsidian bar drawn on RGBA layer with opaque fill so text pops.
    if full_click_px is not None:
        txt = f"ZOOM REFINED -> ({full_click_px[0]}, {full_click_px[1]})"
        if label:
            txt += f" [{label}]"
        draw.rounded_rectangle((6, 6, min(cw - 6, 6 + max(210, len(txt) * 7)), 26), radius=5, fill=(11, 15, 26, 248), outline=EMERALD, width=1)
        draw.text((12, 8), txt, fill=EMERALD, font=font_bold)

    composed = Image.alpha_composite(base, overlay).convert("RGB")
    out = io.BytesIO()
    composed.save(out, format="PNG")
    return out.getvalue()


def crop_png_region(raw_png: bytes, crop_box: tuple[int, int, int, int]) -> bytes:
    """Pure-pixel Pillow crop returning PNG bytes."""
    img = Image.open(io.BytesIO(raw_png))
    crop = img.crop(crop_box)
    out = io.BytesIO()
    crop.save(out, format="PNG")
    return out.getvalue()


def get_png_size(raw_png: bytes) -> tuple[int, int]:
    """Return `(width, height)` of PNG bytes."""
    img = Image.open(io.BytesIO(raw_png))
    return img.size
