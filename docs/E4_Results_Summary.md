# Tổng hợp Kết quả Thực nghiệm E4 (RQ4 — Báo động giả, Flakiness & Chuẩn hóa Môi trường)

* **Cấu hình đóng băng:** [configs/freeze.yaml](../configs/freeze.yaml) (`e4_schedules_per_cell = 200` lịch/workflow = **`400` lịch/ô**, tham chiếu Data Loss Detector `10.4%`)
* **Tái lập bằng một lệnh:** `make e4` (hoặc toàn bộ `make all`)
* **Dữ liệu nguồn:** [data/runs.csv](../data/runs.csv) (`9,634` dòng `exp=E4`: `9,600` lượt lưới 24 ô + `34` lượt safety check; tổng cộng `11,070` bản ghi hợp lệ cho cả `E1–E4`), [tables/e4.csv](../tables/e4.csv), [tables/e4_stats.csv](../tables/e4_stats.csv), [tables/e4_safety_check.csv](../tables/e4_safety_check.csv), [tables/e4_component_ablation.csv](../tables/e4_component_ablation.csv), [tables/e4_component_stats.csv](../tables/e4_component_stats.csv)
* **Biểu đồ:** [figs/e4_false_alarms.pdf](../figs/e4_false_alarms.pdf) ([PNG](../figs/e4_false_alarms.png)), [figs/e4_component_ablation.pdf](../figs/e4_component_ablation.pdf) ([PNG](../figs/e4_component_ablation.png))

---

## 1. Mô hình Nhiễu Tất định (`mr/noise.py`)

Bộ tiêm nhiễu `make_noisy_factories(noise_level, seed)` bọc ngoài bản đúng `WorkflowA` và `WorkflowB` hoàn toàn bằng `FakeClock` và `random.Random(seed)` (không chỉnh sửa `sut/`):
* **`Z0`:** Không nhiễu môi trường (vẫn tồn tại nhiễu nội tại khi phục hồi phiên tạo `session_token`/`nonce` mới, lệch đồng hồ bước `restore()` +60s, và khác biệt tập `unordered_tags` trên `MR`).
* **`Z1` (Nhiễu vừa):** Nhiễu xác suất: lệch đồng hồ $\pm 30$ giây (`30%`), dịch chuyển chỉ số sinh ID tự động trên store/ledger (`35%`) và draft UI (`22%`), làm mới token/nonce (`12%`), trễ ghi làm xáo trộn tập không thứ tự (`15–25%`).
* **`Z2` (Nhiễu mạnh):** Bật toàn bộ 4 nhiễu trên mỗi bước/phục hồi: lệch đồng hồ $\pm 5$ phút (`apply_skew([-300, +300])`), dịch chuyển bộ đếm ID & số hóa đơn tự sinh, làm mới `session_token`/`nonce` bằng salt ngẫu nhiên 64-bit, và xáo trộn danh sách không thứ tự (`unordered_tags`, `dependents`, `items`).

---

## 2. Ma trận 24 Ô Báo động Giả & Flakiness (`tables/e4.csv`)

Mỗi ô `(Oracle, Noise, Norm)` chạy `200` lịch gián đoạn `S1` trên bản đúng Workflow A + `200` lịch trên bản đúng Workflow B = **`400` lịch/ô**.

| Oracle | Nhiễu | Chuẩn hóa | FA (A / B / Tổng) | Tỉ lệ FA | Wilson 95% CI | Dưới mốc `10.4%` | `SameSeed` Flaky | `EnvResample` Flaky |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MR`** | `Z0` | `N0` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z0` | `N1` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z0` | `N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z0` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | `[0.0000, 0.0095]` | **1** | `0` | **`0` (`0.00%`)** |
| **`MR`** | `Z1` | `N0` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z1` | `N1` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z1` | `N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z1` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | `[0.0000, 0.0095]` | **1** | `0` | **`0` (`0.00%`)** |
| **`MR`** | `Z2` | `N0` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z2` | `N1` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z2` | `N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`MR`** | `Z2` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | `[0.0000, 0.0095]` | **1** | `0` | **`0` (`0.00%`)** |
| **`B2`** | `Z0` | `N0..N3` | 0 / 0 / **0** | `0.0000` | `[0.0000, 0.0095]` | 1 | `0` | `0` (`0.00%`) |
| **`B2`** | `Z1` | `N0` | 111 / 126 / 237 | `0.5925` | `[0.5437, 0.6396]` | 0 | `0` | `191` (`47.75%`) |
| **`B2`** | `Z1` | `N1` | 76 / 81 / 157 | `0.3925` | `[0.3459, 0.4412]` | 0 | `0` | `176` (`44.00%`) |
| **`B2`** | `Z1` | `N2` | 41 / 36 / 77 | `0.1925` | `[0.1569, 0.2340]` | 0 | `0` | `118` (`29.50%`) |
| **`B2`** | `Z1` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | `[0.0000, 0.0095]` | **1** | `0` | **`0` (`0.00%`)** |
| **`B2`** | `Z2` | `N0..N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `0` | `0` (`0.00%`) |
| **`B2`** | `Z2` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | `[0.0000, 0.0095]` | **1** | `0` | **`0` (`0.00%`)** |

* **Giải thích hiện tượng giữa `MR` (`N0..N2`) và `B2` (`Z1`):** Ở `MR`, mỗi lần `restore()` của hệ thống thực tế luôn tạo `session_token` và `nonce` mới (mà `N0, N1, N2` chưa loại bỏ), nên cả ở `Z0` vẫn phát sinh `100%` báo động giả tại `N0..N2` (dù `mean_spurious_fields` giảm từ `6.685` xuống `3.185` khi nâng `N0 -> N2` ở `Z2`); chỉ khi bật đủ **`N3`** tỉ lệ mới rơi về **`0.00%`** (`Wilson 95% CI [0.0000, 0.0095]`). Với `B2` trên UI bề mặt dưới nhiễu vừa `Z1`, tỉ lệ báo động giả giảm dần từng nấc `59.25% (N0) -> 39.25% (N1) -> 19.25% (N2) -> 0.00% (N3)`, đồng thời độ chập chờn khi lấy lại mẫu nhiễu (`EnvResample Flaky`) giảm từ **`47.75%`** (`191/400`) xuống **`0.00%`**. Phát lại cùng seed (`SameSeed Flaky`) đạt tuyệt đối **`0/400`** trên mọi ô.

---

## 3. Kiểm định Thống kê & Safety Check (`tables/e4_stats.csv`, `tables/e4_safety_check.csv`)

1. **`N0` vs `N3` (`two_proportion_z_test`, Holm-adjusted):**
   * `MR` tại `Z0, Z1, Z2`: $z = 28.2843$, $p_{\text{Holm}} < 10^{-8}$ (`1.0000 -> 0.0000`).
   * `B2` tại `Z1`: $z = 18.3512$, $p_{\text{Holm}} < 10^{-8}$ (`0.5925 -> 0.0000`); tại `Z2`: $z = 28.2843$, $p_{\text{Holm}} < 10^{-8}$ (`1.0000 -> 0.0000`).
2. **So sánh với mốc `10.4%` của Data Loss Detector (`N3_vs_DLD_10_4_ref`):**
   * Trên toàn bộ 6 ô `N3` (`{MR, B2} × {Z0, Z1, Z2}`), tỉ lệ báo động giả `0.00%` (`95% Wilson CI [0.0000, 0.0095]`) thấp hơn có ý nghĩa rất cao so với mốc `10.4%` ($z = -6.8139$, $p_{\text{Holm}} < 10^{-8}$).
3. **Safety Check (`E2` ở `N0` vs `N3` trên `17/34` = `1/2` tập mutant, `tables/e4_safety_check.csv`):**
   * Cả `N0` và `N3` đều diệt **`17/17` (`100.0%`)** mutant, với **`masked_by_n3 = 0`** (`N3` không che lấp bất kỳ lỗi thật nào).
   * Đáng chú ý: ở `N0`, cả 17 mutant (bao gồm các lỗi `MR3`/`MR4` như `M04_B, M05_B, M06_B, M11_B, M12_B, P05`) đều bị báo lỗi giả ngay tại `run 1` của `MR1` do nhiễu trường `nonce;session_token;timestamps`; ngược lại **`N3`** lọc sạch nhiễu môi trường để định vị chính xác đúng quan hệ và trường dữ liệu lỗi thật (ví dụ `MR4` với `ledger_count;ledger_entry_ids;order_id`).

---

## 4. Phân tích Tách Thành phần Chuẩn hóa (`N0..N3` Leave-One-Out, `tables/e4_component_ablation.csv`, `tables/e4_component_stats.csv`)

Trên lưới `48` ô (`{MR, B2} × {Z0, Z1, Z2} × 8 hồ sơ chuẩn hóa`, `400` lịch/ô), từng thành phần trong 4 bộ lọc chuẩn hóa đều chứng minh tính không dư thừa:
* **Tác động biên từng nấc (`B2` dưới `Z1`):** `N0` (`59.25%`) $\to$ `N1` (`39.25%`, $z=5.66, p_{\text{Holm}}=9\times 10^{-8}$) $\to$ `N2` (`19.25%`, $z=6.22, p_{\text{Holm}}<10^{-8}$) $\to$ `N3` (`0.00%`, $z=9.23, p_{\text{Holm}}<10^{-8}$).
* **Bỏ từng thành phần khỏi `N3` dưới nhiễu mạnh `Z2` (`MR` / `B2`):**
  * `-Timestamps` (`N3_no_timestamps`): `100.00%` / `100.00%` (`CI [0.9905, 1.0000]`).
  * `-IDs/Invoices` (`N3_no_ids`): `100.00%` / `100.00%` (`CI [0.9905, 1.0000]`).
  * `-Tokens/Nonces` (`N3_no_tokens`): `100.00%` / `100.00%` (`CI [0.9905, 1.0000]`).
  * `-Unordered Lists` (`N3_no_unordered`): **`96.75%`** (`387/400`, `CI [0.9452, 0.9809]`) / **`12.75%`** (`51/400`, `CI [0.0983, 0.1638]`) — đều vượt mốc `10.4%` và cao hơn có ý nghĩa thống kê so với `N3` ($z \ge 7.38, p_{\text{Holm}} < 10^{-8}$).

---

## 5. Đoạn nháp cho Mục Results (RQ4 — Bài báo CCIS)

> **False Alarms, Flakiness, and Normalization Safety (RQ4).** Across 24 cells (`400` schedules per cell: `200` on Workflow A and `200` on Workflow B) spanning normalization `N0–N3` and deterministic noise `Z0–Z2`, unnormalized or partially normalized checks (`N0–N2`) suffered severe spurious failures—reaching `100.00%` under `MR` due to session-token/nonce regeneration and `59.25%` (`N0`) $\to$ `39.25%` (`N1`) $\to$ `19.25%` (`N2`) under `B2` at moderate noise `Z1` (with `47.75%` environment-resample flakiness at `N0`). Full normalization **`N3`** eliminated false alarms to **`0.00%`** (`0/400`, Wilson 95% CI `[0.0000, 0.0095]`) across all noise levels for both `MR` and `B2` ($z \ge 18.35$, Holm $p < 10^{-8}$ vs. `N0`), significantly below the `10.4%` Data Loss Detector reference ($z = -6.81$, Holm $p < 10^{-8}$), with `0` same-seed replay flips. Component-wise leave-one-out ablation across 48 cells confirmed that every component—timestamps (`100.0%` FA at `Z2`), IDs/invoices (`100.0%`), tokens/nonces (`100.0%`), and unordered-collection canonicalization (`96.75%` on `MR`, `12.75%` on `B2`, Holm $p < 10^{-8}$ vs. `N3`)—is non-redundant. Re-running `E2` on half of the valid mutants (`17/34`) at `N0` vs. `N3` confirmed **`0` masked faults** (`17/17` killed under both, while `N3` eliminated spurious `nonce;session_token;timestamps` triggers so true `MR3`/`MR4` fault signatures surfaced cleanly).


---

## Cập nhật sau Phản biện 19/12/2026 (Ma trận 102 tổ hợp `34×3` & Exact McNemar ghép cặp)

* **Kiểm định ghép cặp (`tables/e4_stats.csv`, `tables/e4_component_stats.csv`):** Các họ so sánh trên cùng 400 lịch (`N0_vs_N3`, `stepwise_marginal`, `leave_one_out_necessity`) đã chuyển sang **Exact McNemar Test** kèm **Newcombe 95% paired CI** và hiệu chỉnh Holm. Ví dụ tại `Z2`, bỏ bất kỳ quy tắc nào đều làm tăng báo động giả có ý nghĩa thống kê (`MR -Unordered`: $b=387, c=0$, $\Delta=0.9675$, 95% CI `[0.9433, 0.9809]`; `B2 -Unordered`: $b=51, c=0$, $\Delta=0.1275$, 95% CI `[0.0968, 0.1638]`).
* **An toàn chuẩn hóa đủ 102 tổ hợp (`tables/e4_safety_check.csv`, `tables/e4_masking_summary.csv`):** Đánh giá trọn vẹn `34 mutant × {Z0, Z1, Z2} = 102` tổ hợp bằng cách yêu cầu đồng thời (1) `N3` báo lỗi, (2) bản golden trên đúng lịch+seed nhiễu đó đạt 0 vi phạm, và (3) `diff_fields` khớp miền lỗi nghiệp vụ của oracle độc lập:

| Mức nhiễu | Số tổ hợp | Phát hiện thực | Bị che khuất | Fault Masking Rate (95% CI) | `N0` bị nhiễu lấp | Golden MR `N3` FA (95% CI) |
| :--- | ---: | ---: | ---: | :--- | ---: | :--- |
| `Z0` | 34 | 34 | 0 | 0.00% `[0.0000, 0.1015]` | 34 | 0.00% `[0.0000, 0.0095]` |
| `Z1` | 34 | 34 | 0 | 0.00% `[0.0000, 0.1015]` | 34 | 0.00% `[0.0000, 0.0095]` |
| `Z2` | 34 | 34 | 0 | 0.00% `[0.0000, 0.1015]` | 34 | 0.00% `[0.0000, 0.0095]` |
| **Tổng (`ALL`)** | **102** | **102** | **0** | **0.00% `[0.0000, 0.0363]`** | **102** | **0.00% `[0.0000, 0.0032]`** |
