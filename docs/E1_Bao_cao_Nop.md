# Báo cáo Kỹ thuật Thực nghiệm E1 (RQ1): Tính đủ của Trạng thái Biên $B_k$ trong Quy trình Số Nhiều bước

## 1. Bối cảnh Thực tế và Đặt vấn đề

### 1.1. Đặc trưng của các quy trình số nhiều bước có trạng thái

Trong vận hành thực tế của các hệ thống dịch vụ công trực tuyến, ngân hàng số, thương mại điện tử hay hoạch định nguồn lực doanh nghiệp (ERP), các nghiệp vụ cốt lõi thường được tổ chức dưới dạng **quy trình số nhiều bước có trạng thái (*multi-step stateful digital processes*)**. Thay vì kết thúc trong một yêu cầu đơn lẻ, phiên làm việc kéo dài qua nhiều màn hình liên tiếp, tích lũy dữ liệu đầu vào, rẽ nhánh theo điều kiện nghiệp vụ và kết thúc bằng một hoặc nhiều **tác động ngoài (*external effects*)** làm thay đổi trạng thái bền vững trên máy chủ.

Để bao quát cả hai sắc thái phổ biến — quy trình biểu mẫu hành chính có rẽ nhánh và quy trình giao dịch tài chính–tồn kho — nghiên cứu khảo sát hai quy trình đại diện:

1. **Workflow A — Quy trình nộp hồ sơ hành chính 5 bước (có rẽ nhánh điều khiển):**
   - **Bước 1 (`personal_info`):** Nhập thông tin định danh cá nhân (họ tên, email, số định danh) và xác lập biến điều khiển rẽ nhánh `has_dependents`.
   - **Bước 2 (`household_dependents`):** *Thực thi có điều kiện khi `has_dependents = True`*, ghi nhận danh sách người phụ thuộc.
   - **Bước 3 (`attachment`):** Đính kèm tệp hồ sơ (trong thực tế có dung lượng từ hàng trăm KB đến hàng MB; trong môi trường mô phỏng là chuỗi nội dung thô ~1.500 byte cùng mã băm toàn vẹn SHA-256).
   - **Bước 4 (`declaration`):** Xác nhận cam kết khai báo trung thực.
   - **Bước 5 (`submit`):** Thực hiện tác động ngoài — ghi nhận bản ghi nộp hồ sơ vào kho lưu trữ bền vững (`SubmissionStore`).

2. **Workflow B — Quy trình đặt hàng và thanh toán 4 bước kiểu TPC-C (giao dịch tài chính & kho):**
   - **Bước 1 (`select_customer_warehouse`):** Chọn khách hàng và kho xuất hàng, đồng thời truy vấn ảnh chụp danh mục tồn kho từ cơ sở dữ liệu để hiển thị trên giao diện.
   - **Bước 2 (`add_order_lines`):** Khai báo các dòng hàng (`item_id`, `qty`, `unit_price`) và tính tổng giá trị đơn hàng `total_amount`.
   - **Bước 3 (`payment`):** Thực hiện tác động ngoài thông qua một giao dịch nguyên tử (ACID) trên SQLite: khấu trừ số dư khách hàng, khấu trừ tồn kho từng mã hàng, tạo bản ghi đơn hàng (`orders`) và ghi nhận bút toán sổ cái (`ledger_entries`).
   - **Bước 4 (`confirm`):** Xác nhận hoàn tất đơn hàng trên bảng đơn hàng và sổ cái.

### 1.2. Thách thức khi gián đoạn và phục hồi phiên (*Save & Restore*)

Trong môi trường vận hành thực tế, một phiên làm việc hiếm khi diễn ra hoàn toàn liền mạch từ bước khởi đầu đến bước kết thúc. Người dùng thường xuyên đối mặt với các biến cố gián đoạn như mất kết nối mạng, đóng trình duyệt, hệ điều hành di động thu hồi tiến trình chạy nền (ví dụ vòng đời ứng dụng Android), chuyển đổi thiết bị giữa điện thoại và máy tính, hoặc hết thời gian chờ (*timeout*) khiến phía client tự động gửi lại yêu cầu (*retry*).

Cơ chế **lưu trữ (`Save`)** và **khôi phục (`Restore`)** được thiết kế nhằm duy trì tính liên tục của phiên mà không buộc người dùng thao tác lại từ đầu. Tuy nhiên, nếu gói trạng thái lưu giữ tại điểm gián đoạn thiếu hụt thông tin thiết yếu, hệ thống có thể rơi vào bốn nhóm sai lệch nghiệp vụ âm thầm (*silent business state corruption*) — tức ứng dụng vẫn chạy tiếp mà không phát sinh ngoại lệ sập chương trình, nhưng kết quả cuối cùng bị sai lệch:

| Thành phần thiếu hụt | Ký hiệu | Hệ quả nghiệp vụ khi khôi phục phiên |
| :--- | :---: | :--- |
| **Danh tính (*Identity*)** | `-I` | Cơ chế khôi phục bỏ qua bước xác thực chủ sở hữu (`user_id`), mở ra rủi ro một người dùng khác có thể chiếm dụng bản nháp để tiếp tục phiên và nộp hồ sơ hoặc đặt hàng trái phép. |
| **Dữ liệu (*Data*)** | `-D` | Các trường nghiệp vụ đã nhập trước thời điểm ngắt không được bảo toàn (mất thông tin cá nhân, tệp đính kèm ở Workflow A; mất mã khách hàng, kho hoặc danh sách dòng hàng ở Workflow B). |
| **Tiến trình & Điều khiển (*Progress*)** | `-P` | Mất dấu vị trí bước hiện tại hoặc biến điều khiển rẽ nhánh (`has_dependents`), dẫn đến quay ngược về bước khởi đầu hoặc bỏ qua nhánh bắt buộc. |
| **Biên lai tác động (*Receipt*)** | `-R` | Tác động ngoài đã được ghi bền vững xuống cơ sở dữ liệu trước khi ngắt, nhưng phiên khôi phục không giữ lại mã định danh thao tác (`op_id`) cũ; khi xảy ra *retry*, hệ thống không thể khử trùng lặp và thực thi giao dịch lần thứ hai (nộp trùng hồ sơ hoặc trừ tiền và tồn kho hai lần). |

### 1.3. Sự đánh đổi với `save-all` và Câu hỏi Nghiên cứu RQ1

Một hướng tiếp cận trực diện là tuần tự hóa toàn bộ trạng thái bộ nhớ phiên (`save-all`) tại mỗi bước. Tuy nhiên, phương án này bộc lộ hai hạn chế lớn: chi phí lưu trữ và truyền tải tăng mạnh theo chiều dài phiên (do phải ôm trọn tệp đính kèm thô, bảng danh mục tồn kho, nhật ký sự kiện giao diện và bộ nhớ đệm kiểm tra), đồng thời mang theo các thành phần gắn chặt với ngữ cảnh nhất thời của phiên cũ (`session_token`, `nonce`, dấu thời gian) vốn không còn hiệu lực sau khi khôi phục.

Sự đánh đổi giữa **tính đúng đắn nghiệp vụ** và **độ gọn nhẹ của trạng thái lưu trữ** dẫn trực tiếp đến câu hỏi nghiên cứu cốt lõi của **Thực nghiệm E1 (RQ1)**:

> **RQ1:** *Trạng thái biên tối giản $B_k = (I, D, P, R)$ có **đủ** để khôi phục phiên cho kết quả tương đương thực thi liền mạch hay không; phép hợp thành $\mathrm{Restore} \circ \mathrm{Save}$ có thỏa tính **lũy đẳng**; việc loại bỏ từng thành phần (`-I`, `-D`, `-P`, `-R`) có kích hoạt đúng nhóm sai lệch tương ứng; và dung lượng của $B_k$ tiết kiệm được bao nhiêu so với `save-all`?*

> [!NOTE]
> **Vai trò nền tảng của E1 trong chuỗi thực nghiệm E1–E4:** E1 không sử dụng các phiên bản cấy lỗi (*mutants*, cột `mutant_id` luôn là chuỗi rỗng `""`), mà vận hành hoàn toàn trên **bản cài đặt chuẩn (*Golden SUT*)**. Qua đó, E1 đóng vai trò bước hiệu chuẩn cơ sở: xác nhận bộ quan hệ biến hình `MR1–MR5` đạt `0` báo động giả tại mức môi trường tĩnh `Z0` và đảm bảo tính trực giao giữa các quan hệ trước khi áp dụng để đánh giá khả năng phát hiện lỗi ở E2–E3 và kiểm định độ bền dưới nhiễu môi trường ở E4.

---

## 2. Mô hình Toán học

Để phân tích chặt chẽ bài toán gián đoạn–khôi phục độc lập với nền tảng triển khai cụ thể, quy trình số được hình thức hóa theo mô hình trạng thái và quan hệ biến hình như sau.

### 2.1. Đầu vào, Không gian Trạng thái và Lớp Điểm cắt

- **Đầu vào một phiên quy trình:**

  $$
  x = (\pi, u, d, \mathit{op\_id})
  $$

  trong đó $\pi = (p_1, \dots, p_m)$ là dãy dữ liệu đầu vào tương ứng từng bước $s_1, \dots, s_m$, $u$ là định danh người dùng (`user_id`), $d$ là định danh thiết bị (`device_id`), và $\mathit{op\_id}$ là khóa lũy đẳng (*idempotency key*) đại diện cho giao dịch có tác động ngoài.

- **Trạng thái hệ thống sau bước $k$:** được biểu diễn bởi cặp $(\sigma_k, \Sigma_k)$:
  - $\sigma_k$: **trạng thái phiên trên bộ nhớ khả biến (*volatile session state*)** — bị hủy hoàn toàn khi phiên phía client chấm dứt.
  - $\Sigma_k$: **trạng thái kho lưu trữ bền vững (*persistent external state*)** như `SubmissionStore` hoặc sổ cái `SQLiteLedger` — tiếp tục tồn tại độc lập sau gián đoạn.

- **Tập điểm cắt hợp lệ $\mathcal{K}(x) \subseteq \{1, \dots, m\}$:** được phân hoạch thành 4 lớp ngữ nghĩa (`cut_class`):
  - `start` (ngay sau bước khởi đầu), `middle` (bước trung gian hoặc sau điểm rẽ nhánh), `pre-effect` (ngay trước bước phát sinh tác động ngoài lên $\Sigma$), và `post-commit` (ngay sau khi tác động ngoài đã được ghi bền vững xuống $\Sigma$).
  - Với Workflow A: $\mathcal{K}(x) = \{1, 2, 3, 4, 5\}$ khi `has_dependents = True`, và $\mathcal{K}(x) = \{1, 3, 4, 5\}$ khi `has_dependents = False`.
  - Với Workflow B: $\mathcal{K}(x) = \{1, 2, 3\}$ (không xét điểm cắt sau bước 4 vì quy trình đã hoàn tất; ranh giới sau bước 2 đồng thời đóng vai trò điểm cắt trung gian và `pre-effect` ngay trước bước 3 thanh toán).

### 2.2. Trạng thái Biên $B_k$, Quỹ đạo Thực thi và Hàm Quan sát Chuẩn hóa

- **Trạng thái biên (*Boundary State*):** tại điểm cắt $k$, $B_k$ là một phép chiếu từ trạng thái khả biến $\sigma_k$ xuống 4 thành phần độc lập:

  $$
  B_k = (I_k, D_k, P_k, R_k)
  $$

  có thể bật hoặc tắt độc lập qua bộ cờ cấu hình `(use_I, use_D, use_P, use_R)` nhằm phục vụ thực nghiệm cắt bỏ thành phần (*ablation study*).

- **Quỹ đạo thực thi liền mạch (*Source Execution*):**

  $$
  W(x) : (\sigma_0, \Sigma_0) \xrightarrow{s_1, \dots, s_m} (\sigma_{\text{end}}, \Sigma_{\text{end}})
  $$

- **Quỹ đạo gián đoạn và phục hồi tại điểm cắt $k$ (*Follow-up Execution*):**

  $$
  \mathrm{Resume}_k(x) : (\sigma_0, \Sigma_0) \xrightarrow{s_1, \dots, s_k} (\sigma_k, \Sigma_k) \xrightarrow{b = \mathrm{Save}_k(\sigma_k);\; \text{hủy } \sigma_k} (\sigma'_0, \Sigma_k) \xrightarrow{\mathrm{Restore}_{u',d'}(b)} (\tilde{\sigma}_k, \Sigma_k) \xrightarrow{\text{còn lại } m - j \text{ bước}} (\tilde{\sigma}_{\text{end}}, \tilde{\Sigma}_{\text{end}})
  $$

- **Hàm quan sát $\mathrm{Obs}(\sigma_{\text{end}}, \Sigma_{\text{end}})$ và chuẩn hóa phân cấp $\mathrm{Norm}$:**
  - $\mathrm{Obs}$ trích xuất kết quả nghiệp vụ cuối cùng trực tiếp từ kho bền vững $\Sigma_{\text{end}}$ kết hợp với trạng thái hoàn tất tiến trình (tách biệt với quan sát bề mặt giao diện $\mathrm{Obs}_{\mathrm{UI}}$ đọc từ RAM).
  - Vì một phiên khôi phục hợp lệ luôn phát sinh biến động môi trường tự nhiên (dấu thời gian mới, token phiên mới, chỉ số mã bản ghi tự tăng), phép so sánh sử dụng hàm chuẩn hóa tích lũy `N0–N3`:
    - $N_0$: đối chiếu nguyên trạng, không lọc.
    - $N_1$: loại bỏ các trường dấu thời gian (`timestamps`, `created_at`, ...).
    - $N_2$: mở rộng $N_1$ bằng việc chuẩn hóa các định danh tự sinh khác rỗng (`record_id`, `order_id`, `ledger_entry_ids`, `invoice_no`) sang chuỗi chỉ số chuẩn (`id_0`, `inv_0`, ...).
    - $N_3$: mở rộng $N_2$ bằng việc loại bỏ các giá trị nhất thời (`session_token`, `nonce`) và sắp xếp chuẩn hóa các tập hợp không mang thứ tự (`unordered_tags`, `dependents`, `items`).

### 2.3. Điều kiện Lũy đẳng và Bộ 5 Quan hệ Biến hình (`MR1–MR5`)

Trên nền hàm quan sát chuẩn hóa $\mathrm{Obs}_{N_3} = \mathrm{Norm}_{N_3}(\mathrm{Obs})$, tính đúng đắn của cơ chế gián đoạn–khôi phục được đặc tả thông qua điều kiện lũy đẳng và năm quan hệ biến hình trực giao:

1. **Điều kiện Lũy đẳng của phép $\mathrm{Restore} \circ \mathrm{Save}$ (*Idempotence Gate*):**
   Xét về bản chất, thao tác lưu và khôi phục ngay lập tức mà không thực thi thêm bước nghiệp vụ nào là một phép chiếu từ $\sigma$ xuống lõi $B_k$. Phép chiếu lặp hai lần liên tiếp phải bảo toàn nguyên vẹn trạng thái biên ($\mathrm{Norm}(s_1) = \mathrm{Norm}(s_2)$ trên từng khối $I, D, P, R$) và giữ nguyên kết quả sau khi chạy hết phần còn lại ($\mathrm{Obs}_{N_3}(\mathrm{r2}) = \mathrm{Obs}_{N_3}(W(x))$, với $\mathrm{r2}$ là phiên sau lần khôi phục thứ hai `sut_r2`).
   *Lưu ý phương pháp luận:* Việc `check_idempotence()` đạt `0` vi phạm trên tập mẫu E1 đóng vai trò **kiểm chứng thực nghiệm (điều kiện cần / cổng kiểm định soundness)** xác nhận bản cài đặt không phá vỡ tiền đề trước khi áp dụng `MR2` tại E2–E4, chứ không đồng nhất với một chứng minh hình thức trên miền đầu vào vô hạn.

2. **MR1 (*Single-Cut Equivalence*):** Với mọi điểm cắt hợp lệ $k \in \mathcal{K}(x)$, thực thi gián đoạn một lần cho kết quả quan sát tương đương thực thi liền mạch:

   $$
   \mathrm{Obs}_{N_3}(\mathrm{Resume}_k(x)) = \mathrm{Obs}_{N_3}(W(x))
   $$

3. **MR2 (*Repeated Cuts*):** Gián đoạn và khôi phục nhiều lần theo một chuỗi điểm cắt không giảm $C = (k_1 \le \dots \le k_r) \subseteq \mathcal{K}(x)$ (bao gồm cả trường hợp biên $r = 0$ hoặc lặp cùng điểm cắt $[k, k]$) vẫn bảo toàn $\mathrm{Obs}_{N_3}$.

4. **MR3 (*Cross-Device & Identity Isolation*):**
   - *Khôi phục xuyên thiết bị cùng chủ sở hữu:* Phiên khôi phục bởi cùng người dùng $u$ trên thiết bị mới $d' \neq d$ phải được chấp nhận và cho $\mathrm{Obs}_{N_3}$ trùng khớp $W(x)$.
   - *Cô lập danh tính khác chủ sở hữu:* Yêu cầu khôi phục từ người dùng $u' \neq u$ trên thiết bị $d''$ bắt buộc bị từ chối (`False` hoặc `PermissionError`) mà không làm biến đổi $\Sigma$.

5. **MR4 (*Idempotent Effect Replay*):** Sau khi khôi phục và hoàn tất các bước còn lại, việc gửi lặp lại yêu cầu phát sinh tác động ngoài (`replay_effect`) với khóa `op_id` hiện hành không được làm gia tăng số lượng bản ghi đã nộp, số lượng bút toán sổ cái, hay tiếp tục khấu trừ số dư và tồn kho.

6. **MR5 (*Component Reordering*):** Khi có tối thiểu hai thành phần biên được kích hoạt (`is_mr5_applicable`), việc hoán vị thứ tự các khối biên (`("R", "P", "I", "D")`) cũng như đảo thứ tự các khóa con bên trong qua ranh giới JSON trước khi `Restore` vẫn phải bảo toàn $\mathrm{Obs}_{N_3}$.

### 2.4. Hệ phân loại Lớp lỗi (*Fault-Class Taxonomy*) từ Đầu ra Quan sát

Trong thực nghiệm cắt bỏ thành phần (`-I`, `-D`, `-P`, `-R`), hệ thống không cài đặt lỗi nhân tạo mà chỉ loại bỏ phần thông tin tương ứng khỏi gói `Save`, sau đó để phiên vận hành bình thường và đối chiếu đầu ra quan sát $\mathrm{Obs}_{N_3}$ với quỹ đạo chuẩn $W(x)$. Các nhãn lớp lỗi trong báo cáo là **hệ phân loại do nghiên cứu tự định nghĩa** nhằm gom nhóm các triệu chứng sai lệch quan sát được trên tập trường lệch (`diff_fields`) kết hợp với quan hệ MR bị vi phạm:

| Lớp lỗi chuẩn          | Quan hệ MR kích hoạt | Triệu chứng cụ thể soi thấy trên đầu ra quan sát (`Obs` / `diff_fields`)                                                                                        |
| :---------------------- | :--------------------: | :--------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`identity_loss`**    | `MR3`                | Nhánh kiểm tra người khác được phép khôi phục (`cross_user_restore_allowed`) hoặc sai lệch chủ sở hữu `owner`.                                                  |
| **`data_loss`**        | `MR1`                | Mất hoặc sai lệch các trường dữ liệu nghiệp vụ đã nhập (`personal_info.*`, `dependents`, `file_hash`, `customer_id`, `warehouse_id`, `items`, `total_amount`).  |
| **`step_error`**       | `MR1`                | Lệch con trỏ tiến trình, tập bước hoàn thành hoặc không đi tới bước chốt (`current_step`, `unordered_tags`, `confirmed`, `final_record` / `final_order`).       |
| **`duplicate_effect`** | `MR4`                | Gia tăng số lượng tác động ngoài sau *replay* (`submitted_count`, `submission_ids`, `ledger_count`, `ledger_entry_ids`, `customer_balance`, `inventory_stock`). |

Như vậy, hiện tượng sai lệch nảy sinh tự nhiên từ việc thiếu thông tin tại ranh giới `Save/Restore`, còn tên lớp lỗi chỉ là nhãn chuẩn hóa giúp phân nhóm triệu chứng đầu ra và kiểm chứng tính tương ứng 1–1 với từng thành phần của $B_k$.

---

## 3. Kiến trúc Mô phỏng Quy trình Số trong Python

Để kiểm chứng các thuộc tính trên với độ tái lập tuyệt đối mà không phụ thuộc hạ tầng mạng hay giao diện người dùng bên ngoài, mô hình toán học được ánh xạ trực tiếp thành một kiến trúc mô phỏng đơn tiến trình, cô lập hoàn toàn bộ nhớ phiên và tất định 100%.

```mermaid
flowchart LR
    subgraph Client_Old["Phiên cũ: sut_pre (session_seq=0)"]
        RAM1["RAM: trường form, op_A_0000,<br/>event_log, raw_attachment_buffer"]
    end

    subgraph Boundary["Ranh giới JSON (json_roundtrip)"]
        SNAP["snap = B_k (I, D, P, R)<br/>Cô lập 100% tham chiếu RAM"]
    end

    subgraph Client_New["Phiên mới: sut_post (session_seq=1)"]
        RAM2["RAM khởi tạo mới: op_A_0001,<br/>token/nonce mới, clock +60s"]
    end

    subgraph Server_DB["Kho bền vững dùng chung: backend (Sigma)"]
        DB["SubmissionStore (A)<br/>hoặc SQLiteLedger :memory: (B)"]
    end

    Client_Old -- "save(cut_k, flags)" --> Boundary
    Boundary -- "restore(snap, u', d')" --> Client_New
    Client_Old -- "Bước commit (5 ở A / 3 ở B)" --> Server_DB
    Client_New -- "Các bước còn lại / replay_effect()" --> Server_DB
    Server_DB -- "observe() đọc trực tiếp từ DB" --> Oracle["Norm_N3 -> diff_normalized_obs"]
```

Điểm cốt lõi tạo nên tính trung thực của mô phỏng nằm ở cách tách biệt rạch ròi vòng đời của **client** và **server**: khi xảy ra gián đoạn, phiên cũ `sut_pre` chấm dứt và chỉ xuất ra một bản sao JSON thuần qua `json_roundtrip()` (`json.loads(json.dumps(...))`) nhằm cắt đứt hoàn toàn mọi tham chiếu bộ nhớ chung; phiên mới `sut_post` được khởi tạo độc lập với `session_seq = 1` (mang `op_id` mới và RAM rỗng) nhưng cùng liên kết tới đối tượng `backend` (`SubmissionStore` hoặc `SQLiteLedger`) vốn đang bảo toàn dữ liệu đã commit.

### Bảng ánh xạ từ Hệ thống Thực tế và Mô hình Toán sang Thành phần Mã nguồn

| Thành phần thực tế | Ký hiệu toán | Cơ chế mô phỏng trong Python | Mô-đun cài đặt |
| :--- | :---: | :--- | :--- |
| Phiên trình duyệt / ứng dụng đang chạy | $\sigma$ | Đối tượng `WorkflowA(...)` hoặc `WorkflowB(...)` | `sut/workflow_a.py`, `sut/workflow_b.py` |
| Cơ sở dữ liệu phía máy chủ tồn tại sau khi tắt ứng dụng | $\Sigma$ | Đối tượng `SubmissionStore` hoặc `SQLiteLedger` được truyền chung cho cả `sut_pre` và `sut_post` | `sut/workflow_a.py`, `sut/sqlite_ledger.py`, `sut/__init__.py` |
| Sự cố tắt ứng dụng / mất toàn bộ RAM phiên | Hủy $\sigma_k$, giữ $B_k$ | Tuần tự hóa `snap = sut_pre.save(cut_k, flags)` qua `json_roundtrip()`, sau đó khởi tạo đối tượng mới `sut_post` (`session_seq=1`) | `sut/base.py`, `mr/relations.py` |
| Thời gian hệ thống và khoảng trễ giữa hai phiên | $t$ | `FakeClock`: tự tăng `+1.0s` sau mỗi bước và `+60.0s` sau mỗi lần `restore`; không gọi giờ hệ thống | `sut/clock.py` |
| Dữ liệu người dùng nhập qua từng màn hình | $\pi = (p_1, \dots, p_m)$ | Từ điển `input_data["steps"][step_idx]` sinh tất định từ `random.Random(seed)` cục bộ | `gen/inputs.py` |
| Điều hướng bước tiếp theo sau khôi phục | $s_{k+1}$ | Vòng lặp thực thi phần còn lại truy vấn động `sut_post.get_next_step()` thay vì gán cứng thứ tự bước | `mr/relations.py`, `sut/workflow_*.py` |
| Tái gửi yêu cầu sau *timeout* mạng | $\mathrm{Retry}(\mathit{op\_id})$ | Kích hoạt `sut_post.replay_effect()` sau khi hoàn tất các bước còn lại | `mr/relations.py` |
| Truy cập trái phép từ người dùng khác | $\mathrm{Restore}_{u',d'}$ | Gọi `sut_post.restore(snap, other_user_id, other_device_id)` trong nhánh (b) của `MR3` | `mr/relations.py` |
| Thiếu hụt từng thành phần biên trong thiết kế | $-I, -D, -P, -R$ | Truyền bộ cờ `flags = CONFIG_TO_FLAGS[cfg]` vào `save()` | `sut/base.py`, `exp/e1.py` |

---

## 4. Phân tích Luồng Thực thi trên Bốn Kịch bản Dữ liệu Thực tế

Nhằm minh họa cụ thể cách mô hình vận hành từ đầu vào đến kết quả quan sát, mục này theo dõi hai kịch bản trích xuất trực tiếp từ cấu hình đóng băng `configs/freeze.yaml` (`base_seed = 20261207` cho Workflow A và `20261307` cho Workflow B).

### 4.1. Kịch bản 1 — Workflow A (`input_idx = 0`), `MR1` cấu hình `full`, điểm cắt `k = 3` (`middle`)

Với `seed = 20261207`, bộ sinh cân bằng tạo ra 5 đầu vào có phân bố nhánh `has_dependents = [False, False, True, True, True]` (3 `True` / 2 `False`). Mẫu `input_idx = 0` mang `has_dependents = False`, tương ứng lộ trình hợp lệ gồm $m = 4$ bước `[1, 3, 4, 5]`.

1. **Quỹ đạo tham chiếu $W(x)$ (`run_continuous`):**
   - Khởi tạo kho `backend_ref = SubmissionStore()` và phiên `sut_ref` (`session_seq = 0`, `op_id = "op_A_0000"`).
   - Thực thi liên tục 4 bước `1 → 3 → 4 → 5`; tại bước 5, hồ sơ `rec_0001` của `"Tran An"` (`an.tran.0.87@example.edu`) được ghi bền vững vào `backend_ref`, thu về `obs_w = sut_ref.observe()`.

2. **Quỹ đạo gián đoạn tại `cut_k = 3` (`Resume_3(x)`):**
   - Khởi tạo kho độc lập `backend = SubmissionStore()` và phiên `sut_pre` (`session_seq = 0`, `op_id = "op_A_0000"`).
   - `execute_prefix_steps(sut_pre, inp, 3)` thực thi các bước hợp lệ $\le 3$ là bước `1` và bước `3`, trả về $j = 2$ (còn lại $m - j = 2$ bước).
   - Phép chiếu `snap = sut_pre.save(3, (True, True, True, True))` thu được gói JSON có kích thước **472 byte** — gọn hơn đáng kể so với trạng thái cấu trúc `save_all_structural` (**1.128 byte**) và trạng thái đầy đủ có bộ đệm tệp `save_all` (**2.681 byte**, chứa thêm `raw_attachment_buffer` ~1.500 byte):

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

   - Phiên mới `sut_post` (`session_seq = 1`, liên kết cùng `backend`) gọi `restore(snap, "user_a_0_3340", "dev_a_0_primary_418")`: xác thực thành công khối `"I"`, nạp lại trọn vẹn `D, P, R`, đồng thời `FakeClock` tự tịnh tiến `+60s` và tái sinh `session_token`/`nonce` mới.
   - `_run_remaining_steps(sut_post, inp, remaining=2)` lần lượt hỏi `sut_post.get_next_step()` để điều hướng chính xác qua bước `4` (`declared = True`) và bước `5` (ghi `rec_0001` vào `backend`).
   - Sau khi chuẩn hóa `N3` (loại bỏ sai khác tự nhiên ở `timestamps`, `session_token`, `nonce`), mọi trường nghiệp vụ giữa hai quỹ đạo trùng khớp hoàn toàn (`diffs = []`, `killed = 0`).

### 4.2. Kịch bản 2 — Workflow B (`input_idx = 0`), `MR4` cấu hình `-R`, điểm cắt `k = 3` (`post-commit`)

Kịch bản thứ hai làm nổi bật cơ chế nảy sinh lỗi trùng lặp tác động ngoài và tính trực giao giữa `MR1` với `MR4`. Với `seed = 20261307`, mẫu `input_idx = 0` khởi tạo trong SQLite khách hàng `cust_0_9561` có số dư **`3875.0`** cùng kho `wh_1` gồm 5 mã hàng; đơn đặt mua 3 mặt hàng có tổng giá trị `1×158 + 4×97 + 1×170 = 716.0`.

```mermaid
sequenceDiagram
    participant Pre as sut_pre (seq=0, op_B_0000)
    participant DB as SQLiteLedger (dùng chung)
    participant Post as sut_post (seq=1, op_B_0001)

    Pre->>DB: Bước 1, 2, 3: commit_payment(op_B_0000, 716.0)
    Note over DB: ledger_count=1, balance=3159.0<br/>stock(847)=22, (936)=31, (542)=37
    Pre->>Post: snap = save(3, flags=-R) -> chỉ gồm I, D, P (thiếu R)
    Note over Post: restore(snap) -> giữ nguyên op_B_0001 mặc định của phiên mới
    Post->>DB: Bước 4: confirm_order(op_B_0001 -> fallback theo cust/wh)
    Note over DB: Tại mốc MR1: ledger_count=1, balance=3159.0 (khớp W(x) -> 0 lỗi)
    Post->>DB: MR4 kích hoạt replay_effect() mang op_B_0001
    Note over DB: SQLite kiểm tra WHERE op_id='op_B_0001' -> chưa tồn tại!<br/>Ghi bút toán thứ 2 và khấu trừ lặp 716.0:<br/>ledger_count=2, balance=2443.0
```

**Bảng đối chiếu trạng thái ban đầu và đầu ra quan sát (`Obs` sau chuẩn hóa `N3`) so với $W(x)$:**

*(Trong đó `ledger_count` là tổng số dòng bút toán đã ghi vào bảng `ledger_entries` của SQLite — một đơn hàng hợp lệ chỉ phát sinh đúng `1` bút toán; `SKU` (*Stock Keeping Unit*) là mã mặt hàng `item_id` trong kho, viết gọn 3 chữ số cuối `847`, `936`, `542`.)*

| Trường theo dõi | Trạng thái ban đầu (`seed_state` / input) | Quỹ đạo chuẩn $W(x)$ *(liền mạch 1→2→3→4)* | Quỹ đạo `-R` tại mốc kiểm tra **`MR1`** *(sau bước 4, chưa retry)* | Quỹ đạo `-R` tại mốc kiểm tra **`MR4`** *(sau `replay_effect`)* |
| :--- | :---: | :---: | :---: | :---: |
| `ledger_count` | `0` | **`1`** | **`1`** *(khớp)* | **`2`** *(sai lệch)* |
| `ledger_entry_ids` (sau `N3`) | `[]` | `["id_0"]` | `["id_0"]` *(khớp)* | `["id_0", "id_1"]` *(sai lệch)* |
| `customer_balance` | `3875.0` *(đơn = `716.0`)* | **`3159.0`** | **`3159.0`** *(khớp)* | **`2443.0`** *(sai lệch)* |
| `inventory_stock` *(3 SKU đặt)* | `{847:23, 936:32, 542:41}` | `{847:22, 936:31, 542:37}` | `{847:22, 936:31, 542:37}` *(khớp)* | `{847:21, 936:30, 542:33}` *(sai lệch)* |
| `confirmed` / `current_step` | `False` / `0` | `True` / `4` | `True` / `4` *(khớp)* | `True` / `4` |
| **Kết quả đối chiếu với $W(x)$** | *(trước thực thi)* | *(mốc tham chiếu)* | **Khớp toàn bộ (`0` vi phạm, `diffs = []`)** | **Sai lệch 5 trường (`killed = 1`)** |

Bảng đối chiếu trên thể hiện rõ hai hệ quả phương pháp luận quan trọng:
- **Trực giao giữa các quan hệ biến hình:** Trước khi phát sinh *retry*, toàn bộ trạng thái bền vững (`ledger_count = 1`, `customer_balance = 3159.0`, tồn kho và cờ xác nhận) vẫn trùng khớp với $W(x)$, do đó `MR1`, `MR3` và `MR5` đều không phát cảnh báo dư thừa.
- **Sai lệch nảy sinh tự nhiên từ thiếu biên lai `R`:** Ngay khi `MR4` mô phỏng tình huống tái gửi yêu cầu (`replay_effect`), sự vắng mặt của `op_B_0000` khiến `sut_post` gửi mã `op_B_0001` mới; tầng sổ cái SQLite không thể khử trùng lặp và tự động ghi nhận bút toán thứ hai, làm tụt số dư xuống `2443.0` và tiếp tục trừ tồn kho, bị `MR4` phát hiện chính xác với tập trường sai lệch `customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id`.


### 4.3. Kịch bản 3 — Workflow A (`input_idx = 2`), `MR1` cấu hình `-P`, điểm cắt `k = 1` (`start`)

Kịch bản thứ ba minh họa cơ chế phát sinh lỗi tiến trình (`step_error`) khi thành phần `P` (`current_step`, `completed_steps`, `has_dependents`) bị loại bỏ khỏi gói `Save`. Với `seed = 42`, mẫu `input_idx = 2` thuộc về người dùng `user_a_2_5942` (`"Phan Khanh"`), có `has_dependents = True` (1 người phụ thuộc `"Phan Vy 0"`), tệp đính kèm `"dossier_2_4949.pdf"`, và quỹ đạo chuẩn $W(x)$ gồm đầy đủ $m = 5$ bước (`1 → 2 → 3 → 4 → 5`).

- **Trước gián đoạn (`k = 1`, `j = 1`):** `sut_pre` hoàn thành bước `1` (`personal_info`), sau đó gọi `save(1, flags=-P)` nên gói `snap` chỉ chứa `I, D, R`.
- **Khôi phục và chạy bù (`m - j = 4` bước):** Vì thiếu khối `"P"`, hàm `restore(snap)` đặt lại `current_step = 0`, `completed_steps = []` và `has_dependents = False`. Khi `MR1` cấp đúng `4` lượt thực thi còn lại qua `_run_remaining_steps(sut_post, inp, 4)`, phiên `sut_post` bị kéo lùi về bước `1`, lần lượt chạy lại `1 → 2 → 3 → 4` và dừng tại bước `4` (`declaration`), không kịp chạm tới bước `5` (`submit`).

| Trường theo dõi | Trạng thái ban đầu (`input` / trước chạy) | Quỹ đạo chuẩn $W(x)$ *(liền mạch 1→2→3→4→5)* | Quỹ đạo `-P` (`k=1`) tại mốc kiểm tra **`MR1`** *(chạy bù 4 bước: 1→2→3→4)* |
| :--- | :---: | :---: | :---: |
| `current_step` | `0` | **`5`** | **`4`** *(sai lệch)* |
| `unordered_tags` | `[]` | **`["step_1", "step_2", "step_3", "step_4", "step_5"]`** | **`["step_1", "step_2", "step_3", "step_4"]`** *(thiếu `step_5`)* |
| `submitted_count` | `0` | **`1`** | **`0`** *(chưa nộp)* |
| `record_id` / `submission_ids` *(sau `N3`)* | `""` / `[]` | **`"id_0"` / `["id_0"]`** | **`""` / `[]`** *(sai lệch)* |
| `final_record` | `null` | **`{"personal_info": {"full_name": "Phan Khanh", ...}, "declared": true, ...}`** | **`null`** *(chưa có bản ghi nộp)* |
| **Kết quả đối chiếu với $W(x)$** | *(trước thực thi)* | *(mốc tham chiếu)* | **Sai lệch 6 trường (`killed = 1`, `step_error`)** |

---

### 4.4. Kịch bản 4 — Workflow B (`input_idx = 0`), `MR1` cấu hình `-P`, điểm cắt `k = 1` và `k = 2`

Trên quy trình giao dịch tài chính–kho gồm $m = 4$ bước (`1 → 2 → 3 → 4`), mẫu `input_idx = 0` (`seed = 42`) khởi tạo khách hàng `cust_0_4657` với số dư `5183.0` tại kho `wh_1` (tồn kho 3 mã hàng `{204: 17, 858: 16, 658: 30}`), đặt `4` đơn vị mã `658` đơn giá `243.0` (`total_amount = 972.0`). Khi `P` bị loại bỏ, `restore(snap)` đặt lại `current_step = 0` và `confirmed = False`, dẫn đến hai biểu hiện `step_error` tùy theo vị trí điểm cắt:

- **Tại `k = 1` (`j = 1`, chạy bù `3` bước):** `sut_post` chạy lại `1 → 2 → 3` (đã khấu trừ số dư, tồn kho và ghi nhận `final_order` trong SQLite), nhưng hết lượt ngay trước bước `4` (`confirm`), khiến `confirmed = False`.
- **Tại `k = 2` (`j = 2`, chạy bù `2` bước):** `sut_post` chỉ kịp chạy lại `1 → 2`, chưa tới bước `3` (`payment`) lẫn bước `4` (`confirm`), nên `final_order = null` và `ledger_count = 0`.

| Trường theo dõi | Trạng thái ban đầu (`seed_state` / input) | Quỹ đạo chuẩn $W(x)$ *(liền mạch 1→2→3→4)* | Quỹ đạo `-P` (`k=1`) tại **`MR1`** *(chạy bù 3 bước: 1→2→3)* | Quỹ đạo `-P` (`k=2`) tại **`MR1`** *(chạy bù 2 bước: 1→2)* |
| :--- | :---: | :---: | :---: | :---: |
| `current_step` | `0` | **`4`** | **`3`** *(sai lệch)* | **`2`** *(sai lệch)* |
| `unordered_tags` | `[]` | **`["step_1", "step_2", "step_3", "step_4"]`** | **`["step_1", "step_2", "step_3"]`** *(thiếu `step_4`)* | **`["step_1", "step_2"]`** *(thiếu `step_3, 4`)* |
| `confirmed` *(trong `final_order`)* | `null` *(chưa tạo đơn)* | **`True`** | **`False`** *(chưa xác nhận)* | `null` *(chưa có `final_order`)* |
| `final_order` | `null` | **`{"confirmed": true, ..., "total_amount": 972.0}`** | `{"confirmed": false, ..., "total_amount": 972.0}` | **`null`** *(sai lệch)* |
| `ledger_count` / `ledger_entry_ids` *(sau `N3`)* | `0` / `[]` | **`1` / `["id_0"]`** | `1` / `["id_0"]` *(khớp)* | **`0` / `[]`** *(chưa thanh toán)* |
| `customer_balance` | `5183.0` *(đơn = `972.0`)* | **`4211.0`** | `4211.0` *(khớp)* | **`5183.0`** *(chưa trừ tiền)* |
| `inventory_stock` *(3 SKU tại `wh_1`)* | `{204:17, 858:16, 658:30}` | **`{204:17, 858:16, 658:26}`** | `{204:17, 858:16, 658:26}` *(khớp)* | **`{204:17, 858:16, 658:30}`** *(chưa trừ kho)* |
| **Kết quả đối chiếu với $W(x)$** | *(trước thực thi)* | *(mốc tham chiếu)* | **Sai lệch 3 trường (`confirmed`, `current_step`, `unordered_tags`; `killed = 1`)** | **Sai lệch 9 trường (gồm `final_order`, `current_step`, `unordered_tags`; `killed = 1`)** |
