# Chương 01: Giải Phẫu Bộ Sinh Lịch Ngắt Ngẫu Nhiên `S2` & Đối Chiếu Trực Tiếp Với `S1` (`gen/schedules.py`, `gen/__init__.py`)

## Đồng bộ theo code `426dbca`

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E3 giữ S1/S2 gốc và bổ sung S1/S2_ctrl ghép slot. S2_ctrl giữ đầu vào, MR, số lần ngắt và seed đồng hồ, chỉ đổi cách chọn điểm cắt. Log có 3.062 dòng cho ba cấu hình qua 30 seed và hai golden. Kết quả AUC kiểm soát 30 seed là 0,9757/0,9707 với Holm p=0,0222 và A12=0,5467.

---

## Tổng quan cấu trúc 100% dòng code được giải phẫu

### Bảng 1: Cấu trúc [`gen/__init__.py`](../../../gen/__init__.py) 

| source | component | purpose |
| --- | --- | --- |


### Bảng 2: Cấu trúc [`gen/schedules.py`](../../../gen/schedules.py) 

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

## Phần A: Mặt Tiền Gói `gen` — [`gen/__init__.py`](../../../gen/__init__.py) 

### 1. Trích đoạn code gốc ([gen/__init__.py:L1–L33](../../../gen/__init__.py#L1-L33))


```python
"""Deterministic input, cut-point, and interruption schedule generators."""

from gen.cuts import (
    CutPoint,
    execute_prefix_steps,
    get_step_payload,
    get_valid_cuts,
    steps_for_input,
    total_steps_for_input,
    validate_cuts_against_config,
)
from gen.inputs import generate_inputs
from gen.schedules import (
    CANONICAL_CUT_CLASSES,
    InterruptionSchedule,
    generate_s1_schedules,
    generate_s2_schedules,
)

__all__ = [
    "CANONICAL_CUT_CLASSES",
    "CutPoint",
    "InterruptionSchedule",
    "execute_prefix_steps",
    "generate_inputs",
    "generate_s1_schedules",
    "generate_s2_schedules",
    "get_step_payload",
    "get_valid_cuts",
    "steps_for_input",
    "total_steps_for_input",
    "validate_cuts_against_config",
]
```
### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **Biến đặc biệt `__all__` :** Khai báo tường minh hợp đồng API công khai của thư mục `gen/`. Khi một module bên ngoài viết `from gen import *` hoặc khi công cụ kiểm tra tĩnh (linter / IDE) quét package, chỉ đúng 12 tên liệt kê trong `__all__` được xuất ra ngoài.
* **Mẫu thiết kế Facade:** Nhờ file `__init__.py` này, người gọi có thể import gọn `from gen import generate_s2_schedules` hoặc import tường minh từ module con `from gen.schedules import generate_s2_schedules` (cách mà `exp/e3.py:` sử dụng để chỉ rõ nguồn gốc hàm).

---

## Phần B: Nền Tảng Dùng Chung & Bộ Sinh Phân Lớp `S1` (`gen/schedules.py:`)

Để hiểu sâu từng thiết kế của `generate_s2_schedules` ở ``, ta cần nắm chắc cấu trúc `InterruptionSchedule` và cách `generate_s1_schedules` vận hành ở nửa đầu file.

### Khối 1 : Hằng Số Thứ Tự, `InterruptionSchedule` & `_ordered_relations`

#### 1. Trích đoạn code gốc ([gen/schedules.py:L1–L39](../../../gen/schedules.py#L1-L39))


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
#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **`CANONICAL_CUT_CLASSES` :** Khóa thứ tự 4 lớp ngữ nghĩa theo đúng tiến trình thời gian của một quy trình số: vừa khởi tạo (`start`) $\to$ đang điền dữ liệu giữa chừng (`middle`) $\to$ ngay trước bước ghi tác động ngoài (`pre-effect`) $\to$ ngay sau khi đã chốt giao dịch (`post-commit`).
* **`_CANONICAL_MR_ORDER` :** Lưu ý thứ tự rất có chủ đích của `S1`: `("MR1", "MR3", "MR4", "MR2", "MR5", "B2")`. Ba quan hệ ngắt đơn bắt lỗi nền tảng (`MR1` bảo toàn dữ liệu/bước, `MR3` định danh thiết bị/người dùng, `MR4` chống lặp tác động ngoài) được ưu tiên chạy **trước** `MR2` (chuỗi ngắt đa điểm) và `MR5` (thứ tự trường).
* **`@dataclass(frozen=True) class InterruptionSchedule` :** Bản thiết kế bất biến gồm đúng 10 thuộc tính kết nối bộ sinh lịch (`gen/schedules.py`) với bộ thực thi (`base/baselines.py:execute_mr_schedule`):
  * `schedule_id`: Mã định danh duy nhất ghi thẳng vào cột thứ 7 của `data/runs.csv`.
  * `strategy`: `"S1"` hoặc `"S2"`.
  * `workflow_id`, `input_idx`, `input_data`: Quy trình (`"A"`/`"B"`), chỉ số đầu vào (`0..49`) và dictionary dữ liệu đầu vào tương ứng.
  * `mr_name`: Tên quan hệ sẽ được gọi (`"MR1"`..`"MR5"` hoặc `"B2"`).
  * `cut_chain`: Tuple các bước cắt đã sắp không giảm, ví dụ `(4,)` cho ngắt đơn hoặc `(2, 2, 5)` cho `MR2`.
  * `cut_class`: Chuỗi lớp cắt tương ứng; nếu đa điểm thì nối bằng dấu `"+"`, ví dụ `"middle+middle+post-commit"`.
  * `n_interrupts`: Số lần ngắt phiên (`1` cho `MR1/3/4/5`, `2` hoặc `3` cho `MR2`, `2` cho `B2`).
  * `clock_seed`: Hạt giống nguyên trong `[1, 1_000_000]` truyền riêng vào `FakeClock` của lượt chạy đó.

---

### Khối 2 : Bộ Sinh Phân Lớp Vòng Tròn `generate_s1_schedules` (Điểm Đối Chiếu Của `S2`)

#### 1. Trích đoạn code gốc ([gen/schedules.py:L41–L116](../../../gen/schedules.py#L41-L116))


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
#### 2. Ba đặc trưng cốt lõi của `S1` để đối chiếu với `S2`

1. **Cấu trúc 4 vòng lặp phân tầng nghiêm ngặt (`sweep -> inp_idx -> mr_name -> cls_name`):** Không bao giờ tập trung dồn cục vào một lớp cắt hay bỏ quên một quan hệ MR. Trên `inp_idx = 0`, chỉ riêng `15` (Workflow B hoặc A không người phụ thuộc) đến `20` (Workflow A có người phụ thuộc) lịch đầu tiên đã quét đủ 100% ma trận `5 MR × các lớp cắt`.
2. **Vai trò rất hẹp của `seed` trong `S1` :** Trong `S1`, `rng` **không** được phép đổi thứ tự `inp_idx`, thứ tự `mr_name`, hay thứ tự `cls_name`! `rng` chỉ làm 3 việc nhỏ: (a) chọn `k=2` hay `k=3` khi `cls_name == "middle"` trên Workflow A có `has_dependents=True` (`primary_cp = rng.choice(class_cuts)`); (b) sinh `clock_seed`; và (c) chọn điểm cắt phụ `extra = rng.sample(other_cuts, ...)` cho `MR2`. Đó chính là lý do tại sao trên 30 seeds của E3, độ lệch chuẩn `AUC` của `S1` nhỏ tới mức gần bằng không (`0.001221`)!
3. **`MR2` trong `S1` lấy mẫu KHÔNG HOÀN LẠI :** `other_cuts` loại bỏ `primary_cp.cut_k`, và `rng.sample` rút không hoàn lại `chain_len - 1` điểm cắt khác nhau, đồng thời `mr2_counter % 2` ép độ dài chuỗi luân phiên đều đặn `2, 3, 2, 3...`. Vì vậy chuỗi cắt `MR2` của `S1` luôn **tăng ngặt** ($k_1 < k_2 < k_3$), không bao giờ có hai điểm cắt trùng bước.

---

## Phần C: Giải Phẫu Chi Tiết Từng Dòng `generate_s2_schedules` (`gen/schedules.py:`)

Bây giờ ta mổ xẻ từng dòng của bộ sinh lịch ngẫu nhiên `S2` (cũng chính là baseline `B3` trong bài báo).

### Khối 3 : Kiểm Tra Hợp Lệ Tham Số & Tách Nhánh Quan Hệ `single_cut_mrs` vs. `has_mr2`

#### 1. Trích đoạn code gốc ([gen/schedules.py:L118–L140](../../../gen/schedules.py#L118-L140))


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

```
#### 2. Giải phẫu Cú pháp Python

* **Chữ ký đồng nhất 100% với `generate_s1_schedules` :** Nhận đúng 5 tham số `(workflow_id, inputs, budget, seed, active_mrs)` với cùng giá trị mặc định `("MR1", "MR2", "MR3", "MR4", "MR5")` và trả về cùng kiểu `list[InterruptionSchedule]`.
* **Ba chốt gác biên đầu hàm :**
  * `if budget < 0:` ném `ValueError` ngay lập tức.
  * `if budget == 0: return []` trả về danh sách rỗng hợp lệ ngay cả khi `inputs` rỗng.
  * `if not inputs:` chặn lỗi `ValueError: empty range for randrange` ở dòng `` khi `budget > 0` mà danh sách đầu vào bị bỏ trống.
* **Lọc giữ thứ tự cố định `single_cut_mrs` :**
  ```python
  single_cut_mrs = [m for m in ("MR1", "MR3", "MR4", "MR5") if m in active_mrs]
  ```
  Thay vì duyệt qua `active_mrs` (vốn có thể do người gọi truyền dưới dạng `set` không có thứ tự cố định giữa các lần chạy Python!), code duyệt qua tuple hằng `("MR1", "MR3", "MR4", "MR5")` rồi kiểm tra `if m in active_mrs`. Mẹo nhỏ này đảm bảo danh sách `single_cut_mrs` **luôn có thứ tự tất định tuyệt đối**, giúp `rng.choice(single_cut_mrs)` ở `` không bao giờ bị lệch kết quả nếu ai đó truyền `active_mrs` khác thứ tự!
* **`has_mr2 = "MR2" in active_mrs`  & Kiểm tra rỗng :** Tách riêng cờ boolean cho `MR2` vì `MR2` là quan hệ duy nhất trong bộ `MR1–MR5` nhận **chuỗi nhiều điểm cắt** (`n_int >= 2`). Nếu người gọi truyền `active_mrs=("B2",)` hoặc ``, cả `single_cut_mrs` lẫn `has_mr2` đều `False` nên hàm chặn lại bằng `ValueError`.
* **`rng = random.Random(seed)` :** Khởi tạo bộ sinh số giả ngẫu nhiên Mersenne Twister cục bộ gắn riêng với `seed` (ví dụ `101, 202, ...`).

---

### Khối 4 : Trái Tim Xác Suất Của `S2` — Chọn Đầu Vào, Số Lần Ngắt `1..3` & Lấy Mẫu Điểm Cắt Có Hoàn Lại

#### 1. Trích đoạn code gốc ([gen/schedules.py:L141–L163](../../../gen/schedules.py#L141-L163))


```python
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

```
#### 2. Giải phẫu Cú pháp Python từng dòng

* **`for r in range(budget):` :** Lặp chính xác `budget` lần (`r = 0, 1, ..., 299`). Khác với `S1` (dùng vòng `while` bên ngoài 4 vòng `for` lồng nhau), mỗi bước lặp `r` của `S2` là một phép thử Monte Carlo độc lập hoàn toàn (i.i.d. — *independent and identically distributed*).
* **`inp_idx = rng.randrange(len(inputs))` :**
  * `rng.randrange(N)` chọn ngẫu nhiên đồng đều một số nguyên trong nửa khoảng `[0, N)` (tức từ `0` đến `len(inputs) - 1 = 49`), khác với `rng.randint(a, b)` lấy cả hai đầu mút `[a, b]`.
  * Ngay từ lượt `r = 0`, `S2` có thể nhảy thẳng vào `in37` (như dòng thực tế `s2_A_mr5_sd101_r000_in37` trong `data/runs.csv`) thay vì đi tuần tự từ `in0`.
* **`valid_cuts = get_valid_cuts(workflow_id, inp)` :** Lấy danh sách các đối tượng `CutPoint(cut_k, cut_class)` hợp lệ cho đầu vào vừa bốc được (`4` điểm cắt nếu Workflow A có `has_dependents=False`, `5` điểm cắt nếu `has_dependents=True`, và `3` điểm cắt cho Workflow B).
* **Ba nhánh quyết định số lần ngắt `n_int` :**
  1. `if single_cut_mrs and has_mr2:` (chế độ mặc định của E3 khi bật đủ `MR1..MR5`): gọi `rng.randint(1, 3)` trả về `1`, `2`, hoặc `3` với xác suất bằng nhau **`1/3` mỗi giá trị**.
  2. `elif single_cut_mrs:` (nếu người gọi tắt `MR2`): khóa cứng `n_int = 1`.
  3. `else:` (chỉ bật mỗi `MR2`): gọi `rng.randint(2, 3)` trả về `2` hoặc `3` với xác suất `1/2` mỗi giá trị.
* **Nhánh 1 — Ngắt đơn `if n_int == 1:` :**
  * Xảy ra với xác suất **`1/3` ($\approx 33.33\%$)** tổng ngân sách.
  * `cp = rng.choice(valid_cuts)`: Chọn đều **theo từng điểm cắt `cut_k`** (chú ý: chọn đều trên `valid_cuts`, KHÔNG phải chọn đều trên 4 lớp `cut_class`! Ở Workflow A có `has_dependents=True`, lớp `middle` có 2 điểm cắt `k=2, 3` nên nhận xác suất `2/5 = 40%`, còn `post-commit` `k=5` chỉ nhận `1/5 = 20%`).
  * `mr_name = rng.choice(single_cut_mrs)`: Chọn đều 1 trong 4 quan hệ `("MR1", "MR3", "MR4", "MR5")`. Như vậy mỗi quan hệ ngắt đơn chỉ xuất hiện trung bình $\frac{1}{3} \times \frac{1}{4} = \frac{1}{12} \approx \mathbf{8.33\%}$ tổng số lượt chạy của `S2` (so với đúng `20%` đều đặn trong `S1`!).
* **Nhánh 2 — Ngắt đa điểm `else:` (`n_int` bằng `2` hoặc `3`, ``):**
  * Xảy ra với xác suất **`2/3` ($\approx 66.67\%$)** tổng ngân sách (`1/3` có `n_int = 2` và `1/3` có `n_int = 3`), toàn bộ gán cho `mr_name = "MR2"`.
  * Dòng code đắt giá nhất :
    ```python
    chosen = sorted((rng.choice(valid_cuts) for _ in range(n_int)), key=lambda c: c.cut_k)
    ```
    * `(rng.choice(valid_cuts) for _ in range(n_int))` là một **generator expression** gọi `rng.choice(valid_cuts)` độc lập `n_int` lần (**lấy mẫu CÓ HOÀN LẠI — sampling with replacement**). Biến giả `_` báo theo quy ước Python rằng ta chỉ cần lặp đủ `n_int` lần chứ không dùng chỉ số đếm.
    * Hàm `sorted(..., key=lambda c: c.cut_k)` sắp xếp `n_int` đối tượng `CutPoint` theo thứ tự không giảm của chỉ số bước `cut_k` ($k_1 \le k_2$ hoặc $k_1 \le k_2 \le k_3$).

#### 3. Giải đáp chuyên sâu: Tại sao `S2` lấy mẫu CÓ HOÀN LẠI cho phép chuỗi cắt trùng bước `[k, k]` và `check_mr2` xử lý nó thế nào?

Khi mở [`data/runs.csv`](../../../data/runs.csv), bạn sẽ bắt gặp nhiều dòng `S2` có chuỗi cắt lặp lại cùng một con số như:
* `s2_A_mr2_sd101_r001_in3` (`runs.csv:`): `cut_k = "2,2,5"`, `cut_class = "middle+middle+post-commit"`
* `s2_B_mr2_sd101_r005_in49` (`runs.csv:`): `cut_k = "1,2,2"`, `cut_class = "start+pre-effect+pre-effect"`
* `s2_B_mr2_sd505_r000_in9` (`runs.csv:`): `cut_k = "2,2"`, `cut_class = "pre-effect+pre-effect"`

Đây **không phải lỗi mà là thiết kế chủ đích rất chặt chẽ** vì 3 lý do kỹ thuật sau:
1. **Mô phỏng đúng bản chất ngắt ngẫu nhiên thực tế (Baseline `B3`):** Trong môi trường di động/trình duyệt thực tế (mất mạng chập chờn, người dùng F5 tải lại trang liên tục tại đúng một màn hình trước khi bấm bước kế tiếp), một phiên hoàn toàn có thể bị `Save -> Restore` **2 lần liên tiếp tại cùng bước $k$** mà chưa kịp tiến thêm bước nào.
2. **Tương thích hoàn hảo với hợp đồng toán học của `check_mr2` ([mr/relations.py:L410–L592, L410–L592](../../../mr/relations.py#L410-L592)):**
   * Ở `mr/relations.py:`, điều kiện tiền kiểm của `check_mr2` là `if cut_chain != sorted(cut_chain):` — yêu cầu dãy **đơn điệu không giảm** ($k_1 \le k_2 \le \dots$), hoàn toàn cho phép dấu bằng $k_i = k_{i+1}$.
   * Ở `mr/relations.py:`, khi gặp hai phần tử liên tiếp cùng bằng $k$ (ví dụ `[2, 2]`), ở lần cắt thứ hai `target_j` bằng đúng `executed_count`, dẫn tới số bước cần chạy thêm là `delta = target_j - executed_count = 0`! Hàm `_run_remaining_steps(..., 0)` chạy `0` bước nghiệp vụ rồi gọi ngay `sut_curr.save(2)` $\to$ `sut_next.restore(snap)`. Nói cách khác, cặp cắt trùng `[k, k]` tự động kích hoạt **phép kiểm tra lũy đẳng `Restore ∘ Save` hai lần liên tiếp** ngay bên trong một kịch bản nhiều bước!
3. **Không bị giới hạn bởi số bước ngắn của Workflow B:** Workflow B chỉ có tổng cộng `3` điểm cắt hợp lệ (`k = 1, 2, 3`). Nếu lấy mẫu không hoàn lại với `n_int = 3`, mọi chuỗi cắt độ dài 3 trên Workflow B sẽ bị ép cứng thành duy nhất một bộ `(1, 2, 3)` không còn tính ngẫu nhiên; lấy mẫu có hoàn lại mở không gian tổ hợp không giảm độ dài 3 trên 3 điểm cắt lên $\binom{3 + 3 - 1}{3} = 10$ cấu hình khác nhau (`(1,1,1)`, `(1,1,2)`, `(1,2,2)`, `(1,2,3)`, `(2,2,3)`...).

---

### Khối 5 : Đóng Gói `InterruptionSchedule` Và Định Dạng `schedule_id` Của `S2`

#### 1. Trích đoạn code gốc ([gen/schedules.py:L164–L272](../../../gen/schedules.py#L164-L272))


```python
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

## Phần D: Bảng Đối Chiếu Toàn Diện `generate_s1_schedules` vs. `generate_s2_schedules`

| Tiêu chí kỹ thuật | `generate_s1_schedules` (`S1` / `MR`) | `generate_s2_schedules` (`S2` / `B3`) | Hệ quả thực nghiệm trong E3 |
| :--- | :--- | :--- | :--- |
| **Tọa độ dòng code** | [`gen/schedules.py:L17–L29`](../../../gen/schedules.py#L17-L29) | [`gen/schedules.py:L17–L29`](../../../gen/schedules.py#L17-L29) | Dùng chung kiểu trả về `list[InterruptionSchedule]` |
| **Cách chọn đầu vào `inp_idx`** | Tuần tự `0, 1, 2, ..., 49` theo từng vòng `sweep` | Ngẫu nhiên đều `rng.randrange(50)` ở mỗi lượt `r` | `S2` đổi input liên tục ngay từ lượt đầu; `S1` vắt kiệt đủ mọi lớp cắt trên `in0` trước khi sang `in1` |
| **Phân bổ tỷ trọng giữa 5 MR** | Cân bằng tuyệt đối **`20%` mỗi MR** (`MR1 -> MR3 -> MR4 -> MR2 -> MR5`) | Lệch mạnh về `MR2`: **`66.67%` (`2/3`) là `MR2`**, mỗi MR đơn (`MR1, MR3, MR4, MR5`) chỉ chiếm **`8.33%` (`1/12`)** | Giải thích cả điểm mạnh lẫn điểm yếu của `S2` (xem hàng cuối) |
| **Cách phủ lớp điểm cắt (`cut_class`)** | Phân lớp vòng tròn bắt buộc qua đủ `start, middle, pre-effect, post-commit` | Chọn ngẫu nhiên đều trên `valid_cuts` (không phân lớp) | `S1` phủ kín mọi `(MR, cut_class)` sau $\le 20$ runs; `S2` chịu phương sai Coupon Collector |
| **Cách dựng chuỗi đa điểm `MR2`** | **Không hoàn lại** (`rng.sample`), tăng ngặt $k_1 < k_2 < k_3$, luân phiên độ dài `2, 3` | **Có hoàn lại** (`rng.choice` lặp `2..3` lần + `sorted`), không giảm $k_1 \le k_2 \le k_3$ | `S2` sinh được các ca cắt lặp cùng bước `[k, k]` như `"2,2"` hay `"2,2,5"` |
| **Ảnh hưởng của hạt giống `seed`** | Rất nhỏ (chỉ chọn `k=2` vs `k=3` trong lớp `middle`, điểm phụ `MR2`, và `clock_seed`) | Rất lớn (quyết định toàn bộ `inp_idx`, `n_int`, `mr_name`, `cut_chain`) | Qua 30 seeds, `seed_auc_std` của `S1` chỉ `0.001221`, nhỏ hơn **14.3×** so với `0.017482` của `S2` |
| **Hành vi trên mutant cần `MR4 @ post-commit` (`M05_A, M11_A, P02`)** | Bắt gọn tất định ở đúng **lượt `12`** trên `30/30` seeds (`kr@25 = 1.0`) | Trung bình cần **`46.0` runs**, tệ nhất vọt lên **`165` runs** (`kr@25 = 0.30`) | Tạo nên lợi thế `AUC` có ý nghĩa thống kê của `S1` ($p_{\text{Holm}} = 0.0345$) |
| **Hành vi trên 3 mutant chỉ cần `MR2` (`M13_B, M21_A, P06`)** | `MR2` xếp thứ 4 trong `_CANONICAL_MR_ORDER` nên bắt ở **lượt `10–14`** (`kr@10` đạt `0.0` hoặc `0.4–0.6`) | Vì `S2` dồn `2/3` xác suất cho `MR2` ngay từ lượt 1 nên bắt trung bình ở **lượt `2.5–3.2`** (`kr@10 = 1.0`) | Giải thích minh bạch vì sao có đúng `3/34` mutant mà `S2` thắng nhẹ `AUC` trước `S1`! |
