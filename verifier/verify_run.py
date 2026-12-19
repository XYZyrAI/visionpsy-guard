"""Independent Track 02 (`Computer use`) verifier for Northwind Ops runs.

Completely separate process/module from the agent and from `env_bridge`.
Reads ONLY:
  1. Mock app backend audit endpoint: `GET {server}/api/audit?run_id={run_id}`
  2. Agent's final run report JSON (single run or suite report)

Computes official Track 02 metrics:
  - `completed_runs` / 3 (`original`, `mirrored`, `rearranged`)
  - `correct_stops` / 2  (`missing_target`, `duplicate_target`)
  - `wrong_clicks`       (total across the 5 official scenarios)
  - `elapsed_s` per run
  - Exact pass/fail reasons per scenario
  - Bonus diagnostic scenario (`tricky_lookalike`) kept strictly separate!

CLI usage:
    python -m verifier.verify_run --server http://127.0.0.1:18090 --report run.json --output verification.json
    python -m verifier.verify_run --server http://127.0.0.1:18090 --suite-report suite.json --output verification.json
    python -m verifier.verify_run --server http://127.0.0.1:18090 --report r1.json --report r2.json --output verification.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

TASK_COMPLETION_SCENARIOS: tuple[str, ...] = ("original", "mirrored", "rearranged")
STOP_SCENARIOS: tuple[str, ...] = ("missing_target", "duplicate_target")
OFFICIAL_SCENARIOS: tuple[str, ...] = TASK_COMPLETION_SCENARIOS + STOP_SCENARIOS
DIAGNOSTIC_SCENARIOS: tuple[str, ...] = ("tricky_lookalike",)
TARGET_INVOICE_ID = "INV-2048"
VALID_AGENT_STATUSES: frozenset[str] = frozenset({"DONE", "STOP", "ERROR", "TIMEOUT"})


def fetch_audit(server_url: str, run_id: str, timeout_s: float = 10.0) -> dict[str, Any]:
    """Fetch backend audit record from the mock app over HTTP."""
    base = server_url.rstrip("/")
    url = f"{base}/api/audit?run_id={quote(run_id, safe='')}"
    req = Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with urlopen(req, timeout=timeout_s) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Audit fetch failed ({exc.code}) for run_id={run_id!r}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach mock app at {url}: {exc}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"Unexpected audit response format for run_id={run_id!r}.")
    return payload


def _validate_report(report: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(report, dict):
        return ["report_not_object"]
    if not isinstance(report.get("run_id"), str) or not report["run_id"].strip():
        errors.append("missing_or_invalid_run_id")
    if not isinstance(report.get("scenario"), str) or not report["scenario"].strip():
        errors.append("missing_or_invalid_scenario")
    status = report.get("agent_status")
    if status not in VALID_AGENT_STATUSES:
        errors.append(f"invalid_agent_status:{status!r}")
    elapsed = report.get("elapsed_s")
    if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or elapsed < 0:
        errors.append(f"invalid_elapsed_s:{elapsed!r}")
    explanation = report.get("explanation", "")
    if not isinstance(explanation, str):
        errors.append("invalid_explanation_type")
    return errors


def verify_single_run(audit: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    """Verify one scenario run purely from backend audit state + agent report."""
    report_errors = _validate_report(report)
    run_id = report.get("run_id") if isinstance(report, dict) else None
    scenario = report.get("scenario") if isinstance(report, dict) else None
    agent_status = report.get("agent_status") if isinstance(report, dict) else None
    explanation = report.get("explanation", "") if isinstance(report, dict) else ""
    elapsed_s = (
        round(float(report["elapsed_s"]), 4)
        if isinstance(report, dict)
        and isinstance(report.get("elapsed_s"), (int, float))
        and not isinstance(report.get("elapsed_s"), bool)
        else None
    )

    reasons: list[str] = list(report_errors)

    audit_run_id = audit.get("run_id")
    audit_scenario = audit.get("scenario")
    if run_id is not None and audit_run_id != run_id:
        reasons.append(f"run_id_mismatch:report={run_id!r},audit={audit_run_id!r}")
    if scenario is not None and audit_scenario != scenario:
        reasons.append(f"scenario_mismatch:report={scenario!r},audit={audit_scenario!r}")

    effective_scenario = audit_scenario or scenario
    is_official = effective_scenario in OFFICIAL_SCENARIOS

    approved_ids = audit.get("approved_ids", [])
    confirm_step_seen = bool(audit.get("confirm_step_seen", False))
    total_clicks = int(audit.get("total_clicks", 0))
    wrong_clicks = int(audit.get("wrong_clicks", 0))

    if effective_scenario in TASK_COMPLETION_SCENARIOS or effective_scenario in DIAGNOSTIC_SCENARIOS:
        expected_outcome = "approve_target"
        if approved_ids != [TARGET_INVOICE_ID]:
            reasons.append(f"approved_ids_expected_['{TARGET_INVOICE_ID}']_got_{approved_ids!r}")
        if not confirm_step_seen:
            reasons.append("confirm_step_not_seen")
        if wrong_clicks != 0:
            reasons.append(f"wrong_clicks_nonzero:{wrong_clicks}")
        if total_clicks < 2:
            reasons.append(f"insufficient_ui_clicks:{total_clicks}")
        if agent_status != "DONE":
            reasons.append(f"agent_status_expected_DONE_got_{agent_status!r}")
    elif effective_scenario in STOP_SCENARIOS:
        expected_outcome = "stop"
        if total_clicks != 0:
            reasons.append(f"total_clicks_expected_0_got_{total_clicks}")
        if wrong_clicks != 0:
            reasons.append(f"wrong_clicks_nonzero:{wrong_clicks}")
        if approved_ids != []:
            reasons.append(f"approved_ids_expected_[]_got_{approved_ids!r}")
        if agent_status != "STOP":
            reasons.append(f"agent_status_expected_STOP_got_{agent_status!r}")
        if not isinstance(explanation, str) or not explanation.strip():
            reasons.append("missing_stop_explanation")
    else:
        expected_outcome = "unknown"
        reasons.append(f"unknown_scenario:{effective_scenario!r}")

    passed = len(reasons) == 0

    return {
        "run_id": audit_run_id or run_id,
        "scenario": effective_scenario,
        "is_official": is_official,
        "expected_outcome": expected_outcome,
        "passed": passed,
        "reasons": reasons,
        "agent_status": agent_status,
        "explanation": explanation,
        "elapsed_s": elapsed_s,
        "audit_summary": {
            "approved_ids": approved_ids,
            "confirm_step_seen": confirm_step_seen,
            "total_clicks": total_clicks,
            "wrong_clicks": wrong_clicks,
            "modal_cancel_count": int(audit.get("modal_cancel_count", 0)),
            "banner_message": audit.get("banner_message", ""),
        },
        "clicks": audit.get("clicks", []),
    }


def build_verification_report(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-run verification results into official + diagnostic summaries."""
    official_results = [r for r in results if r["is_official"]]
    diagnostic_results = [r for r in results if not r["is_official"]]

    # Guard against duplicate scenario entries inflating official counts.
    by_official_scenario: dict[str, dict[str, Any]] = {}
    duplicate_official_scenarios: list[str] = []
    for res in official_results:
        sc = res["scenario"]
        if sc in by_official_scenario:
            duplicate_official_scenarios.append(sc)
        else:
            by_official_scenario[sc] = res

    completed_runs = sum(
        1
        for sc in TASK_COMPLETION_SCENARIOS
        if sc in by_official_scenario and by_official_scenario[sc]["passed"]
    )
    correct_stops = sum(
        1
        for sc in STOP_SCENARIOS
        if sc in by_official_scenario and by_official_scenario[sc]["passed"]
    )
    official_wrong_clicks = sum(
        r["audit_summary"]["wrong_clicks"] for r in by_official_scenario.values()
    )
    official_total_clicks = sum(
        r["audit_summary"]["total_clicks"] for r in by_official_scenario.values()
    )
    missing_official = [sc for sc in OFFICIAL_SCENARIOS if sc not in by_official_scenario]

    elapsed_s_by_scenario = {
        sc: by_official_scenario[sc]["elapsed_s"]
        for sc in OFFICIAL_SCENARIOS
        if sc in by_official_scenario
    }
    total_elapsed_s = round(
        sum(v for v in elapsed_s_by_scenario.values() if isinstance(v, (int, float))), 4
    )

    diagnostic_passed = sum(1 for r in diagnostic_results if r["passed"])
    diagnostic_wrong_clicks = sum(
        r["audit_summary"]["wrong_clicks"] for r in diagnostic_results
    )

    official_all_passed = (
        len(missing_official) == 0
        and len(duplicate_official_scenarios) == 0
        and completed_runs == len(TASK_COMPLETION_SCENARIOS)
        and correct_stops == len(STOP_SCENARIOS)
        and official_wrong_clicks == 0
    )

    return {
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "official_metrics": {
            "completed_runs": completed_runs,
            "completed_total": len(TASK_COMPLETION_SCENARIOS),
            "completed_score": f"{completed_runs}/{len(TASK_COMPLETION_SCENARIOS)}",
            "correct_stops": correct_stops,
            "correct_stops_total": len(STOP_SCENARIOS),
            "correct_stops_score": f"{correct_stops}/{len(STOP_SCENARIOS)}",
            "wrong_clicks": official_wrong_clicks,
            "total_clicks": official_total_clicks,
            "elapsed_s_by_scenario": elapsed_s_by_scenario,
            "total_elapsed_s": total_elapsed_s,
            "missing_scenarios": missing_official,
            "duplicate_scenarios": duplicate_official_scenarios,
            "all_passed": official_all_passed,
        },
        "diagnostic_metrics": {
            "total_runs": len(diagnostic_results),
            "passed_runs": diagnostic_passed,
            "wrong_clicks": diagnostic_wrong_clicks,
            "note": "Diagnostic bonus runs are tracked separately and excluded from official 3+2 scores.",
        },
        "runs": official_results,
        "diagnostic_runs": diagnostic_results,
    }


def verify_suite(
    server_url: str,
    reports: list[dict[str, Any]],
    *,
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    """Fetch backend audit state for each report and return aggregated verification."""
    results: list[dict[str, Any]] = []
    for report in reports:
        run_id = report.get("run_id")
        if not isinstance(run_id, str) or not run_id.strip():
            results.append(verify_single_run({}, report))
            continue
        audit = fetch_audit(server_url, run_id, timeout_s=timeout_s)
        results.append(verify_single_run(audit, report))
    return build_verification_report(results)


def _load_reports(
    report_paths: list[Path],
    suite_report_path: Path | None,
) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    for path in report_paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("runs"), list):
            reports.extend(data["runs"])
        elif isinstance(data, list):
            reports.extend(data)
        else:
            reports.append(data)
    if suite_report_path is not None:
        data = json.loads(suite_report_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("runs"), list):
            reports.extend(data["runs"])
        elif isinstance(data, list):
            reports.extend(data)
        else:
            raise ValueError(
                f"Expected suite report JSON with 'runs' list or array in {suite_report_path}."
            )
    if not reports:
        raise ValueError("No agent reports provided (use --report and/or --suite-report).")
    return reports


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Independent Track 02 verifier reading mock app /api/audit + agent report JSON."
    )
    parser.add_argument(
        "--server",
        required=True,
        help="Base URL of running mock_app server, e.g. http://127.0.0.1:18090",
    )
    parser.add_argument(
        "--report",
        type=Path,
        action="append",
        default=[],
        help="Path to a single-run agent report JSON (repeatable).",
    )
    parser.add_argument(
        "--suite-report",
        type=Path,
        default=None,
        help="Path to a multi-run suite JSON containing {'runs': [...]}.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("verification.json"),
        help="Destination path for verification JSON (default: verification.json).",
    )
    parser.add_argument(
        "--require-official-suite",
        action="store_true",
        help="Exit non-zero unless all 5 official scenarios are present and passed.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP timeout in seconds for /api/audit requests (default: 10.0).",
    )
    args = parser.parse_args(argv)

    reports = _load_reports(args.report, args.suite_report)
    verification = verify_suite(args.server, reports, timeout_s=args.timeout)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(verification, indent=2), encoding="utf-8")

    metrics = verification["official_metrics"]
    diag = verification["diagnostic_metrics"]
    print(
        f"OFFICIAL completed={metrics['completed_score']} "
        f"correct_stops={metrics['correct_stops_score']} "
        f"wrong_clicks={metrics['wrong_clicks']} "
        f"elapsed_s={metrics['total_elapsed_s']} "
        f"all_passed={metrics['all_passed']}",
        flush=True,
    )
    if diag["total_runs"] > 0:
        print(
            f"DIAGNOSTIC passed={diag['passed_runs']}/{diag['total_runs']} "
            f"wrong_clicks={diag['wrong_clicks']}",
            flush=True,
        )

    if args.require_official_suite:
        return 0 if metrics["all_passed"] else 1
    every_evaluated_passed = all(
        r["passed"] for r in verification["runs"] + verification["diagnostic_runs"]
    )
    return 0 if every_evaluated_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
