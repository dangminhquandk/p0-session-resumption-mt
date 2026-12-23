# Tổng hợp Kết quả Thực nghiệm E3 (RQ3 — Chiến lược Chọn Điểm cắt `S1` vs `S2`/`B3`)

* **Cấu hình đóng băng:** [configs/freeze.yaml](../configs/freeze.yaml) (`frozen: true`, ngân sách `300` runs/mutant, `5` seeds `[101, 202, 303, 404, 505]`, `5` mốc `[10, 25, 50, 100, 300]`, ngưỡng $\hat{A}_{12} = 0.64$, ngưỡng xu hướng `0.56`)
* **Tái lập bằng một lệnh:** `make e3`
* **Dữ liệu nguồn (hiện hành sau kiểm toán 22/12/2026):** [data/runs.csv](../data/runs.csv) (`3,062` bản ghi `exp=E3`: `2` kiểm tra bản vàng `S2` + các lượt `S1`, `S2`, `S2_ctrl` trên 30 seeds; bảo toàn `814` dòng `E1` và `316` dòng `E2`), [tables/e3.csv](../tables/e3.csv), [tables/e3_by_mutant.csv](../tables/e3_by_mutant.csv), [tables/e3_stats.csv](../tables/e3_stats.csv), [tables/e3_sensitivity_30seeds.csv](../tables/e3_sensitivity_30seeds.csv), [tables/e3_sensitivity_by_mutant.csv](../tables/e3_sensitivity_by_mutant.csv), [tables/e3_sensitivity_by_seed.csv](../tables/e3_sensitivity_by_seed.csv), [tables/e3_sensitivity_stats.csv](../tables/e3_sensitivity_stats.csv), [tables/e3_controlled_5seeds.csv](../tables/e3_controlled_5seeds.csv), [tables/e3_controlled_30seeds.csv](../tables/e3_controlled_30seeds.csv), [tables/e3_controlled_stats.csv](../tables/e3_controlled_stats.csv), [tables/e3_cost_comparison.csv](../tables/e3_cost_comparison.csv), [tables/e2_e3_multiseed_ranking.csv](../tables/e2_e3_multiseed_ranking.csv)
* **Biểu đồ:** [figs/e3_kill_curve.pdf](../figs/e3_kill_curve.pdf) ([PNG](../figs/e3_kill_curve.png))

---

## 1. Đường cong Kill Rate theo Ngân sách (`tables/e3.csv`)

Cả hai chiến lược dùng chung bộ `34` mutant hợp lệ từ `E2`, chung tập `50` đầu vào đánh giá/workflow và chung bộ oracle `MR1–MR5` (chuẩn hóa `N3`, nhiễu `Z0`). Bản vàng A & B đạt **`0` báo động giả** trên `S2 (B3)`.

| Chiến lược | Cấu hình | `kr@10` | `kr@25` | `kr@50` | `kr@100` | `kr@300` | `AUC` chuẩn hóa | `Median` RTK (theo mutant) | `Mean` RTK (theo mutant) | `Pooled Median` RTK |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S1` (Phân lớp vòng tròn)** | `MR` | **0.8294** | **1.0000** | **1.0000** | 1.0000 | 1.0000 | **0.9762** | 2.50 | **5.19** | 3.00 |
| **`S2` (`B3` Cắt ngẫu nhiên 1–3×)** | `B3` | 0.8059 | 0.9059 | 0.9529 | 1.0000 | 1.0000 | 0.9631 | 2.00 | 8.49 | 2.00 |

* **Tính đơn điệu:** Đường cong của cả `S1` và `S2` (trung bình lẫn từng mutant trong `tables/e3_by_mutant.csv`) đều **đơn điệu không giảm** qua cả 5 mốc `[10, 25, 50, 100, 300]`.
* **Khác biệt ở ngân sách nhỏ (`10..50` runs):** `S1` đạt **`100.00%` (`34/34`) ở mốc `25` runs** across all 5 seeds, trong khi `S2` đạt **`90.59%`** ở mốc `25` và **`95.29%`** ở mốc `50` trước khi bão hòa tại `100` runs (do lấy mẫu ngẫu nhiên gặp hiện tượng *coupon-collector* bỏ sót điểm cắt `post-commit` khi gọi `MR4` hoặc `MR5` cho `M15_A`).

---

## 2. Kiểm định Thống kê Cặp (`tables/e3_stats.csv`)

Theo đặc tả E3, chỉ kiểm định suy diễn (**Wilcoxon signed-rank cặp** theo mutant, `n = 34`, **Vargha–Delaney $\hat{A}_{12}$**, hiệu chỉnh **Holm** cho 2 kiểm định) trên 2 chỉ số chính **`kill_rate_300`** và **`auc_norm`** (các mốc trung gian `10..100` chỉ báo cáo mô tả):

| Chỉ số chính | `S1` Mean (Med) | `S2` Mean (Med) | Wilcoxon $W$ | $p_{\text{raw}}$ | $p_{\text{Holm}}$ | $\hat{A}_{12}$ | Đạt $\ge 0.64$ | Đạt xu hướng $\ge 0.56$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`kill_rate_300`** | `1.0000` (`1.0000`) | `1.0000` (`1.0000`) | `0.0` | `1.0000` | **`1.0000`** | `0.5000` | Không | Không (`hòa 100%`) |
| **`auc_norm`** | `0.9762` (`0.9833`) | `0.9631` (`0.9833`) | `19.0` | `0.03488` | **`0.06975`** | **`0.5644`** | Không | **Có ($\ge 0.56$)** |

### Diễn giải Trung thực (Tuân thủ Tiêu chí Đạt của `.docx`)

1. **Tại ngân sách lớn `300` runs (`kill_rate_300`):** `S1` không thua kém `S2` (cả hai đều bão hòa tại **`100.00%`**, $\hat{A}_{12} = 0.5000, p_{\text{Holm}} = 1.0$), vì với ngân sách `300` lần chạy là dư dả cho 2 quy trình 3–5 điểm cắt.
2. **Về tốc độ tích lũy `AUC` (`auc_norm`):** Ở bộ đóng băng 5 seeds, `S1` có $\hat{A}_{12} = \mathbf{0.5644} \ge 0.56$ (mức **xu hướng thuận lợi** theo ngưỡng đóng băng trong `configs/freeze.yaml`, $p_{\text{Holm}} = 0.0698 > 0.05$).

---

## 3. Kiểm định Độ bền Đa Hạt giống 30 Seeds (`tables/e3_sensitivity_30seeds.csv`, `tables/e3_sensitivity_stats.csv`, `tables/e2_e3_multiseed_ranking.csv`)

Mở rộng đánh giá lên **30 seeds (`101..3030`)** xác nhận kết luận không phụ thuộc vào chọn seed may rủi:

| Chiến lược (30 seeds) | `kr@10` | `kr@25` | `kr@50` | `kr@100` | `kr@300` | `AUC` Mean | Seed `AUC` Std | `[Min, Max]` (`IQR`) | Thắng / Hòa / Thua (`S1` vs `S2`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S1` (`MR`)** | **0.8176** | **1.0000** | **1.0000** | **1.0000** | 1.0000 | **0.9757** | **0.0012** | `[0.9748, 0.9772]` (`0.0025`) | **27 / 0 / 3** |
| **`S2` (`B3`)** | 0.7784 | 0.8873 | 0.9539 | 0.9912 | 1.0000 | 0.9571 | 0.0175 | `[0.9159, 0.9833]` (`0.0235`) | 3 / 0 / 27 |

* **Kiểm định cặp 30 seeds (`tables/e3_sensitivity_stats.csv`):** Trên `auc_norm`, `S1` vượt `S2` có ý nghĩa thống kê sau hiệu chỉnh Holm (**$W = 22.0, p_{\text{raw}} = 0.01723, p_{\text{Holm}} = 0.03446 < 0.05, \hat{A}_{12} = 0.5921 \ge 0.56$**), thắng `S2` ở **`27/30` seeds** và giảm độ lệch chuẩn `AUC` giữa các seed **14.3×** (`0.0012` vs `0.0175`).
* **Ổn định thứ hạng toàn cục (`tables/e2_e3_multiseed_ranking.csv`):** Trên cả **`30/30` seeds**, thứ hạng diệt mutant `MR (34/34, 100.00%) > B4 (18/34, 52.94%) > B2 (15/34, 44.12%) > B1 (0/34, 0.00%)` giữ nguyên tuyệt đối.

---

## 4. Đoạn nháp cho Mục Results (RQ3 — Bài báo CCIS)

> **Stratified vs. Random Cut Selection (RQ3).** Using the frozen evaluation configuration (`budget = 300`, 5 seeds `[101, 202, 303, 404, 505]`, 0 false alarms on golden workflows under `S2`), both stratified enumeration `S1` and random cut selection `S2` (`B3`) reached a **100.00%** kill rate by 300 runs (`Holm p = 1.000`, $\hat{A}_{12} = 0.5000$). Under tighter budgets, `S1` reached **82.94%** at 10 runs and **100.00%** at 25 runs across all 5 seeds (mean `runs_to_kill = 5.19`, `AUC = 0.9762`), whereas `S2` achieved **80.59%** at 10 runs, **90.59%** at 25 runs, and **95.29%** at 50 runs before saturating at 100 runs (mean `runs_to_kill = 8.49`, `AUC = 0.9631`), yielding a directional AUC advantage ($\hat{A}_{12} = 0.5644 \ge 0.56$, raw $p = 0.0349$, Holm $p = 0.0698$). Expanding to a **30-seed sensitivity audit** (`101..3030`) confirmed statistical significance after Holm correction (`AUC = 0.9757`, `std = 0.0012` vs. `0.9572`, `std = 0.0175`; $W = 22.0$, Holm $p = 0.0345$, $\hat{A}_{12} = 0.5921$), with `S1` outperforming `S2` on `27/30` seeds and preserving `MR (34) > B4 (18) > B2 (15) > B1 (0)` across all `30/30` seeds.


---

## Cập nhật sau Phản biện 19/12/2026 (Đối chứng có kiểm soát `S1` vs `S2_ctrl` & Chi phí)

Giữ nguyên toàn bộ kết quả E3 gốc (`S1` vs `S2`/B3; trong đó 5 seeds có $p_{\mathrm{Holm}} = 0.0698 > 0.05$ không đạt ngưỡng ý nghĩa và 30 seeds là phân tích hậu nghiệm với $\hat{A}_{12} = 0.5921 < 0.64$), đồng thời bổ sung thực nghiệm đối chứng có kiểm soát **`S2_ctrl`** ghép cặp 1-1 từng lượt với `S1` (cùng `input`, `MR`, `n_interrupts`, `clock_seed`, chỉ thay bước chọn điểm cắt phân lớp bằng lấy mẫu ngẫu nhiên đều không hoàn lại):

| Bộ seed | Chiến lược | `kr@10` | `kr@25` | `kr@50` | `kr@100` | `kr@300` | AUC | SD (AUC) | Mean RTK |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 seeds | `S1` | 0.8294 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9762 | — | 5.19 |
| 5 seeds | `S2_ctrl` | 0.8176 | 0.9471 | 0.9824 | 1.0000 | 1.0000 | 0.9700 | — | 7.15 |
| 30 seeds | `S1` | 0.8176 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9757 | 0.0012 | 5.22 |
| 30 seeds | `S2_ctrl` | 0.8127 | 0.9480 | 0.9892 | 1.0000 | 1.0000 | 0.9707 | 0.0064 | 6.85 |

* **Kiểm định ghép cặp (`tables/e3_controlled_stats.csv`):**
  * 5 seeds: $\Delta\mathrm{AUC} = +0.0062$ (95% bootstrap CI `[+0.0012, +0.0124]`), $W=0.0$, $p_{\mathrm{Holm}}=0.0187$, $\hat{A}_{12}=0.5433$; $\Delta\mathrm{RTK} = -1.96$ (`[-3.84, -0.39]`, $p_{\mathrm{Holm}}=0.0350$).
  * 30 seeds: $\Delta\mathrm{AUC} = +0.0050$ (95% bootstrap CI `[+0.0014, +0.0091]`), $W=0.0$, $p_{\mathrm{Holm}}=0.0222$, $\hat{A}_{12}=0.5467$ (S1 thắng 20/30, hòa 4, thua 6; độ lệch chuẩn AUC thấp hơn 5.3 lần); $\Delta\mathrm{RTK} = -1.64$ (`[-2.98, -0.54]`, $p_{\mathrm{Holm}}=0.0058$).
* **Chi phí 30 seeds (`tables/e3_cost_comparison.csv`, sau kiểm toán 22/12/2026):** `S1` thực hiện 5,321 checks (11,962 wf execs, 54,224 steps, 16,506 Save/Restore, 2,554.5 ms) so với `S2_ctrl` 6,992 checks (15,750 wf execs, 69,836 steps, 22,710 Save/Restore, 3,185.2 ms) và `S2/B3` 9,968 checks (20,704 wf execs, 89,431 steps, 42,836 Save/Restore, 4,438.3 ms).
