# Chương 02: Giải Phẫu Chi Tiết `exp/e4.py`  & Đồ Thị E4 Trong `exp/plots.py` 

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Bảng thành phần có 24 ô cumulative và 24 ô leave-one-out. Safety có 34 mutant × ba mức nhiễu; mỗi tổ hợp tìm witness đầu tiên rồi kiểm tra golden và hợp đồng độc lập cùng lịch/seed. CSV vẫn xuất Wilson cho 102 tổ hợp và kiểm định với hằng số DLD 0,104. Đây là mô tả cách code tính; suy luận quần thể từ các quan sát lặp theo mutant cần thận trọng. DLD gốc báo tỷ lệ vi phạm giả trung bình theo ứng dụng, khác mẫu số lịch golden của P0.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E4 đánh giá 24 ô chính, 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out) và 102 tổ hợp safety trên đủ 34 mutant × Z0/Z1/Z2. Lỗi N3 được phát lại bằng oracle độc lập tại đúng lịch và seed nhiễu. Log có 9.804 dòng E4 trên tổng 13.996 dòng. N3 vẫn xác nhận 102/102 lỗi và không có báo động giả trên golden.

---

## Phần A: Giải Phẫu Toàn Bộ 950 Dòng Của [`exp/e4.py`](../../../exp/e4.py)

### Tổng quan cấu trúc 100% dòng code của `exp/e4.py` 

| source | component | purpose |
| --- | --- | --- |
| [L1–L163](../../../exp/e4.py#L1-L163) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L164–L171](../../../exp/e4.py#L164-L171) | `_load_config` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L174–L179](../../../exp/e4.py#L174-L179) | `_write_csv` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L182–L190](../../../exp/e4.py#L182-L190) | `_one_proportion_less_z_test` | One-sample score z-test testing H1: p < p0. |
| [L193–L217](../../../exp/e4.py#L193-L217) | `_run_golden_schedule` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L220–L374](../../../exp/e4.py#L220-L374) | `_evaluate_norm_cell` | Evaluate one (oracle, noise_level, norm_profile) cell and return (cell_row, ablation_row, run_records, alarm_vec). |
| [L377–L426](../../../exp/e4.py#L377-L426) | `_run_paired_mcnemar_family` | Exact McNemar ghép cặp, CI Newcombe và Holm. |
| [L429–L452](../../../exp/e4.py#L429-L452) | `_evaluate_mutant_noisy_schedules` | Run mutant across ``schedules`` under deterministic per-schedule noise until first kill. |
| [L455–L933](../../../exp/e4.py#L455-L933) | `run_e4` | Điều phối golden, ablation và 102 tổ hợp witness độc lập. |
| [L936–L960](../../../exp/e4.py#L936-L960) | `_print_summary` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L963–L972](../../../exp/e4.py#L963-L972) | `main` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |


---

### Khối A.1 : Docstring & Kiến Trúc Kết Nối 9 Module Qua `import`

#### 1. Trích đoạn code gốc ([exp/e4.py:L1–L35](../../../exp/e4.py#L1-L35))


```python
"""Experiment E4 (RQ4): False-alarm rate, flakiness, and N0-N3 safety check under noise Z0-Z2."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
import time
from typing import Any

from scipy import stats as scipy_stats
import yaml

from base.baselines import check_b2_dld_style, execute_mr_schedule
from exp.plots import plot_e4_component_ablation, plot_e4_false_alarms
from exp.schema import RunRecord, rewrite_runs_csv_for_exp
from exp.stats import (
    exact_mcnemar_test,
    holm_step_down,
    paired_proportion_diff_ci,
    two_proportion_z_test,
    wilson_ci,
)
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import InterruptionSchedule, generate_s1_schedules
from mr.noise import VALID_NOISE_LEVELS, make_noisy_factories
from mr.normalize import (
    VALID_NORM_LEVELS,
    VALID_NORM_PROFILES,
    classify_spurious_diff_components,
)
from mut.filter import screen_all_mutants

```

Safety check dùng đủ 34 mutant ở Z0, Z1 và Z2, tạo 102 tổ hợp và 204 dòng N0/N3. Không còn lấy `valid_mutants[::2]`. Tại lịch N3 phát hiện lỗi, chạy golden cùng lịch/seed và phát lại bằng hợp đồng độc lập từ `mut/independent_oracle.py`. Chỉ ghi nhận lỗi thật khi có trường sai lệch chung với oracle độc lập và golden không báo động giả. `masked_by_n3 = 1 - genuine_detected`, không suy từ riêng phán quyết N0. Bảng lưu `independent_contract`, `independent_diff_fields`, `independent_clock_seed`, `independent_noise_seed`. Log chọn `n0_sched` hoặc `kill_sched` đúng theo cấp N. Tổng E4 là 9.804 dòng.

### Khối A.2 : Hằng Số Oracle, 4 Schema Bảng CSV & Bảng Ánh Xạ `_PROFILE_METADATA`

#### 1. Trích đoạn code gốc ([exp/e4.py:L36–L162](../../../exp/e4.py#L36-L162))


```python
ORACLES: tuple[str, ...] = ("MR", "B2")

E4_TABLE_COLUMNS: tuple[str, ...] = (
    "oracle",
    "noise_level",
    "norm_level",
    "n_schedules_a",
    "false_alarms_a",
    "fa_rate_a",
    "n_schedules_b",
    "false_alarms_b",
    "fa_rate_b",
    "n_schedules_total",
    "false_alarms_total",
    "false_alarm_rate",
    "wilson_ci_low",
    "wilson_ci_high",
    "below_dld_10_4_pct",
    "mean_spurious_fields",
    "flaky_same_seed_flips",
    "flaky_same_seed_rate",
    "flaky_env_resample_flips",
    "flaky_env_resample_rate",
)

E4_STATS_COLUMNS: tuple[str, ...] = (
    "family",
    "comparison",
    "test_method",
    "oracle",
    "noise_level",
    "norm_level",
    "k1",
    "n1",
    "rate1",
    "k2_or_ref",
    "n2",
    "rate2_or_ref",
    "diff_rate",
    "ci_low",
    "ci_high",
    "mcnemar_b",
    "mcnemar_c",
    "z_stat",
    "p_value",
    "p_value_holm",
    "significant_005",
)

E4_SAFETY_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "noise_level",
    "n0_killed",
    "n0_runs_to_kill",
    "n0_mr_violated",
    "n0_diff_fields",
    "n0_noise_polluted",
    "n3_killed",
    "n3_runs_to_kill",
    "n3_mr_violated",
    "n3_diff_fields",
    "golden_same_sched_n3_fa",
    "biz_fault_attributed",
    "independent_contract",
    "independent_diff_fields",
    "independent_clock_seed",
    "independent_noise_seed",
    "masked_by_n3",
)

E4_MASKING_SUMMARY_COLUMNS: tuple[str, ...] = (
    "noise_level",
    "n_mutants",
    "genuine_detected",
    "masked_count",
    "fault_masking_rate",
    "masking_wilson_ci_low",
    "masking_wilson_ci_high",
    "n0_noise_polluted_count",
    "golden_mr_n3_fa_rate",
    "golden_mr_n3_fa_ci_low",
    "golden_mr_n3_fa_ci_high",
)

E4_COMPONENT_ABLATION_COLUMNS: tuple[str, ...] = (
    "oracle",
    "noise_level",
    "norm_profile",
    "profile_kind",
    "ablation_target",
    "n_schedules_a",
    "false_alarms_a",
    "fa_rate_a",
    "n_schedules_b",
    "false_alarms_b",
    "fa_rate_b",
    "n_schedules_total",
    "false_alarms_total",
    "false_alarm_rate",
    "wilson_ci_low",
    "wilson_ci_high",
    "below_dld_10_4_pct",
    "ts_trigger_rate",
    "id_trigger_rate",
    "token_trigger_rate",
    "unordered_trigger_rate",
    "mean_spurious_fields",
    "flaky_same_seed_flips",
    "flaky_same_seed_rate",
    "flaky_env_resample_flips",
    "flaky_env_resample_rate",
)

_PROFILE_METADATA: dict[str, tuple[str, str]] = {
    "N0": ("cumulative", "none"),
    "N1": ("cumulative", "timestamps"),
    "N2": ("cumulative", "timestamps+ids"),
    "N3": ("cumulative", "full"),
    "N3_no_timestamps": ("leave_one_out", "timestamps"),
    "N3_no_ids": ("leave_one_out", "ids_invoices"),
    "N3_no_tokens": ("leave_one_out", "tokens_nonces"),
    "N3_no_unordered": ("leave_one_out", "unordered_lists"),
}

```
### Khối A.3 : Kiểm Định Z Một Mẫu So Với DLD `10.4%` (`_one_proportion_less_z_test`) & Thực Thi Lịch Golden (`_run_golden_schedule`)

#### 1. Trích đoạn code gốc ([exp/e4.py:L164–L218](../../../exp/e4.py#L164-L218))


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


def _one_proportion_less_z_test(k: int, n: int, p0: float) -> tuple[float, float]:
    """One-sample score z-test testing H1: p < p0."""
    if n <= 0 or not (0.0 < p0 < 1.0):
        raise ValueError(f"Invalid inputs n={n}, p0={p0}")
    p_hat = k / float(n)
    se = math.sqrt(p0 * (1.0 - p0) / float(n))
    z = (p_hat - p0) / se
    p_val = float(scipy_stats.norm.cdf(z))
    return (float(z), min(1.0, max(0.0, p_val)))


def _run_golden_schedule(
    oracle: str,
    sched: InterruptionSchedule,
    noise_level: str,
    norm_level: str,
    noise_seed: int,
) -> tuple[int, str, list[str], float]:
    bf, sf = make_noisy_factories(noise_level, noise_seed)
    t0 = time.perf_counter()
    if oracle == "MR":
        res = execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level)
    elif oracle == "B2":
        res = check_b2_dld_style(
            workflow_id=sched.workflow_id,
            input_data=sched.input_data,
            cut_k=sched.cut_chain[0],
            clock_seed=sched.clock_seed,
            backend_factory=bf,
            session_factory=sf,
            norm_level=norm_level,
        )
    else:
        raise ValueError(f"Unsupported E4 oracle: {oracle!r}")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return res.killed, res.mr_violated, res.diff_fields, elapsed_ms

```
#### 2. Giải phẫu Toán học & Kỹ thuật

* **Toán học của `_one_proportion_less_z_test(k, n, p0)` :**
  * Ta cần kiểm định giả thuyết không $H_0: p \ge p_0$ đối đầu giả thuyết đối một phía $H_1: p < p_0$, trong đó $p_0 = 0.104$ là tỉ lệ báo động giả tham chiếu của DLD.
  * Vì đây là **score z-test** (kiểm định điểm số dưới giả thuyết không $H_0: p = p_0$), sai số chuẩn (standard error) được tính tại $p_0$ thay vì tại $\hat{p}$ (giúp công thức hoàn toàn xác định ngay cả khi $k = 0 \Rightarrow \hat{p} = 0$!):

$$
\hat{p} = \frac{k}{n}, \qquad \text{SE}_0 = \sqrt{\frac{p_0 (1 - p_0)}{n}}, \qquad z = \frac{\hat{p} - p_0}{\text{SE}_0}, \qquad p\text{-value} = \Phi(z)
$$

  * Thay số thực tế của mọi ô `N3` trong E4 ($k = 0, n = 400, p_0 = 0.104$):

$$
\text{SE}_0 = \sqrt{\frac{0.104 \times 0.896}{400}} = \sqrt{0.00023296} \approx 0.01526303, \qquad z = \frac{0 - 0.104}{0.01526303} \approx -6.8139
$$

  * Với $z = -6.8139$, xác suất đuôi trái $\Phi(-6.8139) \approx 4.75 \times 10^{-12}$ (khi làm tròn 8 chữ số thập phân trong CSV là `0.0`), bác bỏ hoàn toàn $H_0$.
* **Sự tách biệt giữa `clock_seed` và `noise_seed` trong `_run_golden_schedule` :**
  * `sched.clock_seed` là hạt giống đồng hồ cơ sở gắn cố định với lịch `InterruptionSchedule`.
  * `noise_seed` được truyền vào `make_noisy_factories(noise_level, noise_seed)` để điều khiển riêng dòng nhiễu môi trường `(bf, sf)`. Nhờ tách đôi hai hạt giống này, ta có thể giữ nguyên lịch kiểm thử `sched` mà chỉ đổi `noise_seed -> noise_seed + 500_000` để đo thuần khiết độ chập chờn do môi trường biến động!
  * Chú ý: vì đang chạy trên **Golden SUT** (không cấy mutant nào), bất cứ khi nào `res.killed == 1`, đó chính là **1 báo động giả (false alarm)**!

---

### Khối A.4 : Trái Tim Của E4 — Đánh Giá Một Ô Chuẩn Hóa (`_evaluate_norm_cell`), `SameSeed` vs `EnvResample` & Cổng Nghiệm Thu Cấp Ô

#### 1. Trích đoạn code gốc ([exp/e4.py:L220–L375](../../../exp/e4.py#L220-L375))


```python
def _evaluate_norm_cell(
    oracle: str,
    noise_level: str,
    norm_profile: str,
    schedules_by_wf: dict[str, list[InterruptionSchedule]],
    base_seed: int,
    n_per_wf: int,
    dld_ref: float,
    record_runs: bool,
) -> tuple[dict[str, Any], dict[str, Any], list[RunRecord], list[int]]:
    """Evaluate one (oracle, noise_level, norm_profile) cell and return (cell_row, ablation_row, run_records, alarm_vec)."""
    fa_by_wf: dict[str, int] = {"A": 0, "B": 0}
    same_seed_flips = 0
    env_resample_flips = 0
    spurious_field_counts: list[int] = []
    comp_counts: dict[str, int] = {
        "timestamps": 0,
        "ids_invoices": 0,
        "tokens_nonces": 0,
        "unordered_lists": 0,
    }
    records: list[RunRecord] = []
    alarm_vec: list[int] = []

    for wf_idx, wf in enumerate(("A", "B")):
        wf_offset = wf_idx * 1000
        for idx, sched in enumerate(schedules_by_wf[wf]):
            noise_seed = base_seed + 900_000 + wf_offset + idx * 17
            k1, mr_v, diffs, elapsed_ms = _run_golden_schedule(
                oracle=oracle,
                sched=sched,
                noise_level=noise_level,
                norm_level=norm_profile,
                noise_seed=noise_seed,
            )
            fa_by_wf[wf] += k1
            alarm_vec.append(int(k1))
            spurious_field_counts.append(len(diffs))
            for comp in classify_spurious_diff_components(diffs):
                comp_counts[comp] += 1

            k_same, _, _, _ = _run_golden_schedule(
                oracle=oracle,
                sched=sched,
                noise_level=noise_level,
                norm_level=norm_profile,
                noise_seed=noise_seed,
            )
            if k_same != k1:
                same_seed_flips += 1

            k_env, _, _, _ = _run_golden_schedule(
                oracle=oracle,
                sched=sched,
                noise_level=noise_level,
                norm_level=norm_profile,
                noise_seed=noise_seed + 500_000,
            )
            if k_env != k1:
                env_resample_flips += 1

            if record_runs:
                records.append(
                    RunRecord(
                        exp="E4",
                        workflow=wf,
                        mutant_id="",
                        config=oracle,
                        strategy="S1",
                        seed=noise_seed,
                        schedule_id=sched.schedule_id,
                        cut_k=",".join(str(k) for k in sched.cut_chain),
                        cut_class=sched.cut_class,
                        n_interrupts=sched.n_interrupts,
                        killed=k1,
                        mr_violated=mr_v,
                        diff_fields=";".join(diffs),
                        runs_to_kill=1 if k1 else 0,
                        time_ms=elapsed_ms,
                        norm_level=norm_profile,
                        noise_level=noise_level,
                    )
                )

    n_total = n_per_wf * 2
    fa_total = fa_by_wf["A"] + fa_by_wf["B"]
    fa_rate = fa_total / float(n_total)
    ci_lo, ci_hi = wilson_ci(fa_total, n_total, confidence=0.95)
    below_dld = int(fa_rate < dld_ref and ci_hi < dld_ref)
    mean_spurious = round(sum(spurious_field_counts) / float(n_total), 3)
    same_rate = round(same_seed_flips / float(n_total), 4)
    env_rate = round(env_resample_flips / float(n_total), 4)

    cell_row = {
        "oracle": oracle,
        "noise_level": noise_level,
        "norm_level": norm_profile,
        "n_schedules_a": n_per_wf,
        "false_alarms_a": fa_by_wf["A"],
        "fa_rate_a": round(fa_by_wf["A"] / float(n_per_wf), 4),
        "n_schedules_b": n_per_wf,
        "false_alarms_b": fa_by_wf["B"],
        "fa_rate_b": round(fa_by_wf["B"] / float(n_per_wf), 4),
        "n_schedules_total": n_total,
        "false_alarms_total": fa_total,
        "false_alarm_rate": round(fa_rate, 4),
        "wilson_ci_low": round(ci_lo, 4),
        "wilson_ci_high": round(ci_hi, 4),
        "below_dld_10_4_pct": below_dld,
        "mean_spurious_fields": mean_spurious,
        "flaky_same_seed_flips": same_seed_flips,
        "flaky_same_seed_rate": same_rate,
        "flaky_env_resample_flips": env_resample_flips,
        "flaky_env_resample_rate": env_rate,
    }
    profile_kind, ablation_target = _PROFILE_METADATA[norm_profile]
    ablation_row = {
        "oracle": oracle,
        "noise_level": noise_level,
        "norm_profile": norm_profile,
        "profile_kind": profile_kind,
        "ablation_target": ablation_target,
        "n_schedules_a": n_per_wf,
        "false_alarms_a": fa_by_wf["A"],
        "fa_rate_a": cell_row["fa_rate_a"],
        "n_schedules_b": n_per_wf,
        "false_alarms_b": fa_by_wf["B"],
        "fa_rate_b": cell_row["fa_rate_b"],
        "n_schedules_total": n_total,
        "false_alarms_total": fa_total,
        "false_alarm_rate": cell_row["false_alarm_rate"],
        "wilson_ci_low": cell_row["wilson_ci_low"],
        "wilson_ci_high": cell_row["wilson_ci_high"],
        "below_dld_10_4_pct": below_dld,
        "ts_trigger_rate": round(comp_counts["timestamps"] / float(n_total), 4),
        "id_trigger_rate": round(comp_counts["ids_invoices"] / float(n_total), 4),
        "token_trigger_rate": round(comp_counts["tokens_nonces"] / float(n_total), 4),
        "unordered_trigger_rate": round(comp_counts["unordered_lists"] / float(n_total), 4),
        "mean_spurious_fields": mean_spurious,
        "flaky_same_seed_flips": same_seed_flips,
        "flaky_same_seed_rate": same_rate,
        "flaky_env_resample_flips": env_resample_flips,
        "flaky_env_resample_rate": env_rate,
    }

    if same_seed_flips != 0:
        raise AssertionError(
            f"Non-deterministic same-seed flakiness in E4 cell ({oracle}, {noise_level}, {norm_profile})"
        )
    if norm_profile == "N3" and fa_total != 0:
        raise AssertionError(
            f"Expected 0 false alarms under N3 for ({oracle}, {noise_level}), got {fa_total}"
        )

    return cell_row, ablation_row, records, alarm_vec

```

Mỗi ô dùng 200 lịch A và 200 lịch B. `alarm_vec` giữ phán quyết từng lịch để ghép cặp các cấu hình N. Chạy lại cùng seed kiểm tra tính tất định, đổi seed nhiễu kiểm tra độ nhạy môi trường. Tỷ lệ báo động giả và CI Wilson có mẫu số 400. E4 gồm 24 ô chính và 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out), không nhân đôi chúng thành số quan sát độc lập của một ô.

### Khối A.5 : Hàm Họ Kiểm Định `_run_paired_mcnemar_family`, Lưới 48 Ô Trong `run_e4` & Cổng Nghiệm Thu Tính Đơn Điệu

#### 1. Trích đoạn code gốc ([exp/e4.py:L377–L548](../../../exp/e4.py#L377-L548))


```python
def _run_paired_mcnemar_family(
    family: str,
    pairs: list[tuple[str, str, str, str, dict[str, Any], dict[str, Any], list[int], list[int]]],
    alternative: str = "greater",
) -> list[dict[str, Any]]:
    """Run paired Exact McNemar + Newcombe 95% CI family on identical schedules with Holm correction."""
    entries: list[dict[str, Any]] = []
    pvals: list[float] = []
    for comp_label, oracle, z_lvl, norm_label, row1, row2, vec1, vec2 in pairs:
        mc_b, mc_c, mc_p = exact_mcnemar_test(vec1, vec2, alternative=alternative)
        diff_r, ci_lo, ci_hi = paired_proportion_diff_ci(vec1, vec2, confidence=0.95)
        z_stat, _ = two_proportion_z_test(
            row1["false_alarms_total"],
            row1["n_schedules_total"],
            row2["false_alarms_total"],
            row2["n_schedules_total"],
            alternative=alternative,
        )
        pvals.append(mc_p)
        entries.append(
            {
                "family": family,
                "comparison": comp_label,
                "test_method": "exact_mcnemar",
                "oracle": oracle,
                "noise_level": z_lvl,
                "norm_level": norm_label,
                "k1": row1["false_alarms_total"],
                "n1": row1["n_schedules_total"],
                "rate1": row1["false_alarm_rate"],
                "k2_or_ref": row2["false_alarms_total"],
                "n2": row2["n_schedules_total"],
                "rate2_or_ref": row2["false_alarm_rate"],
                "diff_rate": round(diff_r, 4),
                "ci_low": round(ci_lo, 4),
                "ci_high": round(ci_hi, 4),
                "mcnemar_b": mc_b,
                "mcnemar_c": mc_c,
                "z_stat": round(z_stat, 4),
                "p_value": _format_p(mc_p),
            }
        )
    for entry, p_adj in zip(entries, holm_step_down(pvals)):
        entry["p_value_holm"] = _format_p(p_adj)
        entry["significant_005"] = int(p_adj < 0.05)
    return entries


def _format_p(p: float) -> float:
    return round(p, 8) if (p == 0.0 or p >= 1e-6) else float(f"{p:.6e}")


def _evaluate_mutant_noisy_schedules(
    spec: Any,
    schedules: list[InterruptionSchedule],
    noise_level: str,
    norm_level: str,
    base_noise_seed: int,
) -> tuple[int, int, str, list[str], InterruptionSchedule | None, int, float]:
    """Run mutant across ``schedules`` under deterministic per-schedule noise until first kill."""
    mut_bf, mut_sf = spec.make_factories()
    t0 = time.perf_counter()
    for run_idx, sched in enumerate(schedules, start=1):
        noise_seed = base_noise_seed + (run_idx - 1) * 17
        bf, sf = make_noisy_factories(
            noise_level,
            noise_seed,
            base_backend_factory=mut_bf,
            base_session_factory=mut_sf,
        )
        res = execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level)
        if res.killed:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return 1, run_idx, res.mr_violated, res.diff_fields, sched, noise_seed, elapsed_ms
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return 0, 0, "", [], None, 0, elapsed_ms


def run_e4(
    config_path: Path,
    runs_out_path: Path,
    tables_dir: Path,
    figs_dir: Path,
) -> dict[str, Any]:
    """Execute Experiment E4 (RQ4): 24-cell false alarms, flakiness, and N0-vs-N3 safety check."""
    cfg = _load_config(config_path)
    validate_cuts_against_config(cfg)

    base_seed = int(cfg["base_seed"])
    n_per_wf = int(cfg.get("e4_schedules_per_cell", 200))
    if n_per_wf < 200:
        raise ValueError(f"E4 requires >= 200 schedules per workflow/cell, got {n_per_wf}")

    norm_levels = tuple(str(n) for n in cfg.get("normalization_levels", list(VALID_NORM_LEVELS)))
    ablation_profiles = tuple(str(p) for p in cfg.get("e4_ablation_profiles", list(VALID_NORM_PROFILES)))
    noise_levels = tuple(str(z) for z in cfg.get("noise_levels", list(VALID_NOISE_LEVELS)))
    dld_ref = float(cfg.get("statistics", {}).get("dld_false_alarm_reference", 0.104))
    budget = int(cfg.get("e2_max_runs_per_mutant", 300))

    inputs_a = generate_inputs("A", 50, seed=base_seed + 4100)
    inputs_b = generate_inputs("B", 50, seed=base_seed + 4200)

    schedules_by_oracle: dict[str, dict[str, list[InterruptionSchedule]]] = {
        "MR": {
            "A": generate_s1_schedules("A", inputs_a, budget=n_per_wf, seed=base_seed + 4301),
            "B": generate_s1_schedules("B", inputs_b, budget=n_per_wf, seed=base_seed + 4302),
        },
        "B2": {
            "A": generate_s1_schedules("A", inputs_a, budget=n_per_wf, seed=base_seed + 4401, active_mrs=("B2",)),
            "B": generate_s1_schedules("B", inputs_b, budget=n_per_wf, seed=base_seed + 4402, active_mrs=("B2",)),
        },
    }

    e4_records: list[RunRecord] = []
    cell_rows: list[dict[str, Any]] = []
    cell_lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
    ablation_lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
    alarm_vec_lookup: dict[tuple[str, str, str], list[int]] = {}

    for oracle in ORACLES:
        for noise_level in noise_levels:
            for norm_level in norm_levels:
                row, abl_row, cell_recs, alarm_vec = _evaluate_norm_cell(
                    oracle=oracle,
                    noise_level=noise_level,
                    norm_profile=norm_level,
                    schedules_by_wf=schedules_by_oracle[oracle],
                    base_seed=base_seed,
                    n_per_wf=n_per_wf,
                    dld_ref=dld_ref,
                    record_runs=True,
                )
                cell_rows.append(row)
                cell_lookup[(oracle, noise_level, norm_level)] = row
                ablation_lookup[(oracle, noise_level, norm_level)] = abl_row
                alarm_vec_lookup[(oracle, noise_level, norm_level)] = alarm_vec
                e4_records.extend(cell_recs)

            for prof in ablation_profiles:
                if (oracle, noise_level, prof) in ablation_lookup:
                    continue
                _, abl_row, _, alarm_vec = _evaluate_norm_cell(
                    oracle=oracle,
                    noise_level=noise_level,
                    norm_profile=prof,
                    schedules_by_wf=schedules_by_oracle[oracle],
                    base_seed=base_seed,
                    n_per_wf=n_per_wf,
                    dld_ref=dld_ref,
                    record_runs=False,
                )
                ablation_lookup[(oracle, noise_level, prof)] = abl_row
                alarm_vec_lookup[(oracle, noise_level, prof)] = alarm_vec

    ablation_rows: list[dict[str, Any]] = [
        ablation_lookup[(oracle, noise_level, prof)]
        for oracle in ORACLES
        for noise_level in noise_levels
        for prof in ablation_profiles
    ]

    # Verify monotonicity across normalization N0 >= N1 >= N2 >= N3 and noise Z0 <= Z1 <= Z2
    for oracle in ORACLES:
        for z_lvl in noise_levels:
            rates_n = [cell_lookup[(oracle, z_lvl, n_lvl)]["false_alarms_total"] for n_lvl in norm_levels]
            if any(rates_n[i] < rates_n[i + 1] for i in range(len(rates_n) - 1)):
                raise AssertionError(f"Non-monotonic normalization trend for ({oracle}, {z_lvl}): {rates_n}")
        for n_lvl in norm_levels:
            rates_z = [cell_lookup[(oracle, z_lvl, n_lvl)]["false_alarms_total"] for z_lvl in noise_levels]
            if any(rates_z[i] > rates_z[i + 1] for i in range(len(rates_z) - 1)):
                raise AssertionError(f"Non-monotonic noise trend for ({oracle}, {n_lvl}): {rates_z}")

```

Các so sánh cấu hình chuẩn hóa trên cùng lịch dùng Exact McNemar ghép cặp và CI Newcombe, kèm Holm theo họ. So sánh MR với B2 hiện dùng hai tập lịch khác nhau và kiểm định hai tỷ lệ, không được mô tả thành cặp lịch giống nhau. Mức DLD 10,4% chỉ là tham chiếu bối cảnh.

Lịch được chạy tuần tự đến lần phát hiện đầu tiên. Ngoài phán quyết và trường sai lệch, hàm trả cả lịch phát hiện và seed nhiễu thực tế. Các giá trị này phục vụ phát lại oracle độc lập và ghi đúng metadata cho N0/N3.

### Khối A.6 : Năm Họ Kiểm Định Giả Thuyết Có Hiệu Chỉnh Holm & Cổng Nghiệm Thu Cắt Bỏ Thành Phần Ở `Z2`

#### 1. Trích đoạn code gốc ([exp/e4.py:L549–L704](../../../exp/e4.py#L549-L704))


```python
    # Statistical comparisons (3 families with Holm correction)
    stats_rows: list[dict[str, Any]] = []

    # Family 1: N0 vs N3 (paired exact McNemar, alternative="greater") across {MR, B2} x {Z0, Z1, Z2}
    fam1_pairs = [
        (
            f"{oracle} {z_lvl}: N0 vs N3",
            oracle,
            z_lvl,
            "N0_vs_N3",
            cell_lookup[(oracle, z_lvl, "N0")],
            cell_lookup[(oracle, z_lvl, "N3")],
            alarm_vec_lookup[(oracle, z_lvl, "N0")],
            alarm_vec_lookup[(oracle, z_lvl, "N3")],
        )
        for oracle in ORACLES
        for z_lvl in noise_levels
    ]
    stats_rows.extend(_run_paired_mcnemar_family("N0_vs_N3", fam1_pairs, alternative="greater"))

    # Family 2: MR vs B2 in the same (Z, N) cell (two-sided independent two-proportion z-test)
    fam2_entries: list[dict[str, Any]] = []
    fam2_pvals: list[float] = []
    for z_lvl in noise_levels:
        for n_lvl in norm_levels:
            rmr = cell_lookup[("MR", z_lvl, n_lvl)]
            rb2 = cell_lookup[("B2", z_lvl, n_lvl)]
            z_stat, p_val = two_proportion_z_test(
                rmr["false_alarms_total"],
                rmr["n_schedules_total"],
                rb2["false_alarms_total"],
                rb2["n_schedules_total"],
                alternative="two-sided",
            )
            fam2_pvals.append(p_val)
            fam2_entries.append(
                {
                    "family": "MR_vs_B2_same_cell",
                    "comparison": f"{z_lvl}/{n_lvl}: MR vs B2",
                    "test_method": "two_prop_z",
                    "oracle": "MR_vs_B2",
                    "noise_level": z_lvl,
                    "norm_level": n_lvl,
                    "k1": rmr["false_alarms_total"],
                    "n1": rmr["n_schedules_total"],
                    "rate1": rmr["false_alarm_rate"],
                    "k2_or_ref": rb2["false_alarms_total"],
                    "n2": rb2["n_schedules_total"],
                    "rate2_or_ref": rb2["false_alarm_rate"],
                    "diff_rate": round(rmr["false_alarm_rate"] - rb2["false_alarm_rate"], 4),
                    "ci_low": "",
                    "ci_high": "",
                    "mcnemar_b": "",
                    "mcnemar_c": "",
                    "z_stat": round(z_stat, 4),
                    "p_value": _format_p(p_val),
                }
            )
    for entry, p_adj in zip(fam2_entries, holm_step_down(fam2_pvals)):
        entry["p_value_holm"] = _format_p(p_adj)
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)

    # Family 3: N3 vs 10.4% Data Loss Detector reference (one-sample score z-test, less)
    fam3_entries: list[dict[str, Any]] = []
    fam3_pvals: list[float] = []
    for oracle in ORACLES:
        for z_lvl in noise_levels:
            r3 = cell_lookup[(oracle, z_lvl, "N3")]
            z_stat, p_val = _one_proportion_less_z_test(
                r3["false_alarms_total"],
                r3["n_schedules_total"],
                dld_ref,
            )
            fam3_pvals.append(p_val)
            fam3_entries.append(
                {
                    "family": "N3_vs_DLD_10_4_ref",
                    "comparison": f"{oracle} {z_lvl} N3 vs {dld_ref:.1%}",
                    "test_method": "one_prop_z",
                    "oracle": oracle,
                    "noise_level": z_lvl,
                    "norm_level": "N3",
                    "k1": r3["false_alarms_total"],
                    "n1": r3["n_schedules_total"],
                    "rate1": r3["false_alarm_rate"],
                    "k2_or_ref": f"ref_{dld_ref:.3f}",
                    "n2": r3["n_schedules_total"],
                    "rate2_or_ref": dld_ref,
                    "diff_rate": round(r3["false_alarm_rate"] - dld_ref, 4),
                    "ci_low": r3["wilson_ci_low"],
                    "ci_high": r3["wilson_ci_high"],
                    "mcnemar_b": "",
                    "mcnemar_c": "",
                    "z_stat": round(z_stat, 4),
                    "p_value": _format_p(p_val),
                }
            )
    for entry, p_adj in zip(fam3_entries, holm_step_down(fam3_pvals)):
        entry["p_value_holm"] = _format_p(p_adj)
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)

    # Component-wise ablation stats: paired Exact McNemar on stepwise marginal + leave-one-out necessity
    stepwise_pairs = [
        (
            f"{oracle} {z_lvl}: {n_hi} vs {n_lo}",
            oracle,
            z_lvl,
            f"{n_hi}_vs_{n_lo}",
            ablation_lookup[(oracle, z_lvl, n_hi)],
            ablation_lookup[(oracle, z_lvl, n_lo)],
            alarm_vec_lookup[(oracle, z_lvl, n_hi)],
            alarm_vec_lookup[(oracle, z_lvl, n_lo)],
        )
        for oracle in ORACLES
        for z_lvl in noise_levels
        for n_hi, n_lo in (("N0", "N1"), ("N1", "N2"), ("N2", "N3"))
    ]
    loo_profiles = ("N3_no_timestamps", "N3_no_ids", "N3_no_tokens", "N3_no_unordered")
    loo_pairs = [
        (
            f"{oracle} {z_lvl}: {prof} vs N3",
            oracle,
            z_lvl,
            f"{prof}_vs_N3",
            ablation_lookup[(oracle, z_lvl, prof)],
            ablation_lookup[(oracle, z_lvl, "N3")],
            alarm_vec_lookup[(oracle, z_lvl, prof)],
            alarm_vec_lookup[(oracle, z_lvl, "N3")],
        )
        for oracle in ORACLES
        for z_lvl in noise_levels
        for prof in loo_profiles
    ]
    component_stats_rows = _run_paired_mcnemar_family(
        "stepwise_marginal",
        stepwise_pairs,
        alternative="greater",
    ) + _run_paired_mcnemar_family(
        "leave_one_out_necessity",
        loo_pairs,
        alternative="greater",
    )
    for row_cs in component_stats_rows:
        if row_cs["family"] == "leave_one_out_necessity" and row_cs["noise_level"] == "Z2":
            if row_cs["significant_005"] != 1:
                raise AssertionError(f"Expected significant Z2 leave-one-out degradation for {row_cs['comparison']}")
    for oracle in ORACLES:
        for prof in loo_profiles:
            z2_row = ablation_lookup[(oracle, "Z2", prof)]
            if z2_row["below_dld_10_4_pct"] != 0:
                raise AssertionError(
                    f"Expected Z2 {oracle}/{prof} false alarms > 10.4% DLD ref, got {z2_row['false_alarm_rate']}"
                )

```
### Khối A.7 : Kiểm Tra An Toàn 34 mutant × ba mức nhiễu (`N0` vs `N3` Safety Check) & Thiết Kế 5 Cổng Nghiệm Thu Nội Tuyến

#### 1. Trích đoạn code gốc ([exp/e4.py:L705–L872](../../../exp/e4.py#L705-L872))


```python
    # Full 102-combination fault-masking check: ALL 34 valid mutants x {Z0, Z1, Z2}
    n_screen = int(cfg.get("e2_screening_inputs", 50))
    n_eval = int(cfg.get("e2_eval_inputs", 50))
    _, valid_mutants = screen_all_mutants(n_inputs=n_screen, base_seed=base_seed, norm_level="N3")
    eval_inputs = {
        "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
        "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
    }
    eval_wf_seeds = {"A": base_seed + 2100, "B": base_seed + 2200}
    eval_schedules = {
        wf: generate_s1_schedules(wf, eval_inputs[wf], budget=budget, seed=eval_wf_seeds[wf])
        for wf in ("A", "B")
    }

    safety_rows: list[dict[str, Any]] = []
    for z_idx, z_lvl in enumerate(noise_levels):
        for m_idx, spec in enumerate(valid_mutants):
            wf = spec.workflow
            scheds = eval_schedules[wf]
            base_noise_seed = base_seed + 950_000 + z_idx * 50_000 + m_idx * 100

            n0_k, n0_rtk, n0_mr, n0_diffs, n0_sched, _, n0_ms = _evaluate_mutant_noisy_schedules(
                spec=spec,
                schedules=scheds,
                noise_level=z_lvl,
                norm_level="N0",
                base_noise_seed=base_noise_seed,
            )
            n3_k, n3_rtk, n3_mr, n3_diffs, kill_sched, kill_noise_seed, n3_ms = _evaluate_mutant_noisy_schedules(
                spec=spec,
                schedules=scheds,
                noise_level=z_lvl,
                norm_level="N3",
                base_noise_seed=base_noise_seed,
            )

            n0_noise_polluted = int(bool(classify_spurious_diff_components(n0_diffs)))
            golden_same_fa = 0
            if kill_sched is not None:
                golden_same_fa, _, _, _ = _run_golden_schedule(
                    oracle="MR",
                    sched=kill_sched,
                    noise_level=z_lvl,
                    norm_level="N3",
                    noise_seed=kill_noise_seed,
                )
            independent_diffs: list[str] = []
            if kill_sched is not None:
                from mr.normalize import normalize_obs
                from mut.independent_oracle import (
                    _check_spec_auth,
                    _check_spec_cont_1,
                    _check_spec_cont_2,
                    _check_spec_idemp,
                    _check_spec_json,
                )
                from sut.reference import reference_observe

                bf_ind, sf_ind = spec.make_factories()
                bf_ind, sf_ind = make_noisy_factories(z_lvl, kill_noise_seed, bf_ind, sf_ind)
                sc = kill_sched
                checker = {
                    "MR1": _check_spec_cont_1,
                    "MR2": _check_spec_cont_2,
                    "MR3": _check_spec_auth,
                    "MR4": _check_spec_idemp,
                    "MR5": _check_spec_json,
                }[sc.mr_name]
                cut = sc.cut_chain if sc.mr_name == "MR2" else sc.cut_chain[0]
                independent_diffs = checker(
                    wf,
                    sc.input_data,
                    cut,
                    sc.clock_seed,
                    bf_ind,
                    sf_ind,
                    normalize_obs(reference_observe(wf, sc.input_data)),
                    "N3",
                )
            biz_attributed = int(bool(set(independent_diffs) & set(n3_diffs)))
            genuine_detected = int(n3_k == 1 and golden_same_fa == 0 and biz_attributed == 1)
            masked = int(1 - genuine_detected)

            safety_rows.append(
                {
                    "mutant_id": spec.mutant_id,
                    "operator_id": spec.operator_id,
                    "workflow": wf,
                    "fault_class": spec.fault_class,
                    "noise_level": z_lvl,
                    "n0_killed": n0_k,
                    "n0_runs_to_kill": n0_rtk,
                    "n0_mr_violated": n0_mr,
                    "n0_diff_fields": ";".join(n0_diffs),
                    "n0_noise_polluted": n0_noise_polluted,
                    "n3_killed": n3_k,
                    "n3_runs_to_kill": n3_rtk,
                    "n3_mr_violated": n3_mr,
                    "n3_diff_fields": ";".join(n3_diffs),
                    "golden_same_sched_n3_fa": golden_same_fa,
                    "biz_fault_attributed": biz_attributed,
                    "independent_contract": kill_sched.mr_name if kill_sched is not None else "",
                    "independent_diff_fields": ";".join(independent_diffs),
                    "independent_clock_seed": kill_sched.clock_seed if kill_sched is not None else "",
                    "independent_noise_seed": kill_noise_seed if kill_sched is not None else "",
                    "masked_by_n3": masked,
                }
            )
            for n_lvl, k_v, rtk_v, mr_v, diffs_v, ms_v in (
                ("N0", n0_k, n0_rtk, n0_mr, n0_diffs, n0_ms),
                ("N3", n3_k, n3_rtk, n3_mr, n3_diffs, n3_ms),
            ):
                record_sched = kill_sched if n_lvl == "N3" else n0_sched
                e4_records.append(
                    RunRecord(
                        exp="E4",
                        workflow=wf,
                        mutant_id=spec.mutant_id,
                        config="MR_safety",
                        strategy="S1",
                        seed=base_noise_seed,
                        schedule_id=record_sched.schedule_id if record_sched is not None else f"safety_{wf}_{z_lvl}_{n_lvl}",
                        cut_k=",".join(str(k) for k in record_sched.cut_chain) if record_sched is not None else "",
                        cut_class=record_sched.cut_class if record_sched is not None else "",
                        n_interrupts=record_sched.n_interrupts if record_sched is not None else 0,
                        killed=k_v,
                        mr_violated=mr_v,
                        diff_fields=";".join(diffs_v),
                        runs_to_kill=rtk_v,
                        time_ms=ms_v,
                        norm_level=n_lvl,
                        noise_level=z_lvl,
                    )
                )

    masking_summary_rows: list[dict[str, Any]] = []
    for scope_label, subset in [
        *[(z_lvl, [r for r in safety_rows if r["noise_level"] == z_lvl]) for z_lvl in noise_levels],
        ("ALL", safety_rows),
    ]:
        n_m = len(subset)
        masked_c = sum(r["masked_by_n3"] for r in subset)
        genuine_c = n_m - masked_c
        m_lo, m_hi = wilson_ci(masked_c, n_m, confidence=0.95)
        n0_poll = sum(r["n0_noise_polluted"] for r in subset)
        if scope_label == "ALL":
            g_fa = sum(cell_lookup[("MR", z_lvl, "N3")]["false_alarms_total"] for z_lvl in noise_levels)
            g_n = sum(cell_lookup[("MR", z_lvl, "N3")]["n_schedules_total"] for z_lvl in noise_levels)
        else:
            g_fa = cell_lookup[("MR", scope_label, "N3")]["false_alarms_total"]
            g_n = cell_lookup[("MR", scope_label, "N3")]["n_schedules_total"]
        g_lo, g_hi = wilson_ci(g_fa, g_n, confidence=0.95)
        masking_summary_rows.append(
            {
                "noise_level": scope_label,
                "n_mutants": n_m,
                "genuine_detected": genuine_c,
                "masked_count": masked_c,
                "fault_masking_rate": round(masked_c / float(n_m), 4),
                "masking_wilson_ci_low": round(m_lo, 4),
                "masking_wilson_ci_high": round(m_hi, 4),
                "n0_noise_polluted_count": n0_poll,
                "golden_mr_n3_fa_rate": round(g_fa / float(g_n), 4),
                "golden_mr_n3_fa_ci_low": round(g_lo, 4),
                "golden_mr_n3_fa_ci_high": round(g_hi, 4),
            }
        )

```
### Khối A.8 : Ghi Lũy Đẳng, Xuất 5 Bảng + 2 Đồ Thị, In Báo Cáo & CLI `main`

#### 1. Trích đoạn code gốc ([exp/e4.py:L873–L976](../../../exp/e4.py#L873-L976))


```python
    # Persist idempotently
    rewrite_runs_csv_for_exp(runs_out_path, "E4", e4_records)

    _write_csv(
        tables_dir / "e4.csv",
        E4_TABLE_COLUMNS,
        [[r[c] for c in E4_TABLE_COLUMNS] for r in cell_rows],
    )
    _write_csv(
        tables_dir / "e4_stats.csv",
        E4_STATS_COLUMNS,
        [[r[c] for c in E4_STATS_COLUMNS] for r in stats_rows],
    )
    _write_csv(
        tables_dir / "e4_safety_check.csv",
        E4_SAFETY_COLUMNS,
        [[r[c] for c in E4_SAFETY_COLUMNS] for r in safety_rows],
    )
    _write_csv(
        tables_dir / "e4_masking_summary.csv",
        E4_MASKING_SUMMARY_COLUMNS,
        [[r[c] for c in E4_MASKING_SUMMARY_COLUMNS] for r in masking_summary_rows],
    )
    _write_csv(
        tables_dir / "e4_component_ablation.csv",
        E4_COMPONENT_ABLATION_COLUMNS,
        [[r[c] for c in E4_COMPONENT_ABLATION_COLUMNS] for r in ablation_rows],
    )
    _write_csv(
        tables_dir / "e4_component_stats.csv",
        E4_STATS_COLUMNS,
        [[r[c] for c in E4_STATS_COLUMNS] for r in component_stats_rows],
    )

    plot_e4_false_alarms(
        cell_rows=cell_rows,
        dld_reference=dld_ref,
        out_pdf=figs_dir / "e4_false_alarms.pdf",
        out_png=figs_dir / "e4_false_alarms.png",
    )
    plot_e4_component_ablation(
        ablation_rows=ablation_rows,
        dld_reference=dld_ref,
        out_pdf=figs_dir / "e4_component_ablation.pdf",
        out_png=figs_dir / "e4_component_ablation.png",
    )

    return {
        "n_cells": len(cell_rows),
        "n_ablation_cells": len(ablation_rows),
        "n_per_wf": n_per_wf,
        "n_records": len(e4_records),
        "n_safety_mutants": len(valid_mutants),
        "n_safety_combos": len(safety_rows),
        "cell_rows": cell_rows,
        "ablation_rows": ablation_rows,
        "component_stats_rows": component_stats_rows,
        "stats_rows": stats_rows,
        "safety_rows": safety_rows,
        "masking_summary_rows": masking_summary_rows,
    }


def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
    print(
        f"[E4] Completed {result['n_cells']} cells x {result['n_per_wf']*2} schedules "
        f"+ {result['n_safety_mutants']} safety mutants ({result['n_records']} run records -> {runs_out_path})"
    )
    print("-" * 108)
    print(f"{'Oracle':<6} {'Noise':<5} {'Norm':<4} {'FA_A':>6} {'FA_B':>6} {'FA_Tot':>7} {'Rate':>7} {'Wilson 95% CI':>17} {'SameFlaky':>10} {'EnvFlaky':>9}")
    print("-" * 108)
    for r in result["cell_rows"]:
        ci_str = f"[{r['wilson_ci_low']:.4f}, {r['wilson_ci_high']:.4f}]"
        print(
            f"{r['oracle']:<6} {r['noise_level']:<5} {r['norm_level']:<4} "
            f"{r['false_alarms_a']:>6} {r['false_alarms_b']:>6} {r['false_alarms_total']:>7} "
            f"{r['false_alarm_rate']:>7.4f} {ci_str:>17} {r['flaky_same_seed_flips']:>10} {r['flaky_env_resample_flips']:>9}"
        )
    print("-" * 108)
    n3_safety_kills = sum(r["n3_killed"] for r in result["safety_rows"])
    n0_safety_kills = sum(r["n0_killed"] for r in result["safety_rows"])
    n_combos = len(result["safety_rows"])
    masked = sum(r["masked_by_n3"] for r in result["safety_rows"])
    print(
        f"[E4] Safety Check ({result['n_safety_mutants']} mutants x 3 noise levels = {n_combos} combos): "
        f"N0={n0_safety_kills}/{n_combos}, N3={n3_safety_kills}/{n_combos}, masked_by_N3={masked}"
    )
    print(f"[E4] Outputs -> {tables_dir}/e4*.csv & {figs_dir}/e4_false_alarms.pdf")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment E4 (RQ4: False alarms, flakiness & N3 safety).")
    parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
    parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
    parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
    parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
    args = parser.parse_args()

    result = run_e4(args.config, args.out, args.tables_dir, args.figs_dir)
    _print_summary(result, args.out, args.tables_dir, args.figs_dir)


if __name__ == "__main__":
    main()
```
## Phần B: Giải Phẫu Hai Đồ Thị E4 Trong [`exp/plots.py`](../../../exp/plots.py) 

### Tổng quan cấu trúc 100% dòng code của `exp/plots.py` 

| source | component | purpose |
| --- | --- | --- |
| [L1–L25](../../../exp/plots.py#L1-L25) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L26–L112](../../../exp/plots.py#L26-L112) | `plot_e2_kill_by_class` | Render grouped bar chart of kill rates by fault class for MR, B1, B2, and B4. |
| [L115–L199](../../../exp/plots.py#L115-L199) | `plot_e3_kill_curve` | Render S1 vs. S2 (B3) kill-rate curves across budget checkpoints with 5-seed min-max bands. |
| [L202–L297](../../../exp/plots.py#L202-L297) | `plot_e4_false_alarms` | Render 1x2 false-alarm grid with 95% Wilson CIs for MR and B2 across N0-N3 and Z0-Z2. |
| [L300–L403](../../../exp/plots.py#L300-L403) | `plot_e4_component_ablation` | Render 1x2 leave-one-out normalization ablation chart across Z0-Z2 with 95% Wilson CIs. |


---

### Khối B.1 (`exp/plots.py:`): Biểu Đồ Lưới 24 Ô Chính Tắc (`plot_e4_false_alarms`)

#### 1. Trích đoạn code gốc ([exp/plots.py:L190–L286](../../../exp/plots.py#L190-L286))


```python
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", fontsize=9.0, frameon=True)

    fig.tight_layout()
    fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
    fig.savefig(out_png, format="png", dpi=300)
    plt.close(fig)
    return out_pdf, out_png


def plot_e4_false_alarms(
    cell_rows: list[dict[str, Any]],
    dld_reference: float,
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render 1x2 false-alarm grid with 95% Wilson CIs for MR and B2 across N0-N3 and Z0-Z2."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    norm_levels = ("N0", "N1", "N2", "N3")
    noise_styles: tuple[tuple[str, str, str, str | None, float], ...] = (
        ("Z0", "Z0 (No Noise)", "#4c78a8", None, -0.25),
        ("Z1", "Z1 (Moderate Noise)", "#f58518", "//", 0.0),
        ("Z2", "Z2 (Strong Noise)", "#e45756", "..", 0.25),
    )

    lookup: dict[tuple[str, str, str], dict[str, Any]] = {
        (str(r["oracle"]), str(r["noise_level"]), str(r["norm_level"])): r
        for r in cell_rows
    }

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.5), sharey=True)
    x = np.arange(len(norm_levels), dtype=float)
    width = 0.25

    for ax, (oracle, panel_title) in zip(
        axes,
        (("MR", "MR Suite (MR1-MR5)"), ("B2", "B2 (DLD-Style Surface UI)")),
    ):
        for z_code, z_label, color, hatch, offset in noise_styles:
            rates: list[float] = []
            err_low: list[float] = []
            err_high: list[float] = []
            for n_lvl in norm_levels:
                row = lookup[(oracle, z_code, n_lvl)]
                rate = float(row["false_alarm_rate"])
                ci_lo = float(row["wilson_ci_low"])
                ci_hi = float(row["wilson_ci_high"])
                rates.append(rate)
                err_low.append(max(0.0, rate - ci_lo))
                err_high.append(max(0.0, ci_hi - rate))

            bars = ax.bar(
                x + offset,
                rates,
                width,
                yerr=[err_low, err_high],
                capsize=2.5,
                label=z_label,
                color=color,
                edgecolor="#222222",
                linewidth=0.6,
                hatch=hatch,
                error_kw={"elinewidth": 0.9, "ecolor": "#222222"},
            )
            for bar, rate, ci_hi in zip(bars, rates, [float(lookup[(oracle, z_code, n_lvl)]["wilson_ci_high"]) for n_lvl in norm_levels]):
                if rate > 0.0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        max(rate, ci_hi) + 0.02,
                        f"{rate:.0%}",
                        ha="center",
                        va="bottom",
                        fontsize=6.5,
                        rotation=90,
                    )

        ax.axhline(
            dld_reference,
            color="#222222",
            linestyle="--",
            linewidth=1.1,
            label=f"DLD Reference ({dld_reference:.1%})",
        )
        ax.set_title(panel_title, fontsize=10.5)
        ax.set_xticks(x)
        ax.set_xticklabels(norm_levels, fontsize=9.0)
        ax.set_xlabel("Normalization Level", fontsize=9.5)
        ax.set_ylim(0.0, 1.15)
        ax.yaxis.grid(True, linestyle="--", alpha=0.45)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
```
#### 2. Giải phẫu Kỹ thuật Đồ Họa Khoa Học (Publication-Grade Styling)

* **Toán học dịch vị trí cột ghép (`x + offset` với `width = 0.25`, `, `):**
  * `x = np.arange(4, dtype=float)` đặt tâm của 4 cụm `N0, N1, N2, N3` tại hoành độ `0.0, 1.0, 2.0, 3.0`.
  * Trong mỗi cụm, 3 cột `Z0`, `Z1`, `Z2` có bề rộng `width = 0.25` và dịch tâm lần lượt `-0.25`, `0.0`, `+0.25` — tức 3 cột nằm sát cạnh nhau từ $x - 0.375$ đến $x + 0.375$ (tổng bề rộng cụm `0.75`), chừa khoảng trắng `0.25` tách bạch giữa hai cấp chuẩn hóa liền kề.
* **Khả năng đọc không phụ thuộc màu sắc (*Colorblind & Grayscale Accessibility*):**
  * Ngoài bảng màu Tableau chuẩn (`#4c78a8` xanh lam cho `Z0`, `#f58518` cam cho `Z1`, `#e45756` đỏ cho `Z2`), code kết hợp thêm **hoa văn gạch chéo `hatch`** (`None`, `"//"`, `".."`), giúp biểu đồ khi in đen trắng trên kỷ yếu giấy CCIS vẫn phân biệt rõ 3 mức nhiễu.
* **Thanh sai số Wilson bất đối xứng (`, `):**
  * Matplotlib nhận `yerr=[err_low, err_high]` dưới dạng **độ dài tương đối tính từ đỉnh cột `rate`** (chứ không phải tọa độ tuyệt đối `ci_lo, ci_hi`!). Phép kẹp `max(0.0, rate - ci_lo)` và `max(0.0, ci_hi - rate)` chống sai số làm tròn dấu phẩy động âm (ví dụ `-1e-16` sẽ làm Matplotlib văng `ValueError: 'yerr' must not contain negative values`).
  * Nhãn phần trăm xoay dọc `rotation=90` chỉ in khi `rate > 0.0` và đặt ở tung độ `max(rate, ci_hi) + 0.02` để không bao giờ đè lên nắp ngang (`capsize=2.5`) của thanh sai số Wilson!
* **Đường chuẩn tham chiếu DLD & Dọn bộ nhớ :**
  * `ax.axhline(dld_reference, linestyle="--", ...)` kẻ đường đứt nét nằm ngang tại `y = 0.104` (`10.4%`), làm nổi bật bằng mắt thường rằng tại cột `N3`, toàn bộ thanh sai số `[0.0000, 0.0095]` nằm sát mặt đất, thấp hơn đường chuẩn DLD hơn 10 lần.
  * `plt.close(fig)` giải phóng ngay đối tượng Figure khỏi RAM của Matplotlib sau khi xuất xong file vector `.pdf` (nhúng vào LaTeX) và file ảnh `.png` `300 DPI` (xem nhanh trên Markdown).

---

### Khối B.2 (`exp/plots.py:`): Biểu Đồ Cắt Bỏ Từng Thành Phần Leave-One-Out (`plot_e4_component_ablation`)

#### 1. Trích đoạn code gốc ([exp/plots.py:L288–L392](../../../exp/plots.py#L288-L392))


```python

    axes[0].set_ylabel("False-Alarm Rate (Golden Workflows A & B)", fontsize=9.5)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, fontsize=8.5, frameon=True)
    fig.suptitle("E4 (RQ4): False Alarms vs. Normalization (N0-N3) and Noise (Z0-Z2)", fontsize=11, y=0.995)
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.89))
    fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
    fig.savefig(out_png, format="png", dpi=300)
    plt.close(fig)
    return out_pdf, out_png


def plot_e4_component_ablation(
    ablation_rows: list[dict[str, Any]],
    dld_reference: float,
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render 1x2 leave-one-out normalization ablation chart across Z0-Z2 with 95% Wilson CIs."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    profiles: tuple[tuple[str, str], ...] = (
        ("N3_no_timestamps", "-Timestamps"),
        ("N3_no_ids", "-IDs/Inv."),
        ("N3_no_tokens", "-Tok./Nonce"),
        ("N3_no_unordered", "-Unordered"),
        ("N3", "Full N3"),
    )
    noise_styles: tuple[tuple[str, str, str, str | None, float], ...] = (
        ("Z0", "Z0 (No Noise)", "#4c78a8", None, -0.25),
        ("Z1", "Z1 (Moderate Noise)", "#f58518", "//", 0.0),
        ("Z2", "Z2 (Strong Noise)", "#e45756", "..", 0.25),
    )

    lookup: dict[tuple[str, str, str], dict[str, Any]] = {
        (str(r["oracle"]), str(r["noise_level"]), str(r["norm_profile"])): r
        for r in ablation_rows
    }

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), sharey=True)
    x = np.arange(len(profiles), dtype=float)
    width = 0.25

    for ax, (oracle, panel_title) in zip(
        axes,
        (("MR", "MR Suite (MR1-MR5)"), ("B2", "B2 (DLD-Style Surface UI)")),
    ):
        for z_code, z_label, color, hatch, offset in noise_styles:
            rates: list[float] = []
            err_low: list[float] = []
            err_high: list[float] = []
            ci_highs: list[float] = []
            for p_code, _ in profiles:
                row = lookup[(oracle, z_code, p_code)]
                rate = float(row["false_alarm_rate"])
                ci_lo = float(row["wilson_ci_low"])
                ci_hi = float(row["wilson_ci_high"])
                rates.append(rate)
                ci_highs.append(ci_hi)
                err_low.append(max(0.0, rate - ci_lo))
                err_high.append(max(0.0, ci_hi - rate))

            bars = ax.bar(
                x + offset,
                rates,
                width,
                yerr=[err_low, err_high],
                capsize=2.5,
                label=z_label,
                color=color,
                edgecolor="#222222",
                linewidth=0.6,
                hatch=hatch,
                error_kw={"elinewidth": 0.9, "ecolor": "#222222"},
            )
            for bar, rate, ci_hi in zip(bars, rates, ci_highs):
                if rate > 0.0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        max(rate, ci_hi) + 0.02,
                        f"{rate:.0%}",
                        ha="center",
                        va="bottom",
                        fontsize=6.5,
                        rotation=90,
                    )

        ax.axhline(
            dld_reference,
            color="#222222",
            linestyle="--",
            linewidth=1.1,
            label=f"DLD Reference ({dld_reference:.1%})",
        )
        ax.set_title(panel_title, fontsize=10.5)
        ax.set_xticks(x)
        ax.set_xticklabels([lbl for _, lbl in profiles], fontsize=8.5)
        ax.set_xlabel("Normalization Ablation Profile", fontsize=9.5)
        ax.set_ylim(0.0, 1.15)
        ax.yaxis.grid(True, linestyle="--", alpha=0.45)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
```
#### 2. Giải phẫu Kỹ thuật

* Cấu trúc đồ họa đồng bộ 100% với `plot_e4_false_alarms`, nhưng trục hoành `x = np.arange(5, dtype=float)` mở rộng thành **5 cụm hồ sơ** (`figsize=(11.2, 4.6)`):
  1. `-Timestamps` (`N3_no_timestamps`)
  2. `-IDs/Inv.` (`N3_no_ids`)
  3. `-Tok./Nonce` (`N3_no_tokens`)
  4. `-Unordered` (`N3_no_unordered`)
  5. `Full N3` (`N3`)
* Đặt `Full N3` ở vị trí đối chứng cuối cùng bên phải tạo hiệu ứng thị giác trực diện: 4 cụm bên trái đều có cột đỏ `Z2` vọt vượt đường đứt nét `10.4%` (`100%`, `100%`, `100%`, `97.50%` ở panel trái `MR`; và `100%`, `100%`, `100%`, `12.75%` ở panel phải `B2`), và chỉ khi hội đủ cả 4 thành phần tại `Full N3` thì cả 3 cột `Z0, Z1, Z2` mới đồng loạt triệt tiêu về **`0%`**.
