# Chương 02: Kho Đột Biến Không Xâm Lấn — Giải Phẫu `mut/__init__.py`, `mut/registry.py`, `mut/operators.py` & `mut/patterns.py`

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.

---

## Tổng quan cấu trúc 941 dòng của 4 file trong gói `mut/` (trừ `filter.py`)

| File & Khoảng dòng | Thành phần | Nhiệm vụ chính |
| :---: | :--- | :--- |
| `mut/__init__.py`  | Giao diện gói (Package Facade) | Tái xuất (`re-export`) các lớp và hàm công khai qua danh sách `__all__` |
| `mut/registry.py`  | `FAULT_CLASSES` & `MutantSpec` | Định nghĩa 8 tên lớp lỗi chuẩn và cấu trúc siêu dữ liệu bất biến của một mutant |
| `mut/operators.py`  | Imports & `_make_session_wrapper_factories` | Cơ chế Closure sản sinh cặp `(backend_factory, session_factory)` bọc lớp con đột biến |
| `mut/operators.py`  | Lớp lỗi 1: `data_loss` (`M01..M03`) | 5 mutant làm mất/cắt cụt dữ liệu trong `D` + 1 ứng viên tương đương `_M02AEqWorkflowA` |
| `mut/operators.py`  | Lớp lỗi 2: `identity` (`M04..M06`) | 6 mutant phá vỡ xác thực `user_id`/`device_id` hoặc tái sinh `op_id` mới khi `restore` |
| `mut/operators.py`  | Lớp lỗi 3: `step_offset` (`M07..M10`) | 4 mutant dịch lùi/tiến/reset `current_step` hoặc bỏ qua hậu kiểm `declared` sau khôi phục |
| `mut/operators.py`  | Lớp lỗi 4: `multiplicity` (`M11..M13`) | 5 mutant xóa biên lai, tắt khử trùng lặp ở `SubmissionStore`/`SQLiteLedger`, hoặc nhân đôi giỏ hàng |
| `mut/operators.py`  | Lớp lỗi 5: `dependency_connectivity` (`M14..M16`) | 3 mutant làm đứt tham chiếu mặt hàng, nhạy thứ tự khóa `P < D` (`MR5`), hoặc rò rỉ bản ghi mồ côi |
| `mut/operators.py`  | Lớp lỗi 6: `control_dependence` (`M17`) | 1 mutant đánh rơi cờ rẽ nhánh `has_dependents` khỏi thành phần tiến trình `P` |
| `mut/operators.py`  | Lớp lỗi 7: `schema_expiry_atomicity` (`M18..M21`) | 4 mutant lệch schema, lưu nửa chừng, chấp nhận phiên hết hạn, ghi đè nháp cũ + 1 ứng viên tương đương `_M18BEqWorkflowB` |
| `mut/operators.py`  | `build_generated_mutants` | Đóng gói toàn bộ 30 toán tử sinh tự động (`M01–M21`) thành danh sách `list[MutantSpec]` |
| `mut/patterns.py`  | Các lớp `_P01WorkflowA` $\to$ `_P06WorkflowB` | Cài đặt 6 mẫu lỗi thực tế từ vòng đời Android Activity, di trú schema và thanh toán mạng |
| `mut/patterns.py`  | `build_pattern_mutants` | Đóng gói 6 mẫu lỗi thực tế (`P01–P06`, lớp `pattern_based`) thành `list[MutantSpec]` |

---

## Khối 1 (`mut/__init__.py: `): Cổng Xuất Công Khai Của Gói `mut`

### 1. Trích đoạn code gốc ([mut/\_\_init\_\_.py:L1–L24](../../../mut/__init__.py#L1-L24))


```python
"""Mutation operators (M01-M21), real-world patterns (P01-P06), and equivalent-mutant filter."""

from mut.filter import (
    MANIFEST_COLUMNS,
    MutantManifestRow,
    find_witness_for_mutant,
    get_all_mutants,
    screen_all_mutants,
)
from mut.operators import build_generated_mutants
from mut.patterns import build_pattern_mutants
from mut.registry import FAULT_CLASSES, MutantSpec

__all__ = [
    "FAULT_CLASSES",
    "MANIFEST_COLUMNS",
    "MutantManifestRow",
    "MutantSpec",
    "build_generated_mutants",
    "build_pattern_mutants",
    "find_witness_for_mutant",
    "get_all_mutants",
    "screen_all_mutants",
]
```
### 2. Giải phẫu Cú pháp Python

* **Vai trò của `__init__.py`:** Biến thư mục `mut/` thành một gói Python chính thức (*regular package*) và gom các thành phần quan trọng từ 4 file con lên tầng đỉnh (ví dụ bên ngoài có thể viết gọn `from mut import get_all_mutants, MutantSpec`).
* **Biến đặc biệt `__all__: list[str]` :** Khai báo danh sách API công khai chính thức của gói `mut`, giúp IDE gợi ý code chuẩn xác và báo cho linter biết các lệnh import ở `` không phải là import dư thừa.

### 3. Ý nghĩa Kỹ thuật & Liên kết File

`mut/__init__.py` kết nối 4 mô-đun con thành một đường ống hoàn chỉnh: định nghĩa kiểu ([`mut/registry.py`](../../../mut/registry.py)) $\to$ 30 mutant sinh tự động ([`mut/operators.py`](../../../mut/operators.py)) + 6 mutant mẫu thực tế ([`mut/patterns.py`](../../../mut/patterns.py)) $\to$ bộ lọc tương đương 50 đầu vào ([`mut/filter.py`](../../../mut/filter.py)).

---

## Khối 2 (`mut/registry.py: `): Danh Mục 8 Lớp Lỗi & Đặc Tả `MutantSpec`

### 1. Trích đoạn code gốc ([mut/registry.py:L1–L33](../../../mut/registry.py#L1-L33))


```python
"""Shared mutant specification and fault-class registry (non-invasive wrappers over sut/)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from mr.relations import BackendFactory, SessionFactory

FAULT_CLASSES: tuple[str, ...] = (
    "data_loss",
    "identity",
    "step_offset",
    "multiplicity",
    "dependency_connectivity",
    "control_dependence",
    "schema_expiry_atomicity",
    "pattern_based",
)


@dataclass(frozen=True)
class MutantSpec:
    """Metadata and factory constructor for a single workflow mutant."""

    mutant_id: str
    operator_id: str
    workflow: str
    fault_class: str
    expected_mrs: tuple[str, ...]
    description: str
    make_factories: Callable[[], tuple[BackendFactory, SessionFactory]]
    is_equivalent_candidate: bool = False
```
### 2. Giải phẫu Cú pháp Python

* **Tái sử dụng bí danh kiểu từ `mr.relations` :**
  Trong [`mr/relations.py:L1–L1038`](../../../mr/relations.py#L1-L1038), hai kiểu hàm nhà máy đã được định nghĩa sẵn:
  * `BackendFactory = Callable[[str, dict[str, Any], FakeClock], Any]`
  * `SessionFactory = Callable[[str, Any, FakeClock, str, str, int], WorkflowSUT]`
* **`@dataclass(frozen=True)` :** Biến mỗi `MutantSpec` thành hồ sơ chỉ đọc hoàn toàn — đảm bảo không một vòng lặp thực nghiệm nào ở E2, E3 hay E4 có thể vô tình sửa đổi `mutant_id`, `fault_class`, hay `make_factories` giữa chừng.
* **`make_factories: Callable[[], tuple[BackendFactory, SessionFactory]]` :** Lưu một **hàm không đối số** để tạo mới cặp factory mỗi khi cần đánh giá mutant, giữ cho các lượt chạy hoàn toàn cô lập trạng thái với nhau.

### 3. Ý nghĩa Kỹ thuật

* `FAULT_CLASSES` quy định 8 nhóm lỗi chuẩn (7 lớp suy dẫn từ phân tích trạng thái biên $B_k = (I, D, P, R)$ + 1 lớp `pattern_based` gom 6 lỗi thực tế từ hệ thống sản xuất).
* Chú ý sự phân biệt giữa `mutant_id` và `operator_id`: một toán tử đột biến trừu tượng (ví dụ `operator_id = "M01"` — làm rơi trường dữ liệu trong `Save`) có thể được áp dụng lên nhiều vị trí trường khác nhau sinh ra nhiều thể hiện cụ thể (`mutant_id = "M01_A1"`, `"M01_A2"`, `"M01_A3"`), hoặc áp dụng trên cả 2 quy trình A và B (`"M04_A"`, `"M04_B"`). Đó là lý do **21 toán tử `M01–M21` sinh ra 30 mutant**!

---

## Khối 3 (`mut/operators.py: `): Cơ Chế Tiêm Lớp Con Không Xâm Lấn (`_make_session_wrapper_factories`)

### 1. Trích đoạn code gốc ([mut/operators.py:L1–L54](../../../mut/operators.py#L1-L54))


```python
"""Generated mutation operators M01-M21 implemented strictly via subclasses/wrappers."""

from __future__ import annotations

import copy
from typing import Any

import sut as sut_pkg
from mr.relations import BackendFactory, SessionFactory
from mut.registry import MutantSpec
from sut.base import BoundaryFlags
from sut.clock import FakeClock
from sut.sqlite_ledger import SQLiteLedger
from sut.workflow_a import SubmissionStore, WorkflowA
from sut.workflow_b import WorkflowB


def _make_session_wrapper_factories(
    target_wf: str,
    mutant_cls: type[WorkflowA] | type[WorkflowB],
) -> tuple[BackendFactory, SessionFactory]:
    """Build (backend_factory, session_factory) instantiating ``mutant_cls`` for ``target_wf``."""

    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        return sut_pkg.create_backend(workflow_id, input_data, clock)

    def session_factory(
        workflow_id: str,
        backend: Any,
        clock: FakeClock,
        user_id: str,
        device_id: str,
        session_seq: int = 0,
    ) -> Any:
        if workflow_id == target_wf:
            if target_wf == "A":
                return mutant_cls(
                    store=backend,
                    clock=clock,
                    user_id=user_id,
                    device_id=device_id,
                    session_seq=session_seq,
                )
            return mutant_cls(
                ledger=backend,
                clock=clock,
                user_id=user_id,
                device_id=device_id,
                session_seq=session_seq,
            )
        return sut_pkg.create_session(workflow_id, backend, clock, user_id, device_id, session_seq)

    return backend_factory, session_factory

```
### 2. Giải phẫu Cú pháp Python

* **`import sut as sut_pkg` :** Đặt bí danh `sut_pkg` cho gói `sut` để tránh trùng tên với biến cục bộ `sut` thường dùng để chỉ một phiên thực thi trong các hàm kiểm thử.
* **Hàm bậc cao dùng Closure :**
  * `backend_factory` giữ nguyên kho lưu trữ chuẩn (`SubmissionStore` hoặc `SQLiteLedger` đã nạp dữ liệu hạt giống).
  * `session_factory` kiểm tra `if workflow_id == target_wf:`: nếu là `"A"` thì truyền đối số tên `store=backend` vào `mutant_cls(...)`; nếu là `"B"` thì truyền `ledger=backend` vào `mutant_cls(...)` (khớp chính xác chữ ký `__init__` của `WorkflowA` và `WorkflowB`). Nếu gọi nhầm workflow khác thì rơi an toàn về `sut_pkg.create_session(...)`.

### 3. Ý nghĩa Kỹ thuật (Tại Sao Mã Băm SHA-256 Của `sut/` Không Bao Giờ Bị Chạm Tới?)

Trong nhiều công cụ kiểm thử đột biến truyền thống, hệ thống phải sửa trực tiếp mã nguồn trên ổ đĩa (`sut/workflow_a.py`), chạy test rồi hoàn tác — rất dễ để sót mã bẩn nếu tiến trình bị ngắt giữa chừng. Ở đây:
SUT được bọc bằng subclass hoặc proxy khi cấy lỗi và nhiễu. Bộ test hiện tại kiểm tra hành vi và tính tái lập. Không còn bài test Wave cũ khóa băm từng file SUT.
2. Khi chạy Golden SUT, `mr/relations.py` dùng `sut_pkg.create_session` tạo đối tượng `WorkflowA` / `WorkflowB`.
3. Khi chạy Mutant, `mr/relations.py` gọi `sf(...)` do `_make_session_wrapper_factories` sinh ra để tạo đối tượng lớp con `_MxxWorkflowA` / `_MxxWorkflowB` ngay trong RAM!

---

## Khối 4 (`mut/operators.py: `): Lớp Lỗi 1 — Mất Dữ Liệu (`data_loss`: `M01`, `M02`, `M03` & Ứng Viên Tương Đương `_M02AEqWorkflowA`)

### 1. Trích đoạn code gốc ([mut/operators.py:L56–L111](../../../mut/operators.py#L56-L111))


```python
# ---------------------------------------------------------------------------
# Class 1: Data loss (M01, M02, M03)
# ---------------------------------------------------------------------------


class _M01A1WorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["email"] = ""
        return snap


class _M01A2WorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["dependents"] = []
        return snap


class _M01A3WorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["file_hash"] = ""
        return snap


class _M02AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["attachment_name"] = str(snap["D"].get("attachment_name", ""))[:4]
            snap["D"]["file_hash"] = str(snap["D"].get("file_hash", ""))[:8]
        return snap


class _M02AEqWorkflowA(WorkflowA):
    """Equivalent candidate: drops raw upload buffer in save_all() only while preserving B_k."""

    def save_all(self) -> dict[str, Any]:
        payload = super().save_all()
        if "ui_buffers" in payload and "raw_attachment_buffer" in payload["ui_buffers"]:
            payload["ui_buffers"]["raw_attachment_buffer"] = ""
        return payload


class _M03BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["items"] = []
            snap["D"]["total_amount"] = 0.0
        return snap

```
### 2. Giải phẫu Cú pháp Python

* **Cắt lát chuỗi an toàn `str(...)[ :4 ]` và `str(...)[ :8 ]` :** Toán tử cắt lát (*slice*) của Python không bao giờ văng lỗi `IndexError` ngay cả khi chuỗi ngắn hơn 4 hay 8 ký tự (nếu `file_hash == ""` ở bước `cut_k < 3`, `""[:8]` vẫn trả về `""` êm ái).
* **Kiểm tra khóa tồn tại `if "D" in snap:`:** Phòng trường hợp hàm `save` được gọi với cấu hình tắt `-D` (`flags = (True, False, True, True)`), tránh lỗi `KeyError: 'D'`.

### 3. Ý nghĩa Kỹ thuật Của Từng Mutant Nhóm 1

* **`M01_A1` (`_M01A1WorkflowA`):** Xóa rỗng `email` trong `snap["D"]` khi lưu phiên $\to$ khôi phục xong nộp hồ sơ bị mất email (`diff_fields = ["personal_info.email"]` ngay tại `cut_k = 1`).
* **`M01_A2` (`_M01A2WorkflowA`):** Xóa rỗng danh sách người phụ thuộc `dependents = []` khi lưu phiên $\to$ bị bắt ở đầu vào có `has_dependents = True` tại `cut_k >= 2` (`diff_fields = ["dependents"]`).
* **`M01_A3` (`_M01A3WorkflowA`):** Xóa rỗng mã băm tệp đính kèm `file_hash = ""` $\to$ bị bắt tại `cut_k >= 3` sau khi bước 3 tải tệp đã chạy (`diff_fields = ["file_hash"]`).
* **`M02_A` (`_M02AWorkflowA`):** Mô phỏng lỗi cắt cụt trường VARCHAR khi tuần tự hóa (`attachment_name` còn 4 ký tự, `file_hash` SHA-256 từ 64 ký tự bị cụt còn 8 ký tự) $\to$ bị bắt tại `cut_k >= 3` (`attachment_name;file_hash`).
* **`M02_A_eq` (`_M02AEqWorkflowA` — Ứng viên Tương đương #1):** Chỉ xóa `raw_attachment_buffer` bên trong hàm `save_all` (bộ đệm tải tệp thô chỉ dùng để đo kích thước ở E1), trong khi `save(cut_k)` vẫn bảo toàn nguyên vẹn `file_hash` trong $B_k$! Do quá trình khôi phục chỉ đọc từ `save(cut_k)` chứ không dùng bộ đệm tạm `raw_attachment_buffer`, hành vi quan sát được của `_M02AEqWorkflowA` **giống hệt Golden SUT 100%** $\to$ sẽ bị bộ lọc ở Chương 03 tự động phát hiện và loại bỏ.
* **`M03_B` (`_M03BWorkflowB`):** Làm rỗng danh sách mặt hàng `items = []` và `total_amount = 0.0` khi lưu phiên ở Workflow B $\to$ tại `cut_k = 2` (trước bước thanh toán 3), phiên khôi phục thanh toán đơn hàng `0` đồng và không trừ kho (`customer_balance;inventory_stock;items;total_amount`).
* *Tại sao `B1` bỏ lọt cả 5 mutant hợp lệ này?* Vì `B1` chạy liền mạch từ đầu tới cuối, không bao giờ gọi `save`, nên 5 lỗi nằm trong `save` không bao giờ kích hoạt! Trong khi đó `MR`, `B2`, và `B4` đều bắt đủ `5/5`.

---

## Khối 5 (`mut/operators.py: `): Lớp Lỗi 2 — Định Danh & Quyền Sở Hữu (`identity`: `M04`, `M05`, `M06`)

### 1. Trích đoạn code gốc ([mut/operators.py:L113–L164](../../../mut/operators.py#L113-L164))


```python
# ---------------------------------------------------------------------------
# Class 2: Identity (M04, M05, M06)
# ---------------------------------------------------------------------------


class _M04AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        orig_device = snapshot.get("I", {}).get("device_id") if "I" in snapshot else None
        ok = super().restore(snapshot, user_id, device_id)
        if ok and orig_device is not None and device_id != orig_device:
            self.user_id = f"wrong_{device_id}"
        return ok


class _M04BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        patched = copy.deepcopy(snapshot)
        if "I" in patched and isinstance(patched["I"], dict):
            patched["I"]["user_id"] = user_id
        return super().restore(patched, user_id, device_id)


class _M05AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.op_id = f"{self.op_id}_regen_{self.session_seq}"
        return ok


class _M05BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.op_id = f"{self.op_id}_regen_{self.session_seq}"
        return ok


class _M06AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        patched = copy.deepcopy(snapshot)
        if "I" in patched and isinstance(patched["I"], dict):
            patched["I"]["user_id"] = user_id
        return super().restore(patched, user_id, device_id)


class _M06BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        if "I" in snapshot and snapshot["I"].get("device_id") != device_id:
            return False
        return super().restore(snapshot, user_id, device_id)

```
### 2. Giải phẫu Cú pháp Python

* **Hai hướng can thiệp quanh `super.restore(...)`:**
  * *Hậu can thiệp (Post-hook)* ở `_M04A`, `_M05A`, `_M05B`: Gọi `ok = super.restore(...)` trước, nếu thành công (`if ok:`) mới ghi đè `self.user_id` hoặc `self.op_id` trên đối tượng phiên.
  * *Tiền can thiệp (Pre-hook)* ở `_M04B`, `_M06A`, `_M06B`: Sửa bản sao sâu `patched = copy.deepcopy(snapshot)` (ghi đè `patched["I"]["user_id"] = user_id` để vô hiệu hóa câu kiểm tra `if identity.get("user_id") != user_id: return False` trong lớp cha!) hoặc chặn trả về `False` sớm trước khi gọi `super.restore(...)`.

### 3. Ý nghĩa Kỹ thuật (Tại Sao `B1`, `B2`, `B4` Đều Đạt `0/6` Ở Nhóm Này?)

Nhìn vào [`tables/e2_by_class.csv`](../../../tables/e2_by_class.csv) dòng `identity`: `MR = 6/6 (100%)`, trong khi **`B1 = 0/6`, `B2 = 0/6`, `B4 = 0/6`**! Lý do cực kỳ sắc nét:
* **`M04_A`:** Khi cùng một người dùng đổi sang thiết bị phụ (`device_id != orig_device`), phiên bị gán nhầm chủ sở hữu `self.user_id = f"wrong_{device_id}"`. `B2` và `B4` luôn khôi phục trên **cùng thiết bị cũ** (`device_id == orig_device`) nên nhánh lỗi không bao giờ chạy; chỉ nhánh (a) của **`MR3`** (khôi phục trên `alt_device_id`) kích hoạt lỗi và bắt quả tang `owner` bị sai!
* **`M04_B` & `M06_A`:** Bỏ qua kiểm tra chủ sở hữu, cho phép kẻ tấn công `other_user_id` chiếm quyền khôi phục phiên. `B2` và `B4` không bao giờ thử đăng nhập bằng `other_user_id`; chỉ nhánh (b) của **`MR3`** thử `other_user_id` và bắt quả tang `cross_user_restore_allowed`!
* **`M06_B`:** Khóa cứng theo thiết bị vật lý (`device_id`), từ chối cả chính chủ khi chuyển sang điện thoại/máy tính khác (`alt_device_id`). `B2` và `B4` chỉ chạy trên thiết bị cũ nên tưởng hệ thống đúng; **`MR3`** nhánh (a) phát hiện ngay `alt_device_restore_rejected`!
* **`M05_A` & `M05_B`:** Tự ý sinh mã giao dịch mới `op_id = f"{self.op_id}_regen_{self.session_seq}"` sau khi khôi phục. Ở điểm cắt sau cam kết (`cut_k = 5` ở A, `cut_k = 3` ở B), nếu không có gửi lại yêu cầu (`B2`, `B4`), giao dịch cũ đã xong nên không lộ lỗi; chỉ **`MR4`** thực hiện `replay_effect` làm mã `op_id` mới lọt qua bộ lọc chống trùng, gây nộp đơn 2 lần / trừ tiền 2 lần!

---

## Khối 6 (`mut/operators.py: `): Lớp Lỗi 3 — Lệch Bước & Hậu Kiểm Sau Khôi Phục (`step_offset`: `M07`–`M10`)

### 1. Trích đoạn code gốc ([mut/operators.py:L166–L212](../../../mut/operators.py#L166-L212))


```python
# ---------------------------------------------------------------------------
# Class 3: Step offset / post-restore validation (M07, M08, M09, M10)
# ---------------------------------------------------------------------------


class _M07AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and self.current_step >= 1:
            self.current_step -= 1
            self.completed_steps = [s for s in self.completed_steps if s <= self.current_step]
        return ok


class _M08AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.current_step = min(5, self.current_step + 1)
        return ok


class _M09BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and self.current_step >= 1:
            self.current_step = 1
            self.completed_steps = [1]
        return ok


class _M10AWorkflowA(WorkflowA):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._resumed_unvalidated = False

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self._resumed_unvalidated = True
        return ok

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        if step_idx == 5 and self._resumed_unvalidated and "step_4" not in self._validation_cache:
            self.declared = False
        return super().run_step(step_idx, payload, op_id=op_id)

```
### 2. Giải phẫu Cú pháp Python

* **Mở rộng hàm khởi tạo `__init__` với `*args, **kwargs` :** `_M10AWorkflowA` cần thêm cờ trạng thái nội bộ `self._resumed_unvalidated = False`. Viết `super.__init__(*args, **kwargs)` giúp chuyển nguyên vẹn toàn bộ 5 tham số (`store, clock, user_id, device_id, session_seq`) lên `WorkflowA.__init__` trước, rồi mới gắn thêm thuộc tính riêng của lớp con.
* **List comprehension lọc bớt bước đã hoàn thành :** `[s for s in self.completed_steps if s <= self.current_step]` đồng bộ hóa `completed_steps` khi con trỏ `current_step` bị lùi 1 bước.

### 3. Ý nghĩa Kỹ thuật & Vì Sao `B2` Bỏ Lọt `M10_A`?

* **`M07_A` (lùi `k - 1`), `M08_A` (nhảy cóc `k + 1`), `M09_B` (reset về bước `1`):** Đều làm hỏng trực tiếp `current_step` ngay khoảnh khắc `restore`, nên cả `B2` (soi `current_step` trên UI bề mặt ngay tại điểm cắt) lẫn `MR1`/`B4` (chạy tiếp bị hụt hoặc nhảy cóc bước cuối) đều bắt được.
* **Riêng `M10_A` là bài kiểm tra tinh tế đánh gục `B2`:**
  * Hãy xem `WorkflowA.restore` ([sut/workflow_a.py:L93–L419](../../../sut/workflow_a.py#L93-L419)): trạng thái biên $B_k$ **không lưu `_validation_cache`** (vốn là bộ đệm sống tạm thời). Khi khôi phục ở `cut_k = 4` (ngay sau bước cam kết `declared = True`, trước bước nộp hồ sơ `5`), `self.declared` trong RAM vẫn là `True` nên `B2` gọi `observe_surface_ui` tại `cut_k = 4` thấy giao diện phẳng lặng 100% $\to$ **`B2` bỏ lọt `M10_A`**!
  * Nhưng khi **`MR1`** cho phiên chạy tiếp tới bước `step_idx == 5`, điều kiện `self._resumed_unvalidated and "step_4" not in self._validation_cache` kích hoạt, làm hỏng cờ `self.declared = False` trong bản ghi nộp cuối cùng $\to$ `MR1` bắt gọn với `diff_fields = ["declared"]`!

---

## Khối 7 (`mut/operators.py: `): Lớp Lỗi 4 — Bội Số Tác Động & Bộ Lưu Trữ Không Khử Trùng (`multiplicity`: `M11`, `M12`, `M13`)

### 1. Trích đoạn code gốc ([mut/operators.py:L214–L309](../../../mut/operators.py#L214-L309))


```python
# ---------------------------------------------------------------------------
# Class 4: Multiplicity (M11, M12, M13)
# ---------------------------------------------------------------------------


class _M11AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.effect_committed = False
        return ok

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        if op_id is None and self.session_seq > 0 and not self.effect_committed:
            return super().replay_effect(op_id=f"{self.op_id}_retry")
        return super().replay_effect(op_id=op_id)


class _M11BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.effect_committed = False
        return ok

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        if op_id is None and self.session_seq > 0 and not self.effect_committed:
            return super().replay_effect(op_id=f"{self.op_id}_retry")
        return super().replay_effect(op_id=op_id)


class _NoDedupeSubmissionStore(SubmissionStore):
    def submit(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        kwargs["dedupe_enabled"] = False
        return super().submit(*args, **kwargs)


def _make_m12_a_factories() -> tuple[BackendFactory, SessionFactory]:
    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        if workflow_id == "A":
            del input_data, clock
            return _NoDedupeSubmissionStore()
        return sut_pkg.create_backend(workflow_id, input_data, clock)

    return backend_factory, sut_pkg.create_session


class _NoDedupeSQLiteLedger(SQLiteLedger):
    def commit_payment(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        kwargs["dedupe_enabled"] = False
        return super().commit_payment(*args, **kwargs)


def _make_m12_b_factories() -> tuple[BackendFactory, SessionFactory]:
    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        if workflow_id == "B":
            gold = sut_pkg.create_backend("B", input_data, clock)
            mutant_ledger = _NoDedupeSQLiteLedger()
            # Copy seeded customers & inventory from golden helper
            seed_src = input_data.get("seed_state", input_data)
            snap_seed = gold.get_snapshot(
                seed_src["customers"][0]["customer_id"],
                seed_src["inventory"][0]["warehouse_id"],
            )
            gold.close()
            for cust in seed_src.get("customers", []):
                mutant_ledger.seed_customer(
                    customer_id=str(cust["customer_id"]),
                    balance=float(cust.get("balance", 10000.0)),
                    name=str(cust.get("name", "")),
                    credit_limit=float(cust.get("credit_limit", 10000.0)),
                )
            for inv in seed_src.get("inventory", []):
                mutant_ledger.seed_item(
                    warehouse_id=str(inv["warehouse_id"]),
                    item_id=str(inv["item_id"]),
                    stock=int(inv.get("stock", 100)),
                    unit_price=float(inv.get("unit_price", 10.0)),
                    item_name=str(inv.get("item_name", "")),
                )
            del snap_seed
            return mutant_ledger
        return sut_pkg.create_backend(workflow_id, input_data, clock)

    return backend_factory, sut_pkg.create_session


class _M13BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if self.session_seq >= 1 and "D" in snap and snap["D"].get("items"):
            dup_items = copy.deepcopy(snap["D"]["items"])
            snap["D"]["items"] = snap["D"]["items"] + dup_items
            snap["D"]["total_amount"] = round(float(snap["D"]["total_amount"]) * 2.0, 2)
        return snap

```
### 2. Giải phẫu Cú pháp Python

* **Đột biến tầng Backend thay vì tầng Session :**
  * Ở `M12_A` và `M12_B`, lỗi không nằm ở code phiên giao dịch của client mà nằm ở **kho dữ liệu phía máy chủ** (`SubmissionStore` và `SQLiteLedger` quên bật khử trùng theo `op_id`).
  * Vì vậy `_make_m12_a_factories` và `_make_m12_b_factories` giữ nguyên `sut_pkg.create_session` làm `SessionFactory`, nhưng thay thế `BackendFactory` để trả về đối tượng thuộc lớp con `_NoDedupeSubmissionStore` hoặc `_NoDedupeSQLiteLedger`!
  * Chú ý trong `_make_m12_b_factories` : `gold.close` đóng ngay kết nối SQLite tạm sau khi kiểm tra cấu trúc seed, rồi nạp lại toàn bộ `customers` và `inventory` từ `input_data` vào `mutant_ledger` để đảm bảo không rò rỉ kết nối SQLite `:memory:`.

### 3. Ý nghĩa Kỹ thuật

* **`M11_A` & `M11_B`:** Khi `restore`, cờ biên lai `self.effect_committed` bị reset về `False`, khiến khi `replay_effect` chạy ở phiên khôi phục (`session_seq > 0`), client tưởng chưa nộp nên tự gắn đuôi `_retry` vào `op_id` và gửi lần 2 $\to$ bị **`MR4`** bắt tại điểm cắt `post-commit` (`cut_k = 5` ở A, `cut_k = 3` ở B).
* **`M12_A` & `M12_B`:** Máy chủ tắt `dedupe_enabled = False`. Tại sao `B1` không bắt được dù `B1` cũng dùng `_NoDedupeSubmissionStore` / `_NoDedupeSQLiteLedger`? Vì trong lượt chạy liền mạch `B1`, bước nộp đơn/thanh toán chỉ được gọi **đúng 1 lần duy nhất**, không có yêu cầu gửi lặp lại nên tắt khử trùng vẫn cho kết quả đúng! Ngay khi **`MR4`** khôi phục tại `cut_k = 1` rồi gọi `replay_effect`, bản ghi trùng lập tức xuất hiện (`submitted_count = 2` ở A; `ledger_count = 2`, số dư và tồn kho bị trừ 2 lần ở B)!
* **`M13_B`:** Điều kiện `if self.session_seq >= 1:` nghĩa là ở lần `Save` đầu tiên (`session_seq == 0`), snapshot hoàn toàn sạch! Do đó **`B4` (`MR1` chỉ ngắt 1 lần) hoàn toàn mù trước `M13_B`** (`B4_killed = 0`)! Chỉ khi có **lần `Save` thứ hai trên phiên đã khôi phục (`session_seq >= 1`)** — xảy ra trong chuỗi đa điểm cắt **`MR2`** (`cut_chain = [1, 2]`) và trong chu kỳ lưu lặp 2 lần của **`B2`** — giỏ hàng `items` mới bị nối gấp đôi `items + dup_items` và `total_amount * 2.0`!

---

## Khối 8 (`mut/operators.py: `): Lớp Lỗi 5 — Phụ Thuộc Dữ Liệu & Tính Liên Kết (`dependency_connectivity`: `M14`, `M15`, `M16`)

### 1. Trích đoạn code gốc ([mut/operators.py:L311–L362](../../../mut/operators.py#L311-L362))


```python
# ---------------------------------------------------------------------------
# Class 5: Dependency & connectivity (M14, M15, M16)
# ---------------------------------------------------------------------------


class _M14BWorkflowB(WorkflowB):
    def _commit_payment(self, effective_op_id: str) -> dict[str, Any]:
        items_to_commit = [] if self.session_seq >= 1 else self.items
        result = self.ledger.commit_payment(
            op_id=effective_op_id,
            owner=self.user_id,
            customer_id=self.customer_id,
            warehouse_id=self.warehouse_id,
            items=items_to_commit,
            total_amount=self.total_amount,
            created_at=self.clock.now_iso(),
            dedupe_enabled=True,
        )
        self.effect_committed = True
        return result


class _M15AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        keys = list(snapshot.keys())
        ok = super().restore(snapshot, user_id, device_id)
        if ok and "P" in snapshot and "D" in snapshot and keys.index("P") < keys.index("D"):
            # Out-of-order component deserialization bug: restoring progress (P) before data (D)
            # prematurely locks completed-step bindings and clears restored step-1/step-3 references.
            if 1 in self.completed_steps:
                self.email = ""
            if 3 in self.completed_steps:
                self.file_hash = ""
        return ok


class _M16BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if cut_k == 2:
            self.ledger.commit_payment(
                op_id=f"orphan_{self.session_id}",
                owner=self.user_id,
                customer_id=self.customer_id,
                warehouse_id=self.warehouse_id,
                items=[],
                total_amount=0.0,
                created_at=self.clock.now_iso(),
                dedupe_enabled=True,
            )
        return snap

```
### 2. Giải phẫu Cú pháp Python

* **Kiểm tra thứ tự chèn khóa của Dictionary Python 3.7+ :**
  Trong Python hiện đại (`>= 3.7`), `dict` bảo toàn thứ tự chèn khóa (*insertion order*). `keys = list(snapshot.keys)` chuyển thứ tự khóa thực tế trong JSON vừa giải tuần tự thành một `list`, và `keys.index("P") < keys.index("D")` kiểm tra xem khóa `"P"` có nằm đứng trước khóa `"D"` trong payload snapshot hay không!

### 3. Ý nghĩa Kỹ thuật (Giải Mã `M15_A` — "Con Át Chủ Bài" Duy Nhất Của `MR5`!)

Cả 3 mutant nhóm 5 đều đánh bại `B2` (`B2 = 0/3`):
* **`M14_B`:** Trên giao diện bề mặt `self.items` vẫn đầy đủ nên `B2` tưởng đúng, nhưng khi phiên đã khôi phục (`self.session_seq >= 1`) thực thi `_commit_payment` ở bước 3, nó truyền `items_to_commit = []` xuống SQLite làm tiền vẫn bị trừ mà tồn kho không giảm và hóa đơn rỗng mặt hàng $\to$ bị **`MR1`** bắt (`inventory_stock;items`).
* **`M16_B`:** Khi `save` tại điểm cắt `pre-effect` (`cut_k == 2`), hàm lưu lỡ tay ghi sớm một bản ghi giữ chỗ mồ côi `orphan_...` trị giá `0.0` vào bảng SQLite `orders`. Giao diện bề mặt `observe_surface_ui` không đọc bảng SQLite nên `B2` mù tịt; **`MR1`** kiểm tra toàn bộ trạng thái sổ cái `observe` và bắt ngay `ledger_count;ledger_entry_ids;order_id`!
* **`M15_A` (Lỗi Giải Tuần Tự Phụ Thuộc Thứ Tự Khóa JSON):**
  * Mặc định, `WorkflowA._build_boundary_dict` tạo khóa theo thứ tự `("I", "D", "P", "R")` $\to$ `keys.index("D") = 1 < keys.index("P") = 2`. Vì vậy cả `B1, B2, B4, B5` lẫn `MR1, MR2, MR3, MR4` đều **không bao giờ kích hoạt lỗi này**!
  * Trong thực tế phân tán (NoSQL/JSON parser bằng Go, Rust, Java `HashMap`), thứ tự khóa JSON khi truyền qua mạng không được đảm bảo. Quan hệ **`MR5`** chủ động hoán vị thứ tự thành phần thành `("R", "P", "I", "D")` thông qua hàm `reorder_boundary_snapshot` ([mr/relations.py:L910–L924](../../../mr/relations.py#L910-L924)), làm `keys.index("P") = 1 < keys.index("D") = 3`, kích hoạt lỗi khóa sớm làm mất `self.email = ""` $\to$ **`MR5` là quan hệ duy nhất bắt được `M15_A`**!

---

## Khối 9 (`mut/operators.py: `): Lớp Lỗi 6 — Phụ Thuộc Điều Khiển (`control_dependence`: `M17`)

### 1. Trích đoạn code gốc ([mut/operators.py:L364–L375](../../../mut/operators.py#L364-L375))


```python
# ---------------------------------------------------------------------------
# Class 6: Control dependence (M17)
# ---------------------------------------------------------------------------


class _M17AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "P" in snap and isinstance(snap["P"], dict):
            snap["P"].pop("has_dependents", None)
        return snap

```
### 2. Giải phẫu Cú pháp Python

* `snap["P"].pop("has_dependents", None)`: Xóa khóa `"has_dependents"` khỏi từ điển con `snap["P"]`; đối số mặc định `None` giúp không văng lỗi `KeyError` nếu khóa không tồn tại.

### 3. Ý nghĩa Kỹ thuật

Trong `WorkflowA.get_next_step` ([sut/workflow_a.py:L93–L419](../../../sut/workflow_a.py#L93-L419)), câu lệnh rẽ nhánh `if self.current_step == 1: return 2 if self.has_dependents else 3` phụ thuộc hoàn toàn vào cờ `self.has_dependents` được khôi phục từ `snapshot["P"]`. Khi `M17_A` đánh rơi cờ này lúc `save(cut_k = 1)` trên hồ sơ có người phụ thuộc (`has_dependents = True`), `restore` đặt `self.has_dependents = False`, khiến phiên khôi phục **nhảy cóc bỏ qua bước 2 (khai người phụ thuộc)**, làm lệch đồng thời `dependents;personal_info.has_dependents;unordered_tags`!

---

## Khối 10 (`mut/operators.py: `): Lớp Lỗi 7 — Schema, Hết Hạn Phiên & Tính Nguyên Tử (`schema_expiry_atomicity`: `M18`–`M21` & Ứng Viên Tương Đương `_M18BEqWorkflowB`)

### 1. Trích đoạn code gốc ([mut/operators.py:L377–L457](../../../mut/operators.py#L377-L457))


```python
# ---------------------------------------------------------------------------
# Class 7: Schema, expiry & atomicity (M18, M19, M20, M21)
# ---------------------------------------------------------------------------


class _M18AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap and isinstance(snap["D"], dict):
            d = snap["D"]
            d["applicant_name"] = d.pop("full_name", "")
            d["doc_hash"] = d.pop("file_hash", "")
        return snap


class _M18BEqWorkflowB(WorkflowB):
    """Equivalent candidate: attaches benign schema_version metadata ignored by restore."""

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        snap["schema_version"] = 1
        return snap


class _M19BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap and isinstance(snap["D"], dict):
            snap["D"]["items"] = []
        return snap


class _M20AWorkflowA(WorkflowA):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._expired_accepted = False

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        snap["expires_at_epoch"] = int(self.clock.now().timestamp()) + 30
        return snap

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and "expires_at_epoch" in snapshot:
            if int(self.clock.now().timestamp()) > int(snapshot["expires_at_epoch"]):
                self._expired_accepted = True
        return ok

    def _commit_submission(self, effective_op_id: str) -> dict[str, Any]:
        owner = "expired_session" if self._expired_accepted else self.user_id
        record = self.store.submit(
            op_id=effective_op_id,
            owner=owner,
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


class _M21AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" not in snap:
            return snap
        cached = getattr(self.store, "_first_draft_d", None)
        if cached is None:
            setattr(self.store, "_first_draft_d", copy.deepcopy(snap["D"]))
        else:
            snap["D"] = copy.deepcopy(cached)
        return snap

```
### 2. Giải phẫu Cú pháp Python

* **`int(self.clock.now.timestamp) + 30` :** Lấy mốc Unix epoch nguyên (tính bằng giây) từ `FakeClock` hoàn toàn tất định (không bao giờ gọi đồng hồ hệ thống `time.time`!), cộng thêm hạn sử dụng 30 giây.
* **Gắn bộ đệm xuyên phiên bằng `getattr`/`setattr` trên `self.store` :** Mỗi lần khôi phục trong `MR2` tạo một đối tượng `WorkflowA` mới (`session_seq = 0, 1, 2`), nhưng tất cả các phiên trong cùng 1 ca kiểm thử đều dùng chung 1 đối tượng `self.store` (`SubmissionStore`). Cất `_first_draft_d` trên `self.store` giúp trạng thái nháp cũ sống xuyên từ lần `Save` thứ nhất sang lần `Save` thứ hai!

### 3. Ý nghĩa Kỹ thuật Của 5 Lớp Con Nhóm 7

* **`M18_A` (Lệch tên trường Schema v1/v2):** Lúc `save` ghi khóa `"applicant_name"` và `"doc_hash"`, nhưng `WorkflowA.restore` lại tìm `"full_name"` và `"file_hash"` nên nhận chuỗi rỗng `""` $\to$ bị `MR1`, `B2`, `B4` bắt ngay tại `cut_k = 1` (`personal_info.full_name`).
* **`M18_B_eq` (`_M18BEqWorkflowB` — Ứng viên Tương đương #2):** Đính thêm trường siêu dữ liệu lành tính `snap["schema_version"] = 1` ở tầng ngoài của snapshot. Vì `WorkflowB.restore` chỉ đọc các khóa `"I", "D", "P", "R"` và bỏ qua khóa lạ mà không thay đổi bất kỳ biến trạng thái hay sổ cái nào, mutant này **tương đương ngữ nghĩa 100% với Golden WorkflowB** $\to$ bị bộ lọc ở Chương 03 loại bỏ chính xác!
* **`M19_B` (Lưu không nguyên tử / Half-flushed write):** Giữ lại `total_amount` đúng nhưng làm rơi `items = []`, tạo trạng thái bất nhất nội bộ (tổng tiền > 0 nhưng giỏ hàng trống rỗng) $\to$ bị bắt tại `cut_k = 2` (`inventory_stock;items`).
* **`M20_A` (Chấp nhận phiên đã quá hạn TTL):** Snapshot đặt hạn `T + 30s`, trong khi `WorkflowA.restore` mô phỏng thời gian nghỉ giữa hai phiên bằng `self.clock.advance(60.0)` (`T + 60s > T + 30s`!). Thay vì từ chối khôi phục, `M20_A` vẫn trả về `True` nhưng đánh dấu `_expired_accepted = True` khiến lúc nộp bước 5 bị ghi nhận `owner = "expired_session"`. `B2` không chạy tới bước 5 và UI bề mặt không có trường `owner` nên `B2` bỏ lọt; **`MR1`** bắt ngay `diff_fields = ["owner"]`!
* **`M21_A` (Bản nháp cũ ghi đè dữ liệu mới ở lần ngắt thứ 2):** Ở lần `Save` đầu tiên (ví dụ `cut_k = 1`, lúc chưa đính kèm tệp nên `file_hash == ""`), `_first_draft_d` lưu bản nháp bước 1. Nếu chỉ ngắt 1 lần (`B4 = MR1`), `snap["D"]` vẫn đúng 100% nên **`B4` bỏ lọt**! Ở `B2`, hai lần `Save` đều diễn ra tại cùng 1 điểm cắt `cut_k` mà không tiến thêm bước mới nào ở giữa nên bản nháp cũ trùng hệt bản mới $\to$ **`B2` cũng bỏ lọt**! Chỉ khi **`MR2`** chạy qua chuỗi 2 điểm cắt khác nhau `cut_chain = [1, 3]` (ngắt ở bước 1 $\to$ chạy tiếp bước 2, 3 tải tệp lên $\to$ ngắt lần 2 ở bước 3), bản nháp cũ từ bước 1 mới ghi đè xóa mất tệp vừa tải ở bước 3 (`attachment_name;file_hash`)!

---

## Khối 11 (`mut/operators.py: `): Hàm Đăng Ký 30 Mutant Sinh Tự Động (`build_generated_mutants`)

### 1. Trích đoạn code gốc ([mut/operators.py:L459–L734](../../../mut/operators.py#L459-L734))


```python
def build_generated_mutants() -> list[MutantSpec]:
    """Return all 30 generated mutants spanning operators M01-M21."""
    return [
        MutantSpec(
            mutant_id="M01_A1",
            operator_id="M01",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-1 email field during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M01A1WorkflowA),
        ),
        MutantSpec(
            mutant_id="M01_A2",
            operator_id="M01",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-2 household dependents list during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M01A2WorkflowA),
        ),
        MutantSpec(
            mutant_id="M01_A3",
            operator_id="M01",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-3 attachment file_hash during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M01A3WorkflowA),
        ),
        MutantSpec(
            mutant_id="M02_A",
            operator_id="M02",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Truncate attachment_name and file_hash metadata during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M02AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M02_A_eq",
            operator_id="M02",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Clear transient raw_attachment_buffer in save_all() only (equivalent candidate).",
            make_factories=lambda: _make_session_wrapper_factories("A", _M02AEqWorkflowA),
            is_equivalent_candidate=True,
        ),
        MutantSpec(
            mutant_id="M03_B",
            operator_id="M03",
            workflow="B",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-2 order line items and total_amount during Save.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M03BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M04_A",
            operator_id="M04",
            workflow="A",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Cross-device restore binds session to wrong user_id.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M04AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M04_B",
            operator_id="M04",
            workflow="B",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Restore binds session to caller user_id without owner verification.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M04BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M05_A",
            operator_id="M05",
            workflow="A",
            fault_class="identity",
            expected_mrs=("MR4",),
            description="Regenerate fresh op_id on Restore in Workflow A.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M05AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M05_B",
            operator_id="M05",
            workflow="B",
            fault_class="identity",
            expected_mrs=("MR4",),
            description="Regenerate fresh op_id on Restore in Workflow B.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M05BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M06_A",
            operator_id="M06",
            workflow="A",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Skip owner/device authorization check on Restore in Workflow A.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M06AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M06_B",
            operator_id="M06",
            workflow="B",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Enforce strict device lock rejecting valid cross-device restore in Workflow B.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M06BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M07_A",
            operator_id="M07",
            workflow="A",
            fault_class="step_offset",
            expected_mrs=("MR1", "MR2"),
            description="Restore offsets progress backward to step k-1.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M07AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M08_A",
            operator_id="M08",
            workflow="A",
            fault_class="step_offset",
            expected_mrs=("MR1", "MR2"),
            description="Restore offsets progress forward to step k+1.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M08AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M09_B",
            operator_id="M09",
            workflow="B",
            fault_class="step_offset",
            expected_mrs=("MR1", "MR2"),
            description="Restore resets progress back to step 1.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M09BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M10_A",
            operator_id="M10",
            workflow="A",
            fault_class="step_offset",
            expected_mrs=("MR1",),
            description="Skip post-restore validation check, allowing submission with unvalidated declared=False.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M10AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M11_A",
            operator_id="M11",
            workflow="A",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="Reset effect_committed on Restore and re-submit with retry op_id in Workflow A.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M11AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M11_B",
            operator_id="M11",
            workflow="B",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="Reset effect_committed on Restore and re-charge payment with retry op_id in Workflow B.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M11BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M12_A",
            operator_id="M12",
            workflow="A",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="SubmissionStore disables op_id deduplication.",
            make_factories=_make_m12_a_factories,
        ),
        MutantSpec(
            mutant_id="M12_B",
            operator_id="M12",
            workflow="B",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="SQLiteLedger disables op_id deduplication on payment commit.",
            make_factories=_make_m12_b_factories,
        ),
        MutantSpec(
            mutant_id="M13_B",
            operator_id="M13",
            workflow="B",
            fault_class="multiplicity",
            expected_mrs=("MR2",),
            description="Repeated Save after Restore duplicates order line items and doubles total_amount.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M13BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M14_B",
            operator_id="M14",
            workflow="B",
            fault_class="dependency_connectivity",
            expected_mrs=("MR1",),
            description="Resumed session drops line-item references when committing order to SQLite.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M14BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M15_A",
            operator_id="M15",
            workflow="A",
            fault_class="dependency_connectivity",
            expected_mrs=("MR5",),
            description="Out-of-order component Restore (P before D) breaks step-to-data field references.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M15AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M16_B",
            operator_id="M16",
            workflow="B",
            fault_class="dependency_connectivity",
            expected_mrs=("MR1",),
            description="Pre-effect Save leaks an orphan zero-amount ledger entry in SQLite.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M16BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M17_A",
            operator_id="M17",
            workflow="A",
            fault_class="control_dependence",
            expected_mrs=("MR1",),
            description="Omit branch flag has_dependents from boundary component P.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M17AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M18_A",
            operator_id="M18",
            workflow="A",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Save writes incompatible legacy v1 field names without migration on Restore.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M18AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M18_B_eq",
            operator_id="M18",
            workflow="B",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Attach benign schema_version metadata ignored by Restore (equivalent candidate).",
            make_factories=lambda: _make_session_wrapper_factories("B", _M18BEqWorkflowB),
            is_equivalent_candidate=True,
        ),
        MutantSpec(
            mutant_id="M19_B",
            operator_id="M19",
            workflow="B",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Non-atomic half-flushed Save drops items while retaining total_amount.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M19BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M20_A",
            operator_id="M20",
            workflow="A",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Accept expired snapshot on Restore and record expired_session owner on commit.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M20AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M21_A",
            operator_id="M21",
            workflow="A",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR2",),
            description="Stale initial draft overwrites newer boundary D on subsequent Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M21AWorkflowA),
        ),
    ]
```
### 2. Giải phẫu Cú pháp Python

* **Lưu ý cú pháp Tuple 1 phần tử (``, ``, ...):** `expected_mrs=("MR3",)` bắt buộc phải có dấu phẩy `,` trước dấu đóng ngoặc `)`. Nếu viết thiếu dấu phẩy là `("MR3")`, Python sẽ hiểu đó chỉ là một chuỗi đơn `"MR3"` bọc trong ngoặc toán học chứ không phải `tuple[str, ...]`, khiến `";".join(spec.expected_mrs)` nối từng chữ cái `"M;R;3"`!
* **Truyền tham chiếu hàm trực tiếp vs. bọc `lambda` (``, `` vs. các mục còn lại):**
  * `_make_m12_a_factories` và `_make_m12_b_factories` vốn đã là hàm không nhận đối số ` -> tuple[...]`, nên gán thẳng `make_factories=_make_m12_a_factories` (không có dấu ``).
  * Còn `_make_session_wrapper_factories("A", _M01A1WorkflowA)` cần 2 đối số nên được bọc trong `lambda: _make_session_wrapper_factories(...)` để biến thành hàm 0 đối số đồng nhất chữ ký kiểu!

### 3. Ý nghĩa Kỹ thuật

Hàm `build_generated_mutants` trả về danh sách mới gồm đúng **30 `MutantSpec`**:
* **18 mutant trên Workflow A** (`17` hợp lệ + `1` tương đương `M02_A_eq`).
* **12 mutant trên Workflow B** (`11` hợp lệ + `1` tương đương `M18_B_eq`).
* Cộng thêm 6 mutant mẫu thực tế ở `mut/patterns.py` bên dưới (3 ở A + 3 ở B) sẽ tạo thành sự cân bằng đẹp trên bộ 34 mutant hợp lệ: **20 mutant ở A** và **14 mutant ở B**.

---

## Khối 12 (`mut/patterns.py: `): 6 Lớp Con Mẫu Lỗi Thực Tế (`_P01WorkflowA` $\to$ `_P06WorkflowB`)

### 1. Trích đoạn code gốc ([mut/patterns.py:L1–L96](../../../mut/patterns.py#L1-L96))


```python
"""Pattern-inspired mutants (P01-P06) implemented via non-invasive subclasses.

Note: These six mutants are *pattern-inspired* (archetypes derived from published
literature rather than direct replays of production bug commits). Internal
``fault_class="pattern_based"`` is retained for CSV/test compatibility.
"""

from __future__ import annotations

import hashlib
from typing import Any

from mut.operators import _make_session_wrapper_factories
from mut.registry import MutantSpec
from sut.base import BoundaryFlags
from sut.workflow_a import WorkflowA
from sut.workflow_b import WorkflowB


class _P01WorkflowA(WorkflowA):
    """P01: Android view-only state lost on activity recreation."""

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["declared"] = False
            snap["D"]["dependents"] = []
        return snap


class _P02WorkflowA(WorkflowA):
    """P02: Duplicate effect when restarting/replaying right after commit."""

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if cut_k == 5 and "R" in snap:
            snap["R"]["effect_committed"] = False
            snap["R"]["op_id"] = f"{self.op_id}_post_restart"
        return snap


class _P03WorkflowB(WorkflowB):
    """P03: Schema mismatch on restore coerces missing 'qty' to 0 instead of failing."""

    @staticmethod
    def _normalize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "item_id": str(it["item_id"]),
                "qty": int(it.get("qty", 0)),
                "unit_price": float(it["unit_price"]),
            }
            for it in raw_items
        ]

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap and snap["D"].get("items"):
            migrated: list[dict[str, Any]] = []
            for it in snap["D"]["items"]:
                item_copy = dict(it)
                item_copy["quantity_str"] = str(item_copy.pop("qty", 0))
                migrated.append(item_copy)
            snap["D"]["items"] = migrated
        return snap


class _P04WorkflowA(WorkflowA):
    """P04: Attachment lost on screen rotation / view recreation."""

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and 3 in self.completed_steps:
            self.file_hash = hashlib.sha256(b"").hexdigest()
        return ok


class _P05WorkflowB(WorkflowB):
    """P05: Retry after timeout causes duplicate payment via unkeyed retry op_id."""

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        if op_id is None and self.session_seq > 0:
            return super().replay_effect(op_id=f"{self.op_id}_timeout_retry")
        return super().replay_effect(op_id=op_id)


class _P06WorkflowB(WorkflowB):
    """P06: Repeated resume spawns parallel zombie session committing duplicate payment."""

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        result = super().run_step(step_idx, payload, op_id=op_id)
        if step_idx == 3 and self.session_seq >= 2:
            effective_op_id = op_id if op_id is not None else self.op_id
            self._commit_payment(f"{effective_op_id}_parallel_sess")
        return result

```

P01–P06 là pattern-inspired mutants, chưa phải các commit lỗi sản phẩm được tái lập trực tiếp. Nguồn và phạm vi liên hệ từng mẫu nằm trong PATTERN_SOURCES của mut/independent_oracle.py.

## Khối 13 (`mut/patterns.py: `): Hàm Đăng Ký 6 Mutant Mẫu Thực Tế (`build_pattern_mutants`)

### 1. Trích đoạn code gốc ([mut/patterns.py:L98–L155](../../../mut/patterns.py#L98-L155))


```python
def build_pattern_mutants() -> list[MutantSpec]:
    """Return the 6 pattern-inspired mutants P01-P06 (literature-grounded archetypes)."""
    return [
        MutantSpec(
            mutant_id="P01",
            operator_id="P01",
            workflow="A",
            fault_class="pattern_based",
            expected_mrs=("MR1",),
            description="View-only state (declared/dependents) lost on view recreation.",
            make_factories=lambda: _make_session_wrapper_factories("A", _P01WorkflowA),
        ),
        MutantSpec(
            mutant_id="P02",
            operator_id="P02",
            workflow="A",
            fault_class="pattern_based",
            expected_mrs=("MR4",),
            description="Post-commit restart clears receipt and rotates op_id, duplicating submission on replay.",
            make_factories=lambda: _make_session_wrapper_factories("A", _P02WorkflowA),
        ),
        MutantSpec(
            mutant_id="P03",
            operator_id="P03",
            workflow="B",
            fault_class="pattern_based",
            expected_mrs=("MR1",),
            description="Schema mismatch between quantity_str and qty silently zeroes line quantities on restore.",
            make_factories=lambda: _make_session_wrapper_factories("B", _P03WorkflowB),
        ),
        MutantSpec(
            mutant_id="P04",
            operator_id="P04",
            workflow="A",
            fault_class="pattern_based",
            expected_mrs=("MR1",),
            description="Attachment file_hash resets to empty-file hash upon view recreation on restore.",
            make_factories=lambda: _make_session_wrapper_factories("A", _P04WorkflowA),
        ),
        MutantSpec(
            mutant_id="P05",
            operator_id="P05",
            workflow="B",
            fault_class="pattern_based",
            expected_mrs=("MR4",),
            description="Timeout retry after restore generates new op_id, causing duplicate payment.",
            make_factories=lambda: _make_session_wrapper_factories("B", _P05WorkflowB),
        ),
        MutantSpec(
            mutant_id="P06",
            operator_id="P06",
            workflow="B",
            fault_class="pattern_based",
            expected_mrs=("MR2",),
            description="Repeated resume creates two parallel sessions that both commit payment at step 3.",
            make_factories=lambda: _make_session_wrapper_factories("B", _P06WorkflowB),
        ),
    ]
```

P01–P06 là pattern-inspired mutants, chưa phải các commit lỗi sản phẩm được tái lập trực tiếp. Nguồn và phạm vi liên hệ từng mẫu nằm trong PATTERN_SOURCES của mut/independent_oracle.py.
