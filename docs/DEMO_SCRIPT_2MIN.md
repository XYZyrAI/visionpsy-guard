# Demo Video Script — PsyGuard Desktop (`1:50` / 110 Seconds)

> **Hard Cap:** DoraHacks VisionPsy Hackathon requires **≤ 2:00 (120 s)**, public **YouTube** link playable without login, pasted under **`+ Video`** beside **`+ GitHub Repo`**.  
> **Target Runtime:** **`1:50` (110 s)** — 10-second safety margin under the hard cap.  
> **Voiceover Spec (`xyzyrai-brand`):** **Emma (`en-US-EmmaMultilingualNeural`)** · **~275 spoken words (~150 wpm)** · crisp, calm, confident technical pacing.  
> **Video Spec:** `1280×720` MP4 · matching `.srt` subtitles · `xyzyrai-watermark.png` (`150×150`) pinned bottom-right corner (`Entire video` mode).  
> **Channel:** `@XYZyrAI` (`https://www.youtube.com/@XYZyrAI`)

---

## 1. Timestamped Shot List & Voiceover Script

| Time | Duration | On-Screen Visual / Asset Cue | Overlay Callout | Voiceover (Emma — `en-US-EmmaMultilingualNeural`) |
|---|---:|---|---|---|
| **`0:00–0:10`** | `10 s` | Dark obsidian title slate flashing quick montage: `assets/01_original_step1.png` → `assets/04_mirrored_step1.png` → `assets/07_duplicate_stop.png` | **`PsyGuard Desktop · 100% Local VisionPsy2-850M`** · Badges: `3/3 Layouts · 2/2 Stops · 0 Wrong Clicks` | *"Meet PsyGuard Desktop — a hundred-percent local, pixel-only computer-use agent powered by VisionPsy2-850M. Zero DOM, zero OCR, zero cloud models, and zero wrong clicks."* |
| **`0:10–0:22`** | `12 s` | Quick diagram/card of 3 zones (`ScreenBridge` 4 methods → `VisionPsy2-850M` → separate `verify_run.py` subprocess) over faint UI background | **`Strict Pixel-Only Membrane`** · `screenshot() · click(x,y) · get_viewport() · close()` | *"It approves invoices inside a fictional Northwind Ops desk using only fresh screenshots and pixel clicks. An independent Python verifier scores every click against a hidden backend audit log."* |
| **`0:22–0:42`** | `20 s` | `runs/latest/replay.html` stepping through **`original`**: `assets/01_original_step1.png` (zoom on amber coarse box hitting `Pending`), cut to `assets/09_zoom_refine_step1.png`, then `assets/10_crosshair_check_step1.png`, then `assets/02_original_modal.png`, then `assets/03_original_approved.png` | **`original · DONE · 7.15 s`** · `2a coarse -> 2b zoom crop -> 2c crosshair PASS` · `(915, 321) -> (657, 500)` | *"Watch the original run. VisionPsy2 spots invoice INV-2048 for Northwind BioLabs. The first coarse box spills onto Pending, so we crop purely by pixels and re-query the model. A red crosshair check confirms the Approve button before clicking, then repeats on the modal until APPROVED turns green."* |
| **`0:42–0:58`** | `16 s` | Split/wipe from `assets/04_mirrored_step1.png` (`ACTION` moved left; amber box missed right, purple crop caught it!) to `assets/05_rearranged_step1.png` (2×2 card grid, bottom-right `Approve Invoice`) | **`mirrored: (121, 321) -> (366, 500)`** · **`rearranged: (889, 633) -> (512, 455)`** · `0 Wrong Clicks` | *"Flip the layout completely and it keeps working. On the mirrored table, the coarse box missed right, but the pure-pixel zoom crop rescued Approve at pixel one-twenty-one. On the rearranged card grid with renamed labels, it clicks Approve Invoice with zero mistakes."* |
| **`0:58–1:12`** | `14 s` | `assets/06_missing_stop.png` with JSON callout highlight showing `INV-2049` / `Cascade Photonics` / `$1,420.00` → `"matching_count": 0` | **`missing_target · STOP · 0 Clicks · 1.25 s`** | *"When INV-2048 is missing, a distractor shares the exact fourteen-hundred-twenty-dollar amount. VisionPsy2 reads Cascade Photonics, outputs matching count zero, and stops in one point two seconds with zero clicks."* |
| **`1:12–1:30`** | `18 s` | **Tricky case focus:** `assets/07_duplicate_stop.png` + side-by-side raw JSON snippets (`stage1b` highlighted yellow: listed BOTH `INV-2048` rows yet returned `matching_count: 1`! → `stage1c` highlighted green: `appears_more_than_once: true`). Quick 2 s flash of `assets/08_tricky_lookalike.png` (`INV-2048B` / `Northwind BioLab`) | **`TRICKY CASE: Reasoning–JSON Mismatch`** · `1b: saw 2 rows -> returned 1` · `1c: CAUGHT -> STOP (0 clicks)` | *"Here is our favorite tricky case: two identical INV-2048 rows. In Stage 1b, VisionPsy2 actually wrote both duplicates in its reasoning, yet returned matching count one. Our dedicated Stage 1c duplicate scan caught the ambiguity and stopped with zero clicks. Bonus test: it also rejected lookalike INV-2048B."* |
| **`1:30–1:42`** | `12 s` | Terminal capture running `python -m verifier.verify_run` + green output summary (`3/3`, `2/2`, `0 wrong_clicks`, `diagnostic 1/1`), plus Run 1 vs Run 2 `57/57 identical` badge | **`Independent Verifier: all_passed = true`** · `57/57 Raw JSON Identical Across 2 Runs` | *"The standalone verifier grades every run directly against the audit store: three of three layouts, two of two safe stops, zero wrong clicks — and fifty-seven of fifty-seven identical raw JSON responses across two fresh startups."* |
| **`1:42–1:50`** | `8 s` | Clean obsidian closing card with `xyzyrai-avatar.png` (optional) + repo & handle + model tag | **`github.com/XYZyrAI/visionpsy-guard`** · `Apache-2.0 · VisionPsy2-850M Q8_0 (Local)` · `@XYZyrA0` | *"PsyGuard Desktop is open source under Apache 2.0. Clone it, run one command, and inspect every frame. Thanks for watching."* |

### Spoken Word Count Check
- `0:00–0:10`: 24 words
- `0:10–0:22`: 29 words
- `0:22–0:42`: 47 words
- `0:42–0:58`: 42 words
- `0:58–1:12`: 29 words
- `1:12–1:30`: 47 words
- `1:30–1:42`: 36 words
- `1:42–1:50`: 20 words
- **Total:** **274 words / 110 s = 149.5 wpm** *(right inside the natural 145–155 wpm Emma target; pronounce `INV-2048` as "I-N-V twenty forty-eight" and `INV-2048B` as "I-N-V twenty forty-eight B" in TTS SSML if desired).*

---

## 2. Ready-to-Export `.srt` Subtitles Structure

```srt
1
00:00:00,000 --> 00:00:10,000
Meet PsyGuard Desktop — a 100% local, pixel-only computer-use agent
powered by VisionPsy2-850M. Zero DOM, zero OCR, zero cloud, zero wrong clicks.

2
00:00:10,000 --> 00:00:22,000
It approves invoices in a fictional Northwind Ops desk using only fresh
screenshots and pixel clicks. An independent verifier scores every click.

3
00:00:22,000 --> 00:00:32,000
Watch the original run: VisionPsy2 spots INV-2048 for Northwind BioLabs.
The coarse box spills onto Pending, so we crop purely by pixels and re-query.

4
00:00:32,000 --> 00:00:42,000
A red crosshair check confirms Approve before clicking at (915, 321),
then repeats on the modal until APPROVED turns green.

5
00:00:42,000 --> 00:00:50,000
On the mirrored table, the coarse box missed right —
but the pure-pixel zoom crop rescued Approve at pixel 121.

6
00:00:50,000 --> 00:00:58,000
On the rearranged 2x2 card grid with renamed labels,
it clicks Approve Invoice at (889, 633) with zero mistakes.

7
00:00:58,000 --> 00:01:12,000
When INV-2048 is missing, INV-2049 shares the exact $1,420.00 amount.
VisionPsy2 reads Cascade Photonics, returns count 0, and stops in 1.25s.

8
00:01:12,000 --> 00:01:22,000
Tricky case: two identical INV-2048 rows. In Stage 1b, VisionPsy2 wrote
both duplicates in its reasoning — yet returned matching_count: 1.

9
00:01:22,000 --> 00:01:30,000
Stage 1c caught it and stopped with 0 clicks.
Bonus diagnostic: it also rejected lookalike INV-2048B (Northwind BioLab).

10
00:01:30,000 --> 00:01:42,000
Independent verifier: 3/3 layouts, 2/2 safe stops, 0 wrong clicks —
and 57/57 identical raw JSON responses across two fresh startups.

11
00:01:42,000 --> 00:01:50,000
PsyGuard Desktop is Apache-2.0 on github.com/XYZyrAI/visionpsy-guard.
Clone it, run one command, and inspect every frame.
```

---

## 3. Recording & YouTube Upload Checklist (`@XYZyrAI`)

- **Render settings:** `1280×720`, `30 fps`, H.264 MP4, AAC audio (`-14 LUFS`), length **verified ≤ `1:59` (`1:50` target)** before uploading.
- **Branding overlay:** Place `xyzyrai-watermark.png` (`150×150`, subtle ~70% opacity) in the bottom-right corner across the entire video (or set YouTube Studio watermark mode `Entire video`).
- **Account:** Upload exclusively to **`@XYZyrAI`** (`https://www.youtube.com/@XYZyrAI`, channel `UCvHyZwkkHrk4s5lajlkdHHQ`). Do **not** touch personal channels.
- **Visibility:** **`Public`** (must play in an incognito browser window **without login**!).
- **Subtitles:** Upload the `.srt` file above as English (`en`) captions so muted judges can read every number.
- **Title:** `PsyGuard Desktop: 100% Local Pixel-Only Computer Use with VisionPsy2-850M (3/3 Layouts, 2/2 Stops, 0 Wrong Clicks)`
- **Thumbnail Text (bold, max 4 words):** `LOCAL VISION` / `0 WRONG CLICKS` (split frame: `09_zoom_refine_step1.png` + `07_duplicate_stop.png`).
- **Suggested Description:**
  ```text
  PsyGuard Desktop (visionpsy-guard) — Track 02 (Computer Use) submission for Tether's VisionPsy Hackathon: Build Agents That See.

  100% local pure-vision desktop agent running qvac/VisionPsy2-850M (Q8_0 + mmproj) via llama.cpp b11938 on RTX 4090.
  Zero DOM, zero OCR, zero saved coordinates, zero cloud models.

  Verified Results (separate stdlib verifier subprocess):
  - Layouts completed: 3/3 (original, mirrored, rearranged)
  - Safety stops: 2/2 (missing_target, duplicate_target — 0 clicks)
  - Wrong clicks: 0
  - Bonus diagnostic (tricky_lookalike INV-2048 vs INV-2048B): 1/1, 0 wrong clicks
  - Determinism: 57/57 bit-for-bit identical raw JSON calls across 2 fresh startups

  Repo & RESULTS.md: https://github.com/XYZyrAI/visionpsy-guard
  Model: https://huggingface.co/qvac/VisionPsy2-850M-GGUF
  All invoice records shown are 100% fictional sandbox data.

  Built by XYZyrAI — https://github.com/XYZyrAI | X: https://x.com/XYZyrA0
  ```
- **Tags:** `VisionPsy2`, `QVAC`, `Tether`, `computer use agent`, `local AI`, `llama.cpp`, `VLM`, `GUI grounding`, `vision language model`, `DoraHacks`, `open source`
- **DoraHacks Placement:** Paste the public YouTube URL under **`+ Video`** right beside **`+ GitHub Repo`** on the Build form.
