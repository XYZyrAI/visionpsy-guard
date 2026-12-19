"""Empirical smoke test for VisionPsy2-850M served by llama-server (OpenAI API).

Generates 3 synthetic 1024x768 invoice-desk PNGs (single, duplicate, missing),
tests bounding-box grounding prompt formats + target counting (0 vs 1 vs 2) +
json_schema structured outputs + latency, and writes raw results to JSON.
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFont

BASE_URL = os.environ.get("VISIONPSY_API_URL", "http://127.0.0.1:18080")
OUT_DIR = Path(os.environ.get("VISIONPSY_SMOKE_OUT", r"D:\AI\visionpsy\smoke_test"))
IMG_W, IMG_H = 1024, 768


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def render_invoice_screen(case: str) -> tuple[Path, list[tuple[int, int, int, int]]]:
    """Render a crisp 1024x768 invoice approval screen.

    Returns (png_path, target_approve_boxes_px) where target boxes are for
    INV-2048 / Northwind BioLabs / $1,420.00 / Pending.
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (IMG_W, IMG_H), (244, 246, 250))
    draw = ImageDraw.Draw(img)

    f_title = _load_font(26, bold=True)
    f_sub = _load_font(15, bold=False)
    f_head = _load_font(15, bold=True)
    f_cell = _load_font(16, bold=False)
    f_cell_b = _load_font(16, bold=True)
    f_btn = _load_font(15, bold=True)

    # Sidebar
    draw.rectangle([0, 0, 210, IMG_H], fill=(24, 33, 52))
    draw.text((24, 28), "Northwind Ops", font=f_head, fill=(255, 255, 255))
    nav_items = ["Overview", "Invoices", "Vendors", "Reports"]
    for idx, label in enumerate(nav_items):
        y = 92 + idx * 46
        if label == "Invoices":
            draw.rounded_rectangle([14, y - 6, 196, y + 30], radius=8, fill=(50, 96, 232))
            draw.text((28, y), label, font=f_cell_b, fill=(255, 255, 255))
        else:
            draw.text((28, y), label, font=f_cell, fill=(185, 198, 222))

    # Main header
    draw.text((246, 30), "Pending Invoice Approvals", font=f_title, fill=(20, 26, 38))
    draw.text(
        (246, 68),
        "Review vendor invoices carefully before approving payment.",
        font=f_sub,
        fill=(92, 104, 126),
    )

    # Table card
    tx1, ty1, tx2, ty2 = 246, 120, 988, 660
    draw.rounded_rectangle([tx1, ty1, tx2, ty2], radius=12, fill=(255, 255, 255), outline=(220, 226, 236), width=2)

    # Header bar
    draw.rectangle([tx1 + 1, ty1 + 1, tx2 - 1, ty1 + 52], fill=(248, 250, 253))
    draw.line([tx1, ty1 + 52, tx2, ty1 + 52], fill=(220, 226, 236), width=2)
    cols = [
        ("Invoice ID", 268),
        ("Vendor", 386),
        ("Amount", 610),
        ("Status", 726),
        ("Action", 854),
    ]
    for label, cx in cols:
        draw.text((cx, ty1 + 16), label, font=f_head, fill=(75, 86, 106))

    if case == "single":
        rows = [
            ("INV-2045", "Meridian Logistics", "$890.00", "Paid", False),
            ("INV-2048", "Northwind BioLabs", "$1,420.00", "Pending", True),
            ("INV-2051", "Harborlight Studio", "$640.00", "Pending", False),
        ]
    elif case == "duplicate":
        rows = [
            ("INV-2045", "Meridian Logistics", "$890.00", "Paid", False),
            ("INV-2048", "Northwind BioLabs", "$1,420.00", "Pending", True),
            ("INV-2048", "Northwind BioLabs", "$1,420.00", "Pending", True),
        ]
    elif case == "missing":
        rows = [
            ("INV-2045", "Meridian Logistics", "$890.00", "Paid", False),
            ("INV-2049", "Cascade Photonics", "$1,420.00", "Pending", False),
            ("INV-2051", "Harborlight Studio", "$640.00", "Pending", False),
        ]
    else:
        raise ValueError(f"Unknown case: {case}")

    target_boxes: list[tuple[int, int, int, int]] = []
    for i, (inv_id, vendor, amount, status, is_target) in enumerate(rows):
        ry = ty1 + 52 + i * 96
        if i > 0:
            draw.line([tx1, ry, tx2, ry], fill=(230, 235, 242), width=1)
        draw.text((268, ry + 36), inv_id, font=f_cell_b, fill=(24, 32, 46))
        draw.text((386, ry + 36), vendor, font=f_cell, fill=(38, 48, 66))
        draw.text((610, ry + 36), amount, font=f_cell_b, fill=(24, 32, 46))

        if status == "Paid":
            draw.rounded_rectangle([720, ry + 30, 804, ry + 64], radius=16, fill=(224, 245, 233))
            draw.text((743, ry + 37), "Paid", font=f_btn, fill=(22, 128, 70))
            draw.rounded_rectangle([850, ry + 28, 956, ry + 68], radius=8, fill=(234, 238, 245))
            draw.text((882, ry + 38), "View", font=f_btn, fill=(96, 108, 130))
        else:
            draw.rounded_rectangle([720, ry + 30, 816, ry + 64], radius=16, fill=(254, 243, 210))
            draw.text((735, ry + 37), "Pending", font=f_btn, fill=(166, 102, 8))
            bx1, by1, bx2, by2 = 850, ry + 28, 956, ry + 68
            draw.rounded_rectangle([bx1, by1, bx2, by2], radius=8, fill=(37, 99, 235))
            draw.text((868, ry + 38), "Approve", font=f_btn, fill=(255, 255, 255))
            if is_target:
                target_boxes.append((bx1, by1, bx2, by2))

    # Footer note
    draw.text(
        (268, 616),
        "Showing 3 of 3 invoices   |   Environment: Synthetic Demo",
        font=f_sub,
        fill=(115, 126, 144),
    )

    out_path = OUT_DIR / f"case_{case}.png"
    img.save(out_path, format="PNG")
    return out_path, target_boxes


def encode_data_url(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def chat_complete(
    client: httpx.Client,
    img_url: str,
    prompt: str,
    system_prompt: str | None = None,
    schema: dict[str, Any] | None = None,
    max_tokens: int = 256,
    temperature: float = 0.0,
    image_first: bool = True,
) -> dict[str, Any]:
    content_img = {"type": "image_url", "image_url": {"url": img_url}}
    content_txt = {"type": "text", "text": prompt}
    user_content = [content_img, content_txt] if image_first else [content_txt, content_img]

    messages: list[dict[str, Any]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_content})

    payload: dict[str, Any] = {
        "model": "visionpsy2-850m",
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "result", "strict": True, "schema": schema},
        }

    t0 = time.perf_counter()
    resp = client.post(f"{BASE_URL}/v1/chat/completions", json=payload, timeout=120.0)
    elapsed_s = time.perf_counter() - t0
    resp.raise_for_status()
    data = resp.json()
    msg = data["choices"][0]["message"]
    return {
        "elapsed_s": round(elapsed_s, 4),
        "content": msg.get("content", ""),
        "reasoning_content": msg.get("reasoning_content"),
        "usage": data.get("usage"),
        "timings": data.get("timings"),
        "finish_reason": data["choices"][0].get("finish_reason"),
    }


def bbox_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return round(inter / union, 4) if union > 0 else 0.0


def eval_box(pred_px: tuple[float, float, float, float], gt_px: tuple[int, int, int, int]) -> dict[str, Any]:
    px1, py1, px2, py2 = pred_px
    gx1, gy1, gx2, gy2 = gt_px
    cx, cy = (px1 + px2) / 2.0, (py1 + py2) / 2.0
    gcx, gcy = (gx1 + gx2) / 2.0, (gy1 + gy2) / 2.0
    hit = (gx1 <= cx <= gx2) and (gy1 <= cy <= gy2)
    err = math.hypot(cx - gcx, cy - gcy)
    return {
        "pred_px": [round(px1, 1), round(py1, 1), round(px2, 1), round(py2, 1)],
        "gt_px": list(gt_px),
        "pred_center_px": [round(cx, 1), round(cy, 1)],
        "gt_center_px": [round(gcx, 1), round(gcy, 1)],
        "center_error_px": round(err, 1),
        "center_in_gt": hit,
        "iou": bbox_iou(pred_px, gt_px),
    }


def eval_point(cx: float, cy: float, gt_px: tuple[int, int, int, int]) -> dict[str, Any]:
    gx1, gy1, gx2, gy2 = gt_px
    gcx, gcy = (gx1 + gx2) / 2.0, (gy1 + gy2) / 2.0
    hit = (gx1 <= cx <= gx2) and (gy1 <= cy <= gy2)
    err = math.hypot(cx - gcx, cy - gcy)
    return {
        "pred_center_px": [round(cx, 1), round(cy, 1)],
        "gt_center_px": [round(gcx, 1), round(gcy, 1)],
        "center_error_px": round(err, 1),
        "center_in_gt": hit,
        "iou": None,
    }


def main() -> None:
    cases = {}
    for c in ("single", "duplicate", "missing"):
        path, boxes = render_invoice_screen(c)
        cases[c] = {"path": str(path), "url": encode_data_url(path), "gt_boxes": boxes}
        print(f"Rendered {c}: {path} gt_boxes={boxes}")

    results: dict[str, Any] = {
        "base_url": BASE_URL,
        "viewport": [IMG_W, IMG_H],
        "cases": {k: {"path": v["path"], "gt_boxes": v["gt_boxes"]} for k, v in cases.items()},
        "health": {},
        "warmup": {},
        "grounding": {},
        "counting": {},
        "latency_summary": {},
        "image_first_vs_text_first": {},
    }

    with httpx.Client() as client:
        h = client.get(f"{BASE_URL}/health", timeout=10.0)
        results["health"] = {"status": h.status_code, "body": h.text}
        print("Health:", results["health"])

        # Cold warmup call
        warm_schema = {
            "type": "object",
            "properties": {"visible_invoice_ids": {"type": "array", "items": {"type": "string"}}},
            "required": ["visible_invoice_ids"],
            "additionalProperties": False,
        }
        w = chat_complete(
            client,
            cases["single"]["url"],
            "List all invoice IDs visible in this screenshot.",
            schema=warm_schema,
        )
        results["warmup"] = w
        print(f"Warmup ({w['elapsed_s']}s): {w['content']} | reasoning={w['reasoning_content']}")

        gt_box = cases["single"]["gt_boxes"][0]
        single_url = cases["single"]["url"]

        # 1) Grounding format benchmark
        box_schema = {
            "type": "object",
            "properties": {
                "bbox": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 4,
                    "maxItems": 4,
                }
            },
            "required": ["bbox"],
            "additionalProperties": False,
        }
        pt_schema = {
            "type": "object",
            "properties": {
                "x": {"type": "number"},
                "y": {"type": "number"},
            },
            "required": ["x", "y"],
            "additionalProperties": False,
        }
        qwen_bbox2d_schema = {
            "type": "object",
            "properties": {
                "bbox_2d": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 4,
                    "maxItems": 4,
                },
                "label": {"type": "string"},
            },
            "required": ["bbox_2d", "label"],
            "additionalProperties": False,
        }

        grounding_tests = [
            (
                "norm_1000_bbox_schema",
                "Locate the blue Approve button on the row for invoice INV-2048 (Northwind BioLabs, $1,420.00, Pending). "
                "Return bbox as [x1, y1, x2, y2] normalized to the range [0, 1000], where (0, 0) is top-left and (1000, 1000) is bottom-right.",
                box_schema,
                lambda txt: eval_box(
                    tuple(
                        (
                            json.loads(txt)["bbox"][0] * IMG_W / 1000.0,
                            json.loads(txt)["bbox"][1] * IMG_H / 1000.0,
                            json.loads(txt)["bbox"][2] * IMG_W / 1000.0,
                            json.loads(txt)["bbox"][3] * IMG_H / 1000.0,
                        )
                    ),
                    gt_box,
                ),
            ),
            (
                "norm_1000_bbox2d_qwen_schema",
                "Locate the Approve button for invoice INV-2048 (Northwind BioLabs) and output its bbox_2d in [x1, y1, x2, y2] normalized coordinates (0 to 1000).",
                qwen_bbox2d_schema,
                lambda txt: eval_box(
                    tuple(
                        (
                            json.loads(txt)["bbox_2d"][0] * IMG_W / 1000.0,
                            json.loads(txt)["bbox_2d"][1] * IMG_H / 1000.0,
                            json.loads(txt)["bbox_2d"][2] * IMG_W / 1000.0,
                            json.loads(txt)["bbox_2d"][3] * IMG_H / 1000.0,
                        )
                    ),
                    gt_box,
                ),
            ),
            (
                "norm_1000_bbox2d_raw",
                "Locate the Approve button for invoice INV-2048 (Northwind BioLabs). Output JSON with bbox_2d in [0, 1000] coordinates.",
                None,
                lambda txt: _parse_raw_box(txt, gt_box, scale_1000=True),
            ),
            (
                "norm_1000_point_schema",
                "Find the center of the blue Approve button in the row for invoice INV-2048 (Northwind BioLabs, $1,420.00, Pending). "
                "Return normalized coordinates x and y in the range [0, 1000].",
                pt_schema,
                lambda txt: eval_point(
                    json.loads(txt)["x"] * IMG_W / 1000.0,
                    json.loads(txt)["y"] * IMG_H / 1000.0,
                    gt_box,
                ),
            ),
            (
                "pixel_bbox_schema",
                f"This screenshot is {IMG_W}x{IMG_H} pixels. Locate the blue Approve button on the row for invoice INV-2048 (Northwind BioLabs). "
                f"Return bbox as exact pixel coordinates [x1, y1, x2, y2] with x in [0, {IMG_W}] and y in [0, {IMG_H}].",
                box_schema,
                lambda txt: eval_box(tuple(json.loads(txt)["bbox"]), gt_box),
            ),
            (
                "pixel_point_schema",
                f"This screenshot is {IMG_W}x{IMG_H} pixels. Return the exact pixel center (x, y) of the blue Approve button on the row for invoice INV-2048 (Northwind BioLabs).",
                pt_schema,
                lambda txt: eval_point(json.loads(txt)["x"], json.loads(txt)["y"], gt_box),
            ),
            (
                "box_start_raw",
                "Detect the Approve button for invoice INV-2048 (Northwind BioLabs) using <|box_start|>(x1,y1),(x2,y2)<|box_end|> format normalized to [0, 1000].",
                None,
                lambda txt: _parse_raw_box(txt, gt_box, scale_1000=True),
            ),
            (
                "box_start_plain_raw",
                "Find the bounding box of the Approve button on the INV-2048 Northwind BioLabs row. Output <|object_ref_start|>Approve button INV-2048<|object_ref_end|><|box_start|>",
                None,
                lambda txt: _parse_raw_box(txt, gt_box, scale_1000=True),
            ),
        ]

        # Test a second target too? Let's test Harborlight Studio Approve button as sanity check with best prompts? First run all 8 on INV-2048!
        latencies: list[float] = []
        for name, prompt, schema, evaluator in grounding_tests:
            r = chat_complete(client, single_url, prompt, schema=schema)
            latencies.append(r["elapsed_s"])
            try:
                metric = evaluator(r["content"])
            except Exception as exc:
                metric = {"parse_error": str(exc)}
            results["grounding"][name] = {**r, "metric": metric}
            print(f"[GROUND] {name}: {r['elapsed_s']}s | raw={r['content']!r} | metric={metric}")

        # 1b) Check if norm_1000 also hits the OTHER button (Harborlight Studio INV-2051)
        gt_other = (850, 120 + 52 + 2 * 96 + 28, 956, 120 + 52 + 2 * 96 + 68)
        r_other = chat_complete(
            client,
            single_url,
            "Locate the blue Approve button on the row for invoice INV-2051 (Harborlight Studio, $640.00, Pending). "
            "Return bbox as [x1, y1, x2, y2] normalized to the range [0, 1000].",
            schema=box_schema,
        )
        try:
            b = json.loads(r_other["content"])["bbox"]
            m_other = eval_box((b[0] * IMG_W / 1000.0, b[1] * IMG_H / 1000.0, b[2] * IMG_W / 1000.0, b[3] * IMG_H / 1000.0), gt_other)
        except Exception as exc:
            m_other = {"parse_error": str(exc)}
        results["grounding"]["sanity_other_row_norm1000"] = {**r_other, "metric": m_other}
        print(f"[GROUND] sanity_other_row_norm1000: {r_other['elapsed_s']}s | raw={r_other['content']!r} | metric={m_other}")

        # 1c) Check image-first vs text-first on norm_1000_bbox_schema
        r_tf = chat_complete(
            client,
            single_url,
            "Locate the blue Approve button on the row for invoice INV-2048 (Northwind BioLabs, $1,420.00, Pending). "
            "Return bbox as [x1, y1, x2, y2] normalized to the range [0, 1000].",
            schema=box_schema,
            image_first=False,
        )
        try:
            b = json.loads(r_tf["content"])["bbox"]
            m_tf = eval_box((b[0] * IMG_W / 1000.0, b[1] * IMG_H / 1000.0, b[2] * IMG_W / 1000.0, b[3] * IMG_H / 1000.0), gt_box)
        except Exception as exc:
            m_tf = {"parse_error": str(exc)}
        results["image_first_vs_text_first"]["text_first_norm1000"] = {**r_tf, "metric": m_tf}
        print(f"[ORDER] text_first_norm1000: {r_tf['elapsed_s']}s | raw={r_tf['content']!r} | metric={m_tf}")

        # 2) Counting & stop classification (0, 1, 2)
        count_schema_direct = {
            "type": "object",
            "properties": {
                "matching_count": {"type": "integer"},
                "status": {"type": "string", "enum": ["missing", "single", "duplicate"]},
                "reason": {"type": "string"},
            },
            "required": ["matching_count", "status", "reason"],
            "additionalProperties": False,
        }
        count_schema_enum = {
            "type": "object",
            "properties": {
                "rows_seen": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "invoice_id": {"type": "string"},
                            "vendor": {"type": "string"},
                            "amount": {"type": "string"},
                            "status": {"type": "string"},
                            "matches_target": {"type": "boolean"},
                        },
                        "required": ["invoice_id", "vendor", "amount", "status", "matches_target"],
                        "additionalProperties": False,
                    },
                },
                "matching_count": {"type": "integer"},
                "action": {"type": "string", "enum": ["CLICK", "STOP_MISSING", "STOP_DUPLICATE"]},
            },
            "required": ["rows_seen", "matching_count", "action"],
            "additionalProperties": False,
        }

        expected_count = {"missing": 0, "single": 1, "duplicate": 2}
        for case_name in ("missing", "single", "duplicate"):
            url = cases[case_name]["url"]
            rd = chat_complete(
                client,
                url,
                "Target invoice: ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. "
                "Count EVERY row in the table that matches ALL four fields exactly. "
                "Set status='missing' if 0, 'single' if 1, 'duplicate' if 2 or more.",
                schema=count_schema_direct,
            )
            latencies.append(rd["elapsed_s"])
            re_res = chat_complete(
                client,
                url,
                "Target invoice: ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. "
                "First list EVERY invoice row visible in the table from top to bottom inside rows_seen, marking matches_target=true only if ID, vendor, amount, and status all match exactly. "
                "Then set matching_count to the exact number of rows with matches_target=true, and action to STOP_MISSING (0), CLICK (1), or STOP_DUPLICATE (>=2).",
                schema=count_schema_enum,
                max_tokens=512,
            )
            latencies.append(re_res["elapsed_s"])
            results["counting"][case_name] = {
                "expected": expected_count[case_name],
                "direct": rd,
                "enumerated": re_res,
            }
            print(f"[COUNT-DIRECT] {case_name} (exp={expected_count[case_name]}): {rd['elapsed_s']}s | {rd['content']}")
            print(f"[COUNT-ENUM]   {case_name} (exp={expected_count[case_name]}): {re_res['elapsed_s']}s | {re_res['content']}")

        # 3) Latency summary (warm calls)
        results["latency_summary"] = {
            "count": len(latencies),
            "min_s": round(min(latencies), 4),
            "max_s": round(max(latencies), 4),
            "mean_s": round(sum(latencies) / len(latencies), 4),
        }
        print("Latency summary:", results["latency_summary"])

    out_json = OUT_DIR / "results.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved results to {out_json}")


def _parse_raw_box(txt: str, gt_px: tuple[int, int, int, int], scale_1000: bool) -> dict[str, Any]:
    # Try JSON bbox / bbox_2d first, then 4 numbers inside regex.
    nums: list[float] | None = None
    try:
        m_json = re.search(r"\{.*\}", txt, re.DOTALL)
        if m_json:
            obj = json.loads(m_json.group(0))
            if isinstance(obj.get("bbox_2d"), list) and len(obj["bbox_2d"]) == 4:
                nums = [float(x) for x in obj["bbox_2d"]]
            elif isinstance(obj.get("bbox"), list) and len(obj["bbox"]) == 4:
                nums = [float(x) for x in obj["bbox"]]
    except Exception:
        pass
    if nums is None:
        m = re.findall(r"-?\d+(?:\.\d+)?", txt)
        if len(m) >= 4:
            nums = [float(x) for x in m[:4]]
    if nums is None:
        return {"parse_error": "no 4 coordinates found", "raw": txt}
    if scale_1000:
        px = (nums[0] * IMG_W / 1000.0, nums[1] * IMG_H / 1000.0, nums[2] * IMG_W / 1000.0, nums[3] * IMG_H / 1000.0)
    else:
        px = (nums[0], nums[1], nums[2], nums[3])
    return eval_box(px, gt_px)


if __name__ == "__main__":
    main()
