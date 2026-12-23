# Tổng hợp Kết quả Thực nghiệm E2 (RQ2 — Mutation-Based Fault Detection)

* **Tái lập bằng một lệnh:** `make e2` (cấu hình [configs/freeze.yaml](../configs/freeze.yaml), ngân sách tối đa `300` runs/mutant)
* **Dữ liệu nguồn (hiện hành sau kiểm toán 22/12/2026):** [data/runs.csv](../data/runs.csv) (`316` bản ghi `exp=E2`: `10` golden + `306` mutant gồm cả `B5`, giữ nguyên `814` bản ghi `exp=E1`; phần bảng 1–4 bên dưới là snapshot lịch sử 4 cấu hình trước khi thêm `B5`), [tables/mutants_manifest.csv](../tables/mutants_manifest.csv), [tables/e2_overall.csv](../tables/e2_overall.csv), [tables/e2_by_class.csv](../tables/e2_by_class.csv), [tables/e2_kill_matrix.csv](../tables/e2_kill_matrix.csv), [tables/e2_localization.csv](../tables/e2_localization.csv), [tables/e2_mr_ablation.csv](../tables/e2_mr_ablation.csv), [tables/e2_stats.csv](../tables/e2_stats.csv), [tables/e2_cost_comparison.csv](../tables/e2_cost_comparison.csv), [tables/e2_e3_multiseed_ranking.csv](../tables/e2_e3_multiseed_ranking.csv).
* **Biểu đồ:** [figs/e2_kill_by_class.pdf](../figs/e2_kill_by_class.pdf) ([PNG](../figs/e2_kill_by_class.png))

---

## 1. Tập Mutant & Lọc Tương đương (`tables/mutants_manifest.csv`)

* Tổng số mutant sinh ngoài qua lớp bọc `mut/` (không chỉnh sửa bản vàng `sut/`): **`36` mutants** gồm **`30`** mutant tự động trải đủ 21 toán tử `M01–M21` trên 7 lớp lỗi và **`6`** mutant mẫu lỗi thực `P01–P06`.
* Sàng lọc trên **50 đầu vào ngẫu nhiên** mỗi workflow kèm bước tự kiểm chứng phát lại (`verify_manifest_witnesses`):
  * Loại **`2` mutant tương đương** (`M02_A_eq`: chỉ xóa buffer tạm trong `save_all()`; `M18_B_eq`: thêm khóa metadata `schema_version` vô hại bị `restore()` bỏ qua) vì cho `0` sai lệch `Obs` trên toàn bộ 50 đầu vào qua cả `B1` và `MR1–MR5`.
  * Giữ lại **`34` mutant hợp lệ** (`28` sinh tự động + `6` mẫu lỗi thực; vượt ngưỡng tối thiểu `>= 20`), mỗi mutant đều có bằng chứng sai lệch tái lập (`witness`) khớp chính xác tới từng trường dữ liệu trong `tables/mutants_manifest.csv`.

---

## 2. Hiệu quả Phát hiện Lỗi Toàn cục, Báo động Giả & Định vị Mức Trường (`tables/e2_overall.csv`, `tables/e2_localization.csv`)

Trên bản đúng của cả Workflow A và Workflow B, tất cả 4 cấu hình (`MR`, `B1`, `B2`, `B4`) đều đạt **`0` báo động giả**.

| Cấu hình | Mô tả | Số Mutant | Số Diệt | Kill Rate | Báo động giả (A & B) | Mean RTK (killed) | Median RTK (killed) | Tổng số runs |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MR`** | `MR1–MR5` + Liệt kê phân lớp `S1` | 34 | **34** | **100.00%** | **0** | 5.24 | 3.00 | 178 |
| **`B1`** | End-to-end không gián đoạn (50 inputs) | 34 | **0** | **0.00%** | **0** | — | — | 1,700 |
| **`B2`** | Kiểu Data Loss Detector (2× gián đoạn, `observe_surface_ui`) | 34 | **15** | **44.12%** | **0** | 1.87 | 2.00 | 5,728 |
| **`B4`** | Đơn quan hệ (`MR1` + `S1`) | 34 | **18** | **52.94%** | **0** | 1.83 | 2.00 | 4,833 |

* **Phân tích mutant diệt duy nhất (`tables/e2_kill_matrix.csv`):** Trong số 4 cấu hình chính, **`15` mutant** chỉ duy nhất bộ **`MR`** phát hiện được (`M04_A, M04_B, M05_A, M05_B, M06_A, M06_B, M11_A, M11_B, M12_A, M12_B, M15_A, M21_A, P02, P05, P06`), trong khi `B1`, `B2`, `B4` đều có **`0`** mutant diệt riêng.
* **Định vị lỗi mức trường (`tables/e2_localization.csv`):** `34/34` (`100.0%`) mutant được bộ `MR` định vị chính xác miền lỗi và tên trường lá (`personal_info.email` cho `M01_A1`/`M15_A`, `personal_info.full_name` cho `M18_A`, `personal_info.has_dependents` cho `M17_A`, `cross_user_restore_allowed` / `alt_device_restore_rejected` cho `MR3`, `ledger_count;ledger_entry_ids;order_id` cho `MR4` trên B).

---

## 3. Phân tích theo Lớp Lỗi & Ablation MR (`tables/e2_by_class.csv`, `tables/e2_mr_ablation.csv`)

### 3.1 Kill Rate theo 8 Lớp Lỗi (`tables/e2_by_class.csv`)

| Lớp lỗi (`fault_class`) | Số Mutant | `MR` | `B1` | `B2` | `B4` (`MR1`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `data_loss` | 5 | **5/5 (100.0%)** | 0/5 (0.0%) | 5/5 (100.0%) | 5/5 (100.0%) |
| `identity` | 6 | **6/6 (100.0%)** | 0/6 (0.0%) | **0/6 (0.0%)** | **0/6 (0.0%)** |
| `step_offset` | 4 | **4/4 (100.0%)** | 0/4 (0.0%) | 3/4 (75.0%) | 4/4 (100.0%) |
| `multiplicity` | 5 | **5/5 (100.0%)** | 0/5 (0.0%) | **1/5 (20.0%)** | **0/5 (0.0%)** |
| `dependency_connectivity` | 3 | **3/3 (100.0%)** | 0/3 (0.0%) | **0/3 (0.0%)** | 2/3 (66.67%) |
| `control_dependence` | 1 | **1/1 (100.0%)** | 0/1 (0.0%) | 1/1 (100.0%) | 1/1 (100.0%) |
| `schema_expiry_atomicity` | 4 | **4/4 (100.0%)** | 0/4 (0.0%) | 2/4 (50.0%) | 3/4 (75.0%) |
| `pattern_based` (`P01–P06`) | 6 | **6/6 (100.0%)** | 0/6 (0.0%) | 3/6 (50.0%) | 3/6 (50.0%) |

### 3.2 Ablation theo Quan hệ Biến hình (`tables/e2_mr_ablation.csv`)

| Cấu hình | MR bị bỏ | Số Diệt / 34 | Kill Rate | Số Mutant mất | Danh sách Mutant bị lọt |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`MR`** | `none` | **34** | **100.00%** | 0 | — |
| **`MR_no_MR2`** | `MR2` | 31 | 91.18% | **3** | `M13_B;M21_A;P06` |
| **`MR_no_MR3`** | `MR3` | 30 | 88.24% | **4** | `M04_A;M04_B;M06_A;M06_B` |
| **`MR_no_MR4`** | `MR4` | 26 | 76.47% | **8** | `M05_A;M05_B;M11_A;M11_B;M12_A;M12_B;P02;P05` |
| **`MR_no_MR5`** | `MR5` | 33 | 97.06% | **1** | `M15_A` |
| **`B4`** | `MR2;MR3;MR4;MR5` | 18 | 52.94% | **16** | Toàn bộ 16 mutant trên |

---

## 4. Kiểm định Thống kê Cặp (`tables/e2_stats.csv`)

Kiểm định **Wilcoxon signed-rank cặp** theo từng mutant (`n = 34`), độ lớn hiệu ứng **Vargha–Delaney $\hat{A}_{12}$** (ngưỡng dự kiến `0.64`) và hiệu chỉnh đa kiểm định **Holm step-down**:

| So sánh | Chỉ số | `MR` Mean | Baseline Mean | Wilcoxon $W$ | $p_{\text{raw}}$ | $p_{\text{Holm}}$ | $\hat{A}_{12}$ | Đạt $\ge 0.64$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MR` vs `B1`** | `kill_rate` | 1.0000 | 0.0000 | 0.0 | `1.00e-08` | **`2.00e-08`** | **1.0000** | Đạt |
| **`MR` vs `B2`** | `kill_rate` | 1.0000 | 0.4412 | 0.0 | `1.31e-05` | **`2.61e-05`** | **0.7794** | Đạt |
| **`MR` vs `B4`** | `kill_rate` | 1.0000 | 0.5294 | 0.0 | `6.33e-05` | **`6.33e-05`** | **0.7353** | Đạt |
| **`MR` vs `B1`** | `runs_to_kill_censored` | -5.2353 | -301.0000 | 0.0 | `3.40e-07` | **`1.03e-06`** | **1.0000** | Đạt |
| **`MR` vs `B2`** | `runs_to_kill_censored` | -5.2353 | -169.0294 | 1.0 | `1.02e-04` | **`2.03e-04`** | **0.6791** | Đạt |
| **`MR` vs `B4`** | `runs_to_kill_censored` | -5.2353 | -142.6176 | 0.0 | `4.26e-04` | **`4.26e-04`** | **0.6107** | Xu hướng ($< 0.64$) |

> **Nhận xét trung thực về `runs_to_kill_censored` ở `MR` vs `B4`:** Cả 3 cặp so sánh ở chỉ số chính `kill_rate` đều có ý nghĩa thống kê rất cao ($p_{\text{Holm}} \le 6.33 \times 10^{-5}$) và $\hat{A}_{12} \ge 0.7353 > 0.64$. Với tốc độ phát hiện bị chặn ngưỡng (`runs_to_kill_censored`), `MR` vẫn vượt `B4` có ý nghĩa thống kê ($p_{\text{Holm}} = 4.26 \times 10^{-4}$), nhưng $\hat{A}_{12} = 0.6107 < 0.64$ vì trên 18 mutant mà `MR1` tự bắt được, `B4` chỉ chạy `MR1` nên chạm điểm cắt lỗi trong trung bình `1.83` runs, còn `MR` xoay vòng qua cả 5 quan hệ `MR1, MR3, MR4, MR2, MR5` nên cần trung bình `5.24` runs.

---

## 5. Đoạn nháp cho Mục Results (RQ2 — Bài báo CCIS)

> **Fault Detection vs. Baselines (RQ2).** Screening 36 non-invasive mutants (30 operator-generated across `M01–M21` and 6 pattern-based `P01–P06`) over 50 random inputs removed 2 semantically equivalent mutants (`M02_A_eq`, `M18_B_eq`) and retained 34 valid mutants, with 0 false alarms on both golden workflows across all configurations. Under a 300-run budget per mutant, the stratified `MR1–MR5` suite achieved a **100.00%** kill rate (`34/34`) with 100% domain-accurate field-level localization, outperforming uninterrupted end-to-end testing `B1` (**0.00%**, `0/34`, Holm $p = 2.00 \times 10^{-8}$, $\hat{A}_{12} = 1.0000$), the Data-Loss-Detector-style surface UI oracle `B2` (**44.12%**, `15/34`, Holm $p = 2.61 \times 10^{-5}$, $\hat{A}_{12} = 0.7794$), and single-relation `MR1` testing `B4` (**52.94%**, `18/34`, Holm $p = 6.33 \times 10^{-5}$, $\hat{A}_{12} = 0.7353$). As hypothesized, the sharpest gap appeared on **identity** (`100%` vs. `0%` for `B1`/`B2`/`B4`) and **multiplicity** (`100%` vs. `0%` for `B1`/`B4` and `20%` for `B2`), with 15 mutants uniquely killed by `MR`. Relation ablation confirmed non-redundant contributions from `MR2` (`-3` kills), `MR3` (`-4` kills), `MR4` (`-8` kills), and `MR5` (`-1` kill, `M15_A`).


---

## Cập nhật sau Phản biện 19/12/2026 (Oracle độc lập, `B5`, Chi phí 6 chỉ tiêu & Exact McNemar)

* **Xác nhận mutant độc lập (`tables/mutants_independent_audit.csv`):** Module `mut/independent_oracle.py` không import `mr.relations`, kiểm chứng trực tiếp bằng `sut/reference.py` và 5 hợp đồng đặc tả (`SPEC_CONT_1`, `SPEC_CONT_2`, `SPEC_AUTH`, `SPEC_IDEMP`, `SPEC_JSON`). Bản golden A/B đạt 0 vi phạm; 34/36 mutant được xác nhận có lỗi độc lập và 2 mutant (`M02_A_eq`, `M18_B_eq`) được chứng minh tương đương ngữ nghĩa kèm stress test 200 đầu vào mới (0 vi phạm). Nhóm `P01–P06` được gọi chính xác là *pattern-inspired mutants* gắn với nguồn học thuật tương ứng.
* **Baseline mới `B5` (Interrupted E2E + Reference Oracle):** Chủ động ngắt 1–3 điểm cắt phân biệt rồi đối chiếu `sut/reference.py` (chỉ 1 lượt chạy workflow/check). Đạt **21/34 (61.76%)** (Mean RTK 1.33, Median RTK 1.00), mạnh hơn `B1` (0%), `B2` (44.12%), `B4` (52.94%) nhưng vẫn bỏ sót 13 mutant thuộc nhóm danh tính, lũy đẳng và hoán vị JSON mà chỉ `MR` diệt được.
* **Exact McNemar Test & Newcombe 95% CI (`tables/e2_stats.csv`):**
  * `MR vs B1`: `b=34, c=0`, $\Delta=1.0000$ (95% CI `[0.8564, 1.0000]`), $p_{\mathrm{Holm}} = 4.66 \times 10^{-10}$.
  * `MR vs B2`: `b=19, c=0`, $\Delta=0.5588$ (95% CI `[0.3657, 0.7112]`), $p_{\mathrm{Holm}} = 1.14 \times 10^{-5}$.
  * `MR vs B4`: `b=16, c=0`, $\Delta=0.4706$ (95% CI `[0.2844, 0.6326]`), $p_{\mathrm{Holm}} = 6.10 \times 10^{-5}$.
  * `MR vs B5`: `b=13, c=0`, $\Delta=0.3824$ (95% CI `[0.2067, 0.5496]`), $p_{\mathrm{Holm}} = 2.44 \times 10^{-4}$.
* **Bảng chi phí 6 chỉ tiêu (`tables/e2_cost_comparison.csv`, sau kiểm toán 22/12/2026):**

| Config | Killed | Checks | WF Execs | Exec Steps | Save/Restore | Time (ms) | WF/check | Steps/check | S/R per check |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `MR (S1)` | 34/34 (100.00%) | 178 | 400 | 1,813 | 546 | 103.58 | 2.247 | 10.185 | 3.067 |
| `B1 (E2E)` | 0/34 (0.00%) | 1,700 | 3,400 | 14,600 | 0 | 454.93 | 2.000 | 8.588 | 0.000 |
| `B2 (DLD)` | 15/34 (44.12%) | 5,728 | 5,728 | 13,977 | 22,912 | 877.16 | 1.000 | 2.440 | 4.000 |
| `B4 (MR1)` | 18/34 (52.94%) | 4,833 | 9,666 | 41,266 | 9,666 | 2,133.21 | 2.000 | 8.538 | 2.000 |
| `B5 (Int. E2E+Ref)` | 21/34 (61.76%) | 3,928 | 3,928 | 16,819 | 15,812 | 915.35 | 1.000 | 4.282 | 4.025 |
