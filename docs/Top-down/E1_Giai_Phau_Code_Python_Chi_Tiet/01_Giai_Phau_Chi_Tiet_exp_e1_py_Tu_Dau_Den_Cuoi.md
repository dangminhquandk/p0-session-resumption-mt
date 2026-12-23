# Chương 01: Giải Phẫu Toàn Bộ `exp/e1.py` Từ Dòng 1 Đến Dòng 716

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Tổng quan cấu trúc 716 dòng của `exp/e1.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L84](../../../exp/e1.py#L1-L84) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L85–L92](../../../exp/e1.py#L85-L92) | `CounterexampleSpec` | Minimal counterexample definition for a core sufficiency property. |
| [L135–L142](../../../exp/e1.py#L135-L142) | `_load_config` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L145–L178](../../../exp/e1.py#L145-L178) | `_infer_observed_fault_class` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L181–L204](../../../exp/e1.py#L181-L204) | `_select_counterexample_case` | Pick the minimal valid (input_idx, input_data, cut_k, cut_class) for ``prop_label``. |
| [L207–L222](../../../exp/e1.py#L207-L222) | `_run_mr_for_counterexample` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L225–L247](../../../exp/e1.py#L225-L247) | `_rewrite_runs_csv_for_e1` | Idempotently replace all ``exp == 'E1'`` rows in ``out_path`` while preserving other experiments. |
| [L250–L255](../../../exp/e1.py#L250-L255) | `_write_csv` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L258–L598](../../../exp/e1.py#L258-L598) | `run_e1` | Execute the complete 5-step E1 benchmark and write outputs. |
| [L601–L644](../../../exp/e1.py#L601-L644) | `_assert_e1_acceptance` | Enforce strict E1 completion and MR-orthogonality criteria. |
| [L647–L686](../../../exp/e1.py#L647-L686) | `_print_summary` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L689–L712](../../../exp/e1.py#L689-L712) | `main` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |


---

## Khối 1 : Khai báo Docstring và Thư viện Import

### 1. Trích đoạn code gốc ([e1.py:L1–L34](../../../exp/e1.py#L1-L34))


```python
"""Experiment E1 (RQ1): Boundary-state sufficiency, idempotence, orthogonal MR1/MR3/MR4/MR5
ablation (-I/-D/-P/-R), structural vs. buffered snapshot size ratios, and minimal counterexamples.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any

import yaml

from exp.schema import (
    RUNS_CSV_COLUMNS,
    RunRecord,
    init_runs_csv,
    validate_runs_csv_header,
)
from gen.cuts import get_valid_cuts, validate_cuts_against_config
from gen.inputs import generate_inputs
from mr.relations import (
    CheckResult,
    check_idempotence,
    check_mr1,
    check_mr3,
    check_mr4,
    check_mr5,
)
from sut.base import CONFIG_TO_FLAGS, FAULT_CLASS_BY_CONFIG

```
### 2. Giải phẫu Cú pháp Python

* **`"""..."""` :** Chuỗi tài liệu đầu file (*Module Docstring*), mô tả tóm tắt mục đích file.
* **`from __future__ import annotations` :** Cho phép dùng cú pháp type hint mới như `tuple[str, ...]` hoặc `dict[str, Any]` mà không bị đánh giá kiểu ngay lúc nạp file.
* **Ba nhóm `import` chuẩn mực trong Python (PEP 8):**
  1. *Nhóm 1 — Thư viện chuẩn cài sẵn của Python :* `argparse` (đọc cờ dòng lệnh `--config`), `defaultdict` (từ điển tự khởi tạo list rỗng), `csv` (đọc/ghi CSV), `dataclass` (tạo class dữ liệu gọn), `Path` (xử lý đường dẫn file), `time` (dùng `time.perf_counter` đo thời gian chạy), `Any` (kiểu dữ liệu bất kỳ).
  2. *Nhóm 2 — Thư viện cài ngoài qua `pip` :* `import yaml` (từ gói `PyYAML` trong `requirements.txt`, dùng để đọc file `.yaml`).
  3. *Nhóm 3 — Các module tự viết trong dự án :* Dùng `from <tên_thư_mục>.<tên_file> import <tên_hàm_hoặc_biến>`. Khi một danh sách import dài, Python cho phép bọc trong cặp ngoặc tròn `(...)` để xuống dòng cho dễ đọc.

### 3. Ý nghĩa Kỹ thuật & Liên kết File

Chỉ nhìn phần `import` đã thấy ngay kiến trúc phân tầng của E1:
* Cấu trúc dữ liệu ghi log: [`exp/schema.py`](../../../exp/schema.py)
* Bộ sinh đầu vào & điểm cắt: [`gen/inputs.py`](../../../gen/inputs.py), [`gen/cuts.py`](../../../gen/cuts.py)
* Bộ kiểm chứng quan hệ biến hình: [`mr/relations.py`](../../../mr/relations.py)
* Bảng ánh xạ cấu hình `full/-I/-D/-P/-R` sang 4 công tắc `(True/False)`: [`sut/base.py`](../../../sut/base.py)

---

## Khối 2 : Các Hằng Số Toàn Cục & Danh Sách Cột CSV

### 1. Trích đoạn code gốc ([e1.py:L35–L83](../../../exp/e1.py#L35-L83))


```python
WORKFLOWS: tuple[str, ...] = ("A", "B")
STEP1_AND_3_CONFIGS: tuple[str, ...] = ("full", "-I", "-D", "-P", "-R")

E1_TABLE_COLUMNS: tuple[str, ...] = (
    "workflow",
    "config",
    "n_cuts",
    "mr1_violations",
    "mr3_violations",
    "mr4_violations",
    "mr5_violations",
    "total_suite_violations",
    "suite_violation_rate",
    "expected_fault_class",
    "observed_fault_class",
    "diff_fields_observed",
    "mean_bk_bytes",
    "mean_structural_bytes",
    "mean_structural_ratio",
    "mean_save_all_bytes",
    "mean_buffered_ratio",
    "note",
)

E1_BY_CUT_COLUMNS: tuple[str, ...] = (
    "workflow",
    "cut_class",
    "n_cuts",
    "mean_bk_bytes",
    "mean_structural_bytes",
    "mean_structural_ratio",
    "mean_save_all_bytes",
    "mean_buffered_ratio",
)

E1_CEX_COLUMNS: tuple[str, ...] = (
    "property",
    "workflow",
    "input_idx",
    "cut_k",
    "cut_class",
    "ablation",
    "target_mr",
    "full_violated",
    "ablated_violated",
    "diff_fields",
    "explanation",
)

```
### 2. Giải phẫu Cú pháp Python

* Tên biến viết **IN HOA TOÀN BỘ** (`WORKFLOWS`, `E1_TABLE_COLUMNS`) là quy ước PEP 8 chỉ **hằng số (constants)** — không thay đổi trong lúc chạy.
* Kiểu `tuple[str, ...]` dùng ngoặc tròn `(...)` thay vì list `[...]` để bảo vệ danh sách tên cột không bị code vô tình `.append` hay sửa thứ tự giữa chừng.

### 3. Ý nghĩa Kỹ thuật

* `WORKFLOWS`: E1 lặp qua lần lượt Workflow `"A"` (nộp hồ sơ 5 bước) rồi `"B"` (đặt hàng TPC-C 4 bước).
* `STEP1_AND_3_CONFIGS`: 5 cấu hình chạy cùng một vòng lặp (Bước 1 chạy `"full"`, Bước 3 chạy 4 cấu hình cắt bỏ `"-I", "-D", "-P", "-R"`). Lưu ý `"idempotence"` (Bước 2) có logic lặp 2 lần khác biệt nên tách ra vòng lặp riêng ở ``.
* 3 hằng số cột tương ứng 1-1 với dòng tiêu đề (header) của 3 file output: [`tables/e1.csv`](../../../tables/e1.csv) (18 cột), [`tables/e1_snapshot_by_cut.csv`](../../../tables/e1_snapshot_by_cut.csv) (8 cột), và [`tables/e1_counterexamples.csv`](../../../tables/e1_counterexamples.csv) (11 cột).

---

## Khối 3 : Đặc Tả 4 Phản Ví Dụ Tối Thiểu (`CounterexampleSpec`)

### 1. Trích đoạn code gốc ([e1.py:L85–L133](../../../exp/e1.py#L85-L133))


```python
@dataclass(frozen=True)
class CounterexampleSpec:
    """Minimal counterexample definition for a core sufficiency property."""

    prop_by_workflow: dict[str, str]
    ablation: str
    target_mr: str
    explanation_by_workflow: dict[str, str]


_COUNTEREXAMPLE_SPECS: tuple[CounterexampleSpec, ...] = (
    CounterexampleSpec(
        prop_by_workflow={"A": "Identity", "B": "Identity"},
        ablation="-I",
        target_mr="MR3",
        explanation_by_workflow={
            "A": "Omitting (I) omits ownership check on restore, allowing another user/device to resume the session.",
            "B": "Omitting (I) omits ownership check on restore, allowing another user/device to hijack the order session.",
        },
    ),
    CounterexampleSpec(
        prop_by_workflow={"A": "Data Dependence", "B": "Connectivity"},
        ablation="-D",
        target_mr="MR1",
        explanation_by_workflow={
            "A": "Omitting (D) drops personal fields and attachment file_hash across cut k=3, breaking final record data integrity.",
            "B": "Omitting (D) drops customer_id, warehouse_id, and order line items across cut k=2, breaking order-to-ledger connectivity.",
        },
    ),
    CounterexampleSpec(
        prop_by_workflow={"A": "Control Dependency", "B": "Step Dependency"},
        ablation="-P",
        target_mr="MR1",
        explanation_by_workflow={
            "A": "Omitting (P) resets current_step and branch flag has_dependents at cut k=1, causing wrong step/branch continuation.",
            "B": "Omitting (P) resets current_step pointer at cut k=1, failing to reach order confirmation step 4.",
        },
    ),
    CounterexampleSpec(
        prop_by_workflow={"A": "Multiplicity", "B": "Multiplicity"},
        ablation="-R",
        target_mr="MR4",
        explanation_by_workflow={
            "A": "Omitting (R) drops op_id and committed receipt at post-commit cut k=5, causing duplicate submission on replay.",
            "B": "Omitting (R) drops op_id and committed receipt at post-commit cut k=3, causing duplicate SQLite ledger debit on replay.",
        },
    ),
)

```
### 2. Giải phẫu Cú pháp Python

* `@dataclass(frozen=True)` biến `CounterexampleSpec` thành một cấu trúc dữ liệu chỉ đọc gồm 4 trường (`prop_by_workflow`, `ablation`, `target_mr`, `explanation_by_workflow`).
* `_COUNTEREXAMPLE_SPECS` là một `tuple` chứa 4 đối tượng `CounterexampleSpec`. Dấu `_` đầu tên báo đây là bảng đặc tả nội bộ của `e1.py`.

### 3. Ý nghĩa Kỹ thuật

Thay vì viết lặp lại 4 đoạn code giống nhau cho `-I`, `-D`, `-P`, `-R`, tác giả dùng **lập trình hướng dữ liệu (table-driven)**: gom cấu hình 4 thuộc tính cần chứng minh vào 1 tuple:
1. Tắt `-I` $\to$ vi phạm **Identity** $\to$ bị **`MR3`** bắt.
2. Tắt `-D` $\to$ vi phạm **Data Dependence** (ở A: mất trường cá nhân & băm file) / **Connectivity** (ở B: mất liên kết giữa `customer_id`, `warehouse_id`, `items` tới sổ cái) $\to$ bị **`MR1`** bắt.
3. Tắt `-P` $\to$ vi phạm **Control Dependency** (ở A: mất biến rẽ nhánh `has_dependents`) / **Step Dependency** (ở B: mất con trỏ bước `current_step`) $\to$ bị **`MR1`** bắt.
4. Tắt `-R` $\to$ vi phạm **Multiplicity** (tác động ngoài bị lặp 2 lần khi gửi lại) $\to$ bị **`MR4`** bắt.

---

## Khối 4 : Hàm Đọc File Cấu Hình YAML (`_load_config`)

### 1. Trích đoạn code gốc ([e1.py:L135–L143](../../../exp/e1.py#L135-L143))


```python
def _load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML structure in {config_path}")
    return data

```
### 2. Giải phẫu Cú pháp Python

* `if not config_path.exists: raise FileNotFoundError(...)`: Kiểm tra file có tồn tại không trước khi mở, tránh lỗi hệ thống khó hiểu.
* `with config_path.open("r", encoding="utf-8") as handle:`: Mở file ở chế độ chỉ đọc (`"r"`), bảng mã UTF-8, tự động đóng file khi thoát khối `with`.
* `yaml.safe_load(handle)`: Phân tích cú pháp file YAML thành kiểu dữ liệu Python (`dict`, `list`, `int`, `bool`...). Dùng `safe_load` thay vì `load` là chuẩn bảo mật tránh thực thi mã độc nhúng trong YAML.
* `if not isinstance(data, dict):`: Kiểm tra `data` chắc chắn là một `dict` (lỡ file YAML rỗng thì `safe_load` trả về `None`).

### 3. Ý nghĩa Kỹ thuật

Nạp toàn bộ nội dung [`configs/freeze.yaml`](../../../configs/freeze.yaml) vào một từ điển Python để hàm `run_e1` lấy `base_seed`, `e1_random_inputs_per_workflow`, `default_norm_level`, `default_noise_level`, và kiểm tra đối khớp cấu hình điểm cắt.

---

## Khối 5 : Hàm Suy Đoán Lớp Lỗi Quan Sát (`_infer_observed_fault_class`)

### 1. Trích đoạn code gốc ([e1.py:L145–L179](../../../exp/e1.py#L145-L179))


```python
def _infer_observed_fault_class(
    config: str,
    diff_fields: set[str],
    mr1_viol: int,
    mr3_viol: int,
    mr4_viol: int,
    mr5_viol: int = 0,
) -> str:
    total = mr1_viol + mr3_viol + mr4_viol + mr5_viol
    if total == 0:
        return "none"
    if config == "-I" and ("cross_user_restore_allowed" in diff_fields or "owner" in diff_fields):
        return "identity_loss"
    if config == "-R" and mr4_viol > 0:
        return "duplicate_effect"
    if config == "-P" and any(f in diff_fields for f in ("current_step", "unordered_tags", "confirmed", "final_record", "final_order")):
        return "step_error"
    if config == "-D" and (
        any(f.startswith("personal_info") for f in diff_fields)
        or any(
            f in diff_fields
            for f in (
                "dependents",
                "file_hash",
                "attachment_name",
                "customer_id",
                "warehouse_id",
                "items",
                "total_amount",
            )
        )
    ):
        return "data_loss"
    return FAULT_CLASS_BY_CONFIG.get(config, "unknown")

```
### 2. Giải phẫu Cú pháp Python

* `mr5_viol: int = 0`: Tham số có **giá trị mặc định `= 0`** (nếu người gọi không truyền đối số thứ 6 thì tự động bằng `0`).
* `diff_fields: set[str]`: Tập hợp tên các trường dữ liệu bị lệch (vd `{"personal_info.email", "file_hash"}`).
* `any(f.startswith("personal_info") for f in diff_fields)`: Kiểm tra xem trong `diff_fields` có **bất kỳ** chuỗi `f` nào bắt đầu bằng `"personal_info"` hay không (nhờ thế bắt được cả các tên trường lá như `"personal_info.full_name"`, `"personal_info.email"`).
* `FAULT_CLASS_BY_CONFIG.get(config, "unknown")`: Nếu không rơi vào 4 nhánh rõ ràng trên thì tra từ điển dự phòng trong [`sut/base.py:L1–L81`](../../../sut/base.py#L1-L81).

### 3. Ý nghĩa Kỹ thuật

Điền cột `observed_fault_class` trong `tables/e1.csv` dựa trên **bằng chứng thực tế quan sát được** từ `diff_fields` và số vi phạm của từng MR:
* Nếu `total == 0` (cấu hình `full` hoặc `idempotence`) $\to$ `"none"`.
* Nếu tắt `-I` và thấy `cross_user_restore_allowed` $\to$ `"identity_loss"`.
* Nếu tắt `-R` và thấy `mr4_viol > 0` $\to$ `"duplicate_effect"`.
* Nếu tắt `-P` và thấy lệch con trỏ bước `current_step` / `unordered_tags` / `confirmed` / `final_record` / `final_order` $\to$ `"step_error"`.
* Nếu tắt `-D` và thấy lệch bất kỳ trường dữ liệu cá nhân (`personal_info.*`), tệp đính kèm, hoặc chi tiết đơn hàng $\to$ `"data_loss"`.

---

## Khối 6 : Chọn Ca Phản Ví Dụ (`_select_counterexample_case`) & Điều Phối (`_run_mr_for_counterexample`)

### 1. Trích đoạn code gốc ([e1.py:L181–L223](../../../exp/e1.py#L181-L223))


```python
def _select_counterexample_case(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    prop_label: str,
) -> tuple[int, dict[str, Any], int, str]:
    """Pick the minimal valid (input_idx, input_data, cut_k, cut_class) for ``prop_label``."""
    if workflow_id == "A":
        if prop_label == "Control Dependency":
            for idx, inp in enumerate(inputs):
                if inp.get("has_dependents", False):
                    cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}
                    return idx, inp, 1, cuts[1]
        idx, inp = 0, inputs[0]
        cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}
        target_k = {"Identity": 1, "Data Dependence": 3, "Multiplicity": 5}[prop_label]
        return idx, inp, target_k, cuts[target_k]

    if workflow_id == "B":
        idx, inp = 0, inputs[0]
        cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("B", inp)}
        target_k = {"Identity": 1, "Step Dependency": 1, "Connectivity": 2, "Multiplicity": 3}[prop_label]
        return idx, inp, target_k, cuts[target_k]

    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def _run_mr_for_counterexample(
    target_mr: str,
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: tuple[bool, bool, bool, bool],
    norm_level: str,
    clock_seed: int,
) -> CheckResult:
    if target_mr == "MR1":
        return check_mr1(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
    if target_mr == "MR3":
        return check_mr3(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
    if target_mr == "MR4":
        return check_mr4(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
    raise ValueError(f"Unsupported counterexample target MR: {target_mr!r}")

```
### 2. Giải phẫu Cú pháp Python

* `-> tuple[int, dict[str, Any], int, str]`: Hàm trả về 4 giá trị gói thành một tuple: `(input_idx, input_data, cut_k, cut_class)`.
* `cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}`: Dict comprehension chuyển danh sách các `CutPoint` thành từ điển `{1: "start", 2: "middle", ...}` để tra tên lớp cắt theo số bước `target_k`.
* `{"Identity": 1, "Data Dependence": 3, "Multiplicity": 5}[prop_label]`: Tạo nhanh một `dict` tạm và tra ngay khóa `prop_label` trong 1 dòng.
* `{workflow_id!r}` trong f-string: Cờ `!r` gọi hàm `repr(...)` để bọc chuỗi trong dấu nháy (vd `'C'`), giúp phát hiện lỗi khoảng trắng thừa khi debug.

### 3. Ý nghĩa Kỹ thuật (Giải thích một chi tiết cực dễ thắc mắc!)

* Khi mở `tables/e1_counterexamples.csv`, bạn sẽ thấy 7/8 phản ví dụ đều lấy `input_idx = 0`, **riêng `Control Dependency` của Workflow A lại lấy `input_idx = 2`**. Tại sao?
* Vì với `base_seed = 20261207`, `generate_inputs("A", 5, seed=20261207)` sinh ra cờ `has_dependents` cho 5 đầu vào là `[False, False, True, True, True]`. Do đó `inputs[0]` và `inputs[1]` không có nhánh bước 2! Vòng lặp ở `` tìm đầu vào đầu tiên có `has_dependents == True` để minh họa lỗi rẽ nhánh điều khiển khi tắt `-P` ở `cut_k = 1`, và gặp ngay `idx = 2`.
* Sau đó `_run_mr_for_counterexample` chỉ là công tắc chuyển hướng gọi đúng hàm `check_mr1`, `check_mr3`, hoặc `check_mr4` tùy theo `spec.target_mr`.

---

## Khối 7 : Ghi Lũy Đẳng `data/runs.csv` & Ghi Bảng CSV

### 1. Trích đoạn code gốc ([e1.py:L225–L256](../../../exp/e1.py#L225-L256))


```python
def _rewrite_runs_csv_for_e1(out_path: Path, e1_records: list[RunRecord]) -> None:
    """Idempotently replace all ``exp == 'E1'`` rows in ``out_path`` while preserving other experiments."""
    init_runs_csv(out_path, overwrite=False)
    validate_runs_csv_header(out_path)

    preserved_rows: list[list[str]] = []
    with out_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if tuple(header) != RUNS_CSV_COLUMNS:
            raise ValueError(f"Unexpected header in {out_path}: {header}")
        for row in reader:
            if row and row[0] != "E1":
                preserved_rows.append(row)

    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(RUNS_CSV_COLUMNS)
        writer.writerows(preserved_rows)
        for rec in e1_records:
            writer.writerow(rec.to_row())

    validate_runs_csv_header(out_path)


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)

```
### 2. Giải phẫu Cú pháp Python

* **`newline=""` khi mở file CSV (``, ``, ``):** Đây là quy tắc bắt buộc của thư viện `csv` trong Python! Thư viện `csv` tự xử lý ký tự xuống dòng `\r\n`; nếu không truyền `newline=""`, Python trên một số hệ điều hành sẽ tự chèn thêm dòng trống xen kẽ giữa các hàng dữ liệu.
* **`header = next(reader)` :** Đọc riêng dòng đầu tiên (tiêu đề cột) của file CSV rồi đẩy con trỏ xuống dòng thứ 2, nhờ vậy vòng `for row in reader:` phía sau chỉ duyệt các dòng dữ liệu.
* **`if row and row[0] != "E1":` :** Kiểm tra `row` không phải dòng rỗng (`bool(row)` là `True`) VÀ cột đầu tiên `row[0]` (cột `exp`) khác `"E1"`.

### 3. Ý nghĩa Kỹ thuật (Tính lũy đẳng - Idempotence khi chạy lại `make e1`)

`data/runs.csv` chứa dữ liệu của cả 4 thực nghiệm `E1, E2, E3, E4`. Nếu bạn chạy lại `make e1`, hàm `_rewrite_runs_csv_for_e1` sẽ:
1. Đọc file `data/runs.csv` hiện có, **giữ lại toàn bộ các dòng của E2, E3, E4** vào `preserved_rows`, loại bỏ các dòng `E1` cũ.
2. Mở lại file chế độ `"w"` (ghi mới), ghi lại tiêu đề 17 cột $\to$ ghi `preserved_rows` $\to$ ghi `814` dòng `e1_records` mới.
Nhờ vậy dù bạn chạy `make e1` 1 lần hay 100 lần, file `data/runs.csv` không bao giờ bị nhân đôi dòng E1 và cũng không làm mất dữ liệu E2–E4.

---

## Khối 8 : Hàm `run_e1` — Phần 1 (Đọc Config & Vòng Lặp Chính Bước 1, 3, 4)

### 1. Trích đoạn code gốc ([e1.py:L258–L402](../../../exp/e1.py#L258-L402))


```python
def run_e1(
    config_path: Path,
    runs_out_path: Path,
    tables_dir: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], int]:
    """Execute the complete 5-step E1 benchmark and write outputs."""
    cfg = _load_config(config_path)
    validate_cuts_against_config(cfg)
    base_seed = int(cfg["base_seed"])
    n_inputs = int(cfg["e1_random_inputs_per_workflow"])
    norm_level = str(cfg.get("default_norm_level", "N3"))
    noise_level = str(cfg.get("default_noise_level", "Z0"))

    e1_records: list[RunRecord] = []
    summary_rows: list[dict[str, Any]] = []
    by_cut_rows: list[dict[str, Any]] = []
    cex_rows: list[dict[str, Any]] = []

    for wf_idx, workflow_id in enumerate(WORKFLOWS):
        wf_seed = base_seed + wf_idx * 100
        inputs = generate_inputs(workflow_id, n_inputs, seed=wf_seed)
        cut_class_stats: dict[str, list[tuple[int, int, int]]] = defaultdict(list)

        # Steps 1, 3, and 4: full + ablations (-I, -D, -P, -R) across orthogonal MR1, MR3, MR4, MR5
        for cfg_name in STEP1_AND_3_CONFIGS:
            flags = CONFIG_TO_FLAGS[cfg_name]
            n_cuts = 0
            mr1_viol = 0
            mr3_viol = 0
            mr4_viol = 0
            mr5_viol = 0
            suite_viol = 0

            bk_sizes: list[int] = []
            struct_sizes: list[int] = []
            save_all_sizes: list[int] = []
            struct_ratios: list[float] = []
            buffered_ratios: list[float] = []
            diff_fields_set: set[str] = set()

            for inp_idx, inp in enumerate(inputs):
                cuts = get_valid_cuts(workflow_id, inp)
                for cp in cuts:
                    clock_seed = wf_seed + inp_idx * 10 + cp.cut_k
                    n_cuts += 1

                    cut_any_viol = 0
                    for mr_name, checker in (
                        ("MR1", check_mr1),
                        ("MR3", check_mr3),
                        ("MR4", check_mr4),
                        ("MR5", check_mr5),
                    ):
                        t0 = time.perf_counter()
                        res = checker(
                            workflow_id=workflow_id,
                            input_data=inp,
                            cut_k=cp.cut_k,
                            flags=flags,
                            norm_level=norm_level,
                            clock_seed=clock_seed,
                        )
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0

                        if mr_name == "MR1":
                            mr1_viol += res.killed
                            bk_sizes.append(res.bk_bytes)
                            struct_sizes.append(res.structural_bytes)
                            save_all_sizes.append(res.save_all_bytes)
                            struct_ratios.append(res.bk_bytes / res.structural_bytes)
                            buffered_ratios.append(res.bk_bytes / res.save_all_bytes)
                            if cfg_name == "full":
                                cut_class_stats[cp.cut_class].append(
                                    (res.bk_bytes, res.structural_bytes, res.save_all_bytes)
                                )
                        elif mr_name == "MR3":
                            mr3_viol += res.killed
                        elif mr_name == "MR4":
                            mr4_viol += res.killed
                        elif mr_name == "MR5":
                            mr5_viol += res.killed

                        cut_any_viol = max(cut_any_viol, res.killed)
                        diff_fields_set.update(res.diff_fields)

                        e1_records.append(
                            RunRecord(
                                exp="E1",
                                workflow=workflow_id,
                                mutant_id="",
                                config=cfg_name,
                                strategy="exhaustive",
                                seed=wf_seed,
                                schedule_id=f"e1_{workflow_id}_{cfg_name}_{mr_name.lower()}_in{inp_idx}_k{cp.cut_k}",
                                cut_k=str(cp.cut_k),
                                cut_class=cp.cut_class,
                                n_interrupts=1,
                                killed=res.killed,
                                mr_violated=res.mr_violated,
                                diff_fields=";".join(res.diff_fields),
                                runs_to_kill=1 if res.killed else 0,
                                time_ms=elapsed_ms,
                                norm_level=norm_level,
                                noise_level=noise_level,
                            )
                        )
                    suite_viol += cut_any_viol

            mean_bk = round(sum(bk_sizes) / len(bk_sizes), 2)
            mean_struct = round(sum(struct_sizes) / len(struct_sizes), 2)
            mean_all = round(sum(save_all_sizes) / len(save_all_sizes), 2)
            mean_struct_ratio = round(sum(struct_ratios) / len(struct_ratios), 4)
            mean_buf_ratio = round(sum(buffered_ratios) / len(buffered_ratios), 4)
            expected_fc = FAULT_CLASS_BY_CONFIG[cfg_name]
            observed_fc = _infer_observed_fault_class(
                cfg_name, diff_fields_set, mr1_viol, mr3_viol, mr4_viol, mr5_viol
            )
            note = (
                "Baseline sufficient boundary B_full (0 violations on MR1, MR3, MR4, MR5)"
                if cfg_name == "full"
                else f"Ablating {cfg_name.lstrip('-')} triggers {observed_fc}"
            )
            summary_rows.append(
                {
                    "workflow": workflow_id,
                    "config": cfg_name,
                    "n_cuts": n_cuts,
                    "mr1_violations": mr1_viol,
                    "mr3_violations": mr3_viol,
                    "mr4_violations": mr4_viol,
                    "mr5_violations": mr5_viol,
                    "total_suite_violations": suite_viol,
                    "suite_violation_rate": round(suite_viol / n_cuts, 4),
                    "expected_fault_class": expected_fc,
                    "observed_fault_class": observed_fc,
                    "diff_fields_observed": ";".join(sorted(diff_fields_set)),
                    "mean_bk_bytes": mean_bk,
                    "mean_structural_bytes": mean_struct,
                    "mean_structural_ratio": mean_struct_ratio,
                    "mean_save_all_bytes": mean_all,
                    "mean_buffered_ratio": mean_buf_ratio,
                    "note": note,
                }
            )

```
### 2. Giải phẫu Cú pháp Python

* **`for wf_idx, workflow_id in enumerate(WORKFLOWS):` :** Vòng 1: `wf_idx = 0, workflow_id = "A"` $\to$ `wf_seed = 20261207 + 0*100 = 20261207`. Vòng 2: `wf_idx = 1, workflow_id = "B"` $\to$ `wf_seed = 20261207 + 1*100 = 20261307`.
* **4 vòng lặp lồng nhau (`` $\to$ `` $\to$ `` $\to$ `` $\to$ ``):**
  1. Workflow (`A`, `B`)
  2. Config (`full, -I, -D, -P, -R` — 5 cấu hình)
  3. Input (`0..4` — 5 đầu vào) & CutPoint (`cp` — 4 hoặc 5 điểm cắt ở A, 3 điểm cắt ở B)
  4. Quan hệ MR (`MR1, MR3, MR4, MR5` — 4 hàm được đặt vào biến `checker`!)
* **Hàm được truyền như dữ liệu (First-class functions, ``):** Trong Python, tên hàm `check_mr1` (không có dấu ``) là một đối tượng có thể đặt vào tuple `("MR1", check_mr1)`. Đến dòng ``, viết `checker(...)` chính là gọi `check_mr1(...)`, rồi vòng sau gọi `check_mr3(...)`, v.v.
* **`time.perf_counter` (``, ``):** Đồng hồ đo hiệu năng chính xác cao (tính bằng giây, nhân `1000.0` ra mili-giây `elapsed_ms`). *Lưu ý quan trọng:* Đây chỉ để ghi nhận thời gian đo tốc độ chạy CPU cho cột `time_ms` trong `runs.csv`, hoàn toàn không đưa vào logic của SUT nên không ảnh hưởng tính tất định!
* **`cut_any_viol = max(cut_any_viol, res.killed)`  & `suite_viol += cut_any_viol` :** Vì `res.killed` chỉ nhận `0` hoặc `1`, phép `max(...)` hoạt động như phép **OR logic**: tại 1 điểm cắt, chỉ cần ít nhất 1 trong 4 MR phát hiện lỗi thì `cut_any_viol = 1` (tính là 1 điểm cắt bị bắt bởi cả bộ suite, không cộng trùng 4 lần!).

### 3. Ý nghĩa Kỹ thuật & Hai Bẫy Tư Duy Quan Trọng

1. **Tại sao chỉ thu thập kích thước byte khi `mr_name == "MR1"` ?**
   Vì ở cùng `(workflow, config, inp, cp)`, `snap = sut_pre.save(cut_k, flags)` có kích thước giống hệt nhau ở `MR1, MR3, MR4, MR5`. Chỉ đo 1 lần ở `MR1` để tránh tính trùng 4 lần vào trung bình `mean_bk_bytes`.
2. **Toán học "Trung bình của tỉ số" vs. "Tỉ số của trung bình" (``, ``):**
   * Code lưu từng tỉ số ở mỗi điểm cắt vào `struct_ratios.append(res.bk_bytes / res.structural_bytes)`, rồi lấy trung bình cộng:
     $$\text{mean\_structural\_ratio} = \frac{1}{N}\sum_{i=1}^{N}\frac{|B_{k,i}|}{|\text{Struct}_{k,i}|}$$
   * Đó là lý do trong [`tables/e1.csv`](../../../tables/e1.csv) dòng `A, full`, `mean_structural_ratio = 0.3971`, chứ **không phải** `514.61 / 1354.26 = 0.3800`! (Xem thêm phân tích ở Chương 06).

---

## Khối 9 : Thống Kê Kích Thước Snapshot Theo Từng Lớp Điểm Cắt

### 1. Trích đoạn code gốc ([e1.py:L403–L424](../../../exp/e1.py#L403-L424))


```python
        # Per-cut-class breakdown for B_full (Step 4 transparency)
        ordered_classes = ("start", "middle", "pre-effect", "post-commit")
        for cut_cls in ordered_classes:
            entries = cut_class_stats.get(cut_cls, [])
            if not entries:
                continue
            bks = [e[0] for e in entries]
            structs = [e[1] for e in entries]
            alls = [e[2] for e in entries]
            by_cut_rows.append(
                {
                    "workflow": workflow_id,
                    "cut_class": cut_cls,
                    "n_cuts": len(entries),
                    "mean_bk_bytes": round(sum(bks) / len(bks), 2),
                    "mean_structural_bytes": round(sum(structs) / len(structs), 2),
                    "mean_structural_ratio": round(sum(b / s for b, s in zip(bks, structs)) / len(entries), 4),
                    "mean_save_all_bytes": round(sum(alls) / len(alls), 2),
                    "mean_buffered_ratio": round(sum(b / a for b, a in zip(bks, alls)) / len(entries), 4),
                }
            )

```
### 2. Giải phẫu Cú pháp Python

* `if not entries: continue`: Bỏ qua lớp cắt không có dữ liệu. Ở Workflow B chỉ có 3 lớp `("start", "pre-effect", "post-commit")` nên khi `cut_cls == "middle"`, `entries` là `[]` (`not []` là `True`), vòng lặp nhảy qua luôn.
* `bks = [e[0] for e in entries]`: Tách riêng danh sách các `bk_bytes` từ danh sách tuple 3 phần tử `(bk, struct, all)`.
* `zip(bks, structs)`: Ghép cặp từng phần tử tương ứng để tính trung bình của các tỉ số `b / s`.

### 3. Ý nghĩa Kỹ thuật

Tạo ra [`tables/e1_snapshot_by_cut.csv`](../../../tables/e1_snapshot_by_cut.csv) (4 dòng cho A + 3 dòng cho B = 7 dòng), chứng minh minh bạch rằng càng về cuối quy trình (`start` $\to$ `post-commit`), nhật ký sự kiện và bộ đệm tệp/kho phình to nhanh khiến $B_k$ chỉ còn chiếm `30.78%` (*Structural*) / `16.50%` (*Buffered*) ở A.

---

## Khối 10 : Bước 2 — Kiểm Chứng Bổ Đề Lũy Đẳng (`check_idempotence`)

### 1. Trích đoạn code gốc ([e1.py:L425–L499](../../../exp/e1.py#L425-L499))


```python
        # Step 2: Idempotence lemma (Restore o Save repeated twice)
        idem_cuts = 0
        idem_viol = 0
        idem_bk_sizes: list[int] = []
        idem_struct_sizes: list[int] = []
        idem_all_sizes: list[int] = []
        idem_struct_ratios: list[float] = []
        idem_buf_ratios: list[float] = []
        idem_diffs: set[str] = set()
        for inp_idx, inp in enumerate(inputs):
            for cp in get_valid_cuts(workflow_id, inp):
                clock_seed = wf_seed + inp_idx * 10 + cp.cut_k
                t0 = time.perf_counter()
                res = check_idempotence(
                    workflow_id=workflow_id,
                    input_data=inp,
                    cut_k=cp.cut_k,
                    norm_level=norm_level,
                    clock_seed=clock_seed,
                )
                elapsed_ms = (time.perf_counter() - t0) * 1000.0

                idem_cuts += 1
                idem_viol += res.killed
                idem_bk_sizes.append(res.bk_bytes)
                idem_struct_sizes.append(res.structural_bytes)
                idem_all_sizes.append(res.save_all_bytes)
                idem_struct_ratios.append(res.bk_bytes / res.structural_bytes)
                idem_buf_ratios.append(res.bk_bytes / res.save_all_bytes)
                idem_diffs.update(res.diff_fields)

                e1_records.append(
                    RunRecord(
                        exp="E1",
                        workflow=workflow_id,
                        mutant_id="",
                        config="idempotence",
                        strategy="exhaustive",
                        seed=wf_seed,
                        schedule_id=f"e1_{workflow_id}_idempotence_in{inp_idx}_k{cp.cut_k}",
                        cut_k=str(cp.cut_k),
                        cut_class=cp.cut_class,
                        n_interrupts=2,
                        killed=res.killed,
                        mr_violated=res.mr_violated,
                        diff_fields=";".join(res.diff_fields),
                        runs_to_kill=1 if res.killed else 0,
                        time_ms=elapsed_ms,
                        norm_level=norm_level,
                        noise_level=noise_level,
                    )
                )

        summary_rows.append(
            {
                "workflow": workflow_id,
                "config": "idempotence",
                "n_cuts": idem_cuts,
                "mr1_violations": idem_viol,
                "mr3_violations": 0,
                "mr4_violations": 0,
                "mr5_violations": 0,
                "total_suite_violations": idem_viol,
                "suite_violation_rate": round(idem_viol / idem_cuts, 4),
                "expected_fault_class": "none",
                "observed_fault_class": "none" if idem_viol == 0 else "idempotence_violation",
                "diff_fields_observed": ";".join(sorted(idem_diffs)),
                "mean_bk_bytes": round(sum(idem_bk_sizes) / len(idem_bk_sizes), 2),
                "mean_structural_bytes": round(sum(idem_struct_sizes) / len(idem_struct_sizes), 2),
                "mean_structural_ratio": round(sum(idem_struct_ratios) / len(idem_struct_ratios), 4),
                "mean_save_all_bytes": round(sum(idem_all_sizes) / len(idem_all_sizes), 2),
                "mean_buffered_ratio": round(sum(idem_buf_ratios) / len(idem_buf_ratios), 4),
                "note": "Restore o Save repeated twice preserves (I,D,P,R) and Obs (MR2 prerequisite)",
            }
        )
```
### 2. Giải phẫu Cú pháp Python

* Cấu trúc giống vòng lặp chính nhưng không nhân 4 MR mà chỉ gọi `check_idempotence(...)` 1 lần trên mỗi điểm cắt (`23` lần ở A + `15` lần ở B = `38` bản ghi `RunRecord`).
* Chú ý trường `n_interrupts=2`  vì phép toán `Save -> Restore -> Save -> Restore` thực hiện **2 lần ngắt** liên tiếp tại cùng `cut_k`.

### 3. Ý nghĩa Kỹ thuật

Chứng minh rằng khôi phục xong rồi lưu tiếp ngay lập tức thì snapshot `s2` không bị trôi lệch so với `s1` (`Norm(s1) == Norm(s2)`), tạo cơ sở toán học để các thực nghiệm `E2–E4` được phép dùng `MR2` (ngắt nhiều lần liên tiếp). Trong `tables/e1.csv`, cột `mr1_violations` được mượn tạm để ghi nhận `idem_viol` (`0`), còn `mr3_violations = mr4_violations = mr5_violations = 0`.

---

## Khối 11 : Bước 5 — 8 Phản Ví Dụ Tối Thiểu & Ghi Toàn Bộ Đầu Ra CSV

### 1. Trích đoạn code gốc ([e1.py:L501–L599](../../../exp/e1.py#L501-L599))


```python
        # Step 5: 4 Minimal Counterexamples per workflow
        for spec in _COUNTEREXAMPLE_SPECS:
            prop_label = spec.prop_by_workflow[workflow_id]
            inp_idx, inp, cut_k, cut_class = _select_counterexample_case(workflow_id, inputs, prop_label)
            clock_seed = wf_seed + inp_idx * 10 + cut_k

            t0_full = time.perf_counter()
            res_full = _run_mr_for_counterexample(
                spec.target_mr, workflow_id, inp, cut_k, CONFIG_TO_FLAGS["full"], norm_level, clock_seed
            )
            ms_full = (time.perf_counter() - t0_full) * 1000.0

            t0_abl = time.perf_counter()
            res_abl = _run_mr_for_counterexample(
                spec.target_mr, workflow_id, inp, cut_k, CONFIG_TO_FLAGS[spec.ablation], norm_level, clock_seed
            )
            ms_abl = (time.perf_counter() - t0_abl) * 1000.0

            prop_slug = prop_label.lower().replace(" ", "_")
            e1_records.append(
                RunRecord(
                    exp="E1",
                    workflow=workflow_id,
                    mutant_id="",
                    config=f"cex_{prop_slug}_full",
                    strategy="exhaustive",
                    seed=wf_seed,
                    schedule_id=f"e1_{workflow_id}_cex_{prop_slug}_full_in{inp_idx}_k{cut_k}",
                    cut_k=str(cut_k),
                    cut_class=cut_class,
                    n_interrupts=1,
                    killed=res_full.killed,
                    mr_violated=res_full.mr_violated,
                    diff_fields=";".join(res_full.diff_fields),
                    runs_to_kill=1 if res_full.killed else 0,
                    time_ms=ms_full,
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )
            e1_records.append(
                RunRecord(
                    exp="E1",
                    workflow=workflow_id,
                    mutant_id="",
                    config=f"cex_{prop_slug}_{spec.ablation}",
                    strategy="exhaustive",
                    seed=wf_seed,
                    schedule_id=f"e1_{workflow_id}_cex_{prop_slug}_abl_in{inp_idx}_k{cut_k}",
                    cut_k=str(cut_k),
                    cut_class=cut_class,
                    n_interrupts=1,
                    killed=res_abl.killed,
                    mr_violated=res_abl.mr_violated,
                    diff_fields=";".join(res_abl.diff_fields),
                    runs_to_kill=1 if res_abl.killed else 0,
                    time_ms=ms_abl,
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )

            cex_rows.append(
                {
                    "property": prop_label,
                    "workflow": workflow_id,
                    "input_idx": inp_idx,
                    "cut_k": cut_k,
                    "cut_class": cut_class,
                    "ablation": spec.ablation,
                    "target_mr": spec.target_mr,
                    "full_violated": res_full.killed,
                    "ablated_violated": res_abl.killed,
                    "diff_fields": ";".join(res_abl.diff_fields),
                    "explanation": spec.explanation_by_workflow[workflow_id],
                }
            )

    _rewrite_runs_csv_for_e1(runs_out_path, e1_records)

    _write_csv(
        tables_dir / "e1.csv",
        E1_TABLE_COLUMNS,
        [[row[col] for col in E1_TABLE_COLUMNS] for row in summary_rows],
    )
    _write_csv(
        tables_dir / "e1_snapshot_by_cut.csv",
        E1_BY_CUT_COLUMNS,
        [[row[col] for col in E1_BY_CUT_COLUMNS] for row in by_cut_rows],
    )
    _write_csv(
        tables_dir / "e1_counterexamples.csv",
        E1_CEX_COLUMNS,
        [[row[col] for col in E1_CEX_COLUMNS] for row in cex_rows],
    )

    _assert_e1_acceptance(summary_rows, cex_rows)
    return summary_rows, by_cut_rows, cex_rows, len(e1_records)

```
### 2. Giải phẫu Cú pháp Python

* `prop_slug = prop_label.lower.replace(" ", "_")` : Đổi `"Data Dependence"` $\to$ `"data_dependence"` để tạo tên cột `config` và `schedule_id` sạch sẽ không chứa dấu cách.
* `[[row[col] for col in E1_TABLE_COLUMNS] for row in summary_rows]` : Chuyển danh sách từ điển `summary_rows` thành ma trận giá trị khớp đúng thứ tự cột `E1_TABLE_COLUMNS`.

### 3. Ý nghĩa Kỹ thuật

Mỗi trong số 4 thuộc tính $\times$ 2 workflow tạo ra 1 cặp chạy đối chứng:
* 1 lượt chạy với `CONFIG_TO_FLAGS["full"]` (`res_full.killed` phải bằng `0`).
* 1 lượt chạy trên cùng `input` và `cut_k` đó nhưng với `CONFIG_TO_FLAGS[spec.ablation]` (`res_abl.killed` phải bằng `1`).
Tổng cộng tạo `4 * 2 * 2 = 16` bản ghi vào `data/runs.csv` và `8` dòng đối chiếu vào `tables/e1_counterexamples.csv`.

---

## Khối 12 : Cổng Kiểm Định Nghiệm Thu Tự Động (`_assert_e1_acceptance`)

### 1. Trích đoạn code gốc ([e1.py:L601–L645](../../../exp/e1.py#L601-L645))


```python
def _assert_e1_acceptance(
    summary_rows: list[dict[str, Any]],
    cex_rows: list[dict[str, Any]],
) -> None:
    """Enforce strict E1 completion and MR-orthogonality criteria."""
    for wf in WORKFLOWS:
        full_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "full")
        idem_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "idempotence")
        if full_row["total_suite_violations"] != 0:
            raise AssertionError(f"E1 failed: B_full had violations on workflow {wf}: {full_row}")
        if idem_row["total_suite_violations"] != 0:
            raise AssertionError(f"E1 failed: idempotence had violations on workflow {wf}: {idem_row}")
        if not (0.0 < full_row["mean_structural_ratio"] < 1.0):
            raise AssertionError(f"Invalid structural ratio for {wf}: {full_row['mean_structural_ratio']}")
        if not (0.0 < full_row["mean_buffered_ratio"] <= full_row["mean_structural_ratio"]):
            raise AssertionError(f"Invalid buffered ratio for {wf}: {full_row['mean_buffered_ratio']}")

        if full_row["mr5_violations"] != 0:
            raise AssertionError(f"E1 failed: B_full had MR5 violations on workflow {wf}: {full_row}")

        i_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-I")
        d_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-D")
        p_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-P")
        r_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-R")

        if i_row["mr1_violations"] != 0 or i_row["mr5_violations"] != 0 or i_row["mr3_violations"] != i_row["n_cuts"]:
            raise AssertionError(f"E1 orthogonality failed for -I on {wf}: {i_row}")
        if "cross_user_restore_allowed" not in i_row["diff_fields_observed"]:
            raise AssertionError(f"E1 -I missing cross_user_restore_allowed on {wf}: {i_row}")

        if d_row["mr1_violations"] <= 0:
            raise AssertionError(f"E1 failed: -D produced 0 MR1 violations on {wf}")
        if p_row["mr1_violations"] <= 0:
            raise AssertionError(f"E1 failed: -P produced 0 MR1 violations on {wf}")

        if r_row["mr1_violations"] != 0 or r_row["mr3_violations"] != 0 or r_row["mr5_violations"] != 0 or r_row["mr4_violations"] != 5:
            raise AssertionError(f"E1 orthogonality failed for -R on {wf}: {r_row}")

    for cex in cex_rows:
        if cex["full_violated"] != 0 or cex["ablated_violated"] != 1:
            raise AssertionError(
                f"E1 counterexample failed for {cex['property']} ({cex['workflow']}): "
                f"full={cex['full_violated']}, ablated={cex['ablated_violated']}"
            )

```
### 2. Giải phẫu Cú pháp Python

* `next(r for r in summary_rows if ...)`: Tìm đúng 1 dòng dict thỏa điều kiện `(workflow, config)`.
* Chuỗi so sánh kép trong Python (``, ``): `0.0 < x <= y` là cú pháp hợp lệ trực tiếp trong Python (tương đương `0.0 < x and x <= y`).
* `"cross_user_restore_allowed" not in i_row["diff_fields_observed"]` : Kiểm tra chuỗi con có nằm trong chuỗi `diff_fields_observed` hay không.

### 3. Ý nghĩa Kỹ thuật

Đây là **hàng rào chất lượng tự động (self-assertion)** ngay cuối mỗi lần chạy E1:
1. `full` và `idempotence` bắt buộc có **0 vi phạm**.
2. `0 < buffered_ratio <= structural_ratio < 1.0`: Bắt buộc $B_k$ phải nhỏ hơn `save_all_structural`, và `save_all_structural` phải nhỏ hơn hoặc bằng `save_all` (có bộ đệm).
3. Tính trực giao của `-I`: `MR1 == 0`, `MR5 == 0`, và `MR3 == n_cuts` (`23/23` ở A, `15/15` ở B) với lỗi `cross_user_restore_allowed`.
4. Tính trực giao của `-R`: `MR1 == MR3 == MR5 == 0`, và `MR4 == 5` (bắt đúng `5` điểm cắt `post-commit` của `5` đầu vào trên cả A và B!).
5. Cả 8 phản ví dụ đều thỏa `full_violated == 0` và `ablated_violated == 1`.

---

## Khối 13 : In Bảng Ra Terminal (`_print_summary`) & Điểm Vào CLI (`main`)

### 1. Trích đoạn code gốc ([e1.py:L647–L716](../../../exp/e1.py#L647-L716))


```python
def _print_summary(
    summary_rows: list[dict[str, Any]],
    by_cut_rows: list[dict[str, Any]],
    cex_rows: list[dict[str, Any]],
    n_records: int,
    runs_out_path: Path,
    tables_dir: Path,
) -> None:
    print(f"[E1] Completed {n_records} run records -> {runs_out_path}")
    print(f"[E1] Summary table -> {tables_dir / 'e1.csv'}")
    print("-" * 129)
    print(
        f"{'WF':<3} {'Config':<12} {'Cuts':>4} {'MR1':>4} {'MR3':>4} {'MR4':>4} {'MR5':>4} {'Suite':>6} "
        f"{'Observed Class':<18} {'Bk(B)':>7} {'Struct(B)':>9} {'RatioS':>7} {'Buf(B)':>8} {'RatioB':>7}"
    )
    print("-" * 129)
    for row in summary_rows:
        print(
            f"{row['workflow']:<3} {row['config']:<12} {row['n_cuts']:>4} "
            f"{row['mr1_violations']:>4} {row['mr3_violations']:>4} {row['mr4_violations']:>4} "
            f"{row['mr5_violations']:>4} "
            f"{row['total_suite_violations']:>6} {row['observed_fault_class']:<18} "
            f"{row['mean_bk_bytes']:>7.1f} {row['mean_structural_bytes']:>9.1f} {row['mean_structural_ratio']:>7.4f} "
            f"{row['mean_save_all_bytes']:>8.1f} {row['mean_buffered_ratio']:>7.4f}"
        )
    print("-" * 129)
    print(f"[E1] B_full Snapshot Ratios by Cut Class -> {tables_dir / 'e1_snapshot_by_cut.csv'}")
    for r in by_cut_rows:
        print(
            f"  - WF={r['workflow']} class={r['cut_class']:<11} n={r['n_cuts']:>2} | "
            f"Bk={r['mean_bk_bytes']:>6.1f}B | Struct={r['mean_structural_bytes']:>6.1f}B ({r['mean_structural_ratio']:.4f}) | "
            f"Buf={r['mean_save_all_bytes']:>7.1f}B ({r['mean_buffered_ratio']:.4f})"
        )
    print(f"[E1] Minimal Counterexamples ({len(cex_rows)} checks) -> {tables_dir / 'e1_counterexamples.csv'}")
    for cex in cex_rows:
        print(
            f"  - {cex['property']:<18} | WF={cex['workflow']} cut={cex['cut_k']} ({cex['cut_class']}) "
            f"| {cex['ablation']} caught by {cex['target_mr']} "
            f"[full={cex['full_violated']}, abl={cex['ablated_violated']}] diffs={cex['diff_fields']}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment E1 (RQ1: Boundary-state sufficiency).")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/default.yaml"),
        help="Path to experiment YAML configuration.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/runs.csv"),
        help="Path to output runs.csv file.",
    )
    parser.add_argument(
        "--tables-dir",
        type=Path,
        default=Path("tables"),
        help="Directory for E1 summary CSV tables.",
    )
    args = parser.parse_args()

    summary_rows, by_cut_rows, cex_rows, n_records = run_e1(args.config, args.out, args.tables_dir)
    _print_summary(summary_rows, by_cut_rows, cex_rows, n_records, args.out, args.tables_dir)


if __name__ == "__main__":
    main()
```
### 2. Giải phẫu Cú pháp Python

* **`_print_summary`:** Dùng các bộ định dạng căn cột `<` (trái), `>` (phải), `.1f` (1 số lẻ), `.4f` (4 số lẻ) để vẽ bảng ngay trên terminal. Dấu `"-"` * `129` in đường gạch ngang dài 129 ký tự.
* **`argparse.ArgumentParser`:** Tự động phân tích các cờ truyền từ `Makefile`:
  * `--config configs/freeze.yaml` $\to$ ép kiểu thành đối tượng `Path` lưu vào `args.config`. (Chú ý mặc định là `configs/default.yaml`, nhưng `Makefile` luôn truyền đè `configs/freeze.yaml`!)
  * `--out data/runs.csv` $\to$ lưu vào `args.out`.
  * `--tables-dir` $\to$ không truyền từ `Makefile` nên dùng mặc định `Path("tables")`.
* **`if __name__ == "__main__": main`:** Điểm khởi chạy khi gõ `python -m exp.e1 ...`.
