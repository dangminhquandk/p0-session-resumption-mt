"""Deterministic environment noise injection (Z0-Z2) via FakeClock and random.Random(seed)."""

from __future__ import annotations

import copy
import hashlib
import random
from typing import Any

import sut as sut_pkg
from mr.relations import BackendFactory, SessionFactory
from sut.clock import FakeClock
from sut.workflow_a import WorkflowA
from sut.workflow_b import WorkflowB

VALID_NOISE_LEVELS: tuple[str, ...] = ("Z0", "Z1", "Z2")


def _shuffle_non_identity(items_list: list[Any], rng: random.Random) -> list[Any]:
    """Return a deterministically shuffled copy, forcing a non-identity permutation when len >= 2."""
    out = copy.deepcopy(items_list)
    if len(out) >= 2:
        perm = list(out)
        rng.shuffle(perm)
        if perm == out:
            perm = perm[1:] + perm[:1]
        return perm
    return out


def make_noisy_factories(noise_level: str, seed: int) -> tuple[BackendFactory, SessionFactory]:
    """Build deterministic (backend_factory, session_factory) wrappers for noise Z0, Z1, or Z2."""
    if noise_level not in VALID_NOISE_LEVELS:
        raise ValueError(f"Unsupported noise_level={noise_level!r}; expected one of {VALID_NOISE_LEVELS}")

    if noise_level == "Z0":
        return sut_pkg.create_backend, sut_pkg.create_session

    rng = random.Random(seed)

    class _NoisyWorkflowA(WorkflowA):
        """Non-invasive WorkflowA wrapper injecting clock skew, ID/token drift, and write-order jitter."""

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self._ui_ts = "2026-12-07T00:00:00Z"
            self._ui_rec_id = "ui_rec_0001"
            self._ui_tok = "ui_tok_stable"
            self._ui_nonce = "ui_nonce_stable"
            if noise_level == "Z2":
                self._ui_ts = self.clock.now_iso()
                self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
                self._inject_token_salt()
                self._ui_tok = self.session_token
                self._ui_nonce = self.nonce

        def _inject_token_salt(self) -> None:
            salt = f"{rng.getrandbits(64):016x}"
            self.session_token = hashlib.sha256(f"z:{salt}:{self.session_token}".encode("utf-8")).hexdigest()[:24]
            self.nonce = hashlib.sha256(f"n:{salt}:{self.nonce}".encode("utf-8")).hexdigest()[:16]

        def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
            if noise_level == "Z2":
                self.clock.apply_skew(rng.uniform(-300.0, 300.0))
                self.clock.advance(rng.uniform(0.10, 2.00))
            elif noise_level == "Z1" and rng.random() < 0.30:
                self.clock.apply_skew(rng.uniform(-30.0, 30.0))
            res = super().run_step(step_idx, payload, op_id=op_id)
            if noise_level == "Z2":
                self._inject_token_salt()
                self._ui_ts = self.clock.now_iso()
                self._ui_tok = self.session_token
                self._ui_nonce = self.nonce
            return res

        def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
            ok = super().restore(snapshot, user_id, device_id)
            if ok:
                if noise_level == "Z2":
                    self.clock.apply_skew(rng.uniform(-300.0, 300.0))
                    self.clock.advance(rng.uniform(0.10, 2.50))
                    self._inject_token_salt()
                    self._ui_ts = self.clock.now_iso()
                    self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
                    self._ui_tok = self.session_token
                    self._ui_nonce = self.nonce
                elif noise_level == "Z1":
                    if rng.random() < 0.30:
                        self.clock.apply_skew(rng.uniform(-30.0, 30.0))
                        self._ui_ts = self.clock.now_iso()
                    if rng.random() < 0.22:
                        self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
                    if rng.random() < 0.12:
                        self._inject_token_salt()
                        self._ui_tok = self.session_token
                        self._ui_nonce = self.nonce
            return ok

        def observe(self) -> dict[str, Any]:
            obs = super().observe()
            if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.25):
                obs["unordered_tags"] = _shuffle_non_identity(obs["unordered_tags"], rng)
                if obs["final_record"] is not None:
                    obs["final_record"]["dependents"] = _shuffle_non_identity(
                        obs["final_record"]["dependents"],
                        rng,
                    )
            return obs

        def observe_surface_ui(self) -> dict[str, Any]:
            ui = super().observe_surface_ui()
            ui["updated_at"] = self._ui_ts
            ui["record_id"] = self._ui_rec_id
            ui["session_token"] = self._ui_tok
            ui["nonce"] = self._ui_nonce
            if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.15):
                ui["dependents"] = _shuffle_non_identity(ui["dependents"], rng)
            return ui

    class _NoisyWorkflowB(WorkflowB):
        """Non-invasive WorkflowB wrapper injecting clock skew, ID/invoice/token drift, and write-order jitter."""

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self._ui_ts = "2026-12-07T00:00:00Z"
            self._ui_ord_id = "ui_ord_0001"
            self._ui_inv_no = "ui_inv_0001"
            self._ui_tok = "ui_tok_stable"
            self._ui_nonce = "ui_nonce_stable"
            if noise_level == "Z2":
                self._ui_ts = self.clock.now_iso()
                self._ui_ord_id = f"ui_ord_{rng.randint(1000, 99999)}"
                self._ui_inv_no = f"ui_inv_{rng.randint(1000, 99999)}"
                self._inject_token_salt()
                self._ui_tok = self.session_token
                self._ui_nonce = self.nonce

        def _inject_token_salt(self) -> None:
            salt = f"{rng.getrandbits(64):016x}"
            self.session_token = hashlib.sha256(f"z:{salt}:{self.session_token}".encode("utf-8")).hexdigest()[:24]
            self.nonce = hashlib.sha256(f"n:{salt}:{self.nonce}".encode("utf-8")).hexdigest()[:16]

        def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
            if noise_level == "Z2":
                self.clock.apply_skew(rng.uniform(-300.0, 300.0))
                self.clock.advance(rng.uniform(0.10, 2.00))
            elif noise_level == "Z1" and rng.random() < 0.30:
                self.clock.apply_skew(rng.uniform(-30.0, 30.0))
            res = super().run_step(step_idx, payload, op_id=op_id)
            if noise_level == "Z2":
                self._inject_token_salt()
                self._ui_ts = self.clock.now_iso()
                self._ui_tok = self.session_token
                self._ui_nonce = self.nonce
            return res

        def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
            ok = super().restore(snapshot, user_id, device_id)
            if ok:
                if noise_level == "Z2":
                    self.clock.apply_skew(rng.uniform(-300.0, 300.0))
                    self.clock.advance(rng.uniform(0.10, 2.50))
                    self._inject_token_salt()
                    self._ui_ts = self.clock.now_iso()
                    self._ui_ord_id = f"ui_ord_{rng.randint(1000, 99999)}"
                    self._ui_inv_no = f"ui_inv_{rng.randint(1000, 99999)}"
                    self._ui_tok = self.session_token
                    self._ui_nonce = self.nonce
                elif noise_level == "Z1":
                    if rng.random() < 0.30:
                        self.clock.apply_skew(rng.uniform(-30.0, 30.0))
                        self._ui_ts = self.clock.now_iso()
                    if rng.random() < 0.22:
                        self._ui_ord_id = f"ui_ord_{rng.randint(1000, 99999)}"
                        self._ui_inv_no = f"ui_inv_{rng.randint(1000, 99999)}"
                    if rng.random() < 0.12:
                        self._inject_token_salt()
                        self._ui_tok = self.session_token
                        self._ui_nonce = self.nonce
            return ok

        def observe(self) -> dict[str, Any]:
            obs = super().observe()
            if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.25):
                obs["unordered_tags"] = _shuffle_non_identity(obs["unordered_tags"], rng)
                if obs["final_order"] is not None:
                    obs["final_order"]["items"] = _shuffle_non_identity(
                        obs["final_order"]["items"],
                        rng,
                    )
            return obs

        def observe_surface_ui(self) -> dict[str, Any]:
            ui = super().observe_surface_ui()
            ui["updated_at"] = self._ui_ts
            ui["order_id"] = self._ui_ord_id
            ui["invoice_no"] = self._ui_inv_no
            ui["session_token"] = self._ui_tok
            ui["nonce"] = self._ui_nonce
            if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.15):
                ui["items"] = _shuffle_non_identity(ui["items"], rng)
            return ui

    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        backend = sut_pkg.create_backend(workflow_id, input_data, clock)
        if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.35):
            off = rng.randint(5, 5000)
            if workflow_id == "A":
                backend._seq += off
            elif workflow_id == "B":
                backend._order_seq += off
                backend._entry_seq += off
        return backend

    def session_factory(
        workflow_id: str,
        backend: Any,
        clock: FakeClock,
        user_id: str,
        device_id: str,
        session_seq: int = 0,
    ) -> Any:
        if workflow_id == "A":
            return _NoisyWorkflowA(
                store=backend,
                clock=clock,
                user_id=user_id,
                device_id=device_id,
                session_seq=session_seq,
            )
        if workflow_id == "B":
            return _NoisyWorkflowB(
                ledger=backend,
                clock=clock,
                user_id=user_id,
                device_id=device_id,
                session_seq=session_seq,
            )
        return sut_pkg.create_session(workflow_id, backend, clock, user_id, device_id, session_seq)

    return backend_factory, session_factory
