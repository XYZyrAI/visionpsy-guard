"""Round 3 focused check: min_tokens=2048 vs 4096 + 2-step pure-pixel zoom + tighter prompt + count check."""

from __future__ import annotations

import base64
import io
import json
import math
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx
from PIL import Image

LLAMA_EXE = r"D:\AI\visionpsy\bin\llama-server.exe"
MODEL_PATH = r"D:\AI\visionpsy\models\VisionPsy2-850M-q8_0.gguf"
MMPROJ_PATH = r"D:\AI\visionpsy\models\mmproj-VisionPsy2-850M-q8.gguf"
SMOKE_DIR = Path(r"D:\AI\visionpsy\smoke_test")
PORT = 18080
BASE_URL = f"http://127.0.0.1:{PORT}"
IMG_W, IMG_H = 1024, 768

GT_2048 = (850, 296, 956, 336)
GT_2051 = (850, 392, 956, 432)


def pil_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def start_server(min_tokens: int) -> subprocess.Popen[bytes]:
    cmd = [
        LLAMA_EXE, "-m", MODEL_PATH, "--mmproj", MMPROJ_PATH,
        "--host", "127.0.0.1", "--port", str(PORT),
        "-c", "16384", "-ngl", "99",
        "--image-min-tokens", str(min_tokens),
        "--image-max-tokens", "16384",
        "--jinja", "--reasoning", "off",
    ]
    fh = open(SMOKE_DIR / f"srv_r3_min{min_tokens}.log", "wb")
    proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, close_fds=True)
    deadline = time.time() + 45
    with httpx.Client() as c:
        while time.time() < deadline:
            if proc.poll() is not None:
                fh.close()
                raise RuntimeError("llama-server exited early")
            try:
                if c.get(f"{BASE_URL}/health", timeout=2.0).status_code == 200:
                    return proc
            except Exception:
                time.sleep(0.25)
    proc.terminate()
    raise RuntimeError("health timeout")


def ask(client: httpx.Client, url: str, prompt: str, schema: dict[str, Any] | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": "visionpsy2-850m",
        "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": prompt}]}],
        "temperature": 0.0,
        "max_tokens": 256,
    }
    if schema is not None:
        payload["response_format"] = {"type": "json_schema", "json_schema": {"name": "res", "strict": True, "schema": schema}}
    t0 = time.perf_counter()
    r = client.post(f"{BASE_URL}/v1/chat/completions", json=payload, timeout=120.0)
    dt = time.perf_counter() - t0
    r.raise_for_status()
    d = r.json()
    return {
        "elapsed_s": round(dt, 4),
        "content": d["choices"][0]["message"].get("content", ""),
        "prompt_tokens": (d.get("usage") or {}).get("prompt_tokens"),
    }


def parse_box(text: str) -> list[float] | None:
    try:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            obj = json.loads(m.group(0))
            for k in ("bbox_2d", "bbox"):
                if isinstance(obj.get(k), list) and len(obj[k]) == 4:
                    return [float(x) for x in obj[k]]
    except Exception:
        pass
    nums = re.findall(r"-?\d+(?:\.\d+)?", text)
    return [float(x) for x in nums[:4]] if len(nums) >= 4 else None


def eval_px(px: list[float], gt: tuple[int, int, int, int]) -> dict[str, Any]:
    x1, y1, x2, y2 = px
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    gx1, gy1, gx2, gy2 = gt
    ix1, iy1, ix2, iy2 = max(x1, gx1), max(y1, gy1), min(x2, gx2), min(y2, gy2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = max(0.0, x2 - x1) * max(0.0, y2 - y1) + (gx2 - gx1) * (gy2 - gy1) - inter
    return {
        "pred_px": [round(v, 1) for v in px],
        "center_px": [round(cx, 1), round(cy, 1)],
        "err_px": round(math.hypot(cx - (gx1 + gx2) / 2, cy - (gy1 + gy2) / 2), 1),
        "hit": gx1 <= cx <= gx2 and gy1 <= cy <= gy2,
        "iou": round(inter / union, 3) if union > 0 else 0.0,
    }


def main() -> None:
    img = Image.open(SMOKE_DIR / "case_single.png")
    u_single = pil_url(img)
    u_miss = pil_url(Image.open(SMOKE_DIR / "case_missing.png"))
    u_dup = pil_url(Image.open(SMOKE_DIR / "case_duplicate.png"))

    bbox2d_schema = {
        "type": "object",
        "properties": {
            "bbox_2d": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4},
            "label": {"type": "string"},
        },
        "required": ["bbox_2d", "label"],
        "additionalProperties": False,
    }
    count_reason_first = {
        "type": "object",
        "properties": {
            "reason": {"type": "string"},
            "matching_count": {"type": "integer"},
        },
        "required": ["reason", "matching_count"],
        "additionalProperties": False,
    }

    out: dict[str, Any] = {}
    for min_tok in (2048, 4096):
        print(f"\n=== min_tokens={min_tok} ===")
        proc = start_server(min_tok)
        res: dict[str, Any] = {}
        try:
            with httpx.Client() as c:
                # Full-frame tight prompt for INV-2048 Approve button
                p1 = ask(
                    c, u_single,
                    'Locate ONLY the blue rectangular button labeled "Approve" (do NOT include the "Pending" status badge to its left) '
                    'on the row for invoice INV-2048 (Northwind BioLabs). Return JSON {"bbox_2d": [x1, y1, x2, y2], "label": "Approve"} in [0, 1000].',
                    schema=bbox2d_schema,
                )
                b1 = parse_box(p1["content"])
                px1 = [b1[0] * IMG_W / 1000, b1[1] * IMG_H / 1000, b1[2] * IMG_W / 1000, b1[3] * IMG_H / 1000] if b1 else None
                res["full_tight_2048"] = {**p1, "metric": eval_px(px1, GT_2048) if px1 else None}
                print(f"  full_tight_2048: {p1['elapsed_s']}s ptok={p1['prompt_tokens']} -> {res['full_tight_2048']['metric']}")

                # Full-frame tight prompt for INV-2051 Approve button
                p2 = ask(
                    c, u_single,
                    'Locate ONLY the blue rectangular button labeled "Approve" (do NOT include the "Pending" status badge) '
                    'on the row for invoice INV-2051 (Harborlight Studio). Return JSON {"bbox_2d": [x1, y1, x2, y2], "label": "Approve"} in [0, 1000].',
                    schema=bbox2d_schema,
                )
                b2 = parse_box(p2["content"])
                px2 = [b2[0] * IMG_W / 1000, b2[1] * IMG_H / 1000, b2[2] * IMG_W / 1000, b2[3] * IMG_H / 1000] if b2 else None
                res["full_tight_2051"] = {**p2, "metric": eval_px(px2, GT_2051) if px2 else None}
                print(f"  full_tight_2051: {p2['elapsed_s']}s -> {res['full_tight_2051']['metric']}")

                # 2-step pure-pixel coarse-to-fine zoom on INV-2048 (crop around predicted coarse box + 120px X, 80px Y margin!)
                if px1:
                    cx1 = max(0, int(px1[0]) - 120)
                    cy1 = max(0, int(px1[1]) - 80)
                    cx2 = min(IMG_W, int(px1[2]) + 120)
                    cy2 = min(IMG_H, int(px1[3]) + 80)
                    crop = img.crop((cx1, cy1, cx2, cy2))
                    cw, ch = crop.size
                    pz = ask(
                        c, pil_url(crop),
                        'Locate ONLY the blue rectangular button labeled "Approve" in the middle row (exclude "Pending" badge). '
                        'Return JSON {"bbox_2d": [x1, y1, x2, y2], "label": "Approve"} normalized to [0, 1000] within this crop.',
                        schema=bbox2d_schema,
                    )
                    bz = parse_box(pz["content"])
                    pxz = [cx1 + bz[0] * cw / 1000, cy1 + bz[1] * ch / 1000, cx1 + bz[2] * cw / 1000, cy1 + bz[3] * ch / 1000] if bz else None
                    res["zoom_2step_2048"] = {**pz, "crop_box": [cx1, cy1, cx2, cy2], "metric": eval_px(pxz, GT_2048) if pxz else None}
                    print(f"  zoom_2step_2048 (crop={[cx1,cy1,cx2,cy2]}): {pz['elapsed_s']}s -> {res['zoom_2step_2048']['metric']}")

                # Reason-first count check
                for cn, cu, exp in (("missing", u_miss, 0), ("single", u_single, 1), ("duplicate", u_dup, 2)):
                    rc = ask(
                        c, cu,
                        "Target invoice: ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. "
                        "Inspect every row, explain briefly what matching rows you see in reason, then output the exact integer matching_count (0, 1, or 2+).",
                        schema=count_reason_first,
                    )
                    res[f"count_rf_{cn}"] = rc
                    print(f"  count_rf_{cn} (exp={exp}): {rc['elapsed_s']}s {rc['content']!r}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            time.sleep(1.0)
        out[f"min{min_tok}"] = res

    out_path = SMOKE_DIR / "results_round3.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
