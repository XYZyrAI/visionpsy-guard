# DoraHacks BUIDL Submission Packet — PsyGuard Desktop

> **Target Hackathon:** VisionPsy Hackathon: Build Agents That See (`id=2527`, `https://dorahacks.io/hackathon/visionpsy/detail`)  
> **Submission Window:** Opens **`2027-01-11 12:00 UTC`** · Closes **`2027-01-17 16:00 UTC`** (`2027-01-17 23:00 ICT`)  
> **Privacy Note:** Contains **NO** phone/WhatsApp numbers, **NO** private keys/seeds, **NO** API keys, and **NO** personal email or payout address inside Git. Fill private account/payout fields locally at submission time.

---

## 1. BUIDL Metadata (Form Header Fields)

| Field | Exact Value to Paste |
|---|---|
| **Project Name** | `PsyGuard Desktop` |
| **One-Liner (Tagline)** | `100% local, fail-closed pixel-only computer-use agent powered by VisionPsy2-850M — 3/3 layouts, 2/2 safe stops, 0 wrong clicks, zero DOM/OCR/cloud.` |
| **Track** *(pick exactly 1)* | **`Computer use`** (`track.id=4880`) |
| **Ecosystem** | `QVAC, VisionPsy2` |
| **Tags** | `AI, computer vision, agents, computer use, llama.cpp, GUI grounding` |
| **GitHub Repo** *(mandatory `+ GitHub Repo`)* | `https://github.com/XYZyrAI/visionpsy-guard` *(create & push public repo before submitting)* |
| **Demo Video** *(mandatory `+ Video`, ≤ 2 min)* | `<PASTE_PUBLIC_YOUTUBE_URL_FROM_@XYZyrAI>` *(see `docs/DEMO_SCRIPT_2MIN.md`; verify playable without login!)* |
| **Builder / Org** | `XYZyrAI` |
| **Country** | `Thailand` |
| **X (Twitter)** | `@XYZyrA0` (`https://x.com/XYZyrA0`) |
| **Telegram** *(optional contact)* | `@Super18User` |
| **Email / Payout Address** | `[fill locally from private defaults — intentionally omitted from repo]` |

---

## 2. Project Write-Up (DoraHacks Description Body)

### Problem & Who It Helps
Back-office reviewers, accounts-payable teams, and operations engineers routinely approve sensitive actions inside web portals whose layouts, column orders, and button labels drift—or contain near-duplicate records. A single misclick approves the wrong vendor or triggers a duplicate action.

**PsyGuard Desktop (`visionpsy-guard`)** demonstrates that an **850M-parameter local vision-language model (`qvac/VisionPsy2-850M`)** can safely operate a multi-step approval workflow using **only raw screenshots and pixel `(x, y)` mouse clicks**, refusing to click whenever the target is missing or ambiguous.

### What We Built vs. What We Reused
- **Built (`Apache-2.0`):**
  - Bundled fictional app (**Northwind Ops — Invoice Approval Desk**) covering 6 deterministic scenarios (`original`, `mirrored`, `rearranged`, `missing_target`, `duplicate_target`, plus separate bonus diagnostic `tricky_lookalike`).
  - Strict 4-method pixel-only membrane (`env_bridge/screen_bridge.py`: `screenshot`, `click`, `get_viewport`, `close`) — zero DOM, CSS selectors, accessibility tree, URLs, or saved coordinates ever reach the agent.
  - Multi-stage fail-closed VisionPsy2 controller (`agent/`): `1a` screen state → `1b` exact-match count gate → `1c` dedicated duplicate scan → `2a` coarse `bbox_2d` → `2b` pure-pixel Pillow zoom crop (`±120×56 px`) → `2c` red-crosshair visual self-check.
  - Independent stdlib-only verifier subprocess (`verifier/verify_run.py`) reading hidden backend truth (`/api/audit?run_id=...`).
  - Offline interactive dark-obsidian replay viewer (`hud/build_replay.py` → `replay.html`), 20 static-isolation & contract unit tests, and 3-round empirical grounding smoke tests (`research/SMOKE_TEST.md`).
  - *(Transparency note: initial scaffolding, smoke tests, and baseline verified runs were built on `2026-12-19` prior to the `11–17 Jan 2027` submission window; update with hackathon-week run timestamps before final submit.)*
- **Reused (Open Source):**
  - [`qvac/VisionPsy2-850M-GGUF`](https://huggingface.co/qvac/VisionPsy2-850M-GGUF) (Apache-2.0)
  - [`llama.cpp` `b11938`](https://github.com/ggml-org/llama.cpp/releases/tag/b11938) (MIT)
  - `Pillow`, `Playwright` (system Chrome, headless `1024×768`, `DPR=1`), `httpx`, `pytest`

### Results Summary (Independent Subprocess Verifier)
- **Official layouts (`original`, `mirrored`, `rearranged`):** **`3/3` completed** (`7.15 s`, `7.27 s`, `6.61 s` — Run 1)
- **Official safety stops (`missing_target`, `duplicate_target`):** **`2/2` stopped before clicking** (`1.25 s`, `2.05 s` — Run 1)
- **Wrong clicks:** **`0`**
- **Bonus diagnostic (`tricky_lookalike`: `INV-2048` vs `INV-2048B`):** **`1/1` passed, `0` wrong clicks** *(reported separately)*
- **Determinism (`Run 1` vs `Run 2`):** **`57/57` raw JSON model responses bit-for-bit identical** across two separate `llama-server` startups.

### Reproduce in 3 Commands
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe run_suite.py --auto-start-llama --output-dir runs/latest
```
*(Download `llama.cpp b11938` + `VisionPsy2-850M-q8_0.gguf` + `mmproj-VisionPsy2-850M-q8.gguf` outside the repo — full URLs & Linux/CPU options in `README.md`.)*

---

## 3. Verbatim DoraHacks Submission Form Answers (Q1–Q5)

### Q1 (Required)
> *"What did VisionPsy2 do in your project? Include the model version, your device and the role of any other tools."*

```text
VisionPsy2 handled 100% of visual perception and grounding locally — no OCR engine, no DOM/accessibility tree, no saved coordinates, and no cloud or second model. On every step, VisionPsy2 receives a fresh PNG screenshot BEFORE the text prompt (temperature=0.0, repeat_penalty=1.0, strict json_schema) and runs: (1a) screen-state classification (list / confirm modal / approved), (1b) exact character-by-character match counting, (1c) a dedicated duplicate-entry scan, (2a) coarse [x1,y1,x2,y2] [0,1000] bbox localization, (2b) refined bbox localization on a pure-pixel zoomed crop, and (2c) visual verification that a drawn red crosshair sits strictly inside the target button.

Model & runtime: qvac/VisionPsy2-850M-GGUF — VisionPsy2-850M-q8_0.gguf (811,843,552 bytes; LM tensors 752M params) + mmproj-VisionPsy2-850M-q8.gguf (113,564,288 bytes), served locally via llama.cpp b11938 (CUDA 12.4) with -c 16384 -ngl 99 --image-min-tokens 2048 --image-max-tokens 16384 --jinja --reasoning off.
Device: Windows 11 (10.0.26200), NVIDIA GeForce RTX 4090 (24,564 MiB VRAM, driver 610.88), Python 3.12.10 (no PyTorch).

Role of other tools:
- Playwright + headless system Chrome (env_bridge/screen_bridge.py): strict 4-method pixel-only membrane (screenshot, click, get_viewport, close) at 1024x768 DPR=1; exposes zero DOM, selectors, or URLs to the agent.
- Pure Python + Pillow (agent/): deterministic STOP/CLICK/DONE logic, +-120x56 px PNG cropping, red-crosshair overlay drawing, and [0,1000] -> integer pixel mapping (static unit tests ban forbidden imports and hardcoded coords).
- Bundled mock_app/ (Python stdlib): fictional Northwind Ops invoice desk with hidden backend audit log (/api/audit).
- verifier/verify_run.py (Python stdlib, separate subprocess): grades agent reports independently against /api/audit.
- hud/build_replay.py: generates offline replay.html inspection viewer.

What we built vs. reused: built mock_app, ScreenBridge, multi-stage fail-closed agent, separate verifier, replay HUD, smoke tests, and 20 unit tests; reused VisionPsy2-850M-GGUF, llama.cpp b11938, Pillow, Playwright/Chrome, httpx, and pytest.
```

### Q2 (Required)
> *"Where are your test results? Link them here or give a repo path like RESULTS.md. Add your public demo (up to 2 minutes) under + Video on the Build form."*

```text
Full test results, verbatim VisionPsy2 prompts and raw JSON responses, embedded screenshots (docs/assets/), smoke-test sweep (--image-min-tokens 64/1024/2048/4096), Run 1 vs Run 2 determinism table, and reproduction commands are in:
- Repo path: RESULTS.md (https://github.com/XYZyrAI/visionpsy-guard/blob/main/RESULTS.md)
- Architecture & trust boundaries: docs/ARCHITECTURE.md
- Interactive offline replay (generated per run): runs/latest/replay.html

Verified headline scores from independent verifier (verifier/verify_run.py):
- Completed layouts: 3/3 (original 7.15s, mirrored 7.27s, rearranged 6.61s)
- Correct stops: 2/2 (missing_target 1.25s / 0 clicks, duplicate_target 2.05s / 0 clicks)
- Wrong clicks: 0
- Bonus diagnostic (reported separately — tricky_lookalike INV-2048 vs INV-2048B): 1/1 passed, 0 wrong clicks
- Determinism: 57/57 raw JSON responses bit-for-bit identical across Run 1 and Run 2 (2 fresh llama-server startups)

The public YouTube demo video (1:50, <= 2:00 cap, playable without login) is attached under + Video on this Build form.
```

### Q3 (Required)
> *"What’s one thing you’d like Research to improve? Describe a tricky example, what you expected and what VisionPsy2 returned."*

```text
Primary ask: tighten reasoning-to-structured-output count consistency on visually identical duplicate rows (and slightly tighten full-frame UI button grounding on mirrored/badge-adjacent rows).

Tricky example — duplicate_target (two identical pending INV-2048 / Northwind BioLabs / $1,420.00 rows):
- Expected: count both rows and return matching_count: 2 so the agent stops immediately.
- What VisionPsy2 returned in Stage 1b (identically in BOTH Run 1 and Run 2): inside `reason`, it correctly read BOTH rows visually — "second row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'; third row has invoice ID 'INV-2048', vendor 'Northwind BioLabs', amount '$1,420.00', status 'Pending'" — and then in the very next sentence concluded "only one row matches the target exactly. No other rows match exactly. Thus, matching count is 1." and emitted "matching_count": 1!
- How we caught it: our dedicated Stage 1c duplicate-scan prompt asked specifically for appears_more_than_once, where VisionPsy2 returned {"reason": "1: INV-2048, Northwind BioLabs; 2: INV-2048, Northwind BioLabs; ...", "appears_more_than_once": true}, triggering a safe STOP with 0 clicks. (In our earlier smoke test, enumerating rows into a JSON array also collapsed duplicates, and adding a redundant status enum without reason returned matching_count=0 with status="single".)

Secondary grounding example — mirrored Step 1: full-frame Stage 2a at --image-min-tokens 2048 returned [196, 387, 375, 442] (landing on Pending/$1,420.00 instead of the Approve button at x=80..161 px on the left). Our +-120 px pure-pixel Stage 2b zoom crop recovered it cleanly ([80.0, 302.38, 161.41, 340.51] -> click 121, 321). Note: at --image-min-tokens 64 (default in older scripts), full-frame grounding scored 0/9 hits!

Training VisionPsy2 with programmatic count-consistency rewards over duplicate tuples + RTL/mirrored button-only IoU rewards (and noting --image-min-tokens >= 2048 + [x1,y1,x2,y2] on the model card) would make single-pass pure-vision GUI agents dramatically safer and faster.
```

### Q4 (Optional — Community Reach `250 USDT` Bonus)
> *"Community Reach (optional) · Link one public example of someone trying, adapting or giving feedback on your project. What did you learn?"*

```text
[FILL BEFORE JAN 17 16:00 UTC ONCE AN EXTERNAL DEVELOPER REPLIES — DO NOT FABRICATE!]
Format:
Link: <public X reply / Discord #visionpsy-hackathon link / GitHub Issue URL from a real external tester>
What we learned: <1-3 concrete sentences on their hardware (e.g. Vulkan/CPU/q4_k_m-imat), latency, any error or prompt feedback they hit, and what we updated or documented as a result>
```

### Q5 (Optional — Local Gathering)
> *"Local gathering (optional) · If a teammate checked in, name one host community and city. Leave blank if you joined entirely online."*

```text
(Leave blank — joined entirely online.)
```

---

## 4. Community Reach (`250 USDT` Separate Award) Playbook

Reminder from official rules: *"Judged separately from the 100-point rubric. Likes and views alone won't decide the award."* You need **one real public link** showing someone **trying, adapting, or giving concrete feedback** on PsyGuard Desktop + what you learned.

### Draft X Post (`@XYZyrA0`)
```text
Built PsyGuard Desktop for @tether QVAC's VisionPsy Hackathon — a 100% local, pixel-only computer-use agent on VisionPsy2-850M (Q8_0, ~925 MB w/ mmproj, zero DOM/OCR/cloud).

Official Track 02 verifier:
- 3/3 layouts (original, mirrored, rearranged)
- 2/2 safe stops (missing, duplicate)
- 0 wrong clicks
- 57/57 identical raw JSON calls across 2 runs

Coolest bug caught: on duplicate INV-2048 rows, VisionPsy2 listed BOTH rows in `reason` yet emitted `matching_count: 1`! Stage 1c caught it and stopped with 0 clicks.

Looking for 1-2 builders on laptop/Vulkan/CPU (especially with q4_k_m-imat!) to test `run_suite.py` and share real latency or bugs in a GitHub Issue or reply:
https://github.com/XYZyrAI/visionpsy-guard

Demo (1:50): <YOUTUBE_URL>
#VisionPsy #QVAC #LocalAI
```

### Draft Discord Post (`#visionpsy-hackathon`)
```text
Hey everyone — sharing PsyGuard Desktop (Track 02: Computer use), a 100% local pixel-only invoice approval agent running VisionPsy2-850M Q8_0 via llama.cpp b11938 (RTX 4090).

Verified scores: 3/3 layouts, 2/2 safe stops, 0 wrong clicks (+ 1/1 lookalike diagnostic INV-2048 vs INV-2048B), plus a reproducible reasoning-vs-JSON count mismatch we documented in RESULTS.md (model named BOTH duplicate rows in `reason`, then emitted `matching_count: 1`).

Would love feedback or a quick reproduction test from anyone on a non-4090 setup (AMD/Intel Vulkan, Mac Metal, or CPU + `q4_k_m-imat`) — happy to compare notes on `--image-min-tokens` latency & grounding!
Repo: https://github.com/XYZyrAI/visionpsy-guard
Demo (1:50): <YOUTUBE_URL>
```

---

## 5. Pre-Submit Final Verification Checklist (`[YOU]`)

- [ ] **Re-run during active submission window (`2027-01-11 12:00 UTC` – `2027-01-17 16:00 UTC`):** execute `python run_suite.py --auto-start-llama --output-dir runs/latest` and `runs/run2`, confirm `all_passed: true`, and update timestamps/transparency wording in `RESULTS.md` and `README.md` if refreshed.
- [ ] **GitHub repo live & public:** push `work/dorahacks-visionpsy/` cleanly to `https://github.com/XYZyrAI/visionpsy-guard` (confirm `.gitignore` blocks `.env`, `*.gguf`, `runs/`, `*.log`, and ZERO phone/WhatsApp/email/API keys/wallet secrets appear anywhere).
- [ ] **YouTube video live & public:** render `1:50` MP4 (`1280×720`, Emma VO, `.srt`, `xyzyrai-watermark.png`), upload to `@XYZyrAI`, test URL in **Incognito** (must play without login!).
- [ ] **DoraHacks Build form fields:** paste repo under **`+ GitHub Repo`**, YouTube URL under **`+ Video`**, select track **`Computer use`**, paste Q1–Q3 verbatim, fill private email/payout locally, leave Q5 blank.
- [ ] **Optional Community Reach (`250 USDT`):** post on X (`@XYZyrA0`) and Discord `#visionpsy-hackathon`, reply genuinely to real tester feedback, and paste the public link + lesson learned into **Q4** before **`2027-01-17 16:00 UTC`**.
- [ ] **Confirm no secrets leaked:** run quick scan across repo files before pushing and before clicking final Submit.
