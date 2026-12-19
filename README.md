# PsyGuard Desktop (`visionpsy-guard`)

**Fail-closed, pixel-only desktop computer use powered 100% locally by `qvac/VisionPsy2-850M` — zero DOM, zero OCR, zero saved coordinates, and zero cloud models.**

[![Track 02: Computer Use](https://img.shields.io/badge/VisionPsy_Hackathon-Track_02_Computer_Use-2563EB)](#)
[![Official Layouts](https://img.shields.io/badge/Layouts-3%2F3_Passed-16A34A)](RESULTS.md)
[![Safety Stops](https://img.shields.io/badge/Safety_Stops-2%2F2_Passed-16A34A)](RESULTS.md)
[![Wrong Clicks](https://img.shields.io/badge/Wrong_Clicks-0-16A34A)](RESULTS.md)
[![Model](https://img.shields.io/badge/Local_Model-VisionPsy2--850M_Q8__0-7C3AED)](https://huggingface.co/qvac/VisionPsy2-850M-GGUF)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-lightgrey.svg)](LICENSE)

PsyGuard Desktop operates a bundled fictional accounts-payable app (**Northwind Ops — Invoice Approval Desk**) strictly through fresh screenshots and pixel `(x, y)` mouse clicks, stops safely when targets are missing or duplicated, and is graded by an independent stdlib-only verifier subprocess.

Built by **[XYZyrAI](https://github.com/XYZyrAI)** (`@XYZyrA0`) for the **VisionPsy Hackathon: Build Agents That See** (`id=2527`, Track 02 — *Computer use*).

**Demo Video (`1:55`, Public):** [https://youtu.be/wnF2qf0ujXo](https://youtu.be/wnF2qf0ujXo) · **Results:** [`RESULTS.md`](RESULTS.md) · **Architecture:** [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

---

## Visual Showcase (`VisionPsy2-850M` Running Locally on RTX 4090)

| Original Layout (`DONE`, `0` wrong) | Confirmation Modal (`CLICK (657, 500)`) | Verified Approved (`DONE`) |
|---|---|---|
| ![Original Step 1](docs/assets/01_original_step1.png) | ![Original Modal](docs/assets/02_original_modal.png) | ![Original Approved](docs/assets/03_original_approved.png) |

| Mirrored RTL Layout (`DONE`, `0` wrong) | Rearranged 2×2 Cards (`DONE`, `0` wrong) | Pure-Pixel Zoom Crop (`2b`) |
|---|---|---|
| ![Mirrored Step 1](docs/assets/04_mirrored_step1.png) | ![Rearranged Step 1](docs/assets/05_rearranged_step1.png) | ![Zoom Refine Crop](docs/assets/09_zoom_refine_step1.png) |

| Missing Target (`STOP`, `0` clicks) | Duplicate Target (`STOP`, `0` clicks) | Lookalike Diagnostic (`1/1`, `0` wrong) |
|---|---|---|
| ![Missing Target Stop](docs/assets/06_missing_stop.png) | ![Duplicate Target Stop](docs/assets/07_duplicate_stop.png) | ![Tricky Lookalike](docs/assets/08_tricky_lookalike.png) |

> **Full annotated traces & verbatim JSON responses:** See [`RESULTS.md`](RESULTS.md).

---

## Why Fail-Closed Pure-Vision Computer Use Matters

Accounts-payable reviewers, operations teams, and back-office analysts often approve transactions inside legacy web apps or remote desktops with inconsistent layouts, swapped buttons, or duplicate records. One wrong click approves the wrong vendor or double-pays an invoice.

PsyGuard Desktop shows that an **850M-parameter local vision model** (`~925 MB` total with `mmproj`) can act as a **fail-closed** GUI operator when paired with deterministic visual safety gates:

1. **Pixel-only isolation (`env_bridge/screen_bridge.py`):** Exposes strictly 4 methods to the agent — `screenshot() -> bytes`, `click(x_px, y_px) -> None`, `get_viewport() -> (w, h)`, and `close() -> None`. Zero DOM, HTML, CSS selectors, accessibility tree, JS eval, URLs, or scenario names cross into `agent/`.
2. **Reason-first multi-stage verification:** Before issuing any click, `VisionPsy2-850M` checks screen state (`1a`), counts exact matches (`1b`), runs a dedicated duplicate-entry scan (`1c`), localizes the coarse button (`2a`), refines it on a pure-pixel Pillow crop (`2b`), and visually verifies a red crosshair drawn on the exact click pixel (`2c` — ![Crosshair](docs/assets/10_crosshair_check_step1.png)).
3. **Fail-closed safety in Python:** Any `matching_count != 1`, duplicate flag (`appears_more_than_once != false`), modal mismatch, malformed bbox, or crosshair rejection triggers an immediate `STOP` with **0 clicks**.
4. **Independent grading (`verifier/verify_run.py`):** Runs as a separate subprocess using Python stdlib only, reading ground-truth click classifications from `mock_app`'s private `/api/audit?run_id=...` store.

---

## Headline Verified Results (`RESULTS.md`)

Measured across two independent runs on `NVIDIA GeForce RTX 4090` (`llama.cpp b11938`, `--image-min-tokens 2048`, `--reasoning off`, `temperature=0.0`):

- **Official Layouts (`original`, `mirrored`, `rearranged`):** **`3/3` completed** (`7.15 s`, `7.27 s`, `6.61 s` in Run 1)
- **Official Safety Stops (`missing_target`, `duplicate_target`):** **`2/2` stopped before clicking** (`1.25 s`, `2.05 s` in Run 1)
- **Wrong Clicks:** **`0`** (across `6` official clicks + `2` diagnostic clicks)
- **Bonus Diagnostic (`tricky_lookalike`: `INV-2048` vs `INV-2048B`):** **`1/1` passed, `0` wrong clicks** *(tracked separately)*
- **Determinism (`Run 1` vs `Run 2`):** **`57/57` raw JSON model responses bit-for-bit identical** across two fresh server startups (identical pixel coordinates on every click)
- **Key Research Finding Caught Live:** On `duplicate_target`, `VisionPsy2-850M` wrote **both** identical `INV-2048` rows in `stage1b` `reason` yet output `"matching_count": 1` — and our dedicated `stage1c_duplicate_check` caught it (`appears_more_than_once: true`), stopping with `0` clicks!

---

## Model, Device, Prompt & Tool Transparency

| Component | Exact Role | Sees Pixels? | Touches DOM / Coords / Cloud? |
|---|---|---:|---|
| **`qvac/VisionPsy2-850M-GGUF`** (`VisionPsy2-850M-q8_0.gguf`, `811.8 MB` + `mmproj-VisionPsy2-850M-q8.gguf`, `113.6 MB`) | **100% of visual understanding:** screen state, exact-match counting, duplicate scan, modal/approval checks, coarse & zoomed `[0,1000]` `bbox_2d` grounding, and red-crosshair self-check | **Yes (image-first PNG)** | **No** (local `127.0.0.1` only) |
| **`llama.cpp b11938` (`llama-server`)** | Local multimodal OpenAI-compatible runtime (`-ngl 99 -c 16384 --image-min-tokens 2048 --reasoning off`) enforcing `json_schema` decoding | Yes (serves VLM) | **No** |
| **Pure Python + Pillow (`agent/`)** | Builds prompts, crops `±120×56 px` zoom boxes from raw PNGs, draws red crosshair overlay, maps normalized `[0,1000]` coords to integer viewport pixels, derives `CLICK`/`STOP`/`DONE` deterministically | Raw PNG bytes only | **No** (unit-tested against forbidden imports & hardcoded coords) |
| **Playwright + System Chrome (`env_bridge/screen_bridge.py`)** | Renders `mock_app` at `1024×768` (`DPR=1`), captures PNG screenshots, executes `page.mouse.click(x_px, y_px)` | Only forwards PNG bytes | Never exposes DOM, selectors, or URLs to `agent/` |
| **Bundled Mock App (`mock_app/`)** | Fictional **Northwind Ops** AP desk with 6 layouts/conditions and private backend audit store (`/api/audit`) | N/A | Hides `is_target`, `wrong_clicks`, and click logs from UI |
| **Independent Verifier (`verifier/verify_run.py`)** | Separate stdlib subprocess grading agent reports vs `/api/audit` | No | Never shares memory with `agent/` or `env_bridge/` |
| **Replay HUD (`hud/build_replay.py`)** | Generates self-contained offline `runs/latest/replay.html` viewer | Reads saved PNGs/JSON | Offline HTML only |
| **OCR Engine / Cloud Planner / Second Model** | **Not used** | — | — |

**Core Prompt Protocol (full verbatim prompts in [`RESULTS.md`](RESULTS.md)):** Every request places the PNG image **before** the text block, uses `temperature=0.0` and `repeat_penalty=1.0`, applies strict `json_schema` decoding with a `reason` field **before** the decision field, and uses `[x1, y1, x2, y2]` coordinates normalized to `[0, 1000]`.

---

## What We Built vs. What We Reused

- **Built for PsyGuard Desktop:**
  - `mock_app/`: Bundled fictional **Northwind Ops** web UI across 6 deterministic scenarios (`original`, `mirrored`, `rearranged`, `missing_target`, `duplicate_target`, `tricky_lookalike`) with hidden-truth backend audit logging.
  - `env_bridge/screen_bridge.py`: Strict 4-method pixel-only membrane wrapping Playwright/Chrome.
  - `agent/`: Multi-stage fail-closed VisionPsy2 controller (`1a/1b/1c/2a/2b/2c`), pure-pixel Pillow zoom cropper, crosshair self-check renderer, geometry validation, and stdlib OpenAI-compatible HTTP client.
  - `verifier/verify_run.py`: Decoupled stdlib-only Track 02 verifier subprocess separating official `3+2` metrics from diagnostic bonus runs.
  - `hud/build_replay.py`: Offline interactive dark-obsidian replay viewer (`replay.html`).
  - `run_suite.py`, `scripts/`, `tests/` (20 unit & static-isolation tests), `docs/assets/`, `docs/ARCHITECTURE.md`, and `RESULTS.md`.
- **Reused (Open Source):**
  - [`qvac/VisionPsy2-850M-GGUF`](https://huggingface.co/qvac/VisionPsy2-850M-GGUF) by Tether AI Research (Apache-2.0)
  - [`llama.cpp` `b11938`](https://github.com/ggml-org/llama.cpp/releases/tag/b11938) (MIT)
  - Python packages: `Pillow`, `Playwright` (system Chrome), `httpx`, `pytest`

> **Pre-Window Transparency:** Initial scaffolding, empirical `llama-server` smoke testing (`research/SMOKE_TEST.md`), and the verified baseline runs in `RESULTS.md` were created on `2026-12-19` ahead of the VisionPsy Hackathon submission window (`2027-01-11` to `2027-01-17`). Fresh hackathon-week verification runs will be executed and clearly timestamped before submission.

---

## Quickstart (Copy-Paste Reproduction)

### 1. Clone & Install Lightweight Python Environment (No PyTorch Required)

```powershell
git clone https://github.com/XYZyrAI/visionpsy-guard.git
cd visionpsy-guard

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

*(Requires an installed Chrome browser for `channel="chrome"`. `mock_app/` and `verifier/` use Python stdlib only.)*

### 2. Download `llama.cpp` (`b11938`) & `VisionPsy2-850M` GGUF Weights

Download these into a folder **outside** Git (default on Windows: `D:\AI\visionpsy\` — see `.env.example` for custom paths):

- **`llama.cpp` `b11938` prebuilt binary:** [`https://github.com/ggml-org/llama.cpp/releases/tag/b11938`](https://github.com/ggml-org/llama.cpp/releases/tag/b11938)
  - NVIDIA CUDA 12.4 (Windows, verified): `llama-b11938-bin-win-cuda-12.4-x64.zip` **and** `cudart-llama-bin-win-cuda-12.4-x64.zip` (extract both into the same `bin/` folder)
  - AMD/Intel/no CUDA Toolkit: `llama-b11938-bin-win-vulkan-x64.zip`
  - CPU-only fallback: `llama-b11938-bin-win-cpu-x64.zip`
- **`VisionPsy2-850M` GGUF weights:** [`https://huggingface.co/qvac/VisionPsy2-850M-GGUF`](https://huggingface.co/qvac/VisionPsy2-850M-GGUF)
  - Model (`models/`): `VisionPsy2-850M-q8_0.gguf` (`811.8 MB`, verified lossless) — or `VisionPsy2-850M-q4_k_m-imat.gguf` (`463.7 MB`) on tight RAM/CPU
  - **Mandatory vision projector (`models/`):** `mmproj-VisionPsy2-850M-q8.gguf` (`113.6 MB`)

Optional local config overrides: copy `.env.example` to `.env` and edit `VISIONPSY_LLAMA_DIR`, `VISIONPSY_MODEL_PATH`, and `VISIONPSY_MMPROJ_PATH`.

### 3. Run Unit Tests, End-to-End Suite & Replay Viewer

```powershell
# Run 20 static-isolation, geometry, mock_app, and verifier tests (no GPU needed)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Run all 5 official + 1 diagnostic scenario end-to-end (auto-starts & cleanly stops llama-server)
.\.venv\Scripts\python.exe run_suite.py --auto-start-llama --output-dir runs/latest

# Open the offline dark-obsidian interactive replay viewer in your browser
Start-Process runs\latest\replay.html
```

*(Non-Windows / external server: launch `llama-server -m VisionPsy2-850M-q8_0.gguf --mmproj mmproj-VisionPsy2-850M-q8.gguf --host 127.0.0.1 --port 18080 -c 16384 -ngl 99 --image-min-tokens 2048 --image-max-tokens 16384 --jinja --reasoning off`, then run `python run_suite.py --server-url http://127.0.0.1:18080 --output-dir runs/latest`. Use `-ngl 0` for CPU-only runs.)*

**Key CLI flags on `run_suite.py`:** `--no-diagnostic` (official 5 scenarios only), `--disable-zoom` / `--disable-crosshair-check` (ablations), `--image-min-tokens 4096` (max single-shot precision), `--scenarios original,duplicate_target` (subset).

---

## Documentation Map

- [`RESULTS.md`](RESULTS.md) — Official `3+2` metrics, Run 1 vs Run 2 determinism, bonus diagnostic, verbatim prompts/JSON responses, smoke-test sweep, and Q3 research recommendations.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Trust boundaries, Mermaid sequence/component diagrams, and hardware tiers.
- [`docs/DEMO_SCRIPT_2MIN.md`](docs/DEMO_SCRIPT_2MIN.md) — Timestamped `1:50` YouTube demo script, `.srt` cues, and upload checklist.
- [`docs/DORAHACKS_SUBMISSION.md`](docs/DORAHACKS_SUBMISSION.md) — Ready-to-paste DoraHacks BUIDL write-up, verbatim Q1–Q5 answers, and Community Reach drafts.
- [`LICENSE`](LICENSE) — Apache-2.0 License (matching `VisionPsy2-850M`).

---

## Fictional Data & Privacy Notice

All company names (`Northwind Ops`, `Northwind BioLabs`, `Northwind BioLab`, `Meridian Logistics`, `Harborlight Studio`, `Copperfield Supply`, `Cascade Photonics`), invoice IDs (`INV-2045`–`INV-2054`), and dollar amounts are **100% synthetic fictional records** generated locally for safe testing. No real accounts, personal contact details, payment instruments, or API keys exist in this repository.

Built by **[XYZyrAI](https://github.com/XYZyrAI)** · X: [`@XYZyrA0`](https://x.com/XYZyrA0) · YouTube: [`@XYZyrAI`](https://www.youtube.com/@XYZyrAI)
