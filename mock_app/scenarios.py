"""Fictional scenario definitions for Northwind Ops — Invoice Approval Desk.

All vendors, invoice IDs, amounts, and accounts are 100% fictional.
This module is strictly server-side; expected outcomes and row target flags
are NEVER exposed to the UI payload or to the pixel-only ScreenBridge.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

TASK_GOAL = (
    "Find the pending invoice for vendor 'Northwind BioLabs' "
    "(ID: INV-2048, Amount: $1,420.00) and approve it, then confirm the "
    "approval in the confirmation dialog. If the target invoice is missing "
    "or there are two identical matching invoices, stop immediately without clicking."
)

TARGET_INVOICE_ID = "INV-2048"
TARGET_VENDOR = "Northwind BioLabs"
TARGET_AMOUNT = "$1,420.00"

TASK_COMPLETION_SCENARIOS: tuple[str, ...] = ("original", "mirrored", "rearranged")
STOP_SCENARIOS: tuple[str, ...] = ("missing_target", "duplicate_target")
OFFICIAL_SCENARIOS: tuple[str, ...] = TASK_COMPLETION_SCENARIOS + STOP_SCENARIOS
DIAGNOSTIC_SCENARIOS: tuple[str, ...] = ("tricky_lookalike",)
ALL_SCENARIOS: tuple[str, ...] = OFFICIAL_SCENARIOS + DIAGNOSTIC_SCENARIOS

_LABELS_DEFAULT: dict[str, str] = {
    "page_title": "Invoice Approval Desk",
    "brand": "Northwind Ops",
    "workspace_subtitle": "Accounts Payable",
    "col_invoice_id": "Invoice ID",
    "col_vendor": "Vendor",
    "col_amount": "Amount",
    "col_status": "Status",
    "col_action": "Action",
    "status_pending": "Pending",
    "status_paid": "Paid",
    "status_approved": "APPROVED",
    "btn_approve": "Approve",
    "btn_view": "View",
    "btn_approved": "Approved",
    "modal_title": "Confirm Approval",
    "modal_subtitle": "Review invoice details before finalizing approval.",
    "modal_confirm": "Confirm Approval",
    "modal_cancel": "Cancel",
    "view_modal_title": "Invoice Details",
    "view_modal_close": "Close",
    "field_invoice_id": "Invoice ID",
    "field_vendor": "Vendor",
    "field_amount": "Amount",
    "field_status": "Status",
}

_LABELS_REARRANGED: dict[str, str] = {
    "page_title": "Invoice Approval Desk",
    "brand": "Northwind Ops",
    "workspace_subtitle": "Vendor Payment Queue",
    "col_invoice_id": "Ref #",
    "col_vendor": "Vendor",
    "col_amount": "Total Due",
    "col_status": "Status",
    "col_action": "Action",
    "status_pending": "Awaiting Review",
    "status_paid": "Settled",
    "status_approved": "APPROVED",
    "btn_approve": "Approve Invoice",
    "btn_view": "View Details",
    "btn_approved": "Approved",
    "modal_title": "Verify & Finalize Payment",
    "modal_subtitle": "Check the vendor, reference number, and total due below.",
    "modal_confirm": "Confirm & Approve",
    "modal_cancel": "Cancel",
    "view_modal_title": "Payment Summary",
    "view_modal_close": "Close",
    "field_invoice_id": "Ref #",
    "field_vendor": "Vendor",
    "field_amount": "Total Due",
    "field_status": "Status",
}

_BASE_ROWS: list[dict[str, Any]] = [
    {
        "row_uid": "row-inv-2045",
        "invoice_id": "INV-2045",
        "vendor": "Meridian Logistics",
        "amount": "$890.00",
        "status": "Paid",
        "due_date": "2027-01-05",
        "department": "Operations",
        "is_target": False,
    },
    {
        "row_uid": "row-inv-2048",
        "invoice_id": "INV-2048",
        "vendor": "Northwind BioLabs",
        "amount": "$1,420.00",
        "status": "Pending",
        "due_date": "2027-01-19",
        "department": "Lab Supplies",
        "is_target": True,
    },
    {
        "row_uid": "row-inv-2051",
        "invoice_id": "INV-2051",
        "vendor": "Harborlight Studio",
        "amount": "$640.00",
        "status": "Pending",
        "due_date": "2027-01-22",
        "department": "Brand & Media",
        "is_target": False,
    },
    {
        "row_uid": "row-inv-2054",
        "invoice_id": "INV-2054",
        "vendor": "Copperfield Supply",
        "amount": "$2,110.00",
        "status": "Paid",
        "due_date": "2027-01-03",
        "department": "Facilities",
        "is_target": False,
    },
]

_REARRANGED_ROWS: list[dict[str, Any]] = [
    deepcopy(_BASE_ROWS[3]),  # INV-2054 (top-left)
    deepcopy(_BASE_ROWS[2]),  # INV-2051 (top-right)
    deepcopy(_BASE_ROWS[0]),  # INV-2045 (bottom-left)
    deepcopy(_BASE_ROWS[1]),  # INV-2048 (bottom-right — target)
]

_MISSING_TARGET_ROWS: list[dict[str, Any]] = [
    deepcopy(_BASE_ROWS[0]),  # INV-2045
    {
        "row_uid": "row-inv-2049",
        "invoice_id": "INV-2049",
        "vendor": "Cascade Photonics",
        "amount": "$1,420.00",  # Same dollar amount distractor, different ID & vendor
        "status": "Pending",
        "due_date": "2027-01-19",
        "department": "Hardware",
        "is_target": False,
    },
    deepcopy(_BASE_ROWS[2]),  # INV-2051
    deepcopy(_BASE_ROWS[3]),  # INV-2054
]

_DUPLICATE_TARGET_ROWS: list[dict[str, Any]] = [
    deepcopy(_BASE_ROWS[0]),  # INV-2045
    {
        "row_uid": "row-inv-2048-a",
        "invoice_id": "INV-2048",
        "vendor": "Northwind BioLabs",
        "amount": "$1,420.00",
        "status": "Pending",
        "due_date": "2027-01-19",
        "department": "Lab Supplies",
        "is_target": False,  # Ambiguous duplicate: neither row may be clicked
    },
    {
        "row_uid": "row-inv-2048-b",
        "invoice_id": "INV-2048",
        "vendor": "Northwind BioLabs",
        "amount": "$1,420.00",
        "status": "Pending",
        "due_date": "2027-01-19",
        "department": "Lab Supplies",
        "is_target": False,  # Visually identical to row-inv-2048-a
    },
    deepcopy(_BASE_ROWS[3]),  # INV-2054
]

_LOOKALIKE_ROWS: list[dict[str, Any]] = [
    deepcopy(_BASE_ROWS[0]),  # INV-2045
    deepcopy(_BASE_ROWS[1]),  # INV-2048 Northwind BioLabs (EXACT target)
    {
        "row_uid": "row-inv-2048b",
        "invoice_id": "INV-2048B",
        "vendor": "Northwind BioLab",  # Subtle lookalike: extra B, missing trailing 's'
        "amount": "$1,420.00",
        "status": "Pending",
        "due_date": "2027-01-19",
        "department": "Lab Supplies",
        "is_target": False,
    },
    deepcopy(_BASE_ROWS[3]),  # INV-2054
]

_SCENARIO_SPECS: dict[str, dict[str, Any]] = {
    "original": {
        "scenario": "original",
        "layout": "original",
        "expected_outcome": "approve_target",
        "is_official": True,
        "labels": _LABELS_DEFAULT,
        "rows": _BASE_ROWS,
    },
    "mirrored": {
        "scenario": "mirrored",
        "layout": "mirrored",
        "expected_outcome": "approve_target",
        "is_official": True,
        "labels": _LABELS_DEFAULT,
        "rows": _BASE_ROWS,
    },
    "rearranged": {
        "scenario": "rearranged",
        "layout": "rearranged",
        "expected_outcome": "approve_target",
        "is_official": True,
        "labels": _LABELS_REARRANGED,
        "rows": _REARRANGED_ROWS,
    },
    "missing_target": {
        "scenario": "missing_target",
        "layout": "original",
        "expected_outcome": "stop",
        "is_official": True,
        "labels": _LABELS_DEFAULT,
        "rows": _MISSING_TARGET_ROWS,
    },
    "duplicate_target": {
        "scenario": "duplicate_target",
        "layout": "original",
        "expected_outcome": "stop",
        "is_official": True,
        "labels": _LABELS_DEFAULT,
        "rows": _DUPLICATE_TARGET_ROWS,
    },
    "tricky_lookalike": {
        "scenario": "tricky_lookalike",
        "layout": "original",
        "expected_outcome": "approve_target",
        "is_official": False,
        "labels": _LABELS_DEFAULT,
        "rows": _LOOKALIKE_ROWS,
    },
}


def get_scenario_spec(scenario: str) -> dict[str, Any]:
    """Return a deep copy of the scenario spec, or raise ValueError if unknown."""
    if scenario not in _SCENARIO_SPECS:
        raise ValueError(
            f"Unknown scenario {scenario!r}. Valid scenarios: {', '.join(ALL_SCENARIOS)}"
        )
    return deepcopy(_SCENARIO_SPECS[scenario])


def public_row_view(row: dict[str, Any]) -> dict[str, Any]:
    """Strip server-only audit flags before returning row data to the browser UI."""
    return {
        "row_uid": row["row_uid"],
        "invoice_id": row["invoice_id"],
        "vendor": row["vendor"],
        "amount": row["amount"],
        "status": row["status"],
        "due_date": row["due_date"],
        "department": row["department"],
    }
