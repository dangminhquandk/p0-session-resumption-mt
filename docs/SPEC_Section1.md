# Đặc tả Kỹ thuật Mục 1 — P0: Kiểm thử Biến hình cho Phục hồi Phiên trên Quy trình Số

*(Chốt đặc tả 2 trang theo Mục 1 và lịch trình 06–07/12/2026)*

---

## 1.1 Công cụ, Cấu trúc Thư mục và Quy tắc Tái lập

* **Ngôn ngữ & Thư viện:** Python 3.11+ (một tiến trình); SQLite cho sổ cái giao dịch (Workflow B); `pandas` và `scipy` cho kiểm định thống kê (Wilcoxon signed-rank, Vargha–Delaney $A_{12}$, hiệu chỉnh Holm, khoảng tin cậy Wilson); `PyYAML` cho cấu hình; `pytest` cho kiểm thử tự động.
* **Cấu trúc thư mục chuẩn:**
  * `sut/` — Hệ thống kiểm thử (SUT `WorkflowA`, `WorkflowB`), sổ cái (`SQLiteLedger`), đồng hồ giả (`FakeClock`), mô hình tham chiếu độc lập (`reference.py`).
  * `mr/` — Bộ chuẩn hóa môi trường `N0–N3` (`normalize.py`) và bộ kiểm tra quan hệ biến hình `MR1–MR4` (`relations.py`).
  * `gen/` — Bộ liệt kê điểm cắt hợp lệ (`cuts.py`) và bộ sinh đầu vào tất định (`inputs.py`).
  * `mut/` — Toán tử đột biến `M01–M21` và mẫu lỗi thực `P01–P06` *(lịch trình 15–16/12)*.
  * `base/` — Các baseline so sánh `B1`, `B2`, `B4` *(lịch trình 15–16/12)*.
  * `exp/` — Script thực nghiệm `e1.py`–`e4.py`, schema `runs.csv` (`schema.py`), và bộ kiểm tra mốc.
  * `data/`, `tables/`, `figs/`, `configs/`, `docs/`, `tests/`.
* **Schema `data/runs.csv` (17 cột cố định):**
  `exp, workflow, mutant_id, config, strategy, seed, schedule_id, cut_k, cut_class, n_interrupts, killed, mr_violated, diff_fields, runs_to_kill, time_ms, norm_level, noise_level`.
  *(Giá trị `mutant_id` để rỗng `""` khi chạy trên bản đúng; `diff_fields` phân cách bằng dấu `;`.)*
* **Tái lập một lệnh:** Tái lập thông qua `make e1` … `make e4`; mọi điểm ngẫu nhiên bắt buộc dùng `random.Random(seed)` ghi trong cấu hình (`configs/default.yaml`, đóng băng thành `configs/freeze.yaml` ngày **18/12/2026**); tuyệt đối không đọc giờ hệ thống trực tiếp (dùng `FakeClock`).

---

## 1.2 Workflow, Điểm cắt, Quan sát (`Obs`) và Chuẩn hóa

| Tiêu chí | Workflow A: Hồ sơ 5 bước | Workflow B: Đơn hàng (theo TPC-C) |
| :--- | :--- | :--- |
| **Các bước** | 1. Thông tin cá nhân; 2. Hộ gia đình *(chỉ hỏi nếu `has_dependents = true`)*; 3. Tệp đính kèm; 4. Khai báo; 5. Nộp | 1. Chọn khách hàng và kho; 2. Thêm dòng hàng; 3. Thanh toán *(có tác động: ghi sổ cái, trừ số dư)*; 4. Xác nhận |
| **Trạng thái phiên** | Trường dữ liệu, băm tệp (`file_hash`), trạng thái từng bước, `user_id`, `device_id`, `op_id` | Dòng hàng, tổng tiền, trạng thái thanh toán, `user_id`, `device_id`, `op_id` |
| **Tác động ngoài** | Bản ghi nộp hồ sơ (1 lần mỗi `op_id`) | Bút toán sổ cái SQLite, số dư khách hàng, tồn kho (1 lần mỗi `op_id`) |
| **`Obs` sau chuẩn hóa** | Bản ghi hồ sơ cuối (trường dữ liệu, băm tệp, `owner`), bước hiện tại, số bản ghi nộp | Đơn cuối, số bút toán sổ cái, số dư khách hàng, tồn kho, `owner` |
| **Lớp điểm cắt** | `start`: sau bước 1; `middle`: sau bước 2 hoặc 3; `pre-effect`: ngay trước bước 5; `post-commit`: sau nộp | `start`: sau bước 1; `pre-effect`: sau bước 2 (ngay trước thanh toán); `post-commit`: sau thanh toán |
| **Số điểm cắt hợp lệ** | **4** *(nếu `has_dependents = false`)* hoặc **5** *(nếu `has_dependents = true`)* | **3** |
| **Chuẩn hóa (`N0–N3`)** | `N0`: thô; `N1`: bỏ dấu thời gian; `N2`: `N1` + thay ID tự sinh (`id_0`, ...); `N3`: `N2` + bỏ `nonce`/`session_token` + sắp xếp tập không thứ tự | Như A, thêm thay số hóa đơn tự sinh `invoice_no` (`inv_0`, ...) ở mức `N2` trở lên |

---

## 1.3 Tập biên $B_k$ và Bộ Quan hệ Biến hình (`MR1–MR4`)

* **Tập biên $B_k$** gồm 4 thành phần bật/tắt độc lập bằng cờ `(use_I, use_D, use_P, use_R)`:
  1. **(I) Identity:** `user_id`, `device_id`, `session_id`.
  2. **(D) Data:** dữ liệu nhập theo từng bước (trường hồ sơ, `file_hash` ở A; dòng hàng, tổng tiền ở B).
  3. **(P) Progress:** `current_step`, `completed_steps`, biến điều khiển rẽ nhánh (`has_dependents`).
  4. **(R) Receipt:** `op_id` và cờ biên lai `effect_committed`.
* **Bộ quan hệ biến hình:**
  * **MR1 (Tương đương đơn cắt):** Với mọi điểm cắt hợp lệ $k$, $\mathrm{Norm}(\mathrm{Obs}(\mathrm{Resume}_k(x))) == \mathrm{Norm}(\mathrm{Obs}(W(x)))$.
  * **MR2 (Gián đoạn lặp):** Gián đoạn và phục hồi 2 hoặc 3 lần liên tiếp tại các điểm cắt khác nhau cho `Obs` tương đương $W(x)$. *(Yêu cầu kiểm chứng trước **Lemma lũy đẳng** của $\mathrm{Restore} \circ \mathrm{Save}$ trên bản đúng.)*
  * **MR3 (Cách ly danh tính & thiết bị):** Phục hồi trên thiết bị khác của **cùng `user_id`** cho `Obs` như $W(x)$; phục hồi trên thiết bị của **`user_id` khác** phải bị từ chối.
  * **MR4 (Gửi lại lũy đẳng):** Sau phục hồi, gửi lại yêu cầu với cùng `op_id` không làm tăng tác động nghiệp vụ ngoài.
  * **MR5 *(tùy chọn)*:** Đổi thứ tự phục hồi hai thành phần biên độc lập vẫn giữ nguyên `Obs`.

---

## 1.4 Danh mục Mutant & Kiểm soát Tương đương

* **30 mutant sinh tự động (`M01–M21`, 7 lớp lỗi):**
  * *Mất dữ liệu:* `M01` (bỏ trường bước 1/2/tệp), `M02` (cắt metadata tệp), `M03` (bỏ dòng hàng) $\rightarrow$ `MR1, MR2`.
  * *Danh tính:* `M04` (gắn sai user), `M05` (sinh lại `op_id`), `M06` (bỏ kiểm tra thiết bị) $\rightarrow$ `MR1, MR3, MR4`.
  * *Sai bước:* `M07` ($k-1$), `M08` ($k+1$), `M09` (về bước 1), `M10` (bỏ kiểm tra sau Restore) $\rightarrow$ `MR1, MR2`.
  * *Trùng lặp:* `M11` (chạy lại bước có tác động), `M12` (API không dedupe `op_id`), `M13` (Save lặp thêm dòng hàng) $\rightarrow$ `MR4`.
  * *Phụ thuộc, kết nối:* `M14` (mất tham chiếu dòng hàng–đơn), `M15` (sai thứ tự phục hồi), `M16` (bản ghi mồ côi) $\rightarrow$ `MR1, MR5`.
  * *Điều khiển:* `M17` (bỏ `has_dependents`) $\rightarrow$ `MR1`.
  * *Phiên bản, nguyên tử:* `M18` (nhận schema cũ), `M19` (snapshot lưu dở), `M20` (phiên hết hạn), `M21` (nháp cũ đè mới) $\rightarrow$ `MR1, MR2`.
* **6 mẫu lỗi thực (`P01–P06`):** `P01` (mất trạng thái view), `P02` (trùng tác động sau commit), `P03` (sai schema), `P04` (mất tệp khi xoay màn hình), `P05` (gửi lại sau timeout), `P06` (resume lặp tạo hai phiên).
* **Lọc mutant tương đương:** Chạy 50 đầu vào ngẫu nhiên đối chiếu bản vàng; nếu không tạo sai lệch `Obs`, xét tay và loại nếu tương đương thật. Mỗi mutant giữ lại phải có ít nhất 1 chứng cứ sai lệch.

---

## 1.5 Hợp đồng Giao diện `WorkflowSUT` (`sut/` $\leftrightarrow$ `mr/`)

Mọi cài đặt Workflow A và B (bản đúng và mutant) thống nhất giao diện: `run_step(step_idx, payload, op_id=None)`, `get_next_step()`, `finalize_resumed_session()`, `replay_effect(op_id=None)`, `save(cut_k, flags)`, `save_all_structural()`, `save_all()`, `restore(snapshot, user_id, device_id)`, `observe()`, và `observe_surface_ui()`.
