"""End-to-end Track 02 runner for PsyGuard Desktop (`VisionPsy2-850M`).

Connects:
  1. Bundled fictional `mock_app` (localhost ephemeral port)
  2. Strict pixel-only `env_bridge.ScreenBridge` (headless system Chrome)
  3. 100% local pure-vision `agent.VisionPsyAgent` (`llama-server` VisionPsy2-850M)
  4. Independent `verifier.verify_run` invoked as a SEPARATE subprocess
  5. Offline dark-obsidian interactive `hud/build_replay.py` replay viewer

Usage:
  python run_suite.py --auto-start-llama --output-dir runs/latest
  python run_suite.py --server-url http://127.0.0.1:18080 --output-dir runs/latest
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.request import urlopen

from agent.annotator import render_annotated_crop, render_annotated_step
from agent.client import VisionPsyClient
from agent.vision_agent import AgentConfig, StepTrace, VisionPsyAgent
from env_bridge.screen_bridge import ScreenBridge
from hud.build_replay import build_replay_html
from mock_app.scenarios import (
    ALL_SCENARIOS,
    DIAGNOSTIC_SCENARIOS,
    OFFICIAL_SCENARIOS,
    TASK_GOAL,
)
from mock_app.server import create_server

RESERVED_PORTS: frozenset[int] = frozenset({47821, 47822, 47823})
DEFAULT_LLAMA_EXE = Path(os.environ.get("VISIONPSY_LLAMA_DIR", r"D:\AI\visionpsy\bin")) / "llama-server.exe"
DEFAULT_MODEL_PATH = Path(os.environ.get("VISIONPSY_MODEL_PATH", r"D:\AI\visionpsy\models\VisionPsy2-850M-q8_0.gguf"))
DEFAULT_MMPROJ_PATH = Path(os.environ.get("VISIONPSY_MMPROJ_PATH", r"D:\AI\visionpsy\models\mmproj-VisionPsy2-850M-q8.gguf"))


def _detect_gpu_name() -> str:
    try:
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip().splitlines()[0].strip()
    except Exception:
        pass
    return "unknown"


def _wait_for_health(url: str, timeout_s: float = 60.0, proc: subprocess.Popen[bytes] | None = None) -> None:
    deadline = time.time() + timeout_s
    health_url = url.rstrip("/") + "/health"
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"llama-server exited early with return code {proc.returncode}.")
        try:
            with urlopen(health_url, timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"llama-server did not pass /health at {health_url} within {timeout_s}s.")


def _start_llama_server(
    *,
    llama_exe: Path,
    model_path: Path,
    mmproj_path: Path,
    host: str,
    port: int,
    ctx_size: int,
    ngl: int,
    image_min_tokens: int,
    image_max_tokens: int,
    reasoning: str,
    log_path: Path,
) -> tuple[subprocess.Popen[bytes], Any]:
    if port in RESERVED_PORTS:
        raise ValueError(f"Refusing to bind reserved local service port {port}.")
    for p, desc in (
        (llama_exe, "llama-server executable"),
        (model_path, "VisionPsy2 model GGUF"),
        (mmproj_path, "VisionPsy2 mmproj GGUF"),
    ):
        if not p.is_file():
            raise FileNotFoundError(f"Missing {desc}: {p}")

    cmd = [
        str(llama_exe),
        "-m",
        str(model_path),
        "--mmproj",
        str(mmproj_path),
        "--host",
        host,
        "--port",
        str(port),
        "-c",
        str(ctx_size),
        "-ngl",
        str(ngl),
        "--image-min-tokens",
        str(image_min_tokens),
        "--image-max-tokens",
        str(image_max_tokens),
        "--jinja",
        "--reasoning",
        reasoning,
    ]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_fh = open(log_path, "wb")
    # close_fds=True avoids Windows PowerShell stdout-pipe inheritance hangs.
    proc = subprocess.Popen(cmd, stdout=log_fh, stderr=subprocess.STDOUT, close_fds=True)
    return proc, log_fh


def _stop_process(proc: subprocess.Popen[bytes] | None, log_fh: Any | None) -> None:
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
    if log_fh is not None:
        try:
            log_fh.close()
        except Exception:
            pass


def _save_step_artifacts(sc_dir: Path, scenario: str, step: StepTrace) -> None:
    tag = f"step_{step.step_index:02d}"
    if step.raw_png:
        (sc_dir / f"{tag}_raw.png").write_bytes(step.raw_png)

        note_parts: list[str] = []
        if step.crosshair_ok is not None:
            note_parts.append(
                f"2c crosshair check: {'PASS' if step.crosshair_ok else 'REJECT'} "
                f"(seen='{step.crosshair_label_seen or ''}')"
            )
        if step.action in ("STOP", "DONE", "ERROR"):
            note_parts.append(step.explanation.split(" Model reasoning:")[0])
        note = " | ".join(note_parts)

        ann_png = render_annotated_step(
            step.raw_png,
            title=f"{scenario} / step {step.step_index}",
            action=step.action,
            screen_state=step.screen_state or "?",
            pending_count=step.pending_match_count,
            approved_count=step.approved_match_count,
            latency_ms=step.total_latency_ms,
            coarse_px=step.coarse_px,
            crop_box=step.crop_box,
            refined_px=step.refined_px,
            click_px=step.click_px,
            note=note,
        )
        (sc_dir / f"{tag}_annotated.png").write_bytes(ann_png)

    if step.crop_png and step.crop_box is not None:
        (sc_dir / f"{tag}_crop_raw.png").write_bytes(step.crop_png)
        crop_center = None
        if step.click_px is not None:
            crop_center = (
                step.click_px[0] - step.crop_box[0],
                step.click_px[1] - step.crop_box[1],
            )
        crop_ann = render_annotated_crop(
            step.crop_png,
            crop_norm_bbox=step.crop_norm_bbox,
            crop_center_px=crop_center,
            full_click_px=step.click_px,
            label=step.target_label,
        )
        (sc_dir / f"{tag}_crop_annotated.png").write_bytes(crop_ann)

    if step.check_png:
        (sc_dir / f"{tag}_check.png").write_bytes(step.check_png)


def _select_scenarios(args: argparse.Namespace) -> list[str]:
    if args.scenarios:
        chosen = [s.strip() for s in args.scenarios.split(",") if s.strip()]
        invalid = [s for s in chosen if s not in ALL_SCENARIOS]
        if invalid:
            raise ValueError(f"Unknown scenarios: {invalid}. Valid: {ALL_SCENARIOS}")
        return chosen
    if args.no_diagnostic:
        return list(OFFICIAL_SCENARIOS)
    return list(OFFICIAL_SCENARIOS) + list(DIAGNOSTIC_SCENARIOS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run PsyGuard Desktop VisionPsy2-850M suite.")
    parser.add_argument("--server-url", default=os.environ.get("VISIONPSY_SERVER_URL"), help="Existing llama-server URL (e.g. http://127.0.0.1:18080)")
    parser.add_argument("--auto-start-llama", action="store_true", help="Launch local llama-server.exe for this run and shut it down cleanly on exit.")
    parser.add_argument("--llama-exe", type=Path, default=DEFAULT_LLAMA_EXE)
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--mmproj-path", type=Path, default=DEFAULT_MMPROJ_PATH)
    parser.add_argument("--llama-host", default="127.0.0.1")
    parser.add_argument("--llama-port", type=int, default=int(os.environ.get("VISIONPSY_PORT", "18080")))
    parser.add_argument("--ctx-size", type=int, default=16384)
    parser.add_argument("--ngl", type=int, default=99)
    parser.add_argument("--image-min-tokens", type=int, default=2048)
    parser.add_argument("--image-max-tokens", type=int, default=16384)
    parser.add_argument("--reasoning", choices=("off", "on", "auto"), default="off")
    parser.add_argument("--mock-port", type=int, default=0, help="Port for bundled mock_app (default: 0 ephemeral)")
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=768)
    parser.add_argument("--max-steps", type=int, default=5)
    parser.add_argument("--output-dir", type=Path, default=Path("runs/latest"))
    parser.add_argument("--scenarios", default="", help="Comma-separated scenario subset override.")
    parser.add_argument("--include-diagnostic", action="store_true", default=True, help="Include tricky_lookalike diagnostic (enabled by default).")
    parser.add_argument("--no-diagnostic", action="store_true", help="Skip tricky_lookalike diagnostic.")
    parser.add_argument("--disable-zoom", action="store_true", help="Ablation: disable Stage 2b pure-pixel zoom crop.")
    parser.add_argument("--disable-crosshair-check", action="store_true", help="Ablation: disable Stage 2c crosshair self-check.")
    parser.add_argument("--zoom-pad-x", type=int, default=120)
    parser.add_argument("--zoom-pad-y", type=int, default=56)
    parser.add_argument("--no-replay", action="store_true", help="Skip generating replay.html.")
    args = parser.parse_args(argv)

    if args.mock_port in RESERVED_PORTS or args.llama_port in RESERVED_PORTS:
        raise ValueError("Refusing to bind reserved local service port (47821-47823).")
    if not args.auto_start_llama and not args.server_url:
        parser.error("Provide either --auto-start-llama or --server-url.")

    scenarios = _select_scenarios(args)
    out_dir = args.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    llama_proc: subprocess.Popen[bytes] | None = None
    llama_log_fh: Any | None = None
    mock_server = None
    mock_thread = None

    try:
        server_url = args.server_url or f"http://{args.llama_host}:{args.llama_port}"
        if args.auto_start_llama:
            print(f"[suite] Starting llama-server on {server_url} (image_min_tokens={args.image_min_tokens}, reasoning={args.reasoning})...", flush=True)
            llama_proc, llama_log_fh = _start_llama_server(
                llama_exe=args.llama_exe,
                model_path=args.model_path,
                mmproj_path=args.mmproj_path,
                host=args.llama_host,
                port=args.llama_port,
                ctx_size=args.ctx_size,
                ngl=args.ngl,
                image_min_tokens=args.image_min_tokens,
                image_max_tokens=args.image_max_tokens,
                reasoning=args.reasoning,
                log_path=out_dir / "llama_server.log",
            )
            _wait_for_health(server_url, timeout_s=60.0, proc=llama_proc)
            print("[suite] llama-server READY.", flush=True)
        else:
            _wait_for_health(server_url, timeout_s=10.0)

        client = VisionPsyClient(server_url=server_url)
        server_info = client.server_info()
        config = AgentConfig(
            max_steps=args.max_steps,
            use_zoom_refinement=not args.disable_zoom,
            use_crosshair_check=not args.disable_crosshair_check,
            zoom_pad_x=args.zoom_pad_x,
            zoom_pad_y=args.zoom_pad_y,
        )
        agent = VisionPsyAgent(client=client, config=config)

        mock_server, _ = create_server(host="127.0.0.1", port=args.mock_port)
        mock_port = mock_server.server_address[1]
        mock_url = f"http://127.0.0.1:{mock_port}"
        mock_thread = threading.Thread(target=mock_server.serve_forever, daemon=True)
        mock_thread.start()
        print(f"[suite] Mock app READY at {mock_url}", flush=True)

        run_batch_id = uuid.uuid4().hex[:8]
        runs_reports: list[dict[str, Any]] = []

        for scenario in scenarios:
            run_id = f"psy-{run_batch_id}-{scenario}"
            sc_url = f"{mock_url}/?scenario={scenario}&run_id={run_id}"
            sc_dir = out_dir / scenario
            sc_dir.mkdir(parents=True, exist_ok=True)
            print(f"[suite] Running scenario={scenario} run_id={run_id} ...", flush=True)

            with ScreenBridge(sc_url, width=args.width, height=args.height, post_click_wait_ms=250) as bridge:
                # Strictly pass ONLY the pixel-only bridge and generic task goal string!
                result = agent.run(bridge, TASK_GOAL)

            for step in result.steps:
                _save_step_artifacts(sc_dir, scenario, step)

            trace_payload = result.to_trace_dict()
            (sc_dir / "trace.json").write_text(json.dumps(trace_payload, indent=2), encoding="utf-8")

            report_entry = {
                "run_id": run_id,
                "scenario": scenario,
                "is_official": scenario in OFFICIAL_SCENARIOS,
                "agent_status": result.agent_status,
                "explanation": result.explanation,
                "elapsed_s": round(result.elapsed_s, 4),
            }
            runs_reports.append(report_entry)
            print(
                f"  -> status={result.agent_status} clicks={result.clicks_issued} elapsed={result.elapsed_s:.2f}s",
                flush=True,
            )

        suite_payload = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "task_goal": TASK_GOAL,
            "meta": {
                "model_file": args.model_path.name,
                "mmproj_file": args.mmproj_path.name,
                "gpu_name": _detect_gpu_name(),
                "python_version": platform.python_version(),
                "platform": platform.platform(),
                "viewport": [args.width, args.height],
                "image_min_tokens": args.image_min_tokens,
                "image_max_tokens": args.image_max_tokens,
                "reasoning": args.reasoning,
                "use_zoom_refinement": config.use_zoom_refinement,
                "use_crosshair_check": config.use_crosshair_check,
                "zoom_pad_x": config.zoom_pad_x,
                "zoom_pad_y": config.zoom_pad_y,
                "server_url": server_url,
                "server_info": server_info,
            },
            "runs": runs_reports,
        }
        suite_path = out_dir / "suite_report.json"
        suite_path.write_text(json.dumps(suite_payload, indent=2), encoding="utf-8")

        # Run independent verifier strictly as a SEPARATE subprocess!
        verif_path = out_dir / "verification.json"
        verifier_cmd = [
            sys.executable,
            "-m",
            "verifier.verify_run",
            "--server",
            mock_url,
            "--suite-report",
            str(suite_path),
            "--output",
            str(verif_path),
        ]
        if all(sc in scenarios for sc in OFFICIAL_SCENARIOS):
            verifier_cmd.append("--require-official-suite")

        print(f"[suite] Invoking independent verifier subprocess...", flush=True)
        verif_proc = subprocess.run(
            verifier_cmd,
            cwd=str(Path(__file__).resolve().parent),
            capture_output=True,
            text=True,
            check=False,
        )
        print(verif_proc.stdout.strip(), flush=True)
        if verif_proc.stderr.strip():
            print(verif_proc.stderr.strip(), file=sys.stderr, flush=True)

        if not args.no_replay:
            replay_path = build_replay_html(out_dir)
            print(f"[suite] Replay viewer written: {replay_path}", flush=True)

        return verif_proc.returncode
    finally:
        if mock_server is not None:
            mock_server.shutdown()
            mock_server.server_close()
        if mock_thread is not None:
            mock_thread.join(timeout=3)
        _stop_process(llama_proc, llama_log_fh)
        if llama_proc is not None:
            print("[suite] llama-server shut down cleanly.", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
