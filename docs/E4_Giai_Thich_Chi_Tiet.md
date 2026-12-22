# Giải thích Chi tiết Thực nghiệm E4 (RQ4 — Báo động Giả, Flakiness & Chuẩn hóa Môi trường)

> Tài liệu này giải phẫu toàn bộ **Thực nghiệm E4** (cập nhật theo commit `8563113` — nhánh `hardening-99-ccis`, bao gồm ma trận chính **24 ô**, kiểm tra an toàn **17 mutants (`N0` vs `N3`)**, và lưới **48 ô phân tích tách thành phần chuẩn hóa — Leave-One-Out** bổ sung ở Wave 2).
>
> **Các file mã nguồn & dữ liệu chính của E4:**
> * Script chính: [`exp/e4.py`](../exp/e4.py) · Unit test: [`tests/test_e4.py`](../tests/test_e4.py), [`tests/test_wave2_statistical_provenance.py`](../tests/test_wave2_statistical_provenance.py)
> * Mô hình nhiễu & chuẩn hóa: [`mr/noise.py`](../mr/noise.py), [`mr/normalize.py`](../mr/normalize.py) · Thống kê: [`exp/stats.py`](../exp/stats.py)
> * Đầu ra & Biểu đồ: [`tables/e4.csv`](../tables/e4.csv), [`tables/e4_stats.csv`](../tables/e4_stats.csv), [`tables/e4_safety_check.csv`](../tables/e4_safety_check.csv), [`tables/e4_component_ablation.csv`](../tables/e4_component_ablation.csv), [`tables/e4_component_stats.csv`](../tables/e4_component_stats.csv), [`figs/e4_false_alarms.png`](../figs/e4_false_alarms.png), [`figs/e4_component_ablation.png`](../figs/e4_component_ablation.png)

---

## 1. E4 là gì và trả lời câu hỏi gì? (`RQ4`)

Nếu một công cụ kiểm thử bắt được 100% lỗi (`E2`) nhưng khi chạy trên **code đúng ngoài đời thực** lại suốt ngày kêu "FAIL!" chỉ vì khác dấu thời gian (`timestamp`), khác mã hóa đơn tự tăng (`inv_0001` vs `inv_0002`), khác `session_token` hay thứ tự mảng JSON $\Rightarrow$ lập trình viên sẽ vứt bỏ công cụ đó ngay lập tức vì **báo động giả (*false alarms*)** và **test chập chờn (*flakiness*)**.

Đó là bài toán của **E4** (câu hỏi nghiên cứu **RQ4**):

> **RQ4:** *Tỷ lệ báo động giả và độ chập chờn của `MR` và `B2` dưới các mức nhiễu môi trường `Z0–Z2` là bao nhiêu? Chuẩn hóa môi trường (`N0–N3`) có kéo báo động giả xuống thấp hơn mốc tham chiếu **`10.4%`** của Data Loss Detector (Riganelli et al., ISSTA 2020) mà **không làm che mất lỗi thật** không?*

`E4` trả lời trọn vẹn 3 tầng câu hỏi:
1. **Lưới 24 ô chính (`MR, B2 × Z0..Z2 × N0..N3`):** Đo tỷ lệ báo động giả, khoảng tin cậy **Wilson 95% CI**, và 2 loại **flakiness** trên **bản code đúng**.
2. **Lưới 48 ô tách thành phần chuẩn hóa (Wave 2 — *Component-wise Leave-One-Out*):** Chứng minh **cả 4 bộ lọc** trong `N3` (bỏ timestamp, chuẩn hóa ID/hóa đơn, bỏ token/nonce, sắp xếp danh sách không thứ tự) đều **không dư thừa**.
3. **Kiểm tra an toàn (*Safety Check*, chống đe dọa *Internal Validity*):** Chạy lại `E2` trên nửa tập mutant (`17/34`) ở `N0` vs `N3` để chứng minh `N3` lọc nhiễu nhưng **che lấp `0` lỗi thật** (`masked_by_n3 = 0`).

---

## 2. Hai Trụ cột Kỹ thuật: Bộ Tiêm Nhiễu (`Z0–Z2`) & Bộ Chuẩn hóa 8 Hồ sơ (`N0–N3`, `N3_no_*`)

### 2.1. Mô hình Nhiễu Tất định (`mr/noise.py`)

Hàm `make_noisy_factories(noise_level, seed)` bọc ngoài bản đúng `WorkflowA` và `WorkflowB` (không sửa `sut/`), dùng hoàn toàn `FakeClock` và `random.Random(seed)` để tiêm 4 loại nhiễu thực tế:

| Mức nhiễu | Ý nghĩa | Cơ chế tiêm chi tiết trong [`mr/noise.py`](../mr/noise.py) |
| :---: | :--- | :--- |
| **`Z0`** | Không nhiễu môi trường | Dùng trực tiếp bản đúng `sut/`. *(Lưu ý: bản thân `restore()` vẫn có nhiễu nội tại tự nhiên là cộng +60s vào đồng hồ và sinh lại `session_token` + `nonce` mới).* |
| **`Z1`** | Nhiễu vừa (xác suất) | Bơm nhiễu theo xác suất ở mỗi bước/phục hồi: lệch đồng hồ $\pm 30\text{s}$ (`30%`), dịch bộ đếm ID tự tăng trên store/ledger (`35%`) và draft UI (`22%`), xoay `session_token`/`nonce` (`12%`), xáo trộn thứ tự danh sách không thứ tự (`25%` trên `observe`, `15%` trên UI). |
| **`Z2`** | Nhiễu mạnh (luôn bật) | Bật đồng thời cả 4 nhiễu trên mọi bước/phục hồi: lệch giờ $\pm 5$ phút (`[-300s, +300s]`), dịch bộ đếm ID & số hóa đơn tự sinh, salt 64-bit làm mới `session_token`/`nonce`, và ép hoán vị khác bản gốc (`_shuffle_non_identity`) cho mọi danh sách không thứ tự có $\ge 2$ phần tử (`unordered_tags`, `dependents`, `items`). |

### 2.2. Tám Hồ sơ Chuẩn hóa (`mr/normalize.py`)

`mr/normalize.py` điều khiển chuẩn hóa qua **4 cờ boolean độc lập** `(use_ts, use_ids, use_tokens, use_unordered)`:

| Hồ sơ (`norm_profile`) | Loại | Bỏ `timestamps` | Chuẩn hóa `IDs / invoice` | Bỏ `token / nonce` | Sắp xếp danh sách không thứ tự |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`N0`** | Tích lũy | ✗ | ✗ | ✗ | ✗ |
| **`N1`** | Tích lũy | ✓ | ✗ | ✗ | ✗ |
| **`N2`** | Tích lũy | ✓ | ✓ | ✗ | ✗ |
| **`N3`** *(chuẩn mặc định)* | Tích lũy | ✓ | ✓ | ✓ | ✓ |
| **`N3_no_timestamps`** | Leave-One-Out | **✗** | ✓ | ✓ | ✓ |
| **`N3_no_ids`** | Leave-One-Out | ✓ | **✗** | ✓ | ✓ |
| **`N3_no_tokens`** | Leave-One-Out | ✓ | ✓ | **✗** | ✓ |
| **`N3_no_unordered`** | Leave-One-Out | ✓ | ✓ | ✓ | **✗** |

---

## 3. Hai Định nghĩa Flakiness & Ma trận 24 Ô Chính (`tables/e4.csv`)

Mỗi ô `(Oracle, Noise, Norm)` chạy **`200` lịch `S1` trên bản đúng Workflow A + `200` lịch trên bản đúng Workflow B = `400` lịch/ô** (dùng seed độc lập `base_seed + 4100/4200` không trùng `E1–E3`).

Tại mỗi lịch chạy, `exp/e4.py` đo **2 loại flakiness** (lật kết quả Pass/Fail):
1. **`SameSeed Flaky` (Tính tái lập nội tại):** Chạy lại y hệt lịch đó với **cùng `noise_seed`**. Nếu có lật $\Rightarrow$ code có rò rỉ bất định (bị chặn bằng `AssertionError`). Kết quả: **`0/400` trên tất cả 48 ô**.
2. **`EnvResample Flaky` (Chập chờn do nhiễu môi trường):** Giữ nguyên input và điểm cắt, chỉ đổi `noise_seed + 500_000` (mô phỏng chạy lại cùng 1 test case ở lần build CI khác khi nhiễu mạng/giờ thay đổi). Nếu lần 1 Pass mà lần 2 Fail (hoặc ngược lại) $\Rightarrow$ tính 1 lần `env_resample_flip`.

### Bảng kết quả 24 Ô Chính (`tables/e4.csv`, `figs/e4_false_alarms.png`)

| Oracle | Nhiễu | Chuẩn hóa | FA (A / B / Tổng) | **Tỉ lệ FA** | **Wilson 95% CI** | Dưới `10.4%` | `Mean` Trường nhiễu | `SameSeed` Flaky | `EnvResample` Flaky |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MR`** | `Z0` | `N0 / N1 / N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `3.0 → 2.0 → 2.0` | `0` | `0.00%` |
| **`MR`** | `Z0` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | **`[0.0000, 0.0095]`** | **1** | **`0.0`** | `0` | **`0.00%`** |
| **`MR`** | `Z1` | `N0 / N1 / N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `5.157 → 4.157 → 2.620` | `0` | `0.00%` |
| **`MR`** | `Z1` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | **`[0.0000, 0.0095]`** | **1** | **`0.0`** | `0` | **`0.00%`** |
| **`MR`** | `Z2` | `N0 / N1 / N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `6.685 → 5.685 → 3.185` | `0` | `0.00%` |
| **`MR`** | `Z2` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | **`[0.0000, 0.0095]`** | **1** | **`0.0`** | `0` | **`0.00%`** |
| **`B2`** | `Z0` | `N0..N3` | 0 / 0 / **0** | `0.0000` | `[0.0000, 0.0095]` | 1 | `0.0` | `0` | `0.00%` |
| **`B2`** | `Z1` | `N0` | 111 / 126 / 237 | `0.5925` | `[0.5437, 0.6396]` | 0 | `0.988` | `0` | **`47.75%`** (`191`) |
| **`B2`** | `Z1` | `N1` | 76 / 81 / 157 | `0.3925` | `[0.3459, 0.4412]` | 0 | `0.660` | `0` | `44.00%` (`176`) |
| **`B2`** | `Z1` | `N2` | 41 / 36 / 77 | `0.1925` | `[0.1569, 0.2340]` | 0 | `0.310` | `0` | `29.50%` (`118`) |
| **`B2`** | `Z1` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | **`[0.0000, 0.0095]`** | **1** | **`0.0`** | `0` | **`0.00%`** (`0`) |
| **`B2`** | `Z2` | `N0 / N1 / N2` | 200 / 200 / 400 | `1.0000` | `[0.9905, 1.0000]` | 0 | `4.628 → 3.627 → 2.127` | `0` | `0.00%` |
| **`B2`** | `Z2` | **`N3`** | 0 / 0 / **0** | **`0.0000`** | **`[0.0000, 0.0095]`** | **1** | **`0.0`** | `0` | **`0.00%`** |

### Giải thích 3 hiện tượng cực hay trong bảng trên:
1. **Tại sao `MR` bị `100%` báo động giả ở `N0, N1, N2` ngay cả khi không bơm nhiễu (`Z0`)?**
   * Vì trong hệ thống thực (và bản đúng `WorkflowA/B`), mỗi khi phiên được khôi phục (`restore`), server **luôn cấp `session_token` và `nonce` mới** (và `FakeClock` dịch +60s). `N0`, `N1`, `N2` chưa lọc bỏ `session_token` và `nonce`, nên chỉ cần còn 2 trường đó khác nhau là phép so sánh đã báo Fail (`100%`). Tuy nhiên nhìn cột `Mean` trường nhiễu ở `Z2`, số trường sai lệch giả giảm rõ từng nấc: `6.685 (N0) → 5.685 (N1) → 3.185 (N2) → 0.0 (N3)`.
2. **Tại sao `B2` dưới `Z0` lại `0%` ngay từ `N0`, còn dưới `Z1` lại lộ rõ bậc thang `59.25% → 39.25% → 19.25% → 0.00%`?**
   * Ở `Z0`, `observe_surface_ui()` không chứa `timestamps`/`session_token`/`nonce`, nên `B2` không bị nhiễu nội tại. Khi bơm nhiễu xác suất `Z1`, `_NoisyWorkflowA/B` gắn các trường UI động (`updated_at`, `record_id`/`order_id`/`invoice_no`, `session_token`, `nonce`, thứ tự danh sách) theo xác suất — tạo ra bậc thang giảm cực rõ qua từng tầng `N0 → N1 → N2 → N3`, đồng thời quét sạch tỷ lệ chập chờn `EnvResample Flaky` từ **`47.75%`** xuống **`0.00%`**!
3. **Kiểm định thống kê chính (`tables/e4_stats.csv`):**
   * **`N0` vs `N3`** (two-proportion z-test, Holm): `MR` ở `Z0–Z2` và `B2` ở `Z2` đạt $z = 28.2843, p_{\text{Holm}} < 10^{-8}$; `B2` ở `Z1` đạt $z = 18.3512, p_{\text{Holm}} < 10^{-8}$.
   * **So với mốc tham chiếu `10.4%` của Data Loss Detector (`N3_vs_DLD_10_4_ref`):** Trên cả 6 ô `N3`, tỷ lệ `0.00%` (Wilson 95% CI `[0.0000, 0.0095]`, cận trên `< 1%`) thấp hơn rất sâu so với `10.4%` (**$z = -6.8139, p_{\text{Holm}} < 10^{-8}$**).

---

## 4. Nâng cấp Wave 2: Lưới 48 Ô Phân tích Tách Thành phần Chuẩn hóa (`tables/e4_component_ablation.csv`, `tables/e4_component_stats.csv`)

Một câu hỏi phản biện rất sắc ở Wave 1 là: *"Ở `MR`, vì `N0, N1, N2` đều báo `100%` FA do dính `token/nonce`, làm sao chứng minh được các bộ lọc **timestamps**, **IDs/invoices**, và **sắp xếp danh sách không thứ tự** là thực sự cần thiết chứ không phải chỉ cần mỗi bộ lọc `token/nonce`?"*

Wave 2 giải quyết triệt để câu hỏi này bằng **Leave-One-Out Ablation** (bật đủ 3 bộ lọc còn lại, chỉ tắt đúng **1** bộ lọc khỏi `N3`):

### 4.1. Kết quả Leave-One-Out dưới Nhiễu Mạnh `Z2` (`400` lịch/ô, `figs/e4_component_ablation.png`)

| Hồ sơ (tắt đúng 1 bộ lọc khỏi `N3`) | `MR` tại `Z2`: FA (Wilson 95% CI) | `B2` tại `Z2`: FA (Wilson 95% CI) | Kiểm định vs `N3` (`p_Holm`) | Kết luận |
| :--- | :---: | :---: | :---: | :--- |
| **`N3`** *(đủ 4 bộ lọc)* | **`0.00%`** `[0.0000, 0.0095]` | **`0.00%`** `[0.0000, 0.0095]` | — | Chuẩn sạch |
| **`N3_no_timestamps`** | `100.00%` `[0.9905, 1.0000]` | `100.00%` `[0.9905, 1.0000]` | $z = 28.28, p_{\text{Holm}} < 10^{-8}$ | Bắt buộc phải có |
| **`N3_no_ids`** | `100.00%` `[0.9905, 1.0000]` | `100.00%` `[0.9905, 1.0000]` | $z = 28.28, p_{\text{Holm}} < 10^{-8}$ | Bắt buộc phải có |
| **`N3_no_tokens`** | `100.00%` `[0.9905, 1.0000]` | `100.00%` `[0.9905, 1.0000]` | $z = 28.28, p_{\text{Holm}} < 10^{-8}$ | Bắt buộc phải có |
| **`N3_no_unordered`** | **`97.50%`** `[0.9546, 0.9864]` | **`12.75%`** `[0.0983, 0.1638]` | Exact McNemar $p_{\text{Holm}} < 10^{-8}$ | Bắt buộc phải có *(vượt mốc `10.4%`)* |

* **Giải thích chi tiết `N3_no_unordered` (`97.50%` ở `MR` vs `12.75%` ở `B2`):**
  * Ở `MR`, trường `unordered_tags` (chứa danh sách bước đã hoàn tất) luôn có $\ge 4$ phần tử nên gần như mọi lịch chạy đều bị xáo trộn khi tắt sắp xếp (`390/400 = 97.50%`).
  * Ở `B2`, giao diện bề mặt `observe_surface_ui()` không có `unordered_tags`, mà chỉ có `dependents` (Workflow A) và `items` (Workflow B) — chúng chỉ bị xáo trộn khác bản gốc khi phiên đã đi qua bước điền danh sách đó **và** danh sách có từ `2` phần tử trở lên (`51/400 = 12.75%`, vẫn vượt ngưỡng `10.4%` DLD!).
* **Tác động biên từng nấc trên `B2/Z1` (`tables/e4_component_stats.csv`):** Cả 3 bước nhảy `N0 → N1` ($z=5.66, p_{\text{Holm}}=9\times 10^{-8}$), `N1 → N2` ($z=6.22, p_{\text{Holm}}<10^{-8}$), và `N2 → N3` ($z=9.23, p_{\text{Holm}}<10^{-8}$) đều giảm báo động giả có ý nghĩa thống kê rất cao.

---

## 5. Kiểm tra An toàn — Safety Check (`tables/e4_safety_check.csv`)

> **Câu hỏi phản biện (*Internal Validity*):** *`N3` xóa đi `timestamps`, đổi tên `ID`, bỏ `token`/`nonce`, sắp xếp lại danh sách — liệu nó có "lọc mạnh tay quá" mà vô tình xóa luôn dấu vết của lỗi thật không?*

`exp/e4.py` lấy đúng **một nửa tập mutant hợp lệ** (`valid_mutants[::2]` = **`17/34` mutants**, trải đều cả A & B và cả 8 lớp lỗi) rồi chạy lại cấu hình `MR` ở **`N0`** (không chuẩn hóa) so với **`N3`** (chuẩn hóa đầy đủ):

| Chỉ tiêu (`17` mutants) | Tại `N0` (Không chuẩn hóa) | Tại `N3` (Chuẩn hóa đầy đủ) |
| :--- | :--- | :--- |
| **Số mutant bị diệt** | `17 / 17` (`100%`) | **`17 / 17` (`100%`)** |
| **Số lỗi bị `N3` che lấp (`masked_by_n3`)** | — | **`0`** |
| **Chất lượng tín hiệu lỗi (`mr_violated` & `diff_fields`)** | **100% bị nhiễm giả:** Cả `17/17` mutant (kể cả lỗi `MR3`/`MR4` như `M04_B, M05_B, M06_B, M11_B, M12_B, P05`) đều fail ngay tại `run 1` của `MR1` chỉ vì `nonce;session_token;timestamps`! | **Chính xác 100%:** Gạt sạch nhiễu để bắt đúng quan hệ (`MR3` cho `M04_B/M06_B`, `MR4` cho `M05_B/M11_B/M12_B/P05`) và trả đúng tên trường lỗi thật (`cross_user_restore_allowed`, `ledger_count;ledger_entry_ids;order_id`, `personal_info.email`...). |

**Bài học cốt lõi của Safety Check:** Nếu không có `N3`, việc test ở `N0` tạo ra **ảo giác "giết lỗi cực nhanh ở `run 1`"** — nhưng thực chất đó là **báo động giả** che mờ hoàn toàn nguyên nhân gốc của bug! `N3` vừa không làm rơi bất kỳ lỗi thật nào (`0` masked), vừa là điều kiện bắt buộc để định vị lỗi thật chính xác.

---

## 6. Đối soát `9,804` Dòng `exp=E4` trong `data/runs.csv` & Lệnh Tự Chạy

> *Ghi chú đồng bộ (22/12/2026):* Safety check hiện hành chạy đủ **`34 mutants × 3 mức nhiễu (Z0, Z1, Z2) = 102 tổ hợp`** (`204` dòng `MR_safety`: `102` N0 + `102` N3; `102/102` phát hiện thật, `0/102` masked; xem [`docs/E4_Results_Summary.md`](E4_Results_Summary.md) và [`tables/e4_masking_summary.csv`](../tables/e4_masking_summary.csv)).

* **Lưới chính 24 ô:** $2 \text{ oracles (MR, B2)} \times 3 \text{ mức nhiễu (Z0, Z1, Z2)} \times 4 \text{ mức chuẩn hóa (N0..N3)} \times 400 \text{ lịch/ô} = \mathbf{9,600}$ dòng (`mutant_id = ""`).
* **Safety Check (102 tổ hợp):** $102 \text{ tổ hợp} \times 2 \text{ mức chuẩn hóa (N0, N3)} = \mathbf{204}$ dòng (`config = "MR_safety"`).
* **Tổng cộng `exp=E4`:** $9,600 + 204 = \mathbf{9,804}$ dòng.

**Tổng số bản ghi toàn dự án trong [`data/runs.csv`](../data/runs.csv):**
$$814 \;(\text{E1}) \;+\; 316 \;(\text{E2}) \;+\; 3{,}062 \;(\text{E3}) \;+\; 9{,}804 \;(\text{E4}) \;=\; \mathbf{13{,}996 \text{ dòng dữ liệu}} \;(+ 1 \text{ header} = 13{,}997 \text{ dòng})$$

```bash
make e4          # Chạy toàn bộ E4 (24 ô + 48 ô ablation + 102-combo safety check) -> tables/e4*.csv & figs/e4_*.pdf|.png
make all         # Chạy tái lập tuần tự cả E1 -> E2 -> E3 -> E4 với configs/freeze.yaml
make check       # Xác minh header 17 cột data/runs.csv + freeze_hash SHA-256 + biên dịch kiểm tra
make test        # Chạy toàn bộ bộ kiểm thử pytest
make paper       # Biên dịch bản thảo Springer CCIS 8 trang (paper/paper.pdf) & kiểm tra đồng bộ số liệu
```
