"""Workflow A: 5-step application form SUT with in-memory SubmissionStore."""

from __future__ import annotations

import hashlib
from typing import Any

from sut.base import BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock


class SubmissionStore:
    """In-memory external submission store with optional op_id deduplication."""

    def __init__(self) -> None:
        self._records: list[dict[str, Any]] = []
        self._seq: int = 0

    def submit(
        self,
        op_id: str,
        owner: str,
        full_name: str,
        email: str,
        national_id: str,
        has_dependents: bool,
        dependents: list[Any],
        attachment_name: str,
        file_hash: str,
        declared: bool,
        created_at: str,
        dedupe_enabled: bool = True,
    ) -> dict[str, Any]:
        """Persist a submission record, deduplicating by ``op_id`` when enabled."""
        if dedupe_enabled:
            existing = self.find_by_op_id(op_id)
            if existing is not None:
                return dict(existing)

        self._seq += 1
        record: dict[str, Any] = {
            "record_id": f"rec_{self._seq:04d}",
            "op_id": op_id,
            "owner": owner,
            "full_name": full_name,
            "email": email,
            "national_id": national_id,
            "has_dependents": bool(has_dependents),
            "dependents": [dict(d) if isinstance(d, dict) else d for d in dependents],
            "attachment_name": attachment_name,
            "file_hash": file_hash,
            "declared": bool(declared),
            "created_at": created_at,
        }
        self._records.append(record)
        return dict(record)

    def count(self) -> int:
        """Return total number of stored submission records."""
        return len(self._records)

    def records(self) -> list[dict[str, Any]]:
        """Return shallow-cloned list of stored submission records."""
        return [
            {
                **r,
                "dependents": [dict(d) if isinstance(d, dict) else d for d in r["dependents"]],
            }
            for r in self._records
        ]

    def latest(self) -> dict[str, Any] | None:
        """Return the most recently committed record, or None if empty."""
        if not self._records:
            return None
        r = self._records[-1]
        return {
            **r,
            "dependents": [dict(d) if isinstance(d, dict) else d for d in r["dependents"]],
        }

    def find_by_op_id(self, op_id: str) -> dict[str, Any] | None:
        """Return the first record matching ``op_id``, or None."""
        for r in self._records:
            if r["op_id"] == op_id:
                return {
                    **r,
                    "dependents": [dict(d) if isinstance(d, dict) else d for d in r["dependents"]],
                }
        return None


class WorkflowA(WorkflowSUT):
    """5-step application workflow (personal info -> [dependents] -> attachment -> declare -> submit)."""

    workflow_id = "A"

    _STEP_ACTIONS = {
        1: "personal_info",
        2: "household_dependents",
        3: "attachment",
        4: "declaration",
        5: "submit",
    }

    def __init__(
        self,
        store: SubmissionStore,
        clock: FakeClock,
        user_id: str,
        device_id: str,
        session_seq: int = 0,
    ) -> None:
        self.store = store
        self.clock = clock
        self.user_id = user_id
        self.device_id = device_id
        self.session_seq = session_seq

        self.session_id = f"sess_A_{user_id}_{session_seq:04d}"
        self.op_id = f"op_A_{session_seq:04d}"
        self.effect_committed = False

        self.current_step = 0
        self.completed_steps: list[int] = []
        self.has_dependents = False

        # Workflow data fields (D)
        self.full_name = ""
        self.email = ""
        self.national_id = ""
        self.dependents: list[Any] = []
        self.attachment_name = ""
        self.file_hash = ""
        self.declared = False

        # Live-only session overhead
        self._refresh_seq = 0
        self.session_token = ""
        self.nonce = ""
        self._refresh_volatile_tokens()
        self._event_log: list[dict[str, Any]] = []
        self._validation_cache: dict[str, Any] = {}
        self._draft_history: list[dict[str, Any]] = []
        self._raw_attachment_buffer: str | None = None

    def _refresh_volatile_tokens(self) -> None:
        """Deterministically derive volatile session_token and nonce without global RNG or wall clock."""
        self._refresh_seq += 1
        seed_material = (
            f"A|{self.user_id}|{self.device_id}|{self.session_id}|"
            f"{self.session_seq}|{self._refresh_seq}|{self.clock.now_iso()}"
        )
        self.session_token = hashlib.sha256(f"tok:{seed_material}".encode("utf-8")).hexdigest()[:24]
        self.nonce = hashlib.sha256(f"nonce:{seed_material}".encode("utf-8")).hexdigest()[:16]

    def _reset_data_fields(self) -> None:
        self.full_name = ""
        self.email = ""
        self.national_id = ""
        self.dependents = []
        self.attachment_name = ""
        self.file_hash = ""
        self.declared = False
        self._raw_attachment_buffer = None

    def _commit_submission(self, effective_op_id: str) -> dict[str, Any]:
        record = self.store.submit(
            op_id=effective_op_id,
            owner=self.user_id,
            full_name=self.full_name,
            email=self.email,
            national_id=self.national_id,
            has_dependents=self.has_dependents,
            dependents=self.dependents,
            attachment_name=self.attachment_name,
            file_hash=self.file_hash,
            declared=self.declared,
            created_at=self.clock.now_iso(),
            dedupe_enabled=True,
        )
        self.effect_committed = True
        return record

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        if step_idx not in self._STEP_ACTIONS:
            raise ValueError(f"Invalid WorkflowA step index: {step_idx}")

        self.clock.advance(1.0)
        ts = self.clock.now_iso()
        if op_id is not None:
            self.op_id = op_id

        result: dict[str, Any] = {"step": step_idx, "timestamp": ts}

        if step_idx == 1:
            self.full_name = str(payload.get("full_name", ""))
            self.email = str(payload.get("email", ""))
            self.national_id = str(payload.get("national_id", ""))
            self.has_dependents = bool(payload.get("has_dependents", False))
            if not self.has_dependents:
                self.dependents = []
        elif step_idx == 2:
            raw_deps = payload.get("dependents", [])
            self.dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
        elif step_idx == 3:
            self.attachment_name = str(payload.get("attachment_name", ""))
            if "raw_content" in payload:
                raw_content = str(payload["raw_content"])
                self.file_hash = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()
                self._raw_attachment_buffer = raw_content
            elif "file_hash" in payload:
                self.file_hash = str(payload["file_hash"])
                self._raw_attachment_buffer = ""
            else:
                self.file_hash = hashlib.sha256(b"").hexdigest()
                self._raw_attachment_buffer = ""
        elif step_idx == 4:
            self.declared = bool(payload.get("declared", True))
        elif step_idx == 5:
            effective_op_id = op_id if op_id is not None else self.op_id
            record = self._commit_submission(effective_op_id)
            result["record_id"] = record["record_id"]
            result["op_id"] = effective_op_id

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
                "has_dependents": self.has_dependents,
            }
        )
        return result

    def get_next_step(self) -> int | None:
        if self.current_step == 0:
            return 1
        if self.current_step == 1:
            return 2 if self.has_dependents else 3
        if self.current_step == 2:
            return 3
        if self.current_step == 3:
            return 4
        if self.current_step == 4:
            return 5
        return None

    def finalize_resumed_session(self) -> None:
        """No-op after resumption; missing (R) faults surface on effect replay."""
        return None

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        effective_op_id = op_id if op_id is not None else self.op_id
        return self._commit_submission(effective_op_id)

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
                "full_name": self.full_name,
                "email": self.email,
                "national_id": self.national_id,
                "dependents": [dict(d) if isinstance(d, dict) else d for d in self.dependents],
                "attachment_name": self.attachment_name,
                "file_hash": self.file_hash,
                "declared": self.declared,
            }
        if use_p:
            snapshot["P"] = {
                "current_step": self.current_step,
                "completed_steps": list(self.completed_steps),
                "has_dependents": self.has_dependents,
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
        if 3 in self.completed_steps and self._raw_attachment_buffer is not None:
            payload["ui_buffers"]["raw_attachment_buffer"] = self._raw_attachment_buffer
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
            self.full_name = str(data.get("full_name", ""))
            self.email = str(data.get("email", ""))
            self.national_id = str(data.get("national_id", ""))
            raw_deps = data.get("dependents", [])
            self.dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
            self.attachment_name = str(data.get("attachment_name", ""))
            self.file_hash = str(data.get("file_hash", ""))
            self.declared = bool(data.get("declared", False))
        else:
            self._reset_data_fields()

        if "P" in snapshot:
            progress = snapshot["P"]
            self.current_step = int(progress.get("current_step", 0))
            self.completed_steps = [int(s) for s in progress.get("completed_steps", [])]
            self.has_dependents = bool(progress.get("has_dependents", False))
        else:
            self.current_step = 0
            self.completed_steps = []
            self.has_dependents = False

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
        latest = self.store.latest()
        records = self.store.records()
        final_record: dict[str, Any] | None = None
        if latest is not None:
            final_record = {
                "personal_info": {
                    "full_name": latest["full_name"],
                    "email": latest["email"],
                    "national_id": latest["national_id"],
                    "has_dependents": latest["has_dependents"],
                },
                "dependents": [dict(d) if isinstance(d, dict) else d for d in latest["dependents"]],
                "attachment_name": latest["attachment_name"],
                "file_hash": latest["file_hash"],
                "declared": latest["declared"],
                "owner": latest["owner"],
            }
        obs: dict[str, Any] = {
            "final_record": final_record,
            "current_step": self.current_step,
            "submitted_count": self.store.count(),
            "record_id": latest["record_id"] if latest is not None else "",
            "submission_ids": [r["record_id"] for r in records],
            "timestamps": [e["timestamp"] for e in self._event_log],
            "session_token": self.session_token,
            "nonce": self.nonce,
            "unordered_tags": [f"step_{s}" for s in self.completed_steps],
        }
        return self.json_roundtrip(obs)

    def observe_surface_ui(self) -> dict[str, Any]:
        return self.json_roundtrip(
            {
                "personal_info": {
                    "full_name": self.full_name,
                    "email": self.email,
                    "national_id": self.national_id,
                    "has_dependents": self.has_dependents,
                },
                "dependents": [dict(d) if isinstance(d, dict) else d for d in self.dependents],
                "attachment_name": self.attachment_name,
                "file_hash": self.file_hash,
                "declared": self.declared,
                "current_step": self.current_step,
            }
        )
