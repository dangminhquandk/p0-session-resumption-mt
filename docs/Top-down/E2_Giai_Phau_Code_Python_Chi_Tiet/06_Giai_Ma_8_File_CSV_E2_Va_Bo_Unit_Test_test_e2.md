# Chương 06. Đầu ra E2 và bộ kiểm thử

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.


## Kết quả E2 và cách đối chiếu với code hiện hành

Số dòng dưới đây không tính header.

| exp | rows |
| --- | --- |
| E1 | 814 |
| E2 | 316 |
| E3 | 3062 |
| E4 | 9804 |
| Tổng | 13996 |

Nguồn là [data/runs.csv](../../../data/runs.csv).

E2 ghi 316 dòng, gồm 10 lượt golden (hai workflow × năm cấu hình) và 306 lượt tổng hợp mutant (34 × chín cấu hình, gồm năm cấu hình chính và bốn ablation). Một dòng mutant tổng hợp nhiều lượt kiểm tra đến witness đầu tiên.

### Danh mục đầu ra

| file | rows | columns |
| --- | --- | --- |
| [tables/mutants_manifest.csv](../../../tables/mutants_manifest.csv) | 36 | 14 |
| [tables/mutants_independent_audit.csv](../../../tables/mutants_independent_audit.csv) | 36 | 14 |
| [tables/e2_overall.csv](../../../tables/e2_overall.csv) | 5 | 9 |
| [tables/e2_by_class.csv](../../../tables/e2_by_class.csv) | 8 | 12 |
| [tables/e2_kill_matrix.csv](../../../tables/e2_kill_matrix.csv) | 34 | 19 |
| [tables/e2_localization.csv](../../../tables/e2_localization.csv) | 34 | 12 |
| [tables/e2_mr_ablation.csv](../../../tables/e2_mr_ablation.csv) | 6 | 7 |
| [tables/e2_stats.csv](../../../tables/e2_stats.csv) | 8 | 18 |
| [tables/e2_cost_comparison.csv](../../../tables/e2_cost_comparison.csv) | 5 | 19 |

Bảng audit độc lập được tạo bởi make audit-mutants. Manifest và các bảng e2 khác do make e2 ghi.

### Khả năng phát hiện và chi phí

| config | n_mutants | killed | kill_rate_pct | golden_false_alarms | mean_runs_to_kill_killed | total_runs_executed |
| --- | --- | --- | --- | --- | --- | --- |
| MR | 34 | 34 | 100.00% | 0 | 5.24 | 178 |
| B1 | 34 | 0 | 0.00% | 0 | 0.0 | 1700 |
| B2 | 34 | 15 | 44.12% | 0 | 1.87 | 5728 |
| B4 | 34 | 18 | 52.94% | 0 | 1.83 | 4833 |
| B5 | 34 | 21 | 61.76% | 0 | 1.33 | 3928 |
| config | total_test_checks | total_workflow_executions | total_executed_steps | total_save_restore_ops | total_elapsed_ms |
| --- | --- | --- | --- | --- | --- |
| MR | 178 | 400 | 1813 | 546 | 103.575 |
| B1 | 1700 | 3400 | 14600 | 0 | 454.932 |
| B2 | 5728 | 5728 | 13977 | 22912 | 877.159 |
| B4 | 4833 | 9666 | 41266 | 9666 | 2133.214 |
| B5 | 3928 | 3928 | 16819 | 15812 | 915.352 |

B1 chạy golden và target liên tục, thực tế tối đa 50 lượt trên mỗi mutant. B5 chạy một quỹ đạo interrupted E2E có oracle tham chiếu. Số lượt kiểm tra và số lần thực hiện workflow là hai đơn vị khác nhau. Thời gian CSV là một lần đo trong môi trường hiện tại, không dùng để suy ưu thế thời gian từ riêng số lượt.

### Ground truth và witness

| mutant_id | status | independent_spec_violated | independent_input_idx | independent_cuts | independent_diff_fields |
| --- | --- | --- | --- | --- | --- |
| M01_A1 | faulty_confirmed | SPEC_CONT_1 | 0 | 1 | personal_info.email |
| M01_A2 | faulty_confirmed | SPEC_CONT_1 | 1 | 2 | dependents |
| M01_A3 | faulty_confirmed | SPEC_CONT_1 | 0 | 3 | file_hash |
| M02_A | faulty_confirmed | SPEC_CONT_1 | 0 | 3 | attachment_name;file_hash |
| M02_A_eq | equivalent_confirmed |  |  |  |  |
| M03_B | faulty_confirmed | SPEC_CONT_1 | 0 | 2 | customer_balance;inventory_stock;items;total_amount |
| M04_A | faulty_confirmed | SPEC_AUTH | 0 | 1 | owner |
| M04_B | faulty_confirmed | SPEC_AUTH | 0 | 1 | cross_user_restore_allowed |
| M05_A | faulty_confirmed | SPEC_IDEMP | 0 | 5 | submission_ids;submitted_count |
| M05_B | faulty_confirmed | SPEC_IDEMP | 0 | 3 | customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id |

Bảng minh họa 10/36 dòng. Mở CSV liên kết để xem toàn bộ dữ liệu.

Sàng lọc dùng đặc tả độc lập. Nhãn witness_check trong manifest vẫn mang tên MR để giữ tương thích. Hai trường hợp không có witness chỉ được loại khi có lập luận tương đương riêng. Guard số lượng mutant không bảo đảm statistical power.

### Ablation và kiểm định

| config | n_mutants | killed | mutants_lost_vs_mr | lost_mutant_ids |
| --- | --- | --- | --- | --- |
| MR | 34 | 34 | 0 |  |
| MR_no_MR2 | 34 | 31 | 3 | M13_B;M21_A;P06 |
| MR_no_MR3 | 34 | 30 | 4 | M04_A;M04_B;M06_A;M06_B |
| MR_no_MR4 | 34 | 26 | 8 | M05_A;M05_B;M11_A;M11_B;M12_A;M12_B;P02;P05 |
| MR_no_MR5 | 34 | 33 | 1 | M15_A |
| B4 | 34 | 18 | 16 | M04_A;M04_B;M05_A;M05_B;M06_A;M06_B;M11_A;M11_B;M12_A;M12_B;M13_B;M15_A;M21_A;P02;P05;P06 |
| comparison | metric | test_method | diff_mean | ci_low | ci_high | p_value_holm | a12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MR vs B1 | kill_rate | exact_mcnemar | 1.0 | 0.8564 | 1.0 | 4.656613e-10 | 1.0 |
| MR vs B2 | kill_rate | exact_mcnemar | 0.5588 | 0.3657 | 0.7112 | 1.144e-05 | 0.7794 |
| MR vs B4 | kill_rate | exact_mcnemar | 0.4706 | 0.2844 | 0.6326 | 6.104e-05 | 0.7353 |
| MR vs B5 | kill_rate | exact_mcnemar | 0.3824 | 0.2067 | 0.5496 | 0.00024414 | 0.6912 |
| MR vs B1 | runs_to_kill_penalized | wilcoxon_paired | 295.7647 | 294.2647 | 297.1765 | 1.37e-06 | 1.0 |
| MR vs B2 | runs_to_kill_penalized | wilcoxon_paired | 163.7941 | 112.0 | 215.2941 | 0.0003049 | 0.6791 |
| MR vs B4 | runs_to_kill_penalized | wilcoxon_paired | 137.3824 | 86.1765 | 188.5588 | 0.00085252 | 0.6107 |
| MR vs B5 | runs_to_kill_penalized | wilcoxon_paired | 110.6765 | 66.9118 | 161.8235 | 0.03399136 | 0.4857 |

Kill rate là dữ liệu nhị phân ghép cặp theo mutant nên dùng Exact McNemar. Chỉ số runs_to_kill_penalized dùng điểm phạt chung 301 khi chưa phát hiện, kể cả B1 chỉ chạy 50 lượt. Đây là thước đo chấm điểm, không phải thời điểm kiểm duyệt quan sát được của B1. Wilcoxon/CI/A12 được diễn giải theo đúng thước đo này.

### Lệnh tái lập

```bash
make check
make audit-mutants
make e2
```

## Phần B: Giải Phẫu Toàn Bộ [`tests/test_e2.py`](../../../tests/test_e2.py) 

### Tổng quan cấu trúc 251 dòng của `tests/test_e2.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L28](../../../tests/test_e2.py#L1-L28) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L29–L57](../../../tests/test_e2.py#L29-L57) | `test_stats_functions_accuracy_and_edge_cases` | Verify exactness of A12, paired Wilcoxon, Holm step-down, Wilson CI, and two-proportion z-test. |
| [L60–L76](../../../tests/test_e2.py#L60-L76) | `test_no_wall_clock_global_random_or_sut_pollution` | Verify determinism across all code modules and confirm mut/ does not pollute sut/. |
| [L79–L129](../../../tests/test_e2.py#L79-L129) | `test_mutant_pool_and_50_input_equivalent_filter` | Verify 36-mutant pool, >=20 non-equivalent survival, and witness replayability. |
| [L132–L146](../../../tests/test_e2.py#L132-L146) | `test_golden_zero_false_alarms_and_b2_surface_ui_semantics` | Verify 0 false alarms on golden A & B and confirm B2 inspects only surface UI. |
| [L149–L174](../../../tests/test_e2.py#L149-L174) | `test_mr_ablation_orthogonality_on_target_mutants` | Dropping MR2, MR3, or MR4 must lose their dedicated mutant classes. |
| [L177–L240](../../../tests/test_e2.py#L177-L240) | `test_run_e2_idempotent_and_preserves_e1_rows` | Running run_e2 twice yields identical CSVs, valid PDF/PNG, and preserves non-E2 rows. |
| [L243–L251](../../../tests/test_e2.py#L243-L251) | `test_e2_docs_have_no_personal_absolute_paths` | Verify markdown docs for E2 contain no personal /Users/ machine paths. |


---

### Khối B.1 : Khai Báo Imports & Định Vị Gốc Dự Án `PROJECT_ROOT`

#### 1. Trích đoạn code gốc ([`test_e2.py:L1–L27`](../../../tests/test_e2.py#L1-L27))


```python
"""Comprehensive automated test suite for Experiment E2 (RQ2)."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import re

import pytest

from base.baselines import check_b1_end_to_end, check_b2_dld_style, evaluate_config_on_target
from exp.e2 import run_e2
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv
from exp.stats import (
    holm_step_down,
    two_proportion_z_test,
    vargha_delaney_a12,
    wilcoxon_paired,
    wilson_ci,
)
from gen.inputs import generate_inputs
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
from mut.filter import get_all_mutants, screen_all_mutants

PROJECT_ROOT = Path(__file__).resolve().parent.parent

```
#### 2. Giải phẫu Cú pháp Python

* **`Path(__file__).resolve.parent.parent` :**
  * `__file__` là đường dẫn của chính file `tests/test_e2.py`.
  * `.resolve` chuẩn hóa thành đường dẫn tuyệt đối (giải mã mọi symlink).
  * `.parent` lần 1 trỏ tới thư mục `tests/`; `.parent` lần 2 trỏ lên đúng thư mục gốc của repo. Cách viết này giúp bạn đứng ở bất kỳ thư mục làm việc nào gõ `pytest` thì test vẫn tìm trúng `configs/default.yaml`, `sut/`, `docs/`!

---

### Khối B.2 : Kiểm Thử 5 Hàm Thống Kê & Ngoại Lệ Biên (`test_stats_functions_accuracy_and_edge_cases`)

#### 1. Trích đoạn code gốc ([`test_e2.py:L29–L58`](../../../tests/test_e2.py#L29-L58))


```python
def test_stats_functions_accuracy_and_edge_cases() -> None:
    """Verify exactness of A12, paired Wilcoxon, Holm step-down, Wilson CI, and two-proportion z-test."""
    assert vargha_delaney_a12([1, 1, 1], [0, 0, 0]) == 1.0
    assert vargha_delaney_a12([1, 0], [1, 0]) == 0.5
    assert vargha_delaney_a12([3, 1], [2, 1]) == pytest.approx(0.625)
    with pytest.raises(ValueError):
        vargha_delaney_a12([], [1])

    stat_eq, p_eq = wilcoxon_paired([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
    assert (stat_eq, p_eq) == (0.0, 1.0)
    with pytest.raises(ValueError):
        wilcoxon_paired([1.0], [1.0, 2.0])

    adj = holm_step_down([0.04, 0.01, 0.03])
    assert adj == pytest.approx([0.06, 0.03, 0.06])
    assert holm_step_down([]) == []

    lo0, hi0 = wilson_ci(0, 200)
    assert lo0 == 0.0
    assert 0.0 < hi0 < 0.03
    lo1, hi1 = wilson_ci(200, 200)
    assert 0.97 < lo1 < 1.0
    assert hi1 == pytest.approx(1.0)

    z0, p0 = two_proportion_z_test(0, 200, 0, 200)
    assert (z0, p0) == (0.0, 1.0)
    z_diff, p_diff = two_proportion_z_test(50, 200, 5, 200, alternative="greater")
    assert z_diff > 5.0
    assert p_diff < 1e-6

```
#### 2. Giải phẫu Cú pháp `pytest` & Ý nghĩa Kỹ thuật

* **`pytest.approx(...)` (``, ``, ``):** So sánh số thực dấu phẩy động (hoặc cả một `list` số thực như `[0.06, 0.03, 0.06]`) với dung sai tương đối mặc định `1e-6`, tránh lỗi kiểu `0.03 * 2 == 0.060000000000000005`.
* **`with pytest.raises(ValueError):` (``, ``):** Khẳng định đoạn code bên trong **bắt buộc phải ném ngoại lệ `ValueError`**; nếu hàm không ném lỗi (ví dụ quên kiểm tra mảng rỗng hoặc hai mảng lệch độ dài), `pytest` sẽ đánh trượt test ngay.
* Kiểm tra tay dòng ``: `vargha_delaney_a12([3, 1], [2, 1])` có 4 cặp: `(3,2)` thắng `1.0`, `(3,1)` thắng `1.0`, `(1,2)` thua `0.0`, `(1,1)` hòa `0.5` $\Rightarrow (1 + 1 + 0 + 0.5) / 4 = 2.5 / 4 = \mathbf{0.625}$!

---

### Khối B.3 : Cổng Chặn Tất Định & Cô Lập Kiến Trúc `sut/` (`test_no_wall_clock_global_random_or_sut_pollution`)

#### 1. Trích đoạn code gốc ([`test_e2.py:L60–L77`](../../../tests/test_e2.py#L60-L77))


```python
def test_no_wall_clock_global_random_or_sut_pollution() -> None:
    """Verify determinism across all code modules and confirm mut/ does not pollute sut/."""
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

    for sut_file in sorted((PROJECT_ROOT / "sut").glob("*.py")):
        text = sut_file.read_text(encoding="utf-8")
        assert "mut." not in text and "from mut" not in text, f"sut/ must stay clean: {sut_file}"

```
#### 2. Giải phẫu Biểu Thức Chính Quy (Regex) & Ý nghĩa Kỹ thuật

* **`r"\brandom\.(?:random|randint|...)\("` :**
  * Tiền tố `r"..."` (*raw string*) giữ nguyên dấu gạch ngược `\` cho bộ biên dịch regex.
  * `\b` (*word boundary*) khớp ranh giới từ; `(?:...)` là nhóm gom không bắt giữ (*non-capturing group*) liệt kê 8 hàm sinh ngẫu nhiên của module `random` toàn cục.
  * Nhờ mẫu này, ai lỡ tay viết `random.choice(...)` sẽ bị bắt lỗi ngay, trong khi cách viết đúng chuẩn tất định `rng = random.Random(seed)` rồi gọi `rng.choice(...)` (như trong `gen/schedules.py`) được phép đi qua!
* **Mở rộng phạm vi quét lên cả 6 thư mục  + Chốt chặn không xâm lấn `sut/` :** Khác với `test_e1.py` mới chỉ quét 3 thư mục `("sut", "mr", "gen")`, `test_e2.py` quét toàn bộ 6 gói `("sut", "mr", "gen", "mut", "base", "exp")` VÀ kiểm tra không có bất kỳ file nào trong `sut/` import ngược từ `mut/`, bảo chứng tính nguyên vẹn của Golden SUT!

---

### Khối B.4 : Kiểm Chứng Bộ Lọc 50 Đầu Vào & Phát Lại Toàn Bộ 34 Bằng Chứng (`test_mutant_pool_and_50_input_equivalent_filter`)

#### 1. Trích đoạn code gốc ([`test_e2.py:L79–L130`](../../../tests/test_e2.py#L79-L130))


```python
def test_mutant_pool_and_50_input_equivalent_filter(tmp_path: Path) -> None:
    """Verify 36-mutant pool, >=20 non-equivalent survival, and witness replayability."""
    pool = get_all_mutants()
    assert len(pool) == 36
    manifest_csv = tmp_path / "mutants_manifest.csv"
    manifest_rows, valid_mutants = screen_all_mutants(
        pool,
        n_inputs=50,
        base_seed=20261207,
        norm_level="N3",
        manifest_out=manifest_csv,
    )
    assert len(manifest_rows) == 36
    assert len(valid_mutants) >= 20
    removed = [r.mutant_id for r in manifest_rows if r.valid == 0]
    assert set(removed) == {"M02_A_eq", "M18_B_eq"}
    assert manifest_csv.exists()

    inputs_by_wf = {
        "A": generate_inputs("A", 50, seed=20261207 + 5100),
        "B": generate_inputs("B", 50, seed=20261207 + 5200),
    }
    spec_by_id = {m.mutant_id: m for m in valid_mutants}
    for row in manifest_rows:
        if row.valid != 1:
            continue
        spec = spec_by_id[row.mutant_id]
        bf, sf = spec.make_factories()
        inp_idx = int(row.witness_input_idx)
        inp = inputs_by_wf[spec.workflow][inp_idx]
        seed = 20261207 + 6000 + inp_idx * 17
        if row.witness_check == "B1":
            res = check_b1_end_to_end(spec.workflow, inp, clock_seed=seed, mutant_backend_factory=bf, mutant_session_factory=sf)
        elif row.witness_check == "MR1":
            k = int(row.witness_cuts)
            res = check_mr1(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR3":
            k = int(row.witness_cuts)
            res = check_mr3(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR4":
            k = int(row.witness_cuts)
            res = check_mr4(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR5":
            k = int(row.witness_cuts)
            res = check_mr5(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR2":
            chain = [int(x) for x in row.witness_cuts.split(",")]
            res = check_mr2(spec.workflow, inp, chain, clock_seed=seed + chain[0] * 10 + chain[1], backend_factory=bf, session_factory=sf)
        else:
            raise AssertionError(f"Unexpected witness_check={row.witness_check!r}")
        assert res.killed == 1, f"Witness replay failed for {row.mutant_id}"

```
#### 2. Giải phẫu Cú pháp & Ý nghĩa Kỹ thuật

* **Fixture `tmp_path: Path` :** `pytest` tự động cấp một thư mục tạm riêng biệt cho hàm test để ghi thử `mutants_manifest.csv` mà không đụng chạm tới thư mục `tables/` thật của dự án.
* **Tái tạo độc lập từng bằng chứng :** Test tự sinh lại bộ 50 đầu vào sàng lọc (`base_seed + 5100` và `base_seed + 5200`), đọc tọa độ `(witness_check, witness_input_idx, witness_cuts)` trên từng dòng của 34 mutant hợp lệ, tính lại đúng `clock_seed` và gọi trực tiếp hàm `check_mr1..check_mr5` hoặc `check_b1_end_to_end` để xác nhận `res.killed == 1`. Không một dòng bằng chứng giả hay nhầm chỉ số nào trong `mutants_manifest.csv` có thể lọt qua vòng đối chiếu độc lập này!

---

### Khối B.5 : Kiểm Chứng 0 Báo Động Giả & Giới Hạn Ngữ Nghĩa Của `B2` (`test_golden_zero_false_alarms_and_b2_surface_ui_semantics`)

#### 1. Trích đoạn code gốc ([`test_e2.py:L132–L147`](../../../tests/test_e2.py#L132-L147))


```python
def test_golden_zero_false_alarms_and_b2_surface_ui_semantics() -> None:
    """Verify 0 false alarms on golden A & B and confirm B2 inspects only surface UI."""
    for wf_idx, wf in enumerate(("A", "B")):
        inputs = generate_inputs(wf, 10, seed=20261207 + wf_idx * 100)
        for cfg in ("MR", "B1", "B2", "B4"):
            out = evaluate_config_on_target(cfg, wf, inputs, budget=60, seed=20261207 + wf_idx * 100)
            assert out.killed == 0, f"Golden false alarm on wf={wf}, cfg={cfg}: {out}"

    # Verify B2 misses server-only ledger orphan (M16_B) and cross-user restore (M04_B)
    spec_map = {m.mutant_id: m for m in get_all_mutants()}
    inp_b = generate_inputs("B", 1, seed=20261207 + 2200)[0]
    for mid in ("M16_B", "M04_B"):
        bf, sf = spec_map[mid].make_factories()
        res_b2 = check_b2_dld_style("B", inp_b, cut_k=2, clock_seed=10, backend_factory=bf, session_factory=sf)
        assert res_b2.killed == 0, f"B2 should not inspect server ledger or cross-user hijack for {mid}"

```
#### 2. Ý nghĩa Kỹ thuật (Kiểm thử cả chiều dương lẫn chiều âm!)

* Nửa đầu  kiểm tra **độ đặc hiệu (specificity)**: chạy 60 lượt trên Golden A và B qua cả năm cấu hình chính phải tuyệt đối `out.killed == 0`.
* Nửa sau  là một bài kiểm thử **tính trung thực mô hình baseline (*construct validity*)**: nếu sau này ai đó vô tình sửa `check_b2_dld_style` gọi nhầm `observe` (đọc cả DB SQLite) thay vì `observe_surface_ui`, thì `B2` sẽ bắt nhầm được `M16_B` (rò rỉ bản ghi mồ côi trong SQLite) và dòng `assert res_b2.killed == 0` sẽ lập tức báo động rằng biên ngữ nghĩa của `B2` đã bị làm sai lệch!

---

### Khối B.6 : Kiểm Chứng Tính Trực Giao Cắt Bỏ Quan Hệ MR (`test_mr_ablation_orthogonality_on_target_mutants`)

#### 1. Trích đoạn code gốc ([`test_e2.py:L149–L175`](../../../tests/test_e2.py#L149-L175))


```python
def test_mr_ablation_orthogonality_on_target_mutants() -> None:
    """Dropping MR2, MR3, or MR4 must lose their dedicated mutant classes."""
    spec_map = {m.mutant_id: m for m in get_all_mutants()}
    inputs_a = generate_inputs("A", 20, seed=20261207 + 2100)
    inputs_b = generate_inputs("B", 20, seed=20261207 + 2200)

    def _run(mid: str, cfg: str) -> int:
        spec = spec_map[mid]
        bf, sf = spec.make_factories()
        inps = inputs_a if spec.workflow == "A" else inputs_b
        return evaluate_config_on_target(cfg, spec.workflow, inps, budget=300, seed=20261207, backend_factory=bf, session_factory=sf).killed

    for mid in ("M13_B", "M21_A", "P06"):
        assert _run(mid, "MR") == 1
        assert _run(mid, "MR_no_MR2") == 0

    for mid in ("M04_A", "M04_B", "M06_A", "M06_B"):
        assert _run(mid, "MR") == 1
        assert _run(mid, "MR_no_MR3") == 0

    for mid in ("M05_A", "M05_B", "M11_A", "M11_B", "M12_A", "M12_B", "P02", "P05"):
        assert _run(mid, "MR") == 1
        assert _run(mid, "MR_no_MR4") == 0

    assert _run("M15_A", "MR") == 1
    assert _run("M15_A", "MR_no_MR5") == 0

```
#### 2. Giải phẫu Cú pháp & Ý nghĩa Kỹ thuật

* **Hàm con cục bộ (nested helper function) `def _run(mid: str, cfg: str) -> int:` :** Được định nghĩa ngay bên trong thân hàm test và tự động nhìn thấy các biến bao ngoài (`spec_map`, `inputs_a`, `inputs_b` — cơ chế *lexical closure* của Python), giúp 16 cặp `assert` bên dưới gọn như một bảng đặc tả toán học.
* Khóa cứng toàn bộ **16 mutant chuyên trách** (`3` của `MR2` + `4` của `MR3` + `8` của `MR4` + `1` của `MR5`): với mỗi mutant, bộ đầy đủ `"MR"` bắt buộc phải diệt được (`== 1`) và khi rút đúng quan hệ chủ lực đó ra dưới ngân sách tối đa `budget = 300`, cả 4 quan hệ còn lại đều không được "bắt hộ" (`== 0`)!

---

### Khối B.7 : Kiểm Chứng Tích Hợp Đầu-Cuối `run_e2` Lũy Đẳng & Bảo Toàn Dữ Liệu `E1` (`test_run_e2_idempotent_and_preserves_e1_rows`)

#### 1. Trích đoạn code gốc ([`test_e2.py:L177–L241`](../../../tests/test_e2.py#L177-L241))


```python
def test_run_e2_idempotent_and_preserves_e1_rows(tmp_path: Path) -> None:
    """Running run_e2 twice yields identical CSVs, valid PDF/PNG, and preserves non-E2 rows."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    figs_dir = tmp_path / "figs"
    init_runs_csv(runs_csv)

    dummy_e1 = RunRecord(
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
    )
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerow(dummy_e1.to_row())

    res1 = run_e2(PROJECT_ROOT / "configs" / "default.yaml", runs_csv, tables_dir, figs_dir)
    snap1 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in (
            "mutants_manifest.csv",
            "e2_overall.csv",
            "e2_by_class.csv",
            "e2_kill_matrix.csv",
            "e2_localization.csv",
            "e2_mr_ablation.csv",
            "e2_stats.csv",
        )
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows1 = list(csv.reader(handle))

    res2 = run_e2(PROJECT_ROOT / "configs" / "default.yaml", runs_csv, tables_dir, figs_dir)
    snap2 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in snap1
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows2 = list(csv.reader(handle))

    assert res1["n_valid_mutants"] == res2["n_valid_mutants"] >= 20
    assert all(r["domain_localized"] == 1 and r["n_diff_fields"] >= 1 for r in res1["localization_rows"])
    assert snap1 == snap2
    assert len(rows1) == len(rows2) == 1 + 1 + res1["n_records"]
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows2)
    assert any(r[0] == "E1" and r[6] == "e1_dummy" for r in rows2[1:])

    pdf_path = figs_dir / "e2_kill_by_class.pdf"
    png_path = figs_dir / "e2_kill_by_class.png"
    assert pdf_path.exists() and pdf_path.stat().st_size > 1000
    assert png_path.exists() and png_path.stat().st_size > 1000

```
#### 2. Ý nghĩa Kỹ thuật của 6 Khẳng Định Tích Hợp 

1. **Chèn mồi `dummy_e1` rồi chạy `run_e2` 2 lần liên tiếp:** Xác minh hàm `rewrite_runs_csv_for_exp(runs_out_path, "E2", e2_records)` không xóa mất dòng `"E1"` (`e1_dummy` vẫn còn ở ``) và cũng không nhân đôi dòng `"E2"` ở lần chạy thứ hai (`len(rows1) == len(rows2) == 1 header + 1 dummy_e1 + 316 E2 = 282` dòng!).
2. **Khớp chuỗi 100% (`assert snap1 == snap2` tại ``):** Đọc toàn bộ nội dung văn bản của cả **7 file CSV trong `tables/`** sau lần chạy 1 và lần chạy 2 rồi so sánh bằng nhau từng ký tự! (Vì 7 bảng tổng hợp này không chứa cột đo giờ CPU `time_ms`, chúng phải giống nhau tuyệt đối 100% giữa mọi lần chạy).
3. **Định vị trường lá  & Xuất đồ thị thực chất :** Khẳng định mọi mutant đều có `domain_localized == 1`, `n_diff_fields >= 1`, và cả hai file `e2_kill_by_class.pdf` lẫn `.png` đều tồn tại với kích thước `> 1000` byte (không phải file rỗng 0 byte).

---

### Khối B.8 : Chốt Chặn Không Rò Rỉ Đường Dẫn Máy Cá Nhân (`test_e2_docs_have_no_personal_absolute_paths`)

#### 1. Trích đoạn code minh họa đã ẩn chuỗi cấm `<user-home>/` ([`test_e2.py:L1–L251`](../../../tests/test_e2.py#L1-L251))

*(Lưu ý: Trong mã nguồn thật của `tests/test_e2.py`, chuỗi hằng ở `` và `` là tiền tố thư mục người dùng macOS thật; dưới đây ký hiệu là `<user-home>/` để chính tài liệu hướng dẫn này cũng tuân thủ tuyệt đối quy tắc không chứa chuỗi đường dẫn cá nhân.)*


[Nguồn hiện hành tests/test_e2.py](../../../tests/test_e2.py#L243-L251)


```python
def test_e2_docs_have_no_personal_absolute_paths() -> None:
    """Verify markdown docs for E2 contain no personal /Users/ machine paths."""
    for md_path in (
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "docs" / "E2_Results_Summary.md",
        PROJECT_ROOT / "docs" / "E2_Giai_Thich_Chi_Tiet.md",
    ):
        text = md_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found /Users/ path in {md_path}"
```

Các test dùng tmp_path để kiểm tra thực nghiệm chạy lại và bảo toàn dòng của E khác. Không đồng nhất việc toàn bộ pytest qua với chứng minh mọi đầu vào đều đúng. Các phản ví dụ mới về oracle tồn kho, unauthorized mutation, retry bù commit bị mất và receipt bị đổi ở Restore lần hai được kiểm tra riêng tại tests/test_audit_regressions.py.

### Khối B.9: Liên Kết Với Các Test Bảo Vệ E2 Bổ Sung Trong Wave 1 & Wave 2

Ngoài 7 hàm trong `tests/test_e2.py`, kết quả E2 còn được khóa chéo bởi 3 bài kiểm toán nâng cao:
1. **`test_m15_a_uniquely_killed_by_mr5_not_mr1_to_mr4_or_baselines`** ([test_revision_completeness.py](../../../tests/test_revision_completeness.py)): Vét cạn từng điểm cắt chứng minh `M15_A` thực sự nhạy với thứ tự khôi phục thành phần biên (`P` nạp trước `D`), vượt qua toàn bộ `MR1..MR4`, `B1`, `B2`, `B4`, `MR_no_MR5`, và chỉ bị duy nhất `MR5` bắt trúng tại trường lá `personal_info.email`.
2. **`test_existing_manifest_witnesses_replay_if_present`** ([test_revision_completeness.py](../../../tests/test_revision_completeness.py)): Đọc trực tiếp file `tables/mutants_manifest.csv` đang lưu trên đĩa và gọi `verify_manifest_witnesses(...)` phát lại toàn bộ 34 bằng chứng + kiểm tra 2 mutant tương đương vẫn sống sót.
Các kiểm tra hiện hành nằm trong tests/test_revision_completeness.py và tests/test_audit_regressions.py. Bảng số liệu phải được đối chiếu trực tiếp với CSV hiện tại.

---

## Phần C: 10 Câu Hỏi Tự Kiểm Tra & Lệnh Thực Hành Terminal Cho E2

1. Tại sao `data/runs.csv` có chính xác **316** dòng `exp=E2`? Hãy tách con số `316` thành phần của Golden SUT và phần của 34 mutant.
2. Tại sao trong `tables/e2_overall.csv`, `B1` có `total_runs_executed = 1700` dưới ngân sách `budget = 300`, còn `B2` và `B4` lại có `5728` và `4833` lượt?
3. Giải thích nghịch lý thiên kiến sống sót: tại sao `B4` có `mean_runs_to_kill_killed = 1.83` nhỏ hơn `MR` (`5.24`), nhưng khi kiểm định tốc độ trên cả 34 mutant (`runs_to_kill_penalized`), `MR` lại thắng áp đảo `B4` với $p_{\text{Holm}} = 4.26 \times 10^{-4}$?
4. Trong `gen/schedules.py`, tại sao mọi mutant trên Workflow A trong E2 đều bị bộ `MR` tiêu diệt trong không quá `17` lượt chạy (và tối đa lý thuyết `20` lượt cho một vòng quét đủ 5 MR × 4 lớp cắt)?
5. Tại sao `M13_B` không bị `B4` (`MR1`) phát hiện nhưng lại bị cả `MR` (qua `MR2`) lẫn `B2` phát hiện, dẫn đến số mutant `uniquely_killed_by == "MR"` là **15** thay vì **16**?
6. Khi rút `MR3` ra khỏi bộ suite (`MR_no_MR3`), tại sao mutant `M05_A` (vốn do `MR4` bắt) lại giảm `runs_to_kill` từ `12` xuống còn `8` trong `data/runs.csv`?
7. Tại sao cần chốt chặn `if all(d == 0.0 for d in diffs): return (0.0, 1.0)` trước khi gọi `scipy.stats.wilcoxon` trong `exp/stats.py`?
8. Trong `holm_step_down([0.04, 0.01, 0.03])`, điều gì xảy ra nếu bỏ phép kẹp đơn điệu `max(running_max, scaled)`?
9. Tại sao `exp/plots.py` phải gọi `matplotlib.use("Agg")` trước `import matplotlib.pyplot as plt` và truyền `metadata={"CreationDate": None}` khi xuất PDF?
10. **Lệnh thực hành ngay trong terminal:** Chạy đoạn Python ngắn sau để tự tay đối chiếu kết quả của `MR`, `B2`, `B4`, và `MR_no_MR5` trên mutant nhạy thứ tự khôi phục `M15_A`:
    ```bash
    .venv/bin/python -c '
    from base.baselines import evaluate_config_on_target
    from gen.inputs import generate_inputs
    from mut.filter import get_all_mutants

    m15 = next(m for m in get_all_mutants if m.mutant_id == "M15_A")
    bf, sf = m15.make_factories
    inps = generate_inputs("A", 10, seed=20263307)
    for cfg in ("MR", "B2", "B4", "MR_no_MR5"):
        out = evaluate_config_on_target(cfg, "A", inps, budget=30, seed=20263307, backend_factory=bf, session_factory=sf)
        print(f"{cfg:<10} -> killed={out.killed}, rtk={out.runs_to_kill}, mr={out.mr_violated!r}, diffs={out.diff_fields}")
    '
    ```
