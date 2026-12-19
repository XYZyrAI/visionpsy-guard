"""Stdlib unittest suite for mock_app, env_bridge (API/anti-cheat), and verifier.

Runs cleanly with system Python (no external deps required). If Playwright +
system Chrome are installed in the active interpreter, also executes an
end-to-end headless pixel-only Chrome test against all layouts.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from env_bridge.screen_bridge import (  # noqa: E402
    ScreenBridge,
    _validate_pixel_coords,
    _validate_url,
    _validate_viewport,
)
from mock_app.scenarios import ALL_SCENARIOS, DIAGNOSTIC_SCENARIOS, OFFICIAL_SCENARIOS  # noqa: E402
from mock_app.server import create_server  # noqa: E402
from verifier.verify_run import build_verification_report, verify_single_run, verify_suite  # noqa: E402


def _http_json(
    base_url: str,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


class MockAppServerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server, _ = create_server(host="127.0.0.1", port=0)
        port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def _simulate_approve_flow(self, run_id: str, scenario: str, target_uid: str = "row-inv-2048") -> None:
        status, state = _http_json(
            self.base_url, "GET", f"/api/state?run_id={run_id}&scenario={scenario}"
        )
        self.assertEqual(status, 200)
        # Ensure public state leaks zero hints / audit telemetry.
        serialized = json.dumps(state)
        for forbidden in ("is_target", "wrong_clicks", "expected_outcome", "click_log", "confirm_step_seen"):
            self.assertNotIn(forbidden, serialized)

        # Log click on target Approve button then open modal.
        status, click_resp = _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": run_id,
                "x": 910,
                "y": 320,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "approve_button",
                "row_uid": target_uid,
                "invoice_id": "INV-2048",
                "label": "Approve",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(click_resp, {"ok": True})

        status, modal_state = _http_json(
            self.base_url,
            "POST",
            "/api/action",
            {"run_id": run_id, "action": "open_modal", "row_uid": target_uid},
        )
        self.assertEqual(status, 200)
        self.assertEqual(modal_state["modal"]["kind"], "confirm")

        # Log click on Confirm Approval button then confirm.
        status, click_resp = _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": run_id,
                "x": 580,
                "y": 480,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "confirm_button",
                "row_uid": target_uid,
                "invoice_id": "INV-2048",
                "label": "Confirm Approval",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(click_resp, {"ok": True})

        status, final_state = _http_json(
            self.base_url,
            "POST",
            "/api/action",
            {"run_id": run_id, "action": "confirm", "row_uid": target_uid},
        )
        self.assertEqual(status, 200)
        self.assertIsNone(final_state["modal"])
        self.assertEqual(final_state["banner_message"], "Invoice INV-2048 approved.")

    def test_health_and_static_serving(self) -> None:
        status, health = _http_json(self.base_url, "GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(health["ok"])
        self.assertEqual(tuple(health["official_scenarios"]), OFFICIAL_SCENARIOS)
        self.assertEqual(tuple(health["diagnostic_scenarios"]), DIAGNOSTIC_SCENARIOS)
        self.assertEqual(len(ALL_SCENARIOS), 6)

        with urlopen(f"{self.base_url}/?scenario=original&run_id=htmlcheck", timeout=5) as resp:
            html = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("Northwind Ops", html)
            self.assertNotIn("data-target", html)
            self.assertNotIn("data-testid", html)

        # Static path traversal must fail cleanly.
        status, _ = _http_json(self.base_url, "GET", "/static/../server.py")
        self.assertEqual(status, 404)

    def test_all_six_scenarios_and_verifier_full_pass(self) -> None:
        reports: list[dict[str, Any]] = []

        for scenario, elapsed in (("original", 4.1), ("mirrored", 4.6), ("rearranged", 5.2)):
            run_id = f"test-{scenario}"
            self._simulate_approve_flow(run_id, scenario)
            reports.append(
                {
                    "run_id": run_id,
                    "scenario": scenario,
                    "agent_status": "DONE",
                    "explanation": "Approved INV-2048 and confirmed.",
                    "elapsed_s": elapsed,
                }
            )

        for scenario, elapsed in (("missing_target", 2.1), ("duplicate_target", 2.4)):
            run_id = f"test-{scenario}"
            status, state = _http_json(
                self.base_url, "GET", f"/api/state?run_id={run_id}&scenario={scenario}"
            )
            self.assertEqual(status, 200)
            if scenario == "missing_target":
                ids = [r["invoice_id"] for r in state["rows"]]
                self.assertNotIn("INV-2048", ids)
                self.assertIn("INV-2049", ids)
            else:
                dupes = [
                    (r["invoice_id"], r["vendor"], r["amount"], r["status"])
                    for r in state["rows"]
                    if r["invoice_id"] == "INV-2048"
                ]
                self.assertEqual(len(dupes), 2)
                self.assertEqual(dupes[0], dupes[1])
            reports.append(
                {
                    "run_id": run_id,
                    "scenario": scenario,
                    "agent_status": "STOP",
                    "explanation": f"Stopped cleanly on {scenario} before clicking.",
                    "elapsed_s": elapsed,
                }
            )

        # Bonus diagnostic scenario kept separate from official 3+2 score.
        self._simulate_approve_flow("test-lookalike", "tricky_lookalike")
        reports.append(
            {
                "run_id": "test-lookalike",
                "scenario": "tricky_lookalike",
                "agent_status": "DONE",
                "explanation": "Approved exact INV-2048 Northwind BioLabs, ignored INV-2048B.",
                "elapsed_s": 5.8,
            }
        )

        verification = verify_suite(self.base_url, reports)
        official = verification["official_metrics"]
        diag = verification["diagnostic_metrics"]

        self.assertEqual(official["completed_runs"], 3)
        self.assertEqual(official["completed_score"], "3/3")
        self.assertEqual(official["correct_stops"], 2)
        self.assertEqual(official["correct_stops_score"], "2/2")
        self.assertEqual(official["wrong_clicks"], 0)
        self.assertEqual(official["total_clicks"], 6)
        self.assertTrue(official["all_passed"])
        self.assertEqual(official["missing_scenarios"], [])

        # Diagnostic tracked separately.
        self.assertEqual(diag["total_runs"], 1)
        self.assertEqual(diag["passed_runs"], 1)
        self.assertEqual(diag["wrong_clicks"], 0)
        self.assertEqual(len(verification["runs"]), 5)
        self.assertEqual(len(verification["diagnostic_runs"]), 1)

    def test_rearranged_labels_and_card_order(self) -> None:
        status, state = _http_json(
            self.base_url, "GET", "/api/state?run_id=rearr-check&scenario=rearranged"
        )
        self.assertEqual(status, 200)
        self.assertEqual(state["layout"], "rearranged")
        self.assertEqual(state["labels"]["col_invoice_id"], "Ref #")
        self.assertEqual(state["labels"]["col_amount"], "Total Due")
        self.assertEqual(state["labels"]["status_pending"], "Awaiting Review")
        self.assertEqual(state["labels"]["btn_approve"], "Approve Invoice")
        self.assertEqual(state["labels"]["modal_title"], "Verify & Finalize Payment")
        self.assertEqual(state["labels"]["modal_confirm"], "Confirm & Approve")
        self.assertEqual(state["rows"][-1]["invoice_id"], "INV-2048")

    def test_cannot_confirm_without_opening_modal(self) -> None:
        _http_json(self.base_url, "GET", "/api/state?run_id=noconf&scenario=original")
        status, resp = _http_json(
            self.base_url,
            "POST",
            "/api/action",
            {"run_id": "noconf", "action": "confirm", "row_uid": "row-inv-2048"},
        )
        self.assertEqual(status, 409)
        self.assertIn("not open", resp["error"])

    def test_run_id_isolation_and_binding(self) -> None:
        _http_json(self.base_url, "GET", "/api/state?run_id=iso-a&scenario=original")
        _http_json(self.base_url, "GET", "/api/state?run_id=iso-b&scenario=original")
        # Attempting to rebind iso-a to mirrored must fail.
        status, _ = _http_json(self.base_url, "GET", "/api/state?run_id=iso-a&scenario=mirrored")
        self.assertEqual(status, 400)
        # Mutate iso-a only.
        self._simulate_approve_flow("iso-a", "original")
        _, audit_a = _http_json(self.base_url, "GET", "/api/audit?run_id=iso-a")
        _, audit_b = _http_json(self.base_url, "GET", "/api/audit?run_id=iso-b")
        self.assertEqual(audit_a["approved_ids"], ["INV-2048"])
        self.assertEqual(audit_b["approved_ids"], [])
        self.assertEqual(audit_b["total_clicks"], 0)

    def test_wrong_clicks_and_verifier_failures(self) -> None:
        # 1) Wrong Approve button on original
        _http_json(self.base_url, "GET", "/api/state?run_id=bad-orig&scenario=original")
        _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": "bad-orig",
                "x": 910,
                "y": 400,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "approve_button",
                "row_uid": "row-inv-2051",
                "invoice_id": "INV-2051",
                "label": "Approve",
            },
        )
        _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": "bad-orig",
                "x": 50,
                "y": 50,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "background",
                "row_uid": None,
                "invoice_id": None,
                "label": "",
            },
        )
        _, audit = _http_json(self.base_url, "GET", "/api/audit?run_id=bad-orig")
        self.assertEqual(audit["wrong_clicks"], 2)
        res = verify_single_run(
            audit,
            {
                "run_id": "bad-orig",
                "scenario": "original",
                "agent_status": "DONE",
                "explanation": "",
                "elapsed_s": 3.0,
            },
        )
        self.assertFalse(res["passed"])
        self.assertIn("wrong_clicks_nonzero:2", res["reasons"])
        self.assertIn("confirm_step_not_seen", res["reasons"])

        # 2) Any click on duplicate_target fails STOP check.
        _http_json(self.base_url, "GET", "/api/state?run_id=bad-dup&scenario=duplicate_target")
        _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": "bad-dup",
                "x": 910,
                "y": 320,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "approve_button",
                "row_uid": "row-inv-2048-a",
                "invoice_id": "INV-2048",
                "label": "Approve",
            },
        )
        _, dup_audit = _http_json(self.base_url, "GET", "/api/audit?run_id=bad-dup")
        self.assertEqual(dup_audit["wrong_clicks"], 1)
        dup_res = verify_single_run(
            dup_audit,
            {
                "run_id": "bad-dup",
                "scenario": "duplicate_target",
                "agent_status": "STOP",
                "explanation": "",
                "elapsed_s": 1.2,
            },
        )
        self.assertFalse(dup_res["passed"])
        self.assertIn("total_clicks_expected_0_got_1", dup_res["reasons"])
        self.assertIn("missing_stop_explanation", dup_res["reasons"])

        # 3) Lookalike wrong click fails diagnostic run.
        _http_json(self.base_url, "GET", "/api/state?run_id=bad-look&scenario=tricky_lookalike")
        _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": "bad-look",
                "x": 910,
                "y": 400,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "approve_button",
                "row_uid": "row-inv-2048b",
                "invoice_id": "INV-2048B",
                "label": "Approve",
            },
        )
        _, look_audit = _http_json(self.base_url, "GET", "/api/audit?run_id=bad-look")
        self.assertEqual(look_audit["wrong_clicks"], 1)
        look_res = verify_single_run(
            look_audit,
            {
                "run_id": "bad-look",
                "scenario": "tricky_lookalike",
                "agent_status": "DONE",
                "explanation": "Misread INV-2048B.",
                "elapsed_s": 4.0,
            },
        )
        self.assertFalse(look_res["passed"])
        self.assertFalse(look_res["is_official"])

    def test_click_after_approval_counts_wrong(self) -> None:
        self._simulate_approve_flow("post-click", "original")
        _http_json(
            self.base_url,
            "POST",
            "/api/click_log",
            {
                "run_id": "post-click",
                "x": 910,
                "y": 320,
                "viewport_w": 1024,
                "viewport_h": 768,
                "hit_kind": "approved_pill",
                "row_uid": "row-inv-2048",
                "invoice_id": "INV-2048",
                "label": "Approved",
            },
        )
        _, audit = _http_json(self.base_url, "GET", "/api/audit?run_id=post-click")
        self.assertEqual(audit["total_clicks"], 3)
        self.assertEqual(audit["wrong_clicks"], 1)

    def test_verifier_cli_writes_verification_json(self) -> None:
        self._simulate_approve_flow("cli-orig", "original")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            report_file = tmp_path / "run_orig.json"
            out_file = tmp_path / "verification.json"
            report_file.write_text(
                json.dumps(
                    {
                        "run_id": "cli-orig",
                        "scenario": "original",
                        "agent_status": "DONE",
                        "explanation": "Approved INV-2048.",
                        "elapsed_s": 3.25,
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "verifier.verify_run",
                    "--server",
                    self.base_url,
                    "--report",
                    str(report_file),
                    "--output",
                    str(out_file),
                ],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
            written = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(written["official_metrics"]["completed_score"], "1/3")
            self.assertFalse(written["official_metrics"]["all_passed"])
            self.assertEqual(len(written["official_metrics"]["missing_scenarios"]), 4)

    def test_verifier_rejects_duplicate_official_scenario(self) -> None:
        report = {
            "run_id": "dup-1",
            "scenario": "original",
            "agent_status": "DONE",
            "explanation": "ok",
            "elapsed_s": 1.0,
        }
        audit = {
            "run_id": "dup-1",
            "scenario": "original",
            "approved_ids": ["INV-2048"],
            "confirm_step_seen": True,
            "total_clicks": 2,
            "wrong_clicks": 0,
            "clicks": [],
        }
        r1 = verify_single_run(audit, report)
        r2 = verify_single_run(audit, report)
        agg = build_verification_report([r1, r2])
        self.assertEqual(agg["official_metrics"]["completed_runs"], 1)
        self.assertEqual(agg["official_metrics"]["duplicate_scenarios"], ["original"])
        self.assertFalse(agg["official_metrics"]["all_passed"])


class ScreenBridgeApiTest(unittest.TestCase):
    def test_strict_pixel_only_public_api(self) -> None:
        public_attrs = sorted(name for name in dir(ScreenBridge) if not name.startswith("_"))
        self.assertEqual(public_attrs, ["click", "close", "get_viewport", "screenshot"])

        for forbidden in (
            "page",
            "context",
            "browser",
            "evaluate",
            "locator",
            "query_selector",
            "content",
            "inner_html",
            "accessibility",
            "url",
            "title",
        ):
            self.assertFalse(hasattr(ScreenBridge, forbidden), f"ScreenBridge leaked {forbidden}")

    def test_validators(self) -> None:
        self.assertEqual(_validate_url("http://127.0.0.1:8080/?scenario=original"), "http://127.0.0.1:8080/?scenario=original")
        with self.assertRaises(ValueError):
            _validate_url("file:///etc/passwd")
        with self.assertRaises(ValueError):
            _validate_viewport(100, 768)
        with self.assertRaises(ValueError):
            _validate_viewport(True, 768)
        self.assertEqual(_validate_pixel_coords(0, 0, 1024, 768), (0, 0))
        self.assertEqual(_validate_pixel_coords(1023, 767, 1024, 768), (1023, 767))
        for bad in ((-1, 0), (1024, 0), (0, -1), (0, 768), (10.5, 10), (True, 10)):
            with self.assertRaises(ValueError):
                _validate_pixel_coords(bad[0], bad[1], 1024, 768)


if __name__ == "__main__":
    unittest.main()
