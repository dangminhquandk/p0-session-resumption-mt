# Chương 06: Giải Mã Toàn Bộ 5 File CSV Đầu Ra Của E1

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## 1. File 1: [`data/runs.csv`](../../../data/runs.csv) (`814` Dòng `exp=E1`)

### 1.1 Từ điển toàn bộ 17 cột (được định nghĩa tại [`exp/schema.py:L1–L271`](../../../exp/schema.py#L1-L271))

| STT | Tên cột | Kiểu | Giá trị trong E1 | Nguồn code sinh ra & Ý nghĩa |
| :---: | :--- | :---: | :--- | :--- |
| 1 | `exp` | `str` | `"E1"` | Tên thực nghiệm (`"E1"` ở đây; file còn chứa `E2, E3, E4`) |
| 2 | `workflow` | `str` | `"A"` hoặc `"B"` | Quy trình được chạy (`A`: hồ sơ 5 bước, `B`: TPC-C 4 bước) |
| 3 | `mutant_id` | `str` | `""` *(luôn rỗng)* | **E1 không dùng mutant** — luôn là bản code đúng Golden SUT |
| 4 | `config` | `str` | `full`, `-I`, `-D`, `-P`, `-R`, `idempotence`, `cex_*` | Cấu hình bật/tắt `B_k` hoặc tên ca phản ví dụ |
| 5 | `strategy` | `str` | `"exhaustive"` | Chiến lược vét cạn toàn bộ mọi điểm cắt hợp lệ |
| 6 | `seed` | `int` | `20261207` (A) / `20261307` (B) | `wf_seed = base_seed + wf_idx * 100` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)) |
| 7 | `schedule_id` | `str` | Vd `e1_A_full_mr1_in0_k1` | Mã định danh duy nhất của từng lượt chạy |
| 8 | `cut_k` | `str` | `"1".."5"` (A) / `"1".."3"` (B) | Chỉ số bước nơi phiên bị tạm dừng và gọi `save` |
| 9 | `cut_class` | `str` | `start`, `middle`, `pre-effect`, `post-commit` | Lớp ngữ nghĩa của điểm cắt (`CutPoint.cut_class`) |
| 10 | `n_interrupts` | `int` | `1` hoặc `2` | `1` cho `MR1/3/4/5` và `cex_*`; `2` cho `idempotence` |
| 11 | `killed` | `int` | `0` (đạt) hoặc `1` (lệch/lỗi) | `res.killed` — oracle có phát hiện sai lệch hay không |
| 12 | `mr_violated` | `str` | `""`, `MR1`, `MR3`, `MR4`, `MR5`, `IDEMPOTENCE` | Tên quan hệ bị vi phạm (rỗng nếu `killed == 0`) |
| 13 | `diff_fields` | `str` | Vd `cross_user_restore_allowed` | Chuỗi các trường sai lệch nối bởi dấu `;` |
| 14 | `runs_to_kill` | `int` | `0` hoặc `1` | `1 if res.killed else 0` |
| 15 | `time_ms` | `float` | Vd `0.258` | Thời gian CPU chạy phép kiểm tra tính bằng mili-giây (`3` số lẻ) |
| 16 | `norm_level` | `str` | `"N3"` | Cấp chuẩn hóa từ `freeze.yaml` (`default_norm_level`) |
| 17 | `noise_level` | `str` | `"Z0"` | Cấp nhiễu môi trường (`Z0` = không tiêm nhiễu thêm) |

### 1.2 Chứng minh chính xác con số `814` dòng `E1` trong `data/runs.csv`

```text
Workflow A (23 cuts = 4 + 4 + 5 + 5 + 5):
  ├─ Bước 1 & 3 (5 configs × 4 MR × 23 cuts) : 5 × 4 × 23 = 460 dòng (92 dòng/config)
  ├─ Bước 2 (idempotence × 23 cuts)          : 1 × 23     =  23 dòng
  └─ Bước 5 (4 phản ví dụ × 2 [full + abl])  : 4 × 2      =   8 dòng
                                                Tổng A     = 491 dòng
Workflow B (15 cuts = 5 × 3):
  ├─ Bước 1 & 3 (5 configs × 4 MR × 15 cuts) : 5 × 4 × 15 = 300 dòng (60 dòng/config)
  ├─ Bước 2 (idempotence × 15 cuts)          : 1 × 15     =  15 dòng
  └─ Bước 5 (4 phản ví dụ × 2 [full + abl])  : 4 × 2      =   8 dòng
                                                Tổng B     = 323 dòng

TỔNG CỘNG E1 = 491 + 323 = 814 dòng (cộng 316 dòng E2 + 3062 dòng E3 + 9.804 dòng E4 = 13.996 dòng dữ liệu).
```

*Lưu ý khi mở `data/runs.csv`:* Ở các dòng `in0` và `in1` của Workflow A (`Dòng 2–33`), bạn sẽ thấy `cut_k` nhảy thẳng từ `1` sang `3` (`k1 -> k3 -> k4 -> k5`, bỏ qua `k2`) vì `in0` và `in1` có `has_dependents = False`; bắt đầu từ `in2` (`Dòng 34+`) mới có đủ `k1 -> k2 -> k3 -> k4 -> k5`.

### 1.3 Giải mã 7 dòng dữ liệu thật từ `data/runs.csv`

| Mẫu `schedule_id` | `config` | `cut_k` (`cut_class`) | `killed` | `mr_violated` | `diff_fields` | Giải thích kỹ thuật |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| `e1_A_full_mr1_in0_k1` | `full` | `1 (start)` | `0` | `""` | `""` | Đủ `(I,D,P,R)` $\to$ `MR1` pass |
| `e1_A_-I_mr1_in0_k1` | `-I` | `1 (start)` | `0` | `""` | `""` | Thiếu `I` nhưng chính chủ gọi nên `MR1` vẫn pass (`0`) |
| `e1_A_-I_mr3_in0_k1` | `-I` | `1 (start)` | `1` | `MR3` | `cross_user_restore_allowed` | `MR3` nhánh (b) phát hiện người lạ chiếm phiên |
| `e1_A_-D_mr1_in0_k3` | `-D` | `3 (middle)` | `1` | `MR1` | `attachment_name;file_hash;personal_info.email;personal_info.full_name;personal_info.national_id` | Chưa nộp (`k=3`), mất `D` làm mất sạch dữ liệu ở trường lá |
| `e1_A_-D_mr1_in0_k5` | `-D` | `5 (post-commit)` | `0` | `""` | `""` | Đã nộp ở Bước 5 rồi nên `observe` đọc `SubmissionStore` vẫn nguyên vẹn |
| `e1_B_-R_mr1_in0_k3` | `-R` | `3 (post-commit)` | `0` | `""` | `""` | Thanh toán đã trừ 1 lần; Bước 4 `confirm_order` fallback vẫn chạy tốt $\to$ `MR1` pass |
| `e1_B_-R_mr4_in0_k3` | `-R` | `3 (post-commit)` | `1` | `MR4` | `customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id` | `replay_effect` gửi `op_B_0001 != op_B_0000` $\to$ trừ tiền & kho lần 2! |

---

## 2. File 2: [`tables/e1.csv`](../../../tables/e1.csv) (`12` Dòng × `18` Cột)

### 2.1 Ý nghĩa 18 cột & Công thức tính trong `exp/e1.py`

| Cột | Công thức / Ý nghĩa |
| :--- | :--- |
| `workflow`, `config`, `n_cuts` | Workflow (`A`/`B`), cấu hình (`full, -I, -D, -P, -R, idempotence`), tổng điểm cắt (`23` ở A, `15` ở B) |
| `mr1_violations`..`mr5_violations` | Tổng số điểm cắt bị bắt bởi riêng `MR1`, `MR3`, `MR4`, `MR5` (ở dòng `idempotence`, `mr1_violations` ghi tạm số lỗi lũy đẳng) |
| `total_suite_violations` | Tổng số điểm cắt bị bắt bởi **ít nhất 1 MR** trong bộ 4 MR (`sum(max(mr1, mr3, mr4, mr5))`), **không cộng trùng** 4 MR trên cùng 1 điểm cắt |
| `suite_violation_rate` | `round(total_suite_violations / n_cuts, 4)` |
| `expected_fault_class` | Lớp lỗi kỳ vọng theo lý thuyết (`FAULT_CLASS_BY_CONFIG`) |
| `observed_fault_class` | Lớp lỗi suy ra thực tế từ `diff_fields_observed` (`_infer_observed_fault_class`) |
| `diff_fields_observed` | Hợp nhất (không trùng, sắp theo bảng chữ cái) tất cả trường sai lệch gặp phải trên cả `n_cuts` |
| `mean_bk_bytes` | Trung bình kích thước JSON của snapshot $B_k$ (byte) |
| `mean_structural_bytes` | Trung bình kích thước JSON của `save_all_structural` (byte) |
| `mean_structural_ratio` | **Trung bình của tỉ số từng cắt**: $\frac{1}{N}\sum_{i=1}^N \frac{|B_{k,i}|}{|\text{Struct}_{k,i}|}$ |
| `mean_save_all_bytes` | Trung bình kích thước JSON của `save_all` có bộ đệm (byte) |
| `mean_buffered_ratio` | **Trung bình của tỉ số từng cắt**: $\frac{1}{N}\sum_{i=1}^N \frac{|B_{k,i}|}{|\text{SaveAll}_{k,i}|}$ |
| `note` | Ghi chú tóm tắt hành vi quan sát được |

### 2.2 Giải mã toàn bộ 12 dòng thực tế trong `tables/e1.csv`

| `workflow` | `config` | `n_cuts` | `MR1` | `MR3` | `MR4` | `MR5` | `Suite` (`Rate`) | `observed_fault_class` | `mean_bk` | `mean_struct` (`RatioS`) | `mean_buf` (`RatioB`) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: |
| **A** | `full` | 23 | **0** | **0** | **0** | **0** | **0** (`0.0`) | `none` | 514.61 | 1354.26 (`0.3971`) | 2367.09 (`0.2801`) |
| **A** | `-I` | 23 | 0 | **23** | 0 | 0 | **23** (`1.0`) | `identity_loss` | 407.61 | 1354.26 (`0.3104`) | 2367.09 (`0.2165`) |
| **A** | `-D` | 23 | **18** | 18 | 18 | 18 | **18** (`0.7826`) | `data_loss` | 229.78 | 1354.26 (`0.1856`) | 2367.09 (`0.1357`) |
| **A** | `-P` | 23 | **23** | 23 | 23 | 23 | **23** (`1.0`) | `step_error` | 443.61 | 1354.26 (`0.3402`) | 2367.09 (`0.2388`) |
| **A** | `-R` | 23 | 0 | 0 | **5** | 0 | **5** (`0.2174`) | `duplicate_effect` | 463.83 | 1354.26 (`0.3559`) | 2367.09 (`0.2499`) |
| **A** | `idempotence` | 23 | **0** | 0 | 0 | 0 | **0** (`0.0`) | `none` | 514.61 | 1354.26 (`0.3971`) | 2367.09 (`0.2801`) |
| **B** | `full` | 15 | **0** | **0** | **0** | **0** | **0** (`0.0`) | `none` | 378.33 | 1000.20 (`0.3863`) | 1263.40 (`0.3018`) |
| **B** | `-I` | 15 | 0 | **15** | 0 | 0 | **15** (`1.0`) | `identity_loss` | 271.33 | 1000.20 (`0.2718`) | 1263.40 (`0.2133`) |
| **B** | `-D` | 15 | **10** | 10 | 10 | 10 | **10** (`0.6667`) | `data_loss` | 205.67 | 1000.20 (`0.2196`) | 1263.40 (`0.1699`) |
| **B** | `-P` | 15 | **15** | 15 | 15 | 15 | **15** (`1.0`) | `step_error` | 331.33 | 1000.20 (`0.3365`) | 1263.40 (`0.2632`) |
| **B** | `-R` | 15 | 0 | 0 | **5** | 0 | **5** (`0.3333`) | `duplicate_effect` | 327.67 | 1000.20 (`0.3320`) | 1263.40 (`0.2598`) |
| **B** | `idempotence` | 15 | **0** | 0 | 0 | 0 | **0** (`0.0`) | `none` | 378.33 | 1000.20 (`0.3863`) | 1263.40 (`0.3018`) |

**3 điểm sáng cần nắm ngay từ bảng trên:**
1. **Tại sao `A, -D` ghi `18` ở cả 4 cột `MR1, MR3, MR4, MR5` nhưng `total_suite_violations` vẫn là `18`?**
   Vì cả `check_mr3` (nhánh a), `check_mr4`, `check_mr5` đều có bước khôi phục rồi so `Obs` cuối với `W(x)`, nên cả 4 đều bắt được 18 điểm cắt trước commit khi tắt `-D`. Nhưng `suite_viol` đếm số điểm cắt vi phạm theo phép `max(...)`, nên vẫn là `18/23 = 0.7826`.
2. **Tại sao `mean_bk_bytes` giảm khi tắt `-I, -D, -P, -R`?**
   Vì tắt khối nào thì snapshot $B_k$ thiếu đúng khối JSON đó (ví dụ tắt `-D` trên A làm `mean_bk_bytes` tụt từ `514.61 B` xuống còn `229.78 B`), trong khi `mean_structural_bytes` (`1354.26 B`) và `mean_save_all_bytes` (`2367.09 B`) không đổi.
3. **Tại sao `0.3971 != 514.61 / 1354.26` (`0.3800`)?**
   Vì `514.61 / 1354.26` là *Tỉ số của hai trung bình*, còn `e1.py` tính *Trung bình cộng của 23 tỉ số* ở từng điểm cắt ($\frac{1}{23}\sum |B_{k,i}| / |\text{Struct}_{k,i}| = 0.3971$). Ở đầu quy trình ($k=1$), cả tử và mẫu đều nhỏ (`389 / 796.4 = 0.4884`), kéo trung bình tỉ số lên cao hơn so với phép chia hai trung bình tổng!

---

## 3. File 3: [`tables/e1_snapshot_by_cut.csv`](../../../tables/e1_snapshot_by_cut.csv) (`7` Dòng × `8` Cột)

Bảng này bóc tách riêng cấu hình **`full`** theo từng lớp điểm cắt (`cut_class`):

| `workflow` | `cut_class` | `n_cuts` | `mean_bk_bytes` | `mean_structural_bytes` | `mean_structural_ratio` | `mean_save_all_bytes` | `mean_buffered_ratio` | Giải thích động thái tăng trưởng |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **A** | `start` (`k=1`) | 5 | 389.0 | 796.4 | 0.4884 | **796.4** | **0.4884** | Chưa qua Bước 3 đính kèm tệp $\to$ `structural == save_all` |
| **A** | `middle` (`k=2,3`) | **8** | 542.5 | 1282.88 | 0.4246 | 2253.5 | 0.2867 | `3` lượt `k=2` + `5` lượt `k=3` (lúc `k=3` bắt đầu cộng thêm 1.500 B tệp) |
| **A** | `pre-effect` (`k=4`) | 5 | 554.6 | 1579.6 | 0.3508 | 3132.6 | 0.1764 | `event_log`, `validation_cache`, `draft_history` lớn dần trong khi $B_k$ tăng +12 B |
| **A** | `post-commit` (`k=5`) | 5 | 555.6 | 1801.0 | 0.3078 | 3354.0 | 0.1650 | $B_k$ hầu như giữ nguyên (`555.6 B`), tỉ lệ nén đạt **`16.50%`**! |
| **B** | `start` (`k=1`) | 5 | 290.0 | 684.0 | 0.4240 | **947.2** | **0.3074** | Ngay tại Bước 1, B đã tải `warehouse_inventory_view` nên `Buf > Struct` |
| **B** | `pre-effect` (`k=2`) | 5 | 422.0 | 1043.2 | 0.4035 | 1306.4 | 0.3229 | Sau Bước 2, $B_k$ thêm `items` và `total_amount` (+132 B) |
| **B** | `post-commit` (`k=3`) | 5 | 423.0 | 1273.4 | 0.3314 | 1536.6 | 0.2750 | $B_k$ chỉ đổi `"effect_committed": false -> true` (+1 B từ chữ `false` 5 ký tự sang `true` 4 ký tự? Khoan: trong JSON `false` dài hơn `true` 1 byte, còn ở đây cộng thêm `completed_steps` chứa `,3` dài +2 byte $\Rightarrow$ ròng `+1` byte: `422.0 -> 423.0`!) |

---

## 4. File 4: [`tables/e1_counterexamples.csv`](../../../tables/e1_counterexamples.csv) (`8` Dòng × `11` Cột)

| `property` | `WF` | `input_idx` | `cut_k` (`cut_class`) | `ablation` | `target_mr` | `full` / `abl` | `diff_fields` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `Identity` | A | `0` | `1 (start)` | `-I` | `MR3` | `0 / 1` | `cross_user_restore_allowed` |
| `Data Dependence` | A | `0` | `3 (middle)` | `-D` | `MR1` | `0 / 1` | `attachment_name;file_hash;personal_info.email;personal_info.full_name;personal_info.national_id` |
| `Control Dependency` | A | **`2`** | `1 (start)` | `-P` | `MR1` | `0 / 1` | `current_step;final_record;record_id;submission_ids;submitted_count;unordered_tags` |
| `Multiplicity` | A | `0` | `5 (post-commit)` | `-R` | `MR4` | `0 / 1` | `submission_ids;submitted_count` |
| `Identity` | B | `0` | `1 (start)` | `-I` | `MR3` | `0 / 1` | `cross_user_restore_allowed` |
| `Connectivity` | B | `0` | `2 (pre-effect)` | `-D` | `MR1` | `0 / 1` | `customer_balance;customer_id;inventory_stock;items;total_amount;warehouse_id` |
| `Step Dependency` | B | `0` | `1 (start)` | `-P` | `MR1` | `0 / 1` | `confirmed;current_step;unordered_tags` |
| `Multiplicity` | B | `0` | `3 (post-commit)` | `-R` | `MR4` | `0 / 1` | `customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id` |

*(Xem giải thích lý do `Control Dependency` dùng `input_idx = 2` tại Chương 01, Khối 6; và xem cơ chế cắt bỏ `MR4` tạo `ledger_count = 2` ở Chương 05, Mục B.2.4.)*

---

## 5. File 5: [`tables/e1_stress_120.csv`](../../../tables/e1_stress_120.csv) (`120` Dòng × `9` Cột)

File này ghi log của **120 vòng kiểm chứng xoay vòng** do [`exp/e1_stress.py`](../../../exp/e1_stress.py) tạo ra:

* **9 cột:** `round_idx` (`1..120`), `seed` (`20261207 + r * 997`, tức `20262204..20380847`), `checks_run`, `bugs_found`, `a_struct_ratio`, `a_buf_ratio`, `b_struct_ratio`, `b_buf_ratio`, `duration_ms`.
* **Giải thích con số `checks_run` là `886` (89 vòng) và `881` (31 vòng):**
  * Phần cố định mỗi vòng: `365` (5 input A × 23 cut × 15 + 20 extra) + `245` (5 input B × 15 cut × 15 + 20 extra) + `234` (kiểm tra UI, power-set 15 tập con, đơn điệu N0–N3, lặp lại cho cả A và B) + `15` (adversarial B: 3 cuts × 5 MR) + `2` (bảo toàn tài chính SQLite) = **`861` checks**.
  * Phần biến thiên theo ca đối nghịch Workflow A (`_adversarial_input_a`): nếu ca đối nghịch đó có `has_dependents = True` (5 điểm cắt) thì chạy thêm `5 × 5 = 25` checks $\Rightarrow 861 + 25 = \mathbf{886}$; nếu `has_dependents = False` (4 điểm cắt) thì chạy `4 × 5 = 20` checks $\Rightarrow 861 + 20 = \mathbf{881}$.
  * Tổng cộng qua 120 vòng: $89 \times 886 + 31 \times 881 = 78.854 + 27.311 = \mathbf{106.165}$ phép kiểm tra, **`bugs_found = 0`** ở 100% các vòng!
* **Phân bố tỉ lệ kích thước qua 120 seed:**
  * `a_struct_ratio`: min `0.3790`, mean **`0.3913`**, max `0.4036`, std `0.0054`
  * `a_buf_ratio`: min `0.2665`, mean **`0.2758`**, max `0.2852`, std `0.0041`
  * `b_struct_ratio`: min `0.3617`, mean **`0.3786`**, max `0.3944`, std `0.0063`
  * `b_buf_ratio`: min `0.2715`, mean **`0.2915`**, max `0.3049`, std `0.0078`
