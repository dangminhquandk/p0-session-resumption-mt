# Chương 04. Kiểm thử E4, tính đầy đủ của bản sửa và hồi quy

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Bảng thành phần có 24 ô cumulative và 24 ô leave-one-out. Safety có 34 mutant × ba mức nhiễu; mỗi tổ hợp tìm witness đầu tiên rồi kiểm tra golden và hợp đồng độc lập cùng lịch/seed. CSV vẫn xuất Wilson cho 102 tổ hợp và kiểm định với hằng số DLD 0,104. Đây là mô tả cách code tính; suy luận quần thể từ các quan sát lặp theo mutant cần thận trọng. DLD gốc báo tỷ lệ vi phạm giả trung bình theo ứng dụng, khác mẫu số lịch golden của P0.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E4 đánh giá 24 ô chính, 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out) và 102 tổ hợp safety trên đủ 34 mutant × Z0/Z1/Z2. Lỗi N3 được phát lại bằng oracle độc lập tại đúng lịch và seed nhiễu. Log có 9.804 dòng E4 trên tổng 13.996 dòng. N3 vẫn xác nhận 102/102 lỗi và không có báo động giả trên golden.


Pytest hiện thu thập 90 ca trên code `426dbca` (có parametrization). Bảng dưới đếm hàm test, một hàm có thể được parametrization thành nhiều ca. Các file test_wave1/test_wave2 cũ đã được thay thế bởi các mô-đun hiện tại, không còn là nguồn thực thi.

| module | lines | test_functions |
| --- | --- | --- |
| [tests/test_audit_regressions.py](../../../tests/test_audit_regressions.py) | 410 | 18 |
| [tests/test_e1.py](../../../tests/test_e1.py) | 315 | 13 |
| [tests/test_e2.py](../../../tests/test_e2.py) | 251 | 7 |
| [tests/test_e3.py](../../../tests/test_e3.py) | 189 | 5 |
| [tests/test_e4.py](../../../tests/test_e4.py) | 141 | 3 |
| [tests/test_freeze_config.py](../../../tests/test_freeze_config.py) | 36 | 1 |
| [tests/test_mr1_milestone.py](../../../tests/test_mr1_milestone.py) | 89 | 4 |
| [tests/test_mutants_and_baselines.py](../../../tests/test_mutants_and_baselines.py) | 129 | 4 |
| [tests/test_noise_schedules_and_pilot.py](../../../tests/test_noise_schedules_and_pilot.py) | 84 | 4 |
| [tests/test_paper_and_bib.py](../../../tests/test_paper_and_bib.py) | 199 | 5 |
| [tests/test_revision_completeness.py](../../../tests/test_revision_completeness.py) | 143 | 5 |
| [tests/test_schema_and_repo.py](../../../tests/test_schema_and_repo.py) | 112 | 6 |
| [tests/test_workflow_a.py](../../../tests/test_workflow_a.py) | 168 | 5 |
| [tests/test_workflow_b_sqlite.py](../../../tests/test_workflow_b_sqlite.py) | 169 | 4 |

## Phần 1: Giải Phẫu Chi Tiết [`tests/test_e4.py`](../../../tests/test_e4.py) 

### Tổng quan cấu trúc 100% dòng code của `tests/test_e4.py` (141 dòng)

| source | component | purpose |
| --- | --- | --- |
| [L1–L19](../../../tests/test_e4.py#L1-L19) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L20–L44](../../../tests/test_e4.py#L20-L44) | `test_noise_injector_determinism_and_z2_mechanisms` | Verify Z0-Z2 noise factories are 100% deterministic and Z2 injects all 4 noise mechanisms cleanly under N3. |
| [L47–L115](../../../tests/test_e4.py#L47-L115) | `test_run_e4_24_cells_safety_check_and_idempotence` | Running run_e4 twice verifies 24 cells x 400 schedules, 0 N3 false alarms, 0 masked mutants, and idempotence. |
| [L118–L141](../../../tests/test_e4.py#L118-L141) | `test_all_docs_and_code_global_hygiene` | Verify zero personal path leaks across docs/paper and zero wall-clock/global-RNG calls across Python files. |


---

### Khối 1.1 : Kiểm Chứng Bộ Tiêm Nhiễu `Z2` & Khả Năng Triệt Nhiễu Của `N3` Trên Cả 5 MR

#### 1. Trích đoạn code gốc ([tests/test_e4.py:L1–L45](../../../tests/test_e4.py#L1-L45))


```python
"""Comprehensive automated test suite for Experiment E4 (RQ4) and global hygiene."""

from __future__ import annotations

import csv
from pathlib import Path
import re

import pytest

from exp.e4 import run_e4
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv
from gen.inputs import generate_inputs
from mr.noise import make_noisy_factories
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_noise_injector_determinism_and_z2_mechanisms() -> None:
    """Verify Z0-Z2 noise factories are 100% deterministic and Z2 injects all 4 noise mechanisms cleanly under N3."""
    inp_a = generate_inputs("A", 1, seed=20261207 + 4100)[0]
    inp_b = generate_inputs("B", 1, seed=20261207 + 4200)[0]

    for wf, inp in (("A", inp_a), ("B", inp_b)):
        bf1, sf1 = make_noisy_factories("Z2", seed=12345)
        bf2, sf2 = make_noisy_factories("Z2", seed=12345)

        r1 = check_mr1(wf, inp, cut_k=1, norm_level="N0", clock_seed=77, backend_factory=bf1, session_factory=sf1)
        r2 = check_mr1(wf, inp, cut_k=1, norm_level="N0", clock_seed=77, backend_factory=bf2, session_factory=sf2)
        assert (r1.killed, r1.diff_fields) == (r2.killed, r2.diff_fields)
        assert r1.killed == 1
        assert "timestamps" in r1.diff_fields
        assert "session_token" in r1.diff_fields
        assert "nonce" in r1.diff_fields
        assert "unordered_tags" in r1.diff_fields

        # Under N3, all Z2 noise must normalize to 0 violations across MR1-MR4
        bf_n3, sf_n3 = make_noisy_factories("Z2", seed=12345)
        assert check_mr1(wf, inp, cut_k=1, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr2(wf, inp, cut_chain=[1, 3], norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr3(wf, inp, cut_k=1, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr4(wf, inp, cut_k=3, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr5(wf, inp, cut_k=1, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0

```
#### 2. Giải phẫu Kỹ thuật

* **`Path(__file__).resolve.parent.parent` :** `__file__` là đường dẫn của `tests/test_e4.py`; `.resolve` chuẩn hóa thành đường dẫn tuyệt đối, `.parent` thứ nhất lên `tests/`, `.parent` thứ hai lên thư mục gốc repo — giúp chạy `pytest` từ bất kỳ thư mục làm việc nào cũng tìm đúng `configs/freeze.yaml`.
* **Kiểm chứng kép hai mặt đối lập :**
  1. Dưới `N0`: Hai factory độc lập cùng `seed=12345` phải sinh ra kết quả giống hệt nhau `(r1.killed, r1.diff_fields) == (r2.killed, r2.diff_fields)`, bắt buộc `killed == 1` và xuất hiện đủ mặt `timestamps`, `session_token`, `nonce`, `unordered_tags` trong `diff_fields` (xác nhận `Z2` thực sự nổ nhiễu chứ không phải rỗng!).
  2. Dưới `N3`: Cùng factory `Z2` đó truyền qua **cả 5 quan hệ biến hình** (`check_mr1`, `check_mr2` đa điểm `[1, 3]`, `check_mr3`, `check_mr4` tại bước `k=3`, và `check_mr5` hoán vị thành phần) đều phải cho `killed == 0` trên cả Workflow A và B.

---

### Khối 1.2 : Kiểm Chứng Đầu-Cuối `run_e4` Hai Lần Liên Tiếp Trên `tmp_path`

#### 1. Trích đoạn code gốc ([tests/test_e4.py:L47–L116](../../../tests/test_e4.py#L47-L116))


```python
def test_run_e4_24_cells_safety_check_and_idempotence(tmp_path: Path) -> None:
    """Running run_e4 twice verifies 24 cells x 400 schedules, 0 N3 false alarms, 0 masked mutants, and idempotence."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    figs_dir = tmp_path / "figs"
    init_runs_csv(runs_csv)

    dummy_rows = [
        RunRecord("E1", "A", "", "full", "exhaustive", 1, "e1_d", "1", "start", 1, 0, "", "", 0, 0.1, "N3", "Z0"),
        RunRecord("E2", "B", "M03_B", "MR", "S1", 2, "e2_d", "2", "pre-effect", 1, 1, "MR1", "items", 2, 0.2, "N3", "Z0"),
        RunRecord("E3", "B", "M03_B", "MR", "S1", 101, "e3_d", "2", "pre-effect", 1, 1, "MR1", "items", 2, 0.2, "N3", "Z0"),
    ]
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for rec in dummy_rows:
            writer.writerow(rec.to_row())

    res1 = run_e4(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap1 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in (
            "e4.csv",
            "e4_stats.csv",
            "e4_safety_check.csv",
            "e4_component_ablation.csv",
            "e4_component_stats.csv",
        )
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows1 = list(csv.reader(handle))

    res2 = run_e4(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap2 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in snap1
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows2 = list(csv.reader(handle))

    assert res1["n_cells"] == 24
    assert res1["n_ablation_cells"] == 48
    assert res1["n_per_wf"] >= 200
    assert snap1 == snap2
    assert len(rows1) == len(rows2) == 1 + 3 + res1["n_records"]
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows2)
    assert any(r[0] == "E1" and r[6] == "e1_d" for r in rows2[1:])
    assert any(r[0] == "E2" and r[6] == "e2_d" for r in rows2[1:])
    assert any(r[0] == "E3" and r[6] == "e3_d" for r in rows2[1:])

    for cell in res1["cell_rows"]:
        assert cell["n_schedules_a"] >= 200
        assert cell["n_schedules_b"] >= 200
        assert cell["flaky_same_seed_flips"] == 0
        if cell["norm_level"] == "N3":
            assert cell["false_alarms_total"] == 0
            assert cell["wilson_ci_high"] < 0.104
            assert cell["below_dld_10_4_pct"] == 1

    assert len(res1["safety_rows"]) == 102
    assert all(r["n3_killed"] == 1 and r["masked_by_n3"] == 0 for r in res1["safety_rows"])

    pdf_path = figs_dir / "e4_false_alarms.pdf"
    png_path = figs_dir / "e4_false_alarms.png"
    abl_pdf = figs_dir / "e4_component_ablation.pdf"
    abl_png = figs_dir / "e4_component_ablation.png"
    assert pdf_path.exists() and pdf_path.stat().st_size > 1000
    assert png_path.exists() and png_path.stat().st_size > 1000
    assert abl_pdf.exists() and abl_pdf.stat().st_size > 1000
    assert abl_png.exists() and abl_png.stat().st_size > 1000

```

Các test dùng tmp_path để kiểm tra thực nghiệm chạy lại và bảo toàn dòng của E khác. Không đồng nhất việc toàn bộ pytest qua với chứng minh mọi đầu vào đều đúng. Các phản ví dụ mới về oracle tồn kho, unauthorized mutation, retry bù commit bị mất và receipt bị đổi ở Restore lần hai được kiểm tra riêng tại tests/test_audit_regressions.py.

### Khối 1.3 : Máy Quét Vệ Sinh Toàn Cục (`test_all_docs_and_code_global_hygiene`)

> [!NOTE]
Mã kiểm thử bên dưới được trích từ file hiện hành. Các literal tiền tố trong test là dữ liệu kiểm tra, không phải đường dẫn cá nhân được dùng để chạy thí nghiệm.

#### 1. Trích đoạn code (đã ký hiệu hóa 2 chuỗi tiền tố cấm tại ``, xem [tests/test_e4.py:L118–L141](../../../tests/test_e4.py#L118-L141))


```python
def test_all_docs_and_code_global_hygiene() -> None:
    """Verify zero personal path leaks across docs/paper and zero wall-clock/global-RNG calls across Python files."""
    checked_files = [
        PROJECT_ROOT / "README.md",
        *sorted((PROJECT_ROOT / "docs").glob("*.md")),
        *sorted((PROJECT_ROOT / "paper").glob("*.tex")),
        *sorted((PROJECT_ROOT / "paper").glob("*.bib")),
    ]
    for file_path in checked_files:
        text = file_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found /Users/ path in {file_path}"
        assert "/home/" not in text, f"Found /home/ path in {file_path}"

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

## Phần 2. Các cổng kiểm tra bản sửa

test_revision_completeness kiểm tra paired statistics, audit độc lập, ghép slot S1/S2_ctrl, chi phí từng MR/baseline và ma trận E4 102 tổ hợp.


### Toàn bộ mô-đun

[tests/test_revision_completeness.py L1–L143](../../../tests/test_revision_completeness.py#L1-L143)


```python
   1: """Verification tests covering all revision requirements from Nhanxet2026.12.19.docx."""
   2:
   3: from __future__ import annotations
   4:
   5: import ast
   6: import csv
   7: from pathlib import Path
   8:
   9: import pytest
  10:
  11: from base.baselines import check_b1_end_to_end, check_b2_dld_style, check_b5_interrupted_e2e_ref
  12: from exp.schema import validate_freeze_config
  13: from exp.stats import (
  14:     exact_mcnemar_test,
  15:     paired_diff_bootstrap_ci,
  16:     paired_proportion_diff_ci,
  17: )
  18: from gen.inputs import generate_inputs
  19: from gen.schedules import generate_s1_schedules, generate_s2_controlled_schedules
  20: from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
  21: from mut.independent_oracle import audit_all_mutants_independently
  22:
  23: ROOT = Path(__file__).resolve().parent.parent
  24:
  25:
  26: def test_paired_stats_exactness_and_edge_cases() -> None:
  27:     # b=0, c=0 -> p=1.0
  28:     assert exact_mcnemar_test([1, 0, 1], [1, 0, 1]) == (0, 0, 1.0)
  29:     # 13 vs 0 discordant (matches MR vs B5): two-sided p = 2 * (0.5)^13 = 0.000244140625
  30:     b, c, p = exact_mcnemar_test([1] * 34, [1] * 21 + [0] * 13, alternative="two-sided")
  31:     assert (b, c) == (13, 0)
  32:     assert p == pytest.approx(2.0 * (0.5**13))
  33:     # One-sided greater for 10 vs 0
  34:     _, _, p_gt = exact_mcnemar_test([1] * 10, [0] * 10, alternative="greater")
  35:     assert p_gt == pytest.approx(0.5**10)
  36:
  37:     # Newcombe paired CI bounds and zero-diff symmetry
  38:     diff, lo, hi = paired_proportion_diff_ci([1] * 34, [0] * 34)
  39:     assert diff == pytest.approx(1.0)
  40:     assert 0.8 < lo < 1.0 and hi == pytest.approx(1.0)
  41:     diff0, lo0, hi0 = paired_proportion_diff_ci([1] * 20, [1] * 20)
  42:     assert diff0 == 0.0 and lo0 < 0.0 < hi0
  43:
  44:     # Deterministic paired bootstrap CI
  45:     m1, bl1, bh1 = paired_diff_bootstrap_ci([2, 3, 4, 5], [1, 1, 2, 2], n_boot=1000, seed=42)
  46:     m2, bl2, bh2 = paired_diff_bootstrap_ci([2, 3, 4, 5], [1, 1, 2, 2], n_boot=1000, seed=42)
  47:     assert (m1, bl1, bh1) == (m2, bl2, bh2)
  48:     assert bl1 <= m1 <= bh1
  49:
  50:
  51: def test_independent_oracle_has_zero_mr_imports_and_confirms_34_plus_2() -> None:
  52:     oracle_path = ROOT / "mut" / "independent_oracle.py"
  53:     tree = ast.parse(oracle_path.read_text(encoding="utf-8"))
  54:     for node in ast.walk(tree):
  55:         if isinstance(node, ast.ImportFrom) and node.module:
  56:             assert "mr.relations" not in node.module
  57:         elif isinstance(node, ast.Import):
  58:             for alias in node.names:
  59:                 assert "mr.relations" not in alias.name
  60:
  61:     audit_csv = ROOT / "tables" / "mutants_independent_audit.csv"
  62:     assert audit_csv.is_file()
  63:     rows = list(csv.DictReader(audit_csv.open(encoding="utf-8")))
  64:     assert len(rows) == 36
  65:     faulty = [r for r in rows if r["status"] == "faulty_confirmed"]
  66:     equiv = [r for r in rows if r["status"] == "equivalent_confirmed"]
  67:     assert len(faulty) == 34
  68:     assert {r["mutant_id"] for r in equiv} == {"M02_A_eq", "M18_B_eq"}
  69:     assert all(r["origin_category"] == "pattern_inspired" for r in rows if r["mutant_id"].startswith("P0"))
  70:
  71:     # Live quick check via function directly
  72:     res = audit_all_mutants_independently(n_inputs=50, stress_inputs=200, base_seed=20261207)
  73:     assert res["n_faulty"] == 34 and set(res["equivalent_ids"]) == {"M02_A_eq", "M18_B_eq"}
  74:
  75:
  76: def test_s1_and_s2_controlled_exact_slot_pairing_across_30_seeds() -> None:
  77:     inputs_by_wf = {
  78:         "A": generate_inputs("A", 50, seed=20261207 + 2100),
  79:         "B": generate_inputs("B", 50, seed=20261207 + 2200),
  80:     }
  81:     seeds = [101 * i for i in range(1, 31)]
  82:     for seed in seeds:
  83:         for wf in ("A", "B"):
  84:             s1 = generate_s1_schedules(wf, inputs_by_wf[wf], budget=300, seed=seed)
  85:             s2c = generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=300, seed=seed)
  86:             assert len(s1) == len(s2c) == 300
  87:             for a, b in zip(s1, s2c):
  88:                 assert a.input_idx == b.input_idx
  89:                 assert a.mr_name == b.mr_name
  90:                 assert a.n_interrupts == b.n_interrupts
  91:                 assert a.clock_seed == b.clock_seed
  92:                 assert b.strategy == "S2_ctrl"
  93:
  94:
  95: def test_cost_accounting_exactness_across_mrs_and_baselines() -> None:
  96:     inp_a = generate_inputs("A", 1, seed=20261207 + 2100)[0]
  97:     m_a = 5 if inp_a["has_dependents"] else 4
  98:
  99:     r1 = check_mr1("A", inp_a, cut_k=1, clock_seed=7)
 100:     assert r1.workflow_executions == 2
 101:     assert r1.executed_steps == 2 * m_a
 102:     assert r1.save_ops == 1 and r1.restore_ops == 1 and r1.save_restore_ops == 2
 103:
 104:     r2 = check_mr2("A", inp_a, cut_chain=[1, 3], clock_seed=7)
 105:     assert r2.workflow_executions == 2
 106:     assert r2.executed_steps == 2 * m_a
 107:     assert r2.save_ops == 2 and r2.restore_ops == 2
 108:
 109:     r3 = check_mr3("A", inp_a, cut_k=1, clock_seed=7)
 110:     assert r3.workflow_executions == 3
 111:     assert r3.executed_steps == 2 * m_a + 1
 112:     assert r3.save_ops == 2 and r3.restore_ops == 4
 113:
 114:     r4 = check_mr4("A", inp_a, cut_k=5, clock_seed=7)
 115:     assert r4.workflow_executions == 2
 116:     assert r4.executed_steps == 2 * m_a + 2
 117:     assert r4.save_ops == 1 and r4.restore_ops == 1
 118:
 119:     r5 = check_mr5("A", inp_a, cut_k=1, clock_seed=7)
 120:     assert r5.workflow_executions == 2
 121:     assert r5.executed_steps == 2 * m_a
 122:     assert r5.save_ops == 1 and r5.restore_ops == 1
 123:
 124:     b1 = check_b1_end_to_end("A", inp_a, clock_seed=7)
 125:     assert b1.workflow_executions == 2 and b1.executed_steps == 2 * m_a and b1.save_restore_ops == 0
 126:
 127:     b2 = check_b2_dld_style("A", inp_a, cut_k=1, clock_seed=7)
 128:     assert b2.workflow_executions == 1 and b2.executed_steps == 1 and b2.save_restore_ops == 4
 129:
 130:     b5 = check_b5_interrupted_e2e_ref("A", inp_a, cut_chain=[1, 3], clock_seed=7)
 131:     assert b5.workflow_executions == 1 and b5.executed_steps == m_a and b5.save_restore_ops == 4 and b5.killed == 0
 132:
 133:
 134: def test_e4_102_cell_matrix_and_freeze_hash_intact() -> None:
 135:     safety = list(csv.DictReader((ROOT / "tables" / "e4_safety_check.csv").open(encoding="utf-8")))
 136:     assert len(safety) == 102
 137:     assert {(r["noise_level"]) for r in safety} == {"Z0", "Z1", "Z2"}
 138:     for z in ("Z0", "Z1", "Z2"):
 139:         assert len([r for r in safety if r["noise_level"] == z]) == 34
 140:     assert all(int(r["n3_killed"]) == 1 and int(r["masked_by_n3"]) == 0 for r in safety)
 141:
 142:     digest = validate_freeze_config(ROOT / "configs" / "freeze.yaml")
 143:     assert digest == "460ca27545f631aa26823a0edf7d947b5094dd196316839e0336cd19f3e2d6b9"
```

## Phần 3. Các phản ví dụ hồi quy

Các ca này kiểm tra trực tiếp oracle tồn kho fallback, thay đổi số dư khi Restore bị từ chối, retry bù commit bị mất, mất receipt ở Restore thứ hai, survivor chưa có bằng chứng và đóng gói đường dẫn có dấu cách. Mutant hồi quy không được nhập vào pool 36 mutant thực nghiệm.


### Toàn bộ mô-đun

[tests/test_audit_regressions.py L1–L410](../../../tests/test_audit_regressions.py#L1-L410)


```python
   1: """Regression tests for Wave A review fixes and Audit 2026-12-22 findings."""
   2:
   3: from __future__ import annotations
   4:
   5: import copy
   6: import csv
   7: from dataclasses import replace
   8: from pathlib import Path
   9:
  10: import pytest
  11:
  12: from base.baselines import check_b5_interrupted_e2e_ref
  13: from gen.cuts import get_valid_cuts, steps_for_input
  14: from gen.inputs import generate_inputs
  15: from mr.normalize import diff_normalized_obs, normalize_obs
  16: from mr.relations import check_idempotence, check_mr1, check_mr2, check_mr3, check_mr4
  17: from mut.filter import get_all_mutants, screen_all_mutants
  18: from mut.independent_oracle import (
  19:     _check_spec_auth,
  20:     _check_spec_cont_1,
  21:     _check_spec_idemp,
  22:     find_independent_witness,
  23: )
  24: from sut import WorkflowA, WorkflowB, create_backend
  25: from sut.reference import reference_observe, reference_workflow_a
  26:
  27: ROOT = Path(__file__).resolve().parent.parent
  28:
  29:
  30: @pytest.mark.parametrize(
  31:     ("sql", "expected_token"),
  32:     [
  33:         ("UPDATE ledger_entries SET amount = 0", "sqlite_ledger_amount_mismatch"),
  34:         ("UPDATE ledger_entries SET order_id = 'ghost'", "sqlite_ledger_order_fk"),
  35:         ("UPDATE orders SET op_id = 'ghost'", "sqlite_op_id_mismatch"),
  36:     ],
  37: )
  38: def test_sqlite_ledger_invariants_caught_by_mr_and_oracle(sql: str, expected_token: str) -> None:
  39:     class BadSQLite(WorkflowB):
  40:         def finalize_resumed_session(self) -> None:
  41:             with self.ledger._conn:
  42:                 self.ledger._conn.execute(sql)
  43:
  44:     sf = lambda w, *a: BadSQLite(*a)
  45:     xb = generate_inputs("B", 1, seed=20263407)[0]
  46:     ref_norm = normalize_obs(reference_observe("B", xb))
  47:
  48:     for res in (
  49:         check_mr1("B", xb, 2, session_factory=sf),
  50:         check_mr4("B", xb, 2, session_factory=sf),
  51:         check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf),
  52:     ):
  53:         assert res.killed == 1
  54:         assert expected_token in res.diff_fields
  55:
  56:     indep = _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_norm, "N3")
  57:     assert expected_token in indep
  58:
  59:
  60: @pytest.mark.parametrize("bad_id", ["nonexistent-order", "ghost"])
  61: def test_n3_does_not_mask_dangling_order_id(bad_id: str) -> None:
  62:     class GhostOrderObs(WorkflowB):
  63:         def observe(self):
  64:             obs = super().observe()
  65:             if self.session_seq > 0:
  66:                 obs["order_id"] = bad_id
  67:             return obs
  68:
  69:     sf = lambda w, *a: GhostOrderObs(*a)
  70:     xb = generate_inputs("B", 1, seed=20263407)[0]
  71:     ref_norm = normalize_obs(reference_observe("B", xb))
  72:
  73:     r1 = check_mr1("B", xb, 2, session_factory=sf)
  74:     b5 = check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf)
  75:     indep = _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_norm, "N3")
  76:     assert r1.killed == 1 and "order_id_dangling" in r1.diff_fields
  77:     assert b5.killed == 1 and "order_id_dangling" in b5.diff_fields
  78:     assert "order_id_dangling" in indep
  79:
  80:
  81: def test_n3_does_not_mask_dangling_record_id() -> None:
  82:     class GhostRecObs(WorkflowA):
  83:         def observe(self):
  84:             obs = super().observe()
  85:             if self.session_seq > 0:
  86:                 obs["record_id"] = "nonexistent-rec"
  87:             return obs
  88:
  89:     sf = lambda w, *a: GhostRecObs(*a)
  90:     xa = generate_inputs("A", 1, seed=20263307)[0]
  91:     ref_norm = normalize_obs(reference_observe("A", xa))
  92:
  93:     r1 = check_mr1("A", xa, 3, session_factory=sf)
  94:     b5 = check_b5_interrupted_e2e_ref("A", xa, [3], session_factory=sf)
  95:     indep = _check_spec_cont_1("A", xa, 3, 7, create_backend, sf, ref_norm, "N3")
  96:     assert r1.killed == 1 and "record_id_dangling" in r1.diff_fields
  97:     assert b5.killed == 1 and "record_id_dangling" in b5.diff_fields
  98:     assert "record_id_dangling" in indep
  99:
 100:
 101: def test_mr3_and_oracle_reject_other_user_on_same_device() -> None:
 102:     class SameDeviceHijack(WorkflowA):
 103:         def restore(self, snapshot, user_id, device_id):
 104:             if "I" in snapshot and snapshot["I"].get("device_id") == device_id:
 105:                 self.user_id = user_id
 106:                 self.device_id = device_id
 107:                 return True
 108:             return super().restore(snapshot, user_id, device_id)
 109:
 110:     sf = lambda w, *a: SameDeviceHijack(*a)
 111:     xa = generate_inputs("A", 1, seed=20263307)[0]
 112:     ref_norm = normalize_obs(reference_observe("A", xa))
 113:
 114:     r3 = check_mr3("A", xa, 1, session_factory=sf)
 115:     indep = _check_spec_auth("A", xa, 1, 7, create_backend, sf, ref_norm, "N3")
 116:     assert r3.killed == 1 and "cross_user_restore_allowed" in r3.diff_fields
 117:     assert "cross_user_restore_allowed" in indep
 118:
 119:
 120: def test_non_terminal_get_next_step_caught_by_mr_and_oracle() -> None:
 121:     class NonTerminal(WorkflowA):
 122:         def get_next_step(self):
 123:             if self.session_seq > 0 and self.current_step == 5:
 124:                 return 5
 125:             return super().get_next_step()
 126:
 127:     sf = lambda w, *a: NonTerminal(*a)
 128:     xa = generate_inputs("A", 1, seed=20263307)[0]
 129:     ref_norm = normalize_obs(reference_observe("A", xa))
 130:
 131:     for res in (
 132:         check_mr1("A", xa, 3, session_factory=sf),
 133:         check_mr2("A", xa, [1, 3], session_factory=sf),
 134:         check_b5_interrupted_e2e_ref("A", xa, [3], session_factory=sf),
 135:     ):
 136:         assert res.killed == 1 and "workflow_not_terminated" in res.diff_fields
 137:
 138:     indep = _check_spec_cont_1("A", xa, 3, 7, create_backend, sf, ref_norm, "N3")
 139:     assert "workflow_not_terminated" in indep
 140:
 141:
 142: def test_json_strict_bool_vs_int_diff() -> None:
 143:     assert diff_normalized_obs({"confirmed": True}, {"confirmed": 1}) == ["confirmed"]
 144:     assert diff_normalized_obs({"confirmed": False}, {"confirmed": 0}) == ["confirmed"]
 145:     assert diff_normalized_obs({"nested": {"flag": True}}, {"nested": {"flag": 1}}) == ["nested"]
 146:     assert diff_normalized_obs({"arr": [True]}, {"arr": [1]}) == ["arr"]
 147:     assert diff_normalized_obs({"amount": 100}, {"amount": 100.0}) == []
 148:
 149:
 150: def test_workflow_a_has_dependents_consistency() -> None:
 151:     xa = generate_inputs("A", 1, seed=20263307)[0]
 152:     xa_no_top = copy.deepcopy(xa)
 153:     xa_no_top.pop("has_dependents", None)
 154:     xa_no_top["steps"][1]["has_dependents"] = False
 155:     assert [c.cut_k for c in get_valid_cuts("A", xa_no_top)] == [1, 3, 4, 5]
 156:     assert steps_for_input("A", xa_no_top) == [1, 3, 4, 5]
 157:     assert check_mr1("A", xa_no_top, 1).killed == 0
 158:
 159:     xa_conflict = copy.deepcopy(xa)
 160:     xa_conflict["has_dependents"] = True
 161:     xa_conflict["steps"][1]["has_dependents"] = False
 162:     with pytest.raises(ValueError, match="Inconsistent has_dependents"):
 163:         get_valid_cuts("A", xa_conflict)
 164:
 165:
 166: def test_wave_a_regressions() -> None:
 167:     # 1. Fallback inventory preserved in reference oracle and B5
 168:     x_inv = {
 169:         "user_id": "u",
 170:         "device_id": "d",
 171:         "initial_balance": 1000,
 172:         "steps": {
 173:             1: {"customer_id": "c", "warehouse_id": "w"},
 174:             2: {"items": [{"item_id": "i", "qty": 2, "unit_price": 10, "initial_stock": 200}]},
 175:             3: {},
 176:             4: {},
 177:         },
 178:     }
 179:     assert reference_observe("B", x_inv)["inventory_stock"] == {"i": 198}
 180:     assert check_b5_interrupted_e2e_ref("B", x_inv, [2]).killed == 0
 181:
 182:     # 2. Rejected MR3 restore mutating balance
 183:     class BadMR3Bal(WorkflowB):
 184:         def restore(self, snapshot, user_id, device_id):
 185:             if user_id != snapshot["I"]["user_id"]:
 186:                 self.ledger.seed_customer(snapshot["D"]["customer_id"], balance=0)
 187:                 return False
 188:             return super().restore(snapshot, user_id, device_id)
 189:
 190:     sf_b = lambda w, *a: BadMR3Bal(*a)
 191:     xb = generate_inputs("B", 1, seed=20263407)[0]
 192:     assert check_mr3("B", xb, 2, session_factory=sf_b).killed == 1
 193:     assert _check_spec_auth("B", xb, 2, 7, create_backend, sf_b, normalize_obs(reference_observe("B", xb)), "N3")
 194:
 195:     # 3. Retry must not repair skipped first commit
 196:     class SkipCommit(WorkflowA):
 197:         def run_step(self, step_idx, payload, op_id=None):
 198:             if step_idx == 5 and self.session_seq > 0:
 199:                 self.completed_steps.append(5)
 200:                 self.current_step = 5
 201:                 return {}
 202:             return super().run_step(step_idx, payload, op_id)
 203:
 204:     sf_a = lambda w, *a: SkipCommit(*a)
 205:     xa = generate_inputs("A", 1, seed=20263307)[0]
 206:     assert check_mr4("A", xa, 4, session_factory=sf_a).killed == 1
 207:     assert _check_spec_idemp("A", xa, 4, 7, create_backend, sf_a, normalize_obs(reference_observe("A", xa)), "N3")
 208:
 209:     # 4. Second restore corrupting op_id caught by idempotence check
 210:     class BadIdempR2(WorkflowA):
 211:         def restore(self, *args):
 212:             ok = super().restore(*args)
 213:             if self.session_seq == 2:
 214:                 self.op_id = "lost"
 215:             return ok
 216:
 217:     res_idemp = check_idempotence("A", xa, 1, session_factory=lambda w, *a: BadIdempR2(*a))
 218:     assert res_idemp.killed == 1 and "idempotence_R" in res_idemp.diff_fields
 219:
 220:     # 5. Unknown survivor not silently removed
 221:     original = next(m for m in get_all_mutants() if m.mutant_id == "M02_A_eq")
 222:     candidate = replace(original, mutant_id="UNCONFIRMED")
 223:     with pytest.raises(ValueError, match="No independent witness"):
 224:         screen_all_mutants([candidate], n_inputs=1, base_seed=20261207)
 225:
 226:
 227: def test_stats_precision_and_e3_rtk_consistency() -> None:
 228:     e2_stats = list(csv.DictReader((ROOT / "tables" / "e2_stats.csv").open(encoding="utf-8")))
 229:     mr_b1 = next(r for r in e2_stats if r["comparison"] == "MR vs B1" and r["metric"] == "kill_rate")
 230:     p_val = float(mr_b1["p_value"])
 231:     assert 0.0 < p_val < 1e-9
 232:
 233:     e3_c30 = {r["strategy"]: r for r in csv.DictReader((ROOT / "tables" / "e3_controlled_30seeds.csv").open(encoding="utf-8"))}
 234:     e3_cost = {r["strategy"]: r for r in csv.DictReader((ROOT / "tables" / "e3_cost_comparison.csv").open(encoding="utf-8"))}
 235:     assert e3_c30["S2_ctrl"]["mean_mutant_rtk"] == e3_cost["S2_ctrl"]["mean_rtk_censored"] == "6.85"
 236:     assert e3_c30["S1"]["mean_mutant_rtk"] == e3_cost["S1"]["mean_rtk_censored"] == "5.22"
 237:
 238:
 239: def test_duplicate_order_without_ledger_entry_caught() -> None:
 240:     class DupOrderNoLedger(WorkflowB):
 241:         def finalize_resumed_session(self) -> None:
 242:             with self.ledger._conn:
 243:                 row = self.ledger._conn.execute("SELECT * FROM orders LIMIT 1").fetchone()
 244:                 self.ledger._conn.execute(
 245:                     "INSERT INTO orders (order_id, op_id, owner, customer_id, warehouse_id, "
 246:                     "items_json, total_amount, confirmed, invoice_no, created_at) "
 247:                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
 248:                     (
 249:                         "ord_dup_9999",
 250:                         row["op_id"],
 251:                         row["owner"],
 252:                         row["customer_id"],
 253:                         row["warehouse_id"],
 254:                         row["items_json"],
 255:                         row["total_amount"],
 256:                         row["confirmed"],
 257:                         "inv_dup_9999",
 258:                         row["created_at"],
 259:                     ),
 260:                 )
 261:
 262:     sf = lambda w, *a: DupOrderNoLedger(*a)
 263:     xb = generate_inputs("B", 1, seed=42)[0]
 264:     ref_b = normalize_obs(reference_observe("B", xb))
 265:     assert "sqlite_order_missing_ledger" in check_mr1("B", xb, 2, session_factory=sf).diff_fields
 266:     assert "sqlite_order_missing_ledger" in check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf).diff_fields
 267:     assert "sqlite_order_missing_ledger" in _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_b, "N3")
 268:
 269:
 270: def test_second_retry_duplication_caught_by_mr4_and_oracle() -> None:
 271:     class SecondRetryDupA(WorkflowA):
 272:         def replay_effect(self, op_id=None):
 273:             res = super().replay_effect(op_id=op_id)
 274:             if self.session_seq > 0:
 275:                 self.op_id = f"{self.op_id}_second"
 276:             return res
 277:
 278:     class SecondRetryDupB(WorkflowB):
 279:         def replay_effect(self, op_id=None):
 280:             res = super().replay_effect(op_id=op_id)
 281:             if self.session_seq > 0:
 282:                 self.op_id = f"{self.op_id}_second"
 283:             return res
 284:
 285:     xa = generate_inputs("A", 1, seed=20263307)[0]
 286:     xb = generate_inputs("B", 1, seed=42)[0]
 287:     sf_a = lambda w, *a: SecondRetryDupA(*a)
 288:     sf_b = lambda w, *a: SecondRetryDupB(*a)
 289:
 290:     assert check_mr4("A", xa, 5, session_factory=sf_a).killed == 1
 291:     assert _check_spec_idemp("A", xa, 5, 7, create_backend, sf_a, normalize_obs(reference_observe("A", xa)), "N3")
 292:     assert check_mr4("B", xb, 3, session_factory=sf_b).killed == 1
 293:     assert _check_spec_idemp("B", xb, 3, 7, create_backend, sf_b, normalize_obs(reference_observe("B", xb)), "N3")
 294:
 295:
 296: def test_mr3_and_oracle_reject_other_user_on_alt_device() -> None:
 297:     xa = generate_inputs("A", 1, seed=20263307)[0]
 298:
 299:     class AltDeviceHijack(WorkflowA):
 300:         def restore(self, snapshot, user_id, device_id):
 301:             if "I" in snapshot and user_id != snapshot["I"].get("user_id") and device_id == xa["alt_device_id"]:
 302:                 self.user_id = user_id
 303:                 self.device_id = device_id
 304:                 return True
 305:             return super().restore(snapshot, user_id, device_id)
 306:
 307:     sf = lambda w, *a: AltDeviceHijack(*a)
 308:     r3 = check_mr3("A", xa, 1, session_factory=sf)
 309:     indep = _check_spec_auth("A", xa, 1, 7, create_backend, sf, normalize_obs(reference_observe("A", xa)), "N3")
 310:     assert r3.killed == 1 and "cross_user_restore_allowed" in r3.diff_fields
 311:     assert "cross_user_restore_allowed" in indep
 312:
 313:
 314: @pytest.mark.parametrize(
 315:     ("field", "bad_val", "expected_token"),
 316:     [
 317:         ("order_id", 0, "order_id_dangling"),
 318:         ("order_id", False, "order_id_dangling"),
 319:         ("invoice_no", False, "invoice_no_dangling"),
 320:     ],
 321: )
 322: def test_n3_does_not_mask_falsy_non_string_ids_b(field: str, bad_val: object, expected_token: str) -> None:
 323:     class FalsyIdB(WorkflowB):
 324:         def observe(self):
 325:             obs = super().observe()
 326:             if self.session_seq > 0:
 327:                 obs[field] = bad_val
 328:             return obs
 329:
 330:     assert normalize_obs({field: bad_val}, "N3")[field] is bad_val
 331:     sf = lambda w, *a: FalsyIdB(*a)
 332:     xb = generate_inputs("B", 1, seed=42)[0]
 333:     ref_b = normalize_obs(reference_observe("B", xb))
 334:     assert expected_token in check_mr1("B", xb, 2, session_factory=sf).diff_fields
 335:     assert expected_token in check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf).diff_fields
 336:     assert expected_token in _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_b, "N3")
 337:
 338:
 339: def test_n3_does_not_mask_falsy_record_id_a() -> None:
 340:     class FalsyIdA(WorkflowA):
 341:         def observe(self):
 342:             obs = super().observe()
 343:             if self.session_seq > 0:
 344:                 obs["record_id"] = 0
 345:             return obs
 346:
 347:     assert normalize_obs({"record_id": 0}, "N3")["record_id"] == 0
 348:     sf = lambda w, *a: FalsyIdA(*a)
 349:     xa = generate_inputs("A", 1, seed=20263307)[0]
 350:     ref_a = normalize_obs(reference_observe("A", xa))
 351:     assert "record_id_dangling" in check_mr1("A", xa, 3, session_factory=sf).diff_fields
 352:     assert "record_id_dangling" in check_b5_interrupted_e2e_ref("A", xa, [3], session_factory=sf).diff_fields
 353:     assert "record_id_dangling" in _check_spec_cont_1("A", xa, 3, 7, create_backend, sf, ref_a, "N3")
 354:
 355:
 356: def test_independent_oracle_catches_three_cut_mr2_fault() -> None:
 357:     class ThirdRestoreFail(WorkflowA):
 358:         def restore(self, snapshot, user_id, device_id):
 359:             if self.session_seq >= 3:
 360:                 return False
 361:             return super().restore(snapshot, user_id, device_id)
 362:
 363:     xa = generate_inputs("A", 1, seed=20263307)[0]
 364:     witness = find_independent_witness("A", create_backend, lambda w, *a: ThirdRestoreFail(*a), [xa], "N3", 1000)
 365:     assert witness is not None
 366:     assert witness[0] == "SPEC_CONT_2"
 367:     assert len(witness[2].split(",")) == 3
 368:
 369:
 370: def test_null_id_lists_reported_as_violation_not_typeerror() -> None:
 371:     class NullLedgerList(WorkflowB):
 372:         def observe(self):
 373:             obs = super().observe()
 374:             if self.session_seq > 0:
 375:                 obs["ledger_entry_ids"] = None
 376:             return obs
 377:
 378:     class NullSubmissionList(WorkflowA):
 379:         def observe(self):
 380:             obs = super().observe()
 381:             if self.session_seq > 0:
 382:                 obs["submission_ids"] = None
 383:             return obs
 384:
 385:     xb = generate_inputs("B", 1, seed=42)[0]
 386:     xa = generate_inputs("A", 1, seed=20263307)[0]
 387:     rb = check_mr1("B", xb, 2, session_factory=lambda w, *a: NullLedgerList(*a))
 388:     ra = check_mr1("A", xa, 3, session_factory=lambda w, *a: NullSubmissionList(*a))
 389:     assert rb.killed == 1 and "ledger_entry_id_dangling" in rb.diff_fields
 390:     assert ra.killed == 1 and "submission_id_dangling" in ra.diff_fields
 391:
 392:
 393: def test_top_level_only_has_dependents_true_rejected() -> None:
 394:     xa = generate_inputs("A", 1, seed=20263307)[0]
 395:     xa_top = copy.deepcopy(xa)
 396:     xa_top["has_dependents"] = True
 397:     xa_top["steps"][1].pop("has_dependents", None)
 398:     with pytest.raises(ValueError, match="Inconsistent has_dependents"):
 399:         get_valid_cuts("A", xa_top)
 400:     with pytest.raises(ValueError, match="Inconsistent has_dependents"):
 401:         reference_workflow_a(xa_top)
 402:
 403:
 404: def test_e4_stats_no_zero_rounded_positive_pvalues() -> None:
 405:     rows = list(csv.DictReader((ROOT / "tables" / "e4_stats.csv").open(encoding="utf-8")))
 406:     extreme = [r for r in rows if abs(float(r["z_stat"])) > 5.0]
 407:     assert extreme
 408:     for r in extreme:
 409:         assert float(r["p_value"]) > 0.0, f"Zero p_value for {r}"
 410:         assert float(r["p_value_holm"]) > 0.0, f"Zero p_value_holm for {r}"
```

## Phần 4. Đối chiếu paper và bảng kết quả

test_paper_and_bib kiểm tra tham chiếu, số liệu từ CSV và PDF chính tám trang. Nguồn hiện tại là tests/test_paper_and_bib.py.


### Toàn bộ mô-đun

[tests/test_paper_and_bib.py L1–L199](../../../tests/test_paper_and_bib.py#L1-L199)


```python
   1: """Wave 3 verification tests for BibTeX provenance, 8-page CCIS manuscript, and CSV sync."""
   2:
   3: from __future__ import annotations
   4:
   5: import csv
   6: from pathlib import Path
   7: import re
   8: import subprocess
   9:
  10:
  11: ROOT = Path(__file__).resolve().parent.parent
  12: PAPER_DIR = ROOT / "paper"
  13: TEX_PATH = PAPER_DIR / "paper.tex"
  14: BIB_PATH = PAPER_DIR / "references.bib"
  15: PDF_PATH = PAPER_DIR / "paper.pdf"
  16:
  17: EXPECTED_BIB_KEYS = {
  18:     "chen2018",
  19:     "segura2016",
  20:     "riganelli2020",
  21:     "riganelli2019",
  22:     "guo2022",
  23:     "shan2016",
  24:     "resume2026",
  25:     "surbatovich2020",
  26:     "dahiya2018",
  27:     "chan2006",
  28:     "mstwi",
  29:     "zhang2020",
  30:     "temporal",
  31:     "dbos",
  32: }
  33:
  34:
  35: def _load_csv(name: str) -> list[dict[str, str]]:
  36:     with (ROOT / "tables" / name).open(newline="", encoding="utf-8") as fh:
  37:         return list(csv.DictReader(fh))
  38:
  39:
  40: def _parse_bib_entries(bib_text: str) -> dict[str, str]:
  41:     entries: dict[str, str] = {}
  42:     matches = list(re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", bib_text))
  43:     for i, m in enumerate(matches):
  44:         start = m.start()
  45:         end = matches[i + 1].start() if i + 1 < len(matches) else len(bib_text)
  46:         entries[m.group(2)] = bib_text[start:end]
  47:     return entries
  48:
  49:
  50: def test_references_bib_complete_and_verified() -> None:
  51:     bib_text = BIB_PATH.read_text(encoding="utf-8")
  52:     low = bib_text.lower()
  53:     assert "to be verified" not in low
  54:     assert "and others" not in low
  55:     assert "anonymous" not in low
  56:
  57:     entries = _parse_bib_entries(bib_text)
  58:     assert set(entries.keys()) == EXPECTED_BIB_KEYS
  59:     for key, body in entries.items():
  60:         body_low = body.lower()
  61:         assert re.search(r"\bauthor\s*=", body_low), f"{key} missing author"
  62:         assert re.search(r"\btitle\s*=", body_low), f"{key} missing title"
  63:         assert re.search(r"\byear\s*=", body_low), f"{key} missing year"
  64:         has_doi = re.search(r"\bdoi\s*=", body_low) is not None
  65:         has_url = re.search(r"\burl\s*=", body_low) is not None
  66:         assert has_doi or has_url, f"{key} missing doi/url"
  67:
  68:
  69: def test_paper_tex_no_tbd_cites_all_and_anonymous() -> None:
  70:     tex = TEX_PATH.read_text(encoding="utf-8")
  71:     assert "\\tbd" not in tex
  72:     assert "`" not in tex
  73:     assert "Boundary-State-Guided Metamorphic Testing of Session Resumption in Digital Workflows" in tex
  74:     assert "\\author{First Author\\inst{1}}" in tex
  75:     assert "\\authorrunning{F. Author}" in tex
  76:     assert "\\email{author@institution.example}" in tex
  77:
  78:     home_user = Path.home().name
  79:     for forbidden in ("/Users/", "/home/", home_user):
  80:         assert forbidden not in tex
  81:         assert forbidden not in BIB_PATH.read_text(encoding="utf-8")
  82:
  83:     cited: set[str] = set()
  84:     for match in re.findall(r"\\cite\{([^}]+)\}", tex):
  85:         for k in match.split(","):
  86:             cited.add(k.strip())
  87:     assert cited == EXPECTED_BIB_KEYS
  88:
  89:     fig_widths = re.findall(r"\\includegraphics\[width=([0-9.]+)\\textwidth\]\{([^}]+)\}", tex)
  90:     assert len(fig_widths) == 3, f"Expected 3 figures with width=..., got {fig_widths}"
  91:     for w_str, rel_fig in fig_widths:
  92:         assert float(w_str) >= 0.62, f"Figure {rel_fig} width {w_str} < 0.62\\textwidth"
  93:         fig_path = (PAPER_DIR / rel_fig).resolve()
  94:         assert fig_path.is_file(), f"Missing embedded figure: {rel_fig}"
  95:         assert fig_path.suffix == ".pdf"
  96:
  97:
  98: def test_paper_numbers_match_csv_tables_and_docs() -> None:
  99:     tex = TEX_PATH.read_text(encoding="utf-8")
 100:
 101:     # E1 table & 120-round stress count
 102:     e1_rows = _load_csv("e1.csv")
 103:     e1_a_full = next(r for r in e1_rows if r["workflow"] == "A" and r["config"] == "full")
 104:     e1_b_full = next(r for r in e1_rows if r["workflow"] == "B" and r["config"] == "full")
 105:     assert e1_a_full["mean_structural_ratio"] in tex
 106:     assert e1_a_full["mean_buffered_ratio"] in tex
 107:     assert e1_b_full["mean_structural_ratio"] in tex
 108:     assert e1_b_full["mean_buffered_ratio"] in tex
 109:
 110:     stress_rows = _load_csv("e1_stress_120.csv")
 111:     total_checks = sum(int(r["checks_run"]) for r in stress_rows)
 112:     assert f"{total_checks:,}" in tex
 113:     e1_doc = (ROOT / "docs" / "E1_Results_Summary.md").read_text(encoding="utf-8")
 114:     assert f"{total_checks:,}" in e1_doc
 115:
 116:     # E2 overall, B5 & Exact McNemar stats
 117:     e2_rows = {r["config"]: r for r in _load_csv("e2_overall.csv")}
 118:     for cfg, tok in (("MR", "100.0\\%"), ("B1", "0.0\\%"), ("B2", "44.1\\%"), ("B4", "52.9\\%"), ("B5", "61.8\\%")):
 119:         assert tok in tex or e2_rows[cfg]["kill_rate_pct"].replace("%", "\\%") in tex
 120:     assert "5.24" in tex and "178" in tex and "1,700" in tex and "5,728" in tex and "4,833" in tex and "3,928" in tex
 121:     assert "2.44" in tex and "61.76" in tex
 122:
 123:     e2_stats = {r["comparison"]: r for r in _load_csv("e2_stats.csv") if r["metric"] == "kill_rate"}
 124:     assert e2_stats["MR vs B2"]["test_method"] == "exact_mcnemar"
 125:     assert e2_stats["MR vs B5"]["test_method"] == "exact_mcnemar"
 126:     assert f"{float(e2_stats['MR vs B2']['a12']):.3f}" in tex
 127:     assert f"{float(e2_stats['MR vs B4']['a12']):.3f}" in tex
 128:     assert f"{float(e2_stats['MR vs B5']['a12']):.3f}" in tex
 129:
 130:     e2_ablation = {r["config"]: r for r in _load_csv("e2_mr_ablation.csv")}
 131:     assert int(e2_ablation["MR_no_MR2"]["mutants_lost_vs_mr"]) == 3
 132:     assert int(e2_ablation["MR_no_MR3"]["mutants_lost_vs_mr"]) == 4
 133:     assert int(e2_ablation["MR_no_MR4"]["mutants_lost_vs_mr"]) == 8
 134:     assert int(e2_ablation["MR_no_MR5"]["mutants_lost_vs_mr"]) == 1
 135:
 136:     # E3 frozen 5-seed, 30-seed sensitivity & controlled S1 vs S2_ctrl
 137:     e3_rows = {r["strategy"]: r for r in _load_csv("e3.csv")}
 138:     assert f"{float(e3_rows['S1']['auc_norm']):.4f}" in tex
 139:     assert f"{float(e3_rows['S2']['auc_norm']):.4f}" in tex
 140:     assert "82.94" in tex and "80.59" in tex and "90.59" in tex and "95.29" in tex
 141:
 142:     e3_30 = {r["strategy"]: r for r in _load_csv("e3_sensitivity_30seeds.csv")}
 143:     e3_30_stats = next(r for r in _load_csv("e3_sensitivity_stats.csv") if r["metric"] == "auc_norm")
 144:     assert f"{float(e3_30['S1']['auc_norm']):.4f}" in tex
 145:     assert f"{float(e3_30['S2']['auc_norm']):.4f}" in tex
 146:     assert f"{float(e3_30_stats['a12']):.4f}" in tex
 147:     assert "0.0345" in tex
 148:
 149:     e3_ctrl30 = {r["strategy"]: r for r in _load_csv("e3_controlled_30seeds.csv")}
 150:     e3_ctrl30_auc = next(
 151:         r for r in _load_csv("e3_controlled_stats.csv")
 152:         if r["comparison"] == "S1 vs S2_ctrl (30 seeds)" and r["metric"] == "auc_norm"
 153:     )
 154:     assert f"{float(e3_ctrl30['S2_ctrl']['auc_norm']):.4f}" in tex
 155:     assert f"{float(e3_ctrl30_auc['diff_mean']):.4f}" in tex
 156:     assert f"{float(e3_ctrl30_auc['p_value_holm']):.4f}" in tex
 157:
 158:     # E4 24-cell, 48-cell leave-one-out & 102-combination safety check
 159:     e4_rows = {(r["oracle"], r["noise_level"], r["norm_level"]): r for r in _load_csv("e4.csv")}
 160:     assert e4_rows[("B2", "Z1", "N0")]["false_alarm_rate"] in tex
 161:     assert e4_rows[("B2", "Z1", "N1")]["false_alarm_rate"] in tex
 162:     assert e4_rows[("B2", "Z1", "N2")]["false_alarm_rate"] in tex
 163:     assert "[0.0000,0.0095]" in tex or "[0.0000, 0.0095]" in tex
 164:
 165:     e4_comp = {(r["oracle"], r["noise_level"], r["norm_profile"]): r for r in _load_csv("e4_component_ablation.csv")}
 166:     assert f"{float(e4_comp[('MR', 'Z2', 'N3_no_unordered')]['false_alarm_rate']) * 100:.2f}" in tex
 167:     assert "12.75" in tex and f"{float(e4_comp[('B2', 'Z2', 'N3_no_unordered')]['false_alarm_rate']) * 100:.2f}" == "12.75"
 168:
 169:     safety_rows = _load_csv("e4_safety_check.csv")
 170:     assert len(safety_rows) == 102
 171:     assert sum(int(r["masked_by_n3"]) for r in safety_rows) == 0
 172:     assert "0/102" in tex and "0.0363" in tex
 173:
 174:
 175: def test_supplementary_pdf_exists_and_clean() -> None:
 176:     supp_pdf = PAPER_DIR / "supplementary.pdf"
 177:     assert supp_pdf.is_file()
 178:     assert supp_pdf.read_bytes().startswith(b"%PDF-")
 179:     txt_res = subprocess.run(["pdftotext", str(supp_pdf), "-"], capture_output=True, text=True, check=True)
 180:     assert "[?]" not in txt_res.stdout
 181:     assert "/Users/" not in txt_res.stdout
 182:     assert "M02_A_eq" in txt_res.stdout
 183:     assert "M18_B_eq" in txt_res.stdout
 184:
 185:
 186: def test_paper_pdf_exists_and_is_exact_8_pages() -> None:
 187:     assert PDF_PATH.is_file()
 188:     data = PDF_PATH.read_bytes()
 189:     assert data.startswith(b"%PDF-")
 190:
 191:     res = subprocess.run(["pdfinfo", str(PDF_PATH)], capture_output=True, text=True, check=True)
 192:     m = re.search(r"^Pages:\s+(\d+)\s*$", res.stdout, flags=re.MULTILINE)
 193:     assert m is not None, res.stdout
 194:     assert int(m.group(1)) == 8, f"Expected 8 pages, got {m.group(1)}"
 195:
 196:     # Confirm 0 '?' unresolved citations in extracted PDF text
 197:     txt_res = subprocess.run(["pdftotext", str(PDF_PATH), "-"], capture_output=True, text=True, check=True)
 198:     assert "[?]" not in txt_res.stdout
 199:     assert "TBD:" not in txt_res.stdout
```
