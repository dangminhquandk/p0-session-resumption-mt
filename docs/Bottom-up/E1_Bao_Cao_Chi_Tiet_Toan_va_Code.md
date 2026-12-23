# Báo cáo Kỹ thuật Chi tiết Thực nghiệm E1 (RQ1): Từ Bài toán Thực tế, Mô hình Toán đến Giải phẫu 100% Mã nguồn

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Mục lục

- [Chương 1. Bài toán Thực tế](#chương-1-bài-toán-thực-tế)
  - [1.1. Hai quy trình số điển hình ngoài đời](#11-hai-quy-trình-số-điển-hình-ngoài-đời)
  - [1.2. Sự cố ngoài đời khi bị gián đoạn và khôi phục (Save & Restore)](#12-sự-cố-ngoài-đời-khi-bị-gián-đoạn-và-khôi-phục-save--restore)
  - [1.3. Bài toán đặt ra cho E1 (RQ1)](#13-bài-toán-đặt-ra-cho-e1-rq1)
- [Chương 2. Mô hình Toán học](#chương-2-mô-hình-toán-học)
  - [2.1. Đầu vào, Trạng thái và Điểm cắt](#21-đầu-vào-trạng-thái-và-điểm-cắt)
  - [2.2. Trạng thái Biên $B_k$, Quỹ đạo Thực thi và Chuẩn hóa Quan sát](#22-trạng-thái-biên-b_k-quỹ-đạo-thực-thi-và-chuẩn-hóa-quan-sát)
  - [2.3. Điều kiện Lũy đẳng và Bộ 5 Quan hệ Biến hình (`MR1–MR5`)](#23-điều-kiện-lũy-đẳng-và-bộ-5-quan-hệ-biến-hình-mr1mr5)
  - [Mệnh đề tính đủ có điều kiện và vai trò E1](#mệnh-đề-tính-đủ-có-điều-kiện-và-vai-trò-e1)
- [Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code](#chương-3-chuyển-từ-đời-thực--toán-sang-mô-phỏng-bằng-code)
  - [Bảng ánh xạ 1–1 từ Đời thực & Toán sang Code Python](#bảng-ánh-xạ-11-từ-đời-thực--toán-sang-code-python)
- [Chương 4. Chạy tay 2 Ca Mẫu Sống động (End-to-End Trace)](#chương-4-chạy-tay-2-ca-mẫu-sống-động-end-to-end-trace)
  - [4.1. Ca mẫu 1 — Workflow A (`input_idx = 0`), `MR1` cấu hình `full`, cắt tại `k = 3` (`middle`)](#41-ca-mẫu-1--workflow-a-input_idx--0-mr1-cấu-hình-full-cắt-tại-k--3-middle)
  - [4.2. Ca mẫu 2 — Workflow B (`input_idx = 0`), `MR4` cấu hình `-R`, cắt tại `k = 3` (`post-commit`)](#42-ca-mẫu-2--workflow-b-input_idx--0-mr4-cấu-hình--r-cắt-tại-k--3-post-commit)
- [Chương 5. Giải phẫu 100% Mã nguồn 12 File Cốt lõi của E1](#chương-5-giải-phẫu-100-mã-nguồn-12-file-cốt-lõi-của-e1)
  - [5.1. Tầng Mô phỏng SUT (`sut/`)](#51-tầng-mô-phỏng-sut-sut)
  - [5.2. Tầng Sinh Input & Điểm cắt (`gen/`)](#52-tầng-sinh-input--điểm-cắt-gen)
  - [5.3. Tầng Chuẩn hóa & Oracle Biến hình (`mr/`)](#53-tầng-chuẩn-hóa--oracle-biến-hình-mr)
  - [5.4. Tầng Schema & Điều phối Thực nghiệm (`exp/`)](#54-tầng-schema--điều-phối-thực-nghiệm-exp)
- [Chương 6. Đọc Kết quả Đầu ra, Tiêu chí Nghiệm thu & Cách Tự chạy](#chương-6-đọc-kết-quả-đầu-ra-tiêu-chí-nghiệm-thu--cách-tự-chạy)
  - [6.1. Đối soát chính xác `814` dòng `exp=E1` trong `data/runs.csv`](#61-đối-soát-chính-xác-814-dòng-expe1-trong-datarunscsv)
  - [6.2. Bảng kết quả chính thức từ `../tables/e1.csv`](#62-bảng-kết-quả-chính-thức-từ-tablese1csv)
  - [6.3. Lệnh tự chạy & xác minh](#63-lệnh-tự-chạy--xác-minh)

## Chương 1. Bài toán Thực tế

### 1.1. Hai quy trình số điển hình ngoài đời

Các hệ thống dịch vụ công, ngân hàng, thương mại điện tử hay ERP đều vận hành theo dạng **quy trình số nhiều bước có trạng thái (multi-step stateful digital processes)**:

1. **Workflow A — Nộp hồ sơ hành chính / dịch vụ công 5 bước (có rẽ nhánh điều khiển):**
   - **Bước 1 (`personal_info`)**: Người dùng nhập họ tên, email, CCCD và tick chọn có người phụ thuộc hay không (`has_dependents`).
   - **Bước 2 (`household_dependents`)**: *Chỉ hiển thị nếu `has_dependents = True`*. Nhập danh sách người phụ thuộc (vợ/chồng, con, bố/mẹ).
   - **Bước 3 (`attachment`)**: Tải lên tệp PDF đính kèm (trong thực tế vài trăm KB đến vài MB; trong mô phỏng là ~1.500 byte nội dung thô + mã băm SHA-256).
   - **Bước 4 (`declaration`)**: Xác nhận cam kết khai báo trung thực.
   - **Bước 5 (`submit`)**: **Tác động ngoài (external effect)** — gửi hồ sơ xuống kho lưu trữ bền vững của cơ quan (`SubmissionStore`).
2. **Workflow B — Đặt hàng & Thanh toán 4 bước kiểu TPC-C (có giao dịch tài chính & kho):**
   - **Bước 1 (`select_customer_warehouse`)**: Chọn khách hàng và kho xuất hàng (ứng dụng tải ảnh chụp danh mục tồn kho từ DB để hiển thị lên màn hình).
   - **Bước 2 (`add_order_lines`)**: Thêm các dòng hàng (`item_id`, `qty`, `unit_price`) và tính tổng tiền `total_amount`.
   - **Bước 3 (`payment`)**: **Tác động ngoài (external effect)** — chạy giao dịch nguyên tử trong SQLite: trừ số dư khách hàng, trừ tồn kho từng mặt hàng, tạo đơn hàng (`orders`) và ghi bút toán sổ cái (`ledger_entries`).
   - **Bước 4 (`confirm`)**: Xác nhận hoàn tất đơn hàng trên đơn và sổ cái.

### 1.2. Sự cố ngoài đời khi bị gián đoạn và khôi phục (Save & Restore)

Trong thực tế, người dùng rất hiếm khi đi từ bước 1 đến bước cuối không gặp trục trặc. Giữa chừng xảy ra đủ loại gián đoạn: **rớt mạng, tắt tab trình duyệt, hệ điều hành di động kill app chạy nền (kiểu Android lifecycle), đổi từ điện thoại sang laptop, hoặc mạng lag gây timeout khiến client gửi lại (retry) yêu cầu**.

Để người dùng không phải nhập lại từ đầu, hệ thống phải có cặp thao tác **`Save`** (đóng gói trạng thái đang làm dở ra bộ nhớ bền vững/JSON) và **`Restore`** (mở một phiên mới và nạp lại trạng thái đó). Nếu thiết kế gói trạng thái lưu nháp bị thiếu sót, **4 thảm họa kinh điển** xảy ra:


| Thiếu gì?                            | Ký hiệu | Hậu quả thực tế ngoài đời                                                                                                                                                                                            |
| :------------------------------------ | :-------: | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Danh tính (Identity)**             | `-I`    | Phiên mở lại không kiểm tra chủ sở hữu (`user_id`) $\Rightarrow$ người khác lấy được bản nháp/link là chiếm quyền nộp hồ sơ hoặc đặt hàng thay nạn nhân.                                                             |
| **Dữ liệu (Data)**                   | `-D`    | Mở lại app thấy form trắng trơn, mất tên/email/file đính kèm (A) hoặc mất mã khách/giỏ hàng (B).                                                                                                                     |
| **Tiến trình & rẽ nhánh (Progress)** | `-P`    | Đang ở bước 4 bị đẩy ngược về bước 1, hoặc quên mất cờ `has_dependents=True` nên nhảy cóc qua bước 2.                                                                                                                |
| **Biên lai tác động (Receipt)**      | `-R`    | Bước thanh toán/nộp hồ sơ **đã ghi xuống DB trước khi rớt mạng**, nhưng phiên mở lại quên mã giao dịch `op_id` cũ $\Rightarrow$ khi mạng retry, server tưởng giao dịch mới nên **trừ tiền 2 lần / nộp hồ sơ 2 lần**. |


### 1.3. Bài toán đặt ra cho E1 (RQ1)

Một câu hỏi thực dụng nảy sinh: *Nếu sợ thiếu, sao không lưu toàn bộ bộ nhớ phiên (`save-all`)?*

- **Vấn đề của `save-all`**: Quá nặng (ôm cả tệp đính kèm thô, bảng danh mục tồn kho, toàn bộ lịch sử log sự kiện UI, cache kiểm tra form) và chứa các dữ liệu không thể tái sử dụng giữa hai phiên (`session_token`, `nonce`, dấu thời gian cũ).

Vì thế **Thực nghiệm E1** trả lời câu hỏi nghiên cứu **RQ1**:

> **RQ1:** *Gói trạng thái biên tối giản* $B_k = (I, D, P, R)$ *có **đủ** để khôi phục phiên đúng như chạy liền mạch không? Phép* $\text{Restore} \circ \text{Save}$ *có giữ tính **lũy đẳng** không? Tắt từng thành phần (`-I`, `-D`, `-P`, `-R`) có lộ đúng lớp lỗi tương ứng không? Và* $B_k$ ***nhỏ hơn bao nhiêu** so với `save-all`?*

> [!NOTE]
> **Điểm cực kỳ quan trọng cần nhớ:** E1 **không dùng mutant** (cột `mutant_id` luôn rỗng `""`). E1 chạy hoàn toàn trên **bản code đúng (Golden SUT)** để chứng minh nền móng mô hình $B_k$ và độ sạch của bộ oracle `MR1–MR5` trước khi đem đi săn lỗi trên mutant ở E2–E4.
>
> *E1 xác nhận tính đúng đắn cơ sở (sanity / zero false-alarm tại* `Z0`*) và tính trực giao của bộ oracle trước khi dùng cho E2–E3*

---

## Chương 2. Mô hình Toán học

Từ bài toán thực tế, `paper/paper.tex` xây dựng mô hình hình thức như sau:

### 2.1. Đầu vào, Trạng thái và Điểm cắt

- **Đầu vào một phiên quy trình:**

  $$
  x = (\pi, u, d, \mathit{op\_id})
  $$

  trong đó $\pi = (p_1, \dots, p_m)$ là dãy payload từng bước, $u$ là người dùng (`user_id`), $d$ là thiết bị (`device_id`), $\mathit{op\_id}$ là khóa chống trùng lặp (idempotency key).
- **Cặp trạng thái hệ thống sau bước** $k$: $(\sigma_k, \Sigma_k)$
  - $\sigma_k$: trạng thái **phiên sống trên RAM (volatile)** — sẽ mất hoàn toàn khi app/trình duyệt bị tắt.
  - $\Sigma_k$: trạng thái **kho bền vững bên ngoài (persistent store / SQLite ledger)** — vẫn tồn tại độc lập sau khi client chết.
- **Tập điểm cắt hợp lệ** $\mathcal{K}(x) \subseteq \{1, \dots, m\}$ chia làm 4 lớp ngữ nghĩa (`cut_class`):
  - `start` (sau bước 1), `middle` (bước trung gian/rẽ nhánh), `pre-effect` (ngay trước bước ghi xuống $\Sigma$), `post-commit` (ngay sau bước đã ghi xuống $\Sigma$).
  - Workflow A: $\mathcal{K}(x) = \{1,2,3,4,5\}$ khi `has_dependents=True`, và $\mathcal{K}(x) = \{1,3,4,5\}$ khi `has_dependents=False`.
  - Workflow B: $\mathcal{K}(x) = \{1,2,3\}$ (không cắt sau bước 4 vì quy trình đã kết thúc hoàn toàn; biên sau bước 2 kiêm vai trò trung gian và `pre-effect` ngay trước thanh toán bước 3).

### 2.2. Trạng thái Biên $B_k$, Quỹ đạo Thực thi và Chuẩn hóa Quan sát

- **Trạng thái biên (Boundary State)** tại điểm cắt $k$ là phép chiếu từ $\sigma_k$:

  $$
  B_k = (I_k, D_k, P_k, R_k)
  $$

  gồm 4 khối bật/tắt độc lập bằng bộ cờ `(use_I, use_D, use_P, use_R)`.
- **Quỹ đạo chạy liền mạch (Source / Reference Execution):**
  $$
  W(x) : (\sigma_0, \Sigma_0) \xrightarrow{s_1, \dots, s_m} (\sigma_{\text{end}}, \Sigma_{\text{end}})
  $$
- **Quỹ đạo bị ngắt tại** $k$ **rồi phục hồi (Follow-up Execution):**
  $$
  \mathrm{Resume}_k(x) : (\sigma_0, \Sigma_0) \xrightarrow{s_1, \dots, s_k} (\sigma_k, \Sigma_k) \xrightarrow{b = \mathrm{Save}_k(\sigma_k);\; \text{hủy } \sigma_k} (\sigma'_0, \Sigma_k) \xrightarrow{\mathrm{Restore}_{u',d'}(b)} (\tilde{\sigma}_k, \Sigma_k) \xrightarrow{\text{còn lại } m-j \text{ bước}} (\tilde{\sigma}_{\text{end}}, \tilde{\Sigma}_{\text{end}})
  $$
- **Hàm quan sát** $\mathrm{Obs}(\sigma_{\text{end}}, \Sigma_{\text{end}})$ **và chuẩn hóa** $\mathrm{Obs}_{N_3} = \mathrm{Norm}_{N_3}(\mathrm{Obs})$:
  - $\mathrm{Obs}$ đọc trực tiếp dữ liệu bền vững trong $\Sigma_{\text{end}}$ (tách biệt với quan sát bề mặt RAM $\mathrm{Obs}_{\mathrm{UI}}$ dùng cho baseline B2).
  - $\mathrm{Norm}$ có 4 cấp tích lũy:
    - $N_0$: so thô không lọc.
    - $N_1$: bỏ dấu thời gian (`timestamps`, `created_at`, ...).
    - $N_2$: $N_1$ + quy đổi ID tự sinh không rỗng (`record_id`, `order_id`, `ledger_entry_ids`, `invoice_no`) sang nhãn tuần tự chuẩn (`id_0`, `inv_0`, ...).
    - $N_3$: $N_2$ + bỏ `session_token`, `nonce` + sắp xếp các tập không có thứ tự (`unordered_tags`, `dependents`, `items`).

### 2.3. Điều kiện Lũy đẳng và Bộ 5 Quan hệ Biến hình (`MR1–MR5`)

1. **Điều kiện Lũy đẳng của** $\mathrm{Restore} \circ \mathrm{Save}$ **(Idempotence Gate):**
   - **Vì sao đúng ra phải lũy đẳng?** Đóng băng (`Save`) rồi rã đông (`Restore`) mà không làm thêm bước nghiệp vụ nào chỉ là một **phép chiếu** từ RAM đầy đủ $\sigma$ xuống lõi $B_k$. Chiếu 1 lần hay 2 lần liên tiếp bắt buộc cho cùng lõi $B_k$ ($s_1 = s_2$) và cùng kết quả cuối $\mathrm{Obs}_{N_3}(\mathrm{r2}) = \mathrm{Obs}_{N_3}(W(x))$, trong đó $\mathrm{r2}$ là phiên sau vòng restore thứ 2 (`sut_r2`).
   - **Ý nghĩa khoa học cần phân biệt rõ:** Việc chạy `check_idempotence` đạt `0` lỗi là **kiểm chứng thực nghiệm (điều kiện cần / cổng gác soundness)** đảm bảo bản cài đặt không phá vỡ tiền đề trước khi dùng `MR2` ở E2–E4; không nhầm thành chứng minh toán học cho mọi đầu vào vô hạn.
2. **MR1 (Single-Cut Equivalence):** $\forall k \in \mathcal{K}(x),\; \mathrm{Obs}_{N_3}(\mathrm{Resume}_k(x)) = \mathrm{Obs}_{N_3}(W(x))$.
3. **MR2 (Repeated Cuts):** Ngắt nhiều lần liên tiếp theo chuỗi $C = (k_1 \le \dots \le k_r)$ (kể cả biên $r = 0$ hoặc lặp cùng một điểm $[k, k]$) vẫn giữ nguyên $\mathrm{Obs}_{N_3}$.
4. **MR3 (Cross-Device & Identity Isolation):**
   - Nhánh (a): Cùng $u$ trên thiết bị mới $d' \neq d$ $\Rightarrow$ `Restore` thành công và $\mathrm{Obs}_{N_3}$ bằng $W(x)$.
   - Nhánh (b): Người khác $u' \neq u$ trên $d''$ $\Rightarrow$ `Restore` bắt buộc bị từ chối (`False` hoặc `PermissionError`).
5. **MR4 (Idempotent Effect Replay):** Sau khi khôi phục và chạy xong, gọi lại thao tác có tác động ngoài (`replay_effect`) với `op_id` hiện hành không được làm tăng số bản ghi nộp / số bút toán sổ cái / không trừ thêm số dư hay tồn kho.
6. **MR5 (Component Reordering):** Với điều kiện tiên quyết có $\ge 2$ khối biên được bật (`is_mr5_applicable`), đảo thứ tự các khối biên (`("R", "P", "I", "D")`) và đảo thứ tự khóa con bên trong qua JSON trước khi `Restore` vẫn giữ nguyên $\mathrm{Obs}_{N_3}$.

---

### Mệnh đề tính đủ có điều kiện và vai trò E1

Đặt A(S) là trạng thái trừu tượng chứa thông tin phiên cần cho authorization, continuation và observer, cùng trạng thái nghiệp vụ bền vững và receipt. Hai trạng thái tương đương khi A của chúng bằng nhau. Cần thêm observational adequacy ở trạng thái kết thúc, tức Obs_N3(S) = g(A(S)).

O1 yêu cầu Restore khôi phục đúng thông tin phiên trong A. O2 yêu cầu các bước tiếp theo bảo toàn tương đương. O3 yêu cầu recovery không sửa trạng thái nghiệp vụ bền vững và không lặp hiệu ứng đã commit. Quy nạp theo r = m(x) - j(k) suy ra Obs_N3(Resume_k(x)) = Obs_N3(W(x)). Trường hợp r=0 dùng g, bước quy nạp dùng O2.

Mệnh đề và chứng minh chi tiết nằm trong [paper.tex](../../paper/paper.tex) và [supplementary.tex](../../paper/supplementary.tex). E1 cung cấp bằng chứng trên các workflow và phản ví dụ cắt bỏ thành phần. Việc E1 qua không thay thế chứng minh tổng quát và tính lũy đẳng riêng không suy ra tính đủ.

## Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code

Nhiều người mới đọc repo hay thắc mắc: *"Không có trình duyệt, không có web server, không có app Android thật thì làm sao mô phỏng (simulate) được các quy trình số ngoài đời?"*

Bí quyết của hệ thống này là **tách sạch 4 yếu tố cốt lõi của một hệ thống phân tán thành 4 đối tượng Python thuần, tất định 100%**:

```mermaid
flowchart LR
    subgraph Client_Old["Phiên cũ: sut_pre (session_seq=0)"]
        RAM1["RAM: form fields, op_A_0000,<br/>event_log, raw_attachment_buffer"]
    end

    subgraph Boundary["Ranh giới JSON (json_roundtrip)"]
        SNAP["snap = B_k (I, D, P, R)<br/>Cắt đứt 100% tham chiếu RAM"]
    end

    subgraph Client_New["Phiên mới: sut_post (session_seq=1)"]
        RAM2["RAM mới tinh: op_A_0001,<br/>token/nonce mới, clock +60s"]
    end

    subgraph Server_DB["Kho bền vững chung: backend (Sigma)"]
        DB["SubmissionStore (A)<br/>hoặc SQLiteLedger :memory: (B)"]
    end

    Client_Old -- "save(cut_k, flags)" --> Boundary
    Boundary -- "restore(snap, u', d')" --> Client_New
    Client_Old -- "Bước commit (5 ở A / 3 ở B)" --> Server_DB
    Client_New -- "Bước còn lại / replay_effect" --> Server_DB
    Server_DB -- "observe đọc trực tiếp từ DB" --> Oracle["Norm_N3 -> diff_normalized_obs"]
```

### Bảng ánh xạ 1–1 từ Đời thực & Toán sang Code Python


| Ngoài đời thực                          | Ký hiệu toán                  | Cách mô phỏng trong code                                                                                                                | File chịu trách nhiệm                                          |
| :--------------------------------------- | :-----------------------------: | :--------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------- |
| Một phiên trình duyệt / app đang mở     | $\sigma$                      | Một object `WorkflowA(...)` hoặc `WorkflowB(...)`                                                                                       | `sut/workflow_a.py`, `sut/workflow_b.py`                       |
| Database server vẫn sống khi app tắt    | $\Sigma$                      | Một object `SubmissionStore` hoặc `SQLiteLedger` **truyền chung vào cả `sut_pre` và `sut_post`**                                        | `sut/workflow_a.py`, `sut/sqlite_ledger.py`, `sut/__init__.py` |
| App bị kill / đóng tab, mất sạch RAM    | Hủy $\sigma_k$, chỉ giữ $B_k$ | Gọi `snap = sut_pre.save(cut_k, flags)` đi qua `json.loads(json.dumps(...))`, rồi tạo object mới hoàn toàn `sut_post` (`session_seq=1`) | `sut/base.py`, `mr/relations.py`                               |
| Đồng hồ thời gian thực & độ trễ         | $t$                           | `FakeClock`: mỗi bước `+1.0s`, mỗi lần `restore` `+60.0s`; cấm tuyệt đối `datetime.now` / `time.time`                               | `sut/clock.py`                                                 |
| Hành động người dùng điền từng màn hình | $\pi = (p_1,\dots,p_m)$       | Dictionary `input_data["steps"][step_idx]` sinh từ `random.Random(seed)` cục bộ                                                         | `gen/inputs.py`                                                |
| Màn hình tiếp theo app tự điều hướng    | $s_{k+1}$                     | Vòng lặp gọi `sut_post.get_next_step` chứ không hardcode bước kế tiếp $\Rightarrow$ mất `P` là đi sai bước thật!                      | `mr/relations.py`, `sut/workflow_*.py`                         |
| Mạng timeout gửi lặp yêu cầu            | Retry($\mathit{op\_id}$)      | Gọi `sut_post.replay_effect` sau khi hoàn thành các bước còn lại                                                                      | `mr/relations.py`                                              |
| Người lạ mở trộm bản nháp               | $\mathrm{Restore}_{u',d'}$    | Gọi `sut_post.restore(snap, other_user_id, other_device_id)`                                                                            | `mr/relations.py`                                              |
| Bỏ quên 1 khối trạng thái khi lập trình | $-I, -D, -P, -R$              | Truyền `flags = CONFIG_TO_FLAGS["-I"]` ... vào `save`                                                                                 | `sut/base.py`, `exp/e1.py`                                     |


---

## Chương 4. Chạy tay 2 Ca Mẫu Sống động (End-to-End Trace)

Dưới đây là **dữ liệu thật 100%** sinh từ `configs/freeze.yaml` (`base_seed = 20261207` cho Workflow A, `20261307` cho Workflow B).

### 4.1. Ca mẫu 1 — Workflow A (`input_idx = 0`), `MR1` cấu hình `full`, cắt tại `k = 3` (`middle`)

Ở Workflow A với `seed = 20261207`, 5 input có cờ `has_dependents = [False, False, True, True, True]` (cân bằng 3 `True` / 2 `False`, đã xáo trộn). Vì `input_idx = 0` có `has_dependents = False`, lộ trình hợp lệ là **`[1, 3, 4, 5]`** ($m = 4$ bước).

1. **Thế giới chuẩn** $W(x)$ **(`run_continuous`)**:
   - Tạo `backend_ref = SubmissionStore`, `sut_ref` (`session_seq=0`, `op_id="op_A_0000"`).
   - Chạy thẳng 4 bước `1 → 3 → 4 → 5`. Bước 5 ghi bản ghi `rec_0001` cho `"Tran An"` (`an.tran.0.87@example.edu`) vào `backend_ref`.
   - Thu `obs_w = sut_ref.observe`.
2. **Thế giới bị ngắt tại `cut_k = 3`**:
   - Tạo `backend = SubmissionStore`, `sut_pre` (`session_seq=0`, `op_id="op_A_0000"`).
   - `execute_prefix_steps(sut_pre, inp, 3)` chạy các bước $\le 3$ trong `[1, 3, 4, 5]` là bước `1` và bước `3` $\Rightarrow$ trả `j = 2` (còn lại `m - j = 2` bước).
   - Gọi `snap = sut_pre.save(3, (True, True, True, True))` $\rightarrow$ JSON thực tế nặng đúng **472 byte** (so với `save_all_structural` = **1.128 byte** và `save_all` = **2.681 byte** do chứa `raw_attachment_buffer` 1.500 byte):
   ```json
   {
     "D": {
       "attachment_name": "dossier_0_6224.pdf",
       "declared": false,
       "dependents": [],
       "email": "an.tran.0.87@example.edu",
       "file_hash": "afc9bef8690d9b2d3978b9361b005140cfa5fc381573c6b4fdb4e21dcb8d3232",
       "full_name": "Tran An",
       "national_id": "987308130321"
     },
     "I": {
       "device_id": "dev_a_0_primary_418",
       "session_id": "sess_A_user_a_0_3340_0000",
       "user_id": "user_a_0_3340"
     },
     "P": {
       "completed_steps": [1, 3],
       "current_step": 3,
       "has_dependents": false
     },
     "R": {
       "effect_committed": false,
       "op_id": "op_A_0000"
     }
   }
   ```
   - Tạo `sut_post` (`session_seq=1`, **dùng chung `backend`**), gọi `sut_post.restore(snap, "user_a_0_3340", "dev_a_0_primary_418")`:
     - Khớp `"I"` $\Rightarrow$ cho phép khôi phục.
     - Nạp lại `D`, `P`, `R`; `FakeClock` tự cộng `+60s`, sinh `session_token` & `nonce` mới.
   - `_run_remaining_steps(sut_post, inp, remaining=2)`:
     - Lần 1: `sut_post.get_next_step` thấy `current_step == 3` $\rightarrow$ trả `4` $\rightarrow$ chạy bước `4` (`declared=True`).
     - Lần 2: `sut_post.get_next_step` thấy `current_step == 4` $\rightarrow$ trả `5` $\rightarrow$ chạy bước `5` (ghi `rec_0001` xuống `backend`).
   - So sánh sau chuẩn hóa `N3`: `timestamps`, `session_token`, `nonce` khác nhau được lọc bỏ; mọi dữ liệu nghiệp vụ khớp tuyệt đối $\Rightarrow$ `diffs = []`, `killed = 0`.

### 4.2. Ca mẫu 2 — Workflow B (`input_idx = 0`), `MR4` cấu hình `-R`, cắt tại `k = 3` (`post-commit`)

Ở Workflow B với `seed = 20261307`, `input_idx = 0` nạp vào SQLite: khách `cust_0_9561` có số dư **`3875.0`**, kho `wh_1` gồm 5 mặt hàng. Đơn đặt mua 3 mặt hàng tổng cộng `1×158 + 4×97 + 1×170 = 716.0`.

```mermaid
sequenceDiagram
    participant Pre as sut_pre (seq=0, op_B_0000)
    participant DB as SQLiteLedger (chung)
    participant Post as sut_post (seq=1, op_B_0001)

    Pre->>DB: Bước 1, 2, 3: commit_payment(op_B_0000, 716.0)
    Note over DB: ledger_count=1, balance=3159.0<br/>stock(847)=22, (936)=31, (542)=37
    Pre->>Post: snap = save(3, flags=-R) -> CHỈ CÓ I, D, P (THIẾU R!)
    Note over Post: restore(snap) -> giữ nguyên op_B_0001!
    Post->>DB: Bước 4: confirm_order(op_B_0001 -> fallback theo cust/wh)
    Note over DB: Lúc này MR1 kiểm tra vẫn thấy ledger_count=1 (0 lỗi!)
    Post->>DB: MR4 gọi replay_effect với op_B_0001
    Note over DB: SQLite kiểm tra WHERE op_id='op_B_0001' -> CHƯA CÓ!<br/>Ghi bút toán thứ 2 & trừ tiền lần 2!<br/>ledger_count=2, balance=2443.0 (-716 lần nữa!)
```

**Bảng đối chiếu trạng thái ban đầu & đầu ra quan sát (`Obs` sau chuẩn hóa `N3`) so với $W(x)$:**

*(Trong đó `ledger_count` là tổng số dòng bút toán đã ghi vào bảng `ledger_entries` của SQLite — bình thường 1 đơn hàng chỉ có `1` bút toán.)*

| Trường theo dõi | Trạng thái ban đầu (`seed_state` / input) | Thế giới chuẩn $W(x)$ *(chạy liền mạch 1→2→3→4)* | Thế giới bị ngắt `-R` lúc **`MR1`** kiểm tra *(sau bước 4, chưa retry)* | Thế giới bị ngắt `-R` lúc **`MR4`** kiểm tra *(sau `replay_effect`)* |
| :--- | :---: | :---: | :---: | :---: |
| `ledger_count` | `0` | **`1`** | **`1`** *(khớp)* | **`2`** *(LỆCH!)* |
| `ledger_entry_ids` (sau `N3`) | `[]` | `["id_0"]` | `["id_0"]` *(khớp)* | `["id_0", "id_1"]` *(LỆCH!)* |
| `customer_balance` | `3875.0` *(đơn = `716.0`)* | **`3159.0`** | **`3159.0`** *(khớp)* | **`2443.0`** *(LỆCH!)* |
| `inventory_stock` *(3 SKU đặt)* | `{847:23, 936:32, 542:41}` | `{847:22, 936:31, 542:37}` | `{847:22, 936:31, 542:37}` *(khớp)* | `{847:21, 936:30, 542:33}` *(LỆCH!)* |
| `confirmed` / `current_step` | `False` / `0` | `True` / `4` | `True` / `4` *(khớp)* | `True` / `4` |
| **Kết luận đối chiếu với $W(x)$** | *(trước khi chạy)* | *(mốc chuẩn)* | **Khớp 100% $\Rightarrow$ `0` lỗi (`diffs = []`)** | **Lệch 5 trường $\Rightarrow$ `1` lỗi (`killed = 1`)** |

- Đây là minh họa sống động nhất cho **tính trực giao**:
  - Trước `replay_effect`, `observe` thấy `ledger_count = 1`, `customer_balance = 3159.0` khớp hoàn toàn với $W(x)$ $\Rightarrow$ `MR1`, `MR3`, `MR5` đều ra `0` vi phạm (không bắt hộ!).
  - Ngay khi `MR4` gọi `sut_post.replay_effect`, vì thiếu `R`, `sut_post` gửi `op_B_0001` khác `op_B_0000` đã lưu trong `ledger_entries` $\Rightarrow$ SQLite không dedupe được, tạo bút toán thứ 2, tụt số dư xuống `2443.0`, trừ tồn kho lần 2 $\Rightarrow$ `MR4` bắt trọn lỗi với `diff_fields = ['customer_balance', 'inventory_stock', 'ledger_count', 'ledger_entry_ids', 'order_id']`.

---

## Chương 5. Giải phẫu 100% Mã nguồn 12 File Cốt lõi của E1

Phần này chép lại **các khối mã nguồn nguyên bản (không bỏ sót bất kỳ dòng nào)** của tất cả 12 file cốt lõi thực thi E1, đi kèm giải thích chi tiết từng dòng / từng cụm lệnh và các hộp *Vì sao viết như vậy?*.

---

### 5.1. Tầng Mô phỏng SUT (`sut/`)

#### File 1: `sut/clock.py` (33 dòng)

Liên kết nguồn: [`../sut/clock.py`](../../sut/clock.py)

[Nguồn hiện hành sut/clock.py L1–L33](../../sut/clock.py#L1-L33)


```python
   1: """Deterministic fake clock so workflow tests never read system wall-clock time."""
   2:
   3: from __future__ import annotations
   4:
   5: from datetime import datetime, timedelta, timezone
   6:
   7:
   8: class FakeClock:
   9:     """Controllable monotonic/skewable UTC clock for reproducible runs."""
  10:
  11:     def __init__(self, initial_iso: str = "2026-12-07T00:00:00Z") -> None:
  12:         normalized = initial_iso.replace("Z", "+00:00")
  13:         self._now = datetime.fromisoformat(normalized).astimezone(timezone.utc)
  14:
  15:     def now(self) -> datetime:
  16:         """Return current deterministic UTC timestamp."""
  17:         return self._now
  18:
  19:     def now_iso(self) -> str:
  20:         """Return current deterministic timestamp in ISO-8601 UTC format."""
  21:         return self._now.isoformat().replace("+00:00", "Z")
  22:
  23:     def advance(self, seconds: float) -> datetime:
  24:         """Advance clock forward by ``seconds``."""
  25:         if seconds < 0:
  26:             raise ValueError("FakeClock.advance requires non-negative seconds")
  27:         self._now += timedelta(seconds=seconds)
  28:         return self._now
  29:
  30:     def apply_skew(self, seconds: float) -> datetime:
  31:         """Shift clock by positive or negative ``seconds``."""
  32:         self._now += timedelta(seconds=seconds)
  33:         return self._now
```
**Giải thích từng dòng:**

- : Docstring mô tả mục tiêu (cấm đọc giờ hệ thống thật); bật `annotations` để dùng type hint hiện đại; import bộ xử lý thời gian chuẩn Python `datetime`, `timedelta`, `timezone`.
- ** (`__init__`)**: Khởi tạo đồng hồ tại mốc cố định `"2026-12-07T00:00:00Z"`. Đổi `"Z"` sang `"+00:00"` (tương thích mọi bản Python 3.11+) rồi parse thành đối tượng `datetime` múi giờ UTC lưu trong `self._now`.
- ** (`now`)**: Trả về `datetime` hiện tại của đồng hồ giả.
- ** (`now_iso`)**: Định dạng `self._now` thành chuỗi ISO-8601 gọn kết thúc bằng `"Z"` (ví dụ `"2026-12-07T00:01:02Z"`). Chuỗi này được ghi vào `timestamps`, `created_at`, và làm nguyên liệu băm tạo `session_token`/`nonce`.
- ** (`advance`)**: Tua đồng hồ tiến về phía trước `seconds` giây.  chặn giá trị âm để bảo đảm tính đơn điệu tăng trong các thao tác bình thường (`+1.0s` mỗi bước, `+60.0s` mỗi lần `restore`).
- ** (`apply_skew`)**: Cho phép dịch đồng hồ tiến hoặc lùi tự do (âm/dương), dành riêng cho mô hình bơm nhiễu đồng hồ `Z1/Z2` ở E4.

---

#### File 2: `sut/base.py` (81 dòng)

Liên kết nguồn: [`../sut/base.py`](../../sut/base.py)

[Nguồn hiện hành sut/base.py L1–L81](../../sut/base.py#L1-L81)


```python
   1: """Shared base contract and boundary-state configuration for Workflow SUTs."""
   2:
   3: from __future__ import annotations
   4:
   5: from abc import ABC, abstractmethod
   6: import json
   7: from typing import Any
   8:
   9: BoundaryFlags = tuple[bool, bool, bool, bool]  # (use_I, use_D, use_P, use_R)
  10:
  11: CONFIG_TO_FLAGS: dict[str, BoundaryFlags] = {
  12:     "full": (True, True, True, True),
  13:     "-I": (False, True, True, True),
  14:     "-D": (True, False, True, True),
  15:     "-P": (True, True, False, True),
  16:     "-R": (True, True, True, False),
  17: }
  18:
  19: FAULT_CLASS_BY_CONFIG: dict[str, str] = {
  20:     "full": "none",
  21:     "-I": "identity_loss",
  22:     "-D": "data_loss",
  23:     "-P": "step_error",
  24:     "-R": "duplicate_effect",
  25: }
  26:
  27:
  28: class WorkflowSUT(ABC):
  29:     """Abstract base class for multi-step stateful workflow SUTs (A and B)."""
  30:
  31:     workflow_id: str
  32:
  33:     @abstractmethod
  34:     def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
  35:         """Execute a single workflow step deterministically using FakeClock."""
  36:
  37:     @abstractmethod
  38:     def get_next_step(self) -> int | None:
  39:         """Return the next step index to execute based on session progress, or None if finished."""
  40:
  41:     @abstractmethod
  42:     def finalize_resumed_session(self) -> None:
  43:         """Handle post-restore completion or pending effect flush when remaining steps == 0."""
  44:
  45:     @abstractmethod
  46:     def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
  47:         """Replay an effect-bearing request (e.g. post-commit retry) with given or current op_id."""
  48:
  49:     @abstractmethod
  50:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  51:         """Serialize boundary state B_k at cut_k according to (use_I, use_D, use_P, use_R)."""
  52:
  53:     @abstractmethod
  54:     def save_all(self) -> dict[str, Any]:
  55:         """Serialize full live session state (B_k + event log + UI buffers + live context)."""
  56:
  57:     @abstractmethod
  58:     def save_all_structural(self) -> dict[str, Any]:
  59:         """Serialize live structural session state without transient attachment/catalog buffers."""
  60:
  61:     @abstractmethod
  62:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
  63:         """Restore boundary state onto a fresh session instance; return False if identity is rejected."""
  64:
  65:     @abstractmethod
  66:     def observe(self) -> dict[str, Any]:
  67:         """Return raw observation dictionary before environment normalization."""
  68:
  69:     @abstractmethod
  70:     def observe_surface_ui(self) -> dict[str, Any]:
  71:         """Return client-side surface UI state (current visible fields and step index) for B2 baseline."""
  72:
  73:     @staticmethod
  74:     def serialized_size_bytes(obj: dict[str, Any]) -> int:
  75:         """Compute canonical compact UTF-8 JSON byte length."""
  76:         return len(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8"))
  77:
  78:     @staticmethod
  79:     def json_roundtrip(obj: dict[str, Any]) -> dict[str, Any]:
  80:         """Enforce strict JSON boundary isolation with zero shared mutable references."""
  81:         return json.loads(json.dumps(obj, sort_keys=True))
```
**Giải thích từng dòng:**

- : Import `ABC`/`abstractmethod` (lớp trừu tượng), `json`, `Any`. Định nghĩa bí danh kiểu `BoundaryFlags` — bộ 4 boolean bật/tắt 4 thành phần biên `(I, D, P, R)`.
- ** (`CONFIG_TO_FLAGS`)**: Ánh xạ 5 tên cấu hình của E1 (`"full"`, `"-I"`, `"-D"`, `"-P"`, `"-R"`) sang bộ cờ tương ứng.
- ** (`FAULT_CLASS_BY_CONFIG`)**: Khai báo lớp lỗi lý thuyết kỳ vọng khi tắt từng thành phần, dùng để đối chiếu với lớp lỗi quan sát được trong `exp/e1.py`.
- ** (`class WorkflowSUT`)**: Khai báo lớp cơ sở chung cho cả Workflow A và Workflow B (và cả các mutant kế thừa sau này), kèm thuộc tính `workflow_id` (`"A"` hoặc `"B"`).
- ** (10 phương thức trừu tượng)**:
  - `run_step` : thực thi 1 bước theo `step_idx` và `payload`.
  - `get_next_step` : trả về chỉ số bước kế tiếp dựa vào tiến trình hiện tại, hoặc `None` nếu xong.
  - `finalize_resumed_session` : móc nối xử lý sau khi chạy hết các bước còn lại (hữu ích khi mutant cần flush tác động trễ).
  - `replay_effect` : gửi lại yêu cầu có tác động ngoài cho `MR4`.
  - `save` : đóng gói $B_k$ theo `flags`.
  - `save_all` : đóng gói toàn bộ phiên có cả buffer tệp/kho.
  - `save_all_structural` : đóng gói trạng thái cấu trúc không gồm buffer tệp/kho — để đo tỉ lệ minh bạch, tránh bị phản biện là "cố tình nhồi buffer cho `save-all` phình to".
  - `restore` : nạp `snapshot` vào phiên mới; trả `False` nếu từ chối danh tính.
  - `observe` : đọc quan sát thô từ kho bền vững.
  - `observe_surface_ui` : đọc trạng thái hiển thị bề mặt trên RAM cho baseline `B2`.
- ** (`serialized_size_bytes`)**: Tuần tự hóa `obj` thành JSON tối giản không khoảng trắng (`separators=(",", ":")`), sắp xếp khóa (`sort_keys=True`) rồi đếm số byte UTF-8. Dùng thống nhất để tính tỉ lệ $|B_k| / |\text{save\_all}|$.
- ** (`json_roundtrip`)**: Biến `obj` thành chuỗi JSON rồi parse lại thành dict mới hoàn toàn. Đây là cơ chế **cô lập bộ nhớ tuyệt đối** giữa phiên cũ và phiên mới: sửa dict trả về không bao giờ ảnh hưởng đến object gốc.

---

#### File 3: `sut/workflow_a.py` (419 dòng)

Liên kết nguồn: [`../sut/workflow_a.py`](../../sut/workflow_a.py)

##### Phần 3A — `SubmissionStore` : Kho lưu hồ sơ bền vững bên ngoài ($\Sigma$)

[Nguồn hiện hành sut/workflow_a.py L1–L90](../../sut/workflow_a.py#L1-L90)


```python
   1: """Workflow A: 5-step application form SUT with in-memory SubmissionStore."""
   2:
   3: from __future__ import annotations
   4:
   5: import hashlib
   6: from typing import Any
   7:
   8: from sut.base import BoundaryFlags, WorkflowSUT
   9: from sut.clock import FakeClock
  10:
  11:
  12: class SubmissionStore:
  13:     """In-memory external submission store with optional op_id deduplication."""
  14:
  15:     def __init__(self) -> None:
  16:         self._records: list[dict[str, Any]] = []
  17:         self._seq: int = 0
  18:
  19:     def submit(
  20:         self,
  21:         op_id: str,
  22:         owner: str,
  23:         full_name: str,
  24:         email: str,
  25:         national_id: str,
  26:         has_dependents: bool,
  27:         dependents: list[Any],
  28:         attachment_name: str,
  29:         file_hash: str,
  30:         declared: bool,
  31:         created_at: str,
  32:         dedupe_enabled: bool = True,
  33:     ) -> dict[str, Any]:
  34:         """Persist a submission record, deduplicating by ``op_id`` when enabled."""
  35:         if dedupe_enabled:
  36:             existing = self.find_by_op_id(op_id)
  37:             if existing is not None:
  38:                 return dict(existing)
  39:
  40:         self._seq += 1
  41:         record: dict[str, Any] = {
  42:             "record_id": f"rec_{self._seq:04d}",
  43:             "op_id": op_id,
  44:             "owner": owner,
  45:             "full_name": full_name,
  46:             "email": email,
  47:             "national_id": national_id,
  48:             "has_dependents": bool(has_dependents),
  49:             "dependents": [dict(d) if isinstance(d, dict) else d for d in dependents],
  50:             "attachment_name": attachment_name,
  51:             "file_hash": file_hash,
  52:             "declared": bool(declared),
  53:             "created_at": created_at,
  54:         }
  55:         self._records.append(record)
  56:         return dict(record)
  57:
  58:     def count(self) -> int:
  59:         """Return total number of stored submission records."""
  60:         return len(self._records)
  61:
  62:     def records(self) -> list[dict[str, Any]]:
  63:         """Return shallow-cloned list of stored submission records."""
  64:         return [
  65:             {
  66:                 **r,
  67:                 "dependents": [dict(d) if isinstance(d, dict) else d for d in r["dependents"]],
  68:             }
  69:             for r in self._records
  70:         ]
  71:
  72:     def latest(self) -> dict[str, Any] | None:
  73:         """Return the most recently committed record, or None if empty."""
  74:         if not self._records:
  75:             return None
  76:         r = self._records[-1]
  77:         return {
  78:             **r,
  79:             "dependents": [dict(d) if isinstance(d, dict) else d for d in r["dependents"]],
  80:         }
  81:
  82:     def find_by_op_id(self, op_id: str) -> dict[str, Any] | None:
  83:         """Return the first record matching ``op_id``, or None."""
  84:         for r in self._records:
  85:             if r["op_id"] == op_id:
  86:                 return {
  87:                     **r,
  88:                     "dependents": [dict(d) if isinstance(d, dict) else d for d in r["dependents"]],
  89:                 }
  90:         return None
```
**Giải thích**

- : Import `hashlib` (băm SHA-256 cho `file_hash`, `session_token`, `nonce`), `BoundaryFlags`, `WorkflowSUT`, `FakeClock`.
- ** (`SubmissionStore.__init__`)**: Mô phỏng kho lưu trữ hồ sơ phía server. `_records` là danh sách bản ghi đã nộp thành công; `_seq` là bộ đếm tăng dần sinh mã bản ghi (`rec_0001`, `rec_0002`, ...).
- ** (`submit`)**:
  - : Khi `dedupe_enabled=True` (mặc định ở bản vàng), tìm xem `op_id` này đã từng được nộp chưa. Nếu có rồi thì trả về bản sao bản ghi cũ ngay lập tức, **không chèn thêm** — đây là cơ chế chống nộp trùng (idempotent submit). *(Tham số `dedupe_enabled` tồn tại để mutant `M12` ở E2 có thể tắt nó đi.)*
  - : Nếu là `op_id` mới, tăng `_seq`, dựng dict `record` với `record_id`, copy sạch danh sách `dependents`  để tách tham chiếu với biến RAM của phiên client, append vào `self._records`, và trả bản sao.
- ** (`count`, `records`, `latest`, `find_by_op_id`)**:
  - `count` : đếm tổng số lần nộp — oracle `MR4` dùng số này để phát hiện nộp trùng.
  - `records` : trả danh sách tất cả bản ghi đã clone sạch.
  - `latest` : trả bản ghi nộp gần nhất hoặc `None` nếu chưa nộp.
  - `find_by_op_id` : quét tuyến tính tìm bản ghi đầu tiên khớp `op_id`.

##### Phần 3B — `WorkflowA`: Khởi tạo phiên, Token tạm & Thực thi từng bước 

[Nguồn hiện hành sut/workflow_a.py L91–L270](../../sut/workflow_a.py#L91-L270)


```python
  91:
  92:
  93: class WorkflowA(WorkflowSUT):
  94:     """5-step application workflow (personal info -> [dependents] -> attachment -> declare -> submit)."""
  95:
  96:     workflow_id = "A"
  97:
  98:     _STEP_ACTIONS = {
  99:         1: "personal_info",
 100:         2: "household_dependents",
 101:         3: "attachment",
 102:         4: "declaration",
 103:         5: "submit",
 104:     }
 105:
 106:     def __init__(
 107:         self,
 108:         store: SubmissionStore,
 109:         clock: FakeClock,
 110:         user_id: str,
 111:         device_id: str,
 112:         session_seq: int = 0,
 113:     ) -> None:
 114:         self.store = store
 115:         self.clock = clock
 116:         self.user_id = user_id
 117:         self.device_id = device_id
 118:         self.session_seq = session_seq
 119:
 120:         self.session_id = f"sess_A_{user_id}_{session_seq:04d}"
 121:         self.op_id = f"op_A_{session_seq:04d}"
 122:         self.effect_committed = False
 123:
 124:         self.current_step = 0
 125:         self.completed_steps: list[int] = []
 126:         self.has_dependents = False
 127:
 128:         # Workflow data fields (D)
 129:         self.full_name = ""
 130:         self.email = ""
 131:         self.national_id = ""
 132:         self.dependents: list[Any] = []
 133:         self.attachment_name = ""
 134:         self.file_hash = ""
 135:         self.declared = False
 136:
 137:         # Live-only session overhead
 138:         self._refresh_seq = 0
 139:         self.session_token = ""
 140:         self.nonce = ""
 141:         self._refresh_volatile_tokens()
 142:         self._event_log: list[dict[str, Any]] = []
 143:         self._validation_cache: dict[str, Any] = {}
 144:         self._draft_history: list[dict[str, Any]] = []
 145:         self._raw_attachment_buffer: str | None = None
 146:
 147:     def _refresh_volatile_tokens(self) -> None:
 148:         """Deterministically derive volatile session_token and nonce without global RNG or wall clock."""
 149:         self._refresh_seq += 1
 150:         seed_material = (
 151:             f"A|{self.user_id}|{self.device_id}|{self.session_id}|"
 152:             f"{self.session_seq}|{self._refresh_seq}|{self.clock.now_iso()}"
 153:         )
 154:         self.session_token = hashlib.sha256(f"tok:{seed_material}".encode("utf-8")).hexdigest()[:24]
 155:         self.nonce = hashlib.sha256(f"nonce:{seed_material}".encode("utf-8")).hexdigest()[:16]
 156:
 157:     def _reset_data_fields(self) -> None:
 158:         self.full_name = ""
 159:         self.email = ""
 160:         self.national_id = ""
 161:         self.dependents = []
 162:         self.attachment_name = ""
 163:         self.file_hash = ""
 164:         self.declared = False
 165:         self._raw_attachment_buffer = None
 166:
 167:     def _commit_submission(self, effective_op_id: str) -> dict[str, Any]:
 168:         record = self.store.submit(
 169:             op_id=effective_op_id,
 170:             owner=self.user_id,
 171:             full_name=self.full_name,
 172:             email=self.email,
 173:             national_id=self.national_id,
 174:             has_dependents=self.has_dependents,
 175:             dependents=self.dependents,
 176:             attachment_name=self.attachment_name,
 177:             file_hash=self.file_hash,
 178:             declared=self.declared,
 179:             created_at=self.clock.now_iso(),
 180:             dedupe_enabled=True,
 181:         )
 182:         self.effect_committed = True
 183:         return record
 184:
 185:     def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
 186:         if step_idx not in self._STEP_ACTIONS:
 187:             raise ValueError(f"Invalid WorkflowA step index: {step_idx}")
 188:
 189:         self.clock.advance(1.0)
 190:         ts = self.clock.now_iso()
 191:         if op_id is not None:
 192:             self.op_id = op_id
 193:
 194:         result: dict[str, Any] = {"step": step_idx, "timestamp": ts}
 195:
 196:         if step_idx == 1:
 197:             self.full_name = str(payload.get("full_name", ""))
 198:             self.email = str(payload.get("email", ""))
 199:             self.national_id = str(payload.get("national_id", ""))
 200:             self.has_dependents = bool(payload.get("has_dependents", False))
 201:             if not self.has_dependents:
 202:                 self.dependents = []
 203:         elif step_idx == 2:
 204:             raw_deps = payload.get("dependents", [])
 205:             self.dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
 206:         elif step_idx == 3:
 207:             self.attachment_name = str(payload.get("attachment_name", ""))
 208:             if "raw_content" in payload:
 209:                 raw_content = str(payload["raw_content"])
 210:                 self.file_hash = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()
 211:                 self._raw_attachment_buffer = raw_content
 212:             elif "file_hash" in payload:
 213:                 self.file_hash = str(payload["file_hash"])
 214:                 self._raw_attachment_buffer = ""
 215:             else:
 216:                 self.file_hash = hashlib.sha256(b"").hexdigest()
 217:                 self._raw_attachment_buffer = ""
 218:         elif step_idx == 4:
 219:             self.declared = bool(payload.get("declared", True))
 220:         elif step_idx == 5:
 221:             effective_op_id = op_id if op_id is not None else self.op_id
 222:             record = self._commit_submission(effective_op_id)
 223:             result["record_id"] = record["record_id"]
 224:             result["op_id"] = effective_op_id
 225:
 226:         self.current_step = step_idx
 227:         if step_idx not in self.completed_steps:
 228:             self.completed_steps.append(step_idx)
 229:
 230:         self._event_log.append(
 231:             {
 232:                 "step": step_idx,
 233:                 "action": self._STEP_ACTIONS[step_idx],
 234:                 "timestamp": ts,
 235:                 "payload_keys": sorted(payload.keys()),
 236:             }
 237:         )
 238:         self._validation_cache[f"step_{step_idx}"] = {
 239:             "valid": True,
 240:             "validated_at": ts,
 241:         }
 242:         self._draft_history.append(
 243:             {
 244:                 "step": step_idx,
 245:                 "timestamp": ts,
 246:                 "has_dependents": self.has_dependents,
 247:             }
 248:         )
 249:         return result
 250:
 251:     def get_next_step(self) -> int | None:
 252:         if self.current_step == 0:
 253:             return 1
 254:         if self.current_step == 1:
 255:             return 2 if self.has_dependents else 3
 256:         if self.current_step == 2:
 257:             return 3
 258:         if self.current_step == 3:
 259:             return 4
 260:         if self.current_step == 4:
 261:             return 5
 262:         return None
 263:
 264:     def finalize_resumed_session(self) -> None:
 265:         """No-op after resumption; missing (R) faults surface on effect replay."""
 266:         return None
 267:
 268:     def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
 269:         effective_op_id = op_id if op_id is not None else self.op_id
 270:         return self._commit_submission(effective_op_id)
```
**Giải thích**

- : Khai báo `WorkflowA` với `workflow_id = "A"` và từ điển ánh xạ 5 chỉ số bước sang tên hành động.
- ** (`__init__`)**: Khởi tạo toàn bộ trạng thái RAM của **1 phiên client**:
  - : Lưu tham chiếu tới `store` ($\Sigma$), `clock`, `user_id`, `device_id`, `session_seq`.
  - : Sinh `session_id` và `op_id = f"op_A_{session_seq:04d}"`. Chú ý `session_seq=0` cho phiên đầu (`op_A_0000`) và `session_seq=1` cho phiên mở lại (`op_A_0001`).
  - : Trạng thái tiến trình `P` ban đầu (`current_step=0`, `completed_steps=[]`, `has_dependents=False`).
  - : Trạng thái dữ liệu `D` ban đầu (toàn bộ rỗng).
  - : Trạng thái phụ chỉ sống trên RAM (`session_token`, `nonce`, `_event_log`, `_validation_cache`, `_draft_history`, `_raw_attachment_buffer`). Gọi ngay `_refresh_volatile_tokens` .
- ** (`_refresh_volatile_tokens`)**: Sinh `session_token` (24 hex) và `nonce` (16 hex) bằng SHA-256 trên chuỗi định danh + `clock.now_iso`. Mỗi lần mở phiên mới hay `restore` thì `clock` đã tăng $+60\text{s}$ nên token/nonce luôn thay đổi tự nhiên như web thật, nhưng vẫn hoàn toàn tất định (không dùng `uuid4`).
- ** (`_reset_data_fields`)**: Đặt lại toàn bộ trường dữ liệu `D` và buffer tệp về rỗng — được gọi khi snapshot thiếu `"D"` (`-D`).
- ** (`_commit_submission`)**: Gọi `self.store.submit(...)` với `dedupe_enabled=True`, đánh dấu `self.effect_committed = True`, trả về bản ghi.
- ** (`run_step`)**:
  - : Chặn `step_idx` ngoài `1..5`; tua đồng hồ `+1.0s`; cập nhật `self.op_id` nếu caller ép `op_id`.
  - ** (Bước 1)**: Ghi thông tin cá nhân và cờ `has_dependents`. Nếu `False`, xóa rỗng `dependents`.
  - ** (Bước 2)**: Lưu danh sách người phụ thuộc (clone từng dict con).
  - ** (Bước 3)**: Lưu tên tệp; nếu có `raw_content`, tính SHA-256 lưu vào `self.file_hash` (sẽ vào `B_k`) và cất nội dung thô vào `self._raw_attachment_buffer` (chỉ ở RAM / `save_all`). Hỗ trợ nhánh dự phòng `file_hash` trực tiếp hoặc rỗng.
  - ** (Bước 4)**: Lưu cờ cam kết `declared`.
  - ** (Bước 5)**: Chốt nộp hồ sơ bằng `_commit_submission(effective_op_id)` và trả về `record_id`, `op_id`.
  - : Cập nhật `current_step = step_idx` và thêm `step_idx` vào `completed_steps` nếu chưa có.
  - : Ghi nhận dấu vết hoạt động vào `_event_log`, `_validation_cache`, `_draft_history` (mô phỏng các cấu trúc phụ trợ có thật của ứng dụng web/mobile).
- ** (`get_next_step`)**: Hàm điều hướng bước động. Đặc biệt : sau bước 1, nếu `self.has_dependents` là `True` thì sang bước `2`, ngược lại nhảy sang bước `3`.
- ** (`finalize_resumed_session`, `replay_effect`)**: `finalize_resumed_session` không làm gì trên bản vàng để tránh can thiệp vào tính trực giao `-R`; `replay_effect` gọi lại `_commit_submission` với `self.op_id` hiện tại.

##### Phần 3C — `WorkflowA`: `save`, `save_all`, `restore`, `observe` 

[Nguồn hiện hành sut/workflow_a.py L271–L419](../../sut/workflow_a.py#L271-L419)


```python
 271:
 272:     def _build_boundary_dict(self, flags: BoundaryFlags) -> dict[str, Any]:
 273:         use_i, use_d, use_p, use_r = flags
 274:         snapshot: dict[str, Any] = {}
 275:         if use_i:
 276:             snapshot["I"] = {
 277:                 "user_id": self.user_id,
 278:                 "device_id": self.device_id,
 279:                 "session_id": self.session_id,
 280:             }
 281:         if use_d:
 282:             snapshot["D"] = {
 283:                 "full_name": self.full_name,
 284:                 "email": self.email,
 285:                 "national_id": self.national_id,
 286:                 "dependents": [dict(d) if isinstance(d, dict) else d for d in self.dependents],
 287:                 "attachment_name": self.attachment_name,
 288:                 "file_hash": self.file_hash,
 289:                 "declared": self.declared,
 290:             }
 291:         if use_p:
 292:             snapshot["P"] = {
 293:                 "current_step": self.current_step,
 294:                 "completed_steps": list(self.completed_steps),
 295:                 "has_dependents": self.has_dependents,
 296:             }
 297:         if use_r:
 298:             snapshot["R"] = {
 299:                 "op_id": self.op_id,
 300:                 "effect_committed": self.effect_committed,
 301:             }
 302:         return snapshot
 303:
 304:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 305:         del cut_k
 306:         return self.json_roundtrip(self._build_boundary_dict(flags))
 307:
 308:     def save_all_structural(self) -> dict[str, Any]:
 309:         ui_buffers: dict[str, Any] = {
 310:             "validation_cache": dict(self._validation_cache),
 311:             "session_token": self.session_token,
 312:             "nonce": self.nonce,
 313:             "draft_history": list(self._draft_history),
 314:         }
 315:         payload = self._build_boundary_dict((True, True, True, True))
 316:         payload["event_log"] = list(self._event_log)
 317:         payload["ui_buffers"] = ui_buffers
 318:         return self.json_roundtrip(payload)
 319:
 320:     def save_all(self) -> dict[str, Any]:
 321:         payload = self.save_all_structural()
 322:         if 3 in self.completed_steps and self._raw_attachment_buffer is not None:
 323:             payload["ui_buffers"]["raw_attachment_buffer"] = self._raw_attachment_buffer
 324:         return self.json_roundtrip(payload)
 325:
 326:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 327:         if "I" in snapshot:
 328:             identity = snapshot["I"]
 329:             if identity.get("user_id") != user_id:
 330:                 return False
 331:             self.user_id = user_id
 332:             self.device_id = device_id
 333:             self.session_id = str(identity["session_id"])
 334:         else:
 335:             # Missing (I): caller identity is accepted blindly without ownership verification.
 336:             self.user_id = user_id
 337:             self.device_id = device_id
 338:
 339:         if "D" in snapshot:
 340:             data = snapshot["D"]
 341:             self.full_name = str(data.get("full_name", ""))
 342:             self.email = str(data.get("email", ""))
 343:             self.national_id = str(data.get("national_id", ""))
 344:             raw_deps = data.get("dependents", [])
 345:             self.dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
 346:             self.attachment_name = str(data.get("attachment_name", ""))
 347:             self.file_hash = str(data.get("file_hash", ""))
 348:             self.declared = bool(data.get("declared", False))
 349:         else:
 350:             self._reset_data_fields()
 351:
 352:         if "P" in snapshot:
 353:             progress = snapshot["P"]
 354:             self.current_step = int(progress.get("current_step", 0))
 355:             self.completed_steps = [int(s) for s in progress.get("completed_steps", [])]
 356:             self.has_dependents = bool(progress.get("has_dependents", False))
 357:         else:
 358:             self.current_step = 0
 359:             self.completed_steps = []
 360:             self.has_dependents = False
 361:
 362:         if "R" in snapshot:
 363:             receipt = snapshot["R"]
 364:             self.op_id = str(receipt["op_id"])
 365:             self.effect_committed = bool(receipt.get("effect_committed", False))
 366:         else:
 367:             self.effect_committed = False
 368:
 369:         self.clock.advance(60.0)
 370:         self._refresh_volatile_tokens()
 371:         return True
 372:
 373:     def observe(self) -> dict[str, Any]:
 374:         latest = self.store.latest()
 375:         records = self.store.records()
 376:         final_record: dict[str, Any] | None = None
 377:         if latest is not None:
 378:             final_record = {
 379:                 "personal_info": {
 380:                     "full_name": latest["full_name"],
 381:                     "email": latest["email"],
 382:                     "national_id": latest["national_id"],
 383:                     "has_dependents": latest["has_dependents"],
 384:                 },
 385:                 "dependents": [dict(d) if isinstance(d, dict) else d for d in latest["dependents"]],
 386:                 "attachment_name": latest["attachment_name"],
 387:                 "file_hash": latest["file_hash"],
 388:                 "declared": latest["declared"],
 389:                 "owner": latest["owner"],
 390:             }
 391:         obs: dict[str, Any] = {
 392:             "final_record": final_record,
 393:             "current_step": self.current_step,
 394:             "submitted_count": self.store.count(),
 395:             "record_id": latest["record_id"] if latest is not None else "",
 396:             "submission_ids": [r["record_id"] for r in records],
 397:             "timestamps": [e["timestamp"] for e in self._event_log],
 398:             "session_token": self.session_token,
 399:             "nonce": self.nonce,
 400:             "unordered_tags": [f"step_{s}" for s in self.completed_steps],
 401:         }
 402:         return self.json_roundtrip(obs)
 403:
 404:     def observe_surface_ui(self) -> dict[str, Any]:
 405:         return self.json_roundtrip(
 406:             {
 407:                 "personal_info": {
 408:                     "full_name": self.full_name,
 409:                     "email": self.email,
 410:                     "national_id": self.national_id,
 411:                     "has_dependents": self.has_dependents,
 412:                 },
 413:                 "dependents": [dict(d) if isinstance(d, dict) else d for d in self.dependents],
 414:                 "attachment_name": self.attachment_name,
 415:                 "file_hash": self.file_hash,
 416:                 "declared": self.declared,
 417:                 "current_step": self.current_step,
 418:             }
 419:         )
```
**Giải thích**

- ** (`_build_boundary_dict`, `save`)**: Giải nén `flags` thành 4 biến boolean; chỉ đóng gói đúng các khối được bật (`"I"`, `"D"`, `"P"`, `"R"`). `save` không nhét `cut_k` vào payload để giữ đúng cấu trúc tối giản $B_k$, rồi chạy qua `self.json_roundtrip(...)`.
- ** (`save_all_structural`, `save_all`)**:
  - `save_all_structural` gộp đầy đủ 4 khối biên + `event_log` + `ui_buffers` (`validation_cache`, `session_token`, `nonce`, `draft_history`).
  - `save_all` bổ sung thêm `raw_attachment_buffer` (~1.500 byte) khi bước 3 đã hoàn tất.
- ** (`restore`)**:
  - ** (`I`)**: Có `"I"` thì kiểm tra `identity.get("user_id") != user_id` $\Rightarrow$ khác người dùng lập tức trả `False` (từ chối). Cùng người dùng (kể cả khác `device_id`) thì cho phép và cập nhật `self.device_id = device_id`, giữ `session_id` cũ. Thiếu `"I"` (`-I`) $\Rightarrow$ nhận bừa `user_id` của người gọi mà không kiểm tra!
  - ** (`D`)**: Có `"D"` thì nạp lại 7 trường nghiệp vụ; thiếu `"D"` (`-D`) thì gọi `_reset_data_fields` xóa sạch RAM.
  - ** (`P`)**: Có `"P"` thì khôi phục `current_step`, `completed_steps`, `has_dependents`; thiếu `"P"` (`-P`) thì đẩy về bước `0`, `completed_steps = []`, `has_dependents = False`.
  - ** (`R`)**: Có `"R"` thì khôi phục `op_id` cũ (`op_A_0000`) và `effect_committed`; thiếu `"R"` (`-R`) thì **không ghi đè `self.op_id`** (nên phiên mới vẫn mang `op_A_0001` mới tinh) và đặt `effect_committed = False`.
  - : Tua `clock` thêm `60.0` giây, làm mới `session_token`/`nonce`, trả `True`.
- ** (`observe`)**: Đọc trực tiếp bản ghi đã lưu bền vững từ `self.store`. Chú ý: ở bước `post-commit` (`k=5`) nếu tắt `-D`, RAM của `sut_post` bị xóa trắng nhưng `self.store.latest` vẫn còn nguyên dữ liệu đã nộp trước khi ngắt $\Rightarrow$ `observe` vẫn khớp $W(x)$ (phản ánh đúng ngữ nghĩa thực tế là hồ sơ đã nộp thành công xuống server).
- ** (`observe_surface_ui`)**: Trả dữ liệu đang hiển thị trên RAM client (không có `final_record` bọc ngoài và không đụng `store`), dành cho baseline `B2`.

---

#### File 4: `sut/sqlite_ledger.py` (364 dòng)

Liên kết nguồn: [`../sut/sqlite_ledger.py`](../../sut/sqlite_ledger.py)

##### Phần 4A — Khởi tạo Schema 4 bảng & Hàm Seed dữ liệu 

[Nguồn hiện hành sut/sqlite_ledger.py L1–L108](../../sut/sqlite_ledger.py#L1-L108)


```python
   1: """In-memory SQLite transactional ledger for Workflow B (TPC-C style order entry)."""
   2:
   3: from __future__ import annotations
   4:
   5: import json
   6: import sqlite3
   7: from typing import Any
   8:
   9:
  10: class SQLiteLedger:
  11:     """In-memory SQLite ledger backing customers, inventory, orders, and ledger_entries."""
  12:
  13:     def __init__(self) -> None:
  14:         self._conn = sqlite3.connect(":memory:")
  15:         self._conn.row_factory = sqlite3.Row
  16:         self._order_seq = 0
  17:         self._entry_seq = 0
  18:         self._init_schema()
  19:
  20:     def _init_schema(self) -> None:
  21:         with self._conn:
  22:             self._conn.executescript(
  23:                 """
  24:                 CREATE TABLE IF NOT EXISTS customers (
  25:                     customer_id TEXT PRIMARY KEY,
  26:                     name TEXT NOT NULL DEFAULT '',
  27:                     balance REAL NOT NULL DEFAULT 0.0,
  28:                     credit_limit REAL NOT NULL DEFAULT 0.0
  29:                 );
  30:
  31:                 CREATE TABLE IF NOT EXISTS inventory (
  32:                     warehouse_id TEXT NOT NULL,
  33:                     item_id TEXT NOT NULL,
  34:                     item_name TEXT NOT NULL DEFAULT '',
  35:                     stock INTEGER NOT NULL DEFAULT 0,
  36:                     unit_price REAL NOT NULL DEFAULT 0.0,
  37:                     PRIMARY KEY (warehouse_id, item_id)
  38:                 );
  39:
  40:                 CREATE TABLE IF NOT EXISTS orders (
  41:                     order_id TEXT PRIMARY KEY,
  42:                     op_id TEXT NOT NULL,
  43:                     owner TEXT NOT NULL,
  44:                     customer_id TEXT NOT NULL,
  45:                     warehouse_id TEXT NOT NULL,
  46:                     items_json TEXT NOT NULL,
  47:                     total_amount REAL NOT NULL,
  48:                     confirmed INTEGER NOT NULL DEFAULT 0,
  49:                     invoice_no TEXT NOT NULL,
  50:                     created_at TEXT NOT NULL
  51:                 );
  52:
  53:                 CREATE TABLE IF NOT EXISTS ledger_entries (
  54:                     entry_id TEXT PRIMARY KEY,
  55:                     op_id TEXT NOT NULL,
  56:                     order_id TEXT NOT NULL,
  57:                     owner TEXT NOT NULL,
  58:                     customer_id TEXT NOT NULL,
  59:                     warehouse_id TEXT NOT NULL,
  60:                     amount REAL NOT NULL,
  61:                     status TEXT NOT NULL,
  62:                     created_at TEXT NOT NULL
  63:                 );
  64:                 """
  65:             )
  66:
  67:     def seed_customer(
  68:         self,
  69:         customer_id: str,
  70:         balance: float = 10000.0,
  71:         name: str = "",
  72:         credit_limit: float = 10000.0,
  73:     ) -> None:
  74:         """Insert or update a customer balance record."""
  75:         with self._conn:
  76:             self._conn.execute(
  77:                 """
  78:                 INSERT INTO customers (customer_id, name, balance, credit_limit)
  79:                 VALUES (?, ?, ?, ?)
  80:                 ON CONFLICT(customer_id) DO UPDATE SET
  81:                     name = excluded.name,
  82:                     balance = excluded.balance,
  83:                     credit_limit = excluded.credit_limit
  84:                 """,
  85:                 (customer_id, name, float(balance), float(credit_limit)),
  86:             )
  87:
  88:     def seed_item(
  89:         self,
  90:         warehouse_id: str,
  91:         item_id: str,
  92:         stock: int = 100,
  93:         unit_price: float = 10.0,
  94:         item_name: str = "",
  95:     ) -> None:
  96:         """Insert or update a warehouse inventory item."""
  97:         with self._conn:
  98:             self._conn.execute(
  99:                 """
 100:                 INSERT INTO inventory (warehouse_id, item_id, item_name, stock, unit_price)
 101:                 VALUES (?, ?, ?, ?, ?)
 102:                 ON CONFLICT(warehouse_id, item_id) DO UPDATE SET
 103:                     item_name = excluded.item_name,
 104:                     stock = excluded.stock,
 105:                     unit_price = excluded.unit_price
 106:                 """,
 107:                 (warehouse_id, item_id, item_name, int(stock), float(unit_price)),
 108:             )
```
**Giải thích**

- : Import `json` (lưu `items_json` vào SQLite) và thư viện chuẩn `sqlite3`.
- ** (`__init__`)**: Mở kết nối SQLite trên RAM (`":memory:"`) — nhanh, cô lập hoàn toàn giữa các ca kiểm thử, không tạo file rác trên đĩa. Đặt `row_factory = sqlite3.Row` để đọc kết quả theo tên cột (`row["balance"]`). Khởi tạo hai bộ đếm tuần tự `_order_seq`, `_entry_seq` và tạo bảng qua `_init_schema`.
- ** (`_init_schema`)**: Tạo 4 bảng quan hệ trong một transaction (`with self._conn:`):
  - `customers` : mã khách (`PRIMARY KEY`), tên, số dư `balance`, hạn mức tín dụng.
  - `inventory` : tồn kho theo cặp khóa chính `(warehouse_id, item_id)`, số lượng `stock`, đơn giá `unit_price`.
  - `orders` : đơn hàng gồm `order_id`, `op_id`, `owner`, `customer_id`, `warehouse_id`, `items_json`, `total_amount`, cờ `confirmed` (`0` hoặc `1`), `invoice_no`, `created_at`.
  - `ledger_entries` : bút toán sổ cái kế toán gồm `entry_id`, `op_id`, `order_id`, `owner`, `amount`, `status` (`COMMITTED` $\rightarrow$ `CONFIRMED`), `created_at`.
- ** (`seed_customer`, `seed_item`)**: Hai hàm upsert (`INSERT ... ON CONFLICT DO UPDATE`) để nạp dữ liệu nền ban đầu (số dư khách và tồn kho) trước khi phiên Workflow B bắt đầu chạy.

##### Phần 4B — Giao dịch `commit_payment` & `confirm_order` 

[Nguồn hiện hành sut/sqlite_ledger.py L109–L275](../../sut/sqlite_ledger.py#L109-L275)


```python
 109:
 110:     def commit_payment(
 111:         self,
 112:         op_id: str,
 113:         owner: str,
 114:         customer_id: str,
 115:         warehouse_id: str,
 116:         items: list[dict[str, Any]],
 117:         total_amount: float,
 118:         created_at: str,
 119:         dedupe_enabled: bool = True,
 120:     ) -> dict[str, Any]:
 121:         """Atomically record order + ledger entry and deduct customer balance & inventory stock."""
 122:         with self._conn:
 123:             if dedupe_enabled:
 124:                 row = self._conn.execute(
 125:                     """
 126:                     SELECT l.entry_id, l.order_id, o.invoice_no, l.status
 127:                     FROM ledger_entries l
 128:                     LEFT JOIN orders o ON o.order_id = l.order_id
 129:                     WHERE l.op_id = ?
 130:                     LIMIT 1
 131:                     """,
 132:                     (op_id,),
 133:                 ).fetchone()
 134:                 if row is not None:
 135:                     return {
 136:                         "entry_id": row["entry_id"],
 137:                         "order_id": row["order_id"],
 138:                         "invoice_no": row["invoice_no"] or "",
 139:                         "op_id": op_id,
 140:                         "status": row["status"],
 141:                         "deduplicated": True,
 142:                     }
 143:
 144:             cust = self._conn.execute(
 145:                 "SELECT balance FROM customers WHERE customer_id = ?",
 146:                 (customer_id,),
 147:             ).fetchone()
 148:             if cust is None:
 149:                 self._conn.execute(
 150:                     "INSERT INTO customers (customer_id, name, balance, credit_limit) VALUES (?, '', 0.0, 0.0)",
 151:                     (customer_id,),
 152:                 )
 153:             self._conn.execute(
 154:                 "UPDATE customers SET balance = round(balance - ?, 2) WHERE customer_id = ?",
 155:                 (float(total_amount), customer_id),
 156:             )
 157:
 158:             for item in items:
 159:                 item_id = str(item["item_id"])
 160:                 qty = int(item["qty"])
 161:                 unit_price = float(item.get("unit_price", 0.0))
 162:                 inv = self._conn.execute(
 163:                     "SELECT stock FROM inventory WHERE warehouse_id = ? AND item_id = ?",
 164:                     (warehouse_id, item_id),
 165:                 ).fetchone()
 166:                 if inv is None:
 167:                     self._conn.execute(
 168:                         "INSERT INTO inventory (warehouse_id, item_id, item_name, stock, unit_price) VALUES (?, ?, '', 0, ?)",
 169:                         (warehouse_id, item_id, unit_price),
 170:                     )
 171:                 self._conn.execute(
 172:                     "UPDATE inventory SET stock = stock - ? WHERE warehouse_id = ? AND item_id = ?",
 173:                     (qty, warehouse_id, item_id),
 174:                 )
 175:
 176:             self._order_seq += 1
 177:             self._entry_seq += 1
 178:             order_id = f"ord_{self._order_seq:04d}"
 179:             invoice_no = f"inv_{self._order_seq:04d}"
 180:             entry_id = f"led_{self._entry_seq:04d}"
 181:
 182:             self._conn.execute(
 183:                 """
 184:                 INSERT INTO orders (
 185:                     order_id, op_id, owner, customer_id, warehouse_id,
 186:                     items_json, total_amount, confirmed, invoice_no, created_at
 187:                 ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
 188:                 """,
 189:                 (
 190:                     order_id,
 191:                     op_id,
 192:                     owner,
 193:                     customer_id,
 194:                     warehouse_id,
 195:                     json.dumps(items, sort_keys=True),
 196:                     float(total_amount),
 197:                     invoice_no,
 198:                     created_at,
 199:                 ),
 200:             )
 201:             self._conn.execute(
 202:                 """
 203:                 INSERT INTO ledger_entries (
 204:                     entry_id, op_id, order_id, owner, customer_id,
 205:                     warehouse_id, amount, status, created_at
 206:                 ) VALUES (?, ?, ?, ?, ?, ?, ?, 'COMMITTED', ?)
 207:                 """,
 208:                 (
 209:                     entry_id,
 210:                     op_id,
 211:                     order_id,
 212:                     owner,
 213:                     customer_id,
 214:                     warehouse_id,
 215:                     float(total_amount),
 216:                     created_at,
 217:                 ),
 218:             )
 219:
 220:             return {
 221:                 "entry_id": entry_id,
 222:                 "order_id": order_id,
 223:                 "invoice_no": invoice_no,
 224:                 "op_id": op_id,
 225:                 "status": "COMMITTED",
 226:                 "deduplicated": False,
 227:             }
 228:
 229:     def confirm_order(
 230:         self,
 231:         op_id: str,
 232:         customer_id: str = "",
 233:         warehouse_id: str = "",
 234:     ) -> dict[str, Any] | None:
 235:         """Mark the order and ledger entry for ``op_id`` (or latest matching customer/warehouse) as confirmed."""
 236:         with self._conn:
 237:             cur = self._conn.execute(
 238:                 "UPDATE orders SET confirmed = 1 WHERE op_id = ?",
 239:                 (op_id,),
 240:             )
 241:             self._conn.execute(
 242:                 "UPDATE ledger_entries SET status = 'CONFIRMED' WHERE op_id = ?",
 243:                 (op_id,),
 244:             )
 245:             row = self._conn.execute(
 246:                 "SELECT order_id, op_id, confirmed, invoice_no FROM orders WHERE op_id = ? ORDER BY rowid DESC LIMIT 1",
 247:                 (op_id,),
 248:             ).fetchone()
 249:             if cur.rowcount == 0 and customer_id and warehouse_id:
 250:                 row = self._conn.execute(
 251:                     "SELECT order_id, op_id, confirmed, invoice_no FROM orders "
 252:                     "WHERE customer_id = ? AND warehouse_id = ? ORDER BY rowid DESC LIMIT 1",
 253:                     (customer_id, warehouse_id),
 254:                 ).fetchone()
 255:                 if row is not None:
 256:                     self._conn.execute(
 257:                         "UPDATE orders SET confirmed = 1 WHERE order_id = ?",
 258:                         (row["order_id"],),
 259:                     )
 260:                     self._conn.execute(
 261:                         "UPDATE ledger_entries SET status = 'CONFIRMED' WHERE order_id = ?",
 262:                         (row["order_id"],),
 263:                     )
 264:                     row = self._conn.execute(
 265:                         "SELECT order_id, op_id, confirmed, invoice_no FROM orders WHERE order_id = ?",
 266:                         (row["order_id"],),
 267:                     ).fetchone()
 268:             if row is None:
 269:                 return None
 270:             return {
 271:                 "order_id": row["order_id"],
 272:                 "op_id": row["op_id"],
 273:                 "confirmed": bool(row["confirmed"]),
 274:                 "invoice_no": row["invoice_no"],
 275:             }
```
**Giải thích**

- ** (`commit_payment`)**: Toàn bộ nằm trong `with self._conn:` nên là **một giao dịch SQLite nguyên tử (ACID)**:
  - : Kiểm tra chống trùng theo `op_id` trên bảng `ledger_entries`. Nếu đã tồn tại `op_id` này và `dedupe_enabled=True`, trả ngay thông tin bản ghi cũ kèm `"deduplicated": True` và thoát hàm (không đụng số dư hay tồn kho).
  - : Nếu khách chưa có trong bảng `customers` (vd do lỗi `-D` truyền `customer_id = ""`), tự tạo bản ghi `balance = 0.0` để tránh crash SQL; sau đó trừ số dư `round(balance - total_amount, 2)`.
  - : Duyệt từng dòng hàng trong `items`, đảm bảo hàng tồn tại trong `inventory` rồi trừ `stock = stock - qty`.
  - : Tăng bộ đếm tạo `order_id` (`ord_0001`), `invoice_no` (`inv_0001`), `entry_id` (`led_0001`). Chèn 1 dòng vào `orders` (`confirmed=0`, `items_json` đã `sort_keys=True`) và 1 dòng vào `ledger_entries` (`status='COMMITTED'`).
  - : Trả kết quả commit kèm `"deduplicated": False`.
- ** (`confirm_order`)**:
  - : Cập nhật `orders.confirmed = 1` và `ledger_entries.status = 'CONFIRMED'` theo `op_id`.
  - : *Vì sao có nhánh fallback này?* Khi chạy ablation `-R` ở điểm cắt `k=3` (`post-commit`), bước 3 đã commit với `op_B_0000`, còn phiên mở lại mang `op_B_0001`. Bước 4 gọi `confirm_order("op_B_0001")` sẽ có `cur.rowcount == 0`. Nhờ fallback tìm đơn gần nhất theo `(customer_id, warehouse_id)` để xác nhận, lỗi `-R` **không làm sai trường `confirmed` trong `MR1`**, bảo toàn **tính trực giao** để chỉ riêng `MR4` (`replay_effect`) mới bắt lỗi trùng thanh toán!

##### Phần 4C — Truy vấn Ảnh chụp `get_snapshot` & Đóng kết nối 

[Nguồn hiện hành sut/sqlite_ledger.py L276–L364](../../sut/sqlite_ledger.py#L276-L364)


```python
 276:
 277:     def get_snapshot(
 278:         self,
 279:         customer_id: str,
 280:         warehouse_id: str,
 281:         item_ids: list[str] | None = None,
 282:     ) -> dict[str, Any]:
 283:         """Read current customer balance, warehouse inventory, and ledger summary."""
 284:         entry_rows = self._conn.execute(
 285:             "SELECT entry_id FROM ledger_entries ORDER BY rowid ASC"
 286:         ).fetchall()
 287:         ledger_entry_ids = [r["entry_id"] for r in entry_rows]
 288:
 289:         latest_order_row = self._conn.execute(
 290:             "SELECT order_id, op_id, owner, customer_id, warehouse_id, items_json, "
 291:             "total_amount, confirmed, invoice_no "
 292:             "FROM orders ORDER BY rowid DESC LIMIT 1"
 293:         ).fetchone()
 294:         latest_order = (
 295:             {
 296:                 "order_id": latest_order_row["order_id"],
 297:                 "op_id": latest_order_row["op_id"],
 298:                 "owner": latest_order_row["owner"],
 299:                 "customer_id": latest_order_row["customer_id"],
 300:                 "warehouse_id": latest_order_row["warehouse_id"],
 301:                 "items": json.loads(latest_order_row["items_json"]),
 302:                 "total_amount": float(latest_order_row["total_amount"]),
 303:                 "confirmed": bool(latest_order_row["confirmed"]),
 304:                 "invoice_no": latest_order_row["invoice_no"],
 305:             }
 306:             if latest_order_row is not None
 307:             else None
 308:         )
 309:
 310:         eff_customer_id = customer_id or (latest_order["customer_id"] if latest_order is not None else "")
 311:         eff_warehouse_id = warehouse_id or (latest_order["warehouse_id"] if latest_order is not None else "")
 312:
 313:         cust_row = self._conn.execute(
 314:             "SELECT customer_id, name, balance, credit_limit FROM customers WHERE customer_id = ?",
 315:             (eff_customer_id,),
 316:         ).fetchone()
 317:         customer = (
 318:             {
 319:                 "customer_id": cust_row["customer_id"],
 320:                 "name": cust_row["name"],
 321:                 "balance": float(cust_row["balance"]),
 322:                 "credit_limit": float(cust_row["credit_limit"]),
 323:             }
 324:             if cust_row is not None
 325:             else None
 326:         )
 327:
 328:         if item_ids:
 329:             placeholders = ",".join("?" for _ in item_ids)
 330:             inv_rows = self._conn.execute(
 331:                 f"SELECT item_id, item_name, stock, unit_price FROM inventory "
 332:                 f"WHERE warehouse_id = ? AND item_id IN ({placeholders}) ORDER BY item_id",
 333:                 (eff_warehouse_id, *item_ids),
 334:             ).fetchall()
 335:         else:
 336:             inv_rows = self._conn.execute(
 337:                 "SELECT item_id, item_name, stock, unit_price FROM inventory "
 338:                 "WHERE warehouse_id = ? ORDER BY item_id",
 339:                 (eff_warehouse_id,),
 340:             ).fetchall()
 341:
 342:         inventory = {
 343:             r["item_id"]: {
 344:                 "item_name": r["item_name"],
 345:                 "stock": int(r["stock"]),
 346:                 "unit_price": float(r["unit_price"]),
 347:             }
 348:             for r in inv_rows
 349:         }
 350:         inventory_stock = {r["item_id"]: int(r["stock"]) for r in inv_rows}
 351:
 352:         return {
 353:             "customer": customer,
 354:             "warehouse_id": eff_warehouse_id,
 355:             "inventory": inventory,
 356:             "inventory_stock": inventory_stock,
 357:             "ledger_count": len(ledger_entry_ids),
 358:             "ledger_entry_ids": ledger_entry_ids,
 359:             "latest_order": latest_order,
 360:         }
 361:
 362:     def close(self) -> None:
 363:         """Close underlying SQLite connection."""
 364:         self._conn.close()
```
**Giải thích**

- : Đọc toàn bộ `entry_id` từ `ledger_entries` theo thứ tự chèn `rowid ASC`.
- : Đọc đơn hàng mới nhất từ `orders` (`ORDER BY rowid DESC LIMIT 1`), parse `items_json` lại thành list dict.
- : Chọn `eff_customer_id` và `eff_warehouse_id` — nếu phiên client bị mất `D` sau khi commit (nên `customer_id == ""`), tự lấy từ `latest_order` trong DB để đọc đúng số dư và tồn kho đã ghi bền vững.
- : Đọc thông tin khách hàng (`balance`, `credit_limit`) và toàn bộ mặt hàng của kho (`ORDER BY item_id` đảm bảo thứ tự tất định); dựng đồng thời `inventory` (chi tiết cho `_warehouse_inventory_view`) và `inventory_stock` (rút gọn `{item_id: stock}` cho `observe`).
- : Trả ảnh chụp DB hợp nhất; `close` giải phóng kết nối SQLite trong khối `finally`.

---

#### File 5: `sut/workflow_b.py` (319 dòng)

Liên kết nguồn: [`../sut/workflow_b.py`](../../sut/workflow_b.py)

##### Phần 5A — Khởi tạo phiên & Thực thi 4 bước TPC-C 

[Nguồn hiện hành sut/workflow_b.py L1–L183](../../sut/workflow_b.py#L1-L183)


```python
   1: """Workflow B: 4-step TPC-C order entry SUT backed by SQLiteLedger."""
   2:
   3: from __future__ import annotations
   4:
   5: import hashlib
   6: from typing import Any
   7:
   8: from sut.base import BoundaryFlags, WorkflowSUT
   9: from sut.clock import FakeClock
  10: from sut.sqlite_ledger import SQLiteLedger
  11:
  12:
  13: class WorkflowB(WorkflowSUT):
  14:     """4-step TPC-C order entry workflow (select customer/warehouse -> lines -> payment -> confirm)."""
  15:
  16:     workflow_id = "B"
  17:
  18:     _STEP_ACTIONS = {
  19:         1: "select_customer_warehouse",
  20:         2: "add_order_lines",
  21:         3: "payment",
  22:         4: "confirm",
  23:     }
  24:
  25:     def __init__(
  26:         self,
  27:         ledger: SQLiteLedger,
  28:         clock: FakeClock,
  29:         user_id: str,
  30:         device_id: str,
  31:         session_seq: int = 0,
  32:     ) -> None:
  33:         self.ledger = ledger
  34:         self.clock = clock
  35:         self.user_id = user_id
  36:         self.device_id = device_id
  37:         self.session_seq = session_seq
  38:
  39:         self.session_id = f"sess_B_{user_id}_{session_seq:04d}"
  40:         self.op_id = f"op_B_{session_seq:04d}"
  41:         self.effect_committed = False
  42:
  43:         self.current_step = 0
  44:         self.completed_steps: list[int] = []
  45:
  46:         # Workflow data fields (D)
  47:         self.customer_id = ""
  48:         self.warehouse_id = ""
  49:         self.items: list[dict[str, Any]] = []
  50:         self.total_amount = 0.0
  51:         self.confirmed = False
  52:
  53:         # Live-only session overhead
  54:         self._refresh_seq = 0
  55:         self.session_token = ""
  56:         self.nonce = ""
  57:         self._refresh_volatile_tokens()
  58:         self._event_log: list[dict[str, Any]] = []
  59:         self._validation_cache: dict[str, Any] = {}
  60:         self._draft_history: list[dict[str, Any]] = []
  61:         self._warehouse_inventory_view: dict[str, Any] | None = None
  62:
  63:     def _refresh_volatile_tokens(self) -> None:
  64:         """Deterministically derive volatile session_token and nonce without global RNG or wall clock."""
  65:         self._refresh_seq += 1
  66:         seed_material = (
  67:             f"B|{self.user_id}|{self.device_id}|{self.session_id}|"
  68:             f"{self.session_seq}|{self._refresh_seq}|{self.clock.now_iso()}"
  69:         )
  70:         self.session_token = hashlib.sha256(f"tok:{seed_material}".encode("utf-8")).hexdigest()[:24]
  71:         self.nonce = hashlib.sha256(f"nonce:{seed_material}".encode("utf-8")).hexdigest()[:16]
  72:
  73:     def _reset_data_fields(self) -> None:
  74:         self.customer_id = ""
  75:         self.warehouse_id = ""
  76:         self.items = []
  77:         self.total_amount = 0.0
  78:
  79:     def _commit_payment(self, effective_op_id: str) -> dict[str, Any]:
  80:         result = self.ledger.commit_payment(
  81:             op_id=effective_op_id,
  82:             owner=self.user_id,
  83:             customer_id=self.customer_id,
  84:             warehouse_id=self.warehouse_id,
  85:             items=self.items,
  86:             total_amount=self.total_amount,
  87:             created_at=self.clock.now_iso(),
  88:             dedupe_enabled=True,
  89:         )
  90:         self.effect_committed = True
  91:         return result
  92:
  93:     @staticmethod
  94:     def _normalize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
  95:         return [
  96:             {
  97:                 "item_id": str(it["item_id"]),
  98:                 "qty": int(it["qty"]),
  99:                 "unit_price": float(it["unit_price"]),
 100:             }
 101:             for it in raw_items
 102:         ]
 103:
 104:     def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
 105:         if step_idx not in self._STEP_ACTIONS:
 106:             raise ValueError(f"Invalid WorkflowB step index: {step_idx}")
 107:
 108:         self.clock.advance(1.0)
 109:         ts = self.clock.now_iso()
 110:         if op_id is not None:
 111:             self.op_id = op_id
 112:
 113:         result: dict[str, Any] = {"step": step_idx, "timestamp": ts}
 114:
 115:         if step_idx == 1:
 116:             self.customer_id = str(payload.get("customer_id", ""))
 117:             self.warehouse_id = str(payload.get("warehouse_id", ""))
 118:             snap = self.ledger.get_snapshot(self.customer_id, self.warehouse_id)
 119:             self._warehouse_inventory_view = snap["inventory"]
 120:         elif step_idx == 2:
 121:             self.items = self._normalize_items(payload.get("items", []))
 122:             self.total_amount = round(
 123:                 sum(it["qty"] * it["unit_price"] for it in self.items),
 124:                 2,
 125:             )
 126:         elif step_idx == 3:
 127:             effective_op_id = op_id if op_id is not None else self.op_id
 128:             commit_res = self._commit_payment(effective_op_id)
 129:             result.update(commit_res)
 130:         elif step_idx == 4:
 131:             self.confirmed = True
 132:             confirm_res = self.ledger.confirm_order(
 133:                 self.op_id,
 134:                 customer_id=self.customer_id,
 135:                 warehouse_id=self.warehouse_id,
 136:             )
 137:             if confirm_res is not None:
 138:                 result.update(confirm_res)
 139:
 140:         self.current_step = step_idx
 141:         if step_idx not in self.completed_steps:
 142:             self.completed_steps.append(step_idx)
 143:
 144:         self._event_log.append(
 145:             {
 146:                 "step": step_idx,
 147:                 "action": self._STEP_ACTIONS[step_idx],
 148:                 "timestamp": ts,
 149:                 "payload_keys": sorted(payload.keys()),
 150:             }
 151:         )
 152:         self._validation_cache[f"step_{step_idx}"] = {
 153:             "valid": True,
 154:             "validated_at": ts,
 155:         }
 156:         self._draft_history.append(
 157:             {
 158:                 "step": step_idx,
 159:                 "timestamp": ts,
 160:                 "total_amount": self.total_amount,
 161:             }
 162:         )
 163:         return result
 164:
 165:     def get_next_step(self) -> int | None:
 166:         if self.current_step < 4:
 167:             return self.current_step + 1
 168:         return None
 169:
 170:     def finalize_resumed_session(self) -> None:
 171:         """No-op after resumption; missing (R) faults surface on effect replay."""
 172:         return None
 173:
 174:     def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
 175:         effective_op_id = op_id if op_id is not None else self.op_id
 176:         result = self._commit_payment(effective_op_id)
 177:         if self.confirmed:
 178:             self.ledger.confirm_order(
 179:                 effective_op_id,
 180:                 customer_id=self.customer_id,
 181:                 warehouse_id=self.warehouse_id,
 182:             )
 183:         return result
```
**Giải thích**

- : Import và định nghĩa `WorkflowB` (`workflow_id = "B"`) với 4 bước tuần tự `1..4`.
- ** (`__init__`)**: Giống `WorkflowA`, tách rõ 4 nhóm `I` (`user_id`, `device_id`, `session_id`), `D` (`customer_id`, `warehouse_id`, `items`, `total_amount`), `P` (`current_step`, `completed_steps`, `confirmed`), `R` (`op_id = op_B_{session_seq:04d}`, `effect_committed`), và dữ liệu tạm trên RAM (`_warehouse_inventory_view`, `_event_log`, `_validation_cache`, `_draft_history`, `session_token`, `nonce`).
- : `_refresh_volatile_tokens` băm SHA-256; `_reset_data_fields` xóa sạch `D` khi tắt `-D`; `_commit_payment` ủy quyền xuống `SQLiteLedger.commit_payment`; `_normalize_items` ép kiểu chuẩn `str/int/float` cho từng dòng hàng để JSON roundtrip không lệch kiểu `int` vs `float`.
- ** (`run_step`)**:
  - ** (Bước 1)**: Chọn khách & kho, đồng thời đọc bảng tồn kho từ SQLite lưu vào `_warehouse_inventory_view` (mô phỏng danh sách sản phẩm hiển thị trên màn hình chọn hàng).
  - ** (Bước 2)**: Nạp danh sách `items` và tính `total_amount` làm tròn 2 chữ số thập phân.
  - ** (Bước 3)**: Thanh toán qua `_commit_payment(effective_op_id)` — ghi sổ cái SQLite, trừ tiền và tồn kho.
  - ** (Bước 4)**: Đặt `self.confirmed = True` và gọi `ledger.confirm_order(...)`.
  - : Cập nhật `current_step`, `completed_steps`, ghi log/cache/draft\_history.
- ** (`get_next_step`, `finalize_resumed_session`, `replay_effect`)**: Tuyến tính `current_step + 1` tới 4; `replay_effect` gọi lại `_commit_payment` và gọi tiếp `confirm_order` nếu đơn đã xác nhận.

##### Phần 5B — `save`, `save_all`, `restore`, `observe` 

[Nguồn hiện hành sut/workflow_b.py L184–L319](../../sut/workflow_b.py#L184-L319)


```python
 184:
 185:     def _build_boundary_dict(self, flags: BoundaryFlags) -> dict[str, Any]:
 186:         use_i, use_d, use_p, use_r = flags
 187:         snapshot: dict[str, Any] = {}
 188:         if use_i:
 189:             snapshot["I"] = {
 190:                 "user_id": self.user_id,
 191:                 "device_id": self.device_id,
 192:                 "session_id": self.session_id,
 193:             }
 194:         if use_d:
 195:             snapshot["D"] = {
 196:                 "customer_id": self.customer_id,
 197:                 "warehouse_id": self.warehouse_id,
 198:                 "items": [dict(it) for it in self.items],
 199:                 "total_amount": self.total_amount,
 200:             }
 201:         if use_p:
 202:             snapshot["P"] = {
 203:                 "current_step": self.current_step,
 204:                 "completed_steps": list(self.completed_steps),
 205:             }
 206:         if use_r:
 207:             snapshot["R"] = {
 208:                 "op_id": self.op_id,
 209:                 "effect_committed": self.effect_committed,
 210:             }
 211:         return snapshot
 212:
 213:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 214:         del cut_k
 215:         return self.json_roundtrip(self._build_boundary_dict(flags))
 216:
 217:     def save_all_structural(self) -> dict[str, Any]:
 218:         ui_buffers: dict[str, Any] = {
 219:             "validation_cache": dict(self._validation_cache),
 220:             "session_token": self.session_token,
 221:             "nonce": self.nonce,
 222:             "draft_history": list(self._draft_history),
 223:         }
 224:         payload = self._build_boundary_dict((True, True, True, True))
 225:         payload["event_log"] = list(self._event_log)
 226:         payload["ui_buffers"] = ui_buffers
 227:         return self.json_roundtrip(payload)
 228:
 229:     def save_all(self) -> dict[str, Any]:
 230:         payload = self.save_all_structural()
 231:         if 1 in self.completed_steps and self._warehouse_inventory_view is not None:
 232:             payload["ui_buffers"]["warehouse_inventory_view"] = self._warehouse_inventory_view
 233:         return self.json_roundtrip(payload)
 234:
 235:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 236:         if "I" in snapshot:
 237:             identity = snapshot["I"]
 238:             if identity.get("user_id") != user_id:
 239:                 return False
 240:             self.user_id = user_id
 241:             self.device_id = device_id
 242:             self.session_id = str(identity["session_id"])
 243:         else:
 244:             # Missing (I): caller identity is accepted blindly without ownership verification.
 245:             self.user_id = user_id
 246:             self.device_id = device_id
 247:
 248:         if "D" in snapshot:
 249:             data = snapshot["D"]
 250:             self.customer_id = str(data.get("customer_id", ""))
 251:             self.warehouse_id = str(data.get("warehouse_id", ""))
 252:             self.items = self._normalize_items(data.get("items", []))
 253:             self.total_amount = float(data.get("total_amount", 0.0))
 254:         else:
 255:             self._reset_data_fields()
 256:
 257:         if "P" in snapshot:
 258:             progress = snapshot["P"]
 259:             self.current_step = int(progress.get("current_step", 0))
 260:             self.completed_steps = [int(s) for s in progress.get("completed_steps", [])]
 261:             self.confirmed = 4 in self.completed_steps
 262:         else:
 263:             self.current_step = 0
 264:             self.completed_steps = []
 265:             self.confirmed = False
 266:
 267:         if "R" in snapshot:
 268:             receipt = snapshot["R"]
 269:             self.op_id = str(receipt["op_id"])
 270:             self.effect_committed = bool(receipt.get("effect_committed", False))
 271:         else:
 272:             self.effect_committed = False
 273:
 274:         self.clock.advance(60.0)
 275:         self._refresh_volatile_tokens()
 276:         return True
 277:
 278:     def observe(self) -> dict[str, Any]:
 279:         snap = self.ledger.get_snapshot(self.customer_id, self.warehouse_id)
 280:         latest_order = snap["latest_order"]
 281:         customer = snap["customer"]
 282:         final_order: dict[str, Any] | None = None
 283:         if latest_order is not None:
 284:             final_order = {
 285:                 "customer_id": latest_order["customer_id"],
 286:                 "warehouse_id": latest_order["warehouse_id"],
 287:                 "items": [dict(it) for it in latest_order["items"]],
 288:                 "total_amount": latest_order["total_amount"],
 289:                 "confirmed": latest_order["confirmed"],
 290:                 "owner": latest_order["owner"],
 291:             }
 292:
 293:         obs: dict[str, Any] = {
 294:             "final_order": final_order,
 295:             "current_step": self.current_step,
 296:             "ledger_count": snap["ledger_count"],
 297:             "customer_balance": customer["balance"] if customer is not None else 0.0,
 298:             "inventory_stock": snap["inventory_stock"],
 299:             "order_id": latest_order["order_id"] if latest_order is not None else "",
 300:             "invoice_no": latest_order["invoice_no"] if latest_order is not None else "",
 301:             "ledger_entry_ids": snap["ledger_entry_ids"],
 302:             "timestamps": [e["timestamp"] for e in self._event_log],
 303:             "session_token": self.session_token,
 304:             "nonce": self.nonce,
 305:             "unordered_tags": [f"step_{s}" for s in self.completed_steps],
 306:         }
 307:         return self.json_roundtrip(obs)
 308:
 309:     def observe_surface_ui(self) -> dict[str, Any]:
 310:         return self.json_roundtrip(
 311:             {
 312:                 "customer_id": self.customer_id,
 313:                 "warehouse_id": self.warehouse_id,
 314:                 "items": [dict(it) for it in self.items],
 315:                 "total_amount": self.total_amount,
 316:                 "confirmed": self.confirmed,
 317:                 "current_step": self.current_step,
 318:             }
 319:         )
```
**Giải thích**

- ** (`_build_boundary_dict`, `save`, `save_all_structural`, `save_all`)**: Tương ứng hoàn toàn với Workflow A; phần buffer nặng ở `save_all` là `warehouse_inventory_view` sau khi bước 1 đã chạy.
- ** (`restore`)**: Tách bạch 4 khối `"I"`, `"D"`, `"P"`, `"R"`. Chú ý : `self.confirmed = 4 in self.completed_steps` giúp suy ra lại trạng thái xác nhận mà không cần lưu thừa khóa trong `"P"`. Cuối hàm cộng `+60.0s` và làm mới token/nonce.
- ** (`observe`, `observe_surface_ui`)**: `observe` đọc trực tiếp từ `SQLiteLedger.get_snapshot`, trả về `final_order`, `ledger_count`, `customer_balance`, `inventory_stock`, `order_id`, `invoice_no`, `ledger_entry_ids` cùng các trường môi trường (`timestamps`, `session_token`, `nonce`, `unordered_tags`).

---

#### File 6: `sut/__init__.py` (131 dòng)

Liên kết nguồn: [`../sut/__init__.py`](../../sut/__init__.py)

[Nguồn hiện hành sut/__init__.py L1–L131](../../sut/__init__.py#L1-L131)


```python
   1: """Systems Under Test (SUT) and reference workflow models."""
   2:
   3: from __future__ import annotations
   4:
   5: from typing import Any
   6:
   7: from sut.base import CONFIG_TO_FLAGS, BoundaryFlags, WorkflowSUT
   8: from sut.clock import FakeClock
   9: from sut.reference import reference_observe, reference_workflow_a, reference_workflow_b
  10: from sut.sqlite_ledger import SQLiteLedger
  11: from sut.workflow_a import SubmissionStore, WorkflowA
  12: from sut.workflow_b import WorkflowB
  13:
  14: __all__ = [
  15:     "WorkflowSUT",
  16:     "BoundaryFlags",
  17:     "CONFIG_TO_FLAGS",
  18:     "FakeClock",
  19:     "SubmissionStore",
  20:     "WorkflowA",
  21:     "SQLiteLedger",
  22:     "WorkflowB",
  23:     "reference_workflow_a",
  24:     "reference_workflow_b",
  25:     "reference_observe",
  26:     "create_backend",
  27:     "create_session",
  28: ]
  29:
  30:
  31: def create_backend(
  32:     workflow_id: str,
  33:     input_data: dict[str, Any],
  34:     clock: FakeClock,
  35: ) -> SubmissionStore | SQLiteLedger:
  36:     """Create and seed the external state backend for workflow A or B."""
  37:     del clock
  38:     if workflow_id == "A":
  39:         return SubmissionStore()
  40:
  41:     if workflow_id == "B":
  42:         ledger = SQLiteLedger()
  43:         seed_src = input_data.get("seed_state", input_data)
  44:         seeded_customers: set[str] = set()
  45:         seeded_items: set[tuple[str, str]] = set()
  46:
  47:         for cust in seed_src.get("customers", []):
  48:             cid = str(cust["customer_id"])
  49:             ledger.seed_customer(
  50:                 customer_id=cid,
  51:                 balance=float(cust.get("balance", 10000.0)),
  52:                 name=str(cust.get("name", "")),
  53:                 credit_limit=float(cust.get("credit_limit", 10000.0)),
  54:             )
  55:             seeded_customers.add(cid)
  56:
  57:         for inv in seed_src.get("inventory", []):
  58:             wh = str(inv["warehouse_id"])
  59:             iid = str(inv["item_id"])
  60:             ledger.seed_item(
  61:                 warehouse_id=wh,
  62:                 item_id=iid,
  63:                 stock=int(inv.get("stock", 100)),
  64:                 unit_price=float(inv.get("unit_price", 10.0)),
  65:                 item_name=str(inv.get("item_name", "")),
  66:             )
  67:             seeded_items.add((wh, iid))
  68:
  69:         steps = input_data.get("steps", {})
  70:         step1 = steps.get(1) or steps.get("1") or input_data.get("step_1") or input_data
  71:         step2 = steps.get(2) or steps.get("2") or input_data.get("step_2") or input_data
  72:
  73:         customer_id = step1.get("customer_id") if isinstance(step1, dict) else None
  74:         warehouse_id = step1.get("warehouse_id") if isinstance(step1, dict) else None
  75:         if customer_id and str(customer_id) not in seeded_customers:
  76:             ledger.seed_customer(
  77:                 customer_id=str(customer_id),
  78:                 balance=float(input_data.get("initial_balance", step1.get("balance", 10000.0))),
  79:                 name=str(step1.get("customer_name", "")),
  80:                 credit_limit=float(input_data.get("credit_limit", 10000.0)),
  81:             )
  82:
  83:         items = step2.get("items", []) if isinstance(step2, dict) else []
  84:         if warehouse_id and items:
  85:             wh = str(warehouse_id)
  86:             for it in items:
  87:                 iid = str(it["item_id"])
  88:                 if (wh, iid) not in seeded_items:
  89:                     ledger.seed_item(
  90:                         warehouse_id=wh,
  91:                         item_id=iid,
  92:                         stock=int(it.get("initial_stock", it.get("stock", 100))),
  93:                         unit_price=float(it.get("unit_price", 10.0)),
  94:                         item_name=str(it.get("item_name", "")),
  95:                     )
  96:
  97:         return ledger
  98:
  99:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
 100:
 101:
 102: def create_session(
 103:     workflow_id: str,
 104:     backend: SubmissionStore | SQLiteLedger,
 105:     clock: FakeClock,
 106:     user_id: str,
 107:     device_id: str,
 108:     session_seq: int = 0,
 109: ) -> WorkflowSUT:
 110:     """Instantiate a fresh WorkflowA or WorkflowB session bound to ``backend``."""
 111:     if workflow_id == "A":
 112:         if not isinstance(backend, SubmissionStore):
 113:             raise TypeError("Workflow A requires a SubmissionStore backend")
 114:         return WorkflowA(
 115:             store=backend,
 116:             clock=clock,
 117:             user_id=user_id,
 118:             device_id=device_id,
 119:             session_seq=session_seq,
 120:         )
 121:     if workflow_id == "B":
 122:         if not isinstance(backend, SQLiteLedger):
 123:             raise TypeError("Workflow B requires a SQLiteLedger backend")
 124:         return WorkflowB(
 125:             ledger=backend,
 126:             clock=clock,
 127:             user_id=user_id,
 128:             device_id=device_id,
 129:             session_seq=session_seq,
 130:         )
 131:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
```

Factory tạo backend và phiên riêng cho mỗi quỹ đạo. Workflow B ưu tiên seed_state, sau đó có nhánh khởi tạo dự phòng từ thông tin đầu vào, gồm initial_balance và initial_stock. Oracle thuần hàm trong sut/reference.py phải tuân thủ cùng quy tắc nghiệp vụ nhưng không chạy lại workflow.

### 5.2. Tầng Sinh Input & Điểm cắt (`gen/`)

#### File 7: `gen/inputs.py` (218 dòng)

Liên kết nguồn: [`../gen/inputs.py`](../../gen/inputs.py)

[Nguồn hiện hành gen/inputs.py L1–L218](../../gen/inputs.py#L1-L218)


```python
   1: """Deterministic input generators for Workflow A (5-step application) and Workflow B (TPC-C order entry)."""
   2:
   3: from __future__ import annotations
   4:
   5: import random
   6: import string
   7: from typing import Any
   8:
   9: _FIRST_NAMES = (
  10:     "An", "Binh", "Chi", "Dung", "Giang", "Hai", "Khanh", "Linh", "Minh", "Nam",
  11:     "Phuong", "Quan", "Thao", "Trang", "Tuan", "Vy",
  12: )
  13: _LAST_NAMES = (
  14:     "Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu", "Dang", "Bui",
  15: )
  16: _RELATIONS = ("spouse", "child", "parent")
  17: _PAYLOAD_ALPHABET = string.ascii_letters + string.digits + " _-.,;:"
  18:
  19:
  20: def _make_attachment_payload(rng: random.Random, target_len: int = 1500) -> str:
  21:     """Generate a deterministic ~1500-char payload using only the provided RNG."""
  22:     chunks: list[str] = []
  23:     current_len = 0
  24:     block_idx = 0
  25:     while current_len < target_len:
  26:         token = "".join(rng.choices(_PAYLOAD_ALPHABET, k=48))
  27:         line = f"REC{block_idx:03d}:{token}\n"
  28:         chunks.append(line)
  29:         current_len += len(line)
  30:         block_idx += 1
  31:     return "".join(chunks)[:target_len]
  32:
  33:
  34: def _generate_workflow_a_input(rng: random.Random, idx: int, has_dependents: bool) -> dict[str, Any]:
  35:     """Build a single deterministic input dictionary for Workflow A."""
  36:     uid_num = rng.randint(1000, 9999)
  37:     other_uid_num = rng.randint(1000, 9999)
  38:     while other_uid_num == uid_num:
  39:         other_uid_num = rng.randint(1000, 9999)
  40:
  41:     dev_num = rng.randint(100, 999)
  42:     alt_dev_num = rng.randint(100, 999)
  43:     while alt_dev_num == dev_num:
  44:         alt_dev_num = rng.randint(100, 999)
  45:     other_dev_num = rng.randint(100, 999)
  46:
  47:     first = rng.choice(_FIRST_NAMES)
  48:     last = rng.choice(_LAST_NAMES)
  49:     full_name = f"{last} {first}"
  50:     email = f"{first.lower()}.{last.lower()}.{idx}.{rng.randint(10, 99)}@example.edu"
  51:     national_id = f"{rng.randint(100000000000, 999999999999)}"
  52:
  53:     dependents: list[dict[str, Any]] = []
  54:     if has_dependents:
  55:         n_deps = rng.randint(1, 3)
  56:         for dep_idx in range(n_deps):
  57:             dep_first = rng.choice(_FIRST_NAMES)
  58:             relation = rng.choice(_RELATIONS)
  59:             age = rng.randint(2, 68) if relation != "child" else rng.randint(1, 17)
  60:             dependents.append(
  61:                 {
  62:                     "name": f"{last} {dep_first} {dep_idx}",
  63:                     "relation": relation,
  64:                     "age": age,
  65:                 }
  66:             )
  67:
  68:     attachment_name = f"dossier_{idx}_{rng.randint(1000, 9999)}.pdf"
  69:     raw_content = _make_attachment_payload(rng, target_len=1500)
  70:
  71:     return {
  72:         "user_id": f"user_a_{idx}_{uid_num}",
  73:         "device_id": f"dev_a_{idx}_primary_{dev_num}",
  74:         "alt_device_id": f"dev_a_{idx}_alt_{alt_dev_num}",
  75:         "other_user_id": f"user_a_other_{idx}_{other_uid_num}",
  76:         "other_device_id": f"dev_a_other_{idx}_{other_dev_num}",
  77:         "has_dependents": has_dependents,
  78:         "steps": {
  79:             1: {
  80:                 "full_name": full_name,
  81:                 "email": email,
  82:                 "national_id": national_id,
  83:                 "has_dependents": has_dependents,
  84:             },
  85:             2: {
  86:                 "dependents": dependents,
  87:             },
  88:             3: {
  89:                 "attachment_name": attachment_name,
  90:                 "raw_content": raw_content,
  91:             },
  92:             4: {
  93:                 "declared": True,
  94:             },
  95:             5: {
  96:                 "submit": True,
  97:             },
  98:         },
  99:     }
 100:
 101:
 102: def _generate_workflow_b_input(rng: random.Random, idx: int) -> dict[str, Any]:
 103:     """Build a single deterministic input dictionary for Workflow B with >=5x headroom."""
 104:     uid_num = rng.randint(1000, 9999)
 105:     other_uid_num = rng.randint(1000, 9999)
 106:     while other_uid_num == uid_num:
 107:         other_uid_num = rng.randint(1000, 9999)
 108:
 109:     dev_num = rng.randint(100, 999)
 110:     alt_dev_num = rng.randint(100, 999)
 111:     while alt_dev_num == dev_num:
 112:         alt_dev_num = rng.randint(100, 999)
 113:     other_dev_num = rng.randint(100, 999)
 114:
 115:     customer_id = f"cust_{idx}_{rng.randint(1000, 9999)}"
 116:     warehouse_id = f"wh_{idx % 4 + 1}"
 117:
 118:     n_catalog = rng.randint(3, 5)
 119:     catalog_items: list[dict[str, Any]] = []
 120:     for item_idx in range(n_catalog):
 121:         unit_price = rng.randint(15, 250)
 122:         catalog_items.append(
 123:             {
 124:                 "warehouse_id": warehouse_id,
 125:                 "item_id": f"item_{idx}_{item_idx}_{rng.randint(100, 999)}",
 126:                 "unit_price": unit_price,
 127:             }
 128:         )
 129:
 130:     n_ordered = rng.randint(1, min(3, n_catalog))
 131:     chosen_catalog = rng.sample(catalog_items, k=n_ordered)
 132:     order_items: list[dict[str, Any]] = []
 133:     qty_by_item: dict[str, int] = {}
 134:     order_total = 0
 135:
 136:     for entry in chosen_catalog:
 137:         qty = rng.randint(1, 5)
 138:         item_id = entry["item_id"]
 139:         unit_price = entry["unit_price"]
 140:         qty_by_item[item_id] = qty
 141:         order_total += qty * unit_price
 142:         order_items.append(
 143:             {
 144:                 "item_id": item_id,
 145:                 "qty": qty,
 146:                 "unit_price": unit_price,
 147:             }
 148:         )
 149:
 150:     inventory: list[dict[str, Any]] = []
 151:     for entry in catalog_items:
 152:         ordered_qty = qty_by_item.get(entry["item_id"], 0)
 153:         stock = max(ordered_qty * 5, 10) + rng.randint(5, 40)
 154:         inventory.append(
 155:             {
 156:                 "warehouse_id": entry["warehouse_id"],
 157:                 "item_id": entry["item_id"],
 158:                 "stock": stock,
 159:                 "unit_price": entry["unit_price"],
 160:             }
 161:         )
 162:
 163:     initial_balance = order_total * 5 + rng.randint(100, 1000)
 164:
 165:     return {
 166:         "user_id": f"user_b_{idx}_{uid_num}",
 167:         "device_id": f"dev_b_{idx}_primary_{dev_num}",
 168:         "alt_device_id": f"dev_b_{idx}_alt_{alt_dev_num}",
 169:         "other_user_id": f"user_b_other_{idx}_{other_uid_num}",
 170:         "other_device_id": f"dev_b_other_{idx}_{other_dev_num}",
 171:         "seed_state": {
 172:             "customers": [
 173:                 {
 174:                     "customer_id": customer_id,
 175:                     "balance": initial_balance,
 176:                 }
 177:             ],
 178:             "inventory": inventory,
 179:         },
 180:         "steps": {
 181:             1: {
 182:                 "customer_id": customer_id,
 183:                 "warehouse_id": warehouse_id,
 184:             },
 185:             2: {
 186:                 "items": order_items,
 187:             },
 188:             3: {
 189:                 "confirm_payment": True,
 190:             },
 191:             4: {
 192:                 "confirmed": True,
 193:             },
 194:         },
 195:     }
 196:
 197:
 198: def generate_inputs(workflow_id: str, n: int, seed: int) -> list[dict[str, Any]]:
 199:     """Generate ``n`` deterministic workflow inputs using ``random.Random(seed)`` only."""
 200:     if n < 0:
 201:         raise ValueError(f"n must be >= 0, got {n!r}")
 202:     if workflow_id not in ("A", "B"):
 203:         raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
 204:     if n == 0:
 205:         return []
 206:
 207:     rng = random.Random(seed)
 208:
 209:     if workflow_id == "A":
 210:         if n >= 2:
 211:             n_true = (n + 1) // 2
 212:             dep_flags = [True] * n_true + [False] * (n - n_true)
 213:             rng.shuffle(dep_flags)
 214:         else:
 215:             dep_flags = [rng.choice([True, False])]
 216:         return [_generate_workflow_a_input(rng, idx, dep_flags[idx]) for idx in range(n)]
 217:
 218:     return [_generate_workflow_b_input(rng, idx) for idx in range(n)]
```
**Giải thích**

- : Import `random`, `string`; khai báo các tuple bất biến chứa tên, họ, quan hệ gia đình và bảng ký tự payload. Dùng `tuple` thay vì `set` để thứ tự chỉ số 100% cố định giữa mọi lần chạy Python.
- ** (`_make_attachment_payload`)**: Sinh nội dung tệp giả lập dài đúng `target_len = 1500` ký tự gồm các dòng `REC000:...` chỉ từ `rng`.
- ** (`_generate_workflow_a_input`)**:
  - : Sinh mã `user_id` và `other_user_id` bảo đảm **luôn khác nhau** (vòng `while`), sinh `device_id` và `alt_device_id` **luôn khác nhau** — bắt buộc cho 2 nhánh của `MR3`.
  - : Sinh thông tin cá nhân, `1..3` người phụ thuộc (nếu `has_dependents=True`, con nhỏ tuổi `1..17`), tên tệp PDF và `raw_content` 1.500 byte.
  - : Trả dict đầu vào hoàn chỉnh gồm danh tính + `"has_dependents"` + `"steps": {1..5}`.
- ** (`_generate_workflow_b_input`)**:
  - : Sinh danh tính user/device, `customer_id`, `warehouse_id` xoay vòng `wh_1..wh_4`.
  - : Tạo danh mục kho `3..5` SKU (`catalog_items`), lấy mẫu không hoàn lại `1..3` SKU (`order_items`) với `qty` từ `1..5`, tính `order_total`.
  - : Đặt dư địa $\ge 5\times$ (`stock >= ordered_qty * 5`, `initial_balance >= order_total * 5`) để kể cả khi trừ lặp nhiều lần, số dư và tồn kho vẫn dương.
  - : Trả dict đầu vào gồm danh tính + `"seed_state"` (cho `create_backend`) + `"steps": {1..4}`.
- ** (`generate_inputs`)**: Kiểm tra biên `n`, `workflow_id`, tạo `rng = random.Random(seed)` cục bộ . Với Workflow A , tính `n_true = (n + 1) // 2`, dựng mảng cân bằng rồi `rng.shuffle(dep_flags)`, sau đó sinh tuần tự `idx = 0..n-1`.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Seed & Chia nhánh 3/2):**
>
> 1. **Cùng `seed` luôn ra dữ liệu giống hệt nhau**: `random.Random(seed)` dùng thuật toán PRNG Mersenne Twister tất định hoàn toàn cô lập với `random` toàn cục; cùng trạng thái đầu $S_0$ và cùng thứ tự gọi hàm $\Rightarrow$ tái lập bit-for-bit trên mọi máy và tách rạch ròi dải seed giữa E1/E2/E3/E4 để chống rò rỉ dữ liệu.
> 2. **Ép cân bằng `3 True / 2 False` ở Workflow A (`n=5`)**: Nếu tung đồng xu độc lập, có xác suất $6.25\%$ rơi vào toàn `True` hoặc toàn `False`. Ép `3/2` đảm bảo luôn phủ đủ cả 2 nhánh của biến điều khiển `has_dependents` (có nhánh chạy bước 2 để kiểm chứng Control Dependency và có nhánh bỏ qua bước 2) đồng thời giữ cố định đúng $3\times 5 + 2\times 4 = 23$ điểm cắt cho mọi seed.

---

#### File 8: `gen/cuts.py` (127 dòng)

Liên kết nguồn: [`../gen/cuts.py`](../../gen/cuts.py)

[Nguồn hiện hành gen/cuts.py L1–L139](../../gen/cuts.py#L1-L139)


```python
   1: """Cut-point definitions and prefix execution helpers for Workflows A and B."""
   2:
   3: from __future__ import annotations
   4:
   5: from dataclasses import dataclass
   6: from typing import Any
   7:
   8: from sut.base import WorkflowSUT
   9:
  10:
  11: @dataclass(frozen=True)
  12: class CutPoint:
  13:     """Valid interruption cut point and its semantic cut class."""
  14:
  15:     cut_k: int
  16:     cut_class: str
  17:
  18:
  19: _CUTS_A_WITH_DEP: tuple[CutPoint, ...] = (
  20:     CutPoint(1, "start"),
  21:     CutPoint(2, "middle"),
  22:     CutPoint(3, "middle"),
  23:     CutPoint(4, "pre-effect"),
  24:     CutPoint(5, "post-commit"),
  25: )
  26:
  27: _CUTS_A_NO_DEP: tuple[CutPoint, ...] = (
  28:     CutPoint(1, "start"),
  29:     CutPoint(3, "middle"),
  30:     CutPoint(4, "pre-effect"),
  31:     CutPoint(5, "post-commit"),
  32: )
  33:
  34: _CUTS_B: tuple[CutPoint, ...] = (
  35:     CutPoint(1, "start"),
  36:     CutPoint(2, "pre-effect"),
  37:     CutPoint(3, "post-commit"),
  38: )
  39:
  40:
  41: def _resolve_has_dependents(input_data: dict[str, Any] | None) -> bool:
  42:     """Resolve Workflow A branch flag consistently with WorkflowA.run_step(1)."""
  43:     if input_data is None:
  44:         return True
  45:     s1 = get_step_payload(input_data, 1)
  46:     has_s1 = isinstance(s1, dict) and "has_dependents" in s1
  47:     s1_val = bool(s1["has_dependents"]) if has_s1 else False
  48:     if "has_dependents" in input_data and bool(input_data["has_dependents"]) != s1_val:
  49:         raise ValueError("Inconsistent has_dependents between input_data and steps[1]")
  50:     return s1_val
  51:
  52:
  53: def get_valid_cuts(workflow_id: str, input_data: dict[str, Any] | None = None) -> list[CutPoint]:
  54:     """Return valid cut points for ``workflow_id`` (filtered by branching if ``input_data`` given)."""
  55:     if workflow_id == "A":
  56:         if input_data is not None and not _resolve_has_dependents(input_data):
  57:             return list(_CUTS_A_NO_DEP)
  58:         return list(_CUTS_A_WITH_DEP)
  59:     if workflow_id == "B":
  60:         return list(_CUTS_B)
  61:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
  62:
  63:
  64: def steps_for_input(workflow_id: str, input_data: dict[str, Any]) -> list[int]:
  65:     """Return the ordered list of step indices executed in a normal run of ``input_data``."""
  66:     if workflow_id == "A":
  67:         if _resolve_has_dependents(input_data):
  68:             return [1, 2, 3, 4, 5]
  69:         return [1, 3, 4, 5]
  70:     if workflow_id == "B":
  71:         return [1, 2, 3, 4]
  72:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
  73:
  74:
  75: def total_steps_for_input(workflow_id: str, input_data: dict[str, Any]) -> int:
  76:     """Return total step count ``m`` required to complete ``input_data``."""
  77:     return len(steps_for_input(workflow_id, input_data))
  78:
  79:
  80: def get_step_payload(input_data: dict[str, Any], step_idx: int) -> dict[str, Any] | None:
  81:     """Look up payload for ``step_idx`` supporting int or JSON-stringified dict keys."""
  82:     steps = input_data.get("steps", {})
  83:     if step_idx in steps:
  84:         return steps[step_idx]
  85:     str_key = str(step_idx)
  86:     if str_key in steps:
  87:         return steps[str_key]
  88:     return None
  89:
  90:
  91: def execute_prefix_steps(sut: WorkflowSUT, input_data: dict[str, Any], cut_k: int) -> int:
  92:     """Execute workflow steps up to ``cut_k`` on ``sut`` and return count ``j`` executed."""
  93:     workflow_id = sut.workflow_id
  94:     valid_cuts = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
  95:     if cut_k not in valid_cuts:
  96:         raise ValueError(
  97:             f"Invalid cut_k={cut_k!r} for workflow={workflow_id!r}; valid={sorted(valid_cuts)}"
  98:         )
  99:
 100:     prefix = [step for step in steps_for_input(workflow_id, input_data) if step <= cut_k]
 101:     for step_idx in prefix:
 102:         payload = get_step_payload(input_data, step_idx)
 103:         if payload is None:
 104:             raise KeyError(f"Missing payload for step {step_idx} in input_data")
 105:         sut.run_step(step_idx, payload)
 106:     return len(prefix)
 107:
 108:
 109: def validate_cuts_against_config(cfg: dict[str, Any]) -> None:
 110:     """Validate that YAML ``workflows`` cut definitions match canonical generator cuts."""
 111:     workflows = cfg.get("workflows", {})
 112:     if not workflows:
 113:         return
 114:
 115:     expected_by_wf: dict[str, dict[int, str]] = {
 116:         "A": {cp.cut_k: cp.cut_class for cp in _CUTS_A_WITH_DEP},
 117:         "B": {cp.cut_k: cp.cut_class for cp in _CUTS_B},
 118:     }
 119:     for wf_id, expected_map in expected_by_wf.items():
 120:         if wf_id not in workflows:
 121:             continue
 122:         raw_classes = workflows[wf_id].get("cut_classes", {})
 123:         parsed = {int(k): str(v) for k, v in raw_classes.items()}
 124:         if parsed != expected_map:
 125:             raise ValueError(
 126:                 f"Config workflows.{wf_id}.cut_classes mismatch: expected {expected_map}, got {parsed}"
 127:             )
 128:         if wf_id == "A":
 129:             n_no_dep = int(workflows["A"].get("valid_cuts_without_dependents", len(_CUTS_A_NO_DEP)))
 130:             n_with_dep = int(workflows["A"].get("valid_cuts_with_dependents", len(_CUTS_A_WITH_DEP)))
 131:             if n_no_dep != len(_CUTS_A_NO_DEP) or n_with_dep != len(_CUTS_A_WITH_DEP):
 132:                 raise ValueError(
 133:                     f"Config workflows.A cut counts mismatch: got ({n_no_dep}, {n_with_dep}), "
 134:                     f"expected ({len(_CUTS_A_NO_DEP)}, {len(_CUTS_A_WITH_DEP)})"
 135:                 )
 136:         elif wf_id == "B":
 137:             n_cuts = int(workflows["B"].get("valid_cuts", len(_CUTS_B)))
 138:             if n_cuts != len(_CUTS_B):
 139:                 raise ValueError(f"Config workflows.B.valid_cuts mismatch: got {n_cuts}, expected {len(_CUTS_B)}")
```
**Giải thích**

- ** (`CutPoint`)**: Dataclass bất biến lưu chỉ số bước cắt (`cut_k`) và nhãn lớp cắt (`cut_class`).
- : Khai báo 3 bảng điểm cắt chuẩn (`_CUTS_A_WITH_DEP`: 5 cuts, `_CUTS_A_NO_DEP`: 4 cuts, `_CUTS_B`: 3 cuts). Chú thích  giải thích vì sao điểm cắt 2 của Workflow B mang nhãn chuẩn `"pre-effect"` (tránh đếm trùng hoặc tự đẻ nhãn ngoài 4 lớp chuẩn).
- ** (`get_valid_cuts`, `steps_for_input`, `total_steps_for_input`)**: Tính danh sách điểm cắt hợp lệ, thứ tự bước chạy, và tổng số bước $m$ phụ thuộc nhánh `has_dependents`.
- ** (`get_step_payload`)**: Tra payload theo khóa nguyên `step_idx` hoặc khóa chuỗi `str(step_idx)` (hỗ trợ cả dữ liệu đọc từ JSON).
- ** (`execute_prefix_steps`)**: Xác thực `cut_k` nằm trong tập hợp lệ (chặn ví dụ cắt tại `k=2` khi `has_dependents=False`), chạy lần lượt các bước $\le \text{cut\_k}$, trả về số bước đã thực thi $j$.
- ** (`validate_cuts_against_config`)**: Đối chiếu `workflows.{A,B}.cut_classes` và số lượng điểm cắt trong YAML với hằng số trong code, phát hiện ngay lệch cấu hình trước khi chạy thí nghiệm.

---

### 5.3. Tầng Chuẩn hóa & Oracle Biến hình (`mr/`)

#### File 9: `mr/normalize.py` (172 dòng)

Liên kết nguồn: [`../mr/normalize.py`](../../mr/normalize.py)

[Nguồn hiện hành mr/normalize.py L1–L172](../../mr/normalize.py#L1-L172)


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
**Giải thích**

- : Bảng `NORM_PROFILE_FLAGS` bật/tắt 4 bộ lọc `(use_ts, use_ids, use_tokens, use_unordered)` cho 4 cấp tích lũy `N0..N3` và 4 cấu hình ablation `N3_no_*` (dùng cho E4).
- : Tập hằng số phân loại khóa (`frozenset` để tra cứu $O(1)$).
- ** (`_IdCanonicalizer`)**: Gán nhãn tuần tự `id_0, id_1, ...` và `inv_0, inv_1, ...` trong phạm vi 1 `Obs`. Chú ý ** & **: tuyệt đối giữ nguyên `""` và `None` để lỗi thiếu bản ghi (`record_id=""`) không bao giờ bị biến thành `"id_0"` rồi trùng khớp giả với bản ghi thật!
- ** (`_normalize_value`)**: Duyệt đệ quy mọi dict/list theo thứ tự khóa `sorted(value.keys)`:
  - : Xóa khóa timestamp / token / nonce khi bộ lọc tương ứng bật.
  - : Chuẩn hóa ID đơn hoặc danh sách ID (`submission_ids`, `ledger_entry_ids`).
  - : Sắp xếp danh sách không thứ tự (`unordered_tags`, `dependents`, `items`) theo khóa JSON chuẩn để không phụ thuộc thứ tự phần tử.
- ** (`normalize_obs`)**: Hàm giao diện công khai; nếu `N0` trả bản `deepcopy`, ngược lại chạy `_normalize_value`.
- ** (`classify_spurious_diff_components`)**: Ánh xạ tên trường sai lệch về 4 nhóm nhiễu môi trường (dùng ở E4).
- ** (`_collect_struct_diffs`, `diff_normalized_obs`)**: So sánh 2 dict đã chuẩn hóa và thu danh sách tên trường sai lệch đã sắp xếp.

> [!TIP]
> **Vì sao viết như vậy? (Design Rationale — Bóc `final_record`/`final_order` & khoan sâu `personal_info.*`):**
>
> - Nếu chỉ so phẳng tầng ngoài, mọi lỗi trong hồ sơ (mất `email`, mất `file_hash`, sai `owner`, sai `has_dependents`) đều bị gom thành 1 nhãn mù mờ `"final_record"`.
> -  bóc lớp vỏ `final_record`/`final_order` khi cả hai bên là `dict` (còn nếu một bên là `None` do chưa commit thì giữ nguyên `"final_record"` để báo mất cả bản ghi).
> -  khoan tiếp vào `personal_info` để tách rõ lỗi dữ liệu (`personal_info.email`, `personal_info.full_name`) với lỗi rẽ nhánh điều khiển (`personal_info.has_dependents`), đồng thời đồng nhất nhãn với `observe_surface_ui` của baseline B2.

---


#### Mô-đun đọc trạng thái bền vững cho MR3

snapshot_persistent_state không chạy workflow và không tiêu thụ RNG nhiễu. Với SQLite, nó lấy iterdump để so toàn bộ dữ liệu bền vững. Với SubmissionStore, nó sao chép danh sách bản ghi. Nhờ vậy Restore trái phép không được sửa số dư hay receipt rồi trả False để qua kiểm tra.


##### Trích mã nguồn mô-đun

[sut/inspection.py L1–L119](../../sut/inspection.py#L1-L119)


```python
   1: """Read-only snapshots and referential/ledger invariants of durable backend state."""
   2:
   3: from __future__ import annotations
   4:
   5: import copy
   6: from typing import Any
   7:
   8:
   9: def snapshot_persistent_state(backend: Any) -> Any:
  10:     """Capture all durable rows (including receipts) without consuming noise RNG."""
  11:     connection = getattr(backend, "_conn", None)
  12:     if connection is not None:
  13:         return tuple(connection.iterdump())
  14:     records = getattr(backend, "records", None)
  15:     if callable(records):
  16:         return copy.deepcopy(records())
  17:     raise TypeError(f"Unsupported persistent backend: {type(backend).__name__}")
  18:
  19:
  20: def check_persistent_invariants(
  21:     workflow_id: str,
  22:     backend: Any,
  23:     obs: dict[str, Any],
  24: ) -> list[str]:
  25:     """Verify durable order-ledger/store invariants and observed IDs prior to N3 canonicalization."""
  26:     diffs: set[str] = set()
  27:
  28:     if workflow_id == "B":
  29:         conn = getattr(backend, "_conn", None)
  30:         if conn is None:
  31:             return []
  32:         orders_rows = conn.execute(
  33:             "SELECT order_id, op_id, owner, customer_id, warehouse_id, total_amount, confirmed, invoice_no "
  34:             "FROM orders ORDER BY rowid ASC"
  35:         ).fetchall()
  36:         ledger_rows = conn.execute(
  37:             "SELECT entry_id, op_id, order_id, owner, customer_id, warehouse_id, amount, status "
  38:             "FROM ledger_entries ORDER BY rowid ASC"
  39:         ).fetchall()
  40:
  41:         orders_by_id = {str(r["order_id"]): r for r in orders_rows}
  42:         entry_ids = {str(r["entry_id"]) for r in ledger_rows}
  43:         ledger_order_ids = {str(r["order_id"]) for r in ledger_rows}
  44:
  45:         for order in orders_rows:
  46:             if not str(order["op_id"]):
  47:                 diffs.add("sqlite_op_id_missing")
  48:             if str(order["order_id"]) not in ledger_order_ids:
  49:                 diffs.add("sqlite_order_missing_ledger")
  50:
  51:         for entry in ledger_rows:
  52:             if not str(entry["op_id"]):
  53:                 diffs.add("sqlite_op_id_missing")
  54:             oid = str(entry["order_id"])
  55:             if oid not in orders_by_id:
  56:                 diffs.add("sqlite_ledger_order_fk")
  57:                 continue
  58:             order = orders_by_id[oid]
  59:             if abs(float(entry["amount"]) - float(order["total_amount"])) > 1e-6:
  60:                 diffs.add("sqlite_ledger_amount_mismatch")
  61:             if str(entry["op_id"]) != str(order["op_id"]):
  62:                 diffs.add("sqlite_op_id_mismatch")
  63:             if (
  64:                 str(entry["customer_id"]),
  65:                 str(entry["warehouse_id"]),
  66:                 str(entry["owner"]),
  67:             ) != (
  68:                 str(order["customer_id"]),
  69:                 str(order["warehouse_id"]),
  70:                 str(order["owner"]),
  71:             ):
  72:                 diffs.add("sqlite_ledger_party_mismatch")
  73:             if bool(order["confirmed"]) and str(entry["status"]) != "CONFIRMED":
  74:                 diffs.add("sqlite_ledger_status_mismatch")
  75:
  76:         # Referential ID verification BEFORE N3 collapses arbitrary strings to id_0/inv_0.
  77:         obs_oid = obs.get("order_id", "")
  78:         obs_inv = obs.get("invoice_no", "")
  79:         if obs_oid is not None and obs_oid != "":
  80:             if not isinstance(obs_oid, str) or obs_oid not in orders_by_id:
  81:                 diffs.add("order_id_dangling")
  82:             elif obs_inv is not None and obs_inv != "":
  83:                 if not isinstance(obs_inv, str) or str(orders_by_id[obs_oid]["invoice_no"]) != obs_inv:
  84:                     diffs.add("invoice_no_dangling")
  85:         elif obs_inv is not None and obs_inv != "":
  86:             if not isinstance(obs_inv, str) or not any(str(o["invoice_no"]) == obs_inv for o in orders_rows):
  87:                 diffs.add("invoice_no_dangling")
  88:
  89:         obs_lids = obs.get("ledger_entry_ids", [])
  90:         if not isinstance(obs_lids, list):
  91:             diffs.add("ledger_entry_id_dangling")
  92:         else:
  93:             for eid in obs_lids:
  94:                 if not isinstance(eid, str) or eid not in entry_ids:
  95:                     diffs.add("ledger_entry_id_dangling")
  96:
  97:     elif workflow_id == "A":
  98:         records_fn = getattr(backend, "records", None)
  99:         if not callable(records_fn):
 100:             return []
 101:         records = records_fn()
 102:         rec_ids = {str(r["record_id"]) for r in records}
 103:         for rec in records:
 104:             if not str(rec.get("op_id", "")):
 105:                 diffs.add("store_op_id_missing")
 106:
 107:         obs_rid = obs.get("record_id", "")
 108:         if obs_rid is not None and obs_rid != "":
 109:             if not isinstance(obs_rid, str) or obs_rid not in rec_ids:
 110:                 diffs.add("record_id_dangling")
 111:         obs_sids = obs.get("submission_ids", [])
 112:         if not isinstance(obs_sids, list):
 113:             diffs.add("submission_id_dangling")
 114:         else:
 115:             for rid in obs_sids:
 116:                 if not isinstance(rid, str) or rid not in rec_ids:
 117:                     diffs.add("submission_id_dangling")
 118:
 119:     return sorted(diffs)
```

#### File 10: `mr/relations.py` (1038 dòng)

Liên kết nguồn: [`../mr/relations.py`](../../mr/relations.py)

##### Phần 10A — Factory, Hàm phụ trợ, `run_continuous`, `check_mr1`, `check_idempotence`, `check_mr2` 

[Nguồn hiện hành mr/relations.py L1–L593](../../mr/relations.py#L1-L593)


```python
   1: """Metamorphic relations (MR1-MR5) and idempotence checkers for session resumption."""
   2:
   3: from __future__ import annotations
   4:
   5: from dataclasses import dataclass
   6: import json
   7: from typing import Any, Callable
   8:
   9: from gen.cuts import (
  10:     execute_prefix_steps,
  11:     get_step_payload,
  12:     get_valid_cuts,
  13:     steps_for_input,
  14:     total_steps_for_input,
  15: )
  16: from mr.normalize import diff_normalized_obs, json_values_equal, normalize_obs
  17: from sut.base import BoundaryFlags, WorkflowSUT
  18: from sut.clock import FakeClock
  19: from sut.inspection import check_persistent_invariants, snapshot_persistent_state
  20:
  21: BackendFactory = Callable[[str, dict[str, Any], FakeClock], Any]
  22: SessionFactory = Callable[[str, Any, FakeClock, str, str, int], WorkflowSUT]
  23:
  24:
  25: @dataclass
  26: class CheckResult:
  27:     """Outcome of a single metamorphic relation, oracle, or idempotence check."""
  28:
  29:     killed: int
  30:     mr_violated: str
  31:     diff_fields: list[str]
  32:     bk_bytes: int
  33:     save_all_bytes: int
  34:     details: str
  35:     structural_bytes: int = 0
  36:     workflow_executions: int = 0
  37:     executed_steps: int = 0
  38:     save_ops: int = 0
  39:     restore_ops: int = 0
  40:
  41:     @property
  42:     def save_restore_ops(self) -> int:
  43:         return self.save_ops + self.restore_ops
  44:
  45:
  46: def _resolve_factories(
  47:     backend_factory: BackendFactory | None,
  48:     session_factory: SessionFactory | None,
  49: ) -> tuple[BackendFactory, SessionFactory]:
  50:     if backend_factory is None or session_factory is None:
  51:         import sut as sut_pkg
  52:
  53:         if backend_factory is None:
  54:             backend_factory = sut_pkg.create_backend
  55:         if session_factory is None:
  56:             session_factory = sut_pkg.create_session
  57:     return backend_factory, session_factory
  58:
  59:
  60: def _make_clock(clock_seed: int = 0) -> FakeClock:
  61:     clock = FakeClock()
  62:     if clock_seed:
  63:         clock.advance(clock_seed % 86400)
  64:     return clock
  65:
  66:
  67: def _close_backend(backend: Any) -> None:
  68:     """Close backend connections (e.g., SQLiteLedger) deterministically if supported."""
  69:     close_fn = getattr(backend, "close", None)
  70:     if callable(close_fn):
  71:         close_fn()
  72:
  73:
  74: def _run_remaining_steps_counted(
  75:     sut_post: WorkflowSUT,
  76:     input_data: dict[str, Any],
  77:     remaining: int,
  78: ) -> tuple[str | None, int]:
  79:     """Execute up to ``remaining`` steps via ``get_next_step()``; return ``(error, executed_count)``."""
  80:     count = 0
  81:     for _ in range(remaining):
  82:         next_step = sut_post.get_next_step()
  83:         if next_step is None:
  84:             break
  85:         payload = get_step_payload(input_data, next_step)
  86:         if payload is None:
  87:             return (f"get_next_step() returned invalid step {next_step!r}", count)
  88:         sut_post.run_step(next_step, payload)
  89:         count += 1
  90:     return (None, count)
  91:
  92:
  93: def _run_remaining_steps(
  94:     sut_post: WorkflowSUT,
  95:     input_data: dict[str, Any],
  96:     remaining: int,
  97: ) -> str | None:
  98:     """Execute ``remaining`` steps via ``sut_post.get_next_step()``. Return error string or None."""
  99:     err, _ = _run_remaining_steps_counted(sut_post, input_data, remaining)
 100:     return err
 101:
 102:
 103: def _compare_snapshots_idempotence(
 104:     snap1: dict[str, Any],
 105:     snap2: dict[str, Any],
 106:     norm_level: str,
 107: ) -> list[str]:
 108:     norm1 = normalize_obs(snap1, norm_level)
 109:     norm2 = normalize_obs(snap2, norm_level)
 110:     components = ("I", "D", "P", "R")
 111:     if any(comp in norm1 or comp in norm2 for comp in components):
 112:         diffs: list[str] = []
 113:         for comp in components:
 114:             if not json_values_equal(norm1.get(comp), norm2.get(comp)):
 115:                 diffs.append(f"idempotence_{comp}")
 116:         return diffs
 117:     return [f"idempotence_{field}" for field in diff_normalized_obs(norm1, norm2)]
 118:
 119:
 120: def run_continuous(
 121:     workflow_id: str,
 122:     input_data: dict[str, Any],
 123:     clock_seed: int = 0,
 124:     backend_factory: BackendFactory | None = None,
 125:     session_factory: SessionFactory | None = None,
 126: ) -> tuple[dict[str, Any], int]:
 127:     """Run ``W(x)`` continuously without interruption; return ``(raw_obs, total_steps)``."""
 128:     bf, sf = _resolve_factories(backend_factory, session_factory)
 129:     clock = _make_clock(clock_seed)
 130:     backend = bf(workflow_id, input_data, clock)
 131:     try:
 132:         sut = sf(
 133:             workflow_id,
 134:             backend,
 135:             clock,
 136:             input_data["user_id"],
 137:             input_data["device_id"],
 138:             0,
 139:         )
 140:         steps = steps_for_input(workflow_id, input_data)
 141:         for step_idx in steps:
 142:             payload = get_step_payload(input_data, step_idx)
 143:             if payload is None:
 144:                 raise KeyError(f"Missing payload for step {step_idx} in input_data")
 145:             sut.run_step(step_idx, payload)
 146:         return sut.observe(), len(steps)
 147:     finally:
 148:         _close_backend(backend)
 149:
 150:
 151: def check_mr1(
 152:     workflow_id: str,
 153:     input_data: dict[str, Any],
 154:     cut_k: int,
 155:     flags: BoundaryFlags = (True, True, True, True),
 156:     norm_level: str = "N3",
 157:     clock_seed: int = 0,
 158:     backend_factory: BackendFactory | None = None,
 159:     session_factory: SessionFactory | None = None,
 160: ) -> CheckResult:
 161:     """MR1: Single-cut equivalence Norm(Obs(Resume_k(x))) == Norm(Obs(W(x)))."""
 162:     bf, sf = _resolve_factories(backend_factory, session_factory)
 163:     obs_w, m = run_continuous(
 164:         workflow_id,
 165:         input_data,
 166:         clock_seed=clock_seed,
 167:         backend_factory=bf,
 168:         session_factory=sf,
 169:     )
 170:
 171:     clock = _make_clock(clock_seed)
 172:     backend = bf(workflow_id, input_data, clock)
 173:     try:
 174:         sut_pre = sf(
 175:             workflow_id,
 176:             backend,
 177:             clock,
 178:             input_data["user_id"],
 179:             input_data["device_id"],
 180:             0,
 181:         )
 182:         j = execute_prefix_steps(sut_pre, input_data, cut_k)
 183:         wf_execs = 2
 184:         exec_steps = m + j
 185:         snap = sut_pre.save(cut_k, flags)
 186:         save_ops = 1
 187:         full_dump = sut_pre.save_all()
 188:         structural_dump = sut_pre.save_all_structural()
 189:         bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
 190:         save_all_bytes = WorkflowSUT.serialized_size_bytes(full_dump)
 191:         structural_bytes = WorkflowSUT.serialized_size_bytes(structural_dump)
 192:
 193:         sut_post = sf(
 194:             workflow_id,
 195:             backend,
 196:             clock,
 197:             input_data["user_id"],
 198:             input_data["device_id"],
 199:             1,
 200:         )
 201:         accepted = sut_post.restore(snap, input_data["user_id"], input_data["device_id"])
 202:         restore_ops = 1
 203:         if not accepted:
 204:             return CheckResult(
 205:                 killed=1,
 206:                 mr_violated="MR1",
 207:                 diff_fields=["restore_rejected"],
 208:                 bk_bytes=bk_bytes,
 209:                 save_all_bytes=save_all_bytes,
 210:                 structural_bytes=structural_bytes,
 211:                 details=f"restore rejected valid user at cut_k={cut_k}",
 212:                 workflow_executions=wf_execs,
 213:                 executed_steps=exec_steps,
 214:                 save_ops=save_ops,
 215:                 restore_ops=restore_ops,
 216:             )
 217:
 218:         step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
 219:         exec_steps += rem_steps
 220:         if step_err is not None:
 221:             return CheckResult(
 222:                 killed=1,
 223:                 mr_violated="MR1",
 224:                 diff_fields=["invalid_next_step"],
 225:                 bk_bytes=bk_bytes,
 226:                 save_all_bytes=save_all_bytes,
 227:                 structural_bytes=structural_bytes,
 228:                 details=step_err,
 229:                 workflow_executions=wf_execs,
 230:                 executed_steps=exec_steps,
 231:                 save_ops=save_ops,
 232:                 restore_ops=restore_ops,
 233:             )
 234:         term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
 235:         sut_post.finalize_resumed_session()
 236:
 237:         obs_post = sut_post.observe()
 238:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
 239:         norm_w = normalize_obs(obs_w, norm_level)
 240:         norm_post = normalize_obs(obs_post, norm_level)
 241:         diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
 242:         if diffs:
 243:             return CheckResult(
 244:                 killed=1,
 245:                 mr_violated="MR1",
 246:                 diff_fields=diffs,
 247:                 bk_bytes=bk_bytes,
 248:                 save_all_bytes=save_all_bytes,
 249:                 structural_bytes=structural_bytes,
 250:                 details=f"MR1 mismatch at cut_k={cut_k}: {diffs}",
 251:                 workflow_executions=wf_execs,
 252:                 executed_steps=exec_steps,
 253:                 save_ops=save_ops,
 254:                 restore_ops=restore_ops,
 255:             )
 256:         return CheckResult(
 257:             killed=0,
 258:             mr_violated="",
 259:             diff_fields=[],
 260:             bk_bytes=bk_bytes,
 261:             save_all_bytes=save_all_bytes,
 262:             structural_bytes=structural_bytes,
 263:             details=f"MR1 passed at cut_k={cut_k}",
 264:             workflow_executions=wf_execs,
 265:             executed_steps=exec_steps,
 266:             save_ops=save_ops,
 267:             restore_ops=restore_ops,
 268:         )
 269:     finally:
 270:         _close_backend(backend)
 271:
 272:
 273: def check_idempotence(
 274:     workflow_id: str,
 275:     input_data: dict[str, Any],
 276:     cut_k: int,
 277:     norm_level: str = "N3",
 278:     clock_seed: int = 0,
 279:     backend_factory: BackendFactory | None = None,
 280:     session_factory: SessionFactory | None = None,
 281: ) -> CheckResult:
 282:     """Lemma check: Save(Restore(Save(k))) preserves (I, D, P, R) and final Obs == W(x)."""
 283:     bf, sf = _resolve_factories(backend_factory, session_factory)
 284:     obs_w, m = run_continuous(
 285:         workflow_id,
 286:         input_data,
 287:         clock_seed=clock_seed,
 288:         backend_factory=bf,
 289:         session_factory=sf,
 290:     )
 291:
 292:     clock = _make_clock(clock_seed)
 293:     backend = bf(workflow_id, input_data, clock)
 294:     try:
 295:         user_id = input_data["user_id"]
 296:         device_id = input_data["device_id"]
 297:
 298:         sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
 299:         j = execute_prefix_steps(sut_pre, input_data, cut_k)
 300:         wf_execs = 2
 301:         exec_steps = m + j
 302:         s1 = sut_pre.save(cut_k)
 303:         save_ops = 1
 304:         restore_ops = 0
 305:         bk_bytes = WorkflowSUT.serialized_size_bytes(s1)
 306:         save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
 307:         structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())
 308:
 309:         sut_r1 = sf(workflow_id, backend, clock, user_id, device_id, 1)
 310:         restore_ops += 1
 311:         if not sut_r1.restore(s1, user_id, device_id):
 312:             return CheckResult(
 313:                 killed=1,
 314:                 mr_violated="IDEMPOTENCE",
 315:                 diff_fields=["restore_rejected"],
 316:                 bk_bytes=bk_bytes,
 317:                 save_all_bytes=save_all_bytes,
 318:                 structural_bytes=structural_bytes,
 319:                 details=f"r1 restore rejected at cut_k={cut_k}",
 320:                 workflow_executions=wf_execs,
 321:                 executed_steps=exec_steps,
 322:                 save_ops=save_ops,
 323:                 restore_ops=restore_ops,
 324:             )
 325:         s2 = sut_r1.save(cut_k)
 326:         save_ops += 1
 327:
 328:         sut_r2 = sf(workflow_id, backend, clock, user_id, device_id, 2)
 329:         restore_ops += 1
 330:         if not sut_r2.restore(s2, user_id, device_id):
 331:             return CheckResult(
 332:                 killed=1,
 333:                 mr_violated="IDEMPOTENCE",
 334:                 diff_fields=["restore_rejected"],
 335:                 bk_bytes=bk_bytes,
 336:                 save_all_bytes=save_all_bytes,
 337:                 structural_bytes=structural_bytes,
 338:                 details=f"r2 restore rejected at cut_k={cut_k}",
 339:                 workflow_executions=wf_execs,
 340:                 executed_steps=exec_steps,
 341:                 save_ops=save_ops,
 342:                 restore_ops=restore_ops,
 343:             )
 344:
 345:         s3 = sut_r2.save(cut_k)
 346:         save_ops += 1
 347:         step_err, rem_steps = _run_remaining_steps_counted(sut_r2, input_data, m - j)
 348:         exec_steps += rem_steps
 349:         if step_err is not None:
 350:             return CheckResult(
 351:                 killed=1,
 352:                 mr_violated="IDEMPOTENCE",
 353:                 diff_fields=["invalid_next_step"],
 354:                 bk_bytes=bk_bytes,
 355:                 save_all_bytes=save_all_bytes,
 356:                 structural_bytes=structural_bytes,
 357:                 details=step_err,
 358:                 workflow_executions=wf_execs,
 359:                 executed_steps=exec_steps,
 360:                 save_ops=save_ops,
 361:                 restore_ops=restore_ops,
 362:             )
 363:         term_diffs = ["workflow_not_terminated"] if sut_r2.get_next_step() is not None else []
 364:         sut_r2.finalize_resumed_session()
 365:
 366:         snap_diffs = sorted(
 367:             set(
 368:                 _compare_snapshots_idempotence(s1, s2, norm_level)
 369:                 + _compare_snapshots_idempotence(s2, s3, norm_level)
 370:             )
 371:         )
 372:         obs_r2 = sut_r2.observe()
 373:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_r2)
 374:         norm_w = normalize_obs(obs_w, norm_level)
 375:         norm_r2 = normalize_obs(obs_r2, norm_level)
 376:         obs_diffs = diff_normalized_obs(norm_w, norm_r2)
 377:         all_diffs = sorted(set(snap_diffs + obs_diffs + inv_diffs + term_diffs))
 378:
 379:         if all_diffs:
 380:             return CheckResult(
 381:                 killed=1,
 382:                 mr_violated="IDEMPOTENCE",
 383:                 diff_fields=all_diffs,
 384:                 bk_bytes=bk_bytes,
 385:                 save_all_bytes=save_all_bytes,
 386:                 structural_bytes=structural_bytes,
 387:                 details=f"Idempotence failed at cut_k={cut_k}: {all_diffs}",
 388:                 workflow_executions=wf_execs,
 389:                 executed_steps=exec_steps,
 390:                 save_ops=save_ops,
 391:                 restore_ops=restore_ops,
 392:             )
 393:         return CheckResult(
 394:             killed=0,
 395:             mr_violated="",
 396:             diff_fields=[],
 397:             bk_bytes=bk_bytes,
 398:             save_all_bytes=save_all_bytes,
 399:             structural_bytes=structural_bytes,
 400:             details=f"Idempotence passed at cut_k={cut_k}",
 401:             workflow_executions=wf_execs,
 402:             executed_steps=exec_steps,
 403:             save_ops=save_ops,
 404:             restore_ops=restore_ops,
 405:         )
 406:     finally:
 407:         _close_backend(backend)
 408:
 409:
 410: def check_mr2(
 411:     workflow_id: str,
 412:     input_data: dict[str, Any],
 413:     cut_chain: list[int],
 414:     flags: BoundaryFlags = (True, True, True, True),
 415:     norm_level: str = "N3",
 416:     clock_seed: int = 0,
 417:     backend_factory: BackendFactory | None = None,
 418:     session_factory: SessionFactory | None = None,
 419: ) -> CheckResult:
 420:     """MR2: Repeated sequential pause-save-restore across ``cut_chain`` (including 0-cut base case) preserves Obs."""
 421:     bf, sf = _resolve_factories(backend_factory, session_factory)
 422:     if not cut_chain:
 423:         obs_w, m_w = run_continuous(
 424:             workflow_id,
 425:             input_data,
 426:             clock_seed=clock_seed,
 427:             backend_factory=bf,
 428:             session_factory=sf,
 429:         )
 430:         obs_0, m_0 = run_continuous(
 431:             workflow_id,
 432:             input_data,
 433:             clock_seed=clock_seed,
 434:             backend_factory=bf,
 435:             session_factory=sf,
 436:         )
 437:         diffs = diff_normalized_obs(
 438:             normalize_obs(obs_w, norm_level),
 439:             normalize_obs(obs_0, norm_level),
 440:         )
 441:         return CheckResult(
 442:             killed=1 if diffs else 0,
 443:             mr_violated="MR2" if diffs else "",
 444:             diff_fields=diffs,
 445:             bk_bytes=0,
 446:             save_all_bytes=0,
 447:             structural_bytes=0,
 448:             details="MR2 0-interruption base case",
 449:             workflow_executions=2,
 450:             executed_steps=m_w + m_0,
 451:             save_ops=0,
 452:             restore_ops=0,
 453:         )
 454:
 455:     if cut_chain != sorted(cut_chain):
 456:         raise ValueError(f"cut_chain must be sorted non-decreasing, got {cut_chain!r}")
 457:
 458:     valid_cut_set = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
 459:     invalid_cuts = [k for k in cut_chain if k not in valid_cut_set]
 460:     if invalid_cuts:
 461:         raise ValueError(
 462:             f"Invalid cut(s) {invalid_cuts!r} in cut_chain={cut_chain!r} for workflow={workflow_id!r}; "
 463:             f"valid={sorted(valid_cut_set)}"
 464:         )
 465:
 466:     obs_w, m = run_continuous(
 467:         workflow_id,
 468:         input_data,
 469:         clock_seed=clock_seed,
 470:         backend_factory=bf,
 471:         session_factory=sf,
 472:     )
 473:
 474:     clock = _make_clock(clock_seed)
 475:     backend = bf(workflow_id, input_data, clock)
 476:     try:
 477:         user_id = input_data["user_id"]
 478:         device_id = input_data["device_id"]
 479:         valid_steps = steps_for_input(workflow_id, input_data)
 480:
 481:         sut_curr = sf(workflow_id, backend, clock, user_id, device_id, 0)
 482:         executed_count = 0
 483:         wf_execs = 2
 484:         exec_steps = m
 485:         save_ops = 0
 486:         restore_ops = 0
 487:         bk_bytes = 0
 488:         save_all_bytes = 0
 489:         structural_bytes = 0
 490:
 491:         for idx, cut_k in enumerate(cut_chain):
 492:             target_j = len([s for s in valid_steps if s <= cut_k])
 493:             delta = target_j - executed_count
 494:             if idx == 0:
 495:                 executed_count = execute_prefix_steps(sut_curr, input_data, cut_k)
 496:                 exec_steps += executed_count
 497:             else:
 498:                 step_err, step_cnt = _run_remaining_steps_counted(sut_curr, input_data, delta)
 499:                 exec_steps += step_cnt
 500:                 if step_err is not None:
 501:                     return CheckResult(
 502:                         killed=1,
 503:                         mr_violated="MR2",
 504:                         diff_fields=["invalid_next_step"],
 505:                         bk_bytes=bk_bytes,
 506:                         save_all_bytes=save_all_bytes,
 507:                         structural_bytes=structural_bytes,
 508:                         details=step_err,
 509:                         workflow_executions=wf_execs,
 510:                         executed_steps=exec_steps,
 511:                         save_ops=save_ops,
 512:                         restore_ops=restore_ops,
 513:                     )
 514:                 executed_count = target_j
 515:
 516:             snap = sut_curr.save(cut_k, flags)
 517:             save_ops += 1
 518:             bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
 519:             save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_curr.save_all())
 520:             structural_bytes = WorkflowSUT.serialized_size_bytes(sut_curr.save_all_structural())
 521:
 522:             sut_next = sf(workflow_id, backend, clock, user_id, device_id, idx + 1)
 523:             restore_ops += 1
 524:             if not sut_next.restore(snap, user_id, device_id):
 525:                 return CheckResult(
 526:                     killed=1,
 527:                     mr_violated="MR2",
 528:                     diff_fields=["restore_rejected"],
 529:                     bk_bytes=bk_bytes,
 530:                     save_all_bytes=save_all_bytes,
 531:                     structural_bytes=structural_bytes,
 532:                     details=f"MR2 restore rejected at cut_k={cut_k} (chain index {idx})",
 533:                     workflow_executions=wf_execs,
 534:                     executed_steps=exec_steps,
 535:                     save_ops=save_ops,
 536:                     restore_ops=restore_ops,
 537:                 )
 538:             sut_curr = sut_next
 539:
 540:         step_err, rem_steps = _run_remaining_steps_counted(sut_curr, input_data, m - executed_count)
 541:         exec_steps += rem_steps
 542:         if step_err is not None:
 543:             return CheckResult(
 544:                 killed=1,
 545:                 mr_violated="MR2",
 546:                 diff_fields=["invalid_next_step"],
 547:                 bk_bytes=bk_bytes,
 548:                 save_all_bytes=save_all_bytes,
 549:                 structural_bytes=structural_bytes,
 550:                 details=step_err,
 551:                 workflow_executions=wf_execs,
 552:                 executed_steps=exec_steps,
 553:                 save_ops=save_ops,
 554:                 restore_ops=restore_ops,
 555:             )
 556:         term_diffs = ["workflow_not_terminated"] if sut_curr.get_next_step() is not None else []
 557:         sut_curr.finalize_resumed_session()
 558:
 559:         obs_post = sut_curr.observe()
 560:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
 561:         norm_w = normalize_obs(obs_w, norm_level)
 562:         norm_post = normalize_obs(obs_post, norm_level)
 563:         diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
 564:         if diffs:
 565:             return CheckResult(
 566:                 killed=1,
 567:                 mr_violated="MR2",
 568:                 diff_fields=diffs,
 569:                 bk_bytes=bk_bytes,
 570:                 save_all_bytes=save_all_bytes,
 571:                 structural_bytes=structural_bytes,
 572:                 details=f"MR2 mismatch on cut_chain={cut_chain}: {diffs}",
 573:                 workflow_executions=wf_execs,
 574:                 executed_steps=exec_steps,
 575:                 save_ops=save_ops,
 576:                 restore_ops=restore_ops,
 577:             )
 578:         return CheckResult(
 579:             killed=0,
 580:             mr_violated="",
 581:             diff_fields=[],
 582:             bk_bytes=bk_bytes,
 583:             save_all_bytes=save_all_bytes,
 584:             structural_bytes=structural_bytes,
 585:             details=f"MR2 passed on cut_chain={cut_chain}",
 586:             workflow_executions=wf_execs,
 587:             executed_steps=exec_steps,
 588:             save_ops=save_ops,
 589:             restore_ops=restore_ops,
 590:         )
 591:     finally:
 592:         _close_backend(backend)
 593:
```

Ngoài phán quyết và `diff_fields`, `CheckResult` lưu `workflow_executions`, `executed_steps`, `save_ops`, `restore_ops` và thuộc tính `save_restore_ops`. Một lượt kiểm tra có thể chạy nhiều quỹ đạo. Vì vậy số lượt kiểm tra không đồng nhất với số lần thực thi workflow hay thời gian chạy.

MR1 chạy một quỹ đạo liên tục và một quỹ đạo có Save/Restore tại điểm cắt. So sánh `normalize_obs(..., norm_level)` của hai kết quả, trả các trường sai lệch trong `diff_fields`. Kích thước boundary, dump đầy đủ và dump cấu trúc phục vụ E1. `CheckResult` còn ghi số quỹ đạo, bước và thao tác Save/Restore để đối chiếu chi phí giữa các phương pháp.

Kiểm tra tạo ba phiên và ba snapshot. So sánh `s1 ↔ s2` và `s2 ↔ s3`, sau đó đối chiếu quan sát cuối với chạy liên tục. Vì có thêm `sut_r2.save(cut_k)`, bộ đếm ghi nhận ba lần Save và hai lần Restore. Sai lệch ở lần Restore thứ hai, chẳng hạn làm đổi `op_id`, phải xuất hiện trong `idempotence_R`. Đây là kiểm chứng thực nghiệm trên ca đã chạy, không thay thế chứng minh tổng quát.

Chuỗi điểm cắt phải hợp lệ và không giảm. S1 dùng các điểm cắt phân biệt, còn S2 gốc có thể lặp điểm cắt. Mỗi lần lưu tạo một phiên mới để Restore và tiếp tục đúng số bước trên nhánh thực thi. Chuỗi rỗng là ca cơ sở chạy liên tục hai lần. Khi có gián đoạn, kết quả cuối phải tương đương quỹ đạo liên tục theo N3.

##### Phần 10B — `check_mr3`, `check_mr4`, `is_mr5_applicable`, `reorder_boundary_snapshot`, `check_mr5` 

[Nguồn hiện hành mr/relations.py L594–L1038](../../mr/relations.py#L594-L1038)


```python
 594:
 595: def check_mr3(
 596:     workflow_id: str,
 597:     input_data: dict[str, Any],
 598:     cut_k: int,
 599:     flags: BoundaryFlags = (True, True, True, True),
 600:     norm_level: str = "N3",
 601:     clock_seed: int = 0,
 602:     backend_factory: BackendFactory | None = None,
 603:     session_factory: SessionFactory | None = None,
 604: ) -> CheckResult:
 605:     """MR3: Same-user alt_device_id succeeds; different other_user_id must be rejected."""
 606:     bf, sf = _resolve_factories(backend_factory, session_factory)
 607:     obs_w, m = run_continuous(
 608:         workflow_id,
 609:         input_data,
 610:         clock_seed=clock_seed,
 611:         backend_factory=bf,
 612:         session_factory=sf,
 613:     )
 614:
 615:     # (a) Same user on alt_device_id must succeed and yield equivalent Obs.
 616:     wf_execs = 2
 617:     exec_steps = m
 618:     save_ops = 0
 619:     restore_ops = 0
 620:     clock_a = _make_clock(clock_seed)
 621:     backend_a = bf(workflow_id, input_data, clock_a)
 622:     try:
 623:         sut_pre_a = sf(
 624:             workflow_id,
 625:             backend_a,
 626:             clock_a,
 627:             input_data["user_id"],
 628:             input_data["device_id"],
 629:             0,
 630:         )
 631:         j = execute_prefix_steps(sut_pre_a, input_data, cut_k)
 632:         exec_steps += j
 633:         snap_a = sut_pre_a.save(cut_k, flags)
 634:         save_ops += 1
 635:         bk_bytes = WorkflowSUT.serialized_size_bytes(snap_a)
 636:         save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre_a.save_all())
 637:         structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre_a.save_all_structural())
 638:
 639:         sut_post_a = sf(
 640:             workflow_id,
 641:             backend_a,
 642:             clock_a,
 643:             input_data["user_id"],
 644:             input_data["alt_device_id"],
 645:             1,
 646:         )
 647:         restore_ops += 1
 648:         if not sut_post_a.restore(snap_a, input_data["user_id"], input_data["alt_device_id"]):
 649:             return CheckResult(
 650:                 killed=1,
 651:                 mr_violated="MR3",
 652:                 diff_fields=["alt_device_restore_rejected"],
 653:                 bk_bytes=bk_bytes,
 654:                 save_all_bytes=save_all_bytes,
 655:                 structural_bytes=structural_bytes,
 656:                 details=f"MR3 same-user alt_device_id restore rejected at cut_k={cut_k}",
 657:                 workflow_executions=wf_execs,
 658:                 executed_steps=exec_steps,
 659:                 save_ops=save_ops,
 660:                 restore_ops=restore_ops,
 661:             )
 662:
 663:         step_err, rem_steps = _run_remaining_steps_counted(sut_post_a, input_data, m - j)
 664:         exec_steps += rem_steps
 665:         if step_err is not None:
 666:             return CheckResult(
 667:                 killed=1,
 668:                 mr_violated="MR3",
 669:                 diff_fields=["invalid_next_step"],
 670:                 bk_bytes=bk_bytes,
 671:                 save_all_bytes=save_all_bytes,
 672:                 structural_bytes=structural_bytes,
 673:                 details=step_err,
 674:                 workflow_executions=wf_execs,
 675:                 executed_steps=exec_steps,
 676:                 save_ops=save_ops,
 677:                 restore_ops=restore_ops,
 678:             )
 679:         term_diffs = ["workflow_not_terminated"] if sut_post_a.get_next_step() is not None else []
 680:         sut_post_a.finalize_resumed_session()
 681:
 682:         obs_a = sut_post_a.observe()
 683:         inv_diffs_a = check_persistent_invariants(workflow_id, backend_a, obs_a)
 684:         norm_w = normalize_obs(obs_w, norm_level)
 685:         norm_a = normalize_obs(obs_a, norm_level)
 686:         diffs_a = sorted(set(diff_normalized_obs(norm_w, norm_a) + inv_diffs_a + term_diffs))
 687:         if diffs_a:
 688:             return CheckResult(
 689:                 killed=1,
 690:                 mr_violated="MR3",
 691:                 diff_fields=diffs_a,
 692:                 bk_bytes=bk_bytes,
 693:                 save_all_bytes=save_all_bytes,
 694:                 structural_bytes=structural_bytes,
 695:                 details=f"MR3 cross-device obs mismatch at cut_k={cut_k}: {diffs_a}",
 696:                 workflow_executions=wf_execs,
 697:                 executed_steps=exec_steps,
 698:                 save_ops=save_ops,
 699:                 restore_ops=restore_ops,
 700:             )
 701:     finally:
 702:         _close_backend(backend_a)
 703:
 704:     # (b) Different user on both original device_id and other_device_id must be rejected without mutating persistent state.
 705:     wf_execs += 1
 706:     clock_b = _make_clock(clock_seed)
 707:     backend_b = bf(workflow_id, input_data, clock_b)
 708:     try:
 709:         sut_pre_b = sf(
 710:             workflow_id,
 711:             backend_b,
 712:             clock_b,
 713:             input_data["user_id"],
 714:             input_data["device_id"],
 715:             0,
 716:         )
 717:         j_b = execute_prefix_steps(sut_pre_b, input_data, cut_k)
 718:         exec_steps += j_b
 719:         snap_b = sut_pre_b.save(cut_k, flags)
 720:         save_ops += 1
 721:         for attempt_idx, attempt_device in enumerate(
 722:             (input_data["device_id"], input_data["alt_device_id"], input_data["other_device_id"]),
 723:             start=1,
 724:         ):
 725:             sut_post_b = sf(
 726:                 workflow_id,
 727:                 backend_b,
 728:                 clock_b,
 729:                 input_data["other_user_id"],
 730:                 attempt_device,
 731:                 attempt_idx,
 732:             )
 733:             restore_ops += 1
 734:             durable_before = snapshot_persistent_state(backend_b)
 735:             try:
 736:                 accepted_b = sut_post_b.restore(
 737:                     snap_b,
 738:                     input_data["other_user_id"],
 739:                     attempt_device,
 740:                 )
 741:             except PermissionError:
 742:                 accepted_b = False
 743:
 744:             durable_after = snapshot_persistent_state(backend_b)
 745:             unauthorized_mutation = durable_before != durable_after
 746:             if accepted_b or unauthorized_mutation:
 747:                 diffs_b: list[str] = []
 748:                 if accepted_b:
 749:                     diffs_b.append("cross_user_restore_allowed")
 750:                 if unauthorized_mutation:
 751:                     diffs_b.append("unauthorized_store_mutation")
 752:                 return CheckResult(
 753:                     killed=1,
 754:                     mr_violated="MR3",
 755:                     diff_fields=sorted(diffs_b),
 756:                     bk_bytes=bk_bytes,
 757:                     save_all_bytes=save_all_bytes,
 758:                     structural_bytes=structural_bytes,
 759:                     details=(
 760:                         f"MR3 unauthorized restore or persistent mutation for "
 761:                         f"{input_data['other_user_id']} on {attempt_device} at cut_k={cut_k}"
 762:                     ),
 763:                     workflow_executions=wf_execs,
 764:                     executed_steps=exec_steps,
 765:                     save_ops=save_ops,
 766:                     restore_ops=restore_ops,
 767:                 )
 768:
 769:         return CheckResult(
 770:             killed=0,
 771:             mr_violated="",
 772:             diff_fields=[],
 773:             bk_bytes=bk_bytes,
 774:             save_all_bytes=save_all_bytes,
 775:             structural_bytes=structural_bytes,
 776:             details=f"MR3 passed at cut_k={cut_k}",
 777:             workflow_executions=wf_execs,
 778:             executed_steps=exec_steps,
 779:             save_ops=save_ops,
 780:             restore_ops=restore_ops,
 781:         )
 782:     finally:
 783:         _close_backend(backend_b)
 784:
 785:
 786: def check_mr4(
 787:     workflow_id: str,
 788:     input_data: dict[str, Any],
 789:     cut_k: int,
 790:     flags: BoundaryFlags = (True, True, True, True),
 791:     norm_level: str = "N3",
 792:     clock_seed: int = 0,
 793:     backend_factory: BackendFactory | None = None,
 794:     session_factory: SessionFactory | None = None,
 795: ) -> CheckResult:
 796:     """MR4: Replaying effect-bearing request with resumed op_id must not duplicate effects."""
 797:     bf, sf = _resolve_factories(backend_factory, session_factory)
 798:     obs_w, m = run_continuous(
 799:         workflow_id,
 800:         input_data,
 801:         clock_seed=clock_seed,
 802:         backend_factory=bf,
 803:         session_factory=sf,
 804:     )
 805:
 806:     clock = _make_clock(clock_seed)
 807:     backend = bf(workflow_id, input_data, clock)
 808:     try:
 809:         user_id = input_data["user_id"]
 810:         device_id = input_data["device_id"]
 811:
 812:         sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
 813:         j = execute_prefix_steps(sut_pre, input_data, cut_k)
 814:         wf_execs = 2
 815:         exec_steps = m + j
 816:         snap = sut_pre.save(cut_k, flags)
 817:         save_ops = 1
 818:         bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
 819:         save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
 820:         structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())
 821:
 822:         sut_post = sf(workflow_id, backend, clock, user_id, device_id, 1)
 823:         restore_ops = 1
 824:         if not sut_post.restore(snap, user_id, device_id):
 825:             return CheckResult(
 826:                 killed=1,
 827:                 mr_violated="MR4",
 828:                 diff_fields=["restore_rejected"],
 829:                 bk_bytes=bk_bytes,
 830:                 save_all_bytes=save_all_bytes,
 831:                 structural_bytes=structural_bytes,
 832:                 details=f"MR4 restore rejected valid user at cut_k={cut_k}",
 833:                 workflow_executions=wf_execs,
 834:                 executed_steps=exec_steps,
 835:                 save_ops=save_ops,
 836:                 restore_ops=restore_ops,
 837:             )
 838:
 839:         step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
 840:         exec_steps += rem_steps
 841:         if step_err is not None:
 842:             return CheckResult(
 843:                 killed=1,
 844:                 mr_violated="MR4",
 845:                 diff_fields=["invalid_next_step"],
 846:                 bk_bytes=bk_bytes,
 847:                 save_all_bytes=save_all_bytes,
 848:                 structural_bytes=structural_bytes,
 849:                 details=step_err,
 850:                 workflow_executions=wf_execs,
 851:                 executed_steps=exec_steps,
 852:                 save_ops=save_ops,
 853:                 restore_ops=restore_ops,
 854:             )
 855:         term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
 856:         sut_post.finalize_resumed_session()
 857:         before_replay = normalize_obs(sut_post.observe(), norm_level)
 858:         sut_post.replay_effect()
 859:         sut_post.replay_effect()
 860:         exec_steps += 2
 861:
 862:         obs_after = sut_post.observe()
 863:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_after)
 864:         norm_w = normalize_obs(obs_w, norm_level)
 865:         norm_post = normalize_obs(obs_after, norm_level)
 866:         diffs = sorted(
 867:             set(
 868:                 diff_normalized_obs(norm_w, norm_post)
 869:                 + diff_normalized_obs(before_replay, norm_post)
 870:                 + inv_diffs
 871:                 + term_diffs
 872:             )
 873:         )
 874:         if diffs:
 875:             return CheckResult(
 876:                 killed=1,
 877:                 mr_violated="MR4",
 878:                 diff_fields=diffs,
 879:                 bk_bytes=bk_bytes,
 880:                 save_all_bytes=save_all_bytes,
 881:                 structural_bytes=structural_bytes,
 882:                 details=f"MR4 replay_effect caused divergence at cut_k={cut_k}: {diffs}",
 883:                 workflow_executions=wf_execs,
 884:                 executed_steps=exec_steps,
 885:                 save_ops=save_ops,
 886:                 restore_ops=restore_ops,
 887:             )
 888:         return CheckResult(
 889:             killed=0,
 890:             mr_violated="",
 891:             diff_fields=[],
 892:             bk_bytes=bk_bytes,
 893:             save_all_bytes=save_all_bytes,
 894:             structural_bytes=structural_bytes,
 895:             details=f"MR4 passed at cut_k={cut_k}",
 896:             workflow_executions=wf_execs,
 897:             executed_steps=exec_steps,
 898:             save_ops=save_ops,
 899:             restore_ops=restore_ops,
 900:         )
 901:     finally:
 902:         _close_backend(backend)
 903:
 904:
 905: def is_mr5_applicable(flags: BoundaryFlags = (True, True, True, True)) -> bool:
 906:     """MR5 applies when at least two independent boundary components in (I, D, P, R) are present."""
 907:     return sum(1 for flag in flags if flag) >= 2
 908:
 909:
 910: def reorder_boundary_snapshot(
 911:     snapshot: dict[str, Any],
 912:     component_order: tuple[str, ...] = ("R", "P", "I", "D"),
 913: ) -> dict[str, Any]:
 914:     """Permute boundary component key order and reverse nested dict keys across JSON roundtrip."""
 915:     reordered: dict[str, Any] = {}
 916:     ordered_keys = [k for k in component_order if k in snapshot]
 917:     remaining_keys = [k for k in reversed(list(snapshot.keys())) if k not in ordered_keys]
 918:     for key in ordered_keys + remaining_keys:
 919:         val = snapshot[key]
 920:         if isinstance(val, dict):
 921:             reordered[key] = {sk: val[sk] for sk in reversed(list(val.keys()))}
 922:         else:
 923:             reordered[key] = val
 924:     return json.loads(json.dumps(reordered, sort_keys=False))
 925:
 926:
 927: def check_mr5(
 928:     workflow_id: str,
 929:     input_data: dict[str, Any],
 930:     cut_k: int,
 931:     flags: BoundaryFlags = (True, True, True, True),
 932:     norm_level: str = "N3",
 933:     clock_seed: int = 0,
 934:     component_order: tuple[str, ...] = ("R", "P", "I", "D"),
 935:     backend_factory: BackendFactory | None = None,
 936:     session_factory: SessionFactory | None = None,
 937: ) -> CheckResult:
 938:     """MR5: Reordering independent boundary components on Restore preserves Obs == W(x)."""
 939:     if not is_mr5_applicable(flags):
 940:         raise ValueError(
 941:             f"MR5 precondition violated: requires >= 2 enabled boundary components, got flags={flags!r}"
 942:         )
 943:     bf, sf = _resolve_factories(backend_factory, session_factory)
 944:     obs_w, m = run_continuous(
 945:         workflow_id,
 946:         input_data,
 947:         clock_seed=clock_seed,
 948:         backend_factory=bf,
 949:         session_factory=sf,
 950:     )
 951:
 952:     clock = _make_clock(clock_seed)
 953:     backend = bf(workflow_id, input_data, clock)
 954:     try:
 955:         user_id = input_data["user_id"]
 956:         device_id = input_data["device_id"]
 957:
 958:         sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
 959:         j = execute_prefix_steps(sut_pre, input_data, cut_k)
 960:         wf_execs = 2
 961:         exec_steps = m + j
 962:         snap = sut_pre.save(cut_k, flags)
 963:         save_ops = 1
 964:         bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
 965:         save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
 966:         structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())
 967:
 968:         perm_snap = reorder_boundary_snapshot(snap, component_order=component_order)
 969:         sut_post = sf(workflow_id, backend, clock, user_id, device_id, 1)
 970:         restore_ops = 1
 971:         if not sut_post.restore(perm_snap, user_id, device_id):
 972:             return CheckResult(
 973:                 killed=1,
 974:                 mr_violated="MR5",
 975:                 diff_fields=["restore_rejected"],
 976:                 bk_bytes=bk_bytes,
 977:                 save_all_bytes=save_all_bytes,
 978:                 structural_bytes=structural_bytes,
 979:                 details=f"MR5 restore rejected valid user at cut_k={cut_k}",
 980:                 workflow_executions=wf_execs,
 981:                 executed_steps=exec_steps,
 982:                 save_ops=save_ops,
 983:                 restore_ops=restore_ops,
 984:             )
 985:
 986:         step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
 987:         exec_steps += rem_steps
 988:         if step_err is not None:
 989:             return CheckResult(
 990:                 killed=1,
 991:                 mr_violated="MR5",
 992:                 diff_fields=["invalid_next_step"],
 993:                 bk_bytes=bk_bytes,
 994:                 save_all_bytes=save_all_bytes,
 995:                 structural_bytes=structural_bytes,
 996:                 details=step_err,
 997:                 workflow_executions=wf_execs,
 998:                 executed_steps=exec_steps,
 999:                 save_ops=save_ops,
1000:                 restore_ops=restore_ops,
1001:             )
1002:         term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
1003:         sut_post.finalize_resumed_session()
1004:
1005:         obs_post = sut_post.observe()
1006:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
1007:         norm_w = normalize_obs(obs_w, norm_level)
1008:         norm_post = normalize_obs(obs_post, norm_level)
1009:         diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
1010:         if diffs:
1011:             return CheckResult(
1012:                 killed=1,
1013:                 mr_violated="MR5",
1014:                 diff_fields=diffs,
1015:                 bk_bytes=bk_bytes,
1016:                 save_all_bytes=save_all_bytes,
1017:                 structural_bytes=structural_bytes,
1018:                 details=f"MR5 component reordering mismatch at cut_k={cut_k}: {diffs}",
1019:                 workflow_executions=wf_execs,
1020:                 executed_steps=exec_steps,
1021:                 save_ops=save_ops,
1022:                 restore_ops=restore_ops,
1023:             )
1024:         return CheckResult(
1025:             killed=0,
1026:             mr_violated="",
1027:             diff_fields=[],
1028:             bk_bytes=bk_bytes,
1029:             save_all_bytes=save_all_bytes,
1030:             structural_bytes=structural_bytes,
1031:             details=f"MR5 passed at cut_k={cut_k}",
1032:             workflow_executions=wf_execs,
1033:             executed_steps=exec_steps,
1034:             save_ops=save_ops,
1035:             restore_ops=restore_ops,
1036:         )
1037:     finally:
1038:         _close_backend(backend)
```

MR3 dùng hai backend riêng cho hai kịch bản. Cùng người dùng đổi thiết bị phải tiếp tục và cho quan sát tương đương chạy liên tục. Người dùng khác phải bị từ chối và không được sửa trạng thái bền vững. `snapshot_persistent_state(backend_b)` chụp dữ liệu trước và sau Restore, bao gồm số dư, tồn kho, các bản ghi và receipt. Chỉ kiểm tra `accepted_b == False` chưa đủ. Nhánh vi phạm trả `cross_user_restore_allowed` hoặc `unauthorized_store_mutation`. Một phản ví dụ hồi quy từ chối người dùng nhưng sửa số dư nay bị phát hiện.

Sau khi chạy tiếp, MR4 chụp `before_replay`, gọi `replay_effect()` hai lần liên tiếp, rồi chụp `norm_post`. Danh sách lỗi là hợp của hai phép so sánh, gồm kết quả sau retry với chạy liên tục và kết quả ngay trước với ngay sau retry. Như vậy retry không thể bù cho một lần commit trước đó đã bị bỏ sót mà vẫn được báo qua. Receipt dùng cùng `op_id` để kiểm tra chống lặp tác động. Bộ đếm `executed_steps` cộng hai bước tác động cho hai lần retry.

MR5 kiểm tra đảo thứ tự khóa JSON của các thành phần trạng thái và các từ điển con. Guard hiện tại yêu cầu ít nhất hai thành phần đang bật. Sau Restore từ snapshot đã đổi thứ tự khóa, workflow phải cho kết quả nghiệp vụ tương đương chạy liên tục. Đây là yêu cầu về giải tuần tự hóa dữ liệu độc lập thứ tự khóa.

### 5.4. Tầng Schema & Điều phối Thực nghiệm (`exp/`)

#### File 11: `exp/schema.py` (271 dòng)

Liên kết nguồn: [`../exp/schema.py`](../../exp/schema.py)

[Nguồn hiện hành exp/schema.py L1–L271](../../exp/schema.py#L1-L271)


```python
   1: """Shared 17-column runs.csv schema, config validator, and Day-1 experiment CLI."""
   2:
   3: from __future__ import annotations
   4:
   5: import argparse
   6: import csv
   7: from dataclasses import dataclass
   8: import hashlib
   9: import json
  10: from pathlib import Path
  11: from typing import Any, Iterable
  12:
  13: import yaml
  14:
  15: from gen.cuts import validate_cuts_against_config
  16:
  17: RUNS_CSV_COLUMNS: tuple[str, ...] = (
  18:     "exp",
  19:     "workflow",
  20:     "mutant_id",
  21:     "config",
  22:     "strategy",
  23:     "seed",
  24:     "schedule_id",
  25:     "cut_k",
  26:     "cut_class",
  27:     "n_interrupts",
  28:     "killed",
  29:     "mr_violated",
  30:     "diff_fields",
  31:     "runs_to_kill",
  32:     "time_ms",
  33:     "norm_level",
  34:     "noise_level",
  35: )
  36:
  37:
  38: @dataclass(frozen=True)
  39: class RunRecord:
  40:     """Single execution row matching the 17-column ``data/runs.csv`` specification."""
  41:
  42:     exp: str
  43:     workflow: str
  44:     mutant_id: str
  45:     config: str
  46:     strategy: str
  47:     seed: int
  48:     schedule_id: str
  49:     cut_k: str
  50:     cut_class: str
  51:     n_interrupts: int
  52:     killed: int
  53:     mr_violated: str
  54:     diff_fields: str
  55:     runs_to_kill: int
  56:     time_ms: float
  57:     norm_level: str
  58:     noise_level: str
  59:
  60:     def to_row(self) -> list[str]:
  61:         """Validate invariants and serialize fields in exact column order."""
  62:         if self.killed not in (0, 1):
  63:             raise ValueError(f"killed must be 0 or 1, got {self.killed!r}")
  64:         if self.n_interrupts < 0:
  65:             raise ValueError(f"n_interrupts must be >= 0, got {self.n_interrupts!r}")
  66:         return [
  67:             self.exp,
  68:             self.workflow,
  69:             self.mutant_id,
  70:             self.config,
  71:             self.strategy,
  72:             str(self.seed),
  73:             self.schedule_id,
  74:             self.cut_k,
  75:             self.cut_class,
  76:             str(self.n_interrupts),
  77:             str(self.killed),
  78:             self.mr_violated,
  79:             self.diff_fields,
  80:             str(self.runs_to_kill),
  81:             f"{self.time_ms:.3f}",
  82:             self.norm_level,
  83:             self.noise_level,
  84:         ]
  85:
  86:
  87: def init_runs_csv(path: Path, overwrite: bool = False) -> None:
  88:     """Create ``runs.csv`` with the canonical 17-column header."""
  89:     if path.exists() and not overwrite:
  90:         validate_runs_csv_header(path)
  91:         return
  92:     path.parent.mkdir(parents=True, exist_ok=True)
  93:     with path.open("w", newline="", encoding="utf-8") as handle:
  94:         writer = csv.writer(handle)
  95:         writer.writerow(RUNS_CSV_COLUMNS)
  96:
  97:
  98: def validate_runs_csv_header(path: Path) -> None:
  99:     """Raise ``ValueError`` or ``FileNotFoundError`` if CSV header mismatches schema."""
 100:     if not path.exists():
 101:         raise FileNotFoundError(f"runs.csv not found at: {path}")
 102:     with path.open("r", newline="", encoding="utf-8") as handle:
 103:         reader = csv.reader(handle)
 104:         try:
 105:             header = next(reader)
 106:         except StopIteration as exc:
 107:             raise ValueError(f"runs.csv is empty: {path}") from exc
 108:     if tuple(header) != RUNS_CSV_COLUMNS:
 109:         raise ValueError(
 110:             f"Invalid runs.csv header in {path}.\n"
 111:             f"Expected: {list(RUNS_CSV_COLUMNS)}\n"
 112:             f"Actual:   {header}"
 113:         )
 114:
 115:
 116: def append_records(path: Path, records: Iterable[RunRecord]) -> None:
 117:     """Validate header and append serialized ``RunRecord`` rows to ``path``."""
 118:     validate_runs_csv_header(path)
 119:     with path.open("a", newline="", encoding="utf-8") as handle:
 120:         writer = csv.writer(handle)
 121:         for record in records:
 122:             writer.writerow(record.to_row())
 123:
 124:
 125: _EXP_ORDER: dict[str, int] = {"E1": 1, "E2": 2, "E3": 3, "E4": 4}
 126:
 127:
 128: def rewrite_runs_csv_for_exp(path: Path, exp_name: str, exp_records: Iterable[RunRecord]) -> None:
 129:     """Idempotently replace all ``exp == exp_name`` rows in ``path`` while keeping canonical E1..E4 order."""
 130:     init_runs_csv(path, overwrite=False)
 131:     validate_runs_csv_header(path)
 132:
 133:     preserved_rows: list[list[str]] = []
 134:     with path.open("r", newline="", encoding="utf-8") as handle:
 135:         reader = csv.reader(handle)
 136:         header = next(reader)
 137:         if tuple(header) != RUNS_CSV_COLUMNS:
 138:             raise ValueError(f"Unexpected header in {path}: {header}")
 139:         for row in reader:
 140:             if row and row[0] != exp_name:
 141:                 preserved_rows.append(row)
 142:
 143:     new_rows = [rec.to_row() for rec in exp_records]
 144:     all_rows = preserved_rows + new_rows
 145:     all_rows.sort(key=lambda r: _EXP_ORDER.get(r[0], 99))
 146:
 147:     with path.open("w", newline="", encoding="utf-8") as handle:
 148:         writer = csv.writer(handle)
 149:         writer.writerow(RUNS_CSV_COLUMNS)
 150:         writer.writerows(all_rows)
 151:
 152:     validate_runs_csv_header(path)
 153:
 154:
 155: def validate_config(path: Path) -> dict[str, Any]:
 156:     """Validate draft experiment YAML configuration and workflow cut definitions."""
 157:     if not path.exists():
 158:         raise FileNotFoundError(f"Config file not found: {path}")
 159:     with path.open("r", encoding="utf-8") as handle:
 160:         cfg = yaml.safe_load(handle)
 161:     if not isinstance(cfg, dict):
 162:         raise ValueError(f"Invalid YAML structure in {path}")
 163:
 164:     required_keys = ("base_seed", "workflows", "normalization_levels", "noise_levels")
 165:     missing = [key for key in required_keys if key not in cfg]
 166:     if missing:
 167:         raise ValueError(f"Config {path} missing required keys: {missing}")
 168:
 169:     if not isinstance(cfg["base_seed"], int):
 170:         raise ValueError(f"base_seed must be an integer, got {cfg['base_seed']!r}")
 171:
 172:     workflows = cfg["workflows"]
 173:     if not isinstance(workflows, dict) or "A" not in workflows or "B" not in workflows:
 174:         raise ValueError(f"Config {path} must define workflows 'A' and 'B'")
 175:
 176:     validate_cuts_against_config(cfg)
 177:     return cfg
 178:
 179:
 180: def compute_freeze_hash(cfg: dict[str, Any]) -> str:
 181:     """Compute canonical SHA-256 hex digest of freeze configuration excluding ``freeze_hash``."""
 182:     payload = {k: v for k, v in cfg.items() if k != "freeze_hash"}
 183:     canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
 184:     return hashlib.sha256(canonical).hexdigest()
 185:
 186:
 187: def validate_freeze_config(path: Path) -> str:
 188:     """Validate frozen YAML integrity, SHA-256 ``freeze_hash``, and workflow cut definitions."""
 189:     if not path.exists():
 190:         raise FileNotFoundError(f"Freeze config not found: {path}")
 191:     with path.open("r", encoding="utf-8") as handle:
 192:         cfg = yaml.safe_load(handle)
 193:     if not isinstance(cfg, dict):
 194:         raise ValueError(f"Invalid YAML structure in {path}")
 195:     if cfg.get("frozen") is not True:
 196:         raise ValueError(f"Config {path} is not frozen (expected frozen: true)")
 197:
 198:     recorded = cfg.get("freeze_hash")
 199:     if not isinstance(recorded, str) or len(recorded) != 64:
 200:         raise ValueError(f"Config {path} missing valid 64-char SHA-256 freeze_hash: {recorded!r}")
 201:     expected = compute_freeze_hash(cfg)
 202:     if recorded != expected:
 203:         raise ValueError(
 204:             f"Freeze hash mismatch in {path}: recorded={recorded}, computed={expected}"
 205:         )
 206:
 207:     validate_cuts_against_config(cfg)
 208:     return expected
 209:
 210:
 211: def run_scaffold_cli(exp_name: str, description: str) -> None:
 212:     """Shared Day-1 CLI stub for ``exp/e1.py``..``exp/e4.py``."""
 213:     parser = argparse.ArgumentParser(description=f"{exp_name}: {description}")
 214:     parser.add_argument(
 215:         "--config",
 216:         type=Path,
 217:         default=Path("configs/default.yaml"),
 218:         help="Path to experiment YAML configuration.",
 219:     )
 220:     parser.add_argument(
 221:         "--out",
 222:         type=Path,
 223:         default=Path("data/runs.csv"),
 224:         help="Path to output runs.csv file.",
 225:     )
 226:     args = parser.parse_args()
 227:     validate_config(args.config)
 228:     validate_runs_csv_header(args.out)
 229:     print(
 230:         f"[{exp_name}] Scaffold ready ({description}). "
 231:         f"Config={args.config}, Output={args.out} (17-column header valid)."
 232:     )
 233:
 234:
 235: def main() -> None:
 236:     parser = argparse.ArgumentParser(
 237:         description="Initialize or validate data/runs.csv schema and configuration."
 238:     )
 239:     group = parser.add_mutually_exclusive_group(required=False)
 240:     group.add_argument("--init", type=Path, help="Create runs.csv header if missing.")
 241:     group.add_argument("--check", type=Path, help="Validate existing runs.csv header.")
 242:     parser.add_argument("--check-config", type=Path, help="Validate YAML config structure.")
 243:     parser.add_argument("--check-freeze", type=Path, help="Validate frozen YAML config and freeze_hash.")
 244:     parser.add_argument(
 245:         "--overwrite",
 246:         action="store_true",
 247:         help="Overwrite existing file when used with --init.",
 248:     )
 249:     args = parser.parse_args()
 250:
 251:     if args.init is None and args.check is None and args.check_config is None and args.check_freeze is None:
 252:         parser.error("one of --init, --check, --check-config, or --check-freeze is required")
 253:
 254:     if args.init is not None:
 255:         init_runs_csv(args.init, overwrite=args.overwrite)
 256:         print(f"[schema] Initialized {args.init} with {len(RUNS_CSV_COLUMNS)} columns.")
 257:     elif args.check is not None:
 258:         validate_runs_csv_header(args.check)
 259:         print(f"[schema] Validated {args.check}: {len(RUNS_CSV_COLUMNS)} columns OK.")
 260:
 261:     if args.check_config is not None:
 262:         validate_config(args.check_config)
 263:         print(f"[schema] Validated config {args.check_config}: OK.")
 264:
 265:     if args.check_freeze is not None:
 266:         digest = validate_freeze_config(args.check_freeze)
 267:         print(f"[schema] Validated freeze config {args.check_freeze}: sha256={digest[:16]}... OK.")
 268:
 269:
 270: if __name__ == "__main__":
 271:     main()
```

Schema runs.csv giữ 17 cột. Các phép chạy lại ghi thay thế theo exp, bảo toàn dòng của thực nghiệm khác. Toàn bộ file hiện có 13.996 dòng dữ liệu, chưa tính header. Hash cấu hình hiện là 460ca27545f631aa26823a0edf7d947b5094dd196316839e0336cd19f3e2d6b9. Kiểm tra hash xác nhận nội dung cấu hình, không tự chứng minh thiết kế thực nghiệm là công bằng.

#### File 12: `exp/e1.py` (716 dòng)

Liên kết nguồn: [`../exp/e1.py`](../../exp/e1.py)

##### Phần 12A — Hằng số, Đặc tả 4 Phản ví dụ, Hàm phụ trợ & Bước 1–3 trong `run_e1` 

[Nguồn hiện hành exp/e1.py L1–L401](../../exp/e1.py#L1-L401)


```python
   1: """Experiment E1 (RQ1): Boundary-state sufficiency, idempotence, orthogonal MR1/MR3/MR4/MR5
   2: ablation (-I/-D/-P/-R), structural vs. buffered snapshot size ratios, and minimal counterexamples.
   3: """
   4:
   5: from __future__ import annotations
   6:
   7: import argparse
   8: from collections import defaultdict
   9: import csv
  10: from dataclasses import dataclass
  11: from pathlib import Path
  12: import time
  13: from typing import Any
  14:
  15: import yaml
  16:
  17: from exp.schema import (
  18:     RUNS_CSV_COLUMNS,
  19:     RunRecord,
  20:     init_runs_csv,
  21:     validate_runs_csv_header,
  22: )
  23: from gen.cuts import get_valid_cuts, validate_cuts_against_config
  24: from gen.inputs import generate_inputs
  25: from mr.relations import (
  26:     CheckResult,
  27:     check_idempotence,
  28:     check_mr1,
  29:     check_mr3,
  30:     check_mr4,
  31:     check_mr5,
  32: )
  33: from sut.base import CONFIG_TO_FLAGS, FAULT_CLASS_BY_CONFIG
  34:
  35: WORKFLOWS: tuple[str, ...] = ("A", "B")
  36: STEP1_AND_3_CONFIGS: tuple[str, ...] = ("full", "-I", "-D", "-P", "-R")
  37:
  38: E1_TABLE_COLUMNS: tuple[str, ...] = (
  39:     "workflow",
  40:     "config",
  41:     "n_cuts",
  42:     "mr1_violations",
  43:     "mr3_violations",
  44:     "mr4_violations",
  45:     "mr5_violations",
  46:     "total_suite_violations",
  47:     "suite_violation_rate",
  48:     "expected_fault_class",
  49:     "observed_fault_class",
  50:     "diff_fields_observed",
  51:     "mean_bk_bytes",
  52:     "mean_structural_bytes",
  53:     "mean_structural_ratio",
  54:     "mean_save_all_bytes",
  55:     "mean_buffered_ratio",
  56:     "note",
  57: )
  58:
  59: E1_BY_CUT_COLUMNS: tuple[str, ...] = (
  60:     "workflow",
  61:     "cut_class",
  62:     "n_cuts",
  63:     "mean_bk_bytes",
  64:     "mean_structural_bytes",
  65:     "mean_structural_ratio",
  66:     "mean_save_all_bytes",
  67:     "mean_buffered_ratio",
  68: )
  69:
  70: E1_CEX_COLUMNS: tuple[str, ...] = (
  71:     "property",
  72:     "workflow",
  73:     "input_idx",
  74:     "cut_k",
  75:     "cut_class",
  76:     "ablation",
  77:     "target_mr",
  78:     "full_violated",
  79:     "ablated_violated",
  80:     "diff_fields",
  81:     "explanation",
  82: )
  83:
  84:
  85: @dataclass(frozen=True)
  86: class CounterexampleSpec:
  87:     """Minimal counterexample definition for a core sufficiency property."""
  88:
  89:     prop_by_workflow: dict[str, str]
  90:     ablation: str
  91:     target_mr: str
  92:     explanation_by_workflow: dict[str, str]
  93:
  94:
  95: _COUNTEREXAMPLE_SPECS: tuple[CounterexampleSpec, ...] = (
  96:     CounterexampleSpec(
  97:         prop_by_workflow={"A": "Identity", "B": "Identity"},
  98:         ablation="-I",
  99:         target_mr="MR3",
 100:         explanation_by_workflow={
 101:             "A": "Omitting (I) omits ownership check on restore, allowing another user/device to resume the session.",
 102:             "B": "Omitting (I) omits ownership check on restore, allowing another user/device to hijack the order session.",
 103:         },
 104:     ),
 105:     CounterexampleSpec(
 106:         prop_by_workflow={"A": "Data Dependence", "B": "Connectivity"},
 107:         ablation="-D",
 108:         target_mr="MR1",
 109:         explanation_by_workflow={
 110:             "A": "Omitting (D) drops personal fields and attachment file_hash across cut k=3, breaking final record data integrity.",
 111:             "B": "Omitting (D) drops customer_id, warehouse_id, and order line items across cut k=2, breaking order-to-ledger connectivity.",
 112:         },
 113:     ),
 114:     CounterexampleSpec(
 115:         prop_by_workflow={"A": "Control Dependency", "B": "Step Dependency"},
 116:         ablation="-P",
 117:         target_mr="MR1",
 118:         explanation_by_workflow={
 119:             "A": "Omitting (P) resets current_step and branch flag has_dependents at cut k=1, causing wrong step/branch continuation.",
 120:             "B": "Omitting (P) resets current_step pointer at cut k=1, failing to reach order confirmation step 4.",
 121:         },
 122:     ),
 123:     CounterexampleSpec(
 124:         prop_by_workflow={"A": "Multiplicity", "B": "Multiplicity"},
 125:         ablation="-R",
 126:         target_mr="MR4",
 127:         explanation_by_workflow={
 128:             "A": "Omitting (R) drops op_id and committed receipt at post-commit cut k=5, causing duplicate submission on replay.",
 129:             "B": "Omitting (R) drops op_id and committed receipt at post-commit cut k=3, causing duplicate SQLite ledger debit on replay.",
 130:         },
 131:     ),
 132: )
 133:
 134:
 135: def _load_config(config_path: Path) -> dict[str, Any]:
 136:     if not config_path.exists():
 137:         raise FileNotFoundError(f"Config file not found: {config_path}")
 138:     with config_path.open("r", encoding="utf-8") as handle:
 139:         data = yaml.safe_load(handle)
 140:     if not isinstance(data, dict):
 141:         raise ValueError(f"Invalid YAML structure in {config_path}")
 142:     return data
 143:
 144:
 145: def _infer_observed_fault_class(
 146:     config: str,
 147:     diff_fields: set[str],
 148:     mr1_viol: int,
 149:     mr3_viol: int,
 150:     mr4_viol: int,
 151:     mr5_viol: int = 0,
 152: ) -> str:
 153:     total = mr1_viol + mr3_viol + mr4_viol + mr5_viol
 154:     if total == 0:
 155:         return "none"
 156:     if config == "-I" and ("cross_user_restore_allowed" in diff_fields or "owner" in diff_fields):
 157:         return "identity_loss"
 158:     if config == "-R" and mr4_viol > 0:
 159:         return "duplicate_effect"
 160:     if config == "-P" and any(f in diff_fields for f in ("current_step", "unordered_tags", "confirmed", "final_record", "final_order")):
 161:         return "step_error"
 162:     if config == "-D" and (
 163:         any(f.startswith("personal_info") for f in diff_fields)
 164:         or any(
 165:             f in diff_fields
 166:             for f in (
 167:                 "dependents",
 168:                 "file_hash",
 169:                 "attachment_name",
 170:                 "customer_id",
 171:                 "warehouse_id",
 172:                 "items",
 173:                 "total_amount",
 174:             )
 175:         )
 176:     ):
 177:         return "data_loss"
 178:     return FAULT_CLASS_BY_CONFIG.get(config, "unknown")
 179:
 180:
 181: def _select_counterexample_case(
 182:     workflow_id: str,
 183:     inputs: list[dict[str, Any]],
 184:     prop_label: str,
 185: ) -> tuple[int, dict[str, Any], int, str]:
 186:     """Pick the minimal valid (input_idx, input_data, cut_k, cut_class) for ``prop_label``."""
 187:     if workflow_id == "A":
 188:         if prop_label == "Control Dependency":
 189:             for idx, inp in enumerate(inputs):
 190:                 if inp.get("has_dependents", False):
 191:                     cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}
 192:                     return idx, inp, 1, cuts[1]
 193:         idx, inp = 0, inputs[0]
 194:         cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}
 195:         target_k = {"Identity": 1, "Data Dependence": 3, "Multiplicity": 5}[prop_label]
 196:         return idx, inp, target_k, cuts[target_k]
 197:
 198:     if workflow_id == "B":
 199:         idx, inp = 0, inputs[0]
 200:         cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("B", inp)}
 201:         target_k = {"Identity": 1, "Step Dependency": 1, "Connectivity": 2, "Multiplicity": 3}[prop_label]
 202:         return idx, inp, target_k, cuts[target_k]
 203:
 204:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
 205:
 206:
 207: def _run_mr_for_counterexample(
 208:     target_mr: str,
 209:     workflow_id: str,
 210:     input_data: dict[str, Any],
 211:     cut_k: int,
 212:     flags: tuple[bool, bool, bool, bool],
 213:     norm_level: str,
 214:     clock_seed: int,
 215: ) -> CheckResult:
 216:     if target_mr == "MR1":
 217:         return check_mr1(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
 218:     if target_mr == "MR3":
 219:         return check_mr3(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
 220:     if target_mr == "MR4":
 221:         return check_mr4(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
 222:     raise ValueError(f"Unsupported counterexample target MR: {target_mr!r}")
 223:
 224:
 225: def _rewrite_runs_csv_for_e1(out_path: Path, e1_records: list[RunRecord]) -> None:
 226:     """Idempotently replace all ``exp == 'E1'`` rows in ``out_path`` while preserving other experiments."""
 227:     init_runs_csv(out_path, overwrite=False)
 228:     validate_runs_csv_header(out_path)
 229:
 230:     preserved_rows: list[list[str]] = []
 231:     with out_path.open("r", newline="", encoding="utf-8") as handle:
 232:         reader = csv.reader(handle)
 233:         header = next(reader)
 234:         if tuple(header) != RUNS_CSV_COLUMNS:
 235:             raise ValueError(f"Unexpected header in {out_path}: {header}")
 236:         for row in reader:
 237:             if row and row[0] != "E1":
 238:                 preserved_rows.append(row)
 239:
 240:     with out_path.open("w", newline="", encoding="utf-8") as handle:
 241:         writer = csv.writer(handle)
 242:         writer.writerow(RUNS_CSV_COLUMNS)
 243:         writer.writerows(preserved_rows)
 244:         for rec in e1_records:
 245:             writer.writerow(rec.to_row())
 246:
 247:     validate_runs_csv_header(out_path)
 248:
 249:
 250: def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
 251:     path.parent.mkdir(parents=True, exist_ok=True)
 252:     with path.open("w", newline="", encoding="utf-8") as handle:
 253:         writer = csv.writer(handle)
 254:         writer.writerow(columns)
 255:         writer.writerows(rows)
 256:
 257:
 258: def run_e1(
 259:     config_path: Path,
 260:     runs_out_path: Path,
 261:     tables_dir: Path,
 262: ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], int]:
 263:     """Execute the complete 5-step E1 benchmark and write outputs."""
 264:     cfg = _load_config(config_path)
 265:     validate_cuts_against_config(cfg)
 266:     base_seed = int(cfg["base_seed"])
 267:     n_inputs = int(cfg["e1_random_inputs_per_workflow"])
 268:     norm_level = str(cfg.get("default_norm_level", "N3"))
 269:     noise_level = str(cfg.get("default_noise_level", "Z0"))
 270:
 271:     e1_records: list[RunRecord] = []
 272:     summary_rows: list[dict[str, Any]] = []
 273:     by_cut_rows: list[dict[str, Any]] = []
 274:     cex_rows: list[dict[str, Any]] = []
 275:
 276:     for wf_idx, workflow_id in enumerate(WORKFLOWS):
 277:         wf_seed = base_seed + wf_idx * 100
 278:         inputs = generate_inputs(workflow_id, n_inputs, seed=wf_seed)
 279:         cut_class_stats: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
 280:
 281:         # Steps 1, 3, and 4: full + ablations (-I, -D, -P, -R) across orthogonal MR1, MR3, MR4, MR5
 282:         for cfg_name in STEP1_AND_3_CONFIGS:
 283:             flags = CONFIG_TO_FLAGS[cfg_name]
 284:             n_cuts = 0
 285:             mr1_viol = 0
 286:             mr3_viol = 0
 287:             mr4_viol = 0
 288:             mr5_viol = 0
 289:             suite_viol = 0
 290:
 291:             bk_sizes: list[int] = []
 292:             struct_sizes: list[int] = []
 293:             save_all_sizes: list[int] = []
 294:             struct_ratios: list[float] = []
 295:             buffered_ratios: list[float] = []
 296:             diff_fields_set: set[str] = set()
 297:
 298:             for inp_idx, inp in enumerate(inputs):
 299:                 cuts = get_valid_cuts(workflow_id, inp)
 300:                 for cp in cuts:
 301:                     clock_seed = wf_seed + inp_idx * 10 + cp.cut_k
 302:                     n_cuts += 1
 303:
 304:                     cut_any_viol = 0
 305:                     for mr_name, checker in (
 306:                         ("MR1", check_mr1),
 307:                         ("MR3", check_mr3),
 308:                         ("MR4", check_mr4),
 309:                         ("MR5", check_mr5),
 310:                     ):
 311:                         t0 = time.perf_counter()
 312:                         res = checker(
 313:                             workflow_id=workflow_id,
 314:                             input_data=inp,
 315:                             cut_k=cp.cut_k,
 316:                             flags=flags,
 317:                             norm_level=norm_level,
 318:                             clock_seed=clock_seed,
 319:                         )
 320:                         elapsed_ms = (time.perf_counter() - t0) * 1000.0
 321:
 322:                         if mr_name == "MR1":
 323:                             mr1_viol += res.killed
 324:                             bk_sizes.append(res.bk_bytes)
 325:                             struct_sizes.append(res.structural_bytes)
 326:                             save_all_sizes.append(res.save_all_bytes)
 327:                             struct_ratios.append(res.bk_bytes / res.structural_bytes)
 328:                             buffered_ratios.append(res.bk_bytes / res.save_all_bytes)
 329:                             if cfg_name == "full":
 330:                                 cut_class_stats[cp.cut_class].append(
 331:                                     (res.bk_bytes, res.structural_bytes, res.save_all_bytes)
 332:                                 )
 333:                         elif mr_name == "MR3":
 334:                             mr3_viol += res.killed
 335:                         elif mr_name == "MR4":
 336:                             mr4_viol += res.killed
 337:                         elif mr_name == "MR5":
 338:                             mr5_viol += res.killed
 339:
 340:                         cut_any_viol = max(cut_any_viol, res.killed)
 341:                         diff_fields_set.update(res.diff_fields)
 342:
 343:                         e1_records.append(
 344:                             RunRecord(
 345:                                 exp="E1",
 346:                                 workflow=workflow_id,
 347:                                 mutant_id="",
 348:                                 config=cfg_name,
 349:                                 strategy="exhaustive",
 350:                                 seed=wf_seed,
 351:                                 schedule_id=f"e1_{workflow_id}_{cfg_name}_{mr_name.lower()}_in{inp_idx}_k{cp.cut_k}",
 352:                                 cut_k=str(cp.cut_k),
 353:                                 cut_class=cp.cut_class,
 354:                                 n_interrupts=1,
 355:                                 killed=res.killed,
 356:                                 mr_violated=res.mr_violated,
 357:                                 diff_fields=";".join(res.diff_fields),
 358:                                 runs_to_kill=1 if res.killed else 0,
 359:                                 time_ms=elapsed_ms,
 360:                                 norm_level=norm_level,
 361:                                 noise_level=noise_level,
 362:                             )
 363:                         )
 364:                     suite_viol += cut_any_viol
 365:
 366:             mean_bk = round(sum(bk_sizes) / len(bk_sizes), 2)
 367:             mean_struct = round(sum(struct_sizes) / len(struct_sizes), 2)
 368:             mean_all = round(sum(save_all_sizes) / len(save_all_sizes), 2)
 369:             mean_struct_ratio = round(sum(struct_ratios) / len(struct_ratios), 4)
 370:             mean_buf_ratio = round(sum(buffered_ratios) / len(buffered_ratios), 4)
 371:             expected_fc = FAULT_CLASS_BY_CONFIG[cfg_name]
 372:             observed_fc = _infer_observed_fault_class(
 373:                 cfg_name, diff_fields_set, mr1_viol, mr3_viol, mr4_viol, mr5_viol
 374:             )
 375:             note = (
 376:                 "Baseline sufficient boundary B_full (0 violations on MR1, MR3, MR4, MR5)"
 377:                 if cfg_name == "full"
 378:                 else f"Ablating {cfg_name.lstrip('-')} triggers {observed_fc}"
 379:             )
 380:             summary_rows.append(
 381:                 {
 382:                     "workflow": workflow_id,
 383:                     "config": cfg_name,
 384:                     "n_cuts": n_cuts,
 385:                     "mr1_violations": mr1_viol,
 386:                     "mr3_violations": mr3_viol,
 387:                     "mr4_violations": mr4_viol,
 388:                     "mr5_violations": mr5_viol,
 389:                     "total_suite_violations": suite_viol,
 390:                     "suite_violation_rate": round(suite_viol / n_cuts, 4),
 391:                     "expected_fault_class": expected_fc,
 392:                     "observed_fault_class": observed_fc,
 393:                     "diff_fields_observed": ";".join(sorted(diff_fields_set)),
 394:                     "mean_bk_bytes": mean_bk,
 395:                     "mean_structural_bytes": mean_struct,
 396:                     "mean_structural_ratio": mean_struct_ratio,
 397:                     "mean_save_all_bytes": mean_all,
 398:                     "mean_buffered_ratio": mean_buf_ratio,
 399:                     "note": note,
 400:                 }
 401:             )
```
**Giải thích**

- : Khai báo `WORKFLOWS = ("A", "B")`, 5 cấu hình `STEP1_AND_3_CONFIGS`, và danh sách cột cho 3 bảng CSV (`e1.csv`, `e1_snapshot_by_cut.csv`, `e1_counterexamples.csv`).
- ** (`CounterexampleSpec`, `_COUNTEREXAMPLE_SPECS`)**: Mô tả 4 thuộc tính cốt lõi (Identity, Data Dependence/Connectivity, Control/Step Dependency, Multiplicity), khối bị tắt tương ứng (`-I/-D/-P/-R`), MR chịu trách nhiệm bắt (`MR3/MR1/MR1/MR4`), và lời giải thích xuất ra bảng phản ví dụ.
- ** (`_load_config`)**: Đọc YAML cấu hình và kiểm tra là `dict`.
- ** (`_infer_observed_fault_class`)**: Dựa trên tập `diff_fields` quan sát được và số vi phạm từng MR để tự động phân loại lớp lỗi thực tế (`none`, `identity_loss`, `duplicate_effect`, `step_error`, `data_loss`).
- ** (`_select_counterexample_case`)**: Chọn đúng cặp `(input_idx, cut_k)` nhỏ nhất minh họa rõ nhất cho từng phản ví dụ — riêng `Control Dependency` của Workflow A quét tìm input đầu tiên có `has_dependents=True` (tức `input_idx=2`) tại `cut_k=1`.
- : `_run_mr_for_counterexample` điều phối gọi `check_mr1/3/4`; `_rewrite_runs_csv_for_e1` ghi lũy đẳng phần `E1` của `data/runs.csv` mà không mất `E2–E4`; `_write_csv` ghi bảng kết quả.
- ** (`run_e1` — Bước 1 & 3)**:
  - : Đọc config, kiểm tra điểm cắt khớp config, sinh 5 input cho Workflow A (`seed=20261207`) và 5 input cho Workflow B (`seed=20261307`).
  - : Duyệt `5 cấu hình × 5 input × điểm cắt hợp lệ × 4 MR (MR1, MR3, MR4, MR5)` = $5 \times (23 + 15) \times 4 = \mathbf{760}$ `RunRecord` (với `mutant_id=""`, `strategy="exhaustive"`). Lấy 3 kích thước byte từ lượt `MR1` và tính tỉ số từng điểm cắt (`res.bk_bytes / res.structural_bytes`, `res.bk_bytes / res.save_all_bytes`).
  - : Tính trung bình byte và **trung bình cộng của tỉ số từng điểm cắt** ($\frac{1}{N}\sum |B_k|/|\text{save-all}_k|$), tổng hợp thành 1 dòng trong `summary_rows`.

##### Phần 12B — Bước 4, Bước 2 (Lũy đẳng), Bước 5 (Phản ví dụ), `_assert_e1_acceptance`, `_print_summary` & `main` 

[Nguồn hiện hành exp/e1.py L402–L716](../../exp/e1.py#L402-L716)


```python
 402:
 403:         # Per-cut-class breakdown for B_full (Step 4 transparency)
 404:         ordered_classes = ("start", "middle", "pre-effect", "post-commit")
 405:         for cut_cls in ordered_classes:
 406:             entries = cut_class_stats.get(cut_cls, [])
 407:             if not entries:
 408:                 continue
 409:             bks = [e[0] for e in entries]
 410:             structs = [e[1] for e in entries]
 411:             alls = [e[2] for e in entries]
 412:             by_cut_rows.append(
 413:                 {
 414:                     "workflow": workflow_id,
 415:                     "cut_class": cut_cls,
 416:                     "n_cuts": len(entries),
 417:                     "mean_bk_bytes": round(sum(bks) / len(bks), 2),
 418:                     "mean_structural_bytes": round(sum(structs) / len(structs), 2),
 419:                     "mean_structural_ratio": round(sum(b / s for b, s in zip(bks, structs)) / len(entries), 4),
 420:                     "mean_save_all_bytes": round(sum(alls) / len(alls), 2),
 421:                     "mean_buffered_ratio": round(sum(b / a for b, a in zip(bks, alls)) / len(entries), 4),
 422:                 }
 423:             )
 424:
 425:         # Step 2: Idempotence lemma (Restore o Save repeated twice)
 426:         idem_cuts = 0
 427:         idem_viol = 0
 428:         idem_bk_sizes: list[int] = []
 429:         idem_struct_sizes: list[int] = []
 430:         idem_all_sizes: list[int] = []
 431:         idem_struct_ratios: list[float] = []
 432:         idem_buf_ratios: list[float] = []
 433:         idem_diffs: set[str] = set()
 434:         for inp_idx, inp in enumerate(inputs):
 435:             for cp in get_valid_cuts(workflow_id, inp):
 436:                 clock_seed = wf_seed + inp_idx * 10 + cp.cut_k
 437:                 t0 = time.perf_counter()
 438:                 res = check_idempotence(
 439:                     workflow_id=workflow_id,
 440:                     input_data=inp,
 441:                     cut_k=cp.cut_k,
 442:                     norm_level=norm_level,
 443:                     clock_seed=clock_seed,
 444:                 )
 445:                 elapsed_ms = (time.perf_counter() - t0) * 1000.0
 446:
 447:                 idem_cuts += 1
 448:                 idem_viol += res.killed
 449:                 idem_bk_sizes.append(res.bk_bytes)
 450:                 idem_struct_sizes.append(res.structural_bytes)
 451:                 idem_all_sizes.append(res.save_all_bytes)
 452:                 idem_struct_ratios.append(res.bk_bytes / res.structural_bytes)
 453:                 idem_buf_ratios.append(res.bk_bytes / res.save_all_bytes)
 454:                 idem_diffs.update(res.diff_fields)
 455:
 456:                 e1_records.append(
 457:                     RunRecord(
 458:                         exp="E1",
 459:                         workflow=workflow_id,
 460:                         mutant_id="",
 461:                         config="idempotence",
 462:                         strategy="exhaustive",
 463:                         seed=wf_seed,
 464:                         schedule_id=f"e1_{workflow_id}_idempotence_in{inp_idx}_k{cp.cut_k}",
 465:                         cut_k=str(cp.cut_k),
 466:                         cut_class=cp.cut_class,
 467:                         n_interrupts=2,
 468:                         killed=res.killed,
 469:                         mr_violated=res.mr_violated,
 470:                         diff_fields=";".join(res.diff_fields),
 471:                         runs_to_kill=1 if res.killed else 0,
 472:                         time_ms=elapsed_ms,
 473:                         norm_level=norm_level,
 474:                         noise_level=noise_level,
 475:                     )
 476:                 )
 477:
 478:         summary_rows.append(
 479:             {
 480:                 "workflow": workflow_id,
 481:                 "config": "idempotence",
 482:                 "n_cuts": idem_cuts,
 483:                 "mr1_violations": idem_viol,
 484:                 "mr3_violations": 0,
 485:                 "mr4_violations": 0,
 486:                 "mr5_violations": 0,
 487:                 "total_suite_violations": idem_viol,
 488:                 "suite_violation_rate": round(idem_viol / idem_cuts, 4),
 489:                 "expected_fault_class": "none",
 490:                 "observed_fault_class": "none" if idem_viol == 0 else "idempotence_violation",
 491:                 "diff_fields_observed": ";".join(sorted(idem_diffs)),
 492:                 "mean_bk_bytes": round(sum(idem_bk_sizes) / len(idem_bk_sizes), 2),
 493:                 "mean_structural_bytes": round(sum(idem_struct_sizes) / len(idem_struct_sizes), 2),
 494:                 "mean_structural_ratio": round(sum(idem_struct_ratios) / len(idem_struct_ratios), 4),
 495:                 "mean_save_all_bytes": round(sum(idem_all_sizes) / len(idem_all_sizes), 2),
 496:                 "mean_buffered_ratio": round(sum(idem_buf_ratios) / len(idem_buf_ratios), 4),
 497:                 "note": "Restore o Save repeated twice preserves (I,D,P,R) and Obs (MR2 prerequisite)",
 498:             }
 499:         )
 500:
 501:         # Step 5: 4 Minimal Counterexamples per workflow
 502:         for spec in _COUNTEREXAMPLE_SPECS:
 503:             prop_label = spec.prop_by_workflow[workflow_id]
 504:             inp_idx, inp, cut_k, cut_class = _select_counterexample_case(workflow_id, inputs, prop_label)
 505:             clock_seed = wf_seed + inp_idx * 10 + cut_k
 506:
 507:             t0_full = time.perf_counter()
 508:             res_full = _run_mr_for_counterexample(
 509:                 spec.target_mr, workflow_id, inp, cut_k, CONFIG_TO_FLAGS["full"], norm_level, clock_seed
 510:             )
 511:             ms_full = (time.perf_counter() - t0_full) * 1000.0
 512:
 513:             t0_abl = time.perf_counter()
 514:             res_abl = _run_mr_for_counterexample(
 515:                 spec.target_mr, workflow_id, inp, cut_k, CONFIG_TO_FLAGS[spec.ablation], norm_level, clock_seed
 516:             )
 517:             ms_abl = (time.perf_counter() - t0_abl) * 1000.0
 518:
 519:             prop_slug = prop_label.lower().replace(" ", "_")
 520:             e1_records.append(
 521:                 RunRecord(
 522:                     exp="E1",
 523:                     workflow=workflow_id,
 524:                     mutant_id="",
 525:                     config=f"cex_{prop_slug}_full",
 526:                     strategy="exhaustive",
 527:                     seed=wf_seed,
 528:                     schedule_id=f"e1_{workflow_id}_cex_{prop_slug}_full_in{inp_idx}_k{cut_k}",
 529:                     cut_k=str(cut_k),
 530:                     cut_class=cut_class,
 531:                     n_interrupts=1,
 532:                     killed=res_full.killed,
 533:                     mr_violated=res_full.mr_violated,
 534:                     diff_fields=";".join(res_full.diff_fields),
 535:                     runs_to_kill=1 if res_full.killed else 0,
 536:                     time_ms=ms_full,
 537:                     norm_level=norm_level,
 538:                     noise_level=noise_level,
 539:                 )
 540:             )
 541:             e1_records.append(
 542:                 RunRecord(
 543:                     exp="E1",
 544:                     workflow=workflow_id,
 545:                     mutant_id="",
 546:                     config=f"cex_{prop_slug}_{spec.ablation}",
 547:                     strategy="exhaustive",
 548:                     seed=wf_seed,
 549:                     schedule_id=f"e1_{workflow_id}_cex_{prop_slug}_abl_in{inp_idx}_k{cut_k}",
 550:                     cut_k=str(cut_k),
 551:                     cut_class=cut_class,
 552:                     n_interrupts=1,
 553:                     killed=res_abl.killed,
 554:                     mr_violated=res_abl.mr_violated,
 555:                     diff_fields=";".join(res_abl.diff_fields),
 556:                     runs_to_kill=1 if res_abl.killed else 0,
 557:                     time_ms=ms_abl,
 558:                     norm_level=norm_level,
 559:                     noise_level=noise_level,
 560:                 )
 561:             )
 562:
 563:             cex_rows.append(
 564:                 {
 565:                     "property": prop_label,
 566:                     "workflow": workflow_id,
 567:                     "input_idx": inp_idx,
 568:                     "cut_k": cut_k,
 569:                     "cut_class": cut_class,
 570:                     "ablation": spec.ablation,
 571:                     "target_mr": spec.target_mr,
 572:                     "full_violated": res_full.killed,
 573:                     "ablated_violated": res_abl.killed,
 574:                     "diff_fields": ";".join(res_abl.diff_fields),
 575:                     "explanation": spec.explanation_by_workflow[workflow_id],
 576:                 }
 577:             )
 578:
 579:     _rewrite_runs_csv_for_e1(runs_out_path, e1_records)
 580:
 581:     _write_csv(
 582:         tables_dir / "e1.csv",
 583:         E1_TABLE_COLUMNS,
 584:         [[row[col] for col in E1_TABLE_COLUMNS] for row in summary_rows],
 585:     )
 586:     _write_csv(
 587:         tables_dir / "e1_snapshot_by_cut.csv",
 588:         E1_BY_CUT_COLUMNS,
 589:         [[row[col] for col in E1_BY_CUT_COLUMNS] for row in by_cut_rows],
 590:     )
 591:     _write_csv(
 592:         tables_dir / "e1_counterexamples.csv",
 593:         E1_CEX_COLUMNS,
 594:         [[row[col] for col in E1_CEX_COLUMNS] for row in cex_rows],
 595:     )
 596:
 597:     _assert_e1_acceptance(summary_rows, cex_rows)
 598:     return summary_rows, by_cut_rows, cex_rows, len(e1_records)
 599:
 600:
 601: def _assert_e1_acceptance(
 602:     summary_rows: list[dict[str, Any]],
 603:     cex_rows: list[dict[str, Any]],
 604: ) -> None:
 605:     """Enforce strict E1 completion and MR-orthogonality criteria."""
 606:     for wf in WORKFLOWS:
 607:         full_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "full")
 608:         idem_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "idempotence")
 609:         if full_row["total_suite_violations"] != 0:
 610:             raise AssertionError(f"E1 failed: B_full had violations on workflow {wf}: {full_row}")
 611:         if idem_row["total_suite_violations"] != 0:
 612:             raise AssertionError(f"E1 failed: idempotence had violations on workflow {wf}: {idem_row}")
 613:         if not (0.0 < full_row["mean_structural_ratio"] < 1.0):
 614:             raise AssertionError(f"Invalid structural ratio for {wf}: {full_row['mean_structural_ratio']}")
 615:         if not (0.0 < full_row["mean_buffered_ratio"] <= full_row["mean_structural_ratio"]):
 616:             raise AssertionError(f"Invalid buffered ratio for {wf}: {full_row['mean_buffered_ratio']}")
 617:
 618:         if full_row["mr5_violations"] != 0:
 619:             raise AssertionError(f"E1 failed: B_full had MR5 violations on workflow {wf}: {full_row}")
 620:
 621:         i_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-I")
 622:         d_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-D")
 623:         p_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-P")
 624:         r_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-R")
 625:
 626:         if i_row["mr1_violations"] != 0 or i_row["mr5_violations"] != 0 or i_row["mr3_violations"] != i_row["n_cuts"]:
 627:             raise AssertionError(f"E1 orthogonality failed for -I on {wf}: {i_row}")
 628:         if "cross_user_restore_allowed" not in i_row["diff_fields_observed"]:
 629:             raise AssertionError(f"E1 -I missing cross_user_restore_allowed on {wf}: {i_row}")
 630:
 631:         if d_row["mr1_violations"] <= 0:
 632:             raise AssertionError(f"E1 failed: -D produced 0 MR1 violations on {wf}")
 633:         if p_row["mr1_violations"] <= 0:
 634:             raise AssertionError(f"E1 failed: -P produced 0 MR1 violations on {wf}")
 635:
 636:         if r_row["mr1_violations"] != 0 or r_row["mr3_violations"] != 0 or r_row["mr5_violations"] != 0 or r_row["mr4_violations"] != 5:
 637:             raise AssertionError(f"E1 orthogonality failed for -R on {wf}: {r_row}")
 638:
 639:     for cex in cex_rows:
 640:         if cex["full_violated"] != 0 or cex["ablated_violated"] != 1:
 641:             raise AssertionError(
 642:                 f"E1 counterexample failed for {cex['property']} ({cex['workflow']}): "
 643:                 f"full={cex['full_violated']}, ablated={cex['ablated_violated']}"
 644:             )
 645:
 646:
 647: def _print_summary(
 648:     summary_rows: list[dict[str, Any]],
 649:     by_cut_rows: list[dict[str, Any]],
 650:     cex_rows: list[dict[str, Any]],
 651:     n_records: int,
 652:     runs_out_path: Path,
 653:     tables_dir: Path,
 654: ) -> None:
 655:     print(f"[E1] Completed {n_records} run records -> {runs_out_path}")
 656:     print(f"[E1] Summary table -> {tables_dir / 'e1.csv'}")
 657:     print("-" * 129)
 658:     print(
 659:         f"{'WF':<3} {'Config':<12} {'Cuts':>4} {'MR1':>4} {'MR3':>4} {'MR4':>4} {'MR5':>4} {'Suite':>6} "
 660:         f"{'Observed Class':<18} {'Bk(B)':>7} {'Struct(B)':>9} {'RatioS':>7} {'Buf(B)':>8} {'RatioB':>7}"
 661:     )
 662:     print("-" * 129)
 663:     for row in summary_rows:
 664:         print(
 665:             f"{row['workflow']:<3} {row['config']:<12} {row['n_cuts']:>4} "
 666:             f"{row['mr1_violations']:>4} {row['mr3_violations']:>4} {row['mr4_violations']:>4} "
 667:             f"{row['mr5_violations']:>4} "
 668:             f"{row['total_suite_violations']:>6} {row['observed_fault_class']:<18} "
 669:             f"{row['mean_bk_bytes']:>7.1f} {row['mean_structural_bytes']:>9.1f} {row['mean_structural_ratio']:>7.4f} "
 670:             f"{row['mean_save_all_bytes']:>8.1f} {row['mean_buffered_ratio']:>7.4f}"
 671:         )
 672:     print("-" * 129)
 673:     print(f"[E1] B_full Snapshot Ratios by Cut Class -> {tables_dir / 'e1_snapshot_by_cut.csv'}")
 674:     for r in by_cut_rows:
 675:         print(
 676:             f"  - WF={r['workflow']} class={r['cut_class']:<11} n={r['n_cuts']:>2} | "
 677:             f"Bk={r['mean_bk_bytes']:>6.1f}B | Struct={r['mean_structural_bytes']:>6.1f}B ({r['mean_structural_ratio']:.4f}) | "
 678:             f"Buf={r['mean_save_all_bytes']:>7.1f}B ({r['mean_buffered_ratio']:.4f})"
 679:         )
 680:     print(f"[E1] Minimal Counterexamples ({len(cex_rows)} checks) -> {tables_dir / 'e1_counterexamples.csv'}")
 681:     for cex in cex_rows:
 682:         print(
 683:             f"  - {cex['property']:<18} | WF={cex['workflow']} cut={cex['cut_k']} ({cex['cut_class']}) "
 684:             f"| {cex['ablation']} caught by {cex['target_mr']} "
 685:             f"[full={cex['full_violated']}, abl={cex['ablated_violated']}] diffs={cex['diff_fields']}"
 686:         )
 687:
 688:
 689: def main() -> None:
 690:     parser = argparse.ArgumentParser(description="Run Experiment E1 (RQ1: Boundary-state sufficiency).")
 691:     parser.add_argument(
 692:         "--config",
 693:         type=Path,
 694:         default=Path("configs/default.yaml"),
 695:         help="Path to experiment YAML configuration.",
 696:     )
 697:     parser.add_argument(
 698:         "--out",
 699:         type=Path,
 700:         default=Path("data/runs.csv"),
 701:         help="Path to output runs.csv file.",
 702:     )
 703:     parser.add_argument(
 704:         "--tables-dir",
 705:         type=Path,
 706:         default=Path("tables"),
 707:         help="Directory for E1 summary CSV tables.",
 708:     )
 709:     args = parser.parse_args()
 710:
 711:     summary_rows, by_cut_rows, cex_rows, n_records = run_e1(args.config, args.out, args.tables_dir)
 712:     _print_summary(summary_rows, by_cut_rows, cex_rows, n_records, args.out, args.tables_dir)
 713:
 714:
 715: if __name__ == "__main__":
 716:     main()
```
**Giải thích**

- ** (Bước 4 — Phân rã kích thước theo `cut_class`)**: Tổng hợp riêng dữ liệu `B_full` theo 4 lớp `start`, `middle`, `pre-effect`, `post-commit` vào `by_cut_rows` (Workflow A có 4 dòng, Workflow B có 3 dòng $\rightarrow$ tổng 7 dòng trong `tables/e1_snapshot_by_cut.csv`).
- ** (Bước 2 — Lũy đẳng `check_idempotence`)**: Chạy lặp 2 lần `Save → Restore` trên toàn bộ 23 cuts (A) và 15 cuts (B) $\rightarrow$ thêm **38** `RunRecord` (`n_interrupts=2`, `config="idempotence"`) và 1 dòng tổng hợp mỗi workflow vào `summary_rows`.
- ** (Bước 5 — 8 Phản ví dụ Tối thiểu)**: Duyệt 4 thuộc tính trong `_COUNTEREXAMPLE_SPECS` cho mỗi workflow; chạy đối chứng `full` vs `ablated` trên cùng `clock_seed`, tạo $4 \times 2 \times 2 = \mathbf{16}$ `RunRecord` và **8** dòng trong `tables/e1_counterexamples.csv`.
- : Ghi lũy đẳng `814` dòng E1 vào `data/runs.csv`, ghi 3 bảng CSV vào `tables/`, gọi `_assert_e1_acceptance`, trả kết quả.
- ** (`_assert_e1_acceptance`)**: Khóa cứng mọi tiêu chí thành công của E1:
  - `full` & `idempotence`: `total_suite_violations == 0`, `mr5_violations == 0`.
  - $0 < \text{mean\_buffered\_ratio} \le \text{mean\_structural\_ratio} < 1$.
  - `-I`: `mr1 == 0`, `mr5 == 0`, `mr3 == n_cuts`, chứa `cross_user_restore_allowed`.
  - `-D`, `-P`: `mr1 > 0`.
  - `-R`: `mr1 == 0`, `mr3 == 0`, `mr5 == 0`, `mr4 == 5` (bắt đúng 5/5 điểm `post-commit`).
  - Tất cả 8 phản ví dụ: `full_violated == 0` và `ablated_violated == 1`.
- ** (`_print_summary`, `main`)**: In 3 bảng tóm tắt ra màn hình và phân tích tham số dòng lệnh (`--config`, `--out`, `--tables-dir`).

---

## Chương 6. Đọc Kết quả Đầu ra, Tiêu chí Nghiệm thu & Cách Tự chạy

### 6.1. Đối soát chính xác `814` dòng `exp=E1` trong `data/runs.csv`


| Thành phần trong `exp/e1.py`                | Phép nhân                                                                                                | Số dòng |
| :------------------------------------------- | :-------------------------------------------------------------------------------------------------------- | :-------: |
| Bước 1 & 3 (`full`, `-I`, `-D`, `-P`, `-R`) | $5 \text{ cấu hình} \times 4 \text{ MR } (\text{MR1, MR3, MR4, MR5}) \times (23 + 15) \text{ cuts}$      | **760** |
| Bước 2 (`idempotence`)                      | $1 \text{ cấu hình} \times (23 + 15) \text{ cuts}$                                                       | **38**  |
| Bước 5 (Phản ví dụ tối thiểu)               | $4 \text{ thuộc tính} \times 2 \text{ workflows} \times 2 \text{ chế độ } (\text{full}, \text{ablated})$ | **16**  |
| **Tổng cộng**                               | $760 + 38 + 16$                                                                                          | **814** |


### 6.2. Bảng kết quả chính thức từ [`../tables/e1.csv`](../../tables/e1.csv)


| WF    | Cấu hình      | Cuts | `MR1`  | `MR3`  | `MR4` | `MR5` | Suite | Lớp lỗi quan sát   | `B_k` (B) | Structural (B) | Tỉ lệ Structural | Buffered (B) | Tỉ lệ Buffered |
| :-----: | :------------- | :----: | :------: | :------: | :-----: | :-----: | :-----: | :------------------ | :---------: | :--------------: | :----------------: | :------------: | :--------------: |
| **A** | `full`        | 23   | **0**  | **0**  | **0** | **0** | **0** | `none`             | 514.61    | 1354.26        | **39.71%**       | 2367.09      | **28.01%**     |
| **A** | `-I`          | 23   | 0      | **23** | 0     | 0     | 23    | `identity_loss`    | 407.61    | 1354.26        | 31.04%           | 2367.09      | 21.65%         |
| **A** | `-D`          | 23   | **18** | 18     | 18    | 18    | 18    | `data_loss`        | 229.78    | 1354.26        | 18.56%           | 2367.09      | 13.57%         |
| **A** | `-P`          | 23   | **23** | 23     | 23    | 23    | 23    | `step_error`       | 443.61    | 1354.26        | 34.02%           | 2367.09      | 23.88%         |
| **A** | `-R`          | 23   | 0      | 0      | **5** | 0     | 5     | `duplicate_effect` | 463.83    | 1354.26        | 35.59%           | 2367.09      | 24.99%         |
| **A** | `idempotence` | 23   | **0**  | 0      | 0     | 0     | **0** | `none`             | 514.61    | 1354.26        | 39.71%           | 2367.09      | 28.01%         |
| **B** | `full`        | 15   | **0**  | **0**  | **0** | **0** | **0** | `none`             | 378.33    | 1000.20        | **38.63%**       | 1263.40      | **30.18%**     |
| **B** | `-I`          | 15   | 0      | **15** | 0     | 0     | 15    | `identity_loss`    | 271.33    | 1000.20        | 27.18%           | 1263.40      | 21.33%         |
| **B** | `-D`          | 15   | **10** | 10     | 10    | 10    | 10    | `data_loss`        | 205.67    | 1000.20        | 21.96%           | 1263.40      | 16.99%         |
| **B** | `-P`          | 15   | **15** | 15     | 15    | 15    | 15    | `step_error`       | 331.33    | 1000.20        | 33.65%           | 1263.40      | 26.32%         |
| **B** | `-R`          | 15   | 0      | 0      | **5** | 0     | 5     | `duplicate_effect` | 327.67    | 1000.20        | 33.20%           | 1263.40      | 25.98%         |
| **B** | `idempotence` | 15   | **0**  | 0      | 0     | 0     | **0** | `none`             | 378.33    | 1000.20        | 38.63%           | 1263.40      | 30.18%         |


### 6.3. Lệnh tự chạy & xác minh

```bash
make check    # Kiểm tra header 17 cột data/runs.csv + SHA-256 configs/freeze.yaml + biên dịch toàn bộ .py
make e1       # Chạy Thực nghiệm E1 -> cập nhật 814 dòng E1 trong data/runs.csv & 3 bảng tables/e1*.csv
```
