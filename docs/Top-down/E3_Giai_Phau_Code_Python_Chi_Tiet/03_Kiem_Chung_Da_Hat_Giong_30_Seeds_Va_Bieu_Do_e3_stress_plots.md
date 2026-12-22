# Chương 03: Kiểm Chứng Ổn Định Thứ Hạng 30 Seeds & Vẽ Biểu Đồ Đường Cong Diệt Lỗi (`exp/e3_stress.py`, `exp/plots.py`)

## Đồng bộ theo code `426dbca`

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E3 giữ S1/S2 gốc và bổ sung S1/S2_ctrl ghép slot. S2_ctrl giữ đầu vào, MR, số lần ngắt và seed đồng hồ, chỉ đổi cách chọn điểm cắt. Log có 3.062 dòng cho ba cấu hình qua 30 seed và hai golden. Kết quả AUC kiểm soát 30 seed là 0,9757/0,9707 với Holm p=0,0222 và A12=0,5467.

---

## Tổng quan cấu trúc 100% dòng code của 2 file được giải phẫu

### Bảng 1: Cấu trúc [`exp/e3_stress.py`](../../../exp/e3_stress.py) 

| source | component | purpose |
| --- | --- | --- |
| [L1–L49](../../../exp/e3_stress.py#L1-L49) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L50–L59](../../../exp/e3_stress.py#L50-L59) | `_run_schedule_strategy` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L62–L243](../../../exp/e3_stress.py#L62-L243) | `run_multiseed_ranking` | Evaluate MR (S1), B3 (S2), B4, B2, and B1 across all sensitivity seeds. |
| [L246–L252](../../../exp/e3_stress.py#L246-L252) | `main` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |


### Bảng 2: Cấu trúc [`exp/plots.py`](../../../exp/plots.py) (``, tập trung giải phẫu E3 tại `` & ``)

| source | component | purpose |
| --- | --- | --- |
| [L1–L25](../../../exp/plots.py#L1-L25) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L26–L112](../../../exp/plots.py#L26-L112) | `plot_e2_kill_by_class` | Render grouped bar chart of kill rates by fault class for MR, B1, B2, and B4. |
| [L115–L199](../../../exp/plots.py#L115-L199) | `plot_e3_kill_curve` | Render S1 vs. S2 (B3) kill-rate curves across budget checkpoints with 5-seed min-max bands. |
| [L202–L297](../../../exp/plots.py#L202-L297) | `plot_e4_false_alarms` | Render 1x2 false-alarm grid with 95% Wilson CIs for MR and B2 across N0-N3 and Z0-Z2. |
| [L300–L403](../../../exp/plots.py#L300-L403) | `plot_e4_component_ablation` | Render 1x2 leave-one-out normalization ablation chart across Z0-Z2 with 95% Wilson CIs. |


---

## Phần A: Giải Phẫu Toàn Bộ [`exp/e3_stress.py`](../../../exp/e3_stress.py) 

### A.1 Khối 1 : Imports, Schema 21 Cột & Hàm Thực Thi Nhẹ `_run_schedule_strategy`

#### 1. Trích đoạn code gốc ([e3_stress.py:L1–L59](../../../exp/e3_stress.py#L1-L59))


```python
"""Multi-seed E2/E3 ranking stability stress harness across all seven methods (MR, B3_ctrl, B3, B5, B4, B2, B1)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import statistics
from typing import Any

import yaml

from base.baselines import evaluate_config_on_target, execute_mr_schedule
from exp.e3 import compute_normalized_auc
from exp.stats import holm_step_down, vargha_delaney_a12, wilcoxon_paired
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import generate_s1_schedules, generate_s2_controlled_schedules, generate_s2_schedules
from mut.filter import screen_all_mutants

MULTISEED_RANKING_COLUMNS: tuple[str, ...] = (
    "seed",
    "mr_killed",
    "mr_kr300",
    "mr_auc",
    "mr_mean_rtk",
    "b3_ctrl_killed",
    "b3_ctrl_auc",
    "b3_killed",
    "b3_kr300",
    "b3_auc",
    "b3_mean_rtk",
    "b5_killed",
    "b5_kr300",
    "b4_killed",
    "b4_kr300",
    "b2_killed",
    "b2_kr300",
    "b1_killed",
    "b1_kr300",
    "a12_mr_vs_b1",
    "a12_mr_vs_b2",
    "a12_mr_vs_b4",
    "p_holm_mr_vs_b2",
    "p_holm_mr_vs_b4",
    "strict_kill_rank_holds",
)


def _run_schedule_strategy(
    schedules: list[Any],
    bf: Any,
    sf: Any,
    norm_level: str,
) -> tuple[int, int]:
    for idx_r, sched in enumerate(schedules, start=1):
        if execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level).killed:
            return 1, idx_r
    return 0, 0
```
#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **Vì sao E2 và E3 cần một bài stress test chung (`e2_e3_multiseed_ranking.csv`)?**
  * Ở E2, ta so sánh `MR` (dùng lịch `S1`) với `B4` (`MR1`-only trên `S1`), `B2` (DLD-style UI trên `S1`) và `B1` (chạy liền mạch end-to-end) tại một cấu hình hạt giống cố định. Ở E3, ta bổ sung thêm `B3` (bộ `MR1–MR5` đầy đủ nhưng chạy trên lịch ngẫu nhiên `S2`).
  * Một phản biện khắt khe có thể đặt câu hỏi: *"Liệu thứ tự xếp hạng `MR > B4 > B2 > B1` của E2 có bị đảo lộn nếu đổi hạt giống sinh lịch `seed` sang 30 hạt giống khác nhau của E3 hay không?"* File `exp/e3_stress.py` được viết để trả lời dứt điểm câu hỏi đó trên cùng một bảng 21 cột!
* **Hàm gọn nhẹ `_run_schedule_strategy` :** Tương đương logic dừng sớm của `_run_schedules_until_kill` trong `exp/e3.py`, nhưng bỏ hoàn toàn việc đo đồng hồ `time.perf_counter` và khởi tạo đối tượng `RunRecord` 17 trường (vì `e3_stress.py` không ghi vào `data/runs.csv`), giúp vòng lặp $30 \text{ seeds} \times 34 \text{ mutants} \times 4 \text{ strategies}$ chạy thanh thoát nhất có thể.

---

### A.2 Khối 2 : Cắt Bỏ Tính Toán Thừa Bằng Tiền Tính Toán Vector `B1`

#### 1. Trích đoạn code gốc ([e3_stress.py:L62–L106](../../../exp/e3_stress.py#L62-L106))


```python
def run_multiseed_ranking(
    config_path: Path,
    out_csv: Path,
    max_seeds: int | None = None,
    verbose: bool = True,
) -> list[dict[str, Any]]:
    """Evaluate MR (S1), B3 (S2), B4, B2, and B1 across all sensitivity seeds."""
    with config_path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    validate_cuts_against_config(cfg)

    base_seed = int(cfg["base_seed"])
    budget = int(cfg.get("e3_budget_per_mutant", 300))
    checkpoints = [int(c) for c in cfg.get("e3_checkpoints", [10, 25, 50, 100, 300])]
    norm_level = str(cfg.get("default_norm_level", "N3"))
    n_screen = int(cfg.get("e2_screening_inputs", 50))
    n_eval = int(cfg.get("e2_eval_inputs", 50))
    seeds = [int(s) for s in cfg.get("e3_sensitivity_seeds", [101 * i for i in range(1, 31)])]
    if max_seeds is not None:
        seeds = seeds[:max_seeds]

    _, valid_mutants = screen_all_mutants(n_inputs=n_screen, base_seed=base_seed, norm_level=norm_level)
    n_valid = len(valid_mutants)
    inputs_by_wf = {
        "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
        "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
    }

    # B1 is deterministic across schedule seeds on the fixed evaluation inputs.
    b1_kill_vec: list[float] = []
    for spec in valid_mutants:
        bf, sf = spec.make_factories()
        out_b1 = evaluate_config_on_target(
            config_name="B1",
            workflow_id=spec.workflow,
            inputs=inputs_by_wf[spec.workflow],
            budget=budget,
            seed=base_seed + (2100 if spec.workflow == "A" else 2200),
            backend_factory=bf,
            session_factory=sf,
            norm_level=norm_level,
        )
        b1_kill_vec.append(float(out_b1.killed))
    b1_killed_total = int(sum(b1_kill_vec))

```
#### 2. Giải phẫu Cú pháp Python & Tối ưu Hóa Thuật Toán

* **Cắt lát danh sách `if max_seeds is not None: seeds = seeds[:max_seeds]` :** Khi `max_seeds` được truyền qua CLI (ví dụ `--max-seeds 3` khi chạy kiểm tra khói nhanh), cú pháp slicing `seeds[:3]` chỉ giữ lại 3 hạt giống đầu `[101, 202, 303]`; khi để mặc định `None`, chạy trọn bộ 30 seeds.
* **Tại sao `B1` được tính ĐÚNG 1 LẦN bên ngoài vòng lặp `for seed in seeds:` ?**
  * Hãy xem lại định nghĩa `B1` tại [`base/baselines.py:L1–L697`](../../../base/baselines.py#L1-L697): `B1` là kiểm thử đầu-cuối **không có ngắt quãng** (`run_continuous` trên 50 đầu vào cố định `inputs_by_wf[wf]` với `clock_seed = wf_eval_seed + idx`).
  * Vì không hề gọi `generate_s1_schedules` hay `generate_s2_schedules`, kết quả của `B1` **bất biến tuyệt đối** đối với hạt giống lịch ngắt `seed` (`b1_killed_total == 0` trên toàn bộ 34 mutant vì mọi lỗi cấy trong E2/E3 đều là lỗi lưu/khôi phục trạng thái qua ranh giới phiên, chạy liền mạch không bao giờ lộ lỗi!). Tính `b1_kill_vec` một lần trước vòng lặp giúp tiết kiệm $29 \times 34 \times 50 = \mathbf{49.300}$ lượt chạy `run_continuous` dư thừa!

---

### A.3 Khối 3 : Vòng Lặp 30 Seeds, Kiểm Định 3 Cặp Holm & Chốt Chặn Bất Biến Thứ Hạng

#### 1. Trích đoạn code gốc ([e3_stress.py:L107–L256](../../../exp/e3_stress.py#L107-L256))


```python
    rows: list[dict[str, Any]] = []
    for seed in seeds:
        s1_scheds = {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
        s2_ctrl_scheds = {wf: generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
        s2_scheds = {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}

        mr_kills: list[float] = []
        mr_rtks: list[int] = []
        b3_ctrl_kills: list[float] = []
        b3_ctrl_rtks: list[int] = []
        b3_kills: list[float] = []
        b3_rtks: list[int] = []
        b5_kills: list[float] = []
        b4_kills: list[float] = []
        b2_kills: list[float] = []

        for spec in valid_mutants:
            bf, sf = spec.make_factories()
            wf = spec.workflow

            k_mr, rtk_mr = _run_schedule_strategy(s1_scheds[wf], bf, sf, norm_level)
            mr_kills.append(float(k_mr))
            mr_rtks.append(rtk_mr if k_mr else budget + 1)

            k_b3c, rtk_b3c = _run_schedule_strategy(s2_ctrl_scheds[wf], bf, sf, norm_level)
            b3_ctrl_kills.append(float(k_b3c))
            b3_ctrl_rtks.append(rtk_b3c if k_b3c else budget + 1)

            k_b3, rtk_b3 = _run_schedule_strategy(s2_scheds[wf], bf, sf, norm_level)
            b3_kills.append(float(k_b3))
            b3_rtks.append(rtk_b3 if k_b3 else budget + 1)

            out_b5 = evaluate_config_on_target(
                config_name="B5",
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            b5_kills.append(float(out_b5.killed))

            out_b4 = evaluate_config_on_target(
                config_name="B4",
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            b4_kills.append(float(out_b4.killed))

            out_b2 = evaluate_config_on_target(
                config_name="B2",
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            b2_kills.append(float(out_b2.killed))

        mr_killed = int(sum(mr_kills))
        b3_ctrl_killed = int(sum(b3_ctrl_kills))
        b3_killed = int(sum(b3_kills))
        b5_killed = int(sum(b5_kills))
        b4_killed = int(sum(b4_kills))
        b2_killed = int(sum(b2_kills))

        mr_cp = [sum(1.0 for r in mr_rtks if r <= c) / float(n_valid) for c in checkpoints]
        b3_ctrl_cp = [sum(1.0 for r in b3_ctrl_rtks if r <= c) / float(n_valid) for c in checkpoints]
        b3_cp = [sum(1.0 for r in b3_rtks if r <= c) / float(n_valid) for c in checkpoints]
        mr_auc = round(compute_normalized_auc(mr_cp, checkpoints, budget), 6)
        b3_ctrl_auc = round(compute_normalized_auc(b3_ctrl_cp, checkpoints, budget), 6)
        b3_auc = round(compute_normalized_auc(b3_cp, checkpoints, budget), 6)

        _, p_b1 = wilcoxon_paired(mr_kills, b1_kill_vec, alternative="two-sided")
        _, p_b2 = wilcoxon_paired(mr_kills, b2_kills, alternative="two-sided")
        _, p_b4 = wilcoxon_paired(mr_kills, b4_kills, alternative="two-sided")
        _, p_b2_holm, p_b4_holm = holm_step_down([p_b1, p_b2, p_b4])

        a12_b1 = round(vargha_delaney_a12(mr_kills, b1_kill_vec), 4)
        a12_b2 = round(vargha_delaney_a12(mr_kills, b2_kills), 4)
        a12_b4 = round(vargha_delaney_a12(mr_kills, b4_kills), 4)
        rank_ok = int(mr_killed == b3_ctrl_killed == b3_killed == n_valid and mr_killed > b5_killed > b4_killed > b2_killed > b1_killed_total)

        row = {
            "seed": seed,
            "mr_killed": mr_killed,
            "mr_kr300": round(mr_killed / float(n_valid), 4),
            "mr_auc": mr_auc,
            "mr_mean_rtk": round(float(statistics.mean(mr_rtks)), 2),
            "b3_ctrl_killed": b3_ctrl_killed,
            "b3_ctrl_auc": b3_ctrl_auc,
            "b3_killed": b3_killed,
            "b3_kr300": round(b3_killed / float(n_valid), 4),
            "b3_auc": b3_auc,
            "b3_mean_rtk": round(float(statistics.mean(b3_rtks)), 2),
            "b5_killed": b5_killed,
            "b5_kr300": round(b5_killed / float(n_valid), 4),
            "b4_killed": b4_killed,
            "b4_kr300": round(b4_killed / float(n_valid), 4),
            "b2_killed": b2_killed,
            "b2_kr300": round(b2_killed / float(n_valid), 4),
            "b1_killed": b1_killed_total,
            "b1_kr300": round(b1_killed_total / float(n_valid), 4),
            "a12_mr_vs_b1": a12_b1,
            "a12_mr_vs_b2": a12_b2,
            "a12_mr_vs_b4": a12_b4,
            "p_holm_mr_vs_b2": round(p_b2_holm, 8),
            "p_holm_mr_vs_b4": round(p_b4_holm, 8),
            "strict_kill_rank_holds": rank_ok,
        }
        rows.append(row)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(MULTISEED_RANKING_COLUMNS)
        for row in rows:
            writer.writerow([row[col] for col in MULTISEED_RANKING_COLUMNS])

    if any(r["strict_kill_rank_holds"] != 1 for r in rows):
        raise AssertionError("Multi-seed ranking invariant MR=B3_ctrl=B3(34) > B5 > B4 > B2 > B1 failed on at least one seed")

    if verbose:
        n_ok = sum(r["strict_kill_rank_holds"] for r in rows)
        print(
            f"[STRESS-E3] Verified {len(rows)} seeds: strict ranking MR=B3_ctrl=B3=34 > B5 > B4 > B2 > B1 held on {n_ok}/{len(rows)} seeds -> {out_csv}"
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run multi-seed E2/E3 ranking stability stress check.")
    parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
    parser.add_argument("--out", type=Path, default=Path("tables/e2_e3_multiseed_ranking.csv"))
    parser.add_argument("--max-seeds", type=int, default=None)
    args = parser.parse_args()
    run_multiseed_ranking(args.config, args.out, max_seeds=args.max_seeds, verbose=True)


if __name__ == "__main__":
    main()
```

Harness xét đủ bảy phương pháp MR, B3_ctrl, B3, B5, B4, B2 và B1 trên 30 seed. Điều kiện thứ hạng hiện kiểm tra `MR = B3_ctrl = B3 = 34 > B5 > B4 > B2 > B1`. Không còn bỏ qua B5/B3_ctrl trong cờ `strict_kill_rank_holds`. Các cột AUC và RTK vẫn giúp phân biệt các chiến lược cùng đạt 34/34 ở ngân sách cuối.

## Phần B: Giải Phẫu Biểu Đồ Đường Cong Diệt Lỗi Trong [`exp/plots.py`](../../../exp/plots.py) (`` & ``)

### B.1 Khối 1 : Cấu Hình Matplotlib Chạy Không Màn Hình (`Agg` Backend)

#### 1. Trích đoạn code gốc ([plots.py:L1–L13](../../../exp/plots.py#L1-L13))


```python
"""Headless Matplotlib plotting helpers for P0 experiments (PDF + PNG export)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

```
#### 2. Giải phẫu Cú pháp Python & Quy tắc Thứ tự Import

* Tại sao dòng `matplotlib.use("Agg")`  phải đặt **xen giữa** `import matplotlib` và `import matplotlib.pyplot as plt`?
  * Khi `matplotlib.pyplot` được nạp, nó lập tức khởi tạo backend cửa sổ đồ họa mặc định (như `MacOSX`, `TkAgg`, hoặc `QtAgg`). Trên máy chủ CI/Linux không có màn hình hiển thị (`headless`) hoặc khi chạy trong tiến trình nền tự động, việc mở cửa sổ GUI có thể gây treo hoặc văng lỗi `TclError: no display name`.
  * Gọi `matplotlib.use("Agg")` (*Anti-Grain Geometry* — bộ kết xuất raster/vector thuần trong bộ nhớ RAM) **trước khi** nạp `pyplot` khóa cứng chế độ xuất file ngầm an toàn 100% trên mọi hệ điều hành.

---

### B.2 Khối 2 : Dựng Khung Đồ Thị, Đường Trung Bình & Dải Bóng Mờ `min–max` 5 Seeds (`ax.fill_between`)

#### 1. Trích đoạn code gốc ([plots.py:L112–L153](../../../exp/plots.py#L112-L153))


```python
    return out_pdf, out_png


def plot_e3_kill_curve(
    summary_rows: list[dict[str, Any]],
    seed_curves: dict[str, list[list[float]]],
    checkpoints: Sequence[int],
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render S1 vs. S2 (B3) kill-rate curves across budget checkpoints with 5-seed min-max bands."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cp_list = [int(c) for c in checkpoints]
    xs = [0, *cp_list]

    fig, ax = plt.subplots(figsize=(8.6, 4.5))
    styles: dict[str, tuple[str, str, str, str, tuple[int, int]]] = {
        "S1": ("S1 Stratified", "#1f77b4", "-", "o", (0, 8)),
        "S2_ctrl": ("S2_ctrl (Controlled Random)", "#2ca02c", "-.", "^", (0, -22)),
        "S2": ("S2 / B3 Random Cut", "#d62728", "--", "s", (0, -14)),
    }

    for row in summary_rows:
        strat = str(row["strategy"])
        name_prefix, color, linestyle, marker, text_offset = styles.get(
            strat,
            (strat, "#333333", "-", "^", (0, 8)),
        )
        ys = [0.0, *[float(row[f"kr_{c}"]) for c in cp_list]]
        curves = [[0.0, *c] for c in seed_curves.get(strat, [])]
        if curves:
            mins = [min(c[i] for c in curves) for i in range(len(xs))]
            maxs = [max(c[i] for c in curves) for i in range(len(xs))]
            ax.fill_between(xs, mins, maxs, color=color, alpha=0.16)

        label = f"{name_prefix} (AUC = {float(row['auc_norm']):.4f})"
        ax.plot(
            xs,
```
#### 2. Giải phẫu Cú pháp Python & Ngữ pháp Trực quan (Visual Grammar)

* **`out_pdf.with_suffix(".png")` :** Phương thức tiện lợi của `pathlib.Path` tự động thay phần mở rộng `.pdf` thành `.png` nếu người gọi không truyền `out_png` riêng.
* **Bảng mã hóa kép `styles` thân thiện in đen trắng :** Mỗi chiến lược không chỉ phân biệt bằng màu sắc (`#1f77b4` xanh lam vs `#d62728` đỏ gạch) mà còn phân biệt đồng thời bằng **kiểu nét** (`"-"` nét liền vs `"--"` nét đứt) và **hình dạng điểm đánh dấu** (`"o"` hình tròn vs `"s"` hình vuông). Khi bài báo CCIS được in giấy đen trắng, người đọc vẫn phân biệt rõ hai đường ngay lập tức!
* **Thuật toán tính đường bao `mins` và `maxs` qua 5 seeds :**
  * `seed_curves["S1"]` (tạo từ `exp/e3.py:`) là danh sách 5 đường cong ứng với 5 seeds `[101..505]`, mỗi đường dài 5 phần tử ứng với `[10, 25, 50, 100, 300]`.
  * `curves = [[0.0, *c] for c in seed_curves.get(strat, [])]` gắn thêm điểm gốc `0.0` vào đầu mỗi đường để khớp độ dài `len(xs) == 6` (`[0, 10, 25, 50, 100, 300]`).
  * Với từng vị trí hoành độ `i` từ `0` đến `5`:
    * `mins[i] = min(c[i] for c in curves)` lấy giá trị thấp nhất trong 5 seeds tại mốc ngân sách `xs[i]`.
    * `maxs[i] = max(c[i] for c in curves)` lấy giá trị cao nhất trong 5 seeds tại mốc ngân sách `xs[i]`.
  * `ax.fill_between(xs, mins, maxs, color=color, alpha=0.16)` tô vùng đa giác kẹp giữa biên dưới `mins` và biên trên `maxs` với độ trong suốt `16%`.
  * **Ý nghĩa trực quan đắt giá trên biểu đồ:** Từ mốc `x = 25` trở đi, `mins` và `maxs` của `S1` **chập làm một tại `1.0000`** (dải bóng mờ màu xanh biến mất hoàn toàn vì phương sai bằng 0!), trong khi dải bóng mờ màu đỏ của `S2` phình rộng ở `x = 10..50` (ví dụ tại `x = 10` trải từ `0.6765` ở `seed=202` đến `0.8824` ở `seed=101`; tại `x = 25` trải từ `0.8235` ở `seed=505` đến `0.9706` ở `seed=303`), cho người đọc *nhìn thấy bằng mắt thường* sự bất ổn định của lấy mẫu ngẫu nhiên!

---

### B.3 Khối 3 : Nhãn Phần Trăm Chống Đè Chữ & Xuất PDF Tất Định

#### 1. Trích đoạn code gốc ([plots.py:L154–L188](../../../exp/plots.py#L154-L188))


```python
            ys,
            color=color,
            linestyle=linestyle,
            marker=marker,
            linewidth=2.0,
            markersize=6.0,
            label=label,
        )

        for idx, c in enumerate(cp_list, start=1):
            if c in (10, 25) and strat in ("S1", "S2"):
                ax.annotate(
                    f"{ys[idx]:.1%}",
                    (xs[idx], ys[idx]),
                    textcoords="offset points",
                    xytext=text_offset,
                    ha="center",
                    fontsize=7.6,
                    color=color,
                    fontweight="bold",
                )

    ax.set_xlim(0, max(xs) + 8)
    ax.set_ylim(0.0, 1.08)
    ax.set_xticks(xs)
    ax.set_xticklabels([str(x) for x in xs], fontsize=9.0)
    ax.set_xlabel("Execution Budget (runs per mutant)", fontsize=10)
    ax.set_ylabel("Mean Mutation Kill Rate (5 seeds)", fontsize=10)
    title_txt = (
        "E3 (RQ3): Kill Rate vs. Budget — S1 vs. S2_ctrl & S2 (B3)"
        if any(str(r["strategy"]) == "S2_ctrl" for r in summary_rows)
        else "E3 (RQ3): Kill Rate vs. Budget — S1 Stratified vs. S2 (B3) Random Cut"
    )
    ax.set_title(title_txt, fontsize=11)
    ax.yaxis.grid(True, linestyle="--", alpha=0.45)
```
#### 2. Giải phẫu Cú pháp Python & Tinh Chỉnh Xuất Bản

* **Tại sao `enumerate(cp_list, start=1)` lại bắt đầu từ `1` ?**
  * Vì `cp_list` là `[10, 25, 50, 100, 300]` (5 phần tử), còn `xs` và `ys` đã được chèn thêm điểm gốc `(0, 0.0)` ở chỉ số `0` (`6` phần tử)! Đặt `start=1` làm cho `idx = 1` trỏ đúng vào `xs[1] = 10, ys[1] = kr_10` và `idx = 2` trỏ đúng vào `xs[2] = 25, ys[2] = kr_25`.
* **Định dạng phần trăm `f"{ys[idx]:.1%}"` & Tách hướng `text_offset` :**
  * Cú pháp `:.1%` trong f-string tự động nhân số thực với `100`, làm tròn 1 chữ số thập phân và gắn ký hiệu `%` (`0.8294` $\to$ `"82.9%"`, `1.0` $\to$ `"100.0%"`, `0.8059` $\to$ `"80.6%"`, `0.9059` $\to$ `"90.6%"`).
  * Tại `x = 10`, hai điểm `82.9%` (`S1`) và `80.6%` (`S2`) nằm rất sát nhau. Nhờ khai báo `text_offset = (0, 8)` (dịch lên trên `+8` point) cho `S1` và `text_offset = (0, -14)` (dịch xuống dưới `-14` point) cho `S2` kết hợp `textcoords="offset points"`, hai con số tách về hai phía đối diện của đường cong, không bao giờ đè lên nhau!
* **Mẹo xuất file PDF tái lập `metadata={"CreationDate": None}` :**
  * Mặc định, mỗi lần Matplotlib xuất file `.pdf`, nó nhúng dấu thời gian thực lúc tạo file (`CreationDate`) vào header PDF, khiến mỗi lần chạy `make e3` lại làm file `.pdf` bị báo `git diff` dù hình vẽ không đổi một pixel nào! Truyền `metadata={"CreationDate": None}` xóa trường thời gian này khỏi metadata của PDF để giữ kho git sạch sẽ và tái lập.
* **`plt.close(fig)` :** Giải phóng ngay lập tức bộ nhớ khung vẽ khỏi trình quản lý toàn cục của `pyplot`, tránh cảnh báo tràn bộ nhớ khi `pytest` gọi `run_e3` nhiều lần liên tiếp trong cùng một tiến trình.
