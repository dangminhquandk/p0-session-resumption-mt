# Chương 04: Bộ Chạy Baselines & Lịch Phân Lớp S1 (`base/__init__.py`, `base/baselines.py`, `gen/schedules.py`)

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.

---

## Sơ đồ Luồng Điều Phối Giữa `base/baselines.py` và `gen/schedules.py`

```mermaid
flowchart TD
    Entry["evaluate_config_on_target(config_name, workflow_id, inputs, budget=300, seed)"]
    Guard["Kiểm tra hợp lệ & trường hợp biên (budget == 0 hoặc inputs rỗng)"]
    BranchB1["Nhánh B1: min(len(inputs), budget) = 50 lượt"]
    RunB1["check_b1_end_to_end: run_continuous(Gold) vs run_continuous(Target)"]
    BranchB2["Nhánh B2: generate_s1_schedules(active_mrs=('B2',))"]
    RunB2["check_b2_dld_style: 2x Save-Restore cùng user/device, so observe_surface_ui"]
    BranchMR["Nhánh CONFIG_ACTIVE_MRS: MR, B4, MR_no_MR2..5"]
    GenS1["generate_s1_schedules: Xoay vòng Input -> MR -> CutClass"]
    ExecMR["execute_mr_schedule: Điều phối check_mr1..check_mr5 (hoặc 0-interrupt)"]
    CheckKill{"res.killed == 1?"}
    StopKill["Dừng sớm (Early Stop): trả về EvalOutcome(killed=1, runs_to_kill=run_idx)"]
    Exhaust["Cạn ngân sách: trả về EvalOutcome(killed=0, runs_to_kill=0, schedule_id='..._exhausted')"]

    Entry --> Guard
    Guard --> BranchB1
    Guard --> BranchB2
    Guard --> BranchMR
    BranchB1 --> RunB1 --> CheckKill
    BranchB2 --> RunB2 --> CheckKill
    BranchMR --> GenS1 --> ExecMR --> CheckKill
    CheckKill -->|"Có (Phát hiện lỗi)"| StopKill
    CheckKill -->|"Không (Chạy lượt kế)"| Exhaust
```

---

## Phần A: Giải Phẫu [`base/__init__.py`](../../../base/__init__.py) 

### Tổng quan cấu trúc 19 dòng của `base/__init__.py`

| source | component | purpose |
| --- | --- | --- |


### 1. Trích đoạn code gốc ([`base/__init__.py:L1–L19`](../../../base/__init__.py#L1-L19))


```python
"""Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR)."""

from base.baselines import (
    CONFIG_ACTIVE_MRS,
    EvalOutcome,
    check_b1_end_to_end,
    check_b2_dld_style,
    evaluate_config_on_target,
    execute_mr_schedule,
)

__all__ = [
    "CONFIG_ACTIVE_MRS",
    "EvalOutcome",
    "check_b1_end_to_end",
    "check_b2_dld_style",
    "evaluate_config_on_target",
    "execute_mr_schedule",
]
```
### 2. Giải phẫu Cú pháp Python

* **File `__init__.py`:** Biến thư mục `base/` thành một Python package chính thức. Nhờ lệnh `from base.baselines import (...)`, các module bên ngoài có thể viết gọn `from base import evaluate_config_on_target` hoặc viết tường minh `from base.baselines import evaluate_config_on_target` đều hợp lệ.
* **Biến đặc biệt `__all__: list[str]` :** Khai báo danh sách tên công khai khi có ai gọi `from base import *` và giúp công cụ kiểm tra kiểu tĩnh (`mypy`, `pyright`, IDE) biết chính xác những hàm/hằng nào thuộc giao diện ổn định (public API) của gói `base`, tách biệt hoàn toàn với các hàm nội bộ như `_make_clock` hay `_close_backend` được nhập tạm bên trong `baselines.py`.

### 3. Ý nghĩa Kỹ thuật

Gói `base/` đóng vai trò tầng trung gian giữa tầng quan hệ biến hình (`mr/`) + bộ sinh lịch (`gen/`) ở bên dưới và tầng kịch bản thực nghiệm (`exp/e2.py`, `exp/e3.py`, `exp/e4.py`) ở bên trên.

---

## Phần B: Giải Phẫu Toàn Bộ [`base/baselines.py`](../../../base/baselines.py) 

### Tổng quan cấu trúc 693 dòng của `base/baselines.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L39](../../../base/baselines.py#L1-L39) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L40–L61](../../../base/baselines.py#L40-L61) | `EvalOutcome` | Aggregated evaluation result for one (config, target) run under a fixed budget. |
| [L64–L131](../../../base/baselines.py#L64-L131) | `execute_mr_schedule` | Execute a single ``InterruptionSchedule`` against ``MR1``..``MR5``. |
| [L134–L182](../../../base/baselines.py#L134-L182) | `check_b1_end_to_end` | B1: Uninterrupted end-to-end execution compared against golden reference run. |
| [L185–L268](../../../base/baselines.py#L185-L268) | `check_b2_dld_style` | B2: Data-Loss-Detector-style 2x neutral interruption on same user/device comparing surface UI. |
| [L271–L400](../../../base/baselines.py#L271-L400) | `check_b5_interrupted_e2e_ref` | Interrupted E2E đối chiếu mô hình tham chiếu. |
| [L403–L697](../../../base/baselines.py#L403-L697) | `evaluate_config_on_target` | Run ``config_name`` up to ``budget`` runs, stopping at the first kill. |


---

### Khối B.1 : Imports & Bảng Cấu Hình Hoạt Động `CONFIG_ACTIVE_MRS`

#### 1. Trích đoạn code gốc ([`baselines.py:L1–L37`](../../../base/baselines.py#L1-L37))


```python
"""Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR) and MR suite runner."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

from gen.cuts import execute_prefix_steps, get_valid_cuts, steps_for_input
from gen.schedules import InterruptionSchedule, generate_b5_schedules, generate_s1_schedules
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import (
    BackendFactory,
    CheckResult,
    SessionFactory,
    _close_backend,
    _make_clock,
    _resolve_factories,
    _run_remaining_steps_counted,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    run_continuous,
)
from sut.inspection import check_persistent_invariants
from sut.reference import reference_observe

CONFIG_ACTIVE_MRS: dict[str, tuple[str, ...]] = {
    "MR": ("MR1", "MR2", "MR3", "MR4", "MR5"),
    "B4": ("MR1",),
    "MR_no_MR2": ("MR1", "MR3", "MR4", "MR5"),
    "MR_no_MR3": ("MR1", "MR2", "MR4", "MR5"),
    "MR_no_MR4": ("MR1", "MR2", "MR3", "MR5"),
    "MR_no_MR5": ("MR1", "MR2", "MR3", "MR4"),
}
```
#### 2. Giải phẫu Cú pháp Python

* **Kiểu `dict[str, tuple[str, ...]]` :** Từ điển ánh xạ tên cấu hình (`str`) sang một `tuple` bất biến chứa danh sách các mã quan hệ được phép chạy.
* Chú ý cú pháp **tuple 1 phần tử `("MR1",)`** ở dòng ``: dấu phẩy `,` phía sau `"MR1"` là **bắt buộc** trong Python! Nếu viết `("MR1")` không có dấu phẩy, Python sẽ hiểu đó chỉ là chuỗi `"MR1"` đặt trong ngoặc đơn, và khi lặp qua nó sẽ tách thành 3 ký tự `'M'`, `'R'`, `'1'` gây lỗi ngay lập tức.

#### 3. Ý nghĩa Kỹ thuật

Bảng `CONFIG_ACTIVE_MRS` thể hiện thiết kế **cắt bỏ từng thành phần (leave-one-out relation ablation)** cực kỳ gọn gàng:
* `"MR"` bật đủ 5 quan hệ `("MR1", "MR2", "MR3", "MR4", "MR5")`.
* `"B4"` chính là baseline kiểm thử biến hình đơn quan hệ truyền thống: chỉ kiểm tra tiếp tục phiên cơ bản `("MR1",)` mà bỏ qua đa gián đoạn (`MR2`), danh tính/thiết bị (`MR3`), gửi lại hậu cam kết (`MR4`), và hoán vị thành phần biên (`MR5`).
* Bốn cấu hình `"MR_no_MR2"` đến `"MR_no_MR5"` lần lượt rút đúng 1 quan hệ ra khỏi bộ `"MR"`, dùng cho Bảng Ablation [`tables/e2_mr_ablation.csv`](../../../tables/e2_mr_ablation.csv) nhằm chứng minh không có quan hệ nào trong bộ 5 MR là dư thừa!
* *(Câu hỏi hay gặp: Tại sao không cần khai báo thêm `"MR_no_MR1"` riêng? Vì `MR2, MR3, MR4, MR5` được thiết kế cho các khía cạnh chuyên biệt trong khi `B4` đã cô lập riêng vai trò nền tảng của `MR1` — giữ `MR1` làm trục gốc và rút lần lượt 4 quan hệ mở rộng `MR2..MR5` sẽ nối thẳng từ `MR` đầy đủ xuống `B4`!)*

---

### Khối B.2 : Cấu Trúc Kết Quả Tổng Hợp `EvalOutcome`

#### 1. Trích đoạn code gốc ([`baselines.py:L40–L62`](../../../base/baselines.py#L40-L62))


```python
@dataclass(frozen=True)
class EvalOutcome:
    """Aggregated evaluation result for one (config, target) run under a fixed budget."""

    config: str
    strategy: str
    workflow_id: str
    killed: int
    runs_executed: int
    runs_to_kill: int
    mr_violated: str
    diff_fields: list[str]
    schedule_id: str
    cut_k: str
    cut_class: str
    n_interrupts: int
    elapsed_ms: float
    workflow_executions: int = 0
    executed_steps: int = 0
    save_ops: int = 0
    restore_ops: int = 0
    save_restore_ops: int = 0

```
#### 2. Giải phẫu Cú pháp Python

* `@dataclass(frozen=True)`: Đóng băng đối tượng kết quả ngay khi khởi tạo xong; mọi nỗ lực gán đè `outcome.killed = 0` về sau đều bị Python chặn bằng `FrozenInstanceError`.
* `cut_k: str`: Được khai báo là chuỗi `str` thay vì `int` vì `EvalOutcome` phải biểu diễn được cả 3 dạng điểm cắt:
  1. `"none"` (khi chạy `B1` không có điểm cắt hoặc khi `budget == 0`),
  2. `"1"`..`"5"` (chuỗi 1 số cho `MR1, MR3, MR4, MR5, B2`),
  3. `"1,2"` hoặc `"2,3,5"` (chuỗi nhiều bước nối bằng dấu phẩy cho `MR2`).

#### 3. Ý nghĩa Kỹ thuật (Phân biệt rạch ròi `runs_executed` vs. `runs_to_kill`!)

Hai trường số nguyên ở `` trông gần giống nhau nhưng mang ngữ nghĩa hoàn toàn khác nhau khi mutant **sống sót (`killed == 0`)**:
* Khi **diệt được mutant (`killed == 1` tại lượt thứ $r$)**: cả hai bằng nhau (`runs_executed = r`, `runs_to_kill = r`).
* Khi **không diệt được mutant (`killed == 0`, cạn sạch ngân sách)**:
  * `runs_executed` ghi tổng số lượt thực tế đã tiêu tốn (`300` cho `B2`/`B4`/`MR_no_*`, hoặc `50` cho `B1`) $\to$ dùng để cộng cột `total_runs_executed` trong `tables/e2_overall.csv`.
  * `runs_to_kill` ghi **`0`** (quy ước chuẩn của cột `runs_to_kill` trong `data/runs.csv` khi chưa giết được mutant). Khi sang kiểm định thống kê `exp/e2.py:`, các ca `killed == 0` này sẽ được gán mức phạt kiểm duyệt phải (*right-censored penalty*) là `budget + 1 = 301`!

---

### Khối B.3 : Bộ Điều Phối Lịch Đơn `execute_mr_schedule`

#### 1. Trích đoạn code gốc ([`baselines.py:L64–L132`](../../../base/baselines.py#L64-L132))


```python
def execute_mr_schedule(
    sched: InterruptionSchedule,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """Execute a single ``InterruptionSchedule`` against ``MR1``..``MR5``."""
    if len(sched.cut_chain) == 0 or sched.n_interrupts == 0:
        return check_mr2(
            sched.workflow_id,
            sched.input_data,
            [],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR1":
        return check_mr1(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR2":
        return check_mr2(
            sched.workflow_id,
            sched.input_data,
            list(sched.cut_chain),
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR3":
        return check_mr3(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR4":
        return check_mr4(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR5":
        return check_mr5(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    raise ValueError(f"Unsupported MR schedule relation: {sched.mr_name!r}")

```
#### 2. Giải phẫu Cú pháp Python

* **`backend_factory: BackendFactory | None = None` :** Cú pháp hợp kiểu `X | None` (Python 3.10+, dùng được trên 3.9 nhờ `from __future__ import annotations`). Khi truyền `None`, hàm kiểm chứng bên dưới tự dùng Golden SUT; khi đánh giá mutant, `spec.make_factories` truyền vào 2 hàm tạo backend/session đã bọc lỗi của mutant.
* **`sched.cut_chain[0]` vs. `list(sched.cut_chain)`:**
  * Các hàm `check_mr1`, `check_mr3`, `check_mr4`, `check_mr5` nhận 1 điểm cắt đơn `cut_k: int`, nên ta lấy phần tử đầu tiên `sched.cut_chain[0]`.
  * Riêng `check_mr2` nhận danh sách chuỗi điểm cắt `cut_chain: list[int]`, nên ta ép tuple `sched.cut_chain` sang `list(sched.cut_chain)` ở ``.

#### 3. Ý nghĩa Kỹ thuật

* **Ca cơ sở 0 lần ngắt :** Nếu lịch truyền vào có `cut_chain` rỗng `` hoặc `n_interrupts == 0`, hàm chuyển về `check_mr2(..., [])` — tức so sánh hai lần chạy liên tục không ngắt trên cùng seed (bước quy nạp cơ sở $m = 0$ của `MR2`, được kiểm tra trong bộ test hiện hành của MR và lịch chạy).
* **Cổng chặn an toàn :** Nếu `sched.mr_name` mang tên lạ (ví dụ vô tình truyền `"B2"` vào `execute_mr_schedule`), hàm ném `ValueError` ngay lập tức thay vì âm thầm bỏ qua.

---

### Khối B.4 : Baseline `B1` — Kiểm Thử Đầu-Cuối Không Ngắt (`check_b1_end_to_end`)

#### 1. Trích đoạn code gốc ([`baselines.py:L134–L182`](../../../base/baselines.py#L134-L182))


```python
def check_b1_end_to_end(
    workflow_id: str,
    input_data: dict[str, Any],
    clock_seed: int = 0,
    mutant_backend_factory: BackendFactory | None = None,
    mutant_session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """B1: Uninterrupted end-to-end execution compared against golden reference run."""
    obs_gold, m_gold = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
    )
    obs_target, m_target = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=mutant_backend_factory,
        session_factory=mutant_session_factory,
    )
    norm_gold = normalize_obs(obs_gold, norm_level)
    norm_target = normalize_obs(obs_target, norm_level)
    diffs = diff_normalized_obs(norm_gold, norm_target)
    if diffs:
        return CheckResult(
            killed=1,
            mr_violated="B1",
            diff_fields=diffs,
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B1 end-to-end divergence: {diffs}",
            workflow_executions=2,
            executed_steps=m_gold + m_target,
            save_ops=0,
            restore_ops=0,
        )
    return CheckResult(
        killed=0,
        mr_violated="",
        diff_fields=[],
        bk_bytes=0,
        save_all_bytes=0,
        details="B1 passed",
        workflow_executions=2,
        executed_steps=m_gold + m_target,
        save_ops=0,
        restore_ops=0,
    )
```

B1 chạy một quỹ đạo golden và một quỹ đạo target liên tục, rồi so sánh kết quả. Mỗi lượt có hai lần thực hiện workflow. B1 không chủ động ngắt nên không kích hoạt phần lớn lỗi Save/Restore. Với 50 đầu vào và ngân sách 300, B1 thực tế chạy tối đa 50 lượt trên mỗi mutant sống sót.

### Khối B.5 : Baseline `B2` — Ngắt Trung Tính 2× Kiểu DLD Soi RAM UI (`check_b2_dld_style`)

#### 1. Trích đoạn code gốc ([`baselines.py:L185–L401`](../../../base/baselines.py#L185-L401))


```python
def check_b2_dld_style(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """B2: Data-Loss-Detector-style 2x neutral interruption on same user/device comparing surface UI."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        s0 = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(s0, input_data, cut_k)
        ui_before = s0.observe_surface_ui()

        snap1 = s0.save(cut_k)
        s1 = sf(workflow_id, backend, clock, user_id, device_id, 1)
        if not s1.restore(snap1, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="B2",
                diff_fields=["restore_rejected"],
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B2 restore #1 rejected at cut_k={cut_k}",
                workflow_executions=1,
                executed_steps=j,
                save_ops=1,
                restore_ops=1,
            )

        snap2 = s1.save(cut_k)
        s2 = sf(workflow_id, backend, clock, user_id, device_id, 2)
        if not s2.restore(snap2, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="B2",
                diff_fields=["restore_rejected"],
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B2 restore #2 rejected at cut_k={cut_k}",
                workflow_executions=1,
                executed_steps=j,
                save_ops=2,
                restore_ops=2,
            )

        ui_after = s2.observe_surface_ui()
        norm_before = normalize_obs(ui_before, norm_level)
        norm_after = normalize_obs(ui_after, norm_level)
        diffs = diff_normalized_obs(norm_before, norm_after)
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="B2",
                diff_fields=diffs,
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B2 surface UI mismatch at cut_k={cut_k}: {diffs}",
                workflow_executions=1,
                executed_steps=j,
                save_ops=2,
                restore_ops=2,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B2 passed at cut_k={cut_k}",
            workflow_executions=1,
            executed_steps=j,
            save_ops=2,
            restore_ops=2,
        )
    finally:
        _close_backend(backend)


def check_b5_interrupted_e2e_ref(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_chain: list[int],
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """B5: Actively interrupted E2E execution compared against independent reference oracle.

    Executes only ONE workflow trajectory per check (no continuous W(x) baseline run),
    because ``reference_observe`` serves as the pre-built domain specification oracle.
    """
    bf, sf = _resolve_factories(backend_factory, session_factory)
    valid_cut_set = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
    invalid_cuts = [k for k in cut_chain if k not in valid_cut_set]
    if invalid_cuts or cut_chain != sorted(cut_chain):
        raise ValueError(f"Invalid cut_chain={cut_chain!r} for workflow={workflow_id!r}")

    ref_norm = normalize_obs(reference_observe(workflow_id, input_data), norm_level)
    valid_steps = steps_for_input(workflow_id, input_data)
    m = len(valid_steps)

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]
        sut_curr = sf(workflow_id, backend, clock, user_id, device_id, 0)
        executed_count = 0
        exec_steps = 0
        save_ops = 0
        restore_ops = 0

        for idx, cut_k in enumerate(cut_chain):
            target_j = sum(1 for s in valid_steps if s <= cut_k)
            if idx == 0:
                executed_count = execute_prefix_steps(sut_curr, input_data, cut_k)
                exec_steps += executed_count
            else:
                step_err, step_cnt = _run_remaining_steps_counted(
                    sut_curr,
                    input_data,
                    target_j - executed_count,
                )
                exec_steps += step_cnt
                if step_err is not None:
                    return CheckResult(
                        killed=1,
                        mr_violated="B5",
                        diff_fields=["invalid_next_step"],
                        bk_bytes=0,
                        save_all_bytes=0,
                        details=step_err,
                        workflow_executions=1,
                        executed_steps=exec_steps,
                        save_ops=save_ops,
                        restore_ops=restore_ops,
                    )
                executed_count = target_j

            snap = sut_curr.save(cut_k)
            save_ops += 1
            sut_next = sf(workflow_id, backend, clock, user_id, device_id, idx + 1)
            restore_ops += 1
            if not sut_next.restore(snap, user_id, device_id):
                return CheckResult(
                    killed=1,
                    mr_violated="B5",
                    diff_fields=["restore_rejected"],
                    bk_bytes=0,
                    save_all_bytes=0,
                    details=f"B5 restore rejected at cut_k={cut_k}",
                    workflow_executions=1,
                    executed_steps=exec_steps,
                    save_ops=save_ops,
                    restore_ops=restore_ops,
                )
            sut_curr = sut_next

        step_err, rem_steps = _run_remaining_steps_counted(sut_curr, input_data, m - executed_count)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="B5",
                diff_fields=["invalid_next_step"],
                bk_bytes=0,
                save_all_bytes=0,
                details=step_err,
                workflow_executions=1,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_curr.get_next_step() is not None else []
        sut_curr.finalize_resumed_session()

        obs_curr = sut_curr.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_curr)
        norm_post = normalize_obs(obs_curr, norm_level)
        diffs = sorted(set(diff_normalized_obs(ref_norm, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="B5",
                diff_fields=diffs,
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B5 reference oracle mismatch on cut_chain={cut_chain}: {diffs}",
                workflow_executions=1,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B5 passed on cut_chain={cut_chain}",
            workflow_executions=1,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)

```

B2 chỉ chạy prefix đến điểm cắt và thực hiện hai vòng Save/Restore trên cùng người dùng, cùng thiết bị. Nó đối chiếu UI trước/sau, không chạy phần suffix để xác nhận kết quả nghiệp vụ cuối. Một lượt có một quỹ đạo prefix, hai Save và hai Restore. Đây là giới hạn phạm vi quan sát cần giữ khi diễn giải kết quả 15/34.

B5 chủ động ngắt và khôi phục một đến ba lần tại các điểm phân biệt, rồi so kết quả với `sut.reference.reference_observe`. Oracle tính trực tiếp từ đầu vào nên không cần chạy thêm quỹ đạo liên tục. B5 có một quỹ đạo cho mỗi lượt. Nó bổ sung đối chứng interrupted E2E, nhưng không thực hiện toàn bộ kịch bản đổi người dùng, retry và hoán vị khóa của bộ MR. B5 phát hiện 21/34 mutant.

### Khối B.6 : Hàm Điều Phối Dừng Sớm `evaluate_config_on_target`

#### 1. Trích đoạn code gốc — Phần 1 & Nhánh `B1` ([`baselines.py:L403–L501`](../../../base/baselines.py#L403-L501))


```python
def evaluate_config_on_target(
    config_name: str,
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> EvalOutcome:
    """Run ``config_name`` up to ``budget`` runs, stopping at the first kill."""
    if config_name not in ("B1", "B2", "B5") and config_name not in CONFIG_ACTIVE_MRS:
        raise ValueError(f"Unsupported evaluation config: {config_name!r}")
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")

    t0 = time.perf_counter()

    if budget == 0 or not inputs:
        return EvalOutcome(
            config=config_name,
            strategy="none" if config_name == "B1" else ("S2" if config_name == "B5" else "S1"),
            workflow_id=workflow_id,
            killed=0,
            runs_executed=0,
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"{config_name.lower()}_{workflow_id}_empty",
            cut_k="none",
            cut_class="none",
            n_interrupts=0,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        )

    tot_wf_execs = 0
    tot_steps = 0
    tot_saves = 0
    tot_restores = 0

    if config_name == "B1":
        n_runs = min(len(inputs), budget)
        for idx, inp in enumerate(inputs[:n_runs]):
            res = check_b1_end_to_end(
                workflow_id=workflow_id,
                input_data=inp,
                clock_seed=seed + idx,
                mutant_backend_factory=backend_factory,
                mutant_session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config="B1",
                    strategy="none",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=idx + 1,
                    runs_to_kill=idx + 1,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=f"b1_{workflow_id}_in{idx}",
                    cut_k="none",
                    cut_class="none",
                    n_interrupts=0,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config="B1",
            strategy="none",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=n_runs,
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"b1_{workflow_id}_exhausted",
            cut_k="none",
            cut_class="none",
            n_interrupts=0,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

```
#### 2. Trích đoạn code gốc — Nhánh `B2` & Nhánh `CONFIG_ACTIVE_MRS` ([`baselines.py:L502–L697`](../../../base/baselines.py#L502-L697))


```python
    if config_name == "B2":
        schedules = generate_s1_schedules(
            workflow_id=workflow_id,
            inputs=inputs,
            budget=budget,
            seed=seed,
            active_mrs=("B2",),
        )
        for run_idx, sched in enumerate(schedules, start=1):
            res = check_b2_dld_style(
                workflow_id=workflow_id,
                input_data=sched.input_data,
                cut_k=sched.cut_chain[0],
                clock_seed=sched.clock_seed,
                backend_factory=backend_factory,
                session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config="B2",
                    strategy="S1",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=run_idx,
                    runs_to_kill=run_idx,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=sched.schedule_id,
                    cut_k=",".join(str(k) for k in sched.cut_chain),
                    cut_class=sched.cut_class,
                    n_interrupts=sched.n_interrupts,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config="B2",
            strategy="S1",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=len(schedules),
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"s1_{workflow_id}_b2_exhausted",
            cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
            cut_class=schedules[-1].cut_class if schedules else "",
            n_interrupts=2,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    if config_name == "B5":
        schedules = generate_b5_schedules(
            workflow_id=workflow_id,
            inputs=inputs,
            budget=budget,
            seed=seed,
        )
        for run_idx, sched in enumerate(schedules, start=1):
            res = check_b5_interrupted_e2e_ref(
                workflow_id=workflow_id,
                input_data=sched.input_data,
                cut_chain=list(sched.cut_chain),
                clock_seed=sched.clock_seed,
                backend_factory=backend_factory,
                session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config="B5",
                    strategy="S2",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=run_idx,
                    runs_to_kill=run_idx,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=sched.schedule_id,
                    cut_k=",".join(str(k) for k in sched.cut_chain),
                    cut_class=sched.cut_class,
                    n_interrupts=sched.n_interrupts,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config="B5",
            strategy="S2",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=len(schedules),
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"b5_{workflow_id}_exhausted",
            cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
            cut_class=schedules[-1].cut_class if schedules else "",
            n_interrupts=schedules[-1].n_interrupts if schedules else 0,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    if config_name in CONFIG_ACTIVE_MRS:
        active_mrs = CONFIG_ACTIVE_MRS[config_name]
        schedules = generate_s1_schedules(
            workflow_id=workflow_id,
            inputs=inputs,
            budget=budget,
            seed=seed,
            active_mrs=active_mrs,
        )
        for run_idx, sched in enumerate(schedules, start=1):
            res = execute_mr_schedule(
                sched,
                backend_factory=backend_factory,
                session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config=config_name,
                    strategy="S1",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=run_idx,
                    runs_to_kill=run_idx,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=sched.schedule_id,
                    cut_k=",".join(str(k) for k in sched.cut_chain),
                    cut_class=sched.cut_class,
                    n_interrupts=sched.n_interrupts,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config=config_name,
            strategy="S1",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=len(schedules),
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"s1_{workflow_id}_{config_name.lower()}_exhausted",
            cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
            cut_class=schedules[-1].cut_class if schedules else "",
            n_interrupts=schedules[-1].n_interrupts if schedules else 0,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    raise ValueError(f"Unsupported evaluation config: {config_name!r}")
```

Bộ điều phối hỗ trợ MR, B1, B2, B4 và B5. Mỗi phương pháp dừng ở witness đầu tiên hoặc khi cạn lịch/ngân sách. B1 dùng tối đa `min(len(inputs), budget)` đầu vào. Các phương pháp còn lại có tối đa 300 lượt trong cấu hình đóng băng. Kết quả tích lũy cả số lượt, quỹ đạo, bước, Save/Restore và thời gian.

#### 3. Giải phẫu Cú pháp Python

* **`t0 = time.perf_counter` :** Đồng hồ đơn điệu độ phân giải nano-giây dùng để đo thời gian thực thi của toàn bộ quá trình tìm lỗi trên 1 cặp `(config, target)`. Nhân hiệu số `(time.perf_counter - t0)` với `1000.0` để đổi từ giây sang mili-giây (`elapsed_ms`).
* **`enumerate(schedules, start=1)` (``, ``):** Tham số `start=1` giúp biến đếm `run_idx` bắt đầu từ `1` thay vì `0`. Nhờ đó khi giết được mutant ngay ở lịch đầu tiên (`schedules[0]`), `runs_to_kill` mang giá trị tự nhiên là `1` (tránh lỗi lệch 1 đơn vị *off-by-one* như ở nhánh `B1` phải tự cộng `idx + 1` tại ``).
* **`",".join(str(k) for k in sched.cut_chain)` (``, ``):** Generator expression biến tuple số nguyên `(1, 2)` thành chuỗi `"1,2"`, hoặc `(1,)` thành `"1"`.
* **`schedules[-1].cut_chain if schedules else ""` (``, ``):** Chỉ số âm `[-1]` trong Python truy cập phần tử **cuối cùng** của danh sách (tức lịch thứ 300 khi chạy cạn ngân sách). Đó là lý do các dòng `..._exhausted` trong `data/runs.csv` ghi thông tin `cut_k`, `cut_class`, `n_interrupts` của lượt chạy thứ 300 cuối cùng!

#### 4. Ý nghĩa Kỹ thuật

1. **Sự ghép cặp theo tập mutant và đầu vào về lịch cắt (`S1`) giữa `MR`, `B2`, và `B4`:** Cả `B2` (`active_mrs=("B2",)`), `B4` (`active_mrs=("MR1",)`), và `MR` đều gọi **cùng một hàm `generate_s1_schedules`** với cùng `inputs`, cùng `budget = 300`, và cùng `seed`. Nhờ vậy, việc `MR` thắng `B2` và `B4` là nhờ **sức mạnh ngữ nghĩa của bộ 5 quan hệ biến hình**, hoàn toàn không có sự thiên vị về chiến lược chọn điểm cắt!
2. **Tại sao `B1` chạy tối đa `50` lượt thay vì `300` lượt ?** Vì `B1` không có điểm cắt và tất định 100% trên mỗi đầu vào (`n_eval_inputs = 50`); chạy lại cùng 1 đầu vào lần thứ 2 sẽ cho kết quả y hệt lần thứ 1. Do đó `n_runs = min(len(inputs), budget) = min(50, 300) = 50` lượt/mutant, tạo ra đúng $34 \times 50 = \mathbf{1.700}$ lượt chạy cho dòng `B1` trong `tables/e2_overall.csv`.

---

## Phần C: Giải Phẫu [`gen/schedules.py`](../../../gen/schedules.py) (``, Kèm Tham Chiếu ``)

### Tổng quan cấu trúc 306 dòng của `gen/schedules.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L15](../../../gen/schedules.py#L1-L15) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L16–L29](../../../gen/schedules.py#L16-L29) | `InterruptionSchedule` | Single deterministic test schedule binding an input, relation/oracle, and cut chain. |
| [L32–L38](../../../gen/schedules.py#L32-L38) | `_ordered_relations` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L41–L115](../../../gen/schedules.py#L41-L115) | `generate_s1_schedules` | Enumerate schedules via stratified cut-class round-robin (S1) up to ``budget``. |
| [L118–L179](../../../gen/schedules.py#L118-L179) | `generate_s2_schedules` | Generate ``budget`` uniformly random-cut schedules (S2 / B3) with 1..3 interruptions. |
| [L182–L232](../../../gen/schedules.py#L182-L232) | `generate_s2_controlled_schedules` | Ghép từng slot với S1, chỉ đổi lựa chọn điểm cắt. |
| [L235–L272](../../../gen/schedules.py#L235-L272) | `generate_b5_schedules` | Lấy ngẫu nhiên một đến ba điểm cắt phân biệt. |


---

### Khối C.1 : Hằng Số Thứ Tự Chuẩn, `InterruptionSchedule` & `_ordered_relations`

#### 1. Trích đoạn code gốc ([`schedules.py:L1–L39`](../../../gen/schedules.py#L1-L39))


```python
"""Deterministic interruption schedule generators (S1, S2/B3, S2_ctrl, B5)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import random
from typing import Any, Sequence

from gen.cuts import CutPoint, get_valid_cuts

CANONICAL_CUT_CLASSES: tuple[str, ...] = ("start", "middle", "pre-effect", "post-commit")
_CANONICAL_MR_ORDER: tuple[str, ...] = ("MR1", "MR3", "MR4", "MR2", "MR5", "B2")


@dataclass(frozen=True)
class InterruptionSchedule:
    """Single deterministic test schedule binding an input, relation/oracle, and cut chain."""

    schedule_id: str
    strategy: str
    workflow_id: str
    input_idx: int
    input_data: dict[str, Any]
    mr_name: str
    cut_chain: tuple[int, ...]
    cut_class: str
    n_interrupts: int
    clock_seed: int


def _ordered_relations(active_mrs: Sequence[str]) -> list[str]:
    known = [mr for mr in _CANONICAL_MR_ORDER if mr in active_mrs]
    extra = [mr for mr in active_mrs if mr not in _CANONICAL_MR_ORDER]
    ordered = known + extra
    if not ordered:
        raise ValueError("active_mrs must contain at least one relation or oracle name")
    return ordered

```
#### 2. Giải phẫu Cú pháp Python

* **`Sequence[str]` (``, ``):** Kiểu trừu tượng tổng quát hơn `list[str]` hoặc `tuple[str, ...]` — chấp nhận bất kỳ dãy có thứ tự nào truyền vào `active_mrs`.
* **Hai list comprehension tách-ghép trong `_ordered_relations` :**
  * `known`: Duyệt theo thứ tự của `_CANONICAL_MR_ORDER` và giữ lại những tên xuất hiện trong `active_mrs`.
  * `extra`: Giữ nguyên thứ tự các tên mở rộng (nếu có) chưa nằm trong `_CANONICAL_MR_ORDER`.
  * Nhờ vậy, dù ở `CONFIG_ACTIVE_MRS` ta viết `("MR1", "MR2", "MR3", "MR4", "MR5")` theo thứ tự số đếm `1, 2, 3, 4, 5`, hàm `_ordered_relations` sẽ **tự động chuẩn hóa** thứ tự thực thi thành **`["MR1", "MR3", "MR4", "MR2", "MR5"]`**!

#### 3. Ý nghĩa Kỹ thuật (Bí mật đằng sau thứ tự `MR1 -> MR3 -> MR4 -> MR2 -> MR5`!)

Tại sao `_CANONICAL_MR_ORDER` lại xếp **`MR3` và `MR4` đứng trước `MR2` và `MR5`**?
* Vì `MR1`, `MR3`, `MR4` đều là các phép kiểm tra **đơn điểm cắt (`n_interrupts = 1`)** nhắm thẳng vào 3 trụ cột lỗi phổ biến nhất (bảo toàn dữ liệu/bước `D/P`, danh tính `I`, và lũy đẳng hậu cam kết `R`) với chi phí chạy rất rẻ.
* Đưa `MR1 -> MR3 -> MR4` lên đầu giúp chiến lược `S1` quét sạch các lỗi đơn điểm cắt ngay trong 12 lượt đầu trên A (9 lượt đầu trên B), trước khi bước sang các lịch đa điểm cắt `MR2` (`2–3` lần ngắt) và lịch hoán vị thành phần biên `MR5`!

---

### Khối C.2 : Thuật Toán Xoay Vòng Phân Lớp `generate_s1_schedules`

#### 1. Trích đoạn code gốc ([`schedules.py:L41–L116`](../../../gen/schedules.py#L41-L116))


```python
def generate_s1_schedules(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
) -> list[InterruptionSchedule]:
    """Enumerate schedules via stratified cut-class round-robin (S1) up to ``budget``."""
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")
    if budget == 0:
        return []
    if not inputs:
        raise ValueError("inputs must be non-empty when budget > 0")

    rng = random.Random(seed)
    ordered_mrs = _ordered_relations(active_mrs)
    schedules: list[InterruptionSchedule] = []
    mr2_counter = 0
    sweep = 0

    while len(schedules) < budget:
        for inp_idx, inp in enumerate(inputs):
            valid_cuts = get_valid_cuts(workflow_id, inp)
            cuts_by_class: dict[str, list[CutPoint]] = defaultdict(list)
            for cp in valid_cuts:
                cuts_by_class[cp.cut_class].append(cp)

            for mr_name in ordered_mrs:
                for cls_name in CANONICAL_CUT_CLASSES:
                    class_cuts = cuts_by_class.get(cls_name)
                    if not class_cuts:
                        continue

                    primary_cp = rng.choice(class_cuts)
                    clock_seed = rng.randint(1, 1_000_000)

                    if mr_name == "MR2":
                        other_cuts = [c for c in valid_cuts if c.cut_k != primary_cp.cut_k]
                        desired_len = 2 if (mr2_counter % 2 == 0) else 3
                        mr2_counter += 1
                        chain_len = min(desired_len, len(valid_cuts))
                        extra = rng.sample(other_cuts, k=chain_len - 1) if chain_len > 1 else []
                        chain_cps = sorted([primary_cp, *extra], key=lambda c: c.cut_k)
                        cut_chain = tuple(c.cut_k for c in chain_cps)
                        cut_class = "+".join(c.cut_class for c in chain_cps)
                        n_interrupts = len(cut_chain)
                    elif mr_name == "B2":
                        cut_chain = (primary_cp.cut_k,)
                        cut_class = primary_cp.cut_class
                        n_interrupts = 2
                    else:
                        cut_chain = (primary_cp.cut_k,)
                        cut_class = primary_cp.cut_class
                        n_interrupts = 1

                    schedules.append(
                        InterruptionSchedule(
                            schedule_id=f"s1_{workflow_id}_{mr_name.lower()}_s{sweep}_r{len(schedules):03d}_in{inp_idx}",
                            strategy="S1",
                            workflow_id=workflow_id,
                            input_idx=inp_idx,
                            input_data=inp,
                            mr_name=mr_name,
                            cut_chain=cut_chain,
                            cut_class=cut_class,
                            n_interrupts=n_interrupts,
                            clock_seed=clock_seed,
                        )
                    )
                    if len(schedules) >= budget:
                        return schedules
        sweep += 1

    return schedules

```
#### 2. Giải phẫu Cú pháp Python Từng Dòng

* **`rng = random.Random(seed)` :** Tạo bộ sinh số giả ngẫu nhiên **cô lập hoàn toàn** (không chạm tới `random` toàn cục của Python), bảo đảm cùng `seed` luôn sinh ra đúng một dãy lịch bất biến trên mọi máy tính.
* **`cuts_by_class: dict[str, list[CutPoint]] = defaultdict(list)` :** Gom các điểm cắt hợp lệ của `inp` vào từng giỏ ngữ nghĩa:
  * Trên Workflow A (khi `has_dependents == True`, có 5 điểm cắt): `{"start": [k=1], "middle": [k=2, k=3], "pre-effect": [k=4], "post-commit": [k=5]}`. Riêng giỏ `"middle"` có 2 ứng viên `k=2` và `k=3`!
  * Trên Workflow A (khi `has_dependents == False`, có 4 điểm cắt): giỏ `"middle"` chỉ có `[k=3]`.
  * Trên Workflow B (luôn có 3 điểm cắt): `{"start": [k=1], "pre-effect": [k=2], "post-commit": [k=3]}` — **không có khóa `"middle"`**.
* **`class_cuts = cuts_by_class.get(cls_name)` + `if not class_cuts: continue` :** Dùng `.get(cls_name)` thay vì `cuts_by_class[cls_name]` để không vô tình chèn khóa rỗng vào `defaultdict`. Khi duyệt `CANONICAL_CUT_CLASSES` trên Workflow B gặp `"middle"`, `class_cuts` là `None` nên vòng lặp nhảy qua mượt mà.
* **`primary_cp = rng.choice(class_cuts)` :** Nếu giỏ chỉ có 1 điểm cắt (như `"start"`, `"pre-effect"`, `"post-commit"`), `rng.choice` chọn chắc chắn điểm đó; nếu giỏ có 2 điểm cắt (như `"middle"` ở A có `k=2, 3`), `rng.choice` bốc ngẫu nhiên tất định 1 trong 2 điểm làm neo chính `primary_cp`.
* **Kỹ thuật ghép chuỗi điểm cắt tăng dần cho `MR2` :**
  1. `other_cuts = [c for c in valid_cuts if c.cut_k != primary_cp.cut_k]`: Lọc các điểm cắt khác `primary_cp` để chọn điểm ngắt bổ sung không trùng lặp.
  2. `desired_len = 2 if (mr2_counter % 2 == 0) else 3`: Xen kẽ luân phiên độ dài chuỗi ngắt `2 -> 3 -> 2 -> 3...` nhờ phép chia lấy dư `% 2`.
  3. `extra = rng.sample(other_cuts, k=chain_len - 1)`: Bốc không hoàn lại (`sample`, không trùng nhau) `1` hoặc `2` điểm cắt phụ từ `other_cuts`.
  4. `chain_cps = sorted([primary_cp, *extra], key=lambda c: c.cut_k)`: Toán tử giải nén danh sách `*extra` gom điểm chính và các điểm phụ vào chung 1 list, rồi sắp xếp theo thứ tự bước tăng dần `cut_k` (vì thời gian trong quy trình chỉ đi tới, không lùi bước!).
  5. `cut_class = "+".join(...)`: Tạo nhãn lớp cắt ghép như `"start+pre-effect"` hay `"start+middle+post-commit"`.
* **Định dạng mã lịch `r{len(schedules):03d}` :** Tại thời điểm trước khi `.append`, `len(schedules)` chính là chỉ số 0-based của lịch hiện tại (`0, 1, ..., 299`), được định dạng `:03d` thành 3 chữ số có số `0` đệm đầu (`r000`, `r001`, ..., `r299`). Ngay dòng ``, vừa đủ `len(schedules) >= budget` là hàm `return schedules` thoát thẳng khỏi 4 tầng vòng lặp (`while -> inp -> mr_name -> cls_name`)!

#### 3. Ý nghĩa Kỹ thuật: Chứng Minh Bảo Đảm Phủ Kín $\le 20$ Lượt (A) / $\le 15$ Lượt (B) & Giải Mã Mọi Con Số `runs_to_kill` Của E2!

Với cấu hình đầy đủ `"MR"` (`5` quan hệ theo thứ tự `MR1 -> MR3 -> MR4 -> MR2 -> MR5`), hãy nhìn vào ngay đầu vào đầu tiên `inp_idx = 0` của vòng quét `sweep = 0`:
* **Trên Workflow A** (`seed = 20263307`, `inputs[0]` có `has_dependents = True` $\to$ đủ **4** lớp cắt):

$$
5\text{ quan hệ} \times 4\text{ lớp cắt} = \mathbf{20\text{ lượt chạy}}
$$

  *(Nếu gặp đầu vào có `has_dependents = False` thì cũng đủ 4 lớp cắt vì `k=3` vẫn thuộc lớp `middle`, nên luôn đúng $5 \times 4 = 20$ lượt!)*
* **Trên Workflow B** (`seed = 20263407`, mọi đầu vào đều có **3** lớp cắt `start, pre-effect, post-commit`):

$$
5\text{ quan hệ} \times 3\text{ lớp cắt} = \mathbf{15\text{ lượt chạy}}
$$

Bảng dưới đây đối chiếu **trực tiếp từng lượt sinh lịch thực tế của `generate_s1_schedules`** với cột `MR_runs_to_kill` trong [`tables/e2_kill_matrix.csv`](../../../tables/e2_kill_matrix.csv) — bạn sẽ thấy **100% cả 34 mutant của E2 đều bị tiêu diệt gọn ngay trên `in0` ở `17` lượt đầu tiên**, không có bất kỳ con số nào là ngẫu nhiên khó hiểu:

| Lượt (`run_idx`) | Lịch trên Workflow A (`seed=20263307`) | Mutant A bị diệt ở đúng lượt này | Lịch trên Workflow B (`seed=20263407`) | Mutant B bị diệt ở đúng lượt này |
| :---: | :--- | :--- | :--- | :--- |
| **1** (`r000`) | `MR1` @ `k=1` (`start`) | `M01_A1, M07_A, M08_A, M17_A, M18_A, M20_A` | `MR1` @ `k=1` (`start`) | `M14_B` |
| **2** (`r001`) | `MR1` @ `k=2` (`middle`) | `M01_A2, P01` | `MR1` @ `k=2` (`pre-effect`) | `M03_B, M09_B, M16_B, M19_B, P03` |
| **3** (`r002`) | `MR1` @ `k=4` (`pre-effect`) | `M01_A3, M02_A, M10_A, P04` | `MR1` @ `k=3` (`post-commit`) | *(đã diệt hết nhóm `MR1`)* |
| **4** (`r003`) | `MR1` @ `k=5` (`post-commit`) | — | `MR3` @ `k=1` (`start`) | **`M04_B, M06_B`** (`RTK = 4`) |
| **5** (`r004`) | `MR3` @ `k=1` (`start`) | **`M04_A, M06_A`** (`RTK = 5`) | `MR3` @ `k=2` (`pre-effect`) | — |
| **6** (`r005`) | `MR3` @ `k=2` (`middle`) | — | `MR3` @ `k=3` (`post-commit`) | — |
| **7** (`r006`) | `MR3` @ `k=4` (`pre-effect`) | — | `MR4` @ `k=1` (`start`) | **`M12_B, P05`** (`RTK = 7`) |
| **8** (`r007`) | `MR3` @ `k=5` (`post-commit`) | — | `MR4` @ `k=2` (`pre-effect`) | — |
| **9** (`r008`) | `MR4` @ `k=1` (`start`) | **`M12_A`** (`RTK = 9`) | `MR4` @ `k=3` (`post-commit`) | **`M05_B, M11_B`** (`RTK = 9`) |
| **10** (`r009`) | `MR4` @ `k=2` (`middle`) | — | `MR2` @ `k=(1,2)` (`start+pre-effect`) | **`M13_B, P06`** (`RTK = 10`) |
| **11** (`r010`) | `MR4` @ `k=4` (`pre-effect`) | — | `MR2` @ `k=(1,2,3)` | — |
| **12** (`r011`) | `MR4` @ `k=5` (`post-commit`) | **`M05_A, M11_A, P02`** (`RTK = 12`) | `MR2` @ `k=(2,3)` | — |
| **13** (`r012`) | `MR2` @ `k=(1,3)` (`start+middle`) | **`M21_A`** (`RTK = 13`) | `MR5` @ `k=1` (`start`) | — |
| **14–16** | `MR2` @ `(1,2,5)`, `(4,5)`, `(2,3,5)` | — | `MR5` @ `k=2`, `k=3` *(hết 15 lượt B)* | — |
| **17** (`r016`) | `MR5` @ `k=1` (`start`) | **`M15_A`** (`RTK = 17`) | *(Sang `in1` của B...)* | — |
| **18–20** | `MR5` @ `k=3`, `k=4`, `k=5` *(hết 20 lượt A)* | — | — | — |

> **Giải thích một chi tiết tinh tế từ bảng trên (`M01_A3`, `M02_A`, `P04`):** Tại sao 3 mutant làm hỏng tệp đính kèm (vốn được tải lên ở Bước 3) lại bị bắt ở **Lượt 3 (`k=4`, `pre-effect`)** chứ không phải Lượt 2 (`middle`)? Vì ở Lượt 2, giỏ `"middle"` có 2 ứng viên `[k=2, k=3]` và `rng.choice` đã bốc `k=2` (lúc chưa đính kèm tệp!). Ngay lượt kế tiếp (Lượt 3, lớp `"pre-effect"` `k=4`), tệp đã nằm trong phiên nên lỗi mất `file_hash`/`attachment_name` bị `MR1` tóm gọn ngay lập tức!

---

### Khối C.3 (`` — Tham Chiếu Sang E3): Bộ Sinh Lịch Ngẫu Nhiên Đều `generate_s2_schedules`

#### 1. Trích đoạn code gốc ([`schedules.py:L118–L272`](../../../gen/schedules.py#L118-L272))


```python
def generate_s2_schedules(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
) -> list[InterruptionSchedule]:
    """Generate ``budget`` uniformly random-cut schedules (S2 / B3) with 1..3 interruptions."""
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")
    if budget == 0:
        return []
    if not inputs:
        raise ValueError("inputs must be non-empty when budget > 0")

    single_cut_mrs = [m for m in ("MR1", "MR3", "MR4", "MR5") if m in active_mrs]
    has_mr2 = "MR2" in active_mrs
    if not single_cut_mrs and not has_mr2:
        raise ValueError("active_mrs must contain at least one of MR1, MR2, MR3, MR4, MR5")

    rng = random.Random(seed)
    schedules: list[InterruptionSchedule] = []

    for r in range(budget):
        inp_idx = rng.randrange(len(inputs))
        inp = inputs[inp_idx]
        valid_cuts = get_valid_cuts(workflow_id, inp)
        if single_cut_mrs and has_mr2:
            n_int = rng.randint(1, 3)
        elif single_cut_mrs:
            n_int = 1
        else:
            n_int = rng.randint(2, 3)
        clock_seed = rng.randint(1, 1_000_000)

        if n_int == 1:
            cp = rng.choice(valid_cuts)
            mr_name = rng.choice(single_cut_mrs)
            cut_chain = (cp.cut_k,)
            cut_class = cp.cut_class
        else:
            mr_name = "MR2"
            chosen = sorted((rng.choice(valid_cuts) for _ in range(n_int)), key=lambda c: c.cut_k)
            cut_chain = tuple(c.cut_k for c in chosen)
            cut_class = "+".join(c.cut_class for c in chosen)

        schedules.append(
            InterruptionSchedule(
                schedule_id=f"s2_{workflow_id}_{mr_name.lower()}_sd{seed}_r{r:03d}_in{inp_idx}",
                strategy="S2",
                workflow_id=workflow_id,
                input_idx=inp_idx,
                input_data=inp,
                mr_name=mr_name,
                cut_chain=cut_chain,
                cut_class=cut_class,
                n_interrupts=n_int,
                clock_seed=clock_seed,
            )
        )

    return schedules


def generate_s2_controlled_schedules(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
) -> list[InterruptionSchedule]:
    """Generate controlled random-cut schedules (S2_ctrl) paired 1-to-1 with S1.

    Every slot matches S1 identically on input, MR relation, distinct interruption
    count, and clock_seed; ONLY cut-point selection changes from class-stratified
    round-robin to uniform random sampling without replacement.
    """
    s1_scheds = generate_s1_schedules(
        workflow_id=workflow_id,
        inputs=inputs,
        budget=budget,
        seed=seed,
        active_mrs=active_mrs,
    )
    cut_rng = random.Random(seed + 700_003)
    controlled: list[InterruptionSchedule] = []

    for r, s1_sc in enumerate(s1_scheds):
        valid_cuts = get_valid_cuts(workflow_id, s1_sc.input_data)
        if s1_sc.mr_name == "MR2":
            k_count = min(s1_sc.n_interrupts, len(valid_cuts))
            chosen = sorted(cut_rng.sample(valid_cuts, k=k_count), key=lambda c: c.cut_k)
            cut_chain = tuple(c.cut_k for c in chosen)
            cut_class = "+".join(c.cut_class for c in chosen)
        else:
            cp = cut_rng.choice(valid_cuts)
            cut_chain = (cp.cut_k,)
            cut_class = cp.cut_class

        controlled.append(
            InterruptionSchedule(
                schedule_id=f"s2ctrl_{workflow_id}_{s1_sc.mr_name.lower()}_sd{seed}_r{r:03d}_in{s1_sc.input_idx}",
                strategy="S2_ctrl",
                workflow_id=workflow_id,
                input_idx=s1_sc.input_idx,
                input_data=s1_sc.input_data,
                mr_name=s1_sc.mr_name,
                cut_chain=cut_chain,
                cut_class=cut_class,
                n_interrupts=s1_sc.n_interrupts,
                clock_seed=s1_sc.clock_seed,
            )
        )

    return controlled


def generate_b5_schedules(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
) -> list[InterruptionSchedule]:
    """Generate random-cut interrupted E2E schedules (B5) with 1..3 distinct cuts."""
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")
    if budget == 0:
        return []
    if not inputs:
        raise ValueError("inputs must be non-empty when budget > 0")

    rng = random.Random(seed)
    schedules: list[InterruptionSchedule] = []
    for r in range(budget):
        inp_idx = rng.randrange(len(inputs))
        inp = inputs[inp_idx]
        valid_cuts = get_valid_cuts(workflow_id, inp)
        n_int = rng.randint(1, min(3, len(valid_cuts)))
        clock_seed = rng.randint(1, 1_000_000)
        chosen = sorted(rng.sample(valid_cuts, k=n_int), key=lambda c: c.cut_k)
        schedules.append(
            InterruptionSchedule(
                schedule_id=f"b5_{workflow_id}_sd{seed}_r{r:03d}_in{inp_idx}",
                strategy="S2",
                workflow_id=workflow_id,
                input_idx=inp_idx,
                input_data=inp,
                mr_name="B5",
                cut_chain=tuple(c.cut_k for c in chosen),
                cut_class="+".join(c.cut_class for c in chosen),
                n_interrupts=n_int,
                clock_seed=clock_seed,
            )
        )
    return schedules
```

S2 gốc lấy ngẫu nhiên cả chỉ số đầu vào, MR và số lần ngắt 1–3. Chuỗi nhiều lần ngắt có thể lặp điểm cắt. Vì khác đồng thời nhiều yếu tố với S1, thực nghiệm này được giữ dưới nhãn đối chứng không kiểm soát. Không dùng riêng chênh lệch S1/S2 gốc để quy toàn bộ hiệu quả cho phân lớp điểm cắt.

S2_ctrl tạo một slot tương ứng từng slot S1. Nó giữ nguyên `input_idx`, `mr_name`, `n_interrupts` và `clock_seed`, chỉ thay cách lấy điểm cắt bằng lấy mẫu ngẫu nhiên đều. Chuỗi MR2 lấy các điểm phân biệt. Đây là đối chứng kiểm soát dùng để đánh giá riêng cách chọn điểm cắt theo lớp.

Lịch B5 chọn ngẫu nhiên một đầu vào và một đến ba điểm cắt phân biệt, sắp tăng dần. Mỗi slot là kịch bản interrupted E2E có oracle tham chiếu. Nó không phải lịch MR đa quan hệ.
