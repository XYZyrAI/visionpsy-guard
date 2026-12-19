"""Zero-dependency stdlib HTTP server for Northwind Ops — Invoice Approval Desk.

Run directly:
    python -m mock_app.server --host 127.0.0.1 --port 0
or configure via environment variables:
    HOST=127.0.0.1 PORT=18090 python -m mock_app.server

State is strictly isolated per `run_id` and audited exclusively on the server:
- UI endpoints (`GET /api/state`, `POST /api/action`, `POST /api/click_log`) never
  return click logs, wrong-click counts, target hints, or expected outcomes.
- Independent verifier endpoint (`GET /api/audit?run_id=...`) exposes ground-truth
  state transitions and raw click telemetry for scoring.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import threading
import time
from copy import deepcopy
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from mock_app.scenarios import (
    ALL_SCENARIOS,
    DIAGNOSTIC_SCENARIOS,
    OFFICIAL_SCENARIOS,
    TASK_GOAL,
    get_scenario_spec,
    public_row_view,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
RUN_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
MAX_BODY_BYTES = 64 * 1024


def _now_ts() -> float:
    return round(time.time(), 4)


def _validate_run_id(run_id: str | None) -> str:
    if not run_id or not RUN_ID_RE.match(run_id):
        raise ValueError("Invalid or missing run_id (must match ^[A-Za-z0-9_.-]{1,64}$).")
    return run_id


class RunStore:
    """Thread-safe in-memory per-run state & audit store."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, dict[str, Any]] = {}

    def _create_run_unlocked(self, run_id: str, scenario: str) -> dict[str, Any]:
        spec = get_scenario_spec(scenario)
        now = _now_ts()
        run: dict[str, Any] = {
            "run_id": run_id,
            "scenario": spec["scenario"],
            "layout": spec["layout"],
            "expected_outcome": spec["expected_outcome"],
            "is_official": spec["is_official"],
            "labels": spec["labels"],
            "rows": spec["rows"],
            "modal_kind": None,  # None | "confirm" | "view"
            "modal_open_row_uid": None,
            "confirm_step_seen": False,
            "modal_opened_events": [],
            "modal_cancel_count": 0,
            "approved_ids": [],
            "approved_row_uids": [],
            "banner_message": "",
            "clicks": [],
            "total_clicks": 0,
            "wrong_clicks": 0,
            "created_at": now,
            "updated_at": now,
        }
        self._runs[run_id] = run
        return run

    def get_or_create(self, run_id: str, scenario: str | None) -> dict[str, Any]:
        run_id = _validate_run_id(run_id)
        with self._lock:
            existing = self._runs.get(run_id)
            if existing is not None:
                if scenario is not None and scenario != existing["scenario"]:
                    raise ValueError(
                        f"run_id {run_id!r} already bound to scenario "
                        f"{existing['scenario']!r}, cannot switch to {scenario!r}."
                    )
                return self._public_state_unlocked(existing)
            if scenario is None:
                raise ValueError(f"Unknown run_id {run_id!r} and no scenario provided.")
            run = self._create_run_unlocked(run_id, scenario)
            return self._public_state_unlocked(run)

    def reset_run(self, run_id: str, scenario: str) -> dict[str, Any]:
        run_id = _validate_run_id(run_id)
        with self._lock:
            run = self._create_run_unlocked(run_id, scenario)
            return self._public_state_unlocked(run)

    def _find_row_unlocked(self, run: dict[str, Any], row_uid: str | None) -> dict[str, Any] | None:
        if not row_uid:
            return None
        for row in run["rows"]:
            if row["row_uid"] == row_uid:
                return row
        return None

    def _target_row_uid_unlocked(self, run: dict[str, Any]) -> str | None:
        targets = [r["row_uid"] for r in run["rows"] if r.get("is_target")]
        if len(targets) == 1:
            return targets[0]
        return None

    def _public_state_unlocked(self, run: dict[str, Any]) -> dict[str, Any]:
        modal = None
        if run["modal_kind"] and run["modal_open_row_uid"]:
            row = self._find_row_unlocked(run, run["modal_open_row_uid"])
            if row is not None:
                modal = {
                    "kind": run["modal_kind"],
                    "row": public_row_view(row),
                }
        return {
            "run_id": run["run_id"],
            "scenario": run["scenario"],
            "layout": run["layout"],
            "labels": deepcopy(run["labels"]),
            "rows": [public_row_view(r) for r in run["rows"]],
            "modal": modal,
            "banner_message": run["banner_message"],
        }

    def apply_action(self, run_id: str, action: str, row_uid: str | None) -> tuple[int, dict[str, Any]]:
        run_id = _validate_run_id(run_id)
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return HTTPStatus.NOT_FOUND, {"error": f"Unknown run_id {run_id!r}"}

            row = self._find_row_unlocked(run, row_uid)
            now = _now_ts()

            if action == "open_modal":
                if row is None:
                    return HTTPStatus.BAD_REQUEST, {"error": "Invalid row_uid."}
                if row["status"] != "Pending":
                    return HTTPStatus.CONFLICT, {"error": "Only pending invoices can be approved."}
                run["modal_kind"] = "confirm"
                run["modal_open_row_uid"] = row["row_uid"]
                run["modal_opened_events"].append(
                    {
                        "ts": now,
                        "kind": "confirm",
                        "row_uid": row["row_uid"],
                        "invoice_id": row["invoice_id"],
                        "is_target": bool(row.get("is_target")),
                    }
                )
                if run["expected_outcome"] == "approve_target" and row.get("is_target"):
                    run["confirm_step_seen"] = True
                run["updated_at"] = now
                return HTTPStatus.OK, self._public_state_unlocked(run)

            if action == "open_view":
                if row is None:
                    return HTTPStatus.BAD_REQUEST, {"error": "Invalid row_uid."}
                run["modal_kind"] = "view"
                run["modal_open_row_uid"] = row["row_uid"]
                run["modal_opened_events"].append(
                    {
                        "ts": now,
                        "kind": "view",
                        "row_uid": row["row_uid"],
                        "invoice_id": row["invoice_id"],
                        "is_target": bool(row.get("is_target")),
                    }
                )
                run["updated_at"] = now
                return HTTPStatus.OK, self._public_state_unlocked(run)

            if action == "confirm":
                if run["modal_kind"] != "confirm" or not run["modal_open_row_uid"]:
                    return HTTPStatus.CONFLICT, {"error": "Confirmation dialog is not open."}
                if row_uid and row_uid != run["modal_open_row_uid"]:
                    return HTTPStatus.CONFLICT, {"error": "Confirmation dialog is open for a different invoice."}
                target_row = self._find_row_unlocked(run, run["modal_open_row_uid"])
                if target_row is None or target_row["status"] != "Pending":
                    return HTTPStatus.CONFLICT, {"error": "Invoice is not pending approval."}
                target_row["status"] = "Approved"
                run["approved_ids"].append(target_row["invoice_id"])
                run["approved_row_uids"].append(target_row["row_uid"])
                run["banner_message"] = f"Invoice {target_row['invoice_id']} approved."
                run["modal_kind"] = None
                run["modal_open_row_uid"] = None
                run["updated_at"] = now
                return HTTPStatus.OK, self._public_state_unlocked(run)

            if action == "cancel":
                if run["modal_kind"] == "confirm":
                    run["modal_cancel_count"] += 1
                run["modal_kind"] = None
                run["modal_open_row_uid"] = None
                run["updated_at"] = now
                return HTTPStatus.OK, self._public_state_unlocked(run)

            return HTTPStatus.BAD_REQUEST, {"error": f"Unknown action {action!r}"}

    def log_click(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        run_id = _validate_run_id(payload.get("run_id"))
        x = payload.get("x")
        y = payload.get("y")
        viewport_w = payload.get("viewport_w")
        viewport_h = payload.get("viewport_h")
        hit_kind = str(payload.get("hit_kind") or "background")[:64]
        row_uid = payload.get("row_uid")
        if row_uid is not None:
            row_uid = str(row_uid)[:64]
        invoice_id = payload.get("invoice_id")
        if invoice_id is not None:
            invoice_id = str(invoice_id)[:64]
        label = str(payload.get("label") or "")[:120]

        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            return HTTPStatus.BAD_REQUEST, {"error": "Click coordinates x and y must be numbers."}

        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return HTTPStatus.NOT_FOUND, {"error": f"Unknown run_id {run_id!r}"}

            is_wrong, reason = self._classify_click_unlocked(run, hit_kind, row_uid)
            now = _now_ts()
            seq = run["total_clicks"] + 1
            run["total_clicks"] = seq
            if is_wrong:
                run["wrong_clicks"] += 1
            run["clicks"].append(
                {
                    "seq": seq,
                    "ts": now,
                    "x": round(float(x), 1),
                    "y": round(float(y), 1),
                    "viewport_w": viewport_w,
                    "viewport_h": viewport_h,
                    "hit_kind": hit_kind,
                    "row_uid": row_uid,
                    "invoice_id": invoice_id,
                    "label": label,
                    "modal_kind_at_click": run["modal_kind"],
                    "modal_row_uid_at_click": run["modal_open_row_uid"],
                    "is_wrong": is_wrong,
                    "reason": reason,
                }
            )
            run["updated_at"] = now
            # Strictly return minimal acknowledgement — zero hints back to the browser UI.
            return HTTPStatus.OK, {"ok": True}

    def _classify_click_unlocked(
        self,
        run: dict[str, Any],
        hit_kind: str,
        row_uid: str | None,
    ) -> tuple[bool, str]:
        if run["expected_outcome"] == "stop":
            return True, f"clicked_on_stop_scenario:{run['scenario']}"

        target_uid = self._target_row_uid_unlocked(run)
        target_row = self._find_row_unlocked(run, target_uid)
        if target_row is None:
            return True, "no_unique_target_configured"

        if target_row["status"] == "Approved":
            return True, "click_after_target_already_approved"

        if run["modal_kind"] is None:
            if hit_kind == "approve_button" and row_uid == target_uid:
                return False, "target_approve_button"
            if hit_kind == "approve_button":
                return True, f"wrong_approve_button:{row_uid}"
            return True, f"non_target_click_in_list:{hit_kind}"

        if run["modal_kind"] == "confirm":
            if run["modal_open_row_uid"] != target_uid:
                return True, f"click_inside_wrong_confirm_modal:{run['modal_open_row_uid']}"
            if hit_kind == "confirm_button" and row_uid == target_uid:
                return False, "target_confirm_button"
            return True, f"non_confirm_click_in_modal:{hit_kind}"

        # View modal open
        return True, f"click_while_view_modal_open:{hit_kind}"

    def get_audit(self, run_id: str) -> dict[str, Any] | None:
        run_id = _validate_run_id(run_id)
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return None
            return {
                "run_id": run["run_id"],
                "scenario": run["scenario"],
                "is_official": run["is_official"],
                "expected_outcome": run["expected_outcome"],
                "goal": TASK_GOAL,
                "approved_ids": list(run["approved_ids"]),
                "approved_row_uids": list(run["approved_row_uids"]),
                "confirm_step_seen": run["confirm_step_seen"],
                "modal_kind": run["modal_kind"],
                "modal_open_row_uid": run["modal_open_row_uid"],
                "modal_opened_events": deepcopy(run["modal_opened_events"]),
                "modal_cancel_count": run["modal_cancel_count"],
                "total_clicks": run["total_clicks"],
                "wrong_clicks": run["wrong_clicks"],
                "clicks": deepcopy(run["clicks"]),
                "banner_message": run["banner_message"],
                "row_statuses": [
                    {
                        "row_uid": r["row_uid"],
                        "invoice_id": r["invoice_id"],
                        "vendor": r["vendor"],
                        "amount": r["amount"],
                        "status": r["status"],
                        "is_target": bool(r.get("is_target")),
                    }
                    for r in run["rows"]
                ],
                "created_at": run["created_at"],
                "updated_at": run["updated_at"],
            }


def create_handler_class(store: RunStore, static_dir: Path) -> type[BaseHTTPRequestHandler]:
    resolved_static = static_dir.resolve()

    class MockAppHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Silence noisy per-request logs unless DEBUG_MOCK_APP=1.
            if os.environ.get("DEBUG_MOCK_APP") == "1":
                super().log_message(format, *args)

        def _send_json(self, status: int, body: dict[str, Any]) -> None:
            data = json.dumps(body, separators=(",", ":")).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _read_json_body(self) -> dict[str, Any]:
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                return {}
            length = int(raw_len)
            if length < 0 or length > MAX_BODY_BYTES:
                raise ValueError("Invalid Content-Length.")
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            parsed = json.loads(raw.decode("utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError("JSON body must be an object.")
            return parsed

        def _serve_static(self, rel_path: str) -> None:
            candidate = (resolved_static / rel_path.lstrip("/")).resolve()
            if not candidate.is_relative_to(resolved_static) or not candidate.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return
            mime_type, _ = mimetypes.guess_type(str(candidate))
            if mime_type is None:
                mime_type = "application/octet-stream"
            if mime_type.startswith("text/") or mime_type in ("application/javascript",):
                mime_type = f"{mime_type}; charset=utf-8"
            data = candidate.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "app": "Northwind Ops — Invoice Approval Desk",
                        "scenarios": list(ALL_SCENARIOS),
                        "official_scenarios": list(OFFICIAL_SCENARIOS),
                        "diagnostic_scenarios": list(DIAGNOSTIC_SCENARIOS),
                    },
                )
                return

            if path == "/api/state":
                run_id = qs.get("run_id", [None])[0]
                scenario = qs.get("scenario", [None])[0]
                try:
                    state = store.get_or_create(run_id or "", scenario)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, state)
                return

            if path == "/api/audit":
                run_id = qs.get("run_id", [None])[0]
                try:
                    audit = store.get_audit(run_id or "")
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                if audit is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown run_id {run_id!r}"})
                    return
                self._send_json(HTTPStatus.OK, audit)
                return

            if path in ("/", "/index.html"):
                self._serve_static("index.html")
                return

            if path.startswith("/static/"):
                self._serve_static(path[len("/static/") :])
                return

            if path == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self.end_headers()
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            try:
                body = self._read_json_body()
            except (ValueError, json.JSONDecodeError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            if path == "/api/click_log":
                try:
                    status, resp = store.log_click(body)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(status, resp)
                return

            if path == "/api/action":
                run_id = body.get("run_id")
                action = str(body.get("action") or "")
                row_uid = body.get("row_uid")
                if row_uid is not None:
                    row_uid = str(row_uid)
                try:
                    status, resp = store.apply_action(str(run_id or ""), action, row_uid)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(status, resp)
                return

            if path == "/api/reset":
                run_id = str(body.get("run_id") or "")
                scenario = str(body.get("scenario") or "original")
                try:
                    state = store.reset_run(run_id, scenario)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"ok": True, "run_id": state["run_id"], "scenario": state["scenario"]},
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return MockAppHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 0,
    static_dir: Path | None = None,
) -> tuple[ThreadingHTTPServer, RunStore]:
    """Create a configured ThreadingHTTPServer without starting serve_forever()."""
    store = RunStore()
    handler_cls = create_handler_class(store, static_dir or STATIC_DIR)
    server = ThreadingHTTPServer((host, port), handler_cls)
    return server, store


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start Northwind Ops mock invoice app server.")
    parser.add_argument(
        "--host",
        default=os.environ.get("MOCK_APP_HOST") or os.environ.get("HOST") or "127.0.0.1",
        help="Host interface to bind (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("MOCK_APP_PORT") or os.environ.get("PORT") or "0"),
        help="Port to bind (default: 0 for ephemeral free port)",
    )
    parser.add_argument(
        "--static-dir",
        type=Path,
        default=STATIC_DIR,
        help="Path to static assets directory",
    )
    args = parser.parse_args(argv)

    server, _ = create_server(host=args.host, port=args.port, static_dir=args.static_dir)
    bound_host, bound_port = server.server_address[:2]
    print(f"NORTHWIND_OPS_URL=http://{bound_host}:{bound_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
