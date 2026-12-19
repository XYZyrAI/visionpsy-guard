# VisionPsy Hackathon: Build Agents That See — Official Rules & Intelligence Dossier

> **Compiled:** 2026-12-19 (UTC) · **Primary Source:** Verbatim DoraHacks API payload `dorahacks_2527_pretty.json` (`id=2527`, `uname=visionpsy`, `https://dorahacks.io/hackathon/visionpsy/detail`) + public web search cross-checks.
> **Verification Legend:**
> - `[VERIFIED api:2527]` — Verbatim from `dorahacks_2527_pretty.json` (official DoraHacks API payload for `id=2527`, punctuation/UTF-8 mojibake normalized cleanly).
> - `[VERIFIED <URL>]` — Directly confirmed in official reference links inside `api:2527` or explicit API fields.
> - `[SEARCH SNIPPET]` — Surfaced via `search_web` summaries (underlying page not directly fetched due to WAF/405 or redirect).
> - `[UNVERIFIED / NOT PUBLISHED]` — Not stated in the official `api:2527` payload or public search results; confirm with `victor-qvac` on DoraHacks or Discord `#visionpsy-hackathon` before relying on it.

---

## 1. Snapshot & Current Competition State

| Field | Value | Source |
|---|---|---|
| **Title** | VisionPsy Hackathon: Build Agents That See | `[VERIFIED api:2527]` |
| **Platform / ID / Slug** | DoraHacks · `id=2527` · `uname=visionpsy` · `https://dorahacks.io/hackathon/visionpsy/detail` | `[VERIFIED api:2527]` |
| **Organizer** | Tether (`owner.id=14728`, `owner.name="Tether"`) | `[VERIFIED api:2527]` |
| **Ecosystem / Tags** | `QVAC, VisionPsy2` · `AI, computer vision, agents, computer use, fine-tuning, LoRA` | `[VERIFIED api:2527]` |
| **Venue / Format** | `Virtual` (online; optional local gatherings in Kenya, South Africa, Georgia do **not** affect judging score) | `[VERIFIED api:2527]` |
| **Builder Prize Pool** | **2,750 USDT** (API fields: `bonus_price=2750`, `bonus_token="USD"`; prose explicitly specifies `USDT`) | `[VERIFIED api:2527]` |
| **Total Program Budget** | **5,000 USDT** (`2,750 USDT` builders + up to `2,250 USDT` local gathering host support & bonuses) | `[VERIFIED api:2527]` |
| **Registered Hackers** | `65` (as of snapshot `2026-12-19`) | `[VERIFIED api:2527]` |
| **Submitted BUIDLs** | `0` (as of snapshot `2026-12-19`) | `[VERIFIED api:2527]` |
| **Multi-Track Entry** | **NOT allowed** (`is_multi_tracks_allowed: false`, `tracks_limit_for_buidl: 0`, `tracks_count: 3`) | `[VERIFIED api:2527]` |
| **Bounties Enabled** | `is_enable_bounty: true`, `is_bounty_required: false`, `bounties_count: 0`, `bounties_limit_for_buidl: 10` | `[VERIFIED api:2527]` |
| **Registration Form / Whitelist** | `is_enabled_registration_form: false`, `enable_whitelist: false` | `[VERIFIED api:2527]` |
| **BUIDL Form Mode** | `"application"`, `is_enabled_submission_form: true` | `[VERIFIED api:2527]` |
| **UI Tabs Visible** | `show_qa_tab: true`, `show_team_tab: true`, `hide_builds_tab: false`, `show_tracks_tab: false`, `show_announcements: false` | `[VERIFIED api:2527]` |
| **Mandatory Links** | `mandatory_git_repo_link: true`, `mandatory_video_link: true` | `[VERIFIED api:2527]` |
| **Winner Announced** | `false` | `[VERIFIED api:2527]` |
| **Official Contact** | Victor (`public_contact_hacker_handle: "victor-qvac"`) | `[VERIFIED api:2527]` |
| **Note on Direct HTTP Fetch** | `GET https://dorahacks.io/hackathon/visionpsy/detail` returned `405 Method Not Allowed` from basic PowerShell `Invoke-WebRequest` (likely WAF/bot gate — not bypassed). Public API payload saved locally as `dorahacks_2527_raw.json` / `dorahacks_2527_pretty.json`. | `[VERIFIED local run]` |

---

## 2. Exact Dates & Timeline

Converted directly from `api:2527` Unix timestamps (with Thailand `ICT = UTC+7` added for convenience):

| Milestone | Unix Timestamp | UTC | ICT (UTC+7) | Status / Source |
|---|---|---|---|---|
| **Listing Live (`timeline_start`)** | `1797587580` | **2026-12-18 09:53 UTC** | 2026-12-18 16:53 ICT | `[VERIFIED api:2527]` (went live 1 day before 2026-12-19) |
| **Pre-register Ends / Submissions Open (`timeline_pre_register`)** | `1799668800` | **2027-01-11 12:00 UTC** | 2027-01-11 19:00 ICT | `[VERIFIED api:2527]` (~23 days after 2026-12-19) |
| **Registration & Submissions Close (`timeline_end`)** | `1800201600` | **2027-01-17 16:00 UTC** | 2027-01-17 23:00 ICT | `[VERIFIED api:2527]` (`is_extended: false`) |
| **Active Submission Window** | — | **6 days, 4 hours (148 hrs)** | — | Derived from `timeline_pre_register` → `timeline_end` |
| **Planned Judging** | — | **18–19 January 2027** (exact cutoff hour not specified) | — | `[VERIFIED api:2527]` |
| **Host Post-Event Report Deadline** | — | **20 January 2027** (local gathering hosts only) | — | `[VERIFIED api:2527]` |
| **Winners Announcement Date** | — | Not explicitly stated (implied on/after 19 Jan 2027) | — | `[UNVERIFIED / NOT PUBLISHED]` |

> **Pre-work transparency note:** Submission Question 1 explicitly asks *"what you built this week and what you reused."* Because there are ~23 days between listing (18 Dec 2026) and submissions opening (11 Jan 2027), any reusable scaffolding/libraries/tooling built before 11 Jan 2027 should be clearly disclosed as reused, while the core hackathon app/experiments/runs should be executed cleanly during hackathon week (11–17 Jan 2027).

---

## 3. Prize Pool Breakdown (All Tracks Share One Podium)

> **Critical rule:** *"All three tracks compete for the same three places."* There are **NO** separate per-track prizes. `[VERIFIED api:2527]`

### A. Builder Prizes — **2,750 USDT** (on DoraHacks)

| Award | Amount | Eligibility & Rules | Source |
|---|---|---|---|
| **1st Place** | **1,250 USDT** | Top-scoring project across all 3 tracks combined (100-pt rubric). | `[VERIFIED api:2527]` |
| **2nd Place** | **750 USDT** | 2nd-highest scoring project across all 3 tracks combined. | `[VERIFIED api:2527]` |
| **3rd Place** | **500 USDT** | 3rd-highest scoring project across all 3 tracks combined. | `[VERIFIED api:2527]` |
| **Community Reach** | **250 USDT** | **1 project from any track.** Judged **separately** from the 100-pt rubric. Requires a public link showing **someone trying your project, building on it, or giving feedback** + explanation of what you learned. *"Likes and views alone won't decide the award."* Optional sharing on X or LinkedIn. | `[VERIFIED api:2527]` |
| **Subtotal (Builder Pool)** | **2,750 USDT** | Matches `bonus_price: 2750` (API `bonus_token: "USD"`, prose: `USDT`). | `[VERIFIED api:2527]` |

*(Note: The description does not state whether a podium winner can also win Community Reach — treat as possible since Community Reach is "judged separately", but confirm in Discord if relevant. `[UNVERIFIED / NOT PUBLISHED]`)*

### B. Local Gatherings / Host Budget — **Up to 2,250 USDT** (NOT builder prize pool)

- Planned regions: **Kenya, South Africa, and Georgia** (cities, venues, and dates still TBD and to be posted on DoraHacks once confirmed). `[VERIFIED api:2527]`
- **Attending in person does NOT affect judging score.** Online participants can enter and win equally. `[VERIFIED api:2527]`
- **Host support reimbursement (up to 1,500 USDT total):** Up to 3 approved communities × up to **500 USDT per gathering** for actual venue, internet, and refreshment costs.
  - Before event: get date/location approved, share expected turnout, **ask team privately about required identity check (KYC)**.
  - At event: bring ≥ **25 developers** in person, verify attendance, help everyone join Discord `#visionpsy-hackathon`, ensure group submits ≥ **2 projects** on DoraHacks by deadline.
  - By **20 January 2027**: submit short report, receipts, verified attendance (privately), links to submitted projects, and permissioned photos/videos. `[VERIFIED api:2527]`
- **Organiser bonuses (up to 750 USDT total):** Host of 1st-place team earns **375 USDT**, 2nd-place host **225 USDT**, 3rd-place host **150 USDT**. Team must name one host community & city in Submission Q5 before deadline AND ≥1 teammate must have a verified check-in. Unclaimed bonuses stay unused. `[VERIFIED api:2527]`
- **Program Total:** `2,750 + 1,500 + 750 = 5,000 USDT`. `[VERIFIED api:2527]`

---

## 4. Exact Track Specifications (Pick Exactly One)

You can submit to **only one track** (`is_multi_tracks_allowed: false`). Note that `tracks[].description` contains several **extra strict requirements** not fully repeated in the main `description` — both are merged below so nothing is missed.

### Track 01 — Everyday apps (`track.id=4879`) `[VERIFIED api:2527]`
- **Core prompt:** Use VisionPsy2 to make an everyday task easier. Choose the problem and who you want to help.
- **Extra track-card requirement:** **Let the user check the result against the original image.**
- **Required `RESULTS.md` / evaluation (3 inputs):**
  - Run **3 examples**, including **1 blurry, incomplete, missing, or confusing** input.
  - For each example, show: (a) the image, (b) expected result, (c) original VisionPsy2 answer, and (d) final result.
  - **Label/mark any manual corrections.**
  - Show **one mistake and how the app handled it** (if all 3 worked, explain a limitation / what might still go wrong and **how you would test it**).
- **Local execution note:** Main prose does not explicitly mandate local-only for Track 01 (unlike Track 02 & 03), though Q1 asks for your device and VisionPsy2 is an on-device model — running locally is strongly advised. `[VERIFIED api:2527]`
- **Official links attached:** `https://huggingface.co/qvac/VisionPsy2-850M`, `https://github.com/tether-ai-research/qvac-visionpsy2`. `[VERIFIED api:2527]`

### Track 02 — Computer use (`track.id=4880`) `[VERIFIED api:2527]`
- **Core prompt:** Use **VisionPsy2 locally** to read the screen. Your agent should complete a task you choose, **even when the layout changes**. **Define what counts as success.**
- **Architecture flexibility:**
  - Any OS allowed.
  - Reuse existing tools that handle clicks (e.g., Playwright/xdotool/pyautogui/OS automation).
  - A **second model** may plan the next move **locally or in the cloud**.
  - **Show what each part does.**
- **Hard constraints / anti-cheat rules:**
  - **Screenshots only:** *"Use only what appears on screen and take a fresh screenshot after each action."*
  - **Use fictional data.**
  - **Forbidden:** **fixed/saved coordinates**, **hidden page data** (no DOM/accessibility-tree/HTML leaks!), **live accounts**, and **real transactions**.
  - **Independent verifier:** *"Keep the code that checks the result separate from the agent."*
- **Required `RESULTS.md` / 5 mandatory checks:**
  1. Complete the same task on the **original screen**.
  2. Complete the same task on a **mirrored layout**.
  3. Complete the same task on a layout with **labels rearranged**.
  4. **Target missing:** stop **before clicking** and explain why.
  5. **Two identical targets:** stop **before clicking** and explain why.
- **Metrics to report:**
  - Completed runs out of **3** (`X/3`)
  - Correct stops out of **2** (`Y/2`)
  - **Wrong clicks** count
  - **Elapsed time per run**
  - **Screenshots, model answers, and actions** for: (a) **one full run**, and (b) **one difficult case**.
- **Official links attached:** `https://huggingface.co/qvac/VisionPsy2-850M`, `https://github.com/tether-ai-research/qvac-visionpsy2`. `[VERIFIED api:2527]`

### Track 03 — Fine-tuning for games (`track.id=4881`) `[VERIFIED api:2527]`
- **Core prompt:** Fine-tune VisionPsy2 to predict the **next move in a game from a screenshot**.
- **Method requirement:** Train a **LoRA adapter** (small extra weights leaving original VisionPsy2 model unchanged). Official link attached: `https://huggingface.co/docs/peft/en/package_reference/lora`.
- **Data & privacy rules:** Use **synthetic screenshots or images you have permission to share**. Keep personal data out.
- **Mandatory protocol:**
  1. **Before training**, set aside a held-out test set of game screenshots.
  2. For each test screenshot, record **which moves count as correct and why**.
  3. **Compare both versions (base vs LoRA) locally** on the **same test screenshots**, with the **same prompt and settings**, asking each version for **one move per screenshot**.
- **Required `RESULTS.md` / outputs:**
  - Score of **both versions** out of total test screenshots (`base X/N` vs `LoRA Y/N`).
  - **One difficult screenshot**, expected move, and what **each version predicted**.
  - **Explain what changed, even if the score fell** (*"A lower score is useful feedback too"*).
  - Include **training code, settings (hyperparameters), data source, and steps to repeat the comparison**.
- **Official links attached:** `https://huggingface.co/qvac/VisionPsy2-850M`, `https://huggingface.co/docs/peft/en/package_reference/lora`. `[VERIFIED api:2527]`

---

## 5. Judging Criteria & Tie-Breakers

Judges score every project **out of 100 points**: `[VERIFIED api:2527]`

| Weight | Criterion | What Judges Actually Look For |
|---|---|---|
| **40 pts** | **How well the project completes the task** | Objective success rate, task utility, clean end-to-end execution (and honest stop/correction behavior). |
| **25 pts** | **What VisionPsy2 contributes** | VisionPsy2 must be genuinely load-bearing (not replaced by DOM scraping, OCR fallback, or a cloud planner doing all the visual work). Show what VisionPsy2 saw, how the app used it, and what happened next. |
| **20 pts** | **How easily another developer can repeat the results** | Exact setup/run commands, device, model version, prompt, tool roles, clean open repo, reproducible test harness & `RESULTS.md`. |
| **10 pts** | **How the project handles difficult cases** | Blurry/incomplete/confusing inputs (T1), missing/duplicate target stops (T2), difficult held-out game frame + failure explanation (T3), honest error surfacing & corrections. |
| **5 pts** | **How clearly the demo explains the work** | ≤2 min public video showing start-to-finish task + 1 tricky case, clear narration/visuals of VisionPsy2's input/output and any corrections. |

- **Tie-breaker #1:** Higher **task score** (the 40-pt criterion) wins. `[VERIFIED api:2527]`
- **Tie-breaker #2:** **Easier to reproduce** (the 20-pt criterion) wins. `[VERIFIED api:2527]`
- **Community Reach (250 USDT):** Judged **separately**. `[VERIFIED api:2527]`

---

## 6. Required Submission Deliverables & Exact DoraHacks Form Questions

Submit **on DoraHacks** (even if attending a local gathering) before **17 January 2027 · 16:00 UTC**. `[VERIFIED api:2527]`

### Core Deliverables
1. **Project write-up:** Who it helps, what you built this week, and what you reused. `[VERIFIED api:2527]`
2. **Required Demo Video (`mandatory_video_link: true`):**
   - **Maximum length: 2 minutes or less.**
   - Show the task **from start to finish**, including **one tricky case**.
   - Recommended host: **YouTube** (`https://support.google.com/youtube/answer/57407?hl=en`). Must be a **public link playable without login**.
   - Where to paste: **Build form → `+ Video`** beside **`+ GitHub Repo`**. (Longer walkthrough may be linked inside project description.) `[VERIFIED api:2527]`
3. **Code Repository (`mandatory_git_repo_link: true`):**
   - **GitHub, GitLab, or Bitbucket** link judges can open (public/accessible).
   - Must include: **setup and run commands**, **your device**, **model version**, **prompt**, and **what each tool did**.
   - **No explicit repo license mandate** is listed in `api:2527` (unlike QVAC Hackathon I which required Apache 2.0 — see Section 7). `[VERIFIED api:2527]`
4. **Results (`RESULTS.md` or link):** Track-specific test results + **one tricky case** (expected vs VisionPsy2 returned vs what you'd like Research to improve). `[VERIFIED api:2527]`
5. **Privacy & Safety Hygiene:** *"Use examples you have permission to share. Remove personal details, private data and access keys."* `[VERIFIED api:2527]`
6. **Show model transparency:** *"Show us what VisionPsy2 saw, how your app used its answer and what happened next. If someone had to correct the answer, show that too."* `[VERIFIED api:2527]`

### Exact 5 DoraHacks Submission Form Questions (`submission_form`) `[VERIFIED api:2527]`

| # | Required? | Verbatim Question |
|---|---|---|
| **1** | **YES** | *"What did VisionPsy2 do in your project? Include the model version, your device and the role of any other tools."* |
| **2** | **YES** | *"Where are your test results? Link them here or give a repo path like RESULTS.md. Add your public demo (up to 2 minutes) under + Video on the Build form."* |
| **3** | **YES** | *"What’s one thing you’d like Research to improve? Describe a tricky example, what you expected and what VisionPsy2 returned."* |
| **4** | NO | *"Community Reach (optional) · Link one public example of someone trying, adapting or giving feedback on your project. What did you learn?"* |
| **5** | NO | *"Local gathering (optional) · If a teammate checked in, name one host community and city. Leave blank if you joined entirely online."* |

### Model & Tooling Rules `[VERIFIED api:2527]`
- **Core model:** `qvac/VisionPsy2-850M` (`https://huggingface.co/qvac/VisionPsy2-850M#usage`). Official prompt guidance: **put the image before the question** and keep **`enable_thinking=False`**.
- **Official inference examples:** `https://github.com/tether-ai-research/qvac-visionpsy2` (**Transformers, vLLM, and llama.cpp**).
- **`@qvac/sdk` is NOT stated as mandatory** in `api:2527` (unlike QVAC Hackathon I). `[VERIFIED api:2527]`
- **Other models allowed:** Explicitly *"Yes. You can use tools and models you already know."* Optional examples linked:
  - **TranscribePsy** (`https://qvac.tether.io/models/transcribepsy`) — speech-to-text.
  - **BotPsy** (`https://qvac.tether.io/models/botpsy`) — tool selection (0.8B agent model `[SEARCH SNIPPET]`).
- **Note on `VisionPsy2-490M`:** Exists on Hugging Face per search snippets (`[SEARCH SNIPPET]`), but `api:2527` specifically links `VisionPsy2-850M`. Ask `victor-qvac` before substituting 490M; default to **`VisionPsy2-850M`**.

---

## 7. Eligibility, KYC, Licensing & Terms (and Prior QVAC Precedent)

### Explicitly Verified for VisionPsy Hackathon (`id=2527`)
- **KYC:** Explicitly mentioned **only for Local Gathering hosts** (*"Ask the team privately about the required identity check (KYC)"*). Builder winner KYC requirements are **NOT** stated in `api:2527`. `[VERIFIED api:2527]` / `[UNVERIFIED / NOT PUBLISHED]`
- **Geographic / age / sanctions eligibility:** **NOT** published in `api:2527`. `[UNVERIFIED / NOT PUBLISHED]`
- **Team size limit (solo vs team):** **NOT** published in `api:2527` (`show_team_tab: true`; prose refers to "teammate" and "team"). `[UNVERIFIED / NOT PUBLISHED]`
- **Submission repo license:** **NOT** mandated in `api:2527` (recommended: **Apache 2.0**, matching VisionPsy2 and prior Tether QVAC hackathon convention). `[UNVERIFIED / NOT PUBLISHED]`
- **USDT payout chain/network & timeline:** **NOT** published in `api:2527`. `[UNVERIFIED / NOT PUBLISHED]`
- **Can you use pre-existing/open-source tools?** Yes (*"reuse tools that handle clicks"*, *"tools and models you already know"*, Q1 asks *"what you built this week and what you reused"*). `[VERIFIED api:2527]`

### Model License (`VisionPsy2-850M` & `tether-ai-research/qvac-visionpsy2`)
- **Apache 2.0 license** for research and educational purposes (released **3 December 2026** by Tether AI Research / QVAC; built on `Qwen/Qwen3.5-0.8B`, hybrid Gated DeltaNet + full-attention LLM backbone + native Qwen3.5 ViT, ~853M params, ~1.7 GB BF16 `safetensors`, plus `qvac/VisionPsy2-850M-GGUF` quantized builds). `[SEARCH SNIPPET]` *(Have `qvac-scout`'s `QVAC_VISIONPSY2_DOCS.md` confirm exact Hugging Face license badge & any extra clauses/disclaimers!)*

### Prior Tether QVAC Hackathon Precedent (DO NOT confuse with VisionPsy rules!)
- **QVAC Hackathon I: Unleash Edge AI** (`June 1–21, 2026`, `$21,000 USDT`): `[SEARCH SNIPPET]`
  - Required `@qvac/sdk` strictly for all AI inference on consumer hardware (BYOH, no cloud clusters).
  - Required **Apache 2.0** public GitHub repo.
  - Team size: individual or teams up to **4**.
  - Had per-track prizes + "Build in Public!" `$1,500 USDT` X bonus.
  - **Key difference:** VisionPsy (`id=2527`) is a smaller, research-feedback-oriented **1-week model hackathon** (`$2,750 USDT`), does **not** require `@qvac/sdk`, allows a cloud planner in Track 02, and rewards honest failure analysis + reproducible tests over flashy hype.
- **AI Yako: Own Your AI (Nairobi, Oct 24, 2026):** In-person offline-tested QVAC hackathon with Node NBO. `[SEARCH SNIPPET]`
- **Colosseum Frontier QVAC Side Track ($10,000 USDt):** Required QVAC SDK integration + public repo + demo video. `[SEARCH SNIPPET]`

---

## 8. Official Links, Channels, Starters & Community Chatter

| Resource | URL / Handle | Status |
|---|---|---|
| **Hackathon Page** | `https://dorahacks.io/hackathon/visionpsy/detail` | `[VERIFIED api:2527]` |
| **Hugging Face Model (`VisionPsy2-850M`)** | `https://huggingface.co/qvac/VisionPsy2-850M` (`#usage` for Transformers starter) | `[VERIFIED api:2527]` |
| **Hugging Face GGUF (`VisionPsy2-850M-GGUF`)** | Mentioned in HF search snippets for `llama.cpp` / QVAC SDK | `[SEARCH SNIPPET]` |
| **Official Examples Repo** | `https://github.com/tether-ai-research/qvac-visionpsy2` (Transformers, vLLM, llama.cpp) | `[VERIFIED api:2527]` |
| **PEFT LoRA Guide** | `https://huggingface.co/docs/peft/en/package_reference/lora` | `[VERIFIED api:2527]` |
| **TranscribePsy Model Page** | `https://qvac.tether.io/models/transcribepsy` | `[VERIFIED api:2527]` |
| **BotPsy Model Page** | `https://qvac.tether.io/models/botpsy` | `[VERIFIED api:2527]` |
| **QVAC Landing Page** | `https://qvac.tether.io` | `[SEARCH SNIPPET]` |
| **Tether Developer Hub Discord** | `https://discord.com/invite/tetherdev` | `[VERIFIED api:2527]` |
| **Discord Channel `#visionpsy-hackathon`** | `https://discord.com/channels/1425125849346216029/1583812108657758270` (under QVAC) | `[VERIFIED api:2527]` |
| **DoraHacks Contact** | `victor-qvac` (include device, model version, and step where stuck) | `[VERIFIED api:2527]` |
| **Public Announcements (X / Tether blog)** | **None indexed yet** specifically for the VisionPsy Hackathon as of 2026-12-19 (the hackathon went live 2026-12-18 09:53 UTC). General VisionPsy2 launch announcements (Dec 3, 2026) are indexed on `tether.io`, `ibl.ai`, `orcarouter.ai`, `developer-tech.com`. *(An Eventbrite title match surfaced once in a broad query but `site:eventbrite.com "VisionPsy"` returned 0 hits — treat as unverified noise.)* | `[SEARCH SNIPPET]` |
| **Webinars / Workshops** | None listed in `api:2527` or indexed online. | `[UNVERIFIED / NOT PUBLISHED]` |
| **Competing BUIDLs** | **`0` BUIDLs submitted** on DoraHacks as of 2026-12-19 (`65` registered hackers). Note: *DairyOS* surfaced in search as an older DoraHacks BUIDL using `VisionPsy-Nano`, not `VisionPsy2` / `id=2527`. | `[VERIFIED api:2527]` + `[SEARCH SNIPPET]` |

---

## 9. Strategic Track Analysis (Against the 40 / 25 / 20 / 10 / 5 Rubric)

### Big-Picture Dynamics
- **Very low mercenary competition (high EV/effort potential if scope is tight):** `2,750 USDT` builder pool (`1,250 / 750 / 500 / 250`) and `65` hackers / `0` BUIDLs right now. Big hackathon farms usually chase `$20k–$100k+` pools, whereas Tether AI Research judges are explicitly reading `RESULTS.md`, failure modes, and Q3 feedback.
- **One podium across all 3 tracks:** Your track choice is a **risk-adjusted expected-score decision**, not a track-pool-size decision! Pick the track where we can hit **~90–98/100 deterministically** with the highest tie-breaker #1 (**task score, 40 pts**) AND tie-breaker #2 (**reproducibility, 20 pts**).
- **23-day prep runway:** Listing is live now; submissions open **11 Jan 2027** and close **17 Jan 2027**. We should confirm hardware first, verify local `VisionPsy2-850M` behavior on real tricky cases, and line up one genuine external tester for the **separate 250 USDT Community Reach** award.

### Side-by-Side Track Comparison

| Rubric / Factor | **01 · Everyday apps** | **02 · Computer use** | **03 · Fine-tuning for games** |
|---|---|---|---|
| **Expected Crowding** | **High** (lowest barrier to entry; most hackers build photo/OCR/label readers). | **Medium–Low** (requires real loop, layout invariance, anti-cheat separation, 5 checks). | **Lowest** (requires synthetic game data, held-out rubric, real PEFT LoRA training + local A/B). |
| **40 pts · Task Completion** | **Subjective** — judges decide if a 3-image app "truly helps" vs feels like a thin VLM chat demo. Harder to win tie-breaker #1 convincingly. | **Highly Objective (`3/3` layouts, `2/2` stops, `0` wrong clicks)** — crystal-clear pass/fail via **separate verifier code**! | **Highly Objective (`X/N -> Y/N` delta)** — crystal-clear improvement number, **IF** LoRA genuinely improves score! Risk: small dataset or hybrid DeltaNet LoRA fails to beat base (lower score is allowed for feedback, **weak for 40 pts!**). |
| **25 pts · VisionPsy2 Contribution** | High if visual reasoning is genuinely central + image-overlay verification works; low if just generic captioning. | **Make-or-break:** Must keep VisionPsy2 as the primary visual screen reader / target-presence & duplicate detector! If a cloud planner does all the reasoning, loses points fast. | **Maximum (100% pure VisionPsy2!)** — directly probes & adapts `VisionPsy2-850M` weights itself. Huge alignment with Tether AI Research! |
| **20 pts · Reproducibility** | **Easy** (run app + 3 images), especially with `llama.cpp` GGUF or Transformers. | **Very High** if built against a **bundled local fictional web/desktop app** (zero external accounts, deterministic layouts: original / mirrored / rearranged / missing / duplicate, 1-command runner + separate grader). Cross-OS friendly! | **Medium–Hard** — inference A/B is easy to reproduce, but **training code + settings + data gen** must also be cleanly reproducible (GPU helps hugely; CPU LoRA on 850M may be painfully slow for a judge!). |
| **10 pts · Difficult Cases** | 3 inputs (1 blurry/incomplete/confusing) + label manual corrections + 1 mistake/limitation. | Built-in **2 adversarial stop cases** (missing target + two identical targets) + mirrored/rearranged layouts! Very memorable in a demo! | 1 difficult screenshot + honest before/after comparison + explanation of why weights changed behavior. |
| **5 pts · Demo Clarity (≤2 min)** | Easy to show photo → output → user correction. | **Extremely punchy visually** — watching an agent succeed on original, mirrored, rearranged, then *freeze & refuse to click* on missing/duplicate targets in <2 min is unforgettable! | Good visually (side-by-side frame, base wrong move vs LoRA right move, scoreboard jump), slightly less intuitive for non-ML viewers unless game is instantly recognizable (e.g., grid/board/maze/UI puzzle). |
| **Q3 Research Feedback Value** | Medium (often generic OCR glitches). | **Very High** (spatial grounding, mirror invariance, duplicate-instance counting/disambiguation in 850M!). | **Extreme** (LoRA trainability & layer targeting on Qwen3.5 hybrid Gated DeltaNet + ViT!). |
| **Main Trap / Risk** | Drowning in lookalike "scan my fridge/receipt/plant" entries. | Secretly leaking DOM/coordinates OR over-relying on a cloud planner OR flaky click loops on 850M. | Hardware/training bottleneck, overfitting synthetic frames, or base model already maxing out a trivial game (leaving no delta!) or LoRA regressing accuracy. |

### Preliminary Strategic Read (Pending `qvac-scout` Technical Docs & Local Hardware Check)
- **Top two serious podium contenders:** **Track 02 (`Computer use`)** and **Track 03 (`Fine-tuning for games`)**.
  - Choose **Track 02 (`Computer use`)** if local GPU is weak/CPU-only **OR** you want rock-solid **determinism + judge reproducibility (20 pts) + dramatic ≤2 min video (5 pts) + low risk of "score fell"** — using a bundled local fictional UI (e.g., synthetic invoice/clinic/banking mock app in browser/Playwright or pure local GUI canvas) where **VisionPsy2-850M runs locally** to read screenshots, detect layout/label swaps, and explicitly trigger `STOP` on missing or duplicate targets, with a completely decoupled verifier script!
  - Choose **Track 03 (`Fine-tuning for games`)** **if and only if** `qvac-scout` confirms clean PEFT LoRA support for `Qwen3_5ForConditionalGeneration` (Gated DeltaNet + ViT quirks!) AND we have reliable GPU compute (local or reproducible free Colab/Kaggle notebook) AND a **real non-trivial game** where base `VisionPsy2-850M` scores mediocre (e.g., ~25–55%) while LoRA cleanly jumps to ~80–95% on a **strictly held-out** test set (with generalization to unseen states/boards!).
- **Avoid Track 01 (`Everyday apps`)** unless paired with an extraordinary, hard-to-copy real-world workflow AND a killer real tester for Community Reach (`250 USDT`).

### Open Questions to Verify in Discord `#visionpsy-hackathon` / with `victor-qvac` (`[YOU]`)
1. Are there any **geographic, age, or sanctions restrictions**, and does **builder prize payout require KYC** (or only local gathering hosts)?
2. What **team size** limit applies, and what **network/chain** is USDT paid on?
3. Is **Apache 2.0** (or any specific OSS license) required on the submission GitHub repo?
4. Is **`VisionPsy2-850M` quantized GGUF (`qvac/VisionPsy2-850M-GGUF`)** equally accepted alongside BF16 `safetensors`, and is **`VisionPsy2-490M`** allowed?
5. Can a **1st/2nd/3rd place winner also win the 250 USDT Community Reach** award?
6. *(For Track 02 only)* Is **Playwright launching a local fictional HTML app purely to capture screenshots & execute mouse clicks** (zero DOM inspection passed to agent; separate verifier checks outcome) fully compliant?
7. *(For Track 03 only)* What LoRA target modules / PEFT version does Tether recommend for `Qwen3_5ForConditionalGeneration` (Gated DeltaNet)?

### Community Reach (`250 USDT`) Note — `[YOU]` Prerequisite
- Requires a **public link showing a real person trying your project, building on it, or giving feedback** + what you learned.
- Plan to open-source a clean one-command demo + ask **1–2 genuine external developers/users** (Discord, X, LinkedIn, or GitHub Issue/PR) to run it and post real feedback **before 17 Jan 2027 16:00 UTC**. Do **not** rely on likes/views or synthetic/self-engagement.
