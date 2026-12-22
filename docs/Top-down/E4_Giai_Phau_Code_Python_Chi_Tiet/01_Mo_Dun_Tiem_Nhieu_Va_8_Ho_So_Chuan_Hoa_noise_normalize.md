# Chương 01: Mô-đun Tiêm Nhiễu Môi Trường (`Z0–Z2`) & 8 Hồ Sơ Chuẩn Hóa Quan Sát (`mr/noise.py`, `mr/__init__.py`, `mr/normalize.py`)

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Bảng thành phần có 24 ô cumulative và 24 ô leave-one-out. Safety có 34 mutant × ba mức nhiễu; mỗi tổ hợp tìm witness đầu tiên rồi kiểm tra golden và hợp đồng độc lập cùng lịch/seed. CSV vẫn xuất Wilson cho 102 tổ hợp và kiểm định với hằng số DLD 0,104. Đây là mô tả cách code tính; suy luận quần thể từ các quan sát lặp theo mutant cần thận trọng. DLD gốc báo tỷ lệ vi phạm giả trung bình theo ứng dụng, khác mẫu số lịch golden của P0.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E4 đánh giá 24 ô chính, 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out) và 102 tổ hợp safety trên đủ 34 mutant × Z0/Z1/Z2. Lỗi N3 được phát lại bằng oracle độc lập tại đúng lịch và seed nhiễu. Log có 9.804 dòng E4 trên tổng 13.996 dòng. N3 vẫn xác nhận 102/102 lỗi và không có báo động giả trên golden.

---

## Phần A: Giải Phẫu Chi Tiết [`mr/__init__.py`](../../../mr/__init__.py)  & [`mr/noise.py`](../../../mr/noise.py) 

### Tổng quan cấu trúc 100% dòng code của `mr/__init__.py` (439 dòng) và `mr/noise.py` (439 dòng)

| File | Khoảng dòng | Thành phần | Nhiệm vụ chính |
| :--- | :---: | :--- | :--- |
| [`mr/__init__.py`](../../../mr/__init__.py) | `` | Docstring & Re-exports | Gom các hằng số và hàm công khai từ `mr.noise`, `mr.normalize`, `mr.relations` lên cấp gói `mr` |
| [`mr/__init__.py`](../../../mr/__init__.py) | `` | `__all__` | Khai báo danh sách 11 biểu tượng xuất khẩu chính thức của gói `mr` |
| [`mr/noise.py`](../../../mr/noise.py) | `` | Docstring, Imports & `VALID_NOISE_LEVELS` | Nhập `copy`, `hashlib`, `random`, kiểu factory từ `mr.relations`, `WorkflowA/B` và chốt `("Z0", "Z1", "Z2")` |
| [`mr/noise.py`](../../../mr/noise.py) | `` | `_shuffle_non_identity` | Xáo trộn bản sao sâu của danh sách, cưỡng bức dịch vòng nếu kết quả trùng thứ tự gốc khi `len >= 2` |
| [`mr/noise.py`](../../../mr/noise.py) | `` | Đầu hàm `make_noisy_factories` | Kiểm tra hợp lệ `noise_level`, trả thẳng factory gốc cho `Z0`, hoặc khởi tạo `rng = random.Random(seed)` |
| [`mr/noise.py`](../../../mr/noise.py) | `` | Lớp vỏ bọc `_NoisyWorkflowA` | Ghi đè `__init__`, `_inject_token_salt`, `run_step`, `restore`, `observe`, `observe_surface_ui` cho Workflow A |
| [`mr/noise.py`](../../../mr/noise.py) | `` | Lớp vỏ bọc `_NoisyWorkflowB` | Ghi đè 6 phương thức tương ứng cho Workflow B (bổ sung cả `order_id` và `invoice_no` trên UI bề mặt) |
| [`mr/noise.py`](../../../mr/noise.py) | `` | `backend_factory` & `session_factory` | Dịch bộ đếm tự tăng `_seq` / `_order_seq` / `_entry_seq` một lượng `off` $\in [5, 5000]$ và khởi tạo phiên bọc nhiễu |

---

### Khối A.0 (`mr/__init__.py:`): Giao Diện Xuất Khẩu Của Gói `mr`

#### 1. Trích đoạn code gốc ([mr/\_\_init\_\_.py:L1–L36](../../../mr/__init__.py#L1-L36))


```python
"""Metamorphic relations (MR1-MR5), idempotence checker, normalization, and noise injection."""

from mr.noise import VALID_NOISE_LEVELS, make_noisy_factories
from mr.normalize import (
    VALID_NORM_LEVELS,
    VALID_NORM_PROFILES,
    diff_normalized_obs,
    normalize_obs,
)
from mr.relations import (
    CheckResult,
    check_idempotence,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    run_continuous,
)

__all__ = [
    "CheckResult",
    "VALID_NOISE_LEVELS",
    "VALID_NORM_LEVELS",
    "VALID_NORM_PROFILES",
    "check_idempotence",
    "check_mr1",
    "check_mr2",
    "check_mr3",
    "check_mr4",
    "check_mr5",
    "diff_normalized_obs",
    "make_noisy_factories",
    "normalize_obs",
    "run_continuous",
]
```
#### 2. Giải phẫu Cú pháp & Ý nghĩa Kỹ thuật

* File `__init__.py` biến thư mục `mr/` thành một Python package chính quy và gom các API cốt lõi (`make_noisy_factories`, `normalize_obs`, `diff_normalized_obs`, `check_mr1..4`) lên không gian tên `mr`.
* Danh sách đặc biệt `__all__` quy định rõ những tên nào là giao diện công khai ổn định của gói khi công cụ kiểm tra tĩnh (linter/type-checker) hoặc lệnh `from mr import *` quét qua. (Các hàm chuyên biệt bổ sung ở Wave 1–2 như `check_mr5`, `VALID_NORM_PROFILES`, `classify_spurious_diff_components` được import tường minh từ module con `mr.relations` và `mr.normalize`).

---

### Khối A.1 (`mr/noise.py:`): Imports, Hằng Số Cấp Nhiễu & Hàm Xáo Trộn Cưỡng Bức Khác Đồng Nhất (`_shuffle_non_identity`)

#### 1. Trích đoạn code gốc ([mr/noise.py:L1–L30](../../../mr/noise.py#L1-L30))


```python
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

```

Khi truyền factory mutant, bộ nhiễu dùng proxy ủy quyền để giữ hành vi mutant. Golden không truyền factory dùng các subclass nhiễu. Z0 giữ factory gốc. Z1/Z2 dùng RNG có seed. Việc gọi thêm observe trước retry có thể tiêu thụ thêm lượt RNG, vì vậy một số ablation đổi giá trị dù seed không đổi. Phải lấy số liệu từ CSV hiện hành.

### Khối A.2 (`mr/noise.py:`): Đầu Hàm `make_noisy_factories` & Lớp Vỏ Bọc `_NoisyWorkflowA`

#### 1. Trích đoạn code gốc ([mr/noise.py:L32–L137](../../../mr/noise.py#L32-L137))


```python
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

```
### Khối A.3 (`mr/noise.py:`): Lớp `_NoisyWorkflowB`, `backend_factory` & `session_factory`

#### 1. Trích đoạn code gốc ([mr/noise.py:L138–L439](../../../mr/noise.py#L138-L439))


```python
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
```
## Phần B: Giải Phẫu Chi Tiết [`mr/normalize.py`](../../../mr/normalize.py) 

### Tổng quan cấu trúc 100% dòng code của `mr/normalize.py` (172 dòng)

| source | component | purpose |
| --- | --- | --- |
| [L1–L34](../../../mr/normalize.py#L1-L34) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L35–L56](../../../mr/normalize.py#L35-L56) | `_IdCanonicalizer` | Assigns deterministic sequential tags ('id_0', 'inv_0', ...) within one Obs. |
| [L59–L99](../../../mr/normalize.py#L59-L99) | `_normalize_value` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L102–L111](../../../mr/normalize.py#L102-L111) | `normalize_obs` | Normalize an observation dictionary according to profile ``N0``..``N3`` or ``N3_no_*``. |
| [L114–L127](../../../mr/normalize.py#L114-L127) | `classify_spurious_diff_components` | Map diff field names to the normalization component categories that trigger them. |
| [L141–L165](../../../mr/normalize.py#L141-L165) | `_collect_struct_diffs` | Collect differing keys, unwrapping record containers and dotting nested struct leaves. |
| [L168–L172](../../../mr/normalize.py#L168-L172) | `diff_normalized_obs` | Return sorted differing field paths, drilling into record containers and ``personal_info`` leaves. |


---

### Khối B.1 (`mr/normalize.py:`): Ma Trận 8 Hồ Sơ `NORM_PROFILE_FLAGS` & 7 Tập Khóa `frozenset`

#### 1. Trích đoạn code gốc ([mr/normalize.py:L1–L33](../../../mr/normalize.py#L1-L33))


```python
"""Observation normalization (N0-N3) and field-level diffing for metamorphic checks."""

from __future__ import annotations

import copy
import json
from typing import Any, Sequence

VALID_NORM_LEVELS: tuple[str, ...] = ("N0", "N1", "N2", "N3")
NORM_PROFILE_FLAGS: dict[str, tuple[bool, bool, bool, bool]] = {
    "N0": (False, False, False, False),
    "N1": (True, False, False, False),
    "N2": (True, True, False, False),
    "N3": (True, True, True, True),
    "N3_no_timestamps": (False, True, True, True),
    "N3_no_ids": (True, False, True, True),
    "N3_no_tokens": (True, True, False, True),
    "N3_no_unordered": (True, True, True, False),
}
VALID_NORM_PROFILES: tuple[str, ...] = tuple(NORM_PROFILE_FLAGS.keys())

_TIMESTAMP_KEYS: frozenset[str] = frozenset(
    {"timestamps", "created_at", "updated_at", "submitted_at"}
)
_ID_KEYS: frozenset[str] = frozenset(
    {"record_id", "submission_ids", "order_id", "ledger_entry_ids"}
)
_INVOICE_KEYS: frozenset[str] = frozenset({"invoice_no"})
_EPHEMERAL_KEYS: frozenset[str] = frozenset({"session_token", "nonce"})
_UNORDERED_LIST_KEYS: frozenset[str] = frozenset({"unordered_tags", "dependents", "items"})
_DRILL_KEYS: frozenset[str] = frozenset({"final_record", "final_order"})
_NESTED_STRUCT_KEYS: frozenset[str] = frozenset({"personal_info"})

```
#### 2. Giải phẫu Kỹ thuật: Tại Sao Phải Có Cả 4 Cấp Tích Lũy Lẫn 4 Hồ Sơ Leave-One-Out?

Nhìn vào bộ 4 cờ `(use_ts, use_ids, use_tokens, use_unordered)` trong `NORM_PROFILE_FLAGS`:

| Hồ sơ chuẩn hóa | Nhóm (`profile_kind`) | `use_ts` (Timestamps) | `use_ids` (IDs & Invoices) | `use_tokens` (Tokens & Nonces) | `use_unordered` (Unordered Lists) | Mục đích thực nghiệm trong E4 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`N0`** | `cumulative` | `False` | `False` | `False` | `False` | So sánh thô hoàn toàn (*raw exact comparison*) |
| **`N1`** | `cumulative` | **`True`** | `False` | `False` | `False` | Chỉ lọc dấu thời gian |
| **`N2`** | `cumulative` | **`True`** | **`True`** | `False` | `False` | Lọc dấu thời gian + chuẩn hóa ID/hóa đơn |
| **`N3`** | `cumulative` | **`True`** | **`True`** | **`True`** | **`True`** | Chuẩn hóa đầy đủ cả 4 thành phần (mặc định của framework) |
| **`N3_no_timestamps`** | `leave_one_out` | **`False`** | `True` | `True` | `True` | Giữ `N3` nhưng **tắt riêng bộ lọc thời gian** |
| **`N3_no_ids`** | `leave_one_out` | `True` | **`False`** | `True` | `True` | Giữ `N3` nhưng **tắt riêng bộ chuẩn hóa ID/hóa đơn** |
| **`N3_no_tokens`** | `leave_one_out` | `True` | `True` | **`False`** | `True` | Giữ `N3` nhưng **tắt riêng bộ lọc token/nonce** |
| **`N3_no_unordered`** | `leave_one_out` | `True` | `True` | `True` | **`False`** | Giữ `N3` nhưng **tắt riêng bộ sắp xếp danh sách không thứ tự** |

**Điểm mấu chốt giải quyết phản biện khoa học (Wave 2 Hardening):**
1. Trong thang tích lũy `N0 -> N1 -> N2 -> N3`, bước nhảy từ `N2 = (True, True, False, False)` lên `N3 = (True, True, True, True)` bật **đồng thời 2 công tắc** (`use_tokens` và `use_unordered`).
2. Thêm vào đó, trên oracle `MR`, vì `session_token` và `nonce` luôn thay đổi mỗi khi `restore`, cả `N0`, `N1` và `N2` đều bão hòa ở mức **`100%` báo động giả (`400/400`)** — hiện tượng *ceiling masking* khiến phép trừ bậc thang `N0 -> N1 -> N2` bị che khuất bởi `tokens_nonces`!
3. Bốn hồ sơ **Leave-One-Out (`N3_no_*`)** phá vỡ hoàn toàn hiện tượng che khuất trần này: bắt đầu từ trạng thái sạch `0.0%` của `N3`, ta rút đúng 1 viên gạch ra. Nếu rút viên gạch nào ra mà báo động giả vọt lên trên ngưỡng `10.4%` ở `Z2` (thực tế vọt lên `100%`, `100%`, `100%`, `97.50%` trên `MR` và `100%`, `100%`, `100%`, `12.75%` trên `B2`), ta chứng minh được **tính cần thiết độc lập (individual necessity)** của cả 4 thành phần!

---

### Khối B.2 (`mr/normalize.py:`): Chuẩn Hóa Bảo Toàn Quan Hệ `_IdCanonicalizer` & Hàm Đệ Quy `_normalize_value`

#### 1. Trích đoạn code gốc ([mr/normalize.py:L35–L112](../../../mr/normalize.py#L35-L112))


```python
class _IdCanonicalizer:
    """Assigns deterministic sequential tags ('id_0', 'inv_0', ...) within one Obs."""

    def __init__(self) -> None:
        self._id_map: dict[str, str] = {}
        self._inv_map: dict[str, str] = {}

    def canonical_id(self, value: Any) -> Any:
        if not isinstance(value, str) or value == "":
            return value
        key = f"s:{value}"
        if key not in self._id_map:
            self._id_map[key] = f"id_{len(self._id_map)}"
        return self._id_map[key]

    def canonical_invoice(self, value: Any) -> Any:
        if not isinstance(value, str) or value == "":
            return value
        key = f"s:{value}"
        if key not in self._inv_map:
            self._inv_map[key] = f"inv_{len(self._inv_map)}"
        return self._inv_map[key]


def _normalize_value(
    value: Any,
    flags: tuple[bool, bool, bool, bool],
    canon: _IdCanonicalizer,
    parent_key: str | None = None,
) -> Any:
    use_ts, use_ids, use_tokens, use_unordered = flags
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key in sorted(value.keys()):
            if use_ts and key in _TIMESTAMP_KEYS:
                continue
            if use_tokens and key in _EPHEMERAL_KEYS:
                continue

            raw_child = value[key]
            if use_ids and key in _ID_KEYS:
                if isinstance(raw_child, list):
                    norm_child = [canon.canonical_id(item) for item in raw_child]
                else:
                    norm_child = canon.canonical_id(raw_child)
            elif use_ids and key in _INVOICE_KEYS:
                if isinstance(raw_child, list):
                    norm_child = [canon.canonical_invoice(item) for item in raw_child]
                else:
                    norm_child = canon.canonical_invoice(raw_child)
            else:
                norm_child = _normalize_value(raw_child, flags, canon, parent_key=key)

            if use_unordered and key in _UNORDERED_LIST_KEYS and isinstance(norm_child, list):
                norm_child = sorted(
                    norm_child,
                    key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")),
                )
            result[key] = norm_child
        return result

    if isinstance(value, list):
        return [_normalize_value(item, flags, canon, parent_key=parent_key) for item in value]

    return copy.deepcopy(value)


def normalize_obs(obs: dict[str, Any], level: str = "N3") -> dict[str, Any]:
    """Normalize an observation dictionary according to profile ``N0``..``N3`` or ``N3_no_*``."""
    if level not in NORM_PROFILE_FLAGS:
        raise ValueError(f"Unsupported norm_level={level!r}; expected one of {VALID_NORM_PROFILES}")
    flags = NORM_PROFILE_FLAGS[level]
    if not any(flags):
        return copy.deepcopy(obs)

    canon = _IdCanonicalizer()
    return _normalize_value(obs, flags, canon)

```
#### 2. Giải phẫu Cú pháp & Bốn Chốt Bảo Vệ An Toàn Không Che Khuất Lỗi (Why `N3` Never Masks Real Bugs)

Tại sao chuẩn hóa ID mà không xóa trắng luôn trường `record_id`, `submission_ids`, `order_id`, `ledger_entry_ids` như cách làm với `timestamps` và `session_token`? Hãy xem cách `_IdCanonicalizer` bảo vệ 100% tính đúng đắn ngữ nghĩa:
1. **Bảo vệ lỗi mất bản ghi (`if value is None or value == "": return value`, ``):**
   * Nếu bản chạy chuẩn đã commit thành công (`record_id = "rec_0001"` $\to$ chuẩn hóa thành `"id_0"`), còn một mutant bị lỗi không commit (`record_id = ""` $\to$ giữ nguyên `""`), thì `"id_0" != ""` vẫn **bắt lỗi chính xác 100%**!
2. **Bảo vệ lỗi nhân đôi tác động ngoài (`Multiplicity / MR4`):**
   * Mỗi lần `normalize_obs(obs)` chạy, một đối tượng `_IdCanonicalizer` mới được tạo riêng cho `obs` đó .
   * Bản chạy chuẩn có 1 bản ghi `submission_ids = ["rec_0055"]` $\to$ `["id_0"]` (và `record_id = "rec_0055"` $\to$ `"id_0"`, bảo toàn cả quan hệ tham chiếu khóa ngoại `record_id in submission_ids`!).
   * Bản chạy bị lỗi gửi đúp (`-R` hoặc mutant `M11_B`, `M12_B`, `P05`) có 2 bản ghi `submission_ids = ["rec_3011", "rec_3012"]` $\to$ `["id_0", "id_1"]`. Khi so sánh `["id_0"] != ["id_0", "id_1"]`, lỗi gửi đúp bị phát hiện ngay lập tức!
3. **Thứ tự duyệt khóa tất định (`for key in sorted(value.keys):`, ``):**
   * Bởi vì `_IdCanonicalizer` đánh số `id_0, id_1...` theo thứ tự gặp khóa đầu tiên, việc duyệt `sorted(value.keys)` đảm bảo thứ tự ghé thăm các trường trong `dict` hoàn toàn cố định (ví dụ ở Workflow B luôn duyệt `ledger_entry_ids` trước `order_id`, nên `led_XXXX -> id_0` và `ord_XXXX -> id_1` nhất quán tuyệt đối giữa mọi lần chạy!).
4. **Tối ưu thoát nhanh cho `N0` (`if not any(flags): return copy.deepcopy(obs)`, ``):**
   * Khi cả 4 cờ đều là `False` (`N0`), hàm trả ngay bản sao sâu `deepcopy(obs)` không chạm vào bất kỳ trường nào.

---

### Khối B.3 (`mr/normalize.py:`): Phân Loại Nguồn Nhiễu (`classify_spurious_diff_components`) & Tìm Trường Lệch Cấp Lá (`diff_normalized_obs`)

#### 1. Trích đoạn code gốc ([mr/normalize.py:L114–L172](../../../mr/normalize.py#L114-L172))


```python
def classify_spurious_diff_components(diff_fields: Sequence[str]) -> set[str]:
    """Map diff field names to the normalization component categories that trigger them."""
    triggered: set[str] = set()
    id_and_invoice_keys = _ID_KEYS | _INVOICE_KEYS
    for field in diff_fields:
        if field in _TIMESTAMP_KEYS:
            triggered.add("timestamps")
        elif field in id_and_invoice_keys:
            triggered.add("ids_invoices")
        elif field in _EPHEMERAL_KEYS:
            triggered.add("tokens_nonces")
        elif field in _UNORDERED_LIST_KEYS:
            triggered.add("unordered_lists")
    return triggered


def json_values_equal(a: Any, b: Any) -> bool:
    """Strict JSON equality distinguishing bool from int/float (True != 1, False != 0)."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_values_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_values_equal(x, y) for x, y in zip(a, b))
    return a == b


def _collect_struct_diffs(
    expected: dict[str, Any],
    actual: dict[str, Any],
    diffs: set[str],
    prefix: str = "",
) -> None:
    """Collect differing keys, unwrapping record containers and dotting nested struct leaves."""
    all_keys = sorted(set(expected.keys()) | set(actual.keys()))
    for key in all_keys:
        label = f"{prefix}.{key}" if prefix else key
        if key not in expected or key not in actual:
            diffs.add(label)
            continue

        exp_val = expected[key]
        act_val = actual[key]
        if json_values_equal(exp_val, act_val):
            continue

        if not prefix and key in _DRILL_KEYS and isinstance(exp_val, dict) and isinstance(act_val, dict):
            _collect_struct_diffs(exp_val, act_val, diffs, prefix="")
        elif key in _NESTED_STRUCT_KEYS and isinstance(exp_val, dict) and isinstance(act_val, dict):
            _collect_struct_diffs(exp_val, act_val, diffs, prefix=label)
        else:
            diffs.add(label)


def diff_normalized_obs(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    """Return sorted differing field paths, drilling into record containers and ``personal_info`` leaves."""
    diffs: set[str] = set()
    _collect_struct_diffs(expected, actual, diffs)
    return sorted(diffs)
```
#### 2. Giải phẫu Cú pháp & Ý nghĩa Kỹ thuật

* **Cơ chế hoạt động đôi của `_collect_struct_diffs`  và `classify_spurious_diff_components` :**
  1. Trước tiên, `_collect_struct_diffs` đệ quy so sánh `expected` và `actual`:
     * Nếu gặp khóa hộp chứa cấp đỉnh `key in _DRILL_KEYS` (`final_record` hoặc `final_order`) và cả hai bên đều là `dict` (`chưa bị None`), nó **mở hộp mà không gắn tiền tố** (`prefix=""`). Nhờ vậy, khi `final_record["dependents"]` hoặc `final_order["items"]` bị xáo trộn thứ tự, tên trường xuất ra là `"dependents"` hoặc `"items"` (khớp trực tiếp với `_UNORDERED_LIST_KEYS`!). Ngược lại, nếu một bên là `dict` còn bên kia là `None` (lỗi mất toàn bộ bản ghi commit), điều kiện `isinstance(..., dict)` sai nên nó ghi nhận đúng `"final_record"` hoặc `"final_order"`.
     * Nếu gặp `key in _NESTED_STRUCT_KEYS` (`personal_info`), nó đi sâu xuống với `prefix="personal_info"`, tạo ra tên trường cấp lá chính xác như `"personal_info.email"` hay `"personal_info.full_name"`.
  2. Kế tiếp, `classify_spurious_diff_components(diff_fields)` nhận danh sách trường lệch từ `diff_normalized_obs` và ánh xạ vào tập hợp `set[str]` gồm tối đa 4 nhãn nguyên nhân: `"timestamps"`, `"ids_invoices"`, `"tokens_nonces"`, `"unordered_lists"`.
  3. Dùng `set[str]` làm kiểu trả về là một quyết định thống kê chuẩn xác: nếu trong cùng một lịch chạy, cả `session_token` và `nonce` cùng lệch, `triggered` chỉ chứa một phần tử `"tokens_nonces"`, giúp các cột `ts_trigger_rate`, `id_trigger_rate`, `token_trigger_rate`, `unordered_trigger_rate` trong [`tables/e4_component_ablation.csv`](../../../tables/e4_component_ablation.csv) phản ánh đúng **tỉ lệ lịch chạy $\in [0.0, 1.0]$ bị kích hoạt bởi nhóm nhiễu đó** (không bao giờ cộng trùng vượt quá `1.0`!).
