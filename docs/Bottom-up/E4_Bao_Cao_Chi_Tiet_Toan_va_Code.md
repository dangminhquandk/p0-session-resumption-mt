# Báo cáo Kỹ thuật Chi tiết Thực nghiệm E4 (RQ4): Từ Bài toán Báo động Giả & Flakiness trong CI/CD, Mô hình Toán Nhiễu–Chuẩn hóa đến Giải phẫu 100% Mã nguồn (Bottom-Up)

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Bảng thành phần có 24 ô cumulative và 24 ô leave-one-out. Safety có 34 mutant × ba mức nhiễu; mỗi tổ hợp tìm witness đầu tiên rồi kiểm tra golden và hợp đồng độc lập cùng lịch/seed. CSV vẫn xuất Wilson cho 102 tổ hợp và kiểm định với hằng số DLD 0,104. Đây là mô tả cách code tính; suy luận quần thể từ các quan sát lặp theo mutant cần thận trọng. DLD gốc báo tỷ lệ vi phạm giả trung bình theo ứng dụng, khác mẫu số lịch golden của P0.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E4 đánh giá 24 ô chính, 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out) và 102 tổ hợp safety trên đủ 34 mutant × Z0/Z1/Z2. Lỗi N3 được phát lại bằng oracle độc lập tại đúng lịch và seed nhiễu. Log có 9.804 dòng E4 trên tổng 13.996 dòng. N3 vẫn xác nhận 102/102 lỗi và không có báo động giả trên golden.

---

## Mục lục

- [Chương 1. Bài toán Thực tế của E4 (RQ4)](#chương-1-bài-toán-thực-tế-của-e4-rq4)
  - [1.1. Vì sao một bộ kiểm thử bắt được 100% lỗi vẫn bị đội kỹ sư tắt bỏ trong CI/CD?](#11-vì-sao-một-bộ-kiểm-thử-bắt-được-100-lỗi-vẫn-bị-đội-kỹ-sư-tắt-bỏ-trong-cicd)
  - [1.2. Mốc tham chiếu thực nghiệm `10.4%` của Data Loss Detector (DLD)](#12-mốc-tham-chiếu-thực-nghiệm-104-của-data-loss-detector-dld)
  - [1.3. Thế lưỡng nan giữa Lọc Nhiễu Mạnh và Che Lấp Lỗi Thật (Fault Masking)](#13-thế-lưỡng-nan-giữa-lọc-nhiễu-mạnh-và-che-lấp-lỗi-thật-fault-masking)
- [Chương 2. Mô hình Toán học: Nhiễu Z0–Z2, Tám Hồ sơ Chuẩn hóa, Flakiness & Thống kê Tỷ lệ](#chương-2-mô-hình-toán-học-nhiễu-z0z2-tám-hồ-sơ-chuẩn-hóa-flakiness--thống-kê-tỷ-lệ)
  - [2.1. Ba chế độ nhiễu môi trường tất định (`Z0`, `Z1`, `Z2`)](#21-ba-chế-độ-nhiễu-môi-trường-tất-định-z0-z1-z2)
  - [2.2. Toán tử chuẩn hóa 4 cờ $\mathrm{Norm}_p$ và Tám hồ sơ (`N0–N3`, `N3_no_*`)](#22-toán-tử-chuẩn-hóa-4-cờ-mathrmnorm_p-và-tám-hồ-sơ-n0n3-n3_no_)
  - [2.3. Định nghĩa hình thức của Báo động giả và Hai thước đo Flakiness](#23-định-nghĩa-hình-thức-của-báo-động-giả-và-hai-thước-đo-flakiness)
  - [2.4. Khoảng tin cậy điểm Wilson 95%, Kiểm định $z$ Tỷ lệ và Hiệu chỉnh Holm](#24-khoảng-tin-cậy-điểm-wilson-95-kiểm-định-z-tỷ-lệ-và-hiệu-chỉnh-holm)
- [Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code (Kiến trúc Bottom-Up)](#chương-3-chuyển-từ-đời-thực--toán-sang-mô-phỏng-bằng-code-kiến-trúc-bottom-up)
  - [Bảng ánh xạ 1–1 từ Đời thực & Mô hình Toán sang Code Python của E4](#bảng-ánh-xạ-11-từ-đời-thực--mô-hình-toán-sang-code-python-của-e4)
- [Chương 4. Chạy tay 2 Ca Mẫu Sống động (End-to-End Trace)](#chương-4-chạy-tay-2-ca-mẫu-sống-động-end-to-end-trace)
  - [4.1. Ca mẫu 1 — Bản chuẩn Workflow B dưới nhiễu cực đại `Z2` đi qua `N0 → N1 → N2 → N3` và `N3_no_unordered`](#41-ca-mẫu-1--bản-chuẩn-workflow-b-dưới-nhiễu-cực-đại-z2-đi-qua-n0--n1--n2--n3-và-n3_no_unordered)
  - [4.2. Ca mẫu 2 — Mutant `P05` trong Safety Check dưới `N0` vs `N3`: Khi Báo động giả ở `N0` Che mờ Lỗi Trừ tiền Đúp Thật](#42-ca-mẫu-2--mutant-p05-trong-safety-check-dưới-n0-vs-n3-khi-báo-động-giả-ở-n0-che-mờ-lỗi-trừ-tiền-đúp-thật)
- [Chương 5. Giải phẫu 100% Mã nguồn 5 File Cốt lõi của E4 (Thiết kế Bottom-Up)](#chương-5-giải-phẫu-100-mã-nguồn-5-file-cốt-lõi-của-e4-thiết-kế-bottom-up)
  - [5.1. Tầng 1 (Đáy) — Bộ Chuẩn hóa 8 Hồ sơ & Bộ Tiêm Nhiễu Tất định Z0–Z2 (`mr/`)](#51-tầng-1-đáy--bộ-chuẩn-hóa-8-hồ-sơ--bộ-tiêm-nhiễu-tất-định-z0z2-mr)
  - [5.2. Tầng 2 — Đồ thị Lưới Báo động Giả & Leave-One-Out Ablation (`exp/plots.py`)](#52-tầng-2--đồ-thị-lưới-báo-động-giả--leave-one-out-ablation-expplotspy)
  - [5.3. Tầng 3 (Đỉnh) — Nhạc trưởng Thực nghiệm E4 (`exp/e4.py`)](#53-tầng-3-đỉnh--nhạc-trưởng-thực-nghiệm-e4-expe4py)
- [Kết quả E4, chuẩn hóa và xác nhận lỗi độc lập](#kết-quả-e4-chuẩn-hóa-và-xác-nhận-lỗi-độc-lập)
  - [Schema và đầu ra](#schema-và-đầu-ra)
  - [Báo động giả trên bản đúng](#báo-động-giả-trên-bản-đúng)
  - [Ablation theo thành phần](#ablation-theo-thành-phần)
  - [Safety trên đủ 102 tổ hợp](#safety-trên-đủ-102-tổ-hợp)
  - [Phạm vi diễn giải](#phạm-vi-diễn-giải)

## Chương 1. Bài toán Thực tế của E4 (RQ4)

### 1.1. Vì sao một bộ kiểm thử bắt được 100% lỗi vẫn bị đội kỹ sư tắt bỏ trong CI/CD?

Ở ba chặng thực nghiệm trước của dự án P0, khung kiểm thử biến hình dựa trên trạng thái biên $B_k = (I_k, D_k, P_k, R_k)$ đã chứng minh sức mạnh phát hiện lỗi trên cả hai quy trình số (Workflow A nộp hồ sơ hành chính 5 bước và Workflow B đặt hàng–thanh toán TPC-C 4 bước):
- **E1 (`RQ1`)**: Xác lập $B_k$ đủ để khôi phục phiên với kích thước gọn bằng `38.63%–39.71%` trạng thái cấu trúc (`28.01%–30.18%` `save-all`).
- **E2 (`RQ2`)**: Bộ 5 quan hệ biến hình `MR1–MR5` tiêu diệt **`100.00%` (`34/34`)** mutant hợp lệ, vượt xa kiểm thử đầu-cuối không ngắt `B1` (`0.00%`), kiểm thử giao diện kiểu DLD `B2` (`73.12%`) và kiểm thử đơn quan hệ `B4` (`52.94%`).
- **E3 (`RQ3`)**: Chiến lược chọn điểm cắt phân tầng `S1` chạm ngưỡng bão hòa `100.00%` chỉ sau **`25` lượt chạy** trên mọi hạt giống.

Tuy nhiên, trong vận hành phần mềm công nghiệp, **độ nhạy bắt lỗi (*sensitivity / recall*) mới chỉ là nửa đầu của bài toán**. Nửa còn lại — quyết định việc bộ kiểm thử có sống sót qua vài tuần tích hợp liên tục (*CI/CD pipeline*) hay bị kỹ sư thêm cờ `@skip` — nằm ở **độ đặc hiệu (*specificity*) và tính ổn định (*stability*)**. Hai bệnh lý làm sụp đổ niềm tin của lập trình viên vào kiểm thử tự động là:

1. **Báo động giả (*False Alarms / Spurious Failures*):** Bộ kiểm thử báo đỏ (`FAIL`) ngay trên **bản phần mềm hoàn toàn đúng (*Golden SUT*)** chỉ vì sự khác biệt lành tính của môi trường giữa lượt chạy liền mạch $W(x)$ và lượt chạy gián đoạn–khôi phục $\mathrm{Resume}_k(x)$. Ngoài đời thực, khi một phiên giao dịch tạm dừng rồi mở lại trên tab mới hoặc thiết bị mới, bốn biến động phi nghiệp vụ *bắt buộc* xuất hiện:
   - **Lệch và trôi đồng hồ hệ thống:** Các mốc `timestamps`, `created_at`, `updated_at` lệch nhau vài chục giây đến vài phút (thậm chí nhảy lùi do đồng bộ NTP giữa các container/microservice), kèm theo nhật ký sự kiện của phiên mới ngắn hơn phiên liền mạch.
   - **Dịch bộ đếm định danh & số hóa đơn tự tăng:** Giữa hai lần chạy hoặc khi có giao dịch đồng thời xen vào database, bộ đếm `AUTO_INCREMENT` / sequence nhảy từ `ord_0001` lên `ord_2797`, `led_0001` lên `led_2797`, `inv_0001` lên `inv_2797`.
   - **Xoay vòng khóa xác thực tạm thời:** Tầng bảo mật bắt buộc cấp phát lại `session_token` và `nonce` mới sau mỗi lần `restore` để chống tấn công cố định phiên (*session fixation*) và phát lại trái phép.
   - **Hoán vị thứ tự phần tử trong các tập không có thứ tự:** Các câu truy vấn SQL không gắn `ORDER BY`, worker ghi bất đồng bộ hoặc bộ tuần tự hóa tập hợp trả về danh sách người phụ thuộc (`dependents`), giỏ hàng (`items`) hoặc nhãn bước hoàn thành (`unordered_tags`) theo thứ tự hoán vị khác nhau dù tập phần tử giống hệt nhau.
2. **Độ chập chờn kiểm thử (*Test Flakiness*):** Cùng một mã nguồn, cùng một kịch bản đầu vào và điểm cắt, nhưng lần build CI buổi sáng báo `PASS` còn lần build CI buổi chiều báo `FAIL` do nhiễu thời gian, mạng và thứ tự ghi thay đổi ngẫu nhiên giữa hai môi trường container. Khi tỷ lệ chập chờn cao, kỹ sư hình thành phản xạ *"bấm Re-run cho đến khi xanh"* hoặc phớt lờ cảnh báo, vô tình để lọt lỗi trừ tiền đúp hay mất dữ liệu thật lên môi trường sản xuất.

### 1.2. Mốc tham chiếu thực nghiệm `10.4%` của Data Loss Detector (DLD)

Trong công trình kiểm thử gián đoạn tiêu biểu trên ứng dụng Android, **Data Loss Detector (DLD)** của Riganelli và cộng sự (*ISSTA 2020*) bơm các sự kiện ngắt trung tính vòng đời Activity (như xoay màn hình) và đối chiếu trực tiếp trạng thái cây giao diện trước–sau gián đoạn. Vì so khớp bề mặt hiển thị mà thiếu tầng chuẩn hóa ngữ nghĩa sâu, DLD ghi nhận tỷ lệ báo cáo sai lệch giả trung bình **`10.4%`** (*mean spurious reports*) do các phần tử UI động, đồng hồ cập nhật và trạng thái hiển thị nhất thời.

Trong cấu hình đóng băng [`../configs/freeze.yaml`](../../configs/freeze.yaml), ngưỡng `dld_false_alarm_reference = 0.104` (**`10.4%`**) được khóa cứng làm **mốc chuẩn thực nghiệm bên ngoài (*external benchmark*)**: một bộ oracle biến hình muốn triển khai thực tế vào CI/CD phải kéo tỷ lệ báo động giả trên bản chuẩn xuống thấp hơn đáng kể có ý nghĩa thống kê so với ngưỡng `10.4%` này, ngay cả dưới nhiễu môi trường khắc nghiệt nhất.

### 1.3. Thế lưỡng nan giữa Lọc Nhiễu Mạnh và Che Lấp Lỗi Thật (Fault Masking)

Nếu chỉ muốn đạt `0%` báo động giả, một cách làm ngây thơ là xóa sạch mọi trường có khả năng biến động khỏi hàm quan sát `Obs` (ví dụ xóa luôn `order_id`, `record_id`, `ledger_entry_ids`, `items`, `dependents`). Nhưng đó là cái bẫy chí mạng gọi là **che lấp lỗi thật (*silent fault masking*)**:

| Nếu thiết kế bộ lọc sai lầm... | Báo động giả trên bản chuẩn | Thảm họa che lấp lỗi thật trên bản lỗi (Mutant) |
| :--- | :---: | :--- |
| **Lọc quá yếu** *(chỉ bỏ `timestamps`, giữ nguyên ID thô và `session_token`/`nonce`)* | **Tràn ngập (`19.25%` – `100.00%`)** $\Rightarrow$ tê liệt CI/CD, cảnh báo giả ở lượt 1 chặn mất vòng lặp trước khi kịp chạy tới lượt kiểm tra lỗi thật. | Không che lấp theo nghĩa bỏ sót cờ `killed=1`, nhưng **làm hỏng chẩn đoán**: gán nhầm lỗi `MR4`/`MR3` thành `MR1` trên các trường rác `nonce;session_token;timestamps`. |
| **Lọc quá thô bạo** *(xóa trắng `order_id`, `ledger_entry_ids`, hoặc xóa luôn `items`)* | Giảm về `0%` giả tạo | **Mù hoàn toàn trước lỗi nghiêm trọng**: không phân biệt được phiên mất đơn hàng (`order_id = ""`) với phiên có đơn (`"ord_0001"`), hoặc bỏ sót lỗi ghi đúp 2 bút toán sổ cái `["led_0001", "led_0002"]`! |
| **Chuẩn hóa bảo toàn cấu trúc `N3`** *(lọc `ts`/`token`, đánh chỉ mục cục bộ `_IdCanonicalizer`, sắp chuẩn tập không thứ tự)* | **`0.00%` (`0/400`)** dưới mọi mức nhiễu `Z0–Z2` | **`0` lỗi bị che lấp (`34 mutant × ba mức nhiễu bị bắt đúng MR, đúng trường nghiệp vụ lỗi)**. |

Vì thế, **Thực nghiệm E4** trả lời câu hỏi nghiên cứu **RQ4** với 4 nhánh kiểm chứng khép kín:

> **RQ4:** *Dưới các chế độ nhiễu môi trường tất định tăng dần từ `Z0` đến `Z2`, tỷ lệ báo động giả và độ chập chờn (`SameSeed` và `EnvResample`) của bộ quan hệ biến hình `MR` (`MR1–MR5`) và baseline bề mặt kiểu DLD (`B2`) trên bản chuẩn là bao nhiêu? Hệ thống chuẩn hóa phân cấp `N0–N3` có kéo tỷ lệ báo động giả xuống thấp hơn có ý nghĩa thống kê so với ngưỡng tham chiếu **`10.4%`** của DLD không? Cả 4 thành phần lọc trong `N3` có thực sự cần thiết (không dư thừa qua phân tích Leave-One-Out `N3_no_*`) không? Và `N3` có vô tình che lấp bất kỳ lỗi nghiệp vụ thật nào trên tập mutant không?*

> [!NOTE]
> **Cấu trúc hai pha của E4 cần nắm rõ trước khi đọc code:**
> 1. **Pha Báo động giả & Flakiness (48 ô = 24 ô tích lũy + 24 ô Leave-One-Out):** Chạy hoàn toàn trên **bản code chuẩn (Golden Workflow A & B, `mutant_id = ""`)** với `400` lịch/ô (`200` A + `200` B). Vì SUT hoàn toàn đúng, mọi kết quả `killed == 1` tại đây đều là **báo động giả (`False Alarm`)**.
Safety dùng toàn bộ 34 mutant ở Z0/Z1/Z2 và xác nhận witness bằng oracle đặc tả độc lập, thay vì lấy một nửa tập mutant.

---

## Chương 2. Mô hình Toán học: Nhiễu Z0–Z2, Tám Hồ sơ Chuẩn hóa, Flakiness & Thống kê Tỷ lệ

### 2.1. Ba chế độ nhiễu môi trường tất định (`Z0`, `Z1`, `Z2`)

Gọi $\xi \in \mathbb{N}$ là hạt giống nhiễu môi trường cấp cho bộ sinh số giả ngẫu nhiên cục bộ $\mathrm{RNG}(\xi)$ (`random.Random(seed)`) cùng đồng hồ giả lập `FakeClock`. Mô hình tiêm nhiễu $\mathcal{E}_Z(\xi)$ với $Z \in \{Z_0, Z_1, Z_2\}$ tác động lên các biến trạng thái phi nghiệp vụ của quỹ đạo thực thi mà **không bao giờ thay đổi logic nghiệp vụ hay trạng thái tài chính/hồ sơ cốt lõi**:

1. **$Z_0$ (Môi trường cơ sở — Zero Extrinsic Noise):** Không tiêm nhiễu ngoại sinh. Chỉ tồn tại biến động nội tại tất yếu của vòng đời khôi phục phiên trong SUT gốc: đồng hồ `FakeClock` tiến `+1.0s` mỗi bước và `+60.0s` mỗi lần `restore`, cặp `(session_token, nonce)` được làm mới khi `restore`, và nhật ký `_event_log` của phiên mới chỉ chứa các bước thực thi sau điểm cắt.
2. **$Z_1$ (Nhiễu vừa xác suất — Moderate Stochastic Jitter):** Mô phỏng môi trường CI/CD thực tế nơi độ trễ mạng, lệch đồng hồ NTP và giao dịch xen kẽ xảy ra ngẫu nhiên theo từng xác suất độc lập:
   - Lệch đồng hồ `apply_skew` với $\Delta t \sim \mathcal{U}(-30\text{s}, +30\text{s})$ tại `run_step` (xác suất `0.30`) và tại `restore` (xác suất `0.30`, đồng thời cập nhật dấu thời gian giao diện `_ui_ts`).
   - Nhảy bộ đếm khóa DB $\Delta_{\text{seq}} \sim \mathcal{U}\{5, \dots, 5000\}$ khi khởi tạo kho bền vững (xác suất `0.35`); đổi mã bản ghi / đơn hàng / hóa đơn nháp trên bề mặt UI tại `restore` (xác suất `0.22`).
   - Muối hóa lại `session_token` (24 ký tự hex SHA-256) và `nonce` (16 ký tự hex SHA-256) bằng salt 64-bit tại `restore` và đẩy lên bề mặt UI (xác suất `0.12`).
   - Hoán vị phi đồng nhất (`_shuffle_non_identity`) các danh sách không thứ tự khi đọc `observe` (xác suất `0.25`) và khi đọc `observe_surface_ui` (xác suất `0.15`).
3. **$Z_2$ (Nhiễu mạnh cưỡng bức — Strong Adversarial Noise):** Tổ hợp xấu nhất bật với xác suất **`1.00` (`100%`)** ở mọi điểm móc:
   - Mọi bước `run_step` và mọi lần `restore` đều bị lệch đồng hồ $\Delta t \sim \mathcal{U}(-300\text{s}, +300\text{s})$ ($\pm 5$ phút, cho phép nhảy lùi thời gian) cộng thêm độ trễ tiến $\delta \sim \mathcal{U}(0.10\text{s}, 2.00\text{s})$ (hoặc `2.50s` khi `restore`).
   - `100%` kho bền vững bị cộng độ lệch sequence $\Delta_{\text{seq}} \sim \mathcal{U}\{5, \dots, 5000\}$; `100%` phiên khởi tạo và khôi phục đều sinh mã UI ngẫu nhiên trong $\{1000, \dots, 99999\}$.
   - `100%` lần khởi tạo, bước chạy và khôi phục đều băm lại `session_token` và `nonce` bằng salt 64-bit mới.
   - `100%` lần gọi `observe` và `observe_surface_ui` đều cưỡng bức hoán vị $\pi(L) \neq L$ với mọi danh sách không thứ tự có độ dài $|L| \ge 2$.

### 2.2. Toán tử chuẩn hóa 4 cờ $\mathrm{Norm}_p$ và Tám hồ sơ (`N0–N3`, `N3_no_*`)

Mỗi hồ sơ chuẩn hóa $p \in \mathcal{P}$ (`|\mathcal{P}| = 8`) được biểu diễn bởi bộ bốn cờ nhị phân:

$$
F(p) = \big(f_{\text{ts}},\; f_{\text{id}},\; f_{\text{tok}},\; f_{\text{ord}}\big) \in \{0, 1\}^4
$$

Tác động của bốn phép biến đổi thành phần lên cây quan sát JSON $O$ như sau:
- **Phép chiếu xóa dấu thời gian ($f_{\text{ts}} = 1$):** Xóa mọi cặp khóa–giá trị có khóa $k \in \{\texttt{timestamps}, \texttt{created\_at}, \texttt{updated\_at}, \texttt{submitted\_at}\}$.
- **Phép chuẩn hóa định danh cục bộ bảo toàn bội số ($f_{\text{id}} = 1$):** Khởi tạo hai ánh xạ đơn ánh cục bộ $\phi_{\text{id}}, \phi_{\text{inv}}$ rỗng tại gốc của *từng* quan sát $O$. Khi duyệt cây theo thứ tự từ điển của khóa (`sorted(keys)`), với mọi trường định danh $k \in \{\texttt{record\_id}, \texttt{submission\_ids}, \texttt{order\_id}, \texttt{ledger\_entry\_ids}\}$ hoặc hóa đơn $k \in \{\texttt{invoice\_no}\}$:

$$
\phi_{\text{id}}(v) = \begin{cases} v & \text{nếu } v \in \{\texttt{None}, \texttt{""}\} \\ \texttt{"id\_"} \Vert m & \text{với } m \text{ là chỉ số xuất hiện phân biệt đầu tiên của } v \text{ trong } O \end{cases}
$$

  (và tương tự $\texttt{"inv\_"} \Vert m$ cho $\phi_{\text{inv}}$). Tính chất đại số quyết định của $\phi_{\text{id}}$ là **bất biến dưới phép dịch tịnh tiến toàn cục** ($\phi_{\text{id}}(\texttt{"ord\_1536"}) = \phi_{\text{id}}(\texttt{"ord\_2797"})$ khi cùng đứng ở vị trí tương ứng), nhưng **bảo toàn nghiêm ngặt tính rỗng và số lượng phần tử phân biệt** ($|\{\texttt{"led\_1"}, \texttt{"led\_2"}\}| = 2 \neq 1$).
- **Phép chiếu xóa khóa phiên nhất thời ($f_{\text{tok}} = 1$):** Xóa mọi khóa $k \in \{\texttt{session\_token}, \texttt{nonce}\}$.
- **Phép sắp xếp chuẩn hóa tập không thứ tự ($f_{\text{ord}} = 1$):** Với mọi danh sách $L$ gắn với khóa $k \in \{\texttt{unordered\_tags}, \texttt{dependents}, \texttt{items}\}$, thay $L$ bằng hoán vị đã sắp xếp tăng dần theo chuỗi JSON tối giản khóa-sắp-xếp $\kappa(e) = \mathrm{ CanonicalJSON}(e)$.

Tám hồ sơ chuẩn hóa trong `NORM_PROFILE_FLAGS` gồm:
- **Họ tích lũy 4 bậc (*Cumulative*):**
  - $N_0 = (0, 0, 0, 0)$ (so sánh thô nguyên bản);
  - $N_1 = (1, 0, 0, 0)$ (chỉ lọc dấu thời gian);
  - $N_2 = (1, 1, 0, 0)$ (lọc thời gian + chuẩn hóa ID/hóa đơn);
  - $N_3 = (1, 1, 1, 1)$ (chuẩn hóa đầy đủ 4 thành phần — cấu hình mặc định của P0).
- **Họ tách bỏ một thành phần (*Leave-One-Out Ablation*):**
  - $\texttt{N3\_no\_timestamps} = (0, 1, 1, 1)$;
  - $\texttt{N3\_no\_ids} = (1, 0, 1, 1)$;
  - $\texttt{N3\_no\_tokens} = (1, 1, 0, 1)$;
  - $\texttt{N3\_no\_unordered} = (1, 1, 1, 0)$.

Do các phép lọc chỉ thu hẹp không gian sai lệch giả trên bản chuẩn, với cùng một tập lịch và cùng hạt giống nhiễu trên SUT chuẩn, số báo động giả $\mathrm{FA}(O_{\text{oracle}}, Z, N)$ thỏa mãn **tính đơn điệu hai chiều**:

$$
\mathrm{FA}(O, Z, N_0) \ge \mathrm{FA}(O, Z, N_1) \ge \mathrm{FA}(O, Z, N_2) \ge \mathrm{FA}(O, Z, N_3), \qquad \mathrm{FA}(O, Z_0, N) \le \mathrm{FA}(O, Z_1, N) \le \mathrm{FA}(O, Z_2, N)
$$

### 2.3. Định nghĩa hình thức của Báo động giả và Hai thước đo Flakiness

Xét một ô thực nghiệm $(O, Z, p)$ gồm $n = 400$ lịch kiểm thử $s_1, \dots, s_n$ ($200$ lịch Workflow A + $200$ lịch Workflow B) thực thi trên **bản cài đặt chuẩn (*Golden SUT*)**. Với lịch $s_i$, hạt giống nhiễu chính được ấn định tất định bởi:

$$
\xi_i = \mathit{base\_seed} + 900{,}000 + 1000 \cdot \mathbb{I}[\text{wf}(s_i) = B] + 17 \cdot \mathrm{idx}(s_i)
$$

Gọi $Y_{O, p}(s_i, \xi) \in \{0, 1\}$ là kết quả nhị phân (`killed`) của oracle $O \in \{\mathrm{MR}, \mathrm{B2}\}$ dưới chuẩn hóa $p$ và hạt giống nhiễu $\xi$:

1. **Tỷ lệ báo động giả (*False-Alarm Rate*):**

$$
\widehat{\mathrm{FAR}}(O, Z, p) = \frac{1}{n} \sum_{i=1}^{n} Y_{O, p}^{(1)}(s_i, \xi_i) = \frac{k}{n}
$$

2. **Độ chập chờn cùng hạt giống (`SameSeed Flakiness` — Kiểm chứng tính tất định):** Chạy lại lần thứ hai trên *cùng* $(s_i, \xi_i)$:

$$
\widehat{\mathrm{Flaky}}_{\text{same}}(O, Z, p) = \frac{1}{n} \sum_{i=1}^{n} \mathbb{I}\!\left[Y_{O, p}^{(1)}(s_i, \xi_i) \neq Y_{O, p}^{(2)}(s_i, \xi_i)\right]
$$

   Nếu kiến trúc mô phỏng hoàn toàn không rò rỉ trạng thái bất định ngoài luồng, $\widehat{\mathrm{Flaky}}_{\text{same}}$ bắt buộc bằng **`0`** trên toàn bộ 48 ô.
3. **Độ chập chờn lấy lại mẫu môi trường (`EnvResample Flakiness` — Mô phỏng hai lần build CI):** Giữ nguyên kịch bản $(s_i)$ nhưng đổi hạt giống nhiễu môi trường sang $\xi'_i = \xi_i + 500{,}000$:

$$
\widehat{\mathrm{Flaky}}_{\text{env}}(O, Z, p) = \frac{1}{n} \sum_{i=1}^{n} \mathbb{I}\!\left[Y_{O, p}(s_i, \xi_i) \neq Y_{O, p}(s_i, \xi_i + 500{,}000)\right]
$$

### 2.4. Khoảng tin cậy điểm Wilson 95%, Kiểm định $z$ Tỷ lệ và Hiệu chỉnh Holm

1. **Khoảng tin cậy điểm Wilson 95% (`wilson_ci`):**
   Khoảng xấp xỉ chuẩn Wald $\hat{p} \pm z\sqrt{\hat{p}(1-\hat{p})/n}$ sụp đổ về độ rộng $0$ vô lý tại hai biên $\hat{p} = 0$ và $\hat{p} = 1$. E4 sử dụng nghiệm chính xác của bất phương trình điểm Wilson với $z = \Phi^{-1}(0.975) \approx 1.959964$:

$$
\mathrm{CI}_{\text{Wilson}}(k, n; 0.95) = \frac{\hat{p} + \frac{z^2}{2n} \;\pm\; z \sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}
$$

   - Khi $k = 0, n = 400$ ($\hat{p} = 0.0000$): cận dưới bằng `0.0000`, cận trên bằng $\frac{z^2/400}{1 + z^2/400} = \frac{3.841459/400}{1.009604} \approx \mathbf{0.0095}$ $\Rightarrow$ **`[0.0000, 0.0095]`** (cận trên `0.95%` vẫn thấp hơn hơn 10 lần so với mốc `10.4%` của DLD!).
   - Khi $k = 400, n = 400$ ($\hat{p} = 1.0000$): đối xứng cho **`[0.9905, 1.0000]`**.

2. **Kiểm định $z$ hai tỷ lệ gộp (`two_proportion_z_test`):**
   So sánh hai tỷ lệ độc lập $\hat{p}_1 = k_1/n_1$ và $\hat{p}_2 = k_2/n_2$ dưới giả thuyết không $H_0: p_1 = p_2$ với ước lượng phương sai gộp $\hat{p}_{\text{pool}} = \frac{k_1 + k_2}{n_1 + n_2}$:

$$
z = \frac{\hat{p}_1 - \hat{p}_2}{\sqrt{\hat{p}_{\text{pool}}(1 - \hat{p}_{\text{pool}})\left(\frac{1}{n_1} + \frac{1}{n_2}\right)}}
$$

   - Đối thuyết một phía $H_1: p_1 > p_2$ (`alternative="greater"`): $p\text{-value} = 1 - \Phi(z)$ (dùng cho họ `N0_vs_N3`, `stepwise_marginal` và `leave_one_out_necessity`). Khi $k_1 = 400/400$ và $k_2 = 0/400$, $\hat{p}_{\text{pool}} = 0.5 \Rightarrow z = \frac{1.0}{\sqrt{0.25 \times 2 / 400}} = \sqrt{800} = 20\sqrt{2} \approx \mathbf{28.2843}$ ($p < 10^{-8}$).
   - Đối thuyết hai phía $H_1: p_1 \neq p_2$ (`alternative="two-sided"`): $p\text{-value} = 2(1 - \Phi(|z|))$ (dùng cho họ `MR_vs_B2_same_cell`).

3. **Kiểm định $z$ điểm một mẫu đối chiếu mốc tham chiếu DLD `0.104` (`_one_proportion_less_z_test`):**
   Kiểm định $H_0: p \ge p_0$ đối đầu $H_1: p < p_0$ với $p_0 = 0.104$ và $n = 400$:

$$
z = \frac{\hat{p} - p_0}{\sqrt{\frac{p_0(1 - p_0)}{n}}}, \qquad p\text{-value} = \Phi(z)
$$

   Tại mọi ô `N3` ($\hat{p} = 0/400 = 0$), $\mathrm{SE}_0 = \sqrt{\frac{0.104 \times 0.896}{400}} \approx 0.01526303 \Rightarrow z = \frac{-0.104}{0.01526303} \approx \mathbf{-6.8139}$, $p = 4.75 \times 10^{-12} < 10^{-8}$.

4. **Hiệu chỉnh bội bậc thang Holm–Bonferroni (`holm_step_down`):**
   Với một họ gồm $m$ phép kiểm định có các giá trị $p$ sắp tăng dần $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$, giá trị $p$ hiệu chỉnh ở thứ hạng $r \in \{1, \dots, m\}$ là $\tilde{p}_{(r)} = \min\!\big(1,\; \max_{j \le r} (m - j + 1) p_{(j)}\big)$, kiểm soát chặt FWER ở mức $\alpha = 0.05$.

---

## Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code (Kiến trúc Bottom-Up)

Làm thế nào để bơm đủ bốn loại nhiễu môi trường thực tế (`timestamps`, `sequence IDs / invoices`, `session_token / nonce`, `unordered lists`) vào cả hai quy trình số mà **tuyệt đối không chạm vào một dòng code nào trong thư mục `sut/`** và vẫn tái lập chính xác 100% đến từng chữ số thập phân trên mọi máy tính?

Câu trả lời nằm ở **kiến trúc 3 tầng Bottom-Up** của E4: tầng đáy xây dựng bộ lọc chuẩn hóa 8 hồ sơ cùng lớp bọc kế thừa tiêm nhiễu tất định; tầng giữa chuyển hóa bảng thống kê cùng khoảng tin cậy Wilson thành biểu đồ xuất bản; và tầng đỉnh điều phối lưới 48 ô, 3 lượt chạy flakiness mỗi lịch và bài kiểm tra an toàn 34 mutant × ba mức nhiễu:

```mermaid
flowchart TD
A["Golden A/B"] --> B["24 ô chính và 48 ablation"]
C["34 mutant x Z0/Z1/Z2"] --> D["102 tổ hợp N0/N3"]
D --> E["Golden cùng lịch và replay SPEC độc lập"]
B --> F["9804 dòng E4"]
E --> F
F --> G["FAR, masking và metadata witness"]
```

### Bảng ánh xạ 1–1 từ Đời thực & Mô hình Toán sang Code Python của E4

| Hiện tượng đời thực / Khái niệm toán | Ký hiệu toán | Cách mô phỏng tất định trong code E4 | File & Vị trí chịu trách nhiệm |
| :--- | :---: | :--- | :--- |
| Lệch đồng hồ NTP giữa các container (có thể nhảy lùi) | $\Delta t \sim \mathcal{U}(\pm 30\text{s} / \pm 300\text{s})$ | Gọi `self.clock.apply_skew(rng.uniform(...))` trước `super.run_step` và sau `super.restore` | [`../mr/noise.py`](../../mr/noise.py) (``, ``, ``, ``) |
| Giao dịch của người dùng khác làm nhảy `AUTO_INCREMENT` DB | $\Delta_{\text{seq}} \sim \mathcal{U}\{5..5000\}$ | `backend_factory` cộng `off = rng.randint(5, 5000)` vào `backend._seq` (A) hoặc `_order_seq, _entry_seq` (B) | [`../mr/noise.py`](../../mr/noise.py)  |
| Server xoay muối `session_token` & `nonce` chống chiếm phiên | Salt 64-bit SHA-256 | `_inject_token_salt` rút `rng.getrandbits(64)` băm lại `session_token[:24]` và `nonce[:16]` | [`../mr/noise.py`](../../mr/noise.py) (``, ``) |
| SQL thiếu `ORDER BY` trả về giỏ hàng / người phụ thuộc xáo trộn | Hoán vị $\pi(L) \neq L$ | `_shuffle_non_identity(items_list, rng)`: xáo trộn bản sao sâu, nếu trùng bản gốc thì dịch vòng `perm[1:] + perm[:1]` | [`../mr/noise.py`](../../mr/noise.py) (``, ``, ``) |
| Chuẩn hóa ID mà không che lấp lỗi mất đơn hay nhân đôi đơn | Ánh xạ đơn ánh cục bộ $\phi_{\text{id}}$ | `_IdCanonicalizer`: giữ nguyên `None`/`""`, gán `"id_0"`, `"id_1"` mới tinh trong phạm vi từng `Obs` | [`../mr/normalize.py`](../../mr/normalize.py)  |
| Bật/tắt độc lập 4 thành phần chuẩn hóa (`N0..N3`, `N3_no_*`) | $F(p) \in \{0,1\}^4$ | Bảng `NORM_PROFILE_FLAGS` điều khiển `_normalize_value` | [`../mr/normalize.py`](../../mr/normalize.py) (``, ``) |
| Chẩn đoán nhóm nguồn nhiễu nào vừa gây báo động giả | Phân hoạch trường lệch | `classify_spurious_diff_components(diffs)` ánh xạ về 4 nhãn `timestamps`, `ids_invoices`, `tokens_nonces`, `unordered_lists` | [`../mr/normalize.py`](../../mr/normalize.py)  |
| Kiểm tra chập chờn nội tại vs. chập chờn giữa 2 lần build CI | $\mathrm{Flaky}_{\text{same}}, \mathrm{Flaky}_{\text{env}}$ | Mỗi lịch chạy 3 lần trong `_evaluate_norm_cell`: `noise_seed`, lặp lại `noise_seed`, và `noise_seed + 500_000` | [`../exp/e4.py`](../../exp/e4.py)  |
| Safety và witness độc lập | 34 mutant × Z0/Z1/Z2 = 102 tổ hợp | Phát lại oracle SPEC tại đúng lịch và seed |

---

## Chương 4. Chạy tay 2 Ca Mẫu Sống động (End-to-End Trace)

Toàn bộ con số, chuỗi hash và mã định danh trong hai ca mẫu dưới đây được trích xuất **nguyên bản 100%** từ lần chạy cấu hình đóng băng [`../configs/freeze.yaml`](../../configs/freeze.yaml) (`base_seed = 20261207`).

### 4.1. Ca mẫu 1 — Bản chuẩn Workflow B dưới nhiễu cực đại `Z2` đi qua `N0 → N1 → N2 → N3` và `N3_no_unordered`

Xét lịch kiểm thử thứ `16` của quy trình đặt hàng **Workflow B** trong ô `MR × Z2`:
- **Định danh lịch:** `schedule_id = "s1_B_mr1_s0_r016_in1"` (quan hệ `MR1`, cắt đơn tại `cut_k = 2` thuộc lớp `pre-effect` ngay trước bước thanh toán `payment`).
- **Hạt giống nhiễu:** `noise_seed = 20261207 + 900_000 + 1000 + 16 * 17 = 21162479`.
- **Đầu vào nghiệp vụ (`in1`):** Người dùng `user_b_1_9291`, khách hàng `cust_1_6942` tại kho `wh_2`, đặt mua **3 dòng hàng**:
  - `item_1_0_876`: số lượng `4` $\times$ đơn giá `78.0` = `312.0`
  - `item_1_1_459`: số lượng `1` $\times$ đơn giá `161.0` = `161.0`
  - `item_1_4_797`: số lượng `1` $\times$ đơn giá `61.0` = `61.0`
  - Tổng tiền đơn hàng: `total_amount = 534.0`.

1. **Thực thi trên Bản chuẩn (*Golden Workflow B*):**
   - **Quỹ đạo liền mạch $W(x)$ (`obs_w`)**: `backend_factory` rút độ lệch sequence ngẫu nhiên thứ nhất $\Rightarrow$ ghi bút toán `led_1536`, đơn hàng `ord_1536`, hóa đơn `inv_1536`. Đồng hồ nhảy 4 mốc giờ hỗn loạn quanh `12:30–12:34Z` do `apply_skew(±300s)` ở từng bước; `_shuffle_non_identity` xáo trộn 3 dòng hàng và 4 nhãn `unordered_tags`.
   - **Quỹ đạo ngắt–khôi phục $\mathrm{Resume}_2(x)$ (`obs_post`)**: Chạy bước `1 → 2`, gọi `save(2)`, hủy phiên, `restore` sang phiên mới rồi chạy tiếp bước `3 → 4`. `backend_factory` rút độ lệch sequence thứ hai $\Rightarrow$ ghi bút toán `led_2797`, đơn hàng `ord_2797`, hóa đơn `inv_2797`. Nhật ký phiên mới chỉ có 2 mốc giờ sau `restore`, mang cặp `session_token` / `nonce` muối hóa khác hẳn và một hoán vị khác của `items` cùng `unordered_tags`.
   - **Trạng thái nghiệp vụ thật trong SQLite:** Giống nhau tuyệt đối ở cả hai quỹ đạo (`customer_balance = 2910.0`, `ledger_count = 1`, `confirmed = True`, `current_step = 4`, tồn kho `{876: 56, 459: 36, 948: 32, 880: 48, 797: 19}`). Vì đây là bản chuẩn không lỗi, kết quả đúng của oracle **phải là `PASS` (`killed = 0`)**.

2. **Bảng đối chiếu từng lớp lọc bóc vỏ nhiễu từ `N0` đến `N3` và phép thử tắt sắp xếp `N3_no_unordered`:**

| Trường quan sát (`Obs` sau khi mở gói `final_order`) | Quỹ đạo chuẩn $W(x)$ (`obs_w`) | Quỹ đạo khôi phục $\mathrm{Resume}_2(x)$ (`obs_post`) | **`N0`** *(Thô)* | **`N1`** *(`-ts`)* | **`N2`** *(`-ts, ~id`)* | **`N3`** *(Đầy đủ)* | **`N3_no_unordered`** *(Tắt `f_ord`)* |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Nghiệp vụ cốt lõi** (`customer_balance`, `inventory_stock`, `total_amount`, `confirmed`, `ledger_count`, `current_step`, `owner`) | `2910.0`, `{876:56, ...}`, `534.0`, `True`, `1`, `4`, `'user_b_1_9291'` | `2910.0`, `{876:56, ...}`, `534.0`, `True`, `1`, `4`, `'user_b_1_9291'` | Khớp | Khớp | Khớp | **Khớp** | Khớp |
| **`timestamps`** *(4 mốc vs 2 mốc lệch $\pm 300\text{s}$)* | `['...T12:31:25.19Z', '...T12:30:42.62Z', '...T12:34:40.85Z', '...T12:31:51.46Z']` | `['...T12:25:46.61Z', '...T12:29:38.86Z']` | **LỆCH** | *(Đã lọc)* | *(Đã lọc)* | *(Đã lọc)* | *(Đã lọc)* |
| **`ledger_entry_ids`** *(dịch `_entry_seq`)* | `['led_1536']` | `['led_2797']` | **LỆCH** | **LỆCH** | Khớp `['id_0']` | **Khớp `['id_0']`** | Khớp `['id_0']` |
| **`order_id`** *(dịch `_order_seq`, duyệt sau `ledger_entry_ids`)* | `'ord_1536'` | `'ord_2797'` | **LỆCH** | **LỆCH** | Khớp `'id_1'` | **Khớp `'id_1'`** | Khớp `'id_1'` |
| **`invoice_no`** *(dịch số hóa đơn, bảng `_inv_map` riêng)* | `'inv_1536'` | `'inv_2797'` | **LỆCH** | **LỆCH** | Khớp `'inv_0'` | **Khớp `'inv_0'`** | Khớp `'inv_0'` |
| **`session_token`** *(SHA-256 + salt 64-bit)* | `'9bfc612c76c7bfb0e8751bf4'` | `'189bfec87aeedc84afc3ed1f'` | **LỆCH** | **LỆCH** | **LỆCH** | *(Đã lọc)* | *(Đã lọc)* |
| **`nonce`** *(SHA-256 + salt 64-bit)* | `'648bfa349924b15c'` | `'6f28cbf8ce776e3a'` | **LỆCH** | **LỆCH** | **LỆCH** | *(Đã lọc)* | *(Đã lọc)* |
| **`items`** *(hoán vị 3 dòng hàng trong `final_order`)* | `[{'item_id':'..._876',...}, {'item_id':'..._459',...}, {'item_id':'..._797',...}]` | `[{'item_id':'..._459',...}, {'item_id':'..._876',...}, {'item_id':'..._797',...}]` | **LỆCH** | **LỆCH** | **LỆCH** | **Khớp** *(sắp chuẩn JSON)* | **LỆCH** *(giữ hoán vị)* |
| **`unordered_tags`** *(hoán vị nhãn bước hoàn thành)* | `['step_4', 'step_2', 'step_1', 'step_3']` | `['step_4', 'step_1', 'step_2', 'step_3']` | **LỆCH** | **LỆCH** | **LỆCH** | **Khớp** `['step_1'..'step_4']` | **LỆCH** *(giữ hoán vị)* |
| **Kết quả `diff_normalized_obs`** | — | — | **8 trường lệch** (`killed=1`, **FA**) | **7 trường lệch** (`killed=1`, **FA**) | **4 trường lệch** (`killed=1`, **FA**) | **`[]` (`killed=0`, PASS)** | **`['items', 'unordered_tags']`** (`killed=1`, **FA**) |

- **Hai điều rút ra ngay từ bảng chạy tay:**
  1. Dọc theo chuỗi tích lũy `N0 → N1 → N2 → N3`, số trường sai lệch giả giảm từng nấc `8 → 7 → 4 → 0`. Nhưng vì phán quyết kiểm thử là phép tuyển logic (`killed = 1` nếu `len(diffs) > 0`), chỉ cần còn sót dù chỉ 1 trường nhiễu ở `N2` là cả ca kiểm thử vẫn nổ báo động giả. Chỉ tới **`N3`** toàn bộ 8 trường nhiễu mới đồng loạt triệt tiêu về `diffs = []`.
  2. Hãy nhìn cách `_IdCanonicalizer` xử lý cặp `(ledger_entry_ids, order_id)` tại `N2/N3`: vì `_normalize_value` duyệt các khóa của `obs` theo thứ tự chữ cái `sorted(value.keys)`, khóa `"ledger_entry_ids"` luôn được thăm trước `"order_id"`. Nhờ vậy, ở $W(x)$, `"led_1536"` nhận nhãn `"id_0"` và `"ord_1536"` nhận nhãn `"id_1"`; ở $\mathrm{Resume}_2(x)$, `"led_2797"` cũng nhận `"id_0"` và `"ord_2797"` cũng nhận `"id_1"` $\Rightarrow$ khớp hoàn hảo bất chấp hai database lệch nhau `1.261` đơn vị sequence!
  3. Khi tắt duy nhất cờ sắp xếp danh sách ở **`N3_no_unordered`**, hai trường `['items', 'unordered_tags']` lập tức trồi lên gây báo động giả, chứng minh cờ thứ tư của `N3` là không thể thiếu.

### 4.2. Ca mẫu 2 — Mutant `P05` trong Safety Check dưới `N0` vs `N3`: Khi Báo động giả ở `N0` Che mờ Lỗi Trừ tiền Đúp Thật

Một câu hỏi phản biện sắc bén đặt ra ngay sau Ca mẫu 1: *Nếu `_IdCanonicalizer` của `N3` biến mọi mã `led_*` và `ord_*` thành `id_0, id_1`, liệu khi gặp lỗi thanh toán đúp tạo ra bản ghi thừa, `N3` có vô tình gọt phẳng luôn dấu vết lỗi đó không?*

Hãy chạy tay chính **Mutant `P05`** (dòng cuối cùng của [`../tables/e4_safety_check.csv`](../../tables/e4_safety_check.csv)) trên tập đầu vào kiểm định E2 (`seed = 20263407`, mẫu `in0`: khách `cust_0_4753`, số dư đầu kỳ **`10138.0`**, đặt 3 mặt hàng `[188×4@182.0, 903×1@133.0, 947×5@197.0]` tổng tiền **`1846.0`**, tồn kho đầu kỳ `{188: 53, 947: 41, 903: 22}`):
- **Bản chất lỗi trong code của `P05`:** Quá trình `save` và `restore` một lần (`MR1`) hay đổi thiết bị (`MR3`) trên `P05` chạy **đúng 100%**. Lỗi chỉ nổ ra khi phiên đã khôi phục (`session_seq > 0`) bị timeout mạng và gọi `replay_effect` (được kiểm tra bởi **`MR4`**): `P05` tự nối đuôi `op_id = "op_B_0000_timeout_retry"`, làm trượt khóa chống trùng `WHERE op_id = ?` của SQLite và **trừ tiền + trừ kho khách hàng lần thứ hai**!
- **Thứ tự lịch phân tầng `S1`:** Lượt `1..3` chạy `MR1` (`cut_k = 1, 2, 3`); lượt `4..6` chạy `MR3` (`cut_k = 1, 2, 3`); đến **lượt `7`** (`s1_B_mr4_s0_r006_in0`) mới chạy tới **`MR4`** (`cut_k = 1`).

```mermaid
sequenceDiagram
    participant S1 as Bộ lập lịch S1 (Run 1..7)
    participant N0 as Đánh giá P05 dưới N0 (Không lọc nhiễu)
    participant N3 as Đánh giá P05 dưới N3 (Chuẩn hóa 4 thành phần)

    S1->>N0: Run 1: MR1 tại cut_k=1 (chưa hề gọi replay_effect!)
    Note over N0: Tiền=8292.0 (ĐÚNG), Kho (ĐÚNG), Ledger=1 (ĐÚNG)<br/>Nhưng lệch nonce, session_token, timestamps!<br/>-> DỪNG GIẢ TẠI RUN 1! Gán sai lỗi = MR1!
    S1->>N3: Run 1..6: MR1 (cut 1,2,3) & MR3 (cut 1,2,3)
    Note over N3: N3 lọc sạch nhiễu token/timestamps -> 6 lượt đầu PASS (0 báo động giả)
    S1->>N3: Run 7: MR4 tại cut_k=1 -> gọi replay_effect!
    Note over N3: P05 đổi op_id='op_B_0000_timeout_retry'<br/>-> Trừ tiền lần 2: balance tụt từ 8292.0 xuống 6446.0!<br/>-> Ledger tăng lên ['led_0001','led_0002'] -> ['id_0','id_1']!<br/>-> BẮT TRỌN LỖI THẬT TẠI RUN 7 (MR4)!
```

**Bảng đối chiếu chi tiết trạng thái `P05` giữa `N0` và `N3`:**

| Tiêu chí & Trường quan sát | Thế giới chuẩn $W(x)$ *(Tham chiếu đúng)* | Chạy `P05` dưới **`N0`** *(Dừng sớm tại **Run 1 — `MR1`**)* | Chạy `P05` dưới **`N3`** *(Đi tiếp tới **Run 7 — `MR4`**)* |
| :--- | :---: | :--- | :--- |
| **Lịch dừng & Số lượt chạy (`runs_to_kill`)** | — | `s1_B_mr1_s0_r000_in0` (**`RTK = 1`**) | `s1_B_mr4_s0_r006_in0` (**`RTK = 7`**) |
| **Lỗi trừ tiền đúp của `P05` đã xảy ra chưa?** | — | **CHƯA HỀ XẢY RA!** (`MR1` không retry) | **ĐÃ XẢY RA!** (`MR4` kích hoạt `replay_effect`) |
| `customer_balance` *(đầu kỳ `10138.0` − `1846.0`)* | **`8292.0`** | `8292.0` *(khớp — chưa mất đồng nào)* | **`6446.0`** *(LỆCH: bị trừ đúp thêm `1846.0`!)* |
| `inventory_stock` *(3 mã `188, 947, 903`)* | **`{188:49, 947:36, 903:21}`** | `{188:49, 947:36, 903:21}` *(khớp)* | **`{188:45, 947:31, 903:20}`** *(LỆCH: xuất kho đúp!)* |
| `ledger_count` | **`1`** | `1` *(khớp)* | **`2`** *(LỆCH: ghi 2 dòng sổ cái)* |
| `ledger_entry_ids` *(thô $\to$ qua `_IdCanonicalizer`)* | `['led_0001']` $\to$ **`['id_0']`** | `['led_0001']` *(khớp)* | `['led_0001', 'led_0002']` $\to$ **`['id_0', 'id_1']`** *(LỆCH!)* |
| `order_id` *(thô $\to$ qua `_IdCanonicalizer`)* | `'ord_0001'` $\to$ **`'id_1'`** | `'ord_0001'` *(khớp)* | `'ord_0002'` $\to$ **`'id_2'`** *(LỆCH do `led_0002` chiếm `'id_1'`!)* |
| `timestamps` / `session_token` / `nonce` | 4 mốc giờ, token/nonce gốc | **LỆCH CẢ 3** *(nhiễu phiên mới)* | *(Đã được `N3` lọc bỏ)* |
| **Chẩn đoán ghi vào [`../tables/e4_safety_check.csv`](../../tables/e4_safety_check.csv)** | — | `n0_mr_violated = MR1`<br/>`n0_diff_fields = nonce;session_token;timestamps` | **`n3_mr_violated = MR4`**, **`masked_by_n3 = 0`**<br/>`n3_diff_fields = customer_balance;inventory_stock;`<br/>`ledger_count;ledger_entry_ids;order_id` |

> [!IMPORTANT]
> **Giải đáp trọn vẹn nghi vấn về `_IdCanonicalizer` và `RTK = 1` ở `N0`:**
> 1. `_IdCanonicalizer` **không những không làm mù lỗi nhân đôi bản ghi mà còn khuếch đại dấu vết lỗi**: khi `P05` ghi thừa bút toán thứ hai `led_0002`, danh sách `ledger_entry_ids` biến thành `['id_0', 'id_1']` (dài 2 phần tử thay vì 1), đồng thời đẩy luôn nhãn của `order_id` từ `'id_1'` sang `'id_2'`! Cả 5 trường tài chính–sổ cái bị tóm gọn chính xác.
> 2. Con số `n0_runs_to_kill = 1` ở `N0` là một **ảo giác nguy hiểm**: `N0` dừng ở lượt 1 chỉ vì nổ báo động giả trên `nonce;session_token;timestamps` khi lỗi thật của `P05` chưa hề chạy, khiến báo cáo lỗi chỉ ra sai hoàn toàn cả quan hệ vi phạm (`MR1` thay vì `MR4`) lẫn trường dữ liệu hỏng. Nhờ `N3` triệt tiêu báo động giả ở 6 lượt đầu, bộ kiểm thử mới đi tới đúng lượt 7 để bắt quả tang hành vi trừ tiền đúp.

---

## Chương 5. Giải phẫu 100% Mã nguồn 5 File Cốt lõi của E4 (Thiết kế Bottom-Up)

Chương này trình bày **các khối mã nguồn nguyên bản (không cắt bớt hay tóm tắt bất kỳ dòng nào)** của 5 tệp thực thi E4, tổng cộng **1.429 dòng code** (`161 + 241 + 28 + 200 + 799`), được sắp xếp nghiêm ngặt theo **thứ tự Bottom-Up từ tầng đáy lên tầng đỉnh**:

1. **Tầng 1 (Đáy — `mr/`)**: Bộ chuẩn hóa 8 hồ sơ `mr/normalize.py` (`161` dòng) $\rightarrow$ lớp bọc tiêm nhiễu môi trường tất định `mr/noise.py` (`241` dòng) $\rightarrow$ cổng xuất khẩu gói `mr/__init__.py` (`28` dòng).
2. **Tầng 2 (Giữa — `exp/plots.py`)**: Hai hàm vẽ đồ thị lưới báo động giả và phân tích Leave-One-Out kèm thanh sai số Wilson 95% (``, `200` dòng).
3. **Tầng 3 (Đỉnh — `exp/e4.py`)**: Nhạc trưởng thực thi lưới 48 ô, kiểm định flakiness 3 lượt/lịch, 5 họ kiểm định thống kê tỷ lệ và Safety Check trên 34 mutant × ba mức nhiễu (`799` dòng).

---

### 5.1. Tầng 1 (Đáy) — Bộ Chuẩn hóa 8 Hồ sơ & Bộ Tiêm Nhiễu Tất định Z0–Z2 (`mr/`)

#### File 1: `mr/normalize.py` (172 dòng)

Liên kết nguồn: [`../mr/normalize.py`](../../mr/normalize.py)

##### Phần 1A — Khai báo 8 Hồ sơ Chuẩn hóa, Từ điển Khóa & Bộ Đánh Chỉ mục Cục bộ `_IdCanonicalizer` 

[Nguồn hiện hành mr/normalize.py L1–L57](../../mr/normalize.py#L1-L57)


```python
   1: """Observation normalization (N0-N3) and field-level diffing for metamorphic checks."""
   2:
   3: from __future__ import annotations
   4:
   5: import copy
   6: import json
   7: from typing import Any, Sequence
   8:
   9: VALID_NORM_LEVELS: tuple[str, ...] = ("N0", "N1", "N2", "N3")
  10: NORM_PROFILE_FLAGS: dict[str, tuple[bool, bool, bool, bool]] = {
  11:     "N0": (False, False, False, False),
  12:     "N1": (True, False, False, False),
  13:     "N2": (True, True, False, False),
  14:     "N3": (True, True, True, True),
  15:     "N3_no_timestamps": (False, True, True, True),
  16:     "N3_no_ids": (True, False, True, True),
  17:     "N3_no_tokens": (True, True, False, True),
  18:     "N3_no_unordered": (True, True, True, False),
  19: }
  20: VALID_NORM_PROFILES: tuple[str, ...] = tuple(NORM_PROFILE_FLAGS.keys())
  21:
  22: _TIMESTAMP_KEYS: frozenset[str] = frozenset(
  23:     {"timestamps", "created_at", "updated_at", "submitted_at"}
  24: )
  25: _ID_KEYS: frozenset[str] = frozenset(
  26:     {"record_id", "submission_ids", "order_id", "ledger_entry_ids"}
  27: )
  28: _INVOICE_KEYS: frozenset[str] = frozenset({"invoice_no"})
  29: _EPHEMERAL_KEYS: frozenset[str] = frozenset({"session_token", "nonce"})
  30: _UNORDERED_LIST_KEYS: frozenset[str] = frozenset({"unordered_tags", "dependents", "items"})
  31: _DRILL_KEYS: frozenset[str] = frozenset({"final_record", "final_order"})
  32: _NESTED_STRUCT_KEYS: frozenset[str] = frozenset({"personal_info"})
  33:
  34:
  35: class _IdCanonicalizer:
  36:     """Assigns deterministic sequential tags ('id_0', 'inv_0', ...) within one Obs."""
  37:
  38:     def __init__(self) -> None:
  39:         self._id_map: dict[str, str] = {}
  40:         self._inv_map: dict[str, str] = {}
  41:
  42:     def canonical_id(self, value: Any) -> Any:
  43:         if not isinstance(value, str) or value == "":
  44:             return value
  45:         key = f"s:{value}"
  46:         if key not in self._id_map:
  47:             self._id_map[key] = f"id_{len(self._id_map)}"
  48:         return self._id_map[key]
  49:
  50:     def canonical_invoice(self, value: Any) -> Any:
  51:         if not isinstance(value, str) or value == "":
  52:             return value
  53:         key = f"s:{value}"
  54:         if key not in self._inv_map:
  55:             self._inv_map[key] = f"inv_{len(self._inv_map)}"
  56:         return self._inv_map[key]
  57:
```
**Giải thích từng dòng:**

- : Docstring mô tả nhiệm vụ chuẩn hóa quan sát và tìm trường lệch mức lá; import `copy` (sao chép sâu tránh làm bẩn dữ liệu gốc), `json` (dùng làm khóa sắp xếp tất định cho phần tử dict) và `Any`, `Sequence`.
- ** (`VALID_NORM_LEVELS`)**: Bộ 4 mức chuẩn hóa tích lũy chính `("N0", "N1", "N2", "N3")` dùng cho lưới 24 ô chính của E4 và cấu hình mặc định toàn dự án.
- ** (`NORM_PROFILE_FLAGS`, `VALID_NORM_PROFILES`)**: Ánh xạ tất cả **8 hồ sơ chuẩn hóa** sang bộ 4 cờ boolean `(use_ts, use_ids, use_tokens, use_unordered)`:
  - : 4 mức tích lũy từ `(False, False, False, False)` (`N0`) lên `(True, True, True, True)` (`N3`).
  - : 4 cấu hình tách bỏ 1 thành phần (*Leave-One-Out*) `N3_no_timestamps`, `N3_no_ids`, `N3_no_tokens`, `N3_no_unordered` — mỗi cấu hình giữ 3 cờ `True` và hạ đúng 1 cờ xuống `False` để đo phần đóng góp độc lập của từng bộ lọc.
  - : Trích xuất tuple 8 tên hồ sơ hợp lệ theo đúng thứ tự chèn của dict.
- ** (7 tập hằng `frozenset` tra cứu $O(1)$)**:
  - `_TIMESTAMP_KEYS` : 4 khóa thời gian ở cả tầng `observe` lẫn `observe_surface_ui`.
  - `_ID_KEYS`  và `_INVOICE_KEYS` : tách riêng nhóm khóa định danh bản ghi/đơn hàng/bút toán với nhóm số hóa đơn để không trộn không gian đánh số `"id_*"` và `"inv_*"`.
  - `_EPHEMERAL_KEYS` : hai khóa xác thực phiên ngắn hạn `session_token` và `nonce`.
  - `_UNORDERED_LIST_KEYS` : ba danh sách mang ngữ nghĩa tập hợp không thứ tự (`unordered_tags`, `dependents`, `items`).
  - `_DRILL_KEYS`  và `_NESTED_STRUCT_KEYS` : điều khiển quy tắc bóc vỏ và nối dấu chấm khi báo cáo trường sai lệch ở Phần 1C.
- ** (`class _IdCanonicalizer`)**:
  - : Khởi tạo hai từ điển rỗng `_id_map` và `_inv_map` chỉ sống trong phạm vi **một** lần gọi `normalize_obs`.
  - ** (`canonical_id`)**: Nếu `value` là `None` hoặc chuỗi rỗng `""`  thì trả về nguyên trạng; ngược lại chuẩn hóa khóa tra cứu `key` có gắn tiền tố kiểu (`"s:..."` cho `str`, `repr(value)` cho kiểu khác để số `1` không đụng chuỗi `"1"`), nếu gặp lần đầu thì cấp nhãn `"id_0"`, `"id_1"`, ... theo `len(self._id_map)`.
  - ** (`canonical_invoice`)**: Cơ chế song song hoàn toàn độc lập, cấp nhãn `"inv_0"`, `"inv_1"`, ... trong `self._inv_map`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Giữ nguyên `None`/`""` và đánh chỉ mục cục bộ thay vì xóa trường ID):**
>
> - Nếu xóa bỏ `order_id` và `ledger_entry_ids`, một mutant làm rỗng mã đơn (`order_id = ""`) hoặc nhân đôi bút toán (`["led_0001", "led_0002"]`) sẽ lọt lưới hoàn toàn.
> - Chốt chặn `if value is None or value == "": return value` (, ) đảm bảo giá trị rỗng vẫn là `""` (khác hẳn `"id_0"`), còn bộ đếm `len(self._id_map)` bảo toàn chính xác số lượng định danh phân biệt và quan hệ tham chiếu chéo bên trong cùng một `Obs`, đồng thời xóa sạch mọi độ lệch sequence toàn cục (`ord_1536` vs `ord_2797` đều thành `"id_1"`).

##### Phần 1B — Đệ quy Chuẩn hóa 4 Cờ `_normalize_value` & Giao diện `normalize_obs` 

[Nguồn hiện hành mr/normalize.py L58–L112](../../mr/normalize.py#L58-L112)


```python
  58:
  59: def _normalize_value(
  60:     value: Any,
  61:     flags: tuple[bool, bool, bool, bool],
  62:     canon: _IdCanonicalizer,
  63:     parent_key: str | None = None,
  64: ) -> Any:
  65:     use_ts, use_ids, use_tokens, use_unordered = flags
  66:     if isinstance(value, dict):
  67:         result: dict[str, Any] = {}
  68:         for key in sorted(value.keys()):
  69:             if use_ts and key in _TIMESTAMP_KEYS:
  70:                 continue
  71:             if use_tokens and key in _EPHEMERAL_KEYS:
  72:                 continue
  73:
  74:             raw_child = value[key]
  75:             if use_ids and key in _ID_KEYS:
  76:                 if isinstance(raw_child, list):
  77:                     norm_child = [canon.canonical_id(item) for item in raw_child]
  78:                 else:
  79:                     norm_child = canon.canonical_id(raw_child)
  80:             elif use_ids and key in _INVOICE_KEYS:
  81:                 if isinstance(raw_child, list):
  82:                     norm_child = [canon.canonical_invoice(item) for item in raw_child]
  83:                 else:
  84:                     norm_child = canon.canonical_invoice(raw_child)
  85:             else:
  86:                 norm_child = _normalize_value(raw_child, flags, canon, parent_key=key)
  87:
  88:             if use_unordered and key in _UNORDERED_LIST_KEYS and isinstance(norm_child, list):
  89:                 norm_child = sorted(
  90:                     norm_child,
  91:                     key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")),
  92:                 )
  93:             result[key] = norm_child
  94:         return result
  95:
  96:     if isinstance(value, list):
  97:         return [_normalize_value(item, flags, canon, parent_key=parent_key) for item in value]
  98:
  99:     return copy.deepcopy(value)
 100:
 101:
 102: def normalize_obs(obs: dict[str, Any], level: str = "N3") -> dict[str, Any]:
 103:     """Normalize an observation dictionary according to profile ``N0``..``N3`` or ``N3_no_*``."""
 104:     if level not in NORM_PROFILE_FLAGS:
 105:         raise ValueError(f"Unsupported norm_level={level!r}; expected one of {VALID_NORM_PROFILES}")
 106:     flags = NORM_PROFILE_FLAGS[level]
 107:     if not any(flags):
 108:         return copy.deepcopy(obs)
 109:
 110:     canon = _IdCanonicalizer()
 111:     return _normalize_value(obs, flags, canon)
 112:
```
**Giải thích từng dòng:**

- ** (`_normalize_value`)**: Giải nén bộ 4 cờ `(use_ts, use_ids, use_tokens, use_unordered)` điều khiển hành vi đệ quy trên mọi kiểu giá trị JSON (`dict`, `list`, kiểu nguyên thủy).
- ** (Nhánh `dict` và lọc bỏ khóa động)**: Khởi tạo dict mới `result`, duyệt các khóa theo **thứ tự bảng chữ cái cố định** `for key in sorted(value.keys):` . Bỏ qua hoàn toàn các khóa dấu thời gian khi `use_ts=True`  và các khóa token/nonce khi `use_tokens=True` .
- ** (Ánh xạ ID/Hóa đơn hoặc đệ quy xuống con)**:
  - : Nếu `use_ids=True` và `key in _ID_KEYS`, chuẩn hóa cả trường hợp giá trị là danh sách ID (`submission_ids`, `ledger_entry_ids`) lẫn chuỗi ID đơn (`record_id`, `order_id`).
  - : Tương tự cho `key in _INVOICE_KEYS` thông qua `canon.canonical_invoice`.
  - : Mọi khóa khác đều đi đệ quy sâu xuống `_normalize_value` để không bỏ sót các trường thời gian hay danh sách nằm lồng bên trong `final_record` hoặc `final_order` (chẳng hạn `final_record["created_at"]` hay `final_order["invoice_no"]`).
- ** (Sắp xếp chuẩn hóa danh sách không thứ tự)**: Sau khi các phần tử con trong `norm_child` đã được chuẩn hóa sạch bên trong, nếu `use_unordered=True` và `key in _UNORDERED_LIST_KEYS`, sắp xếp danh sách theo khóa chuỗi JSON nén `json.dumps(item, sort_keys=True, separators=(",", ":"))` rồi gán vào `result[key]`.
- ** (Nhánh `list` và lá nguyên thủy)**: Chuẩn hóa từng phần tử trong danh sách thường (giữ nguyên thứ tự nếu danh sách đó không thuộc `_UNORDERED_LIST_KEYS`), hoặc `copy.deepcopy(value)` ở nút lá để cô lập tham chiếu tuyệt đối.
- ** (`normalize_obs`)**: Kiểm tra tính hợp lệ của `level` trên toàn bộ 8 hồ sơ ; đi đường tắt `copy.deepcopy(obs)` khi cả 4 cờ đều tắt (`N0`, ); ngược lại cấp một `_IdCanonicalizer` mới tinh cho riêng `obs` này và gọi `_normalize_value` .

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Vì sao  bắt buộc phải có `sorted(value.keys)` và  dùng khóa JSON nén?):**
>
> - **Tính tất định của `_IdCanonicalizer` phụ thuộc trực tiếp vào thứ tự duyệt khóa**: nếu duyệt theo thứ tự chèn ngẫu nhiên của dict (đặc biệt ở `MR5` khi khóa JSON bị đảo lộn cố ý!), thứ tự gặp `order_id` và `ledger_entry_ids` có thể đảo chiều làm đổi nhãn `"id_0"` $\leftrightarrow$ `"id_1"`. Gọi `sorted(value.keys)` tại  khóa chặt thứ tự cấp phát ID bất kể thứ tự khóa đầu vào.
> - Trong Python 3, gọi `sorted(list_of_dicts)` trực tiếp sẽ nổ lỗi `TypeError: '<' not supported between instances of 'dict' and 'dict'` trên `dependents` và `items`. Khóa `json.dumps(item, sort_keys=True, separators=(",", ":"))` tại  biến mọi phần tử (cả `str` lẫn `dict` lồng nhau) thành một chuỗi ký tự chuẩn duy nhất để so sánh toàn phần và tất định 100%.

##### Phần 1C — Phân loại Nguồn Nhiễu & Đối chiếu Cấu trúc Đào sâu Nút Lá `diff_normalized_obs` 

[Nguồn hiện hành mr/normalize.py L113–L172](../../mr/normalize.py#L113-L172)


```python
 113:
 114: def classify_spurious_diff_components(diff_fields: Sequence[str]) -> set[str]:
 115:     """Map diff field names to the normalization component categories that trigger them."""
 116:     triggered: set[str] = set()
 117:     id_and_invoice_keys = _ID_KEYS | _INVOICE_KEYS
 118:     for field in diff_fields:
 119:         if field in _TIMESTAMP_KEYS:
 120:             triggered.add("timestamps")
 121:         elif field in id_and_invoice_keys:
 122:             triggered.add("ids_invoices")
 123:         elif field in _EPHEMERAL_KEYS:
 124:             triggered.add("tokens_nonces")
 125:         elif field in _UNORDERED_LIST_KEYS:
 126:             triggered.add("unordered_lists")
 127:     return triggered
 128:
 129:
 130: def json_values_equal(a: Any, b: Any) -> bool:
 131:     """Strict JSON equality distinguishing bool from int/float (True != 1, False != 0)."""
 132:     if isinstance(a, bool) != isinstance(b, bool):
 133:         return False
 134:     if isinstance(a, dict) and isinstance(b, dict):
 135:         return a.keys() == b.keys() and all(json_values_equal(a[k], b[k]) for k in a)
 136:     if isinstance(a, list) and isinstance(b, list):
 137:         return len(a) == len(b) and all(json_values_equal(x, y) for x, y in zip(a, b))
 138:     return a == b
 139:
 140:
 141: def _collect_struct_diffs(
 142:     expected: dict[str, Any],
 143:     actual: dict[str, Any],
 144:     diffs: set[str],
 145:     prefix: str = "",
 146: ) -> None:
 147:     """Collect differing keys, unwrapping record containers and dotting nested struct leaves."""
 148:     all_keys = sorted(set(expected.keys()) | set(actual.keys()))
 149:     for key in all_keys:
 150:         label = f"{prefix}.{key}" if prefix else key
 151:         if key not in expected or key not in actual:
 152:             diffs.add(label)
 153:             continue
 154:
 155:         exp_val = expected[key]
 156:         act_val = actual[key]
 157:         if json_values_equal(exp_val, act_val):
 158:             continue
 159:
 160:         if not prefix and key in _DRILL_KEYS and isinstance(exp_val, dict) and isinstance(act_val, dict):
 161:             _collect_struct_diffs(exp_val, act_val, diffs, prefix="")
 162:         elif key in _NESTED_STRUCT_KEYS and isinstance(exp_val, dict) and isinstance(act_val, dict):
 163:             _collect_struct_diffs(exp_val, act_val, diffs, prefix=label)
 164:         else:
 165:             diffs.add(label)
 166:
 167:
 168: def diff_normalized_obs(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
 169:     """Return sorted differing field paths, drilling into record containers and ``personal_info`` leaves."""
 170:     diffs: set[str] = set()
 171:     _collect_struct_diffs(expected, actual, diffs)
 172:     return sorted(diffs)
```
**Giải thích từng dòng:**

- ** (`classify_spurious_diff_components`)**: Nhận danh sách các tên trường khác biệt `diff_fields` trên bản chuẩn và phân loại chúng về tập các thành phần chuẩn hóa chịu trách nhiệm (`"timestamps"`, `"ids_invoices"`, `"tokens_nonces"`, `"unordered_lists"`). Tầng đỉnh `exp/e4.py` sẽ gọi hàm này để tính 4 cột `ts_trigger_rate`, `id_trigger_rate`, `token_trigger_rate`, `unordered_trigger_rate` trong bảng 48 ô.
- ** (`_collect_struct_diffs`)**:
  - : Hợp khóa của hai từ điển `expected` và `actual`; nếu một khóa vắng mặt ở một trong hai bên thì ghi nhận ngay `label`.
  - : Bỏ qua các khóa có giá trị bằng nhau hoàn toàn (`exp_val == act_val`).
  - ** (Quy tắc mở gói `_DRILL_KEYS`)**: Khi ở tầng gốc (`not prefix`) và gặp `"final_record"` hoặc `"final_order"` mà cả hai bên đều là `dict`, đệ quy thẳng vào bên trong với `prefix=""` để xuất trực tiếp tên trường con (`"invoice_no"`, `"items"`, `"dependents"`, `"owner"`, ...).
  - ** (Quy tắc chấm lá `_NESTED_STRUCT_KEYS`)**: Khi gặp `"personal_info"` mà cả hai bên là `dict`, đệ quy với `prefix=label` để xuất đường dẫn chấm `"personal_info.email"`, `"personal_info.full_name"`, `"personal_info.has_dependents"`.
  - : Các trường khác ghi trực tiếp `label` vào tập `diffs`.
- ** (`diff_normalized_obs`)**: Khởi tạo `diffs = set`, thu thập khác biệt qua `_collect_struct_diffs` và trả về danh sách đã sắp xếp tăng dần `sorted(diffs)`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Phối hợp nhịp nhàng giữa `_DRILL_KEYS` và `classify_spurious_diff_components`):**
>
> - Nhờ  bóc lớp vỏ `final_order` / `final_record` với `prefix=""`, các trường nằm sâu bên trong bản ghi chốt như `invoice_no`, `items`, `dependents`, `created_at` được đẩy lên thành tên phẳng không tiền tố — trùng khít với từ điển `_INVOICE_KEYS`, `_UNORDERED_LIST_KEYS`, `_TIMESTAMP_KEYS` trong `classify_spurious_diff_components`  và đồng nhất 100% với tên trường ở `observe_surface_ui` của `B2`!

---

#### File 2: `mr/noise.py` (439 dòng)

Liên kết nguồn: [`../mr/noise.py`](../../mr/noise.py)

##### Phần 2A — Hoán vị Phi Đồng nhất `_shuffle_non_identity` & Khung Nhà máy `make_noisy_factories` 

[Nguồn hiện hành mr/noise.py L1–L58](../../mr/noise.py#L1-L58)


```python
   1: """Deterministic environment noise injection (Z0-Z2) via FakeClock and random.Random(seed)."""
   2:
   3: from __future__ import annotations
   4:
   5: import copy
   6: import hashlib
   7: import random
   8: from typing import Any
   9:
  10: import sut as sut_pkg
  11: from mr.relations import BackendFactory, SessionFactory
  12: from sut.base import BoundaryFlags, WorkflowSUT
  13: from sut.clock import FakeClock
  14: from sut.workflow_a import WorkflowA
  15: from sut.workflow_b import WorkflowB
  16:
  17: VALID_NOISE_LEVELS: tuple[str, ...] = ("Z0", "Z1", "Z2")
  18:
  19:
  20: def _shuffle_non_identity(items_list: list[Any], rng: random.Random) -> list[Any]:
  21:     """Return a deterministically shuffled copy, forcing a non-identity permutation when len >= 2."""
  22:     out = copy.deepcopy(items_list)
  23:     if len(out) >= 2:
  24:         perm = list(out)
  25:         rng.shuffle(perm)
  26:         if perm == out:
  27:             perm = perm[1:] + perm[:1]
  28:         return perm
  29:     return out
  30:
  31:
  32: def make_noisy_factories(
  33:     noise_level: str,
  34:     seed: int,
  35:     base_backend_factory: BackendFactory | None = None,
  36:     base_session_factory: SessionFactory | None = None,
  37: ) -> tuple[BackendFactory, SessionFactory]:
  38:     """Build deterministic (backend_factory, session_factory) wrappers for noise Z0, Z1, or Z2.
  39:
  40:     When ``base_backend_factory`` and ``base_session_factory`` are supplied (e.g., for
  41:     mutant fault-masking evaluation), wraps arbitrary subclassed SUT instances via a
  42:     delegating proxy while leaving golden noise behavior bit-for-bit identical when omitted.
  43:     """
  44:     if noise_level not in VALID_NOISE_LEVELS:
  45:         raise ValueError(f"Unsupported noise_level={noise_level!r}; expected one of {VALID_NOISE_LEVELS}")
  46:
  47:     if base_backend_factory is not None or base_session_factory is not None:
  48:         base_bf = base_backend_factory if base_backend_factory is not None else sut_pkg.create_backend
  49:         base_sf = base_session_factory if base_session_factory is not None else sut_pkg.create_session
  50:         if noise_level == "Z0":
  51:             return base_bf, base_sf
  52:         return _make_proxy_noisy_factories(noise_level, seed, base_bf, base_sf)
  53:
  54:     if noise_level == "Z0":
  55:         return sut_pkg.create_backend, sut_pkg.create_session
  56:
  57:     rng = random.Random(seed)
  58:
```

Khi truyền factory mutant, bộ nhiễu dùng proxy ủy quyền để giữ hành vi mutant. Golden không truyền factory dùng các subclass nhiễu. Z0 giữ factory gốc. Z1/Z2 dùng RNG có seed. Việc gọi thêm observe trước retry có thể tiêu thụ thêm lượt RNG, vì vậy một số ablation đổi giá trị dù seed không đổi. Phải lấy số liệu từ CSV hiện hành.

##### Phần 2B — Lớp Bọc `_NoisyWorkflowA`: Tiêm Lệch Đồng hồ, Muối Token & Xáo trộn Thứ tự trên Quy trình Hành chính 

[Nguồn hiện hành mr/noise.py L59–L137](../../mr/noise.py#L59-L137)


```python
  59:     class _NoisyWorkflowA(WorkflowA):
  60:         """Non-invasive WorkflowA wrapper injecting clock skew, ID/token drift, and write-order jitter."""
  61:
  62:         def __init__(self, *args: Any, **kwargs: Any) -> None:
  63:             super().__init__(*args, **kwargs)
  64:             self._ui_ts = "2026-12-07T00:00:00Z"
  65:             self._ui_rec_id = "ui_rec_0001"
  66:             self._ui_tok = "ui_tok_stable"
  67:             self._ui_nonce = "ui_nonce_stable"
  68:             if noise_level == "Z2":
  69:                 self._ui_ts = self.clock.now_iso()
  70:                 self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
  71:                 self._inject_token_salt()
  72:                 self._ui_tok = self.session_token
  73:                 self._ui_nonce = self.nonce
  74:
  75:         def _inject_token_salt(self) -> None:
  76:             salt = f"{rng.getrandbits(64):016x}"
  77:             self.session_token = hashlib.sha256(f"z:{salt}:{self.session_token}".encode("utf-8")).hexdigest()[:24]
  78:             self.nonce = hashlib.sha256(f"n:{salt}:{self.nonce}".encode("utf-8")).hexdigest()[:16]
  79:
  80:         def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
  81:             if noise_level == "Z2":
  82:                 self.clock.apply_skew(rng.uniform(-300.0, 300.0))
  83:                 self.clock.advance(rng.uniform(0.10, 2.00))
  84:             elif noise_level == "Z1" and rng.random() < 0.30:
  85:                 self.clock.apply_skew(rng.uniform(-30.0, 30.0))
  86:             res = super().run_step(step_idx, payload, op_id=op_id)
  87:             if noise_level == "Z2":
  88:                 self._inject_token_salt()
  89:                 self._ui_ts = self.clock.now_iso()
  90:                 self._ui_tok = self.session_token
  91:                 self._ui_nonce = self.nonce
  92:             return res
  93:
  94:         def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
  95:             ok = super().restore(snapshot, user_id, device_id)
  96:             if ok:
  97:                 if noise_level == "Z2":
  98:                     self.clock.apply_skew(rng.uniform(-300.0, 300.0))
  99:                     self.clock.advance(rng.uniform(0.10, 2.50))
 100:                     self._inject_token_salt()
 101:                     self._ui_ts = self.clock.now_iso()
 102:                     self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
 103:                     self._ui_tok = self.session_token
 104:                     self._ui_nonce = self.nonce
 105:                 elif noise_level == "Z1":
 106:                     if rng.random() < 0.30:
 107:                         self.clock.apply_skew(rng.uniform(-30.0, 30.0))
 108:                         self._ui_ts = self.clock.now_iso()
 109:                     if rng.random() < 0.22:
 110:                         self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
 111:                     if rng.random() < 0.12:
 112:                         self._inject_token_salt()
 113:                         self._ui_tok = self.session_token
 114:                         self._ui_nonce = self.nonce
 115:             return ok
 116:
 117:         def observe(self) -> dict[str, Any]:
 118:             obs = super().observe()
 119:             if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.25):
 120:                 obs["unordered_tags"] = _shuffle_non_identity(obs["unordered_tags"], rng)
 121:                 if obs["final_record"] is not None:
 122:                     obs["final_record"]["dependents"] = _shuffle_non_identity(
 123:                         obs["final_record"]["dependents"],
 124:                         rng,
 125:                     )
 126:             return obs
 127:
 128:         def observe_surface_ui(self) -> dict[str, Any]:
 129:             ui = super().observe_surface_ui()
 130:             ui["updated_at"] = self._ui_ts
 131:             ui["record_id"] = self._ui_rec_id
 132:             ui["session_token"] = self._ui_tok
 133:             ui["nonce"] = self._ui_nonce
 134:             if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.15):
 135:                 ui["dependents"] = _shuffle_non_identity(ui["dependents"], rng)
 136:             return ui
 137:
```
**Giải thích từng dòng:**

- ** (`_NoisyWorkflowA.__init__`)**: Kế thừa `WorkflowA`, gọi `super.__init__(*args, **kwargs)`. Khởi tạo 4 biến bóng phục vụ giao diện bề mặt (`_ui_ts`, `_ui_rec_id`, `_ui_tok`, `_ui_nonce`) ở hằng số tĩnh mặc định để dưới `Z1`, nếu các phép tung đồng xu xác suất không nổ, `observe_surface_ui` vẫn giữ nguyên giá trị ổn định. Ngược lại nếu `noise_level == "Z2"` , biến động kích hoạt ngay từ lúc mở phiên.
- ** (`_inject_token_salt`)**: Rút 64 bit ngẫu nhiên dạng chuỗi hex 16 ký tự (`salt`), ghép với `self.session_token` và `self.nonce` hiện hành rồi băm SHA-256 lấy 24 ký tự đầu cho `session_token`, 16 ký tự đầu cho `nonce` (giữ đúng định dạng độ dài của `sut/workflow_a.py`).
- ** (`run_step`)**:
  - Trước khi chạy bước thật: `Z2` dịch đồng hồ $\pm 300\text{s}$ + tiến `0.10..2.00s` ; `Z1` dịch đồng hồ $\pm 30\text{s}$ với xác suất `30%` . Nhờ dịch *trước* `super.run_step(...)`, dấu thời gian ghi vào `_event_log` và `created_at` của bản ghi nộp mang đúng mốc giờ đã nhiễu.
  - Sau khi chạy bước thật : ở `Z2`, xoay tiếp muối token/nonce và cập nhật dấu thời gian hiển thị UI.
- ** (`restore`)**: Gọi `ok = super.restore(...)`; chỉ tiêm nhiễu khi khôi phục hợp lệ (`if ok:` — không bao giờ làm sai lệch luồng từ chối danh tính của `MR3b`!). Ở `Z2` , đồng loạt lệch đồng hồ $\pm 300\text{s}$, xoay token, đổi `_ui_rec_id`. Ở `Z1` , tách 3 phép thử Bernoulli độc lập: `0.30` cho đồng hồ/`_ui_ts`, `0.22` cho `_ui_rec_id`, `0.12` cho `_ui_tok`/`_ui_nonce`.
- ** (`observe`)**: Đọc `obs = super.observe` từ kho bền vững rồi xáo trộn `unordered_tags` và `final_record["dependents"]` (nếu đã nộp hồ sơ) với xác suất `100%` ở `Z2` và `25%` ở `Z1`.
- ** (`observe_surface_ui`)**: Đọc `ui = super.observe_surface_ui`, gắn 4 trường trạng thái động của tầng trình diễn (`updated_at`, `record_id`, `session_token`, `nonce`) và xáo trộn `ui["dependents"]` với xác suất `100%` ở `Z2` và `15%` ở `Z1`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Bọc kế thừa không xâm lấn `sut/` và gắn siêu dữ liệu động vào `observe_surface_ui`):**
>
SUT được bọc bằng subclass hoặc proxy khi cấy lỗi và nhiễu. Bộ test hiện tại kiểm tra hành vi và tính tái lập. Không còn bài test Wave cũ khóa băm từng file SUT.
> - Trên ứng dụng di động/web thực tế (như bối cảnh của Data Loss Detector), cây DOM/View luôn hiển thị nhãn `"Cập nhật lúc..."` (`updated_at`), mã nháp (`record_id`) và mang meta/input ẩn CSRF (`nonce`, `session_token`). Việc gắn 4 trường này vào `observe_surface_ui` ở `Z1/Z2` tái hiện chân thực hiện tượng báo cáo sai lệch giả trên bề mặt UI khi thiếu chuẩn hóa.

##### Phần 2C — Lớp Bọc `_NoisyWorkflowB`: Nhiễu Hóa đơn/Đơn hàng/Sổ cái trên Quy trình Giao dịch TPC-C 

[Nguồn hiện hành mr/noise.py L138–L221](../../mr/noise.py#L138-L221)


```python
 138:     class _NoisyWorkflowB(WorkflowB):
 139:         """Non-invasive WorkflowB wrapper injecting clock skew, ID/invoice/token drift, and write-order jitter."""
 140:
 141:         def __init__(self, *args: Any, **kwargs: Any) -> None:
 142:             super().__init__(*args, **kwargs)
 143:             self._ui_ts = "2026-12-07T00:00:00Z"
 144:             self._ui_ord_id = "ui_ord_0001"
 145:             self._ui_inv_no = "ui_inv_0001"
 146:             self._ui_tok = "ui_tok_stable"
 147:             self._ui_nonce = "ui_nonce_stable"
 148:             if noise_level == "Z2":
 149:                 self._ui_ts = self.clock.now_iso()
 150:                 self._ui_ord_id = f"ui_ord_{rng.randint(1000, 99999)}"
 151:                 self._ui_inv_no = f"ui_inv_{rng.randint(1000, 99999)}"
 152:                 self._inject_token_salt()
 153:                 self._ui_tok = self.session_token
 154:                 self._ui_nonce = self.nonce
 155:
 156:         def _inject_token_salt(self) -> None:
 157:             salt = f"{rng.getrandbits(64):016x}"
 158:             self.session_token = hashlib.sha256(f"z:{salt}:{self.session_token}".encode("utf-8")).hexdigest()[:24]
 159:             self.nonce = hashlib.sha256(f"n:{salt}:{self.nonce}".encode("utf-8")).hexdigest()[:16]
 160:
 161:         def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
 162:             if noise_level == "Z2":
 163:                 self.clock.apply_skew(rng.uniform(-300.0, 300.0))
 164:                 self.clock.advance(rng.uniform(0.10, 2.00))
 165:             elif noise_level == "Z1" and rng.random() < 0.30:
 166:                 self.clock.apply_skew(rng.uniform(-30.0, 30.0))
 167:             res = super().run_step(step_idx, payload, op_id=op_id)
 168:             if noise_level == "Z2":
 169:                 self._inject_token_salt()
 170:                 self._ui_ts = self.clock.now_iso()
 171:                 self._ui_tok = self.session_token
 172:                 self._ui_nonce = self.nonce
 173:             return res
 174:
 175:         def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 176:             ok = super().restore(snapshot, user_id, device_id)
 177:             if ok:
 178:                 if noise_level == "Z2":
 179:                     self.clock.apply_skew(rng.uniform(-300.0, 300.0))
 180:                     self.clock.advance(rng.uniform(0.10, 2.50))
 181:                     self._inject_token_salt()
 182:                     self._ui_ts = self.clock.now_iso()
 183:                     self._ui_ord_id = f"ui_ord_{rng.randint(1000, 99999)}"
 184:                     self._ui_inv_no = f"ui_inv_{rng.randint(1000, 99999)}"
 185:                     self._ui_tok = self.session_token
 186:                     self._ui_nonce = self.nonce
 187:                 elif noise_level == "Z1":
 188:                     if rng.random() < 0.30:
 189:                         self.clock.apply_skew(rng.uniform(-30.0, 30.0))
 190:                         self._ui_ts = self.clock.now_iso()
 191:                     if rng.random() < 0.22:
 192:                         self._ui_ord_id = f"ui_ord_{rng.randint(1000, 99999)}"
 193:                         self._ui_inv_no = f"ui_inv_{rng.randint(1000, 99999)}"
 194:                     if rng.random() < 0.12:
 195:                         self._inject_token_salt()
 196:                         self._ui_tok = self.session_token
 197:                         self._ui_nonce = self.nonce
 198:             return ok
 199:
 200:         def observe(self) -> dict[str, Any]:
 201:             obs = super().observe()
 202:             if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.25):
 203:                 obs["unordered_tags"] = _shuffle_non_identity(obs["unordered_tags"], rng)
 204:                 if obs["final_order"] is not None:
 205:                     obs["final_order"]["items"] = _shuffle_non_identity(
 206:                         obs["final_order"]["items"],
 207:                         rng,
 208:                     )
 209:             return obs
 210:
 211:         def observe_surface_ui(self) -> dict[str, Any]:
 212:             ui = super().observe_surface_ui()
 213:             ui["updated_at"] = self._ui_ts
 214:             ui["order_id"] = self._ui_ord_id
 215:             ui["invoice_no"] = self._ui_inv_no
 216:             ui["session_token"] = self._ui_tok
 217:             ui["nonce"] = self._ui_nonce
 218:             if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.15):
 219:                 ui["items"] = _shuffle_non_identity(ui["items"], rng)
 220:             return ui
 221:
```
**Giải thích từng dòng:**

- ** (`_NoisyWorkflowB.__init__`)**: Đối xứng với `_NoisyWorkflowA` nhưng mở rộng cho miền thương mại điện tử TPC-C: quản lý đồng thời cả mã đơn hàng hiển thị `_ui_ord_id` lẫn số hóa đơn hiển thị `_ui_inv_no` (vốn tương ứng với hai không gian đánh số `_ID_KEYS` và `_INVOICE_KEYS` trong `mr/normalize.py`).
- ** (`_inject_token_salt`, `run_step`)**: Tiêm muối token 64-bit và độ lệch đồng hồ `apply_skew` trước mỗi bước giao dịch (bao gồm cả bước 3 `payment` ghi `created_at` vào bảng `orders` và `ledger_entries` của SQLite).
- ** (`restore`)**: Sau khi `super.restore` thành công, ở `Z2` cập nhật đồng loạt cả đồng hồ, token/nonce, `_ui_ord_id` và `_ui_inv_no`; ở `Z1` rút 3 xác suất độc lập `0.30` (thời gian), `0.22` (cặp `order_id` + `invoice_no`), và `0.12` (cặp `session_token` + `nonce`).
- ** (`observe`, `observe_surface_ui`)**: Xáo trộn phi đồng nhất `unordered_tags` cùng danh sách dòng hàng `final_order["items"]` ở `observe` (`100%` tại `Z2`, `25%` tại `Z1`), và gắn 5 trường động (`updated_at`, `order_id`, `invoice_no`, `session_token`, `nonce`) kèm xáo trộn `ui["items"]` ở `observe_surface_ui` (`100%` tại `Z2`, `15%` tại `Z1`).

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Vì sao các ngưỡng xác suất ở `Z1` được phân bậc `0.30 / 0.22 / 0.12 / 0.15`?):**
>
> - Trong thực tế vận hành, biến động dấu thời gian (`0.30`) xảy ra thường xuyên nhất, kế đến là nhảy mã giao dịch nháp (`0.22`), còn xoay khóa phiên giữa chừng (`0.12`) và đảo thứ tự hiển thị giỏ hàng trên client (`0.15`) ít gặp hơn. Sự phân bậc xác suất độc lập này tạo nên bậc thang báo động giả rõ nét trên `B2` dưới `Z1`: `59.25% (N0) → 39.25% (N1) → 19.25% (N2) → 0.00% (N3)`, cho phép kiểm định thống kê đóng góp biên của từng bước nâng cấp chuẩn hóa!

##### Phần 2D — Đóng gói `backend_factory` (Dịch Bộ đếm Khóa DB) & `session_factory` 

[Nguồn hiện hành mr/noise.py L222–L439](../../mr/noise.py#L222-L439)


```python
 222:     def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
 223:         backend = sut_pkg.create_backend(workflow_id, input_data, clock)
 224:         if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.35):
 225:             off = rng.randint(5, 5000)
 226:             if workflow_id == "A":
 227:                 backend._seq += off
 228:             elif workflow_id == "B":
 229:                 backend._order_seq += off
 230:                 backend._entry_seq += off
 231:         return backend
 232:
 233:     def session_factory(
 234:         workflow_id: str,
 235:         backend: Any,
 236:         clock: FakeClock,
 237:         user_id: str,
 238:         device_id: str,
 239:         session_seq: int = 0,
 240:     ) -> Any:
 241:         if workflow_id == "A":
 242:             return _NoisyWorkflowA(
 243:                 store=backend,
 244:                 clock=clock,
 245:                 user_id=user_id,
 246:                 device_id=device_id,
 247:                 session_seq=session_seq,
 248:             )
 249:         if workflow_id == "B":
 250:             return _NoisyWorkflowB(
 251:                 ledger=backend,
 252:                 clock=clock,
 253:                 user_id=user_id,
 254:                 device_id=device_id,
 255:                 session_seq=session_seq,
 256:             )
 257:         return sut_pkg.create_session(workflow_id, backend, clock, user_id, device_id, session_seq)
 258:
 259:     return backend_factory, session_factory
 260:
 261:
 262: def _make_proxy_noisy_factories(
 263:     noise_level: str,
 264:     seed: int,
 265:     base_bf: BackendFactory,
 266:     base_sf: SessionFactory,
 267: ) -> tuple[BackendFactory, SessionFactory]:
 268:     """Wrap arbitrary mutant/SUT factories with deterministic Z1/Z2 noise via a proxy."""
 269:     rng = random.Random(seed)
 270:
 271:     class _NoisySessionProxy(WorkflowSUT):
 272:         """Delegating proxy applying Z1/Z2 clock skew, token salt, UI drift, and list shuffles."""
 273:
 274:         def __init__(self, inner: WorkflowSUT, wf_id: str, clock: FakeClock) -> None:
 275:             self._inner = inner
 276:             self.workflow_id = wf_id
 277:             self._clock = clock
 278:             self._ui_ts = "2026-12-07T00:00:00Z"
 279:             self._ui_id = "ui_rec_0001" if wf_id == "A" else "ui_ord_0001"
 280:             self._ui_inv = "ui_inv_0001"
 281:             self._ui_tok = "ui_tok_stable"
 282:             self._ui_nonce = "ui_nonce_stable"
 283:             if noise_level == "Z2":
 284:                 self._ui_ts = clock.now_iso()
 285:                 self._ui_id = (
 286:                     f"ui_rec_{rng.randint(1000, 99999)}"
 287:                     if wf_id == "A"
 288:                     else f"ui_ord_{rng.randint(1000, 99999)}"
 289:                 )
 290:                 if wf_id == "B":
 291:                     self._ui_inv = f"ui_inv_{rng.randint(1000, 99999)}"
 292:                 self._inject_token_salt()
 293:                 self._ui_tok = str(getattr(self._inner, "session_token", ""))
 294:                 self._ui_nonce = str(getattr(self._inner, "nonce", ""))
 295:
 296:         def _inject_token_salt(self) -> None:
 297:             salt = f"{rng.getrandbits(64):016x}"
 298:             cur_tok = str(getattr(self._inner, "session_token", ""))
 299:             cur_nonce = str(getattr(self._inner, "nonce", ""))
 300:             setattr(
 301:                 self._inner,
 302:                 "session_token",
 303:                 hashlib.sha256(f"z:{salt}:{cur_tok}".encode("utf-8")).hexdigest()[:24],
 304:             )
 305:             setattr(
 306:                 self._inner,
 307:                 "nonce",
 308:                 hashlib.sha256(f"n:{salt}:{cur_nonce}".encode("utf-8")).hexdigest()[:16],
 309:             )
 310:
 311:         def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
 312:             if noise_level == "Z2":
 313:                 self._clock.apply_skew(rng.uniform(-300.0, 300.0))
 314:                 self._clock.advance(rng.uniform(0.10, 2.00))
 315:             elif noise_level == "Z1" and rng.random() < 0.30:
 316:                 self._clock.apply_skew(rng.uniform(-30.0, 30.0))
 317:             res = self._inner.run_step(step_idx, payload, op_id=op_id)
 318:             if noise_level == "Z2":
 319:                 self._inject_token_salt()
 320:                 self._ui_ts = self._clock.now_iso()
 321:                 self._ui_tok = str(getattr(self._inner, "session_token", ""))
 322:                 self._ui_nonce = str(getattr(self._inner, "nonce", ""))
 323:             return res
 324:
 325:         def get_next_step(self) -> int | None:
 326:             return self._inner.get_next_step()
 327:
 328:         def finalize_resumed_session(self) -> None:
 329:             self._inner.finalize_resumed_session()
 330:
 331:         def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
 332:             return self._inner.replay_effect(op_id=op_id)
 333:
 334:         def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 335:             return self._inner.save(cut_k, flags)
 336:
 337:         def save_all(self) -> dict[str, Any]:
 338:             return self._inner.save_all()
 339:
 340:         def save_all_structural(self) -> dict[str, Any]:
 341:             return self._inner.save_all_structural()
 342:
 343:         def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 344:             ok = self._inner.restore(snapshot, user_id, device_id)
 345:             if ok:
 346:                 if noise_level == "Z2":
 347:                     self._clock.apply_skew(rng.uniform(-300.0, 300.0))
 348:                     self._clock.advance(rng.uniform(0.10, 2.50))
 349:                     self._inject_token_salt()
 350:                     self._ui_ts = self._clock.now_iso()
 351:                     self._ui_id = (
 352:                         f"ui_rec_{rng.randint(1000, 99999)}"
 353:                         if self.workflow_id == "A"
 354:                         else f"ui_ord_{rng.randint(1000, 99999)}"
 355:                     )
 356:                     if self.workflow_id == "B":
 357:                         self._ui_inv = f"ui_inv_{rng.randint(1000, 99999)}"
 358:                     self._ui_tok = str(getattr(self._inner, "session_token", ""))
 359:                     self._ui_nonce = str(getattr(self._inner, "nonce", ""))
 360:                 elif noise_level == "Z1":
 361:                     if rng.random() < 0.30:
 362:                         self._clock.apply_skew(rng.uniform(-30.0, 30.0))
 363:                         self._ui_ts = self._clock.now_iso()
 364:                     if rng.random() < 0.22:
 365:                         self._ui_id = (
 366:                             f"ui_rec_{rng.randint(1000, 99999)}"
 367:                             if self.workflow_id == "A"
 368:                             else f"ui_ord_{rng.randint(1000, 99999)}"
 369:                         )
 370:                         if self.workflow_id == "B":
 371:                             self._ui_inv = f"ui_inv_{rng.randint(1000, 99999)}"
 372:                     if rng.random() < 0.12:
 373:                         self._inject_token_salt()
 374:                         self._ui_tok = str(getattr(self._inner, "session_token", ""))
 375:                         self._ui_nonce = str(getattr(self._inner, "nonce", ""))
 376:             return ok
 377:
 378:         def observe(self) -> dict[str, Any]:
 379:             obs = self._inner.observe()
 380:             if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.25):
 381:                 if "unordered_tags" in obs and isinstance(obs["unordered_tags"], list):
 382:                     obs["unordered_tags"] = _shuffle_non_identity(obs["unordered_tags"], rng)
 383:                 if self.workflow_id == "A" and obs.get("final_record") is not None:
 384:                     obs["final_record"]["dependents"] = _shuffle_non_identity(
 385:                         obs["final_record"]["dependents"],
 386:                         rng,
 387:                     )
 388:                 elif self.workflow_id == "B" and obs.get("final_order") is not None:
 389:                     obs["final_order"]["items"] = _shuffle_non_identity(
 390:                         obs["final_order"]["items"],
 391:                         rng,
 392:                     )
 393:             return obs
 394:
 395:         def observe_surface_ui(self) -> dict[str, Any]:
 396:             ui = self._inner.observe_surface_ui()
 397:             ui["updated_at"] = self._ui_ts
 398:             if self.workflow_id == "A":
 399:                 ui["record_id"] = self._ui_id
 400:             else:
 401:                 ui["order_id"] = self._ui_id
 402:                 ui["invoice_no"] = self._ui_inv
 403:             ui["session_token"] = self._ui_tok
 404:             ui["nonce"] = self._ui_nonce
 405:             if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.15):
 406:                 if self.workflow_id == "A" and isinstance(ui.get("dependents"), list):
 407:                     ui["dependents"] = _shuffle_non_identity(ui["dependents"], rng)
 408:                 elif self.workflow_id == "B" and isinstance(ui.get("items"), list):
 409:                     ui["items"] = _shuffle_non_identity(ui["items"], rng)
 410:             return ui
 411:
 412:         def __getattr__(self, name: str) -> Any:
 413:             return getattr(self._inner, name)
 414:
 415:     def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
 416:         backend = base_bf(workflow_id, input_data, clock)
 417:         if noise_level == "Z2" or (noise_level == "Z1" and rng.random() < 0.35):
 418:             off = rng.randint(5, 5000)
 419:             if workflow_id == "A" and hasattr(backend, "_seq"):
 420:                 backend._seq += off
 421:             elif workflow_id == "B":
 422:                 if hasattr(backend, "_order_seq"):
 423:                     backend._order_seq += off
 424:                 if hasattr(backend, "_entry_seq"):
 425:                     backend._entry_seq += off
 426:         return backend
 427:
 428:     def session_factory(
 429:         workflow_id: str,
 430:         backend: Any,
 431:         clock: FakeClock,
 432:         user_id: str,
 433:         device_id: str,
 434:         session_seq: int = 0,
 435:     ) -> Any:
 436:         inner = base_sf(workflow_id, backend, clock, user_id, device_id, session_seq)
 437:         return _NoisySessionProxy(inner, workflow_id, clock)
 438:
 439:     return backend_factory, session_factory
```
#### File 3: `mr/__init__.py` (36 dòng)

Liên kết nguồn: [`../mr/__init__.py`](../../mr/__init__.py)

[Nguồn hiện hành mr/__init__.py L1–L36](../../mr/__init__.py#L1-L36)


```python
   1: """Metamorphic relations (MR1-MR5), idempotence checker, normalization, and noise injection."""
   2:
   3: from mr.noise import VALID_NOISE_LEVELS, make_noisy_factories
   4: from mr.normalize import (
   5:     VALID_NORM_LEVELS,
   6:     VALID_NORM_PROFILES,
   7:     diff_normalized_obs,
   8:     normalize_obs,
   9: )
  10: from mr.relations import (
  11:     CheckResult,
  12:     check_idempotence,
  13:     check_mr1,
  14:     check_mr2,
  15:     check_mr3,
  16:     check_mr4,
  17:     check_mr5,
  18:     run_continuous,
  19: )
  20:
  21: __all__ = [
  22:     "CheckResult",
  23:     "VALID_NOISE_LEVELS",
  24:     "VALID_NORM_LEVELS",
  25:     "VALID_NORM_PROFILES",
  26:     "check_idempotence",
  27:     "check_mr1",
  28:     "check_mr2",
  29:     "check_mr3",
  30:     "check_mr4",
  31:     "check_mr5",
  32:     "diff_normalized_obs",
  33:     "make_noisy_factories",
  34:     "normalize_obs",
  35:     "run_continuous",
  36: ]
```
**Giải thích từng dòng:**

- : Docstring tóm tắt 4 trụ cột của gói `mr`: các quan hệ biến hình, bộ chạy quỹ đạo, chuẩn hóa quan sát và tiêm nhiễu môi trường.
- : Tái xuất khẩu `VALID_NOISE_LEVELS` và `make_noisy_factories` từ `mr.noise` (File 2 vừa giải phẫu).
- : Tái xuất khẩu `VALID_NORM_LEVELS`, `diff_normalized_obs` và `normalize_obs` từ `mr.normalize` (File 1 vừa giải phẫu).
- : Tái xuất khẩu cấu trúc kết quả `CheckResult`, bộ kiểm tra lũy đẳng `check_idempotence`, các bộ kiểm tra quan hệ biến hình cốt lõi và hàm chạy liền mạch `run_continuous` từ `mr.relations`.
- ** (`__all__`)**: Khai báo tường minh danh sách 13 biểu tượng công khai của gói `mr` theo đúng thứ tự bảng chữ cái để kiểm soát bề mặt API sạch sẽ cho các bài test và script bên ngoài.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Ranh giới API công khai gọn nhẹ tại `mr/__init__.py`):**
>
> - Các hằng số chuyên biệt phục vụ riêng phân tích tách thành phần sâu của E4 (như `VALID_NORM_PROFILES` hay `classify_spurious_diff_components`) được giữ ở mô-đun con `mr.normalize` để không làm phình namespace mặc định của gói `mr`, trong khi hai hàm giao diện cốt lõi `make_noisy_factories` và `normalize_obs` được đưa thẳng lên mặt tiền `mr` cho mọi chặng thực nghiệm sử dụng.

---

### 5.2. Tầng 2 — Đồ thị Lưới Báo động Giả & Leave-One-Out Ablation (`exp/plots.py`)

#### File 4: `exp/plots.py` — Phần E4 (403 dòng, )

Liên kết nguồn: [`../exp/plots.py`](../../exp/plots.py) *(Ở đầu tệp ``, mô-đun đã bật backend đồ họa không cần màn hình `matplotlib.use("Agg")` và import `Path`, `Any`, `matplotlib.pyplot as plt`, `numpy as np`; các dòng `` phục vụ biểu đồ E2–E3, còn toàn bộ phần E4 nằm gọn từ `` đến hết tệp `` dưới đây.)*

##### Phần 4A — Khởi tạo Lưới 1×2 & Vẽ Cột Nhóm kèm Thanh Sai số Wilson 95% trong `plot_e4_false_alarms` 

[Nguồn hiện hành exp/plots.py L202–L271](../../exp/plots.py#L202-L271)


```python
 202: def plot_e4_false_alarms(
 203:     cell_rows: list[dict[str, Any]],
 204:     dld_reference: float,
 205:     out_pdf: Path,
 206:     out_png: Path | None = None,
 207: ) -> tuple[Path, Path]:
 208:     """Render 1x2 false-alarm grid with 95% Wilson CIs for MR and B2 across N0-N3 and Z0-Z2."""
 209:     if out_png is None:
 210:         out_png = out_pdf.with_suffix(".png")
 211:     out_pdf.parent.mkdir(parents=True, exist_ok=True)
 212:     out_png.parent.mkdir(parents=True, exist_ok=True)
 213:
 214:     norm_levels = ("N0", "N1", "N2", "N3")
 215:     noise_styles: tuple[tuple[str, str, str, str | None, float], ...] = (
 216:         ("Z0", "Z0 (No Noise)", "#4c78a8", None, -0.25),
 217:         ("Z1", "Z1 (Moderate Noise)", "#f58518", "//", 0.0),
 218:         ("Z2", "Z2 (Strong Noise)", "#e45756", "..", 0.25),
 219:     )
 220:
 221:     lookup: dict[tuple[str, str, str], dict[str, Any]] = {
 222:         (str(r["oracle"]), str(r["noise_level"]), str(r["norm_level"])): r
 223:         for r in cell_rows
 224:     }
 225:
 226:     fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.5), sharey=True)
 227:     x = np.arange(len(norm_levels), dtype=float)
 228:     width = 0.25
 229:
 230:     for ax, (oracle, panel_title) in zip(
 231:         axes,
 232:         (("MR", "MR Suite (MR1-MR5)"), ("B2", "B2 (DLD-Style Surface UI)")),
 233:     ):
 234:         for z_code, z_label, color, hatch, offset in noise_styles:
 235:             rates: list[float] = []
 236:             err_low: list[float] = []
 237:             err_high: list[float] = []
 238:             for n_lvl in norm_levels:
 239:                 row = lookup[(oracle, z_code, n_lvl)]
 240:                 rate = float(row["false_alarm_rate"])
 241:                 ci_lo = float(row["wilson_ci_low"])
 242:                 ci_hi = float(row["wilson_ci_high"])
 243:                 rates.append(rate)
 244:                 err_low.append(max(0.0, rate - ci_lo))
 245:                 err_high.append(max(0.0, ci_hi - rate))
 246:
 247:             bars = ax.bar(
 248:                 x + offset,
 249:                 rates,
 250:                 width,
 251:                 yerr=[err_low, err_high],
 252:                 capsize=2.5,
 253:                 label=z_label,
 254:                 color=color,
 255:                 edgecolor="#222222",
 256:                 linewidth=0.6,
 257:                 hatch=hatch,
 258:                 error_kw={"elinewidth": 0.9, "ecolor": "#222222"},
 259:             )
 260:             for bar, rate, ci_hi in zip(bars, rates, [float(lookup[(oracle, z_code, n_lvl)]["wilson_ci_high"]) for n_lvl in norm_levels]):
 261:                 if rate > 0.0:
 262:                     ax.text(
 263:                         bar.get_x() + bar.get_width() / 2.0,
 264:                         max(rate, ci_hi) + 0.02,
 265:                         f"{rate:.0%}",
 266:                         ha="center",
 267:                         va="bottom",
 268:                         fontsize=6.5,
 269:                         rotation=90,
 270:                     )
 271:
```
**Giải thích từng dòng:**

- : Định nghĩa `plot_e4_false_alarms` nhận danh sách 24 dòng ô `cell_rows`, ngưỡng tham chiếu `dld_reference` (`0.104`), đường dẫn `out_pdf` và tùy chọn `out_png` (mặc định tự đổi đuôi `.pdf` sang `.png` tại ). Tự động tạo thư mục cha `mkdir(parents=True, exist_ok=True)` để không bao giờ lỗi thiếu thư mục `figs/`.
- ** (`norm_levels`, `noise_styles`)**: Cố định trục hoành 4 bậc `("N0", "N1", "N2", "N3")` và bảng cấu hình hiển thị cho 3 mức nhiễu: mỗi tuple gồm `(mã Z, nhãn chú giải, mã màu Tableau thân thiện người mù màu, họa tiết gạch chéo hatch, độ dịch ngang offset)` với `offset = -0.25, 0.0, +0.25` khớp khít với độ rộng cột `width = 0.25`.
- ** (`lookup`)**: Lập chỉ mục từ điển $O(1)$ theo bộ ba khóa `(oracle, noise_level, norm_level)` để không phụ thuộc thứ tự dòng trong `cell_rows`.
- : Tạo khung hình 2 panel cạnh nhau (`1x2`, `figsize=(7.4, 2.75)` tối ưu vừa khít độ rộng trang in học thuật CCIS/LNCS) dùng chung trục tung `sharey=True`: panel trái cho `"MR Suite (MR1-MR5)"`, panel phải cho `"B2 (DLD-Style Surface UI)"`.
- : Với từng mức nhiễu `Z0/Z1/Z2`, gom 4 tỷ lệ `rate` cùng hai mảng độ lệch âm/dương `err_low = max(0.0, rate - ci_lo)` và `err_high = max(0.0, ci_hi - rate)` (dùng `max(0.0, ...)` để chống sai số dấu phẩy động âm cực nhỏ quanh biên `0.0` hoặc `1.0` khiến Matplotlib báo lỗi `ValueError: 'yerr' must not contain negative values`).
- : Vẽ cụm cột nhóm `ax.bar(...)` với `yerr=[err_low, err_high]`, viền tối `#222222` và họa tiết `hatch` (`None`, `"//"`, `".."`) để in đen trắng trên giấy vẫn phân biệt rõ 3 mức nhiễu. Vòng lặp  ghi nhãn phần trăm xoay dọc `90°` ngay phía trên mũ râu sai số `max(rate, ci_hi) + 0.025` cho các cột có `rate > 0.0`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Thanh sai số bất đối xứng `yerr=[err_low, err_high]` và kết hợp Màu + Hatch):**
>
> - Khác với khoảng Wald đối xứng quanh $\hat{p}$, **khoảng điểm Wilson bất đối xứng rõ rệt khi $\hat{p}$ tiến gần biên**: tại `rate = 0.0` (`N3`), nhánh dưới bằng `0.0` còn nhánh trên vươn lên `+0.0095`; ngược lại tại `rate = 1.0`, nhánh trên bằng `0.0` còn nhánh dưới kéo xuống `-0.0095`. Truyền ma trận 2 hàng `[err_low, err_high]` cho `yerr` giúp hiển thị chính xác râu cận trên `[0, 0.95%]` ngay tại cột có chiều cao bằng `0`!
> - Kết hợp đồng thời bảng màu tương phản cao (`#4c78a8`, `#f58518`, `#e45756`) với họa tiết gạch `hatch` (`None`, `"//"`, `".."`) đáp ứng chuẩn xuất bản học thuật CCIS/LNCS khi bài báo được in grayscale.

##### Phần 4B — Đường Chuẩn DLD `10.4%`, Xuất PDF Tất định & Khởi tạo `plot_e4_component_ablation` 

[Nguồn hiện hành exp/plots.py L272–L352](../../exp/plots.py#L272-L352)


```python
 272:         ax.axhline(
 273:             dld_reference,
 274:             color="#222222",
 275:             linestyle="--",
 276:             linewidth=1.1,
 277:             label=f"DLD Reference ({dld_reference:.1%})",
 278:         )
 279:         ax.set_title(panel_title, fontsize=10.5)
 280:         ax.set_xticks(x)
 281:         ax.set_xticklabels(norm_levels, fontsize=9.0)
 282:         ax.set_xlabel("Normalization Level", fontsize=9.5)
 283:         ax.set_ylim(0.0, 1.15)
 284:         ax.yaxis.grid(True, linestyle="--", alpha=0.45)
 285:         ax.set_axisbelow(True)
 286:         ax.spines["top"].set_visible(False)
 287:         ax.spines["right"].set_visible(False)
 288:
 289:     axes[0].set_ylabel("False-Alarm Rate (Golden Workflows A & B)", fontsize=9.5)
 290:     handles, labels = axes[0].get_legend_handles_labels()
 291:     fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, fontsize=8.5, frameon=True)
 292:     fig.suptitle("E4 (RQ4): False Alarms vs. Normalization (N0-N3) and Noise (Z0-Z2)", fontsize=11, y=0.995)
 293:     fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.89))
 294:     fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
 295:     fig.savefig(out_png, format="png", dpi=300)
 296:     plt.close(fig)
 297:     return out_pdf, out_png
 298:
 299:
 300: def plot_e4_component_ablation(
 301:     ablation_rows: list[dict[str, Any]],
 302:     dld_reference: float,
 303:     out_pdf: Path,
 304:     out_png: Path | None = None,
 305: ) -> tuple[Path, Path]:
 306:     """Render 1x2 leave-one-out normalization ablation chart across Z0-Z2 with 95% Wilson CIs."""
 307:     if out_png is None:
 308:         out_png = out_pdf.with_suffix(".png")
 309:     out_pdf.parent.mkdir(parents=True, exist_ok=True)
 310:     out_png.parent.mkdir(parents=True, exist_ok=True)
 311:
 312:     profiles: tuple[tuple[str, str], ...] = (
 313:         ("N3_no_timestamps", "-Timestamps"),
 314:         ("N3_no_ids", "-IDs/Inv."),
 315:         ("N3_no_tokens", "-Tok./Nonce"),
 316:         ("N3_no_unordered", "-Unordered"),
 317:         ("N3", "Full N3"),
 318:     )
 319:     noise_styles: tuple[tuple[str, str, str, str | None, float], ...] = (
 320:         ("Z0", "Z0 (No Noise)", "#4c78a8", None, -0.25),
 321:         ("Z1", "Z1 (Moderate Noise)", "#f58518", "//", 0.0),
 322:         ("Z2", "Z2 (Strong Noise)", "#e45756", "..", 0.25),
 323:     )
 324:
 325:     lookup: dict[tuple[str, str, str], dict[str, Any]] = {
 326:         (str(r["oracle"]), str(r["noise_level"]), str(r["norm_profile"])): r
 327:         for r in ablation_rows
 328:     }
 329:
 330:     fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), sharey=True)
 331:     x = np.arange(len(profiles), dtype=float)
 332:     width = 0.25
 333:
 334:     for ax, (oracle, panel_title) in zip(
 335:         axes,
 336:         (("MR", "MR Suite (MR1-MR5)"), ("B2", "B2 (DLD-Style Surface UI)")),
 337:     ):
 338:         for z_code, z_label, color, hatch, offset in noise_styles:
 339:             rates: list[float] = []
 340:             err_low: list[float] = []
 341:             err_high: list[float] = []
 342:             ci_highs: list[float] = []
 343:             for p_code, _ in profiles:
 344:                 row = lookup[(oracle, z_code, p_code)]
 345:                 rate = float(row["false_alarm_rate"])
 346:                 ci_lo = float(row["wilson_ci_low"])
 347:                 ci_hi = float(row["wilson_ci_high"])
 348:                 rates.append(rate)
 349:                 ci_highs.append(ci_hi)
 350:                 err_low.append(max(0.0, rate - ci_lo))
 351:                 err_high.append(max(0.0, ci_hi - rate))
 352:
```
**Giải thích từng dòng:**

- : Vẽ đường tham chiếu nằm ngang nét đứt `ax.axhline(dld_reference, ...)` tại `y = 0.104` (`"DLD Ref. (10.4%)"`); đặt giới hạn trục tung `ylim(0.0, 1.24)` để chừa khoảng không thoáng cho nhãn xoay dọc `100%` ở đỉnh cột không chạm khung trên; bật lưới ngang mờ phía dưới cột (`set_axisbelow(True)`) và ẩn hai đường khung thừa trên/phải.
- : Đặt nhãn trục tung `"False-Alarm Rate"`, gom 4 mục chú giải (`Z0`, `Z1`, `Z2`, `DLD Ref.`) trải thành 1 hàng ngang 4 cột ở đỉnh hình (`ncol=4`), căn lề `tight_layout`, xuất đồng thời bản vector `PDF` (xóa dấu thời gian `metadata={"CreationDate": None}`) và ảnh raster `PNG` `300 DPI`, đóng `plt.close(fig)` giải phóng RAM rồi trả về `(out_pdf, out_png)`.
- ** (`plot_e4_component_ablation` — phần chuẩn bị dữ liệu)**: Nhận danh sách 48 dòng từ `tables/e4_component_ablation.csv`, chọn 5 hồ sơ đối chiếu trực tiếp trên trục hoành gồm 4 cấu hình tắt đơn lẻ (`-Timestamps`, `-IDs/Inv.`, `-Tok./Nonce`, `-Unordered`) đặt cạnh mốc chuẩn `Full N3` ở bên phải cùng; lập bảng tra cứu `lookup` theo khóa `(oracle, noise_level, norm_profile)`.
- : Dựng khung 2 panel `1x2` (`figsize=(7.6, 2.85)`) và trích xuất `rates`, `ci_highs`, `err_low`, `err_high` cho từng tổ hợp `(oracle, Z, profile)`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Truyền `metadata={"CreationDate": None}` khi xuất PDF tại  và ):**
>
> - Mặc định, trình xuất PDF của Matplotlib nhúng giờ hệ thống thực lúc chạy lệnh vào trường `/CreationDate` bên trong header nhị phân của tệp `.pdf`, khiến mỗi lần chạy lại `make e4` lại làm bẩn `git status` dù biểu đồ không đổi một điểm ảnh nào! Đặt `metadata={"CreationDate": None}` giúp tệp PDF xuất ra **tái lập nhị phân ổn định**, giữ kho git sạch tuyệt đối.

##### Phần 4C — Vẽ Cột Leave-One-Out, Đường Chuẩn DLD & Xuất Tệp `e4_component_ablation` 

[Nguồn hiện hành exp/plots.py L353–L403](../../exp/plots.py#L353-L403)


```python
 353:             bars = ax.bar(
 354:                 x + offset,
 355:                 rates,
 356:                 width,
 357:                 yerr=[err_low, err_high],
 358:                 capsize=2.5,
 359:                 label=z_label,
 360:                 color=color,
 361:                 edgecolor="#222222",
 362:                 linewidth=0.6,
 363:                 hatch=hatch,
 364:                 error_kw={"elinewidth": 0.9, "ecolor": "#222222"},
 365:             )
 366:             for bar, rate, ci_hi in zip(bars, rates, ci_highs):
 367:                 if rate > 0.0:
 368:                     ax.text(
 369:                         bar.get_x() + bar.get_width() / 2.0,
 370:                         max(rate, ci_hi) + 0.02,
 371:                         f"{rate:.0%}",
 372:                         ha="center",
 373:                         va="bottom",
 374:                         fontsize=6.5,
 375:                         rotation=90,
 376:                     )
 377:
 378:         ax.axhline(
 379:             dld_reference,
 380:             color="#222222",
 381:             linestyle="--",
 382:             linewidth=1.1,
 383:             label=f"DLD Reference ({dld_reference:.1%})",
 384:         )
 385:         ax.set_title(panel_title, fontsize=10.5)
 386:         ax.set_xticks(x)
 387:         ax.set_xticklabels([lbl for _, lbl in profiles], fontsize=8.5)
 388:         ax.set_xlabel("Normalization Ablation Profile", fontsize=9.5)
 389:         ax.set_ylim(0.0, 1.15)
 390:         ax.yaxis.grid(True, linestyle="--", alpha=0.45)
 391:         ax.set_axisbelow(True)
 392:         ax.spines["top"].set_visible(False)
 393:         ax.spines["right"].set_visible(False)
 394:
 395:     axes[0].set_ylabel("False-Alarm Rate (Golden Workflows A & B)", fontsize=9.5)
 396:     handles, labels = axes[0].get_legend_handles_labels()
 397:     fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, fontsize=8.5, frameon=True)
 398:     fig.suptitle("E4 Component-Wise Normalization Ablation (Leave-One-Out vs. Full N3)", fontsize=11, y=0.995)
 399:     fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.89))
 400:     fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
 401:     fig.savefig(out_png, format="png", dpi=300)
 402:     plt.close(fig)
 403:     return out_pdf, out_png
```
**Giải thích từng dòng:**

- : Vẽ 5 nhóm cột Leave-One-Out vs. `Full N3` kèm râu sai số Wilson 95% và ghi nhãn phần trăm (`100%`, `97%`, `60%`, `40%`, `33%`, `23%`, `13%`, ...) trên từng cột khác không, dùng trực tiếp danh sách `ci_highs` đã lưu sẵn ở vòng lặp trước (tránh phải tra lại `lookup`).
- : Kẻ đường ngưỡng `DLD Ref. (10.4%)`, gắn nhãn trục hoành nghiêng nhẹ `rotation=12, ha="right"` để 5 nhãn không bao giờ đè nhau trong khung cột hẹp của bài báo, và định dạng trục đồng nhất với biểu đồ 24 ô chính.
- : Tạo chú giải chung 4 cột ở đỉnh khung, xuất cặp tệp `figs/e4_component_ablation.pdf` và `.png` không dấu thời gian, đóng figure và trả về đường dẫn.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Vì sao phải có biểu đồ thứ hai `plot_e4_component_ablation` bên cạnh `plot_e4_false_alarms`?):**
>
> - Trên biểu đồ tích lũy `plot_e4_false_alarms` (`N0 → N1 → N2 → N3`), panel trái của `MR` đứng phẳng ở mức `100%` suốt từ `N0` đến `N2` rồi mới rơi thẳng đứng về `0%` tại `N3` (do `session_token` và `nonce` chỉ được lọc ở bước cuối nên che khuất tác dụng của `N1` và `N2`). Nhìn riêng biểu đồ đầu, độc giả rất dễ hiểu nhầm rằng `N1` và `N2` vô tác dụng trên `MR`!
> - Đặt `plot_e4_component_ablation` ngay bên cạnh làm lộ rõ sự thật: khi đang ở `Full N3` (`0%`) mà rút lẻ từng viên gạch ra (`-Timestamps`, `-IDs/Inv.`, `-Tok./Nonce`, `-Unordered`), cột đỏ `Z2` ở cả 4 vị trí đều vọt thẳng lên trên vạch đứt `10.4%` (`97.50%–100%` ở `MR`, `12.75%–100%` ở `B2`), chứng minh trực quan rằng **bốn viên gạch đều chịu lực thật sự**.

---

### 5.3. Tầng 3 (Đỉnh) — Nhạc trưởng Thực nghiệm E4 (`exp/e4.py`)

#### File 5: `exp/e4.py` (976 dòng)

Liên kết nguồn: [`../exp/e4.py`](../../exp/e4.py) *(Đến thời điểm này, toàn bộ các thành phần tầng dưới mà `exp/e4.py` gọi tới — gồm `VALID_NOISE_LEVELS`, `make_noisy_factories` ở `mr/noise.py`, `VALID_NORM_LEVELS`, `VALID_NORM_PROFILES`, `classify_spurious_diff_components` ở `mr/normalize.py`, và `plot_e4_false_alarms`, `plot_e4_component_ablation` ở `exp/plots.py` — đều đã được giải phẫu trọn vẹn ở Tầng 1 và Tầng 2.)*

##### Phần 5A — Import Tầng Đáy & Khai báo Lược đồ Cột cho 3 Bảng Chính của E4 

[Nguồn hiện hành exp/e4.py L1–L122](../../exp/e4.py#L1-L122)


```python
   1: """Experiment E4 (RQ4): False-alarm rate, flakiness, and N0-N3 safety check under noise Z0-Z2."""
   2:
   3: from __future__ import annotations
   4:
   5: import argparse
   6: import csv
   7: import math
   8: from pathlib import Path
   9: import time
  10: from typing import Any
  11:
  12: from scipy import stats as scipy_stats
  13: import yaml
  14:
  15: from base.baselines import check_b2_dld_style, execute_mr_schedule
  16: from exp.plots import plot_e4_component_ablation, plot_e4_false_alarms
  17: from exp.schema import RunRecord, rewrite_runs_csv_for_exp
  18: from exp.stats import (
  19:     exact_mcnemar_test,
  20:     holm_step_down,
  21:     paired_proportion_diff_ci,
  22:     two_proportion_z_test,
  23:     wilson_ci,
  24: )
  25: from gen.cuts import validate_cuts_against_config
  26: from gen.inputs import generate_inputs
  27: from gen.schedules import InterruptionSchedule, generate_s1_schedules
  28: from mr.noise import VALID_NOISE_LEVELS, make_noisy_factories
  29: from mr.normalize import (
  30:     VALID_NORM_LEVELS,
  31:     VALID_NORM_PROFILES,
  32:     classify_spurious_diff_components,
  33: )
  34: from mut.filter import screen_all_mutants
  35:
  36: ORACLES: tuple[str, ...] = ("MR", "B2")
  37:
  38: E4_TABLE_COLUMNS: tuple[str, ...] = (
  39:     "oracle",
  40:     "noise_level",
  41:     "norm_level",
  42:     "n_schedules_a",
  43:     "false_alarms_a",
  44:     "fa_rate_a",
  45:     "n_schedules_b",
  46:     "false_alarms_b",
  47:     "fa_rate_b",
  48:     "n_schedules_total",
  49:     "false_alarms_total",
  50:     "false_alarm_rate",
  51:     "wilson_ci_low",
  52:     "wilson_ci_high",
  53:     "below_dld_10_4_pct",
  54:     "mean_spurious_fields",
  55:     "flaky_same_seed_flips",
  56:     "flaky_same_seed_rate",
  57:     "flaky_env_resample_flips",
  58:     "flaky_env_resample_rate",
  59: )
  60:
  61: E4_STATS_COLUMNS: tuple[str, ...] = (
  62:     "family",
  63:     "comparison",
  64:     "test_method",
  65:     "oracle",
  66:     "noise_level",
  67:     "norm_level",
  68:     "k1",
  69:     "n1",
  70:     "rate1",
  71:     "k2_or_ref",
  72:     "n2",
  73:     "rate2_or_ref",
  74:     "diff_rate",
  75:     "ci_low",
  76:     "ci_high",
  77:     "mcnemar_b",
  78:     "mcnemar_c",
  79:     "z_stat",
  80:     "p_value",
  81:     "p_value_holm",
  82:     "significant_005",
  83: )
  84:
  85: E4_SAFETY_COLUMNS: tuple[str, ...] = (
  86:     "mutant_id",
  87:     "operator_id",
  88:     "workflow",
  89:     "fault_class",
  90:     "noise_level",
  91:     "n0_killed",
  92:     "n0_runs_to_kill",
  93:     "n0_mr_violated",
  94:     "n0_diff_fields",
  95:     "n0_noise_polluted",
  96:     "n3_killed",
  97:     "n3_runs_to_kill",
  98:     "n3_mr_violated",
  99:     "n3_diff_fields",
 100:     "golden_same_sched_n3_fa",
 101:     "biz_fault_attributed",
 102:     "independent_contract",
 103:     "independent_diff_fields",
 104:     "independent_clock_seed",
 105:     "independent_noise_seed",
 106:     "masked_by_n3",
 107: )
 108:
 109: E4_MASKING_SUMMARY_COLUMNS: tuple[str, ...] = (
 110:     "noise_level",
 111:     "n_mutants",
 112:     "genuine_detected",
 113:     "masked_count",
 114:     "fault_masking_rate",
 115:     "masking_wilson_ci_low",
 116:     "masking_wilson_ci_high",
 117:     "n0_noise_polluted_count",
 118:     "golden_mr_n3_fa_rate",
 119:     "golden_mr_n3_fa_ci_low",
 120:     "golden_mr_n3_fa_ci_high",
 121: )
 122:
```

Safety check dùng đủ 34 mutant ở Z0, Z1 và Z2, tạo 102 tổ hợp và 204 dòng N0/N3. Không còn lấy `valid_mutants[::2]`. Tại lịch N3 phát hiện lỗi, chạy golden cùng lịch/seed và phát lại bằng hợp đồng độc lập từ `mut/independent_oracle.py`. Chỉ ghi nhận lỗi thật khi có trường sai lệch chung với oracle độc lập và golden không báo động giả. `masked_by_n3 = 1 - genuine_detected`, không suy từ riêng phán quyết N0. Bảng lưu `independent_contract`, `independent_diff_fields`, `independent_clock_seed`, `independent_noise_seed`. Log chọn `n0_sched` hoặc `kill_sched` đúng theo cấp N. Tổng E4 là 9.804 dòng.

##### Phần 5B — Lược đồ Bảng Tách Thành phần 26 Cột, `_PROFILE_METADATA`, Tiện ích I/O & Kiểm định $z$ Một Mẫu 

[Nguồn hiện hành exp/e4.py L123–L191](../../exp/e4.py#L123-L191)


```python
 123: E4_COMPONENT_ABLATION_COLUMNS: tuple[str, ...] = (
 124:     "oracle",
 125:     "noise_level",
 126:     "norm_profile",
 127:     "profile_kind",
 128:     "ablation_target",
 129:     "n_schedules_a",
 130:     "false_alarms_a",
 131:     "fa_rate_a",
 132:     "n_schedules_b",
 133:     "false_alarms_b",
 134:     "fa_rate_b",
 135:     "n_schedules_total",
 136:     "false_alarms_total",
 137:     "false_alarm_rate",
 138:     "wilson_ci_low",
 139:     "wilson_ci_high",
 140:     "below_dld_10_4_pct",
 141:     "ts_trigger_rate",
 142:     "id_trigger_rate",
 143:     "token_trigger_rate",
 144:     "unordered_trigger_rate",
 145:     "mean_spurious_fields",
 146:     "flaky_same_seed_flips",
 147:     "flaky_same_seed_rate",
 148:     "flaky_env_resample_flips",
 149:     "flaky_env_resample_rate",
 150: )
 151:
 152: _PROFILE_METADATA: dict[str, tuple[str, str]] = {
 153:     "N0": ("cumulative", "none"),
 154:     "N1": ("cumulative", "timestamps"),
 155:     "N2": ("cumulative", "timestamps+ids"),
 156:     "N3": ("cumulative", "full"),
 157:     "N3_no_timestamps": ("leave_one_out", "timestamps"),
 158:     "N3_no_ids": ("leave_one_out", "ids_invoices"),
 159:     "N3_no_tokens": ("leave_one_out", "tokens_nonces"),
 160:     "N3_no_unordered": ("leave_one_out", "unordered_lists"),
 161: }
 162:
 163:
 164: def _load_config(config_path: Path) -> dict[str, Any]:
 165:     if not config_path.exists():
 166:         raise FileNotFoundError(f"Config file not found: {config_path}")
 167:     with config_path.open("r", encoding="utf-8") as handle:
 168:         data = yaml.safe_load(handle)
 169:     if not isinstance(data, dict):
 170:         raise ValueError(f"Invalid YAML structure in {config_path}")
 171:     return data
 172:
 173:
 174: def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
 175:     path.parent.mkdir(parents=True, exist_ok=True)
 176:     with path.open("w", newline="", encoding="utf-8") as handle:
 177:         writer = csv.writer(handle)
 178:         writer.writerow(columns)
 179:         writer.writerows(rows)
 180:
 181:
 182: def _one_proportion_less_z_test(k: int, n: int, p0: float) -> tuple[float, float]:
 183:     """One-sample score z-test testing H1: p < p0."""
 184:     if n <= 0 or not (0.0 < p0 < 1.0):
 185:         raise ValueError(f"Invalid inputs n={n}, p0={p0}")
 186:     p_hat = k / float(n)
 187:     se = math.sqrt(p0 * (1.0 - p0) / float(n))
 188:     z = (p_hat - p0) / se
 189:     p_val = float(scipy_stats.norm.cdf(z))
 190:     return (float(z), min(1.0, max(0.0, p_val)))
 191:
```
**Giải thích từng dòng:**

- ** (`E4_COMPONENT_ABLATION_COLUMNS`)**: Mở rộng lược đồ 20 cột của `e4.csv` lên **26 cột** cho [`../tables/e4_component_ablation.csv`](../../tables/e4_component_ablation.csv), bổ sung 2 cột phân loại hồ sơ (`profile_kind`, `ablation_target`) và 4 cột tỷ lệ kích hoạt từng nguồn nhiễu (`ts_trigger_rate`, `id_trigger_rate`, `token_trigger_rate`, `unordered_trigger_rate`).
- ** (`_PROFILE_METADATA`)**: Gắn nhãn ngữ nghĩa `(loại_hồ_sơ, mục_tiêu_lọc_hoặc_tắt)` cho cả 8 hồ sơ chuẩn hóa (`"cumulative"` cho `N0..N3`, `"leave_one_out"` cho `N3_no_*`).
- ** (`_load_config`, `_write_csv`)**: Đọc an toàn tệp YAML qua `yaml.safe_load` (kiểm tra sự tồn tại và kiểu `dict`) và ghi tệp CSV chuẩn UTF-8 với `newline=""` (tránh chèn dòng trống kép trên Windows).
- ** (`_one_proportion_less_z_test`)**: Cài đặt chính xác công thức kiểm định $z$ điểm một mẫu một phía $H_1: p < p_0$:
  - : Chặn miền tham số suy biến `n <= 0` hoặc `p0` nằm ngoài `(0, 1)`.
  - : Tính $\hat{p} = k / n$, sai số chuẩn dưới giả thuyết không $\mathrm{SE}_0 = \sqrt{p_0(1 - p_0) / n}$ và trị thống kê $z = (\hat{p} - p_0) / \mathrm{SE}_0$.
  - : Lấy xác suất đuôi trái $p = \Phi(z) = \texttt{scipy\_stats.norm.cdf}(z)$ kẹp an toàn trong `[0.0, 1.0]`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Dùng sai số chuẩn dưới $H_0$ `sqrt(p0*(1-p0)/n)` trong kiểm định một mẫu):**
>
> - Nếu dùng sai số chuẩn ước lượng từ mẫu $\sqrt{\hat{p}(1-\hat{p})/n}$, ngay tại các ô `N3` nơi $k = 0 \Rightarrow \hat{p} = 0$, mẫu số sẽ biến thành `0.0` gây lỗi chia cho không `ZeroDivisionError`! Kiểm định điểm (*score z-test*) tính phương sai tại giá trị biên của giả thuyết không $p_0 = 0.104$, vừa hoàn toàn chính xác về mặt lý thuyết thống kê tiệm cận (khớp đối ngẫu với khoảng tin cậy điểm Wilson!), vừa không bao giờ suy biến khi $k = 0$.

##### Phần 5C — Thực thi Lịch Đơn trên Bản Chuẩn `_run_golden_schedule` & Vòng lặp 3 Lượt/Lịch trong `_evaluate_norm_cell` 

[Nguồn hiện hành exp/e4.py L192–L280](../../exp/e4.py#L192-L280)


```python
 192:
 193: def _run_golden_schedule(
 194:     oracle: str,
 195:     sched: InterruptionSchedule,
 196:     noise_level: str,
 197:     norm_level: str,
 198:     noise_seed: int,
 199: ) -> tuple[int, str, list[str], float]:
 200:     bf, sf = make_noisy_factories(noise_level, noise_seed)
 201:     t0 = time.perf_counter()
 202:     if oracle == "MR":
 203:         res = execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level)
 204:     elif oracle == "B2":
 205:         res = check_b2_dld_style(
 206:             workflow_id=sched.workflow_id,
 207:             input_data=sched.input_data,
 208:             cut_k=sched.cut_chain[0],
 209:             clock_seed=sched.clock_seed,
 210:             backend_factory=bf,
 211:             session_factory=sf,
 212:             norm_level=norm_level,
 213:         )
 214:     else:
 215:         raise ValueError(f"Unsupported E4 oracle: {oracle!r}")
 216:     elapsed_ms = (time.perf_counter() - t0) * 1000.0
 217:     return res.killed, res.mr_violated, res.diff_fields, elapsed_ms
 218:
 219:
 220: def _evaluate_norm_cell(
 221:     oracle: str,
 222:     noise_level: str,
 223:     norm_profile: str,
 224:     schedules_by_wf: dict[str, list[InterruptionSchedule]],
 225:     base_seed: int,
 226:     n_per_wf: int,
 227:     dld_ref: float,
 228:     record_runs: bool,
 229: ) -> tuple[dict[str, Any], dict[str, Any], list[RunRecord], list[int]]:
 230:     """Evaluate one (oracle, noise_level, norm_profile) cell and return (cell_row, ablation_row, run_records, alarm_vec)."""
 231:     fa_by_wf: dict[str, int] = {"A": 0, "B": 0}
 232:     same_seed_flips = 0
 233:     env_resample_flips = 0
 234:     spurious_field_counts: list[int] = []
 235:     comp_counts: dict[str, int] = {
 236:         "timestamps": 0,
 237:         "ids_invoices": 0,
 238:         "tokens_nonces": 0,
 239:         "unordered_lists": 0,
 240:     }
 241:     records: list[RunRecord] = []
 242:     alarm_vec: list[int] = []
 243:
 244:     for wf_idx, wf in enumerate(("A", "B")):
 245:         wf_offset = wf_idx * 1000
 246:         for idx, sched in enumerate(schedules_by_wf[wf]):
 247:             noise_seed = base_seed + 900_000 + wf_offset + idx * 17
 248:             k1, mr_v, diffs, elapsed_ms = _run_golden_schedule(
 249:                 oracle=oracle,
 250:                 sched=sched,
 251:                 noise_level=noise_level,
 252:                 norm_level=norm_profile,
 253:                 noise_seed=noise_seed,
 254:             )
 255:             fa_by_wf[wf] += k1
 256:             alarm_vec.append(int(k1))
 257:             spurious_field_counts.append(len(diffs))
 258:             for comp in classify_spurious_diff_components(diffs):
 259:                 comp_counts[comp] += 1
 260:
 261:             k_same, _, _, _ = _run_golden_schedule(
 262:                 oracle=oracle,
 263:                 sched=sched,
 264:                 noise_level=noise_level,
 265:                 norm_level=norm_profile,
 266:                 noise_seed=noise_seed,
 267:             )
 268:             if k_same != k1:
 269:                 same_seed_flips += 1
 270:
 271:             k_env, _, _, _ = _run_golden_schedule(
 272:                 oracle=oracle,
 273:                 sched=sched,
 274:                 noise_level=noise_level,
 275:                 norm_level=norm_profile,
 276:                 noise_seed=noise_seed + 500_000,
 277:             )
 278:             if k_env != k1:
 279:                 env_resample_flips += 1
 280:
```

Mỗi ô dùng 200 lịch A và 200 lịch B. `alarm_vec` giữ phán quyết từng lịch để ghép cặp các cấu hình N. Chạy lại cùng seed kiểm tra tính tất định, đổi seed nhiễu kiểm tra độ nhạy môi trường. Tỷ lệ báo động giả và CI Wilson có mẫu số 400. E4 gồm 24 ô chính và 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out), không nhân đôi chúng thành số quan sát độc lập của một ô.

##### Phần 5D — Đóng gói `RunRecord`, Tổng hợp Thống kê Wilson 95% CI & Hai Chốt chặn Bất biến Ô 

[Nguồn hiện hành exp/e4.py L281–L375](../../exp/e4.py#L281-L375)


```python
 281:             if record_runs:
 282:                 records.append(
 283:                     RunRecord(
 284:                         exp="E4",
 285:                         workflow=wf,
 286:                         mutant_id="",
 287:                         config=oracle,
 288:                         strategy="S1",
 289:                         seed=noise_seed,
 290:                         schedule_id=sched.schedule_id,
 291:                         cut_k=",".join(str(k) for k in sched.cut_chain),
 292:                         cut_class=sched.cut_class,
 293:                         n_interrupts=sched.n_interrupts,
 294:                         killed=k1,
 295:                         mr_violated=mr_v,
 296:                         diff_fields=";".join(diffs),
 297:                         runs_to_kill=1 if k1 else 0,
 298:                         time_ms=elapsed_ms,
 299:                         norm_level=norm_profile,
 300:                         noise_level=noise_level,
 301:                     )
 302:                 )
 303:
 304:     n_total = n_per_wf * 2
 305:     fa_total = fa_by_wf["A"] + fa_by_wf["B"]
 306:     fa_rate = fa_total / float(n_total)
 307:     ci_lo, ci_hi = wilson_ci(fa_total, n_total, confidence=0.95)
 308:     below_dld = int(fa_rate < dld_ref and ci_hi < dld_ref)
 309:     mean_spurious = round(sum(spurious_field_counts) / float(n_total), 3)
 310:     same_rate = round(same_seed_flips / float(n_total), 4)
 311:     env_rate = round(env_resample_flips / float(n_total), 4)
 312:
 313:     cell_row = {
 314:         "oracle": oracle,
 315:         "noise_level": noise_level,
 316:         "norm_level": norm_profile,
 317:         "n_schedules_a": n_per_wf,
 318:         "false_alarms_a": fa_by_wf["A"],
 319:         "fa_rate_a": round(fa_by_wf["A"] / float(n_per_wf), 4),
 320:         "n_schedules_b": n_per_wf,
 321:         "false_alarms_b": fa_by_wf["B"],
 322:         "fa_rate_b": round(fa_by_wf["B"] / float(n_per_wf), 4),
 323:         "n_schedules_total": n_total,
 324:         "false_alarms_total": fa_total,
 325:         "false_alarm_rate": round(fa_rate, 4),
 326:         "wilson_ci_low": round(ci_lo, 4),
 327:         "wilson_ci_high": round(ci_hi, 4),
 328:         "below_dld_10_4_pct": below_dld,
 329:         "mean_spurious_fields": mean_spurious,
 330:         "flaky_same_seed_flips": same_seed_flips,
 331:         "flaky_same_seed_rate": same_rate,
 332:         "flaky_env_resample_flips": env_resample_flips,
 333:         "flaky_env_resample_rate": env_rate,
 334:     }
 335:     profile_kind, ablation_target = _PROFILE_METADATA[norm_profile]
 336:     ablation_row = {
 337:         "oracle": oracle,
 338:         "noise_level": noise_level,
 339:         "norm_profile": norm_profile,
 340:         "profile_kind": profile_kind,
 341:         "ablation_target": ablation_target,
 342:         "n_schedules_a": n_per_wf,
 343:         "false_alarms_a": fa_by_wf["A"],
 344:         "fa_rate_a": cell_row["fa_rate_a"],
 345:         "n_schedules_b": n_per_wf,
 346:         "false_alarms_b": fa_by_wf["B"],
 347:         "fa_rate_b": cell_row["fa_rate_b"],
 348:         "n_schedules_total": n_total,
 349:         "false_alarms_total": fa_total,
 350:         "false_alarm_rate": cell_row["false_alarm_rate"],
 351:         "wilson_ci_low": cell_row["wilson_ci_low"],
 352:         "wilson_ci_high": cell_row["wilson_ci_high"],
 353:         "below_dld_10_4_pct": below_dld,
 354:         "ts_trigger_rate": round(comp_counts["timestamps"] / float(n_total), 4),
 355:         "id_trigger_rate": round(comp_counts["ids_invoices"] / float(n_total), 4),
 356:         "token_trigger_rate": round(comp_counts["tokens_nonces"] / float(n_total), 4),
 357:         "unordered_trigger_rate": round(comp_counts["unordered_lists"] / float(n_total), 4),
 358:         "mean_spurious_fields": mean_spurious,
 359:         "flaky_same_seed_flips": same_seed_flips,
 360:         "flaky_same_seed_rate": same_rate,
 361:         "flaky_env_resample_flips": env_resample_flips,
 362:         "flaky_env_resample_rate": env_rate,
 363:     }
 364:
 365:     if same_seed_flips != 0:
 366:         raise AssertionError(
 367:             f"Non-deterministic same-seed flakiness in E4 cell ({oracle}, {noise_level}, {norm_profile})"
 368:         )
 369:     if norm_profile == "N3" and fa_total != 0:
 370:         raise AssertionError(
 371:             f"Expected 0 false alarms under N3 for ({oracle}, {noise_level}), got {fa_total}"
 372:         )
 373:
 374:     return cell_row, ablation_row, records, alarm_vec
 375:
```

Mỗi ô dùng 200 lịch A và 200 lịch B. `alarm_vec` giữ phán quyết từng lịch để ghép cặp các cấu hình N. Chạy lại cùng seed kiểm tra tính tất định, đổi seed nhiễu kiểm tra độ nhạy môi trường. Tỷ lệ báo động giả và CI Wilson có mẫu số 400. E4 gồm 24 ô chính và 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out), không nhân đôi chúng thành số quan sát độc lập của một ô.

##### Phần 5E — Kiểm định Họ Hai Tỷ lệ Gộp `_run_paired_mcnemar_family` & Khởi tạo Lịch Cách ly Seed trong `run_e4` 

[Nguồn hiện hành exp/e4.py L376–L489](../../exp/e4.py#L376-L489)


```python
 376:
 377: def _run_paired_mcnemar_family(
 378:     family: str,
 379:     pairs: list[tuple[str, str, str, str, dict[str, Any], dict[str, Any], list[int], list[int]]],
 380:     alternative: str = "greater",
 381: ) -> list[dict[str, Any]]:
 382:     """Run paired Exact McNemar + Newcombe 95% CI family on identical schedules with Holm correction."""
 383:     entries: list[dict[str, Any]] = []
 384:     pvals: list[float] = []
 385:     for comp_label, oracle, z_lvl, norm_label, row1, row2, vec1, vec2 in pairs:
 386:         mc_b, mc_c, mc_p = exact_mcnemar_test(vec1, vec2, alternative=alternative)
 387:         diff_r, ci_lo, ci_hi = paired_proportion_diff_ci(vec1, vec2, confidence=0.95)
 388:         z_stat, _ = two_proportion_z_test(
 389:             row1["false_alarms_total"],
 390:             row1["n_schedules_total"],
 391:             row2["false_alarms_total"],
 392:             row2["n_schedules_total"],
 393:             alternative=alternative,
 394:         )
 395:         pvals.append(mc_p)
 396:         entries.append(
 397:             {
 398:                 "family": family,
 399:                 "comparison": comp_label,
 400:                 "test_method": "exact_mcnemar",
 401:                 "oracle": oracle,
 402:                 "noise_level": z_lvl,
 403:                 "norm_level": norm_label,
 404:                 "k1": row1["false_alarms_total"],
 405:                 "n1": row1["n_schedules_total"],
 406:                 "rate1": row1["false_alarm_rate"],
 407:                 "k2_or_ref": row2["false_alarms_total"],
 408:                 "n2": row2["n_schedules_total"],
 409:                 "rate2_or_ref": row2["false_alarm_rate"],
 410:                 "diff_rate": round(diff_r, 4),
 411:                 "ci_low": round(ci_lo, 4),
 412:                 "ci_high": round(ci_hi, 4),
 413:                 "mcnemar_b": mc_b,
 414:                 "mcnemar_c": mc_c,
 415:                 "z_stat": round(z_stat, 4),
 416:                 "p_value": _format_p(mc_p),
 417:             }
 418:         )
 419:     for entry, p_adj in zip(entries, holm_step_down(pvals)):
 420:         entry["p_value_holm"] = _format_p(p_adj)
 421:         entry["significant_005"] = int(p_adj < 0.05)
 422:     return entries
 423:
 424:
 425: def _format_p(p: float) -> float:
 426:     return round(p, 8) if (p == 0.0 or p >= 1e-6) else float(f"{p:.6e}")
 427:
 428:
 429: def _evaluate_mutant_noisy_schedules(
 430:     spec: Any,
 431:     schedules: list[InterruptionSchedule],
 432:     noise_level: str,
 433:     norm_level: str,
 434:     base_noise_seed: int,
 435: ) -> tuple[int, int, str, list[str], InterruptionSchedule | None, int, float]:
 436:     """Run mutant across ``schedules`` under deterministic per-schedule noise until first kill."""
 437:     mut_bf, mut_sf = spec.make_factories()
 438:     t0 = time.perf_counter()
 439:     for run_idx, sched in enumerate(schedules, start=1):
 440:         noise_seed = base_noise_seed + (run_idx - 1) * 17
 441:         bf, sf = make_noisy_factories(
 442:             noise_level,
 443:             noise_seed,
 444:             base_backend_factory=mut_bf,
 445:             base_session_factory=mut_sf,
 446:         )
 447:         res = execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level)
 448:         if res.killed:
 449:             elapsed_ms = (time.perf_counter() - t0) * 1000.0
 450:             return 1, run_idx, res.mr_violated, res.diff_fields, sched, noise_seed, elapsed_ms
 451:     elapsed_ms = (time.perf_counter() - t0) * 1000.0
 452:     return 0, 0, "", [], None, 0, elapsed_ms
 453:
 454:
 455: def run_e4(
 456:     config_path: Path,
 457:     runs_out_path: Path,
 458:     tables_dir: Path,
 459:     figs_dir: Path,
 460: ) -> dict[str, Any]:
 461:     """Execute Experiment E4 (RQ4): 24-cell false alarms, flakiness, and N0-vs-N3 safety check."""
 462:     cfg = _load_config(config_path)
 463:     validate_cuts_against_config(cfg)
 464:
 465:     base_seed = int(cfg["base_seed"])
 466:     n_per_wf = int(cfg.get("e4_schedules_per_cell", 200))
 467:     if n_per_wf < 200:
 468:         raise ValueError(f"E4 requires >= 200 schedules per workflow/cell, got {n_per_wf}")
 469:
 470:     norm_levels = tuple(str(n) for n in cfg.get("normalization_levels", list(VALID_NORM_LEVELS)))
 471:     ablation_profiles = tuple(str(p) for p in cfg.get("e4_ablation_profiles", list(VALID_NORM_PROFILES)))
 472:     noise_levels = tuple(str(z) for z in cfg.get("noise_levels", list(VALID_NOISE_LEVELS)))
 473:     dld_ref = float(cfg.get("statistics", {}).get("dld_false_alarm_reference", 0.104))
 474:     budget = int(cfg.get("e2_max_runs_per_mutant", 300))
 475:
 476:     inputs_a = generate_inputs("A", 50, seed=base_seed + 4100)
 477:     inputs_b = generate_inputs("B", 50, seed=base_seed + 4200)
 478:
 479:     schedules_by_oracle: dict[str, dict[str, list[InterruptionSchedule]]] = {
 480:         "MR": {
 481:             "A": generate_s1_schedules("A", inputs_a, budget=n_per_wf, seed=base_seed + 4301),
 482:             "B": generate_s1_schedules("B", inputs_b, budget=n_per_wf, seed=base_seed + 4302),
 483:         },
 484:         "B2": {
 485:             "A": generate_s1_schedules("A", inputs_a, budget=n_per_wf, seed=base_seed + 4401, active_mrs=("B2",)),
 486:             "B": generate_s1_schedules("B", inputs_b, budget=n_per_wf, seed=base_seed + 4402, active_mrs=("B2",)),
 487:         },
 488:     }
 489:
```

Các so sánh cấu hình chuẩn hóa trên cùng lịch dùng Exact McNemar ghép cặp và CI Newcombe, kèm Holm theo họ. So sánh MR với B2 hiện dùng hai tập lịch khác nhau và kiểm định hai tỷ lệ, không được mô tả thành cặp lịch giống nhau. Mức DLD 10,4% chỉ là tham chiếu bối cảnh.

Lịch được chạy tuần tự đến lần phát hiện đầu tiên. Ngoài phán quyết và trường sai lệch, hàm trả cả lịch phát hiện và seed nhiễu thực tế. Các giá trị này phục vụ phát lại oracle độc lập và ghi đúng metadata cho N0/N3.

##### Phần 5F — Quét Lưới 24 Ô Tích lũy + 24 Ô Leave-One-Out & Kiểm chứng Tính Đơn điệu Hai Chiều 

[Nguồn hiện hành exp/e4.py L490–L548](../../exp/e4.py#L490-L548)


```python
 490:     e4_records: list[RunRecord] = []
 491:     cell_rows: list[dict[str, Any]] = []
 492:     cell_lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
 493:     ablation_lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
 494:     alarm_vec_lookup: dict[tuple[str, str, str], list[int]] = {}
 495:
 496:     for oracle in ORACLES:
 497:         for noise_level in noise_levels:
 498:             for norm_level in norm_levels:
 499:                 row, abl_row, cell_recs, alarm_vec = _evaluate_norm_cell(
 500:                     oracle=oracle,
 501:                     noise_level=noise_level,
 502:                     norm_profile=norm_level,
 503:                     schedules_by_wf=schedules_by_oracle[oracle],
 504:                     base_seed=base_seed,
 505:                     n_per_wf=n_per_wf,
 506:                     dld_ref=dld_ref,
 507:                     record_runs=True,
 508:                 )
 509:                 cell_rows.append(row)
 510:                 cell_lookup[(oracle, noise_level, norm_level)] = row
 511:                 ablation_lookup[(oracle, noise_level, norm_level)] = abl_row
 512:                 alarm_vec_lookup[(oracle, noise_level, norm_level)] = alarm_vec
 513:                 e4_records.extend(cell_recs)
 514:
 515:             for prof in ablation_profiles:
 516:                 if (oracle, noise_level, prof) in ablation_lookup:
 517:                     continue
 518:                 _, abl_row, _, alarm_vec = _evaluate_norm_cell(
 519:                     oracle=oracle,
 520:                     noise_level=noise_level,
 521:                     norm_profile=prof,
 522:                     schedules_by_wf=schedules_by_oracle[oracle],
 523:                     base_seed=base_seed,
 524:                     n_per_wf=n_per_wf,
 525:                     dld_ref=dld_ref,
 526:                     record_runs=False,
 527:                 )
 528:                 ablation_lookup[(oracle, noise_level, prof)] = abl_row
 529:                 alarm_vec_lookup[(oracle, noise_level, prof)] = alarm_vec
 530:
 531:     ablation_rows: list[dict[str, Any]] = [
 532:         ablation_lookup[(oracle, noise_level, prof)]
 533:         for oracle in ORACLES
 534:         for noise_level in noise_levels
 535:         for prof in ablation_profiles
 536:     ]
 537:
 538:     # Verify monotonicity across normalization N0 >= N1 >= N2 >= N3 and noise Z0 <= Z1 <= Z2
 539:     for oracle in ORACLES:
 540:         for z_lvl in noise_levels:
 541:             rates_n = [cell_lookup[(oracle, z_lvl, n_lvl)]["false_alarms_total"] for n_lvl in norm_levels]
 542:             if any(rates_n[i] < rates_n[i + 1] for i in range(len(rates_n) - 1)):
 543:                 raise AssertionError(f"Non-monotonic normalization trend for ({oracle}, {z_lvl}): {rates_n}")
 544:         for n_lvl in norm_levels:
 545:             rates_z = [cell_lookup[(oracle, z_lvl, n_lvl)]["false_alarms_total"] for z_lvl in noise_levels]
 546:             if any(rates_z[i] > rates_z[i + 1] for i in range(len(rates_z) - 1)):
 547:                 raise AssertionError(f"Non-monotonic noise trend for ({oracle}, {n_lvl}): {rates_z}")
 548:
```
##### Phần 5G — Họ Kiểm định Thống kê 1 (`N0_vs_N3`) & Họ 2 (`MR_vs_B2_same_cell`) 

[Nguồn hiện hành exp/e4.py L549–L611](../../exp/e4.py#L549-L611)


```python
 549:     # Statistical comparisons (3 families with Holm correction)
 550:     stats_rows: list[dict[str, Any]] = []
 551:
 552:     # Family 1: N0 vs N3 (paired exact McNemar, alternative="greater") across {MR, B2} x {Z0, Z1, Z2}
 553:     fam1_pairs = [
 554:         (
 555:             f"{oracle} {z_lvl}: N0 vs N3",
 556:             oracle,
 557:             z_lvl,
 558:             "N0_vs_N3",
 559:             cell_lookup[(oracle, z_lvl, "N0")],
 560:             cell_lookup[(oracle, z_lvl, "N3")],
 561:             alarm_vec_lookup[(oracle, z_lvl, "N0")],
 562:             alarm_vec_lookup[(oracle, z_lvl, "N3")],
 563:         )
 564:         for oracle in ORACLES
 565:         for z_lvl in noise_levels
 566:     ]
 567:     stats_rows.extend(_run_paired_mcnemar_family("N0_vs_N3", fam1_pairs, alternative="greater"))
 568:
 569:     # Family 2: MR vs B2 in the same (Z, N) cell (two-sided independent two-proportion z-test)
 570:     fam2_entries: list[dict[str, Any]] = []
 571:     fam2_pvals: list[float] = []
 572:     for z_lvl in noise_levels:
 573:         for n_lvl in norm_levels:
 574:             rmr = cell_lookup[("MR", z_lvl, n_lvl)]
 575:             rb2 = cell_lookup[("B2", z_lvl, n_lvl)]
 576:             z_stat, p_val = two_proportion_z_test(
 577:                 rmr["false_alarms_total"],
 578:                 rmr["n_schedules_total"],
 579:                 rb2["false_alarms_total"],
 580:                 rb2["n_schedules_total"],
 581:                 alternative="two-sided",
 582:             )
 583:             fam2_pvals.append(p_val)
 584:             fam2_entries.append(
 585:                 {
 586:                     "family": "MR_vs_B2_same_cell",
 587:                     "comparison": f"{z_lvl}/{n_lvl}: MR vs B2",
 588:                     "test_method": "two_prop_z",
 589:                     "oracle": "MR_vs_B2",
 590:                     "noise_level": z_lvl,
 591:                     "norm_level": n_lvl,
 592:                     "k1": rmr["false_alarms_total"],
 593:                     "n1": rmr["n_schedules_total"],
 594:                     "rate1": rmr["false_alarm_rate"],
 595:                     "k2_or_ref": rb2["false_alarms_total"],
 596:                     "n2": rb2["n_schedules_total"],
 597:                     "rate2_or_ref": rb2["false_alarm_rate"],
 598:                     "diff_rate": round(rmr["false_alarm_rate"] - rb2["false_alarm_rate"], 4),
 599:                     "ci_low": "",
 600:                     "ci_high": "",
 601:                     "mcnemar_b": "",
 602:                     "mcnemar_c": "",
 603:                     "z_stat": round(z_stat, 4),
 604:                     "p_value": _format_p(p_val),
 605:                 }
 606:             )
 607:     for entry, p_adj in zip(fam2_entries, holm_step_down(fam2_pvals)):
 608:         entry["p_value_holm"] = _format_p(p_adj)
 609:         entry["significant_005"] = int(p_adj < 0.05)
 610:         stats_rows.append(entry)
 611:
```
##### Phần 5H — Họ Kiểm định 3 (`N3_vs_DLD_10_4_ref`) & Hai Họ Kiểm định Tách Thành phần Leave-One-Out 

[Nguồn hiện hành exp/e4.py L612–L704](../../exp/e4.py#L612-L704)


```python
 612:     # Family 3: N3 vs 10.4% Data Loss Detector reference (one-sample score z-test, less)
 613:     fam3_entries: list[dict[str, Any]] = []
 614:     fam3_pvals: list[float] = []
 615:     for oracle in ORACLES:
 616:         for z_lvl in noise_levels:
 617:             r3 = cell_lookup[(oracle, z_lvl, "N3")]
 618:             z_stat, p_val = _one_proportion_less_z_test(
 619:                 r3["false_alarms_total"],
 620:                 r3["n_schedules_total"],
 621:                 dld_ref,
 622:             )
 623:             fam3_pvals.append(p_val)
 624:             fam3_entries.append(
 625:                 {
 626:                     "family": "N3_vs_DLD_10_4_ref",
 627:                     "comparison": f"{oracle} {z_lvl} N3 vs {dld_ref:.1%}",
 628:                     "test_method": "one_prop_z",
 629:                     "oracle": oracle,
 630:                     "noise_level": z_lvl,
 631:                     "norm_level": "N3",
 632:                     "k1": r3["false_alarms_total"],
 633:                     "n1": r3["n_schedules_total"],
 634:                     "rate1": r3["false_alarm_rate"],
 635:                     "k2_or_ref": f"ref_{dld_ref:.3f}",
 636:                     "n2": r3["n_schedules_total"],
 637:                     "rate2_or_ref": dld_ref,
 638:                     "diff_rate": round(r3["false_alarm_rate"] - dld_ref, 4),
 639:                     "ci_low": r3["wilson_ci_low"],
 640:                     "ci_high": r3["wilson_ci_high"],
 641:                     "mcnemar_b": "",
 642:                     "mcnemar_c": "",
 643:                     "z_stat": round(z_stat, 4),
 644:                     "p_value": _format_p(p_val),
 645:                 }
 646:             )
 647:     for entry, p_adj in zip(fam3_entries, holm_step_down(fam3_pvals)):
 648:         entry["p_value_holm"] = _format_p(p_adj)
 649:         entry["significant_005"] = int(p_adj < 0.05)
 650:         stats_rows.append(entry)
 651:
 652:     # Component-wise ablation stats: paired Exact McNemar on stepwise marginal + leave-one-out necessity
 653:     stepwise_pairs = [
 654:         (
 655:             f"{oracle} {z_lvl}: {n_hi} vs {n_lo}",
 656:             oracle,
 657:             z_lvl,
 658:             f"{n_hi}_vs_{n_lo}",
 659:             ablation_lookup[(oracle, z_lvl, n_hi)],
 660:             ablation_lookup[(oracle, z_lvl, n_lo)],
 661:             alarm_vec_lookup[(oracle, z_lvl, n_hi)],
 662:             alarm_vec_lookup[(oracle, z_lvl, n_lo)],
 663:         )
 664:         for oracle in ORACLES
 665:         for z_lvl in noise_levels
 666:         for n_hi, n_lo in (("N0", "N1"), ("N1", "N2"), ("N2", "N3"))
 667:     ]
 668:     loo_profiles = ("N3_no_timestamps", "N3_no_ids", "N3_no_tokens", "N3_no_unordered")
 669:     loo_pairs = [
 670:         (
 671:             f"{oracle} {z_lvl}: {prof} vs N3",
 672:             oracle,
 673:             z_lvl,
 674:             f"{prof}_vs_N3",
 675:             ablation_lookup[(oracle, z_lvl, prof)],
 676:             ablation_lookup[(oracle, z_lvl, "N3")],
 677:             alarm_vec_lookup[(oracle, z_lvl, prof)],
 678:             alarm_vec_lookup[(oracle, z_lvl, "N3")],
 679:         )
 680:         for oracle in ORACLES
 681:         for z_lvl in noise_levels
 682:         for prof in loo_profiles
 683:     ]
 684:     component_stats_rows = _run_paired_mcnemar_family(
 685:         "stepwise_marginal",
 686:         stepwise_pairs,
 687:         alternative="greater",
 688:     ) + _run_paired_mcnemar_family(
 689:         "leave_one_out_necessity",
 690:         loo_pairs,
 691:         alternative="greater",
 692:     )
 693:     for row_cs in component_stats_rows:
 694:         if row_cs["family"] == "leave_one_out_necessity" and row_cs["noise_level"] == "Z2":
 695:             if row_cs["significant_005"] != 1:
 696:                 raise AssertionError(f"Expected significant Z2 leave-one-out degradation for {row_cs['comparison']}")
 697:     for oracle in ORACLES:
 698:         for prof in loo_profiles:
 699:             z2_row = ablation_lookup[(oracle, "Z2", prof)]
 700:             if z2_row["below_dld_10_4_pct"] != 0:
 701:                 raise AssertionError(
 702:                     f"Expected Z2 {oracle}/{prof} false alarms > 10.4% DLD ref, got {z2_row['false_alarm_rate']}"
 703:                 )
 704:
```
##### Phần 5I — Kiểm tra An toàn Safety Check trên 34 mutant × ba mức nhiễu (`N0` vs `N3`, `masked_by_n3 == 0`) 

[Nguồn hiện hành exp/e4.py L705–L872](../../exp/e4.py#L705-L872)


```python
 705:     # Full 102-combination fault-masking check: ALL 34 valid mutants x {Z0, Z1, Z2}
 706:     n_screen = int(cfg.get("e2_screening_inputs", 50))
 707:     n_eval = int(cfg.get("e2_eval_inputs", 50))
 708:     _, valid_mutants = screen_all_mutants(n_inputs=n_screen, base_seed=base_seed, norm_level="N3")
 709:     eval_inputs = {
 710:         "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
 711:         "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
 712:     }
 713:     eval_wf_seeds = {"A": base_seed + 2100, "B": base_seed + 2200}
 714:     eval_schedules = {
 715:         wf: generate_s1_schedules(wf, eval_inputs[wf], budget=budget, seed=eval_wf_seeds[wf])
 716:         for wf in ("A", "B")
 717:     }
 718:
 719:     safety_rows: list[dict[str, Any]] = []
 720:     for z_idx, z_lvl in enumerate(noise_levels):
 721:         for m_idx, spec in enumerate(valid_mutants):
 722:             wf = spec.workflow
 723:             scheds = eval_schedules[wf]
 724:             base_noise_seed = base_seed + 950_000 + z_idx * 50_000 + m_idx * 100
 725:
 726:             n0_k, n0_rtk, n0_mr, n0_diffs, n0_sched, _, n0_ms = _evaluate_mutant_noisy_schedules(
 727:                 spec=spec,
 728:                 schedules=scheds,
 729:                 noise_level=z_lvl,
 730:                 norm_level="N0",
 731:                 base_noise_seed=base_noise_seed,
 732:             )
 733:             n3_k, n3_rtk, n3_mr, n3_diffs, kill_sched, kill_noise_seed, n3_ms = _evaluate_mutant_noisy_schedules(
 734:                 spec=spec,
 735:                 schedules=scheds,
 736:                 noise_level=z_lvl,
 737:                 norm_level="N3",
 738:                 base_noise_seed=base_noise_seed,
 739:             )
 740:
 741:             n0_noise_polluted = int(bool(classify_spurious_diff_components(n0_diffs)))
 742:             golden_same_fa = 0
 743:             if kill_sched is not None:
 744:                 golden_same_fa, _, _, _ = _run_golden_schedule(
 745:                     oracle="MR",
 746:                     sched=kill_sched,
 747:                     noise_level=z_lvl,
 748:                     norm_level="N3",
 749:                     noise_seed=kill_noise_seed,
 750:                 )
 751:             independent_diffs: list[str] = []
 752:             if kill_sched is not None:
 753:                 from mr.normalize import normalize_obs
 754:                 from mut.independent_oracle import (
 755:                     _check_spec_auth,
 756:                     _check_spec_cont_1,
 757:                     _check_spec_cont_2,
 758:                     _check_spec_idemp,
 759:                     _check_spec_json,
 760:                 )
 761:                 from sut.reference import reference_observe
 762:
 763:                 bf_ind, sf_ind = spec.make_factories()
 764:                 bf_ind, sf_ind = make_noisy_factories(z_lvl, kill_noise_seed, bf_ind, sf_ind)
 765:                 sc = kill_sched
 766:                 checker = {
 767:                     "MR1": _check_spec_cont_1,
 768:                     "MR2": _check_spec_cont_2,
 769:                     "MR3": _check_spec_auth,
 770:                     "MR4": _check_spec_idemp,
 771:                     "MR5": _check_spec_json,
 772:                 }[sc.mr_name]
 773:                 cut = sc.cut_chain if sc.mr_name == "MR2" else sc.cut_chain[0]
 774:                 independent_diffs = checker(
 775:                     wf,
 776:                     sc.input_data,
 777:                     cut,
 778:                     sc.clock_seed,
 779:                     bf_ind,
 780:                     sf_ind,
 781:                     normalize_obs(reference_observe(wf, sc.input_data)),
 782:                     "N3",
 783:                 )
 784:             biz_attributed = int(bool(set(independent_diffs) & set(n3_diffs)))
 785:             genuine_detected = int(n3_k == 1 and golden_same_fa == 0 and biz_attributed == 1)
 786:             masked = int(1 - genuine_detected)
 787:
 788:             safety_rows.append(
 789:                 {
 790:                     "mutant_id": spec.mutant_id,
 791:                     "operator_id": spec.operator_id,
 792:                     "workflow": wf,
 793:                     "fault_class": spec.fault_class,
 794:                     "noise_level": z_lvl,
 795:                     "n0_killed": n0_k,
 796:                     "n0_runs_to_kill": n0_rtk,
 797:                     "n0_mr_violated": n0_mr,
 798:                     "n0_diff_fields": ";".join(n0_diffs),
 799:                     "n0_noise_polluted": n0_noise_polluted,
 800:                     "n3_killed": n3_k,
 801:                     "n3_runs_to_kill": n3_rtk,
 802:                     "n3_mr_violated": n3_mr,
 803:                     "n3_diff_fields": ";".join(n3_diffs),
 804:                     "golden_same_sched_n3_fa": golden_same_fa,
 805:                     "biz_fault_attributed": biz_attributed,
 806:                     "independent_contract": kill_sched.mr_name if kill_sched is not None else "",
 807:                     "independent_diff_fields": ";".join(independent_diffs),
 808:                     "independent_clock_seed": kill_sched.clock_seed if kill_sched is not None else "",
 809:                     "independent_noise_seed": kill_noise_seed if kill_sched is not None else "",
 810:                     "masked_by_n3": masked,
 811:                 }
 812:             )
 813:             for n_lvl, k_v, rtk_v, mr_v, diffs_v, ms_v in (
 814:                 ("N0", n0_k, n0_rtk, n0_mr, n0_diffs, n0_ms),
 815:                 ("N3", n3_k, n3_rtk, n3_mr, n3_diffs, n3_ms),
 816:             ):
 817:                 record_sched = kill_sched if n_lvl == "N3" else n0_sched
 818:                 e4_records.append(
 819:                     RunRecord(
 820:                         exp="E4",
 821:                         workflow=wf,
 822:                         mutant_id=spec.mutant_id,
 823:                         config="MR_safety",
 824:                         strategy="S1",
 825:                         seed=base_noise_seed,
 826:                         schedule_id=record_sched.schedule_id if record_sched is not None else f"safety_{wf}_{z_lvl}_{n_lvl}",
 827:                         cut_k=",".join(str(k) for k in record_sched.cut_chain) if record_sched is not None else "",
 828:                         cut_class=record_sched.cut_class if record_sched is not None else "",
 829:                         n_interrupts=record_sched.n_interrupts if record_sched is not None else 0,
 830:                         killed=k_v,
 831:                         mr_violated=mr_v,
 832:                         diff_fields=";".join(diffs_v),
 833:                         runs_to_kill=rtk_v,
 834:                         time_ms=ms_v,
 835:                         norm_level=n_lvl,
 836:                         noise_level=z_lvl,
 837:                     )
 838:                 )
 839:
 840:     masking_summary_rows: list[dict[str, Any]] = []
 841:     for scope_label, subset in [
 842:         *[(z_lvl, [r for r in safety_rows if r["noise_level"] == z_lvl]) for z_lvl in noise_levels],
 843:         ("ALL", safety_rows),
 844:     ]:
 845:         n_m = len(subset)
 846:         masked_c = sum(r["masked_by_n3"] for r in subset)
 847:         genuine_c = n_m - masked_c
 848:         m_lo, m_hi = wilson_ci(masked_c, n_m, confidence=0.95)
 849:         n0_poll = sum(r["n0_noise_polluted"] for r in subset)
 850:         if scope_label == "ALL":
 851:             g_fa = sum(cell_lookup[("MR", z_lvl, "N3")]["false_alarms_total"] for z_lvl in noise_levels)
 852:             g_n = sum(cell_lookup[("MR", z_lvl, "N3")]["n_schedules_total"] for z_lvl in noise_levels)
 853:         else:
 854:             g_fa = cell_lookup[("MR", scope_label, "N3")]["false_alarms_total"]
 855:             g_n = cell_lookup[("MR", scope_label, "N3")]["n_schedules_total"]
 856:         g_lo, g_hi = wilson_ci(g_fa, g_n, confidence=0.95)
 857:         masking_summary_rows.append(
 858:             {
 859:                 "noise_level": scope_label,
 860:                 "n_mutants": n_m,
 861:                 "genuine_detected": genuine_c,
 862:                 "masked_count": masked_c,
 863:                 "fault_masking_rate": round(masked_c / float(n_m), 4),
 864:                 "masking_wilson_ci_low": round(m_lo, 4),
 865:                 "masking_wilson_ci_high": round(m_hi, 4),
 866:                 "n0_noise_polluted_count": n0_poll,
 867:                 "golden_mr_n3_fa_rate": round(g_fa / float(g_n), 4),
 868:                 "golden_mr_n3_fa_ci_low": round(g_lo, 4),
 869:                 "golden_mr_n3_fa_ci_high": round(g_hi, 4),
 870:             }
 871:         )
 872:
```
##### Phần 5J — Ghi Lũy đẳng `9.804` Dòng E4, Xuất 5 Bảng CSV & Vẽ 2 Bộ Đồ thị 

[Nguồn hiện hành exp/e4.py L873–L934](../../exp/e4.py#L873-L934)


```python
 873:     # Persist idempotently
 874:     rewrite_runs_csv_for_exp(runs_out_path, "E4", e4_records)
 875:
 876:     _write_csv(
 877:         tables_dir / "e4.csv",
 878:         E4_TABLE_COLUMNS,
 879:         [[r[c] for c in E4_TABLE_COLUMNS] for r in cell_rows],
 880:     )
 881:     _write_csv(
 882:         tables_dir / "e4_stats.csv",
 883:         E4_STATS_COLUMNS,
 884:         [[r[c] for c in E4_STATS_COLUMNS] for r in stats_rows],
 885:     )
 886:     _write_csv(
 887:         tables_dir / "e4_safety_check.csv",
 888:         E4_SAFETY_COLUMNS,
 889:         [[r[c] for c in E4_SAFETY_COLUMNS] for r in safety_rows],
 890:     )
 891:     _write_csv(
 892:         tables_dir / "e4_masking_summary.csv",
 893:         E4_MASKING_SUMMARY_COLUMNS,
 894:         [[r[c] for c in E4_MASKING_SUMMARY_COLUMNS] for r in masking_summary_rows],
 895:     )
 896:     _write_csv(
 897:         tables_dir / "e4_component_ablation.csv",
 898:         E4_COMPONENT_ABLATION_COLUMNS,
 899:         [[r[c] for c in E4_COMPONENT_ABLATION_COLUMNS] for r in ablation_rows],
 900:     )
 901:     _write_csv(
 902:         tables_dir / "e4_component_stats.csv",
 903:         E4_STATS_COLUMNS,
 904:         [[r[c] for c in E4_STATS_COLUMNS] for r in component_stats_rows],
 905:     )
 906:
 907:     plot_e4_false_alarms(
 908:         cell_rows=cell_rows,
 909:         dld_reference=dld_ref,
 910:         out_pdf=figs_dir / "e4_false_alarms.pdf",
 911:         out_png=figs_dir / "e4_false_alarms.png",
 912:     )
 913:     plot_e4_component_ablation(
 914:         ablation_rows=ablation_rows,
 915:         dld_reference=dld_ref,
 916:         out_pdf=figs_dir / "e4_component_ablation.pdf",
 917:         out_png=figs_dir / "e4_component_ablation.png",
 918:     )
 919:
 920:     return {
 921:         "n_cells": len(cell_rows),
 922:         "n_ablation_cells": len(ablation_rows),
 923:         "n_per_wf": n_per_wf,
 924:         "n_records": len(e4_records),
 925:         "n_safety_mutants": len(valid_mutants),
 926:         "n_safety_combos": len(safety_rows),
 927:         "cell_rows": cell_rows,
 928:         "ablation_rows": ablation_rows,
 929:         "component_stats_rows": component_stats_rows,
 930:         "stats_rows": stats_rows,
 931:         "safety_rows": safety_rows,
 932:         "masking_summary_rows": masking_summary_rows,
 933:     }
 934:
```
##### Phần 5K — Bảng Tóm tắt Console `_print_summary` & Điểm Vào Dòng lệnh `main` 

[Nguồn hiện hành exp/e4.py L935–L976](../../exp/e4.py#L935-L976)


```python
 935:
 936: def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
 937:     print(
 938:         f"[E4] Completed {result['n_cells']} cells x {result['n_per_wf']*2} schedules "
 939:         f"+ {result['n_safety_mutants']} safety mutants ({result['n_records']} run records -> {runs_out_path})"
 940:     )
 941:     print("-" * 108)
 942:     print(f"{'Oracle':<6} {'Noise':<5} {'Norm':<4} {'FA_A':>6} {'FA_B':>6} {'FA_Tot':>7} {'Rate':>7} {'Wilson 95% CI':>17} {'SameFlaky':>10} {'EnvFlaky':>9}")
 943:     print("-" * 108)
 944:     for r in result["cell_rows"]:
 945:         ci_str = f"[{r['wilson_ci_low']:.4f}, {r['wilson_ci_high']:.4f}]"
 946:         print(
 947:             f"{r['oracle']:<6} {r['noise_level']:<5} {r['norm_level']:<4} "
 948:             f"{r['false_alarms_a']:>6} {r['false_alarms_b']:>6} {r['false_alarms_total']:>7} "
 949:             f"{r['false_alarm_rate']:>7.4f} {ci_str:>17} {r['flaky_same_seed_flips']:>10} {r['flaky_env_resample_flips']:>9}"
 950:         )
 951:     print("-" * 108)
 952:     n3_safety_kills = sum(r["n3_killed"] for r in result["safety_rows"])
 953:     n0_safety_kills = sum(r["n0_killed"] for r in result["safety_rows"])
 954:     n_combos = len(result["safety_rows"])
 955:     masked = sum(r["masked_by_n3"] for r in result["safety_rows"])
 956:     print(
 957:         f"[E4] Safety Check ({result['n_safety_mutants']} mutants x 3 noise levels = {n_combos} combos): "
 958:         f"N0={n0_safety_kills}/{n_combos}, N3={n3_safety_kills}/{n_combos}, masked_by_N3={masked}"
 959:     )
 960:     print(f"[E4] Outputs -> {tables_dir}/e4*.csv & {figs_dir}/e4_false_alarms.pdf")
 961:
 962:
 963: def main() -> None:
 964:     parser = argparse.ArgumentParser(description="Run Experiment E4 (RQ4: False alarms, flakiness & N3 safety).")
 965:     parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
 966:     parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
 967:     parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
 968:     parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
 969:     args = parser.parse_args()
 970:
 971:     result = run_e4(args.config, args.out, args.tables_dir, args.figs_dir)
 972:     _print_summary(result, args.out, args.tables_dir, args.figs_dir)
 973:
 974:
 975: if __name__ == "__main__":
 976:     main()
```
## Kết quả E4, chuẩn hóa và xác nhận lỗi độc lập

Số dòng dưới đây không tính header.

| exp | rows |
| --- | --- |
| E1 | 814 |
| E2 | 316 |
| E3 | 3062 |
| E4 | 9804 |
| Tổng | 13996 |

Nguồn là [data/runs.csv](../../data/runs.csv).

E4 ghi 9.804 dòng, gồm 24 ô chính × 400 lịch = 9.600 dòng và 34 mutant × ba mức nhiễu × hai cấp N0/N3 = 204 dòng safety. Các ô ablation không ghi thêm vào runs.csv. Tổng số phép chạy thực tế lớn hơn số dòng vì còn chạy cùng seed, đổi seed và phát lại witness.

### Schema và đầu ra

| file | rows | columns |
| --- | --- | --- |
| [tables/e4.csv](../../tables/e4.csv) | 24 | 20 |
| [tables/e4_stats.csv](../../tables/e4_stats.csv) | 24 | 21 |
| [tables/e4_safety_check.csv](../../tables/e4_safety_check.csv) | 102 | 21 |
| [tables/e4_component_ablation.csv](../../tables/e4_component_ablation.csv) | 48 | 26 |
| [tables/e4_component_stats.csv](../../tables/e4_component_stats.csv) | 42 | 21 |
| [tables/e4_masking_summary.csv](../../tables/e4_masking_summary.csv) | 4 | 11 |

### Báo động giả trên bản đúng

| oracle | noise_level | norm_level | n_schedules_total | false_alarms_total | false_alarm_rate | wilson_ci_low | wilson_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MR | Z0 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z0 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z0 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z0 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| MR | Z1 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z1 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z1 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z1 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| MR | Z2 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z2 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z2 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z2 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N0 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N1 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N2 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z1 | N0 | 400 | 237 | 0.5925 | 0.5437 | 0.6396 |
| B2 | Z1 | N1 | 400 | 157 | 0.3925 | 0.3459 | 0.4412 |
| B2 | Z1 | N2 | 400 | 77 | 0.1925 | 0.1569 | 0.234 |
| B2 | Z1 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z2 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| B2 | Z2 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| B2 | Z2 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| B2 | Z2 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |

Mỗi ô có 200 lịch A và 200 lịch B. So sánh N0/N3 và leave-one-out trên cùng lịch dùng Exact McNemar ghép cặp với Holm và CI Newcombe. MR/B2 dùng lịch khác nhau nên có phép kiểm hai tỷ lệ riêng. DLD 10,4% là mức tham khảo bối cảnh, không phải kết quả chạy công cụ DLD gốc trên P0.

### Ablation theo thành phần

| oracle | noise_level | norm_profile | false_alarms_total | false_alarm_rate | flaky_env_resample_rate |
| --- | --- | --- | --- | --- | --- |
| MR | Z1 | N3_no_timestamps | 400 | 1.0 | 0.0 |
| MR | Z1 | N3_no_ids | 242 | 0.605 | 0.4825 |
| MR | Z1 | N3_no_tokens | 400 | 1.0 | 0.0 |
| MR | Z1 | N3_no_unordered | 166 | 0.415 | 0.4975 |
| MR | Z2 | N3_no_timestamps | 400 | 1.0 | 0.0 |
| MR | Z2 | N3_no_ids | 400 | 1.0 | 0.0025 |
| MR | Z2 | N3_no_tokens | 400 | 1.0 | 0.0 |
| MR | Z2 | N3_no_unordered | 390 | 0.975 | 0.04 |
| B2 | Z1 | N3_no_timestamps | 131 | 0.3275 | 0.385 |
| B2 | Z1 | N3_no_ids | 91 | 0.2275 | 0.3275 |
| B2 | Z1 | N3_no_tokens | 44 | 0.11 | 0.205 |
| B2 | Z1 | N3_no_unordered | 36 | 0.09 | 0.1225 |
| B2 | Z2 | N3_no_timestamps | 400 | 1.0 | 0.0 |
| B2 | Z2 | N3_no_ids | 400 | 1.0 | 0.0 |
| B2 | Z2 | N3_no_tokens | 400 | 1.0 | 0.0 |
| B2 | Z2 | N3_no_unordered | 51 | 0.1275 | 0.0575 |

MR/Z2 khi bỏ chuẩn hóa thứ tự hiện báo 390/400 = 97,50%, trước sửa là 387/400 = 97,50%. MR/Z1 cùng profile hiện 166/400 = 41,50%. Thêm quan sát trước retry làm thay đổi số lượt tiêu thụ RNG có trạng thái. Seed giữ nguyên nhưng một số mẫu nhiễu đổi, vì vậy phải đọc CSV mới.

### Safety trên đủ 102 tổ hợp

| noise_level | n_mutants | genuine_detected | masked_count | fault_masking_rate | masking_wilson_ci_high |
| --- | --- | --- | --- | --- | --- |
| Z0 | 34 | 34 | 0 | 0.0 | 0.1015 |
| Z1 | 34 | 34 | 0 | 0.0 | 0.1015 |
| Z2 | 34 | 34 | 0 | 0.0 | 0.1015 |
| ALL | 102 | 102 | 0 | 0.0 | 0.0363 |

Mỗi mutant được chạy ở Z0/Z1/Z2. N0 có thể báo lỗi chỉ vì nhiễu nên không được dùng làm ground truth. Ở lịch N3 phát hiện lỗi, code chạy golden cùng lịch/seed rồi chạy hợp đồng độc lập tương ứng, đối chiếu với sut/reference.py hoặc nghĩa vụ authorization/retry/JSON. Có ít nhất một trường vi phạm chung với oracle độc lập và golden không báo động thì mới gán genuine_detected=1. masked_by_n3 là phần bù của cờ này.

| mutant_id | noise_level | n3_runs_to_kill | independent_contract | independent_diff_fields | golden_same_sched_n3_fa | masked_by_n3 |
| --- | --- | --- | --- | --- | --- | --- |
| M01_A1 | Z0 | 1 | MR1 | personal_info.email | 0 | 0 |
| M01_A2 | Z0 | 2 | MR1 | dependents | 0 | 0 |
| M01_A3 | Z0 | 3 | MR1 | file_hash | 0 | 0 |
| M02_A | Z0 | 3 | MR1 | attachment_name;file_hash | 0 | 0 |
| M03_B | Z0 | 2 | MR1 | customer_balance;inventory_stock;items;total_amount | 0 | 0 |
| M04_A | Z0 | 5 | MR3 | owner | 0 | 0 |
| M04_B | Z0 | 4 | MR3 | cross_user_restore_allowed | 0 | 0 |
| M05_A | Z0 | 12 | MR4 | submission_ids;submitted_count | 0 | 0 |
| M05_B | Z0 | 9 | MR4 | customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id | 0 | 0 |
| M06_A | Z0 | 5 | MR3 | cross_user_restore_allowed | 0 | 0 |
| M06_B | Z0 | 4 | MR3 | alt_device_restore_rejected | 0 | 0 |
| M07_A | Z0 | 1 | MR1 | current_step;final_record;record_id;submission_ids;submitted_count;unordered_tags;workflow_not_terminated | 0 | 0 |

Bảng minh họa 12/102 dòng. Mở CSV liên kết để xem toàn bộ dữ liệu.

Bảng CSV còn có independent_clock_seed và independent_noise_seed để tái lập. Cột independent_contract ghi kịch bản MR tương ứng, nhưng checker được gọi là hàm SPEC độc lập, không gọi bộ MR để tự xác nhận. Trong runs.csv, N0 dùng n0_sched và N3 dùng kill_sched nên cut_k và n_interrupts được ghi đúng cho cả hai.

### Phạm vi diễn giải

N3 không có báo động giả trên 400 lịch của mỗi ô và xác nhận được 102/102 lỗi trong tập đánh giá. Điều này không chứng minh không che khuất mọi lỗi ngoài tập mutant. Tập nhiễu có từ vựng đóng và hai workflow là mô hình đơn tác nhân, chưa mô hình hóa đầy đủ mạng, trình duyệt hay concurrency.

```bash
make e4
make check
```
