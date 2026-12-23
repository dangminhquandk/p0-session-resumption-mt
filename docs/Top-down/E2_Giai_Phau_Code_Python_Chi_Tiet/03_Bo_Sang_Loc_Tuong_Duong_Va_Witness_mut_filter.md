# Chương 03: Bộ Sàng Lọc Đột Biến Tương Đương & Kiểm Chứng Bằng Chứng Tiêu Diệt — Giải Phẫu `mut/filter.py` 

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.


Đọc kèm [Chương 03a về oracle độc lập](03a_Oracle_Dac_Ta_Doc_Lap_va_Reference.md) để theo luồng SPEC và mô hình tham chiếu hiện tại.


---

## Tổng quan cấu trúc 290 dòng của `mut/filter.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L35](../../../mut/filter.py#L1-L35) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L36–L71](../../../mut/filter.py#L36-L71) | `MutantManifestRow` | Screening outcome and witness record for a single mutant. |
| [L74–L76](../../../mut/filter.py#L74-L76) | `get_all_mutants` | Return the full pool of 36 mutants (30 generated M01-M21 + 6 pattern P01-P06). |
| [L79–L138](../../../mut/filter.py#L79-L138) | `find_witness_for_mutant` | Chẩn đoán B1/MR, không quyết định mẫu đánh giá. |
| [L149–L185](../../../mut/filter.py#L149-L185) | `verify_manifest_witnesses` | Kiểm tra lại witness bằng đặc tả độc lập. |
| [L188–L290](../../../mut/filter.py#L188-L290) | `screen_all_mutants` | Chọn mẫu bằng oracle độc lập và yêu cầu giải thích ngữ nghĩa khi loại mutant. |


---

## Khối 1 : Khai báo Docstring, Thư Viện Import & Schema 14 Cột Biên Bản (`MANIFEST_COLUMNS`)

### 1. Trích đoạn code gốc ([mut/filter.py:L1–L34](../../../mut/filter.py#L1-L34))


```python
"""50-input equivalent-mutant filter and witness manifest writer."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from base.baselines import check_b1_end_to_end
from gen.cuts import get_valid_cuts
from gen.inputs import generate_inputs
from mr.relations import CheckResult, check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
from mut.operators import build_generated_mutants
from mut.patterns import build_pattern_mutants
from mut.registry import MutantSpec

MANIFEST_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "expected_mrs",
    "is_equivalent_candidate",
    "n_screening_inputs",
    "valid",
    "status",
    "witness_check",
    "witness_input_idx",
    "witness_cuts",
    "witness_diff_fields",
    "description",
)

```
### 2. Giải phẫu Cú pháp Python

* **`from typing import Any, Sequence` :** Sử dụng `Sequence` (giao diện chuỗi chỉ đọc trừu tượng) cho các tham số danh sách đầu vào ở các hàm bên dưới, cho phép người gọi truyền `list` hoặc `tuple` đều hợp lệ về mặt kiểm tra kiểu tĩnh (`mypy` / `pyright`).
* **`MANIFEST_COLUMNS: tuple[str, ...]` :** Khóa cứng thứ tự 14 cột tiêu đề của [`tables/mutants_manifest.csv`](../../../tables/mutants_manifest.csv).

### 3. Ý nghĩa Kỹ thuật & Liên kết File

Để kết luận một mutant có phải là **mutant tương đương** hay không, bộ sàng lọc không được phép chỉ dùng các quan hệ biến hình `MR1..MR5`, mà phải kiểm tra **cả đường chạy liền mạch đầu-cuối `check_b1_end_to_end`** (import từ [`base/baselines.py`](../../../base/baselines.py)). Tại sao?
* Giả sử có một mutant làm sai ngay cả khi chạy liền mạch `W'(x) != W(x)` VÀ làm sai y hệt như vậy khi khôi phục `Resume'(x) == W'(x)` — khi đó một số quan hệ tự đối chiếu nội bộ của mutant có thể không thấy lệch, nhưng `B1` (so sánh `W'(x)` với bản chuẩn Golden `W(x)`) sẽ bắt được ngay!
* Do đó, việc kết hợp **`B1` + `MR1, MR3, MR4, MR5` + `MR2`** tạo thành lưới quét toàn diện phủ cả hành vi không ngắt lẫn mọi giao thức ngắt-khôi phục.

---

## Khối 2 : Lớp Dữ Liệu Biên Bản (`MutantManifestRow`) & Hàm Gom Bể 36 Mutant (`get_all_mutants`)

### 1. Trích đoạn code gốc ([mut/filter.py:L36–L77](../../../mut/filter.py#L36-L77))


```python
@dataclass(frozen=True)
class MutantManifestRow:
    """Screening outcome and witness record for a single mutant."""

    mutant_id: str
    operator_id: str
    workflow: str
    fault_class: str
    expected_mrs: str
    is_equivalent_candidate: int
    n_screening_inputs: int
    valid: int
    status: str
    witness_check: str
    witness_input_idx: str
    witness_cuts: str
    witness_diff_fields: str
    description: str

    def to_row(self) -> list[Any]:
        return [
            self.mutant_id,
            self.operator_id,
            self.workflow,
            self.fault_class,
            self.expected_mrs,
            self.is_equivalent_candidate,
            self.n_screening_inputs,
            self.valid,
            self.status,
            self.witness_check,
            self.witness_input_idx,
            self.witness_cuts,
            self.witness_diff_fields,
            self.description,
        ]


def get_all_mutants() -> list[MutantSpec]:
    """Return the full pool of 36 mutants (30 generated M01-M21 + 6 pattern P01-P06)."""
    return build_generated_mutants() + build_pattern_mutants()

```
### 2. Giải phẫu Cú pháp Python

* **Tại sao `witness_input_idx: str`  lại mang kiểu `str` thay vì `int`?**
  * Với 34 mutant hợp lệ, trường này chứa chuỗi số chỉ mục đầu vào như `"0"` hoặc `"1"`.
  * Nhưng với 2 mutant tương đương bị loại (`valid == 0`), **không tồn tại đầu vào witness nào cả**! Khai báo kiểu `str` cho phép gán chuỗi rỗng `""` trực tiếp để khi ghi ra CSV tạo thành ô trống `,,` sạch sẽ (thay vì phải điền số giả `-1` dễ gây hiểu lầm).
* **Nối hai danh sách `build_generated_mutants + build_pattern_mutants` :** Toán tử `+` giữa hai `list` tạo một danh sách mới dài `30 + 6 = 36` phần tử theo đúng thứ tự chuẩn `M01_A1 .. M21_A` rồi tới `P01 .. P06`.

### 3. Ý nghĩa Kỹ thuật

14 thuộc tính của `MutantManifestRow` khớp 1-1 theo đúng thứ tự của `MANIFEST_COLUMNS`. Đặc biệt, 4 cột `witness_check`, `witness_input_idx`, `witness_cuts`, `witness_diff_fields` đóng vai trò **tọa độ bằng chứng có thể tái lập 100%**: bất kỳ người phản biện độc lập nào đọc `tables/mutants_manifest.csv` cũng biết chính xác mutant đó chết ở bài kiểm tra nào, đầu vào thứ mấy, điểm cắt nào, và lệch ở trường dữ liệu nào.

---

## Khối 3 : Phễu Dò Tìm Bằng Chứng Tiêu Diệt 3 Tầng Cho Một Mutant (`find_witness_for_mutant`)

### 1. Trích đoạn code gốc ([mut/filter.py:L79–L139](../../../mut/filter.py#L79-L139))


```python
def find_witness_for_mutant(
    spec: MutantSpec,
    inputs: Sequence[dict[str, Any]],
    norm_level: str = "N3",
    clock_seed_base: int = 1000,
) -> tuple[str, int, str, list[str]] | None:
    """Probe uninterrupted + MR1/MR3/MR4/MR2 across ``inputs`` to find first observable witness."""
    bf, sf = spec.make_factories()

    for inp_idx, inp in enumerate(inputs):
        seed = clock_seed_base + inp_idx * 17
        res_b1 = check_b1_end_to_end(
            workflow_id=spec.workflow,
            input_data=inp,
            clock_seed=seed,
            mutant_backend_factory=bf,
            mutant_session_factory=sf,
            norm_level=norm_level,
        )
        if res_b1.killed:
            return ("B1", inp_idx, "none", res_b1.diff_fields)

        cuts = get_valid_cuts(spec.workflow, inp)
        for cp in cuts:
            cut_seed = seed + cp.cut_k
            for mr_name, checker in (
                ("MR1", check_mr1),
                ("MR3", check_mr3),
                ("MR4", check_mr4),
                ("MR5", check_mr5),
            ):
                res: CheckResult = checker(
                    workflow_id=spec.workflow,
                    input_data=inp,
                    cut_k=cp.cut_k,
                    norm_level=norm_level,
                    clock_seed=cut_seed,
                    backend_factory=bf,
                    session_factory=sf,
                )
                if res.killed:
                    return (mr_name, inp_idx, str(cp.cut_k), res.diff_fields)

        cut_ids = [c.cut_k for c in cuts]
        for i in range(len(cut_ids)):
            for j in range(i + 1, len(cut_ids)):
                chain = [cut_ids[i], cut_ids[j]]
                res_mr2 = check_mr2(
                    workflow_id=spec.workflow,
                    input_data=inp,
                    cut_chain=chain,
                    norm_level=norm_level,
                    clock_seed=seed + cut_ids[i] * 10 + cut_ids[j],
                    backend_factory=bf,
                    session_factory=sf,
                )
                if res_mr2.killed:
                    return ("MR2", inp_idx, ",".join(str(k) for k in chain), res_mr2.diff_fields)

    return None

```
### 2. Giải phẫu Cú pháp Python

* **Kiểu trả về hợp `tuple[str, int, str, list[str]] | None` :**
  * Ngay khi bắt được lỗi đầu tiên (`if res.killed:`), hàm dùng `return (...)` thoát ngay khỏi mọi vòng lặp lồng nhau (*early return*), trả về bộ 4 giá trị `(ten_bai_kiem_tra, chi_so_input, chuoi_diem_cat, danh_sach_truong_lech)`.
  * Nếu chạy cạn sạch toàn bộ 50 đầu vào qua cả 3 tầng mà không có bất kỳ phép kiểm tra nào báo `killed == 1`, hàm chạm dòng `` và trả về `None` (kết luận tương đương thực nghiệm).
* **Tổ hợp cặp điểm cắt tăng chặt `for i in range(len(cut_ids)): for j in range(i + 1, len(cut_ids)):` :**
  * Bắt đầu `j` từ `i + 1` đảm bảo mọi chuỗi 2 điểm cắt `chain = [cut_ids[i], cut_ids[j]]` đều thỏa `cut_ids[i] < cut_ids[j]` (đúng yêu cầu không giảm của `check_mr2`).
  * Số cặp sinh ra cho mỗi đầu vào bằng đúng tổ hợp chập 2:

$$\binom{K}{2} = \frac{K(K - 1)}{2}$$

  (với $K = 3$ ở Workflow B ta có $\binom{3}{2} = 3$ cặp `[1,2], [1,3], [2,3]`; với $K = 4$ hoặc $5$ ở Workflow A ta có $6$ hoặc $10$ cặp).

### 3. Ý nghĩa Kỹ thuật & Liên Hệ Trực Tiếp Tới `tables/mutants_manifest.csv`

1. **Thứ tự ưu tiên từ rẻ đến đắt (`B1 -> MR1, MR3, MR4, MR5 -> MR2`):**
   Trên mỗi đầu vào `inp_idx`, hàm thử đường chạy đơn giản nhất không ngắt (`B1`) trước $\to$ rồi thử các quan hệ ngắt đơn điểm cắt (`MR1, MR3, MR4, MR5`) $\to$ cuối cùng mới thử chuỗi ngắt đôi (`MR2`). Nhờ thứ tự này:
   * Các mutant chết ngay ở 1 lần ngắt được ghi nhận witness gọn nhất ở `MR1`, `MR3`, `MR4`, hoặc `MR5`.
   * Chỉ những mutant **thực sự miễn nhiễm với mọi ca ngắt đơn** (`M13_B`, `M21_A`, `P06`) mới rơi xuống tầng 3 và lộ diện ở witness `MR2` với `witness_cuts = "1,2"` hoặc `"1,3"`!
2. **Tại sao trong `tables/mutants_manifest.csv`, 32/34 mutant có `witness_input_idx = 0`, riêng `M01_A2` và `M17_A` lại có `witness_input_idx = 1`?**
   * Với hạt giống sàng lọc của Workflow A (`20261207 + 5100 = 20266307`), đầu vào đầu tiên `inputs[0]` có `has_dependents = False` (hồ sơ cá nhân độc thân, không đi qua bước 2).
   * Cả `M01_A2` (xóa danh sách `dependents`) lẫn `M17_A` (xóa cờ rẽ nhánh `has_dependents`) đều không gây sai khác trên hồ sơ độc thân ở `inp_idx = 0`! Phễu quét tự động chuyển sang `inp_idx = 1` (có `has_dependents = True`) và lập tức tóm gọn cả hai tại `inp_idx = 1`!
3. **Khối lượng kiểm chứng đằng sau kết luận `None` cho 2 mutant tương đương:**
   Để được kết luận là `None` (`equivalent_removed`), `M18_B_eq` đã phải vượt qua trọn vẹn $50 \times (1 + 3 \times 4 + 3) = \mathbf{800}$ phép kiểm tra độc lập mà không lệch 1 trường nào; còn `M02_A_eq` vượt qua hơn $\mathbf{1,300}$ phép kiểm tra trên 50 hồ sơ của Workflow A!

---

## Khối 4 : Bộ Phát Lại Kiểm Chứng Độc Lập (`_SINGLE_CUT_CHECKERS` & `verify_manifest_witnesses`)

### 1. Trích đoạn code gốc ([mut/filter.py:L141–L186](../../../mut/filter.py#L141-L186))


```python
_SINGLE_CUT_CHECKERS = {
    "MR1": check_mr1,
    "MR3": check_mr3,
    "MR4": check_mr4,
    "MR5": check_mr5,
}


def verify_manifest_witnesses(
    manifest_rows: Sequence[MutantManifestRow],
    pool: Sequence[MutantSpec],
    n_inputs: int = 50,
    base_seed: int = 20261207,
    norm_level: str = "N3",
) -> None:
    """Replay every valid witness and verify removed candidates yield 0 kills across screening inputs."""
    from mut.independent_oracle import find_independent_witness

    specs = {m.mutant_id: m for m in pool}
    labels = {
        "SPEC_CONT_1": "MR1",
        "SPEC_CONT_2": "MR2",
        "SPEC_AUTH": "MR3",
        "SPEC_IDEMP": "MR4",
        "SPEC_JSON": "MR5",
    }
    for row in manifest_rows:
        spec = specs[row.mutant_id]
        inputs = generate_inputs(
            spec.workflow,
            n_inputs,
            seed=base_seed + (5100 if spec.workflow == "A" else 5200),
        )
        bf, sf = spec.make_factories()
        w = find_independent_witness(spec.workflow, bf, sf, inputs, norm_level, base_seed + 6000)
        if row.valid:
            assert w is not None, f"Witness replay failed for {row.mutant_id}: {row}"
            assert (labels[w[0]], str(w[1]), w[2], ";".join(w[3])) == (
                row.witness_check,
                row.witness_input_idx,
                row.witness_cuts,
                row.witness_diff_fields,
            ), f"Witness mismatch for {row.mutant_id}: got {w}, expected {row}"
        else:
            assert w is None, f"Equivalent-removed mutant {row.mutant_id} unexpectedly killed by {w}"

```

Hàm tạo lại đầu vào từ seed sàng lọc, tạo factory mới, rồi tìm lại witness bằng oracle đặc tả độc lập. Tuple tên kiểm tra, chỉ số đầu vào, điểm cắt và trường sai lệch phải khớp manifest. Tên `SPEC_CONT_1/2`, `SPEC_AUTH`, `SPEC_IDEMP`, `SPEC_JSON` được ánh xạ về nhãn MR trong manifest để tương thích định dạng cũ. Hàm hiện quét lại theo thứ tự đầu vào, không nhảy trực tiếp đến witness bằng bộ MR như phiên bản trước.

## Khối 5 : Hàm Điều Phối Sàng Lọc Toàn Cục & Xuất Biên Bản (`screen_all_mutants`)

### 1. Trích đoạn code gốc ([mut/filter.py:L188–L290](../../../mut/filter.py#L188-L290))


```python
def screen_all_mutants(
    mutants: Sequence[MutantSpec] | None = None,
    n_inputs: int = 50,
    base_seed: int = 20261207,
    norm_level: str = "N3",
    manifest_out: Path | None = None,
) -> tuple[list[MutantManifestRow], list[MutantSpec]]:
    """Use independent specification contracts to screen mutants across ``n_inputs`` random inputs."""
    from mut.independent_oracle import EQUIVALENCE_JUSTIFICATIONS, find_independent_witness

    pool = list(mutants) if mutants is not None else get_all_mutants()
    inputs_by_wf = {
        "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
        "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
    }

    manifest_rows: list[MutantManifestRow] = []
    valid_mutants: list[MutantSpec] = []
    labels = {
        "SPEC_CONT_1": "MR1",
        "SPEC_CONT_2": "MR2",
        "SPEC_AUTH": "MR3",
        "SPEC_IDEMP": "MR4",
        "SPEC_JSON": "MR5",
    }

    for spec in pool:
        wf_inputs = inputs_by_wf[spec.workflow]
        bf, sf = spec.make_factories()
        witness = find_independent_witness(
            spec.workflow,
            bf,
            sf,
            wf_inputs,
            norm_level=norm_level,
            clock_seed_base=base_seed + 6000,
        )
        if witness is not None:
            w_spec, w_idx, w_cuts, w_diffs = witness
            w_check = labels[w_spec]
            valid_mutants.append(spec)
            manifest_rows.append(
                MutantManifestRow(
                    mutant_id=spec.mutant_id,
                    operator_id=spec.operator_id,
                    workflow=spec.workflow,
                    fault_class=spec.fault_class,
                    expected_mrs=";".join(spec.expected_mrs),
                    is_equivalent_candidate=int(spec.is_equivalent_candidate),
                    n_screening_inputs=n_inputs,
                    valid=1,
                    status="valid",
                    witness_check=w_check,
                    witness_input_idx=str(w_idx),
                    witness_cuts=w_cuts,
                    witness_diff_fields=";".join(w_diffs),
                    description=spec.description,
                )
            )
        else:
            if spec.mutant_id not in EQUIVALENCE_JUSTIFICATIONS:
                raise ValueError(f"No independent witness or equivalence justification for {spec.mutant_id}")
            manifest_rows.append(
                MutantManifestRow(
                    mutant_id=spec.mutant_id,
                    operator_id=spec.operator_id,
                    workflow=spec.workflow,
                    fault_class=spec.fault_class,
                    expected_mrs=";".join(spec.expected_mrs),
                    is_equivalent_candidate=int(spec.is_equivalent_candidate),
                    n_screening_inputs=n_inputs,
                    valid=0,
                    status="equivalent_removed",
                    witness_check="",
                    witness_input_idx="",
                    witness_cuts="",
                    witness_diff_fields="",
                    description=spec.description,
                )
            )

    verify_manifest_witnesses(
        manifest_rows=manifest_rows,
        pool=pool,
        n_inputs=n_inputs,
        base_seed=base_seed,
        norm_level=norm_level,
    )

    if manifest_out is not None:
        manifest_out.parent.mkdir(parents=True, exist_ok=True)
        with manifest_out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(MANIFEST_COLUMNS)
            for row in manifest_rows:
                writer.writerow(row.to_row())

    if len(valid_mutants) < 20:
        raise AssertionError(
            f"Expected >= 20 valid non-equivalent mutants, found {len(valid_mutants)}"
        )

    return manifest_rows, valid_mutants
```

Sàng lọc dùng `find_independent_witness` với seed `base_seed + 5100/5200` và seed đồng hồ `base_seed + 6000`. Có witness độc lập thì giữ mutant. Nếu chưa có witness, chỉ hai mutant có lập luận ngữ nghĩa trong `EQUIVALENCE_JUSTIFICATIONS` được loại. Mutant chưa rõ kết luận gây `ValueError`, không bị tự động gán tương đương. Cấu hình hiện giữ 34/36 mutant. Guard số lượng tối thiểu là kiểm tra cấu hình, không bảo đảm lực thống kê.
