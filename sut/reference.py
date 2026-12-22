"""Independent pure-function reference models for Workflows A and B."""

from __future__ import annotations

import hashlib
from typing import Any


def _lookup_step(input_data: dict[str, Any], step_idx: int) -> dict[str, Any]:
    steps = input_data.get("steps", {})
    if step_idx in steps:
        return steps[step_idx]
    return steps.get(str(step_idx), {})


def reference_workflow_a(input_data: dict[str, Any]) -> dict[str, Any]:
    """Compute expected raw observation for Workflow A directly from input rules."""
    s1 = _lookup_step(input_data, 1)
    s2 = _lookup_step(input_data, 2)
    s3 = _lookup_step(input_data, 3)
    s4 = _lookup_step(input_data, 4)

    has_s1 = "has_dependents" in s1
    has_dependents = bool(s1["has_dependents"]) if has_s1 else False
    if "has_dependents" in input_data and bool(input_data["has_dependents"]) != has_dependents:
        raise ValueError("Inconsistent has_dependents between input_data and steps[1]")
    raw_deps = s2.get("dependents", []) if has_dependents else []
    dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]

    if "raw_content" in s3:
        file_hash = hashlib.sha256(str(s3["raw_content"]).encode("utf-8")).hexdigest()
    elif "file_hash" in s3:
        file_hash = str(s3["file_hash"])
    else:
        file_hash = hashlib.sha256(b"").hexdigest()

    completed = [1, 2, 3, 4, 5] if has_dependents else [1, 3, 4, 5]

    return {
        "final_record": {
            "personal_info": {
                "full_name": str(s1.get("full_name", "")),
                "email": str(s1.get("email", "")),
                "national_id": str(s1.get("national_id", "")),
                "has_dependents": has_dependents,
            },
            "dependents": dependents,
            "attachment_name": str(s3.get("attachment_name", "")),
            "file_hash": file_hash,
            "declared": bool(s4.get("declared", True)),
            "owner": str(input_data["user_id"]),
        },
        "current_step": 5,
        "submitted_count": 1,
        "record_id": "rec_ref_0001",
        "submission_ids": ["rec_ref_0001"],
        "timestamps": [],
        "session_token": "",
        "nonce": "",
        "unordered_tags": [f"step_{s}" for s in completed],
    }


def reference_workflow_b(input_data: dict[str, Any]) -> dict[str, Any]:
    """Compute expected raw observation for Workflow B directly from TPC-C order rules."""
    s1 = _lookup_step(input_data, 1)
    s2 = _lookup_step(input_data, 2)
    seed_src = input_data.get("seed_state", input_data)

    customer_id = str(s1.get("customer_id", ""))
    warehouse_id = str(s1.get("warehouse_id", ""))
    items = [
        {
            "item_id": str(it["item_id"]),
            "qty": int(it["qty"]),
            "unit_price": float(it["unit_price"]),
        }
        for it in s2.get("items", [])
    ]
    total_amount = round(sum(it["qty"] * it["unit_price"] for it in items), 2)

    initial_balance = float(input_data.get("initial_balance", s1.get("balance", 10000.0)))
    for cust in seed_src.get("customers", []):
        if str(cust["customer_id"]) == customer_id:
            initial_balance = float(cust.get("balance", 10000.0))
            break
    expected_balance = round(initial_balance - total_amount, 2)

    qty_by_item: dict[str, int] = {}
    for it in items:
        qty_by_item[it["item_id"]] = qty_by_item.get(it["item_id"], 0) + it["qty"]

    inventory_stock: dict[str, int] = {}
    for inv in seed_src.get("inventory", []):
        if str(inv["warehouse_id"]) == warehouse_id:
            iid = str(inv["item_id"])
            inventory_stock[iid] = int(inv.get("stock", 100)) - qty_by_item.get(iid, 0)
    for it in s2.get("items", []):
        iid = str(it["item_id"])
        if iid not in inventory_stock:
            base_stock = int(it.get("initial_stock", it.get("stock", 100)))
            inventory_stock[iid] = base_stock - qty_by_item[iid]

    sorted_stock = {iid: inventory_stock[iid] for iid in sorted(inventory_stock)}

    return {
        "final_order": {
            "customer_id": customer_id,
            "warehouse_id": warehouse_id,
            "items": items,
            "total_amount": total_amount,
            "confirmed": True,
            "owner": str(input_data["user_id"]),
        },
        "current_step": 4,
        "ledger_count": 1,
        "customer_balance": expected_balance,
        "inventory_stock": sorted_stock,
        "order_id": "ord_ref_0001",
        "invoice_no": "inv_ref_0001",
        "ledger_entry_ids": ["led_ref_0001"],
        "timestamps": [],
        "session_token": "",
        "nonce": "",
        "unordered_tags": ["step_1", "step_2", "step_3", "step_4"],
    }


def reference_observe(workflow_id: str, input_data: dict[str, Any]) -> dict[str, Any]:
    """Dispatch reference observation computation for workflow ``A`` or ``B``."""
    if workflow_id == "A":
        return reference_workflow_a(input_data)
    if workflow_id == "B":
        return reference_workflow_b(input_data)
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
