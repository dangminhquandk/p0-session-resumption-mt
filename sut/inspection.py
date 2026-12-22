"""Read-only snapshots and referential/ledger invariants of durable backend state."""

from __future__ import annotations

import copy
from typing import Any


def snapshot_persistent_state(backend: Any) -> Any:
    """Capture all durable rows (including receipts) without consuming noise RNG."""
    connection = getattr(backend, "_conn", None)
    if connection is not None:
        return tuple(connection.iterdump())
    records = getattr(backend, "records", None)
    if callable(records):
        return copy.deepcopy(records())
    raise TypeError(f"Unsupported persistent backend: {type(backend).__name__}")


def check_persistent_invariants(
    workflow_id: str,
    backend: Any,
    obs: dict[str, Any],
) -> list[str]:
    """Verify durable order-ledger/store invariants and observed IDs prior to N3 canonicalization."""
    diffs: set[str] = set()

    if workflow_id == "B":
        conn = getattr(backend, "_conn", None)
        if conn is None:
            return []
        orders_rows = conn.execute(
            "SELECT order_id, op_id, owner, customer_id, warehouse_id, total_amount, confirmed, invoice_no "
            "FROM orders ORDER BY rowid ASC"
        ).fetchall()
        ledger_rows = conn.execute(
            "SELECT entry_id, op_id, order_id, owner, customer_id, warehouse_id, amount, status "
            "FROM ledger_entries ORDER BY rowid ASC"
        ).fetchall()

        orders_by_id = {str(r["order_id"]): r for r in orders_rows}
        entry_ids = {str(r["entry_id"]) for r in ledger_rows}
        ledger_order_ids = {str(r["order_id"]) for r in ledger_rows}

        for order in orders_rows:
            if not str(order["op_id"]):
                diffs.add("sqlite_op_id_missing")
            if str(order["order_id"]) not in ledger_order_ids:
                diffs.add("sqlite_order_missing_ledger")

        for entry in ledger_rows:
            if not str(entry["op_id"]):
                diffs.add("sqlite_op_id_missing")
            oid = str(entry["order_id"])
            if oid not in orders_by_id:
                diffs.add("sqlite_ledger_order_fk")
                continue
            order = orders_by_id[oid]
            if abs(float(entry["amount"]) - float(order["total_amount"])) > 1e-6:
                diffs.add("sqlite_ledger_amount_mismatch")
            if str(entry["op_id"]) != str(order["op_id"]):
                diffs.add("sqlite_op_id_mismatch")
            if (
                str(entry["customer_id"]),
                str(entry["warehouse_id"]),
                str(entry["owner"]),
            ) != (
                str(order["customer_id"]),
                str(order["warehouse_id"]),
                str(order["owner"]),
            ):
                diffs.add("sqlite_ledger_party_mismatch")
            if bool(order["confirmed"]) and str(entry["status"]) != "CONFIRMED":
                diffs.add("sqlite_ledger_status_mismatch")

        # Referential ID verification BEFORE N3 collapses arbitrary strings to id_0/inv_0.
        obs_oid = obs.get("order_id", "")
        obs_inv = obs.get("invoice_no", "")
        if obs_oid is not None and obs_oid != "":
            if not isinstance(obs_oid, str) or obs_oid not in orders_by_id:
                diffs.add("order_id_dangling")
            elif obs_inv is not None and obs_inv != "":
                if not isinstance(obs_inv, str) or str(orders_by_id[obs_oid]["invoice_no"]) != obs_inv:
                    diffs.add("invoice_no_dangling")
        elif obs_inv is not None and obs_inv != "":
            if not isinstance(obs_inv, str) or not any(str(o["invoice_no"]) == obs_inv for o in orders_rows):
                diffs.add("invoice_no_dangling")

        obs_lids = obs.get("ledger_entry_ids", [])
        if not isinstance(obs_lids, list):
            diffs.add("ledger_entry_id_dangling")
        else:
            for eid in obs_lids:
                if not isinstance(eid, str) or eid not in entry_ids:
                    diffs.add("ledger_entry_id_dangling")

    elif workflow_id == "A":
        records_fn = getattr(backend, "records", None)
        if not callable(records_fn):
            return []
        records = records_fn()
        rec_ids = {str(r["record_id"]) for r in records}
        for rec in records:
            if not str(rec.get("op_id", "")):
                diffs.add("store_op_id_missing")

        obs_rid = obs.get("record_id", "")
        if obs_rid is not None and obs_rid != "":
            if not isinstance(obs_rid, str) or obs_rid not in rec_ids:
                diffs.add("record_id_dangling")
        obs_sids = obs.get("submission_ids", [])
        if not isinstance(obs_sids, list):
            diffs.add("submission_id_dangling")
        else:
            for rid in obs_sids:
                if not isinstance(rid, str) or rid not in rec_ids:
                    diffs.add("submission_id_dangling")

    return sorted(diffs)
