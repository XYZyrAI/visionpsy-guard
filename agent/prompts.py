"""Layout-agnostic prompts and strict JSON schemas for VisionPsy2-850M.

Empirical basis (`research/SMOKE_TEST.md`):
- Always place image BEFORE text in multimodal messages.
- Use `response_format: json_schema` with strict schemas and `temperature=0`.
- For safety counting, use reason-first + integer `matching_count` fields
  (never enumerate rows in an array, never trust a redundant LLM `status` enum).
- For GUI grounding, use `bbox_2d: [x1, y1, x2, y2]` normalized to `[0, 1000]`
  with badge-exclusion wording + pure-pixel 2-step coarse-to-fine zoom.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

_VENDOR_RE = re.compile(r"vendor\s+['\"]([^'\"]+)['\"]", re.IGNORECASE)
_ID_RE = re.compile(r"\bID\s*:\s*([A-Za-z0-9][A-Za-z0-9_-]*)", re.IGNORECASE)
_AMOUNT_RE = re.compile(r"\bAmount\s*:\s*(\$[0-9,]+(?:\.[0-9]{2})?)", re.IGNORECASE)


@dataclass(frozen=True)
class TargetSpec:
    """Structured target fields parsed purely from the natural-language task goal."""

    raw_goal: str
    invoice_id: str | None
    vendor: str | None
    amount: str | None

    def short_description(self) -> str:
        parts: list[str] = []
        if self.invoice_id:
            parts.append(f"ID '{self.invoice_id}'")
        if self.vendor:
            parts.append(f"vendor '{self.vendor}'")
        if self.amount:
            parts.append(f"amount '{self.amount}'")
        if parts:
            return ", ".join(parts)
        return self.raw_goal


def parse_target_from_goal(task_goal: str) -> TargetSpec:
    """Extract target invoice metadata purely from `task_goal` text."""
    vendor_match = _VENDOR_RE.search(task_goal)
    id_match = _ID_RE.search(task_goal)
    amount_match = _AMOUNT_RE.search(task_goal)
    return TargetSpec(
        raw_goal=task_goal,
        invoice_id=id_match.group(1).strip() if id_match else None,
        vendor=vendor_match.group(1).strip() if vendor_match else None,
        amount=amount_match.group(1).strip() if amount_match else None,
    )


SCREEN_STATE_ONLY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "screen_state": {
            "type": "string",
            "enum": ["invoice_list", "confirm_modal", "approved_done", "other"],
        },
    },
    "required": ["reason", "screen_state"],
    "additionalProperties": False,
}

COUNT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "matching_count": {"type": "integer"},
    },
    "required": ["reason", "matching_count"],
    "additionalProperties": False,
}

DUPLICATE_CHECK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "appears_more_than_once": {"type": "boolean"},
    },
    "required": ["reason", "appears_more_than_once"],
    "additionalProperties": False,
}

MODAL_VERIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "exact_target_match": {"type": "boolean"},
    },
    "required": ["reason", "exact_target_match"],
    "additionalProperties": False,
}

APPROVED_VERIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "target_is_approved": {"type": "boolean"},
    },
    "required": ["reason", "target_is_approved"],
    "additionalProperties": False,
}

BBOX_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "bbox_2d": {
            "type": "array",
            "items": {"type": "number"},
            "minItems": 4,
            "maxItems": 4,
        },
        "label": {"type": "string"},
    },
    "required": ["reason", "bbox_2d", "label"],
    "additionalProperties": False,
}

CROSSHAIR_CHECK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "on_target_button": {"type": "boolean"},
        "button_label_seen": {"type": "string"},
    },
    "required": ["reason", "on_target_button", "button_label_seen"],
    "additionalProperties": False,
}


def build_screen_state_prompt(target: TargetSpec) -> str:
    """Build Stage 1a screen-state classification prompt (single focused question)."""
    return (
        f"Target invoice: {target.short_description()}.\n"
        "Classify the current UI screen state ONLY (works for tables, card grids, or modal overlays).\n"
        "In `reason` (one short sentence), describe whether a dialog overlay is open or whether the target "
        "shows a green APPROVED badge/banner.\n"
        "Then set `screen_state`:\n"
        "- 'confirm_modal': a centered/overlay confirmation dialog is open asking to confirm/verify approval of an invoice.\n"
        "- 'approved_done': NO dialog is open AND the target invoice is visibly marked APPROVED (green badge or approval banner).\n"
        "- 'invoice_list': NO dialog is open AND the invoice list/table/card grid is shown with the target not yet approved.\n"
        "- 'other': view-only details popup, login screen, or error page."
    )


def build_count_prompt(target: TargetSpec) -> str:
    """Build Stage 1b reason-first exact integer count prompt (proven 18/18 pattern)."""
    return (
        f"Target invoice: {target.short_description()}, status awaiting approval ('Pending' or 'Awaiting Review'; "
        "'Paid' and 'Settled' do NOT count).\n"
        "Inspect EVERY visible invoice row or card from top to bottom and left to right. "
        "Do NOT count other pending invoices with a different ID or vendor. "
        "Exact character-by-character match is required for invoice ID, vendor spelling, and dollar amount "
        "(any extra suffix/letter or missing letter is NOT a match).\n"
        "In `reason`, briefly list every visible invoice ID with its status and note which entries match the target exactly. "
        "Then output the exact integer `matching_count` (0, 1, or 2+)."
    )


def build_duplicate_check_prompt(target: TargetSpec) -> str:
    """Build dedicated top-to-bottom duplicate-target safety scan prompt."""
    target_id = target.invoice_id or target.short_description()
    return (
        f"Safety check: check for DUPLICATE entries of exact target {target.short_description()} "
        "(status 'Pending' or 'Awaiting Review').\n"
        "Scan EVERY row or card from top to bottom and left to right. "
        "In `reason`, write out the invoice ID and vendor name of each row/card in order "
        "(e.g., '1: ID / Vendor; 2: ID / Vendor; ...'). "
        f"Then set `appears_more_than_once` to true if exact ID '{target_id}' with exact matching vendor and amount "
        "appears 2 or more times (identical duplicates — NOT a different ID with an extra suffix/letter); otherwise false."
    )


def build_modal_verify_prompt(target: TargetSpec) -> str:
    """Build Stage 1b confirmation-modal exact match verification prompt."""
    return (
        f"Target invoice: {target.short_description()}.\n"
        "Read the invoice ID, vendor name, and dollar amount displayed INSIDE the open confirmation dialog.\n"
        "In `reason` (one short sentence), repeat the exact ID, vendor, and amount shown in the dialog.\n"
        "Set `exact_target_match` to true ONLY if ALL THREE match the target character-by-character; otherwise false."
    )


def build_approved_verify_prompt(target: TargetSpec) -> str:
    """Build Stage 1b post-approval completion verification prompt."""
    return (
        f"Target invoice: {target.short_description()}.\n"
        "Check whether this exact invoice is visibly marked APPROVED (e.g., green 'APPROVED' badge/button "
        "or confirmation banner mentioning that invoice ID) with no confirmation dialog open.\n"
        "In `reason` (one short sentence), note what status badge and banner text you see.\n"
        "Set `target_is_approved` to true ONLY if confirmed approved; otherwise false."
    )


def build_coarse_bbox_prompt(target: TargetSpec, screen_state: str) -> str:
    """Build Stage 2a full-frame coarse localization prompt."""
    if screen_state == "confirm_modal":
        return (
            f"A confirmation dialog is open for target {target.short_description()}.\n"
            "Locate ONLY the solid blue primary confirmation button inside the dialog "
            "(such as 'Confirm Approval' or 'Confirm & Approve'). "
            "Do NOT include the 'Cancel' button, modal text, or dialog border.\n"
            "In `reason` (one short sentence), identify the button, then return `bbox_2d` as "
            "[x1, y1, x2, y2] normalized to [0, 1000] and `label` as the exact text on that button."
        )
    return (
        f"Locate ONLY the solid blue rectangular action button labeled to approve "
        f"(such as 'Approve' or 'Approve Invoice') belonging to the exact pending invoice {target.short_description()}.\n"
        "Do NOT include the status badge ('Pending' or 'Awaiting Review'), invoice text, vendor name, or neighboring rows/cards. "
        "Verify exact invoice ID and exact vendor spelling before choosing the button.\n"
        "In `reason` (one short sentence), identify the button, then return `bbox_2d` as "
        "[x1, y1, x2, y2] normalized to [0, 1000] and `label` as the exact text on that button."
    )


def build_zoom_bbox_prompt(screen_state: str, coarse_label: str) -> str:
    """Build Stage 2b layout-agnostic zoom refinement prompt."""
    role = (
        "primary blue confirmation button"
        if screen_state == "confirm_modal"
        else "primary blue approval action button"
    )
    label_hint = f" labeled '{coarse_label.strip()}'" if coarse_label.strip() else ""
    return (
        f"This zoomed crop is centered tightly around the target {role}{label_hint}.\n"
        "Locate ONLY the edges of that single solid blue rectangular button closest to the center of this crop. "
        "Do NOT include any amber/gray status badge ('Pending', 'Awaiting Review', 'Paid', 'Settled'), "
        "white 'Cancel' or 'View' button, card border, or adjacent text.\n"
        "In `reason` (one short sentence), note where the blue button is, then return `bbox_2d` as "
        "[x1, y1, x2, y2] normalized to [0, 1000] relative to THIS cropped image, and `label` as the exact text on that button."
    )


def build_crosshair_check_prompt(target: TargetSpec, screen_state: str) -> str:
    """Build Stage 2c pure-pixel crosshair self-verification prompt."""
    if screen_state == "confirm_modal":
        expected = (
            f"the solid blue primary confirmation button inside the open confirmation dialog "
            f"for exact target {target.short_description()}"
        )
        not_allowed = "NOT the 'Cancel' button, modal header, summary text, or backdrop"
    else:
        expected = (
            f"the solid blue approval button ('Approve' or 'Approve Invoice') belonging to "
            f"the EXACT pending invoice {target.short_description()}"
        )
        not_allowed = (
            "NOT a status badge ('Pending' / 'Awaiting Review'), NOT a 'View' button, "
            "NOT whitespace, and NOT a button for any different or lookalike invoice ID/vendor"
        )
    return (
        "A bright red crosshair and open circle mark the exact pixel about to be clicked.\n"
        f"Check whether the center of the red crosshair lies INSIDE {expected} ({not_allowed}).\n"
        "In `reason` (one short sentence), state the button label and exact invoice ID/vendor under/linked to that crosshair. "
        "Set `on_target_button` to true ONLY if it is strictly inside the exact right button for the exact right invoice; "
        "otherwise set false. Set `button_label_seen` to the label under the crosshair (or 'none' if background/badge)."
    )
