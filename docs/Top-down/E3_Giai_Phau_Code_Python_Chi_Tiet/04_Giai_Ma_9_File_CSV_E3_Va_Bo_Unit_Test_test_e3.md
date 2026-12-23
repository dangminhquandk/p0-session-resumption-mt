# Chương 04. Đầu ra E3 và bộ kiểm thử

## Đồng bộ theo code `426dbca`

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E3 giữ S1/S2 gốc và bổ sung S1/S2_ctrl ghép slot. S2_ctrl giữ đầu vào, MR, số lần ngắt và seed đồng hồ, chỉ đổi cách chọn điểm cắt. Log có 3.062 dòng cho ba cấu hình qua 30 seed và hai golden. Kết quả AUC kiểm soát 30 seed là 0,9757/0,9707 với Holm p=0,0222 và A12=0,5467.


## Kết quả E3 và đối chứng kiểm soát

Số dòng dưới đây không tính header.

| exp | rows |
| --- | --- |
| E1 | 814 |
| E2 | 316 |
| E3 | 3062 |
| E4 | 9804 |
| Tổng | 13996 |

Nguồn là [data/runs.csv](../../../data/runs.csv).

E3 có 3.062 dòng, bằng 30 seed × 34 mutant × ba cấu hình MR/B3/B3_ctrl + hai golden. Năm seed đầu của MR/B3 được ghi ở vòng chính thức. Vòng controlled chỉ ghi bổ sung seed còn thiếu và toàn bộ B3_ctrl để tránh trùng.

### Các bảng đầu ra

| file | rows | columns |
| --- | --- | --- |
| [tables/e3.csv](../../../tables/e3.csv) | 2 | 14 |
| [tables/e3_by_mutant.csv](../../../tables/e3_by_mutant.csv) | 68 | 15 |
| [tables/e3_stats.csv](../../../tables/e3_stats.csv) | 2 | 22 |
| [tables/e3_sensitivity_30seeds.csv](../../../tables/e3_sensitivity_30seeds.csv) | 2 | 21 |
| [tables/e3_sensitivity_by_mutant.csv](../../../tables/e3_sensitivity_by_mutant.csv) | 68 | 15 |
| [tables/e3_sensitivity_by_seed.csv](../../../tables/e3_sensitivity_by_seed.csv) | 60 | 12 |
| [tables/e3_sensitivity_stats.csv](../../../tables/e3_sensitivity_stats.csv) | 2 | 22 |
| [tables/e3_controlled_5seeds.csv](../../../tables/e3_controlled_5seeds.csv) | 2 | 14 |
| [tables/e3_controlled_30seeds.csv](../../../tables/e3_controlled_30seeds.csv) | 2 | 21 |
| [tables/e3_controlled_by_mutant.csv](../../../tables/e3_controlled_by_mutant.csv) | 68 | 15 |
| [tables/e3_controlled_by_seed.csv](../../../tables/e3_controlled_by_seed.csv) | 60 | 12 |
| [tables/e3_controlled_stats.csv](../../../tables/e3_controlled_stats.csv) | 14 | 22 |
| [tables/e3_cost_comparison.csv](../../../tables/e3_cost_comparison.csv) | 3 | 16 |
| [tables/e2_e3_multiseed_ranking.csv](../../../tables/e2_e3_multiseed_ranking.csv) | 30 | 25 |

### Phân biệt hai thiết kế

S2 gốc khác S1 đồng thời về đầu vào, MR, số lần ngắt và cách chọn điểm cắt. S2_ctrl ghép slot với S1, giữ nguyên input_idx, mr_name, n_interrupts và clock_seed. Chỉ điểm cắt được lấy ngẫu nhiên. Cả hai dùng cùng ngân sách và tập mutant.

| strategy | n_seeds | kr_10 | kr_25 | kr_50 | kr_300 | auc_norm |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 5 | 0.8294 | 1.0 | 1.0 | 1.0 | 0.9762 |
| S2 | 5 | 0.8059 | 0.9059 | 0.9529 | 1.0 | 0.9631 |
| strategy | n_seeds | kr_25 | kr_300 | auc_norm |
| --- | --- | --- | --- | --- |
| S1 | 5 | 1.0 | 1.0 | 0.9762 |
| S2_ctrl | 5 | 0.9471 | 1.0 | 0.97 |
| strategy | n_seeds | kr_25 | kr_300 | auc_norm | seed_auc_std | seed_auc_wins | seed_auc_ties | seed_auc_losses |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 30 | 1.0 | 1.0 | 0.9757 | 0.001221 | 20 | 4 | 6 |
| S2_ctrl | 30 | 0.948 | 1.0 | 0.9707 | 0.006418 | 6 | 4 | 20 |

### Thống kê và đơn vị phân tích

| comparison | metric | n_mutants | diff_mean | ci_low | ci_high | p_value_holm | a12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 vs S2_ctrl (5 seeds) | kill_rate_10 | 34 | 0.0118 | -0.0176 | 0.0412 | 1.0 | 0.5303 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_25 | 34 | 0.0529 | 0.0 | 0.1235 | 0.33305807 | 0.5441 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_50 | 34 | 0.0176 | 0.0 | 0.0412 | 0.33305807 | 0.5441 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_100 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_300 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (5 seeds) | auc_norm | 34 | 0.0062 | 0.0012 | 0.0124 | 0.01874954 | 0.5433 |
| S1 vs S2_ctrl (5 seeds) | mean_rtk | 34 | -1.9588 | -3.8353 | -0.3941 | 0.01437403 | 0.4576 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_10 | 34 | 0.0049 | -0.0353 | 0.0471 | 1.0 | 0.5303 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_25 | 34 | 0.052 | 0.0078 | 0.1069 | 0.15373572 | 0.5735 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_50 | 34 | 0.0108 | 0.0029 | 0.0216 | 0.15373572 | 0.5735 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_100 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_300 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (30 seeds) | auc_norm | 34 | 0.005 | 0.0014 | 0.0091 | 0.02221845 | 0.5467 |
| S1 vs S2_ctrl (30 seeds) | mean_rtk | 34 | -1.6382 | -2.9794 | -0.5392 | 0.00580723 | 0.4429 |

Các vector kiểm định ghép cặp có 34 phần tử theo mutant, mỗi phần tử đã tổng hợp trên tập seed tương ứng. Không gọi n=34 trong bảng này là 30 seed độc lập. CI dùng Newcombe khi vector nhị phân, bootstrap ghép cặp 5.000 lần khi không nhị phân. AUC và kill rate ở 300 là họ chỉ tiêu chính, các checkpoint/RTK được hiệu chỉnh trong họ riêng.

Thực nghiệm S1/S2 gốc trên năm seed chưa đạt ý nghĩa sau Holm (p=0,0698). Phân tích 30 seed gốc là hậu nghiệm. Đối chứng S1/S2_ctrl trên 30 seed tăng AUC khoảng 0,0050, Holm p=0,0222 nhưng A12=0,5467, thấp hơn cả ngưỡng xu hướng 0,56. Do đó kết luận là lợi ích phân lớp nhỏ trong tập thí nghiệm.

AUC dùng hình thang qua các checkpoint 10, 25, 50, 100, 300, neo tại (0,0). Trần 0,983333 là đặc tính lưới checkpoint này. Code giữ tỷ lệ, AUC và RTK chưa làm tròn để gộp và kiểm định; chỉ làm tròn khi xuất CSV.

### Chi phí và stress

| strategy | n_seeds | total_test_checks | total_workflow_executions | total_executed_steps | total_save_restore_ops |
| --- | --- | --- | --- | --- | --- |
| S1 | 30 | 5321 | 11962 | 54224 | 16506 |
| S2_ctrl | 30 | 6992 | 15750 | 69836 | 22710 |
| S2 | 30 | 9968 | 20704 | 89431 | 42836 |

Harness stress xét đủ MR = B3_ctrl = B3 = 34 > B5 > B4 > B2 > B1 ở 30/30 seed. Đây là thứ hạng kill rate ở ngân sách cuối. AUC/RTK tiếp tục phân biệt các phương pháp cùng đạt 34/34.

```bash
make e3
make stress-e3
```

## Phần B: Giải Phẫu Toàn Bộ Bộ Unit Test [`tests/test_e3.py`](../../../tests/test_e3.py) 

### Tổng quan cấu trúc 189 dòng của `tests/test_e3.py` 

| source | component | purpose |
| --- | --- | --- |
| [L1–L22](../../../tests/test_e3.py#L1-L22) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L23–L38](../../../tests/test_e3.py#L23-L38) | `test_freeze_yaml_schema_and_locked_parameters` | Verify configs/freeze.yaml exists, passes cut validation, and locks E3 parameters. |
| [L41–L59](../../../tests/test_e3.py#L41-L59) | `test_s2_generator_determinism_distribution_and_golden_zero_false_alarms` | Verify S2 random-cut generator is deterministic, covers 1..3 interrupts, and yields 0 false alarms. |
| [L62–L73](../../../tests/test_e3.py#L62-L73) | `test_compute_normalized_auc_bounds_and_linearity` | Verify normalized trapezoidal AUC bounds and linearity across checkpoints. |
| [L76–L166](../../../tests/test_e3.py#L76-L166) | `test_run_e3_monotonicity_idempotence_and_preserves_e1_e2` | Running run_e3 twice preserves E1/E2 rows, keeps curves monotonic, and yields identical CSVs. |
| [L169–L189](../../../tests/test_e3.py#L169-L189) | `test_e3_docs_and_code_hygiene` | Verify E3 docs have no /Users/ paths and all code modules remain wall-clock/RNG clean. |


---

### B.1 Khối 1 : Khởi Tạo & Kiểm Tra Khóa Cứng Cấu Hình `freeze.yaml`

#### 1. Trích đoạn code gốc ([test_e3.py:L1–L39](../../../tests/test_e3.py#L1-L39))


```python
"""Comprehensive automated test suite for Experiment E3 (RQ3)."""

from __future__ import annotations

import csv
from pathlib import Path
import re
import statistics

import pytest
import yaml

from base.baselines import execute_mr_schedule
from exp.e3 import compute_normalized_auc, run_e3
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv, validate_freeze_config
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import generate_s2_schedules

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_freeze_yaml_schema_and_locked_parameters() -> None:
    """Verify configs/freeze.yaml exists, passes cut validation, and locks E3 parameters."""
    freeze_path = PROJECT_ROOT / "configs" / "freeze.yaml"
    assert freeze_path.exists(), "configs/freeze.yaml must exist for E3"
    cfg = yaml.safe_load(freeze_path.read_text(encoding="utf-8"))
    assert cfg["frozen"] is True
    assert cfg["e3_budget_per_mutant"] == 300
    assert cfg["e3_seeds"] == [101, 202, 303, 404, 505]
    assert cfg["e3_checkpoints"] == [10, 25, 50, 100, 300]
    assert cfg["statistics"]["a12_threshold"] == pytest.approx(0.64)
    assert cfg["statistics"]["a12_trend_threshold"] == pytest.approx(0.56)
    assert len(cfg["e3_sensitivity_seeds"]) == 30
    assert len(set(cfg["e3_sensitivity_seeds"])) == 30
    assert cfg["e3_sensitivity_seeds"][:5] == [101, 202, 303, 404, 505]
    validate_cuts_against_config(cfg)
    assert len(validate_freeze_config(freeze_path)) == 64

```
#### 2. Giải phẫu Cú pháp `pytest` & Ý nghĩa Kỹ thuật

* **`Path(__file__).resolve.parent.parent` :** `__file__` là đường dẫn tới `tests/test_e3.py`; `.parent` lần 1 lên thư mục `tests/`, `.parent` lần 2 lên thư mục gốc của repo, giúp chạy `pytest` từ bất kỳ thư mục làm việc nào cũng tìm đúng `configs/freeze.yaml`.
* **`pytest.approx(0.64)` :** So sánh số thực dấu phẩy động với dung sai tương đối mặc định $10^{-6}$, tránh lỗi biểu diễn nhị phân IEEE-754.
* **Bộ ba kiểm tra `e3_sensitivity_seeds` :**
  1. `len(...) == 30`: Đủ 30 hạt giống.
  2. `len(set(...)) == 30`: Khi ép sang `set` (loại trùng) vẫn còn đủ 30 phần tử $\Rightarrow$ chứng minh không có hạt giống nào bị gõ trùng lặp!
  3. `cfg["e3_sensitivity_seeds"][:5] == [101, 202, 303, 404, 505]`: Khóa chặt tiền đề để bộ nhớ đệm `cached_by_seed` trong `exp/e3.py` tái sử dụng hợp lệ 5 hạt giống đóng băng đầu tiên.

---

### B.2 Khối 2 : Kiểm Thử Bộ Sinh `S2` & Định Lý Tuyến Tính `compute_normalized_auc`

#### 1. Trích đoạn code gốc ([test_e3.py:L41–L74](../../../tests/test_e3.py#L41-L74))


```python
def test_s2_generator_determinism_distribution_and_golden_zero_false_alarms() -> None:
    """Verify S2 random-cut generator is deterministic, covers 1..3 interrupts, and yields 0 false alarms."""
    for wf_idx, wf in enumerate(("A", "B")):
        inputs = generate_inputs(wf, 10, seed=20261207 + wf_idx * 100)
        s_a = generate_s2_schedules(wf, inputs, budget=60, seed=101)
        s_b = generate_s2_schedules(wf, inputs, budget=60, seed=101)
        assert s_a == s_b
        assert len(s_a) == 60
        assert {sc.n_interrupts for sc in s_a} == {1, 2, 3}
        for sc in s_a:
            assert sc.strategy == "S2"
            assert list(sc.cut_chain) == sorted(sc.cut_chain)
            if sc.n_interrupts == 1:
                assert sc.mr_name in ("MR1", "MR3", "MR4", "MR5")
                assert len(sc.cut_chain) == 1
            else:
                assert sc.mr_name == "MR2"
                assert len(sc.cut_chain) == sc.n_interrupts
            assert execute_mr_schedule(sc, norm_level="N3").killed == 0


def test_compute_normalized_auc_bounds_and_linearity() -> None:
    """Verify normalized trapezoidal AUC bounds and linearity across checkpoints."""
    cps = [10, 25, 50, 100, 300]
    assert compute_normalized_auc([0.0, 0.0, 0.0, 0.0, 0.0], cps, 300) == 0.0
    assert compute_normalized_auc([1.0, 1.0, 1.0, 1.0, 1.0], cps, 300) == pytest.approx(295.0 / 300.0)

    c1 = [0.5, 0.8, 1.0, 1.0, 1.0]
    c2 = [0.2, 0.6, 0.9, 1.0, 1.0]
    c_mean = [statistics.mean((a, b)) for a, b in zip(c1, c2)]
    auc_mean_curves = compute_normalized_auc(c_mean, cps, 300)
    mean_aucs = statistics.mean((compute_normalized_auc(c1, cps, 300), compute_normalized_auc(c2, cps, 300)))
    assert auc_mean_curves == pytest.approx(mean_aucs)

```
#### 2. Giải phẫu Cú pháp & Ý nghĩa Kiểm thử

* **So sánh đẳng thức trực tiếp giữa hai danh sách dataclass `assert s_a == s_b` :** Nhờ `InterruptionSchedule` gắn `@dataclass(frozen=True)`, Python tự sinh phép so sánh `==` đối chiếu từng trường của cả 60 phần tử (kể cả `clock_seed`, `cut_chain`, `input_data`), chứng minh tính tái lập tuyệt đối khi truyền cùng `seed=101`.
* **Set comprehension `{sc.n_interrupts for sc in s_a} == {1, 2, 3}` :** Xác nhận trong 60 lịch sinh ra xuất hiện đủ cả 3 chế độ ngắt `1`, `2`, và `3` lần, đồng thời kiểm tra hợp đồng phân nhánh `n_interrupts == 1` $\leftrightarrow$ `MR1/3/4/5` và `n_interrupts in {2, 3}` $\leftrightarrow$ `MR2`, cũng như chạy thực tế toàn bộ `60 × 2 = 120` lịch này trên Golden SUT đạt `killed == 0` .
* **Kiểm chứng trần `295.0 / 300.0` và tính chất giao hoán Tuyến tính :** Khẳng định đường toàn `0.0` có `AUC == 0.0`, đường toàn `1.0` có `AUC == 295/300`, và `AUC` của đường trung bình `c_mean` khớp chính xác trung bình cộng hai `AUC` thành phần.

---

### B.3 Khối 3 : Kiểm Thử Tích Hợp Toàn Phần `run_e3` — Lũy Đẳng, Đơn Điệu & Bảo Toàn `E1/E2`

#### 1. Trích đoạn code gốc ([test_e3.py:L76–L167](../../../tests/test_e3.py#L76-L167))


```python
def test_run_e3_monotonicity_idempotence_and_preserves_e1_e2(tmp_path: Path) -> None:
    """Running run_e3 twice preserves E1/E2 rows, keeps curves monotonic, and yields identical CSVs."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    figs_dir = tmp_path / "figs"
    init_runs_csv(runs_csv)

    dummy_rows = [
        RunRecord(
            exp="E1",
            workflow="A",
            mutant_id="",
            config="full",
            strategy="exhaustive",
            seed=20261207,
            schedule_id="e1_dummy",
            cut_k="1",
            cut_class="start",
            n_interrupts=1,
            killed=0,
            mr_violated="",
            diff_fields="",
            runs_to_kill=0,
            time_ms=0.1,
            norm_level="N3",
            noise_level="Z0",
        ),
        RunRecord(
            exp="E2",
            workflow="B",
            mutant_id="M03_B",
            config="MR",
            strategy="S1",
            seed=20261407,
            schedule_id="e2_dummy",
            cut_k="2",
            cut_class="pre-effect",
            n_interrupts=1,
            killed=1,
            mr_violated="MR1",
            diff_fields="items",
            runs_to_kill=2,
            time_ms=0.2,
            norm_level="N3",
            noise_level="Z0",
        ),
    ]
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for rec in dummy_rows:
            writer.writerow(rec.to_row())

    res1 = run_e3(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap1 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in (
            "e3.csv",
            "e3_by_mutant.csv",
            "e3_stats.csv",
            "e3_sensitivity_30seeds.csv",
            "e3_sensitivity_by_mutant.csv",
            "e3_sensitivity_by_seed.csv",
            "e3_sensitivity_stats.csv",
        )
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows1 = list(csv.reader(handle))

    res2 = run_e3(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap2 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in snap1
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows2 = list(csv.reader(handle))

    assert res1["n_valid_mutants"] == res2["n_valid_mutants"] >= 20
    assert snap1 == snap2
    assert len(rows1) == len(rows2) == 1 + 2 + res1["n_records"]
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows2)
    assert any(r[0] == "E1" and r[6] == "e1_dummy" for r in rows2[1:])
    assert any(r[0] == "E2" and r[6] == "e2_dummy" for r in rows2[1:])

    for r in res1["summary_rows"] + res1["by_mutant_rows"]:
        vals = [r["kr_10"], r["kr_25"], r["kr_50"], r["kr_100"], r["kr_300"]]
        assert vals == sorted(vals), f"Non-monotonic curve in {r}"

    pdf_path = figs_dir / "e3_kill_curve.pdf"
    png_path = figs_dir / "e3_kill_curve.png"
    assert pdf_path.exists() and pdf_path.stat().st_size > 1000
    assert png_path.exists() and png_path.stat().st_size > 1000

```
#### 2. Giải phẫu Cú pháp `tmp_path` Fixture & 5 Bất Biến Tích Hợp

* **Fixture dựng sẵn `tmp_path: Path` của `pytest` :** Khi khai báo tham số tên `tmp_path`, `pytest` tự động cấp phát một thư mục tạm sạch riêng cho bài test này (và tự dọn rác sau khi chạy xong). Nhờ vậy bài test chạy thật 100% pipeline `run_e3` (cả 5 seeds lẫn 30 seeds!) mà không ghi đè lên `data/runs.csv`, `tables/`, hay `figs/` thật của dự án.
* **5 bất biến được chứng minh bằng thực nghiệm hai lần chạy `res1` và `res2`:**
  1. **Khớp từng ký tự (`assert snap1 == snap2`, ``):** Toàn bộ nội dung văn bản của **cả 7 file bảng CSV** không có cột `time_ms` nên lần chạy thứ 2 khớp **từng byte 100%** với lần chạy thứ 1!
  2. **Lũy đẳng không nhân đôi dòng :** Tổng số dòng trong `runs.csv` sau 1 lần chạy và sau 2 lần chạy đều bằng đúng `1 (header) + 2 (dummy E1 & E2) + 3062 (n_records) = 345` dòng.
  3. **Bảo toàn dữ liệu thực nghiệm khác :** Hai dòng mồi `e1_dummy` và `e2_dummy` vẫn còn nguyên vẹn sau khi `rewrite_runs_csv_for_exp` quét ghi lại khối `E3`.
  4. **Đơn điệu đường cong :** Mẹo viết `assert vals == sorted(vals)` cực gọn trong Python để kiểm tra một danh sách 5 phần tử `[kr_10..kr_300]` tăng không giảm!
  5. **Xuất đồ thị hợp lệ :** `path.stat.st_size > 1000` xác nhận cả file `.pdf` lẫn `.png` đều đã được kết xuất thật sự (> 1 KB), không phải file rỗng 0 byte.

---

### B.4 Khối 4 : Kiểm Thử Vệ Sinh Đường Dẫn Tài Liệu & Cấm Đồng Hồ Thực / RNG Toàn Cục

#### 1. Trích đoạn code minh họa ([test_e3.py:L1–L189](../../../tests/test_e3.py#L1-L189))

*(Lưu ý vệ sinh đường dẫn: Trong mã nguồn gốc tại `` và ``, hằng chuỗi kiểm tra là tiền tố thư mục người dùng mặc định trên macOS; dưới đây ký hiệu đại diện bằng `<user-home>/` để bản thân tài liệu hướng dẫn này cũng tuyệt đối không chứa chuỗi đường dẫn cá nhân.)*


[Nguồn hiện hành tests/test_e3.py](../../../tests/test_e3.py#L169-L189)


```python
def test_e3_docs_and_code_hygiene() -> None:
    """Verify E3 docs have no /Users/ paths and all code modules remain wall-clock/RNG clean."""
    for md_path in (
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "docs" / "E3_Results_Summary.md",
        PROJECT_ROOT / "docs" / "E3_Giai_Thich_Chi_Tiet.md",
    ):
        text = md_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found /Users/ path in {md_path}"

    forbidden_patterns = (
        re.compile(r"datetime\.now\("),
        re.compile(r"\btime\.time\("),
        re.compile(r"\btime\.sleep\("),
        re.compile(r"\brandom\.(?:random|randint|choice|choices|sample|shuffle|uniform|gauss)\("),
    )
    for folder in ("sut", "mr", "gen", "mut", "base", "exp"):
        for py_file in sorted((PROJECT_ROOT / folder).glob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            for pat in forbidden_patterns:
                assert pat.search(text) is None, f"Forbidden call {pat.pattern} in {py_file}"
```

Các test dùng tmp_path để kiểm tra thực nghiệm chạy lại và bảo toàn dòng của E khác. Không đồng nhất việc toàn bộ pytest qua với chứng minh mọi đầu vào đều đúng. Các phản ví dụ mới về oracle tồn kho, unauthorized mutation, retry bù commit bị mất và receipt bị đổi ở Restore lần hai được kiểm tra riêng tại tests/test_audit_regressions.py.
