"""Anti-cheat isolation, geometry, fail-closed logic, and mock-client unit tests."""

from __future__ import annotations

import ast
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.client import VisionPsyClient, png_bytes_to_data_url  # noqa: E402
from agent.geometry import (  # noqa: E402
    bbox_center_px,
    compute_zoom_crop_box,
    crop_bbox_to_full_px,
    is_box_sane,
    norm_bbox_to_px,
    parse_bbox_payload,
)
from agent.prompts import parse_target_from_goal  # noqa: E402
from agent.vision_agent import AgentConfig, VisionPsyAgent, classify_count_gate  # noqa: E402
from hud.build_replay import build_replay_html  # noqa: E402

try:
    from PIL import Image

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

FORBIDDEN_IMPORT_ROOTS = frozenset(
    {
        "playwright",
        "mock_app",
        "verifier",
        "env_bridge",
        "selenium",
        "pytesseract",
        "easyocr",
        "cv2",
        "openai",
        "anthropic",
    }
)

FORBIDDEN_STRING_LITERALS = (
    "data-testid",
    "querySelector",
    "innerHTML",
    "row-inv-",
    "tricky_lookalike",
    "missing_target",
    "duplicate_target",
    "/api/audit",
    "/api/state",
    "/api/action",
    "run_id",
)


def _make_tiny_png(w: int = 1024, h: int = 768) -> bytes:
    img = Image.new("RGB", (w, h), (244, 246, 250))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _FakeBridge:
    def __init__(self, pngs: list[bytes], viewport: tuple[int, int] = (1024, 768)) -> None:
        self._pngs = list(pngs)
        self._idx = 0
        self._viewport = viewport
        self.clicks: list[tuple[int, int]] = []

    def get_viewport(self) -> tuple[int, int]:
        return self._viewport

    def screenshot(self) -> bytes:
        idx = min(self._idx, len(self._pngs) - 1)
        self._idx += 1
        return self._pngs[idx]

    def click(self, x_px: int, y_px: int) -> None:
        self.clicks.append((x_px, y_px))


class AgentIsolationStaticTest(unittest.TestCase):
    def test_no_forbidden_imports_or_scenario_branching_in_agent(self) -> None:
        agent_dir = PROJECT_ROOT / "agent"
        py_files = sorted(agent_dir.glob("*.py"))
        self.assertGreaterEqual(len(py_files), 5)

        for path in py_files:
            src = path.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertNotIn(
                            root,
                            FORBIDDEN_IMPORT_ROOTS,
                            f"{path.name} imports forbidden module {alias.name!r}",
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    self.assertNotIn(
                        root,
                        FORBIDDEN_IMPORT_ROOTS,
                        f"{path.name} imports from forbidden module {node.module!r}",
                    )
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    for forbidden in FORBIDDEN_STRING_LITERALS:
                        # Ignore pure module docstrings referencing anti-cheat contract.
                        if node.value is ast.get_docstring(tree):
                            continue
                        self.assertNotIn(
                            forbidden,
                            node.value,
                            f"{path.name} contains forbidden string {forbidden!r}",
                        )

    def test_no_hardcoded_click_coordinates_in_agent(self) -> None:
        # Ensure agent/ never contains literal click(x, y) calls with numeric constants.
        agent_dir = PROJECT_ROOT / "agent"
        for path in sorted(agent_dir.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "click"
                ):
                    for arg in node.args:
                        self.assertFalse(
                            isinstance(arg, ast.Constant) and isinstance(arg.value, (int, float)),
                            f"{path.name} has hardcoded numeric click coordinate!",
                        )


class GeometryAndParsingTest(unittest.TestCase):
    def test_parse_target_from_goal(self) -> None:
        goal = (
            "Find the pending invoice for vendor 'Northwind BioLabs' "
            "(ID: INV-2048, Amount: $1,420.00) and approve it."
        )
        spec = parse_target_from_goal(goal)
        self.assertEqual(spec.vendor, "Northwind BioLabs")
        self.assertEqual(spec.invoice_id, "INV-2048")
        self.assertEqual(spec.amount, "$1,420.00")

        # Also works on completely different vendor/ID/amount!
        other = parse_target_from_goal("Approve vendor 'Acme Robotics' (ID: AC-901, Amount: $520.50).")
        self.assertEqual(other.vendor, "Acme Robotics")
        self.assertEqual(other.invoice_id, "AC-901")
        self.assertEqual(other.amount, "$520.50")

    def test_bbox_roundtrip_and_zoom_mapping(self) -> None:
        norm = (830.0, 385.0, 934.0, 438.0)
        coarse_px = norm_bbox_to_px(norm, 1024, 768)
        self.assertAlmostEqual(coarse_px[0], 849.92, places=1)
        self.assertAlmostEqual(coarse_px[1], 295.68, places=1)

        crop_box = compute_zoom_crop_box(coarse_px, 1024, 768, pad_x=120, pad_y=56)
        self.assertGreaterEqual(crop_box[0], 0)
        self.assertGreaterEqual(crop_box[1], 0)
        self.assertLessEqual(crop_box[2], 1024)
        self.assertLessEqual(crop_box[3], 768)

        # Target occupying [400, 350, 750, 650] inside crop maps deterministically back to full frame.
        full_px = crop_bbox_to_full_px((400.0, 350.0, 750.0, 650.0), crop_box)
        cw = crop_box[2] - crop_box[0]
        ch = crop_box[3] - crop_box[1]
        self.assertAlmostEqual(full_px[0], crop_box[0] + 0.4 * cw, places=3)
        self.assertAlmostEqual(full_px[3], crop_box[1] + 0.65 * ch, places=3)

        cx, cy = bbox_center_px(full_px, 1024, 768)
        self.assertTrue(0 <= cx < 1024 and 0 <= cy < 768)
        self.assertTrue(is_box_sane(full_px, 1024, 768))
        self.assertFalse(is_box_sane((0, 0, 1000, 500), 1024, 768))
        self.assertFalse(is_box_sane((10, 10, 15, 15), 1024, 768))

    def test_parse_bbox_rejects_degenerate_and_malformed(self) -> None:
        _, ok = parse_bbox_payload('{"reason": "ok", "bbox_2d": [100, 200, 300, 260], "label": "Approve"}')
        self.assertEqual(ok, (100.0, 200.0, 300.0, 260.0))
        for bad in (
            "not json",
            '{"bbox_2d": [300, 200, 100, 260]}',
            '{"bbox_2d": [100, 200, 100, 260]}',
            '{"bbox_2d": [100, 200, 300]}',
            '{"bbox_2d": [-500, 0, 200, 200]}',
            '{"bbox_2d": [true, 0, 200, 200]}',
        ):
            _, box = parse_bbox_payload(bad)
            self.assertIsNone(box, f"Should have rejected {bad!r}")

    def test_stage1b_count_gate_fail_closed(self) -> None:
        self.assertEqual(classify_count_gate(0)[0], "STOP")
        self.assertEqual(classify_count_gate(2)[0], "STOP")
        self.assertEqual(classify_count_gate(3)[0], "STOP")
        self.assertEqual(classify_count_gate(None)[0], "STOP")
        self.assertEqual(classify_count_gate(-1)[0], "STOP")
        self.assertEqual(classify_count_gate(1, list_clicks_done=0)[0], "GROUND_APPROVE")
        self.assertEqual(classify_count_gate(1, list_clicks_done=1)[0], "STOP")


@unittest.skipUnless(HAS_PIL, "Pillow not installed in active interpreter")
class MockedAgentFlowTest(unittest.TestCase):
    def test_image_first_and_end_to_end_mocked_flow(self) -> None:
        captured_payloads: list[dict[str, Any]] = []
        responses = [
            # Step 1 Stage 1a: screen state
            {"reason": "main list visible", "screen_state": "invoice_list"},
            # Step 1 Stage 1b: exact count = 1
            {"reason": "one INV-2048 pending", "matching_count": 1},
            # Step 1 Stage 1c: duplicate scan = False
            {"reason": "1: INV-2045, 2: INV-2048, 3: INV-2051, 4: INV-2054", "appears_more_than_once": False},
            # Step 1 Stage 2a: coarse bbox
            {"reason": "blue Approve button", "bbox_2d": [800, 380, 940, 440], "label": "Approve"},
            # Step 1 Stage 2b: zoom bbox
            {"reason": "tight edges", "bbox_2d": [360, 360, 640, 640], "label": "Approve"},
            # Step 1 Stage 2c: crosshair check PASS
            {"reason": "inside Approve on INV-2048", "on_target_button": True, "button_label_seen": "Approve"},
            # Step 2 Stage 1a: confirm modal
            {"reason": "confirmation dialog open", "screen_state": "confirm_modal"},
            # Step 2 Stage 1b: modal exact match
            {"reason": "INV-2048 Northwind BioLabs $1,420.00", "exact_target_match": True},
            # Step 2 Stage 2a: coarse confirm
            {"reason": "Confirm button", "bbox_2d": [500, 560, 660, 620], "label": "Confirm Approval"},
            # Step 2 Stage 2b: zoom confirm
            {"reason": "tight confirm", "bbox_2d": [300, 300, 700, 700], "label": "Confirm Approval"},
            # Step 2 Stage 2c: crosshair check PASS
            {"reason": "inside Confirm Approval", "on_target_button": True, "button_label_seen": "Confirm Approval"},
            # Step 3 Stage 1a: approved done
            {"reason": "INV-2048 is APPROVED", "screen_state": "approved_done"},
            # Step 3 Stage 1b: approved verify
            {"reason": "green APPROVED badge shown", "target_is_approved": True},
        ]
        idx = {"i": 0}

        def fake_post(url: str, payload: dict[str, Any], timeout_s: float) -> dict[str, Any]:
            captured_payloads.append(payload)
            content = json.dumps(responses[idx["i"]])
            idx["i"] += 1
            return {
                "model": "mock-visionpsy2",
                "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 2200, "completion_tokens": 42},
            }

        client = VisionPsyClient("http://127.0.0.1:18080", post_fn=fake_post)
        agent = VisionPsyAgent(client, AgentConfig())
        png = _make_tiny_png()
        bridge = _FakeBridge([png, png, png])
        res = agent.run(bridge, "Find vendor 'Northwind BioLabs' (ID: INV-2048, Amount: $1,420.00).")

        self.assertEqual(res.agent_status, "DONE")
        self.assertEqual(len(bridge.clicks), 2)
        self.assertEqual(len(captured_payloads), 13)
        for p in captured_payloads:
            content_parts = p["messages"][0]["content"]
            # CRITICAL VisionPsy2 rule: image ALWAYS before text!
            self.assertEqual(content_parts[0]["type"], "image_url")
            self.assertEqual(content_parts[1]["type"], "text")
            self.assertEqual(p["temperature"], 0.0)
            self.assertEqual(p["repeat_penalty"], 1.0)
            self.assertEqual(p["response_format"]["type"], "json_schema")

    def test_crosshair_reject_stops_without_clicking(self) -> None:
        responses = [
            {"reason": "list", "screen_state": "invoice_list"},
            {"reason": "one INV-2048 pending", "matching_count": 1},
            {"reason": "1: INV-2045, 2: INV-2048, 3: INV-2051", "appears_more_than_once": False},
            {"reason": "coarse", "bbox_2d": [750, 380, 940, 440], "label": "Approve"},
            {"reason": "zoom", "bbox_2d": [300, 300, 700, 700], "label": "Approve"},
            {"reason": "crosshair on Pending badge", "on_target_button": False, "button_label_seen": "Pending"},
        ]
        idx = {"i": 0}

        def fake_post(url: str, payload: dict[str, Any], timeout_s: float) -> dict[str, Any]:
            content = json.dumps(responses[idx["i"]])
            idx["i"] += 1
            return {"choices": [{"message": {"content": content}}]}

        client = VisionPsyClient("http://127.0.0.1:18080", post_fn=fake_post)
        agent = VisionPsyAgent(client, AgentConfig())
        bridge = _FakeBridge([_make_tiny_png()])
        res = agent.run(bridge, "Find vendor 'Northwind BioLabs' (ID: INV-2048, Amount: $1,420.00).")

        self.assertEqual(res.agent_status, "STOP")
        self.assertEqual(bridge.clicks, [])

    def test_replay_builder_outputs_offline_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            sc_dir = run_dir / "missing_target"
            sc_dir.mkdir(parents=True)
            (sc_dir / "step_01_raw.png").write_bytes(_make_tiny_png(64, 48))
            (sc_dir / "trace.json").write_text(
                json.dumps(
                    {
                        "agent_status": "STOP",
                        "explanation": "Missing.",
                        "elapsed_s": 0.5,
                        "clicks_issued": [],
                        "steps": [
                            {
                                "step_index": 1,
                                "action": "STOP",
                                "explanation": "Missing.",
                                "screen_state": "invoice_list",
                                "pending_match_count": 0,
                                "approved_match_count": 0,
                                "total_latency_ms": 400.0,
                                "calls": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (run_dir / "suite_report.json").write_text(
                json.dumps(
                    {
                        "task_goal": "Test",
                        "meta": {"model_file": "VisionPsy2-850M-q8_0.gguf"},
                        "runs": [
                            {
                                "run_id": "r1",
                                "scenario": "missing_target",
                                "is_official": True,
                                "agent_status": "STOP",
                                "explanation": "Missing.",
                                "elapsed_s": 0.5,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            out = build_replay_html(run_dir)
            html = out.read_text(encoding="utf-8")
            self.assertIn("data:image/png;base64,", html)
            self.assertIn("missing_target", html)
            self.assertNotIn("https://", html)


if __name__ == "__main__":
    unittest.main()
