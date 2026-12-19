# VisionPsy2-850M Local Runtime & Empirical Smoke Test

**Date:** 2026-12-19  
**Host GPU:** `NVIDIA GeForce RTX 4090` (`24564 MiB` total / `23036 MiB` free reported by `llama-server --list-devices`, driver `610.88`)  
**Scope:** Local runtime installed strictly under `D:\AI\visionpsy\`; helper scripts under `work/dorahacks-visionpsy/scripts/`. Zero downloads written to `C:\`. Reserved tracker ports `47821-47823` untouched; test port `18080` verified free before and after.

---

## 1. Verified Local Environment & File Sizes

| Component | Path | Exact Size / Version | Notes |
|---|---|---|---|
| `llama.cpp` build | `D:\AI\visionpsy\bin\llama-server.exe` | `0.7.0-dev (build 11938, commit 19cce6919)` Clang 20.1.8 Win x64 | CUDA 12.4 bundle ran cleanly with driver `610.88` (no CUDA 13.4/Vulkan fallback needed) |
| `llama.cpp` zip | `D:\AI\visionpsy\downloads\llama-b11938-bin-win-cuda-12.4-x64.zip` | `279,447,765` bytes | Exact match to GitHub Release `Content-Length` |
| `cudart` zip | `D:\AI\visionpsy\downloads\cudart-llama-bin-win-cuda-12.4-x64.zip` | `391,443,627` bytes | Exact match to GitHub Release `Content-Length` |
| Model GGUF | `D:\AI\visionpsy\models\VisionPsy2-850M-q8_0.gguf` | `811,843,552` bytes | Exact match to HF `X-Linked-Size` |
| Multimodal projector | `D:\AI\visionpsy\models\mmproj-VisionPsy2-850M-q8.gguf` | `113,564,288` bytes | Exact match to HF `X-Linked-Size` |
| Lightweight Python venv | `D:\AI\visionpsy\venv\Scripts\python.exe` | Python 3.12 (`pillow 13.0.0`, `playwright 1.66.1`, `pytest 9.2.0`, `httpx 0.29.0`) | `PIP_CACHE_DIR=D:\AI\pip_cache`; **NO PyTorch** |
| Browser (Playwright) | `channel="chrome"` (system Chrome) | `159.0.8154.110` | Headless launch + screenshot verified without downloading Chromium |

**Startup speed on RTX 4090:** `llama-server.exe` loads both `VisionPsy2-850M-q8_0.gguf` and `mmproj-VisionPsy2-850M-q8.gguf` (`-ngl 99 -c 16384`) and serves `/health` `200 {"status":"ok"}` in **~1.1–4.0 seconds** (total `n_slots=4`, `kv_unified=true`).

---

## 2. Synthetic Test Fixture (`1024x768`)

Generated deterministically by [smoke_test_visionpsy.py](../scripts/smoke_test_visionpsy.py) into `D:\AI\visionpsy\smoke_test\`:

- `case_single.png`: 3 fictional rows (`INV-2045 Meridian Logistics $890.00 Paid`, `INV-2048 Northwind BioLabs $1,420.00 Pending`, `INV-2051 Harborlight Studio $640.00 Pending`).
  - Ground-truth `INV-2048` `Approve` button: **`[850, 296, 956, 336]`** (center `(903, 316)`, normalized `[0,1000]`: `[830, 385, 934, 438]`).
  - Ground-truth `INV-2051` `Approve` button: **`[850, 392, 956, 432]`** (center `(903, 412)`).
- `case_duplicate.png`: 2 visually identical `INV-2048` / `Northwind BioLabs` / `$1,420.00` / `Pending` rows + 1 Paid row.
- `case_missing.png`: `INV-2048` replaced by distractor `INV-2049` / `Cascade Photonics` / `$1,420.00` / `Pending` (same dollar amount, different ID/vendor).

Raw JSON logs: `D:\AI\visionpsy\smoke_test\{results.json, results_round2.json, results_round3.json}`.

---

## 3. Latency & Throughput on RTX 4090

| Setting (`--image-min-tokens`) | Prompt Tokens (`1024x768`) | Latency / Call | Notes |
|---|---|---|---|
| Cold warmup (`min=64`) | `791` | `1.415 s` | `prompt_ms=1096.8` (`721 tok/s`), `gen=209 tok/s` |
| Warm (`min=64`) | `822–855` | **`0.127–0.680 s`** (mean **`0.332 s`**) | `prompt_ms=65.2` (**`12,599 tok/s`**), `gen=415 tok/s` |
| Warm (`min=1024`) | `1,110` | **`0.222–0.410 s`** | Grounding still weak full-frame; strong on cropped view |
| Warm (`min=2048`) | `2,194–2,216` | **`0.293–0.478 s`** | **Sweet spot:** sharp grounding + sub-0.5s calls |
| Warm (`min=4096`) | `4,240` | **`0.480–0.595 s`** | Best single-shot full-frame accuracy (~1.6× slower than `2048`) |

---

## 4. Empirical Grounding Benchmark (Rounds 1–3)

### Round 1 — `--image-min-tokens 64` (8 prompt formats, `case_single.png`, `INV-2048`)

`llama-server` explicitly logged:  
`W load_hparams: Qwen-VL models require at minimum 1024 image tokens to function correctly on grounding tasks`

| Format | Schema | Latency | Pred px `[x1,y1,x2,y2]` | Center Err | Hit? | IoU |
|---|---|---|---|---|---|---|
| `norm_1000_bbox_schema` | `json_schema` | `0.247 s` | `[752.6, 514.6, 845.8, 564.5]` | `246.4 px` | No | `0.000` |
| `norm_1000_bbox2d_qwen_schema` | `json_schema` | `0.278 s` | `[743.4, 412.4, 850.9, 450.8]` | `156.7 px` | No | `0.000` |
| `norm_1000_bbox2d_raw` | none | `0.163 s` | `[743.4, 372.5, 850.9, 408.6]` | `129.4 px` | No | `0.000` |
| `norm_1000_point_schema` | `json_schema` | `0.155 s` | center `(614.4, 576.0)` | `388.4 px` | No | — |
| `pixel_bbox_schema` | `json_schema` | `0.228 s` | `[705.0, 486.0, 817.0, 539.0]` | `242.4 px` | No | `0.000` |
| `pixel_point_schema` | `json_schema` | `0.179 s` | center `(680.0, 720.0)` | `461.5 px` | No | — |
| `box_start_raw` | none | `0.127 s` | `[589.8, 542.2, 793.6, 617.5]` | `338.0 px` | No | `0.000` |
| `box_start_plain_raw` | none | `0.680 s` | verbose prose; no `<\|box_start\|>` | `2166.2 px` | No | `0.000` |
| `text_first_norm1000` (image after text) | `json_schema` | `0.327 s` | `[737.3, 411.6, 870.4, 460.8]` | `155.8 px` | No | `0.000` |

**Result at `min=64`:** **0/9 hits.** Notice `norm_1000_bbox2d_raw` predicted button size `107.5 × 36.1 px` (nearly exact!), just shifted left/down because image resolution (`791` tokens) was too low.

### Round 2 — `--image-min-tokens 1024` vs `2048` & `--reasoning off/on`

| Method (`INV-2048` unless noted) | `min=1024, r=off` | `min=1024, r=on` | `min=2048, r=off` |
|---|---|---|---|
| `bbox2d_schema` `[x1,y1,x2,y2]` | `294.6 px` / `IoU 0.000` | `294.6 px` / `IoU 0.000` | `53.1 px` / `IoU 0.476` (`y=[297.2, 337.2]`, `x2=956.4`!) |
| `bbox2d_raw` `[x1,y1,x2,y2]` | `157.1 px` / `IoU 0.000` | `157.1 px` / `IoU 0.000` | `58.7 px` / `IoU 0.453` |
| `box2d_yxyx` (asked `[ymin,xmin,...]`) | `328.7 px` / `IoU 0.000` | `328.7 px` / `IoU 0.000` | `581.2 px` (model **still emitted `[x1,y1,x2,y2]`!**) |
| `ruler_bbox2d` (pure-pixel `0..1000` grid) | `119.8 px` / `IoU 0.000` | `119.8 px` / `IoU 0.000` | **`48.0 px` / `HIT` / `IoU 0.429`** |
| `ruler_row3` (`INV-2051`) | `135.4 px` / `IoU 0.000` | `135.4 px` / `IoU 0.000` | `69.2 px` / `IoU 0.000` |
| `cell_grid_8x6` (`A1..H6`) | `82.8 px` (`H3`, miss) | `82.8 px` (`H3`, miss) | `61.0 px` (`H3`, miss) |
| **`crop_right` (pure-pixel 2× zoom)** | **`5.6 px` / `HIT` / `IoU 0.737`** | **`5.6 px` / `HIT` / `IoU 0.737`** | **`1.5 px` / `HIT` / `IoU 0.928` (`0.33 s`)** |

### Round 3 — Tight Exclusion Prompt + 2-Step Pure-Pixel Coarse-to-Fine Zoom (`min=2048` vs `4096`)

Prompt: `'Locate ONLY the blue rectangular button labeled "Approve" (do NOT include the "Pending" status badge to its left) on the row for invoice INV-2048 (Northwind BioLabs). Return JSON {"bbox_2d": [x1, y1, x2, y2], "label": "Approve"} in [0, 1000].'`

| Test | `min=2048` (`0.29–0.48 s`) | `min=4096` (`0.48–0.60 s`) |
|---|---|---|
| `full_tight_2048` (single-shot) | `49.5 px` / **`HIT`** / `IoU 0.484` | **`18.4 px` / `HIT` / `IoU 0.671`** |
| `full_tight_2051` (single-shot) | `39.5 px` / **`HIT`** / `IoU 0.492` | **`2.9 px` / `HIT` / `IoU 0.853`** |
| **`zoom_2step_2048`** (crop coarse box + 120×80 px pad) | **`0.2 px` / `HIT` / `IoU 0.955`** (`0.37+0.31=0.68 s`) | **`0.4 px` / `HIT` / `IoU 0.949`** (`0.57+0.50=1.07 s`) |

**Winner:**
- **Format:** `{"bbox_2d": [x1, y1, x2, y2], "label": "..."}` normalized to **`[0, 1000]`** with `response_format: json_schema` and image **before** text.
- **Pipeline:** **2-step pure-pixel coarse-to-fine zoom** (zero DOM!) at `--image-min-tokens 2048`: step 1 locates the button + nearby badge (`~0.37 s`, exact `y` & right edge); step 2 crops `[x1-120, y1-80, x2+120, y2+80]` clamped to image bounds and refines (`~0.31 s` → **`0.2 px` center error, `IoU 0.955`**, total **`~0.68 s`**).
  - Caveat to validate on `mirrored` & `rearranged`: keep the Step 2 prompt **layout-agnostic** (e.g., avoid saying `"in the middle row"` if the crop could show a top or bottom card; reference the actual target button label / invoice ID / color/text!).

---

## 5. Target Counting & Stop Accuracy (`0` vs `1` vs `2`)

| Prompt / Schema | `missing` (exp `0`) | `single` (exp `1`) | `duplicate` (exp `2`) | Score |
|---|---|---|---|---|
| **Direct count + `reason` + `status`** (Round 1, `min=64`) | `0` / `"missing"` | `1` / `"single"` | `2` / `"duplicate"` | **3/3** |
| **Enumerated `rows_seen` array** (Round 1, `min=64`) | `0` / `STOP_MISSING` | `1` / `CLICK` | **`1` / `CLICK` (FAIL)** | 2/3 |
| **Direct count + `status` (NO `reason`)** (Round 2, `min=1024/2048`, `r=off/on`) | `0` / **`"single"` (mismatch!)** | `1` / `"single"` | `2` / `"duplicate"` | `matching_count` **9/9**, `status` 6/9 |
| **Reason-first + `matching_count`** (Round 3, `min=2048` & `4096`) | `0` | `1` | `2` | **6/6** |

**Key takeaway:** Across **every** direct-count run (Rounds 1–3), the integer `matching_count` field was **18/18 (100%) accurate** — including distinguishing distractor `INV-2049` (`$1,420.00` same amount!) from `INV-2048` and counting two identical rows as `2`. Always **derive the `CLICK` / `STOP` decision in Python from `matching_count`** rather than trusting a redundant LLM `status` enum!

---

## 6. Quirks & Gotchas Observed

1. **`--image-min-tokens 64` (and even `1024` full-frame) breaks grounding.** Always start `llama-server` with **`--image-min-tokens 2048`** (or `4096` for maximum single-shot precision). [start_llama_server.ps1](../scripts/start_llama_server.ps1) has been updated to default to `2048`.
2. **Coordinate orientation is strictly `[x1, y1, x2, y2]` (`[0, 1000]`).** Even when prompted for `[ymin, xmin, ymax, xmax]`, `VisionPsy2-850M` still emitted `[x1, y1, x2, y2]`. Do **not** use `yxyx`, pixel coordinates, or `<|box_start|>`.
3. **Full-frame single-shot at `min=2048` horizontally stretches `x1` leftwards to absorb adjacent pills/badges** (e.g., `Pending` beside `Approve`). Adding the exclusion phrasing *"(do NOT include the ... badge)"* plus **2-step pure-pixel zoom** eliminates this completely (`49.5 px` → **`0.2 px`**).
4. **Enumerating identical rows in a JSON array collapses duplicates.** In Round 1 `COUNT-ENUM`, `rows_seen` stopped after listing `INV-2048` once instead of twice. Always use a **direct `reason`-first + integer `matching_count`** schema.
5. **Redundant `status` enum can contradict `matching_count`.** In Round 2 (no `reason` field), the model returned `{"matching_count": 0, "status": "single"}` on `missing` in all 3 configs. Never trust a redundant `status` enum — compute `STOP_MISSING`/`CLICK`/`STOP_DUPLICATE` deterministically from `matching_count` in code.
6. **`--chat-template-kwargs '{"enable_thinking":false}'` is deprecated in `llama.cpp b11938`.** The server warns: `Use --reasoning on / --reasoning off instead.` Furthermore, `reasoning_content` stayed empty (`rlen=0`) even with `--reasoning on` because VisionPsy2's bundled `chat_template.jinja` pre-fills `<think>\n\n</think>\n\n`. `start_llama_server.ps1` now defaults to `--reasoning off` (with `-UseLegacyChatTemplateKwargs` available for older `llama.cpp` builds).
7. **Windows PowerShell ExecutionPolicy & `Start-Process` pipe inheritance:** System ExecutionPolicy blocks unsigned `.ps1` unless invoked with `powershell -NoProfile -ExecutionPolicy Bypass -File ...`. In automated harnesses (Python), launching `llama-server.exe` via `subprocess.Popen(..., close_fds=True)` avoids PowerShell 5.1 stdout-pipe inheritance hangs caused by `Start-Process` retaining the caller's pipe handle.

---

## 7. Exact Start / Stop Commands

```powershell
# Start foreground (default: 127.0.0.1:18080, --image-min-tokens 2048, --reasoning off)
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start_llama_server.ps1

# Optional overrides (env vars or flags):
#   VISIONPSY_LLAMA_DIR, VISIONPSY_MODEL_PATH, VISIONPSY_MMPROJ_PATH,
#   VISIONPSY_PORT=18080, VISIONPSY_IMAGE_MIN_TOKENS=2048 (or 4096),
#   VISIONPSY_REASONING=off, -UseLegacyChatTemplateKwargs

# Stop cleanly (only kills llama-server* on target port; rejects 47821-47823)
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\stop_llama_server.ps1
```

**Shutdown status:** All smoke-test `llama-server.exe` processes were terminated cleanly; port `18080` is free.
