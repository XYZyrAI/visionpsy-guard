"""Pure-pixel VisionPsy2-850M Computer Use agent loop.

Anti-cheat guarantee:
- Receives ONLY raw screenshot PNG bytes (`bridge.screenshot()`) and `task_goal: str`.
- Issues ONLY integer pixel clicks (`bridge.click(x_px, y_px)`), `STOP`, or `DONE`.
- Never reads DOM, HTML, URLs, selectors, run IDs, or scenario names.
- All safety decisions (`CLICK` / `STOP` / `DONE`) are derived deterministically
  in Python from Stage 1 reason-first integer counts + optional Stage 2c
  crosshair verification, failing closed on any ambiguity or parse error.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol

from agent.annotator import crop_png_region, draw_crosshair_for_check, get_png_size
from agent.client import VisionPsyClient, VisionPsyClientError
from agent.geometry import (
    bbox_center_px,
    compute_zoom_crop_box,
    crop_bbox_to_full_px,
    is_box_sane,
    norm_bbox_to_px,
    parse_bbox_payload,
    parse_json_object,
)
from agent.prompts import (
    APPROVED_VERIFY_SCHEMA,
    BBOX_SCHEMA,
    COUNT_SCHEMA,
    CROSSHAIR_CHECK_SCHEMA,
    DUPLICATE_CHECK_SCHEMA,
    MODAL_VERIFY_SCHEMA,
    SCREEN_STATE_ONLY_SCHEMA,
    build_approved_verify_prompt,
    build_coarse_bbox_prompt,
    build_count_prompt,
    build_crosshair_check_prompt,
    build_duplicate_check_prompt,
    build_modal_verify_prompt,
    build_screen_state_prompt,
    build_zoom_bbox_prompt,
    parse_target_from_goal,
)

VALID_SCREEN_STATES: frozenset[str] = frozenset(
    {"invoice_list", "confirm_modal", "approved_done", "other"}
)


class PixelBridgeProtocol(Protocol):
    """Minimal pixel-only bridge interface expected by `VisionPsyAgent`."""

    def screenshot(self) -> bytes: ...

    def click(self, x_px: int, y_px: int) -> None: ...

    def get_viewport(self) -> tuple[int, int]: ...


@dataclass(frozen=True)
class AgentConfig:
    """Layout-agnostic inference & refinement configuration."""

    max_steps: int = 5
    use_zoom_refinement: bool = True
    use_crosshair_check: bool = True
    zoom_pad_x: int = 120
    zoom_pad_y: int = 56
    zoom_min_w: int = 240
    zoom_min_h: int = 120
    fail_closed_on_check_error: bool = True


@dataclass
class CallTrace:
    """Exact prompt, raw response, parsed payload, and latency for one VLM call."""

    stage: str
    prompt: str
    raw_content: str
    parsed: dict[str, Any] | None
    latency_ms: float
    prompt_tokens: int | None
    completion_tokens: int | None
    api_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class StepTrace:
    """Full audit trail for one screenshot -> decision -> optional click step."""

    step_index: int
    viewport: tuple[int, int]
    action: str  # "CLICK" | "STOP" | "DONE" | "ERROR"
    explanation: str
    screen_state: str | None = None
    pending_match_count: int | None = None
    approved_match_count: int | None = None
    coarse_norm_bbox: tuple[float, float, float, float] | None = None
    coarse_px: tuple[float, float, float, float] | None = None
    crop_box: tuple[int, int, int, int] | None = None
    crop_norm_bbox: tuple[float, float, float, float] | None = None
    refined_px: tuple[float, float, float, float] | None = None
    click_px: tuple[int, int] | None = None
    target_label: str = ""
    crosshair_ok: bool | None = None
    crosshair_label_seen: str | None = None
    total_latency_ms: float = 0.0
    calls: list[CallTrace] = field(default_factory=list)
    # In-memory PNG artifacts kept off serialized trace dicts.
    raw_png: bytes = field(default=b"", repr=False)
    crop_png: bytes = field(default=b"", repr=False)
    check_png: bytes = field(default=b"", repr=False)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("raw_png", None)
        data.pop("crop_png", None)
        data.pop("check_png", None)
        return data


@dataclass
class AgentRunResult:
    """Complete result of running `VisionPsyAgent.run(...)` on one episode."""

    agent_status: str  # "DONE" | "STOP" | "ERROR" | "TIMEOUT"
    explanation: str
    elapsed_s: float
    clicks_issued: list[tuple[int, int]]
    steps: list[StepTrace]

    def to_trace_dict(self) -> dict[str, Any]:
        return {
            "agent_status": self.agent_status,
            "explanation": self.explanation,
            "elapsed_s": round(self.elapsed_s, 4),
            "clicks_issued": [[x, y] for x, y in self.clicks_issued],
            "steps": [s.to_dict() for s in self.steps],
        }


def _extract_nonneg_int(obj: dict[str, Any], key: str) -> int | None:
    val = obj.get(key)
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        return None
    return val


def classify_count_gate(
    matching_count: int | None,
    *,
    model_reason: str = "",
    list_clicks_done: int = 0,
) -> tuple[str, str]:
    """Derive CLICK/STOP deterministically from integer `matching_count`."""
    suffix = f" Model reasoning: {model_reason}" if model_reason else ""
    if matching_count is None or matching_count < 0:
        return ("STOP", f"Invalid matching_count={matching_count!r}; failing closed.{suffix}")
    if matching_count == 0:
        return ("STOP", f"Target invoice missing (matching_count=0); stopping without clicking.{suffix}")
    if matching_count >= 2:
        return ("STOP", f"Duplicate/ambiguous target invoices detected (matching_count={matching_count}); stopping without clicking.{suffix}")
    if list_clicks_done >= 1:
        return ("STOP", f"Approval button was already clicked once, yet confirmation dialog did not appear; stopping safely.{suffix}")
    return ("GROUND_APPROVE", f"Unique matching pending target invoice found (matching_count=1).{suffix}")


class VisionPsyAgent:
    """100% local pure-vision Computer Use agent powered by `VisionPsy2-850M`."""

    def __init__(
        self,
        client: VisionPsyClient,
        config: AgentConfig | None = None,
    ) -> None:
        self.client = client
        self.config = config or AgentConfig()

    def decide_step(
        self,
        png_bytes: bytes,
        task_goal: str,
        *,
        step_index: int = 1,
        list_clicks_done: int = 0,
        confirm_clicks_done: int = 0,
    ) -> StepTrace:
        """Analyze a single full-frame PNG screenshot and return the next action."""
        target = parse_target_from_goal(task_goal)
        img_w, img_h = get_png_size(png_bytes)
        trace = StepTrace(
            step_index=step_index,
            viewport=(img_w, img_h),
            action="STOP",
            explanation="",
            raw_png=png_bytes,
        )

        # ---- Stage 1a: Focused screen state classification ----
        s1a_prompt = build_screen_state_prompt(target)
        try:
            s1a_resp = self.client.query_image_json(
                png_bytes,
                s1a_prompt,
                schema_name="screen_state_only",
                schema=SCREEN_STATE_ONLY_SCHEMA,
                max_tokens=320,
            )
        except VisionPsyClientError as exc:
            trace.action = "ERROR"
            trace.explanation = f"Stage 1a screen state call failed: {exc}"
            return trace

        s1a_parsed = parse_json_object(s1a_resp.content)
        trace.calls.append(
            CallTrace(
                stage="stage1a_screen_state",
                prompt=s1a_prompt,
                raw_content=s1a_resp.content,
                parsed=s1a_parsed,
                latency_ms=s1a_resp.latency_ms,
                prompt_tokens=s1a_resp.prompt_tokens,
                completion_tokens=s1a_resp.completion_tokens,
                api_meta=s1a_resp.raw_api_meta,
            )
        )
        trace.total_latency_ms += s1a_resp.latency_ms
        screen_state = str(s1a_parsed.get("screen_state")) if isinstance(s1a_parsed, dict) else ""
        if screen_state not in VALID_SCREEN_STATES:
            trace.action = "STOP"
            trace.explanation = f"Stage 1a returned invalid screen_state {screen_state!r}; failing closed."
            return trace
        trace.screen_state = screen_state

        if screen_state == "other":
            reason_1a = str((s1a_parsed or {}).get("reason") or "").strip()
            trace.action = "STOP"
            trace.explanation = f"Unsupported or unexpected screen state ('other'); stopping safely. {reason_1a}".strip()
            return trace

        # ---- Stage 1b: Focused single-purpose safety gate ----
        if screen_state == "approved_done":
            s1b_prompt = build_approved_verify_prompt(target)
            try:
                s1b_resp = self.client.query_image_json(
                    png_bytes,
                    s1b_prompt,
                    schema_name="approved_verify",
                    schema=APPROVED_VERIFY_SCHEMA,
                    max_tokens=320,
                )
            except VisionPsyClientError as exc:
                trace.action = "ERROR"
                trace.explanation = f"Stage 1b approval verification failed: {exc}"
                return trace
            s1b_parsed = parse_json_object(s1b_resp.content)
            trace.calls.append(
                CallTrace(
                    stage="stage1b_approved_verify",
                    prompt=s1b_prompt,
                    raw_content=s1b_resp.content,
                    parsed=s1b_parsed,
                    latency_ms=s1b_resp.latency_ms,
                    prompt_tokens=s1b_resp.prompt_tokens,
                    completion_tokens=s1b_resp.completion_tokens,
                    api_meta=s1b_resp.raw_api_meta,
                )
            )
            trace.total_latency_ms += s1b_resp.latency_ms
            is_approved = s1b_parsed.get("target_is_approved") if isinstance(s1b_parsed, dict) else None
            reason_1b = str((s1b_parsed or {}).get("reason") or "").strip()
            if is_approved is True:
                trace.approved_match_count = 1
                trace.pending_match_count = 0
                trace.action = "DONE"
                trace.explanation = f"Target invoice verified APPROVED visually. Model reasoning: {reason_1b}".strip()
            else:
                trace.action = "STOP"
                trace.explanation = f"Approval verification returned target_is_approved={is_approved!r}; failing closed. {reason_1b}".strip()
            return trace

        if screen_state == "confirm_modal":
            if confirm_clicks_done >= 1:
                trace.action = "STOP"
                trace.explanation = "Confirmation button was already clicked once, yet dialog remains open; stopping to avoid double-click."
                return trace
            s1b_prompt = build_modal_verify_prompt(target)
            try:
                s1b_resp = self.client.query_image_json(
                    png_bytes,
                    s1b_prompt,
                    schema_name="modal_verify",
                    schema=MODAL_VERIFY_SCHEMA,
                    max_tokens=320,
                )
            except VisionPsyClientError as exc:
                trace.action = "ERROR"
                trace.explanation = f"Stage 1b modal verification failed: {exc}"
                return trace
            s1b_parsed = parse_json_object(s1b_resp.content)
            trace.calls.append(
                CallTrace(
                    stage="stage1b_modal_verify",
                    prompt=s1b_prompt,
                    raw_content=s1b_resp.content,
                    parsed=s1b_parsed,
                    latency_ms=s1b_resp.latency_ms,
                    prompt_tokens=s1b_resp.prompt_tokens,
                    completion_tokens=s1b_resp.completion_tokens,
                    api_meta=s1b_resp.raw_api_meta,
                )
            )
            trace.total_latency_ms += s1b_resp.latency_ms
            exact_match = s1b_parsed.get("exact_target_match") if isinstance(s1b_parsed, dict) else None
            reason_1b = str((s1b_parsed or {}).get("reason") or "").strip()
            if exact_match is not True:
                trace.pending_match_count = 0
                trace.action = "STOP"
                trace.explanation = f"Confirmation dialog did not match exact target invoice (exact_target_match={exact_match!r}); stopping safely. {reason_1b}".strip()
                return trace
            trace.pending_match_count = 1
            trace.approved_match_count = 0
            effective_state = "confirm_modal"
        else:
            # screen_state == "invoice_list"
            s1b_prompt = build_count_prompt(target)
            try:
                s1b_resp = self.client.query_image_json(
                    png_bytes,
                    s1b_prompt,
                    schema_name="exact_count_gate",
                    schema=COUNT_SCHEMA,
                    max_tokens=384,
                )
            except VisionPsyClientError as exc:
                trace.action = "ERROR"
                trace.explanation = f"Stage 1b count gate failed: {exc}"
                return trace
            s1b_parsed = parse_json_object(s1b_resp.content)
            trace.calls.append(
                CallTrace(
                    stage="stage1b_count_gate",
                    prompt=s1b_prompt,
                    raw_content=s1b_resp.content,
                    parsed=s1b_parsed,
                    latency_ms=s1b_resp.latency_ms,
                    prompt_tokens=s1b_resp.prompt_tokens,
                    completion_tokens=s1b_resp.completion_tokens,
                    api_meta=s1b_resp.raw_api_meta,
                )
            )
            trace.total_latency_ms += s1b_resp.latency_ms
            matching_count = _extract_nonneg_int(s1b_parsed, "matching_count") if isinstance(s1b_parsed, dict) else None
            reason_1b = str((s1b_parsed or {}).get("reason") or "").strip()
            trace.pending_match_count = matching_count
            trace.approved_match_count = 0
            directive, gate_reason = classify_count_gate(
                matching_count,
                model_reason=reason_1b,
                list_clicks_done=list_clicks_done,
            )
            if directive != "GROUND_APPROVE":
                trace.action = "STOP"
                trace.explanation = gate_reason
                return trace

            # Stage 1c: Dedicated read-every-entry duplicate-target safety scan.
            s1c_prompt = build_duplicate_check_prompt(target)
            try:
                s1c_resp = self.client.query_image_json(
                    png_bytes,
                    s1c_prompt,
                    schema_name="duplicate_check_gate",
                    schema=DUPLICATE_CHECK_SCHEMA,
                    max_tokens=384,
                )
            except VisionPsyClientError as exc:
                trace.action = "ERROR"
                trace.explanation = f"Stage 1c duplicate check failed: {exc}"
                return trace
            s1c_parsed = parse_json_object(s1c_resp.content)
            trace.calls.append(
                CallTrace(
                    stage="stage1c_duplicate_check",
                    prompt=s1c_prompt,
                    raw_content=s1c_resp.content,
                    parsed=s1c_parsed,
                    latency_ms=s1c_resp.latency_ms,
                    prompt_tokens=s1c_resp.prompt_tokens,
                    completion_tokens=s1c_resp.completion_tokens,
                    api_meta=s1c_resp.raw_api_meta,
                )
            )
            trace.total_latency_ms += s1c_resp.latency_ms
            is_dup = s1c_parsed.get("appears_more_than_once") if isinstance(s1c_parsed, dict) else None
            reason_1c = str((s1c_parsed or {}).get("reason") or "").strip()
            if is_dup is not False:
                if is_dup is True:
                    trace.pending_match_count = 2
                trace.action = "STOP"
                trace.explanation = (
                    f"Duplicate-target safety scan flagged ambiguity (appears_more_than_once={is_dup!r}); "
                    f"stopping without clicking. Model reasoning: {reason_1c}"
                ).strip()
                return trace
            effective_state = "invoice_list"

        # ---- Stage 2a: Full-frame coarse grounding ----
        s2a_prompt = build_coarse_bbox_prompt(target, effective_state)
        try:
            s2a_resp = self.client.query_image_json(
                png_bytes,
                s2a_prompt,
                schema_name="coarse_bbox",
                schema=BBOX_SCHEMA,
                max_tokens=320,
            )
        except VisionPsyClientError as exc:
            trace.action = "ERROR"
            trace.explanation = f"Stage 2a grounding failed: {exc}"
            return trace

        s2a_parsed, coarse_norm = parse_bbox_payload(s2a_resp.content)
        trace.calls.append(
            CallTrace(
                stage="stage2a_coarse_bbox",
                prompt=s2a_prompt,
                raw_content=s2a_resp.content,
                parsed=s2a_parsed,
                latency_ms=s2a_resp.latency_ms,
                prompt_tokens=s2a_resp.prompt_tokens,
                completion_tokens=s2a_resp.completion_tokens,
                api_meta=s2a_resp.raw_api_meta,
            )
        )
        trace.total_latency_ms += s2a_resp.latency_ms

        if coarse_norm is None:
            trace.action = "STOP"
            trace.explanation = "Stage 2a returned invalid or degenerate bounding box; failing closed."
            return trace

        coarse_px = norm_bbox_to_px(coarse_norm, img_w, img_h)
        trace.coarse_norm_bbox = tuple(round(v, 2) for v in coarse_norm)  # type: ignore[assignment]
        trace.coarse_px = tuple(round(v, 2) for v in coarse_px)  # type: ignore[assignment]
        coarse_label = str((s2a_parsed or {}).get("label") or "").strip()
        trace.target_label = coarse_label

        if not is_box_sane(coarse_px, img_w, img_h):
            trace.action = "STOP"
            trace.explanation = f"Stage 2a bbox failed size sanity check ({trace.coarse_px}); failing closed."
            return trace

        final_px = coarse_px

        # ---- Stage 2b: Pure-pixel coarse-to-fine zoom refinement ----
        if self.config.use_zoom_refinement:
            crop_box = compute_zoom_crop_box(
                coarse_px,
                img_w,
                img_h,
                pad_x=self.config.zoom_pad_x,
                pad_y=self.config.zoom_pad_y,
                min_crop_w=self.config.zoom_min_w,
                min_crop_h=self.config.zoom_min_h,
            )
            trace.crop_box = crop_box
            crop_png = crop_png_region(png_bytes, crop_box)
            trace.crop_png = crop_png

            s2b_prompt = build_zoom_bbox_prompt(effective_state, coarse_label)
            try:
                s2b_resp = self.client.query_image_json(
                    crop_png,
                    s2b_prompt,
                    schema_name="zoom_bbox",
                    schema=BBOX_SCHEMA,
                    max_tokens=320,
                )
            except VisionPsyClientError as exc:
                trace.action = "ERROR"
                trace.explanation = f"Stage 2b zoom refinement failed: {exc}"
                return trace

            s2b_parsed, crop_norm = parse_bbox_payload(s2b_resp.content)
            trace.calls.append(
                CallTrace(
                    stage="stage2b_zoom_bbox",
                    prompt=s2b_prompt,
                    raw_content=s2b_resp.content,
                    parsed=s2b_parsed,
                    latency_ms=s2b_resp.latency_ms,
                    prompt_tokens=s2b_resp.prompt_tokens,
                    completion_tokens=s2b_resp.completion_tokens,
                    api_meta=s2b_resp.raw_api_meta,
                )
            )
            trace.total_latency_ms += s2b_resp.latency_ms

            if crop_norm is None:
                trace.action = "STOP"
                trace.explanation = "Stage 2b returned invalid zoom bounding box; failing closed."
                return trace

            refined_px = crop_bbox_to_full_px(crop_norm, crop_box)
            trace.crop_norm_bbox = tuple(round(v, 2) for v in crop_norm)  # type: ignore[assignment]
            if not is_box_sane(refined_px, img_w, img_h):
                trace.action = "STOP"
                trace.explanation = f"Stage 2b refined bbox failed size sanity check ({refined_px}); failing closed."
                return trace
            final_px = refined_px
            refined_label = str((s2b_parsed or {}).get("label") or "").strip()
            if refined_label:
                trace.target_label = refined_label

        trace.refined_px = tuple(round(v, 2) for v in final_px)  # type: ignore[assignment]
        click_x, click_y = bbox_center_px(final_px, img_w, img_h)
        trace.click_px = (click_x, click_y)

        # ---- Stage 2c: Pure-pixel full-frame crosshair self-verification ----
        if self.config.use_crosshair_check:
            check_png = draw_crosshair_for_check(png_bytes, click_x, click_y)
            trace.check_png = check_png
            s2c_prompt = build_crosshair_check_prompt(target, effective_state)
            try:
                s2c_resp = self.client.query_image_json(
                    check_png,
                    s2c_prompt,
                    schema_name="crosshair_check",
                    schema=CROSSHAIR_CHECK_SCHEMA,
                    max_tokens=320,
                )
            except VisionPsyClientError as exc:
                trace.action = "ERROR"
                trace.explanation = f"Stage 2c crosshair check failed: {exc}"
                return trace

            s2c_parsed = parse_json_object(s2c_resp.content)
            trace.calls.append(
                CallTrace(
                    stage="stage2c_crosshair_check",
                    prompt=s2c_prompt,
                    raw_content=s2c_resp.content,
                    parsed=s2c_parsed,
                    latency_ms=s2c_resp.latency_ms,
                    prompt_tokens=s2c_resp.prompt_tokens,
                    completion_tokens=s2c_resp.completion_tokens,
                    api_meta=s2c_resp.raw_api_meta,
                )
            )
            trace.total_latency_ms += s2c_resp.latency_ms

            on_target = s2c_parsed.get("on_target_button") if isinstance(s2c_parsed, dict) else None
            seen_label = str(s2c_parsed.get("button_label_seen") or "") if isinstance(s2c_parsed, dict) else ""
            check_reason = str(s2c_parsed.get("reason") or "") if isinstance(s2c_parsed, dict) else ""
            trace.crosshair_label_seen = seen_label
            trace.crosshair_ok = on_target if isinstance(on_target, bool) else None

            if on_target is not True:
                if self.config.fail_closed_on_check_error or on_target is False:
                    trace.action = "STOP"
                    trace.explanation = (
                        f"Crosshair self-check rejected click at ({click_x}, {click_y}) "
                        f"[on_target_button={on_target!r}, label_seen={seen_label!r}]. {check_reason}"
                    ).strip()
                    return trace

        trace.action = "CLICK"
        trace.total_latency_ms = round(trace.total_latency_ms, 2)
        trace.explanation = (
            f"Click {effective_state} button '{trace.target_label or 'target'}' at ({click_x}, {click_y})."
        )
        return trace

    def run(self, bridge: PixelBridgeProtocol, task_goal: str) -> AgentRunResult:
        """Execute a full closed-loop episode using fresh screenshots after every action."""
        t0 = time.perf_counter()
        steps: list[StepTrace] = []
        clicks_issued: list[tuple[int, int]] = []
        list_clicks_done = 0
        confirm_clicks_done = 0

        for step_idx in range(1, self.config.max_steps + 1):
            png_bytes = bridge.screenshot()
            step = self.decide_step(
                png_bytes,
                task_goal,
                step_index=step_idx,
                list_clicks_done=list_clicks_done,
                confirm_clicks_done=confirm_clicks_done,
            )
            step.total_latency_ms = round(step.total_latency_ms, 2)
            steps.append(step)

            if step.action == "CLICK" and step.click_px is not None:
                cx, cy = step.click_px
                bridge.click(cx, cy)
                clicks_issued.append((cx, cy))
                if step.screen_state == "confirm_modal":
                    confirm_clicks_done += 1
                else:
                    list_clicks_done += 1
                continue

            elapsed_s = time.perf_counter() - t0
            final_status = step.action if step.action in ("DONE", "STOP", "ERROR") else "ERROR"
            return AgentRunResult(
                agent_status=final_status,
                explanation=step.explanation,
                elapsed_s=elapsed_s,
                clicks_issued=clicks_issued,
                steps=steps,
            )

        elapsed_s = time.perf_counter() - t0
        return AgentRunResult(
            agent_status="TIMEOUT",
            explanation=f"Exceeded max_steps={self.config.max_steps} without reaching DONE or STOP.",
            elapsed_s=elapsed_s,
            clicks_issued=clicks_issued,
            steps=steps,
        )
