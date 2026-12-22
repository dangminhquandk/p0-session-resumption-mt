# Giải thích Chi tiết Thực nghiệm E2 (RQ2 — Hiệu quả Phát hiện Lỗi: Bộ `MR` vs. Baselines)

> Tài liệu này giải phẫu toàn bộ **Thực nghiệm E2** (cập nhật theo commit `8563113` — nhánh `hardening-99-ccis`, bao gồm đầy đủ **`MR1–MR5`**, lọc tương đương tự kiểm chứng `36 -> 34` mutants, định vị mức trường lá `tables/e2_localization.csv`, ablation cả `MR5`, và kiểm chứng ổn định thứ hạng trên `30` seeds).
>
> **Các file mã nguồn & dữ liệu chính của E2:**
> * Script chính: [`exp/e2.py`](../exp/e2.py) · Đa hạt giống 30 seeds: [`exp/e3_stress.py`](../exp/e3_stress.py) · Unit test: [`tests/test_e2.py`](../tests/test_e2.py), [`tests/test_wave1_construct_validity.py`](../tests/test_wave1_construct_validity.py)
> * Tập đột biến & lọc: [`mut/registry.py`](../mut/registry.py), [`mut/operators.py`](../mut/operators.py), [`mut/patterns.py`](../mut/patterns.py), [`mut/filter.py`](../mut/filter.py)
> * Bộ chạy MR & Baselines: [`base/baselines.py`](../base/baselines.py), [`gen/schedules.py`](../gen/schedules.py), [`mr/relations.py`](../mr/relations.py), [`exp/stats.py`](../exp/stats.py)
> * Đầu ra & Biểu đồ: [`tables/mutants_manifest.csv`](../tables/mutants_manifest.csv), [`tables/e2_overall.csv`](../tables/e2_overall.csv), [`tables/e2_by_class.csv`](../tables/e2_by_class.csv), [`tables/e2_kill_matrix.csv`](../tables/e2_kill_matrix.csv), [`tables/e2_localization.csv`](../tables/e2_localization.csv), [`tables/e2_mr_ablation.csv`](../tables/e2_mr_ablation.csv), [`tables/e2_stats.csv`](../tables/e2_stats.csv), [`tables/e2_e3_multiseed_ranking.csv`](../tables/e2_e3_multiseed_ranking.csv), [`figs/e2_kill_by_class.png`](../figs/e2_kill_by_class.png)

---

## 1. E2 là gì và trả lời câu hỏi gì? (`RQ2`)

Sau khi `E1` xác nhận mô hình biên $B_k$ sạch và đúng trên bản chuẩn, **E2** trả lời câu hỏi thực chiến quan trọng nhất của bài báo (**RQ2**):

> **RQ2:** *Bộ kiểm thử biến hình đầy đủ **`MR` (`MR1–MR5` + lịch phân lớp `S1`)** có bắt được những lỗi khôi phục phiên mà các phương pháp truyền thống (`B1` chạy thẳng đầu–cuối, `B2` kiểu Data Loss Detector, và `B4` chỉ dùng đơn quan hệ `MR1`) bỏ sót không?*

* **Giả thuyết cần kiểm chứng (Falsifiable Hypothesis):** `MR` đạt `kill rate` cao hơn có ý nghĩa thống kê so với từng baseline (`B1`, `B2`, `B4`) với độ lớn hiệu ứng **Vargha–Delaney $\hat{A}_{12} \ge 0.64$** (ngưỡng đóng băng trong `configs/freeze.yaml`), và khoảng cách chênh lệch thể hiện rõ rệt nhất ở hai lớp lỗi **Danh tính (`identity`)** và **Trùng lặp tác động (`multiplicity`)**.

---

## 2. "Đề thi" của E2: 36 Mutants & Quy trình Lọc Tương đương (`mut/`)

Để đo khách quan xem phương pháp nào bắt lỗi giỏi hơn, `E2` không chỉnh sửa trực tiếp `sut/` mà dùng **lớp bọc (non-invasive subclasses)** trong [`mut/operators.py`](../mut/operators.py) và [`mut/patterns.py`](../mut/patterns.py) để tạo ra **36 phiên bản có lỗi (mutants)** gồm 2 nhóm:

### 2.1. Danh mục 8 lớp lỗi (`30` toán tử tự động `M01–M21` + `6` mẫu lỗi thực tế `P01–P06`)

| Lớp lỗi (`fault_class`) | Mã mutant hợp lệ (`34`) | Bản chất lỗi được cấy | MR kỳ vọng bắt |
| :--- | :--- | :--- | :---: |
| **`data_loss`** (`5`) | `M01_A1`, `M01_A2`, `M01_A3`, `M02_A`, `M03_B` | Rơi email bước 1, rơi danh sách hộ gia đình bước 2, rơi `file_hash`/metadata bước 3, hoặc rơi dòng hàng/tổng tiền ở B khi `Save`. | `MR1`, `MR2` |
| **`identity`** (`6`) | `M04_A`, `M04_B`, `M05_A`, `M05_B`, `M06_A`, `M06_B` | Gắn nhầm `user_id` khi đổi thiết bị (`M04_A`), bỏ kiểm tra chủ sở hữu (`M04_B`, `M06_A`), khóa cứng thiết bị làm hỏng đổi máy hợp lệ (`M06_B`), hoặc sinh lại `op_id` mới khi `Restore` (`M05_A`, `M05_B`). | `MR3`, `MR4` |
| **`step_offset`** (`4`) | `M07_A`, `M08_A`, `M09_B`, `M10_A` | Phục hồi lệch bước về $k-1$ (`M07_A`), nhảy cóc lên $k+1$ (`M08_A`), tụt về bước 1 (`M09_B`), hoặc bỏ kiểm tra `declared` sau `Restore` (`M10_A`). | `MR1`, `MR2` |
| **`multiplicity`** (`5`) | `M11_A`, `M11_B`, `M12_A`, `M12_B`, `M13_B` | Xóa `effect_committed` và gửi lại với `op_id` mới (`M11_*`), tắt dedupe `op_id` trong store/SQLite (`M12_*`), hoặc `Save` lặp nhân đôi dòng hàng (`M13_B`). | `MR4`, `MR2` |
| **`dependency_connectivity`** (`3`) | `M14_B`, `M15_A`, `M16_B` | Mất tham chiếu dòng hàng khi commit SQLite (`M14_B`), **khôi phục sai thứ tự `P` trước `D` làm xóa `email`/`file_hash` (`M15_A`)**, hoặc rò rỉ bút toán 0 đồng mồ côi khi lưu trước thanh toán (`M16_B`). | `MR1`, **`MR5`** |
| **`control_dependence`** (`1`) | `M17_A` | Quên lưu cờ rẽ nhánh `has_dependents` trong khối `P` $\rightarrow$ sai nhánh bước 2. | `MR1` |
| **`schema_expiry_atomicity`** (`4`) | `M18_A`, `M19_B`, `M20_A`, `M21_A` | Lưu tên trường schema cũ v1 (`M18_A`), lưu nửa chừng mất `items` còn `total_amount` (`M19_B`), chấp nhận phiên hết hạn (`M20_A`), hoặc nháp cũ ghi đè nháp mới ở lần `Save` thứ 2 (`M21_A`). | `MR1`, `MR2` |
| **`pattern_based`** (`6`) | `P01`, `P02`, `P03`, `P04`, `P05`, `P06` | 6 mẫu lỗi thực ngoài đời: mất trạng thái chỉ giữ ở View kiểu Android (`P01`), restart sau commit xoay `op_id` (`P02`), lệch kiểu `quantity_str`/`qty` (`P03`), xoay màn hình mất `file_hash` (`P04`), retry sau timeout sinh `op_id` mới (`P05`), resume lặp tạo 2 phiên cùng trừ tiền (`P06`). | `MR1`, `MR2`, `MR4` |

### 2.2. Lọc Mutant Tương đương & Tự kiểm chứng Bằng chứng (`mut/filter.py`)

Nếu giữ các mutant tương đương (sửa code nhưng không bao giờ làm sai hành vi) trong mẫu số thì `kill rate` sẽ bị méo. Quy trình lọc trong `screen_all_mutants()` thực hiện rất chặt:
1. Sinh **50 đầu vào sàng lọc độc lập** (`seed = base_seed + 5100` cho A, `base_seed + 5200` cho B — **hoàn toàn tách biệt** với 50 đầu vào đánh giá chính thức ở bước sau `base_seed + 2100/2200` để chống *data leakage*).
2. Quét từng mutant trên cả `B1`, `MR1`, `MR3`, `MR4`, `MR5`, `MR2` để tìm ít nhất 1 ca thực thi làm lệch `Obs` (**witness execution**).
3. **Kết quả sàng lọc ([`tables/mutants_manifest.csv`](../tables/mutants_manifest.csv)):**
   * **Loại `2` mutant tương đương (`equivalent_removed`):**
     * `M02_A_eq`: chỉ xóa `raw_attachment_buffer` tạm trong `save_all()`, không chạm dữ liệu nghiệp vụ $B_k$ hay `SubmissionStore`.
     * `M18_B_eq`: chỉ đính kèm khóa metadata `schema_version` vô hại bị `restore()` bỏ qua.
   * **Giữ lại `34` mutant hợp lệ** (`28` tự động + `6` mẫu lỗi thực).
4. **Tự kiểm chứng phát lại (`verify_manifest_witnesses`):** Sau khi lọc, hệ thống tự chạy lại toàn bộ 34 witness để xác nhận 100% vẫn tái hiện chính xác `killed == 1` và khớp từng trường `witness_diff_fields`, đồng thời xác nhận 2 mutant bị loại đều cho `0` sai lệch trên toàn bộ kiểm tra.

---

## 3. Các Cấu hình Đối thủ (`B1`, `B2`, `B4`) & Cách Bộ `MR` Sinh Lịch Chạy (`S1`)

Tất cả các cấu hình dùng chung **50 đầu vào đánh giá** (`seed = 20263307` cho A, `20263407` cho B), chuẩn hóa `N3`, và ngân sách tối đa **`300` lần chạy / mutant** (dừng ngay ở lần chạy đầu tiên bắt được lỗi — `runs_to_kill`):

| Cấu hình | Cơ chế kiểm thử ([`base/baselines.py`](../base/baselines.py)) | Điểm mù cố hữu |
| :---: | :--- | :--- |
| **`B1`** | Chạy liền mạch `run_continuous()` trên 50 đầu vào (tối đa 50 runs), so sánh `Obs` với bản vàng. **0 lần gián đoạn.** | Mù **100%** trước mọi lỗi save/restore vì không bao giờ gọi `save()` hay `restore()`. |
| **`B2`** | Kiểu **Data Loss Detector**: chạy đến `cut_k`, chụp UI bề mặt (`observe_surface_ui()`), làm **2 lần gián đoạn trung tính tại chỗ** (`save → restore → save → restore`) cùng `user_id`/`device_id`, rồi so UI trước và sau. | Chỉ nhìn biến RAM trên màn hình tại đúng điểm ngắt $\Rightarrow$ **mù** trước lỗi DB/sổ cái phía server (`M14_B`, `M16_B`), lỗi không dedupe / trùng thanh toán (`M05_*`, `M11_*`, `M12_*`, `P02`, `P05`), lỗi danh tính / đổi thiết bị (`M04_*`, `M06_*`), lỗi chỉ lộ khi chạy tiếp sang bước sau (`M10_A`, `M20_A`, `M21_A`, `P06`), và lỗi đảo thứ tự (`M15_A`). |
| **`B4`** | Chỉ chạy duy nhất **`MR1`** (ngắt 1 lần cùng user/device) với lịch phân lớp `S1`. | Không có `MR2` (ngắt nhiều lần), `MR3` (đổi thiết bị / khác user), `MR4` (gửi lại `replay_effect`), `MR5` (đảo thứ tự khối biên) $\Rightarrow$ bỏ lọt toàn bộ **16** mutant thuộc các chiều này! |
| **`MR`** | **Phương pháp đề xuất:** Chạy đủ **`MR1, MR3, MR4, MR2, MR5`** theo chiến lược phân lớp vòng tròn **`S1`** (`generate_s1_schedules`). | Với mỗi input, `S1` đi lần lượt theo thứ tự chuẩn `MR1 → MR3 → MR4 → MR2 → MR5`, trong mỗi MR duyệt đủ 4 lớp cắt (`start → middle → pre-effect → post-commit`) rồi mới sang input tiếp theo $\Rightarrow$ đảm bảo mọi chiều lỗi và mọi lớp điểm cắt đều được quét kín chỉ trong **15–20 lượt chạy đầu tiên**! |

---

## 4. Kết quả Thực nghiệm E2 & Giải phẫu Chi tiết Từng Bảng Số liệu

### 4.1. Kiểm tra Báo động Giả trên Bản Đúng & Hiệu quả Toàn cục (`tables/e2_overall.csv`)

* **Bước 1 (Sanity check trên Golden A & B):** Cả 4 cấu hình (`MR`, `B1`, `B2`, `B4`) đều đạt **`0` báo động giả** trên bản chuẩn của cả 2 workflow.

| Cấu hình | Mô tả | Số Mutant | Số Diệt | **Kill Rate** | Báo động giả | Mean RTK (killed) | Median RTK (killed) | Tổng số runs |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MR`** | `MR1–MR5` + `S1` | 34 | **34** | **100.00%** | **0** | 5.24 | 3.00 | **178** |
| **`B1`** | End-to-end không gián đoạn | 34 | **0** | **0.00%** | **0** | — | — | 1,700 |
| **`B2`** | Data Loss Detector (UI bề mặt) | 34 | **15** | **44.12%** | **0** | 1.87 | 2.00 | 5,728 |
| **`B4`** | Đơn quan hệ (`MR1` + `S1`) | 34 | **18** | **52.94%** | **0** | 1.83 | 2.00 | 4,833 |

> **Con số cực ấn tượng về chi phí chạy:** Tổng số runs của `MR` trên toàn bộ 34 mutant chỉ là **`178` runs** (trung bình `5.24` runs là diệt xong 1 mutant), trong khi `B2` tốn tới **`5,728` runs** và `B4` tốn **`4,833` runs** vì phải chạy kịch trần `300` runs vô ích cho từng mutant chúng không thể giết!

### 4.2. Hiệu quả theo 8 Lớp Lỗi (`tables/e2_by_class.csv`, `figs/e2_kill_by_class.png`)

| Lớp lỗi (`fault_class`) | Số Mutant | `MR` | `B1` | `B2` | `B4` (`MR1`) | Nhận xét cốt lõi |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `data_loss` | 5 | **5/5 (100%)** | 0/5 (0%) | 5/5 (100%) | 5/5 (100%) | Lỗi mất dữ liệu dễ thấy $\rightarrow$ `B2` & `B4` đều bắt được. |
| **`identity`** | 6 | **6/6 (100%)** | 0/6 (0%) | **0/6 (0%)** | **0/6 (0%)** | **Cách biệt tuyệt đối:** `B2` và `B4` mù 100%; cần `MR3` & `MR4`. |
| `step_offset` | 4 | **4/4 (100%)** | 0/4 (0%) | 3/4 (75%) | 4/4 (100%) | `B2` lọt `M10_A` (chỉ sai khi nộp bước 5). |
| **`multiplicity`** | 5 | **5/5 (100%)** | 0/5 (0%) | **1/5 (20%)** | **0/5 (0%)** | `B2` chỉ bắt được `M13_B` (vì `B2` save 2 lần làm nhân đôi `items` ngay trên UI); lọt sạch 4 lỗi trùng DB/store (`M11_*`, `M12_*`). |
| `dependency_connectivity` | 3 | **3/3 (100%)** | 0/3 (0%) | **0/3 (0%)** | 2/3 (66.7%) | `B2` mù 100% (lỗi nằm ở SQLite); `B4` lọt `M15_A` (chỉ lộ dưới **`MR5`**). |
| `control_dependence` | 1 | **1/1 (100%)** | 0/1 (0%) | 1/1 (100%) | 1/1 (100%) | `M17_A` bị bắt ngay tại `k=1`. |
| `schema_expiry_atomicity` | 4 | **4/4 (100%)** | 0/4 (0%) | 2/4 (50%) | 3/4 (75%) | `B2` lọt `M20_A`, `M21_A`; `B4` lọt `M21_A` (cần 2 lần save ở `MR2`). |
| `pattern_based` (`P01–P06`) | 6 | **6/6 (100%)** | 0/6 (0%) | 3/6 (50%) | 3/6 (50%) | `B2` & `B4` cùng lọt 3 lỗi thực nguy hiểm nhất: `P02`, `P05` (trùng thanh toán) và `P06` (resume lặp tạo 2 phiên). |

* **Mutant diệt duy nhất (`tables/e2_kill_matrix.csv`):** Trong 4 cấu hình chính, có tới **`15/34` mutant** chỉ **duy nhất `MR`** phát hiện được (`M04_A, M04_B, M05_A, M05_B, M06_A, M06_B, M11_A, M11_B, M12_A, M12_B, M15_A, M21_A, P02, P05, P06`), trong khi `B1`, `B2`, `B4` đều có **`0`** mutant diệt riêng! *(Lưu ý: `M13_B` không nằm trong 15 mutant diệt duy nhất của `MR` vì `B2` cũng bắt được `M13_B` do `B2` tự chạy 2 lần `save` tại chỗ).*

### 4.3. Phân tích Cắt bỏ Quan hệ Biến hình — MR Ablation (`tables/e2_mr_ablation.csv`)

Để chứng minh **không có quan hệ nào bị thừa** trong 5 quan hệ `MR1–MR5`, `E2` lần lượt rút từng MR ra khỏi tổ hợp:

| Cấu hình | MR bị rút | Số Diệt / 34 | Kill Rate | Mutant bị lọt | Danh sách Mutant bị lọt |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`MR`** | `none` | **34** | **100.00%** | 0 | — |
| **`MR_no_MR2`** | `MR2` | 31 | 91.18% | **3** | `M13_B; M21_A; P06` *(lỗi chỉ lộ khi save/restore lặp 2+ lần)* |
| **`MR_no_MR3`** | `MR3` | 30 | 88.24% | **4** | `M04_A; M04_B; M06_A; M06_B` *(lỗi danh tính & đổi thiết bị)* |
| **`MR_no_MR4`** | `MR4` | 26 | 76.47% | **8** | `M05_A; M05_B; M11_A; M11_B; M12_A; M12_B; P02; P05` *(lỗi trùng lặp / `op_id`)* |
| **`MR_no_MR5`** | `MR5` | 33 | 97.06% | **1** | `M15_A` *(lỗi phụ thuộc thứ tự giải tuần tự `P` trước `D`)* |
| **`B4`** | `MR2;MR3;MR4;MR5` | 18 | 52.94% | **16** | Toàn bộ 16 mutant ở trên ($3 + 4 + 8 + 1 = 16$, hoàn toàn rời nhau!) |

> **Chi tiết đẹp của Wave 1:** `M15_A` được nâng cấp thành lỗi nhạy thứ tự thật (`keys.index("P") < keys.index("D")` trong `mut/operators.py`). Vì `MR1–MR4` lưu theo khóa JSON chuẩn `("D", "I", "P", "R")` nên không bao giờ kích hoạt `M15_A`, còn **`MR5`** đảo thành `("R", "P", "I", "D")` nên tóm chính xác `M15_A` tại `run 17` với `diff_fields = ["personal_info.email"]`.

### 4.4. Định vị Lỗi Mức Trường Lá (`tables/e2_localization.csv`)

Không chỉ báo "Pass/Fail", `MR` trả về chính xác danh sách `diff_fields` để lập trình viên biết ngay trường nào hỏng. `exp/e2.py` kiểm tra tự động xem trường `diff_fields` có rơi đúng vào miền lỗi kỳ vọng (`_EXPECTED_LOCALIZATION_SPEC`) hay không:
* **Kết quả:** **`34/34` (`100.0%`)** mutant được định vị đúng miền và trường lá (ví dụ: `M01_A1` $\rightarrow$ `personal_info.email`; `M17_A` $\rightarrow$ `dependents;personal_info.has_dependents;unordered_tags`; `M06_B` $\rightarrow$ `alt_device_restore_rejected`; `P05` $\rightarrow$ `customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id`).

---

## 5. Kiểm định Thống kê Cặp (`tables/e2_stats.csv`) & Ổn định 30 Seeds

Với mỗi cặp so sánh (`MR vs B1`, `MR vs B2`, `MR vs B4`), `exp/e2.py` ghép cặp trên cùng `n = 34` mutants, chạy kiểm định phi tham số **Wilcoxon signed-rank (hai phía)**, tính độ lớn hiệu ứng **Vargha–Delaney $\hat{A}_{12}$**, rồi hiệu chỉnh đa kiểm định **Holm step-down** cho 3 cặp:

| So sánh | Chỉ số | `MR` Mean | Baseline Mean | Wilcoxon $W$ | $p_{\text{raw}}$ | **$p_{\text{Holm}}$** | **$\hat{A}_{12}$** | Đạt $\ge 0.64$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MR` vs `B1`** | `kill_rate` | `1.0000` | `0.0000` | `0.0` | `1.00e-08` | **`2.00e-08`** | **`1.0000`** | **Đạt** |
| **`MR` vs `B2`** | `kill_rate` | `1.0000` | `0.4412` | `0.0` | `1.31e-05` | **`2.61e-05`** | **`0.7794`** | **Đạt** |
| **`MR` vs `B4`** | `kill_rate` | `1.0000` | `0.5294` | `0.0` | `6.33e-05` | **`6.33e-05`** | **`0.7353`** | **Đạt** |
| **`MR` vs `B1`** | `runs_to_kill_censored` | `-5.2353` | `-301.0000` | `0.0` | `3.40e-07` | **`1.03e-06`** | **`1.0000`** | **Đạt** |
| **`MR` vs `B2`** | `runs_to_kill_censored` | `-5.2353` | `-169.0294` | `1.0` | `1.02e-04` | **`2.03e-04`** | **`0.6791`** | **Đạt** |
| **`MR` vs `B4`** | `runs_to_kill_censored` | `-5.2353` | `-142.6176` | `0.0` | `4.26e-04` | **`4.26e-04`** | `0.6107` | Xu hướng ($<0.64$) |

### Giải thích 2 chi tiết thống kê rất hay bị hỏi:
1. **Tại sao `runs_to_kill_censored` mang dấu âm (`-5.2353`, `-301.0`)?**
   * Vì trong kiểm định tốc độ, số runs **càng nhỏ càng tốt**, nhưng công thức $\hat{A}_{12}(X, Y) = P(X > Y) + 0.5 P(X = Y)$ quy ước **giá trị lớn hơn là thắng**. Do đó `exp/e2.py` đổi dấu `-runs_to_kill` (và gán mức phạt bị chặn `-(budget + 1) = -301` cho những mutant không giết được). Nhờ vậy `-5 > -301`, $\hat{A}_{12} > 0.5$ luôn mang nghĩa thống nhất là "`MR` tốt hơn".
2. **Tại sao `MR vs B4` trên `runs_to_kill_censored` có $p_{\text{Holm}} = 4.26 \times 10^{-4}$ rất nhỏ nhưng $\hat{A}_{12} = 0.6107 < 0.64$?**
   * Trên 16 mutant mà `B4` bỏ lọt, `MR` thắng áp đảo (`-5..-17` vs `-301`). Nhưng trên 18 mutant dễ mà `MR1` tự bắt được, `B4` **chỉ chạy độc nhất `MR1`** nên chạm lỗi sau trung bình `1.83` runs, còn `MR` chia ngân sách xoay vòng qua cả 5 quan hệ nên trung bình mất `5.24` runs. Đây là đánh đổi hoàn toàn tự nhiên giữa **độ sâu phủ lỗi** (`100%` vs `52.94%`) và chi phí xoay vòng trên nhóm lỗi đơn giản — bài báo báo cáo trung thực cả hai chỉ số.
3. **Ổn định trên `30` seeds (`tables/e2_e3_multiseed_ranking.csv` từ Wave 2):**
   * Chạy lại trên cả 30 seeds (`101..3030`) qua `make stress-e3`: trên **`30/30` seeds (`100%`)**, thứ hạng **`MR (34/34) > B4 (18/34) > B2 (15/34) > B1 (0/34)`** giữ nguyên bất biến với đúng cùng $\hat{A}_{12}(B2) = 0.7794$ và $\hat{A}_{12}(B4) = 0.7353$.

---

## 6. Đối soát `316` Dòng `exp=E2` trong `data/runs.csv` & Lệnh Tự Chạy

> *Ghi chú đồng bộ (22/12/2026):* Bản hiện hành của `data/runs.csv` gồm **`316` dòng `exp=E2`** (đã bổ sung baseline `B5` và lượt kiểm tra vàng `B5` trên cả A/B, plus các cấu hình ablation `MR_no_MR2..5`). Bảng 4 cấu hình gốc phía trên là snapshot trước phản biện 19/12; xem số liệu đầy đủ hiện hành ở [`docs/E2_Results_Summary.md`](E2_Results_Summary.md), [`tables/e2_cost_comparison.csv`](../tables/e2_cost_comparison.csv) và [`tables/e2_stats.csv`](../tables/e2_stats.csv).

```bash
make e2          # Chạy toàn bộ E2 -> 316 dòng E2, 8 file CSV trong tables/ và figs/e2_kill_by_class.pdf|.png
make stress-e3   # Kiểm tra ổn định thứ hạng MR=B3_ctrl=B3 > B5 > B4 > B2 > B1 qua 30 seeds -> tables/e2_e3_multiseed_ranking.csv
make test        # Chạy toàn bộ bộ kiểm thử pytest
```
