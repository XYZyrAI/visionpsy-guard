"""Round 2 empirical grounding probe for VisionPsy2-850M.

Compares:
  - image-min-tokens 64 vs 1024 vs 2048
  - --reasoning off vs --reasoning on
  - coordinate formats ([x1,y1,x2,y2] bbox_2d, [ymin,xmin,ymax,xmax] box_2d, pixel, raw)
  - domain-agnostic pure-pixel 0..1000 coordinate ruler grid overlay
  - 2-step pure-pixel zoom / quadrant refinement (no DOM!)
  - direct counting (0 / 1 / 2)
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFont

LLAMA_EXE = r"D:\AI\visionpsy\bin\llama-server.exe"
MODEL_PATH = r"D:\AI\visionpsy\models\VisionPsy2-850M-q8_0.gguf"
MMPROJ_PATH = r"D:\AI\visionpsy\models\mmproj-VisionPsy2-850M-q8.gguf"
SMOKE_DIR = Path(r"D:\AI\visionpsy\smoke_test")
PORT = 18080
BASE_URL = f"http://127.0.0.1:{PORT}"
IMG_W, IMG_H = 1024, 768

GT_2048 = (850, 296, 956, 336)
GT_2051 = (850, 392, 956, 432)


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def add_pixel_ruler_grid(src_path: Path, dst_path: Path, step: int = 100) -> Path:
    """Overlay a uniform 0..1000 normalized ruler/grid (100% pure-pixel, no DOM)."""
    base = Image.open(src_path).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = _load_font(12)
    w, h = base.size

    for v in range(step, 1000, step):
        x = int(round(v * w / 1000.0))
        y = int(round(v * h / 1000.0))
        color = (220, 38, 38, 95) if v % 200 == 0 else (220, 38, 38, 50)
        draw.line([(x, 0), (x, h)], fill=color, width=1)
        draw.line([(0, y), (w, y)], fill=color, width=1)
        draw.rectangle([x - 16, 2, x + 16, 17], fill=(255, 255, 255, 210))
        draw.text((x - 12, 3), str(v), font=font, fill=(185, 28, 28, 255))
        draw.rectangle([2, y - 8, 32, y + 8], fill=(255, 255, 255, 210))
        draw.text((4, y - 7), str(v), font=font, fill=(185, 28, 28, 255))

    combined = Image.alpha_composite(base, overlay).convert("RGB")
    combined.save(dst_path, format="PNG")
    return dst_path


def add_cell_grid(src_path: Path, dst_path: Path, cols: int = 8, rows: int = 6) -> tuple[Path, dict[str, tuple[int, int, int, int]]]:
    """Overlay a pure-pixel uniform RxC alphanumeric grid (A1..H6) with ZERO DOM info."""
    base = Image.open(src_path).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = _load_font(12)
    w, h = base.size
    cw, ch = w / cols, h / rows
    cells: dict[str, tuple[int, int, int, int]] = {}
    for r in range(rows):
        for c in range(cols):
            label = f"{chr(ord('A') + c)}{r + 1}"
            x1, y1 = int(round(c * cw)), int(round(r * ch))
            x2, y2 = int(round((c + 1) * cw)), int(round((r + 1) * ch))
            cells[label] = (x1, y1, x2, y2)
            draw.rectangle([x1, y1, x2, y2], outline=(220, 38, 38, 85), width=1)
            draw.rectangle([x1 + 2, y1 + 2, x1 + 24, y1 + 17], fill=(255, 255, 255, 200))
            draw.text((x1 + 4, y1 + 3), label, font=font, fill=(185, 28, 28, 255))
    combined = Image.alpha_composite(base, overlay).convert("RGB")
    combined.save(dst_path, format="PNG")
    return dst_path, cells


def data_url(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def pil_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def start_server(min_tokens: int, reasoning: str) -> subprocess.Popen[bytes]:
    cmd = [
        LLAMA_EXE,
        "-m", MODEL_PATH,
        "--mmproj", MMPROJ_PATH,
        "--host", "127.0.0.1",
        "--port", str(PORT),
        "-c", "16384",
        "-ngl", "99",
        "--image-min-tokens", str(min_tokens),
        "--image-max-tokens", "16384",
        "--jinja",
        "--reasoning", reasoning,
    ]
    log_path = SMOKE_DIR / f"srv_min{min_tokens}_r{reasoning}.log"
    fh = open(log_path, "wb")
    proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, close_fds=True)
    deadline = time.time() + 45
    with httpx.Client() as client:
        while time.time() < deadline:
            if proc.poll() is not None:
                fh.close()
                raise RuntimeError(f"llama-server exited early ({proc.returncode}): {log_path.read_text(errors='replace')}")
            try:
                r = client.get(f"{BASE_URL}/health", timeout=2.0)
                if r.status_code == 200:
                    return proc
            except Exception:
                time.sleep(0.25)
    proc.terminate()
    raise RuntimeError("llama-server health timeout")


def ask(client: httpx.Client, img_url: str, prompt: str, schema: dict[str, Any] | None = None, max_tokens: int = 256) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": "visionpsy2-850m",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": img_url}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": max_tokens,
    }
    if schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "res", "strict": True, "schema": schema},
        }
    t0 = time.perf_counter()
    resp = client.post(f"{BASE_URL}/v1/chat/completions", json=payload, timeout=120.0)
    dt = time.perf_counter() - t0
    resp.raise_for_status()
    data = resp.json()
    msg = data["choices"][0]["message"]
    return {
        "elapsed_s": round(dt, 4),
        "content": msg.get("content", ""),
        "reasoning_len": len(msg.get("reasoning_content") or ""),
        "prompt_tokens": (data.get("usage") or {}).get("prompt_tokens"),
        "completion_tokens": (data.get("usage") or {}).get("completion_tokens"),
    }


def eval_xyxy(box: list[float], gt: tuple[int, int, int, int], scale_1000: bool = True) -> dict[str, Any]:
    x1, y1, x2, y2 = box
    if scale_1000:
        x1, x2 = x1 * IMG_W / 1000.0, x2 * IMG_W / 1000.0
        y1, y2 = y1 * IMG_H / 1000.0, y2 * IMG_H / 1000.0
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    gx1, gy1, gx2, gy2 = gt
    gcx, gcy = (gx1 + gx2) / 2.0, (gy1 + gy2) / 2.0
    hit = gx1 <= cx <= gx2 and gy1 <= cy <= gy2
    ix1, iy1, ix2, iy2 = max(x1, gx1), max(y1, gy1), min(x2, gx2), min(y2, gy2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_b = max(0.0, gx2 - gx1) * max(0.0, gy2 - gy1)
    iou = inter / (area_a + area_b - inter) if (area_a + area_b - inter) > 0 else 0.0
    return {
        "pred_px": [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)],
        "center_px": [round(cx, 1), round(cy, 1)],
        "err_px": round(math.hypot(cx - gcx, cy - gcy), 1),
        "hit": hit,
        "iou": round(iou, 3),
    }


def parse_box(text: str) -> list[float] | None:
    try:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            obj = json.loads(m.group(0))
            for k in ("bbox_2d", "box_2d", "bbox"):
                if isinstance(obj.get(k), list) and len(obj[k]) == 4:
                    return [float(x) for x in obj[k]]
    except Exception:
        pass
    nums = re.findall(r"-?\d+(?:\.\d+)?", text)
    if len(nums) >= 4:
        return [float(x) for x in nums[:4]]
    return None


def main() -> None:
    single_path = SMOKE_DIR / "case_single.png"
    ruler_path = add_pixel_ruler_grid(single_path, SMOKE_DIR / "case_single_ruler.png", step=100)
    grid_path, cells = add_cell_grid(single_path, SMOKE_DIR / "case_single_grid.png", cols=8, rows=6)

    u_single = data_url(single_path)
    u_ruler = data_url(ruler_path)
    u_grid = data_url(grid_path)
    u_dup = data_url(SMOKE_DIR / "case_duplicate.png")
    u_miss = data_url(SMOKE_DIR / "case_missing.png")

    # Right-half crop (pure-pixel 2x zoom test — x=[512..1024], y=[0..768])
    raw_img = Image.open(single_path)
    crop_box = (512, 0, 1024, 768)
    crop_img = raw_img.crop(crop_box)
    u_crop = pil_data_url(crop_img)
    crop_w, crop_h = crop_img.size

    bbox2d_schema = {
        "type": "object",
        "properties": {
            "bbox_2d": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4},
            "label": {"type": "string"},
        },
        "required": ["bbox_2d", "label"],
        "additionalProperties": False,
    }
    box2d_yxyx_schema = {
        "type": "object",
        "properties": {
            "box_2d": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4},
            "label": {"type": "string"},
        },
        "required": ["box_2d", "label"],
        "additionalProperties": False,
    }
    count_schema = {
        "type": "object",
        "properties": {
            "matching_count": {"type": "integer"},
            "status": {"type": "string", "enum": ["missing", "single", "duplicate"]},
        },
        "required": ["matching_count", "status"],
        "additionalProperties": False,
    }
    cell_schema = {
        "type": "object",
        "properties": {
            "cell": {"type": "string"},
            "offset_x_pct": {"type": "number"},
            "offset_y_pct": {"type": "number"},
        },
        "required": ["cell", "offset_x_pct", "offset_y_pct"],
        "additionalProperties": False,
    }

    configs = [
        (1024, "off"),
        (2048, "off"),
        (1024, "on"),
    ]
    all_out: dict[str, Any] = {}

    for min_tok, reasoning in configs:
        tag = f"min{min_tok}_r{reasoning}"
        print(f"\n================ {tag} ================")
        proc = start_server(min_tok, reasoning)
        cfg_res: dict[str, Any] = {}
        try:
            max_tok = 1024 if reasoning == "on" else 256
            with httpx.Client() as client:
                # 1. Plain bbox_2d [x1,y1,x2,y2] 0..1000 (schema)
                r1 = ask(
                    client,
                    u_single,
                    'Locate the blue Approve button for invoice INV-2048 (Northwind BioLabs). Return JSON: {"bbox_2d": [x1, y1, x2, y2], "label": "..."} normalized to [0, 1000].',
                    schema=bbox2d_schema,
                    max_tokens=max_tok,
                )
                b1 = parse_box(r1["content"])
                m1 = eval_xyxy(b1, GT_2048) if b1 else {"err": "parse"}
                cfg_res["bbox2d_schema"] = {**r1, "metric": m1}
                print(f"  bbox2d_schema: {r1['elapsed_s']}s ptok={r1['prompt_tokens']} rlen={r1['reasoning_len']} box={b1} -> {m1}")

                # 2. Raw Qwen bbox_2d (no json_schema)
                r2 = ask(
                    client,
                    u_single,
                    'Locate the Approve button for invoice INV-2048 (Northwind BioLabs) and report bbox coordinates in JSON format like this: {"bbox_2d": [x1, y1, x2, y2], "label": "Approve button INV-2048"}',
                    schema=None,
                    max_tokens=max_tok,
                )
                b2 = parse_box(r2["content"])
                m2 = eval_xyxy(b2, GT_2048) if b2 else {"err": "parse"}
                cfg_res["bbox2d_raw"] = {**r2, "metric": m2}
                print(f"  bbox2d_raw:    {r2['elapsed_s']}s box={b2} -> {m2}")

                # 3. yxyx box_2d [ymin, xmin, ymax, xmax]
                r3 = ask(
                    client,
                    u_single,
                    'Locate the blue Approve button for invoice INV-2048 (Northwind BioLabs). Return JSON with box_2d as [ymin, xmin, ymax, xmax] normalized to 0-1000.',
                    schema=box2d_yxyx_schema,
                    max_tokens=max_tok,
                )
                b3 = parse_box(r3["content"])
                m3 = eval_xyxy([b3[1], b3[0], b3[3], b3[2]], GT_2048) if b3 else {"err": "parse"}
                cfg_res["box2d_yxyx_schema"] = {**r3, "metric": m3}
                print(f"  box2d_yxyx:    {r3['elapsed_s']}s box={b3} -> {m3}")

                # 4. Ruler overlay (pure-pixel 0..1000 grid!)
                r4 = ask(
                    client,
                    u_ruler,
                    'This screenshot has a red coordinate ruler/grid labeled from 0 to 1000 along both the top edge (x) and left edge (y). '
                    'Read the grid lines directly to locate the blue Approve button on the row for invoice INV-2048 (Northwind BioLabs). '
                    'Return JSON: {"bbox_2d": [x1, y1, x2, y2], "label": "Approve button INV-2048"} in [0, 1000].',
                    schema=bbox2d_schema,
                    max_tokens=max_tok,
                )
                b4 = parse_box(r4["content"])
                m4 = eval_xyxy(b4, GT_2048) if b4 else {"err": "parse"}
                cfg_res["ruler_overlay_bbox2d"] = {**r4, "metric": m4}
                print(f"  ruler_bbox2d:  {r4['elapsed_s']}s box={b4} -> {m4}")

                # 5. Ruler overlay for INV-2051 (row 3) to confirm Y tracks!
                r5 = ask(
                    client,
                    u_ruler,
                    'This screenshot has a red coordinate ruler/grid labeled from 0 to 1000 along the top edge (x) and left edge (y). '
                    'Read the grid lines to locate the blue Approve button on the row for invoice INV-2051 (Harborlight Studio). '
                    'Return JSON: {"bbox_2d": [x1, y1, x2, y2], "label": "Approve button INV-2051"} in [0, 1000].',
                    schema=bbox2d_schema,
                    max_tokens=max_tok,
                )
                b5 = parse_box(r5["content"])
                m5 = eval_xyxy(b5, GT_2051) if b5 else {"err": "parse"}
                cfg_res["ruler_overlay_row3"] = {**r5, "metric": m5}
                print(f"  ruler_row3:    {r5['elapsed_s']}s box={b5} -> {m5}")

                # 6. Pure-pixel alphanumeric cell grid (A1..H6)
                r6 = ask(
                    client,
                    u_grid,
                    'This screenshot has a uniform red alphanumeric grid (columns A-H left-to-right, rows 1-6 top-to-bottom). '
                    'Which grid cell contains the center of the blue Approve button on the row for invoice INV-2048 (Northwind BioLabs)? '
                    'Also estimate offset_x_pct (0=left edge of that cell, 100=right edge) and offset_y_pct (0=top edge, 100=bottom edge).',
                    schema=cell_schema,
                    max_tokens=max_tok,
                )
                try:
                    cobj = json.loads(r6["content"])
                    cell_id = cobj["cell"].strip().upper()
                    if cell_id in cells:
                        cx1, cy1, cx2, cy2 = cells[cell_id]
                        px = cx1 + (cx2 - cx1) * (float(cobj["offset_x_pct"]) / 100.0)
                        py = cy1 + (cy2 - cy1) * (float(cobj["offset_y_pct"]) / 100.0)
                        gx1, gy1, gx2, gy2 = GT_2048
                        m6 = {
                            "cell": cell_id,
                            "pred_px": [round(px, 1), round(py, 1)],
                            "err_px": round(math.hypot(px - (gx1 + gx2) / 2, py - (gy1 + gy2) / 2), 1),
                            "hit": gx1 <= px <= gx2 and gy1 <= py <= gy2,
                        }
                    else:
                        m6 = {"err": f"bad cell {cell_id}"}
                except Exception as exc:
                    m6 = {"err": str(exc)}
                cfg_res["cell_grid_8x6"] = {**r6, "metric": m6}
                print(f"  cell_grid_8x6: {r6['elapsed_s']}s raw={r6['content']!r} -> {m6}")

                # 7. Crop test (pure-pixel right half) mapped back to full image
                r7 = ask(
                    client,
                    u_crop,
                    'Locate the top-most blue Approve button (the row with "$1,420.00" and "Pending"). Return JSON: {"bbox_2d": [x1, y1, x2, y2], "label": "Approve"} normalized to [0, 1000] inside this cropped image.',
                    schema=bbox2d_schema,
                    max_tokens=max_tok,
                )
                b7 = parse_box(r7["content"])
                if b7:
                    mapped = [
                        512 + b7[0] * crop_w / 1000.0,
                        0 + b7[1] * crop_h / 1000.0,
                        512 + b7[2] * crop_w / 1000.0,
                        0 + b7[3] * crop_h / 1000.0,
                    ]
                    m7 = eval_xyxy(mapped, GT_2048, scale_1000=False)
                else:
                    m7 = {"err": "parse"}
                cfg_res["crop_right_half"] = {**r7, "metric": m7}
                print(f"  crop_right:    {r7['elapsed_s']}s box={b7} -> {m7}")

                # 8. Direct counting check (0, 1, 2)
                for cn, cu, exp in (("missing", u_miss, 0), ("single", u_single, 1), ("duplicate", u_dup, 2)):
                    rc = ask(
                        client,
                        cu,
                        "Target invoice: ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. "
                        "Count EVERY row matching ALL four fields exactly. status='missing'(0), 'single'(1), 'duplicate'(>=2).",
                        schema=count_schema,
                        max_tokens=max_tok,
                    )
                    cfg_res[f"count_{cn}"] = rc
                    print(f"  count_{cn} (exp={exp}): {rc['elapsed_s']}s {rc['content']!r}")

        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            time.sleep(1.0)
        all_out[tag] = cfg_res

    out_path = SMOKE_DIR / "results_round2.json"
    out_path.write_text(json.dumps(all_out, indent=2), encoding="utf-8")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
