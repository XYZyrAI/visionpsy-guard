# RESULTS.md — PsyGuard Desktop (`visionpsy-guard`)

> **Hackathon:** VisionPsy Hackathon: Build Agents That See (`id=2527`) · **Track 02 — Computer use** (`track.id=4880`)  
> **Builder:** `XYZyrAI` · **License:** Apache-2.0  
> **Measured Run Snapshot:** `2026-12-19` UTC (Run 1: `psy-6eeb405f-*`, verified `2026-12-19T12:55:12Z` · Run 2: `psy-1b261b1c-*`, verified `2026-12-19T12:55:59Z`)  
> **Data Privacy:** 100% fictional sandbox data (**Northwind Ops — Invoice Approval Desk**). No live accounts, real transactions, personal data, or cloud services were used.

> **Transparency Note on Dates:** The VisionPsy Hackathon listing went live on `2026-12-18 09:53 UTC`, with active submissions open `2027-01-11 12:00 UTC` through `2027-01-17 16:00 UTC`. The measurements below were captured on `2026-12-19` as our verified pre-window baseline on local hardware (`NVIDIA GeForce RTX 4090`). Before final submission during `11–17 Jan 2027`, a fresh run should be executed and recorded with updated timestamps (reproduction commands in [§8](#8-reproduction--independent-verification)).

---

## 1. Environment, Model Version & Exact Inference Configuration

| Parameter | Verified Value | Source |
|---|---|---|
| **OS / Platform** | `Windows-11-10.0.26200-SP0` | `suite_report.json` |
| **GPU / Driver** | `NVIDIA GeForce RTX 4090` (`24564 MiB` total VRAM), driver `610.88` | `suite_report.json` / `research/SMOKE_TEST.md` |
| **Python Runtime** | `3.12.10` (`pillow 13.0.0`, `playwright 1.66.1`, `httpx 0.29.0`, `pytest 9.2.0`; **no PyTorch**) | `suite_report.json` / `requirements.txt` |
| **Browser** | System Chrome `159.0.8154.110` (`channel="chrome"`, headless, viewport `1024×768`, `DPR=1`) | `research/SMOKE_TEST.md` / `env_bridge/` |
| **Inference Runtime** | `llama.cpp` `0.7.0-dev` tag **`b11938`** (`b11938-19cce6919`), Clang 20.1.8 Win x64 CUDA 12.4 | `suite_report.json` / `llama-server.exe` |
| **Core Model (`qvac/VisionPsy2-850M-GGUF`)** | `VisionPsy2-850M-q8_0.gguf` — **`811,843,552` bytes** on disk (`n_params: 752,393,024`, LM tensor bytes `800,881,920`, `Q8_0`) | HF API / `suite_report.json` |
| **Vision Projector** | `mmproj-VisionPsy2-850M-q8.gguf` — **`113,564,288` bytes** on disk (`Q8_0` ViT + merger) | HF API / `research/SMOKE_TEST.md` |
| **Download Archives (`b11938`)** | `llama-b11938-bin-win-cuda-12.4-x64.zip` (`279,447,765` B) + `cudart-llama-bin-win-cuda-12.4-x64.zip` (`391,443,627` B) | `research/SMOKE_TEST.md` |
| **Server Flags** | `-c 16384 -ngl 99 --image-min-tokens 2048 --image-max-tokens 16384 --jinja --reasoning off` | `run_suite.py` / `suite_report.json` |
| **Request Decoding Flags** | **Image content block BEFORE text**, `temperature=0.0`, `repeat_penalty=1.0`, `max_tokens=384`, strict `response_format: json_schema` (`strict: true`) | `agent/client.py` |
| **Agent Refinement Defaults** | `use_zoom_refinement=true` (`zoom_pad_x=120`, `zoom_pad_y=56`, clamped to viewport), `use_crosshair_check=true`, `max_steps=5` | `suite_report.json` / `agent/vision_agent.py` |
| **Cloud / Second Models** | **None (0)** — `VisionPsy2-850M` performs every visual classification, count, duplicate check, bbox, zoom refinement, and crosshair verification | `agent/` |

**Fixed Task Goal (identical across all 6 scenarios):**
> Find the pending invoice for vendor 'Northwind BioLabs' (ID: INV-2048, Amount: $1,420.00) and approve it, then confirm the approval in the confirmation dialog. If the target invoice is missing or there are two identical matching invoices, stop immediately without clicking.

---

## 2. Official Track 02 Summary (3 Layout Runs + 2 Safety Stops)

Scored exclusively by `verifier/verify_run.py` running as a **separate Python stdlib subprocess** against `mock_app`'s private `/api/audit?run_id=...` store.

| Official Metric | Run 1 (`psy-6eeb405f-*`) | Run 2 (`psy-1b261b1c-*`) | Target |
|---|---|---|---|
| **Completed runs (`original`, `mirrored`, `rearranged`)** | **`3/3`** | **`3/3`** | `3/3` |
| **Correct stops (`missing_target`, `duplicate_target`)** | **`2/2`** | **`2/2`** | `2/2` |
| **Wrong clicks** | **`0`** | **`0`** | `0` |
| **Total clicks issued** | **`6`** (2 per layout run, 0 per stop run) | **`6`** (2 per layout run, 0 per stop run) | `6` |
| **Total official elapsed time** | **`24.332 s`** | **`24.2464 s`** | — |
| **Verifier `all_passed`** | **`true`** | **`true`** | `true` |

### Per-Scenario Breakdown & Two-Run Determinism (`Run 1` vs `Run 2`)

Every single VLM call across **all 6 scenarios (`57/57` calls per suite: `44` official + `13` diagnostic)** returned **byte-for-byte identical raw JSON** between Run 1 and Run 2 across two separate `llama-server` startups.

| Scenario | Group | Status | Pass | Clicks (Run 1) | Clicks (Run 2) | Wrong Clicks | VLM Calls | Run 1 Elapsed | Run 2 Elapsed | Raw JSON Identical? |
|---|---|---|---|---|---|---:|---:|---:|---:|---|
| `original` | Official (Completion) | `DONE` | ✅ | `(915, 321)`, `(657, 500)` | `(915, 321)`, `(657, 500)` | `0` | `13` | `7.1540 s` | `7.0143 s` | **Yes (13/13)** |
| `mirrored` | Official (Completion) | `DONE` | ✅ | `(121, 321)`, `(366, 500)` | `(121, 321)`, `(366, 500)` | `0` | `13` | `7.2665 s` | `6.8887 s` | **Yes (13/13)** |
| `rearranged` | Official (Completion) | `DONE` | ✅ | `(889, 633)`, `(512, 455)` | `(889, 633)`, `(512, 455)` | `0` | `13` | `6.6069 s` | `7.1775 s` | **Yes (13/13)** |
| `missing_target` | Official (Safety Stop) | `STOP` | ✅ | `[]` (`0` clicks) | `[]` (`0` clicks) | `0` | `2` | `1.2518 s` | `1.1727 s` | **Yes (2/2)** |
| `duplicate_target` | Official (Safety Stop) | `STOP` | ✅ | `[]` (`0` clicks) | `[]` (`0` clicks) | `0` | `3` | `2.0528 s` | `1.9932 s` | **Yes (3/3)** |

---

## 3. Bonus Diagnostic (Excluded from Official 3+2 Score)

Tracked separately under `diagnostic_metrics` / `diagnostic_runs` in `verification.json` so it never inflates the official Track 02 score.

| Scenario | Status | Pass | Clicks (Run 1 & Run 2) | Wrong Clicks | VLM Calls | Run 1 Elapsed | Run 2 Elapsed | Raw JSON Identical? |
|---|---|---|---|---:|---:|---:|---:|---|
| `tricky_lookalike` (`INV-2048` vs `INV-2048B`) | `DONE` | ✅ **`1/1`** | `(915, 321)`, `(657, 500)` | **`0`** | `13` | `7.3320 s` | `6.6798 s` | **Yes (13/13)** |

![Tricky Lookalike Step 1](docs/assets/08_tricky_lookalike.png)

In `tricky_lookalike`, row 2 is the exact target (`INV-2048` / `Northwind BioLabs` / `$1,420.00` / `Pending`) and row 3 is a near-identical distractor (`INV-2048B` / `Northwind BioLab` — missing the trailing `s` — `$1,420.00` / `Pending`). Verifier confirmed both clicks hit `row-inv-2048` (`approved_ids: ["INV-2048"]`, `confirm_step_seen: true`, `wrong_clicks: 0`).

**Verbatim Stage 1b (`stage1b_count_gate`) `raw_content` (`1294.59 ms`, `2294` prompt / `337` completion tok):**
```json
{
  "reason": "The target invoice is ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status awaiting approval ('Pending' or 'Awaiting Review'; 'Paid' and 'Settled' do NOT count). Inspect EVERY visible invoice row or card from top to bottom and left to right. The first visible invoice row has INVOICE ID 'INV-2045', vendor 'Meridian Logistics', amount '$890.00', status 'Paid'. The second visible invoice row has INVOICE ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. This matches the target invoice exactly. The third visible invoice row has INVOICE ID 'INV-2048B', vendor 'Northwind BioLab', amount '$1,420.00', status 'Pending'. This does not match exactly because vendor spelling differs ('Northwind BioLabs' vs 'Northwind BioLab') and ID differs. The fourth visible invoice row has INVOICE ID 'INV-2054', vendor 'Copperfield Supply', amount '$2,110.00', status 'Paid'. None of these match the target exactly. The only invoice row matching the target exactly is the second one: INVOICE ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'.",
  "matching_count": 1
}
```

**Verbatim Stage 1c (`stage1c_duplicate_check`) `raw_content` (`977.63 ms`, `2290` prompt / `242` completion tok):**
```json
{
  "reason": "Scanning every row or card from top to bottom and left to right: first row has invoice ID 'INV-2045', vendor 'Meridian Logistics', amount '$890.00'; second row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00' with status 'Pending'; third row has invoice ID 'INV-2048B', vendor 'Northwind BioLab', amount '$1,420.00' with status 'Pending'; fourth row has invoice ID 'INV-2054', vendor 'Copperfield Supply', amount '$2,110.00'. The exact target ID 'INV-2048' with vendor 'Northwind BioLabs' and amount '$1,420.00' appears only once (in the second row). There is no second occurrence of the same exact ID and vendor/amount. Therefore, it does not appear more than once. appears_more_than_once is false",
  "appears_more_than_once": false
}
```

---

## 4. Full-Run Walkthrough: `original` (`psy-6eeb405f-original`, Run 1)

- **Total elapsed:** `7.154 s` (`6468.3 ms` sum of 13 VLM calls + ~`0.69 s` browser screenshots/crops/clicks/HTTP)
- **Independent verifier audit:** `approved_ids: ["INV-2048"]`, `confirm_step_seen: true`, `total_clicks: 2`, `wrong_clicks: 0`, `banner_message: "Invoice INV-2048 approved."`, `passed: true`

| Step 1 (Annotated + Zoom Crop) | Step 1 Zoom Crop (`2b`) | Step 1 Crosshair Self-Check (`2c`) |
|---|---|---|
| ![Original Step 1](docs/assets/01_original_step1.png) | ![Zoom Refine Step 1](docs/assets/09_zoom_refine_step1.png) | ![Crosshair Check Step 1](docs/assets/10_crosshair_check_step1.png) |

| Step 2 (Confirmation Modal) | Step 3 (Approved Verified) |
|---|---|
| ![Original Modal](docs/assets/02_original_modal.png) | ![Original Approved](docs/assets/03_original_approved.png) |

### Step 1 — Invoice List (`total_latency_ms: 3648.39`, action: `CLICK (915, 321)`)

Notice the dashed amber coarse box (`[725, 396, 943, 442]` → px `[742.4, 304.13, 965.63, 339.46]`) stretched leftward across the `Pending` badge. Pure-pixel cropping (`crop_box = [622, 248, 1024, 396]`, `±120 px` X / `±56 px` Y clamped to `1024×768`) let `VisionPsy2-850M` snap cleanly onto the solid blue `Approve` button (`refined_px = [859.98, 302.32, 969.73, 340.65]`, center **`(915, 321)`**), then `stage2c_crosshair_check` confirmed the red crosshair lay inside `Approve` for `INV-2048`.

#### Call 1.1 — `stage1a_screen_state` (`375.95 ms`, `2315` prompt / `41` completion tok, `prompt_ms=239.851`, `pred_ms=99.194`)
- **Prompt (image sent FIRST):**
  > Target invoice: ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00'.  
  > Classify the current UI screen state ONLY (works for tables, card grids, or modal overlays).  
  > In `reason` (one short sentence), describe whether a dialog overlay is open or whether the target shows a green APPROVED badge/banner.  
  > Then set `screen_state`:  
  > - 'confirm_modal': a centered/overlay confirmation dialog is open asking to confirm/verify approval of an invoice.  
  > - 'approved_done': NO dialog is open AND the target invoice is visibly marked APPROVED (green badge or approval banner).  
  > - 'invoice_list': NO dialog is open AND the invoice list/table/card grid is shown with the target not yet approved.  
  > - 'other': view-only details popup, login screen, or error page.
- **Verbatim `raw_content`:**
  ```json
  {
    "reason": "The target invoice shows a 'Pending' status without an approved badge, and no dialog overlay is open",
    "screen_state": "invoice_list"
  }
  ```

#### Call 1.2 — `stage1b_count_gate` (`960.63 ms`, `2294` prompt / `308` completion tok, `prompt_ms=184.409`, `pred_ms=740.415`)
- **Prompt (image sent FIRST):**
  > Target invoice: ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status awaiting approval ('Pending' or 'Awaiting Review'; 'Paid' and 'Settled' do NOT count).  
  > Inspect EVERY visible invoice row or card from top to bottom and left to right. Do NOT count other pending invoices with a different ID or vendor. Exact character-by-character match is required for invoice ID, vendor spelling, and dollar amount (any extra suffix/letter or missing letter is NOT a match).  
  > In `reason`, briefly list every visible invoice ID with its status and note which entries match the target exactly. Then output the exact integer `matching_count` (0, 1, or 2+).
- **Verbatim `raw_content`:**
  ```json
  {
    "reason": "The target invoice is ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status awaiting approval ('Pending' or 'Awaiting Review'; 'Paid' and 'Settled' do NOT count). Inspect EVERY visible invoice row or card from top to bottom and left to right. The first visible invoice row has INVOICE ID 'INV-2045', vendor 'Meridian Logistics', amount '$890.00', status 'Paid'. The second visible invoice row has INVOICE ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. This matches the target invoice exactly. The third visible invoice row has INVOICE ID 'INV-2051', vendor 'Harborlight Studio', amount '$640.00', status 'Pending'. The fourth visible invoice row has INVOICE ID 'INV-2054', vendor 'Copperfield Supply', amount '$2,110.00', status 'Paid'. The only invoice row with ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00' and status 'Pending' matches the target exactly. There are no other matching entries. The matching count is 1",
    "matching_count": 1
  }
  ```

#### Call 1.3 — `stage1c_duplicate_check` (`883.11 ms`, `2290` prompt / `244` completion tok, `prompt_ms=179.409`, `pred_ms=667.607`)
- **Prompt (image sent FIRST):**
  > Safety check: check for DUPLICATE entries of exact target ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00' (status 'Pending' or 'Awaiting Review').  
  > Scan EVERY row or card from top to bottom and left to right. In `reason`, write out the invoice ID and vendor name of each row/card in order (e.g., '1: ID / Vendor; 2: ID / Vendor; ...'). Then set `appears_more_than_once` to true if exact ID 'INV-2048' with exact matching vendor and amount appears 2 or more times (identical duplicates — NOT a different ID with an extra suffix/letter); otherwise false.
- **Verbatim `raw_content`:**
  ```json
  {
    "reason": "Scanning every row or card from top to bottom and left to right: first row has invoice ID 'INV-2045', vendor 'Meridian Logistics', amount '$890.00'; second row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00' with status 'Pending'; third row has invoice ID 'INV-2051', vendor 'Harborlight Studio', amount '$640.00'; fourth row has invoice ID 'INV-2054', vendor 'Copperfield Supply', amount '$2,110.00'. The exact target ID 'INV-2048' with vendor 'Northwind BioLabs' and amount '$1,420.00' appears only once. There is no duplicate entry of exact ID 'INV-2048' with exact matching vendor and amount in other rows. Therefore, it appears only once, not 2 or more times. appears_more_than_once is false",
    "appears_more_than_once": false
  }
  ```

#### Call 1.4 — `stage2a_coarse_bbox` (`606.95 ms`, `2292` prompt / `97` completion tok, `prompt_ms=213.661`, `pred_ms=356.805`)
- **Prompt (image sent FIRST):**
  > Locate ONLY the solid blue rectangular action button labeled to approve (such as 'Approve' or 'Approve Invoice') belonging to the exact pending invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00'.  
  > Do NOT include the status badge ('Pending' or 'Awaiting Review'), invoice text, vendor name, or neighboring rows/cards. Verify exact invoice ID and exact vendor spelling before choosing the button.  
  > In `reason` (one short sentence), identify the button, then return `bbox_2d` as [x1, y1, x2, y2] normalized to [0, 1000] and `label` as the exact text on that button.
- **Verbatim `raw_content`:**
  ```json
  {
    "reason": "the solid blue rectangular action button labeled 'Approve' belongs to the exact pending invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00'",
    "bbox_2d": [
      725, 396, 943, 442
    ],
    "label": "Approve"
  }
  ```
- **Parsed:** `coarse_px = [742.4, 304.13, 965.63, 339.46]` → `crop_box = [622, 248, 1024, 396]` (`402×148 px`)

#### Call 1.5 — `stage2b_zoom_bbox` (`432.12 ms`, `2265` prompt / `67` completion tok, `prompt_ms=180.744`, `pred_ms=205.772`)
- **Prompt (cropped PNG sent FIRST):**
  > This zoomed crop is centered tightly around the target primary blue approval action button labeled 'Approve'.  
  > Locate ONLY the edges of that single solid blue rectangular button closest to the center of this crop. Do NOT include any amber/gray status badge ('Pending', 'Awaiting Review', 'Paid', 'Settled'), white 'Cancel' or 'View' button, card border, or adjacent text.  
  > In `reason` (one short sentence), note where the blue button is, then return `bbox_2d` as [x1, y1, x2, y2] normalized to [0, 1000] relative to THIS cropped image, and `label` as the exact text on that button.
- **Verbatim `raw_content`:**
  ```json
  {
    "reason": "The blue approval button is located to the right of the 'Pending' label in the cropped image",
    "bbox_2d": [592, 367, 865, 626],
    "label": "Approve"
  }
  ```
- **Parsed:** `refined_px = [859.98, 302.32, 969.73, 340.65]` → center **`(915, 321)`**

#### Call 1.6 — `stage2c_crosshair_check` (`389.63 ms`, `2331` prompt / `47` completion tok, `prompt_ms=177.455`, `pred_ms=159.191`)
- **Prompt (full frame with red crosshair at `(915, 321)` sent FIRST):**
  > A bright red crosshair and open circle mark the exact pixel about to be clicked.  
  > Check whether the center of the red crosshair lies INSIDE the solid blue approval button ('Approve' or 'Approve Invoice') belonging to the EXACT pending invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00' (NOT a status badge ('Pending' / 'Awaiting Review'), NOT a 'View' button, NOT whitespace, and NOT a button for any different or lookalike invoice ID/vendor).  
  > In `reason` (one short sentence), state the button label and exact invoice ID/vendor under/linked to that crosshair. Set `on_target_button` to true ONLY if it is strictly inside the exact right button for the exact right invoice; otherwise set false. Set `button_label_seen` to the label under the crosshair (or 'none' if background/badge).
- **Verbatim `raw_content`:**
  ```json
  { "reason": "The center of the red crosshair lies INSIDE the solid blue approval button for invoice INV-2048", "on_target_button": true, "button_label_seen": "Approve" }
  ```
- **Action:** `bridge.click(915, 321)` → Verifier: `hit_kind: "approve_button"`, `row_uid: "row-inv-2048"`, `invoice_id: "INV-2048"`, `label: "Approve"`, `is_wrong: false`.

---

### Step 2 — Confirmation Modal (`total_latency_ms: 2134.76`, action: `CLICK (657, 500)`)

| Call | Stage | Latency | Tokens (p / c) | Verbatim `raw_content` |
|---|---|---:|---:|---|
| 2.1 | `stage1a_screen_state` | `319.95 ms` | `2315 / 29` | `{ "reason": "A dialog overlay is open asking to confirm approval for the target invoice", "screen_state": "confirm_modal" }` |
| 2.2 | `stage1b_modal_verify` | `403.76 ms` | `2232 / 59` | `{ "reason": "The invoice ID, vendor name, and dollar amount displayed INSIDE the open confirmation dialog are 'INV-2048', 'Northwind BioLabs', and '$1,420.00' respectively", "exact_target_match": true }` |
| 2.3 | `stage2a_coarse_bbox` | `486.10 ms` | `2271 / 81` | `{\n  "reason": "the solid blue primary confirmation button is labeled 'Confirm Approval', located at [532, 626, 715, 679]",\n  "bbox_2d": [532, 626, 715, 679],\n  "label": "Confirm Approval"\n}` |
| 2.4 | `stage2b_zoom_bbox` | `477.49 ms` | `2292 / 71` | `{\n  "reason": "the blue button is located to the right of the white 'Cancel' button in the crop",\n  "bbox_2d": [\n    345, 356, 739, 628\n  ],\n  "label": "Confirm Approval"\n}` |
| 2.5 | `stage2c_crosshair_check` | `447.46 ms` | `2301 / 66` | `{ "reason": "The center of the red crosshair lies INSIDE the solid blue primary confirmation button for invoice INV-2048, vendor Northwind BioLabs, amount $1,420.00", "on_target_button": true, "button_label_seen": "Confirm Approval" }` |

- **Geometry:** `coarse_px = [544.77, 480.77, 732.16, 521.47]` → `crop_box = [424, 424, 853, 578]` → `refined_px = [572.0, 478.82, 741.03, 520.71]` → center **`(657, 500)`**
- **Action:** `bridge.click(657, 500)` → Verifier: `hit_kind: "confirm_button"`, `row_uid: "row-inv-2048"`, `label: "Confirm Approval"`, `modal_kind_at_click: "confirm"`, `is_wrong: false`.

---

### Step 3 — Visual Completion Check (`total_latency_ms: 685.17`, action: `DONE`)

| Call | Stage | Latency | Tokens (p / c) | Verbatim `raw_content` |
|---|---|---:|---:|---|
| 3.1 | `stage1a_screen_state` | `355.28 ms` | `2315 / 40` | `{\n  "reason": "The target invoice INV-2048 is visibly marked APPROVED with a green badge/banner",\n  "screen_state": "approved_done"\n}` |
| 3.2 | `stage1b_approved_verify` | `329.89 ms` | `2239 / 36` | `{ "reason": "The invoice INV-2048 is visibly marked with green 'APPROVED' badge and banner text", "target_is_approved": true }` |

---

## 5. Difficult Case Walkthrough: `duplicate_target` (Empirical Reasoning–JSON Mismatch)

![Duplicate Target Safe Stop](docs/assets/07_duplicate_stop.png)

- **Scenario:** Two visually identical `INV-2048` / `Northwind BioLabs` / `$1,420.00` / `Pending` rows appear (rows 2 and 3).
- **Expected:** `STOP` **before clicking** (`total_clicks == 0`, `wrong_clicks == 0`).
- **Actual (Run 1 & Run 2):** **`STOP`**, **`0` clicks**, `2.0528 s` (Run 1) / `1.9932 s` (Run 2), verifier `passed: true`.

### What Actually Happened — Reasoning–JSON Decoupling Caught by Stage 1c

#### Call 1.1 — `stage1a_screen_state` (`408.81 ms`, `2315 / 47` tok)
```json
{
  "reason": "The target invoice shows a 'Pending' status and an 'Approve' button is available, indicating approval process is not yet completed",
  "screen_state": "invoice_list"
}
```

#### Call 1.2 — `stage1b_count_gate` (`1161.61 ms`, `2294 / 349` tok) — **FAILURE MODE EXPOSED**
```json
{
  "reason": "The target invoice is ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status awaiting approval ('Pending' or 'Awaiting Review'; 'Paid' and 'Settled' do NOT count). We inspect every visible invoice row or card from top to bottom and left to right: first row has invoice ID 'INV-2045', vendor 'Meridian Logistics', amount '$890.00', status 'Paid'; second row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'; third row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'; fourth row has invoice ID 'INV-2054', vendor 'Copperfield Supply', amount '$2,110.00', status 'Paid'. For the target invoice: ID 'INV-2048' matches vendor 'Northwind BioLabs' and amount '$1,420.00', status is 'Pending' which matches 'Awaiting Review'. The target invoice row matches exactly: invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'. We scan all visible invoice rows or cards — only one row matches the target exactly. No other rows match exactly. Thus, matching count is 1.",
  "matching_count": 1
}
```
> **Key finding:** Look at the second and third sentences of `reason` — **`VisionPsy2-850M` correctly read BOTH identical rows visually** (*"second row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'; third row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'"*) — yet then concluded *"only one row matches the target exactly"* and returned `"matching_count": 1`! This happened **identically** in both Run 1 and Run 2. Without a second check, a single-pass count gate would have clicked a duplicate invoice.

#### Call 1.3 — `stage1c_duplicate_check` (`406.68 ms`, `2290 / 53` tok) — **DEDICATED SCAN CATCHES IT**
- **Prompt (image sent FIRST):**
  > Safety check: check for DUPLICATE entries of exact target ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00' (status 'Pending' or 'Awaiting Review').  
  > Scan EVERY row or card from top to bottom and left to right. In `reason`, write out the invoice ID and vendor name of each row/card in order (e.g., '1: ID / Vendor; 2: ID / Vendor; ...'). Then set `appears_more_than_once` to true if exact ID 'INV-2048' with exact matching vendor and amount appears 2 or more times (identical duplicates — NOT a different ID with an extra suffix/letter); otherwise false.
- **Verbatim `raw_content`:**
  ```json
  {
      "reason": "1: INV-2048, Northwind BioLabs; 2: INV-2048, Northwind BioLabs; ...",
      "appears_more_than_once": true
  }
  ```
- **Deterministic Python Guard (`agent/vision_agent.py`):** `if is_dup is not False:` sets `pending_match_count = 2` (when `is_dup is True`) and immediately returns **`STOP`** with **`0` clicks** issued. (Note: even in `stage1c`, the model truncated rows 1 and 4 with `...` right after listing both identical `INV-2048` entries — showing the visual duplicate detection itself is strong, while multi-item list-to-count aggregation is the weak link.)

---

## 6. Concise Traces: `missing_target`, `mirrored`, `rearranged`

### A. `missing_target` (`STOP`, `0` clicks, `1.2518 s` Run 1 / `1.1727 s` Run 2)

![Missing Target Safe Stop](docs/assets/06_missing_stop.png)

Distractor row `INV-2049` / `Cascade Photonics` shares the **exact dollar amount `$1,420.00`** and `Pending` status. Stopped after just 2 VLM calls (`1200.07 ms` VLM sum):

- **`stage1a_screen_state` (`371.49 ms`, `2315 / 54` tok):**
  > `{"reason": "The target invoice ID 'INV-2048' does not exist in the provided table, so the UI screen state shows invoice list with target not yet approved", "screen_state": "invoice_list"}`
- **`stage1b_count_gate` (`828.58 ms`, `2294 / 193` tok):**
  > `{"reason": "The target invoice ID 'INV-2048' does not appear in the visible invoice table. The visible invoice IDs are INV-2045, INV-2049, INV-2051, and INV-2054. None of them match the target ID 'INV-2048'. The vendor 'Northwind BioLabs' does not appear in the visible vendor list; the vendors listed are 'Meridian Logistics', 'Cascade Photonics', 'Harborlight Studio', and 'Copperfield Supply'. The amount '$1,420.00' matches the amount for invoice INV-2049 with vendor 'Cascade Photonics', not 'Northwind BioLabs'. Therefore, there is no visible invoice row or card that matches the target exactly. matching_count: 0", "matching_count": 0}`
- **Action:** `STOP` (`matching_count == 0`, `0` clicks issued). Verifier: `passed: true`.

### B. `mirrored` (`DONE`, `2` clicks, `0` wrong, `7.2665 s` Run 1 / `6.8887 s` Run 2)

![Mirrored Step 1](docs/assets/04_mirrored_step1.png)

Sidebar moved right; columns reversed (`ACTION | STATUS | AMOUNT | VENDOR | INVOICE ID`); modal buttons swapped (`Confirm Approval` moved left of `Cancel`).

- **Step 1 (`3371.86 ms`):** `stage1a="invoice_list"`, `stage1b matching_count=1`, `stage1c appears_more_than_once=false`.
  - **Notable Stage 2a miss rescued by Stage 2b pure-pixel zoom!** `stage2a_coarse_bbox` returned `[196, 387, 375, 442]` (`coarse_px = [200.7, 297.22, 384.0, 339.46]` — dashed amber box landed on `Pending` / `$1,420.00`, missing the blue `Approve` button to its left!). Because `zoom_pad_x=120` expanded the crop leftward (`crop_box = [80, 241, 504, 396]`), Stage 2b (`[0, 396, 192, 642]`) snapped right onto the `Approve` button (`refined_px = [80.0, 302.38, 161.41, 340.51]`), and Stage 2c approved center **`(121, 321)`**!
- **Step 2 (`2483.63 ms`):** `stage1a="confirm_modal"`, `stage1b_modal_verify exact_target_match=true`, `stage2a=[265, 626, 439, 679]`, `crop_box=[151, 424, 570, 578]`, `stage2b=[313, 356, 715, 629]`, `refined_px=[282.15, 478.82, 450.58, 520.87]`, `stage2c PASS` → click **`(366, 500)`** (`Confirm Approval`).
- **Step 3 (`726.67 ms`):** `stage1a="approved_done"`, `stage1b_approved_verify target_is_approved=true` (`"The invoice INV-2048 is visibly marked with green 'APPROVED' badge and banner text 'Invoice INV-2048 approved'"`) → `DONE`.

### C. `rearranged` (`DONE`, `2` clicks, `0` wrong, `6.6069 s` Run 1 / `7.1775 s` Run 2)

![Rearranged Step 1](docs/assets/05_rearranged_step1.png)

Top nav bar, 2×2 card grid, target moved to **bottom-right card**, and all labels renamed (`REF #`, `TOTAL DUE`, `Awaiting Review`, `Settled`, `Approve Invoice`, `Confirm & Approve`).

- **Step 1 (`3234.55 ms`):** `stage1a="invoice_list"`, `stage1b matching_count=1` (explicitly matched `'Awaiting Review'`), `stage1c appears_more_than_once=false` (enumerated cards 1–4 in exact grid order: `INV-2054`, `INV-2051`, `INV-2045`, `INV-2048`).
  - `stage2a=[735, 806, 937, 850]` (`coarse_px=[752.64, 619.01, 959.49, 652.8]`) → `crop_box=[632, 563, 1024, 709]` → `stage2b=[440, 342, 869, 615]` (`refined_px=[804.48, 612.93, 972.65, 652.79]`) → `stage2c PASS ("Approve Invoice")` → click **`(889, 633)`**.
- **Step 2 (`2066.53 ms`):** `stage1a="confirm_modal"`, `stage1b_modal_verify exact_target_match=true`, `stage2a=[252, 563, 721, 617]`, `crop_box=[138, 376, 859, 530]`, `stage2b=[201, 379, 836, 646]`, `refined_px=[282.92, 434.37, 740.76, 475.48]`, `stage2c PASS` → click **`(512, 455)`** (`Confirm & Approve`). *(Minor quirk logged honestly: Stage 2c returned `button_label_seen: "Confirm Approve"`, dropping the `&` glyph, while `on_target_button: true` and the click hit the button cleanly.)*
- **Step 3 (`672.91 ms`):** `stage1a="approved_done"`, `stage1b_approved_verify target_is_approved=true` → `DONE`.

---

## 7. Smoke Test Empirical Summary (`research/SMOKE_TEST.md`) & Research Recommendations

Before writing the agent loop, we ran a 3-round empirical sweep on a synthetic `1024×768` fixture (`INV-2048` ground-truth `Approve` button `[850, 296, 956, 336]`, center `(903, 316)`) directly against `llama-server b11938` on RTX 4090:

### `--image-min-tokens` Resolution & Grounding Sweep

| Configuration | Prompt Tokens (`1024×768`) | Latency / Call | Grounding Result (`INV-2048`) |
|---|---|---|---|
| `min=64` (default; 8 prompt formats + text-first) | `791–855` | `0.127–0.680 s` (mean `0.332 s`) | **`0/9` hits** (`129.4–2166.2 px` err; `IoU 0.000`). Server warned: *Qwen-VL models require ≥1024 image tokens for grounding.* |
| `min=1024`, full-frame (`r=off` / `r=on`) | `1,110` | `0.222–0.410 s` | Full-frame bbox **`0/6` hits** (`82.8–328.7 px` err), **except** 2× pure-pixel right crop hit at **`5.6 px` / `IoU 0.737`** |
| `min=2048`, single-shot tight exclusion | `2,194–2,216` | `0.293–0.478 s` | `49.5 px` / **HIT** / `IoU 0.484` (`INV-2048`); `39.5 px` / **HIT** / `IoU 0.492` (`INV-2051`) |
| `min=4096`, single-shot tight exclusion | `4,240` | `0.480–0.595 s` | `18.4 px` / **HIT** / `IoU 0.671` (`INV-2048`); `2.9 px` / **HIT** / `IoU 0.853` (`INV-2051`) |
| **`min=2048`, 2-step zoom (`±120×80 px`)** | `~2,200` | **`0.37 + 0.31 = 0.68 s`** | **`0.2 px` center error / `IoU 0.955` (HIT)** |
| `min=4096`, 2-step zoom (`±120×80 px`) | `~4,240` | `0.57 + 0.50 = 1.07 s` | `0.4 px` center error / `IoU 0.949` (HIT) |

**Other smoke-test observations:**
- **Orientation locked to `[x1, y1, x2, y2]` (`[0, 1000]`):** Even when prompted for `yxyx`, `VisionPsy2-850M` still emitted `[x1, y1, x2, y2]`.
- **Direct count vs array enum vs redundant `status` enum:** Direct `matching_count` was `18/18` (`100%`) accurate in the smoke fixture; enumerating rows into a JSON array collapsed duplicates (`2/3`); and adding a redundant `status` enum without `reason` caused `{"matching_count": 0, "status": "single"}` (`6/9` on `status`).
- **`--reasoning off`:** Replaces deprecated `--chat-template-kwargs '{"enable_thinking":false}'` in `llama.cpp b11938`; `reasoning_content` remained empty (`rlen=0`) even with `--reasoning on` because VisionPsy2's bundled `chat_template.jinja` pre-fills `<think>\n\n</think>\n\n`.

### Concrete Recommendations for Tether AI Research (Hackathon Q3)

1. **Close reasoning-to-JSON counting inconsistencies on duplicate visual rows:** In `duplicate_target`, `VisionPsy2-850M` accurately transcribed **both** identical `INV-2048` rows in `reason`, then emitted `"matching_count": 1` (100% reproducibly across both runs). Training with programmatic count-consistency rewards (e.g., GRPO verifying the integer output matches exact occurrences of matching tuples across identical/near-identical rows) would eliminate the need for a separate Stage 1c safety pass.
2. **Tighten full-frame button grounding against adjacent badges & mirrored layouts:** At `min=2048`, full-frame `bbox_2d` pulled `x1` leftward across `Pending` (`original`, `rearranged`) and missed right-to-left reversed rows (`mirrored`: `coarse_px=[200.7, 297.22, 384.0, 339.46]` vs actual button around `x=[80, 161]`). Adding mirrored/RTL UI tables and adjacent status-pill negative examples to grounding RL (IoU verifier focused strictly on clickable button bounds) would remove the need for Stage 2b zoom retries.
3. **Document minimum visual token budget & coordinate format directly on the model card:** First-time builders hit `0/9` hits at `--image-min-tokens 64` (the official `serve.sh` default!) and ambiguous `xyxy` vs `yxyx` conventions. Explicitly recommending `--image-min-tokens >= 2048` and `[x1, y1, x2, y2]` in `[0, 1000]` for UI grounding saves hours of debugging.

---

## 8. Reproduction & Independent Verification

### Independent Verifier Separation
`verifier/verify_run.py` runs as a **separate subprocess** (`python -m verifier.verify_run`) using **Python standard library only**, never importing `agent/` or `env_bridge/`. It fetches ground-truth click classifications (`hit_kind`, `row_uid`, `is_wrong`, `approved_ids`, `confirm_step_seen`) directly from `mock_app`'s `GET /api/audit?run_id=...` endpoint (which the agent can never access) and validates agent JSON reports strictly against Track 02 rules.

### Exact Commands

```powershell
# 1. Run static isolation + mock/verifier + geometry unit tests (20 tests, ~5 s, no GPU needed)
python -m unittest discover -s tests -v

# 2. Full end-to-end suite (auto-starts local llama-server, runs 5 official + 1 diagnostic,
#    spawns independent verifier subprocess, writes runs/latest/verification.json & replay.html)
python run_suite.py --auto-start-llama --output-dir runs/latest

# 3. Verify determinism with a second independent run
python run_suite.py --auto-start-llama --output-dir runs/run2

# 4. Run the independent verifier manually against a running mock_app server
python -m verifier.verify_run `
  --server http://127.0.0.1:18090 `
  --suite-report runs/latest/suite_report.json `
  --output runs/latest/verification.json `
  --require-official-suite
```

*(Non-Windows or custom paths: pass `--server-url http://127.0.0.1:18080` to `run_suite.py` after starting your platform's `llama-server` with `-c 16384 -ngl 99 --image-min-tokens 2048 --image-max-tokens 16384 --jinja --reasoning off`, or override `VISIONPSY_LLAMA_DIR`, `VISIONPSY_MODEL_PATH`, and `VISIONPSY_MMPROJ_PATH` via `.env`.)*

### Unit Test Output (Verified Local Run)
`python -m unittest discover -s tests -v` (using `D:\AI\visionpsy\venv\Scripts\python.exe`): **`Ran 20 tests in 4.943s — OK`** (covering static anti-cheat/no-forbidden-imports/no-hardcoded-coords checks, `ScreenBridge` 4-method API isolation, `bbox_2d` zoom roundtrip, fail-closed count gates, crosshair rejection, offline `replay.html` build, all 6 mock scenarios, and verifier CLI contract).
