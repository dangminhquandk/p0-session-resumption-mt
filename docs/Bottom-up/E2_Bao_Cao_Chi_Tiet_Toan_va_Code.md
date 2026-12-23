# Báo cáo Kỹ thuật Chi tiết Thực nghiệm E2 (RQ2): Từ Bài toán Phát hiện Lỗi, Mô hình Toán Đột biến đến Giải phẫu 100% Mã nguồn (Bottom-Up)

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.

---

## Mục lục

- [Chương 1. Bài toán Thực tế của E2 (RQ2)](#chương-1-bài-toán-thực-tế-của-e2-rq2)
  - [1.1. Vì sao hiệu chuẩn Golden SUT ở E1 phải được nối tiếp bằng đo chuẩn phát hiện lỗi ở E2?](#11-vì-sao-hiệu-chuẩn-golden-sut-ở-e1-phải-được-nối-tiếp-bằng-đo-chuẩn-phát-hiện-lỗi-ở-e2)
  - [1.2. Điểm mù cấu trúc của `B1` (E2E), `B2` (Surface-UI DLD) và `B4` (Đơn quan hệ `MR1`)](#12-điểm-mù-cấu-trúc-của-b1-e2e-b2-surface-ui-dld-và-b4-đơn-quan-hệ-mr1)
  - [1.3. Phân biệt rạch ròi: Đầu ra vận hành của Kiểm thử Biến hình vs. Điểm Đột biến (*Mutation Score*)](#13-phân-biệt-rạch-ròi-đầu-ra-vận-hành-của-kiểm-thử-biến-hình-vs-điểm-đột-biến-mutation-score)
  - [1.4. Câu hỏi Nghiên cứu RQ2](#14-câu-hỏi-nghiên-cứu-rq2)
- [Chương 2. Mô hình Toán học của Đột biến, Lịch Phân lớp `S1` & Kiểm định Thống kê](#chương-2-mô-hình-toán-học-của-đột-biến-lịch-phân-lớp-s1--kiểm-định-thống-kê)
  - [2.1. Tập mutant, witness độc lập và mutation score](#21-tập-mutant-witness-độc-lập-và-mutation-score)
  - [2.2. Toán học của Chiến lược Liệt kê Phân lớp Vòng tròn `S1` (*Stratified Cut-Class Round-Robin*)](#22-toán-học-của-chiến-lược-liệt-kê-phân-lớp-vòng-tròn-s1-stratified-cut-class-round-robin)
  - [2.3. Kiểm định ghép cặp và điểm phạt RTK](#23-kiểm-định-ghép-cặp-và-điểm-phạt-rtk)
- [Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code (Kiến trúc Bottom-Up)](#chương-3-chuyển-từ-đời-thực--toán-sang-mô-phỏng-bằng-code-kiến-trúc-bottom-up)
  - [3.1. Sơ đồ Kiến trúc Phụ thuộc 5 Tầng Bottom-Up (Từ Đáy Lên Đỉnh)](#31-sơ-đồ-kiến-trúc-phụ-thuộc-5-tầng-bottom-up-từ-đáy-lên-đỉnh)
  - [3.2. Bảng ánh xạ 1–1 từ Khái niệm Đời thực & Toán học sang Mã nguồn Python E2](#32-bảng-ánh-xạ-11-từ-khái-niệm-đời-thực--toán-học-sang-mã-nguồn-python-e2)
- [Chương 4. Chạy tay 3 Ca Mẫu Sống động (End-to-End Trace kèm Bảng Đối chiếu)](#chương-4-chạy-tay-3-ca-mẫu-sống-động-end-to-end-trace-kèm-bảng-đối-chiếu)
  - [4.1. Ca mẫu 1 — `M04_B` (Lỗ hổng chiếm quyền phiên `Identity Hijack` trên Workflow B: `B1/B2/B4` mù hoàn toàn vs. `MR3` bắt tại `run 4`)](#41-ca-mẫu-1--m04_b-lỗ-hổng-chiếm-quyền-phiên-identity-hijack-trên-workflow-b-b1b2b4-mù-hoàn-toàn-vs-mr3-bắt-tại-run-4)
  - [4.2. Ca mẫu 2 — `P05` (Sự cố Timeout Retry trừ tiền đúp SQLite trên Workflow B: `B2/B4` bỏ lọt vs. `MR4` bắt tại `run 7`)](#42-ca-mẫu-2--p05-sự-cố-timeout-retry-trừ-tiền-đúp-sqlite-trên-workflow-b-b2b4-bỏ-lọt-vs-mr4-bắt-tại-run-7)
  - [4.3. Ca mẫu 3 — `M15_A` (Giải tuần tự nhạy thứ tự khóa `P` trước `D` trên Workflow A: Duy nhất `MR5` bắt tại `run 17`)](#43-ca-mẫu-3--m15_a-giải-tuần-tự-nhạy-thứ-tự-khóa-p-trước-d-trên-workflow-a-duy-nhất-mr5-bắt-tại-run-17)
- [Chương 5. Giải phẫu mã nguồn và các mô-đun liên quan của E2 (Theo Thứ tự Bottom-Up Từ Đáy Lên Đỉnh)](#chương-5-giải-phẫu-mã-nguồn-và-các-mô-đun-liên-quan-của-e2-theo-thứ-tự-bottom-up-từ-đáy-lên-đỉnh)
  - [5.1. Tầng 1 (Đáy) — Khai báo & Các Toán tử Đột biến Bọc ngoài SUT (`mut/`)](#51-tầng-1-đáy--khai-báo--các-toán-tử-đột-biến-bọc-ngoài-sut-mut)
  - [5.2. Tầng 2 — Bộ Sinh Lịch Phân lớp S1 & Các Đối thủ Baselines (`gen/`, `base/`)](#52-tầng-2--bộ-sinh-lịch-phân-lớp-s1--các-đối-thủ-baselines-gen-base)
  - [5.3. Tầng 3 — Bộ Sàng lọc Mutant Tương đương & Kiểm chứng Witness (`mut/filter.py`)](#53-tầng-3--bộ-sàng-lọc-mutant-tương-đương--kiểm-chứng-witness-mutfilterpy)
  - [5.4. Tầng 4 — Thống kê Phi tham số & Vẽ Biểu đồ E2 (`exp/stats.py`, `exp/plots.py`)](#54-tầng-4--thống-kê-phi-tham-số--vẽ-biểu-đồ-e2-expstatspy-expplotspy)
  - [5.5. Tầng 5 (Đỉnh) — Nhạc trưởng Điều phối Thực nghiệm E2 (`exp/e2.py`)](#55-tầng-5-đỉnh--nhạc-trưởng-điều-phối-thực-nghiệm-e2-expe2py)
- [Kết quả E2 và cách đối chiếu với code hiện hành](#kết-quả-e2-và-cách-đối-chiếu-với-code-hiện-hành)
  - [Danh mục đầu ra](#danh-mục-đầu-ra)
  - [Khả năng phát hiện và chi phí](#khả-năng-phát-hiện-và-chi-phí)
  - [Ground truth và witness](#ground-truth-và-witness)
  - [Ablation và kiểm định](#ablation-và-kiểm-định)
  - [Lệnh tái lập](#lệnh-tái-lập)

## Chương 1. Bài toán Thực tế của E2 (RQ2)

### 1.1. Vì sao hiệu chuẩn Golden SUT ở E1 phải được nối tiếp bằng đo chuẩn phát hiện lỗi ở E2?

Trong [Thực nghiệm E1 (RQ1)](E1_Bao_Cao_Chi_Tiet_Toan_va_Code.md), chúng ta đã chạy bộ 5 quan hệ biến hình `MR1–MR5` hoàn toàn trên **bản cài đặt chuẩn (*Golden SUT*)** của hai quy trình số:
- **Workflow A** (Nộp hồ sơ dịch vụ công 5 bước có nhánh điều khiển `has_dependents` và kho bền vững `SubmissionStore`), và
- **Workflow B** (Đặt hàng & thanh toán kiểu TPC-C 4 bước có giao dịch nguyên tử trên sổ cái `SQLiteLedger`).

Kết quả E1 đã khóa chặt **tính lành mạnh (*soundness*)**: tại môi trường chuẩn hóa `N3` và mức nhiễu cơ sở `Z0`, cấu hình biên tối giản $B_k = (I_k, D_k, P_k, R_k)$ đạt tuyệt đối **`0` báo động giả**, giữ nguyên tính lũy đẳng hai bước $\mathrm{Restore} \circ \mathrm{Save}$ (`0/38` vi phạm — mở khóa tiền đề toán học để sử dụng quan hệ đa điểm cắt `MR2`), giảm hơn 60–72% dung lượng JSON so với `save-all`, và lộ đúng triệu chứng trực giao khi cố ý rút bỏ từng khối (`-I`, `-D`, `-P`, `-R`).

Tuy nhiên, trong kỹ thuật kiểm thử phần mềm, **không báo động giả trên hệ thống đúng mới chỉ là một nửa bài toán**: một bộ oracle rỗng (luôn trả về `pass`) cũng đạt `0` báo động giả! Câu hỏi sống còn tiếp theo ngoài đời thực là: **Khi lập trình viên mắc các lỗi cài đặt tinh vi trong cơ chế `Save/Restore`, bộ oracle có thực sự bắt được lỗi và chỉ trúng trường dữ liệu bị hỏng hay không?**

Ngoài thực tế sản xuất (ứng dụng ngân hàng, cổng hành chính công, ví điện tử, giỏ hàng thương mại điện tử), lỗi khôi phục phiên rất hiếm khi làm sập tiến trình (*crash / uncaught exception*). Thay vào đó, chúng gây ra **sai lệch trạng thái nghiệp vụ âm thầm (*silent business-state corruption*)**:
- Xoay màn hình điện thoại làm rơi mất mã băm tệp đính kèm hoặc đánh tụt số lượng đặt hàng về `0` do lệch tên khóa JSON giữa hai phiên bản schema (`qty` vs `quantity_str`).
- Người dùng đang điền dở trên điện thoại chuyển sang laptop thì bị từ chối khôi phục do khóa cứng `device_id`, hoặc tệ hơn: hệ thống quên đối chiếu chủ sở hữu `user_id` trong gói nháp, cho phép kẻ tấn công chiếm đoạt phiên giao dịch (*session/identity hijack*).
- Mạng chập chờn gây *timeout* ngay sau khi server đã chốt giao dịch; phiên khôi phục tự nối thêm hậu tố `_retry` hoặc sinh lại khóa `op_id` mới khiến cổng thanh toán **khấu trừ tiền khách hàng và trừ tồn kho 2 lần liên tiếp**.
- Trình lưu nháp trung gian xuất các khóa JSON theo thứ tự khác mặc định (`"P"` đứng trước `"D"`), kích hoạt lỗi phụ thuộc thứ tự nạp làm xóa trắng `email` hoặc `file_hash`.

Vì vậy, sau khi E1 đã hiệu chuẩn độ sạch của thước đo, **Thực nghiệm E2 (RQ2)** tiến hành cấy có kiểm soát **36 biến thể lỗi không xâm lấn** (lọc tương đương còn **34 mutant hợp lệ**) để đo lường khách quan năng lực phát hiện lỗi và định vị trường lỗi của bộ `MR1–MR5` trước các phương pháp kiểm thử truyền thống.

### 1.2. Điểm mù cấu trúc của `B1` (E2E), `B2` (Surface-UI DLD) và `B4` (Đơn quan hệ `MR1`)

Để đánh giá công bằng, E2 đối chiếu phương pháp đề xuất **`MR`** (`MR1–MR5` kết hợp chiến lược lập lịch phân lớp vòng tròn `S1`) với **4 phương pháp cơ sở (*baselines*)** đại diện cho 3 thực hành kiểm thử phổ biến nhất hiện nay dưới cùng ngân sách tối đa $B = 300$ lượt chạy/mutant:

| Phương pháp | Cơ chế vận hành ngoài thực tế | Điểm mù cấu trúc cốt lõi khiến bỏ lọt lỗi |
| :--- | :--- | :--- |
| **`B1` — Kiểm thử đầu–cuối không gián đoạn (*Uninterrupted End-to-End*)** | Đi thẳng từ bước 1 đến bước cuối không bao giờ dừng; so sánh trạng thái cuối $\mathrm{Obs}_{N_3}$ với đầu ra chuẩn kỳ vọng trên toàn bộ 50 bộ đầu vào. | **Không bao giờ chạm nhánh code `save` và `restore`**. Mọi lỗi chỉ phát sinh khi đóng băng/rã đông phiên đều vô hình 100% trước bộ test hồi quy E2E truyền thống. |
| **`B2` — Kiểm thử gián đoạn giao diện kiểu DLD (*Data-Loss-Detector Surface-UI Oracle*)** | Mô phỏng công cụ tìm mất dữ liệu vòng đời UI di động (như DLD / LiveDroid trên Android): chạy tới bước $k$, thực hiện `2` chu kỳ ngắt trung tính tại chỗ (`save` $\to$ `restore` $\to$ `save` $\to$ `restore`) trên **cùng người dùng & cùng thiết bị**, không chạy tiếp các bước sau, chỉ chụp và so sánh **giao diện bề mặt trên RAM client** (`observe_surface_ui`). | Mang **5 điểm mù cấu trúc**:<br/>1. *Mù kho bền vững server ($\Sigma$)*: Không đọc `SubmissionStore` hay `SQLiteLedger` $\Rightarrow$ lọt lỗi rò rỉ bút toán mồ côi `M16_B` và lỗi rỗng dòng hàng khi ghi DB `M14_B`.<br/>2. *Mù danh tính & đổi thiết bị*: Chỉ gọi `restore` bằng chính chủ trên thiết bị cũ $\Rightarrow$ lọt toàn bộ lỗi chiếm quyền phiên & khóa cứng thiết bị (`M04_A/B`, `M06_A/B`).<br/>3. *Mù phát lại tác động ngoài*: Không gọi `replay_effect` $\Rightarrow$ lọt sạch 8 lỗi xoay `op_id` / tắt dedupe gây nộp đúp & trừ tiền kép (`M05_A/B`, `M11_A/B`, `M12_A/B`, `P02`, `P05`).<br/>4. *Mù lỗi hậu khôi phục & xuyên bước*: Không đi nốt đến bước commit và chỉ lặp tại đúng một điểm cắt $k$ $\Rightarrow$ lọt lỗi mất xác thực bước 4 khi nộp (`M10_A`), chấp nhận phiên hết hạn lúc commit (`M20_A`), nháp cũ ở $k_1$ đè dữ liệu mới ở $k_2 > k_1$ (`M21_A`) và phiên zombie trừ tiền kép ở bước 3 (`P06`).<br/>5. *Mù thứ tự khóa JSON*: Luôn đọc khóa theo thứ tự từ điển cố định `["D","I","P","R"]` $\Rightarrow$ lọt `M15_A`. |
| **`B4` — Kiểm thử biến hình đơn quan hệ (*Single-Relation `MR1` + `S1`*)** | Cắt 1 lần theo lịch `S1`, khôi phục trên cùng chủ sở hữu, chạy hết các bước còn lại đến cuối quy trình và đối chiếu trạng thái bền vững $\mathrm{Obs}_{N_3}$ với quỹ đạo liền mạch $W(x)$. | Đã nhìn thấy kho bền vững server $\Sigma$ cho ca ngắt đơn, nhưng **thiếu 4 chiều bất biến còn lại**: tích lũy đa điểm cắt (`MR2`), cô lập danh tính & chuyển thiết bị (`MR3`), lũy đẳng khi retry tác động ngoài (`MR4`), và bất biến hoán vị thành phần biên (`MR5`). |

### 1.3. Phân biệt rạch ròi: Đầu ra vận hành của Kiểm thử Biến hình vs. Điểm Đột biến (*Mutation Score*)

Một điểm nền tảng cực kỳ quan trọng khi đọc báo cáo và bảo vệ luận văn là **không bao giờ đánh đồng "đầu ra của công cụ kiểm thử khi chạy thực tế" với "thước đo chấm điểm công cụ trong phòng thí nghiệm"**:

1. **Đầu ra vận hành (*Operational Metamorphic Output* — dùng ngoài đời khi KHÔNG biết code đúng hay sai):**
   Khi kiểm thử một hệ thống thực tế, ta không hề có "bản chuẩn vàng" bên cạnh. Khung kiểm thử biến hình tự chạy quỹ đạo liền mạch $W(x)$ và quỹ đạo có gián đoạn–khôi phục trên **chính phiên bản SUT đang kiểm thử**, chuẩn hóa về $\mathrm{Obs}_{N_3}$ và xuất ra bộ ba chẩn đoán cho từng lịch kiểm thử $\tau$:

   $$
   \mathrm{Out}_{\mathrm{MR}}(\mathrm{SUT}, \tau) = \bigl(\mathit{killed} \in \{0, 1\},\; \mathit{mr\_violated},\; \mathit{diff\_fields}\bigr)
   $$

   Ví dụ: `(1, "MR4", ["customer_balance", "inventory_stock", "ledger_count", "ledger_entry_ids", "order_id"])` hoặc `(1, "MR5", ["personal_info.email"])`. Lập trình viên nhận trực tiếp tên quan hệ bị gãy và **danh sách trường dữ liệu mức lá (`diff_fields`)** bị lệch để sửa bug ngay.

2. **Điểm đột biến (*Mutation Score / Kill Rate* — thước đo cấp meta trong thực nghiệm E2–E3):**
   Để chứng minh một cách khoa học rằng cơ chế phán quyết `Obs_N3 + diff_fields` của `MR` nhạy hơn `B1`, `B2`, `B4`, phòng thí nghiệm tạo ra $N_{\text{valid}} = 34$ bản SUT mang lỗi đã biết (*non-equivalent mutants*) và đo xem trong tối đa $B = 300$ lượt chạy, mỗi phương pháp bắt được bao nhiêu phần trăm số bản lỗi đó. Như vậy: **`Obs_N3` + `diff_fields` là cơ chế săn lỗi thực chiến của công cụ, còn `Mutation Score` là bài thi định lượng để chấm điểm các công cụ săn lỗi.**

### 1.4. Câu hỏi Nghiên cứu RQ2

> **RQ2:** *Dưới cùng ngân sách tối đa $B = 300$ lượt chạy trên mỗi đột biến không tương đương, bộ kiểm thử biến hình đa quan hệ **`MR` (`MR1–MR5` + lịch phân lớp vòng tròn `S1`)** có đạt tỷ lệ phát hiện lỗi (`kill_rate`) cao hơn có ý nghĩa thống kê ($p_{\text{Holm}} < 0.05$) và độ lớn hiệu ứng thực tiễn ($\hat{A}_{12} \ge 0.64$) so với `B1`, `B2` và `B4` hay không? Những lớp lỗi nào tạo nên khoảng cách lớn nhất? Mỗi quan hệ trong `MR2..MR5` đóng góp độc lập bao nhiêu khả năng bắt lỗi khi thực hiện cắt bỏ (leave-one-out ablation)? Và `diff_fields` có định vị chính xác 100% miền trường lỗi mức lá hay không?*

---

## Chương 2. Mô hình Toán học của Đột biến, Lịch Phân lớp `S1` & Kiểm định Thống kê

### 2.1. Tập mutant, witness độc lập và mutation score

Tương đương ngữ nghĩa nghĩa là mutant và bản gốc có cùng quan sát nghiệp vụ trên mọi đầu vào và quỹ đạo hợp lệ, không phải chỉ cùng qua các MR. Chạy 50 đầu vào không tìm được witness chưa đủ kết luận tương đương.

Oracle đặc tả dùng các hợp đồng CONT_1/2, AUTH, IDEMP và JSON cùng kết quả thuần hàm reference_observe. Seed screening là base_seed + 5100/5200 và seed đánh giá là base_seed + 2100/2200. Hai tập dùng seed khác nhau, không vì vậy mà được xem như bằng chứng độc lập hoàn hảo cho mọi nguồn thiên lệch.

Có witness độc lập thì mutant được giữ lại. Hai trường hợp M02_A_eq và M18_B_eq có lập luận ngữ nghĩa riêng và kiểm tra thêm 200 đầu vào. Trường hợp chưa có witness và chưa có lập luận tương đương bị báo chưa xác nhận, không tự động loại khỏi mẫu số.

Mutation score là số mutant được phương pháp phát hiện chia cho 34 mutant có lỗi đã xác nhận. Runs-to-kill là chỉ số lượt kiểm tra đầu tiên phát hiện lỗi. Một dòng runs.csv của mutant lưu kết quả tổng hợp đến lần phát hiện hoặc khi hết ngân sách.

### 2.2. Toán học của Chiến lược Liệt kê Phân lớp Vòng tròn `S1` (*Stratified Cut-Class Round-Robin*)

 Không gian tổ hợp của một phép kiểm thử biến hình trên quy trình số là tích Đề-các 3 chiều: **Đầu vào** $x_i \in \mathcal{X}_{\text{eval}}$ $\times$ **Quan hệ biến hình** $r \in \mathcal{R}_{\text{active}}$ $\times$ **Điểm cắt / Chuỗi điểm cắt** $C \subseteq \mathcal{K}(x_i)$. Nếu lấy mẫu ngẫu nhiên đều (như chiến lược `S2` ở E3) hoặc vét cạn hết 50 đầu vào cho `MR1` rồi mới sang `MR3`, ngân sách $B = 300$ lượt sẽ bị lãng phí nghiêm trọng hoặc rơi vào "vùng trễ" trước các lỗi danh tính/trùng lặp/thứ tự khóa.

Chiến lược **`S1`** giải bài toán bao phủ sớm bằng phép **liệt kê phân lớp theo 4 lớp ngữ nghĩa điểm cắt** $\mathcal{C}_{\text{canon}} = (\text{start}, \text{middle}, \text{pre-effect}, \text{post-commit})$ và **thứ tự ưu tiên quan hệ chuẩn**:

$$
\mathcal{R}_{\text{order}} = (\text{MR1},\; \text{MR3},\; \text{MR4},\; \text{MR2},\; \text{MR5})
$$

Với mỗi vòng quét $s = 0, 1, \dots$ và từng đầu vào $x_i$ ($i = 0, \dots, |\mathcal{X}_{\text{eval}}|-1$):
1. Phân hoạch tập điểm cắt hợp lệ $\mathcal{K}(x_i)$ thành các giỏ ngữ nghĩa $\mathcal{K}_c(x_i) = \{k \in \mathcal{K}(x_i) : \mathrm{class}(k) = c\}$ cho từng $c \in \mathcal{C}_{\text{canon}}$.
2. Duyệt vòng ngoài theo $r \in \mathcal{R}_{\text{active}}$ (đã sắp theo $\mathcal{R}_{\text{order}}$), vòng trong theo $c \in \mathcal{C}_{\text{canon}}$:
   - Nếu $\mathcal{K}_c(x_i) = \varnothing$ (ví dụ Workflow B không có lớp `middle` riêng, hoặc Workflow A khi `has_dependents = False` cũng có `middle = {3}` nhưng `has_dependents = True` có `middle = {2, 3}`), bỏ qua lớp rỗng.
   - Chọn ngẫu nhiên có hạt giống cố định $k_{\text{pri}} \sim \mathrm{Uniform}(\mathcal{K}_c(x_i))$.
   - Nếu $r \in \{\text{MR1}, \text{MR3}, \text{MR4}, \text{MR5}\}$: phát ra lịch cắt đơn $C = (k_{\text{pri}})$.
   - Nếu $r = \text{MR2}$: luân phiên độ dài chuỗi cắt $d_t \in \{2, 3\}$ theo bộ đếm chẵn/lẻ $t$ (`desired_len = 2 if t % 2 == 0 else 3`), lấy mẫu không hoàn lại $\min(d_t, |\mathcal{K}(x_i)|) - 1$ điểm cắt phụ từ $\mathcal{K}(x_i) \setminus \{k_{\text{pri}}\}$, rồi sắp xếp tăng dần $C = (k_{(1)} < \dots < k_{(l)})$ thỏa mãn tiền đề đơn điệu của `MR2`.

**Định lý bao phủ tức thời của `S1` ngay trên `input_idx = 0`:**
Chỉ mất tối đa $|\mathcal{R}_{\text{active}}| \times |\mathcal{C}_{\text{canon}}| \le 5 \times 4 = \mathbf{20}$ **lượt chạy trên Workflow A** (và $5 \times 3 = \mathbf{15}$ **lượt chạy trên Workflow B**), `S1` đảm bảo **100% cả 5 quan hệ biến hình VÀ 100% mọi lớp điểm cắt ngữ nghĩa hiện có của quy trình đều đã được thực thi ít nhất một lần**! Đây là lý do toán học trực tiếp giải thích vì sao `MR + S1` tiêu diệt toàn bộ 34/34 mutant của E2 với số lượt chạy tối đa chỉ là `17` runs (`Mean RTK = 5.24`, `Median RTK = 3.00`).

### 2.3. Kiểm định ghép cặp và điểm phạt RTK

E2 so cùng 34 mutant giữa MR và bốn baseline B1/B2/B4/B5. Với kill rate, mỗi mutant cho một cặp nhị phân. Exact McNemar dùng hai số cặp bất đồng b và c, tương ứng MR phát hiện mà baseline không phát hiện và trường hợp ngược lại. Không dùng Wilcoxon làm kiểm định chính cho kill rate.

Với tốc độ, dùng điểm số âm RTK khi phát hiện, còn chưa phát hiện gán điểm phạt -301. Đây là runs_to_kill_penalized. B1 thực tế chạy tối đa 50 đầu vào nên -301 không phải thời điểm kiểm duyệt thực tế của B1. Wilcoxon ghép cặp phân tích vector điểm số này, kèm CI và A12.

A12 tính trên các cặp chéo của hai vector, nên không đồng nhất với tỷ lệ chiến thắng trên các cặp cùng mutant. Holm được hiệu chỉnh riêng cho họ bốn so sánh kill rate và họ bốn so sánh điểm RTK. Ngưỡng A12 chính là 0,64. Kết luận phải xét đồng thời mức chênh lệch, CI, p-value và phạm vi tập mutant.

## Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code (Kiến trúc Bottom-Up)

### 3.1. Sơ đồ Kiến trúc Phụ thuộc 5 Tầng Bottom-Up (Từ Đáy Lên Đỉnh)

Để giữ tuyệt đối tính bất biến của tầng SUT đã hiệu chuẩn ở E1 (`sut/` không chứa bất kỳ một dòng `if mutant` nào và được khóa cứng bằng kiểm thử SHA-256), toàn bộ hệ thống E2 được lắp ghép theo **5 tầng phụ thuộc một chiều từ dưới lên trên**:

```mermaid
flowchart TD
A["36 mutant"] --> B["Oracle SPEC độc lập và lập luận tương đương"]
B --> C["34 mutant có lỗi"]
C --> D["MR/B1/B2/B4/B5 và bốn ablation"]
D --> E["316 dòng E2"]
E --> F["Kill rate McNemar, chi phí, RTK phạt"]
```

> [!NOTE]
> **Vì sao `mut/filter.py` nằm ở Tầng 3 (sau `base/baselines.py`) thay vì Tầng 1?**
> Nhìn vào dòng import thứ 10 của `mut/filter.py`: `from base.baselines import check_b1_end_to_end`. Bộ lọc tương đương cần gọi thử cả phép kiểm thử liền mạch `B1` lẫn `MR1–MR5` để tìm nhân chứng sai lệch đầu tiên. Nhờ đặt `mut/filter.py` ở **Tầng 3** sau khi đã giải phẫu xong Tầng 1 (`mut/registry`, `mut/operators`, `mut/patterns`) và Tầng 2 (`gen/schedules`, `base/baselines`), người đọc hiểu trọn vẹn 100% mọi hàm được gọi bên trong `mut/filter.py` ngay từ lần đọc đầu tiên!

### 3.2. Bảng ánh xạ 1–1 từ Khái niệm Đời thực & Toán học sang Mã nguồn Python E2

| Khái niệm thực tế / Ký hiệu toán học | Cơ chế mô phỏng cụ thể trong Python | File & Hàm/Lớp chịu trách nhiệm |
| :--- | :--- | :--- |
| Bản phần mềm bị lỗi nhưng không sửa code gốc `sut/` | Kế thừa lớp con (`class _M04BWorkflowB(WorkflowB)`) rồi tiêm qua cặp closure `(backend_factory, session_factory)` | [`../mut/operators.py`](../../mut/operators.py) (`_make_session_wrapper_factories`), [`../mut/patterns.py`](../../mut/patterns.py) |
| Lỗi cấu hình DB phía server tắt chống trùng `op_id` | Kế thừa `_NoDedupeSubmissionStore` / `_NoDedupeSQLiteLedger` ép `kwargs["dedupe_enabled"] = False` trong `backend_factory` | [`../mut/operators.py`](../../mut/operators.py) (`_make_m12_a_factories`, `_make_m12_b_factories`) |
| Bể 36 đột biến $\mathcal{M}$ gồm 8 lớp lỗi chuẩn | `FAULT_CLASSES` + 30 `MutantSpec` (`M01–M21`) + 6 `MutantSpec` (`P01–P06`) | [`../mut/registry.py`](../../mut/registry.py), [`../mut/filter.py`](../../mut/filter.py) (`get_all_mutants`) |
| Sàng lọc $\mathcal{M} \to \mathcal{M}_{\text{valid}}$ không rò rỉ dữ liệu đánh giá | Sinh 50 input tại `base_seed + 5100/5200`, quét nhân chứng `w(m)` rồi phát lại kiểm chứng 100% trước khi đánh giá ở `base_seed + 2100/2200` | [`../mut/filter.py`](../../mut/filter.py) (`find_witness_for_mutant`, `verify_manifest_witnesses`, `screen_all_mutants`) |
| Lịch liệt kê phân lớp vòng tròn `S1` | Vòng lặp 4 tầng `sweep -> input -> MR1..MR5 -> start..post-commit` sinh `InterruptionSchedule` | [`../gen/schedules.py`](../../gen/schedules.py) (`generate_s1_schedules`) |
| Đối thủ `B1` (E2E không ngắt) | So sánh `run_continuous` của Golden SUT và Mutant SUT trên 50 input đầu–cuối | [`../base/baselines.py`](../../base/baselines.py) (`check_b1_end_to_end`) |
| Đối thủ `B2` (DLD 2 lần ngắt tại chỗ soi RAM UI) | Chạy tới `cut_k`, `2× (save -> restore)` cùng user/device, đối chiếu `observe_surface_ui` trước và sau | [`../base/baselines.py`](../../base/baselines.py) (`check_b2_dld_style`) |
| Đối thủ `B4` & Cắt bỏ `MR_no_MR2..5` | Khóa từ điển `CONFIG_ACTIVE_MRS` truyền tập con `active_mrs` vào cùng bộ chạy dừng sớm `evaluate_config_on_target` | [`../base/baselines.py`](../../base/baselines.py) (`CONFIG_ACTIVE_MRS`, `evaluate_config_on_target`) |
| Định vị lỗi mức trường lá $\Delta_{\text{leaf}}$ | Đối chiếu `o_mr.diff_fields` với tiền tố/tên trường của từng lớp lỗi trong `_EXPECTED_LOCALIZATION_SPEC` | [`../exp/e2.py`](../../exp/e2.py) (`_EXPECTED_LOCALIZATION_SPEC`, `run_e2`) |
| Exact McNemar / Wilcoxon + $\hat{A}_{12}$ + Holm & chặn phải `-301` | Vector `-runs_to_kill` (hoặc `-(budget+1) = -301.0`), gọi `wilcoxon_paired`, `vargha_delaney_a12`, `holm_step_down` | [`../exp/stats.py`](../../exp/stats.py), [`../exp/e2.py`](../../exp/e2.py) |

---

## Chương 4. Chạy tay 3 Ca Mẫu Sống động (End-to-End Trace kèm Bảng Đối chiếu)

Toàn bộ số liệu dưới đây là **dữ liệu thật 100%** trích xuất trực tiếp khi chạy trên tập đầu vào đánh giá chính thức của E2 (`base_seed = 20261207` trong [`../configs/freeze.yaml`](../../configs/freeze.yaml) $\Rightarrow$ `wf_seeds["A"] = 20263307`, `wf_seeds["B"] = 20263407`, ngân sách $B = 300$ runs).

### 4.1. Ca mẫu 1 — `M04_B` (Lỗ hổng chiếm quyền phiên `Identity Hijack` trên Workflow B: `B1/B2/B4` mù hoàn toàn vs. `MR3` bắt tại `run 4`)

- **Bản chất lỗi trong `_M04BWorkflowB` (`mut/operators.py`, ):**
  Trước khi gọi `super.restore(patched, user_id, device_id)`, bản đột biến sao sâu `snapshot` rồi âm thầm gán đè `patched["I"]["user_id"] = user_id` (biến định danh chủ sở hữu trong bản nháp thành định danh của chính kẻ đang gọi `restore`!). Hậu quả là chốt chặn `if identity.get("user_id") != user_id: return False` trong `WorkflowB.restore` bị vô hiệu hóa hoàn toàn.

- **Đầu vào thực tế `inputs_b[0]` (`seed = 20263407`):**
  - Chủ phiên thật: `user_id = "user_b_0_4742"`, thiết bị chính `"dev_b_0_primary_958"`, thiết bị phụ `"dev_b_0_alt_495"`.
  - Người dùng lạ (dùng để thử xâm nhập ở nhánh (b) của `MR3`): `other_user_id = "user_b_other_0_3396"`, thiết bị `"dev_b_other_0_444"`.
  - Giao dịch: khách `"cust_0_4753"` (số dư đầu `10138.0`), kho `"wh_1"`, giỏ hàng 3 mặt hàng tổng tiền `4×182 + 1×133 + 5×197 = 1846.0`.

- **Truy vết từng lượt chạy trên các phương pháp:**
  1. **`B1` (`50` runs, `killed = 0`):** Chạy liền mạch 4 bước không qua `restore` $\Rightarrow$ số dư cuối `8292.0` khớp hệt Golden SUT trên cả 50 đầu vào.
  2. **`B2` (`300` runs cạn ngân sách, `killed = 0`):** Ngắt 2 lần tại chỗ nhưng chỉ truyền `user_id = "user_b_0_4742"`. Ghi đè `"user_b_0_4742"` lên chính `"user_b_0_4742"` không đổi gì cả; UI bề mặt khớp 100%.
  3. **`B4` (`300` runs cạn ngân sách, `killed = 0`):** Chỉ bật `MR1` (khôi phục bởi chính chủ `"user_b_0_4742"`), đi hết bước 4 vẫn ra đúng đơn hàng của chính chủ $\Rightarrow$ bỏ lọt hoàn toàn sau 300 lượt chạy.
  4. **`MR` (`killed = 1` ngay tại `runs_to_kill = 4`):**
     Trên Workflow B chỉ có 3 lớp cắt hợp lệ (`start` [`k=1`], `pre-effect` [`k=2`], `post-commit` [`k=3`]). Lịch `S1` trên `inputs_b[0]` chạy:
     - `run 1` (`MR1`, `k=1`), `run 2` (`MR1`, `k=2`), `run 3` (`MR1`, `k=3`): đều dùng chính chủ $\Rightarrow$ `killed = 0`.
     - **`run 4`** (`schedule_id = "s1_B_mr3_s0_r003_in0"`, `MR3`, `k=1`, lớp `start`):
       - Nhánh (a): khôi phục cùng chủ `"user_b_0_4742"` sang thiết bị phụ `"dev_b_0_alt_495"` $\rightarrow$ thành công và sổ cái cuối khớp $W(x)$.
       - Nhánh (b): tạo phiên mới và gọi `sut_post_b.restore(snap_b, "user_b_other_0_3396", "dev_b_other_0_444")`. Do `_M04BWorkflowB` sửa trộm `patched["I"]["user_id"] = "user_b_other_0_3396"`, hàm trả về **`True`** thay vì từ chối `False`! `check_mr3` lập tức phán quyết `killed = 1`, `mr_violated = "MR3"`, `diff_fields = ["cross_user_restore_allowed"]` và **dừng sớm ngay tại lượt thứ 4**!

| Tiêu chí đối chiếu | Bản chuẩn Golden (`MR3`, `k=1`) | `B1` *(E2E)* | `B2` *(DLD Surface-UI)* | `B4` *(Chỉ `MR1`)* | **`MR`** *(`S1` — `run 4`: `MR3`, `k=1`)* |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Người gọi `restore` được kiểm tra | Chính chủ & Người lạ | *(không gọi)* | Chỉ chính chủ | Chỉ chính chủ | Chính chủ (nhánh a) & **Người lạ `user_b_other_0_3396`** (nhánh b) |
| Kết quả `restore` với `other_user_id` | **`False`** *(chặn đúng)* | — | — | — | **`True`** *(bị chiếm quyền phiên!)* |
| Tổng số lượt chạy tiêu tốn (`runs_executed`) | `1` | `50` | `300` *(cạn trần)* | `300` *(cạn trần)* | **`4`** *(dừng sớm ngay lập tức)* |
| Phán quyết & Định vị (`diff_fields`) | `killed = 0`, `[]` | `killed = 0` | `killed = 0` | `killed = 0` | **`killed = 1`**, `["cross_user_restore_allowed"]` |

---

### 4.2. Ca mẫu 2 — `P05` (Sự cố Timeout Retry trừ tiền đúp SQLite trên Workflow B: `B2/B4` bỏ lọt vs. `MR4` bắt tại `run 7`)

- **Bản chất lỗi trong `_P05WorkflowB` (`mut/patterns.py`, ):**
  Tái hiện lỗi cổng thanh toán rất hay gặp ngoài thực tế: `save` và `restore` vẫn truyền đúng `self.op_id = "op_B_0000"`, nhưng khi xảy ra *timeout retry* trên một phiên đã từng khôi phục (`self.session_seq > 0`), hàm `replay_effect` lại tự gắn thêm hậu tố `op_id=f"{self.op_id}_timeout_retry"` thay vì dùng lại khóa lũy đẳng gốc.

```mermaid
sequenceDiagram
    participant Pre as sut_pre (seq=0, op_B_0000)
    participant DB as SQLiteLedger (chung)
    participant Post as sut_post (seq=1, op_B_0000)

    Pre->>Pre: Bước 1 (k=1, start): chọn cust_0_4753, wh_1 -> save(1)
    Pre->>Post: restore(snap, user_b_0_4742, dev_b_0_primary_958)
    Post->>DB: Bước 2 & Bước 3: commit_payment(op_B_0000, 1846.0)
    Note over DB: ord_0001, led_0001 | balance = 10138 - 1846 = 8292.0<br/>stock(188,947,903) = {49, 36, 21}
    Post->>DB: Bước 4: confirm_order(op_B_0000) -> confirmed=True
    Note over DB: Tại điểm này B4 (MR1) dừng lại: mọi con số khớp 100% W(x)!
    Post->>DB: Run 7 (MR4) gọi sut_post.replay_effect (session_seq=1 > 0)
    Note over Post,DB: P05 tự đổi khóa thành 'op_B_0000_timeout_retry'!<br/>SQLite tra WHERE op_id='op_B_0000_timeout_retry' -> CHƯA TỒN TẠI!<br/>Tạo tiếp ord_0002, led_0002 & TRỪ TIỀN + TRỪ KHO LẦN 2!<br/>balance = 6446.0, stock = {45, 31, 20}, ledger_count = 2!
```

- **Truy vết định lượng trên `inputs_b[0]` (`seed = 20263407`):**
  - Khởi tạo `seed_state`: `cust_0_4753` có `balance = 10138.0`; tồn kho `wh_1` gồm 3 mặt hàng `item_0_0_188: 53`, `item_0_1_947: 41`, `item_0_2_903: 22`. Đơn hàng đặt `4×182.0 + 1×133.0 + 5×197.0 = 1846.0`.
  - **`B2` (`300` runs, `killed = 0`) & `B4` (`300` runs, `killed = 0`):** `B2` chỉ soi RAM UI và không gọi `replay_effect`; `B4` có đọc SQLite nhưng dừng ngay sau bước 4 (lúc chưa retry, số dư vẫn đang là `8292.0` đúng như $W(x)$!).
  - **`MR` (`killed = 1` ngay tại `runs_to_kill = 7`):** Lịch `S1` đi qua `MR1` (`runs 1..3`) và `MR3` (`runs 4..6` — đều `0` lỗi vì `MR3` cũng không gọi `replay_effect`), rồi bước vào lượt **`MR4` đầu tiên tại `run 7`** (`schedule_id = "s1_B_mr4_s0_r006_in0"`, `cut_k = 1`, lớp `start`). Ngay khi `check_mr4` gọi `sut_post.replay_effect`, bút toán trùng `led_0002` và đơn trùng `ord_0002` xuất hiện, đánh sập số dư xuống `6446.0`!

| Trường quan sát (`Obs_N3`) | Đầu kỳ (`seed_state`) | Quỹ đạo chuẩn $W(x)$ | `B2` *(Surface-UI)* | `B4` *(`MR1`, không retry)* | **`MR`** *(`run 7`: `MR4`, `k=1`, sau retry)* |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ledger_count` | `0` | **`1`** | *(mù — không có trên UI)* | `1` *(khớp)* | **`2`** *(LỆCH!)* |
| `ledger_entry_ids` *(sau `N3`)* | `[]` | **`["id_0"]`** | *(mù — không có trên UI)* | `["id_0"]` *(khớp)* | **`["id_0", "id_1"]`** *(LỆCH!)* |
| `order_id` *(sau `N3`)* | `""` | **`"id_1"`** | *(mù — không có trên UI)* | `"id_1"` *(khớp)* | **`"id_2"`** *(LỆCH — do sinh `ord_0002`!)* |
| `customer_balance` | `10138.0` | **`8292.0`** | *(mù — không có trên UI)* | `8292.0` *(khớp)* | **`6446.0`** *(LỆCH — trừ đúp `-1846.0`!)* |
| `inventory_stock` *(188, 947, 903)* | `{53, 41, 22}` | **`{49, 36, 21}`** | *(mù — không có trên UI)* | `{49, 36, 21}` *(khớp)* | **`{45, 31, 20}`** *(LỆCH — trừ kho đúp!)* |
| **Phán quyết & Tổng runs** | — | *(tham chiếu)* | `killed = 0` (`300` runs) | `killed = 0` (`300` runs) | **`killed = 1` tại `run 7`** *(định vị đủ 5 trường)* |

---

### 4.3. Ca mẫu 3 — `M15_A` (Giải tuần tự nhạy thứ tự khóa `P` trước `D` trên Workflow A: Duy nhất `MR5` bắt tại `run 17`)

- **Bản chất lỗi trong `_M15AWorkflowA` (`mut/operators.py`, ):**
  Bộ nạp `restore` lấy danh sách thứ tự khóa cấp gốc `keys = list(snapshot.keys)`. Nếu gói JSON truyền vào có khối tiến trình `"P"` xuất hiện **trước** khối dữ liệu `"D"` (`keys.index("P") < keys.index("D")`), bộ giải tuần tự khóa sớm liên kết bước đã hoàn thành và xóa rỗng `self.email = ""` (nếu `1 in self.completed_steps`) cùng `self.file_hash = ""` (nếu `3 in self.completed_steps`).

- **Vì sao `B1`, `B2`, `B4` và cả `MR_no_MR5` (`MR1+MR2+MR3+MR4`) đều mù tuyệt đối suốt `300` lượt chạy?**
  Trong `WorkflowSUT.json_roundtrip` (`sut/base.py`), hàm `json.dumps(obj, sort_keys=True)` **luôn sắp xếp khóa theo bảng chữ cái `["D", "I", "P", "R"]`**, nghĩa là `keys.index("D") == 0 < keys.index("P") == 2` luôn đúng 100% trong mọi lần gọi `save` thông thường! Không một số lượng lượt chạy ngẫu nhiên nào của `B2`, `B4` hay `MR1..MR4` có thể lật ngược thứ tự `"P"` lên trước `"D"`.

- **Cách `MR5` kết hợp lịch `S1` tóm gọn tại `runs_to_kill = 17` và định vị đúng trường lá `personal_info.email`:**
  - Đầu vào `inputs_a[0]` (`seed = 20263307`): người nộp `"Hoang Tuan"`, `email = "tuan.hoang.0.36@example.edu"`, `has_dependents = True` (nên có đủ **4 lớp cắt** trên Workflow A: `start` [`k=1`], `middle` [`k in {2,3}`], `pre-effect` [`k=4`], `post-commit` [`k=5`]).
  - Trên `inputs_a[0]`, lịch `S1` phân bổ cực kỳ đều đặn:
    - `runs 1..4`: 4 lớp cắt của `MR1` (`keys = ["D","I","P","R"]` $\rightarrow$ `0` lỗi).
    - `runs 5..8`: 4 lớp cắt của `MR3` (`keys = ["D","I","P","R"]` $\rightarrow$ `0` lỗi).
    - `runs 9..12`: 4 lớp cắt của `MR4` (`keys = ["D","I","P","R"]` $\rightarrow$ `0` lỗi).
    - `runs 13..16`: 4 lớp cắt của `MR2` (`keys = ["D","I","P","R"]` $\rightarrow$ `0` lỗi).
    - **`run 17`** (`schedule_id = "s1_A_mr5_s0_r016_in0"`, `MR5`, `cut_k = 1`, lớp `start`):
      Hàm `check_mr5` gọi `reorder_boundary_snapshot(snap)` hoán vị thứ tự khối sang **`["R", "P", "I", "D"]`** (`sort_keys=False`), khiến `keys.index("P") == 1 < keys.index("D") == 3`! Ngay khi `restore` chạy tại `cut_k = 1` (`completed_steps = [1]`), `self.email` bị xóa trắng thành `""`. Phiên chạy tiếp các bước `2 → 3 → 4 → 5` (bước 3 chạy sau khi khôi phục nên `file_hash` vẫn được tính đúng) và nộp hồ sơ xuống `SubmissionStore`. Cuối bước 5, `diff_normalized_obs` mở hộp `final_record.personal_info` và chỉ thẳng trường lá duy nhất bị hỏng: **`["personal_info.email"]`**!

| Cấu hình kiểm thử | Thứ tự khóa gốc trong `snapshot` | `personal_info.email` đã lưu DB | `file_hash` đã lưu DB | Tổng runs | Phán quyết & Định vị lá (`diff_fields`) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Quỹ đạo chuẩn $W(x)$** | *(không qua `restore`)* | `"tuan.hoang.0.36@example.edu"` | `"9714103fc8c5..."` | `1` | *(mốc tham chiếu)* |
| **`B2`, `B4`, `MR_no_MR5`** | `["D", "I", "P", "R"]` *(`D` trước `P`)* | `"tuan.hoang.0.36@example.edu"` | `"9714103fc8c5..."` | `300` | **`killed = 0`** *(bỏ lọt 100%)* |
| **`MR` (`run 17`: `MR5`, `k=1`)** | **`["R", "P", "I", "D"]`** *(`P` trước `D`!)* | **`""`** *(bị xóa trắng!)* | `"9714103fc8c5..."` | **`17`** | **`killed = 1`**, `["personal_info.email"]` |
| *(Tham chiếu: `MR5` nếu cắt ở `k=3`)* | **`["R", "P", "I", "D"]`** *(`P` trước `D`!)* | **`""`** *(bị xóa trắng!)* | **`""`** *(bị xóa trắng!)* | *(1 run lẻ)* | **`killed = 1`**, `["file_hash", "personal_info.email"]` |

---
## Chương 5. Giải phẫu mã nguồn và các mô-đun liên quan của E2 (Theo Thứ tự Bottom-Up Từ Đáy Lên Đỉnh)

Chương này chép lại **các khối mã nguồn nguyên bản (không bỏ sót, không tóm tắt bất kỳ một dòng nào)** của toàn bộ **11 file cốt lõi** thực thi Thực nghiệm E2 (tổng cộng **2.616 dòng mã nguồn**), kèm giải thích chi tiết từng dòng / từng khối lệnh và hộp phân tích thiết kế *Vì sao viết như vậy?*.

Để bảo đảm người đọc hiểu thấu từ gốc lên ngọn mà không bao giờ vấp phải lời gọi hàm chưa được định nghĩa, thứ tự giải phẫu tuân thủ nghiêm ngặt **5 tầng phụ thuộc Bottom-Up**:

| Thứ tự đọc | Tầng kiến trúc | Tệp mã nguồn & Phạm vi dòng | Số dòng | Phụ thuộc vào |
| :---: | :--- | :--- | :---: | :--- |
| **File 1** | Tầng 1 (Đáy) | [`../mut/registry.py`](../../mut/registry.py)  | `33` | Nền E1 (`mr/relations.py`) |
| **File 2** | Tầng 1 (Đáy) | [`../mut/operators.py`](../../mut/operators.py)  | `734` | Nền E1 (`sut/*`) + File 1 |
| **File 3** | Tầng 1 (Đáy) | [`../mut/patterns.py`](../../mut/patterns.py)  | `150` | Nền E1 (`sut/*`) + File 1, File 2 |
| **File 4** | Tầng 2 | [`../gen/schedules.py`](../../gen/schedules.py) — Phần `S1`  | `116` | Nền E1 (`gen/cuts.py`) |
| **File 5** | Tầng 2 | [`../base/baselines.py`](../../base/baselines.py)  | `421` | Nền E1 (`mr/*`, `gen/cuts.py`) + File 4 |
| **File 6** | Tầng 2 | [`../base/__init__.py`](../../base/__init__.py)  | `19` | File 5 |
| **File 7** | Tầng 3 | [`../mut/filter.py`](../../mut/filter.py)  | `313` | File 1, 2, 3 + File 5 (`check_b1_end_to_end`) |
| **File 8** | Tầng 3 | [`../mut/__init__.py`](../../mut/__init__.py)  | `24` | File 1, 2, 3, 7 |
| **File 9** | Tầng 4 | [`../exp/stats.py`](../../exp/stats.py)  | `122` | Thư viện chuẩn `math`, `scipy.stats` |
| **File 10** | Tầng 4 | [`../exp/plots.py`](../../exp/plots.py) — Phần E2  | `97` | `matplotlib`, `numpy` |
| **File 11** | Tầng 5 (Đỉnh) | [`../exp/e2.py`](../../exp/e2.py)  | `587` | Hợp lưu toàn bộ File 1–10 + `exp/schema.py` |
| **Tổng** | **5 Tầng** | **11 file thực thi E2** | **2.616** | *(Kế thừa 12 file nền E1 = 3.629 dòng)* |

---

### 5.1. Tầng 1 (Đáy) — Khai báo & Các Toán tử Đột biến Bọc ngoài SUT (`mut/`)


#### Đặc tả thuần hàm trước các bộ chạy

sut/reference.py tính kết quả dự kiến từ dữ liệu đầu vào, không gọi run_continuous và không dùng kết quả golden làm đáp án. Workflow B dùng seed_state khi có, rồi fallback theo initial_balance/initial_stock. Nhánh fallback phải giữ metadata tồn kho gốc. Ca tồn kho 200, mua 2 phải ra 198. Observer này dùng N3 để loại ID/token/thời gian môi trường.


##### Trích mã nguồn mô-đun

[sut/reference.py L1–L135](../../sut/reference.py#L1-L135)


```python
   1: """Independent pure-function reference models for Workflows A and B."""
   2:
   3: from __future__ import annotations
   4:
   5: import hashlib
   6: from typing import Any
   7:
   8:
   9: def _lookup_step(input_data: dict[str, Any], step_idx: int) -> dict[str, Any]:
  10:     steps = input_data.get("steps", {})
  11:     if step_idx in steps:
  12:         return steps[step_idx]
  13:     return steps.get(str(step_idx), {})
  14:
  15:
  16: def reference_workflow_a(input_data: dict[str, Any]) -> dict[str, Any]:
  17:     """Compute expected raw observation for Workflow A directly from input rules."""
  18:     s1 = _lookup_step(input_data, 1)
  19:     s2 = _lookup_step(input_data, 2)
  20:     s3 = _lookup_step(input_data, 3)
  21:     s4 = _lookup_step(input_data, 4)
  22:
  23:     has_s1 = "has_dependents" in s1
  24:     has_dependents = bool(s1["has_dependents"]) if has_s1 else False
  25:     if "has_dependents" in input_data and bool(input_data["has_dependents"]) != has_dependents:
  26:         raise ValueError("Inconsistent has_dependents between input_data and steps[1]")
  27:     raw_deps = s2.get("dependents", []) if has_dependents else []
  28:     dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
  29:
  30:     if "raw_content" in s3:
  31:         file_hash = hashlib.sha256(str(s3["raw_content"]).encode("utf-8")).hexdigest()
  32:     elif "file_hash" in s3:
  33:         file_hash = str(s3["file_hash"])
  34:     else:
  35:         file_hash = hashlib.sha256(b"").hexdigest()
  36:
  37:     completed = [1, 2, 3, 4, 5] if has_dependents else [1, 3, 4, 5]
  38:
  39:     return {
  40:         "final_record": {
  41:             "personal_info": {
  42:                 "full_name": str(s1.get("full_name", "")),
  43:                 "email": str(s1.get("email", "")),
  44:                 "national_id": str(s1.get("national_id", "")),
  45:                 "has_dependents": has_dependents,
  46:             },
  47:             "dependents": dependents,
  48:             "attachment_name": str(s3.get("attachment_name", "")),
  49:             "file_hash": file_hash,
  50:             "declared": bool(s4.get("declared", True)),
  51:             "owner": str(input_data["user_id"]),
  52:         },
  53:         "current_step": 5,
  54:         "submitted_count": 1,
  55:         "record_id": "rec_ref_0001",
  56:         "submission_ids": ["rec_ref_0001"],
  57:         "timestamps": [],
  58:         "session_token": "",
  59:         "nonce": "",
  60:         "unordered_tags": [f"step_{s}" for s in completed],
  61:     }
  62:
  63:
  64: def reference_workflow_b(input_data: dict[str, Any]) -> dict[str, Any]:
  65:     """Compute expected raw observation for Workflow B directly from TPC-C order rules."""
  66:     s1 = _lookup_step(input_data, 1)
  67:     s2 = _lookup_step(input_data, 2)
  68:     seed_src = input_data.get("seed_state", input_data)
  69:
  70:     customer_id = str(s1.get("customer_id", ""))
  71:     warehouse_id = str(s1.get("warehouse_id", ""))
  72:     items = [
  73:         {
  74:             "item_id": str(it["item_id"]),
  75:             "qty": int(it["qty"]),
  76:             "unit_price": float(it["unit_price"]),
  77:         }
  78:         for it in s2.get("items", [])
  79:     ]
  80:     total_amount = round(sum(it["qty"] * it["unit_price"] for it in items), 2)
  81:
  82:     initial_balance = float(input_data.get("initial_balance", s1.get("balance", 10000.0)))
  83:     for cust in seed_src.get("customers", []):
  84:         if str(cust["customer_id"]) == customer_id:
  85:             initial_balance = float(cust.get("balance", 10000.0))
  86:             break
  87:     expected_balance = round(initial_balance - total_amount, 2)
  88:
  89:     qty_by_item: dict[str, int] = {}
  90:     for it in items:
  91:         qty_by_item[it["item_id"]] = qty_by_item.get(it["item_id"], 0) + it["qty"]
  92:
  93:     inventory_stock: dict[str, int] = {}
  94:     for inv in seed_src.get("inventory", []):
  95:         if str(inv["warehouse_id"]) == warehouse_id:
  96:             iid = str(inv["item_id"])
  97:             inventory_stock[iid] = int(inv.get("stock", 100)) - qty_by_item.get(iid, 0)
  98:     for it in s2.get("items", []):
  99:         iid = str(it["item_id"])
 100:         if iid not in inventory_stock:
 101:             base_stock = int(it.get("initial_stock", it.get("stock", 100)))
 102:             inventory_stock[iid] = base_stock - qty_by_item[iid]
 103:
 104:     sorted_stock = {iid: inventory_stock[iid] for iid in sorted(inventory_stock)}
 105:
 106:     return {
 107:         "final_order": {
 108:             "customer_id": customer_id,
 109:             "warehouse_id": warehouse_id,
 110:             "items": items,
 111:             "total_amount": total_amount,
 112:             "confirmed": True,
 113:             "owner": str(input_data["user_id"]),
 114:         },
 115:         "current_step": 4,
 116:         "ledger_count": 1,
 117:         "customer_balance": expected_balance,
 118:         "inventory_stock": sorted_stock,
 119:         "order_id": "ord_ref_0001",
 120:         "invoice_no": "inv_ref_0001",
 121:         "ledger_entry_ids": ["led_ref_0001"],
 122:         "timestamps": [],
 123:         "session_token": "",
 124:         "nonce": "",
 125:         "unordered_tags": ["step_1", "step_2", "step_3", "step_4"],
 126:     }
 127:
 128:
 129: def reference_observe(workflow_id: str, input_data: dict[str, Any]) -> dict[str, Any]:
 130:     """Dispatch reference observation computation for workflow ``A`` or ``B``."""
 131:     if workflow_id == "A":
 132:         return reference_workflow_a(input_data)
 133:     if workflow_id == "B":
 134:         return reference_workflow_b(input_data)
 135:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
```

#### File 1: `mut/registry.py` (33 dòng)

Liên kết nguồn: [`../mut/registry.py`](../../mut/registry.py)

[Nguồn hiện hành mut/registry.py L1–L33](../../mut/registry.py#L1-L33)


```python
   1: """Shared mutant specification and fault-class registry (non-invasive wrappers over sut/)."""
   2:
   3: from __future__ import annotations
   4:
   5: from dataclasses import dataclass
   6: from typing import Callable
   7:
   8: from mr.relations import BackendFactory, SessionFactory
   9:
  10: FAULT_CLASSES: tuple[str, ...] = (
  11:     "data_loss",
  12:     "identity",
  13:     "step_offset",
  14:     "multiplicity",
  15:     "dependency_connectivity",
  16:     "control_dependence",
  17:     "schema_expiry_atomicity",
  18:     "pattern_based",
  19: )
  20:
  21:
  22: @dataclass(frozen=True)
  23: class MutantSpec:
  24:     """Metadata and factory constructor for a single workflow mutant."""
  25:
  26:     mutant_id: str
  27:     operator_id: str
  28:     workflow: str
  29:     fault_class: str
  30:     expected_mrs: tuple[str, ...]
  31:     description: str
  32:     make_factories: Callable[[], tuple[BackendFactory, SessionFactory]]
  33:     is_equivalent_candidate: bool = False
```
**Giải thích từng dòng:**

- : Docstring khẳng định nguyên tắc thiết kế cốt lõi: toàn bộ đột biến chỉ là lớp bọc không xâm lấn bên ngoài `sut/` (*non-invasive wrappers over `sut/`*). Bật `from __future__ import annotations`, import `dataclass`, `Callable`, và hai bí danh kiểu hàm khởi tạo `BackendFactory`, `SessionFactory` đã định nghĩa trong `mr/relations.py` ở E1.
- ** (`FAULT_CLASSES`)**: Tuple hằng bất biến liệt kê đúng thứ tự chuẩn của **8 lớp lỗi** trong E2:
  1. `"data_loss"` (mất/cắt cụt dữ liệu biểu mẫu hoặc giỏ hàng khi `Save`),
  2. `"identity"` (chiếm quyền phiên, gán nhầm chủ sở hữu, khóa cứng thiết bị, tự xoay `op_id`),
  3. `"step_offset"` (trượt con trỏ bước lùi/tiến/reset hoặc bỏ qua xác thực hậu khôi phục),
  4. `"multiplicity"` (nhân bản tác động ngoài khi retry, tắt dedupe DB, nhân đôi dòng hàng qua nhiều lần lưu),
  5. `"dependency_connectivity"` (đứt tham chiếu dòng hàng khi commit DB, nhạy thứ tự khóa `P`/`D`, rò rỉ bút toán mồ côi),
  6. `"control_dependence"` (rơi cờ điều khiển nhánh `has_dependents` trong khối `P`),
  7. `"schema_expiry_atomicity"` (lệch tên trường v1/v2, lưu nửa chừng không nguyên tử, chấp nhận snapshot hết hạn, nháp cũ đè nháp mới),
  8. `"pattern_based"` (6 mẫu sự cố thực chiến `P01–P06` ngoài đời).
- ** (`class MutantSpec`)**: Dataclass bất biến (`frozen=True`) đóng gói hồ sơ hoàn chỉnh của một phiên bản đột biến:
  - `mutant_id` : mã định danh duy nhất của mutant (ví dụ `"M01_A1"`, `"M04_B"`, `"P05"`).
  - `operator_id` : mã toán tử gốc (`"M01"`..`"M21"`, `"P01"`..`"P06"`). Một toán tử có thể sinh nhiều mutant trên các trường hoặc quy trình khác nhau (như `M01` sinh `M01_A1`, `M01_A2`, `M01_A3`; `M04` sinh `M04_A`, `M04_B`).
  - `workflow` : quy trình mục tiêu (`"A"` hoặc `"B"`).
  - `fault_class` : một trong 8 nhãn thuộc `FAULT_CLASSES`.
  - `expected_mrs` : tuple các quan hệ biến hình được thiết kế lý thuyết để bắt lỗi này (ví dụ `("MR1", "MR2")`, `("MR3",)`, `("MR4",)`).
  - `description` : câu mô tả ngắn gọn cơ chế lỗi ghi thẳng vào `tables/mutants_manifest.csv`.
  - `make_factories` : hàm không tham số trả về cặp `(BackendFactory, SessionFactory)` mới tinh để tiêm vào các bộ kiểm tra mà không chia sẻ trạng thái tĩnh giữa các ca chạy.
  - `is_equivalent_candidate` : cờ boolean mặc định `False`; chỉ bật `True` trên 2 ứng viên kiểm tra năng lực lọc tương đương (`M02_A_eq`, `M18_B_eq`).

> [!TIP]
> **Vì sao viết như vậy?**
> Tách `mut/registry.py` thành một tệp lá độc lập chỉ 33 dòng giúp phá vỡ hoàn toàn nguy cơ import vòng tròn (*circular import*): cả `mut/operators.py`, `mut/patterns.py`, `mut/filter.py` lẫn `exp/e2.py` đều import `MutantSpec` và `FAULT_CLASSES` từ đây. Đồng thời, việc dùng `make_factories: Callable[[], tuple[BackendFactory, SessionFactory]]` thay vì lưu sẵn object SUT trong `MutantSpec` đảm bảo `MutantSpec` hoàn toàn bất biến (`frozen=True`), an toàn tuyệt đối khi chạy lặp qua 30 hạt giống hoặc gọi phát lại nhân chứng nhiều lần.

---

#### File 2: `mut/operators.py` (734 dòng)

Liên kết nguồn: [`../mut/operators.py`](../../mut/operators.py)

Tệp này cài đặt toàn bộ **30 đột biến có hệ thống** trải khắp 21 toán tử `M01–M21` trên 7 lớp lỗi lý thuyết đầu tiên. Ta chia tệp thành **9 phần liên tiếp ** khớp đúng cấu trúc từng lớp lỗi.

##### Phần 2A : Import & Nhà máy Tiêm Phụ thuộc Không xâm lấn `_make_session_wrapper_factories`

[Nguồn hiện hành mut/operators.py L1–L55](../../mut/operators.py#L1-L55)


```python
   1: """Generated mutation operators M01-M21 implemented strictly via subclasses/wrappers."""
   2:
   3: from __future__ import annotations
   4:
   5: import copy
   6: from typing import Any
   7:
   8: import sut as sut_pkg
   9: from mr.relations import BackendFactory, SessionFactory
  10: from mut.registry import MutantSpec
  11: from sut.base import BoundaryFlags
  12: from sut.clock import FakeClock
  13: from sut.sqlite_ledger import SQLiteLedger
  14: from sut.workflow_a import SubmissionStore, WorkflowA
  15: from sut.workflow_b import WorkflowB
  16:
  17:
  18: def _make_session_wrapper_factories(
  19:     target_wf: str,
  20:     mutant_cls: type[WorkflowA] | type[WorkflowB],
  21: ) -> tuple[BackendFactory, SessionFactory]:
  22:     """Build (backend_factory, session_factory) instantiating ``mutant_cls`` for ``target_wf``."""
  23:
  24:     def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
  25:         return sut_pkg.create_backend(workflow_id, input_data, clock)
  26:
  27:     def session_factory(
  28:         workflow_id: str,
  29:         backend: Any,
  30:         clock: FakeClock,
  31:         user_id: str,
  32:         device_id: str,
  33:         session_seq: int = 0,
  34:     ) -> Any:
  35:         if workflow_id == target_wf:
  36:             if target_wf == "A":
  37:                 return mutant_cls(
  38:                     store=backend,
  39:                     clock=clock,
  40:                     user_id=user_id,
  41:                     device_id=device_id,
  42:                     session_seq=session_seq,
  43:                 )
  44:             return mutant_cls(
  45:                 ledger=backend,
  46:                 clock=clock,
  47:                 user_id=user_id,
  48:                 device_id=device_id,
  49:                 session_seq=session_seq,
  50:             )
  51:         return sut_pkg.create_session(workflow_id, backend, clock, user_id, device_id, session_seq)
  52:
  53:     return backend_factory, session_factory
  54:
  55:
```
**Giải thích từng dòng:**

- : Import `copy` (dùng `deepcopy` khi đột biến cần biến đổi bản sao `snapshot` mà không làm bẩn dict của caller), `Any`, gói gốc `import sut as sut_pkg` (để gọi `create_backend` và `create_session` chuẩn của E1), các kiểu `BackendFactory`, `SessionFactory`, `MutantSpec`, `BoundaryFlags`, `FakeClock`, và 3 lớp SUT gốc `SQLiteLedger`, `SubmissionStore`, `WorkflowA`, `WorkflowB`.
- ** (`_make_session_wrapper_factories`)**: Hàm bậc cao nhận tên quy trình mục tiêu `target_wf` (`"A"` hoặc `"B"`) và lớp con đột biến `mutant_cls` (kế thừa từ `WorkflowA` hoặc `WorkflowB`), trả về cặp hàm nhà máy `(backend_factory, session_factory)`.
- ** (`backend_factory`)**: Giữ nguyên kho lưu trữ chuẩn bằng cách ủy quyền thẳng sang `sut_pkg.create_backend(workflow_id, input_data, clock)` (`SubmissionStore` cho A, hoặc `SQLiteLedger` đã nạp sẵn `seed_state` khách hàng/tồn kho cho B).
- ** (`session_factory`)**:
  - : Nếu `workflow_id == target_wf`, thay vì khởi tạo `WorkflowA` hay `WorkflowB` gốc, hàm khởi tạo trực tiếp `mutant_cls(...)` với đúng chữ ký tham số từ khóa (`store=backend, ...` cho `"A"` ở ; `ledger=backend, ...` cho `"B"` ở ), truyền nguyên vẹn `clock`, `user_id`, `device_id`, `session_seq`.
  - : Nếu gọi cho quy trình khác `target_wf`, quay về `sut_pkg.create_session(...)` chuẩn.
- : Trả về bộ đôi `(backend_factory, session_factory)`.

> [!TIP]
> **Vì sao viết như vậy?**
> Đây là mẫu thiết kế **Non-Invasive Subclass + Factory Injection** cực kỳ sạch:
> 1. Toàn bộ 6 file trong thư mục `sut/` được giữ sạch 100% không một vết cắt sửa (bài kiểm thử `test_no_wall_clock_global_random_or_sut_pollution` quét mã nguồn xác nhận `sut/` không bao giờ import `mut`).
> 2. Khi truyền `session_factory` này vào `check_mr1..5`, **cả quỹ đạo liền mạch $W(x)$ lẫn quỹ đạo gián đoạn–khôi phục (`sut_pre` với `session_seq=0` và `sut_post` với `session_seq>=1`) đều chạy trên cùng `mutant_cls`** — mô phỏng trung thực 100% bối cảnh kiểm thử hộp đen ngoài đời thực khi ta chỉ có trong tay duy nhất bản phần mềm đang mang bug!

##### Phần 2B : Lớp lỗi 1 — `data_loss` (`M01_A1`, `M01_A2`, `M01_A3`, `M02_A`, `M02_A_eq`, `M03_B`)

[Nguồn hiện hành mut/operators.py L56–L112](../../mut/operators.py#L56-L112)


```python
  56: # ---------------------------------------------------------------------------
  57: # Class 1: Data loss (M01, M02, M03)
  58: # ---------------------------------------------------------------------------
  59:
  60:
  61: class _M01A1WorkflowA(WorkflowA):
  62:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  63:         snap = super().save(cut_k, flags)
  64:         if "D" in snap:
  65:             snap["D"]["email"] = ""
  66:         return snap
  67:
  68:
  69: class _M01A2WorkflowA(WorkflowA):
  70:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  71:         snap = super().save(cut_k, flags)
  72:         if "D" in snap:
  73:             snap["D"]["dependents"] = []
  74:         return snap
  75:
  76:
  77: class _M01A3WorkflowA(WorkflowA):
  78:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  79:         snap = super().save(cut_k, flags)
  80:         if "D" in snap:
  81:             snap["D"]["file_hash"] = ""
  82:         return snap
  83:
  84:
  85: class _M02AWorkflowA(WorkflowA):
  86:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  87:         snap = super().save(cut_k, flags)
  88:         if "D" in snap:
  89:             snap["D"]["attachment_name"] = str(snap["D"].get("attachment_name", ""))[:4]
  90:             snap["D"]["file_hash"] = str(snap["D"].get("file_hash", ""))[:8]
  91:         return snap
  92:
  93:
  94: class _M02AEqWorkflowA(WorkflowA):
  95:     """Equivalent candidate: drops raw upload buffer in save_all() only while preserving B_k."""
  96:
  97:     def save_all(self) -> dict[str, Any]:
  98:         payload = super().save_all()
  99:         if "ui_buffers" in payload and "raw_attachment_buffer" in payload["ui_buffers"]:
 100:             payload["ui_buffers"]["raw_attachment_buffer"] = ""
 101:         return payload
 102:
 103:
 104: class _M03BWorkflowB(WorkflowB):
 105:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 106:         snap = super().save(cut_k, flags)
 107:         if "D" in snap:
 108:             snap["D"]["items"] = []
 109:             snap["D"]["total_amount"] = 0.0
 110:         return snap
 111:
 112:
```
**Giải thích từng dòng:**

- : Tiêu đề phân vùng Lớp 1 — Mất hoặc cắt cụt dữ liệu nghiệp vụ (`M01`, `M02`, `M03`).
- ** (`_M01A1WorkflowA` — `M01_A1`)**: Kế thừa `WorkflowA`, ghi đè `save`. Gọi `super.save(cut_k, flags)` để lấy gói biên chuẩn `snap`, sau đó nếu khối `"D"` có mặt thì xóa trắng `snap["D"]["email"] = ""`. Khi cắt tại bất kỳ bước nào $k \in \{1,2,3,4\}$ trước lúc nộp, phiên khôi phục sẽ nộp hồ sơ thiếu email (`diff_fields = ["personal_info.email"]`).
- ** (`_M01A2WorkflowA` — `M01_A2`)**: Khi `save`, xóa rỗng danh sách người phụ thuộc `snap["D"]["dependents"] = []`. Chỉ phát lộ trên những đầu vào có `has_dependents = True` và cắt sau bước 2 trở đi ($k \in \{2,3,4\}$).
- ** (`_M01A3WorkflowA` — `M01_A3`)**: Khi `save`, xóa rỗng mã băm tệp đính kèm `snap["D"]["file_hash"] = ""`. Phát lộ khi cắt tại $k \in \{3, 4\}$ (sau khi bước 3 đã tính SHA-256 nhưng trước khi bước 5 ghi xuống `SubmissionStore`).
- ** (`_M02AWorkflowA` — `M02_A`)**: Mô phỏng lỗi tràn/cắt cụt độ dài cột chuỗi khi lưu nháp: cắt `attachment_name` chỉ còn 4 ký tự đầu (`[:4]`, ví dụ `"dossier_0_1468.pdf"` thành `"doss"`) và cắt `file_hash` 64 ký tự hex xuống còn 8 ký tự đầu (`[:8]`).
- ** (`_M02AEqWorkflowA` — ứng viên tương đương `M02_A_eq`)**: Ghi đè `save_all` (chứ **không** đụng vào `save`), xóa rỗng `payload["ui_buffers"]["raw_attachment_buffer"] = ""`. Vì giao thức khôi phục thực sự chỉ truyền $B_k$ sinh từ `save` (nơi `file_hash` trong `D` vẫn còn nguyên vẹn), còn `save_all` chỉ phục vụ phép đo dung lượng tham chiếu ở E1, hành vi $\mathrm{Obs}_{N_3}$ của `_M02AEqWorkflowA` đồng nhất 100% với bản chuẩn trên mọi đầu vào!
- ** (`_M03BWorkflowB` — `M03_B`)**: Trên Workflow B, ghi đè `save` làm rơi toàn bộ giỏ hàng: đặt `snap["D"]["items"] = []` và `snap["D"]["total_amount"] = 0.0`. Khi cắt ở `k = 2` (`pre-effect`), bước 3 thanh toán `0.0` đồng cho giỏ hàng rỗng, làm lệch đồng thời `customer_balance`, `inventory_stock`, `items` và `total_amount`.

> [!TIP]
> **Vì sao viết như vậy?**
> Tất cả các lớp con `M01–M03` đều gọi `snap = super.save(cut_k, flags)` trước rồi mới biến đổi trên `snap`. Vì `super.save` đã đi qua `self.json_roundtrip(...)`, dict `snap` trả về hoàn toàn độc lập với bộ nhớ RAM của `sut_pre` — nghĩa là đột biến chỉ làm hỏng đúng **gói dữ liệu truyền qua ranh giới lưu trữ** mà không làm hỏng giả tạo trạng thái sống của phiên cũ trước khi tắt.

##### Phần 2C : Lớp lỗi 2 — `identity` (`M04_A`, `M04_B`, `M05_A`, `M05_B`, `M06_A`, `M06_B`)

[Nguồn hiện hành mut/operators.py L113–L165](../../mut/operators.py#L113-L165)


```python
 113: # ---------------------------------------------------------------------------
 114: # Class 2: Identity (M04, M05, M06)
 115: # ---------------------------------------------------------------------------
 116:
 117:
 118: class _M04AWorkflowA(WorkflowA):
 119:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 120:         orig_device = snapshot.get("I", {}).get("device_id") if "I" in snapshot else None
 121:         ok = super().restore(snapshot, user_id, device_id)
 122:         if ok and orig_device is not None and device_id != orig_device:
 123:             self.user_id = f"wrong_{device_id}"
 124:         return ok
 125:
 126:
 127: class _M04BWorkflowB(WorkflowB):
 128:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 129:         patched = copy.deepcopy(snapshot)
 130:         if "I" in patched and isinstance(patched["I"], dict):
 131:             patched["I"]["user_id"] = user_id
 132:         return super().restore(patched, user_id, device_id)
 133:
 134:
 135: class _M05AWorkflowA(WorkflowA):
 136:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 137:         ok = super().restore(snapshot, user_id, device_id)
 138:         if ok:
 139:             self.op_id = f"{self.op_id}_regen_{self.session_seq}"
 140:         return ok
 141:
 142:
 143: class _M05BWorkflowB(WorkflowB):
 144:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 145:         ok = super().restore(snapshot, user_id, device_id)
 146:         if ok:
 147:             self.op_id = f"{self.op_id}_regen_{self.session_seq}"
 148:         return ok
 149:
 150:
 151: class _M06AWorkflowA(WorkflowA):
 152:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 153:         patched = copy.deepcopy(snapshot)
 154:         if "I" in patched and isinstance(patched["I"], dict):
 155:             patched["I"]["user_id"] = user_id
 156:         return super().restore(patched, user_id, device_id)
 157:
 158:
 159: class _M06BWorkflowB(WorkflowB):
 160:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 161:         if "I" in snapshot and snapshot["I"].get("device_id") != device_id:
 162:             return False
 163:         return super().restore(snapshot, user_id, device_id)
 164:
 165:
```
**Giải thích từng dòng:**

- : Tiêu đề phân vùng Lớp 2 — Sai lệch danh tính, quyền sở hữu, thiết bị và khóa phiên giao dịch (`M04`, `M05`, `M06`).
- ** (`_M04AWorkflowA` — `M04_A`)**: Đọc `orig_device = snapshot.get("I", {}).get("device_id")` trước khi gọi `super.restore(...)`. Nếu khôi phục thành công (`ok == True`) trên một **thiết bị khác thiết bị gốc** (`device_id != orig_device` — đúng kịch bản nhánh (a) chuyển thiết bị của `MR3`!), mutant gán nhầm chủ sở hữu phiên thành `self.user_id = f"wrong_{device_id}"`. Khi phiên chạy tới bước 5 nộp hồ sơ, trường `owner` trong bản ghi lưu DB bị lệch khỏi `user_id` thật!
- ** (`_M04BWorkflowB` — `M04_B`)**: Tạo bản sao sâu `patched = copy.deepcopy(snapshot)`, rồi ép `patched["I"]["user_id"] = user_id` (biến chủ sở hữu trong gói nháp thành người đang gọi `restore`) trước khi gọi `super.restore(...)`. Kẻ lạ `other_user_id` ở nhánh (b) của `MR3` lập tức vượt qua chốt chặn xác thực và chiếm đoạt phiên thanh toán (`cross_user_restore_allowed`).
- ** (`_M05AWorkflowA` — `M05_A`) &  (`_M05BWorkflowB` — `M05_B`)**: Sau khi `super.restore(...)` nạp lại đúng `self.op_id` gốc từ khối `"R"`, hai mutant này lại tự ý sinh khóa mới bằng cách nối hậu tố `self.op_id = f"{self.op_id}_regen_{self.session_seq}"` (trên cả A và B). Nếu ngắt trước khi commit ($k < 5$ ở A, $k < 3$ ở B), phiên mới commit lần đầu bằng khóa `..._regen_1` và nếu `replay_effect` cũng dùng `..._regen_1` thì vẫn dedupe được; **nhưng khi ngắt ở điểm `post-commit` ($k=5$ ở A, $k=3$ ở B)**, giao dịch đầu đã ghi DB bằng `op_A_0000` / `op_B_0000`, nên khi `MR4` gọi `replay_effect` trên phiên khôi phục mang khóa `..._regen_1`, DB tưởng giao dịch mới tinh và **nộp hồ sơ lần 2 / trừ tiền lần 2**!
- ** (`_M06AWorkflowA` — `M06_A`)**: Bỏ qua kiểm tra quyền sở hữu trên Workflow A bằng cơ chế ghi đè `patched["I"]["user_id"] = user_id` tương tự lỗ hổng ủy quyền không xác thực chủ phiên.
- ** (`_M06BWorkflowB` — `M06_B`)**: Lỗi chiều ngược lại trên Workflow B — **khóa cứng thiết bị quá mức (*over-restrictive device lock*)**: kiểm tra `if "I" in snapshot and snapshot["I"].get("device_id") != device_id: return False`. Khi chính chủ đổi từ điện thoại sang laptop ở nhánh (a) của `MR3` (`alt_device_id != device_id`), `restore` từ chối sai quy định và bị `MR3` bắt ngay với `diff_fields = ["alt_device_restore_rejected"]`.

> [!TIP]
> **Vì sao viết như vậy?**
> Nhóm 6 mutant Lớp 2 này phơi bày trọn vẹn hai mặt đối xứng của an toàn danh tính phiên số: vừa kiểm tra **tính bảo mật** (chặn người lạ `u' != u` ở `M04_B`, `M06_A`), vừa kiểm tra **tính liên tục đa thiết bị** (cho phép chính chủ `u` trên `d' != d` và giữ đúng `owner` ở `M04_A`, `M06_B`), vừa kiểm tra **tính bất biến của định danh giao dịch `op_id`** qua ranh giới `post-commit` (`M05_A`, `M05_B`). Không một công cụ chỉ test trên cùng user/cùng device không retry nào (`B1`, `B2`, `B4`) bắt nổi dù chỉ 1 trong 6 lỗi này (`0/6 = 0%`), trong khi `MR` bắt trọn `6/6 = 100%`!

##### Phần 2D : Lớp lỗi 3 — `step_offset` (`M07_A`, `M08_A`, `M09_B`, `M10_A`)

[Nguồn hiện hành mut/operators.py L166–L213](../../mut/operators.py#L166-L213)


```python
 166: # ---------------------------------------------------------------------------
 167: # Class 3: Step offset / post-restore validation (M07, M08, M09, M10)
 168: # ---------------------------------------------------------------------------
 169:
 170:
 171: class _M07AWorkflowA(WorkflowA):
 172:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 173:         ok = super().restore(snapshot, user_id, device_id)
 174:         if ok and self.current_step >= 1:
 175:             self.current_step -= 1
 176:             self.completed_steps = [s for s in self.completed_steps if s <= self.current_step]
 177:         return ok
 178:
 179:
 180: class _M08AWorkflowA(WorkflowA):
 181:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 182:         ok = super().restore(snapshot, user_id, device_id)
 183:         if ok:
 184:             self.current_step = min(5, self.current_step + 1)
 185:         return ok
 186:
 187:
 188: class _M09BWorkflowB(WorkflowB):
 189:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 190:         ok = super().restore(snapshot, user_id, device_id)
 191:         if ok and self.current_step >= 1:
 192:             self.current_step = 1
 193:             self.completed_steps = [1]
 194:         return ok
 195:
 196:
 197: class _M10AWorkflowA(WorkflowA):
 198:     def __init__(self, *args: Any, **kwargs: Any) -> None:
 199:         super().__init__(*args, **kwargs)
 200:         self._resumed_unvalidated = False
 201:
 202:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 203:         ok = super().restore(snapshot, user_id, device_id)
 204:         if ok:
 205:             self._resumed_unvalidated = True
 206:         return ok
 207:
 208:     def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
 209:         if step_idx == 5 and self._resumed_unvalidated and "step_4" not in self._validation_cache:
 210:             self.declared = False
 211:         return super().run_step(step_idx, payload, op_id=op_id)
 212:
 213:
```
**Giải thích từng dòng:**

- : Tiêu đề phân vùng Lớp 3 — Trượt con trỏ tiến trình và bỏ sót kiểm tra hợp lệ hậu khôi phục (`M07`, `M08`, `M09`, `M10`).
- ** (`_M07AWorkflowA` — `M07_A`)**: Sau khi `restore`, nếu `self.current_step >= 1`, mutant trừ lùi con trỏ bước đi 1 (`self.current_step -= 1`, ví dụ lệch chỉ số `0-based` vs `1-based` khi lưu/nạp!) và lọc `self.completed_steps` chỉ giữ các bước `<= self.current_step`. Hệ quả: khi `_run_remaining_steps` chạy đúng số bước còn lại $m - j$, phiên bị hụt mất 1 bước ở cuối và dừng ở bước 4 mà **chưa kịp chạy bước 5 `submit`** (`submitted_count = 0`, `final_record = None`)!
- ** (`_M08AWorkflowA` — `M08_A`)**: Sau khi `restore`, cộng nhảy cóc con trỏ bước lên 1 (`self.current_step = min(5, self.current_step + 1)`). Khi cắt tại `k = 1` (với `has_dependents = True`), `current_step` nhảy lên `2` nên `get_next_step` trả về `3`, **bỏ qua không bao giờ thực thi bước 2 nhập người phụ thuộc** (`dependents = []`, thiếu `"step_2"` trong `unordered_tags`)!
- ** (`_M09BWorkflowB` — `M09_B`)**: Sau khi `restore` từ bất kỳ bước $k \ge 1$ nào trên Workflow B, mutant ép con trỏ quay về màn hình đầu tiên `self.current_step = 1` và `self.completed_steps = [1]`. Nếu cắt ở `k = 2` (còn 2 bước còn lại), phiên chạy lại bước 2 và bước 3 nhưng hụt bước 4 `confirm` (`confirmed = False`, `current_step = 3`).
- ** (`_M10AWorkflowA` — `M10_A`)**: Mô phỏng lỗi phụ thuộc ngầm vào bộ đệm RAM `_validation_cache`:
  - : Khởi tạo cờ `self._resumed_unvalidated = False` và bật thành `True` ngay khi phiên được `restore`.
  - : Trong `WorkflowA` chuẩn, `_validation_cache` là trạng thái tạm trên RAM không đưa vào $B_k$. Nếu cắt tại `k = 4` (ngay sau bước `declaration` cam kết `declared = True`, trước bước `5` `submit`), phiên mới `sut_post` có `self.declared == True` (nạp từ `D`), nhưng `self._validation_cache` mới tinh nên **không có khóa `"step_4"`**! Khi chạy bước 5 (`step_idx == 5`), `_M10AWorkflowA` thấy thiếu `"step_4"` trong cache liền âm thầm hạ `self.declared = False` trước khi ghi hồ sơ xuống DB!

> [!TIP]
> **Vì sao viết như vậy?**
> Hãy để ý sự khác biệt tinh tế ở `M10_A`: tại thời điểm vừa `restore` xong ở `cut_k = 4`, biến `self.declared` trên RAM vẫn đang là `True` — nên công cụ `B2` (chỉ soi `observe_surface_ui` ngay sau `restore` mà không chạy tiếp bước 5) thấy UI khớp 100% và **bỏ lọt hoàn toàn `M10_A`**! Chỉ khi thực thi nốt bước 5 đến điểm chốt DB như `MR1` (`MR` và `B4`), lỗi hạ `declared = False` mới phát nổ trên bản ghi cuối cùng.

##### Phần 2E : Lớp lỗi 4 — `multiplicity` (`M11_A`, `M11_B`, `M12_A`, `M12_B`, `M13_B`)

[Nguồn hiện hành mut/operators.py L214–L310](../../mut/operators.py#L214-L310)


```python
 214: # ---------------------------------------------------------------------------
 215: # Class 4: Multiplicity (M11, M12, M13)
 216: # ---------------------------------------------------------------------------
 217:
 218:
 219: class _M11AWorkflowA(WorkflowA):
 220:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 221:         ok = super().restore(snapshot, user_id, device_id)
 222:         if ok:
 223:             self.effect_committed = False
 224:         return ok
 225:
 226:     def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
 227:         if op_id is None and self.session_seq > 0 and not self.effect_committed:
 228:             return super().replay_effect(op_id=f"{self.op_id}_retry")
 229:         return super().replay_effect(op_id=op_id)
 230:
 231:
 232: class _M11BWorkflowB(WorkflowB):
 233:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 234:         ok = super().restore(snapshot, user_id, device_id)
 235:         if ok:
 236:             self.effect_committed = False
 237:         return ok
 238:
 239:     def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
 240:         if op_id is None and self.session_seq > 0 and not self.effect_committed:
 241:             return super().replay_effect(op_id=f"{self.op_id}_retry")
 242:         return super().replay_effect(op_id=op_id)
 243:
 244:
 245: class _NoDedupeSubmissionStore(SubmissionStore):
 246:     def submit(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
 247:         kwargs["dedupe_enabled"] = False
 248:         return super().submit(*args, **kwargs)
 249:
 250:
 251: def _make_m12_a_factories() -> tuple[BackendFactory, SessionFactory]:
 252:     def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
 253:         if workflow_id == "A":
 254:             del input_data, clock
 255:             return _NoDedupeSubmissionStore()
 256:         return sut_pkg.create_backend(workflow_id, input_data, clock)
 257:
 258:     return backend_factory, sut_pkg.create_session
 259:
 260:
 261: class _NoDedupeSQLiteLedger(SQLiteLedger):
 262:     def commit_payment(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
 263:         kwargs["dedupe_enabled"] = False
 264:         return super().commit_payment(*args, **kwargs)
 265:
 266:
 267: def _make_m12_b_factories() -> tuple[BackendFactory, SessionFactory]:
 268:     def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
 269:         if workflow_id == "B":
 270:             gold = sut_pkg.create_backend("B", input_data, clock)
 271:             mutant_ledger = _NoDedupeSQLiteLedger()
 272:             # Copy seeded customers & inventory from golden helper
 273:             seed_src = input_data.get("seed_state", input_data)
 274:             snap_seed = gold.get_snapshot(
 275:                 seed_src["customers"][0]["customer_id"],
 276:                 seed_src["inventory"][0]["warehouse_id"],
 277:             )
 278:             gold.close()
 279:             for cust in seed_src.get("customers", []):
 280:                 mutant_ledger.seed_customer(
 281:                     customer_id=str(cust["customer_id"]),
 282:                     balance=float(cust.get("balance", 10000.0)),
 283:                     name=str(cust.get("name", "")),
 284:                     credit_limit=float(cust.get("credit_limit", 10000.0)),
 285:                 )
 286:             for inv in seed_src.get("inventory", []):
 287:                 mutant_ledger.seed_item(
 288:                     warehouse_id=str(inv["warehouse_id"]),
 289:                     item_id=str(inv["item_id"]),
 290:                     stock=int(inv.get("stock", 100)),
 291:                     unit_price=float(inv.get("unit_price", 10.0)),
 292:                     item_name=str(inv.get("item_name", "")),
 293:                 )
 294:             del snap_seed
 295:             return mutant_ledger
 296:         return sut_pkg.create_backend(workflow_id, input_data, clock)
 297:
 298:     return backend_factory, sut_pkg.create_session
 299:
 300:
 301: class _M13BWorkflowB(WorkflowB):
 302:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 303:         snap = super().save(cut_k, flags)
 304:         if self.session_seq >= 1 and "D" in snap and snap["D"].get("items"):
 305:             dup_items = copy.deepcopy(snap["D"]["items"])
 306:             snap["D"]["items"] = snap["D"]["items"] + dup_items
 307:             snap["D"]["total_amount"] = round(float(snap["D"]["total_amount"]) * 2.0, 2)
 308:         return snap
 309:
 310:
```
**Giải thích từng dòng:**

- : Tiêu đề phân vùng Lớp 4 — Nhân bản tác động ngoài và nhân đôi dữ liệu tích lũy (`M11`, `M12`, `M13`).
- ** (`_M11AWorkflowA` — `M11_A`) &  (`_M11BWorkflowB` — `M11_B`)**:
  - Khi `restore`, cả hai mutant đều xóa cờ biên lai `self.effect_committed = False` (làm phiên quên mất rằng giao dịch đã từng được chốt trước khi sập!).
  - Khi `replay_effect` được gọi với `op_id is None` trên phiên đã khôi phục (`self.session_seq > 0`), nếu thấy `not self.effect_committed`, mutant gửi lại yêu cầu với khóa biến tướng `f"{self.op_id}_retry"`.
  - Hệ quả: nếu cắt ở `post-commit` (`k = 5` ở A, `k = 3` ở B — không còn bước `run_step` nào chạy thêm sau `restore` để bật lại `effect_committed = True`), lời gọi `replay_effect` của `MR4` đi vào nhánh `not self.effect_committed` và bắn khóa `_retry` xuống DB, gây nộp đúp hồ sơ (A) hoặc trừ tiền đúp SQLite (B)!
- ** (`_NoDedupeSubmissionStore` & `_make_m12_a_factories` — `M12_A`)**:
  - : Lớp con kế thừa `SubmissionStore`, ghi đè `submit` ép cứng `kwargs["dedupe_enabled"] = False` trước khi gọi `super.submit(...)`.
  - : Hàm nhà máy riêng cho `M12_A`: thay `backend_factory` bằng hàm trả về `_NoDedupeSubmissionStore` khi `workflow_id == "A"`, còn `session_factory` giữ nguyên `sut_pkg.create_session` chuẩn. Khi `MR4` gọi `replay_effect` tại bất kỳ điểm cắt nào, dù client gửi đúng `op_A_0000` cũ, server vẫn chèn thêm bản ghi `rec_0002` trùng lặp!
- ** (`_NoDedupeSQLiteLedger` & `_make_m12_b_factories` — `M12_B`)**:
  - : Lớp con kế thừa `SQLiteLedger`, ghi đè `commit_payment` ép `kwargs["dedupe_enabled"] = False`.
  - : Hàm nhà máy riêng cho `M12_B` khi `workflow_id == "B"`: tạo một ledger vàng tạm `gold` (,  kiểm tra đọc snapshot khởi tạo rồi đóng kết nối SQLite `gold.close` ngay để không rò rỉ tài nguyên), khởi tạo `mutant_ledger = _NoDedupeSQLiteLedger` , rồi chép toàn bộ danh sách khách hàng (`seed_customer`, ) và danh mục tồn kho (`seed_item`, ) từ `input_data["seed_state"]` sang `mutant_ledger`. Nhờ đó `M12_B` có trạng thái ban đầu giống hệt bản vàng nhưng tắt khử trùng lặp `op_id` ở tầng giao dịch SQLite.
- ** (`_M13BWorkflowB` — `M13_B`)**: Lỗi tích lũy qua nhiều lần lưu liên tiếp: trong `save`, nếu phiên hiện tại đã là phiên khôi phục (`self.session_seq >= 1`, tức đang thực hiện lần `save` thứ 2 trở đi!), mutant sao sâu danh sách mặt hàng rồi nối gấp đôi `snap["D"]["items"] = snap["D"]["items"] + dup_items` và nhân đôi `total_amount * 2.0`. Một lần ngắt đơn (`MR1` / `B4`, chỉ gọi `save` ở `session_seq == 0`) **không bao giờ kích hoạt dòng lệnh **, nhưng chuỗi đa điểm cắt `MR2` (`cut_chain = [1, 2]`, trong đó lần lưu thứ hai chạy trên `session_seq == 1`) bắt gọn ngay lập tức!

> [!TIP]
> **Vì sao viết như vậy?**
> `M12_A` và `M12_B` chứng minh sức mạnh linh hoạt của cặp `(BackendFactory, SessionFactory)`: lỗi khôi phục phiên ngoài đời không chỉ nằm ở code client (`WorkflowA`/`WorkflowB`) mà còn rất hay nằm ở **hợp đồng khử trùng lặp của tầng lưu trữ phía server** (`SubmissionStore`/`SQLiteLedger`). Nhờ tách rời hai factory, ta cấy được lỗi thẳng vào engine SQLite mà vẫn không sửa một ký tự nào trong `sut/sqlite_ledger.py`!

##### Phần 2F : Lớp lỗi 5 (`dependency_connectivity`: `M14_B`, `M15_A`, `M16_B`) & Lớp lỗi 6 (`control_dependence`: `M17_A`)

[Nguồn hiện hành mut/operators.py L311–L376](../../mut/operators.py#L311-L376)


```python
 311: # ---------------------------------------------------------------------------
 312: # Class 5: Dependency & connectivity (M14, M15, M16)
 313: # ---------------------------------------------------------------------------
 314:
 315:
 316: class _M14BWorkflowB(WorkflowB):
 317:     def _commit_payment(self, effective_op_id: str) -> dict[str, Any]:
 318:         items_to_commit = [] if self.session_seq >= 1 else self.items
 319:         result = self.ledger.commit_payment(
 320:             op_id=effective_op_id,
 321:             owner=self.user_id,
 322:             customer_id=self.customer_id,
 323:             warehouse_id=self.warehouse_id,
 324:             items=items_to_commit,
 325:             total_amount=self.total_amount,
 326:             created_at=self.clock.now_iso(),
 327:             dedupe_enabled=True,
 328:         )
 329:         self.effect_committed = True
 330:         return result
 331:
 332:
 333: class _M15AWorkflowA(WorkflowA):
 334:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 335:         keys = list(snapshot.keys())
 336:         ok = super().restore(snapshot, user_id, device_id)
 337:         if ok and "P" in snapshot and "D" in snapshot and keys.index("P") < keys.index("D"):
 338:             # Out-of-order component deserialization bug: restoring progress (P) before data (D)
 339:             # prematurely locks completed-step bindings and clears restored step-1/step-3 references.
 340:             if 1 in self.completed_steps:
 341:                 self.email = ""
 342:             if 3 in self.completed_steps:
 343:                 self.file_hash = ""
 344:         return ok
 345:
 346:
 347: class _M16BWorkflowB(WorkflowB):
 348:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 349:         snap = super().save(cut_k, flags)
 350:         if cut_k == 2:
 351:             self.ledger.commit_payment(
 352:                 op_id=f"orphan_{self.session_id}",
 353:                 owner=self.user_id,
 354:                 customer_id=self.customer_id,
 355:                 warehouse_id=self.warehouse_id,
 356:                 items=[],
 357:                 total_amount=0.0,
 358:                 created_at=self.clock.now_iso(),
 359:                 dedupe_enabled=True,
 360:             )
 361:         return snap
 362:
 363:
 364: # ---------------------------------------------------------------------------
 365: # Class 6: Control dependence (M17)
 366: # ---------------------------------------------------------------------------
 367:
 368:
 369: class _M17AWorkflowA(WorkflowA):
 370:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 371:         snap = super().save(cut_k, flags)
 372:         if "P" in snap and isinstance(snap["P"], dict):
 373:             snap["P"].pop("has_dependents", None)
 374:         return snap
 375:
 376:
```
**Giải thích từng dòng:**

- : Tiêu đề phân vùng Lớp 5 — Đứt gãy liên kết thực thể và phụ thuộc thành phần (`M14`, `M15`, `M16`).
- ** (`_M14BWorkflowB` — `M14_B`)**: Ghi đè phương thức nội bộ `_commit_payment` của Workflow B. Nếu phiên thanh toán là phiên chạy liền mạch đầu tiên (`session_seq == 0`), `items_to_commit` giữ nguyên `self.items`; nhưng nếu là phiên đã qua khôi phục (`self.session_seq >= 1`), kết nối giữa giỏ hàng RAM và tham số giao dịch DB bị đứt (`items_to_commit = []`), khiến SQLite trừ đúng tổng tiền `self.total_amount` nhưng ghi đơn hàng rỗng `items = []` và **không trừ tồn kho mặt hàng nào** (`diff_fields = ["inventory_stock", "items"]`). Chú ý `B2` mù đặc trước lỗi này vì trên RAM (`self.items`), giỏ hàng vẫn hiển thị đầy đủ!
- ** (`_M15AWorkflowA` — `M15_A`)**: Lỗi giải tuần tự nhạy thứ tự khóa thành phần biên (đã chạy tay chi tiết ở Ca mẫu 3, Mục 4.3). Dòng  chụp thứ tự khóa thực tế `keys = list(snapshot.keys)` trong Python dict (Python 3.7+ bảo toàn thứ tự chèn khóa JSON). Khi `"P"` đứng trước `"D"` (`keys.index("P") < keys.index("D")`), các bước đã chốt trong `self.completed_steps` làm xóa trắng `self.email` (nếu có bước 1) và `self.file_hash` (nếu có bước 3).
- ** (`_M16BWorkflowB` — `M16_B`)**: Khi gọi `save` đúng tại điểm cắt `pre-effect` (`cut_k == 2` — người dùng vừa chọn xong giỏ hàng nhưng chưa bấm thanh toán), hàm lưu nháp vô tình ghi rò rỉ một giao dịch giữ chỗ 0 đồng (`op_id=f"orphan_{self.session_id}"`, `items=[]`, `total_amount=0.0`) thẳng vào `self.ledger`. Vì số tiền bằng `0.0` và `items=[]`, số dư khách hàng và tồn kho không hề suy suyển, giao diện RAM `observe_surface_ui` của `B2` cũng sạch tinh; nhưng hàm quan sát bền vững `observe` của `MR1` phát hiện ngay `ledger_count` nhảy từ `1` lên `2`, `ledger_entry_ids` thừa bút toán mồ côi và `order_id` bị dịch sang `id_2`!
- ** (`_M17AWorkflowA` — Lớp 6 `control_dependence`, `M17_A`)**: Ghi đè `save` rút bỏ cờ điều khiển rẽ nhánh `snap["P"].pop("has_dependents", None)` khỏi khối tiến trình `P`. Khi `WorkflowA.restore` nạp khối `P` thiếu khóa này, `bool(progress.get("has_dependents", False))` rơi về mặc định `False`! Nếu cắt ở `k = 1` trên một hồ sơ có người phụ thuộc (`has_dependents = True`), `sut_post.get_next_step` tưởng không có người phụ thuộc nên **nhảy thẳng từ bước 1 sang bước 3**, bỏ rơi hoàn toàn màn hình bước 2!

> [!TIP]
> **Vì sao viết như vậy?**
> Bộ ba `M14_B`, `M15_A`, `M16_B` được thiết kế có chủ đích để kiểm tra ba đường biên giao tiếp dễ gãy nhất trong kiến trúc phân tán: (1) biên **RAM $\to$ SQLite Transaction** (`M14_B`), (2) biên **JSON Key Ordering $\to$ Deserializer** (`M15_A`), và (3) biên **Draft Save $\to$ Unintended Side-Effect trên Ledger** (`M16_B`). Cả 3 đều lọt lưới 100% trước oracle bề mặt `B2`.

##### Phần 2G : Lớp lỗi 7 — `schema_expiry_atomicity` (`M18_A`, `M18_B_eq`, `M19_B`, `M20_A`, `M21_A`)

[Nguồn hiện hành mut/operators.py L377–L458](../../mut/operators.py#L377-L458)


```python
 377: # ---------------------------------------------------------------------------
 378: # Class 7: Schema, expiry & atomicity (M18, M19, M20, M21)
 379: # ---------------------------------------------------------------------------
 380:
 381:
 382: class _M18AWorkflowA(WorkflowA):
 383:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 384:         snap = super().save(cut_k, flags)
 385:         if "D" in snap and isinstance(snap["D"], dict):
 386:             d = snap["D"]
 387:             d["applicant_name"] = d.pop("full_name", "")
 388:             d["doc_hash"] = d.pop("file_hash", "")
 389:         return snap
 390:
 391:
 392: class _M18BEqWorkflowB(WorkflowB):
 393:     """Equivalent candidate: attaches benign schema_version metadata ignored by restore."""
 394:
 395:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 396:         snap = super().save(cut_k, flags)
 397:         snap["schema_version"] = 1
 398:         return snap
 399:
 400:
 401: class _M19BWorkflowB(WorkflowB):
 402:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 403:         snap = super().save(cut_k, flags)
 404:         if "D" in snap and isinstance(snap["D"], dict):
 405:             snap["D"]["items"] = []
 406:         return snap
 407:
 408:
 409: class _M20AWorkflowA(WorkflowA):
 410:     def __init__(self, *args: Any, **kwargs: Any) -> None:
 411:         super().__init__(*args, **kwargs)
 412:         self._expired_accepted = False
 413:
 414:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 415:         snap = super().save(cut_k, flags)
 416:         snap["expires_at_epoch"] = int(self.clock.now().timestamp()) + 30
 417:         return snap
 418:
 419:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
 420:         ok = super().restore(snapshot, user_id, device_id)
 421:         if ok and "expires_at_epoch" in snapshot:
 422:             if int(self.clock.now().timestamp()) > int(snapshot["expires_at_epoch"]):
 423:                 self._expired_accepted = True
 424:         return ok
 425:
 426:     def _commit_submission(self, effective_op_id: str) -> dict[str, Any]:
 427:         owner = "expired_session" if self._expired_accepted else self.user_id
 428:         record = self.store.submit(
 429:             op_id=effective_op_id,
 430:             owner=owner,
 431:             full_name=self.full_name,
 432:             email=self.email,
 433:             national_id=self.national_id,
 434:             has_dependents=self.has_dependents,
 435:             dependents=self.dependents,
 436:             attachment_name=self.attachment_name,
 437:             file_hash=self.file_hash,
 438:             declared=self.declared,
 439:             created_at=self.clock.now_iso(),
 440:             dedupe_enabled=True,
 441:         )
 442:         self.effect_committed = True
 443:         return record
 444:
 445:
 446: class _M21AWorkflowA(WorkflowA):
 447:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
 448:         snap = super().save(cut_k, flags)
 449:         if "D" not in snap:
 450:             return snap
 451:         cached = getattr(self.store, "_first_draft_d", None)
 452:         if cached is None:
 453:             setattr(self.store, "_first_draft_d", copy.deepcopy(snap["D"]))
 454:         else:
 455:             snap["D"] = copy.deepcopy(cached)
 456:         return snap
 457:
 458:
```
**Giải thích từng dòng:**

- : Tiêu đề phân vùng Lớp 7 — Bất tương thích lược đồ (schema), hết hạn phiên (expiry) và vi phạm tính nguyên tử / nháp cũ đè nháp mới (`M18`, `M19`, `M20`, `M21`).
- ** (`_M18AWorkflowA` — `M18_A`)**: Mô phỏng lỗi nâng cấp phiên bản ứng dụng thiếu bộ di trú schema (*missing schema migration*): `save` đổi tên khóa `"full_name"` thành tên cũ `"applicant_name"` và `"file_hash"` thành `"doc_hash"`, trong khi `restore` vẫn đọc `"full_name"` và `"file_hash"` $\Rightarrow$ cả họ tên người nộp lẫn mã băm tệp đính kèm bị rơi về chuỗi rỗng `""`.
- ** (`_M18BEqWorkflowB` — ứng viên tương đương thứ hai `M18_B_eq`)**: Đính kèm thêm khóa metadata `snap["schema_version"] = 1` ở cấp cao nhất của gói snapshot khi `save`. Vì `WorkflowB.restore` chỉ đọc đúng 4 khóa `"I"`, `"D"`, `"P"`, `"R"` và phớt lờ mọi khóa metadata bổ sung (kể cả khi `MR5` hoán vị các khối biên và giữ lại các khóa phụ ở cuối dict trong `reorder_boundary_snapshot`), ứng viên này tương đương ngữ nghĩa 100% với bản chuẩn!
- ** (`_M19BWorkflowB` — `M19_B`)**: Mô phỏng lỗi ghi nháp không nguyên tử (*non-atomic half-flushed save*): `snap["D"]["items"]` bị làm rỗng thành `[]` trong khi `snap["D"]["total_amount"]` vẫn giữ nguyên số tiền tổng cũ! Khi cắt tại `k = 2` rồi thanh toán ở bước 3, khách vẫn bị trừ đủ tiền `total_amount` nhưng đơn hàng không có mặt hàng nào và kho không được trừ (`diff_fields = ["inventory_stock", "items"]`).
- ** (`_M20AWorkflowA` — `M20_A`)**: Mô phỏng lỗi xử lý hạn sống (TTL) của gói nháp:
  - : Thêm cờ `self._expired_accepted = False`.
  - ** (`save`)**: Đóng dấu thời hạn hết hạn `snap["expires_at_epoch"] = now + 30` (chỉ sống được **30 giây**).
  - ** (`restore`)**: Trong `WorkflowA.restore` gốc, đồng hồ giả `FakeClock` luôn được cộng thêm **`+60.0` giây** để mô phỏng độ trễ mở lại phiên. Vì $+60 > +30$, tại  điều kiện `now > expires_at_epoch` luôn kích hoạt! Đáng lẽ phải từ chối gói nháp hết hạn hoặc yêu cầu xác thực lại, `_M20AWorkflowA` vẫn trả `ok = True` nhưng đánh dấu ngầm `self._expired_accepted = True`.
  - ** (`_commit_submission`)**: Đến tận bước 5 khi chốt hồ sơ xuống DB, cờ `_expired_accepted` làm trường chủ sở hữu bị ghi thành `owner = "expired_session"` thay vì `self.user_id` thật! (Lại thêm một lỗi mà `B2` mù hoàn toàn vì `B2` không chạy tới bước commit và `observe_surface_ui` không có trường `owner` của bản ghi DB).
- ** (`_M21AWorkflowA` — `M21_A`)**: Mô phỏng lỗi bộ nhớ đệm bản nháp cũ ghi đè bản nháp mới (*stale draft cache overwrite*):
  - Lần đầu tiên gọi `save` (tại điểm cắt $k_1$), thuộc tính `_first_draft_d` trên `self.store` (kho dùng chung xuyên suốt các phiên của cùng một ca chạy) chưa có nên lưu lại bản sao của `snap["D"]` tại bước $k_1$ .
  - Ở lần gọi `save` thứ hai trở đi (tại điểm cắt $k_2 > k_1$), nhánh `else`  lấy bản nháp cũ hồi bước $k_1$ ghi đè ngược lên `snap["D"]` mới! Ví dụ chuỗi cắt `MR2` tại `[1, 3]`: ở `k = 1` chưa có người phụ thuộc và chưa tải tệp đính kèm; đến `k = 3` người dùng đã điền xong bước 2 và tải tệp ở bước 3, nhưng lần `save(3)` lại bị đè bởi bản nháp rỗng hồi bước 1, xóa sạch công sức bước 2 và bước 3! Ngắt đơn 1 lần (`MR1` / `B4`) chỉ gọi `save` đúng 1 lần nên hoàn toàn không bao giờ chạm nhánh `else` .

> [!TIP]
> **Vì sao viết như vậy?**
> Trong `_M21AWorkflowA`, việc gắn biến nhớ tạm `_first_draft_d` lên `self.store` (instance `SubmissionStore` được tạo mới riêng cho từng ca kiểm thử rồi hủy ngay khi xong ca đó) rất khéo léo: nó truyền được trạng thái "bộ đệm nháp phía server" từ phiên `sut_0` (`save` lần 1) sang phiên `sut_1` (`save` lần 2 trong chuỗi `MR2`) giống hệt lỗi Redis/draft-table cache ngoài thực tế, mà tuyệt đối không dùng biến toàn cục (*global variable*) gây nhiễu chéo giữa các ca test!

##### Phần 2H : Hàm Đăng ký `build_generated_mutants` — Nửa đầu (`M01_A1` đến `M09_B`)

[Nguồn hiện hành mut/operators.py L459–L598](../../mut/operators.py#L459-L598)


```python
 459: def build_generated_mutants() -> list[MutantSpec]:
 460:     """Return all 30 generated mutants spanning operators M01-M21."""
 461:     return [
 462:         MutantSpec(
 463:             mutant_id="M01_A1",
 464:             operator_id="M01",
 465:             workflow="A",
 466:             fault_class="data_loss",
 467:             expected_mrs=("MR1", "MR2"),
 468:             description="Drop step-1 email field during Save.",
 469:             make_factories=lambda: _make_session_wrapper_factories("A", _M01A1WorkflowA),
 470:         ),
 471:         MutantSpec(
 472:             mutant_id="M01_A2",
 473:             operator_id="M01",
 474:             workflow="A",
 475:             fault_class="data_loss",
 476:             expected_mrs=("MR1", "MR2"),
 477:             description="Drop step-2 household dependents list during Save.",
 478:             make_factories=lambda: _make_session_wrapper_factories("A", _M01A2WorkflowA),
 479:         ),
 480:         MutantSpec(
 481:             mutant_id="M01_A3",
 482:             operator_id="M01",
 483:             workflow="A",
 484:             fault_class="data_loss",
 485:             expected_mrs=("MR1", "MR2"),
 486:             description="Drop step-3 attachment file_hash during Save.",
 487:             make_factories=lambda: _make_session_wrapper_factories("A", _M01A3WorkflowA),
 488:         ),
 489:         MutantSpec(
 490:             mutant_id="M02_A",
 491:             operator_id="M02",
 492:             workflow="A",
 493:             fault_class="data_loss",
 494:             expected_mrs=("MR1", "MR2"),
 495:             description="Truncate attachment_name and file_hash metadata during Save.",
 496:             make_factories=lambda: _make_session_wrapper_factories("A", _M02AWorkflowA),
 497:         ),
 498:         MutantSpec(
 499:             mutant_id="M02_A_eq",
 500:             operator_id="M02",
 501:             workflow="A",
 502:             fault_class="data_loss",
 503:             expected_mrs=("MR1", "MR2"),
 504:             description="Clear transient raw_attachment_buffer in save_all() only (equivalent candidate).",
 505:             make_factories=lambda: _make_session_wrapper_factories("A", _M02AEqWorkflowA),
 506:             is_equivalent_candidate=True,
 507:         ),
 508:         MutantSpec(
 509:             mutant_id="M03_B",
 510:             operator_id="M03",
 511:             workflow="B",
 512:             fault_class="data_loss",
 513:             expected_mrs=("MR1", "MR2"),
 514:             description="Drop step-2 order line items and total_amount during Save.",
 515:             make_factories=lambda: _make_session_wrapper_factories("B", _M03BWorkflowB),
 516:         ),
 517:         MutantSpec(
 518:             mutant_id="M04_A",
 519:             operator_id="M04",
 520:             workflow="A",
 521:             fault_class="identity",
 522:             expected_mrs=("MR3",),
 523:             description="Cross-device restore binds session to wrong user_id.",
 524:             make_factories=lambda: _make_session_wrapper_factories("A", _M04AWorkflowA),
 525:         ),
 526:         MutantSpec(
 527:             mutant_id="M04_B",
 528:             operator_id="M04",
 529:             workflow="B",
 530:             fault_class="identity",
 531:             expected_mrs=("MR3",),
 532:             description="Restore binds session to caller user_id without owner verification.",
 533:             make_factories=lambda: _make_session_wrapper_factories("B", _M04BWorkflowB),
 534:         ),
 535:         MutantSpec(
 536:             mutant_id="M05_A",
 537:             operator_id="M05",
 538:             workflow="A",
 539:             fault_class="identity",
 540:             expected_mrs=("MR4",),
 541:             description="Regenerate fresh op_id on Restore in Workflow A.",
 542:             make_factories=lambda: _make_session_wrapper_factories("A", _M05AWorkflowA),
 543:         ),
 544:         MutantSpec(
 545:             mutant_id="M05_B",
 546:             operator_id="M05",
 547:             workflow="B",
 548:             fault_class="identity",
 549:             expected_mrs=("MR4",),
 550:             description="Regenerate fresh op_id on Restore in Workflow B.",
 551:             make_factories=lambda: _make_session_wrapper_factories("B", _M05BWorkflowB),
 552:         ),
 553:         MutantSpec(
 554:             mutant_id="M06_A",
 555:             operator_id="M06",
 556:             workflow="A",
 557:             fault_class="identity",
 558:             expected_mrs=("MR3",),
 559:             description="Skip owner/device authorization check on Restore in Workflow A.",
 560:             make_factories=lambda: _make_session_wrapper_factories("A", _M06AWorkflowA),
 561:         ),
 562:         MutantSpec(
 563:             mutant_id="M06_B",
 564:             operator_id="M06",
 565:             workflow="B",
 566:             fault_class="identity",
 567:             expected_mrs=("MR3",),
 568:             description="Enforce strict device lock rejecting valid cross-device restore in Workflow B.",
 569:             make_factories=lambda: _make_session_wrapper_factories("B", _M06BWorkflowB),
 570:         ),
 571:         MutantSpec(
 572:             mutant_id="M07_A",
 573:             operator_id="M07",
 574:             workflow="A",
 575:             fault_class="step_offset",
 576:             expected_mrs=("MR1", "MR2"),
 577:             description="Restore offsets progress backward to step k-1.",
 578:             make_factories=lambda: _make_session_wrapper_factories("A", _M07AWorkflowA),
 579:         ),
 580:         MutantSpec(
 581:             mutant_id="M08_A",
 582:             operator_id="M08",
 583:             workflow="A",
 584:             fault_class="step_offset",
 585:             expected_mrs=("MR1", "MR2"),
 586:             description="Restore offsets progress forward to step k+1.",
 587:             make_factories=lambda: _make_session_wrapper_factories("A", _M08AWorkflowA),
 588:         ),
 589:         MutantSpec(
 590:             mutant_id="M09_B",
 591:             operator_id="M09",
 592:             workflow="B",
 593:             fault_class="step_offset",
 594:             expected_mrs=("MR1", "MR2"),
 595:             description="Restore resets progress back to step 1.",
 596:             make_factories=lambda: _make_session_wrapper_factories("B", _M09BWorkflowB),
 597:         ),
 598:         MutantSpec(
```
**Giải thích từng dòng:**

- : Định nghĩa hàm `build_generated_mutants -> list[MutantSpec]` trả về danh sách có thứ tự tất định gồm toàn bộ 30 đột biến sinh từ `M01–M21`.
- ** (6 bản ghi Lớp `data_loss`)**:
  - Đăng ký `M01_A1` , `M01_A2` , `M01_A3` , `M02_A` , `M02_A_eq` ( — chú ý dòng  gắn `is_equivalent_candidate=True`), và `M03_B` . Cả 6 đều khai báo `expected_mrs=("MR1", "MR2")` và dùng `lambda: _make_session_wrapper_factories(...)`.
- ** (6 bản ghi Lớp `identity`)**:
  - Đăng ký `M04_A` (, `expected_mrs=("MR3",)`), `M04_B` (, `("MR3",)`), `M05_A` (, `("MR4",)` vì đổi `op_id` phá tính lũy đẳng khi phát lại), `M05_B` (, `("MR4",)`), `M06_A` (, `("MR3",)`), và `M06_B` (, `("MR3",)`).
- ** (3 bản ghi đầu của Lớp `step_offset`)**:
  - Đăng ký `M07_A` , `M08_A` , và `M09_B` , cùng mang `fault_class="step_offset"` và `expected_mrs=("MR1", "MR2")`.

> [!TIP]
> **Vì sao viết như vậy?**
> Mỗi phần tử `MutantSpec` truyền `make_factories=lambda: _make_session_wrapper_factories("A", _M01A1WorkflowA)` dưới dạng closure trì hoãn (*lazy thunk*) không bắt biến vòng lặp (vì từng lớp được viết tường minh, không sinh trong vòng `for`), tránh triệt để bẫy *late-binding closure bug* kinh điển của Python.

##### Phần 2I : Hàm Đăng ký `build_generated_mutants` — Nửa sau (`M10_A` đến `M21_A`)

[Nguồn hiện hành mut/operators.py L599–L734](../../mut/operators.py#L599-L734)


```python
 599:             mutant_id="M10_A",
 600:             operator_id="M10",
 601:             workflow="A",
 602:             fault_class="step_offset",
 603:             expected_mrs=("MR1",),
 604:             description="Skip post-restore validation check, allowing submission with unvalidated declared=False.",
 605:             make_factories=lambda: _make_session_wrapper_factories("A", _M10AWorkflowA),
 606:         ),
 607:         MutantSpec(
 608:             mutant_id="M11_A",
 609:             operator_id="M11",
 610:             workflow="A",
 611:             fault_class="multiplicity",
 612:             expected_mrs=("MR4",),
 613:             description="Reset effect_committed on Restore and re-submit with retry op_id in Workflow A.",
 614:             make_factories=lambda: _make_session_wrapper_factories("A", _M11AWorkflowA),
 615:         ),
 616:         MutantSpec(
 617:             mutant_id="M11_B",
 618:             operator_id="M11",
 619:             workflow="B",
 620:             fault_class="multiplicity",
 621:             expected_mrs=("MR4",),
 622:             description="Reset effect_committed on Restore and re-charge payment with retry op_id in Workflow B.",
 623:             make_factories=lambda: _make_session_wrapper_factories("B", _M11BWorkflowB),
 624:         ),
 625:         MutantSpec(
 626:             mutant_id="M12_A",
 627:             operator_id="M12",
 628:             workflow="A",
 629:             fault_class="multiplicity",
 630:             expected_mrs=("MR4",),
 631:             description="SubmissionStore disables op_id deduplication.",
 632:             make_factories=_make_m12_a_factories,
 633:         ),
 634:         MutantSpec(
 635:             mutant_id="M12_B",
 636:             operator_id="M12",
 637:             workflow="B",
 638:             fault_class="multiplicity",
 639:             expected_mrs=("MR4",),
 640:             description="SQLiteLedger disables op_id deduplication on payment commit.",
 641:             make_factories=_make_m12_b_factories,
 642:         ),
 643:         MutantSpec(
 644:             mutant_id="M13_B",
 645:             operator_id="M13",
 646:             workflow="B",
 647:             fault_class="multiplicity",
 648:             expected_mrs=("MR2",),
 649:             description="Repeated Save after Restore duplicates order line items and doubles total_amount.",
 650:             make_factories=lambda: _make_session_wrapper_factories("B", _M13BWorkflowB),
 651:         ),
 652:         MutantSpec(
 653:             mutant_id="M14_B",
 654:             operator_id="M14",
 655:             workflow="B",
 656:             fault_class="dependency_connectivity",
 657:             expected_mrs=("MR1",),
 658:             description="Resumed session drops line-item references when committing order to SQLite.",
 659:             make_factories=lambda: _make_session_wrapper_factories("B", _M14BWorkflowB),
 660:         ),
 661:         MutantSpec(
 662:             mutant_id="M15_A",
 663:             operator_id="M15",
 664:             workflow="A",
 665:             fault_class="dependency_connectivity",
 666:             expected_mrs=("MR5",),
 667:             description="Out-of-order component Restore (P before D) breaks step-to-data field references.",
 668:             make_factories=lambda: _make_session_wrapper_factories("A", _M15AWorkflowA),
 669:         ),
 670:         MutantSpec(
 671:             mutant_id="M16_B",
 672:             operator_id="M16",
 673:             workflow="B",
 674:             fault_class="dependency_connectivity",
 675:             expected_mrs=("MR1",),
 676:             description="Pre-effect Save leaks an orphan zero-amount ledger entry in SQLite.",
 677:             make_factories=lambda: _make_session_wrapper_factories("B", _M16BWorkflowB),
 678:         ),
 679:         MutantSpec(
 680:             mutant_id="M17_A",
 681:             operator_id="M17",
 682:             workflow="A",
 683:             fault_class="control_dependence",
 684:             expected_mrs=("MR1",),
 685:             description="Omit branch flag has_dependents from boundary component P.",
 686:             make_factories=lambda: _make_session_wrapper_factories("A", _M17AWorkflowA),
 687:         ),
 688:         MutantSpec(
 689:             mutant_id="M18_A",
 690:             operator_id="M18",
 691:             workflow="A",
 692:             fault_class="schema_expiry_atomicity",
 693:             expected_mrs=("MR1",),
 694:             description="Save writes incompatible legacy v1 field names without migration on Restore.",
 695:             make_factories=lambda: _make_session_wrapper_factories("A", _M18AWorkflowA),
 696:         ),
 697:         MutantSpec(
 698:             mutant_id="M18_B_eq",
 699:             operator_id="M18",
 700:             workflow="B",
 701:             fault_class="schema_expiry_atomicity",
 702:             expected_mrs=("MR1",),
 703:             description="Attach benign schema_version metadata ignored by Restore (equivalent candidate).",
 704:             make_factories=lambda: _make_session_wrapper_factories("B", _M18BEqWorkflowB),
 705:             is_equivalent_candidate=True,
 706:         ),
 707:         MutantSpec(
 708:             mutant_id="M19_B",
 709:             operator_id="M19",
 710:             workflow="B",
 711:             fault_class="schema_expiry_atomicity",
 712:             expected_mrs=("MR1",),
 713:             description="Non-atomic half-flushed Save drops items while retaining total_amount.",
 714:             make_factories=lambda: _make_session_wrapper_factories("B", _M19BWorkflowB),
 715:         ),
 716:         MutantSpec(
 717:             mutant_id="M20_A",
 718:             operator_id="M20",
 719:             workflow="A",
 720:             fault_class="schema_expiry_atomicity",
 721:             expected_mrs=("MR1",),
 722:             description="Accept expired snapshot on Restore and record expired_session owner on commit.",
 723:             make_factories=lambda: _make_session_wrapper_factories("A", _M20AWorkflowA),
 724:         ),
 725:         MutantSpec(
 726:             mutant_id="M21_A",
 727:             operator_id="M21",
 728:             workflow="A",
 729:             fault_class="schema_expiry_atomicity",
 730:             expected_mrs=("MR2",),
 731:             description="Stale initial draft overwrites newer boundary D on subsequent Save.",
 732:             make_factories=lambda: _make_session_wrapper_factories("A", _M21AWorkflowA),
 733:         ),
 734:     ]
```
**Giải thích từng dòng:**

- : Bản ghi cuối của Lớp `step_offset` — `M10_A` (`expected_mrs=("MR1",)`).
- ** (5 bản ghi Lớp `multiplicity`)**:
  - `M11_A`  và `M11_B` : lỗi reset biên lai + retry key mức phiên (`expected_mrs=("MR4",)`).
  - `M12_A`  và `M12_B` : lỗi tắt dedupe mức kho dữ liệu; chú ý  và  truyền trực tiếp tham chiếu hàm `make_factories=_make_m12_a_factories` và `make_factories=_make_m12_b_factories` (`expected_mrs=("MR4",)`).
  - `M13_B` : lỗi nhân đôi dòng hàng ở lần lưu thứ 2 (`expected_mrs=("MR2",)`).
- ** (3 bản ghi Lớp `dependency_connectivity` + 1 bản ghi Lớp `control_dependence`)**:
  - `M14_B` (, `("MR1",)`), `M15_A` (, **`expected_mrs=("MR5",)`** — đại diện kiểm chứng độc lập cho phép hoán vị thành phần biên), `M16_B` (, `("MR1",)`), và `M17_A` (, `fault_class="control_dependence"`, `("MR1",)`).
- ** (5 bản ghi Lớp `schema_expiry_atomicity`)**:
  - `M18_A` (, `("MR1",)`), `M18_B_eq` ( — dòng  đánh dấu `is_equivalent_candidate=True`), `M19_B` (, `("MR1",)`), `M20_A` (, `("MR1",)`), và `M21_A` (, `expected_mrs=("MR2",)`). Đóng ngoặc danh sách đúng 30 `MutantSpec` ở .

> [!TIP]
> **Vì sao viết như vậy?**
> Nhìn tổng thể : 30 mutant sinh có hệ thống bao phủ cân đối cả hai quy trình (**17 mutant trên Workflow A**, **13 mutant trên Workflow B**), phủ kín cả 5 quan hệ `MR1..MR5` và cài sẵn 2 ứng viên tương đương ở 2 quy trình khác nhau (`M02_A_eq` trên A và `M18_B_eq` trên B) như những "mẫu đối chứng âm" (*negative controls*) để kiểm tra xem bộ lọc tương đương ở Tầng 3 có thực sự hoạt động chính xác trên cả hai workflow hay không.

---

#### File 3: `mut/patterns.py` (155 dòng)

Liên kết nguồn: [`../mut/patterns.py`](../../mut/patterns.py)

Bên cạnh 30 đột biến sinh từ các toán tử lý thuyết `M01–M21`, tệp `mut/patterns.py` bổ sung **6 đột biến dựa trên mẫu sự cố thực chiến (`P01–P06`, lớp `"pattern_based"`)** thường gặp trong vòng đời Activity/Fragment Android, di trú JSON API và xử lý retry cổng thanh toán.

##### Phần 3A : 6 Lớp con Tái hiện Sự cố Thực chiến `_P01WorkflowA` .. `_P06WorkflowB`

[Nguồn hiện hành mut/patterns.py L1–L97](../../mut/patterns.py#L1-L97)


```python
   1: """Pattern-inspired mutants (P01-P06) implemented via non-invasive subclasses.
   2:
   3: Note: These six mutants are *pattern-inspired* (archetypes derived from published
   4: literature rather than direct replays of production bug commits). Internal
   5: ``fault_class="pattern_based"`` is retained for CSV/test compatibility.
   6: """
   7:
   8: from __future__ import annotations
   9:
  10: import hashlib
  11: from typing import Any
  12:
  13: from mut.operators import _make_session_wrapper_factories
  14: from mut.registry import MutantSpec
  15: from sut.base import BoundaryFlags
  16: from sut.workflow_a import WorkflowA
  17: from sut.workflow_b import WorkflowB
  18:
  19:
  20: class _P01WorkflowA(WorkflowA):
  21:     """P01: Android view-only state lost on activity recreation."""
  22:
  23:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  24:         snap = super().save(cut_k, flags)
  25:         if "D" in snap:
  26:             snap["D"]["declared"] = False
  27:             snap["D"]["dependents"] = []
  28:         return snap
  29:
  30:
  31: class _P02WorkflowA(WorkflowA):
  32:     """P02: Duplicate effect when restarting/replaying right after commit."""
  33:
  34:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  35:         snap = super().save(cut_k, flags)
  36:         if cut_k == 5 and "R" in snap:
  37:             snap["R"]["effect_committed"] = False
  38:             snap["R"]["op_id"] = f"{self.op_id}_post_restart"
  39:         return snap
  40:
  41:
  42: class _P03WorkflowB(WorkflowB):
  43:     """P03: Schema mismatch on restore coerces missing 'qty' to 0 instead of failing."""
  44:
  45:     @staticmethod
  46:     def _normalize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
  47:         return [
  48:             {
  49:                 "item_id": str(it["item_id"]),
  50:                 "qty": int(it.get("qty", 0)),
  51:                 "unit_price": float(it["unit_price"]),
  52:             }
  53:             for it in raw_items
  54:         ]
  55:
  56:     def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
  57:         snap = super().save(cut_k, flags)
  58:         if "D" in snap and snap["D"].get("items"):
  59:             migrated: list[dict[str, Any]] = []
  60:             for it in snap["D"]["items"]:
  61:                 item_copy = dict(it)
  62:                 item_copy["quantity_str"] = str(item_copy.pop("qty", 0))
  63:                 migrated.append(item_copy)
  64:             snap["D"]["items"] = migrated
  65:         return snap
  66:
  67:
  68: class _P04WorkflowA(WorkflowA):
  69:     """P04: Attachment lost on screen rotation / view recreation."""
  70:
  71:     def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
  72:         ok = super().restore(snapshot, user_id, device_id)
  73:         if ok and 3 in self.completed_steps:
  74:             self.file_hash = hashlib.sha256(b"").hexdigest()
  75:         return ok
  76:
  77:
  78: class _P05WorkflowB(WorkflowB):
  79:     """P05: Retry after timeout causes duplicate payment via unkeyed retry op_id."""
  80:
  81:     def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
  82:         if op_id is None and self.session_seq > 0:
  83:             return super().replay_effect(op_id=f"{self.op_id}_timeout_retry")
  84:         return super().replay_effect(op_id=op_id)
  85:
  86:
  87: class _P06WorkflowB(WorkflowB):
  88:     """P06: Repeated resume spawns parallel zombie session committing duplicate payment."""
  89:
  90:     def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
  91:         result = super().run_step(step_idx, payload, op_id=op_id)
  92:         if step_idx == 3 and self.session_seq >= 2:
  93:             effective_op_id = op_id if op_id is not None else self.op_id
  94:             self._commit_payment(f"{effective_op_id}_parallel_sess")
  95:         return result
  96:
  97:
```

P01–P06 là pattern-inspired mutants, chưa phải các commit lỗi sản phẩm được tái lập trực tiếp. Nguồn và phạm vi liên hệ từng mẫu nằm trong PATTERN_SOURCES của mut/independent_oracle.py.

##### Phần 3B : Hàm Đăng ký `build_pattern_mutants`

[Nguồn hiện hành mut/patterns.py L98–L155](../../mut/patterns.py#L98-L155)


```python
  98: def build_pattern_mutants() -> list[MutantSpec]:
  99:     """Return the 6 pattern-inspired mutants P01-P06 (literature-grounded archetypes)."""
 100:     return [
 101:         MutantSpec(
 102:             mutant_id="P01",
 103:             operator_id="P01",
 104:             workflow="A",
 105:             fault_class="pattern_based",
 106:             expected_mrs=("MR1",),
 107:             description="View-only state (declared/dependents) lost on view recreation.",
 108:             make_factories=lambda: _make_session_wrapper_factories("A", _P01WorkflowA),
 109:         ),
 110:         MutantSpec(
 111:             mutant_id="P02",
 112:             operator_id="P02",
 113:             workflow="A",
 114:             fault_class="pattern_based",
 115:             expected_mrs=("MR4",),
 116:             description="Post-commit restart clears receipt and rotates op_id, duplicating submission on replay.",
 117:             make_factories=lambda: _make_session_wrapper_factories("A", _P02WorkflowA),
 118:         ),
 119:         MutantSpec(
 120:             mutant_id="P03",
 121:             operator_id="P03",
 122:             workflow="B",
 123:             fault_class="pattern_based",
 124:             expected_mrs=("MR1",),
 125:             description="Schema mismatch between quantity_str and qty silently zeroes line quantities on restore.",
 126:             make_factories=lambda: _make_session_wrapper_factories("B", _P03WorkflowB),
 127:         ),
 128:         MutantSpec(
 129:             mutant_id="P04",
 130:             operator_id="P04",
 131:             workflow="A",
 132:             fault_class="pattern_based",
 133:             expected_mrs=("MR1",),
 134:             description="Attachment file_hash resets to empty-file hash upon view recreation on restore.",
 135:             make_factories=lambda: _make_session_wrapper_factories("A", _P04WorkflowA),
 136:         ),
 137:         MutantSpec(
 138:             mutant_id="P05",
 139:             operator_id="P05",
 140:             workflow="B",
 141:             fault_class="pattern_based",
 142:             expected_mrs=("MR4",),
 143:             description="Timeout retry after restore generates new op_id, causing duplicate payment.",
 144:             make_factories=lambda: _make_session_wrapper_factories("B", _P05WorkflowB),
 145:         ),
 146:         MutantSpec(
 147:             mutant_id="P06",
 148:             operator_id="P06",
 149:             workflow="B",
 150:             fault_class="pattern_based",
 151:             expected_mrs=("MR2",),
 152:             description="Repeated resume creates two parallel sessions that both commit payment at step 3.",
 153:             make_factories=lambda: _make_session_wrapper_factories("B", _P06WorkflowB),
 154:         ),
 155:     ]
```

P01–P06 là pattern-inspired mutants, chưa phải các commit lỗi sản phẩm được tái lập trực tiếp. Nguồn và phạm vi liên hệ từng mẫu nằm trong PATTERN_SOURCES của mut/independent_oracle.py.

### 5.2. Tầng 2 — Bộ Sinh Lịch Phân lớp S1 & Các Đối thủ Baselines (`gen/`, `base/`)

Sau khi đã có đầy đủ các lớp đột biến ở Tầng 1, Tầng 2 xây dựng **bộ sinh lịch kiểm thử phân lớp vòng tròn `S1`** và **bộ máy thực thi dừng sớm theo ngân sách** cho cả phương pháp `MR`, các biến thể cắt bỏ `MR_no_MR2..5` lẫn 3 đối thủ `B1`, `B2`, `B4`.

#### File 4: `gen/schedules.py` — Phần S1 (306 dòng: )

Liên kết nguồn: [`../gen/schedules.py`](../../gen/schedules.py)

> [!NOTE]
> **Phạm vi dòng của `gen/schedules.py` trong E2:** Tệp `gen/schedules.py` dài tổng cộng 179 dòng, trong đó **``** cài đặt cấu trúc dữ liệu `InterruptionSchedule` và bộ sinh lịch phân lớp vòng tròn **`generate_s1_schedules`** dùng trực tiếp trong E2 (và tái sử dụng ở E3/E4). Phần còn lại  là hàm `generate_s2_schedules` cài đặt chiến lược chọn điểm cắt ngẫu nhiên đều `S2 / B3` — được bổ sung riêng cho Thực nghiệm E3 (RQ3) và sẽ được giải phẫu trọn vẹn trong báo cáo chi tiết E3.

##### Phần 4A : Hằng Thứ tự Chuẩn, `InterruptionSchedule` & `_ordered_relations`

[Nguồn hiện hành gen/schedules.py L1–L40](../../gen/schedules.py#L1-L40)


```python
   1: """Deterministic interruption schedule generators (S1, S2/B3, S2_ctrl, B5)."""
   2:
   3: from __future__ import annotations
   4:
   5: from collections import defaultdict
   6: from dataclasses import dataclass
   7: import random
   8: from typing import Any, Sequence
   9:
  10: from gen.cuts import CutPoint, get_valid_cuts
  11:
  12: CANONICAL_CUT_CLASSES: tuple[str, ...] = ("start", "middle", "pre-effect", "post-commit")
  13: _CANONICAL_MR_ORDER: tuple[str, ...] = ("MR1", "MR3", "MR4", "MR2", "MR5", "B2")
  14:
  15:
  16: @dataclass(frozen=True)
  17: class InterruptionSchedule:
  18:     """Single deterministic test schedule binding an input, relation/oracle, and cut chain."""
  19:
  20:     schedule_id: str
  21:     strategy: str
  22:     workflow_id: str
  23:     input_idx: int
  24:     input_data: dict[str, Any]
  25:     mr_name: str
  26:     cut_chain: tuple[int, ...]
  27:     cut_class: str
  28:     n_interrupts: int
  29:     clock_seed: int
  30:
  31:
  32: def _ordered_relations(active_mrs: Sequence[str]) -> list[str]:
  33:     known = [mr for mr in _CANONICAL_MR_ORDER if mr in active_mrs]
  34:     extra = [mr for mr in active_mrs if mr not in _CANONICAL_MR_ORDER]
  35:     ordered = known + extra
  36:     if not ordered:
  37:         raise ValueError("active_mrs must contain at least one relation or oracle name")
  38:     return ordered
  39:
  40:
```
**Giải thích từng dòng:**

- : Import `defaultdict` (gom nhóm điểm cắt theo lớp ngữ nghĩa), `dataclass`, `random` (chỉ dùng `random.Random(seed)` cục bộ, tuyệt đối không dùng RNG toàn cục), `Any`, `Sequence`, cùng `CutPoint` và `get_valid_cuts` từ `gen/cuts.py` (đã giải phẫu ở E1).
- ** (`CANONICAL_CUT_CLASSES`)**: Khai báo thứ tự duyệt chuẩn của 4 lớp điểm cắt ngữ nghĩa: `("start", "middle", "pre-effect", "post-commit")`.
- ** (`_CANONICAL_MR_ORDER`)**: Khai báo thứ tự ưu tiên chuẩn khi xoay vòng các quan hệ/tiên tri: `("MR1", "MR3", "MR4", "MR2", "MR5", "B2")`.
  - Ba quan hệ đơn điểm cắt kiểm tra dữ liệu/tiến trình (`MR1`), danh tính/thiết bị (`MR3`) và phát lại lũy đẳng (`MR4`) được xếp lên đầu để tiêu diệt nhanh đại đa số lỗi thường gặp.
  - Quan hệ đa điểm cắt (`MR2`) xếp thứ tư và hoán vị thứ tự khối biên (`MR5`) xếp thứ năm; `"B2"` nằm cuối danh sách để cùng hàm `generate_s1_schedules` có thể phục vụ luôn việc rải lịch điểm cắt công bằng cho baseline `B2`!
- ** (`class InterruptionSchedule`)**: Dataclass bất biến (`frozen=True`) mô tả trọn vẹn 1 ca kiểm thử có gián đoạn (1 đơn vị ngân sách `1 run`):
  - `schedule_id` : chuỗi định danh duy nhất ghi vào cột `schedule_id` của `data/runs.csv` (ví dụ `"s1_B_mr3_s0_r003_in0"`).
  - `strategy` : tên chiến lược lập lịch (`"S1"` ở E2).
  - `workflow_id` , `input_idx` , `input_data` : quy trình và đầu vào cụ thể được chọn.
  - `mr_name` : tên quan hệ biến hình hoặc oracle sẽ chạy (`"MR1"`..`"MR5"` hoặc `"B2"`).
  - `cut_chain` : tuple các chỉ số bước cắt, độ dài 1 như `(1,)` cho ngắt đơn, hoặc độ dài 2–3 không giảm như `(1, 3)` cho `MR2`.
  - `cut_class` : nhãn lớp điểm cắt (`"start"`, hoặc ghép dấu cộng `"start+middle"` với `MR2`).
  - `n_interrupts` : số lần gián đoạn thực tế trong lịch (`1` cho MR đơn, `len(cut_chain)` cho `MR2`, và `2` cho `B2`).
  - `clock_seed` : hạt giống đồng hồ riêng của lượt chạy này để khởi tạo `FakeClock`.
- ** (`_ordered_relations`)**: Nhận tập `active_mrs` bất kỳ từ caller (dù truyền theo thứ tự nào, ví dụ `("MR1", "MR2", "MR3", "MR4", "MR5")`), lọc giữ các tên quen thuộc theo đúng thứ tự `_CANONICAL_MR_ORDER` (`known`, ), nối thêm các tên mở rộng nếu có (`extra`, ), và chặn lỗi `ValueError` nếu danh sách rỗng .

> [!TIP]
> **Vì sao viết như vậy?**
> Hàm `_ordered_relations` tách biệt rõ **"tập quan hệ nào được bật"** (`CONFIG_ACTIVE_MRS["MR"] = ("MR1","MR2","MR3","MR4","MR5")`) khỏi **"thứ tự chiến thuật khi thực thi"** (`MR1 -> MR3 -> MR4 -> MR2 -> MR5`). Nhờ đó, khi E2 chạy thí nghiệm cắt bỏ như `MR_no_MR3`, thứ tự tương đối của 4 quan hệ còn lại (`MR1 -> MR4 -> MR2 -> MR5`) vẫn hoàn toàn nhất quán và tất định.

##### Phần 4B : Thuật toán Liệt kê Phân lớp Vòng tròn `generate_s1_schedules`

[Nguồn hiện hành gen/schedules.py L41–L116](../../gen/schedules.py#L41-L116)


```python
  41: def generate_s1_schedules(
  42:     workflow_id: str,
  43:     inputs: list[dict[str, Any]],
  44:     budget: int,
  45:     seed: int,
  46:     active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
  47: ) -> list[InterruptionSchedule]:
  48:     """Enumerate schedules via stratified cut-class round-robin (S1) up to ``budget``."""
  49:     if budget < 0:
  50:         raise ValueError(f"budget must be >= 0, got {budget!r}")
  51:     if budget == 0:
  52:         return []
  53:     if not inputs:
  54:         raise ValueError("inputs must be non-empty when budget > 0")
  55:
  56:     rng = random.Random(seed)
  57:     ordered_mrs = _ordered_relations(active_mrs)
  58:     schedules: list[InterruptionSchedule] = []
  59:     mr2_counter = 0
  60:     sweep = 0
  61:
  62:     while len(schedules) < budget:
  63:         for inp_idx, inp in enumerate(inputs):
  64:             valid_cuts = get_valid_cuts(workflow_id, inp)
  65:             cuts_by_class: dict[str, list[CutPoint]] = defaultdict(list)
  66:             for cp in valid_cuts:
  67:                 cuts_by_class[cp.cut_class].append(cp)
  68:
  69:             for mr_name in ordered_mrs:
  70:                 for cls_name in CANONICAL_CUT_CLASSES:
  71:                     class_cuts = cuts_by_class.get(cls_name)
  72:                     if not class_cuts:
  73:                         continue
  74:
  75:                     primary_cp = rng.choice(class_cuts)
  76:                     clock_seed = rng.randint(1, 1_000_000)
  77:
  78:                     if mr_name == "MR2":
  79:                         other_cuts = [c for c in valid_cuts if c.cut_k != primary_cp.cut_k]
  80:                         desired_len = 2 if (mr2_counter % 2 == 0) else 3
  81:                         mr2_counter += 1
  82:                         chain_len = min(desired_len, len(valid_cuts))
  83:                         extra = rng.sample(other_cuts, k=chain_len - 1) if chain_len > 1 else []
  84:                         chain_cps = sorted([primary_cp, *extra], key=lambda c: c.cut_k)
  85:                         cut_chain = tuple(c.cut_k for c in chain_cps)
  86:                         cut_class = "+".join(c.cut_class for c in chain_cps)
  87:                         n_interrupts = len(cut_chain)
  88:                     elif mr_name == "B2":
  89:                         cut_chain = (primary_cp.cut_k,)
  90:                         cut_class = primary_cp.cut_class
  91:                         n_interrupts = 2
  92:                     else:
  93:                         cut_chain = (primary_cp.cut_k,)
  94:                         cut_class = primary_cp.cut_class
  95:                         n_interrupts = 1
  96:
  97:                     schedules.append(
  98:                         InterruptionSchedule(
  99:                             schedule_id=f"s1_{workflow_id}_{mr_name.lower()}_s{sweep}_r{len(schedules):03d}_in{inp_idx}",
 100:                             strategy="S1",
 101:                             workflow_id=workflow_id,
 102:                             input_idx=inp_idx,
 103:                             input_data=inp,
 104:                             mr_name=mr_name,
 105:                             cut_chain=cut_chain,
 106:                             cut_class=cut_class,
 107:                             n_interrupts=n_interrupts,
 108:                             clock_seed=clock_seed,
 109:                         )
 110:                     )
 111:                     if len(schedules) >= budget:
 112:                         return schedules
 113:         sweep += 1
 114:
 115:     return schedules
 116:
```
**Giải thích từng dòng:**

- ** (Kiểm tra tiền điều kiện biên)**:
  - `budget < 0` $\rightarrow$ ném `ValueError` .
  - `budget == 0` $\rightarrow$ trả ngay danh sách rỗng `[]` mà không đòi `inputs` khác rỗng .
  - `budget > 0` nhưng `inputs` rỗng $\rightarrow$ ném `ValueError` .
- ** (Khởi tạo trạng thái bộ sinh)**: Tạo bộ sinh số giả ngẫu nhiên cô lập `rng = random.Random(seed)`, chuẩn hóa `ordered_mrs`, khởi tạo danh sách kết quả `schedules = []`, bộ đếm chẵn/lẻ `mr2_counter = 0` và chỉ số vòng quét toàn tập đầu vào `sweep = 0`.
- ** (Vòng lặp 1 `while len(schedules) < budget` & Vòng lặp 2 `for inp_idx, inp in enumerate(inputs)`)**:
  - Với mỗi đầu vào `inp`, gọi `valid_cuts = get_valid_cuts(workflow_id, inp)`  và gom các `CutPoint` vào từ điển `cuts_by_class` theo `cp.cut_class` .
  - Ví dụ trên Workflow B: `cuts_by_class` có `"start": [k=1]`, `"pre-effect": [k=2]`, `"post-commit": [k=3]`, còn `"middle"` rỗng. Trên Workflow A khi `has_dependents=True`: `"start": [k=1]`, `"middle": [k=2, k=3]`, `"pre-effect": [k=4]`, `"post-commit": [k=5]`.
- ** (Vòng lặp 3 `for mr_name in ordered_mrs` & Vòng lặp 4 `for cls_name in CANONICAL_CUT_CLASSES`)**:
  - : Nếu đầu vào hiện tại không có điểm cắt nào thuộc lớp `cls_name` (như `"middle"` ở Workflow B), `continue` bỏ qua êm ái.
  - : Bốc ngẫu nhiên tất định 1 điểm cắt đại diện `primary_cp = rng.choice(class_cuts)` trong lớp đang xét và sinh `clock_seed = rng.randint(1, 1_000_000)`.
- ** (Nhánh dựng chuỗi đa điểm cắt cho `MR2`)**:
  - : Lập danh sách các điểm cắt hợp lệ khác `primary_cp` (`other_cuts`).
  - : Luân phiên độ dài chuỗi mong muốn `desired_len` giữa `2` (khi `mr2_counter` chẵn) và `3` (khi `mr2_counter` lẻ), tăng `mr2_counter += 1`, và kẹp trần `chain_len = min(desired_len, len(valid_cuts))` để không bao giờ vượt tổng số điểm cắt hợp lệ.
  - : Bốc không hoàn lại `chain_len - 1` điểm cắt bổ sung từ `other_cuts`, gộp với `primary_cp` rồi **sắp xếp tăng dần theo `c.cut_k`** (`chain_cps = sorted(...)`) để tạo chuỗi cắt tiến hợp lệ `cut_chain`, ghép nhãn lớp `cut_class = "+".join(...)` (ví dụ `"start+middle"`) và đặt `n_interrupts = len(cut_chain)`.
- ** (Nhánh dựng điểm cắt đơn cho `B2` và `MR1/MR3/MR4/MR5`)**:
  - : Với `"B2"`, `cut_chain = (primary_cp.cut_k,)` nhưng ghi nhận đúng `n_interrupts = 2` vì DLD thực hiện hai lần lưu–khôi phục liên tiếp tại cùng điểm cắt đó.
  - : Với `MR1`, `MR3`, `MR4`, `MR5`, `cut_chain = (primary_cp.cut_k,)` và `n_interrupts = 1`.
- ** (Đóng gói & Ngắt đúng ngân sách)**:
  - Khởi tạo `InterruptionSchedule` với `schedule_id` mang đầy đủ dấu vết `s1_{wf}_{mr}_s{sweep}_r{idx:03d}_in{inp_idx}` .
  - Ngay khi `len(schedules) >= budget` , trả về danh sách có độ dài đúng bằng `budget`. Nếu duyệt hết cả 50 đầu vào mà vẫn chưa đủ `budget` (ví dụ khi chỉ bật 1 quan hệ `B4` trên B: $50 \times 1 \times 3 = 150 < 300$), vòng `while` tăng `sweep += 1`  để quét vòng thứ hai với các `clock_seed` và tổ hợp mẫu mới cho tới khi đủ `300` lịch.

> [!TIP]
> **Vì sao viết như vậy?**
Các cấu hình dùng bộ sinh lịch S1 nhưng kích hoạt tập quan hệ khác nhau, nên lịch và phạm vi quan sát không hoàn toàn giống nhau. Đối chứng S2_ctrl ở E3 mới giữ từng slot cố định để đánh giá riêng cách chọn điểm cắt.

---

#### File 5: `base/baselines.py` (693 dòng)

Liên kết nguồn: [`../base/baselines.py`](../../base/baselines.py)

Tệp `base/baselines.py` hiện thực hóa toàn bộ các đối thủ cơ sở (`B1`, `B2`, `B4`), các cấu hình cắt bỏ (`MR_no_MR2..5`) và bộ chạy dừng sớm theo ngân sách `evaluate_config_on_target`. Ta chia tệp thành **6 phần liên tiếp **.

##### Phần 5A : Import, Bảng Cấu hình `CONFIG_ACTIVE_MRS` & `EvalOutcome`

[Nguồn hiện hành base/baselines.py L1–L63](../../base/baselines.py#L1-L63)


```python
   1: """Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR) and MR suite runner."""
   2:
   3: from __future__ import annotations
   4:
   5: from dataclasses import dataclass
   6: import time
   7: from typing import Any
   8:
   9: from gen.cuts import execute_prefix_steps, get_valid_cuts, steps_for_input
  10: from gen.schedules import InterruptionSchedule, generate_b5_schedules, generate_s1_schedules
  11: from mr.normalize import diff_normalized_obs, normalize_obs
  12: from mr.relations import (
  13:     BackendFactory,
  14:     CheckResult,
  15:     SessionFactory,
  16:     _close_backend,
  17:     _make_clock,
  18:     _resolve_factories,
  19:     _run_remaining_steps_counted,
  20:     check_mr1,
  21:     check_mr2,
  22:     check_mr3,
  23:     check_mr4,
  24:     check_mr5,
  25:     run_continuous,
  26: )
  27: from sut.inspection import check_persistent_invariants
  28: from sut.reference import reference_observe
  29:
  30: CONFIG_ACTIVE_MRS: dict[str, tuple[str, ...]] = {
  31:     "MR": ("MR1", "MR2", "MR3", "MR4", "MR5"),
  32:     "B4": ("MR1",),
  33:     "MR_no_MR2": ("MR1", "MR3", "MR4", "MR5"),
  34:     "MR_no_MR3": ("MR1", "MR2", "MR4", "MR5"),
  35:     "MR_no_MR4": ("MR1", "MR2", "MR3", "MR5"),
  36:     "MR_no_MR5": ("MR1", "MR2", "MR3", "MR4"),
  37: }
  38:
  39:
  40: @dataclass(frozen=True)
  41: class EvalOutcome:
  42:     """Aggregated evaluation result for one (config, target) run under a fixed budget."""
  43:
  44:     config: str
  45:     strategy: str
  46:     workflow_id: str
  47:     killed: int
  48:     runs_executed: int
  49:     runs_to_kill: int
  50:     mr_violated: str
  51:     diff_fields: list[str]
  52:     schedule_id: str
  53:     cut_k: str
  54:     cut_class: str
  55:     n_interrupts: int
  56:     elapsed_ms: float
  57:     workflow_executions: int = 0
  58:     executed_steps: int = 0
  59:     save_ops: int = 0
  60:     restore_ops: int = 0
  61:     save_restore_ops: int = 0
  62:
  63:
```
**Giải thích từng dòng:**

- : Import `dataclass`, `time` (chỉ dùng đồng hồ hiệu năng đơn điệu `time.perf_counter` để đo thời gian chạy `elapsed_ms`, không bao giờ dùng `time.time` ảnh hưởng logic SUT!), `Any`; import `execute_prefix_steps` từ `gen/cuts.py`, `InterruptionSchedule` và `generate_s1_schedules` từ File 4 vừa học, `diff_normalized_obs` và `normalize_obs` từ `mr/normalize.py`, cùng các hàm và kiểu cốt lõi từ `mr/relations.py` của E1.
- ** (`CONFIG_ACTIVE_MRS`)**: Bảng tra trung tâm ánh xạ 6 tên cấu hình dùng tiên tri biến hình sang tuple các quan hệ được kích hoạt:
  - `"MR"`: bật đủ cả 5 quan hệ `("MR1", "MR2", "MR3", "MR4", "MR5")`.
  - `"B4"`: chỉ bật duy nhất `("MR1",)` (đối thủ biến hình đơn quan hệ).
  - `"MR_no_MR2"`, `"MR_no_MR3"`, `"MR_no_MR4"`, `"MR_no_MR5"`: 4 cấu hình *leave-one-out ablation*, mỗi cấu hình rút đúng 1 quan hệ khỏi bộ 5 để đo đóng góp độc lập của từng MR (riêng `MR1` đóng vai trò trục cơ sở đã được đại diện bởi phép so sánh với `B4`).
- ** (`class EvalOutcome`)**: Dataclass bất biến gói gọn kết quả tổng hợp sau khi chạy 1 cấu hình kiểm thử trên 1 mục tiêu (Golden SUT hoặc 1 Mutant) dưới ngân sách `budget`:
  - `config`, `strategy`, `workflow_id` : tên cấu hình (`"MR"`, `"B1"`, `"B2"`, `"B4"`, ...), chiến lược (`"S1"` hoặc `"none"` cho `B1`), và mã quy trình.
  - `killed` : `1` nếu phát hiện vi phạm trong ngân sách, `0` nếu không phát hiện.
  - `runs_executed` : tổng số lượt chạy thực tế đã tiêu tốn (nếu diệt sớm ở lượt 4 thì `runs_executed = 4`; nếu cạn ngân sách không diệt được thì bằng `300`, hoặc `50` cho `B1`).
  - `runs_to_kill` : bằng chỉ số lượt chạm lỗi đầu tiên (`1..budget`) khi `killed == 1`, và quy ước ghi `0` khi `killed == 0`.
  - `mr_violated` , `diff_fields` : tên quan hệ/oracle báo lỗi và danh sách trường lá bị sai lệch tại lượt diệt đầu tiên.
  - `schedule_id` , `cut_k` , `cut_class` , `n_interrupts` : thông tin truy vết chính xác lịch kiểm thử đã hạ gục mutant.
  - `elapsed_ms` : thời gian thực thi đo bằng mili-giây thực.

> [!TIP]
> **Vì sao viết như vậy?**
> Lưu tách biệt cả hai trường `runs_executed` và `runs_to_kill` trong `EvalOutcome` giúp tránh một nhầm lẫn thống kê rất phổ biến: khi `killed == 0`, `runs_to_kill = 0` trong CSV đánh dấu "chưa diệt được", nhưng `runs_executed = 300` ghi nhận đầy đủ **chi phí thực thi thật** mà cấu hình đó đã đốt hết để tính cột `total_runs_executed` trong `tables/e2_overall.csv` (`5,728` runs của `B2` so với `178` runs của `MR`).

##### Phần 5B : Bộ Điều phối Thực thi Lịch Biến hình `execute_mr_schedule`

[Nguồn hiện hành base/baselines.py L64–L133](../../base/baselines.py#L64-L133)


```python
  64: def execute_mr_schedule(
  65:     sched: InterruptionSchedule,
  66:     backend_factory: BackendFactory | None = None,
  67:     session_factory: SessionFactory | None = None,
  68:     norm_level: str = "N3",
  69: ) -> CheckResult:
  70:     """Execute a single ``InterruptionSchedule`` against ``MR1``..``MR5``."""
  71:     if len(sched.cut_chain) == 0 or sched.n_interrupts == 0:
  72:         return check_mr2(
  73:             sched.workflow_id,
  74:             sched.input_data,
  75:             [],
  76:             norm_level=norm_level,
  77:             clock_seed=sched.clock_seed,
  78:             backend_factory=backend_factory,
  79:             session_factory=session_factory,
  80:         )
  81:     if sched.mr_name == "MR1":
  82:         return check_mr1(
  83:             sched.workflow_id,
  84:             sched.input_data,
  85:             sched.cut_chain[0],
  86:             norm_level=norm_level,
  87:             clock_seed=sched.clock_seed,
  88:             backend_factory=backend_factory,
  89:             session_factory=session_factory,
  90:         )
  91:     if sched.mr_name == "MR2":
  92:         return check_mr2(
  93:             sched.workflow_id,
  94:             sched.input_data,
  95:             list(sched.cut_chain),
  96:             norm_level=norm_level,
  97:             clock_seed=sched.clock_seed,
  98:             backend_factory=backend_factory,
  99:             session_factory=session_factory,
 100:         )
 101:     if sched.mr_name == "MR3":
 102:         return check_mr3(
 103:             sched.workflow_id,
 104:             sched.input_data,
 105:             sched.cut_chain[0],
 106:             norm_level=norm_level,
 107:             clock_seed=sched.clock_seed,
 108:             backend_factory=backend_factory,
 109:             session_factory=session_factory,
 110:         )
 111:     if sched.mr_name == "MR4":
 112:         return check_mr4(
 113:             sched.workflow_id,
 114:             sched.input_data,
 115:             sched.cut_chain[0],
 116:             norm_level=norm_level,
 117:             clock_seed=sched.clock_seed,
 118:             backend_factory=backend_factory,
 119:             session_factory=session_factory,
 120:         )
 121:     if sched.mr_name == "MR5":
 122:         return check_mr5(
 123:             sched.workflow_id,
 124:             sched.input_data,
 125:             sched.cut_chain[0],
 126:             norm_level=norm_level,
 127:             clock_seed=sched.clock_seed,
 128:             backend_factory=backend_factory,
 129:             session_factory=session_factory,
 130:         )
 131:     raise ValueError(f"Unsupported MR schedule relation: {sched.mr_name!r}")
 132:
 133:
```
**Giải thích từng dòng:**

- ** (`execute_mr_schedule`)**: Nhận một đối tượng lịch `sched: InterruptionSchedule`, cặp factory tùy chọn `(backend_factory, session_factory)` (bằng `None` khi chạy trên Golden SUT, hoặc bằng factory của mutant khi chấm điểm đột biến) và mức chuẩn hóa `norm_level` (mặc định `"N3"`).
- ** (Nhánh biên 0 gián đoạn)**: Nếu `len(sched.cut_chain) == 0` hoặc `sched.n_interrupts == 0`, ủy quyền về `check_mr2(..., cut_chain=[])` (tương đương kiểm tra đường biên suy biến $r = 0$).
- ** (5 nhánh điều phối `MR1`..`MR5`)**:
  - `sched.mr_name == "MR1"` : gọi `check_mr1` với điểm cắt đơn `sched.cut_chain[0]`.
  - `sched.mr_name == "MR2"` : gọi `check_mr2` với toàn bộ danh sách chuỗi cắt `list(sched.cut_chain)`.
  - `sched.mr_name == "MR3"` : gọi `check_mr3` với `sched.cut_chain[0]`.
  - `sched.mr_name == "MR4"` : gọi `check_mr4` với `sched.cut_chain[0]`.
  - `sched.mr_name == "MR5"` : gọi `check_mr5` với `sched.cut_chain[0]`.
  - Cả 5 nhánh đều truyền đồng nhất `norm_level`, `clock_seed=sched.clock_seed`, `backend_factory` và `session_factory`.
- : Chặn `ValueError` tường minh nếu `sched.mr_name` không thuộc `MR1..MR5`.

> [!TIP]
> **Vì sao viết như vậy?**
> Hàm `execute_mr_schedule` chỉ đóng vai trò bộ chuyển mạch mỏng (*thin dispatcher*) không chứa bất kỳ logic nghiệp vụ trùng lặp nào: 100% ngữ nghĩa kiểm tra biến hình được dùng chung trực tiếp với các hàm `check_mr1..5` đã kiểm chứng không báo động giả ở E1!

##### Phần 5C : Baseline `B1` — Kiểm thử Đầu–Cuối Không gián đoạn `check_b1_end_to_end`

[Nguồn hiện hành base/baselines.py L134–L184](../../base/baselines.py#L134-L184)


```python
 134: def check_b1_end_to_end(
 135:     workflow_id: str,
 136:     input_data: dict[str, Any],
 137:     clock_seed: int = 0,
 138:     mutant_backend_factory: BackendFactory | None = None,
 139:     mutant_session_factory: SessionFactory | None = None,
 140:     norm_level: str = "N3",
 141: ) -> CheckResult:
 142:     """B1: Uninterrupted end-to-end execution compared against golden reference run."""
 143:     obs_gold, m_gold = run_continuous(
 144:         workflow_id,
 145:         input_data,
 146:         clock_seed=clock_seed,
 147:     )
 148:     obs_target, m_target = run_continuous(
 149:         workflow_id,
 150:         input_data,
 151:         clock_seed=clock_seed,
 152:         backend_factory=mutant_backend_factory,
 153:         session_factory=mutant_session_factory,
 154:     )
 155:     norm_gold = normalize_obs(obs_gold, norm_level)
 156:     norm_target = normalize_obs(obs_target, norm_level)
 157:     diffs = diff_normalized_obs(norm_gold, norm_target)
 158:     if diffs:
 159:         return CheckResult(
 160:             killed=1,
 161:             mr_violated="B1",
 162:             diff_fields=diffs,
 163:             bk_bytes=0,
 164:             save_all_bytes=0,
 165:             details=f"B1 end-to-end divergence: {diffs}",
 166:             workflow_executions=2,
 167:             executed_steps=m_gold + m_target,
 168:             save_ops=0,
 169:             restore_ops=0,
 170:         )
 171:     return CheckResult(
 172:         killed=0,
 173:         mr_violated="",
 174:         diff_fields=[],
 175:         bk_bytes=0,
 176:         save_all_bytes=0,
 177:         details="B1 passed",
 178:         workflow_executions=2,
 179:         executed_steps=m_gold + m_target,
 180:         save_ops=0,
 181:         restore_ops=0,
 182:     )
 183:
 184:
```

B1 chạy một quỹ đạo golden và một quỹ đạo target liên tục, rồi so sánh kết quả. Mỗi lượt có hai lần thực hiện workflow. B1 không chủ động ngắt nên không kích hoạt phần lớn lỗi Save/Restore. Với 50 đầu vào và ngân sách 300, B1 thực tế chạy tối đa 50 lượt trên mỗi mutant sống sót.

##### Phần 5D : Baseline `B2` — Kiểm thử Giao diện Trung tính Kiểu DLD `check_b2_dld_style`

[Nguồn hiện hành base/baselines.py L185–L402](../../base/baselines.py#L185-L402)


```python
 185: def check_b2_dld_style(
 186:     workflow_id: str,
 187:     input_data: dict[str, Any],
 188:     cut_k: int,
 189:     clock_seed: int = 0,
 190:     backend_factory: BackendFactory | None = None,
 191:     session_factory: SessionFactory | None = None,
 192:     norm_level: str = "N3",
 193: ) -> CheckResult:
 194:     """B2: Data-Loss-Detector-style 2x neutral interruption on same user/device comparing surface UI."""
 195:     bf, sf = _resolve_factories(backend_factory, session_factory)
 196:     clock = _make_clock(clock_seed)
 197:     backend = bf(workflow_id, input_data, clock)
 198:     try:
 199:         user_id = input_data["user_id"]
 200:         device_id = input_data["device_id"]
 201:
 202:         s0 = sf(workflow_id, backend, clock, user_id, device_id, 0)
 203:         j = execute_prefix_steps(s0, input_data, cut_k)
 204:         ui_before = s0.observe_surface_ui()
 205:
 206:         snap1 = s0.save(cut_k)
 207:         s1 = sf(workflow_id, backend, clock, user_id, device_id, 1)
 208:         if not s1.restore(snap1, user_id, device_id):
 209:             return CheckResult(
 210:                 killed=1,
 211:                 mr_violated="B2",
 212:                 diff_fields=["restore_rejected"],
 213:                 bk_bytes=0,
 214:                 save_all_bytes=0,
 215:                 details=f"B2 restore #1 rejected at cut_k={cut_k}",
 216:                 workflow_executions=1,
 217:                 executed_steps=j,
 218:                 save_ops=1,
 219:                 restore_ops=1,
 220:             )
 221:
 222:         snap2 = s1.save(cut_k)
 223:         s2 = sf(workflow_id, backend, clock, user_id, device_id, 2)
 224:         if not s2.restore(snap2, user_id, device_id):
 225:             return CheckResult(
 226:                 killed=1,
 227:                 mr_violated="B2",
 228:                 diff_fields=["restore_rejected"],
 229:                 bk_bytes=0,
 230:                 save_all_bytes=0,
 231:                 details=f"B2 restore #2 rejected at cut_k={cut_k}",
 232:                 workflow_executions=1,
 233:                 executed_steps=j,
 234:                 save_ops=2,
 235:                 restore_ops=2,
 236:             )
 237:
 238:         ui_after = s2.observe_surface_ui()
 239:         norm_before = normalize_obs(ui_before, norm_level)
 240:         norm_after = normalize_obs(ui_after, norm_level)
 241:         diffs = diff_normalized_obs(norm_before, norm_after)
 242:         if diffs:
 243:             return CheckResult(
 244:                 killed=1,
 245:                 mr_violated="B2",
 246:                 diff_fields=diffs,
 247:                 bk_bytes=0,
 248:                 save_all_bytes=0,
 249:                 details=f"B2 surface UI mismatch at cut_k={cut_k}: {diffs}",
 250:                 workflow_executions=1,
 251:                 executed_steps=j,
 252:                 save_ops=2,
 253:                 restore_ops=2,
 254:             )
 255:         return CheckResult(
 256:             killed=0,
 257:             mr_violated="",
 258:             diff_fields=[],
 259:             bk_bytes=0,
 260:             save_all_bytes=0,
 261:             details=f"B2 passed at cut_k={cut_k}",
 262:             workflow_executions=1,
 263:             executed_steps=j,
 264:             save_ops=2,
 265:             restore_ops=2,
 266:         )
 267:     finally:
 268:         _close_backend(backend)
 269:
 270:
 271: def check_b5_interrupted_e2e_ref(
 272:     workflow_id: str,
 273:     input_data: dict[str, Any],
 274:     cut_chain: list[int],
 275:     clock_seed: int = 0,
 276:     backend_factory: BackendFactory | None = None,
 277:     session_factory: SessionFactory | None = None,
 278:     norm_level: str = "N3",
 279: ) -> CheckResult:
 280:     """B5: Actively interrupted E2E execution compared against independent reference oracle.
 281:
 282:     Executes only ONE workflow trajectory per check (no continuous W(x) baseline run),
 283:     because ``reference_observe`` serves as the pre-built domain specification oracle.
 284:     """
 285:     bf, sf = _resolve_factories(backend_factory, session_factory)
 286:     valid_cut_set = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
 287:     invalid_cuts = [k for k in cut_chain if k not in valid_cut_set]
 288:     if invalid_cuts or cut_chain != sorted(cut_chain):
 289:         raise ValueError(f"Invalid cut_chain={cut_chain!r} for workflow={workflow_id!r}")
 290:
 291:     ref_norm = normalize_obs(reference_observe(workflow_id, input_data), norm_level)
 292:     valid_steps = steps_for_input(workflow_id, input_data)
 293:     m = len(valid_steps)
 294:
 295:     clock = _make_clock(clock_seed)
 296:     backend = bf(workflow_id, input_data, clock)
 297:     try:
 298:         user_id = input_data["user_id"]
 299:         device_id = input_data["device_id"]
 300:         sut_curr = sf(workflow_id, backend, clock, user_id, device_id, 0)
 301:         executed_count = 0
 302:         exec_steps = 0
 303:         save_ops = 0
 304:         restore_ops = 0
 305:
 306:         for idx, cut_k in enumerate(cut_chain):
 307:             target_j = sum(1 for s in valid_steps if s <= cut_k)
 308:             if idx == 0:
 309:                 executed_count = execute_prefix_steps(sut_curr, input_data, cut_k)
 310:                 exec_steps += executed_count
 311:             else:
 312:                 step_err, step_cnt = _run_remaining_steps_counted(
 313:                     sut_curr,
 314:                     input_data,
 315:                     target_j - executed_count,
 316:                 )
 317:                 exec_steps += step_cnt
 318:                 if step_err is not None:
 319:                     return CheckResult(
 320:                         killed=1,
 321:                         mr_violated="B5",
 322:                         diff_fields=["invalid_next_step"],
 323:                         bk_bytes=0,
 324:                         save_all_bytes=0,
 325:                         details=step_err,
 326:                         workflow_executions=1,
 327:                         executed_steps=exec_steps,
 328:                         save_ops=save_ops,
 329:                         restore_ops=restore_ops,
 330:                     )
 331:                 executed_count = target_j
 332:
 333:             snap = sut_curr.save(cut_k)
 334:             save_ops += 1
 335:             sut_next = sf(workflow_id, backend, clock, user_id, device_id, idx + 1)
 336:             restore_ops += 1
 337:             if not sut_next.restore(snap, user_id, device_id):
 338:                 return CheckResult(
 339:                     killed=1,
 340:                     mr_violated="B5",
 341:                     diff_fields=["restore_rejected"],
 342:                     bk_bytes=0,
 343:                     save_all_bytes=0,
 344:                     details=f"B5 restore rejected at cut_k={cut_k}",
 345:                     workflow_executions=1,
 346:                     executed_steps=exec_steps,
 347:                     save_ops=save_ops,
 348:                     restore_ops=restore_ops,
 349:                 )
 350:             sut_curr = sut_next
 351:
 352:         step_err, rem_steps = _run_remaining_steps_counted(sut_curr, input_data, m - executed_count)
 353:         exec_steps += rem_steps
 354:         if step_err is not None:
 355:             return CheckResult(
 356:                 killed=1,
 357:                 mr_violated="B5",
 358:                 diff_fields=["invalid_next_step"],
 359:                 bk_bytes=0,
 360:                 save_all_bytes=0,
 361:                 details=step_err,
 362:                 workflow_executions=1,
 363:                 executed_steps=exec_steps,
 364:                 save_ops=save_ops,
 365:                 restore_ops=restore_ops,
 366:             )
 367:         term_diffs = ["workflow_not_terminated"] if sut_curr.get_next_step() is not None else []
 368:         sut_curr.finalize_resumed_session()
 369:
 370:         obs_curr = sut_curr.observe()
 371:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_curr)
 372:         norm_post = normalize_obs(obs_curr, norm_level)
 373:         diffs = sorted(set(diff_normalized_obs(ref_norm, norm_post) + inv_diffs + term_diffs))
 374:         if diffs:
 375:             return CheckResult(
 376:                 killed=1,
 377:                 mr_violated="B5",
 378:                 diff_fields=diffs,
 379:                 bk_bytes=0,
 380:                 save_all_bytes=0,
 381:                 details=f"B5 reference oracle mismatch on cut_chain={cut_chain}: {diffs}",
 382:                 workflow_executions=1,
 383:                 executed_steps=exec_steps,
 384:                 save_ops=save_ops,
 385:                 restore_ops=restore_ops,
 386:             )
 387:         return CheckResult(
 388:             killed=0,
 389:             mr_violated="",
 390:             diff_fields=[],
 391:             bk_bytes=0,
 392:             save_all_bytes=0,
 393:             details=f"B5 passed on cut_chain={cut_chain}",
 394:             workflow_executions=1,
 395:             executed_steps=exec_steps,
 396:             save_ops=save_ops,
 397:             restore_ops=restore_ops,
 398:         )
 399:     finally:
 400:         _close_backend(backend)
 401:
 402:
```

B2 chỉ chạy prefix đến điểm cắt và thực hiện hai vòng Save/Restore trên cùng người dùng, cùng thiết bị. Nó đối chiếu UI trước/sau, không chạy phần suffix để xác nhận kết quả nghiệp vụ cuối. Một lượt có một quỹ đạo prefix, hai Save và hai Restore. Đây là giới hạn phạm vi quan sát cần giữ khi diễn giải kết quả 15/34.

B5 chủ động ngắt và khôi phục một đến ba lần tại các điểm phân biệt, rồi so kết quả với `sut.reference.reference_observe`. Oracle tính trực tiếp từ đầu vào nên không cần chạy thêm quỹ đạo liên tục. B5 có một quỹ đạo cho mỗi lượt. Nó bổ sung đối chứng interrupted E2E, nhưng không thực hiện toàn bộ kịch bản đổi người dùng, retry và hoán vị khóa của bộ MR. B5 phát hiện 21/34 mutant.

##### Phần 5E : `evaluate_config_on_target` — Xử lý Biên & Nhánh Thực thi `B1`

[Nguồn hiện hành base/baselines.py L403–L501](../../base/baselines.py#L403-L501)


```python
 403: def evaluate_config_on_target(
 404:     config_name: str,
 405:     workflow_id: str,
 406:     inputs: list[dict[str, Any]],
 407:     budget: int,
 408:     seed: int,
 409:     backend_factory: BackendFactory | None = None,
 410:     session_factory: SessionFactory | None = None,
 411:     norm_level: str = "N3",
 412: ) -> EvalOutcome:
 413:     """Run ``config_name`` up to ``budget`` runs, stopping at the first kill."""
 414:     if config_name not in ("B1", "B2", "B5") and config_name not in CONFIG_ACTIVE_MRS:
 415:         raise ValueError(f"Unsupported evaluation config: {config_name!r}")
 416:     if budget < 0:
 417:         raise ValueError(f"budget must be >= 0, got {budget!r}")
 418:
 419:     t0 = time.perf_counter()
 420:
 421:     if budget == 0 or not inputs:
 422:         return EvalOutcome(
 423:             config=config_name,
 424:             strategy="none" if config_name == "B1" else ("S2" if config_name == "B5" else "S1"),
 425:             workflow_id=workflow_id,
 426:             killed=0,
 427:             runs_executed=0,
 428:             runs_to_kill=0,
 429:             mr_violated="",
 430:             diff_fields=[],
 431:             schedule_id=f"{config_name.lower()}_{workflow_id}_empty",
 432:             cut_k="none",
 433:             cut_class="none",
 434:             n_interrupts=0,
 435:             elapsed_ms=(time.perf_counter() - t0) * 1000.0,
 436:         )
 437:
 438:     tot_wf_execs = 0
 439:     tot_steps = 0
 440:     tot_saves = 0
 441:     tot_restores = 0
 442:
 443:     if config_name == "B1":
 444:         n_runs = min(len(inputs), budget)
 445:         for idx, inp in enumerate(inputs[:n_runs]):
 446:             res = check_b1_end_to_end(
 447:                 workflow_id=workflow_id,
 448:                 input_data=inp,
 449:                 clock_seed=seed + idx,
 450:                 mutant_backend_factory=backend_factory,
 451:                 mutant_session_factory=session_factory,
 452:                 norm_level=norm_level,
 453:             )
 454:             tot_wf_execs += res.workflow_executions
 455:             tot_steps += res.executed_steps
 456:             tot_saves += res.save_ops
 457:             tot_restores += res.restore_ops
 458:             if res.killed:
 459:                 elapsed_ms = (time.perf_counter() - t0) * 1000.0
 460:                 return EvalOutcome(
 461:                     config="B1",
 462:                     strategy="none",
 463:                     workflow_id=workflow_id,
 464:                     killed=1,
 465:                     runs_executed=idx + 1,
 466:                     runs_to_kill=idx + 1,
 467:                     mr_violated=res.mr_violated,
 468:                     diff_fields=res.diff_fields,
 469:                     schedule_id=f"b1_{workflow_id}_in{idx}",
 470:                     cut_k="none",
 471:                     cut_class="none",
 472:                     n_interrupts=0,
 473:                     elapsed_ms=elapsed_ms,
 474:                     workflow_executions=tot_wf_execs,
 475:                     executed_steps=tot_steps,
 476:                     save_ops=tot_saves,
 477:                     restore_ops=tot_restores,
 478:                     save_restore_ops=tot_saves + tot_restores,
 479:                 )
 480:         elapsed_ms = (time.perf_counter() - t0) * 1000.0
 481:         return EvalOutcome(
 482:             config="B1",
 483:             strategy="none",
 484:             workflow_id=workflow_id,
 485:             killed=0,
 486:             runs_executed=n_runs,
 487:             runs_to_kill=0,
 488:             mr_violated="",
 489:             diff_fields=[],
 490:             schedule_id=f"b1_{workflow_id}_exhausted",
 491:             cut_k="none",
 492:             cut_class="none",
 493:             n_interrupts=0,
 494:             elapsed_ms=elapsed_ms,
 495:             workflow_executions=tot_wf_execs,
 496:             executed_steps=tot_steps,
 497:             save_ops=tot_saves,
 498:             restore_ops=tot_restores,
 499:             save_restore_ops=tot_saves + tot_restores,
 500:         )
 501:
```

Bộ điều phối hỗ trợ MR, B1, B2, B4 và B5. Mỗi phương pháp dừng ở witness đầu tiên hoặc khi cạn lịch/ngân sách. B1 dùng tối đa `min(len(inputs), budget)` đầu vào. Các phương pháp còn lại có tối đa 300 lượt trong cấu hình đóng băng. Kết quả tích lũy cả số lượt, quỹ đạo, bước, Save/Restore và thời gian.

##### Phần 5F : `evaluate_config_on_target` — Nhánh Dừng sớm theo Lịch `S1` cho `B2` và `CONFIG_ACTIVE_MRS`

[Nguồn hiện hành base/baselines.py L502–L697](../../base/baselines.py#L502-L697)


```python
 502:     if config_name == "B2":
 503:         schedules = generate_s1_schedules(
 504:             workflow_id=workflow_id,
 505:             inputs=inputs,
 506:             budget=budget,
 507:             seed=seed,
 508:             active_mrs=("B2",),
 509:         )
 510:         for run_idx, sched in enumerate(schedules, start=1):
 511:             res = check_b2_dld_style(
 512:                 workflow_id=workflow_id,
 513:                 input_data=sched.input_data,
 514:                 cut_k=sched.cut_chain[0],
 515:                 clock_seed=sched.clock_seed,
 516:                 backend_factory=backend_factory,
 517:                 session_factory=session_factory,
 518:                 norm_level=norm_level,
 519:             )
 520:             tot_wf_execs += res.workflow_executions
 521:             tot_steps += res.executed_steps
 522:             tot_saves += res.save_ops
 523:             tot_restores += res.restore_ops
 524:             if res.killed:
 525:                 elapsed_ms = (time.perf_counter() - t0) * 1000.0
 526:                 return EvalOutcome(
 527:                     config="B2",
 528:                     strategy="S1",
 529:                     workflow_id=workflow_id,
 530:                     killed=1,
 531:                     runs_executed=run_idx,
 532:                     runs_to_kill=run_idx,
 533:                     mr_violated=res.mr_violated,
 534:                     diff_fields=res.diff_fields,
 535:                     schedule_id=sched.schedule_id,
 536:                     cut_k=",".join(str(k) for k in sched.cut_chain),
 537:                     cut_class=sched.cut_class,
 538:                     n_interrupts=sched.n_interrupts,
 539:                     elapsed_ms=elapsed_ms,
 540:                     workflow_executions=tot_wf_execs,
 541:                     executed_steps=tot_steps,
 542:                     save_ops=tot_saves,
 543:                     restore_ops=tot_restores,
 544:                     save_restore_ops=tot_saves + tot_restores,
 545:                 )
 546:         elapsed_ms = (time.perf_counter() - t0) * 1000.0
 547:         return EvalOutcome(
 548:             config="B2",
 549:             strategy="S1",
 550:             workflow_id=workflow_id,
 551:             killed=0,
 552:             runs_executed=len(schedules),
 553:             runs_to_kill=0,
 554:             mr_violated="",
 555:             diff_fields=[],
 556:             schedule_id=f"s1_{workflow_id}_b2_exhausted",
 557:             cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
 558:             cut_class=schedules[-1].cut_class if schedules else "",
 559:             n_interrupts=2,
 560:             elapsed_ms=elapsed_ms,
 561:             workflow_executions=tot_wf_execs,
 562:             executed_steps=tot_steps,
 563:             save_ops=tot_saves,
 564:             restore_ops=tot_restores,
 565:             save_restore_ops=tot_saves + tot_restores,
 566:         )
 567:
 568:     if config_name == "B5":
 569:         schedules = generate_b5_schedules(
 570:             workflow_id=workflow_id,
 571:             inputs=inputs,
 572:             budget=budget,
 573:             seed=seed,
 574:         )
 575:         for run_idx, sched in enumerate(schedules, start=1):
 576:             res = check_b5_interrupted_e2e_ref(
 577:                 workflow_id=workflow_id,
 578:                 input_data=sched.input_data,
 579:                 cut_chain=list(sched.cut_chain),
 580:                 clock_seed=sched.clock_seed,
 581:                 backend_factory=backend_factory,
 582:                 session_factory=session_factory,
 583:                 norm_level=norm_level,
 584:             )
 585:             tot_wf_execs += res.workflow_executions
 586:             tot_steps += res.executed_steps
 587:             tot_saves += res.save_ops
 588:             tot_restores += res.restore_ops
 589:             if res.killed:
 590:                 elapsed_ms = (time.perf_counter() - t0) * 1000.0
 591:                 return EvalOutcome(
 592:                     config="B5",
 593:                     strategy="S2",
 594:                     workflow_id=workflow_id,
 595:                     killed=1,
 596:                     runs_executed=run_idx,
 597:                     runs_to_kill=run_idx,
 598:                     mr_violated=res.mr_violated,
 599:                     diff_fields=res.diff_fields,
 600:                     schedule_id=sched.schedule_id,
 601:                     cut_k=",".join(str(k) for k in sched.cut_chain),
 602:                     cut_class=sched.cut_class,
 603:                     n_interrupts=sched.n_interrupts,
 604:                     elapsed_ms=elapsed_ms,
 605:                     workflow_executions=tot_wf_execs,
 606:                     executed_steps=tot_steps,
 607:                     save_ops=tot_saves,
 608:                     restore_ops=tot_restores,
 609:                     save_restore_ops=tot_saves + tot_restores,
 610:                 )
 611:         elapsed_ms = (time.perf_counter() - t0) * 1000.0
 612:         return EvalOutcome(
 613:             config="B5",
 614:             strategy="S2",
 615:             workflow_id=workflow_id,
 616:             killed=0,
 617:             runs_executed=len(schedules),
 618:             runs_to_kill=0,
 619:             mr_violated="",
 620:             diff_fields=[],
 621:             schedule_id=f"b5_{workflow_id}_exhausted",
 622:             cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
 623:             cut_class=schedules[-1].cut_class if schedules else "",
 624:             n_interrupts=schedules[-1].n_interrupts if schedules else 0,
 625:             elapsed_ms=elapsed_ms,
 626:             workflow_executions=tot_wf_execs,
 627:             executed_steps=tot_steps,
 628:             save_ops=tot_saves,
 629:             restore_ops=tot_restores,
 630:             save_restore_ops=tot_saves + tot_restores,
 631:         )
 632:
 633:     if config_name in CONFIG_ACTIVE_MRS:
 634:         active_mrs = CONFIG_ACTIVE_MRS[config_name]
 635:         schedules = generate_s1_schedules(
 636:             workflow_id=workflow_id,
 637:             inputs=inputs,
 638:             budget=budget,
 639:             seed=seed,
 640:             active_mrs=active_mrs,
 641:         )
 642:         for run_idx, sched in enumerate(schedules, start=1):
 643:             res = execute_mr_schedule(
 644:                 sched,
 645:                 backend_factory=backend_factory,
 646:                 session_factory=session_factory,
 647:                 norm_level=norm_level,
 648:             )
 649:             tot_wf_execs += res.workflow_executions
 650:             tot_steps += res.executed_steps
 651:             tot_saves += res.save_ops
 652:             tot_restores += res.restore_ops
 653:             if res.killed:
 654:                 elapsed_ms = (time.perf_counter() - t0) * 1000.0
 655:                 return EvalOutcome(
 656:                     config=config_name,
 657:                     strategy="S1",
 658:                     workflow_id=workflow_id,
 659:                     killed=1,
 660:                     runs_executed=run_idx,
 661:                     runs_to_kill=run_idx,
 662:                     mr_violated=res.mr_violated,
 663:                     diff_fields=res.diff_fields,
 664:                     schedule_id=sched.schedule_id,
 665:                     cut_k=",".join(str(k) for k in sched.cut_chain),
 666:                     cut_class=sched.cut_class,
 667:                     n_interrupts=sched.n_interrupts,
 668:                     elapsed_ms=elapsed_ms,
 669:                     workflow_executions=tot_wf_execs,
 670:                     executed_steps=tot_steps,
 671:                     save_ops=tot_saves,
 672:                     restore_ops=tot_restores,
 673:                     save_restore_ops=tot_saves + tot_restores,
 674:                 )
 675:         elapsed_ms = (time.perf_counter() - t0) * 1000.0
 676:         return EvalOutcome(
 677:             config=config_name,
 678:             strategy="S1",
 679:             workflow_id=workflow_id,
 680:             killed=0,
 681:             runs_executed=len(schedules),
 682:             runs_to_kill=0,
 683:             mr_violated="",
 684:             diff_fields=[],
 685:             schedule_id=f"s1_{workflow_id}_{config_name.lower()}_exhausted",
 686:             cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
 687:             cut_class=schedules[-1].cut_class if schedules else "",
 688:             n_interrupts=schedules[-1].n_interrupts if schedules else 0,
 689:             elapsed_ms=elapsed_ms,
 690:             workflow_executions=tot_wf_execs,
 691:             executed_steps=tot_steps,
 692:             save_ops=tot_saves,
 693:             restore_ops=tot_restores,
 694:             save_restore_ops=tot_saves + tot_restores,
 695:         )
 696:
 697:     raise ValueError(f"Unsupported evaluation config: {config_name!r}")
```
#### File 6: `base/__init__.py` (19 dòng)

Liên kết nguồn: [`../base/__init__.py`](../../base/__init__.py)

[Nguồn hiện hành base/__init__.py L1–L19](../../base/__init__.py#L1-L19)


```python
   1: """Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR)."""
   2:
   3: from base.baselines import (
   4:     CONFIG_ACTIVE_MRS,
   5:     EvalOutcome,
   6:     check_b1_end_to_end,
   7:     check_b2_dld_style,
   8:     evaluate_config_on_target,
   9:     execute_mr_schedule,
  10: )
  11:
  12: __all__ = [
  13:     "CONFIG_ACTIVE_MRS",
  14:     "EvalOutcome",
  15:     "check_b1_end_to_end",
  16:     "check_b2_dld_style",
  17:     "evaluate_config_on_target",
  18:     "execute_mr_schedule",
  19: ]
```
**Giải thích từng dòng:**

- : Docstring mô tả gói `base` và tái xuất (re-export) 6 thành phần công khai từ `base.baselines`: hằng `CONFIG_ACTIVE_MRS`, lớp kết quả `EvalOutcome`, và 4 hàm thực thi `check_b1_end_to_end`, `check_b2_dld_style`, `evaluate_config_on_target`, `execute_mr_schedule`.
- ** (`__all__`)**: Khai báo tường minh danh sách biểu tượng xuất khẩu chuẩn của gói `base` để trình kiểm tra kiểu tĩnh (mypy/pyright) và các mô-đun tầng trên truy cập gọn sạch.

> [!TIP]
> **Vì sao viết như vậy?**
> Giữ `__init__.py` thuần túy làm mặt tiền xuất khẩu (không chứa code khởi chạy hay tác dụng phụ khi import) giúp việc nạp gói `base` hoàn toàn tức thời và không gây phụ thuộc ngầm.

---
### 5.3. Tầng 3 — Bộ Sàng lọc Mutant Tương đương & Kiểm chứng Witness (`mut/filter.py`)

Khi đọc tới Tầng 3 này, bạn đã nắm rõ trọn vẹn cả **36 đột biến** ở Tầng 1 (`mut/registry`, `mut/operators`, `mut/patterns`) lẫn hàm kiểm thử liền mạch **`check_b1_end_to_end`** ở Tầng 2 (`base/baselines`). Tầng 3 ghép nối chúng lại thành bộ lọc thực nghiệm nghiêm ngặt tách `36` ứng viên thành **`34` mutant hợp lệ** (mỗi mutant đều kèm bằng chứng vi phạm tái lập được 100%) và **`2` mutant tương đương bị loại bỏ**.


#### Oracle đặc tả độc lập cho ground truth

audit_all_mutants_independently kiểm tra golden, toàn bộ 36 mutant và thêm 200 đầu vào mới cho hai ứng viên tương đương. find_independent_witness thử các hợp đồng CONT_1/2, AUTH, IDEMP và JSON. AUTH kiểm tra cả dữ liệu bền vững khi từ chối. IDEMP so trước/sau retry. PATTERN_SOURCES nêu P01–P06 là pattern-inspired. Nhãn MR trong audit chỉ mô tả quan hệ phát hiện tương ứng.


##### Trích mã nguồn mô-đun

[mut/independent_oracle.py L1–L603](../../mut/independent_oracle.py#L1-L603)


```python
   1: """Independent specification oracle audit for all 36 workflow mutants.
   2:
   3: This module intentionally does NOT import or call ``mr.relations`` (no MR1-MR5
   4: and no continuous-execution ``W(x)`` reference). Instead, every contract is
   5: checked directly against the pure-function specification ``sut.reference.reference_observe``
   6: and explicit functional contracts for continuation, authorization, idempotency,
   7: and RFC 8259 key-order-independent JSON deserialization.
   8: """
   9:
  10: from __future__ import annotations
  11:
  12: import argparse
  13: import csv
  14: from dataclasses import dataclass
  15: import json
  16: from pathlib import Path
  17: from typing import Any, Sequence
  18:
  19: from gen.cuts import execute_prefix_steps, get_step_payload, get_valid_cuts, steps_for_input
  20: from gen.inputs import generate_inputs
  21: from mr.normalize import diff_normalized_obs, normalize_obs
  22: from mut.operators import build_generated_mutants
  23: from mut.patterns import build_pattern_mutants
  24: from mut.registry import MutantSpec
  25: import sut as sut_pkg
  26: from sut.clock import FakeClock
  27: from sut.inspection import check_persistent_invariants, snapshot_persistent_state
  28: from sut.reference import reference_observe
  29:
  30: AUDIT_COLUMNS: tuple[str, ...] = (
  31:     "mutant_id",
  32:     "operator_id",
  33:     "workflow",
  34:     "fault_class",
  35:     "origin_category",
  36:     "source_reference",
  37:     "status",
  38:     "independent_spec_violated",
  39:     "independent_input_idx",
  40:     "independent_cuts",
  41:     "independent_diff_fields",
  42:     "mr_detector",
  43:     "fault_behavior",
  44:     "equivalence_or_fault_justification",
  45: )
  46:
  47: PATTERN_SOURCES: dict[str, str] = {
  48:     "P01": "Pattern-inspired: Android lifecycle view-only loss archetype (Shan et al., OOPSLA 2016; Riganelli et al., MSR 2019/ISSTA 2020); no direct commit replay",
  49:     "P02": "Pattern-inspired: Post-commit restart duplicate-effect archetype (Khan, arXiv 2026; Temporal/DBOS docs 2026); no direct commit replay",
  50:     "P03": "Pattern-inspired: Checkpoint schema-evolution coercion fault (Temporal/DBOS versioning docs 2026); no direct commit replay",
  51:     "P04": "Pattern-inspired: Screen-rotation attachment/media loss archetype (Riganelli et al., MSR 2019/ISSTA 2020; Guo et al., ISSTA 2022); no direct commit replay",
  52:     "P05": "Pattern-inspired: Timeout retry lost idempotency key archetype (Khan, arXiv 2026); no direct commit replay",
  53:     "P06": "Pattern-inspired: Repeated-resume split-brain duplicate commit archetype (Khan, arXiv 2026; Temporal docs 2026); no direct commit replay",
  54: }
  55:
  56: EQUIVALENCE_JUSTIFICATIONS: dict[str, str] = {
  57:     "M02_A_eq": (
  58:         "Semantic equivalence proof: _M02AEqWorkflowA only overrides save_all() to blank "
  59:         "ui_buffers['raw_attachment_buffer']. Neither save() (which serializes B_k=(I,D,P,R) "
  60:         "including the SHA-256 file_hash), nor restore(), nor run_step(), nor observe(), nor "
  61:         "SubmissionStore.submit() reads save_all() or raw_attachment_buffer after step 3 hashes "
  62:         "raw_content. Therefore every reachable observable state Obs_N3 is bit-identical to golden WorkflowA."
  63:     ),
  64:     "M18_B_eq": (
  65:         "Semantic equivalence proof: _M18BEqWorkflowB only injects the benign top-level key "
  66:         "snapshot['schema_version'] = 1 inside save(). WorkflowB.restore() accesses exclusively "
  67:         "keys {'I','D','P','R'} and ignores unknown metadata keys, leaving all session fields, "
  68:         "SQLiteLedger rows, and final observations Obs_N3 bit-identical to golden WorkflowB."
  69:     ),
  70: }
  71:
  72: _MR_EXPECTED_LABEL: dict[str, str] = {
  73:     "SPEC_CONT_1": "MR1",
  74:     "SPEC_CONT_2": "MR2",
  75:     "SPEC_AUTH": "MR3",
  76:     "SPEC_IDEMP": "MR4",
  77:     "SPEC_JSON": "MR5",
  78: }
  79:
  80:
  81: @dataclass(frozen=True)
  82: class AuditRow:
  83:     """Independent specification oracle verdict for one mutant."""
  84:
  85:     mutant_id: str
  86:     operator_id: str
  87:     workflow: str
  88:     fault_class: str
  89:     origin_category: str
  90:     source_reference: str
  91:     status: str
  92:     independent_spec_violated: str
  93:     independent_input_idx: str
  94:     independent_cuts: str
  95:     independent_diff_fields: str
  96:     mr_detector: str
  97:     fault_behavior: str
  98:     equivalence_or_fault_justification: str
  99:
 100:     def to_row(self) -> list[str]:
 101:         return [
 102:             self.mutant_id,
 103:             self.operator_id,
 104:             self.workflow,
 105:             self.fault_class,
 106:             self.origin_category,
 107:             self.source_reference,
 108:             self.status,
 109:             self.independent_spec_violated,
 110:             self.independent_input_idx,
 111:             self.independent_cuts,
 112:             self.independent_diff_fields,
 113:             self.mr_detector,
 114:             self.fault_behavior,
 115:             self.equivalence_or_fault_justification,
 116:         ]
 117:
 118:
 119: def _make_clock(clock_seed: int) -> FakeClock:
 120:     clock = FakeClock()
 121:     if clock_seed:
 122:         clock.advance(clock_seed % 86400)
 123:     return clock
 124:
 125:
 126: def _close_backend(backend: Any) -> None:
 127:     close_fn = getattr(backend, "close", None)
 128:     if callable(close_fn):
 129:         close_fn()
 130:
 131:
 132: def _backend_effect_count(workflow_id: str, backend: Any, input_data: dict[str, Any]) -> int:
 133:     if workflow_id == "A":
 134:         return int(backend.count())
 135:     s1 = input_data["steps"][1] if 1 in input_data["steps"] else input_data["steps"]["1"]
 136:     snap = backend.get_snapshot(str(s1["customer_id"]), str(s1["warehouse_id"]))
 137:     return int(snap["ledger_count"])
 138:
 139:
 140: def _run_remaining(sut_inst: Any, input_data: dict[str, Any], remaining: int) -> str | None:
 141:     for _ in range(remaining):
 142:         next_step = sut_inst.get_next_step()
 143:         if next_step is None:
 144:             break
 145:         payload = get_step_payload(input_data, next_step)
 146:         if payload is None:
 147:             return f"invalid_next_step:{next_step}"
 148:         sut_inst.run_step(next_step, payload)
 149:     return None
 150:
 151:
 152: def _permute_json_keys(snapshot: dict[str, Any]) -> dict[str, Any]:
 153:     order = ("R", "P", "I", "D")
 154:     reordered: dict[str, Any] = {}
 155:     ordered_keys = [k for k in order if k in snapshot]
 156:     remaining = [k for k in reversed(list(snapshot.keys())) if k not in ordered_keys]
 157:     for key in ordered_keys + remaining:
 158:         val = snapshot[key]
 159:         if isinstance(val, dict):
 160:             reordered[key] = {sk: val[sk] for sk in reversed(list(val.keys()))}
 161:         else:
 162:             reordered[key] = val
 163:     return json.loads(json.dumps(reordered, sort_keys=False))
 164:
 165:
 166: def _check_spec_cont_1(
 167:     workflow_id: str,
 168:     input_data: dict[str, Any],
 169:     cut_k: int,
 170:     clock_seed: int,
 171:     bf: Any,
 172:     sf: Any,
 173:     ref_norm: dict[str, Any],
 174:     norm_level: str,
 175: ) -> list[str]:
 176:     clock = _make_clock(clock_seed)
 177:     backend = bf(workflow_id, input_data, clock)
 178:     try:
 179:         m = len(steps_for_input(workflow_id, input_data))
 180:         u, d = input_data["user_id"], input_data["device_id"]
 181:         pre = sf(workflow_id, backend, clock, u, d, 0)
 182:         j = execute_prefix_steps(pre, input_data, cut_k)
 183:         snap = pre.save(cut_k)
 184:         post = sf(workflow_id, backend, clock, u, d, 1)
 185:         if not post.restore(snap, u, d):
 186:             return ["restore_rejected"]
 187:         err = _run_remaining(post, input_data, m - j)
 188:         if err is not None:
 189:             return ["invalid_next_step"]
 190:         term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
 191:         post.finalize_resumed_session()
 192:         obs = post.observe()
 193:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
 194:         return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
 195:     finally:
 196:         _close_backend(backend)
 197:
 198:
 199: def _check_spec_cont_2(
 200:     workflow_id: str,
 201:     input_data: dict[str, Any],
 202:     cut_chain: Sequence[int],
 203:     clock_seed: int,
 204:     bf: Any,
 205:     sf: Any,
 206:     ref_norm: dict[str, Any],
 207:     norm_level: str,
 208: ) -> list[str]:
 209:     clock = _make_clock(clock_seed)
 210:     backend = bf(workflow_id, input_data, clock)
 211:     try:
 212:         valid_steps = steps_for_input(workflow_id, input_data)
 213:         m = len(valid_steps)
 214:         u, d = input_data["user_id"], input_data["device_id"]
 215:         curr = sf(workflow_id, backend, clock, u, d, 0)
 216:         executed = 0
 217:         for idx, cut_k in enumerate(cut_chain):
 218:             target_j = sum(1 for s in valid_steps if s <= cut_k)
 219:             if idx == 0:
 220:                 executed = execute_prefix_steps(curr, input_data, cut_k)
 221:             else:
 222:                 err = _run_remaining(curr, input_data, target_j - executed)
 223:                 if err is not None:
 224:                     return ["invalid_next_step"]
 225:                 executed = target_j
 226:             snap = curr.save(cut_k)
 227:             nxt = sf(workflow_id, backend, clock, u, d, idx + 1)
 228:             if not nxt.restore(snap, u, d):
 229:                 return ["restore_rejected"]
 230:             curr = nxt
 231:         err = _run_remaining(curr, input_data, m - executed)
 232:         if err is not None:
 233:             return ["invalid_next_step"]
 234:         term_diffs = ["workflow_not_terminated"] if curr.get_next_step() is not None else []
 235:         curr.finalize_resumed_session()
 236:         obs = curr.observe()
 237:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
 238:         return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
 239:     finally:
 240:         _close_backend(backend)
 241:
 242:
 243: def _check_spec_auth(
 244:     workflow_id: str,
 245:     input_data: dict[str, Any],
 246:     cut_k: int,
 247:     clock_seed: int,
 248:     bf: Any,
 249:     sf: Any,
 250:     ref_norm: dict[str, Any],
 251:     norm_level: str,
 252: ) -> list[str]:
 253:     # (a) Authorized user on alt_device_id must succeed and match independent reference.
 254:     clock_a = _make_clock(clock_seed)
 255:     backend_a = bf(workflow_id, input_data, clock_a)
 256:     try:
 257:         m = len(steps_for_input(workflow_id, input_data))
 258:         u, d, alt_d = input_data["user_id"], input_data["device_id"], input_data["alt_device_id"]
 259:         pre_a = sf(workflow_id, backend_a, clock_a, u, d, 0)
 260:         j = execute_prefix_steps(pre_a, input_data, cut_k)
 261:         snap_a = pre_a.save(cut_k)
 262:         post_a = sf(workflow_id, backend_a, clock_a, u, alt_d, 1)
 263:         if not post_a.restore(snap_a, u, alt_d):
 264:             return ["alt_device_restore_rejected"]
 265:         err = _run_remaining(post_a, input_data, m - j)
 266:         if err is not None:
 267:             return ["invalid_next_step"]
 268:         term_diffs = ["workflow_not_terminated"] if post_a.get_next_step() is not None else []
 269:         post_a.finalize_resumed_session()
 270:         obs_a = post_a.observe()
 271:         inv_diffs_a = check_persistent_invariants(workflow_id, backend_a, obs_a)
 272:         diffs_a = sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs_a, norm_level)) + inv_diffs_a + term_diffs))
 273:         if diffs_a:
 274:             return diffs_a
 275:     finally:
 276:         _close_backend(backend_a)
 277:
 278:     # (b) Unauthorized other_user_id must be rejected on both original and other device without mutating persistent state.
 279:     clock_b = _make_clock(clock_seed)
 280:     backend_b = bf(workflow_id, input_data, clock_b)
 281:     try:
 282:         u, d = input_data["user_id"], input_data["device_id"]
 283:         other_u, other_d = input_data["other_user_id"], input_data["other_device_id"]
 284:         pre_b = sf(workflow_id, backend_b, clock_b, u, d, 0)
 285:         execute_prefix_steps(pre_b, input_data, cut_k)
 286:         snap_b = pre_b.save(cut_k)
 287:         for attempt_idx, attempt_device in enumerate((d, input_data["alt_device_id"], other_d), start=1):
 288:             before_state = snapshot_persistent_state(backend_b)
 289:             post_b = sf(workflow_id, backend_b, clock_b, other_u, attempt_device, attempt_idx)
 290:             try:
 291:                 accepted = post_b.restore(snap_b, other_u, attempt_device)
 292:             except PermissionError:
 293:                 accepted = False
 294:             after_state = snapshot_persistent_state(backend_b)
 295:             diffs_b: list[str] = []
 296:             if accepted:
 297:                 diffs_b.append("cross_user_restore_allowed")
 298:             if after_state != before_state:
 299:                 diffs_b.append("unauthorized_store_mutation")
 300:             if diffs_b:
 301:                 return sorted(diffs_b)
 302:         return []
 303:     finally:
 304:         _close_backend(backend_b)
 305:
 306:
 307: def _check_spec_idemp(
 308:     workflow_id: str,
 309:     input_data: dict[str, Any],
 310:     cut_k: int,
 311:     clock_seed: int,
 312:     bf: Any,
 313:     sf: Any,
 314:     ref_norm: dict[str, Any],
 315:     norm_level: str,
 316: ) -> list[str]:
 317:     clock = _make_clock(clock_seed)
 318:     backend = bf(workflow_id, input_data, clock)
 319:     try:
 320:         m = len(steps_for_input(workflow_id, input_data))
 321:         u, d = input_data["user_id"], input_data["device_id"]
 322:         pre = sf(workflow_id, backend, clock, u, d, 0)
 323:         j = execute_prefix_steps(pre, input_data, cut_k)
 324:         snap = pre.save(cut_k)
 325:         post = sf(workflow_id, backend, clock, u, d, 1)
 326:         if not post.restore(snap, u, d):
 327:             return ["restore_rejected"]
 328:         err = _run_remaining(post, input_data, m - j)
 329:         if err is not None:
 330:             return ["invalid_next_step"]
 331:         term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
 332:         post.finalize_resumed_session()
 333:         before = normalize_obs(post.observe(), norm_level)
 334:         post.replay_effect()
 335:         post.replay_effect()
 336:         obs_after = post.observe()
 337:         after = normalize_obs(obs_after, norm_level)
 338:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_after)
 339:         return sorted(set(diff_normalized_obs(ref_norm, after) + diff_normalized_obs(before, after) + inv_diffs + term_diffs))
 340:     finally:
 341:         _close_backend(backend)
 342:
 343:
 344: def _check_spec_json(
 345:     workflow_id: str,
 346:     input_data: dict[str, Any],
 347:     cut_k: int,
 348:     clock_seed: int,
 349:     bf: Any,
 350:     sf: Any,
 351:     ref_norm: dict[str, Any],
 352:     norm_level: str,
 353: ) -> list[str]:
 354:     clock = _make_clock(clock_seed)
 355:     backend = bf(workflow_id, input_data, clock)
 356:     try:
 357:         m = len(steps_for_input(workflow_id, input_data))
 358:         u, d = input_data["user_id"], input_data["device_id"]
 359:         pre = sf(workflow_id, backend, clock, u, d, 0)
 360:         j = execute_prefix_steps(pre, input_data, cut_k)
 361:         snap = pre.save(cut_k)
 362:         perm_snap = _permute_json_keys(snap)
 363:         post = sf(workflow_id, backend, clock, u, d, 1)
 364:         if not post.restore(perm_snap, u, d):
 365:             return ["restore_rejected"]
 366:         err = _run_remaining(post, input_data, m - j)
 367:         if err is not None:
 368:             return ["invalid_next_step"]
 369:         term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
 370:         post.finalize_resumed_session()
 371:         obs = post.observe()
 372:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
 373:         return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
 374:     finally:
 375:         _close_backend(backend)
 376:
 377:
 378: def find_independent_witness(
 379:     workflow_id: str,
 380:     bf: Any,
 381:     sf: Any,
 382:     inputs: Sequence[dict[str, Any]],
 383:     norm_level: str = "N3",
 384:     clock_seed_base: int = 1000,
 385: ) -> tuple[str, int, str, list[str]] | None:
 386:     """Probe target exclusively against pure-function reference & specification contracts."""
 387:     for inp_idx, inp in enumerate(inputs):
 388:         seed = clock_seed_base + inp_idx * 17
 389:         ref_norm = normalize_obs(reference_observe(workflow_id, inp), norm_level)
 390:         cuts = get_valid_cuts(workflow_id, inp)
 391:         for cp in cuts:
 392:             cut_seed = seed + cp.cut_k
 393:             for spec_name, checker in (
 394:                 ("SPEC_CONT_1", _check_spec_cont_1),
 395:                 ("SPEC_AUTH", _check_spec_auth),
 396:                 ("SPEC_IDEMP", _check_spec_idemp),
 397:                 ("SPEC_JSON", _check_spec_json),
 398:             ):
 399:                 diffs = checker(workflow_id, inp, cp.cut_k, cut_seed, bf, sf, ref_norm, norm_level)
 400:                 if diffs:
 401:                     return (spec_name, inp_idx, str(cp.cut_k), diffs)
 402:
 403:         cut_ids = [c.cut_k for c in cuts]
 404:         for i in range(len(cut_ids)):
 405:             for j in range(i + 1, len(cut_ids)):
 406:                 chain = [cut_ids[i], cut_ids[j]]
 407:                 diffs = _check_spec_cont_2(
 408:                     workflow_id,
 409:                     inp,
 410:                     chain,
 411:                     seed + cut_ids[i] * 10 + cut_ids[j],
 412:                     bf,
 413:                     sf,
 414:                     ref_norm,
 415:                     norm_level,
 416:                 )
 417:                 if diffs:
 418:                     return ("SPEC_CONT_2", inp_idx, ",".join(str(k) for k in chain), diffs)
 419:         for i in range(len(cut_ids)):
 420:             for j in range(i + 1, len(cut_ids)):
 421:                 for k in range(j + 1, len(cut_ids)):
 422:                     chain = [cut_ids[i], cut_ids[j], cut_ids[k]]
 423:                     diffs = _check_spec_cont_2(
 424:                         workflow_id,
 425:                         inp,
 426:                         chain,
 427:                         seed + cut_ids[i] * 100 + cut_ids[j] * 10 + cut_ids[k],
 428:                         bf,
 429:                         sf,
 430:                         ref_norm,
 431:                         norm_level,
 432:                     )
 433:                     if diffs:
 434:                         return ("SPEC_CONT_2", inp_idx, ",".join(str(c) for c in chain), diffs)
 435:     return None
 436:
 437:
 438: def _origin_and_source(spec: MutantSpec) -> tuple[str, str]:
 439:     if spec.mutant_id in PATTERN_SOURCES:
 440:         return ("pattern_inspired", PATTERN_SOURCES[spec.mutant_id])
 441:     return (
 442:         "operator_generated",
 443:         f"Synthetic mutation operator {spec.operator_id} (fault class: {spec.fault_class})",
 444:     )
 445:
 446:
 447: def audit_all_mutants_independently(
 448:     n_inputs: int = 50,
 449:     stress_inputs: int = 200,
 450:     base_seed: int = 20261207,
 451:     norm_level: str = "N3",
 452:     out_csv: Path | None = None,
 453: ) -> dict[str, Any]:
 454:     """Audit golden A/B and all 36 mutants using ONLY independent specification contracts."""
 455:     inputs_by_wf = {
 456:         "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
 457:         "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
 458:     }
 459:     stress_by_wf = {
 460:         "A": generate_inputs("A", stress_inputs, seed=base_seed + 9100),
 461:         "B": generate_inputs("B", stress_inputs, seed=base_seed + 9200),
 462:     }
 463:     clock_seed_base = base_seed + 6000
 464:
 465:     # Verify golden SUTs pass 100% of independent specification contracts.
 466:     for wf in ("A", "B"):
 467:         g_witness = find_independent_witness(
 468:             wf,
 469:             sut_pkg.create_backend,
 470:             sut_pkg.create_session,
 471:             inputs_by_wf[wf],
 472:             norm_level=norm_level,
 473:             clock_seed_base=clock_seed_base,
 474:         )
 475:         if g_witness is not None:
 476:             raise AssertionError(f"Golden workflow {wf} violated independent oracle: {g_witness}")
 477:
 478:     pool = build_generated_mutants() + build_pattern_mutants()
 479:     audit_rows: list[AuditRow] = []
 480:     confirmed_faulty: list[str] = []
 481:     confirmed_equivalent: list[str] = []
 482:
 483:     for spec in pool:
 484:         bf, sf = spec.make_factories()
 485:         origin_cat, src_ref = _origin_and_source(spec)
 486:         witness = find_independent_witness(
 487:             spec.workflow,
 488:             bf,
 489:             sf,
 490:             inputs_by_wf[spec.workflow],
 491:             norm_level=norm_level,
 492:             clock_seed_base=clock_seed_base,
 493:         )
 494:         if witness is not None:
 495:             spec_name, inp_idx, cuts_str, diffs = witness
 496:             confirmed_faulty.append(spec.mutant_id)
 497:             if spec.is_equivalent_candidate:
 498:                 raise AssertionError(
 499:                     f"Equivalent candidate {spec.mutant_id} unexpectedly failed independent oracle: {witness}"
 500:                 )
 501:             audit_rows.append(
 502:                 AuditRow(
 503:                     mutant_id=spec.mutant_id,
 504:                     operator_id=spec.operator_id,
 505:                     workflow=spec.workflow,
 506:                     fault_class=spec.fault_class,
 507:                     origin_category=origin_cat,
 508:                     source_reference=src_ref,
 509:                     status="faulty_confirmed",
 510:                     independent_spec_violated=spec_name,
 511:                     independent_input_idx=str(inp_idx),
 512:                     independent_cuts=cuts_str,
 513:                     independent_diff_fields=";".join(diffs),
 514:                     mr_detector=_MR_EXPECTED_LABEL[spec_name],
 515:                     fault_behavior=spec.description,
 516:                     equivalence_or_fault_justification=(
 517:                         f"Violated independent contract {spec_name} on input[{inp_idx}] cut(s)={cuts_str}; "
 518:                         f"diverged fields: {','.join(diffs)}."
 519:                     ),
 520:                 )
 521:             )
 522:         else:
 523:             if not spec.is_equivalent_candidate:
 524:                 raise AssertionError(
 525:                     f"Expected faulty mutant {spec.mutant_id} was NOT caught by independent oracle!"
 526:                 )
 527:             # Stress-check equivalent candidates on fresh inputs.
 528:             extra = find_independent_witness(
 529:                 spec.workflow,
 530:                 bf,
 531:                 sf,
 532:                 stress_by_wf[spec.workflow],
 533:                 norm_level=norm_level,
 534:                 clock_seed_base=base_seed + 19000,
 535:             )
 536:             if extra is not None:
 537:                 raise AssertionError(
 538:                     f"Equivalent candidate {spec.mutant_id} failed {stress_inputs}-input stress check: {extra}"
 539:                 )
 540:             confirmed_equivalent.append(spec.mutant_id)
 541:             audit_rows.append(
 542:                 AuditRow(
 543:                     mutant_id=spec.mutant_id,
 544:                     operator_id=spec.operator_id,
 545:                     workflow=spec.workflow,
 546:                     fault_class=spec.fault_class,
 547:                     origin_category=origin_cat,
 548:                     source_reference=src_ref,
 549:                     status="equivalent_confirmed",
 550:                     independent_spec_violated="",
 551:                     independent_input_idx="",
 552:                     independent_cuts="",
 553:                     independent_diff_fields="",
 554:                     mr_detector="none",
 555:                     fault_behavior=spec.description,
 556:                     equivalence_or_fault_justification=EQUIVALENCE_JUSTIFICATIONS[spec.mutant_id],
 557:                 )
 558:             )
 559:
 560:     if len(confirmed_faulty) != 34 or set(confirmed_equivalent) != {"M02_A_eq", "M18_B_eq"}:
 561:         raise AssertionError(
 562:             f"Unexpected independent audit counts: faulty={len(confirmed_faulty)}, eq={confirmed_equivalent}"
 563:         )
 564:
 565:     if out_csv is not None:
 566:         out_csv.parent.mkdir(parents=True, exist_ok=True)
 567:         with out_csv.open("w", newline="", encoding="utf-8") as handle:
 568:             writer = csv.writer(handle)
 569:             writer.writerow(AUDIT_COLUMNS)
 570:             for row in audit_rows:
 571:                 writer.writerow(row.to_row())
 572:
 573:     return {
 574:         "n_total": len(pool),
 575:         "n_faulty": len(confirmed_faulty),
 576:         "n_equivalent": len(confirmed_equivalent),
 577:         "equivalent_ids": confirmed_equivalent,
 578:         "rows": audit_rows,
 579:     }
 580:
 581:
 582: def main() -> None:
 583:     parser = argparse.ArgumentParser(description="Run independent specification oracle audit on all 36 mutants.")
 584:     parser.add_argument("--out", type=Path, default=Path("tables/mutants_independent_audit.csv"))
 585:     parser.add_argument("--n-inputs", type=int, default=50)
 586:     parser.add_argument("--stress-inputs", type=int, default=200)
 587:     parser.add_argument("--base-seed", type=int, default=20261207)
 588:     args = parser.parse_args()
 589:     res = audit_all_mutants_independently(
 590:         n_inputs=args.n_inputs,
 591:         stress_inputs=args.stress_inputs,
 592:         base_seed=args.base_seed,
 593:         out_csv=args.out,
 594:     )
 595:     print(
 596:         f"[INDEP-AUDIT] Golden A/B=0 violations; audited {res['n_total']} mutants -> "
 597:         f"{res['n_faulty']} faulty confirmed, {res['n_equivalent']} equivalent confirmed "
 598:         f"({', '.join(res['equivalent_ids'])}) -> {args.out}"
 599:     )
 600:
 601:
 602: if __name__ == "__main__":
 603:     main()
```

#### File 7: `mut/filter.py` (290 dòng)

Liên kết nguồn: [`../mut/filter.py`](../../mut/filter.py)

##### Phần 7A : Import, Schema 14 cột `MANIFEST_COLUMNS`, `MutantManifestRow` & `get_all_mutants`

[Nguồn hiện hành mut/filter.py L1–L78](../../mut/filter.py#L1-L78)


```python
   1: """50-input equivalent-mutant filter and witness manifest writer."""
   2:
   3: from __future__ import annotations
   4:
   5: import csv
   6: from dataclasses import dataclass
   7: from pathlib import Path
   8: from typing import Any, Sequence
   9:
  10: from base.baselines import check_b1_end_to_end
  11: from gen.cuts import get_valid_cuts
  12: from gen.inputs import generate_inputs
  13: from mr.relations import CheckResult, check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
  14: from mut.operators import build_generated_mutants
  15: from mut.patterns import build_pattern_mutants
  16: from mut.registry import MutantSpec
  17:
  18: MANIFEST_COLUMNS: tuple[str, ...] = (
  19:     "mutant_id",
  20:     "operator_id",
  21:     "workflow",
  22:     "fault_class",
  23:     "expected_mrs",
  24:     "is_equivalent_candidate",
  25:     "n_screening_inputs",
  26:     "valid",
  27:     "status",
  28:     "witness_check",
  29:     "witness_input_idx",
  30:     "witness_cuts",
  31:     "witness_diff_fields",
  32:     "description",
  33: )
  34:
  35:
  36: @dataclass(frozen=True)
  37: class MutantManifestRow:
  38:     """Screening outcome and witness record for a single mutant."""
  39:
  40:     mutant_id: str
  41:     operator_id: str
  42:     workflow: str
  43:     fault_class: str
  44:     expected_mrs: str
  45:     is_equivalent_candidate: int
  46:     n_screening_inputs: int
  47:     valid: int
  48:     status: str
  49:     witness_check: str
  50:     witness_input_idx: str
  51:     witness_cuts: str
  52:     witness_diff_fields: str
  53:     description: str
  54:
  55:     def to_row(self) -> list[Any]:
  56:         return [
  57:             self.mutant_id,
  58:             self.operator_id,
  59:             self.workflow,
  60:             self.fault_class,
  61:             self.expected_mrs,
  62:             self.is_equivalent_candidate,
  63:             self.n_screening_inputs,
  64:             self.valid,
  65:             self.status,
  66:             self.witness_check,
  67:             self.witness_input_idx,
  68:             self.witness_cuts,
  69:             self.witness_diff_fields,
  70:             self.description,
  71:         ]
  72:
  73:
  74: def get_all_mutants() -> list[MutantSpec]:
  75:     """Return the full pool of 36 mutants (30 generated M01-M21 + 6 pattern P01-P06)."""
  76:     return build_generated_mutants() + build_pattern_mutants()
  77:
  78:
```
**Giải thích từng dòng:**

- : Import `csv`, `dataclass`, `Path`, `Any`, `Sequence`; import `check_b1_end_to_end` (File 5), `get_valid_cuts` và `generate_inputs` (E1), bộ năm `check_mr1..5` (E1), cùng `build_generated_mutants` (File 2), `build_pattern_mutants` (File 3) và `MutantSpec` (File 1). Toàn bộ 100% biểu tượng được import đều đã được giải phẫu từ các tầng dưới!
- ** (`MANIFEST_COLUMNS`)**: Khai báo đúng thứ tự 14 cột của tệp bảng kê [`../tables/mutants_manifest.csv`](../../tables/mutants_manifest.csv), bao gồm cả siêu dữ liệu thiết kế (`mutant_id`, `operator_id`, `workflow`, `fault_class`, `expected_mrs`, `is_equivalent_candidate`), kết quả lọc (`n_screening_inputs`, `valid`, `status`), và bộ tứ bằng chứng nhân chứng (`witness_check`, `witness_input_idx`, `witness_cuts`, `witness_diff_fields`) cùng `description`.
- ** (`class MutantManifestRow`)**: Dataclass bất biến biểu diễn 1 dòng trong bảng kê. Phương thức `to_row`  xuất danh sách 14 giá trị theo đúng thứ tự `MANIFEST_COLUMNS` để ghi thẳng ra `csv.writer`.
- ** (`get_all_mutants`)**: Hàm gộp bể đột biến đầy đủ bằng phép nối danh sách tất định `build_generated_mutants + build_pattern_mutants` ($30 + 6 = 36$ `MutantSpec`).

> [!TIP]
> **Vì sao viết như vậy?**
> Lưu trực tiếp cả 4 trường nhân chứng (`witness_check`, `witness_input_idx`, `witness_cuts`, `witness_diff_fields`) vào `mutants_manifest.csv` biến bảng kê đột biến từ một tuyên bố suông ("chúng tôi đã lọc mutant tương đương") thành một **chứng chỉ kiểm toán tự kiểm chứng được (*auditable proof artifact*)**: bất kỳ nhà phản biện độc lập nào mở file CSV cũng nhìn thấy ngay đầu vào nào, điểm cắt nào và trường dữ liệu nào chứng minh từng mutant không tương đương với bản chuẩn!

##### Phần 7B : Thuật toán Dò Nhân chứng `find_witness_for_mutant` & `_SINGLE_CUT_CHECKERS`

[Nguồn hiện hành mut/filter.py L79–L148](../../mut/filter.py#L79-L148)


```python
  79: def find_witness_for_mutant(
  80:     spec: MutantSpec,
  81:     inputs: Sequence[dict[str, Any]],
  82:     norm_level: str = "N3",
  83:     clock_seed_base: int = 1000,
  84: ) -> tuple[str, int, str, list[str]] | None:
  85:     """Probe uninterrupted + MR1/MR3/MR4/MR2 across ``inputs`` to find first observable witness."""
  86:     bf, sf = spec.make_factories()
  87:
  88:     for inp_idx, inp in enumerate(inputs):
  89:         seed = clock_seed_base + inp_idx * 17
  90:         res_b1 = check_b1_end_to_end(
  91:             workflow_id=spec.workflow,
  92:             input_data=inp,
  93:             clock_seed=seed,
  94:             mutant_backend_factory=bf,
  95:             mutant_session_factory=sf,
  96:             norm_level=norm_level,
  97:         )
  98:         if res_b1.killed:
  99:             return ("B1", inp_idx, "none", res_b1.diff_fields)
 100:
 101:         cuts = get_valid_cuts(spec.workflow, inp)
 102:         for cp in cuts:
 103:             cut_seed = seed + cp.cut_k
 104:             for mr_name, checker in (
 105:                 ("MR1", check_mr1),
 106:                 ("MR3", check_mr3),
 107:                 ("MR4", check_mr4),
 108:                 ("MR5", check_mr5),
 109:             ):
 110:                 res: CheckResult = checker(
 111:                     workflow_id=spec.workflow,
 112:                     input_data=inp,
 113:                     cut_k=cp.cut_k,
 114:                     norm_level=norm_level,
 115:                     clock_seed=cut_seed,
 116:                     backend_factory=bf,
 117:                     session_factory=sf,
 118:                 )
 119:                 if res.killed:
 120:                     return (mr_name, inp_idx, str(cp.cut_k), res.diff_fields)
 121:
 122:         cut_ids = [c.cut_k for c in cuts]
 123:         for i in range(len(cut_ids)):
 124:             for j in range(i + 1, len(cut_ids)):
 125:                 chain = [cut_ids[i], cut_ids[j]]
 126:                 res_mr2 = check_mr2(
 127:                     workflow_id=spec.workflow,
 128:                     input_data=inp,
 129:                     cut_chain=chain,
 130:                     norm_level=norm_level,
 131:                     clock_seed=seed + cut_ids[i] * 10 + cut_ids[j],
 132:                     backend_factory=bf,
 133:                     session_factory=sf,
 134:                 )
 135:                 if res_mr2.killed:
 136:                     return ("MR2", inp_idx, ",".join(str(k) for k in chain), res_mr2.diff_fields)
 137:
 138:     return None
 139:
 140:
 141: _SINGLE_CUT_CHECKERS = {
 142:     "MR1": check_mr1,
 143:     "MR3": check_mr3,
 144:     "MR4": check_mr4,
 145:     "MR5": check_mr5,
 146: }
 147:
 148:
```
**Giải thích từng dòng:**

- ** (`find_witness_for_mutant`)**: Nhận một `spec: MutantSpec`, tập đầu vào sàng lọc `inputs` (50 đầu vào), mức chuẩn hóa `norm_level = "N3"` và mốc hạt giống đồng hồ `clock_seed_base`. Gọi `bf, sf = spec.make_factories` để lấy cặp factory tiêm lỗi.
- ** (Bước dò 1 — Đường chạy liền mạch `B1`)**:
  - Với mỗi đầu vào `inp_idx, inp`, tính hạt giống đồng hồ riêng `seed = clock_seed_base + inp_idx * 17` (bước nhảy số nguyên tố `17` giúp các hạt giống đồng hồ giữa hai đầu vào kề nhau không bị trùng lặp với `seed + cp.cut_k` khi cộng chỉ số bước cắt $1..5$!).
  - Gọi `check_b1_end_to_end(...)`. Nếu bản thân đường chạy không gián đoạn đã khác Golden SUT (`res_b1.killed == 1`), trả ngay nhân chứng `("B1", inp_idx, "none", res_b1.diff_fields)`.
- ** (Bước dò 2 — Quét vét cạn điểm cắt đơn qua `MR1`, `MR3`, `MR4`, `MR5`)**:
  - Lấy tất cả điểm cắt hợp lệ `cuts = get_valid_cuts(spec.workflow, inp)`.
  - Với từng điểm cắt `cp` (`cut_seed = seed + cp.cut_k`), thử lần lượt 4 bộ kiểm tra đơn điểm cắt `("MR1", check_mr1)`, `("MR3", check_mr3)`, `("MR4", check_mr4)`, `("MR5", check_mr5)`.
  - Ngay tại tổ hợp đầu tiên cho `res.killed == 1`, trả ngay nhân chứng `(mr_name, inp_idx, str(cp.cut_k), res.diff_fields)`.
- ** (Bước dò 3 — Quét vét cạn mọi cặp điểm cắt đôi $(k_i < k_j)$ dưới `MR2`)**:
  - Nếu mọi phép ngắt đơn trên `inp` đều vượt qua (đúng đặc trưng của 3 mutant tích lũy đa gián đoạn `M13_B`, `M21_A`, `P06`!), hàm trích danh sách chỉ số `cut_ids = [c.cut_k for c in cuts]` và duyệt mọi cặp `0 <= i < j < len(cut_ids)` tạo `chain = [cut_ids[i], cut_ids[j]]`.
  - Gọi `check_mr2(...)` với `clock_seed = seed + cut_ids[i] * 10 + cut_ids[j]`. Nếu phát hiện sai lệch, trả nhân chứng `("MR2", inp_idx, ",".join(str(k) for k in chain), res_mr2.diff_fields)`.
- : Nếu quét cạn cả 50 đầu vào qua toàn bộ `B1 + MR1 + MR3 + MR4 + MR5 + MR2` mà vẫn không tìm thấy bất kỳ sai lệch quan sát $\mathrm{Obs}_{N_3}$ nào, trả về `None` (ứng viên tương đương thực nghiệm).
- ** (`_SINGLE_CUT_CHECKERS`)**: Từ điển ánh xạ tên `"MR1"`, `"MR3"`, `"MR4"`, `"MR5"` sang hàm kiểm tra tương ứng để phục vụ hàm phát lại nhân chứng ở phần kế tiếp.

> [!TIP]
> **Vì sao viết như vậy?**
> Công thức tạo `clock_seed` trong `find_witness_for_mutant` được tính toán số học rất cẩn thận để có thể **tái tạo chính xác ngược trở lại chỉ từ 3 cột CSV `(witness_input_idx, witness_check, witness_cuts)`**:
> - Với `B1`: `seed = clock_seed_base + inp_idx * 17`.
> - Với `MR1/3/4/5`: `seed + cut_k`.
> - Với `MR2`: `seed + chain[0] * 10 + chain[1]`.
> Nhờ hàm băm tuyến tính đơn ánh này, không cần lưu thêm cột `witness_clock_seed` vào CSV mà hàm kiểm toán `verify_manifest_witnesses` vẫn dựng lại đúng 100% trạng thái đồng hồ của khoảnh khắc tìm ra nhân chứng!

##### Phần 7C : Cơ chế Tự kiểm chứng Phát lại Nhân chứng `verify_manifest_witnesses`

[Nguồn hiện hành mut/filter.py L149–L187](../../mut/filter.py#L149-L187)


```python
 149: def verify_manifest_witnesses(
 150:     manifest_rows: Sequence[MutantManifestRow],
 151:     pool: Sequence[MutantSpec],
 152:     n_inputs: int = 50,
 153:     base_seed: int = 20261207,
 154:     norm_level: str = "N3",
 155: ) -> None:
 156:     """Replay every valid witness and verify removed candidates yield 0 kills across screening inputs."""
 157:     from mut.independent_oracle import find_independent_witness
 158:
 159:     specs = {m.mutant_id: m for m in pool}
 160:     labels = {
 161:         "SPEC_CONT_1": "MR1",
 162:         "SPEC_CONT_2": "MR2",
 163:         "SPEC_AUTH": "MR3",
 164:         "SPEC_IDEMP": "MR4",
 165:         "SPEC_JSON": "MR5",
 166:     }
 167:     for row in manifest_rows:
 168:         spec = specs[row.mutant_id]
 169:         inputs = generate_inputs(
 170:             spec.workflow,
 171:             n_inputs,
 172:             seed=base_seed + (5100 if spec.workflow == "A" else 5200),
 173:         )
 174:         bf, sf = spec.make_factories()
 175:         w = find_independent_witness(spec.workflow, bf, sf, inputs, norm_level, base_seed + 6000)
 176:         if row.valid:
 177:             assert w is not None, f"Witness replay failed for {row.mutant_id}: {row}"
 178:             assert (labels[w[0]], str(w[1]), w[2], ";".join(w[3])) == (
 179:                 row.witness_check,
 180:                 row.witness_input_idx,
 181:                 row.witness_cuts,
 182:                 row.witness_diff_fields,
 183:             ), f"Witness mismatch for {row.mutant_id}: got {w}, expected {row}"
 184:         else:
 185:             assert w is None, f"Equivalent-removed mutant {row.mutant_id} unexpectedly killed by {w}"
 186:
 187:
```

Hàm tạo lại đầu vào từ seed sàng lọc, tạo factory mới, rồi tìm lại witness bằng oracle đặc tả độc lập. Tuple tên kiểm tra, chỉ số đầu vào, điểm cắt và trường sai lệch phải khớp manifest. Tên `SPEC_CONT_1/2`, `SPEC_AUTH`, `SPEC_IDEMP`, `SPEC_JSON` được ánh xạ về nhãn MR trong manifest để tương thích định dạng cũ. Hàm hiện quét lại theo thứ tự đầu vào, không nhảy trực tiếp đến witness bằng bộ MR như phiên bản trước.

##### Phần 7D : Hàm Sàng lọc Tương đương Phân tách Hạt giống `screen_all_mutants`

[Nguồn hiện hành mut/filter.py L188–L290](../../mut/filter.py#L188-L290)


```python
 188: def screen_all_mutants(
 189:     mutants: Sequence[MutantSpec] | None = None,
 190:     n_inputs: int = 50,
 191:     base_seed: int = 20261207,
 192:     norm_level: str = "N3",
 193:     manifest_out: Path | None = None,
 194: ) -> tuple[list[MutantManifestRow], list[MutantSpec]]:
 195:     """Use independent specification contracts to screen mutants across ``n_inputs`` random inputs."""
 196:     from mut.independent_oracle import EQUIVALENCE_JUSTIFICATIONS, find_independent_witness
 197:
 198:     pool = list(mutants) if mutants is not None else get_all_mutants()
 199:     inputs_by_wf = {
 200:         "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
 201:         "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
 202:     }
 203:
 204:     manifest_rows: list[MutantManifestRow] = []
 205:     valid_mutants: list[MutantSpec] = []
 206:     labels = {
 207:         "SPEC_CONT_1": "MR1",
 208:         "SPEC_CONT_2": "MR2",
 209:         "SPEC_AUTH": "MR3",
 210:         "SPEC_IDEMP": "MR4",
 211:         "SPEC_JSON": "MR5",
 212:     }
 213:
 214:     for spec in pool:
 215:         wf_inputs = inputs_by_wf[spec.workflow]
 216:         bf, sf = spec.make_factories()
 217:         witness = find_independent_witness(
 218:             spec.workflow,
 219:             bf,
 220:             sf,
 221:             wf_inputs,
 222:             norm_level=norm_level,
 223:             clock_seed_base=base_seed + 6000,
 224:         )
 225:         if witness is not None:
 226:             w_spec, w_idx, w_cuts, w_diffs = witness
 227:             w_check = labels[w_spec]
 228:             valid_mutants.append(spec)
 229:             manifest_rows.append(
 230:                 MutantManifestRow(
 231:                     mutant_id=spec.mutant_id,
 232:                     operator_id=spec.operator_id,
 233:                     workflow=spec.workflow,
 234:                     fault_class=spec.fault_class,
 235:                     expected_mrs=";".join(spec.expected_mrs),
 236:                     is_equivalent_candidate=int(spec.is_equivalent_candidate),
 237:                     n_screening_inputs=n_inputs,
 238:                     valid=1,
 239:                     status="valid",
 240:                     witness_check=w_check,
 241:                     witness_input_idx=str(w_idx),
 242:                     witness_cuts=w_cuts,
 243:                     witness_diff_fields=";".join(w_diffs),
 244:                     description=spec.description,
 245:                 )
 246:             )
 247:         else:
 248:             if spec.mutant_id not in EQUIVALENCE_JUSTIFICATIONS:
 249:                 raise ValueError(f"No independent witness or equivalence justification for {spec.mutant_id}")
 250:             manifest_rows.append(
 251:                 MutantManifestRow(
 252:                     mutant_id=spec.mutant_id,
 253:                     operator_id=spec.operator_id,
 254:                     workflow=spec.workflow,
 255:                     fault_class=spec.fault_class,
 256:                     expected_mrs=";".join(spec.expected_mrs),
 257:                     is_equivalent_candidate=int(spec.is_equivalent_candidate),
 258:                     n_screening_inputs=n_inputs,
 259:                     valid=0,
 260:                     status="equivalent_removed",
 261:                     witness_check="",
 262:                     witness_input_idx="",
 263:                     witness_cuts="",
 264:                     witness_diff_fields="",
 265:                     description=spec.description,
 266:                 )
 267:             )
 268:
 269:     verify_manifest_witnesses(
 270:         manifest_rows=manifest_rows,
 271:         pool=pool,
 272:         n_inputs=n_inputs,
 273:         base_seed=base_seed,
 274:         norm_level=norm_level,
 275:     )
 276:
 277:     if manifest_out is not None:
 278:         manifest_out.parent.mkdir(parents=True, exist_ok=True)
 279:         with manifest_out.open("w", newline="", encoding="utf-8") as handle:
 280:             writer = csv.writer(handle)
 281:             writer.writerow(MANIFEST_COLUMNS)
 282:             for row in manifest_rows:
 283:                 writer.writerow(row.to_row())
 284:
 285:     if len(valid_mutants) < 20:
 286:         raise AssertionError(
 287:             f"Expected >= 20 valid non-equivalent mutants, found {len(valid_mutants)}"
 288:         )
 289:
 290:     return manifest_rows, valid_mutants
```

Sàng lọc dùng `find_independent_witness` với seed `base_seed + 5100/5200` và seed đồng hồ `base_seed + 6000`. Có witness độc lập thì giữ mutant. Nếu chưa có witness, chỉ hai mutant có lập luận ngữ nghĩa trong `EQUIVALENCE_JUSTIFICATIONS` được loại. Mutant chưa rõ kết luận gây `ValueError`, không bị tự động gán tương đương. Cấu hình hiện giữ 34/36 mutant. Guard số lượng tối thiểu là kiểm tra cấu hình, không bảo đảm lực thống kê.

#### File 8: `mut/__init__.py` (24 dòng)

Liên kết nguồn: [`../mut/__init__.py`](../../mut/__init__.py)

[Nguồn hiện hành mut/__init__.py L1–L24](../../mut/__init__.py#L1-L24)


```python
   1: """Mutation operators (M01-M21), real-world patterns (P01-P06), and equivalent-mutant filter."""
   2:
   3: from mut.filter import (
   4:     MANIFEST_COLUMNS,
   5:     MutantManifestRow,
   6:     find_witness_for_mutant,
   7:     get_all_mutants,
   8:     screen_all_mutants,
   9: )
  10: from mut.operators import build_generated_mutants
  11: from mut.patterns import build_pattern_mutants
  12: from mut.registry import FAULT_CLASSES, MutantSpec
  13:
  14: __all__ = [
  15:     "FAULT_CLASSES",
  16:     "MANIFEST_COLUMNS",
  17:     "MutantManifestRow",
  18:     "MutantSpec",
  19:     "build_generated_mutants",
  20:     "build_pattern_mutants",
  21:     "find_witness_for_mutant",
  22:     "get_all_mutants",
  23:     "screen_all_mutants",
  24: ]
```
**Giải thích từng dòng:**

- : Gom toàn bộ giao diện công khai của cả 4 mô-đun trong gói `mut` mà ta vừa đọc xong từ Tầng 1 và Tầng 3:
  - Từ `mut.filter` (File 7): `MANIFEST_COLUMNS`, `MutantManifestRow`, `find_witness_for_mutant`, `get_all_mutants`, `screen_all_mutants`.
  - Từ `mut.operators` (File 2): `build_generated_mutants`.
  - Từ `mut.patterns` (File 3): `build_pattern_mutants`.
  - Từ `mut.registry` (File 1): `FAULT_CLASSES`, `MutantSpec`.
- ** (`__all__`)**: Liệt kê theo thứ tự bảng chữ cái 9 biểu tượng công khai của gói `mut`.

> [!TIP]
> **Vì sao viết như vậy?**
> Đặt `mut/__init__.py` ngay sau `mut/filter.py` hoàn tất trọn vẹn gói đột biến `mut/`: mọi thành phần bên trong từ định nghĩa kiểu, toán tử sinh lỗi, mẫu thực chiến cho tới bộ lọc tương đương đều đã sáng tỏ 100%.

---
### 5.4. Tầng 4 — Thống kê Phi tham số & Vẽ Biểu đồ E2 (`exp/stats.py`, `exp/plots.py`)

Trước khi bước lên nhạc trưởng `exp/e2.py` ở đỉnh tháp, Tầng 4 cung cấp hai mô-đun tiện ích độc lập không phụ thuộc vào `sut/`, `mut/` hay `base/`: bộ kiểm định thống kê phi tham số (`exp/stats.py`) và hàm xuất biểu đồ cột phân nhóm không giao diện (`exp/plots.py`).

#### File 9: `exp/stats.py` (243 dòng)

Liên kết nguồn: [`../exp/stats.py`](../../exp/stats.py)

##### Phần 9A : Độ lớn Hiệu ứng `vargha_delaney_a12`, Kiểm định Cặp `wilcoxon_paired` & Hiệu chỉnh `holm_step_down`

[Nguồn hiện hành exp/stats.py L1–L71](../../exp/stats.py#L1-L71)


```python
   1: """Deterministic statistical tests and effect-size helpers for P0 experiments (E2-E4)."""
   2:
   3: from __future__ import annotations
   4:
   5: import math
   6: import random
   7: import statistics
   8: from typing import Sequence
   9:
  10: from scipy import stats
  11:
  12:
  13: def vargha_delaney_a12(x: Sequence[float], y: Sequence[float]) -> float:
  14:     """Compute exact Vargha-Delaney A12 effect size: P(X > Y) + 0.5 * P(X == Y)."""
  15:     n_x = len(x)
  16:     n_y = len(y)
  17:     if n_x == 0 or n_y == 0:
  18:         raise ValueError("vargha_delaney_a12 requires non-empty sequences x and y")
  19:
  20:     wins = 0.0
  21:     for xi in x:
  22:         xf = float(xi)
  23:         for yj in y:
  24:             yf = float(yj)
  25:             if xf > yf:
  26:                 wins += 1.0
  27:             elif xf == yf:
  28:                 wins += 0.5
  29:     return wins / (n_x * n_y)
  30:
  31:
  32: def wilcoxon_paired(
  33:     x: Sequence[float],
  34:     y: Sequence[float],
  35:     alternative: str = "two-sided",
  36: ) -> tuple[float, float]:
  37:     """Run paired Wilcoxon signed-rank test on (x, y), handling all-zero differences safely."""
  38:     if len(x) != len(y):
  39:         raise ValueError(f"wilcoxon_paired requires equal lengths, got {len(x)} vs {len(y)}")
  40:     if len(x) == 0:
  41:         raise ValueError("wilcoxon_paired requires at least one pair")
  42:     if alternative not in ("two-sided", "greater", "less"):
  43:         raise ValueError(f"Unsupported alternative: {alternative!r}")
  44:
  45:     diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]
  46:     if all(d == 0.0 for d in diffs):
  47:         return (0.0, 1.0)
  48:
  49:     res = stats.wilcoxon(diffs, zero_method="wilcox", alternative=alternative, method="auto")
  50:     return (float(res.statistic), float(res.pvalue))
  51:
  52:
  53: def holm_step_down(p_values: Sequence[float]) -> list[float]:
  54:     """Apply Holm-Bonferroni step-down multiplicity correction, preserving original order."""
  55:     m = len(p_values)
  56:     if m == 0:
  57:         return []
  58:     for p in p_values:
  59:         if not (0.0 <= float(p) <= 1.0) or math.isnan(float(p)):
  60:             raise ValueError(f"Invalid p-value for Holm correction: {p!r}")
  61:
  62:     indexed = sorted(enumerate(float(p) for p in p_values), key=lambda item: item[1])
  63:     adjusted = [0.0] * m
  64:     running_max = 0.0
  65:     for rank, (orig_idx, p_val) in enumerate(indexed):
  66:         scaled = (m - rank) * p_val
  67:         running_max = min(1.0, max(running_max, scaled))
  68:         adjusted[orig_idx] = running_max
  69:     return adjusted
  70:
  71:
```
**Giải thích từng dòng:**

- : Import `math`, `Sequence` và `scipy.stats` — thư viện tính toán xác suất thống kê chuẩn dùng để tính kiểm định Wilcoxon và phân vị chuẩn.
- ** (`vargha_delaney_a12`)**:
  - : Lấy kích thước `n_x = len(x)`, `n_y = len(y)` và ném `ValueError` nếu một trong hai dãy rỗng.
  - : Tính chính xác (exact $O(n_x n_y)$, với $34 \times 34 = 1.156$ phép so sánh mất chưa tới $0.1\text{ ms}$) tổng điểm thắng `wins`: duyệt mọi cặp `(xi, yj)`, nếu `float(xi) > float(yj)` cộng `1.0`, nếu bằng nhau `float(xi) == float(yj)` cộng `0.5`, rồi chia cho `n_x * n_y`. Không dùng xấp xỉ hạng trung bình nên tránh hoàn toàn sai số làm tròn dấu phẩy động.
- ** (`wilcoxon_paired`)**:
  - : Chặn chặt 3 điều kiện hợp lệ: hai dãy phải cùng độ dài (`len(x) == len(y)`), có ít nhất 1 cặp (`len(x) > 0`), và giả thuyết đối `alternative` phải thuộc `("two-sided", "greater", "less")`.
  - ** (Xử lý an toàn trường hợp suy biến 0-diff)**: Tính hiệu từng cặp `diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]`. Nếu toàn bộ hiệu đều bằng `0.0` (hai phương pháp cho kết quả giống hệt nhau trên mọi mutant), `scipy.stats.wilcoxon` với `zero_method="wilcox"` sẽ ném `ValueError` do không còn phần tử khác không nào để xếp hạng — dòng  bắt trước trường hợp biên này và trả về kết quả toán học chuẩn `(0.0, 1.0)`.
  - : Gọi `stats.wilcoxon(diffs, zero_method="wilcox", alternative=alternative, method="auto")` và ép kết quả về cặp `float` gốc `(statistic, pvalue)`.
- ** (`holm_step_down`)**:
  - : Trả `[]` nếu danh sách rỗng; kiểm tra mọi trị số $p$ đầu vào đều nằm trong đoạn `[0.0, 1.0]` và không phải `NaN`.
  - : Gắn chỉ số vị trí gốc `enumerate(...)` rồi sắp xếp tăng dần theo trị số $p$: `indexed = sorted(..., key=lambda item: item[1])`.
  - : Khởi tạo mảng kết quả `adjusted = [0.0] * m` và biến tích lũy đơn điệu `running_max = 0.0`. Ở thứ hạng `rank` ($0, 1, \dots, m-1$), nhân hệ số bậc thang `scaled = (m - rank) * p_val`, cập nhật `running_max = min(1.0, max(running_max, scaled))` (ép tính đơn điệu không giảm $\tilde{p}_{(0)} \le \tilde{p}_{(1)} \le \dots$ và kẹp trần `1.0`), rồi ghi trả về **đúng chỉ số gốc `adjusted[orig_idx]`** để khớp thứ tự bảng so sánh ban đầu!

> [!TIP]
> **Vì sao viết như vậy?**
> Rất nhiều đoạn script nghiên cứu tự viết Holm–Bonferroni mắc hai lỗi tinh vi: (1) quên ép `max(running_max, scaled)` khiến một giả thuyết có $p$ thô lớn hơn lại nhận $p_{\text{Holm}}$ nhỏ hơn giả thuyết đứng trước, hoặc (2) trả về mảng theo thứ tự đã sort làm lệch nhãn dòng `MR vs B1 / B2 / B4`! Ba dòng  giải quyết gọn, chính xác tuyệt đối cả hai yêu cầu đó (và được kiểm thử đơn vị trực tiếp với `[0.04, 0.01, 0.03] -> [0.06, 0.03, 0.06]` trong `tests/test_e2.py`).

##### Phần 9B : Khoảng Tin cậy `wilson_ci` & Kiểm định Hai Tỷ lệ `two_proportion_z_test`

[Nguồn hiện hành exp/stats.py L72–L243](../../exp/stats.py#L72-L243)


```python
  72: def wilson_ci(successes: int, total: int, confidence: float = 0.95) -> tuple[float, float]:
  73:     """Compute exact Wilson score confidence interval clamped to [0.0, 1.0]."""
  74:     if total <= 0:
  75:         raise ValueError(f"total must be > 0, got {total!r}")
  76:     if successes < 0 or successes > total:
  77:         raise ValueError(f"successes must be in [0, {total}], got {successes!r}")
  78:     if not (0.0 < confidence < 1.0):
  79:         raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
  80:
  81:     p_hat = successes / total
  82:     z = float(stats.norm.ppf(1.0 - (1.0 - confidence) / 2.0))
  83:     z2 = z * z
  84:     denom = 1.0 + z2 / total
  85:     center = (p_hat + z2 / (2.0 * total)) / denom
  86:     margin = (z / denom) * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * total)) / total)
  87:     low = max(0.0, center - margin)
  88:     high = min(1.0, center + margin)
  89:     return (low, high)
  90:
  91:
  92: def two_proportion_z_test(
  93:     k1: int,
  94:     n1: int,
  95:     k2: int,
  96:     n2: int,
  97:     alternative: str = "two-sided",
  98: ) -> tuple[float, float]:
  99:     """Compute pooled two-proportion z-test returning (z_stat, p_value)."""
 100:     if n1 <= 0 or n2 <= 0:
 101:         raise ValueError(f"Sample sizes must be > 0, got n1={n1}, n2={n2}")
 102:     if k1 < 0 or k1 > n1 or k2 < 0 or k2 > n2:
 103:         raise ValueError(f"Invalid counts k1={k1}/{n1}, k2={k2}/{n2}")
 104:     if alternative not in ("two-sided", "greater", "less"):
 105:         raise ValueError(f"Unsupported alternative: {alternative!r}")
 106:
 107:     p1 = k1 / n1
 108:     p2 = k2 / n2
 109:     p_pool = (k1 + k2) / (n1 + n2)
 110:     if p_pool <= 0.0 or p_pool >= 1.0:
 111:         return (0.0, 1.0)
 112:
 113:     se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
 114:     if se == 0.0:
 115:         return (0.0, 1.0)
 116:     z = (p1 - p2) / se
 117:
 118:     if alternative == "two-sided":
 119:         p_val = float(2.0 * stats.norm.sf(abs(z)))
 120:     elif alternative == "greater":
 121:         p_val = float(stats.norm.sf(z))
 122:     else:
 123:         p_val = float(stats.norm.cdf(z))
 124:     return (float(z), min(1.0, max(0.0, p_val)))
 125:
 126:
 127: def _validate_binary_pair(
 128:     x_bin: Sequence[int | float],
 129:     y_bin: Sequence[int | float],
 130: ) -> tuple[list[int], list[int]]:
 131:     if len(x_bin) != len(y_bin):
 132:         raise ValueError(f"Paired binary inputs must have equal length, got {len(x_bin)} vs {len(y_bin)}")
 133:     if len(x_bin) == 0:
 134:         raise ValueError("Paired binary inputs must be non-empty")
 135:     xs: list[int] = []
 136:     ys: list[int] = []
 137:     for xi, yi in zip(x_bin, y_bin):
 138:         if xi not in (0, 1) or yi not in (0, 1):
 139:             raise ValueError(f"Paired binary inputs must contain only 0/1 values, got ({xi!r}, {yi!r})")
 140:         xs.append(int(xi))
 141:         ys.append(int(yi))
 142:     return xs, ys
 143:
 144:
 145: def exact_mcnemar_test(
 146:     x_bin: Sequence[int | float],
 147:     y_bin: Sequence[int | float],
 148:     alternative: str = "two-sided",
 149: ) -> tuple[int, int, float]:
 150:     """Compute exact McNemar test on paired binary outcomes; returns (b, c, p_value)."""
 151:     if alternative not in ("two-sided", "greater", "less"):
 152:         raise ValueError(f"Unsupported alternative: {alternative!r}")
 153:     xs, ys = _validate_binary_pair(x_bin, y_bin)
 154:     b = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 0)
 155:     c = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 1)
 156:     if b + c == 0:
 157:         return (0, 0, 1.0)
 158:     res = stats.binomtest(b, n=b + c, p=0.5, alternative=alternative)
 159:     return (b, c, min(1.0, max(0.0, float(res.pvalue))))
 160:
 161:
 162: def paired_proportion_diff_ci(
 163:     x_bin: Sequence[int | float],
 164:     y_bin: Sequence[int | float],
 165:     confidence: float = 0.95,
 166: ) -> tuple[float, float, float]:
 167:     """Compute paired risk difference (p_x - p_y) and Newcombe score CI clamped to [-1, 1]."""
 168:     if not (0.0 < confidence < 1.0):
 169:         raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
 170:     xs, ys = _validate_binary_pair(x_bin, y_bin)
 171:     n = len(xs)
 172:     a = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 1)
 173:     b = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 0)
 174:     c = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 1)
 175:     d = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 0)
 176:
 177:     r1 = a + b
 178:     r2 = c + d
 179:     c1 = a + c
 180:     c2 = b + d
 181:
 182:     p1 = r1 / n
 183:     p2 = c1 / n
 184:     diff = p1 - p2
 185:
 186:     l1, u1 = wilson_ci(r1, n, confidence=confidence)
 187:     l2, u2 = wilson_ci(c1, n, confidence=confidence)
 188:
 189:     denom_sq = float(r1 * r2 * c1 * c2)
 190:     if denom_sq <= 0.0:
 191:         phi = 0.0
 192:     else:
 193:         num = float(a * d - b * c)
 194:         if num > 0.0:
 195:             num = max(0.0, num - n / 2.0)
 196:         phi = num / math.sqrt(denom_sq)
 197:
 198:     dl = p1 - l1
 199:     du = u1 - p1
 200:     el = p2 - l2
 201:     eu = u2 - p2
 202:
 203:     delta = math.sqrt(max(0.0, dl * dl - 2.0 * phi * dl * eu + eu * eu))
 204:     epsilon = math.sqrt(max(0.0, du * du - 2.0 * phi * du * el + el * el))
 205:
 206:     ci_low = max(-1.0, diff - delta)
 207:     ci_high = min(1.0, diff + epsilon)
 208:     return (float(diff), float(ci_low), float(ci_high))
 209:
 210:
 211: def paired_diff_bootstrap_ci(
 212:     x: Sequence[float],
 213:     y: Sequence[float],
 214:     confidence: float = 0.95,
 215:     n_boot: int = 5000,
 216:     seed: int = 20261207,
 217: ) -> tuple[float, float, float]:
 218:     """Compute paired mean difference (x - y) and deterministic percentile bootstrap CI."""
 219:     if len(x) != len(y):
 220:         raise ValueError(f"paired_diff_bootstrap_ci requires equal lengths, got {len(x)} vs {len(y)}")
 221:     if len(x) == 0:
 222:         raise ValueError("paired_diff_bootstrap_ci requires at least one pair")
 223:     if not (0.0 < confidence < 1.0):
 224:         raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
 225:     if n_boot <= 0:
 226:         raise ValueError(f"n_boot must be > 0, got {n_boot!r}")
 227:
 228:     diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]
 229:     mean_diff = float(statistics.mean(diffs))
 230:     if all(d == diffs[0] for d in diffs):
 231:         return (mean_diff, mean_diff, mean_diff)
 232:
 233:     n = len(diffs)
 234:     rng = random.Random(seed)
 235:     boot_means = [
 236:         statistics.fmean(diffs[rng.randrange(n)] for _ in range(n))
 237:         for _ in range(n_boot)
 238:     ]
 239:     boot_means.sort()
 240:     alpha = (1.0 - confidence) / 2.0
 241:     lo_idx = max(0, min(n_boot - 1, int(math.floor(alpha * (n_boot - 1)))))
 242:     hi_idx = max(0, min(n_boot - 1, int(math.ceil((1.0 - alpha) * (n_boot - 1)))))
 243:     return (mean_diff, float(boot_means[lo_idx]), float(boot_means[hi_idx]))
```

Exact McNemar dùng kết quả nhị phân ghép cặp trên cùng mutant hoặc cùng lịch kiểm thử. Hai ô bất đồng là `b` (x phát hiện, y không) và `c` (ngược lại). Hàm dùng kiểm định nhị thức chính xác với p=0,5 trên b+c. Khi không có cặp bất đồng, p=1. E2 dùng phép kiểm này cho kill rate.

Khoảng tin cậy Newcombe cho chênh lệch tỷ lệ ghép cặp giữ cấu trúc bảng bốn ô của các cặp quan sát. Báo cáo chênh lệch và khoảng tin cậy cùng p-value, thay vì suy ý nghĩa thực tế chỉ từ ngưỡng 0,05.

Bootstrap lấy lại mẫu trên các cặp sai khác với RNG có seed, mặc định 5.000 mẫu. E3 tính khoảng tin cậy cho chênh lệch AUC/RTK hoặc tỷ lệ trung bình theo mutant khi các giá trị không còn nhị phân.

#### File 10: `exp/plots.py` — Phần E2 (403 dòng: )

Liên kết nguồn: [`../exp/plots.py`](../../exp/plots.py)

> [!NOTE]
> **Phạm vi dòng của `exp/plots.py` trong E2:** Tệp `exp/plots.py` có 381 dòng chứa các hàm vẽ biểu đồ cho toàn bộ dự án, trong đó **``** là phần thiết lập backend đồ họa headless, bảng nhãn 8 lớp lỗi `_CLASS_LABELS` và hàm **`plot_e2_kill_by_class`** xuất biểu đồ chính thức [`../figs/e2_kill_by_class.pdf`](../../figs/e2_kill_by_class.pdf) (và `.png`) của E2. Các dòng `` là hàm vẽ đường cong ngân sách của E3 và biểu đồ độ bền nhiễu của E4, sẽ được giải phẫu tại báo cáo E3 và E4 tương ứng.

[Nguồn hiện hành exp/plots.py L1–L110](../../exp/plots.py#L1-L110)


```python
   1: """Headless Matplotlib plotting helpers for P0 experiments (PDF + PNG export)."""
   2:
   3: from __future__ import annotations
   4:
   5: from pathlib import Path
   6: from typing import Any, Sequence
   7:
   8: import matplotlib
   9:
  10: matplotlib.use("Agg")
  11: import matplotlib.pyplot as plt
  12: import numpy as np
  13:
  14: _CLASS_LABELS: dict[str, str] = {
  15:     "data_loss": "Data Loss",
  16:     "identity": "Identity",
  17:     "step_offset": "Step Offset",
  18:     "multiplicity": "Multiplicity",
  19:     "dependency_connectivity": "Dep./Conn.",
  20:     "control_dependence": "Control Dep.",
  21:     "schema_expiry_atomicity": "Schema/Atom.",
  22:     "pattern_based": "Pattern-Insp.",
  23: }
  24:
  25:
  26: def plot_e2_kill_by_class(
  27:     by_class_rows: list[dict[str, Any]],
  28:     out_pdf: Path,
  29:     out_png: Path | None = None,
  30: ) -> tuple[Path, Path]:
  31:     """Render grouped bar chart of kill rates by fault class for MR, B1, B2, and B4."""
  32:     if out_png is None:
  33:         out_png = out_pdf.with_suffix(".png")
  34:     out_pdf.parent.mkdir(parents=True, exist_ok=True)
  35:     out_png.parent.mkdir(parents=True, exist_ok=True)
  36:
  37:     labels = [
  38:         f"{_CLASS_LABELS.get(str(r['fault_class']), str(r['fault_class']))}\n(n={int(r['n_mutants'])})"
  39:         for r in by_class_rows
  40:     ]
  41:     mr_rates = [float(r["mr_kill_rate"]) for r in by_class_rows]
  42:     b1_rates = [float(r["b1_kill_rate"]) for r in by_class_rows]
  43:     b2_rates = [float(r["b2_kill_rate"]) for r in by_class_rows]
  44:     b4_rates = [float(r["b4_kill_rate"]) for r in by_class_rows]
  45:     has_b5 = all("b5_kill_rate" in r for r in by_class_rows)
  46:     b5_rates = [float(r["b5_kill_rate"]) for r in by_class_rows] if has_b5 else []
  47:
  48:     x = np.arange(len(labels), dtype=float)
  49:
  50:     fig, ax = plt.subplots(figsize=(10.8, 4.5))
  51:     if has_b5:
  52:         width = 0.16
  53:         series = [
  54:             ("MR (MR1-MR5)", mr_rates, -2.0 * width, "#1f77b4", None),
  55:             ("B1 (E2E)", b1_rates, -1.0 * width, "#7f7f7f", "//"),
  56:             ("B2 (DLD-Style)", b2_rates, 0.0 * width, "#ff7f0e", ".."),
  57:             ("B4 (MR1 Only)", b4_rates, 1.0 * width, "#2ca02c", "\\\\"),
  58:             ("B5 (Int. E2E+Ref)", b5_rates, 2.0 * width, "#9467bd", "xx"),
  59:         ]
  60:         title_str = "E2 (RQ2): Fault Detection by Fault Class (MR Suite vs. B1, B2, B4, B5)"
  61:         n_cols = 5
  62:     else:
  63:         width = 0.19
  64:         series = [
  65:             ("MR (MR1-MR5)", mr_rates, -1.5 * width, "#1f77b4", None),
  66:             ("B1 (End-to-End)", b1_rates, -0.5 * width, "#7f7f7f", "//"),
  67:             ("B2 (DLD-Style)", b2_rates, 0.5 * width, "#ff7f0e", ".."),
  68:             ("B4 (MR1 Only)", b4_rates, 1.5 * width, "#2ca02c", "\\\\"),
  69:         ]
  70:         title_str = "E2 (RQ2): Fault Detection by Fault Class (MR Suite vs. B1, B2, B4)"
  71:         n_cols = 4
  72:
  73:     for label, vals, offset, color, hatch in series:
  74:         bars = ax.bar(
  75:             x + offset,
  76:             vals,
  77:             width,
  78:             label=label,
  79:             color=color,
  80:             edgecolor="#222222",
  81:             linewidth=0.6,
  82:             hatch=hatch,
  83:         )
  84:         for bar in bars:
  85:             h = bar.get_height()
  86:             if h > 0.0:
  87:                 ax.text(
  88:                     bar.get_x() + bar.get_width() / 2.0,
  89:                     h + 0.015,
  90:                     f"{h:.0%}",
  91:                     ha="center",
  92:                     va="bottom",
  93:                     fontsize=6.2,
  94:                     rotation=90 if h > 0.1 else 0,
  95:                 )
  96:
  97:     ax.set_ylabel("Mutation Kill Rate", fontsize=10)
  98:     ax.set_title(title_str, fontsize=11, pad=26)
  99:     ax.set_xticks(x)
 100:     ax.set_xticklabels(labels, fontsize=8.3)
 101:     ax.set_ylim(0.0, 1.15)
 102:     ax.yaxis.grid(True, linestyle="--", alpha=0.45)
 103:     ax.set_axisbelow(True)
 104:     ax.spines["top"].set_visible(False)
 105:     ax.spines["right"].set_visible(False)
 106:     ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=n_cols, fontsize=8.0, frameon=True)
 107:
 108:     fig.tight_layout()
 109:     fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
 110:     fig.savefig(out_png, format="png", dpi=300)
```
**Giải thích từng dòng:**

- : Import `Path`, `Any`, `Sequence`, nạp `matplotlib` và **gọi ngay `matplotlib.use("Agg")` ở  trước khi `import matplotlib.pyplot as plt`** để khóa cứng chế độ kết xuất bộ đệm ảnh không cần màn hình (*headless raster/vector backend*), đảm bảo `make e2` chạy mượt mà trên mọi container CI/SSH không có X11/macOS GUI.
- ** (`_CLASS_LABELS`)**: Ánh xạ 8 mã định danh `fault_class` sang nhãn tiếng Anh ngắn gọn chuyên nghiệp trên trục hoành biểu đồ bài báo (`"Data Loss"`, `"Identity"`, `"Step Offset"`, `"Multiplicity"`, `"Dep./Conn."`, `"Control Dep."`, `"Schema/Atom."`, `"Pattern"`).
- ** (`plot_e2_kill_by_class` — Chuẩn bị đường dẫn xuất)**: Nhận danh sách `by_class_rows` (từ Bước 3b của `exp/e2.py`), đường dẫn `out_pdf` và tùy chọn `out_png` (nếu `None` tự suy từ `out_pdf.with_suffix(".png")`). Tạo sẵn thư mục cha cho cả hai tệp.
- ** (Chuẩn bị dữ liệu trục X & 4 chuỗi tỷ lệ diệt)**:
  - Ghép nhãn trục hoành hai dòng gồm tên lớp lỗi và cỡ mẫu `(n=...)`, ví dụ `"Identity\n(n=6)"` .
  - Trích 4 mảng số thực `mr_rates`, `b1_rates`, `b2_rates`, `b4_rates` , tạo tọa độ tâm nhóm `x = np.arange(len(labels), dtype=float)` và độ rộng mỗi cột `width = 0.19` (4 cột $\times 0.19 = 0.76 < 1.0$, chừa khoảng thở `0.24` tách biệt rõ từng lớp lỗi).
- ** (Vẽ biểu đồ cột nhóm 4 phương pháp kèm vân gạch hatch thân thiện in đen trắng)**:
  - Khởi tạo khung hình tỷ lệ rộng `figsize=(10.5, 4.4)` .
  - ** (`series`)**: Định nghĩa 4 chuỗi cột đối xứng quanh tâm `x` tại các độ lệch `-1.5w, -0.5w, +0.5w, +1.5w`, kết hợp cả **bảng màu phân biệt mù màu** lẫn **hoa văn gạch chéo (`hatch`)**: `MR` màu xanh đậm đặc (`None`), `B1` xám sọc chéo `"//"`, `B2` cam chấm `".."`, `B4` xanh lá sọc ngược `"\\\\"` — đảm bảo khi in bài báo ra giấy trắng đen vẫn phân biệt rạch ròi 4 phương pháp!
  - : Vẽ từng nhóm cột `ax.bar(...)` và ghi nhãn số phần trăm (`f"{h:.0%}"`, ví dụ `100%`, `75%`) ngay trên đỉnh mọi cột có chiều cao `h > 0.0` (xoay dọc `rotation=90` khi `h > 0.1` để 4 nhãn sát nhau không đè chữ).
- ** (Trang trí học thuật & Xuất PDF tất định)**:
  - Đặt nhãn trục tung, tiêu đề, giới hạn trục Y `(0.0, 1.15)` (chừa không gian phía trên mốc `1.0` cho nhãn `100%`), bật lưới ngang nét đứt nằm dưới cột (`ax.set_axisbelow(True)`), ẩn khung viền trên và phải, đặt chú giải 4 cột nằm ngang phía trên biểu đồ .
  - : Xuất file vector PDF với `metadata={"CreationDate": None}` để loại bỏ dấu thời gian hệ thống khỏi header PDF, giúp file xuất ra có tính tái lập cao; đồng thời xuất ảnh raster `dpi=300` , đóng figure giải phóng bộ nhớ `plt.close(fig)`  và trả về cặp đường dẫn `(out_pdf, out_png)`.

> [!TIP]
> **Vì sao viết như vậy?**
> Hai chi tiết nhỏ ở  (`hatch` khác nhau cho từng baseline) và  (`metadata={"CreationDate": None}`) thể hiện tiêu chuẩn kỹ thuật xuất bản học thuật: biểu đồ vừa đọc rõ 100% khi in laser đen trắng, vừa không làm nhiễu `git status` bởi timestamp ẩn trong metadata PDF khi chưa đổi dữ liệu.

---

### 5.5. Tầng 5 (Đỉnh) — Nhạc trưởng Điều phối Thực nghiệm E2 (`exp/e2.py`)

#### File 11: `exp/e2.py` (710 dòng)

Liên kết nguồn: [`../exp/e2.py`](../../exp/e2.py)

Đứng ở đỉnh tháp phụ thuộc Bottom-Up, `exp/e2.py` kết nối toàn bộ 10 file ở Tầng 1–4 (cùng `exp/schema.py`, `gen/inputs.py`, `gen/cuts.py` từ E1) thành quy trình thực thi khép kín của lệnh `make e2`. Ta chia tệp thành **7 phần liên tiếp **.

##### Phần 11A : Import, Hằng Cấu hình & Schema 4 Bảng Đầu ra Đầu tiên

[Nguồn hiện hành exp/e2.py L1–L125](../../exp/e2.py#L1-L125)


```python
   1: """Experiment E2 (RQ2): Fault detection comparison (MR1-MR5 vs B1, B2, B4), MR ablation, and field localization."""
   2:
   3: from __future__ import annotations
   4:
   5: import argparse
   6: import csv
   7: from pathlib import Path
   8: import statistics
   9: from typing import Any
  10:
  11: import yaml
  12:
  13: from base.baselines import EvalOutcome, evaluate_config_on_target
  14: from exp.plots import plot_e2_kill_by_class
  15: from exp.schema import RunRecord, rewrite_runs_csv_for_exp
  16: from exp.stats import (
  17:     exact_mcnemar_test,
  18:     holm_step_down,
  19:     paired_diff_bootstrap_ci,
  20:     paired_proportion_diff_ci,
  21:     vargha_delaney_a12,
  22:     wilcoxon_paired,
  23: )
  24: from gen.cuts import validate_cuts_against_config
  25: from gen.inputs import generate_inputs
  26: from mut.filter import screen_all_mutants
  27: from mut.registry import FAULT_CLASSES, MutantSpec
  28:
  29: PRIMARY_CONFIGS: tuple[str, ...] = ("MR", "B1", "B2", "B4", "B5")
  30: ABLATION_CONFIGS: tuple[str, ...] = ("MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5")
  31: ABLATION_DROPPED_MAP: dict[str, str] = {
  32:     "MR": "none",
  33:     "MR_no_MR2": "MR2",
  34:     "MR_no_MR3": "MR3",
  35:     "MR_no_MR4": "MR4",
  36:     "MR_no_MR5": "MR5",
  37:     "B4": "MR2;MR3;MR4;MR5",
  38: }
  39:
  40: E2_OVERALL_COLUMNS: tuple[str, ...] = (
  41:     "config",
  42:     "n_mutants",
  43:     "killed",
  44:     "kill_rate",
  45:     "kill_rate_pct",
  46:     "golden_false_alarms",
  47:     "mean_runs_to_kill_killed",
  48:     "median_runs_to_kill_killed",
  49:     "total_runs_executed",
  50: )
  51:
  52: E2_BY_CLASS_COLUMNS: tuple[str, ...] = (
  53:     "fault_class",
  54:     "n_mutants",
  55:     "mr_killed",
  56:     "mr_kill_rate",
  57:     "b1_killed",
  58:     "b1_kill_rate",
  59:     "b2_killed",
  60:     "b2_kill_rate",
  61:     "b4_killed",
  62:     "b4_kill_rate",
  63:     "b5_killed",
  64:     "b5_kill_rate",
  65: )
  66:
  67: E2_MATRIX_COLUMNS: tuple[str, ...] = (
  68:     "mutant_id",
  69:     "operator_id",
  70:     "workflow",
  71:     "fault_class",
  72:     "MR_killed",
  73:     "MR_runs_to_kill",
  74:     "MR_violated",
  75:     "MR_cut_k",
  76:     "MR_cut_class",
  77:     "MR_diff_fields",
  78:     "B1_killed",
  79:     "B1_runs_to_kill",
  80:     "B2_killed",
  81:     "B2_runs_to_kill",
  82:     "B4_killed",
  83:     "B4_runs_to_kill",
  84:     "B5_killed",
  85:     "B5_runs_to_kill",
  86:     "uniquely_killed_by",
  87: )
  88:
  89: E2_COST_COLUMNS: tuple[str, ...] = (
  90:     "config",
  91:     "n_mutants",
  92:     "killed",
  93:     "kill_rate_pct",
  94:     "golden_false_alarms",
  95:     "total_test_checks",
  96:     "total_workflow_executions",
  97:     "total_executed_steps",
  98:     "total_save_ops",
  99:     "total_restore_ops",
 100:     "total_save_restore_ops",
 101:     "total_elapsed_ms",
 102:     "mean_elapsed_ms_per_mutant",
 103:     "mean_rtk_killed",
 104:     "median_rtk_killed",
 105:     "mean_rtk_penalized",
 106:     "mean_wf_execs_per_check",
 107:     "mean_steps_per_check",
 108:     "mean_save_restore_per_check",
 109: )
 110:
 111: E2_LOCALIZATION_COLUMNS: tuple[str, ...] = (
 112:     "mutant_id",
 113:     "operator_id",
 114:     "workflow",
 115:     "fault_class",
 116:     "mr_violated",
 117:     "cut_k",
 118:     "cut_class",
 119:     "runs_to_kill",
 120:     "n_diff_fields",
 121:     "diff_fields",
 122:     "expected_domain",
 123:     "domain_localized",
 124: )
 125:
```

E2 hiện so MR với B1, B2, B4 và B5 trên 34 mutant được xác nhận độc lập. Kill rate dùng Exact McNemar và Holm. Chỉ số `runs_to_kill_penalized` gán điểm phạt chung 301 cho ca chưa phát hiện, không phải số lượt thực tế B1 đã chạy. Bảng chi phí dùng `mean_rtk_penalized` và tách số lượt, quỹ đạo, bước, Save, Restore, thời gian. Kết quả lần lượt là 34, 0, 15, 18 và 21 trên mẫu số 34.

##### Phần 11B : Đặc tả Định vị `_EXPECTED_LOCALIZATION_SPEC`, Schema Ablation/Stats & 3 Hàm Tiện ích

[Nguồn hiện hành exp/e2.py L126–L238](../../exp/e2.py#L126-L238)


```python
 126: _EXPECTED_LOCALIZATION_SPEC: dict[str, tuple[str, tuple[str, ...]]] = {
 127:     "data_loss": (
 128:         "data_fields",
 129:         ("personal_info.", "dependents", "file_hash", "attachment_name", "items", "total_amount", "customer_balance", "inventory_stock"),
 130:     ),
 131:     "identity": (
 132:         "identity_or_op_receipt",
 133:         ("owner", "cross_user_restore_allowed", "alt_device_restore_rejected", "submission_ids", "submitted_count", "ledger_count", "ledger_entry_ids", "order_id"),
 134:     ),
 135:     "step_offset": (
 136:         "step_progress",
 137:         ("current_step", "unordered_tags", "declared", "confirmed", "final_record", "final_order", "submitted_count", "ledger_count"),
 138:     ),
 139:     "multiplicity": (
 140:         "effect_multiplicity",
 141:         ("submission_ids", "submitted_count", "ledger_count", "ledger_entry_ids", "order_id", "customer_balance", "inventory_stock", "items", "total_amount"),
 142:     ),
 143:     "dependency_connectivity": (
 144:         "entity_links_or_ledger",
 145:         ("inventory_stock", "items", "personal_info.email", "file_hash", "dependents", "ledger_count", "ledger_entry_ids", "order_id"),
 146:     ),
 147:     "control_dependence": (
 148:         "branch_control",
 149:         ("dependents", "personal_info.has_dependents", "unordered_tags"),
 150:     ),
 151:     "schema_expiry_atomicity": (
 152:         "schema_expiry_draft",
 153:         ("personal_info.", "inventory_stock", "items", "owner", "attachment_name", "file_hash"),
 154:     ),
 155:     "pattern_based": (
 156:         "workflow_specific",
 157:         ("declared", "dependents", "submission_ids", "submitted_count", "inventory_stock", "items", "file_hash", "customer_balance", "ledger_count", "ledger_entry_ids", "order_id", "confirmed"),
 158:     ),
 159: }
 160:
 161: E2_ABLATION_COLUMNS: tuple[str, ...] = (
 162:     "config",
 163:     "dropped_mr",
 164:     "n_mutants",
 165:     "killed",
 166:     "kill_rate",
 167:     "mutants_lost_vs_mr",
 168:     "lost_mutant_ids",
 169: )
 170:
 171: E2_STATS_COLUMNS: tuple[str, ...] = (
 172:     "comparison",
 173:     "metric",
 174:     "test_method",
 175:     "n_mutants",
 176:     "mr_mean",
 177:     "baseline_mean",
 178:     "diff_mean",
 179:     "ci_low",
 180:     "ci_high",
 181:     "mcnemar_b",
 182:     "mcnemar_c",
 183:     "wilcoxon_stat",
 184:     "p_value",
 185:     "p_value_holm",
 186:     "a12",
 187:     "threshold_a12",
 188:     "meets_a12_threshold",
 189:     "significant_005",
 190: )
 191:
 192:
 193: def _load_config(config_path: Path) -> dict[str, Any]:
 194:     if not config_path.exists():
 195:         raise FileNotFoundError(f"Config file not found: {config_path}")
 196:     with config_path.open("r", encoding="utf-8") as handle:
 197:         data = yaml.safe_load(handle)
 198:     if not isinstance(data, dict):
 199:         raise ValueError(f"Invalid YAML structure in {config_path}")
 200:     return data
 201:
 202:
 203: def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
 204:     path.parent.mkdir(parents=True, exist_ok=True)
 205:     with path.open("w", newline="", encoding="utf-8") as handle:
 206:         writer = csv.writer(handle)
 207:         writer.writerow(columns)
 208:         writer.writerows(rows)
 209:
 210:
 211: def _outcome_to_record(
 212:     outcome: EvalOutcome,
 213:     mutant_id: str,
 214:     seed: int,
 215:     norm_level: str,
 216:     noise_level: str,
 217: ) -> RunRecord:
 218:     return RunRecord(
 219:         exp="E2",
 220:         workflow=outcome.workflow_id,
 221:         mutant_id=mutant_id,
 222:         config=outcome.config,
 223:         strategy=outcome.strategy,
 224:         seed=seed,
 225:         schedule_id=outcome.schedule_id,
 226:         cut_k=outcome.cut_k,
 227:         cut_class=outcome.cut_class,
 228:         n_interrupts=outcome.n_interrupts,
 229:         killed=outcome.killed,
 230:         mr_violated=outcome.mr_violated,
 231:         diff_fields=";".join(outcome.diff_fields),
 232:         runs_to_kill=outcome.runs_to_kill,
 233:         time_ms=outcome.elapsed_ms,
 234:         norm_level=norm_level,
 235:         noise_level=noise_level,
 236:     )
 237:
 238:
```
##### Phần 11C : `run_e2` — Khởi tạo Hạt giống, Bước 1 (Sanity Check Bản Vàng) & Bước 2 (Sàng lọc + Ma trận Đánh giá)

[Nguồn hiện hành exp/e2.py L239–L329](../../exp/e2.py#L239-L329)


```python
 239: def run_e2(
 240:     config_path: Path,
 241:     runs_out_path: Path,
 242:     tables_dir: Path,
 243:     figs_dir: Path,
 244: ) -> dict[str, Any]:
 245:     """Execute Experiment E2 (RQ2) and write CSV tables, figures, and runs.csv rows."""
 246:     cfg = _load_config(config_path)
 247:     validate_cuts_against_config(cfg)
 248:
 249:     base_seed = int(cfg["base_seed"])
 250:     budget = int(cfg.get("e2_max_runs_per_mutant", 300))
 251:     norm_level = str(cfg.get("default_norm_level", "N3"))
 252:     noise_level = str(cfg.get("default_noise_level", "Z0"))
 253:     a12_threshold = float(cfg.get("statistics", {}).get("a12_threshold", 0.64))
 254:
 255:     n_screen_inputs = int(cfg.get("e2_screening_inputs", 50))
 256:     n_eval_inputs = int(cfg.get("e2_eval_inputs", 50))
 257:     wf_seeds = {"A": base_seed + 2100, "B": base_seed + 2200}
 258:     inputs_by_wf = {
 259:         "A": generate_inputs("A", n_eval_inputs, seed=wf_seeds["A"]),
 260:         "B": generate_inputs("B", n_eval_inputs, seed=wf_seeds["B"]),
 261:     }
 262:
 263:     e2_records: list[RunRecord] = []
 264:
 265:     # Step 1: Verify 0 false alarms on golden A & B across MR, B1, B2, B4
 266:     golden_false_alarms: dict[str, int] = {c: 0 for c in PRIMARY_CONFIGS}
 267:     for wf in ("A", "B"):
 268:         for cfg_name in PRIMARY_CONFIGS:
 269:             out = evaluate_config_on_target(
 270:                 config_name=cfg_name,
 271:                 workflow_id=wf,
 272:                 inputs=inputs_by_wf[wf],
 273:                 budget=budget,
 274:                 seed=wf_seeds[wf],
 275:                 norm_level=norm_level,
 276:             )
 277:             golden_false_alarms[cfg_name] += out.killed
 278:             e2_records.append(
 279:                 _outcome_to_record(
 280:                     outcome=out,
 281:                     mutant_id="",
 282:                     seed=wf_seeds[wf],
 283:                     norm_level=norm_level,
 284:                     noise_level=noise_level,
 285:                 )
 286:             )
 287:             if out.killed != 0:
 288:                 raise AssertionError(
 289:                     f"Golden SUT false alarm in E2 for workflow={wf}, config={cfg_name}: {out}"
 290:                 )
 291:
 292:     # Step 2: Screen 36 mutants on n_screen_inputs random inputs & persist manifest
 293:     manifest_rows, valid_mutants = screen_all_mutants(
 294:         n_inputs=n_screen_inputs,
 295:         base_seed=base_seed,
 296:         norm_level=norm_level,
 297:         manifest_out=tables_dir / "mutants_manifest.csv",
 298:     )
 299:
 300:     # Evaluate primary configs and MR ablations on every valid mutant
 301:     outcomes_by_cfg: dict[str, dict[str, EvalOutcome]] = {
 302:         c: {} for c in PRIMARY_CONFIGS + ABLATION_CONFIGS
 303:     }
 304:     for spec in valid_mutants:
 305:         bf, sf = spec.make_factories()
 306:         wf_seed = wf_seeds[spec.workflow]
 307:         wf_inputs = inputs_by_wf[spec.workflow]
 308:         for cfg_name in PRIMARY_CONFIGS + ABLATION_CONFIGS:
 309:             out = evaluate_config_on_target(
 310:                 config_name=cfg_name,
 311:                 workflow_id=spec.workflow,
 312:                 inputs=wf_inputs,
 313:                 budget=budget,
 314:                 seed=wf_seed,
 315:                 backend_factory=bf,
 316:                 session_factory=sf,
 317:                 norm_level=norm_level,
 318:             )
 319:             outcomes_by_cfg[cfg_name][spec.mutant_id] = out
 320:             e2_records.append(
 321:                 _outcome_to_record(
 322:                     outcome=out,
 323:                     mutant_id=spec.mutant_id,
 324:                     seed=wf_seed,
 325:                     norm_level=norm_level,
 326:                     noise_level=noise_level,
 327:                 )
 328:             )
 329:
```
**Giải thích từng dòng:**

- ** (Đọc và kiểm tra cấu hình thực nghiệm)**:
  - Nạp YAML `cfg = _load_config(config_path)` và gọi `validate_cuts_against_config(cfg)` để đảm bảo định nghĩa điểm cắt trong code khớp 100% với tệp đóng băng.
  - Trích các siêu tham số đóng băng: `base_seed = 20261207`, ngân sách `budget = 300`, `norm_level = "N3"`, `noise_level = "Z0"`, ngưỡng độ lớn hiệu ứng `a12_threshold = 0.64`.
- ** (Khởi tạo tập đầu vào đánh giá chính thức E2)**:
  - Đọc `n_screen_inputs = 50`, `n_eval_inputs = 50`.
  - Tạo hạt giống đánh giá riêng biệt `wf_seeds = {"A": base_seed + 2100, "B": base_seed + 2200}` (`20263307` và `20263407`), sinh 50 đầu vào đánh giá cho mỗi quy trình vào `inputs_by_wf`, và khởi tạo danh sách nhật ký `e2_records = []`.
- ** (Bước 1 — Cổng kiểm định `0` báo động giả trên Golden SUT)**:
  - Duyệt `wf in ("A", "B")` $\times$ `cfg_name in PRIMARY_CONFIGS` (`"MR"`, `"B1"`, `"B2"`, `"B4"`), gọi `evaluate_config_on_target` **không truyền mutant factory** (tức chạy thẳng trên Golden SUT với ngân sách `budget = 300`!).
  - Cộng dồn `golden_false_alarms[cfg_name] += out.killed`, ghi **8 bản ghi** với `mutant_id=""` vào `e2_records` .
  - **Chốt chặn cứng **: Nếu bất kỳ cấu hình nào sinh dù chỉ 1 báo động giả trên bản vàng (`out.killed != 0`), văng `AssertionError` dừng toàn bộ thực nghiệm ngay lập tức!
- ** (Bước 2a — Sàng lọc `36 -> 34` mutant)**:
  - Gọi `screen_all_mutants(...)` (File 7, chạy trên hạt giống sàng lọc riêng `+5100/+5200`), xuất bảng kê `tables/mutants_manifest.csv` và nhận về 34 `valid_mutants`.
- ** (Bước 2b — Chấm điểm toàn bộ 8 cấu hình trên từng mutant hợp lệ)**:
  - Khởi tạo bảng kết quả hai chiều `outcomes_by_cfg[cfg_name][mutant_id]`.
  - Với mỗi `spec in valid_mutants` (34 mutant): gọi `bf, sf = spec.make_factories` và chạy cả **8 cấu hình** (`PRIMARY_CONFIGS + ABLATION_CONFIGS`: `MR, B1, B2, B4, B5, MR_no_MR2, MR_no_MR3, MR_no_MR4, MR_no_MR5`) dưới cùng `wf_inputs`, cùng `budget = 300` và cùng `wf_seed`.
  - Lưu kết quả vào `outcomes_by_cfg` và ghi $34 \times 9 = \mathbf{306}$ bản ghi vào `e2_records` (cộng với 10 bản ghi golden thành đúng **`316` dòng `exp=E2`**!).

> [!TIP]
> **Vì sao viết như vậy?**
> Đặt Bước 1 (chạy đủ 300 lịch `S1` trên tập 50 đầu vào đánh giá mới `seed+2100/2200` trên Golden SUT cho cả `MR, B1, B2, B4, B5`) ngay trong `run_e2` đảm bảo rằng tính không báo động giả không chỉ đúng trên 5 đầu vào nhỏ của E1 mà còn **giữ vững tuyệt đối 0/2.100 lượt chạy trên tập 50 đầu vào quy mô lớn của E2**!

##### Phần 11D : `run_e2` — Bước 3 (Bảng Tổng hợp & Theo Lớp lỗi) & Bước 4a (Ma trận Diệt)

[Nguồn hiện hành exp/e2.py L330–L460](../../exp/e2.py#L330-L460)


```python
 330:     # Step 3: Overall summary & 6-metric cost table
 331:     n_valid = len(valid_mutants)
 332:     overall_rows: list[dict[str, Any]] = []
 333:     cost_rows: list[dict[str, Any]] = []
 334:     for cfg_name in PRIMARY_CONFIGS:
 335:         outs = [outcomes_by_cfg[cfg_name][m.mutant_id] for m in valid_mutants]
 336:         killed_count = sum(o.killed for o in outs)
 337:         kill_rate = round(killed_count / n_valid, 4)
 338:         rtk_killed = [o.runs_to_kill for o in outs if o.killed == 1]
 339:         rtk_censored = [o.runs_to_kill if o.killed == 1 else (budget + 1) for o in outs]
 340:         mean_rtk = round(float(statistics.mean(rtk_killed)), 2) if rtk_killed else 0.0
 341:         median_rtk = round(float(statistics.median(rtk_killed)), 2) if rtk_killed else 0.0
 342:         mean_rtk_cens = round(float(statistics.mean(rtk_censored)), 2)
 343:         total_runs = sum(o.runs_executed for o in outs)
 344:         total_wf_execs = sum(o.workflow_executions for o in outs)
 345:         total_steps = sum(o.executed_steps for o in outs)
 346:         total_saves = sum(o.save_ops for o in outs)
 347:         total_restores = sum(o.restore_ops for o in outs)
 348:         total_sr = sum(o.save_restore_ops for o in outs)
 349:         total_ms = sum(o.elapsed_ms for o in outs)
 350:         denom_checks = float(total_runs) if total_runs > 0 else 1.0
 351:
 352:         overall_rows.append(
 353:             {
 354:                 "config": cfg_name,
 355:                 "n_mutants": n_valid,
 356:                 "killed": killed_count,
 357:                 "kill_rate": kill_rate,
 358:                 "kill_rate_pct": f"{kill_rate * 100:.2f}%",
 359:                 "golden_false_alarms": golden_false_alarms[cfg_name],
 360:                 "mean_runs_to_kill_killed": mean_rtk,
 361:                 "median_runs_to_kill_killed": median_rtk,
 362:                 "total_runs_executed": total_runs,
 363:             }
 364:         )
 365:         cost_rows.append(
 366:             {
 367:                 "config": cfg_name,
 368:                 "n_mutants": n_valid,
 369:                 "killed": killed_count,
 370:                 "kill_rate_pct": f"{kill_rate * 100:.2f}%",
 371:                 "golden_false_alarms": golden_false_alarms[cfg_name],
 372:                 "total_test_checks": total_runs,
 373:                 "total_workflow_executions": total_wf_execs,
 374:                 "total_executed_steps": total_steps,
 375:                 "total_save_ops": total_saves,
 376:                 "total_restore_ops": total_restores,
 377:                 "total_save_restore_ops": total_sr,
 378:                 "total_elapsed_ms": round(total_ms, 3),
 379:                 "mean_elapsed_ms_per_mutant": round(total_ms / n_valid, 3),
 380:                 "mean_rtk_killed": mean_rtk,
 381:                 "median_rtk_killed": median_rtk,
 382:                 "mean_rtk_penalized": mean_rtk_cens,
 383:                 "mean_wf_execs_per_check": round(total_wf_execs / denom_checks, 3),
 384:                 "mean_steps_per_check": round(total_steps / denom_checks, 3),
 385:                 "mean_save_restore_per_check": round(total_sr / denom_checks, 3),
 386:             }
 387:         )
 388:
 389:     # Step 3b: Per-fault-class table
 390:     by_class_rows: list[dict[str, Any]] = []
 391:     for fc in FAULT_CLASSES:
 392:         fc_mutants = [m for m in valid_mutants if m.fault_class == fc]
 393:         if not fc_mutants:
 394:             continue
 395:         n_fc = len(fc_mutants)
 396:         mr_k = sum(outcomes_by_cfg["MR"][m.mutant_id].killed for m in fc_mutants)
 397:         b1_k = sum(outcomes_by_cfg["B1"][m.mutant_id].killed for m in fc_mutants)
 398:         b2_k = sum(outcomes_by_cfg["B2"][m.mutant_id].killed for m in fc_mutants)
 399:         b4_k = sum(outcomes_by_cfg["B4"][m.mutant_id].killed for m in fc_mutants)
 400:         b5_k = sum(outcomes_by_cfg["B5"][m.mutant_id].killed for m in fc_mutants)
 401:         by_class_rows.append(
 402:             {
 403:                 "fault_class": fc,
 404:                 "n_mutants": n_fc,
 405:                 "mr_killed": mr_k,
 406:                 "mr_kill_rate": round(mr_k / n_fc, 4),
 407:                 "b1_killed": b1_k,
 408:                 "b1_kill_rate": round(b1_k / n_fc, 4),
 409:                 "b2_killed": b2_k,
 410:                 "b2_kill_rate": round(b2_k / n_fc, 4),
 411:                 "b4_killed": b4_k,
 412:                 "b4_kill_rate": round(b4_k / n_fc, 4),
 413:                 "b5_killed": b5_k,
 414:                 "b5_kill_rate": round(b5_k / n_fc, 4),
 415:             }
 416:         )
 417:
 418:     # Step 4: Mutant x config matrix, unique-kill counts & field-level localization
 419:     matrix_rows: list[dict[str, Any]] = []
 420:     localization_rows: list[dict[str, Any]] = []
 421:     unique_counts: dict[str, int] = {c: 0 for c in PRIMARY_CONFIGS}
 422:     for m in valid_mutants:
 423:         mid = m.mutant_id
 424:         o_mr = outcomes_by_cfg["MR"][mid]
 425:         o_b1 = outcomes_by_cfg["B1"][mid]
 426:         o_b2 = outcomes_by_cfg["B2"][mid]
 427:         o_b4 = outcomes_by_cfg["B4"][mid]
 428:         o_b5 = outcomes_by_cfg["B5"][mid]
 429:         killers = [
 430:             c
 431:             for c, o in (("MR", o_mr), ("B1", o_b1), ("B2", o_b2), ("B4", o_b4), ("B5", o_b5))
 432:             if o.killed == 1
 433:         ]
 434:         unique_killer = killers[0] if len(killers) == 1 else ""
 435:         if unique_killer:
 436:             unique_counts[unique_killer] += 1
 437:         matrix_rows.append(
 438:             {
 439:                 "mutant_id": mid,
 440:                 "operator_id": m.operator_id,
 441:                 "workflow": m.workflow,
 442:                 "fault_class": m.fault_class,
 443:                 "MR_killed": o_mr.killed,
 444:                 "MR_runs_to_kill": o_mr.runs_to_kill,
 445:                 "MR_violated": o_mr.mr_violated,
 446:                 "MR_cut_k": o_mr.cut_k,
 447:                 "MR_cut_class": o_mr.cut_class,
 448:                 "MR_diff_fields": ";".join(o_mr.diff_fields),
 449:                 "B1_killed": o_b1.killed,
 450:                 "B1_runs_to_kill": o_b1.runs_to_kill,
 451:                 "B2_killed": o_b2.killed,
 452:                 "B2_runs_to_kill": o_b2.runs_to_kill,
 453:                 "B4_killed": o_b4.killed,
 454:                 "B4_runs_to_kill": o_b4.runs_to_kill,
 455:                 "B5_killed": o_b5.killed,
 456:                 "B5_runs_to_kill": o_b5.runs_to_kill,
 457:                 "uniquely_killed_by": unique_killer,
 458:             }
 459:         )
 460:
```
##### Phần 11E : `run_e2` — Bước 4b (Định vị Trường Lá) & Bước 5 (Nghiên cứu Cắt bỏ MR)

[Nguồn hiện hành exp/e2.py L461–L510](../../exp/e2.py#L461-L510)


```python
 461:         expected_domain, domain_tokens = _EXPECTED_LOCALIZATION_SPEC[m.fault_class]
 462:         localized = int(
 463:             o_mr.killed == 1
 464:             and any(
 465:                 df == tok or (tok.endswith(".") and df.startswith(tok))
 466:                 for df in o_mr.diff_fields
 467:                 for tok in domain_tokens
 468:             )
 469:         )
 470:         localization_rows.append(
 471:             {
 472:                 "mutant_id": mid,
 473:                 "operator_id": m.operator_id,
 474:                 "workflow": m.workflow,
 475:                 "fault_class": m.fault_class,
 476:                 "mr_violated": o_mr.mr_violated,
 477:                 "cut_k": o_mr.cut_k,
 478:                 "cut_class": o_mr.cut_class,
 479:                 "runs_to_kill": o_mr.runs_to_kill,
 480:                 "n_diff_fields": len(o_mr.diff_fields),
 481:                 "diff_fields": ";".join(o_mr.diff_fields),
 482:                 "expected_domain": expected_domain,
 483:                 "domain_localized": localized,
 484:             }
 485:         )
 486:         if o_mr.killed == 1 and (len(o_mr.diff_fields) == 0 or localized != 1):
 487:             raise AssertionError(
 488:                 f"E2 field-level localization failed for {mid} ({m.fault_class}): {o_mr.diff_fields}"
 489:             )
 490:
 491:     # Step 5: MR ablation table
 492:     mr_killed_ids = {m.mutant_id for m in valid_mutants if outcomes_by_cfg["MR"][m.mutant_id].killed == 1}
 493:     ablation_rows: list[dict[str, Any]] = []
 494:     for cfg_name in ("MR", "MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5", "B4"):
 495:         killed_ids = [
 496:             m.mutant_id for m in valid_mutants if outcomes_by_cfg[cfg_name][m.mutant_id].killed == 1
 497:         ]
 498:         lost_ids = [m.mutant_id for m in valid_mutants if m.mutant_id in mr_killed_ids and m.mutant_id not in set(killed_ids)]
 499:         ablation_rows.append(
 500:             {
 501:                 "config": cfg_name,
 502:                 "dropped_mr": ABLATION_DROPPED_MAP[cfg_name],
 503:                 "n_mutants": n_valid,
 504:                 "killed": len(killed_ids),
 505:                 "kill_rate": round(len(killed_ids) / n_valid, 4),
 506:                 "mutants_lost_vs_mr": len(lost_ids),
 507:                 "lost_mutant_ids": ";".join(lost_ids),
 508:             }
 509:         )
 510:
```
**Giải thích từng dòng:**

- ** (Bước 4b — Kiểm định độ chính xác định vị miền trường lá)**:
  - : Tra `(expected_domain, domain_tokens)` của `m.fault_class` từ `_EXPECTED_LOCALIZATION_SPEC`. Tính cờ nhị phân `localized` (`1` hoặc `0`): bằng `1` khi `o_mr.killed == 1` và tồn tại ít nhất một trường lá `df` trong `o_mr.diff_fields` khớp chính xác với một token `tok` hoặc bắt đầu bằng tiền tố cấu trúc `tok` (như `"personal_info."`).
  - : Ghi dòng kết quả 12 cột vào `localization_rows` (bao gồm số lượng trường lệch `n_diff_fields = len(o_mr.diff_fields)` và danh sách trường `diff_fields`).
  - ** (Chốt chặn nghiệm thu định vị)**: Khẳng định mọi mutant bị `MR` tiêu diệt đều bắt buộc có `diff_fields` không rỗng và `localized == 1`; nếu có bất kỳ mutant nào báo lỗi chung chung lệch miền kỳ vọng, `AssertionError` sẽ nổ ngay!
- ** (Bước 5 — Bảng nghiên cứu cắt bỏ Leave-One-Out `ablation_rows`)**:
  - Lấy tập `mr_killed_ids` mà cấu hình đầy đủ `"MR"` tiêu diệt được (toàn bộ 34 mã mutant).
  - Duyệt qua 6 cấu hình theo thứ tự đối chiếu trực quan `("MR", "MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5", "B4")`:
    - Lập danh sách `killed_ids` của cấu hình đang xét và danh sách các mutant bị đánh rơi so với bản đầy đủ: `lost_ids = [m.mutant_id for m in valid_mutants if m.mutant_id in mr_killed_ids and m.mutant_id not in set(killed_ids)]` (giữ nguyên thứ tự chuẩn của `valid_mutants`).
    - Ghi số lượng mất `mutants_lost_vs_mr = len(lost_ids)` và nối danh sách mã bị lọt `"M13_B;M21_A;P06"` vào `lost_mutant_ids`.

> [!TIP]
> **Vì sao viết như vậy?**
> Đặt `"B4"` (tương ứng rút đồng thời cả 4 quan hệ `MR2;MR3;MR4;MR5`) ở dòng cuối cùng của bảng `e2_mr_ablation.csv` ngay dưới 4 dòng rút từng quan hệ đơn lẻ giúp người đọc kiểm tra bằng mắt thường phép cộng phân hoạch trực giao ngay trên một bảng duy nhất: $3\text{ (rút MR2)} + 4\text{ (rút MR3)} + 8\text{ (rút MR4)} + 1\text{ (rút MR5)} = 16\text{ (rút cả 4 ở B4)}$!

##### Phần 11F : `run_e2` — Bước 6 (Exact McNemar / Wilcoxon + $\hat{A}_{12}$ + Holm) & Xuất Tệp Lũy đẳng

[Nguồn hiện hành exp/e2.py L511–L661](../../exp/e2.py#L511-L661)


```python
 511:     # Step 6: Exact McNemar (binary paired kill_rate) + paired Wilcoxon (censored RTK) + Holm
 512:     baselines = ("B1", "B2", "B4", "B5")
 513:     mr_kill_vec = [int(outcomes_by_cfg["MR"][m.mutant_id].killed) for m in valid_mutants]
 514:     mr_eff_vec = [
 515:         -float(outcomes_by_cfg["MR"][m.mutant_id].runs_to_kill)
 516:         if outcomes_by_cfg["MR"][m.mutant_id].killed == 1
 517:         else -float(budget + 1)
 518:         for m in valid_mutants
 519:     ]
 520:
 521:     stats_rows: list[dict[str, Any]] = []
 522:     # Family A: paired binary kill_rate -> Exact McNemar + Newcombe 95% paired CI
 523:     kr_pvals: list[float] = []
 524:     kr_entries: list[dict[str, Any]] = []
 525:     for b in baselines:
 526:         base_vec = [int(outcomes_by_cfg[b][m.mutant_id].killed) for m in valid_mutants]
 527:         mc_b, mc_c, mc_p = exact_mcnemar_test(mr_kill_vec, base_vec, alternative="two-sided")
 528:         diff_kr, ci_lo, ci_hi = paired_proportion_diff_ci(mr_kill_vec, base_vec, confidence=0.95)
 529:         w_stat, _ = wilcoxon_paired(mr_kill_vec, base_vec, alternative="two-sided")
 530:         a12 = vargha_delaney_a12(mr_kill_vec, base_vec)
 531:         kr_pvals.append(mc_p)
 532:         kr_entries.append(
 533:             {
 534:                 "comparison": f"MR vs {b}",
 535:                 "metric": "kill_rate",
 536:                 "test_method": "exact_mcnemar",
 537:                 "n_mutants": n_valid,
 538:                 "mr_mean": round(statistics.mean(mr_kill_vec), 4),
 539:                 "baseline_mean": round(statistics.mean(base_vec), 4),
 540:                 "diff_mean": round(diff_kr, 4),
 541:                 "ci_low": round(ci_lo, 4),
 542:                 "ci_high": round(ci_hi, 4),
 543:                 "mcnemar_b": mc_b,
 544:                 "mcnemar_c": mc_c,
 545:                 "wilcoxon_stat": round(w_stat, 4),
 546:                 "p_value": round(mc_p, 8) if (mc_p == 0.0 or mc_p >= 1e-6) else float(f"{mc_p:.6e}"),
 547:                 "a12": round(a12, 4),
 548:                 "threshold_a12": a12_threshold,
 549:                 "meets_a12_threshold": int(a12 >= a12_threshold),
 550:             }
 551:         )
 552:     for entry, p_adj in zip(kr_entries, holm_step_down(kr_pvals)):
 553:         entry["p_value_holm"] = round(p_adj, 8) if (p_adj == 0.0 or p_adj >= 1e-6) else float(f"{p_adj:.6e}")
 554:         entry["significant_005"] = int(p_adj < 0.05)
 555:         stats_rows.append(entry)
 556:
 557:     # Family B: paired censored RTK (-RTK so higher is better) -> Wilcoxon + A12 + bootstrap CI
 558:     rtk_pvals: list[float] = []
 559:     rtk_entries: list[dict[str, Any]] = []
 560:     for b_idx, b in enumerate(baselines):
 561:         base_vec = [
 562:             -float(outcomes_by_cfg[b][m.mutant_id].runs_to_kill)
 563:             if outcomes_by_cfg[b][m.mutant_id].killed == 1
 564:             else -float(budget + 1)
 565:             for m in valid_mutants
 566:         ]
 567:         stat, p_val = wilcoxon_paired(mr_eff_vec, base_vec, alternative="two-sided")
 568:         a12 = vargha_delaney_a12(mr_eff_vec, base_vec)
 569:         diff_eff, ci_lo, ci_hi = paired_diff_bootstrap_ci(
 570:             mr_eff_vec,
 571:             base_vec,
 572:             confidence=0.95,
 573:             n_boot=5000,
 574:             seed=base_seed + 2500 + b_idx,
 575:         )
 576:         rtk_pvals.append(p_val)
 577:         rtk_entries.append(
 578:             {
 579:                 "comparison": f"MR vs {b}",
 580:                 "metric": "runs_to_kill_penalized",
 581:                 "test_method": "wilcoxon_paired",
 582:                 "n_mutants": n_valid,
 583:                 "mr_mean": round(statistics.mean(mr_eff_vec), 4),
 584:                 "baseline_mean": round(statistics.mean(base_vec), 4),
 585:                 "diff_mean": round(diff_eff, 4),
 586:                 "ci_low": round(ci_lo, 4),
 587:                 "ci_high": round(ci_hi, 4),
 588:                 "mcnemar_b": "",
 589:                 "mcnemar_c": "",
 590:                 "wilcoxon_stat": round(stat, 4),
 591:                 "p_value": round(p_val, 8) if (p_val == 0.0 or p_val >= 1e-6) else float(f"{p_val:.6e}"),
 592:                 "a12": round(a12, 4),
 593:                 "threshold_a12": a12_threshold,
 594:                 "meets_a12_threshold": int(a12 >= a12_threshold),
 595:             }
 596:         )
 597:     for entry, p_adj in zip(rtk_entries, holm_step_down(rtk_pvals)):
 598:         entry["p_value_holm"] = round(p_adj, 8) if (p_adj == 0.0 or p_adj >= 1e-6) else float(f"{p_adj:.6e}")
 599:         entry["significant_005"] = int(p_adj < 0.05)
 600:         stats_rows.append(entry)
 601:
 602:     # Persist all CSVs, plot, and idempotent runs.csv rows
 603:     rewrite_runs_csv_for_exp(runs_out_path, "E2", e2_records)
 604:
 605:     _write_csv(
 606:         tables_dir / "e2_overall.csv",
 607:         E2_OVERALL_COLUMNS,
 608:         [[r[c] for c in E2_OVERALL_COLUMNS] for r in overall_rows],
 609:     )
 610:     _write_csv(
 611:         tables_dir / "e2_cost_comparison.csv",
 612:         E2_COST_COLUMNS,
 613:         [[r[c] for c in E2_COST_COLUMNS] for r in cost_rows],
 614:     )
 615:     _write_csv(
 616:         tables_dir / "e2_by_class.csv",
 617:         E2_BY_CLASS_COLUMNS,
 618:         [[r[c] for c in E2_BY_CLASS_COLUMNS] for r in by_class_rows],
 619:     )
 620:     _write_csv(
 621:         tables_dir / "e2_kill_matrix.csv",
 622:         E2_MATRIX_COLUMNS,
 623:         [[r[c] for c in E2_MATRIX_COLUMNS] for r in matrix_rows],
 624:     )
 625:     _write_csv(
 626:         tables_dir / "e2_localization.csv",
 627:         E2_LOCALIZATION_COLUMNS,
 628:         [[r[c] for c in E2_LOCALIZATION_COLUMNS] for r in localization_rows],
 629:     )
 630:     _write_csv(
 631:         tables_dir / "e2_mr_ablation.csv",
 632:         E2_ABLATION_COLUMNS,
 633:         [[r[c] for c in E2_ABLATION_COLUMNS] for r in ablation_rows],
 634:     )
 635:     _write_csv(
 636:         tables_dir / "e2_stats.csv",
 637:         E2_STATS_COLUMNS,
 638:         [[r[c] for c in E2_STATS_COLUMNS] for r in stats_rows],
 639:     )
 640:
 641:     plot_e2_kill_by_class(
 642:         by_class_rows=by_class_rows,
 643:         out_pdf=figs_dir / "e2_kill_by_class.pdf",
 644:         out_png=figs_dir / "e2_kill_by_class.png",
 645:     )
 646:
 647:     return {
 648:         "n_total_mutants": len(manifest_rows),
 649:         "n_valid_mutants": n_valid,
 650:         "n_equivalent_removed": len(manifest_rows) - n_valid,
 651:         "n_records": len(e2_records),
 652:         "overall_rows": overall_rows,
 653:         "cost_rows": cost_rows,
 654:         "by_class_rows": by_class_rows,
 655:         "matrix_rows": matrix_rows,
 656:         "localization_rows": localization_rows,
 657:         "ablation_rows": ablation_rows,
 658:         "stats_rows": stats_rows,
 659:         "unique_counts": unique_counts,
 660:     }
 661:
```
##### Phần 11G : Báo cáo Tóm tắt Console `_print_summary` & CLI `main`

[Nguồn hiện hành exp/e2.py L662–L710](../../exp/e2.py#L662-L710)


```python
 662:
 663: def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
 664:     print(
 665:         f"[E2] Screened {result['n_total_mutants']} mutants -> "
 666:         f"{result['n_valid_mutants']} valid, {result['n_equivalent_removed']} equivalent removed "
 667:         f"({result['n_records']} run records -> {runs_out_path})"
 668:     )
 669:     print("-" * 100)
 670:     print(f"{'Config':<8} {'Mutants':>7} {'Killed':>7} {'KillRate':>9} {'FalseAlarms':>12} {'MeanRTK':>8} {'MedRTK':>8}")
 671:     print("-" * 100)
 672:     for r in result["overall_rows"]:
 673:         print(
 674:             f"{r['config']:<8} {r['n_mutants']:>7} {r['killed']:>7} {r['kill_rate_pct']:>9} "
 675:             f"{r['golden_false_alarms']:>12} {r['mean_runs_to_kill_killed']:>8.2f} {r['median_runs_to_kill_killed']:>8.2f}"
 676:         )
 677:     print("-" * 100)
 678:     print(f"[E2] Unique kills among (MR, B1, B2, B4): {result['unique_counts']}")
 679:     print("[E2] MR Ablation:")
 680:     for r in result["ablation_rows"]:
 681:         print(
 682:             f"  - {r['config']:<10} (drop={r['dropped_mr']:<11}): "
 683:             f"{r['killed']}/{r['n_mutants']} ({r['kill_rate']:.4f}), lost={r['mutants_lost_vs_mr']} [{r['lost_mutant_ids']}]"
 684:         )
 685:     print("[E2] Statistical Tests (Holm-adjusted):")
 686:     for r in result["stats_rows"]:
 687:         print(
 688:             f"  - {r['comparison']:<10} [{r['metric']}]: "
 689:             f"A12={r['a12']:.4f} (meets>={r['threshold_a12']}? {bool(r['meets_a12_threshold'])}), "
 690:             f"p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}"
 691:         )
 692:     loc_ok = sum(r["domain_localized"] for r in result["localization_rows"])
 693:     print(f"[E2] Field-level Localization: {loc_ok}/{len(result['localization_rows'])} domain-localized")
 694:     print(f"[E2] Outputs -> {tables_dir}/e2_*.csv & {figs_dir}/e2_kill_by_class.pdf")
 695:
 696:
 697: def main() -> None:
 698:     parser = argparse.ArgumentParser(description="Run Experiment E2 (RQ2: MR suite vs B1, B2, B4).")
 699:     parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
 700:     parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
 701:     parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
 702:     parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
 703:     args = parser.parse_args()
 704:
 705:     result = run_e2(args.config, args.out, args.tables_dir, args.figs_dir)
 706:     _print_summary(result, args.out, args.tables_dir, args.figs_dir)
 707:
 708:
 709: if __name__ == "__main__":
 710:     main()
```
**Giải thích từng dòng:**

- ** (`_print_summary`)**: In báo cáo tổng kết rõ ràng ra terminal sau khi chạy `make e2`:
  - Dòng tiêu đề tóm tắt phễu lọc `36 mutants -> 34 valid, 2 equivalent removed (316 run records)` .
  - Bảng căn cột cố định cho năm cấu hình chính `MR, B1, B2, B4, B5` gồm `Mutants`, `Killed`, `KillRate`, `FalseAlarms`, `MeanRTK`, `MedRTK` .
  - Thống kê số lượng diệt duy nhất `Unique kills` , chi tiết 6 dòng bảng cắt bỏ `MR Ablation` kèm danh sách mã mutant bị lọt , kết quả 6 phép kiểm định thống kê đã hiệu chỉnh Holm , tỷ lệ định vị đúng miền trường lá `34/34`  và đường dẫn tệp đầu ra .
- ** (`main` & `__main__`)**: Khai báo giao diện dòng lệnh `argparse` với 4 tham số có giá trị mặc định khớp chuẩn cấu trúc thư mục repo (`--config configs/default.yaml`, `--out data/runs.csv`, `--tables-dir tables`, `--figs-dir figs`), gọi `run_e2(...)` rồi in tóm tắt. Khi `Makefile` thực thi `python -m exp.e2 --config configs/freeze.yaml`, điểm vào  kích hoạt trọn bộ đường ống 5 tầng trên.

> [!TIP]
> **Vì sao viết như vậy?**
> Tách riêng `run_e2(config_path, runs_out_path, tables_dir, figs_dir) -> dict[str, Any]` nhận toàn bộ đường dẫn qua tham số `Path` (thay vì hardcode đường dẫn toàn cục bên trong hàm) cho phép bộ test `tests/test_e2.py` truyền `tmp_path` cô lập của `pytest` vào chạy kiểm tra tính lũy đẳng hai lần liên tiếp mà không bao giờ ghi đè nhầm vào dữ liệu thật trong `data/` và `tables/` của repo!

---
## Kết quả E2 và cách đối chiếu với code hiện hành

Số dòng dưới đây không tính header.

| exp | rows |
| --- | --- |
| E1 | 814 |
| E2 | 316 |
| E3 | 3062 |
| E4 | 9804 |
| Tổng | 13996 |

Nguồn là [data/runs.csv](../../data/runs.csv).

E2 ghi 316 dòng, gồm 10 lượt golden (hai workflow × năm cấu hình) và 306 lượt tổng hợp mutant (34 × chín cấu hình, gồm năm cấu hình chính và bốn ablation). Một dòng mutant tổng hợp nhiều lượt kiểm tra đến witness đầu tiên.

### Danh mục đầu ra

| file | rows | columns |
| --- | --- | --- |
| [tables/mutants_manifest.csv](../../tables/mutants_manifest.csv) | 36 | 14 |
| [tables/mutants_independent_audit.csv](../../tables/mutants_independent_audit.csv) | 36 | 14 |
| [tables/e2_overall.csv](../../tables/e2_overall.csv) | 5 | 9 |
| [tables/e2_by_class.csv](../../tables/e2_by_class.csv) | 8 | 12 |
| [tables/e2_kill_matrix.csv](../../tables/e2_kill_matrix.csv) | 34 | 19 |
| [tables/e2_localization.csv](../../tables/e2_localization.csv) | 34 | 12 |
| [tables/e2_mr_ablation.csv](../../tables/e2_mr_ablation.csv) | 6 | 7 |
| [tables/e2_stats.csv](../../tables/e2_stats.csv) | 8 | 18 |
| [tables/e2_cost_comparison.csv](../../tables/e2_cost_comparison.csv) | 5 | 19 |

Bảng audit độc lập được tạo bởi make audit-mutants. Manifest và các bảng e2 khác do make e2 ghi.

### Khả năng phát hiện và chi phí

| config | n_mutants | killed | kill_rate_pct | golden_false_alarms | mean_runs_to_kill_killed | total_runs_executed |
| --- | --- | --- | --- | --- | --- | --- |
| MR | 34 | 34 | 100.00% | 0 | 5.24 | 178 |
| B1 | 34 | 0 | 0.00% | 0 | 0.0 | 1700 |
| B2 | 34 | 15 | 44.12% | 0 | 1.87 | 5728 |
| B4 | 34 | 18 | 52.94% | 0 | 1.83 | 4833 |
| B5 | 34 | 21 | 61.76% | 0 | 1.33 | 3928 |
| config | total_test_checks | total_workflow_executions | total_executed_steps | total_save_restore_ops | total_elapsed_ms |
| --- | --- | --- | --- | --- | --- |
| MR | 178 | 400 | 1813 | 546 | 103.575 |
| B1 | 1700 | 3400 | 14600 | 0 | 454.932 |
| B2 | 5728 | 5728 | 13977 | 22912 | 877.159 |
| B4 | 4833 | 9666 | 41266 | 9666 | 2133.214 |
| B5 | 3928 | 3928 | 16819 | 15812 | 915.352 |

B1 chạy golden và target liên tục, thực tế tối đa 50 lượt trên mỗi mutant. B5 chạy một quỹ đạo interrupted E2E có oracle tham chiếu. Số lượt kiểm tra và số lần thực hiện workflow là hai đơn vị khác nhau. Thời gian CSV là một lần đo trong môi trường hiện tại, không dùng để suy ưu thế thời gian từ riêng số lượt.

### Ground truth và witness

| mutant_id | status | independent_spec_violated | independent_input_idx | independent_cuts | independent_diff_fields |
| --- | --- | --- | --- | --- | --- |
| M01_A1 | faulty_confirmed | SPEC_CONT_1 | 0 | 1 | personal_info.email |
| M01_A2 | faulty_confirmed | SPEC_CONT_1 | 1 | 2 | dependents |
| M01_A3 | faulty_confirmed | SPEC_CONT_1 | 0 | 3 | file_hash |
| M02_A | faulty_confirmed | SPEC_CONT_1 | 0 | 3 | attachment_name;file_hash |
| M02_A_eq | equivalent_confirmed |  |  |  |  |
| M03_B | faulty_confirmed | SPEC_CONT_1 | 0 | 2 | customer_balance;inventory_stock;items;total_amount |
| M04_A | faulty_confirmed | SPEC_AUTH | 0 | 1 | owner |
| M04_B | faulty_confirmed | SPEC_AUTH | 0 | 1 | cross_user_restore_allowed |
| M05_A | faulty_confirmed | SPEC_IDEMP | 0 | 5 | submission_ids;submitted_count |
| M05_B | faulty_confirmed | SPEC_IDEMP | 0 | 3 | customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id |

Bảng minh họa 10/36 dòng. Mở CSV liên kết để xem toàn bộ dữ liệu.

Sàng lọc dùng đặc tả độc lập. Nhãn witness_check trong manifest vẫn mang tên MR để giữ tương thích. Hai trường hợp không có witness chỉ được loại khi có lập luận tương đương riêng. Guard số lượng mutant không bảo đảm statistical power.

### Ablation và kiểm định

| config | n_mutants | killed | mutants_lost_vs_mr | lost_mutant_ids |
| --- | --- | --- | --- | --- |
| MR | 34 | 34 | 0 |  |
| MR_no_MR2 | 34 | 31 | 3 | M13_B;M21_A;P06 |
| MR_no_MR3 | 34 | 30 | 4 | M04_A;M04_B;M06_A;M06_B |
| MR_no_MR4 | 34 | 26 | 8 | M05_A;M05_B;M11_A;M11_B;M12_A;M12_B;P02;P05 |
| MR_no_MR5 | 34 | 33 | 1 | M15_A |
| B4 | 34 | 18 | 16 | M04_A;M04_B;M05_A;M05_B;M06_A;M06_B;M11_A;M11_B;M12_A;M12_B;M13_B;M15_A;M21_A;P02;P05;P06 |
| comparison | metric | test_method | diff_mean | ci_low | ci_high | p_value_holm | a12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MR vs B1 | kill_rate | exact_mcnemar | 1.0 | 0.8564 | 1.0 | 4.656613e-10 | 1.0 |
| MR vs B2 | kill_rate | exact_mcnemar | 0.5588 | 0.3657 | 0.7112 | 1.144e-05 | 0.7794 |
| MR vs B4 | kill_rate | exact_mcnemar | 0.4706 | 0.2844 | 0.6326 | 6.104e-05 | 0.7353 |
| MR vs B5 | kill_rate | exact_mcnemar | 0.3824 | 0.2067 | 0.5496 | 0.00024414 | 0.6912 |
| MR vs B1 | runs_to_kill_penalized | wilcoxon_paired | 295.7647 | 294.2647 | 297.1765 | 1.37e-06 | 1.0 |
| MR vs B2 | runs_to_kill_penalized | wilcoxon_paired | 163.7941 | 112.0 | 215.2941 | 0.0003049 | 0.6791 |
| MR vs B4 | runs_to_kill_penalized | wilcoxon_paired | 137.3824 | 86.1765 | 188.5588 | 0.00085252 | 0.6107 |
| MR vs B5 | runs_to_kill_penalized | wilcoxon_paired | 110.6765 | 66.9118 | 161.8235 | 0.03399136 | 0.4857 |

Kill rate là dữ liệu nhị phân ghép cặp theo mutant nên dùng Exact McNemar. Chỉ số runs_to_kill_penalized dùng điểm phạt chung 301 khi chưa phát hiện, kể cả B1 chỉ chạy 50 lượt. Đây là thước đo chấm điểm, không phải thời điểm kiểm duyệt quan sát được của B1. Wilcoxon/CI/A12 được diễn giải theo đúng thước đo này.

### Lệnh tái lập

```bash
make check
make audit-mutants
make e2
```

## Kiểm tra trạng thái bền vững trước chuẩn hóa

`snapshot_persistent_state` đọc toàn bộ backend để kiểm tra Restore bị từ chối có làm thay đổi dữ liệu. `check_persistent_invariants` đọc orders/ledger hoặc submission store, đối chiếu tham chiếu ID với dữ liệu đã lưu, và trả các đường dẫn diff để MR/oracle báo lỗi. Việc chuẩn hóa ID chỉ phục vụ so sánh hai lần chạy sau các kiểm tra này.

[sut/inspection.py L1–L119](../../sut/inspection.py#L1-L119)

```python
"""Read-only snapshots and referential/ledger invariants of durable backend state."""

from __future__ import annotations

import copy
from typing import Any


def snapshot_persistent_state(backend: Any) -> Any:
    """Capture all durable rows (including receipts) without consuming noise RNG."""
    connection = getattr(backend, "_conn", None)
    if connection is not None:
        return tuple(connection.iterdump())
    records = getattr(backend, "records", None)
    if callable(records):
        return copy.deepcopy(records())
    raise TypeError(f"Unsupported persistent backend: {type(backend).__name__}")


def check_persistent_invariants(
    workflow_id: str,
    backend: Any,
    obs: dict[str, Any],
) -> list[str]:
    """Verify durable order-ledger/store invariants and observed IDs prior to N3 canonicalization."""
    diffs: set[str] = set()

    if workflow_id == "B":
        conn = getattr(backend, "_conn", None)
        if conn is None:
            return []
        orders_rows = conn.execute(
            "SELECT order_id, op_id, owner, customer_id, warehouse_id, total_amount, confirmed, invoice_no "
            "FROM orders ORDER BY rowid ASC"
        ).fetchall()
        ledger_rows = conn.execute(
            "SELECT entry_id, op_id, order_id, owner, customer_id, warehouse_id, amount, status "
            "FROM ledger_entries ORDER BY rowid ASC"
        ).fetchall()

        orders_by_id = {str(r["order_id"]): r for r in orders_rows}
        entry_ids = {str(r["entry_id"]) for r in ledger_rows}
        ledger_order_ids = {str(r["order_id"]) for r in ledger_rows}

        for order in orders_rows:
            if not str(order["op_id"]):
                diffs.add("sqlite_op_id_missing")
            if str(order["order_id"]) not in ledger_order_ids:
                diffs.add("sqlite_order_missing_ledger")

        for entry in ledger_rows:
            if not str(entry["op_id"]):
                diffs.add("sqlite_op_id_missing")
            oid = str(entry["order_id"])
            if oid not in orders_by_id:
                diffs.add("sqlite_ledger_order_fk")
                continue
            order = orders_by_id[oid]
            if abs(float(entry["amount"]) - float(order["total_amount"])) > 1e-6:
                diffs.add("sqlite_ledger_amount_mismatch")
            if str(entry["op_id"]) != str(order["op_id"]):
                diffs.add("sqlite_op_id_mismatch")
            if (
                str(entry["customer_id"]),
                str(entry["warehouse_id"]),
                str(entry["owner"]),
            ) != (
                str(order["customer_id"]),
                str(order["warehouse_id"]),
                str(order["owner"]),
            ):
                diffs.add("sqlite_ledger_party_mismatch")
            if bool(order["confirmed"]) and str(entry["status"]) != "CONFIRMED":
                diffs.add("sqlite_ledger_status_mismatch")

        # Referential ID verification BEFORE N3 collapses arbitrary strings to id_0/inv_0.
        obs_oid = obs.get("order_id", "")
        obs_inv = obs.get("invoice_no", "")
        if obs_oid is not None and obs_oid != "":
            if not isinstance(obs_oid, str) or obs_oid not in orders_by_id:
                diffs.add("order_id_dangling")
            elif obs_inv is not None and obs_inv != "":
                if not isinstance(obs_inv, str) or str(orders_by_id[obs_oid]["invoice_no"]) != obs_inv:
                    diffs.add("invoice_no_dangling")
        elif obs_inv is not None and obs_inv != "":
            if not isinstance(obs_inv, str) or not any(str(o["invoice_no"]) == obs_inv for o in orders_rows):
                diffs.add("invoice_no_dangling")

        obs_lids = obs.get("ledger_entry_ids", [])
        if not isinstance(obs_lids, list):
            diffs.add("ledger_entry_id_dangling")
        else:
            for eid in obs_lids:
                if not isinstance(eid, str) or eid not in entry_ids:
                    diffs.add("ledger_entry_id_dangling")

    elif workflow_id == "A":
        records_fn = getattr(backend, "records", None)
        if not callable(records_fn):
            return []
        records = records_fn()
        rec_ids = {str(r["record_id"]) for r in records}
        for rec in records:
            if not str(rec.get("op_id", "")):
                diffs.add("store_op_id_missing")

        obs_rid = obs.get("record_id", "")
        if obs_rid is not None and obs_rid != "":
            if not isinstance(obs_rid, str) or obs_rid not in rec_ids:
                diffs.add("record_id_dangling")
        obs_sids = obs.get("submission_ids", [])
        if not isinstance(obs_sids, list):
            diffs.add("submission_id_dangling")
        else:
            for rid in obs_sids:
                if not isinstance(rid, str) or rid not in rec_ids:
                    diffs.add("submission_id_dangling")

    return sorted(diffs)
```
