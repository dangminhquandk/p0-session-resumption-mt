"""Deterministic environment noise injection (Z0-Z2) via FakeClock and random.Random(seed)."""

from __future__ import annotations

import copy
import hashlib
import random
from typing import Any

import sut as sut_pkg
from mr.relations import BackendFactory, SessionFactory
from sut.base import BoundaryFlags, WorkflowSUT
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


def make_noisy_factories(
    noise_level: str,
    seed: int,
    base_backend_factory: BackendFactory | None = None,
    base_session_factory: SessionFactory | None = None,
) -> tuple[BackendFactory, SessionFactory]:
    """Build deterministic (backend_factory, session_factory) wrappers for noise Z0, Z1, or Z2.

    When ``base_backend_factory`` and ``base_session_factory`` are supplied (e.g., for
    mutant fault-masking evaluation), wraps arbitrary subclassed SUT instances via a
    delegating proxy while leaving golden noise behavior bit-for-bit identical when omitted.
    """
    if noise_level not in VALID_NOISE_LEVELS:
        raise ValueError(f"Unsupported noise_level={noise_level!r}; expected one of {VALID_NOISE_LEVELS}")

    if base_backend_factory is not None or base_session_factory is not None:
        base_bf = base_backend_factory if base_backend_factory is not None else sut_pkg.create_backend
        base_sf = base_session_factory if base_session_factory is not None else sut_pkg.create_session
        if noise_level == "Z0":
            return base_bf, base_sf
        return _make_proxy_noisy_factories(noise_level, seed, base_bf, base_sf)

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


def _make_proxy_noisy_factories(
    noise_level: str,
    seed: int,
    base_bf: BackendFactory,
    base_sf: SessionFactory,
) -> tuple[BackendFactory, SessionFactory]:
    """Wrap arbitrary mutant/SUT factories with deterministic Z1/Z2 noise via a proxy."""
    rng = random.Random(seed)

    class _NoisySessionProxy(WorkflowSUT):
        """Delegating proxy applying Z1/Z2 clock skew, token salt, UI drift, and list shuffles."""

        def __init__(self, inner: WorkflowSUT, wf_id: str, clock: FakeClock) -> None:
            self._inner = inner
            self.workflow_id = wf_id
            self._clock = clock
            self._ui_ts = "2026-12-07T00:00:00Z"
            self._ui_id = "ui_rec_0001" if wf_id == "A" else "ui_ord_0001"
            self._ui_inv = "ui_inv_0001"
            self._ui_tok = "ui_tok_stable"
            self._ui_nonce = "ui_nonce_stable"
            if noise_level == "Z2":
                self._ui_ts = clock.now_iso()
                self._ui_id = (
                    f"ui_rec_{rng.randint(1000, 99999)}"
                    if wf_id == "A"
                    else f"ui_ord_{rng.randint(1000, 99999)}"
                )
                if wf_id == "B":
                    self._ui_inv = f"ui_inv_{rng.randint(1000, 99999)}"
                self._inject_token_salt()
                self._ui_tok = str(getattr(self._inner, "session_token", ""))
                self._ui_nonce = str(getattr(self._inner, "nonce", ""))

        def _inject_token_salt(self) -> None:
            salt = f"{rng.getrandbits(64):016x}"
            cur_tok = str(getattr(self._inner, "session_token", ""))
            cur_nonce = str(getattr(self._inner, "nonce", ""))
            setattr(
                self._inner,
                "session_token",
                hashlib.sha256(f"z:{salt}:{cur_tok}".encode("utf-8")).hexdigest()[:24],
            )
            setattr(
                self._inner,
                "nonce",
                hashlib.sha256(f"n:{salt}:{cur_nonce}".encode("utf-8")).hexdigest()[:16],
            )

        def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
            if noise_level == "Z2":
                self._clock.apply_skew(rng.uniform(-300.0, 300.0))
                self._clock.advance(rng.uniform(0.10, 2.00))
            elif noise_level == "Z1" and rng.random() < 0.30:
                self._clock.apply_skew(rng.uniform(-30.0, 30.0))
            res = self._inner.run_step(step_idx, payload, op_id=op_id)
            if noise_level == "Z2":
                self._inject_token_salt()
                self._ui_ts = self._clock.now_iso()
                self._ui_tok = str(getattr(self._inner, "session_token", ""))
                self._ui_nonce = str(getattr(self._inner, "nonce", ""))
            return res

        def get_next_step(self) -> int | None:
            return self._inner.get_next_step()

        def finalize_resumed_session(self) -> None:
            self._inner.finalize_resumed_session()

        def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
            return self._inner.replay_effect(op_id=op_id)

        def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
            return self._inner.save(cut_k, flags)

        def save_all(self) -> dict[str, Any]:
            return self._inner.save_all()

        def save_all_structural(self) -> dict[str, Any]:
            return self._inner.save_all_structural()

        def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
            ok = self._inner.restore(snapshot, user_id, device_id)
            if ok:
                if noise_level == "Z2":
                    self._clock.apply_skew(rng.uniform(-300.0, 300.0))
                    self._clock.advance(rng.uniform(0.10, 2.50))
                    self._inject_token_salt()
                    self._ui_ts = self._clock.now_iso()
                    self._ui_id = (
                        f"ui_rec_{rng.randint(1000, 99999)}"
                        if self.workflow_id == "A"
                        else f"ui_ord_{rng.randint(1000, 99999)}"
                    )
                    if self.workflow_id == "B":
                        self._ui_inv = f"ui_inv_{rng.randint(1000, 99999)}"
                    self._ui_tok = str(getattr(self._inner, "session_token", ""))
                    self._ui_nonce = str(getattr(self._inner, "nonce", ""))
                elif noise_level == "Z1":
                    if rng.random() < 0.30:
                        self._clock.apply_skew(rng.uniform(-30.0, 30.0))
                        self._ui_ts = self._clock.now_iso()
                    if rng.random() < 0.22:
                        self._ui_id = (
                            f"ui_rec_{rng.randint(1000, 99999)}"
                            if self.workflow_id == "A"
                            else f"ui_ord_{rng.randint(1000, 99999)}"
                        )
                        if self.workflow_id == "B":
                            self._ui_inv = f"ui_inv_{rng.randint(1000, 99999)}"
                    if rng.random() < 0.12:
                        self._inject_token_salt()
                        self._ui_tok = str(getattr(self._inner, "session_token", ""))
                        self._ui_nonce = str(getattr(self._inner, "nonce", ""))
            return ok

        def observe(self) -> dict[str, Any]:
            obs = self._inner.observe()
            if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.25):
                if "unordered_tags" in obs and isinstance(obs["unordered_tags"], list):
                    obs["unordered_tags"] = _shuffle_non_identity(obs["unordered_tags"], rng)
                if self.workflow_id == "A" and obs.get("final_record") is not None:
                    obs["final_record"]["dependents"] = _shuffle_non_identity(
                        obs["final_record"]["dependents"],
                        rng,
                    )
                elif self.workflow_id == "B" and obs.get("final_order") is not None:
                    obs["final_order"]["items"] = _shuffle_non_identity(
                        obs["final_order"]["items"],
                        rng,
                    )
            return obs

        def observe_surface_ui(self) -> dict[str, Any]:
            ui = self._inner.observe_surface_ui()
            ui["updated_at"] = self._ui_ts
            if self.workflow_id == "A":
                ui["record_id"] = self._ui_id
            else:
                ui["order_id"] = self._ui_id
                ui["invoice_no"] = self._ui_inv
            ui["session_token"] = self._ui_tok
            ui["nonce"] = self._ui_nonce
            if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.15):
                if self.workflow_id == "A" and isinstance(ui.get("dependents"), list):
                    ui["dependents"] = _shuffle_non_identity(ui["dependents"], rng)
                elif self.workflow_id == "B" and isinstance(ui.get("items"), list):
                    ui["items"] = _shuffle_non_identity(ui["items"], rng)
            return ui

        def __getattr__(self, name: str) -> Any:
            return getattr(self._inner, name)

    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        backend = base_bf(workflow_id, input_data, clock)
        if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.35):
            off = rng.randint(5, 5000)
            if workflow_id == "A" and hasattr(backend, "_seq"):
                backend._seq += off
            elif workflow_id == "B":
                if hasattr(backend, "_order_seq"):
                    backend._order_seq += off
                if hasattr(backend, "_entry_seq"):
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
        inner = base_sf(workflow_id, backend, clock, user_id, device_id, session_seq)
        return _NoisySessionProxy(inner, workflow_id, clock)

    return backend_factory, session_factory
