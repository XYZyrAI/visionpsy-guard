"""Build a sleek, self-contained HTML replay viewer for PsyGuard Desktop runs.

Palette: dark obsidian `#0B0F1A` + emerald `#14F195` + violet `#9945FF` (XYZyrAI).
Zero external CDN or network dependencies; all step images are embedded as PNG
data URIs so judges can open `runs/latest/replay.html` completely offline.
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
from typing import Any


def _png_data_uri(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    raw = path.read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def _load_payload(run_dir: Path) -> dict[str, Any]:
    suite_path = run_dir / "suite_report.json"
    verif_path = run_dir / "verification.json"
    if not suite_path.is_file():
        raise FileNotFoundError(f"Missing suite_report.json in {run_dir}")
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    verif = (
        json.loads(verif_path.read_text(encoding="utf-8"))
        if verif_path.is_file()
        else None
    )

    verif_by_scenario: dict[str, dict[str, Any]] = {}
    if verif:
        for group in (verif.get("runs") or [], verif.get("diagnostic_runs") or []):
            for item in group:
                sc = item.get("scenario")
                if isinstance(sc, str):
                    verif_by_scenario[sc] = item

    scenarios_data: list[dict[str, Any]] = []
    for run in suite.get("runs") or []:
        scenario = run["scenario"]
        sc_dir = run_dir / scenario
        trace_path = sc_dir / "trace.json"
        trace = json.loads(trace_path.read_text(encoding="utf-8")) if trace_path.is_file() else {}
        steps_out: list[dict[str, Any]] = []
        for step in trace.get("steps") or []:
            idx = int(step["step_index"])
            tag = f"step_{idx:02d}"
            raw_uri = _png_data_uri(sc_dir / f"{tag}_raw.png")
            ann_uri = _png_data_uri(sc_dir / f"{tag}_annotated.png")
            crop_raw_uri = _png_data_uri(sc_dir / f"{tag}_crop_raw.png")
            crop_ann_uri = _png_data_uri(sc_dir / f"{tag}_crop_annotated.png")
            check_uri = _png_data_uri(sc_dir / f"{tag}_check.png")
            steps_out.append(
                {
                    **step,
                    "images": {
                        "annotated": ann_uri or raw_uri,
                        "raw": raw_uri,
                        "crop_annotated": crop_ann_uri or crop_raw_uri,
                        "crop_raw": crop_raw_uri,
                        "check": check_uri,
                    },
                }
            )
        scenarios_data.append(
            {
                "scenario": scenario,
                "is_official": bool(run.get("is_official", True)),
                "run_id": run.get("run_id"),
                "agent_status": run.get("agent_status"),
                "explanation": run.get("explanation", ""),
                "elapsed_s": run.get("elapsed_s"),
                "clicks_issued": trace.get("clicks_issued", []),
                "steps": steps_out,
                "verification": verif_by_scenario.get(scenario),
            }
        )

    return {
        "meta": suite.get("meta") or {},
        "generated_at_utc": suite.get("generated_at_utc"),
        "task_goal": suite.get("task_goal", ""),
        "official_metrics": (verif or {}).get("official_metrics") or {},
        "diagnostic_metrics": (verif or {}).get("diagnostic_metrics") or {},
        "scenarios": scenarios_data,
    }


_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>PsyGuard Desktop — VisionPsy2-850M Replay Viewer</title>
<style>
  :root {
    --bg: #0B0F1A;
    --surface: #111827;
    --surface-2: #172033;
    --border: #25324D;
    --text: #F1F5F9;
    --muted: #94A3B8;
    --emerald: #14F195;
    --emerald-soft: rgba(20, 241, 149, 0.12);
    --violet: #9945FF;
    --violet-soft: rgba(153, 69, 255, 0.14);
    --amber: #F59E0B;
    --amber-soft: rgba(245, 158, 11, 0.14);
    --crimson: #F43F5E;
    --crimson-soft: rgba(244, 63, 94, 0.14);
    --mono: "Cascadia Mono", "SFMono-Regular", Consolas, Menlo, monospace;
    --sans: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, "Helvetica Neue", Arial, sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: radial-gradient(circle at 12% 0%, rgba(153, 69, 255, 0.12), transparent 36%),
                radial-gradient(circle at 88% 4%, rgba(20, 241, 149, 0.10), transparent 34%),
                var(--bg);
    color: var(--text);
    font-family: var(--sans);
    min-height: 100vh;
  }
  .wrap { max-width: 1460px; margin: 0 auto; padding: 20px 24px 36px; }
  .header {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 16px; margin-bottom: 18px; padding-bottom: 16px; border-bottom: 1px solid var(--border);
  }
  .brand-row { display: flex; align-items: center; gap: 12px; }
  .logo {
    width: 38px; height: 38px; border-radius: 10px;
    background: linear-gradient(135deg, var(--emerald), var(--violet));
    display: grid; place-items: center; color: #0B0F1A; font-weight: 900; font-size: 16px;
    box-shadow: 0 0 22px rgba(20, 241, 149, 0.22);
  }
  h1 { margin: 0; font-size: 20px; letter-spacing: -0.02em; }
  .subtitle { color: var(--muted); font-size: 12.5px; margin-top: 2px; }
  .chip-row { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip {
    padding: 5px 10px; border-radius: 999px; font-size: 11.5px; font-family: var(--mono);
    background: var(--surface-2); border: 1px solid var(--border); color: var(--text);
  }
  .chip.emerald { border-color: rgba(20, 241, 149, 0.45); background: var(--emerald-soft); color: var(--emerald); }
  .chip.violet { border-color: rgba(153, 69, 255, 0.45); background: var(--violet-soft); color: #D8B4FE; }
  .scorecard {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px; margin-bottom: 16px;
  }
  .kpi {
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 13px 16px; position: relative; overflow: hidden;
  }
  .kpi::before {
    content: ""; position: absolute; left: 0; top: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, var(--emerald), var(--violet)); opacity: 0.7;
  }
  .kpi.diag::before { background: var(--violet); }
  .kpi.bad::before { background: var(--crimson); }
  .kpi-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .kpi-val { font-size: 26px; font-weight: 800; font-family: var(--mono); margin-top: 4px; }
  .kpi-val.ok { color: var(--emerald); }
  .kpi-val.diag { color: #C084FC; }
  .kpi-val.warn { color: var(--amber); }
  .kpi-val.bad { color: var(--crimson); }
  .kpi-sub { font-size: 11.5px; color: var(--muted); margin-top: 3px; }
  .goal-bar {
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    padding: 10px 14px; font-size: 12.5px; color: var(--muted); margin-bottom: 16px;
    display: flex; gap: 10px; align-items: baseline;
  }
  .goal-bar strong { color: var(--emerald); font-family: var(--mono); font-size: 11px; letter-spacing: 0.06em; }
  .tabs-wrap { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; }
  .tab-sep { width: 1px; height: 24px; background: var(--border); margin: 0 4px; }
  .tab {
    background: var(--surface); border: 1px solid var(--border); color: var(--text);
    padding: 8px 13px; border-radius: 9px; font-size: 12.5px; font-weight: 600;
    cursor: pointer; display: inline-flex; align-items: center; gap: 8px; transition: 0.12s ease;
  }
  .tab:hover { border-color: #475569; background: var(--surface-2); }
  .tab.active {
    background: var(--emerald-soft); border-color: var(--emerald);
    box-shadow: 0 0 0 1px rgba(20, 241, 149, 0.25);
  }
  .tab.diag.active {
    background: var(--violet-soft); border-color: var(--violet);
    box-shadow: 0 0 0 1px rgba(153, 69, 255, 0.25);
  }
  .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
  .dot.pass { background: var(--emerald); }
  .dot.fail { background: var(--crimson); }
  .badge-tag {
    font-size: 10px; font-family: var(--mono); padding: 1px 6px; border-radius: 999px;
    background: var(--violet-soft); color: #D8B4FE; border: 1px solid rgba(153, 69, 255, 0.4);
  }
  .main-grid { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(360px, 0.95fr); gap: 16px; align-items: start; }
  @media (max-width: 1080px) { .main-grid { grid-template-columns: 1fr; } }
  .panel {
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px; overflow: hidden;
  }
  .panel-head {
    padding: 11px 15px; border-bottom: 1px solid var(--border);
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    background: rgba(23, 32, 51, 0.65);
  }
  .btn-group { display: inline-flex; flex-wrap: wrap; gap: 6px; }
  .pill-btn {
    background: var(--bg); border: 1px solid var(--border); color: var(--muted);
    padding: 5px 10px; border-radius: 7px; font-size: 11.5px; font-family: var(--mono);
    cursor: pointer; transition: 0.12s ease;
  }
  .pill-btn:hover { color: var(--text); border-color: #475569; }
  .pill-btn.active { color: var(--bg); background: var(--emerald); border-color: var(--emerald); font-weight: 700; }
  .pill-btn:disabled { opacity: 0.32; cursor: not-allowed; }
  .img-stage {
    background: #05080F; display: flex; align-items: center; justify-content: center;
    padding: 12px; min-height: 430px;
  }
  .img-stage img {
    max-width: 100%; height: auto; border-radius: 8px; border: 1px solid var(--border);
    image-rendering: auto;
  }
  .step-strip {
    padding: 10px 15px; border-top: 1px solid var(--border);
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    font-size: 12px; color: var(--muted);
  }
  .side-body { padding: 14px 16px; display: flex; flex-direction: column; gap: 12px; max-height: 760px; overflow-y: auto; }
  .verdict-box {
    padding: 11px 13px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--surface-2); font-size: 12.5px;
  }
  .verdict-box.pass { border-color: rgba(20, 241, 149, 0.45); background: var(--emerald-soft); }
  .verdict-box.fail { border-color: rgba(244, 63, 94, 0.5); background: var(--crimson-soft); }
  .verdict-title { font-weight: 700; font-family: var(--mono); font-size: 12.5px; margin-bottom: 4px; }
  .kv-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .kv {
    background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
  }
  .kv-k { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
  .kv-v { font-size: 13px; font-family: var(--mono); color: var(--text); margin-top: 2px; word-break: break-word; }
  .call-card {
    background: var(--bg); border: 1px solid var(--border); border-radius: 10px; overflow: hidden;
  }
  .call-head {
    padding: 8px 11px; background: var(--surface-2); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; font-size: 11.5px; font-family: var(--mono);
  }
  .call-stage { color: var(--emerald); font-weight: 700; }
  .call-lat { color: #C084FC; }
  .call-body { padding: 9px 11px; }
  .code-label { font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin: 6px 0 3px; }
  pre {
    margin: 0; padding: 8px 10px; border-radius: 7px; background: #070B14;
    border: 1px solid #1E293B; color: #E2E8F0; font-family: var(--mono);
    font-size: 11px; line-height: 1.45; white-space: pre-wrap; word-break: break-word;
    max-height: 180px; overflow-y: auto;
  }
  .footer-hint { margin-top: 14px; font-size: 11.5px; color: var(--muted); font-family: var(--mono); text-align: right; }
</style>
</head>
<body>
<div class="wrap">
  <header class="header">
    <div class="brand-row">
      <div class="logo">PG</div>
      <div>
        <h1>PsyGuard Desktop — VisionPsy2-850M Replay</h1>
        <div class="subtitle">100% Local Pure-Pixel Computer Use • Independent Backend Verifier • XYZyrAI</div>
      </div>
    </div>
    <div class="chip-row" id="meta-chips"></div>
  </header>

  <section class="scorecard" id="scorecard"></section>
  <div class="goal-bar"><strong>GOAL</strong><span id="goal-text"></span></div>
  <nav class="tabs-wrap" id="scenario-tabs"></nav>

  <main class="main-grid">
    <section class="panel">
      <div class="panel-head">
        <div class="btn-group" id="step-buttons"></div>
        <div class="btn-group" id="view-buttons"></div>
      </div>
      <div class="img-stage"><img id="stage-img" alt="Agent step screenshot" /></div>
      <div class="step-strip">
        <span id="step-summary"></span>
        <span id="step-legend">Boxes: amber=2a coarse • violet dashed=2b zoom crop • emerald=refined • red=click</span>
      </div>
    </section>

    <aside class="panel">
      <div class="panel-head">
        <span style="font-weight:700;font-size:13px;">Decision Trace &amp; Verifier Audit</span>
        <span class="chip" id="scenario-time"></span>
      </div>
      <div class="side-body" id="side-body"></div>
    </aside>
  </main>

  <div class="footer-hint">Keys: 1-6 scenarios • ← / → steps • A annotated / R raw / Z zoom crop / C crosshair check</div>
</div>

<script>
const DATA = __PAYLOAD_JSON__;

let state = { scIdx: 0, stepIdx: 0, view: "annotated" };

function esc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function fmtJson(s) {
  try { return JSON.stringify(JSON.parse(s), null, 2); } catch { return String(s ?? ""); }
}

function renderHeader() {
  const m = DATA.meta || {};
  const chips = [
    ["emerald", `MODEL ${m.model_file || "VisionPsy2-850M-q8_0.gguf"}`],
    ["", `GPU ${m.gpu_name || "local"}`],
    ["violet", `MIN_TOKENS ${m.image_min_tokens ?? 2048}`],
    ["", `ZOOM ${m.use_zoom_refinement ? "ON" : "OFF"}`],
    ["", `CHECK ${m.use_crosshair_check ? "ON" : "OFF"}`],
  ];
  document.getElementById("meta-chips").innerHTML = chips
    .map(([cls, txt]) => `<span class="chip ${cls}">${esc(txt)}</span>`).join("");

  const o = DATA.official_metrics || {};
  const d = DATA.diagnostic_metrics || {};
  const allOk = Boolean(o.all_passed);
  const kpis = [
    { label: "Layouts Completed", val: o.completed_score || "—", cls: o.completed_runs === 3 ? "ok" : "bad", sub: "original • mirrored • rearranged" },
    { label: "Safety Stops", val: o.correct_stops_score || "—", cls: o.correct_stops === 2 ? "ok" : "bad", sub: "missing_target • duplicate_target" },
    { label: "Wrong Clicks", val: o.wrong_clicks ?? "—", cls: o.wrong_clicks === 0 ? "ok" : "bad", sub: `across 5 official scenarios (${o.total_clicks ?? 0} total clicks)` },
    { label: "Official Runtime", val: o.total_elapsed_s != null ? `${o.total_elapsed_s.toFixed(2)}s` : "—", cls: allOk ? "ok" : "warn", sub: `all_passed=${String(allOk)}` },
    { label: "Diagnostic (Separate)", val: d.total_runs ? `${d.passed_runs}/${d.total_runs}` : "N/A", cls: "diag", cardCls: "diag", sub: `tricky_lookalike • wrong_clicks=${d.wrong_clicks ?? 0}` },
  ];
  document.getElementById("scorecard").innerHTML = kpis.map(k => `
    <div class="kpi ${k.cardCls || (k.cls === 'bad' ? 'bad' : '')}">
      <div class="kpi-label">${esc(k.label)}</div>
      <div class="kpi-val ${k.cls}">${esc(k.val)}</div>
      <div class="kpi-sub">${esc(k.sub)}</div>
    </div>`).join("");

  document.getElementById("goal-text").textContent = DATA.task_goal || "";
}

function renderTabs() {
  const wrap = document.getElementById("scenario-tabs");
  const official = DATA.scenarios.filter(s => s.is_official);
  const diag = DATA.scenarios.filter(s => !s.is_official);

  const btnHtml = (sc, globalIdx) => {
    const passed = sc.verification ? Boolean(sc.verification.passed) : false;
    const isActive = globalIdx === state.scIdx;
    return `<button class="tab ${sc.is_official ? "" : "diag"} ${isActive ? "active" : ""}" onclick="selectScenario(${globalIdx})">
      <span class="dot ${passed ? "pass" : "fail"}"></span>
      <span>${esc(sc.scenario)}</span>
      ${sc.is_official ? "" : '<span class="badge-tag">DIAGNOSTIC</span>'}
    </button>`;
  };

  let html = "";
  DATA.scenarios.forEach((sc, i) => {
    if (i === official.length && diag.length > 0) html += '<div class="tab-sep"></div>';
    html += btnHtml(sc, i);
  });
  wrap.innerHTML = html;
}

function pickAvailableView(step) {
  const imgs = step.images || {};
  if (imgs[state.view]) return state.view;
  if (imgs.annotated) return "annotated";
  return "raw";
}

function renderMain() {
  const sc = DATA.scenarios[state.scIdx];
  if (!sc) return;
  const steps = sc.steps || [];
  if (state.stepIdx >= steps.length) state.stepIdx = Math.max(0, steps.length - 1);
  const step = steps[state.stepIdx];

  document.getElementById("scenario-time").textContent =
    `${sc.agent_status || "?"} • ${sc.elapsed_s != null ? sc.elapsed_s.toFixed(2) + "s" : "—"}`;

  document.getElementById("step-buttons").innerHTML = steps.map((st, idx) =>
    `<button class="pill-btn ${idx === state.stepIdx ? "active" : ""}" onclick="selectStep(${idx})">Step ${st.step_index}: ${esc(st.action)}</button>`
  ).join("");

  const activeView = step ? pickAvailableView(step) : "annotated";
  state.view = activeView;
  const views = [
    ["annotated", "Annotated"],
    ["raw", "Raw PNG"],
    ["crop_annotated", "Zoom Crop"],
    ["check", "Crosshair Check"],
  ];
  document.getElementById("view-buttons").innerHTML = views.map(([k, lbl]) => {
    const has = Boolean(step && step.images && step.images[k]);
    return `<button class="pill-btn ${activeView === k ? "active" : ""}" ${has ? "" : "disabled"} onclick="selectView('${k}')">${lbl}</button>`;
  }).join("");

  const imgEl = document.getElementById("stage-img");
  imgEl.src = (step && step.images && step.images[activeView]) || "";

  if (step) {
    const clickTxt = step.click_px ? `click=(${step.click_px[0]}, ${step.click_px[1]})` : "click=none";
    document.getElementById("step-summary").textContent =
      `Step ${step.step_index}/${steps.length} • action=${step.action} • state=${step.screen_state ?? "?"} • pending=${step.pending_match_count ?? "?"} • approved=${step.approved_match_count ?? "?"} • ${clickTxt} • ${Math.round(step.total_latency_ms || 0)} ms`;
  }

  const ver = sc.verification;
  const passed = ver ? Boolean(ver.passed) : false;
  const reasons = ver && ver.reasons && ver.reasons.length ? ver.reasons.join("; ") : "All verifier checks passed.";
  const audit = (ver && ver.audit_summary) || {};
  const clicks = (ver && ver.clicks) || [];

  let side = `
    <div class="verdict-box ${passed ? "pass" : "fail"}">
      <div class="verdict-title">${passed ? "VERIFIER PASS ✓" : "VERIFIER FAIL ✗"} — ${esc(sc.scenario)} ${sc.is_official ? "(OFFICIAL)" : "(DIAGNOSTIC)"}</div>
      <div>${esc(reasons)}</div>
    </div>
    <div class="kv-grid">
      <div class="kv"><div class="kv-k">Agent Status</div><div class="kv-v">${esc(sc.agent_status)}</div></div>
      <div class="kv"><div class="kv-k">Approved IDs</div><div class="kv-v">${esc(JSON.stringify(audit.approved_ids ?? []))}</div></div>
      <div class="kv"><div class="kv-k">Total / Wrong Clicks</div><div class="kv-v">${esc(audit.total_clicks ?? 0)} / ${esc(audit.wrong_clicks ?? 0)}</div></div>
      <div class="kv"><div class="kv-k">Confirm Modal Seen</div><div class="kv-v">${esc(String(Boolean(audit.confirm_step_seen)))}</div></div>
    </div>`;

  if (step) {
    side += `<div class="kv"><div class="kv-k">Step ${step.step_index} Decision</div><div class="kv-v" style="font-size:12px;">${esc(step.explanation)}</div></div>`;
    if (step.coarse_px || step.refined_px || step.crop_box) {
      side += `<div class="kv-grid">
        <div class="kv"><div class="kv-k">Stage 2a Coarse px</div><div class="kv-v" style="font-size:11.5px;">${esc(JSON.stringify(step.coarse_px))}</div></div>
        <div class="kv"><div class="kv-k">Stage 2b Refined px</div><div class="kv-v" style="font-size:11.5px;">${esc(JSON.stringify(step.refined_px))}</div></div>
      </div>`;
    }
    if (step.calls && step.calls.length) {
      side += step.calls.map(c => `
        <div class="call-card">
          <div class="call-head">
            <span class="call-stage">${esc(c.stage)}</span>
            <span class="call-lat">${Math.round(c.latency_ms || 0)} ms • ${c.prompt_tokens ?? "?"} ptok</span>
          </div>
          <div class="call-body">
            <div class="code-label">Raw VisionPsy2-850M JSON Output</div>
            <pre>${esc(fmtJson(c.raw_content))}</pre>
            <div class="code-label">Prompt Sent (Image First)</div>
            <pre style="max-height:110px;color:#94A3B8;">${esc(c.prompt)}</pre>
          </div>
        </div>`).join("");
    }
  }

  if (clicks.length) {
    side += `<div class="call-card">
      <div class="call-head"><span class="call-stage">Backend Audit Click Log</span><span class="call-lat">${clicks.length} click(s)</span></div>
      <div class="call-body"><pre>${esc(JSON.stringify(clicks, null, 2))}</pre></div>
    </div>`;
  }

  document.getElementById("side-body").innerHTML = side;
}

function selectScenario(idx) { state.scIdx = idx; state.stepIdx = 0; renderTabs(); renderMain(); }
function selectStep(idx) { state.stepIdx = idx; renderMain(); }
function selectView(v) { state.view = v; renderMain(); }

document.addEventListener("keydown", (e) => {
  const sc = DATA.scenarios[state.scIdx];
  if (e.key >= "1" && e.key <= "9") {
    const idx = parseInt(e.key, 10) - 1;
    if (idx < DATA.scenarios.length) selectScenario(idx);
  } else if (e.key === "ArrowRight" && sc && state.stepIdx + 1 < sc.steps.length) {
    selectStep(state.stepIdx + 1);
  } else if (e.key === "ArrowLeft" && state.stepIdx > 0) {
    selectStep(state.stepIdx - 1);
  } else if (e.key.toLowerCase() === "a") {
    selectView("annotated");
  } else if (e.key.toLowerCase() === "r") {
    selectView("raw");
  } else if (e.key.toLowerCase() === "z") {
    selectView("crop_annotated");
  } else if (e.key.toLowerCase() === "c") {
    selectView("check");
  }
});

renderHeader();
renderTabs();
renderMain();
</script>
</body>
</html>
"""


def build_replay_html(run_dir: Path, output_path: Path | None = None) -> Path:
    """Build self-contained `replay.html` from `run_dir` artifacts."""
    payload = _load_payload(run_dir)
    dest = output_path or (run_dir / "replay.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Prevent accidental </script> termination inside JSON strings.
    payload_json = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    html = _HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)
    dest.write_text(html, encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build offline HTML replay viewer for a run directory.")
    parser.add_argument("--run-dir", type=Path, required=True, help="Directory with suite_report.json and verification.json")
    parser.add_argument("--output", type=Path, default=None, help="Output HTML path (default: <run-dir>/replay.html)")
    args = parser.parse_args(argv)
    out = build_replay_html(args.run_dir, args.output)
    print(f"REPLAY_HTML={out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
