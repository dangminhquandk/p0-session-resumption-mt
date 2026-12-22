# Chương 03: Nền Tảng SUT, Đồng Hồ Giả & Workflow A (`sut/base.py`, `sut/clock.py`, `sut/__init__.py`, `sut/workflow_a.py`)

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Phần A: Hợp Đồng Chung & Cô Lập JSON ([`sut/base.py`](../../../sut/base.py), ``)

### 1. Trích đoạn code gốc ([sut/base.py:L1–L81](../../../sut/base.py#L1-L81))


```python
"""Shared base contract and boundary-state configuration for Workflow SUTs."""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
from typing import Any

BoundaryFlags = tuple[bool, bool, bool, bool]  # (use_I, use_D, use_P, use_R)

CONFIG_TO_FLAGS: dict[str, BoundaryFlags] = {
    "full": (True, True, True, True),
    "-I": (False, True, True, True),
    "-D": (True, False, True, True),
    "-P": (True, True, False, True),
    "-R": (True, True, True, False),
}

FAULT_CLASS_BY_CONFIG: dict[str, str] = {
    "full": "none",
    "-I": "identity_loss",
    "-D": "data_loss",
    "-P": "step_error",
    "-R": "duplicate_effect",
}


class WorkflowSUT(ABC):
    """Abstract base class for multi-step stateful workflow SUTs (A and B)."""

    workflow_id: str

    @abstractmethod
    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        """Execute a single workflow step deterministically using FakeClock."""

    @abstractmethod
    def get_next_step(self) -> int | None:
        """Return the next step index to execute based on session progress, or None if finished."""

    @abstractmethod
    def finalize_resumed_session(self) -> None:
        """Handle post-restore completion or pending effect flush when remaining steps == 0."""

    @abstractmethod
    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        """Replay an effect-bearing request (e.g. post-commit retry) with given or current op_id."""

    @abstractmethod
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        """Serialize boundary state B_k at cut_k according to (use_I, use_D, use_P, use_R)."""

    @abstractmethod
    def save_all(self) -> dict[str, Any]:
        """Serialize full live session state (B_k + event log + UI buffers + live context)."""

    @abstractmethod
    def save_all_structural(self) -> dict[str, Any]:
        """Serialize live structural session state without transient attachment/catalog buffers."""

    @abstractmethod
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        """Restore boundary state onto a fresh session instance; return False if identity is rejected."""

    @abstractmethod
    def observe(self) -> dict[str, Any]:
        """Return raw observation dictionary before environment normalization."""

    @abstractmethod
    def observe_surface_ui(self) -> dict[str, Any]:
        """Return client-side surface UI state (current visible fields and step index) for B2 baseline."""

    @staticmethod
    def serialized_size_bytes(obj: dict[str, Any]) -> int:
        """Compute canonical compact UTF-8 JSON byte length."""
        return len(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8"))

    @staticmethod
    def json_roundtrip(obj: dict[str, Any]) -> dict[str, Any]:
        """Enforce strict JSON boundary isolation with zero shared mutable references."""
        return json.loads(json.dumps(obj, sort_keys=True))
```
### 2. Giải phẫu Cú pháp Python

* **`BoundaryFlags = tuple[bool, bool, bool, bool]` :** Tạo bí danh kiểu (*type alias*). Từ đây hễ thấy `BoundaryFlags`, hãy hiểu đó là bộ 4 cờ `True/False` ứng với `(use_I, use_D, use_P, use_R)`.
* **`WorkflowSUT(ABC)` và 10 hàm `@abstractmethod` :** Định nghĩa giao diện chung để bộ oracle trong `mr/relations.py` gọi `sut.save(...)`, `sut.restore(...)`, `sut.observe(...)` mà **không cần phân biệt** bên dưới đang chạy Workflow A hay Workflow B (tính đa hình — *polymorphism*).
* **`serialized_size_bytes` :** Chuỗi JSON nén bỏ mọi khoảng trắng (`separators=(",", ":")`), sắp xếp khóa theo thứ tự bảng chữ cái (`sort_keys=True`), chuyển sang mảng byte UTF-8 rồi đếm độ dài `len(...)` — ra đúng số byte thực tế của snapshot $B_k$, `save_all_structural`, và `save_all`.
* **`json_roundtrip` :** `json.dumps(...)` biến dictionary trên RAM thành một chuỗi chữ phẳng hoàn toàn, sau đó `json.loads(...)` dựng lại thành một dictionary mới toanh ở vùng nhớ khác.

### 3. Ý nghĩa Kỹ thuật: Tại sao `json_roundtrip` cực kỳ quan trọng?

Trong Python, nếu `save` chỉ gán `snap["D"]["dependents"] = self.dependents`, thì `snap` và phiên cũ `sut_pre` sẽ **trỏ chung vào cùng một vùng nhớ list**! Khi `sut_post` sửa `dependents` trên phiên mới, dữ liệu cũ cũng bị sửa lây (lỗi tham chiếu ngầm). `json_roundtrip` cắt đứt mọi sợi dây tham chiếu RAM, mô phỏng chính xác việc phiên cũ gửi snapshot qua mạng/ổ cứng sang một phiên mới hoàn toàn độc lập.

---

## Phần B: Đồng Hồ Giả Tất Định ([`sut/clock.py`](../../../sut/clock.py), ``)

### 1. Trích đoạn code gốc ([sut/clock.py:L8–L33](../../../sut/clock.py#L8-L33))


```python
class FakeClock:
    """Controllable monotonic/skewable UTC clock for reproducible runs."""

    def __init__(self, initial_iso: str = "2026-12-07T00:00:00Z") -> None:
        normalized = initial_iso.replace("Z", "+00:00")
        self._now = datetime.fromisoformat(normalized).astimezone(timezone.utc)

    def now(self) -> datetime:
        """Return current deterministic UTC timestamp."""
        return self._now

    def now_iso(self) -> str:
        """Return current deterministic timestamp in ISO-8601 UTC format."""
        return self._now.isoformat().replace("+00:00", "Z")

    def advance(self, seconds: float) -> datetime:
        """Advance clock forward by ``seconds``."""
        if seconds < 0:
            raise ValueError("FakeClock.advance requires non-negative seconds")
        self._now += timedelta(seconds=seconds)
        return self._now

    def apply_skew(self, seconds: float) -> datetime:
        """Shift clock by positive or negative ``seconds``."""
        self._now += timedelta(seconds=seconds)
        return self._now
```
### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* Chữ `"Z"` cuối chuỗi ISO-8601 (`"2026-12-07T00:00:00Z"`) là viết tắt của múi giờ UTC (`+00:00`). Python chuyển chuỗi thành đối tượng `datetime`, và mỗi khi workflow chạy 1 bước (`run_step`) thì gọi `self.clock.advance(1.0)` (+1 giây), còn khi khôi phục (`restore`) thì gọi `self.clock.advance(60.0)` (+60 giây).
* **Lợi ích:** Chạy `make e1` vào bất kỳ ngày nào trong năm, `timestamps` của cùng một đầu vào và `clock_seed` luôn giống nhau từng giây, không bao giờ phụ thuộc giờ hệ thống máy tính.

---

## Phần C: Nhà Máy Khởi Tạo ([`sut/__init__.py`](../../../sut/__init__.py), ``)

### 1. Trích đoạn code gốc ([sut/__init__.py:L31–L131](../../../sut/__init__.py#L31-L131))


```python
def create_backend(
    workflow_id: str,
    input_data: dict[str, Any],
    clock: FakeClock,
) -> SubmissionStore | SQLiteLedger:
    """Create and seed the external state backend for workflow A or B."""
    del clock
    if workflow_id == "A":
        return SubmissionStore()

    if workflow_id == "B":
        ledger = SQLiteLedger()
        seed_src = input_data.get("seed_state", input_data)
        seeded_customers: set[str] = set()
        seeded_items: set[tuple[str, str]] = set()

        for cust in seed_src.get("customers", []):
            cid = str(cust["customer_id"])
            ledger.seed_customer(
                customer_id=cid,
                balance=float(cust.get("balance", 10000.0)),
                name=str(cust.get("name", "")),
                credit_limit=float(cust.get("credit_limit", 10000.0)),
            )
            seeded_customers.add(cid)

        for inv in seed_src.get("inventory", []):
            wh = str(inv["warehouse_id"])
            iid = str(inv["item_id"])
            ledger.seed_item(
                warehouse_id=wh,
                item_id=iid,
                stock=int(inv.get("stock", 100)),
                unit_price=float(inv.get("unit_price", 10.0)),
                item_name=str(inv.get("item_name", "")),
            )
            seeded_items.add((wh, iid))

        steps = input_data.get("steps", {})
        step1 = steps.get(1) or steps.get("1") or input_data.get("step_1") or input_data
        step2 = steps.get(2) or steps.get("2") or input_data.get("step_2") or input_data

        customer_id = step1.get("customer_id") if isinstance(step1, dict) else None
        warehouse_id = step1.get("warehouse_id") if isinstance(step1, dict) else None
        if customer_id and str(customer_id) not in seeded_customers:
            ledger.seed_customer(
                customer_id=str(customer_id),
                balance=float(input_data.get("initial_balance", step1.get("balance", 10000.0))),
                name=str(step1.get("customer_name", "")),
                credit_limit=float(input_data.get("credit_limit", 10000.0)),
            )

        items = step2.get("items", []) if isinstance(step2, dict) else []
        if warehouse_id and items:
            wh = str(warehouse_id)
            for it in items:
                iid = str(it["item_id"])
                if (wh, iid) not in seeded_items:
                    ledger.seed_item(
                        warehouse_id=wh,
                        item_id=iid,
                        stock=int(it.get("initial_stock", it.get("stock", 100))),
                        unit_price=float(it.get("unit_price", 10.0)),
                        item_name=str(it.get("item_name", "")),
                    )

        return ledger

    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def create_session(
    workflow_id: str,
    backend: SubmissionStore | SQLiteLedger,
    clock: FakeClock,
    user_id: str,
    device_id: str,
    session_seq: int = 0,
) -> WorkflowSUT:
    """Instantiate a fresh WorkflowA or WorkflowB session bound to ``backend``."""
    if workflow_id == "A":
        if not isinstance(backend, SubmissionStore):
            raise TypeError("Workflow A requires a SubmissionStore backend")
        return WorkflowA(
            store=backend,
            clock=clock,
            user_id=user_id,
            device_id=device_id,
            session_seq=session_seq,
        )
    if workflow_id == "B":
        if not isinstance(backend, SQLiteLedger):
            raise TypeError("Workflow B requires a SQLiteLedger backend")
        return WorkflowB(
            ledger=backend,
            clock=clock,
            user_id=user_id,
            device_id=device_id,
            session_seq=session_seq,
        )
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
```

Factory tạo backend và phiên riêng cho mỗi quỹ đạo. Workflow B ưu tiên seed_state, sau đó có nhánh khởi tạo dự phòng từ thông tin đầu vào, gồm initial_balance và initial_stock. Oracle thuần hàm trong sut/reference.py phải tuân thủ cùng quy tắc nghiệp vụ nhưng không chạy lại workflow.

## Phần D: Giải Phẫu Chi Tiết [`sut/workflow_a.py`](../../../sut/workflow_a.py) 

### D.1 Kho Lưu Trữ Bền Vững `SubmissionStore` 

#### 1. Trích đoạn code gốc ([workflow_a.py:L12–L90](../../../sut/workflow_a.py#L12-L90))


```python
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
```
*(Các hàm `count`, `records`, `latest`, `find_by_op_id` ở `` lần lượt trả về số lượng hồ sơ, toàn bộ bản sao nông `{**r, "dependents": ...}`, bản mới nhất `self._records[-1]`, hoặc tìm bản đầu tiên trùng `op_id`.)*

#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **Cơ chế chống ghi trùng (*Idempotency Key Deduplication*, ``):** Trước khi tạo bản ghi mới `rec_0001`, `submit` gọi `self.find_by_op_id(op_id)`. Nếu `op_id` đã tồn tại trong `self._records`, nó trả về ngay bản ghi cũ và **không tăng `self._seq`**, không thêm dòng mới!
* Đây là trái tim của thuộc tính **(R) Receipt**: phiên trước ngắt (`session_seq=0`) mang `op_A_0000`; phiên sau khôi phục (`session_seq=1`) mặc định mang `op_A_0001`. Nếu có `(R)` thì `restore` khôi phục lại `op_A_0000`, nên `replay_effect` gửi `op_A_0000` $\to$ bị `find_by_op_id` chặn đứng. Nếu thiếu `(R)` (`-R`), phiên mới giữ nguyên `op_A_0001 != op_A_0000` $\to$ `SubmissionStore` tưởng là yêu cầu mới và ghi thành `rec_0002` (nộp hồ sơ 2 lần)!

---

### D.2 Khởi tạo `WorkflowA`, Tạo Token Ảo & Chạy Bước `run_step` 

#### 1. Trích đoạn code gốc ([workflow_a.py:L106–L249](../../../sut/workflow_a.py#L106-L249))


```python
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
```



```python
    def _refresh_volatile_tokens(self) -> None:
        self._refresh_seq += 1
        seed_material = (
            f"A|{self.user_id}|{self.device_id}|{self.session_id}|"
            f"{self.session_seq}|{self._refresh_seq}|{self.clock.now_iso()}"
        )
        self.session_token = hashlib.sha256(f"tok:{seed_material}".encode("utf-8")).hexdigest()[:24]
        self.nonce = hashlib.sha256(f"nonce:{seed_material}".encode("utf-8")).hexdigest()[:16]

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
        self._validation_cache[f"step_{step_idx}"] = {"valid": True, "validated_at": ts}
        self._draft_history.append({"step": step_idx, "timestamp": ts, "has_dependents": self.has_dependents})
        return result
```

#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **Mã định danh tự sinh theo `session_seq` :**
  * Phiên đầu (`session_seq = 0`): `op_id = "op_A_0000"`.
  * Phiên sau khi ngắt (`session_seq = 1`): `op_id = "op_A_0001"`.
* **Xử lý Bước 3 :** Khi nhận `raw_content` (chuỗi 1.500 byte), `WorkflowA` tính `self.file_hash = hashlib.sha256(raw_content.encode("utf-8")).hexdigest` (64 ký tự) để lưu vào trạng thái biên `D`, đồng thời giữ bản gốc 1.500 byte trong `self._raw_attachment_buffer` (thuộc bộ đệm live, **không** đưa vào $B_k$).
* **Tại sao có `_event_log`, `_validation_cache`, `_draft_history`, `session_token`, `nonce` ?** Đây chính là phần "mỡ thừa" tất yếu của một phiên chạy sống trên RAM: không cần thiết để nối tiếp nghiệp vụ, nên bị cắt bỏ khỏi $B_k$ (chỉ xuất hiện trong `save_all_structural` và `save_all`).

---

### D.3 Máy Trạng Thái, Lưu Snapshot (`save` vs `save_all*`) & Khôi Phục (`restore`) 

#### 1. Trích đoạn code gốc ([workflow_a.py:L251–L371](../../../sut/workflow_a.py#L251-L371))


```python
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
```
* **`save` vs `save_all_structural` vs `save_all` :**
  * `save(cut_k, flags)` gọi `_build_boundary_dict(flags)` đóng gói đúng các khối `I, D, P, R` đang bật `True`, rồi trả qua `self.json_roundtrip(...)`. Trên `input[0], cut_k=3`, kích thước là **`472` bytes**.
  * `save_all_structural` lấy đầy đủ 4 khối `(True, True, True, True)` + `event_log` + `ui_buffers` (`validation_cache`, `session_token`, `nonce`, `draft_history`). Kích thước trên `input[0], cut_k=3` là **`1,128` bytes**.
  * `save_all` lấy `save_all_structural` và nếu đã qua Bước 3 (`3 in self.completed_steps`) thì nhét thêm `raw_attachment_buffer` (1.500 bytes). Kích thước nhảy vọt lên **`2,681` bytes**.

* **Logic 4 khối trong `restore(snapshot, user_id, device_id)` :**

| Khối | Khi CÓ khóa trong `snapshot` (ví dụ `full`) | Khi THIẾU khóa trong `snapshot` (chế độ ablation `-I/-D/-P/-R`) |
| :---: | :--- | :--- |
| **`"I"`** | Kiểm tra `identity.get("user_id") != user_id` $\to$ nếu khác thì trả về `False` (từ chối!). Đúng chủ thì cập nhật `device_id` và giữ `session_id` gốc. | **(`-I`) Bỏ qua kiểm tra chủ sở hữu:** Gán thẳng `self.user_id = user_id` của người gọi! Chính chủ (`MR1`) vẫn qua bình thường, nhưng kẻ lạ (`MR3` nhánh b) chiếm quyền phiên thành công! |
| **`"D"`** | Nạp lại đủ 7 trường dữ liệu (`full_name` $\to$ `declared`). | **(`-D`)** Gọi `self._reset_data_fields` xóa trắng mọi trường về `""`, `[]`, `False`. |
| **`"P"`** | Nạp lại `current_step`, `completed_steps`, `has_dependents`. | **(`-P`)** Đặt lại `current_step = 0`, `completed_steps = []`, `has_dependents = False` $\to$ `get_next_step` quay về Bước 1! |
| **`"R"`** | Nạp lại `self.op_id = str(receipt["op_id"])` (`op_A_0000`) và `effect_committed`. | **(`-R`)** Không động vào `self.op_id`, tức phiên mới giữ nguyên `op_A_0001`, đồng thời đặt `effect_committed = False`. |
| **Cuối hàm** | Luôn chạy `self.clock.advance(60.0)` (+60 giây) và `self._refresh_volatile_tokens` rồi trả về `True`. | Tương tự: tạo ra biến động `timestamps`, `session_token`, `nonce` tự nhiên sau khi nối lại phiên. |

---

### D.4 Điểm Phân Biệt Cốt Tử: `observe` vs `observe_surface_ui` 

#### 1. Trích đoạn code gốc ([workflow_a.py:L373–L419](../../../sut/workflow_a.py#L373-L419))


```python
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
```
#### 2. Ý nghĩa Kỹ thuật

* **`observe`** dựng `final_record` hoàn toàn từ **`self.store.latest`** (kho bền vững đã lưu khi Bước 5 hoàn tất). Do đó tại điểm cắt `post-commit` (`k = 5`), dù tắt `-D` làm biến RAM `self.full_name` bị xóa rỗng, hồ sơ đã nộp xuống `SubmissionStore` vẫn còn nguyên $\to$ `observe` không báo mất dữ liệu sai sự thật (lý giải vì sao `-D` chỉ fail `18/23` điểm cắt trước commit!).
* **`observe_surface_ui`** chỉ đọc các biến trên RAM (`self.full_name`, `self.email`...) để mô phỏng kiểm tra giao diện bề mặt (dùng cho baseline `B2` ở E2 và kiểm tra phụ trong `e1_stress.py`).
