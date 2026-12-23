# Chương 01: Giải Phẫu Toàn Bộ `exp/e2.py` Từ Dòng 1 Đến Dòng 710

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.

---

## Tổng quan cấu trúc 710 dòng của `exp/e2.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L192](../../../exp/e2.py#L1-L192) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L193–L200](../../../exp/e2.py#L193-L200) | `_load_config` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L203–L208](../../../exp/e2.py#L203-L208) | `_write_csv` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L211–L236](../../../exp/e2.py#L211-L236) | `_outcome_to_record` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L239–L660](../../../exp/e2.py#L239-L660) | `run_e2` | Năm cấu hình chính, ablation, chi phí và thống kê ghép cặp. |
| [L663–L694](../../../exp/e2.py#L663-L694) | `_print_summary` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L697–L706](../../../exp/e2.py#L697-L706) | `main` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |


---

## Khối 1 : Khai báo Docstring và Thư viện Import

### 1. Trích đoạn code gốc ([e2.py:L1–L28](../../../exp/e2.py#L1-L28))


```python
"""Experiment E2 (RQ2): Fault detection comparison (MR1-MR5 vs B1, B2, B4), MR ablation, and field localization."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import statistics
from typing import Any

import yaml

from base.baselines import EvalOutcome, evaluate_config_on_target
from exp.plots import plot_e2_kill_by_class
from exp.schema import RunRecord, rewrite_runs_csv_for_exp
from exp.stats import (
    exact_mcnemar_test,
    holm_step_down,
    paired_diff_bootstrap_ci,
    paired_proportion_diff_ci,
    vargha_delaney_a12,
    wilcoxon_paired,
)
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from mut.filter import screen_all_mutants
from mut.registry import FAULT_CLASSES, MutantSpec

```

E2 hiện so MR với B1, B2, B4 và B5 trên 34 mutant được xác nhận độc lập. Kill rate dùng Exact McNemar và Holm. Chỉ số `runs_to_kill_penalized` gán điểm phạt chung 301 cho ca chưa phát hiện, không phải số lượt thực tế B1 đã chạy. Bảng chi phí dùng `mean_rtk_penalized` và tách số lượt, quỹ đạo, bước, Save, Restore, thời gian. Kết quả lần lượt là 34, 0, 15, 18 và 21 trên mẫu số 34.

## Khối 2 : Các Hằng Số Cấu Hình & 4 Schema Bảng CSV Đầu Tiên

### 1. Trích đoạn code gốc ([e2.py:L29–L125](../../../exp/e2.py#L29-L125))


```python
PRIMARY_CONFIGS: tuple[str, ...] = ("MR", "B1", "B2", "B4", "B5")
ABLATION_CONFIGS: tuple[str, ...] = ("MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5")
ABLATION_DROPPED_MAP: dict[str, str] = {
    "MR": "none",
    "MR_no_MR2": "MR2",
    "MR_no_MR3": "MR3",
    "MR_no_MR4": "MR4",
    "MR_no_MR5": "MR5",
    "B4": "MR2;MR3;MR4;MR5",
}

E2_OVERALL_COLUMNS: tuple[str, ...] = (
    "config",
    "n_mutants",
    "killed",
    "kill_rate",
    "kill_rate_pct",
    "golden_false_alarms",
    "mean_runs_to_kill_killed",
    "median_runs_to_kill_killed",
    "total_runs_executed",
)

E2_BY_CLASS_COLUMNS: tuple[str, ...] = (
    "fault_class",
    "n_mutants",
    "mr_killed",
    "mr_kill_rate",
    "b1_killed",
    "b1_kill_rate",
    "b2_killed",
    "b2_kill_rate",
    "b4_killed",
    "b4_kill_rate",
    "b5_killed",
    "b5_kill_rate",
)

E2_MATRIX_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "MR_killed",
    "MR_runs_to_kill",
    "MR_violated",
    "MR_cut_k",
    "MR_cut_class",
    "MR_diff_fields",
    "B1_killed",
    "B1_runs_to_kill",
    "B2_killed",
    "B2_runs_to_kill",
    "B4_killed",
    "B4_runs_to_kill",
    "B5_killed",
    "B5_runs_to_kill",
    "uniquely_killed_by",
)

E2_COST_COLUMNS: tuple[str, ...] = (
    "config",
    "n_mutants",
    "killed",
    "kill_rate_pct",
    "golden_false_alarms",
    "total_test_checks",
    "total_workflow_executions",
    "total_executed_steps",
    "total_save_ops",
    "total_restore_ops",
    "total_save_restore_ops",
    "total_elapsed_ms",
    "mean_elapsed_ms_per_mutant",
    "mean_rtk_killed",
    "median_rtk_killed",
    "mean_rtk_penalized",
    "mean_wf_execs_per_check",
    "mean_steps_per_check",
    "mean_save_restore_per_check",
)

E2_LOCALIZATION_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "mr_violated",
    "cut_k",
    "cut_class",
    "runs_to_kill",
    "n_diff_fields",
    "diff_fields",
    "expected_domain",
    "domain_localized",
)

```
## Khối 3 : Bản Đồ Định Vị Miền Lỗi Kỳ Vọng (`_EXPECTED_LOCALIZATION_SPEC`) & 2 Schema Bảng CSV Cuối

### 1. Trích đoạn code gốc ([e2.py:L126–L191](../../../exp/e2.py#L126-L191))


```python
_EXPECTED_LOCALIZATION_SPEC: dict[str, tuple[str, tuple[str, ...]]] = {
    "data_loss": (
        "data_fields",
        ("personal_info.", "dependents", "file_hash", "attachment_name", "items", "total_amount", "customer_balance", "inventory_stock"),
    ),
    "identity": (
        "identity_or_op_receipt",
        ("owner", "cross_user_restore_allowed", "alt_device_restore_rejected", "submission_ids", "submitted_count", "ledger_count", "ledger_entry_ids", "order_id"),
    ),
    "step_offset": (
        "step_progress",
        ("current_step", "unordered_tags", "declared", "confirmed", "final_record", "final_order", "submitted_count", "ledger_count"),
    ),
    "multiplicity": (
        "effect_multiplicity",
        ("submission_ids", "submitted_count", "ledger_count", "ledger_entry_ids", "order_id", "customer_balance", "inventory_stock", "items", "total_amount"),
    ),
    "dependency_connectivity": (
        "entity_links_or_ledger",
        ("inventory_stock", "items", "personal_info.email", "file_hash", "dependents", "ledger_count", "ledger_entry_ids", "order_id"),
    ),
    "control_dependence": (
        "branch_control",
        ("dependents", "personal_info.has_dependents", "unordered_tags"),
    ),
    "schema_expiry_atomicity": (
        "schema_expiry_draft",
        ("personal_info.", "inventory_stock", "items", "owner", "attachment_name", "file_hash"),
    ),
    "pattern_based": (
        "workflow_specific",
        ("declared", "dependents", "submission_ids", "submitted_count", "inventory_stock", "items", "file_hash", "customer_balance", "ledger_count", "ledger_entry_ids", "order_id", "confirmed"),
    ),
}

E2_ABLATION_COLUMNS: tuple[str, ...] = (
    "config",
    "dropped_mr",
    "n_mutants",
    "killed",
    "kill_rate",
    "mutants_lost_vs_mr",
    "lost_mutant_ids",
)

E2_STATS_COLUMNS: tuple[str, ...] = (
    "comparison",
    "metric",
    "test_method",
    "n_mutants",
    "mr_mean",
    "baseline_mean",
    "diff_mean",
    "ci_low",
    "ci_high",
    "mcnemar_b",
    "mcnemar_c",
    "wilcoxon_stat",
    "p_value",
    "p_value_holm",
    "a12",
    "threshold_a12",
    "meets_a12_threshold",
    "significant_005",
)

```
## Khối 4 : Ba Hàm Phụ Trợ (`_load_config`, `_write_csv`, `_outcome_to_record`)

### 1. Trích đoạn code gốc ([e2.py:L193–L237](../../../exp/e2.py#L193-L237))


```python
def _load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML structure in {config_path}")
    return data


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)


def _outcome_to_record(
    outcome: EvalOutcome,
    mutant_id: str,
    seed: int,
    norm_level: str,
    noise_level: str,
) -> RunRecord:
    return RunRecord(
        exp="E2",
        workflow=outcome.workflow_id,
        mutant_id=mutant_id,
        config=outcome.config,
        strategy=outcome.strategy,
        seed=seed,
        schedule_id=outcome.schedule_id,
        cut_k=outcome.cut_k,
        cut_class=outcome.cut_class,
        n_interrupts=outcome.n_interrupts,
        killed=outcome.killed,
        mr_violated=outcome.mr_violated,
        diff_fields=";".join(outcome.diff_fields),
        runs_to_kill=outcome.runs_to_kill,
        time_ms=outcome.elapsed_ms,
        norm_level=norm_level,
        noise_level=noise_level,
    )

```
### 2. Giải phẫu Cú pháp Python

* `_load_config` và `_write_csv` giữ nguyên mẫu thiết kế chuẩn từ `e1.py`: kiểm tra tồn tại file, dùng `yaml.safe_load`, tự tạo thư mục cha `mkdir(parents=True, exist_ok=True)`, và mở CSV với `newline=""`.
* **`_outcome_to_record(...)` :** Hàm chuyển đổi kiểu dữ liệu (*Adapter function*) từ đối tượng `EvalOutcome` trong bộ nhớ của `base/baselines.py` sang đối tượng `RunRecord` chuẩn 17 cột của `exp/schema.py`.
  * Lưu ý dòng `diff_fields=";".join(outcome.diff_fields)` : Trong RAM, `outcome.diff_fields` là `list[str]` để dễ duyệt từng phần tử; khi đóng gói xuống CSV, nó được nối bằng dấu chấm phẩy `";"` để không xung đột với dấu phẩy `","` ngăn cách cột của định dạng CSV!

### 3. Ý nghĩa Kỹ thuật & Liên kết File

Hàm `_outcome_to_record` được gọi ở đúng 2 nơi trong `run_e2`:
1. Khi chạy kiểm tra Golden SUT (`mutant_id=""` — 8 dòng đầu của E2 trong `data/runs.csv`).
2. Khi chạy ma trận `34` mutant $\times$ `9` cấu hình (`mutant_id=spec.mutant_id` — 306 dòng tiếp theo của E2 trong `data/runs.csv`).
Tổng cộng tạo thành đúng **`10 + 306 = 316` dòng `exp == "E2"`** trong [`data/runs.csv`](../../../data/runs.csv).

---

## Khối 5 : `run_e2` — Phần 1: Đọc Cấu Hình, Sinh Đầu Vào Đánh Giá & Kiểm Định 0 Báo Động Giả Trên Golden SUT

### 1. Trích đoạn code gốc ([e2.py:L239–L291](../../../exp/e2.py#L239-L291))


```python
def run_e2(
    config_path: Path,
    runs_out_path: Path,
    tables_dir: Path,
    figs_dir: Path,
) -> dict[str, Any]:
    """Execute Experiment E2 (RQ2) and write CSV tables, figures, and runs.csv rows."""
    cfg = _load_config(config_path)
    validate_cuts_against_config(cfg)

    base_seed = int(cfg["base_seed"])
    budget = int(cfg.get("e2_max_runs_per_mutant", 300))
    norm_level = str(cfg.get("default_norm_level", "N3"))
    noise_level = str(cfg.get("default_noise_level", "Z0"))
    a12_threshold = float(cfg.get("statistics", {}).get("a12_threshold", 0.64))

    n_screen_inputs = int(cfg.get("e2_screening_inputs", 50))
    n_eval_inputs = int(cfg.get("e2_eval_inputs", 50))
    wf_seeds = {"A": base_seed + 2100, "B": base_seed + 2200}
    inputs_by_wf = {
        "A": generate_inputs("A", n_eval_inputs, seed=wf_seeds["A"]),
        "B": generate_inputs("B", n_eval_inputs, seed=wf_seeds["B"]),
    }

    e2_records: list[RunRecord] = []

    # Step 1: Verify 0 false alarms on golden A & B across MR, B1, B2, B4
    golden_false_alarms: dict[str, int] = {c: 0 for c in PRIMARY_CONFIGS}
    for wf in ("A", "B"):
        for cfg_name in PRIMARY_CONFIGS:
            out = evaluate_config_on_target(
                config_name=cfg_name,
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=wf_seeds[wf],
                norm_level=norm_level,
            )
            golden_false_alarms[cfg_name] += out.killed
            e2_records.append(
                _outcome_to_record(
                    outcome=out,
                    mutant_id="",
                    seed=wf_seeds[wf],
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )
            if out.killed != 0:
                raise AssertionError(
                    f"Golden SUT false alarm in E2 for workflow={wf}, config={cfg_name}: {out}"
                )

```
### 2. Giải phẫu Cú pháp Python

* **Truy cập từ điển lồng nhau an toàn `cfg.get("statistics", {}).get("a12_threshold", 0.64)` :** Nếu khóa `"statistics"` vắng mặt thì `.get("statistics", {})` trả về từ điển rỗng `{}` thay vì `None`, giúp lời gọi `.get("a12_threshold", 0.64)` nối tiếp không bao giờ bị lỗi `AttributeError: 'NoneType' object has no attribute 'get'`.
* **Dict comprehension khởi tạo bộ đếm `{c: 0 for c in PRIMARY_CONFIGS}` :** Tạo nhanh `{"MR": 0, "B1": 0, "B2": 0, "B4": 0}`.
* **Không truyền `backend_factory` và `session_factory` ở ``:** Trong `evaluate_config_on_target`, hai tham số này mặc định là `None`. Khi là `None`, hàm `_resolve_factories` bên trong `mr/relations.py` tự động rơi về **Golden SUT gốc** (`sut.create_backend` và `sut.create_session`).

### 3. Ý nghĩa Kỹ thuật (Cổng Nghiệm Thu Nội Tuyến #1: Zero False Alarms)

* Một bộ oracle phát hiện được `100%` mutant sẽ **vô giá trị** nếu nó báo lỗi nhầm cả trên phần mềm đúng (ví dụ luôn trả về `killed = 1`!).
* Vì vậy, ngay ở **Bước 1 **, trước khi đụng tới bất kỳ mutant nào, `run_e2` chạy đủ `budget = 300` lịch kiểm thử cho mỗi cấu hình `MR, B1, B2, B4, B5` (riêng `B1` chạy hết `min(50, 300) = 50` đầu vào) trên cả Golden Workflow `A` và Golden Workflow `B`.
* Dòng `if out.killed != 0: raise AssertionError(...)`  đóng vai trò **cổng gác nghiệm thu bắt buộc**: bất kỳ báo động giả nào trên Golden SUT đều làm chương trình dừng khẩn cấp ngay lập tức.

---

## Khối 6 : `run_e2` — Phần 2: Sàng Lọc `36 -> 34` Mutant & Vòng Lặp Đánh Giá `34 x 9`

### 1. Trích đoạn code gốc ([e2.py:L292–L329](../../../exp/e2.py#L292-L329))


```python
    # Step 2: Screen 36 mutants on n_screen_inputs random inputs & persist manifest
    manifest_rows, valid_mutants = screen_all_mutants(
        n_inputs=n_screen_inputs,
        base_seed=base_seed,
        norm_level=norm_level,
        manifest_out=tables_dir / "mutants_manifest.csv",
    )

    # Evaluate primary configs and MR ablations on every valid mutant
    outcomes_by_cfg: dict[str, dict[str, EvalOutcome]] = {
        c: {} for c in PRIMARY_CONFIGS + ABLATION_CONFIGS
    }
    for spec in valid_mutants:
        bf, sf = spec.make_factories()
        wf_seed = wf_seeds[spec.workflow]
        wf_inputs = inputs_by_wf[spec.workflow]
        for cfg_name in PRIMARY_CONFIGS + ABLATION_CONFIGS:
            out = evaluate_config_on_target(
                config_name=cfg_name,
                workflow_id=spec.workflow,
                inputs=wf_inputs,
                budget=budget,
                seed=wf_seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            outcomes_by_cfg[cfg_name][spec.mutant_id] = out
            e2_records.append(
                _outcome_to_record(
                    outcome=out,
                    mutant_id=spec.mutant_id,
                    seed=wf_seed,
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )

```
### 2. Giải phẫu Cú pháp Python

* **Giải nén kết quả trả về đôi `manifest_rows, valid_mutants = screen_all_mutants(...)` :** `manifest_rows` chứa đủ 36 dòng biên bản (đã ghi ra `tables/mutants_manifest.csv`), còn `valid_mutants` là danh sách `list[MutantSpec]` đã lọc sạch chỉ còn 34 mutant không tương đương.
* **Từ điển 2 chiều `outcomes_by_cfg: dict[str, dict[str, EvalOutcome]]` :** Ánh xạ `outcomes_by_cfg[ten_config][ma_mutant] -> EvalOutcome`. Cấu trúc bảng tra 2 chiều $O(1)$ này giúp các Bước 3, 4, 5, 6 phía dưới truy xuất kết quả chéo theo hàng (từng mutant) hoặc theo cột (từng cấu hình) cực kỳ gọn nhẹ.
* **`bf, sf = spec.make_factories` :** Gọi hàm factory gắn trong `MutantSpec` để lấy cặp `(backend_factory, session_factory)` tiêm đúng lớp con đột biến vào `evaluate_config_on_target`.

### 3. Ý nghĩa Kỹ thuật

Các cấu hình được so trên cùng mutant và tập đầu vào sinh sẵn. Chúng có số lần thực thi và phạm vi observer khác nhau, vì vậy không suy ra công bằng hoàn toàn chỉ từ việc dùng cùng seed.
* Khi một cấu hình phát hiện ra lỗi ở lượt chạy thứ $k \le 300$, `evaluate_config_on_target` dừng sớm (*early stopping*) và ghi `killed = 1, runs_executed = k, runs_to_kill = k`. Nếu chạy hết ngân sách mà không bắt được lỗi, nó ghi `killed = 0, runs_to_kill = 0, runs_executed = 300` (riêng `B1` chỉ có 1 đường chạy liên tục trên mỗi đầu vào nên tối đa chạy `50` lượt cho 50 đầu vào).

---

## Khối 7 : `run_e2` — Phần 3: Tổng Hợp Bảng Toàn Cục (`e2_overall.csv`) & Bảng Theo Lớp Lỗi (`e2_by_class.csv`)

### 1. Trích đoạn code gốc ([e2.py:L330–L417](../../../exp/e2.py#L330-L417))


```python
    # Step 3: Overall summary & 6-metric cost table
    n_valid = len(valid_mutants)
    overall_rows: list[dict[str, Any]] = []
    cost_rows: list[dict[str, Any]] = []
    for cfg_name in PRIMARY_CONFIGS:
        outs = [outcomes_by_cfg[cfg_name][m.mutant_id] for m in valid_mutants]
        killed_count = sum(o.killed for o in outs)
        kill_rate = round(killed_count / n_valid, 4)
        rtk_killed = [o.runs_to_kill for o in outs if o.killed == 1]
        rtk_censored = [o.runs_to_kill if o.killed == 1 else (budget + 1) for o in outs]
        mean_rtk = round(float(statistics.mean(rtk_killed)), 2) if rtk_killed else 0.0
        median_rtk = round(float(statistics.median(rtk_killed)), 2) if rtk_killed else 0.0
        mean_rtk_cens = round(float(statistics.mean(rtk_censored)), 2)
        total_runs = sum(o.runs_executed for o in outs)
        total_wf_execs = sum(o.workflow_executions for o in outs)
        total_steps = sum(o.executed_steps for o in outs)
        total_saves = sum(o.save_ops for o in outs)
        total_restores = sum(o.restore_ops for o in outs)
        total_sr = sum(o.save_restore_ops for o in outs)
        total_ms = sum(o.elapsed_ms for o in outs)
        denom_checks = float(total_runs) if total_runs > 0 else 1.0

        overall_rows.append(
            {
                "config": cfg_name,
                "n_mutants": n_valid,
                "killed": killed_count,
                "kill_rate": kill_rate,
                "kill_rate_pct": f"{kill_rate * 100:.2f}%",
                "golden_false_alarms": golden_false_alarms[cfg_name],
                "mean_runs_to_kill_killed": mean_rtk,
                "median_runs_to_kill_killed": median_rtk,
                "total_runs_executed": total_runs,
            }
        )
        cost_rows.append(
            {
                "config": cfg_name,
                "n_mutants": n_valid,
                "killed": killed_count,
                "kill_rate_pct": f"{kill_rate * 100:.2f}%",
                "golden_false_alarms": golden_false_alarms[cfg_name],
                "total_test_checks": total_runs,
                "total_workflow_executions": total_wf_execs,
                "total_executed_steps": total_steps,
                "total_save_ops": total_saves,
                "total_restore_ops": total_restores,
                "total_save_restore_ops": total_sr,
                "total_elapsed_ms": round(total_ms, 3),
                "mean_elapsed_ms_per_mutant": round(total_ms / n_valid, 3),
                "mean_rtk_killed": mean_rtk,
                "median_rtk_killed": median_rtk,
                "mean_rtk_penalized": mean_rtk_cens,
                "mean_wf_execs_per_check": round(total_wf_execs / denom_checks, 3),
                "mean_steps_per_check": round(total_steps / denom_checks, 3),
                "mean_save_restore_per_check": round(total_sr / denom_checks, 3),
            }
        )

    # Step 3b: Per-fault-class table
    by_class_rows: list[dict[str, Any]] = []
    for fc in FAULT_CLASSES:
        fc_mutants = [m for m in valid_mutants if m.fault_class == fc]
        if not fc_mutants:
            continue
        n_fc = len(fc_mutants)
        mr_k = sum(outcomes_by_cfg["MR"][m.mutant_id].killed for m in fc_mutants)
        b1_k = sum(outcomes_by_cfg["B1"][m.mutant_id].killed for m in fc_mutants)
        b2_k = sum(outcomes_by_cfg["B2"][m.mutant_id].killed for m in fc_mutants)
        b4_k = sum(outcomes_by_cfg["B4"][m.mutant_id].killed for m in fc_mutants)
        b5_k = sum(outcomes_by_cfg["B5"][m.mutant_id].killed for m in fc_mutants)
        by_class_rows.append(
            {
                "fault_class": fc,
                "n_mutants": n_fc,
                "mr_killed": mr_k,
                "mr_kill_rate": round(mr_k / n_fc, 4),
                "b1_killed": b1_k,
                "b1_kill_rate": round(b1_k / n_fc, 4),
                "b2_killed": b2_k,
                "b2_kill_rate": round(b2_k / n_fc, 4),
                "b4_killed": b4_k,
                "b4_kill_rate": round(b4_k / n_fc, 4),
                "b5_killed": b5_k,
                "b5_kill_rate": round(b5_k / n_fc, 4),
            }
        )

```
## Khối 8 : `run_e2` — Phần 4: Ma Trận Tiêu Diệt `34 x 5`, Đếm Pha Diệt Độc Quyền & Kiểm Định Định Vị Trường Lỗi

### 1. Trích đoạn code gốc ([e2.py:L418–L490](../../../exp/e2.py#L418-L490))


```python
    # Step 4: Mutant x config matrix, unique-kill counts & field-level localization
    matrix_rows: list[dict[str, Any]] = []
    localization_rows: list[dict[str, Any]] = []
    unique_counts: dict[str, int] = {c: 0 for c in PRIMARY_CONFIGS}
    for m in valid_mutants:
        mid = m.mutant_id
        o_mr = outcomes_by_cfg["MR"][mid]
        o_b1 = outcomes_by_cfg["B1"][mid]
        o_b2 = outcomes_by_cfg["B2"][mid]
        o_b4 = outcomes_by_cfg["B4"][mid]
        o_b5 = outcomes_by_cfg["B5"][mid]
        killers = [
            c
            for c, o in (("MR", o_mr), ("B1", o_b1), ("B2", o_b2), ("B4", o_b4), ("B5", o_b5))
            if o.killed == 1
        ]
        unique_killer = killers[0] if len(killers) == 1 else ""
        if unique_killer:
            unique_counts[unique_killer] += 1
        matrix_rows.append(
            {
                "mutant_id": mid,
                "operator_id": m.operator_id,
                "workflow": m.workflow,
                "fault_class": m.fault_class,
                "MR_killed": o_mr.killed,
                "MR_runs_to_kill": o_mr.runs_to_kill,
                "MR_violated": o_mr.mr_violated,
                "MR_cut_k": o_mr.cut_k,
                "MR_cut_class": o_mr.cut_class,
                "MR_diff_fields": ";".join(o_mr.diff_fields),
                "B1_killed": o_b1.killed,
                "B1_runs_to_kill": o_b1.runs_to_kill,
                "B2_killed": o_b2.killed,
                "B2_runs_to_kill": o_b2.runs_to_kill,
                "B4_killed": o_b4.killed,
                "B4_runs_to_kill": o_b4.runs_to_kill,
                "B5_killed": o_b5.killed,
                "B5_runs_to_kill": o_b5.runs_to_kill,
                "uniquely_killed_by": unique_killer,
            }
        )

        expected_domain, domain_tokens = _EXPECTED_LOCALIZATION_SPEC[m.fault_class]
        localized = int(
            o_mr.killed == 1
            and any(
                df == tok or (tok.endswith(".") and df.startswith(tok))
                for df in o_mr.diff_fields
                for tok in domain_tokens
            )
        )
        localization_rows.append(
            {
                "mutant_id": mid,
                "operator_id": m.operator_id,
                "workflow": m.workflow,
                "fault_class": m.fault_class,
                "mr_violated": o_mr.mr_violated,
                "cut_k": o_mr.cut_k,
                "cut_class": o_mr.cut_class,
                "runs_to_kill": o_mr.runs_to_kill,
                "n_diff_fields": len(o_mr.diff_fields),
                "diff_fields": ";".join(o_mr.diff_fields),
                "expected_domain": expected_domain,
                "domain_localized": localized,
            }
        )
        if o_mr.killed == 1 and (len(o_mr.diff_fields) == 0 or localized != 1):
            raise AssertionError(
                f"E2 field-level localization failed for {mid} ({m.fault_class}): {o_mr.diff_fields}"
            )

```
## Khối 9 : `run_e2` — Phần 5: Phân Tích Cắt Bỏ Từng Quan Hệ Biến Hình (`e2_mr_ablation.csv`)

### 1. Trích đoạn code gốc ([e2.py:L491–L510](../../../exp/e2.py#L491-L510))


```python
    # Step 5: MR ablation table
    mr_killed_ids = {m.mutant_id for m in valid_mutants if outcomes_by_cfg["MR"][m.mutant_id].killed == 1}
    ablation_rows: list[dict[str, Any]] = []
    for cfg_name in ("MR", "MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5", "B4"):
        killed_ids = [
            m.mutant_id for m in valid_mutants if outcomes_by_cfg[cfg_name][m.mutant_id].killed == 1
        ]
        lost_ids = [m.mutant_id for m in valid_mutants if m.mutant_id in mr_killed_ids and m.mutant_id not in set(killed_ids)]
        ablation_rows.append(
            {
                "config": cfg_name,
                "dropped_mr": ABLATION_DROPPED_MAP[cfg_name],
                "n_mutants": n_valid,
                "killed": len(killed_ids),
                "kill_rate": round(len(killed_ids) / n_valid, 4),
                "mutants_lost_vs_mr": len(lost_ids),
                "lost_mutant_ids": ";".join(lost_ids),
            }
        )

```
### 2. Giải phẫu Cú pháp Python

* **Set comprehension `{m.mutant_id for m in valid_mutants if ...}` :** Tạo tập băm `mr_killed_ids` để tra cứu `m.mutant_id in mr_killed_ids` với độ phức tạp $O(1)$.
* **Bảo toàn thứ tự danh sách mutant bị mất :** Thay vì lấy hiệu hai tập hợp `mr_killed_ids - set(killed_ids)` (vốn không giữ thứ tự gốc trong `valid_mutants`), code duyệt `[m.mutant_id for m in valid_mutants if ...]` để chuỗi `lost_mutant_ids` luôn được sắp xếp chuẩn xác từ `M01..M21` rồi tới `P01..P06`.

### 3. Ý nghĩa Kỹ thuật (Định Lượng Đóng Góp Độc Lập Của Từng MR)

Kết quả trong [`tables/e2_mr_ablation.csv`](../../../tables/e2_mr_ablation.csv) chứng minh một tính chất toán học tuyệt đẹp — **tổng số mutant bị mất khi cắt riêng lẻ từng quan hệ `MR2, MR3, MR4, MR5` cộng lại bằng đúng số mutant bị mất khi chỉ giữ lại `B4 = MR1`**:

$$3\ (\text{mất khi bỏ } \mathrm{MR2}) + 4\ (\text{bỏ } \mathrm{MR3}) + 8\ (\text{bỏ } \mathrm{MR4}) + 1\ (\text{bỏ } \mathrm{MR5}) = 16\ (\text{mất ở } \mathrm{B4})$$

Cụ thể:
* Bỏ `MR2` $\to$ tuột mất **3** mutant đa chu kỳ ngắt: `M13_B;M21_A;P06` (`kill_rate` tụt xuống `91.18%`).
* Bỏ `MR3` $\to$ tuột mất **4** mutant xác thực chủ sở hữu/thiết bị: `M04_A;M04_B;M06_A;M06_B` (`88.24%`).
* Bỏ `MR4` $\to$ tuột mất **8** mutant chống trùng lặp tác động ngoài: `M05_A;M05_B;M11_A;M11_B;M12_A;M12_B;P02;P05` (`76.47%`).
* Bỏ `MR5` $\to$ tuột mất **1** mutant phụ thuộc thứ tự khôi phục thành phần: `M15_A` (`97.06%`).
* Bỏ cả 4 (`B4 = MR1`) $\to$ tuột mất đúng hợp rời rạc của **16** mutant trên (`52.94%`).

---

## Khối 10 : `run_e2` — Phần 6: Exact McNemar cho Kill Rate và Wilcoxon cho RTK, $\hat{A}_{12}$ & Hiệu Chỉnh Holm

### 1. Trích đoạn code gốc ([e2.py:L511–L601](../../../exp/e2.py#L511-L601))


```python
    # Step 6: Exact McNemar (binary paired kill_rate) + paired Wilcoxon (censored RTK) + Holm
    baselines = ("B1", "B2", "B4", "B5")
    mr_kill_vec = [int(outcomes_by_cfg["MR"][m.mutant_id].killed) for m in valid_mutants]
    mr_eff_vec = [
        -float(outcomes_by_cfg["MR"][m.mutant_id].runs_to_kill)
        if outcomes_by_cfg["MR"][m.mutant_id].killed == 1
        else -float(budget + 1)
        for m in valid_mutants
    ]

    stats_rows: list[dict[str, Any]] = []
    # Family A: paired binary kill_rate -> Exact McNemar + Newcombe 95% paired CI
    kr_pvals: list[float] = []
    kr_entries: list[dict[str, Any]] = []
    for b in baselines:
        base_vec = [int(outcomes_by_cfg[b][m.mutant_id].killed) for m in valid_mutants]
        mc_b, mc_c, mc_p = exact_mcnemar_test(mr_kill_vec, base_vec, alternative="two-sided")
        diff_kr, ci_lo, ci_hi = paired_proportion_diff_ci(mr_kill_vec, base_vec, confidence=0.95)
        w_stat, _ = wilcoxon_paired(mr_kill_vec, base_vec, alternative="two-sided")
        a12 = vargha_delaney_a12(mr_kill_vec, base_vec)
        kr_pvals.append(mc_p)
        kr_entries.append(
            {
                "comparison": f"MR vs {b}",
                "metric": "kill_rate",
                "test_method": "exact_mcnemar",
                "n_mutants": n_valid,
                "mr_mean": round(statistics.mean(mr_kill_vec), 4),
                "baseline_mean": round(statistics.mean(base_vec), 4),
                "diff_mean": round(diff_kr, 4),
                "ci_low": round(ci_lo, 4),
                "ci_high": round(ci_hi, 4),
                "mcnemar_b": mc_b,
                "mcnemar_c": mc_c,
                "wilcoxon_stat": round(w_stat, 4),
                "p_value": round(mc_p, 8) if (mc_p == 0.0 or mc_p >= 1e-6) else float(f"{mc_p:.6e}"),
                "a12": round(a12, 4),
                "threshold_a12": a12_threshold,
                "meets_a12_threshold": int(a12 >= a12_threshold),
            }
        )
    for entry, p_adj in zip(kr_entries, holm_step_down(kr_pvals)):
        entry["p_value_holm"] = round(p_adj, 8) if (p_adj == 0.0 or p_adj >= 1e-6) else float(f"{p_adj:.6e}")
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)

    # Family B: paired censored RTK (-RTK so higher is better) -> Wilcoxon + A12 + bootstrap CI
    rtk_pvals: list[float] = []
    rtk_entries: list[dict[str, Any]] = []
    for b_idx, b in enumerate(baselines):
        base_vec = [
            -float(outcomes_by_cfg[b][m.mutant_id].runs_to_kill)
            if outcomes_by_cfg[b][m.mutant_id].killed == 1
            else -float(budget + 1)
            for m in valid_mutants
        ]
        stat, p_val = wilcoxon_paired(mr_eff_vec, base_vec, alternative="two-sided")
        a12 = vargha_delaney_a12(mr_eff_vec, base_vec)
        diff_eff, ci_lo, ci_hi = paired_diff_bootstrap_ci(
            mr_eff_vec,
            base_vec,
            confidence=0.95,
            n_boot=5000,
            seed=base_seed + 2500 + b_idx,
        )
        rtk_pvals.append(p_val)
        rtk_entries.append(
            {
                "comparison": f"MR vs {b}",
                "metric": "runs_to_kill_penalized",
                "test_method": "wilcoxon_paired",
                "n_mutants": n_valid,
                "mr_mean": round(statistics.mean(mr_eff_vec), 4),
                "baseline_mean": round(statistics.mean(base_vec), 4),
                "diff_mean": round(diff_eff, 4),
                "ci_low": round(ci_lo, 4),
                "ci_high": round(ci_hi, 4),
                "mcnemar_b": "",
                "mcnemar_c": "",
                "wilcoxon_stat": round(stat, 4),
                "p_value": round(p_val, 8) if (p_val == 0.0 or p_val >= 1e-6) else float(f"{p_val:.6e}"),
                "a12": round(a12, 4),
                "threshold_a12": a12_threshold,
                "meets_a12_threshold": int(a12 >= a12_threshold),
            }
        )
    for entry, p_adj in zip(rtk_entries, holm_step_down(rtk_pvals)):
        entry["p_value_holm"] = round(p_adj, 8) if (p_adj == 0.0 or p_adj >= 1e-6) else float(f"{p_adj:.6e}")
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)

```
## Khối 11 : `run_e2` — Phần 7: Ghi Lũy Đẳng CSV, Xuất Biểu Đồ & Trả Về Kết Quả

### 1. Trích đoạn code gốc ([e2.py:L602–L661](../../../exp/e2.py#L602-L661))


```python
    # Persist all CSVs, plot, and idempotent runs.csv rows
    rewrite_runs_csv_for_exp(runs_out_path, "E2", e2_records)

    _write_csv(
        tables_dir / "e2_overall.csv",
        E2_OVERALL_COLUMNS,
        [[r[c] for c in E2_OVERALL_COLUMNS] for r in overall_rows],
    )
    _write_csv(
        tables_dir / "e2_cost_comparison.csv",
        E2_COST_COLUMNS,
        [[r[c] for c in E2_COST_COLUMNS] for r in cost_rows],
    )
    _write_csv(
        tables_dir / "e2_by_class.csv",
        E2_BY_CLASS_COLUMNS,
        [[r[c] for c in E2_BY_CLASS_COLUMNS] for r in by_class_rows],
    )
    _write_csv(
        tables_dir / "e2_kill_matrix.csv",
        E2_MATRIX_COLUMNS,
        [[r[c] for c in E2_MATRIX_COLUMNS] for r in matrix_rows],
    )
    _write_csv(
        tables_dir / "e2_localization.csv",
        E2_LOCALIZATION_COLUMNS,
        [[r[c] for c in E2_LOCALIZATION_COLUMNS] for r in localization_rows],
    )
    _write_csv(
        tables_dir / "e2_mr_ablation.csv",
        E2_ABLATION_COLUMNS,
        [[r[c] for c in E2_ABLATION_COLUMNS] for r in ablation_rows],
    )
    _write_csv(
        tables_dir / "e2_stats.csv",
        E2_STATS_COLUMNS,
        [[r[c] for c in E2_STATS_COLUMNS] for r in stats_rows],
    )

    plot_e2_kill_by_class(
        by_class_rows=by_class_rows,
        out_pdf=figs_dir / "e2_kill_by_class.pdf",
        out_png=figs_dir / "e2_kill_by_class.png",
    )

    return {
        "n_total_mutants": len(manifest_rows),
        "n_valid_mutants": n_valid,
        "n_equivalent_removed": len(manifest_rows) - n_valid,
        "n_records": len(e2_records),
        "overall_rows": overall_rows,
        "cost_rows": cost_rows,
        "by_class_rows": by_class_rows,
        "matrix_rows": matrix_rows,
        "localization_rows": localization_rows,
        "ablation_rows": ablation_rows,
        "stats_rows": stats_rows,
        "unique_counts": unique_counts,
    }

```
## Khối 12 : In Báo Cáo Terminal (`_print_summary`) & Điểm Vào CLI (`main`)

### 1. Trích đoạn code gốc ([e2.py:L663–L710](../../../exp/e2.py#L663-L710))


```python
def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
    print(
        f"[E2] Screened {result['n_total_mutants']} mutants -> "
        f"{result['n_valid_mutants']} valid, {result['n_equivalent_removed']} equivalent removed "
        f"({result['n_records']} run records -> {runs_out_path})"
    )
    print("-" * 100)
    print(f"{'Config':<8} {'Mutants':>7} {'Killed':>7} {'KillRate':>9} {'FalseAlarms':>12} {'MeanRTK':>8} {'MedRTK':>8}")
    print("-" * 100)
    for r in result["overall_rows"]:
        print(
            f"{r['config']:<8} {r['n_mutants']:>7} {r['killed']:>7} {r['kill_rate_pct']:>9} "
            f"{r['golden_false_alarms']:>12} {r['mean_runs_to_kill_killed']:>8.2f} {r['median_runs_to_kill_killed']:>8.2f}"
        )
    print("-" * 100)
    print(f"[E2] Unique kills among (MR, B1, B2, B4): {result['unique_counts']}")
    print("[E2] MR Ablation:")
    for r in result["ablation_rows"]:
        print(
            f"  - {r['config']:<10} (drop={r['dropped_mr']:<11}): "
            f"{r['killed']}/{r['n_mutants']} ({r['kill_rate']:.4f}), lost={r['mutants_lost_vs_mr']} [{r['lost_mutant_ids']}]"
        )
    print("[E2] Statistical Tests (Holm-adjusted):")
    for r in result["stats_rows"]:
        print(
            f"  - {r['comparison']:<10} [{r['metric']}]: "
            f"A12={r['a12']:.4f} (meets>={r['threshold_a12']}? {bool(r['meets_a12_threshold'])}), "
            f"p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}"
        )
    loc_ok = sum(r["domain_localized"] for r in result["localization_rows"])
    print(f"[E2] Field-level Localization: {loc_ok}/{len(result['localization_rows'])} domain-localized")
    print(f"[E2] Outputs -> {tables_dir}/e2_*.csv & {figs_dir}/e2_kill_by_class.pdf")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment E2 (RQ2: MR suite vs B1, B2, B4).")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
    parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
    parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
    args = parser.parse_args()

    result = run_e2(args.config, args.out, args.tables_dir, args.figs_dir)
    _print_summary(result, args.out, args.tables_dir, args.figs_dir)


if __name__ == "__main__":
    main()
```
### 2. Giải phẫu Cú pháp Python

* **Định dạng số khoa học tự động `:.6g` :** Trong f-string `p_raw={r['p_value']:.6g}`, bộ định dạng `g` (*general format*) tự động in dạng thập phân thường cho số vừa phải (`0.00042626`) và tự chuyển sang ký hiệu mũ khoa học gọn gàng cho p-value rất nhỏ (`1e-08`, `1.307e-05`), giữ tối đa 6 chữ số có nghĩa.
* **4 tham số CLI trong `argparse.ArgumentParser` :** So với `e1.py` (3 cờ), `e2.py` bổ sung thêm cờ thứ tư `--figs-dir` (mặc định `Path("figs")`) để chỉ định thư mục xuất biểu đồ cột nhóm `e2_kill_by_class.pdf` và `e2_kill_by_class.png`.

### 3. Ý nghĩa Kỹ thuật

Khi gõ `make e2`, hàm `_print_summary` tóm tắt toàn bộ bức tranh RQ2 trong chưa đầy 30 dòng log trên màn hình: số mutant lọc bỏ (`36 -> 34 valid, 2 equivalent removed`), bảng đối đầu năm cấu hình chính, bộ đếm tiêu diệt độc quyền `{'MR': 13, 'B1': 0, 'B2': 0, 'B4': 0, 'B5': 0}`, 6 dòng cắt bỏ MR, tám dòng kiểm định thống kê đã hiệu chỉnh Holm, và tỉ lệ khoanh vùng miền lỗi `34/34`. Tiếp theo, ở **Chương 02**, chúng ta sẽ mở nắp ca-pô gói `mut/` để xem từng mutant trong số 36 mutant này đã được chế tạo không xâm lấn như thế nào!
