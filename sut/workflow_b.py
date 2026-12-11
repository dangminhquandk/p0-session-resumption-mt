"""Workflow B: 4-step TPC-C order entry SUT backed by SQLiteLedger."""

from __future__ import annotations

import hashlib
from typing import Any

from sut.base import BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock
from sut.sqlite_ledger import SQLiteLedger


class WorkflowB(WorkflowSUT):
    """4-step TPC-C order entry workflow (select customer/warehouse -> lines -> payment -> confirm)."""

    workflow_id = "B"

    _STEP_ACTIONS = {
        1: "select_customer_warehouse",
        2: "add_order_lines",
        3: "payment",
        4: "confirm",
    }

    def __init__(
        self,
        ledger: SQLiteLedger,
        clock: FakeClock,
        user_id: str,
        device_id: str,
        session_seq: int = 0,
    ) -> None:
        self.ledger = ledger
        self.clock = clock
        self.user_id = user_id
        self.device_id = device_id
        self.session_seq = session_seq

        self.session_id = f"sess_B_{user_id}_{session_seq:04d}"
        self.op_id = f"op_B_{session_seq:04d}"
        self.effect_committed = False

        self.current_step = 0
        self.completed_steps: list[int] = []

        # Workflow data fields (D)
        self.customer_id = ""
        self.warehouse_id = ""
        self.items: list[dict[str, Any]] = []
        self.total_amount = 0.0
        self.confirmed = False

        # Live-only session overhead
        self._refresh_seq = 0
        self.session_token = ""
        self.nonce = ""
        self._refresh_volatile_tokens()
        self._event_log: list[dict[str, Any]] = []
        self._validation_cache: dict[str, Any] = {}
        self._draft_history: list[dict[str, Any]] = []
        self._warehouse_inventory_view: dict[str, Any] | None = None

    def _refresh_volatile_tokens(self) -> None:
        """Deterministically derive volatile session_token and nonce without global RNG or wall clock."""
        self._refresh_seq += 1
        seed_material = (
            f"B|{self.user_id}|{self.device_id}|{self.session_id}|"
            f"{self.session_seq}|{self._refresh_seq}|{self.clock.now_iso()}"
        )
        self.session_token = hashlib.sha256(f"tok:{seed_material}".encode("utf-8")).hexdigest()[:24]
        self.nonce = hashlib.sha256(f"nonce:{seed_material}".encode("utf-8")).hexdigest()[:16]

    def _reset_data_fields(self) -> None:
        self.customer_id = ""
        self.warehouse_id = ""
        self.items = []
        self.total_amount = 0.0

    def _commit_payment(self, effective_op_id: str) -> dict[str, Any]:
        result = self.ledger.commit_payment(
            op_id=effective_op_id,
            owner=self.user_id,
            customer_id=self.customer_id,
            warehouse_id=self.warehouse_id,
            items=self.items,
            total_amount=self.total_amount,
            created_at=self.clock.now_iso(),
            dedupe_enabled=True,
        )
        self.effect_committed = True
        return result

    @staticmethod
    def _normalize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "item_id": str(it["item_id"]),
                "qty": int(it["qty"]),
                "unit_price": float(it["unit_price"]),
            }
            for it in raw_items
        ]

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        if step_idx not in self._STEP_ACTIONS:
            raise ValueError(f"Invalid WorkflowB step index: {step_idx}")

        self.clock.advance(1.0)
        ts = self.clock.now_iso()
        if op_id is not None:
            self.op_id = op_id

        result: dict[str, Any] = {"step": step_idx, "timestamp": ts}

        if step_idx == 1:
            self.customer_id = str(payload.get("customer_id", ""))
            self.warehouse_id = str(payload.get("warehouse_id", ""))
            snap = self.ledger.get_snapshot(self.customer_id, self.warehouse_id)
            self._warehouse_inventory_view = snap["inventory"]
        elif step_idx == 2:
            self.items = self._normalize_items(payload.get("items", []))
            self.total_amount = round(
                sum(it["qty"] * it["unit_price"] for it in self.items),
                2,
            )
        elif step_idx == 3:
            effective_op_id = op_id if op_id is not None else self.op_id
            commit_res = self._commit_payment(effective_op_id)
            result.update(commit_res)
        elif step_idx == 4:
            self.confirmed = True
            confirm_res = self.ledger.confirm_order(
                self.op_id,
                customer_id=self.customer_id,
                warehouse_id=self.warehouse_id,
            )
            if confirm_res is not None:
                result.update(confirm_res)

        self.current_step = step_idx
        if step_idx not in self.completed_steps:
            self.completed_steps.append(step_idx)

        self._event_log.append(
            {
                "step": step_idx,
                "action": self._STEP_ACTIONS[step_idx],
                "timestamp": ts,
                "payload_keys": sorted(payload.keys()),
            }
        )
        self._validation_cache[f"step_{step_idx}"] = {
            "valid": True,
            "validated_at": ts,
        }
        self._draft_history.append(
            {
                "step": step_idx,
                "timestamp": ts,
                "total_amount": self.total_amount,
            }
        )
        return result

    def get_next_step(self) -> int | None:
        if self.current_step < 4:
            return self.current_step + 1
        return None

    def finalize_resumed_session(self) -> None:
        """No-op after resumption; missing (R) faults surface on effect replay."""
        return None

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        effective_op_id = op_id if op_id is not None else self.op_id
        result = self._commit_payment(effective_op_id)
        if self.confirmed:
            self.ledger.confirm_order(
                effective_op_id,
                customer_id=self.customer_id,
                warehouse_id=self.warehouse_id,
            )
        return result

    def _build_boundary_dict(self, flags: BoundaryFlags) -> dict[str, Any]:
        use_i, use_d, use_p, use_r = flags
        snapshot: dict[str, Any] = {}
        if use_i:
            snapshot["I"] = {
                "user_id": self.user_id,
                "device_id": self.device_id,
                "session_id": self.session_id,
            }
        if use_d:
            snapshot["D"] = {
                "customer_id": self.customer_id,
                "warehouse_id": self.warehouse_id,
                "items": [dict(it) for it in self.items],
                "total_amount": self.total_amount,
            }
        if use_p:
            snapshot["P"] = {
                "current_step": self.current_step,
                "completed_steps": list(self.completed_steps),
            }
        if use_r:
            snapshot["R"] = {
                "op_id": self.op_id,
                "effect_committed": self.effect_committed,
            }
        return snapshot

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        del cut_k
        return self.json_roundtrip(self._build_boundary_dict(flags))

    def save_all_structural(self) -> dict[str, Any]:
        ui_buffers: dict[str, Any] = {
            "validation_cache": dict(self._validation_cache),
            "session_token": self.session_token,
            "nonce": self.nonce,
            "draft_history": list(self._draft_history),
        }
        payload = self._build_boundary_dict((True, True, True, True))
        payload["event_log"] = list(self._event_log)
        payload["ui_buffers"] = ui_buffers
        return self.json_roundtrip(payload)

    def save_all(self) -> dict[str, Any]:
        payload = self.save_all_structural()
        if 1 in self.completed_steps and self._warehouse_inventory_view is not None:
            payload["ui_buffers"]["warehouse_inventory_view"] = self._warehouse_inventory_view
        return self.json_roundtrip(payload)

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        if "I" in snapshot:
            identity = snapshot["I"]
            if identity.get("user_id") != user_id:
                return False
            self.user_id = user_id
            self.device_id = device_id
            self.session_id = str(identity["session_id"])
        else:
            # Missing (I): caller identity is accepted blindly without ownership verification.
            self.user_id = user_id
            self.device_id = device_id

        if "D" in snapshot:
            data = snapshot["D"]
            self.customer_id = str(data.get("customer_id", ""))
            self.warehouse_id = str(data.get("warehouse_id", ""))
            self.items = self._normalize_items(data.get("items", []))
            self.total_amount = float(data.get("total_amount", 0.0))
        else:
            self._reset_data_fields()

        if "P" in snapshot:
            progress = snapshot["P"]
            self.current_step = int(progress.get("current_step", 0))
            self.completed_steps = [int(s) for s in progress.get("completed_steps", [])]
            self.confirmed = 4 in self.completed_steps
        else:
            self.current_step = 0
            self.completed_steps = []
            self.confirmed = False

        if "R" in snapshot:
            receipt = snapshot["R"]
            self.op_id = str(receipt["op_id"])
            self.effect_committed = bool(receipt.get("effect_committed", False))
        else:
            self.effect_committed = False

        self.clock.advance(60.0)
        self._refresh_volatile_tokens()
        return True

    def observe(self) -> dict[str, Any]:
        snap = self.ledger.get_snapshot(self.customer_id, self.warehouse_id)
        latest_order = snap["latest_order"]
        customer = snap["customer"]
        final_order: dict[str, Any] | None = None
        if latest_order is not None:
            final_order = {
                "customer_id": latest_order["customer_id"],
                "warehouse_id": latest_order["warehouse_id"],
                "items": [dict(it) for it in latest_order["items"]],
                "total_amount": latest_order["total_amount"],
                "confirmed": latest_order["confirmed"],
                "owner": latest_order["owner"],
            }

        obs: dict[str, Any] = {
            "final_order": final_order,
            "current_step": self.current_step,
            "ledger_count": snap["ledger_count"],
            "customer_balance": customer["balance"] if customer is not None else 0.0,
            "inventory_stock": snap["inventory_stock"],
            "order_id": latest_order["order_id"] if latest_order is not None else "",
            "invoice_no": latest_order["invoice_no"] if latest_order is not None else "",
            "ledger_entry_ids": snap["ledger_entry_ids"],
            "timestamps": [e["timestamp"] for e in self._event_log],
            "session_token": self.session_token,
            "nonce": self.nonce,
            "unordered_tags": [f"step_{s}" for s in self.completed_steps],
        }
        return self.json_roundtrip(obs)

    def observe_surface_ui(self) -> dict[str, Any]:
        return self.json_roundtrip(
            {
                "customer_id": self.customer_id,
                "warehouse_id": self.warehouse_id,
                "items": [dict(it) for it in self.items],
                "total_amount": self.total_amount,
                "confirmed": self.confirmed,
                "current_step": self.current_step,
            }
        )
