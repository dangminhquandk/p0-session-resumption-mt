# Tổng hợp Kết quả Thực nghiệm E1 (RQ1 — Boundary-State Sufficiency)

* **Tái lập bằng một lệnh:** `make e1` (sử dụng cấu hình [configs/freeze.yaml](../configs/freeze.yaml))
* **Dữ liệu nguồn:** [data/runs.csv](../data/runs.csv) (`814` dòng bản ghi `exp=E1`), [tables/e1.csv](../tables/e1.csv), [tables/e1_snapshot_by_cut.csv](../tables/e1_snapshot_by_cut.csv), [tables/e1_counterexamples.csv](../tables/e1_counterexamples.csv)

---

## 1. Kết quả kiểm chứng trực giao `MR1`, `MR3`, `MR4`, `MR5` (`tables/e1.csv`)

Ghi chú số lượt cắt: trên `5` đầu vào ngẫu nhiên, Workflow A có `3` đầu vào kích hoạt nhánh `has_dependents=true` (`5` điểm cắt hợp lệ) và `2` đầu vào không kích hoạt (`4` điểm cắt hợp lệ), tổng cộng $3 \times 5 + 2 \times 4 = 23$ lượt cắt; Workflow B có `3` điểm cắt cố định mỗi đầu vào, tổng cộng $5 \times 3 = 15$ lượt cắt.

| WF | Cấu hình | Số cắt | `MR1` | `MR3` | `MR4` | `MR5` | Tổng vi phạm (Suite) | Lớp lỗi quan sát | `B_k` TB (B) | Structural TB (B) | Tỉ lệ Structural | Buffered TB (B) | Tỉ lệ Buffered |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **A** | `full` | 23 | **0** | **0** | **0** | **0** | **0** (`0.00%`) | `none` | 514.61 | 1354.26 | **0.3971** (`39.71%`) | 2367.09 | **0.2801** (`28.01%`) |
| **A** | `-I` | 23 | 0 | **23** | 0 | 0 | 23 (`100%`) | `identity_loss` | 407.61 | 1354.26 | 0.3104 | 2367.09 | 0.2165 |
| **A** | `-D` | 23 | **18** | 18 | 18 | 18 | 18 (`78.26%`) | `data_loss` | 229.78 | 1354.26 | 0.1856 | 2367.09 | 0.1357 |
| **A** | `-P` | 23 | **23** | 23 | 23 | 23 | 23 (`100%`) | `step_error` | 443.61 | 1354.26 | 0.3402 | 2367.09 | 0.2388 |
| **A** | `-R` | 23 | 0 | 0 | **5** | 0 | 5 (`21.74%`) | `duplicate_effect` | 463.83 | 1354.26 | 0.3559 | 2367.09 | 0.2499 |
| **A** | `idempotence` | 23 | **0** | — | — | — | **0** (`0.00%`) | `none` | 514.61 | 1354.26 | 0.3971 | 2367.09 | 0.2801 |
| **B** | `full` | 15 | **0** | **0** | **0** | **0** | **0** (`0.00%`) | `none` | 378.33 | 1000.20 | **0.3863** (`38.63%`) | 1263.40 | **0.3018** (`30.18%`) |
| **B** | `-I` | 15 | 0 | **15** | 0 | 0 | 15 (`100%`) | `identity_loss` | 271.33 | 1000.20 | 0.2718 | 1263.40 | 0.2133 |
| **B** | `-D` | 15 | **10** | 10 | 10 | 10 | 10 (`66.67%`) | `data_loss` | 205.67 | 1000.20 | 0.2196 | 1263.40 | 0.1699 |
| **B** | `-P` | 15 | **15** | 15 | 15 | 15 | 15 (`100%`) | `step_error` | 331.33 | 1000.20 | 0.3365 | 1263.40 | 0.2632 |
| **B** | `-R` | 15 | 0 | 0 | **5** | 0 | 5 (`33.33%`) | `duplicate_effect` | 327.67 | 1000.20 | 0.3320 | 1263.40 | 0.2598 |
| **B** | `idempotence` | 15 | **0** | — | — | — | **0** (`0.00%`) | `none` | 378.33 | 1000.20 | 0.3863 | 1263.40 | 0.3018 |

**Tính trực giao của bộ MR và ngữ nghĩa lưu trữ thực:**
* **`B_full` & Lũy đẳng:** Đạt **0 vi phạm** trên cả `MR1`, `MR3`, `MR4`, `MR5` và phép lặp 2 lần `Restore ∘ Save` (điều kiện tiên quyết của `MR2`).
* **`-I` (Identity):** `MR1` và `MR5` trả về `0` vi phạm (chính chủ vẫn khôi phục bình thường), nhưng `MR3` bắt **100%** (`23/23` ở A, `15/15` ở B) với lỗi `cross_user_restore_allowed`.
* **`-R` (Receipt):** `MR1`, `MR3` và `MR5` trả về `0` vi phạm, nhưng `MR4` bắt **100%** tại các điểm cắt `post-commit` (`5/5` ở A và `5/5` ở B) qua lời gọi `replay_effect()`.
* **`-D` (Data):** Bị `MR1` bắt ở **100% các điểm cắt trước commit** (`18/18` ở A, `10/10` ở B); tại `post-commit` (`5` lượt ở mỗi workflow), dữ liệu đã ghi bền vững xuống `SubmissionStore` / `SQLiteLedger` nên `observe()` không báo mất dữ liệu (đúng với ngữ nghĩa nghiệp vụ thực).

---

## 2. Phân tích kích thước Snapshot theo Lớp điểm cắt (`tables/e1_snapshot_by_cut.csv`)

Mọi tỉ lệ đều tính bằng **trung bình của tỉ số từng điểm cắt** ($\frac{1}{N}\sum |B_k| / |\text{save-all}_k|$) cho 2 định nghĩa:
1. **Structural State (`save_all_structural`):** Toàn bộ trạng thái phiên có cấu trúc (`B_k` + `event_log` + `validation_cache` + `draft_history` + `session_token`/`nonce`), **không** tính bộ đệm tệp/danh mục tạm.
2. **Buffered State (`save_all`):** Bao gồm thêm bộ đệm dữ liệu phiên thực thi (`raw_attachment_buffer` ~1.5 KB sau bước 3 ở A; ảnh chụp danh mục kho thực từ SQLite ở B — không dùng cache giả).

| WF | Lớp điểm cắt | Số cắt | `B_k` TB (B) | Structural TB (B) | Tỉ lệ Structural | Buffered TB (B) | Tỉ lệ Buffered |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | `start` | 5 | 389.00 | 796.40 | **0.4884** | 796.40 | 0.4884 |
| **A** | `middle` | 8 | 542.50 | 1282.88 | **0.4246** | 2253.50 | 0.2867 |
| **A** | `pre-effect` | 5 | 554.60 | 1579.60 | **0.3508** | 3132.60 | 0.1764 |
| **A** | `post-commit` | 5 | 555.60 | 1801.00 | **0.3078** | 3354.00 | 0.1650 |
| **B** | `start` | 5 | 290.00 | 684.00 | **0.4240** | 947.20 | 0.3074 |
| **B** | `pre-effect` | 5 | 422.00 | 1043.20 | **0.4035** | 1306.40 | 0.3229 |
| **B** | `post-commit` | 5 | 423.00 | 1273.40 | **0.3314** | 1536.60 | 0.2750 |

---

## 3. Bốn phản ví dụ tối thiểu (`tables/e1_counterexamples.csv`)

| Thuộc tính | WF | Điểm cắt `k` (Lớp) | Cấu hình tắt | MR bắt | `B_full` / Tắt | Trường sai lệch (`diff_fields`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Identity** | A | `1` (`start`) | `-I` | `MR3` | `0 / 1` | `cross_user_restore_allowed` |
| **Data Dependence** | A | `3` (`middle`) | `-D` | `MR1` | `0 / 1` | `attachment_name;file_hash;personal_info.email;personal_info.full_name;personal_info.national_id` |
| **Control Dependency** | A | `1` (`start`) | `-P` | `MR1` | `0 / 1` | `current_step;final_record;record_id;submission_ids;submitted_count;unordered_tags` |
| **Multiplicity** | A | `5` (`post-commit`) | `-R` | `MR4` | `0 / 1` | `submission_ids;submitted_count` |
| **Identity** | B | `1` (`start`) | `-I` | `MR3` | `0 / 1` | `cross_user_restore_allowed` |
| **Connectivity** | B | `2` (`pre-effect`) | `-D` | `MR1` | `0 / 1` | `customer_balance;customer_id;inventory_stock;items;total_amount;warehouse_id` |
| **Step Dependency** | B | `1` (`start`) | `-P` | `MR1` | `0 / 1` | `confirmed;current_step;unordered_tags` |
| **Multiplicity** | B | `3` (`post-commit`) | `-R` | `MR4` | `0 / 1` | `customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id` |

---

## 4. Đoạn nháp cho Mục Approach & Results (RQ1)

> **Boundary-State Sufficiency (RQ1).** Across 38 exhaustive single-cut schedules over 5 randomized inputs per workflow (23 cuts in Workflow A covering `has_dependents` branching; 15 cuts in Workflow B), saving $B_k = (I, D, P, R)$ yielded **0 violations** under `MR1`, `MR3`, `MR4`, and `MR5` with environment normalization `N3`, and satisfied two-step `Restore ∘ Save` idempotence with **0 violations**. On average across cuts, serialized $B_k$ consumed **39.71%** of structural session state in Workflow A (**28.01%** when including the 1.5 KB raw upload buffer) and **38.63%** of structural session state in Workflow B (**30.18%** when including the live warehouse inventory view). Ablation demonstrated clean orthogonality across relations: omitting `(D)` or `(P)` triggered `MR1` violations (`78.26%` pre-commit data loss and `100%` step/control error in A; `66.67%` and `100%` in B), omitting `(I)` passed `MR1`/`MR5` but was caught on `100%` of cuts by `MR3` (`cross_user_restore_allowed`), and omitting `(R)` passed `MR1`/`MR3`/`MR5` but triggered `MR4` duplicate-effect violations on `100%` of post-commit cuts (`5/23` in A; `5/15` in B).

---

## 5. Kiểm chứng Bền vững qua Vòng lặp Xoay vòng 120 Vòng (`make stress-e1`)

* **Nguồn log chi tiết:** [tables/e1_stress_120.csv](../tables/e1_stress_120.csv) (`120` vòng xoay seed `20262204..20380847`, chạy dưới `python -X dev`).
* **Tổng số phép kiểm tra:** **`106,165` checks** (gồm `MR1–MR4`, `MR5` trên các tập con bật $\ge 2$ thành phần biên, lũy đẳng 2× và 3×, toàn bộ $2^4 - 1 = 15$ tập con thiếu của $B_k$, trường hợp biên đối nghịch Unicode/IEEE-754/trùng SKU, bảo toàn số dư & tồn kho SQLite, tính đơn điệu chuẩn hóa `N0..N3` và kiểm tra lặp lại).
* **Kết quả:** **`0` sai lệch ngoài kỳ vọng (`bugs_found=0`)**, **`0` cảnh báo tài nguyên**, **`0` flakiness** (`120/120` vòng đạt): cấu hình đầy đủ $B_{\mathrm{full}}$ có `0` vi phạm; các cấu hình ablation đơn (`-I, -D, -P, -R`) khớp mẫu lỗi Bảng 2 và cả `15/15` tập con thực sự (gồm tập rỗng) đều bị ít nhất một MR bắt lỗi (`0` tập con lọt lưới); bất biến SQLite, tính đơn điệu chuẩn hóa và kiểm tra lặp lại đều đúng kỳ vọng.

| Chỉ số kích thước (`B_full` / `save-all` qua 120 seed) | Min | Mean | Max | Std |
| :--- | :---: | :---: | :---: | :---: |
| **Workflow A — Structural Ratio** | `0.3790` | **`0.3913`** | `0.4036` | `0.0054` |
| **Workflow A — Buffered Ratio** | `0.2665` | **`0.2758`** | `0.2852` | `0.0041` |
| **Workflow B — Structural Ratio** | `0.3617` | **`0.3786`** | `0.3944` | `0.0063` |
| **Workflow B — Buffered Ratio** | `0.2715` | **`0.2915`** | `0.3049` | `0.0078` |
