# Báo cáo Kỹ thuật Chi tiết Thực nghiệm E3 (RQ3): Từ Bài toán Ngân sách Điểm cắt, Mô hình Toán Coupon-Collector & `AUC_norm` đến Giải phẫu 100% Mã nguồn (Bottom-Up)

## Đồng bộ theo code `426dbca`

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E3 giữ S1/S2 gốc và bổ sung S1/S2_ctrl ghép slot. S2_ctrl giữ đầu vào, MR, số lần ngắt và seed đồng hồ, chỉ đổi cách chọn điểm cắt. Log có 3.062 dòng cho ba cấu hình qua 30 seed và hai golden. Kết quả AUC kiểm soát 30 seed là 0,9757/0,9707 với Holm p=0,0222 và A12=0,5467.

---

## Mục lục

- [Chương 1. Bài toán Thực tế của E3 (RQ3)](#chương-1-bài-toán-thực-tế-của-e3-rq3)
  - [1.1. Câu hỏi còn bỏ ngỏ sau E1 và E2: Nhiễu biến giữa "Bộ Oracle" và "Chiến lược Chọn Điểm cắt"](#11-câu-hỏi-còn-bỏ-ngỏ-sau-e1-và-e2-nhiễu-biến-giữa-bộ-oracle-và-chiến-lược-chọn-điểm-cắt)
  - [1.2. Vì sao Lấy mẫu Ngẫu nhiên Đều "Bỏ đói" Hai Ranh giới Hiếm `pre-effect` và `post-commit`?](#12-vì-sao-lấy-mẫu-ngẫu-nhiên-đều-bỏ-đói-hai-ranh-giới-hiếm-pre-effect-và-post-commit)
  - [1.3. Phát biểu RQ3 & Thiết kế Thí nghiệm Kiểm soát Biến Nghiêm ngặt (*Controlled Experiment*)](#13-phát-biểu-rq3--thiết-kế-thí-nghiệm-kiểm-soát-biến-nghiêm-ngặt-controlled-experiment)
- [Chương 2. Mô hình Toán học: Hiệu ứng Coupon-Collector & Diện tích Hình thang `AUC_norm`](#chương-2-mô-hình-toán-học-hiệu-ứng-coupon-collector--diện-tích-hình-thang-auc_norm)
  - [2.1. Bảo đảm Bao phủ Hữu hạn $O(1)$ của `S1` so với Xác suất Trúng Đích & Hiệu ứng Coupon-Collector của `S2`](#21-bảo-đảm-bao-phủ-hữu-hạn-o1-của-s1-so-với-xác-suất-trúng-đích--hiệu-ứng-coupon-collector-của-s2)
  - [2.2. Công thức Đóng Hình thang của $\mathrm{AUC}_{\text{norm}}$ & Giá trị Trần Lý thuyết `295/300 = 0.983333`](#22-công-thức-đóng-hình-thang-của-mathrmauc_textnorm--giá-trị-trần-lý-thuyết-295300--0983333)
  - [2.3. Kỷ luật Thống kê Chống *p-hacking*: Giới hạn Đúng $m = 2$ Chỉ số Chính](#23-kỷ-luật-thống-kê-chống-p-hacking-giới-hạn-đúng-m--2-chỉ-số-chính)
- [Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code (Kiến trúc Bottom-Up)](#chương-3-chuyển-từ-đời-thực--toán-sang-mô-phỏng-bằng-code-kiến-trúc-bottom-up)
  - [Bảng ánh xạ 1–1 từ Đời thực & Toán sang Code Python của E3](#bảng-ánh-xạ-11-từ-đời-thực--toán-sang-code-python-của-e3)
- [Chương 4. Chạy tay 2 Ca Mẫu Sống động (End-to-End Trace kèm Bảng Đối chiếu 5 Seeds)](#chương-4-chạy-tay-2-ca-mẫu-sống-động-end-to-end-trace-kèm-bảng-đối-chiếu-5-seeds)
  - [4.1. Ca mẫu 1 — Nhóm lỗi `post-commit` dưới `MR4` (`M05_A` & `P02` trên Workflow A): Vì sao `S1` luôn diệt ở đúng `run 12`, còn `S2` trôi dạt `[29, 57, 20, 87, 40]` (max 30-seed `165`)?](#41-ca-mẫu-1--nhóm-lỗi-post-commit-dưới-mr4-m05_a--p02-trên-workflow-a-vì-sao-s1-luôn-diệt-ở-đúng-run-12-còn-s2-trôi-dạt-29-57-20-87-40-max-30-seed-165)
  - [4.2. Ca mẫu 2 — Nhóm lỗi đa điểm cắt `MR2` (`M13_B` & `P06` trên Workflow B): Giải thích trung thực nghịch lý `Median RTK = 2.0 < 2.5` nhưng `S2` thua đậm ở `Mean RTK` (`8.49 vs 5.19`) và `AUC_norm` (`0.9631 vs 0.9762`)](#42-ca-mẫu-2--nhóm-lỗi-đa-điểm-cắt-mr2-m13_b--p06-trên-workflow-b-giải-thích-trung-thực-nghịch-lý-median-rtk--20--25-nhưng-s2-thua-đậm-ở-mean-rtk-849-vs-519-và-auc_norm-09631-vs-09762)
- [Chương 5. Giải phẫu 100% Mã nguồn 5 File Cốt lõi của E3 (Theo Thứ tự Bottom-Up Từ Đáy Lên Đỉnh)](#chương-5-giải-phẫu-100-mã-nguồn-5-file-cốt-lõi-của-e3-theo-thứ-tự-bottom-up-từ-đáy-lên-đỉnh)
  - [5.1. Tầng 1 (Đáy) — Bộ Sinh Lịch Gián đoạn Phân lớp `S1` và Ngẫu nhiên `S2`/`B3` (`gen/`)](#51-tầng-1-đáy--bộ-sinh-lịch-gián-đoạn-phân-lớp-s1-và-ngẫu-nhiên-s2b3-gen)
  - [5.2. Tầng 2 — Đồ thị Đường cong Kill Rate & Dải Dao động Hạt giống (`exp/plots.py`)](#52-tầng-2--đồ-thị-đường-cong-kill-rate--dải-dao-động-hạt-giống-expplotspy)
  - [5.3. Tầng 3 (Đỉnh 1) — Nhạc trưởng Thực nghiệm E3: 5 Seeds Đóng băng & 30 Seeds Độ nhạy (`exp/e3.py`)](#53-tầng-3-đỉnh-1--nhạc-trưởng-thực-nghiệm-e3-5-seeds-đóng-băng--30-seeds-độ-nhạy-expe3py)
  - [5.4. Tầng 4 (Đỉnh 2) — Kiểm chứng Bất biến Thứ hạng Đa Hạt giống Toàn cục (`exp/e3_stress.py`)](#54-tầng-4-đỉnh-2--kiểm-chứng-bất-biến-thứ-hạng-đa-hạt-giống-toàn-cục-expe3_stresspy)
- [Kết quả E3 và đối chứng kiểm soát](#kết-quả-e3-và-đối-chứng-kiểm-soát)
  - [Các bảng đầu ra](#các-bảng-đầu-ra)
  - [Phân biệt hai thiết kế](#phân-biệt-hai-thiết-kế)
  - [Thống kê và đơn vị phân tích](#thống-kê-và-đơn-vị-phân-tích)
  - [Chi phí và stress](#chi-phí-và-stress)

## Chương 1. Bài toán Thực tế của E3 (RQ3)

### 1.1. Câu hỏi còn bỏ ngỏ sau E1 và E2: Nhiễu biến giữa "Bộ Oracle" và "Chiến lược Chọn Điểm cắt"

Để thấy vì sao Thực nghiệm E3 là mảnh ghép bắt buộc trong chuỗi lập luận khoa học của đề tài, hãy nhìn lại hai bước trước đó:

- Ở **E1 (RQ1)** ([`E1_Bao_Cao_Chi_Tiet_Toan_va_Code.md`](E1_Bao_Cao_Chi_Tiet_Toan_va_Code.md)), ta đã chứng minh trên bản chuẩn Golden SUT rằng gói trạng thái biên tối giản $B_k = (I, D, P, R)$ là **đủ** (`0` báo động giả), phép $\mathrm{Restore} \circ \mathrm{Save}$ giữ tính **lũy đẳng**, và bộ oracle `MR1–MR5` bắt trúng từng thành phần bị tắt (`-I`, `-D`, `-P`, `-R`) một cách trực giao.
- Ở **E2 (RQ2)**, khi đưa hệ thống đi săn lỗi trên **34 mutant hợp lệ không tương đương** (20 trên Workflow A, 14 trên Workflow B), cấu hình đề xuất **`MR`** đã diệt trọn **`34/34` (`100.00%`)**, bỏ xa baseline chạy liền mạch `B1` (`0/34 = 0.00%`), baseline chỉ nhìn giao diện bề mặt kiểu DLD `B2` (`15/34 = 44.12%`) và baseline đơn quan hệ `B4` (`MR1`, `18/34 = 52.94%`).

Tuy nhiên, một nhà phản biện thực nghiệm sắc sảo sẽ lập tức đặt câu hỏi về **giá trị nội tại (*internal validity*)**: cấu hình `MR` trong E2 thực chất là sự kết hợp của **hai quyết định thiết kế đồng thời**:

1. **Chiều thứ nhất — Độ giàu ngữ nghĩa của bộ Oracle (`MR1–MR5`):** Kiểm chứng đầy đủ 5 bất biến bền vững, đa gián đoạn, cô lập danh tính, tái phát tác động ngoài lũy đẳng và hoán vị thứ tự khối biên.
2. **Chiều thứ hai — Chiến lược điều phối điểm cắt (`Cut-Point Scheduling Strategy — S1`):** Phân hoạch tập điểm cắt theo 4 lớp ngữ nghĩa (`start`, `middle`, `pre-effect`, `post-commit`) rồi duyệt vòng tròn có hệ thống qua từng cặp `(quan hệ, lớp cắt)`.

Nếu không tách riêng hai nhân tố này, ta không thể trả lời dứt khoát mối đe dọa nhiễu biến (*confounding factor*): *Giả sử đội QA giữ nguyên toàn bộ bộ oracle `MR1–MR5`, nhưng thay vì lập lịch phân lớp `S1`, họ dùng cách fuzzing / monkey-testing quen thuộc trong công nghiệp — tức bốc ngẫu nhiên đều điểm cắt và số lần ngắt (`S2`, tương ứng cấu hình đối chứng `B3`) — thì khả năng bắt lỗi dưới ngân sách CI/CD eo hẹp sẽ suy giảm ra sao?*

### 1.2. Vì sao Lấy mẫu Ngẫu nhiên Đều "Bỏ đói" Hai Ranh giới Hiếm `pre-effect` và `post-commit`?

Trong thực tế vận hành các quy trình số nhiều bước (cổng dịch vụ công, mở tài khoản eKYC ngân hàng, thanh toán giỏ hàng thương mại điện tử, phê duyệt ERP), cấu trúc các bước dọc theo quy trình **không bao giờ phân bố đều về mặt rủi ro giao dịch**:

- **Vùng bước nhập liệu trung gian (`middle`) phình to rất nhanh:** Một hồ sơ hành chính hay tờ khai thuế ngoài đời có thể gồm 5, 10 hoặc 20 màn hình khai báo biểu mẫu, chọn danh mục, tải giấy tờ phụ trợ.
- **Hai vùng ranh giới giao dịch sống còn lại luôn cực kỳ thưa thớt:**
  - **`pre-effect`** *(ngay trước bước ghi xuống kho bền vững $\Sigma$)*: Ranh giới cuối cùng nơi toàn bộ dữ liệu nháp $D$ và cờ kiểm tra hợp lệ đã hội tụ đủ trên RAM nhưng giao dịch chưa chạm DB (`cut_k = 4` ngay trước `submit` ở Workflow A; `cut_k = 2` ngay trước `payment` ở Workflow B).
  - **`post-commit`** *(ngay sau bước đã ghi xuống $\Sigma$ nhưng phiên client chưa kết thúc hoàn toàn)*: Khoảnh khắc nguy hiểm nhất của hệ thống phân tán — server **đã nộp hồ sơ hoặc đã trừ tiền & tồn kho trong SQLite**, nhưng ngay tích tắc đó ứng dụng di động bị kill hoặc rớt mạng trước khi chuyển sang màn hình xác nhận cuối (`cut_k = 5` ở Workflow A; `cut_k = 3` nằm kẹp giữa `payment` bước 3 và `confirm` bước 4 ở Workflow B — **chỉ có đúng 1 điểm cắt duy nhất trên toàn quy trình**).

Nguy hiểm hơn, các lỗi giao dịch nghiêm trọng nhất ngoài đời (như nộp hồ sơ 2 lần hoặc trừ tiền khách hàng 2 lần do mất biên lai `R` / xoay mới khóa `op_id` sau khi khôi phục, đại diện bởi `M05_A`, `M11_A`, `P02`, `M05_B`, `M11_B`) đòi hỏi **sự trùng khớp kép**:

1. Phải cắt trúng đúng ranh giới hiếm **`post-commit`** (nếu cắt trước commit, phiên cũ chưa ghi gì xuống DB nên phiên mới đổi `op_id` vẫn chỉ ghi 1 lần duy nhất!).
2. Phải kích hoạt đúng quan hệ **`MR4`** (gọi `replay_effect` để mô phỏng client retry sau timeout; các quan hệ `MR1`, `MR2`, `MR3`, `MR5` không gửi retry nên nhìn DB vẫn chỉ thấy 1 bản ghi!).

Trong một pipeline CI/CD thực tế, mỗi lần commit code đội phát triển chỉ có ngân sách kiểm thử hồi quy rất hẹp (chẳng hạn **10–25 lượt chạy kịch bản** cho mỗi quy trình/mutant) để nhận phản hồi trong vài phút. Nếu chọn điểm cắt ngẫu nhiên đều (`S2` / `B3`), phần lớn ngân sách quý giá bị đốt lặp đi lặp lại vào các bước trung gian và các chuỗi cắt dư thừa, khiến ranh giới `(post-commit, MR4)` bị "bỏ đói" (*starvation*) và để lọt lỗi thanh toán kép lên môi trường thật.

### 1.3. Phát biểu RQ3 & Thiết kế Thí nghiệm Kiểm soát Biến Nghiêm ngặt (*Controlled Experiment*)

Từ bài toán thực tế đó, **Thực nghiệm E3** trả lời trực tiếp câu hỏi nghiên cứu **RQ3**:

> **RQ3:** *Khi cố định hoàn toàn bộ 5 quan hệ biến hình `MR1–MR5`, tập đầu vào, tập mutant và ngân sách tối đa `budget = 300` runs/mutant, chiến lược **liệt kê điểm cắt phân lớp vòng tròn (`S1`, nhãn `MR`)** có phát hiện lỗi sớm hơn (đạt diện tích chuẩn hóa dưới đường cong $\mathrm{AUC}_{\text{norm}}$ cao hơn, tỷ lệ diệt ở ngân sách hẹp `10–50` runs cao hơn, số lượt chạy trung bình tới khi diệt lỗi thấp hơn) và ổn định hơn qua các hạt giống ngẫu nhiên so với chiến lược **lấy mẫu điểm cắt ngẫu nhiên đều (`S2`, nhãn `B3`)** hay không?*

Bảng dưới đây khóa chặt giao thức kiểm soát biến trong [`../configs/freeze.yaml`](../../configs/freeze.yaml) để bảo đảm **mọi khác biệt quan sát được 100% xuất phát từ chiến lược chọn điểm cắt**:

| Thành phần thực nghiệm | Vai trò trong E3 | Thiết lập khóa cứng trong [`../configs/freeze.yaml`](../../configs/freeze.yaml) & Mã nguồn |
| :--- | :---: | :--- |
| **Chiến lược sinh lịch (`strategy`)** | **Biến độc lập duy nhất** | **`S1`** (`generate_s1_schedules`, nhãn cấu hình `MR`) đối đầu trực tiếp với **`S2`** (`generate_s2_schedules`, nhãn cấu hình `B3`). |
| **Bộ Oracle biến hình** | Hằng số kiểm soát | Cùng kích hoạt đầy đủ 5 quan hệ `("MR1", "MR2", "MR3", "MR4", "MR5")` và chạy qua cùng một hàm thực thi `execute_mr_schedule` trong [`../base/baselines.py`](../../base/baselines.py). |
| **Tập Mutant đánh giá** | Hằng số kiểm soát | Cùng **`34` mutant hợp lệ không tương đương** (20 trên A, 14 trên B) từ `screen_all_mutants(n_inputs=50, base_seed=20261207, norm_level="N3")` (đã loại 2 mutant tương đương `M02_A_eq`, `M18_B_eq`). |
| **Tập Đầu vào đánh giá** | Hằng số kiểm soát | Cùng **`50` đầu vào tất định/workflow** (`seed = 20261207 + 2100 = 20263307` cho A; `seed = 20261207 + 2200 = 20263407` cho B — độc lập hoàn toàn với tập sàng lọc `+5100/+5200`). |
| **Chuẩn hóa & Nhiễu môi trường** | Hằng số kiểm soát | Cùng mức chuẩn hóa `norm_level = "N3"`, môi trường sạch `noise_level = "Z0"`, đồng hồ tất định `FakeClock` ([`../sut/clock.py`](../../sut/clock.py)). |
| **Ngân sách & Lưới mốc đo** | Hằng số kiểm soát | `budget = 300` runs/mutant (dừng sớm ngay tại lượt diệt đầu tiên); đo đường cong tích lũy tại 5 mốc khóa trước `checkpoints = [10, 25, 50, 100, 300]`. |
| **Tập Hạt giống (`seeds`)** | Đánh giá 2 tầng | **Bộ đóng băng chính thức 5 seeds:** `[101, 202, 303, 404, 505]` ghi vào [`../data/runs.csv`](../../data/runs.csv); **Bộ kiểm định độ nhạy 30 seeds:** `[101, 202, ..., 3030]` (`101 * i`, $i = 1..30$) ghi tách biệt vào `tables/e3_sensitivity_*.csv`. |

> [!NOTE]
> **Cổng kiểm tra độ sạch trên Golden SUT cho riêng `S2 (B3)`:** Ở E1 và E2, chiến lược `S1` đã được kiểm chứng đạt `0` báo động giả trên bản code chuẩn. Vì E3 đưa thêm bộ sinh lịch ngẫu nhiên 1–3 gián đoạn `S2` (có thể sinh cả chuỗi cắt lặp cùng một vị trí như `(4, 4)` hay `(2, 2)`), `exp/e3.py` bắt buộc chạy trước `300` lịch `S2` trên bản chuẩn Golden SUT của cả Workflow A và Workflow B (`mutant_id = ""`, `seed = 101`) và khóa cứng `AssertionError` nếu xuất hiện bất kỳ báo động giả nào.

---

## Chương 2. Mô hình Toán học: Hiệu ứng Coupon-Collector & Diện tích Hình thang `AUC_norm`

### 2.1. Bảo đảm Bao phủ Hữu hạn $O(1)$ của `S1` so với Xác suất Trúng Đích & Hiệu ứng Coupon-Collector của `S2`

Gọi $\mathcal{M} = (\text{MR1}, \text{MR3}, \text{MR4}, \text{MR2}, \text{MR5})$ là bộ 5 quan hệ biến hình theo thứ tự ưu tiên chuẩn, và $\mathcal{C} = (\text{start}, \text{middle}, \text{pre-effect}, \text{post-commit})$ là bộ 4 lớp ngữ nghĩa điểm cắt chuẩn ([`../gen/schedules.py`](../../gen/schedules.py)). Với đầu vào $x$, tập điểm cắt hợp lệ $\mathcal{K}(x)$ được phân hoạch thành các rổ lớp $\mathcal{K}_c(x) = \{k \in \mathcal{K}(x) \mid \mathrm{class}(k) = c\}$, và tập lớp hoạt động không rỗng là $\mathcal{C}(x) = \{c \in \mathcal{C} \mid \mathcal{K}_c(x) \neq \emptyset\}$:

- **Workflow A:**
  - Khi `has_dependents = True`: $\mathcal{K}(x) = \{1, 2, 3, 4, 5\}$ chia thành `start` $= \{1\}$, `middle` $= \{2, 3\}$, `pre-effect` $= \{4\}$, `post-commit` $= \{5\}$.
  - Khi `has_dependents = False`: $\mathcal{K}(x) = \{1, 3, 4, 5\}$ chia thành `start` $= \{1\}$, `middle` $= \{3\}$, `pre-effect` $= \{4\}$, `post-commit` $= \{5\}$.
  - Ở cả hai nhánh rẽ, số lớp hoạt động luôn cố định $|\mathcal{C}_A(x)| = 4$.
- **Workflow B:** $\mathcal{K}(x) = \{1, 2, 3\}$ chia thành `start` $= \{1\}$, `pre-effect` $= \{2\}$, `post-commit` $= \{3\}$ (rổ `middle` rỗng được bỏ qua tự động), nên $|\mathcal{C}_B(x)| = 3$.

#### 1. Cận trên tất định của `S1` (`generate_s1_schedules`)

Trên mỗi đầu vào $x$, `S1` lập tích Đề-các vòng tròn $\mathcal{M} \times \mathcal{C}(x)$: duyệt lần lượt từng $M \in \mathcal{M}$ và từng lớp không rỗng $c \in \mathcal{C}(x)$, rút ngẫu nhiên một điểm cắt đại diện $k \sim \mathrm{Uniform}(\mathcal{K}_c(x))$ (riêng `MR2` lấy mẫu không hoàn lại thêm 1 hoặc 2 điểm cắt khác từ $\mathcal{K}(x) \setminus \{k\}$ rồi sắp tăng ngặt). Do đó, số lượt chạy tối đa để `S1` **quét sạch 100% mọi tổ hợp `(quan hệ, lớp cắt)`** ngay trên đầu vào đầu tiên `in0` là một hằng số tất định:

$$
N_{\text{sweep}}^{\text{S1}}(\text{A}) = |\mathcal{M}| \times |\mathcal{C}_A| = 5 \times 4 = 20 \text{ lượt}, \qquad N_{\text{sweep}}^{\text{S1}}(\text{B}) = |\mathcal{M}| \times |\mathcal{C}_B| = 5 \times 3 = 15 \text{ lượt}
$$

Đặc biệt, ngay cả khi quy trình thực tế phình lên $m = 50$ bước với 47 bước `middle`, số lớp ngữ nghĩa $|\mathcal{C}|$ vẫn chỉ bằng $4$, nên thời gian chạm tới ranh giới `(MR4, post-commit)` của `S1` vẫn bị chặn cứng bởi hằng số $O(|\mathcal{M}|\cdot|\mathcal{C}|) = O(1) \le 20$ lượt (cụ thể là đúng **lượt thứ `12`** trên A và **lượt thứ `9`** trên B!).

#### 2. Xác suất trúng đích $1.67\%\text{–}2.08\%$ mỗi lượt và đuôi nặng hình học của `S2` (`generate_s2_schedules`)

Ngược lại, ở mỗi lượt thử độc lập $r \in \{0, \dots, B - 1\}$, chiến lược `S2` (`B3`) thực hiện ba phép rút ngẫu nhiên độc lập:

1. Chọn đều đầu vào $X_r \sim \mathrm{Uniform}(\{0, \dots, 49\})$.
2. Chọn đều số lần gián đoạn $N_{\text{int}} \sim \mathrm{Uniform}(\{1, 2, 3\})$:
   - Với xác suất $P(N_{\text{int}} = 1) = \frac{1}{3}$: chạy kiểm tra **đơn điểm cắt**, chọn đều $M_r \sim \mathrm{Uniform}(\{\text{MR1}, \text{MR3}, \text{MR4}, \text{MR5}\})$ (xác suất $\frac{1}{4}$ mỗi quan hệ) và chọn đều $K_r \sim \mathrm{Uniform}(\mathcal{K}(X_r))$.
   - Với xác suất $P(N_{\text{int}} \in \{2, 3\}) = \frac{2}{3}$: chạy **`MR2`**, rút có hoàn lại $N_{\text{int}}$ điểm cắt từ $\mathcal{K}(X_r)$ rồi sắp không giảm.

Xét nhóm lỗi ranh giới `post-commit` trên Workflow A chỉ lộ diện tại tổ hợp duy nhất `(MR4, k = 5)` (gồm 3 mutant `M05_A`, `M11_A`, `P02`). Xác suất để một lượt chạy của `S2` bắn trúng tổ hợp này là:

$$
p_A(X_r) = P(N_{\text{int}} = 1) \cdot P(M_r = \text{MR4} \mid N_{\text{int}} = 1) \cdot P(K_r = 5 \mid X_r) = \frac{1}{3} \times \frac{1}{4} \times \frac{1}{|\mathcal{K}(X_r)|}
$$

Vì tập 50 đầu vào đánh giá của Workflow A được tạo cân bằng 25 mẫu `has_dependents = True` ($|\mathcal{K}(X_r)| = 5$) và 25 mẫu `has_dependents = False` ($|\mathcal{K}(X_r)| = 4$), xác suất trúng đích trên mỗi lượt chạy chỉ vỏn vẹn từ **$1.67\%$ đến $2.08\%$**:

$$
p_A(X_r) = \begin{cases} \dfrac{1}{3 \times 4 \times 5} = \dfrac{1}{60} \approx 1.67\%, & \text{nếu } \text{has\_dependents} = \text{True} \\[8pt] \dfrac{1}{3 \times 4 \times 4} = \dfrac{1}{48} \approx 2.08\%, & \text{nếu } \text{has\_dependents} = \text{False} \end{cases}
$$

Tính trung bình gộp trên phân phối đều của $X_r$, mỗi lượt thử độc lập của `S2` là một phép thử Bernoulli với xác suất thành công:

$$
\bar{p}_A = \frac{1}{2}\cdot\frac{1}{60} + \frac{1}{2}\cdot\frac{1}{48} = \frac{3}{160} = 0.01875 \quad (1.875\%)
$$

Do đó, số lượt chạy tới khi diệt lỗi $T_A \sim \mathrm{Geometric}(\bar{p}_A)$ mang kỳ vọng và độ lệch chuẩn rất lớn:

$$
\mathbb{E}[T_A] = \frac{1}{\bar{p}_A} = \frac{160}{3} \approx \mathbf{53.33 \text{ lượt}} \quad (\text{nằm trong dải } [48, 60]), \qquad \mathrm{SD}(T_A) = \frac{\sqrt{1 - \bar{p}_A}}{\bar{p}_A} \approx \mathbf{52.83 \text{ lượt}}
$$

Tại các ngưỡng ngân sách CI/CD thực tế, xác suất để `S2` **bỏ lọt** một mutant `(MR4, k = 5)` là $(1 - \bar{p}_A)^c$:
- Tại mốc $c_1 = 10$ runs: xác suất bỏ lọt là $(157/160)^{10} \approx \mathbf{82.76\%}$ (tỷ lệ diệt kỳ vọng chỉ $17.24\%$).
- Tại mốc $c_2 = 25$ runs (nơi `S1` đã chắc chắn diệt `100%` từ lượt `12`!): xác suất `S2` vẫn bỏ lọt là $(157/160)^{25} \approx \mathbf{62.30\%}$.
- Tại mốc $c_3 = 50$ runs: xác suất `S2` vẫn bỏ lọt là $(157/160)^{50} \approx \mathbf{38.81\%}$.
- Thậm chí sau $c_4 = 100$ runs: vẫn còn $(157/160)^{100} \approx \mathbf{15.06\%}$ số hạt giống chưa bắt được lỗi! *(Thực nghiệm 30 seeds ở Chương 6 ghi nhận tỷ lệ diệt tại mốc 100 của `M05_A`/`M11_A`/`P02` là `27/30 = 90.0%`, tức bỏ lọt đúng `10.0%` số seeds, với cực đại kéo dài tới tận lượt `165` — khớp tuyệt đẹp với lý thuyết!)*

Tương tự, trên Workflow B ($|\mathcal{K}(x)| = 3$), lỗi `(MR4, k = 3 [post-commit])` (`M05_B`, `M11_B`) có $p_B = \frac{1}{3}\times\frac{1}{4}\times\frac{1}{3} = \frac{1}{36} \approx 2.78\%$ ($\mathbb{E}[T_B] = 36$ lượt, so với `9` lượt cố định của `S1`), và lỗi thứ tự khóa `M15_A` dưới `MR5` có $p_{\text{MR5}} = \frac{1}{3}\times\frac{1}{4} = \frac{1}{12} \approx 8.33\%$ ($\mathbb{E}[T_{\text{MR5}}] = 12$ lượt). Để cả bộ kiểm thử diệt sạch `34/34` mutant, `S2` phải thu thập đủ *mọi* nhãn tổ hợp hiếm trên cả hai quy trình — chính là **hiệu ứng Coupon-Collector không đều (Non-uniform Coupon-Collector Effect)**, nơi thời gian hội tụ toàn cục bị kéo trễ bởi biến cực đại $\max_j T_j$ và giãn nở tuyến tính $\mathbb{E}[T] = 12m = O(m)$ theo chiều dài quy trình $m$.

### 2.2. Công thức Đóng Hình thang của $\mathrm{AUC}_{\text{norm}}$ & Giá trị Trần Lý thuyết `295/300 = 0.983333`

Nếu chỉ so sánh tỷ lệ diệt tại một mốc ngân sách cuối `budget = 300`, một chiến lược phát hiện hết lỗi ở lượt `17` và một chiến lược lê thê tới lượt `165` mới bắt xong lỗi sẽ trông giống hệt nhau (`100%`). Để đo chính xác **tốc độ tích lũy khả năng phát hiện lỗi xuyên suốt ngân sách**, E3 đánh giá đường cong tỷ lệ diệt tại 5 mốc khóa cứng $C = (c_1, c_2, c_3, c_4, c_5) = (10, 25, 50, 100, 300)$ với tổng ngân sách $B = c_5 = 300$.

Với mutant $m$ qua $S$ hạt giống, gọi $\mathrm{RTK}_{m,s} \in \{1, \dots, B\}$ là lượt chạy đầu tiên diệt được $m$ ở hạt giống $s$ (khi $\text{killed}_{m,s} = 1$). Tỷ lệ diệt tích lũy tại mốc $c_k$ là:

$$
\mathrm{kr}_{c_k}(m) = \frac{1}{S} \sum_{s=1}^{S} \mathbb{I}\!\left[\text{killed}_{m,s} = 1 \;\land\; 1 \le \mathrm{RTK}_{m,s} \le c_k\right] \in [0, 1]
$$

Vì $10 < 25 < 50 < 100 < 300$, dãy sự kiện lồng nhau đảm bảo tính **đơn điệu không giảm** trên mọi mutant và mọi đường cong gộp:

$$
0 \le \mathrm{kr}_{10} \le \mathrm{kr}_{25} \le \mathrm{kr}_{50} \le \mathrm{kr}_{100} \le \mathrm{kr}_{300} \le 1
$$

Neo đường cong tại gốc $(x_0, y_0) = (0, 0.0)$ (khi ngân sách bằng `0` lượt chạy thì chưa thể diệt mutant nào), đặt $(x_1, x_2, x_3, x_4, x_5) = (10, 25, 50, 100, 300)$ và $(y_1, y_2, y_3, y_4, y_5) = (\mathrm{kr}_{10}, \mathrm{kr}_{25}, \mathrm{kr}_{50}, \mathrm{kr}_{100}, \mathrm{kr}_{300})$, diện tích chuẩn hóa dưới đường cong theo quy tắc hình thang là:

$$
\mathrm{AUC}_{\text{norm}} = \frac{1}{B} \sum_{i=0}^{4} \frac{y_i + y_{i+1}}{2}(x_{i+1} - x_i)
$$

Thay độ rộng 5 đoạn ngân sách $\Delta x = (10 - 0,\; 25 - 10,\; 50 - 25,\; 100 - 50,\; 300 - 100) = (10, 15, 25, 50, 200)$ và $y_0 = 0$ vào tổng trên:

$$
\begin{aligned}
\mathrm{AUC}_{\text{norm}} &= \frac{1}{300}\left[\frac{0 + y_1}{2}\cdot 10 + \frac{y_1 + y_2}{2}\cdot 15 + \frac{y_2 + y_3}{2}\cdot 25 + \frac{y_3 + y_4}{2}\cdot 50 + \frac{y_4 + y_5}{2}\cdot 200\right] \\[6pt]
&= \frac{5y_1 + 7.5y_1 + 7.5y_2 + 12.5y_2 + 12.5y_3 + 25y_3 + 25y_4 + 100y_4 + 100y_5}{300} \\[6pt]
&= \frac{12.5\,\mathrm{kr}_{10} + 20\,\mathrm{kr}_{25} + 37.5\,\mathrm{kr}_{50} + 125\,\mathrm{kr}_{100} + 100\,\mathrm{kr}_{300}}{300}
\end{aligned}
$$

Từ biểu thức đóng này, hai hệ quả toán học quan trọng giải thích trực tiếp các con số xuất hiện lặp lại trong bảng kết quả CSV của E3:

1. **Vì sao giá trị trần lý thuyết là `295/300 = 0.983333` chứ không phải `1.000000`?**
   Khi một mutant bị diệt ngay trong $\le 10$ lượt đầu tiên trên mọi hạt giống ($\mathrm{kr}_{10} = \mathrm{kr}_{25} = \mathrm{kr}_{50} = \mathrm{kr}_{100} = \mathrm{kr}_{300} = 1.0$), đoạn đầu tiên trên lưới mốc đo nối thẳng từ gốc $(0, 0.0)$ lên $(10, 1.0)$, tạo thành một tam giác vuông diện tích $\frac{1}{2} \times 10 \times 1.0 = 5$ (mất đi tam giác góc trái trên diện tích $5$), cộng với hình chữ nhật từ $10$ đến $300$ diện tích $290 \times 1.0 = 290$:

   $$
   \mathrm{AUC}_{\max} = \frac{12.5 + 20 + 37.5 + 125 + 100}{300} = \frac{295}{300} = \frac{59}{60} \approx \mathbf{0.983333}
   $$

   Hoàn toàn tương tự, mọi mutant của `S1` bị diệt tất định trong khoảng lượt `11..25` (như `M05_A`, `M11_A`, `P02` tại lượt `12`; `M21_A` tại lượt `13`; `M15_A` tại lượt `17`, tức $\mathrm{kr}_{10} = 0.0$ và $\mathrm{kr}_{25..300} = 1.0$) đều có diện tích chính xác tuyệt đối:

   $$
   \mathrm{AUC}_{11..25} = \frac{0 + 20 + 37.5 + 125 + 100}{300} = \frac{282.5}{300} = \frac{113}{120} \approx \mathbf{0.941667}
   $$

2. **Tính tuyến tính chính xác (*Exact Linearity*):**
   Vì $\mathrm{AUC}_{\text{norm}}(\mathbf{y})$ là tổ hợp tuyến tính thuần nhất của $\mathbf{y} = (\mathrm{kr}_{10}, \dots, \mathrm{kr}_{300})$ với tổng trọng số $\frac{295}{300}$, diện tích của đường cong trung bình trên $N = 34$ mutant luôn bằng chính trung bình cộng diện tích của từng mutant (chỉ có thể chênh tối đa `0.0001` khi làm tròn 4 chữ số thập phân ở bước trung gian):

   $$
   \mathrm{AUC}_{\text{norm}}\!\left(\frac{1}{N}\sum_{m=1}^{N}\mathbf{y}^{(m)}\right) = \frac{1}{N}\sum_{m=1}^{N}\mathrm{AUC}_{\text{norm}}\!\left(\mathbf{y}^{(m)}\right)
   $$

### 2.3. Kỷ luật Thống kê Chống *p-hacking*: Giới hạn Đúng $m = 2$ Chỉ số Chính

Một cạm bẫy phổ biến trong thực nghiệm kiểm thử phần mềm là chạy kiểm định giả thuyết trên hàng loạt mốc cắt ngân sách (`kr_10`, `kr_25`, `kr_50`, `kr_100`, `kr_300`, `mean_rtk`, `median_rtk`, `auc_norm`) rồi chọn lọc mốc nào có $p < 0.05$ để tuyên bố chiến thắng (*cherry-picking / p-hacking*). Ngược lại, nếu gộp tất cả 8 chỉ số tương quan chặt với nhau vào hiệu chỉnh bội thì lại làm méo cấu trúc gia đình giả thuyết.

Để khóa chặt tính liêm chính thống kê trước khi chạy dữ liệu đóng băng (`WAVE2_REFREEZE`), E3 quy định:

1. **Chỉ kiểm định suy diễn trên đúng $m = 2$ chỉ số chính đã đăng ký trước:**
   - `kill_rate_300` (`kr_300`): kiểm tra xem khi ngân sách dư dả (`300` runs), tổng số lỗi phát hiện được có khác biệt không.
   - `auc_norm`: kiểm tra xem tốc độ hội tụ khả năng phát hiện lỗi xuyên suốt ngân sách `[0..300]` có khác biệt không.
   Toàn bộ các mốc trung gian `kr_10..kr_100` và chỉ số `runs_to_kill` (áp dụng điểm phạt 301 khi chưa phát hiện nếu chưa diệt) chỉ dùng để mô tả cơ chế, không đưa vào họ kiểm định $p$-value.
2. **Kiểm định cặp phi tham số trên $n = 34$ mutant:**
   - **Wilcoxon signed-rank hai phía** (`wilcoxon_paired` với `alternative="two-sided"`): đối chiếu từng mutant $m_i$ dưới `S1` so với chính mutant $m_i$ dưới `S2`. Khi mọi hiệu số $d_i = x_i - y_i = 0$ (như tại `kill_rate_300` khi cả hai đều đạt `1.0`), hàm trả về an toàn `(W = 0.0, p = 1.0)`.
   - **Độ lớn hiệu ứng phi tham số Vargha–Delaney $\hat{A}_{12}$** (`vargha_delaney_a12`):

     $$
     \hat{A}_{12}(X, Y) = \frac{1}{n^2}\sum_{i=1}^{n}\sum_{j=1}^{n}\left(\mathbb{I}[X_i > Y_j] + 0.5\,\mathbb{I}[X_i = Y_j]\right)
     $$

     đối chiếu với hai ngưỡng khóa cứng trong [`../configs/freeze.yaml`](../../configs/freeze.yaml): ngưỡng hiệu ứng vượt trội `threshold_a12 = 0.64` và ngưỡng xu hướng có hướng `trend_threshold_a12 = 0.56`.
3. **Hiệu chỉnh bội Holm–Bonferroni bậc $m = 2$ (`holm_step_down`):**
   Xếp $p_{(1)} \le p_{(2)}$, tính $\tilde{p}_{(1)} = \min(1,\; 2 \cdot p_{(1)})$ và $\tilde{p}_{(2)} = \min(1,\; \max(\tilde{p}_{(1)},\; 1 \cdot p_{(2)}))$. Vì $p_{\text{raw}}(\text{kill\_rate\_300}) = 1.0$, chỉ số `auc_norm` luôn đứng hạng 1 và phải chịu hệ số nhân phạt nghiêm ngặt nhất $p_{\text{Holm}}(\text{auc\_norm}) = 2 \cdot p_{\text{raw}}(\text{auc\_norm})$.

---

## Chương 3. Chuyển từ Đời thực & Toán sang Mô phỏng bằng Code (Kiến trúc Bottom-Up)

Làm thế nào để biến bài toán so sánh hai chiến lược lập lịch trên 34 mutant, 2 quy trình, 50 đầu vào và 30 hạt giống (tổng cộng hàng chục nghìn lượt thực thi workflow) thành một hệ thống mô phỏng Python chạy chỉ trong vài chục giây, tất định 100% từng bit và dễ hiểu từ dưới lên trên?

Sơ đồ dưới đây thể hiện **kiến trúc 4 tầng Bottom-Up của E3** (các hộp nét đậm màu xanh/cam là **5 file được giải phẫu 100% từng dòng ở Chương 5**; phần nền xám là các mô-đun nền tảng từ E1/E2 mà E3 gọi lên):

```mermaid
flowchart BT
    subgraph Foundation["Tầng Nền tảng Dùng chung (Đã giải phẫu ở E1 & E2)"]
        F1["sut/* + gen/inputs.py + gen/cuts.py<br/>WorkflowA/B, FakeClock, 50 inputs, get_valid_cuts"]
        F2["mr/* + mut/* + base/baselines.py<br/>34 valid mutants, execute_mr_schedule (N3)"]
        F3["exp/schema.py + exp/stats.py<br/>RunRecord 17 cột, rewrite_runs_csv_for_exp,<br/>wilcoxon_paired, vargha_delaney_a12, holm_step_down"]
    end

    subgraph ["5.1. Tầng 1 (Đáy E3) — Sinh Lịch Gián đoạn (gen/)"]
        G1["File 1: gen/schedules.py (272 dòng)<br/>InterruptionSchedule + generate_s1_schedules (S1)<br/>+ generate_s2_schedules (S2 / B3)"]
        G2["File 2: gen/__init__.py (33 dòng)<br/>Facade xuất API thống nhất của gói gen"]
        G1 --> G2
    end

    subgraph ["5.2. Tầng 2 — Trực quan hóa Đường cong (exp/plots.py)"]
        P1["File 3: exp/plots.py ( & , 80 dòng E3)<br/>plot_e3_kill_curve: Đường cong trung bình + dải [min, max] 5 seeds"]
    end

    subgraph ["5.3. Tầng 3 (Đỉnh 1) — Nhạc trưởng Thực nghiệm E3"]
        E3["File 4: exp/e3.py (1143 dòng)<br/>compute_normalized_auc -> _run_schedules_until_kill<br/>-> _aggregate_by_mutant_and_summary -> _compute_e3_stats<br/>-> _run_e3_sensitivity (30 seeds) -> run_e3 (5 seeds)"]
    end

    subgraph ["5.4. Tầng 4 (Đỉnh 2) — Kiểm chứng Thứ hạng Toàn cục"]
        ST["File 5: exp/e3_stress.py (256 dòng)<br/>run_multiseed_ranking: Đối đầu cả 5 cấu hình<br/>MR (S1) vs B3 (S2) vs B4 vs B2 vs B1 trên 30 seeds"]
    end

    F1 --> G1
    G1 --> E3
    P1 --> E3
    F2 --> E3
    F3 --> E3
    G1 --> ST
    F2 --> ST
    F3 --> ST
    E3 -- "import compute_normalized_auc" --> ST
```

### Bảng ánh xạ 1–1 từ Đời thực & Toán sang Code Python của E3

| Khái niệm Đời thực / Toán học | Ký hiệu Toán | Cách hiện thực trong Code Python | File & Hàm chịu trách nhiệm |
| :--- | :---: | :--- | :--- |
| Một kịch bản kiểm thử gián đoạn hoàn chỉnh | $(x, M, C, s_{\text{clk}})$ | Dataclass bất biến `InterruptionSchedule` (`frozen=True`, 10 trường) | [`../gen/schedules.py`](../../gen/schedules.py) (`InterruptionSchedule`) |
| Chiến lược quét phân lớp vòng tròn theo 4 lớp biên | $\mathcal{M} \times \mathcal{C}(x)$ | `generate_s1_schedules(..., active_mrs=("MR1",..,"MR5"))` | [`../gen/schedules.py`](../../gen/schedules.py)  |
| Chiến lược fuzzing bốc điểm cắt & số lần ngắt ngẫu nhiên | $X_r, N_{\text{int}} \in \{1,2,3\}$ | `generate_s2_schedules(..., budget=300, seed=s)` | [`../gen/schedules.py`](../../gen/schedules.py)  |
| Chạy CI/CD dừng ngay khi phát hiện lỗi đầu tiên | $\mathrm{RTK}_{m,s} = \min\{r \le B : \text{kill}\}$ | Vòng lặp `enumerate(schedules, start=1)` thoát sớm ngay khi `res.killed == 1` | [`../exp/e3.py`](../../exp/e3.py) (`_run_schedules_until_kill`) |
| Gán phạt cho mutant sống sót hết ngân sách `300` | $\min(\mathrm{RTK}, B+1) = 301$ | Biểu thức kiểm duyệt phải `r if k == 1 else budget + 1` | [`../exp/e3.py`](../../exp/e3.py) (``, ``, ``) |
| Diện tích chuẩn hóa hình thang neo tại $(0, 0.0)$ | $\mathrm{AUC}_{\text{norm}} \in [0, \frac{295}{300}]$ | `compute_normalized_auc(kill_rates, [10,25,50,100,300], 300)` | [`../exp/e3.py`](../../exp/e3.py)  |
| Kiểm định cặp chống *p-hacking* trên 2 chỉ số chính | Wilcoxon $W$, $\hat{A}_{12}$, Holm ($m=2$) | `_compute_e3_stats` chỉ lặp trên `("kill_rate_300", "auc_norm")` | [`../exp/e3.py`](../../exp/e3.py)  |
| Tái sử dụng kết quả 5 seeds đóng băng khi mở rộng lên 30 seeds | Bộ nhớ đệm $\text{Cache}(S, s, m)$ | Từ điển `cached_by_seed[(strat, seed, spec.mutant_id)] = (killed, rtk)` | [`../exp/e3.py`](../../exp/e3.py) (``, ``) |
| Đồ thị đường cong hội tụ kèm dải dao động hạt giống | $\overline{\mathrm{kr}}(c)$ và $[\min_s, \max_s]$ | `plot_e3_kill_curve` với `ax.fill_between(..., alpha=0.16)` | [`../exp/plots.py`](../../exp/plots.py)  |
| Bất biến trật tự 5 phương pháp E2+E3 trên mọi hạt giống | $\text{MR} = \text{B3} = 34 > \text{B4} > \text{B2} > \text{B1}$ | `run_multiseed_ranking` kiểm tra `strict_kill_rank_holds == 1` trên 30/30 seeds | [`../exp/e3_stress.py`](../../exp/e3_stress.py)  |

---

## Chương 4. Chạy tay 2 Ca Mẫu Sống động (End-to-End Trace kèm Bảng Đối chiếu 5 Seeds)

Dưới đây là **dữ liệu thật 100%** sinh từ [`../configs/freeze.yaml`](../../configs/freeze.yaml) (`base_seed = 20261207`, tập đầu vào đánh giá Workflow A dùng `seed = 20263307`, Workflow B dùng `seed = 20263407`, 5 hạt giống lịch đóng băng `[101, 202, 303, 404, 505]` và 30 hạt giống độ nhạy `101..3030`).

### 4.1. Ca mẫu 1 — Nhóm lỗi `post-commit` dưới `MR4` (`M05_A` & `P02` trên Workflow A): Vì sao `S1` luôn diệt ở đúng `run 12`, còn `S2` trôi dạt `[29, 57, 20, 87, 40]` (max 30-seed `165`)?

#### 1. Giải phẫu cơ chế lỗi trong code của `M05_A` và `P02`

- **`M05_A`** (`_M05AWorkflowA.restore` trong [`../mut/operators.py`](../../mut/operators.py)): Ngay sau khi `restore` nạp lại `op_id` cũ từ khối `"R"`, mutant cố tình xoay khóa mới `self.op_id = f"{self.op_id}_regen_{self.session_seq}"` (biến `"op_A_0000"` thành `"op_A_0000_regen_1"`).
- **`P02`** (`_P02WorkflowA.save` trong [`../mut/patterns.py`](../../mut/patterns.py)): Mô phỏng lỗi thực tế khi app bị đóng ngay sau khi vừa nhấn nút Submit (`if cut_k == 5 and "R" in snap`), làm rơi cờ `effect_committed = False` và xoay khóa biên lai thành `"op_A_0000_post_restart"`.

**Vì sao mọi điểm cắt trước bước 5 (`cut_k ∈ {1, 2, 3, 4}`) và mọi quan hệ `MR1, MR2, MR3, MR5` đều vô hiệu?**
- Trên mẫu đầu vào đầu tiên `in0` của Workflow A (`user_a_0_9301`, hồ sơ `"Hoang Tuan"`, `tuan.hoang.0.36@example.edu`, `has_dependents = True`, 2 người phụ thuộc, tệp `dossier_0_1468.pdf`), lộ trình đầy đủ gồm 5 bước `[1, 2, 3, 4, 5]`.
- Nếu cắt ở `cut_k = 4` (`pre-effect`, ví dụ lượt chạy thứ `11` của `S1`: `s1_A_mr4_s0_r010_in0`), phiên cũ `sut_pre` mới dừng ở bước 4, **chưa ghi gì vào `SubmissionStore`** (`submitted_count = 0`). Sau khi `restore`, phiên mới `sut_post` đổi `op_id` sang `"op_A_0000_regen_1"` rồi chạy nốt bước 5 $\rightarrow$ ghi `rec_0001` với khóa `"op_A_0000_regen_1"`. Khi `MR4` gọi tiếp `sut_post.replay_effect`, chính khóa `"op_A_0000_regen_1"` được gửi lại nên `SubmissionStore.find_by_op_id` khử trùng lặp thành công (`submitted_count = 1` khớp hệt $W(x)$ $\Rightarrow$ `killed = 0`!).
- **Chỉ khi cắt tại đúng `cut_k = 5` (`post-commit`) VÀ chạy `MR4`**:

```mermaid
sequenceDiagram
    participant Pre as sut_pre (seq=0, op_A_0000)
    participant Store as SubmissionStore (chung)
    participant Post as sut_post (seq=1)

    Pre->>Store: Bước 1..5: submit(op_id="op_A_0000", "Hoang Tuan")
    Note over Store: rec_0001 đã lưu bền vững (submitted_count = 1)
    Pre->>Post: save(cut_k=5) -> restore tại ranh giới post-commit (còn 0 bước)
    Note over Post: M05_A đổi op_id = "op_A_0000_regen_1"<br/>(P02 đổi op_id = "op_A_0000_post_restart")
    Note over Store: Nếu chỉ chạy MR1/MR2/MR3/MR5: không gọi replay_effect<br/>Store vẫn có submitted_count = 1 -> 0 lỗi!
    Post->>Store: MR4 gọi replay_effect với op_id mới!
    Note over Store: find_by_op_id("op_A_0000_regen_1") -> None!<br/>Tạo thêm rec_0002 (nộp hồ sơ trùng lần 2!)<br/>submitted_count = 2, submission_ids = ["id_0", "id_1"] -> KILLED!
```

#### 2. Truy vết từng lượt chạy: `S1` (cố định `run 12`) đối đầu `S2` (`seed = 101`, `run 29`)

Hãy xem chính xác danh sách lịch mà hai thuật toán phát ra trên `seed = 101`:

- **Dưới `S1` (`generate_s1_schedules`):** Trên `in0` (`has_dependents = True` $\rightarrow$ đủ 4 lớp cắt `start={1}`, `middle={2,3}`, `pre-effect={4}`, `post-commit={5}`):
  - **Lượt `1..4` (`MR1`)**: `r000` (`k=1`), `r001` (`k=3`), `r002` (`k=4`), `r003` (`k=5`) $\rightarrow$ không gọi `replay_effect` $\rightarrow$ `M05_A` và `P02` sống sót.
  - **Lượt `5..8` (`MR3`)**: `r004` (`k=1`), `r005` (`k=3`), `r006` (`k=4`), `r007` (`k=5`) $\rightarrow$ kiểm tra thiết bị chéo & người dùng lạ $\rightarrow$ sống sót.
  - **Lượt `9..11` (`MR4` tại 3 lớp đầu)**: `r008` (`k=1, start`), `r009` (`k=2, middle`), `r010` (`k=4, pre-effect`) $\rightarrow$ cắt trước commit nên `replay_effect` vẫn dedupe được $\rightarrow$ sống sót.
  - **Lượt `12` (`s1_A_mr4_s0_r011_in0`)**: `MR4` chạm lớp thứ 4 **`post-commit` (`cut_k = 5`)**! `submitted_count` vọt từ `1` lên `2`, `submission_ids` sau chuẩn hóa `N3` lệch `["id_0"]` vs `["id_0", "id_1"]` $\Rightarrow$ **DIỆT NGAY TẠI `runs_to_kill = 12`!** Vì cấu trúc 4 lớp không rỗng của `in0` bất biến với mọi hạt giống, trên **cả 5/5 seeds đóng băng lẫn 30/30 seeds độ nhạy**, `S1` luôn tiêu diệt `M05_A`, `M11_A` và `P02` tại đúng **lượt thứ `12` (`phương sai = 0`)**!
- **Dưới `S2` (`generate_s2_schedules`, `seed = 101`):**
  - Lượt `1` (`s2_A_mr5_sd101_r000_in37`): bốc `MR5 @ k=4` $\rightarrow$ trượt.
  - Lượt `2` (`s2_A_mr2_sd101_r001_in3`): bốc `MR2 @ (2,2,5)` $\rightarrow$ trượt.
  - Lượt `3..11`: bốc liên tiếp `MR2`, `MR3`, `MR1` $\rightarrow$ trượt.
  - Lượt `12` (`s2_A_mr4_sd101_r011_in34`): lần đầu bốc trúng `MR4`, nhưng lại rơi vào `cut_k = 1` (`start`) $\rightarrow$ trượt!
  - Phải chờ mãi tới **lượt `29` (`s2_A_mr4_sd101_r028_in42`)**, `S2` mới tình cờ rút trúng đồng thời `n_int = 1`, `mr_name = "MR4"` và `cut_k = 5` trên `in42`! Còn ở `seed = 404`, `S2` trượt liên tiếp 86 lượt và phải tới **lượt `87` (`s2_A_mr4_sd404_r086_in9`)** mới diệt được!

**Bảng đối chiếu thực tế 5 hạt giống đóng băng ([`../data/runs.csv`](../../data/runs.csv), [`../tables/e3_by_mutant.csv`](../../tables/e3_by_mutant.csv)) & 30 hạt giống độ nhạy ([`../tables/e3_sensitivity_by_mutant.csv`](../../tables/e3_sensitivity_by_mutant.csv)):**

| Mutant (`WF`, Tổ hợp duy nhất bắt lỗi) | Chiến lược | Seed `101` | Seed `202` | Seed `303` | Seed `404` | Seed `505` | `Mean` RTK (`Med`) 5s | `[Min, Max]` 5s / **30s** | `kr@10` | `kr@25` | `kr@50` | **`AUC_norm` (5s / 30s)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`M05_A`** (`A`, `MR4 @ k=5 post-commit`) | **`S1`** | **12** | **12** | **12** | **12** | **12** | **12.00** (`12.0`) | `[12, 12]` / **`[12, 12]`** | `0.0` | **`1.0`** | **`1.0`** | **`0.941667` / `0.941667`** |
| **`M05_A`** (`A`, `MR4 @ k=5 post-commit`) | **`S2`** | 29 | 57 | 20 | **87** | 40 | 46.60 (`40.0`) | `[20, 87]` / **`[2, 165]`** | `0.0` | `0.2` | `0.6` | `0.838333` / `0.815837` |
| **`P02`** (`A`, `MR4 @ k=5 post-commit`) | **`S1`** | **12** | **12** | **12** | **12** | **12** | **12.00** (`12.0`) | `[12, 12]` / **`[12, 12]`** | `0.0` | **`1.0`** | **`1.0`** | **`0.941667` / `0.941667`** |
| **`P02`** (`A`, `MR4 @ k=5 post-commit`) | **`S2`** | 29 | 57 | 20 | **87** | 40 | 46.60 (`40.0`) | `[20, 87]` / **`[2, 165]`** | `0.0` | `0.2` | `0.6` | `0.838333` / `0.815837` |

*(Ghi chú: Mutant `M11_A` có cùng điều kiện kích hoạt `(MR4, k=5)` nên cho dãy số liệu trùng khít 100% với `M05_A` và `P02`. Kiểm tra nhanh công thức hình thang Chương 2 cho `S2` 5 seeds: $\frac{12.5(0) + 20(0.2) + 37.5(0.6) + 125(1.0) + 100(1.0)}{300} = \frac{251.5}{300} = \mathbf{0.838333}$ — khớp tuyệt đối từng chữ số thập phân!)*

---

### 4.2. Ca mẫu 2 — Nhóm lỗi đa điểm cắt `MR2` (`M13_B` & `P06` trên Workflow B): Giải thích trung thực nghịch lý `Median RTK = 2.0 < 2.5` nhưng `S2` thua đậm ở `Mean RTK` (`8.49 vs 5.19`) và `AUC_norm` (`0.9631 vs 0.9762`)

Một báo cáo khoa học chuẩn mực không bao giờ che giấu những điểm mà baseline đối chứng thắng cục bộ. Nếu mở [`../tables/e3.csv`](../../tables/e3.csv), người đọc tinh ý sẽ thấy ngay một con số rất thú vị: **`median_mutant_rtk` của `S2` là `2.00` lượt, thấp hơn mức `2.50` lượt của `S1`** (`pooled_median_rtk` cũng là `2.00` so với `3.00`), thế nhưng **`mean_mutant_rtk` của `S2` lại vọt lên `8.49` lượt (chậm hơn `5.19` của `S1` tới `+63.6%`, và trên 30 seeds là `9.77` vs `5.22`, chậm hơn `+87.2%`)** đồng thời **`AUC_norm` của `S2` thấp hơn hẳn (`0.9631` vs `0.9762`)**.

Ca chạy tay trên hai mutant đa điểm cắt `M13_B` và `P06` của Workflow B giải thích trọn vẹn cơ chế vật lý đằng sau hiện tượng này!

#### 1. Truy vết trạng thái SQLite của `M13_B` và `P06` trên `in0` (Workflow B)

Ở mẫu đầu vào `in0` của Workflow B (`seed = 20263407`), `SQLiteLedger` khởi tạo khách hàng `cust_0_4753` với số dư **`10138.0`**, kho `wh_1` gồm 3 mặt hàng `{item_0_0_188: 53 (giá 182), item_0_1_947: 41 (giá 197), item_0_2_903: 22 (giá 133)}`. Bước 2 đặt mua 3 dòng hàng với tổng tiền `4×182 + 1×133 + 5×197 = 1846.0`.

- **`M13_B`** (`_M13BWorkflowB.save`): Khi phiên đã qua ít nhất 1 lần khôi phục (`self.session_seq >= 1`) mà lại bị `save` thêm lần nữa khi giỏ hàng đã có sản phẩm, mutant nhân đôi danh sách `items` (từ 3 dòng thành 6 dòng) và nhân đôi `total_amount` từ `1846.0` lên **`3692.0`**.
- **`P06`** (`_P06WorkflowB.run_step`): Khi khôi phục lặp từ lần thứ 2 trở đi (`self.session_seq >= 2`) rồi mới chạy bước 3 (`payment`), phiên zombie song song tự động gọi thêm `_commit_payment("op_B_0000_parallel_sess")`, tạo **2 bút toán sổ cái** và trừ tiền 2 lần!

Hãy xem điều gì xảy ra khi `S1` bước vào lượt chạy `MR2` đầu tiên trên Workflow B (**lượt thứ `10`**, sau khi đã quét xong `3` lượt `MR1` + `3` lượt `MR3` + `3` lượt `MR4`):

- **Ở `seed = 303, 404, 505`**: Lượt `10` (`s1_B_mr2_s0_r009_in0`) bắt đầu tại lớp `start` (`k=1`) và bốc ngẫu nhiên điểm cắt thứ hai là `k=2` $\rightarrow$ chuỗi cắt **`(1, 2)` (`start+pre-effect`)**:
  1. Ngắt lần 1 tại `k = 1` (`session_seq = 0`) $\rightarrow$ khôi phục sang `sut_1` (`session_seq = 1`).
  2. `sut_1` chạy bước 2 (nạp giỏ hàng `1846.0`), rồi **ngắt lần 2 tại `k = 2` (ngay trước bước thanh toán!)**:
     - Trên `M13_B`: `sut_1.save(2)` thấy `session_seq == 1 >= 1` nên nhân đôi giỏ hàng lên `3692.0`; `sut_2` (`session_seq = 2`) chạy bước 3 trừ thẳng `3692.0` vào SQLite!
     - Trên `P06`: `sut_2` mang `session_seq == 2 >= 2` chạy bước 3 nên kích hoạt phiên song song trừ `1846.0 × 2 = 3692.0` và ghi 2 bút toán!
  3. **Cả hai bị diệt gọn ngay tại `runs_to_kill = 10`!**
- **Ở `seed = 101, 202`**: Lượt `10` (`s1_B_mr2_s0_r009_in0`) bốc điểm cắt phụ là `k=3` $\rightarrow$ chuỗi cắt **`(1, 3)` (`start+post-commit`)**. Vì bước 3 (`payment`) đã chạy và ghi xong `1846.0` vào SQLite trong `sut_1` (`session_seq = 1`) **trước khi** xảy ra lần cắt thứ hai tại `k = 3`, cả `M13_B` lẫn `P06` đều thoát ở lượt `10` (`0` lỗi)! Nhưng ngay ở **lượt kế tiếp — lượt `11` (`s1_B_mr2_s0_r010_in0`)**, bộ đếm luân phiên `mr2_counter` của `S1` nâng độ dài chuỗi lên `3`, ép lấy toàn bộ tập điểm cắt **`(1, 2, 3)`** $\Rightarrow$ chắc chắn đi qua điểm cắt thứ hai tại `k = 2` trước bước 3 $\Rightarrow$ **diệt gọn 100% tại `runs_to_kill = 11`!**

**Bảng đối chiếu trạng thái SQLite chuẩn hóa `N3` trên `in0` (Workflow B):**

| Trường quan sát trong `Obs` (`N3`) | Trạng thái ban đầu (`seed_state`) | Thế giới chuẩn $W(x)$ | Chuỗi `MR2` cắt tại `(1, 3)` *(lượt 10 ở seed 101)* | Chuỗi `MR2` cắt tại `(1, 2)` trên **`M13_B`** | Chuỗi `MR2` cắt tại `(1, 2)` trên **`P06`** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ledger_count` | `0` | **`1`** | **`1`** *(khớp)* | **`1`** *(1 đơn bị nhân đôi tiền)* | **`2`** *(LỆCH — 2 đơn song song!)* |
| `customer_balance` | `10138.0` | **`8292.0`** *(-1846)* | **`8292.0`** *(khớp)* | **`6446.0`** *(LỆCH — trừ 3692!)* | **`6446.0`** *(LỆCH — trừ 2×1846!)* |
| `inventory_stock` `(188, 947, 903)` | `(53, 41, 22)` | `(49, 36, 21)` | `(49, 36, 21)` *(khớp)* | `(45, 31, 20)` *(LỆCH!)* | `(45, 31, 20)` *(LỆCH!)* |
| `final_order.total_amount` / số dòng `items` | *(chưa có)* | **`1846.0`** / `3` dòng | **`1846.0`** / `3` dòng *(khớp)* | **`3692.0`** / `6` dòng *(LỆCH!)* | `1846.0` / `3` dòng |
| `final_order.confirmed` | *(chưa có)* | **`True`** | **`True`** *(khớp)* | `True` | **`False`** *(LỆCH — đơn zombie chưa confirm!)* |
| **Kết luận so với $W(x)$** | *(trước khi chạy)* | *(mốc chuẩn)* | **`killed = 0`** *(sang lượt 11 `(1,2,3)` bị diệt!)* | **`killed = 1`** (`4` trường lệch) | **`killed = 1`** (`6` trường lệch) |

#### 2. Bảng đối chiếu 5 Seeds của `M13_B`, `P06` và Lời giải cho Nghịch lý `Median` vs. `Mean` / `AUC_norm`

| Mutant (`WF`, Cơ chế lỗi đa gián đoạn `MR2`) | Chiến lược | Seed `101` | Seed `202` | Seed `303` | Seed `404` | Seed `505` | `Mean` RTK (`Med`) 5s | `[Min, Max]` 30s | `kr@10` (5s) | `kr@25` (5s) | **`AUC_norm` (5s)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`M13_B`** (`B`, Nhân đôi `items` ở lần `Save` thứ $\ge 2$ trước bước 3) | **`S1`** | 11 | 11 | 10 | 10 | 10 | 10.40 (`10.0`) | `[10, 11]` | `0.6` | **`1.0`** | `0.966667` |
| **`M13_B`** (`B`, Nhân đôi `items` ở lần `Save` thứ $\ge 2$ trước bước 3) | **`S2`** | 6 | **1** | 5 | 2 | **1** | **3.00** (`2.0`) | `[1, 9]` | **`1.0`** | **`1.0`** | **`0.983333`** |
| **`P06`** (`B`, Phiên song song `session_seq >= 2` trừ tiền kép ở bước 3) | **`S1`** | 11 | 11 | 10 | 10 | 10 | 10.40 (`10.0`) | `[10, 11]` | `0.6` | **`1.0`** | `0.966667` |
| **`P06`** (`B`, Phiên song song `session_seq >= 2` trừ tiền kép ở bước 3) | **`S2`** | 6 | **1** | 5 | 2 | **1** | **3.00** (`2.0`) | `[1, 9]` | **`1.0`** | **`1.0`** | **`0.983333`** |

*(Tại `seed = 202` và `505`, ngay lượt `1`, `S2` bốc trúng `n_int = 2` và cặp điểm cắt lặp `"2,2"` (`pre-effect+pre-effect`) — tức cắt 2 lần liên tiếp ngay sau bước 2 trước bước 3 — nên diệt `M13_B` và `P06` ngay ở `runs_to_kill = 1`!)*

Từ hai ca mẫu 4.1 và 4.2, bức tranh toàn cục hiện ra hoàn toàn minh bạch:

1. **Vì sao `S2` có `Median RTK = 2.00 < 2.50`?**
   - Thứ nhất, `S2` bốc `n_int = rng.randint(1, 3)` nên dành tới **`2/3` (`66.7%`) tổng số lượt chạy cho riêng `MR2`**, giúp 3 mutant chuyên biệt `MR2` (`M13_B`, `P06`, `M21_A`) giảm `RTK` từ `10–13` xuống `1–3`.
   - Thứ hai, trên các mutant mất dữ liệu bước 2–3 dễ bắt (`M01_A2`, `M01_A3`, `M02_A`, `M03_B`, `P01`, `P03`, `P04`), `S1` luôn kiểm tra có trật tự lớp `start` (`k=1`) ở lượt `1` rồi mới diệt chúng ở **lượt `2`** (`middle`/`pre-effect`); còn `S2` có thể bốc ngẫu nhiên trúng `k >= 2` ngay ở **lượt `1`**. Dịch chuyển nhỏ từ `2` xuống `1` trên hơn một nửa số mutant dễ này kéo **trung vị (`Median`)** của `S2` xuống `2.00`, dù cả hai chiến lược đều đạt trần tuyệt đối `kr@10 = 1.0` và `AUC_norm = 0.983333` trên nhóm mutant dễ đó!
2. **Vì sao sự thiên lệch đó lại làm `S2` thua đậm về `Mean RTK` (`8.49` vs `5.19`) và `AUC_norm` (`0.9631` vs `0.9762`)?**
   Vì dồn `2/3` ngân sách cho `MR2`, `S2` bóp nghẹt 4 quan hệ đơn điểm cắt `MR1, MR3, MR4, MR5` xuống chỉ còn **`1/12` (`8.33%`) xác suất mỗi lượt**. Hậu quả là toàn bộ nhóm lỗi danh tính `MR3` (`M04_A`, `M04_B`, `M06_A`, `M06_B`), thứ tự biên `MR5` (`M15_A`) và đặc biệt nhóm lỗi `post-commit` dưới `MR4` (`M05_A`, `M11_A`, `P02`, `M05_B`, `M11_B`) hứng chịu đuôi phân phối hình học kéo dài tới `62–87` lượt (và `165` lượt trên 30 seeds). Đổi 1 lượt tiết kiệm vô thưởng vô phạt (`run 2 -> run 1`) ở nhóm lỗi dễ để gánh rủi ro trễ hàng chục đến hàng trăm lượt ở nhóm lỗi giao dịch hiểm hóc chính là điểm yếu cốt tử của lấy mẫu ngẫu nhiên `S2`!

---
## Chương 5. Giải phẫu 100% Mã nguồn 5 File Cốt lõi của E3 (Theo Thứ tự Bottom-Up Từ Đáy Lên Đỉnh)

Chương này chép lại **các khối mã nguồn nguyên bản (không bỏ sót bất kỳ dòng nào, kể cả dòng trống)** của toàn bộ **5 file / phân vùng mã nguồn cốt lõi** thực thi Thực nghiệm E3 (`179 + 33 + 80 + 770 + 224 = 1.286` dòng code E3, cộng 13 dòng mở đầu ngữ cảnh của `exp/plots.py`), sắp xếp nghiêm ngặt theo **chiều Bottom-Up (từ tầng lá dưới cùng lên tầng điều phối trên đỉnh)**:

1. **Tầng 1 (`gen/schedules.py` $\rightarrow$ `gen/__init__.py`)**: Định nghĩa cấu trúc lịch `InterruptionSchedule` và hai thuật toán đối đầu `generate_s1_schedules` vs `generate_s2_schedules`.
2. **Tầng 2 (`exp/plots.py` — `plot_e3_kill_curve`)**: Biến đường cong 5 mốc và dải 5 seeds thành đồ thị vector PDF/PNG tất định.
3. **Tầng 3 (`exp/e3.py`)**: Lắp ghép Tầng 1 và Tầng 2 (cùng các hàm nền tảng từ E1/E2) để tính `compute_normalized_auc`, chạy dừng sớm, kiểm định 5 seeds đóng băng và 30 seeds độ nhạy.
4. **Tầng 4 (`exp/e3_stress.py`)**: Nhập trực tiếp `compute_normalized_auc` vừa xây ở Tầng 3 cùng hai bộ sinh lịch ở Tầng 1 để kiểm chứng bất biến thứ hạng toàn cục trên cả 5 phương pháp (`MR`, `B3`, `B4`, `B2`, `B1`) qua 30 hạt giống.

---

### 5.1. Tầng 1 (Đáy) — Bộ Sinh Lịch Gián đoạn Phân lớp `S1` và Ngẫu nhiên `S2`/`B3` (`gen/`)

#### File 1: `gen/schedules.py` (272 dòng)

Liên kết nguồn: [`../gen/schedules.py`](../../gen/schedules.py)

##### Phần 1A — Khung dữ liệu bất biến `InterruptionSchedule` & Thứ tự ưu tiên chuẩn 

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
**Giải thích từng dòng :**

- : Docstring mô-đun; bật `from __future__ import annotations`; import `defaultdict` (gom điểm cắt theo lớp), `dataclass` (đóng gói đối tượng lịch bất biến), `random` (chỉ dùng qua thể hiện cục bộ `random.Random(seed)`), kiểu tĩnh `Any`, `Sequence`, và nhập `CutPoint`, `get_valid_cuts` từ tầng nền tảng [`../gen/cuts.py`](../../gen/cuts.py).
- ** (`CANONICAL_CUT_CLASSES`)**: Hằng tuple khóa cứng thứ tự duyệt 4 lớp điểm cắt ngữ nghĩa từ đầu đến cuối quy trình: `"start"` $\rightarrow$ `"middle"` $\rightarrow$ `"pre-effect"` $\rightarrow$ `"post-commit"`.
- ** (`_CANONICAL_MR_ORDER`)**: Hằng tuple khóa cứng thứ tự ưu tiên thực thi các quan hệ / oracle trong một vòng quét của `S1`: `("MR1", "MR3", "MR4", "MR2", "MR5", "B2")`.
- ** (`class InterruptionSchedule`)**: Dataclass bất biến (`frozen=True`) đóng gói trọn vẹn 10 thông tin của một kịch bản chạy đơn lẻ:
  - `schedule_id` : mã định danh duy nhất có nhúng tên chiến lược, workflow, MR, vòng/seed, chỉ số lượt chạy `r` và chỉ số đầu vào `in{inp_idx}` để truy nguyên ngược từ `data/runs.csv`.
  - `strategy` : `"S1"` hoặc `"S2"`.
  - `workflow_id` , `input_idx` , `input_data` : mã quy trình (`"A"`/`"B"`), vị trí `0..49` và payload đầy đủ của đầu vào $x$.
  - `mr_name` : tên quan hệ biến hình cần gọi (`"MR1"`..`"MR5"`, hoặc `"B2"` khi chạy E2).
  - `cut_chain` : `tuple[int, ...]` bất biến lưu một điểm cắt `(k,)` cho đơn gián đoạn hoặc chuỗi `(k1, k2, ...)` cho `MR2`.
  - `cut_class` : nhãn lớp ngữ nghĩa (ví dụ `"post-commit"` hoặc `"start+pre-effect"` khi ghép nhiều điểm cắt).
  - `n_interrupts` : tổng số lần ngắt phiên trong kịch bản.
  - `clock_seed` : hạt giống nguyên dương cấp riêng cho `FakeClock` của kịch bản đó.
- ** (`_ordered_relations`)**: Chuẩn hóa danh sách `active_mrs` truyền vào sao cho luôn tuân theo thứ tự ưu tiên chuẩn `_CANONICAL_MR_ORDER` trước , bất kể người gọi truyền `("MR1", "MR2", "MR3", "MR4", "MR5")` theo thứ tự chữ cái; giữ lại các tên mở rộng (nếu có) ở cuối ; và ném `ValueError` sớm nếu danh sách rỗng .

> [!TIP]
> **Vì sao viết như vậy?**
> Có hai quyết định thiết kế rất đáng học ở  và :
> 1. **Tại sao `_CANONICAL_MR_ORDER` xếp `MR1 -> MR3 -> MR4 -> MR2 -> MR5` thay vì `MR1 -> MR2 -> MR3 -> MR4 -> MR5`?** Trong kiểm thử ngân sách hẹp, các quan hệ đơn điểm cắt kiểm tra dữ liệu/tiến trình cốt lõi (`MR1`), cô lập chủ sở hữu (`MR3`) và chống ghi trùng tác động ngoài (`MR4`) rẻ hơn và nhắm thẳng vào 3 rủi ro nghiệp vụ nghiêm trọng nhất, nên cần được ưu tiên phủ kín 4 lớp biên trước khi chạy chuỗi đa gián đoạn `MR2` (nặng gấp 2–3 lần số thao tác `Save/Restore`) và kiểm tra thứ tự khóa JSON `MR5`.
> 2. **Tại sao dùng `@dataclass(frozen=True)` và `cut_chain: tuple[int, ...]`?** Trong E3, cùng một danh sách `300` đối tượng `InterruptionSchedule` được truyền lặp đi lặp lại qua `34` mutant khác nhau (`exp/e3.py` ). Khóa bất biến `frozen=True` và dùng `tuple` thay cho `list` bảo đảm không một mutant hay oracle nào có thể vô tình sửa đổi (`mutate`) lịch kiểm thử giữa chừng, giữ tính đối xứng cặp 100% giữa các mutant.

##### Phần 1B — Bộ sinh lịch phân lớp vòng tròn `generate_s1_schedules` 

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
**Giải thích từng dòng :**

- : Chữ ký hàm `generate_s1_schedules` nhận `workflow_id`, danh sách `inputs`, ngân sách `budget`, hạt giống `seed`, và `active_mrs` mặc định đủ 5 quan hệ `MR1–MR5`. Kiểm tra biên chặt chẽ: chặn `budget < 0` , trả ngay `[]` khi `budget == 0` , và chặn `inputs` rỗng khi `budget > 0` .
- : Khởi tạo bộ sinh số ngẫu nhiên độc lập `rng = random.Random(seed)` (tách rời 100% khỏi RNG toàn cục), sắp thứ tự `ordered_mrs = ("MR1", "MR3", "MR4", "MR2", "MR5")`, khởi tạo mảng kết quả `schedules`, bộ đếm chẵn/lẻ `mr2_counter = 0` và chỉ số vòng quét toàn tập đầu vào `sweep = 0`.
- : Vòng `while` ngoài cùng lặp cho tới khi đủ `budget` lịch; vòng `for inp_idx, inp` duyệt tuần tự từng đầu vào `0..49`. Ở mỗi đầu vào, gọi `get_valid_cuts(workflow_id, inp)` rồi phân hoạch các `CutPoint` vào từ điển rổ lớp `cuts_by_class[cp.cut_class]`.
- : Hai vòng `for` lồng nhau tạo tích Đề-các `ordered_mrs × CANONICAL_CUT_CLASSES`:
  - : Nếu lớp đang xét không có điểm cắt nào (chính là lớp `"middle"` trên Workflow B vốn chỉ có 3 điểm cắt `start`, `pre-effect`, `post-commit`), lệnh `continue` tự động bỏ qua rổ rỗng mà không lãng phí lượt chạy nào!
  - : Chọn ngẫu nhiên đều 1 điểm cắt đại diện `primary_cp = rng.choice(class_cuts)` trong rổ lớp hiện hành (nếu rổ chỉ có 1 phần tử như `start`, `pre-effect`, `post-commit`, phép chọn hoàn toàn tất định!) và rút `clock_seed` trong `[1, 1_000_000]`.
- ** (Nhánh đa điểm cắt `MR2`)**:
  - : Lọc danh sách `other_cuts` gồm mọi điểm cắt hợp lệ khác `primary_cp.cut_k`.
  - : Luân phiên độ dài chuỗi cắt mong muốn giữa `2` (khi `mr2_counter` chẵn) và `3` (khi `mr2_counter` lẻ), tăng `mr2_counter`, và kẹp `chain_len = min(desired_len, len(valid_cuts))` để an toàn ngay cả trên quy trình ít điểm cắt.
  - : Dùng `rng.sample(other_cuts, k=chain_len - 1)` rút **không hoàn lại** các điểm cắt bổ sung, gộp với `primary_cp`, sắp xếp theo `cut_k` tăng dần $\rightarrow$ tạo chuỗi cắt **tăng ngặt** ($k_1 < k_2$ hoặc $k_1 < k_2 < k_3$), ghép chuỗi nhãn lớp bằng dấu `"+"` (ví dụ `"start+pre-effect"`) và đặt `n_interrupts = len(cut_chain)`.
- ** (Nhánh `B2` và các MR đơn điểm cắt `MR1`, `MR3`, `MR4`, `MR5`)**: Đóng gói tuple 1 phần tử `(primary_cp.cut_k,)`, giữ nguyên `primary_cp.cut_class`; đặt `n_interrupts = 2` cho `B2` (vì `B2` trong E2 thực hiện 2 vòng `Save/Restore` kiểm tra lũy đẳng UI) và `n_interrupts = 1` cho `MR1`, `MR3`, `MR4`, `MR5`.
- : Khởi tạo `InterruptionSchedule` với `schedule_id` chuẩn hóa `s1_{wf}_{mr}_s{sweep}_r{idx:03d}_in{inp_idx}`, nối vào `schedules`, và thoát ngay tức khắc khi `len(schedules) >= budget` . Nếu hết 50 đầu vào mà vẫn chưa chạm `budget` (ví dụ khi `budget > 50 × 20 = 1000`), tăng `sweep += 1`  để quét vòng mới.

> [!TIP]
> **Vì sao viết như vậy?**
> Hãy chú ý hai dòng  (`desired_len = 2 if (mr2_counter % 2 == 0) else 3`) và  (`rng.sample(other_cuts, ...)`): nhờ luân phiên độ dài `2` rồi `3` không hoàn lại, trên Workflow B (`len(valid_cuts) == 3`), nếu lượt `MR2` đầu tiên (độ dài `2`) chẳng may bốc phải cặp `(1, 3)` bỏ qua biên `pre-effect` `k = 2` (như ta vừa thấy tận mắt ở `seed = 101, 202` trong Ca mẫu 4.2!), thì **ngay lượt kế tiếp** `mr2_counter` là số lẻ $\Rightarrow$ `desired_len = 3 = len(valid_cuts)` $\Rightarrow$ `rng.sample` bắt buộc lấy trọn cả 3 điểm cắt **`(1, 2, 3)`**, đảm bảo 100% không một lỗi đa gián đoạn nào thoát qua được lượt thứ hai của `MR2`!

##### Phần 1C — Bộ sinh lịch cắt ngẫu nhiên đều `generate_s2_schedules` cho `S2 / B3` 

[Nguồn hiện hành gen/schedules.py L117–L272](../../gen/schedules.py#L117-L272)


```python
 117:
 118: def generate_s2_schedules(
 119:     workflow_id: str,
 120:     inputs: list[dict[str, Any]],
 121:     budget: int,
 122:     seed: int,
 123:     active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
 124: ) -> list[InterruptionSchedule]:
 125:     """Generate ``budget`` uniformly random-cut schedules (S2 / B3) with 1..3 interruptions."""
 126:     if budget < 0:
 127:         raise ValueError(f"budget must be >= 0, got {budget!r}")
 128:     if budget == 0:
 129:         return []
 130:     if not inputs:
 131:         raise ValueError("inputs must be non-empty when budget > 0")
 132:
 133:     single_cut_mrs = [m for m in ("MR1", "MR3", "MR4", "MR5") if m in active_mrs]
 134:     has_mr2 = "MR2" in active_mrs
 135:     if not single_cut_mrs and not has_mr2:
 136:         raise ValueError("active_mrs must contain at least one of MR1, MR2, MR3, MR4, MR5")
 137:
 138:     rng = random.Random(seed)
 139:     schedules: list[InterruptionSchedule] = []
 140:
 141:     for r in range(budget):
 142:         inp_idx = rng.randrange(len(inputs))
 143:         inp = inputs[inp_idx]
 144:         valid_cuts = get_valid_cuts(workflow_id, inp)
 145:         if single_cut_mrs and has_mr2:
 146:             n_int = rng.randint(1, 3)
 147:         elif single_cut_mrs:
 148:             n_int = 1
 149:         else:
 150:             n_int = rng.randint(2, 3)
 151:         clock_seed = rng.randint(1, 1_000_000)
 152:
 153:         if n_int == 1:
 154:             cp = rng.choice(valid_cuts)
 155:             mr_name = rng.choice(single_cut_mrs)
 156:             cut_chain = (cp.cut_k,)
 157:             cut_class = cp.cut_class
 158:         else:
 159:             mr_name = "MR2"
 160:             chosen = sorted((rng.choice(valid_cuts) for _ in range(n_int)), key=lambda c: c.cut_k)
 161:             cut_chain = tuple(c.cut_k for c in chosen)
 162:             cut_class = "+".join(c.cut_class for c in chosen)
 163:
 164:         schedules.append(
 165:             InterruptionSchedule(
 166:                 schedule_id=f"s2_{workflow_id}_{mr_name.lower()}_sd{seed}_r{r:03d}_in{inp_idx}",
 167:                 strategy="S2",
 168:                 workflow_id=workflow_id,
 169:                 input_idx=inp_idx,
 170:                 input_data=inp,
 171:                 mr_name=mr_name,
 172:                 cut_chain=cut_chain,
 173:                 cut_class=cut_class,
 174:                 n_interrupts=n_int,
 175:                 clock_seed=clock_seed,
 176:             )
 177:         )
 178:
 179:     return schedules
 180:
 181:
 182: def generate_s2_controlled_schedules(
 183:     workflow_id: str,
 184:     inputs: list[dict[str, Any]],
 185:     budget: int,
 186:     seed: int,
 187:     active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
 188: ) -> list[InterruptionSchedule]:
 189:     """Generate controlled random-cut schedules (S2_ctrl) paired 1-to-1 with S1.
 190:
 191:     Every slot matches S1 identically on input, MR relation, distinct interruption
 192:     count, and clock_seed; ONLY cut-point selection changes from class-stratified
 193:     round-robin to uniform random sampling without replacement.
 194:     """
 195:     s1_scheds = generate_s1_schedules(
 196:         workflow_id=workflow_id,
 197:         inputs=inputs,
 198:         budget=budget,
 199:         seed=seed,
 200:         active_mrs=active_mrs,
 201:     )
 202:     cut_rng = random.Random(seed + 700_003)
 203:     controlled: list[InterruptionSchedule] = []
 204:
 205:     for r, s1_sc in enumerate(s1_scheds):
 206:         valid_cuts = get_valid_cuts(workflow_id, s1_sc.input_data)
 207:         if s1_sc.mr_name == "MR2":
 208:             k_count = min(s1_sc.n_interrupts, len(valid_cuts))
 209:             chosen = sorted(cut_rng.sample(valid_cuts, k=k_count), key=lambda c: c.cut_k)
 210:             cut_chain = tuple(c.cut_k for c in chosen)
 211:             cut_class = "+".join(c.cut_class for c in chosen)
 212:         else:
 213:             cp = cut_rng.choice(valid_cuts)
 214:             cut_chain = (cp.cut_k,)
 215:             cut_class = cp.cut_class
 216:
 217:         controlled.append(
 218:             InterruptionSchedule(
 219:                 schedule_id=f"s2ctrl_{workflow_id}_{s1_sc.mr_name.lower()}_sd{seed}_r{r:03d}_in{s1_sc.input_idx}",
 220:                 strategy="S2_ctrl",
 221:                 workflow_id=workflow_id,
 222:                 input_idx=s1_sc.input_idx,
 223:                 input_data=s1_sc.input_data,
 224:                 mr_name=s1_sc.mr_name,
 225:                 cut_chain=cut_chain,
 226:                 cut_class=cut_class,
 227:                 n_interrupts=s1_sc.n_interrupts,
 228:                 clock_seed=s1_sc.clock_seed,
 229:             )
 230:         )
 231:
 232:     return controlled
 233:
 234:
 235: def generate_b5_schedules(
 236:     workflow_id: str,
 237:     inputs: list[dict[str, Any]],
 238:     budget: int,
 239:     seed: int,
 240: ) -> list[InterruptionSchedule]:
 241:     """Generate random-cut interrupted E2E schedules (B5) with 1..3 distinct cuts."""
 242:     if budget < 0:
 243:         raise ValueError(f"budget must be >= 0, got {budget!r}")
 244:     if budget == 0:
 245:         return []
 246:     if not inputs:
 247:         raise ValueError("inputs must be non-empty when budget > 0")
 248:
 249:     rng = random.Random(seed)
 250:     schedules: list[InterruptionSchedule] = []
 251:     for r in range(budget):
 252:         inp_idx = rng.randrange(len(inputs))
 253:         inp = inputs[inp_idx]
 254:         valid_cuts = get_valid_cuts(workflow_id, inp)
 255:         n_int = rng.randint(1, min(3, len(valid_cuts)))
 256:         clock_seed = rng.randint(1, 1_000_000)
 257:         chosen = sorted(rng.sample(valid_cuts, k=n_int), key=lambda c: c.cut_k)
 258:         schedules.append(
 259:             InterruptionSchedule(
 260:                 schedule_id=f"b5_{workflow_id}_sd{seed}_r{r:03d}_in{inp_idx}",
 261:                 strategy="S2",
 262:                 workflow_id=workflow_id,
 263:                 input_idx=inp_idx,
 264:                 input_data=inp,
 265:                 mr_name="B5",
 266:                 cut_chain=tuple(c.cut_k for c in chosen),
 267:                 cut_class="+".join(c.cut_class for c in chosen),
 268:                 n_interrupts=n_int,
 269:                 clock_seed=clock_seed,
 270:             )
 271:         )
 272:     return schedules
```

S2 gốc lấy ngẫu nhiên cả chỉ số đầu vào, MR và số lần ngắt 1–3. Chuỗi nhiều lần ngắt có thể lặp điểm cắt. Vì khác đồng thời nhiều yếu tố với S1, thực nghiệm này được giữ dưới nhãn đối chứng không kiểm soát. Không dùng riêng chênh lệch S1/S2 gốc để quy toàn bộ hiệu quả cho phân lớp điểm cắt.

S2_ctrl tạo một slot tương ứng từng slot S1. Nó giữ nguyên `input_idx`, `mr_name`, `n_interrupts` và `clock_seed`, chỉ thay cách lấy điểm cắt bằng lấy mẫu ngẫu nhiên đều. Chuỗi MR2 lấy các điểm phân biệt. Đây là đối chứng kiểm soát dùng để đánh giá riêng cách chọn điểm cắt theo lớp.

Lịch B5 chọn ngẫu nhiên một đầu vào và một đến ba điểm cắt phân biệt, sắp tăng dần. Mỗi slot là kịch bản interrupted E2E có oracle tham chiếu. Nó không phải lịch MR đa quan hệ.

#### File 2: `gen/__init__.py` (33 dòng)

Liên kết nguồn: [`../gen/__init__.py`](../../gen/__init__.py)

[Nguồn hiện hành gen/__init__.py L1–L33](../../gen/__init__.py#L1-L33)


```python
   1: """Deterministic input, cut-point, and interruption schedule generators."""
   2:
   3: from gen.cuts import (
   4:     CutPoint,
   5:     execute_prefix_steps,
   6:     get_step_payload,
   7:     get_valid_cuts,
   8:     steps_for_input,
   9:     total_steps_for_input,
  10:     validate_cuts_against_config,
  11: )
  12: from gen.inputs import generate_inputs
  13: from gen.schedules import (
  14:     CANONICAL_CUT_CLASSES,
  15:     InterruptionSchedule,
  16:     generate_s1_schedules,
  17:     generate_s2_schedules,
  18: )
  19:
  20: __all__ = [
  21:     "CANONICAL_CUT_CLASSES",
  22:     "CutPoint",
  23:     "InterruptionSchedule",
  24:     "execute_prefix_steps",
  25:     "generate_inputs",
  26:     "generate_s1_schedules",
  27:     "generate_s2_schedules",
  28:     "get_step_payload",
  29:     "get_valid_cuts",
  30:     "steps_for_input",
  31:     "total_steps_for_input",
  32:     "validate_cuts_against_config",
  33: ]
```
**Giải thích từng dòng :**

- : Docstring gói `gen` tổng hợp cả 3 trụ cột sinh dữ liệu kiểm thử tất định: đầu vào (`inputs`), điểm cắt (`cuts`) và lịch gián đoạn (`schedules`).
- : Tái xuất (re-export) 7 thành phần quản lý điểm cắt từ [`../gen/cuts.py`](../../gen/cuts.py) (đã giải phẫu ở báo cáo E1).
- : Tái xuất hàm sinh đầu vào có hạt giống `generate_inputs` từ [`../gen/inputs.py`](../../gen/inputs.py) (đã giải phẫu ở báo cáo E1).
- : Tái xuất 4 biểu tượng cốt lõi vừa xây dựng ở File 1 (`CANONICAL_CUT_CLASSES`, `InterruptionSchedule`, `generate_s1_schedules`, `generate_s2_schedules`).
- ** (`__all__`)**: Khai báo tường minh danh sách 12 API công khai của gói `gen` theo thứ tự chữ cái chuẩn để công cụ kiểm tra kiểu tĩnh (linter/type-checker) và các script thực nghiệm truy cập nhất quán.

> [!TIP]
> **Vì sao viết như vậy?**
> Tách gói `gen/` thành 3 tệp nhỏ đơn nhiệm (`inputs.py` chỉ biết sinh payload nghiệp vụ, `cuts.py` chỉ biết quy tắc điểm cắt hợp lệ của workflow, `schedules.py` chỉ biết thuật toán phối hợp đầu vào – điểm cắt – MR theo ngân sách) rồi gom qua mặt tiền `gen/__init__.py` tuân thủ triệt để nguyên lý *Simplicity First & Separation of Concerns*: khi E3 bổ sung chiến lược mới `generate_s2_schedules`, ta không phải sửa một dòng nào trong `gen/inputs.py` hay `gen/cuts.py` của E1!

---

### 5.2. Tầng 2 — Đồ thị Đường cong Kill Rate & Dải Dao động Hạt giống (`exp/plots.py`)

#### File 3: `exp/plots.py` — Phần E3 (`` ngữ cảnh & ``: `plot_e3_kill_curve`, 403 dòng E3)

Liên kết nguồn: [`../exp/plots.py`](../../exp/plots.py) *(Lưu ý: File `exp/plots.py` dài 381 dòng chứa chung hàm vẽ của E2 ở ``, E3 ở ``, và E4 ở ``. Dưới đây là nguyên văn 100% phần mở đầu dùng chung `` và trọn vẹn 80 dòng hàm `plot_e3_kill_curve` `` của E3.)*

##### Phần 3A — Ngữ cảnh Import & Khóa Backend Headless `Agg` 

[Nguồn hiện hành exp/plots.py L1–L13](../../exp/plots.py#L1-L13)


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
```
**Giải thích từng dòng :**

- : Docstring và import kiểu đường dẫn `Path`, kiểu tĩnh `Any`, `Sequence`.
- : Import `matplotlib` và gọi **`matplotlib.use("Agg")` ở  ngay trước khi `import matplotlib.pyplot as plt` ở **, kèm `numpy`. Việc ép backend kết xuất ảnh tĩnh trong bộ nhớ (`Agg`) trước khi nạp `pyplot` đảm bảo lệnh `make e3` chạy mượt mà trên mọi máy chủ CI/Linux/SSH headless không có màn hình GUI hay X11/Cocoa window server.

##### Phần 3B — Hàm vẽ đường cong ngân sách & dải min–max 5 seeds `plot_e3_kill_curve` 

[Nguồn hiện hành exp/plots.py L112–L188](../../exp/plots.py#L112-L188)


```python
 112:     return out_pdf, out_png
 113:
 114:
 115: def plot_e3_kill_curve(
 116:     summary_rows: list[dict[str, Any]],
 117:     seed_curves: dict[str, list[list[float]]],
 118:     checkpoints: Sequence[int],
 119:     out_pdf: Path,
 120:     out_png: Path | None = None,
 121: ) -> tuple[Path, Path]:
 122:     """Render S1 vs. S2 (B3) kill-rate curves across budget checkpoints with 5-seed min-max bands."""
 123:     if out_png is None:
 124:         out_png = out_pdf.with_suffix(".png")
 125:     out_pdf.parent.mkdir(parents=True, exist_ok=True)
 126:     out_png.parent.mkdir(parents=True, exist_ok=True)
 127:
 128:     cp_list = [int(c) for c in checkpoints]
 129:     xs = [0, *cp_list]
 130:
 131:     fig, ax = plt.subplots(figsize=(8.6, 4.5))
 132:     styles: dict[str, tuple[str, str, str, str, tuple[int, int]]] = {
 133:         "S1": ("S1 Stratified", "#1f77b4", "-", "o", (0, 8)),
 134:         "S2_ctrl": ("S2_ctrl (Controlled Random)", "#2ca02c", "-.", "^", (0, -22)),
 135:         "S2": ("S2 / B3 Random Cut", "#d62728", "--", "s", (0, -14)),
 136:     }
 137:
 138:     for row in summary_rows:
 139:         strat = str(row["strategy"])
 140:         name_prefix, color, linestyle, marker, text_offset = styles.get(
 141:             strat,
 142:             (strat, "#333333", "-", "^", (0, 8)),
 143:         )
 144:         ys = [0.0, *[float(row[f"kr_{c}"]) for c in cp_list]]
 145:         curves = [[0.0, *c] for c in seed_curves.get(strat, [])]
 146:         if curves:
 147:             mins = [min(c[i] for c in curves) for i in range(len(xs))]
 148:             maxs = [max(c[i] for c in curves) for i in range(len(xs))]
 149:             ax.fill_between(xs, mins, maxs, color=color, alpha=0.16)
 150:
 151:         label = f"{name_prefix} (AUC = {float(row['auc_norm']):.4f})"
 152:         ax.plot(
 153:             xs,
 154:             ys,
 155:             color=color,
 156:             linestyle=linestyle,
 157:             marker=marker,
 158:             linewidth=2.0,
 159:             markersize=6.0,
 160:             label=label,
 161:         )
 162:
 163:         for idx, c in enumerate(cp_list, start=1):
 164:             if c in (10, 25) and strat in ("S1", "S2"):
 165:                 ax.annotate(
 166:                     f"{ys[idx]:.1%}",
 167:                     (xs[idx], ys[idx]),
 168:                     textcoords="offset points",
 169:                     xytext=text_offset,
 170:                     ha="center",
 171:                     fontsize=7.6,
 172:                     color=color,
 173:                     fontweight="bold",
 174:                 )
 175:
 176:     ax.set_xlim(0, max(xs) + 8)
 177:     ax.set_ylim(0.0, 1.08)
 178:     ax.set_xticks(xs)
 179:     ax.set_xticklabels([str(x) for x in xs], fontsize=9.0)
 180:     ax.set_xlabel("Execution Budget (runs per mutant)", fontsize=10)
 181:     ax.set_ylabel("Mean Mutation Kill Rate (5 seeds)", fontsize=10)
 182:     title_txt = (
 183:         "E3 (RQ3): Kill Rate vs. Budget — S1 vs. S2_ctrl & S2 (B3)"
 184:         if any(str(r["strategy"]) == "S2_ctrl" for r in summary_rows)
 185:         else "E3 (RQ3): Kill Rate vs. Budget — S1 Stratified vs. S2 (B3) Random Cut"
 186:     )
 187:     ax.set_title(title_txt, fontsize=11)
 188:     ax.yaxis.grid(True, linestyle="--", alpha=0.45)
```
**Giải thích từng dòng :**

- : Nhận `summary_rows` (2 dòng tổng hợp `S1` và `S2`), `seed_curves` (từ điển chứa 5 đường cong riêng lẻ của từng hạt giống cho mỗi chiến lược), `checkpoints` (`[10, 25, 50, 100, 300]`), đường dẫn đích `out_pdf` và `out_png` tùy chọn (nếu `None` thì tự suy từ `out_pdf.with_suffix(".png")`). Tự động tạo thư mục cha `figs/` nếu chưa tồn tại.
- : Ép kiểu nguyên cho `cp_list` và chèn gốc `0` vào đầu trục hoành `xs = [0, 10, 25, 50, 100, 300]`.
- : Khởi tạo khung vẽ tỷ lệ bài báo khoa học `8.6 × 4.5` inch và bảng cấu hình hiển thị `styles`:
  - `"S1"`: nhãn `"S1 Stratified"`, xanh lam `#1f77b4`, nét liền `"-"`, điểm tròn `"o"`, độ lệch nhãn chữ `(0, +8)` điểm ảnh phía trên đường cong.
  - `"S2"`: nhãn `"S2 / B3 Random Cut"`, đỏ `#d62728`, nét đứt `"--"`, điểm vuông `"s"`, độ lệch nhãn chữ `(0, -14)` điểm ảnh phía dưới đường cong (giúp in đen trắng vẫn phân biệt rõ nhờ nét liền/đứt và hình dáng marker!).
- : Duyệt từng dòng chiến lược trong `summary_rows`:
  - : Dựng tung độ trung bình `ys = [0.0, kr_10, kr_25, kr_50, kr_100, kr_300]` neo đúng tại `(0, 0.0)`.
  - : Chèn `0.0` vào đầu từng đường cong hạt giống đơn lẻ, tính véc-tơ bao dưới `mins` và bao trên `maxs` tại từng mốc `i`, rồi tô dải băng mờ `ax.fill_between(xs, mins, maxs, color=color, alpha=0.16)` phản ánh trực quan độ biến thiên giữa các hạt giống (dải của `S1` thu về 1 sợi chỉ bằng `0` từ mốc `25` trở đi, trong khi dải đỏ của `S2` phình rộng `[82.4%, 97.1%]` ở mốc `25`!).
- : Nhúng trực tiếp giá trị `AUC = ...` (4 chữ số thập phân) vào chú giải `label` và vẽ đường cong chính dày `2.0pt`.
- : Tại hai mốc ngân sách hẹp quyết định nhất là `c in (10, 25)` , gắn nhãn phần trăm in đậm trực tiếp lên điểm đo (`82.9%` vs `80.6%` tại mốc `10`; `100.0%` vs `90.6%` tại mốc `25`).
- : Căn giới hạn trục `xlim(0, 308)`, `ylim(0.0, 1.08)` (chừa khoảng thoáng trên đỉnh `1.0` cho nhãn `100.0%`), gắn vạch chia đúng tại `xs`, bật lưới gióng mờ nằm dưới đường vẽ (`set_axisbelow(True)`), ẩn khung viền trên/phải và đặt hộp chú giải góc dưới phải.
- : Căn lề gọn `fig.tight_layout`, lưu vector PDF cho `paper/paper.tex` với `metadata={"CreationDate": None}` , lưu ảnh bitmap PNG độ phân giải in ấn `300 DPI` , đóng `fig` giải phóng RAM (`plt.close(fig)`) và trả về cặp đường dẫn.

> [!TIP]
> **Vì sao viết như vậy?**
> Có ba chi tiết kỹ thuật rất tinh tế trong `plot_e3_kill_curve`:
> 1. **Khớp hình học 1–1 với tích phân hình thang**: Phần diện tích nằm dưới đường gấp khúc nối các điểm `(xs, ys)` trên bức hình `figs/e3_kill_curve.pdf` chia cho hình chữ nhật `300 × 1.0` **chính là giá trị `AUC` in trong hộp chú giải** — mắt người đọc nhìn thấy diện tích nào thì công thức toán ở Chương 2 đo đúng diện tích đó!
> 2. **Dùng dải bao `[min, max]` thay vì `mean ± std`**: Vì tỷ lệ diệt bị chặn cứng trong `[0, 1]`, vẽ `mean + std` tại vùng gần `1.0` sẽ vọt giả tạo lên trên `100%` (phi vật lý). Dải `[min, max]` trên 5 seeds luôn nằm gọn trong `[0, 1]` và phô bày trung thực kịch bản xấu nhất của `S2`.
> 3. **Xóa `CreationDate` trong PDF (`metadata={"CreationDate": None}` ở )**: Mặc định Matplotlib nhúng giờ hệ thống lúc xuất file vào header PDF, khiến mỗi lần chạy `make e3` lại làm bẩn `git diff` dù hình vẽ không đổi. Tắt `CreationDate` giúp file PDF tái lập tất định hơn.

---
### 5.3. Tầng 3 (Đỉnh 1) — Nhạc trưởng Thực nghiệm E3: 5 Seeds Đóng băng & 30 Seeds Độ nhạy (`exp/e3.py`)

#### File 4: `exp/e3.py` (1153 dòng)

Liên kết nguồn: [`../exp/e3.py`](../../exp/e3.py)

Ở Tầng 3 này, toàn bộ các viên gạch vừa giải phẫu ở Tầng 1 (`InterruptionSchedule`, `generate_s1_schedules`, `generate_s2_schedules`) và Tầng 2 (`plot_e3_kill_curve`), cùng các mô-đun nền tảng từ E1/E2 (`execute_mr_schedule`, `RunRecord`, `rewrite_runs_csv_for_exp`, `wilcoxon_paired`, `vargha_delaney_a12`, `holm_step_down`, `validate_cuts_against_config`, `generate_inputs`, `screen_all_mutants`) được lắp ráp theo đúng trình tự **Bottom-Up ngay bên trong file**: từ hằng lược đồ cột  $\rightarrow$ hàm toán học `compute_normalized_auc`  $\rightarrow$ vòng lặp dừng sớm `_run_schedules_until_kill`  $\rightarrow$ bộ gom đường cong `_aggregate_by_mutant_and_summary`  $\rightarrow$ bộ kiểm định thống kê `_compute_e3_stats`  $\rightarrow$ bộ kiểm định độ nhạy 30 seeds `_run_e3_sensitivity`  $\rightarrow$ nhạc trưởng `run_e3` và CLI `main` .

##### Phần 4A — Khai báo Import, Chiến lược `E3_STRATEGIES` & 5 Khung Cột CSV 

[Nguồn hiện hành exp/e3.py L1–L162](../../exp/e3.py#L1-L162)


```python
   1: """Experiment E3 (RQ3): Cut-point selection strategy (S1 stratified vs. S2 / B3 random cut)."""
   2:
   3: from __future__ import annotations
   4:
   5: import argparse
   6: import csv
   7: from pathlib import Path
   8: import statistics
   9: import time
  10: from typing import Any, Sequence
  11:
  12: import yaml
  13:
  14: from base.baselines import execute_mr_schedule
  15: from exp.plots import plot_e3_kill_curve
  16: from exp.schema import RunRecord, rewrite_runs_csv_for_exp
  17: from exp.stats import (
  18:     exact_mcnemar_test,
  19:     holm_step_down,
  20:     paired_diff_bootstrap_ci,
  21:     paired_proportion_diff_ci,
  22:     vargha_delaney_a12,
  23:     wilcoxon_paired,
  24: )
  25: from gen.cuts import validate_cuts_against_config
  26: from gen.inputs import generate_inputs
  27: from gen.schedules import (
  28:     InterruptionSchedule,
  29:     generate_s1_schedules,
  30:     generate_s2_controlled_schedules,
  31:     generate_s2_schedules,
  32: )
  33: from mut.filter import screen_all_mutants
  34:
  35: E3_STRATEGIES: tuple[tuple[str, str], ...] = (
  36:     ("S1", "MR"),
  37:     ("S2", "B3"),
  38: )
  39:
  40: E3_CTRL_STRATEGIES: tuple[tuple[str, str], ...] = (
  41:     ("S1", "MR"),
  42:     ("S2_ctrl", "B3_ctrl"),
  43: )
  44:
  45: E3_COST_COLUMNS: tuple[str, ...] = (
  46:     "strategy",
  47:     "config_label",
  48:     "n_mutants",
  49:     "n_seeds",
  50:     "total_test_checks",
  51:     "total_workflow_executions",
  52:     "total_executed_steps",
  53:     "total_save_ops",
  54:     "total_restore_ops",
  55:     "total_save_restore_ops",
  56:     "total_elapsed_ms",
  57:     "mean_checks_per_mutant_seed",
  58:     "mean_wf_execs_per_check",
  59:     "mean_steps_per_check",
  60:     "mean_save_restore_per_check",
  61:     "mean_rtk_censored",
  62: )
  63:
  64: E3_BY_MUTANT_COLUMNS: tuple[str, ...] = (
  65:     "mutant_id",
  66:     "operator_id",
  67:     "workflow",
  68:     "fault_class",
  69:     "strategy",
  70:     "kr_10",
  71:     "kr_25",
  72:     "kr_50",
  73:     "kr_100",
  74:     "kr_300",
  75:     "auc_norm",
  76:     "median_runs_to_kill",
  77:     "mean_runs_to_kill",
  78:     "min_runs_to_kill",
  79:     "max_runs_to_kill",
  80: )
  81:
  82: E3_SUMMARY_COLUMNS: tuple[str, ...] = (
  83:     "strategy",
  84:     "config_label",
  85:     "n_mutants",
  86:     "n_seeds",
  87:     "budget",
  88:     "kr_10",
  89:     "kr_25",
  90:     "kr_50",
  91:     "kr_100",
  92:     "kr_300",
  93:     "auc_norm",
  94:     "median_mutant_rtk",
  95:     "mean_mutant_rtk",
  96:     "pooled_median_rtk",
  97: )
  98:
  99: E3_SENS_BY_SEED_COLUMNS: tuple[str, ...] = (
 100:     "seed",
 101:     "strategy",
 102:     "config_label",
 103:     "n_mutants",
 104:     "kr_10",
 105:     "kr_25",
 106:     "kr_50",
 107:     "kr_100",
 108:     "kr_300",
 109:     "auc_norm",
 110:     "median_rtk",
 111:     "mean_rtk",
 112: )
 113:
 114: E3_SENS_SUMMARY_COLUMNS: tuple[str, ...] = (
 115:     "strategy",
 116:     "config_label",
 117:     "n_mutants",
 118:     "n_seeds",
 119:     "budget",
 120:     "kr_10",
 121:     "kr_25",
 122:     "kr_50",
 123:     "kr_100",
 124:     "kr_300",
 125:     "auc_norm",
 126:     "seed_auc_std",
 127:     "seed_auc_min",
 128:     "seed_auc_max",
 129:     "seed_auc_iqr",
 130:     "median_mutant_rtk",
 131:     "mean_mutant_rtk",
 132:     "pooled_median_rtk",
 133:     "seed_auc_wins",
 134:     "seed_auc_ties",
 135:     "seed_auc_losses",
 136: )
 137:
 138: E3_STATS_COLUMNS: tuple[str, ...] = (
 139:     "comparison",
 140:     "metric",
 141:     "n_mutants",
 142:     "s1_mean",
 143:     "s2_mean",
 144:     "s1_median",
 145:     "s2_median",
 146:     "diff_mean",
 147:     "ci_low",
 148:     "ci_high",
 149:     "mcnemar_b",
 150:     "mcnemar_c",
 151:     "mcnemar_p",
 152:     "wilcoxon_stat",
 153:     "p_value",
 154:     "p_value_holm",
 155:     "a12",
 156:     "threshold_a12",
 157:     "trend_threshold_a12",
 158:     "meets_a12_threshold",
 159:     "meets_trend_threshold",
 160:     "significant_005",
 161: )
 162:
```

Luồng chính giữ kết quả S1/S2 gốc và thêm S1/S2_ctrl có kiểm soát cho năm và 30 seed. `ctrl_record` được ghi nếu là S2_ctrl hoặc seed chưa thuộc tập chính thức, tránh ghi trùng S1/S2 của năm seed đầu. Log hiện có 3.062 dòng E3, gồm 1.020 dòng mỗi cấu hình MR/B3/B3_ctrl và hai dòng golden. AUC 30 seed của S1/S2_ctrl là 0,9757/0,9707, Holm p=0,0222, A12=0,5467, thể hiện mức tăng nhỏ.

##### Phần 4B — Tiện ích Đọc YAML, Ghi CSV & Hàm Toán học Cốt lõi `compute_normalized_auc` 

[Nguồn hiện hành exp/e3.py L163–L207](../../exp/e3.py#L163-L207)


```python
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
 182: def compute_normalized_auc(
 183:     kill_rates: Sequence[float],
 184:     checkpoints: Sequence[int],
 185:     budget: int,
 186: ) -> float:
 187:     """Compute normalized trapezoidal AUC in [0, 1] anchored at (0, 0.0) up to ``budget``."""
 188:     if len(kill_rates) == 0 or len(kill_rates) != len(checkpoints):
 189:         raise ValueError("kill_rates and checkpoints must be non-empty and equal length")
 190:     if budget <= 0 or int(checkpoints[-1]) != budget:
 191:         raise ValueError(f"Final checkpoint must equal positive budget={budget}, got {checkpoints!r}")
 192:
 193:     xs = [0, *[int(c) for c in checkpoints]]
 194:     ys = [0.0, *[float(v) for v in kill_rates]]
 195:     for idx in range(len(xs) - 1):
 196:         if xs[idx + 1] <= xs[idx]:
 197:             raise ValueError(f"checkpoints must be strictly increasing: {checkpoints!r}")
 198:         if not (0.0 <= ys[idx + 1] <= 1.0):
 199:             raise ValueError(f"kill_rate must be in [0, 1], got {ys[idx + 1]!r}")
 200:
 201:     area = sum(0.5 * (ys[i] + ys[i + 1]) * (xs[i + 1] - xs[i]) for i in range(len(xs) - 1))
 202:     auc = area / float(budget)
 203:     if not (0.0 <= auc <= 1.0):
 204:         raise AssertionError(f"AUC out of [0, 1]: {auc}")
 205:     return auc
 206:
 207:
```
**Giải thích từng dòng :**

- ** (`_load_config`)**: Kiểm tra sự tồn tại của tệp cấu hình YAML, đọc an toàn bằng `yaml.safe_load` (không bao giờ dùng `yaml.load` tránh lỗ hổng thực thi mã tùy ý) và xác nhận cấu trúc gốc là `dict`.
- ** (`_write_csv`)**: Tạo thư mục cha nếu thiếu, mở tệp UTF-8 với `newline=""` chuẩn thư viện `csv`, ghi dòng tiêu đề `columns` và toàn bộ các dòng dữ liệu `rows`.
- ** (`compute_normalized_auc`)**: Hiện thực chính xác công thức hình thang $\mathrm{AUC}_{\text{norm}}$ ở Mục 2.2:
  - : Chặn danh sách rỗng, lệch độ dài giữa `kill_rates` và `checkpoints`, `budget <= 0`, hoặc mốc cuối `checkpoints[-1]` không trùng khít với `budget`.
  - : Neo điểm gốc `(0, 0.0)` vào đầu hai mảng tọa độ `xs` và `ys`.
  - : Duyệt từng đoạn để xác nhận `xs` tăng ngặt ($0 < c_1 < c_2 < \dots < c_5$) và mọi tỷ lệ diệt `ys[idx + 1]` nằm trong đoạn hợp lệ `[0.0, 1.0]`.
  - : Tính tổng diện tích các hình thang `0.5 * (ys[i] + ys[i + 1]) * (xs[i + 1] - xs[i])`, chia chuẩn hóa cho `float(budget)`, kiểm tra hậu điều kiện `0.0 <= auc <= 1.0` và trả về kết quả.

> [!TIP]
> **Vì sao viết như vậy?**
> Việc kiểm tra `int(checkpoints[-1]) != budget` ở  ngăn chặn một lỗi ngầm rất dễ mắc khi cấu hình thực nghiệm: nếu ai đó đổi `budget` trong YAML thành `500` mà quên cập nhật mốc cuối của `checkpoints = [10, 25, 50, 100, 300]`, diện tích tính tới `300` chia cho `500` sẽ làm tụt giả tạo toàn bộ `AUC` xuống tối đa `0.60`. Chốt chặn  ép hàm báo lỗi ngay lập tức nếu lưới mốc đo và ngân sách không khớp nhau.

##### Phần 4C — Động cơ Thực thi Dừng sớm `_run_schedules_until_kill` 

[Nguồn hiện hành exp/e3.py L208–L354](../../exp/e3.py#L208-L354)


```python
 208: def _run_schedules_until_kill_with_cost(
 209:     schedules: Sequence[InterruptionSchedule],
 210:     config_label: str,
 211:     strategy: str,
 212:     workflow_id: str,
 213:     mutant_id: str,
 214:     seed: int,
 215:     norm_level: str,
 216:     noise_level: str,
 217:     backend_factory: Any = None,
 218:     session_factory: Any = None,
 219: ) -> tuple[int, int, RunRecord, dict[str, float]]:
 220:     """Execute ``schedules`` sequentially until first kill, returning cost metrics too."""
 221:     t0 = time.perf_counter()
 222:     tot_wf = 0
 223:     tot_steps = 0
 224:     tot_saves = 0
 225:     tot_restores = 0
 226:     if not schedules:
 227:         elapsed_ms = (time.perf_counter() - t0) * 1000.0
 228:         rec = RunRecord(
 229:             exp="E3",
 230:             workflow=workflow_id,
 231:             mutant_id=mutant_id,
 232:             config=config_label,
 233:             strategy=strategy,
 234:             seed=seed,
 235:             schedule_id=f"{strategy.lower()}_{workflow_id}_sd{seed}_empty",
 236:             cut_k="none",
 237:             cut_class="none",
 238:             n_interrupts=0,
 239:             killed=0,
 240:             mr_violated="",
 241:             diff_fields="",
 242:             runs_to_kill=0,
 243:             time_ms=elapsed_ms,
 244:             norm_level=norm_level,
 245:             noise_level=noise_level,
 246:         )
 247:         return 0, 0, rec, {
 248:             "test_checks": 0.0,
 249:             "workflow_executions": 0.0,
 250:             "executed_steps": 0.0,
 251:             "save_ops": 0.0,
 252:             "restore_ops": 0.0,
 253:             "elapsed_ms": elapsed_ms,
 254:         }
 255:
 256:     for run_idx, sched in enumerate(schedules, start=1):
 257:         res = execute_mr_schedule(
 258:             sched,
 259:             backend_factory=backend_factory,
 260:             session_factory=session_factory,
 261:             norm_level=norm_level,
 262:         )
 263:         tot_wf += res.workflow_executions
 264:         tot_steps += res.executed_steps
 265:         tot_saves += res.save_ops
 266:         tot_restores += res.restore_ops
 267:         if res.killed:
 268:             elapsed_ms = (time.perf_counter() - t0) * 1000.0
 269:             rec = RunRecord(
 270:                 exp="E3",
 271:                 workflow=workflow_id,
 272:                 mutant_id=mutant_id,
 273:                 config=config_label,
 274:                 strategy=strategy,
 275:                 seed=seed,
 276:                 schedule_id=sched.schedule_id,
 277:                 cut_k=",".join(str(k) for k in sched.cut_chain),
 278:                 cut_class=sched.cut_class,
 279:                 n_interrupts=sched.n_interrupts,
 280:                 killed=1,
 281:                 mr_violated=res.mr_violated,
 282:                 diff_fields=";".join(res.diff_fields),
 283:                 runs_to_kill=run_idx,
 284:                 time_ms=elapsed_ms,
 285:                 norm_level=norm_level,
 286:                 noise_level=noise_level,
 287:             )
 288:             return 1, run_idx, rec, {
 289:                 "test_checks": float(run_idx),
 290:                 "workflow_executions": float(tot_wf),
 291:                 "executed_steps": float(tot_steps),
 292:                 "save_ops": float(tot_saves),
 293:                 "restore_ops": float(tot_restores),
 294:                 "elapsed_ms": elapsed_ms,
 295:             }
 296:
 297:     elapsed_ms = (time.perf_counter() - t0) * 1000.0
 298:     last_sched = schedules[-1]
 299:     rec = RunRecord(
 300:         exp="E3",
 301:         workflow=workflow_id,
 302:         mutant_id=mutant_id,
 303:         config=config_label,
 304:         strategy=strategy,
 305:         seed=seed,
 306:         schedule_id=f"{strategy.lower()}_{workflow_id}_sd{seed}_exhausted",
 307:         cut_k=",".join(str(k) for k in last_sched.cut_chain),
 308:         cut_class=last_sched.cut_class,
 309:         n_interrupts=last_sched.n_interrupts,
 310:         killed=0,
 311:         mr_violated="",
 312:         diff_fields="",
 313:         runs_to_kill=0,
 314:         time_ms=elapsed_ms,
 315:         norm_level=norm_level,
 316:         noise_level=noise_level,
 317:     )
 318:     return 0, 0, rec, {
 319:         "test_checks": float(len(schedules)),
 320:         "workflow_executions": float(tot_wf),
 321:         "executed_steps": float(tot_steps),
 322:         "save_ops": float(tot_saves),
 323:         "restore_ops": float(tot_restores),
 324:         "elapsed_ms": elapsed_ms,
 325:     }
 326:
 327:
 328: def _run_schedules_until_kill(
 329:     schedules: Sequence[InterruptionSchedule],
 330:     config_label: str,
 331:     strategy: str,
 332:     workflow_id: str,
 333:     mutant_id: str,
 334:     seed: int,
 335:     norm_level: str,
 336:     noise_level: str,
 337:     backend_factory: Any = None,
 338:     session_factory: Any = None,
 339: ) -> tuple[int, int, RunRecord]:
 340:     k, rtk, rec, _ = _run_schedules_until_kill_with_cost(
 341:         schedules=schedules,
 342:         config_label=config_label,
 343:         strategy=strategy,
 344:         workflow_id=workflow_id,
 345:         mutant_id=mutant_id,
 346:         seed=seed,
 347:         norm_level=norm_level,
 348:         noise_level=noise_level,
 349:         backend_factory=backend_factory,
 350:         session_factory=session_factory,
 351:     )
 352:     return k, rtk, rec
 353:
 354:
```
##### Phần 4D — Tổng hợp Đường cong theo Từng Mutant & Toàn Tập `_aggregate_by_mutant_and_summary` 

[Nguồn hiện hành exp/e3.py L355–L469](../../exp/e3.py#L355-L469)


```python
 355: def _aggregate_by_mutant_and_summary(
 356:     valid_mutants: Sequence[Any],
 357:     outcomes: dict[str, dict[str, list[tuple[int, int]]]],
 358:     checkpoints: Sequence[int],
 359:     n_seeds: int,
 360:     budget: int,
 361:     strategies: Sequence[tuple[str, str]] = E3_STRATEGIES,
 362: ) -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]], dict[str, list[list[float]]]]:
 363:     """Aggregate per-mutant curves, overall summary rows, and per-seed curves for a seed set."""
 364:     by_mutant_rows: list[dict[str, Any]] = []
 365:     by_mutant_lookup: dict[tuple[str, str], dict[str, Any]] = {}
 366:     for spec in valid_mutants:
 367:         mid = spec.mutant_id
 368:         for strat, _ in strategies:
 369:             seed_pairs = outcomes[strat][mid]
 370:             cp_rates_raw: list[float] = []
 371:             for cp in checkpoints:
 372:                 rate = sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_seeds)
 373:                 cp_rates_raw.append(rate)
 374:
 375:             for idx in range(len(cp_rates_raw) - 1):
 376:                 if cp_rates_raw[idx] > cp_rates_raw[idx + 1]:
 377:                     raise AssertionError(
 378:                         f"Non-monotonic kill curve for {mid} ({strat}): {cp_rates_raw}"
 379:                     )
 380:
 381:             auc_raw = compute_normalized_auc(cp_rates_raw, checkpoints, budget)
 382:             censored_rtks = [r if k == 1 else budget + 1 for k, r in seed_pairs]
 383:             mean_rtk_raw = float(statistics.mean(censored_rtks))
 384:
 385:             row = {
 386:                 "mutant_id": mid,
 387:                 "operator_id": spec.operator_id,
 388:                 "workflow": spec.workflow,
 389:                 "fault_class": spec.fault_class,
 390:                 "strategy": strat,
 391:                 "kr_10": round(cp_rates_raw[0], 4),
 392:                 "kr_25": round(cp_rates_raw[1], 4),
 393:                 "kr_50": round(cp_rates_raw[2], 4),
 394:                 "kr_100": round(cp_rates_raw[3], 4),
 395:                 "kr_300": round(cp_rates_raw[4], 4),
 396:                 "auc_norm": round(auc_raw, 6),
 397:                 "median_runs_to_kill": round(float(statistics.median(censored_rtks)), 2),
 398:                 "mean_runs_to_kill": round(mean_rtk_raw, 2),
 399:                 "min_runs_to_kill": int(min(censored_rtks)),
 400:                 "max_runs_to_kill": int(max(censored_rtks)),
 401:                 "_kr_raw": dict(zip(checkpoints, cp_rates_raw)),
 402:                 "_auc_raw": auc_raw,
 403:                 "_mean_rtk_raw": mean_rtk_raw,
 404:             }
 405:             by_mutant_rows.append(row)
 406:             by_mutant_lookup[(strat, mid)] = row
 407:
 408:     summary_rows: list[dict[str, Any]] = []
 409:     seed_curves: dict[str, list[list[float]]] = {}
 410:     n_valid = len(valid_mutants)
 411:
 412:     for strat, cfg_label in strategies:
 413:         strat_rows = [by_mutant_lookup[(strat, m.mutant_id)] for m in valid_mutants]
 414:         mean_cp_rates_raw = [
 415:             float(statistics.mean(r["_kr_raw"][cp] for r in strat_rows))
 416:             for cp in checkpoints
 417:         ]
 418:         for idx in range(len(mean_cp_rates_raw) - 1):
 419:             if mean_cp_rates_raw[idx] > mean_cp_rates_raw[idx + 1]:
 420:                 raise AssertionError(f"Non-monotonic aggregate curve for {strat}: {mean_cp_rates_raw}")
 421:
 422:         auc_agg = round(compute_normalized_auc(mean_cp_rates_raw, checkpoints, budget), 4)
 423:         pooled_rtks = [
 424:             (r if k == 1 else budget + 1)
 425:             for m in valid_mutants
 426:             for k, r in outcomes[strat][m.mutant_id]
 427:         ]
 428:
 429:         summary_rows.append(
 430:             {
 431:                 "strategy": strat,
 432:                 "config_label": cfg_label,
 433:                 "n_mutants": n_valid,
 434:                 "n_seeds": n_seeds,
 435:                 "budget": budget,
 436:                 "kr_10": round(mean_cp_rates_raw[0], 4),
 437:                 "kr_25": round(mean_cp_rates_raw[1], 4),
 438:                 "kr_50": round(mean_cp_rates_raw[2], 4),
 439:                 "kr_100": round(mean_cp_rates_raw[3], 4),
 440:                 "kr_300": round(mean_cp_rates_raw[4], 4),
 441:                 "auc_norm": auc_agg,
 442:                 "median_mutant_rtk": round(float(statistics.median(r["median_runs_to_kill"] for r in strat_rows)), 2),
 443:                 "mean_mutant_rtk": round(float(statistics.mean(pooled_rtks)), 2),
 444:                 "pooled_median_rtk": round(float(statistics.median(pooled_rtks)), 2),
 445:             }
 446:         )
 447:
 448:         per_seed_list: list[list[float]] = []
 449:         for s_idx in range(n_seeds):
 450:             curve = [
 451:                 sum(
 452:                     1.0
 453:                     for m in valid_mutants
 454:                     if outcomes[strat][m.mutant_id][s_idx][0] == 1
 455:                     and 1 <= outcomes[strat][m.mutant_id][s_idx][1] <= cp
 456:                 )
 457:                 / float(n_valid)
 458:                 for cp in checkpoints
 459:             ]
 460:             per_seed_list.append(curve)
 461:         seed_curves[strat] = per_seed_list
 462:
 463:     return by_mutant_rows, by_mutant_lookup, summary_rows, seed_curves
 464:
 465:
 466: def _format_p(p: float) -> float:
 467:     return round(p, 8) if (p == 0.0 or p >= 1e-6) else float(f"{p:.6e}")
 468:
 469:
```

Tầng thứ nhất tổng hợp tỷ lệ phát hiện và RTK của từng mutant qua các seed. Tầng thứ hai tổng hợp đường cong theo mutant. Tầng thứ ba tạo đường cong theo từng seed để đo độ phân tán. AUC là diện tích hình thang từ (0,0) đến ngân sách 300, không phải tích phân chính xác trên từng thời điểm phát hiện.

##### Phần 4E — Kiểm định Thống kê Cặp Chống *p-hacking* `_compute_e3_stats` 

[Nguồn hiện hành exp/e3.py L470–L586](../../exp/e3.py#L470-L586)


```python
 470: def _compute_e3_stats(
 471:     valid_mutants: Sequence[Any],
 472:     by_mutant_lookup: dict[tuple[str, str], dict[str, Any]],
 473:     a12_threshold: float,
 474:     a12_trend_threshold: float,
 475:     s1_key: str = "S1",
 476:     s2_key: str = "S2",
 477:     comparison_label: str = "S1 vs S2",
 478:     include_checkpoints: bool = False,
 479:     boot_seed: int = 20261207,
 480: ) -> list[dict[str, Any]]:
 481:     """Compute paired Wilcoxon, A12, paired bootstrap 95% CI, and Holm-adjusted p-values."""
 482:     n_valid = len(valid_mutants)
 483:     metrics: list[tuple[str, list[float], list[float], bool]] = []
 484:     if include_checkpoints:
 485:         for cp in (10, 25, 50, 100):
 486:             metrics.append(
 487:                 (
 488:                     f"kill_rate_{cp}",
 489:                     [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_kr_raw"][cp]) for m in valid_mutants],
 490:                     [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_kr_raw"][cp]) for m in valid_mutants],
 491:                     False,
 492:                 )
 493:             )
 494:     metrics.extend(
 495:         [
 496:             (
 497:                 "kill_rate_300",
 498:                 [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_kr_raw"][300]) for m in valid_mutants],
 499:                 [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_kr_raw"][300]) for m in valid_mutants],
 500:                 True,
 501:             ),
 502:             (
 503:                 "auc_norm",
 504:                 [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_auc_raw"]) for m in valid_mutants],
 505:                 [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_auc_raw"]) for m in valid_mutants],
 506:                 True,
 507:             ),
 508:         ]
 509:     )
 510:     if include_checkpoints:
 511:         metrics.append(
 512:             (
 513:                 "mean_rtk",
 514:                 [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_mean_rtk_raw"]) for m in valid_mutants],
 515:                 [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_mean_rtk_raw"]) for m in valid_mutants],
 516:                 False,
 517:             )
 518:         )
 519:
 520:     raw_stats: list[dict[str, Any]] = []
 521:     primary_indices: list[int] = []
 522:     primary_pvals: list[float] = []
 523:     cp_indices: list[int] = []
 524:     cp_pvals: list[float] = []
 525:
 526:     for idx, (metric_name, v1, v2, is_primary) in enumerate(metrics):
 527:         w_stat, p_val = wilcoxon_paired(v1, v2, alternative="two-sided")
 528:         a12 = vargha_delaney_a12(v1, v2)
 529:         is_binary = all(v in (0.0, 1.0) for v in v1) and all(v in (0.0, 1.0) for v in v2)
 530:         if is_binary:
 531:             diff_m, ci_lo, ci_hi = paired_proportion_diff_ci(v1, v2, confidence=0.95)
 532:             mc_b, mc_c, mc_p = exact_mcnemar_test(v1, v2, alternative="two-sided")
 533:             mc_b_s: Any = mc_b
 534:             mc_c_s: Any = mc_c
 535:             mc_p_s: Any = _format_p(mc_p)
 536:         else:
 537:             diff_m, ci_lo, ci_hi = paired_diff_bootstrap_ci(
 538:                 v1,
 539:                 v2,
 540:                 confidence=0.95,
 541:                 n_boot=5000,
 542:                 seed=boot_seed + idx * 13,
 543:             )
 544:             mc_b_s, mc_c_s, mc_p_s = "", "", ""
 545:
 546:         raw_stats.append(
 547:             {
 548:                 "comparison": comparison_label,
 549:                 "metric": metric_name,
 550:                 "n_mutants": n_valid,
 551:                 "s1_mean": round(float(statistics.mean(v1)), 4),
 552:                 "s2_mean": round(float(statistics.mean(v2)), 4),
 553:                 "s1_median": round(float(statistics.median(v1)), 4),
 554:                 "s2_median": round(float(statistics.median(v2)), 4),
 555:                 "diff_mean": round(diff_m, 4),
 556:                 "ci_low": round(ci_lo, 4),
 557:                 "ci_high": round(ci_hi, 4),
 558:                 "mcnemar_b": mc_b_s,
 559:                 "mcnemar_c": mc_c_s,
 560:                 "mcnemar_p": mc_p_s,
 561:                 "wilcoxon_stat": round(w_stat, 4),
 562:                 "p_value": _format_p(p_val),
 563:                 "a12": round(a12, 4),
 564:                 "threshold_a12": a12_threshold,
 565:                 "trend_threshold_a12": a12_trend_threshold,
 566:                 "meets_a12_threshold": int(a12 >= a12_threshold),
 567:                 "meets_trend_threshold": int(a12 >= a12_trend_threshold),
 568:             }
 569:         )
 570:         if is_primary:
 571:             primary_indices.append(idx)
 572:             primary_pvals.append(p_val)
 573:         else:
 574:             cp_indices.append(idx)
 575:             cp_pvals.append(p_val)
 576:
 577:     for idx, p_adj in zip(primary_indices, holm_step_down(primary_pvals)):
 578:         raw_stats[idx]["p_value_holm"] = _format_p(p_adj)
 579:         raw_stats[idx]["significant_005"] = int(p_adj < 0.05)
 580:     if cp_indices:
 581:         for idx, p_adj in zip(cp_indices, holm_step_down(cp_pvals)):
 582:             raw_stats[idx]["p_value_holm"] = _format_p(p_adj)
 583:             raw_stats[idx]["significant_005"] = int(p_adj < 0.05)
 584:     return raw_stats
 585:
 586:
```

Đơn vị ghép cặp trong bảng thống kê E3 là 34 mutant, với mỗi giá trị được tổng hợp trên tập seed tương ứng. Wilcoxon, A12 và CI được tính trên các vector này. Hai chỉ số chính là kill rate tại 300 và AUC, có họ Holm riêng. Checkpoint phụ và RTK tạo họ riêng khi được bật. Kết quả năm seed chính thức và phân tích 30 seed được phân biệt rõ.

##### Phần 4F — Động cơ Độ nhạy Đa Hạt giống Có Tái sử dụng Bộ đệm `_run_e3_sensitivity` — Nửa đầu: Vòng lặp Chạy & Cache 30 Seeds 

[Nguồn hiện hành exp/e3.py L587–L668](../../exp/e3.py#L587-L668)


```python
 587: def _run_e3_sensitivity(
 588:     valid_mutants: Sequence[Any],
 589:     inputs_by_wf: dict[str, list[dict[str, Any]]],
 590:     cached_by_seed: dict[tuple[str, int, str], tuple[int, int]],
 591:     sens_seeds: Sequence[int],
 592:     checkpoints: Sequence[int],
 593:     budget: int,
 594:     norm_level: str,
 595:     noise_level: str,
 596:     a12_threshold: float,
 597:     a12_trend_threshold: float,
 598: ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
 599:     """Run multi-seed sensitivity (e.g. 30 seeds) reusing cached frozen seeds."""
 600:     sens_outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
 601:         strat: {m.mutant_id: [] for m in valid_mutants}
 602:         for strat, _ in E3_STRATEGIES
 603:     }
 604:     by_seed_rows: list[dict[str, Any]] = []
 605:     seed_aucs_by_strat: dict[str, list[float]] = {strat: [] for strat, _ in E3_STRATEGIES}
 606:     n_valid = len(valid_mutants)
 607:
 608:     for seed in sens_seeds:
 609:         scheds_cache: dict[str, dict[str, list[InterruptionSchedule]]] | None = None
 610:         for strat, cfg_label in E3_STRATEGIES:
 611:             seed_pairs: list[tuple[int, int]] = []
 612:             for spec in valid_mutants:
 613:                 cache_key = (strat, seed, spec.mutant_id)
 614:                 if cache_key in cached_by_seed:
 615:                     k_res, rtk_res = cached_by_seed[cache_key]
 616:                 else:
 617:                     if scheds_cache is None:
 618:                         scheds_cache = {
 619:                             "S1": {
 620:                                 wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed)
 621:                                 for wf in ("A", "B")
 622:                             },
 623:                             "S2": {
 624:                                 wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed)
 625:                                 for wf in ("A", "B")
 626:                             },
 627:                         }
 628:                     bf, sf = spec.make_factories()
 629:                     k_res, rtk_res, _ = _run_schedules_until_kill(
 630:                         schedules=scheds_cache[strat][spec.workflow],
 631:                         config_label=cfg_label,
 632:                         strategy=strat,
 633:                         workflow_id=spec.workflow,
 634:                         mutant_id=spec.mutant_id,
 635:                         seed=seed,
 636:                         norm_level=norm_level,
 637:                         noise_level=noise_level,
 638:                         backend_factory=bf,
 639:                         session_factory=sf,
 640:                     )
 641:                 sens_outcomes[strat][spec.mutant_id].append((k_res, rtk_res))
 642:                 seed_pairs.append((k_res, rtk_res))
 643:
 644:             cp_rates_raw = [
 645:                 sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_valid)
 646:                 for cp in checkpoints
 647:             ]
 648:             auc_seed = round(compute_normalized_auc(cp_rates_raw, checkpoints, budget), 6)
 649:             cp_rates = [round(r, 4) for r in cp_rates_raw]
 650:             seed_aucs_by_strat[strat].append(auc_seed)
 651:             censored = [r if k == 1 else budget + 1 for k, r in seed_pairs]
 652:             by_seed_rows.append(
 653:                 {
 654:                     "seed": seed,
 655:                     "strategy": strat,
 656:                     "config_label": cfg_label,
 657:                     "n_mutants": n_valid,
 658:                     "kr_10": cp_rates[0],
 659:                     "kr_25": cp_rates[1],
 660:                     "kr_50": cp_rates[2],
 661:                     "kr_100": cp_rates[3],
 662:                     "kr_300": cp_rates[4],
 663:                     "auc_norm": auc_seed,
 664:                     "median_rtk": round(float(statistics.median(censored)), 2),
 665:                     "mean_rtk": round(float(statistics.mean(censored)), 2),
 666:                 }
 667:             )
 668:
```
**Giải thích từng dòng :**

- : Khởi tạo cấu trúc gom dữ liệu 30 seeds (`sens_outcomes`, `by_seed_rows` cho bảng 60 dòng `e3_sensitivity_by_seed.csv`, và `seed_aucs_by_strat` lưu 30 giá trị `AUC` từng hạt giống của mỗi chiến lược).
- ** (Vòng lặp hạt giống có khởi tạo trễ *lazy schedule generation* & tra cứu cache)**:
  - : Đặt `scheds_cache = None` ở đầu mỗi hạt giống `seed`.
  - : Kiểm tra khóa `(strat, seed, spec.mutant_id)` trong `cached_by_seed`. Với 5 hạt giống đầu tiên `[101, 202, 303, 404, 505]` vừa chạy ở chặng đóng băng, cả 34 mutant đều trúng cache 100%, nên không tốn thêm dù chỉ 1 mili-giây sinh lịch hay chạy lại SUT!
  - : Chỉ khi gặp 25 hạt giống mở rộng (`606..3030`), lần trượt cache đầu tiên mới khởi tạo `scheds_cache` cho cả `S1` và `S2` trên `("A", "B")` , sau đó dùng lại `scheds_cache` đó cho toàn bộ 34 mutant của hạt giống hiện hành qua `_run_schedules_until_kill` (bỏ qua phần tử thứ 3 `_` là `RunRecord` để giữ sạch `data/runs.csv` chỉ chứa đúng 5 seeds đóng băng!).
- : Ngay sau khi chạy xong 34 mutant trên một cặp `(seed, strat)`, tính tỷ lệ diệt tại 5 mốc `cp_rates`, tính `auc_seed` (6 chữ số thập phân), trung vị và trung bình `RTK` kiểm duyệt phải của hạt giống đó, rồi thêm vào `by_seed_rows`.

##### Phần 4G — Động cơ Độ nhạy `_run_e3_sensitivity` — Nửa sau: Thống kê Độ ổn định Liên Hạt giống SD, IQR & Thắng/Hòa/Thua 

[Nguồn hiện hành exp/e3.py L669–L714](../../exp/e3.py#L669-L714)


```python
 669:     sens_by_mutant, sens_lookup, base_summary, _ = _aggregate_by_mutant_and_summary(
 670:         valid_mutants=valid_mutants,
 671:         outcomes=sens_outcomes,
 672:         checkpoints=checkpoints,
 673:         n_seeds=len(sens_seeds),
 674:         budget=budget,
 675:     )
 676:     sens_stats = _compute_e3_stats(
 677:         valid_mutants=valid_mutants,
 678:         by_mutant_lookup=sens_lookup,
 679:         a12_threshold=a12_threshold,
 680:         a12_trend_threshold=a12_trend_threshold,
 681:     )
 682:
 683:     s1_aucs = seed_aucs_by_strat["S1"]
 684:     s2_aucs = seed_aucs_by_strat["S2"]
 685:     s1_wins = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a > b)
 686:     ties = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a == b)
 687:     s1_losses = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a < b)
 688:
 689:     sens_summary: list[dict[str, Any]] = []
 690:     for row in base_summary:
 691:         strat = row["strategy"]
 692:         aucs = seed_aucs_by_strat[strat]
 693:         if len(aucs) >= 4:
 694:             quants = statistics.quantiles(aucs, n=4, method="inclusive")
 695:             iqr_val = quants[2] - quants[0]
 696:         else:
 697:             iqr_val = max(aucs) - min(aucs)
 698:         wins, losses = (s1_wins, s1_losses) if strat == "S1" else (s1_losses, s1_wins)
 699:         sens_summary.append(
 700:             {
 701:                 **row,
 702:                 "seed_auc_std": round(float(statistics.stdev(aucs)), 6) if len(aucs) > 1 else 0.0,
 703:                 "seed_auc_min": round(float(min(aucs)), 6),
 704:                 "seed_auc_max": round(float(max(aucs)), 6),
 705:                 "seed_auc_iqr": round(float(iqr_val), 6),
 706:                 "seed_auc_wins": wins,
 707:                 "seed_auc_ties": ties,
 708:                 "seed_auc_losses": losses,
 709:             }
 710:         )
 711:
 712:     return sens_summary, sens_by_mutant, by_seed_rows, sens_stats
 713:
 714:
```
**Giải thích từng dòng :**

- : Tái sử dụng trực tiếp hai hàm vừa học ở Phần 4D và Phần 4E (`_aggregate_by_mutant_and_summary` với `n_seeds=30` và `_compute_e3_stats`) để sinh bảng theo mutant 30 seeds và bảng kiểm định thống kê 30 seeds.
- : So đối đầu trực tiếp từng hạt giống `zip(s1_aucs, s2_aucs)` để đếm số hạt giống `S1` thắng (`a > b`: `27`), hòa (`a == b`: `0`) và thua (`a < b`: `3`).
- : Bổ sung các chỉ số đo độ phân tán liên hạt giống vào từng dòng của `base_summary`:
  - : Khi có từ 4 hạt giống trở lên, tính tứ phân vị bằng `statistics.quantiles(aucs, n=4, method="inclusive")` (khớp chuẩn `numpy.percentile(..., method="linear")` / R type 7) rồi lấy `Q3 - Q1` (`quants[2] - quants[0]`) làm khoảng tứ phân vị `IQR`; nếu dưới 4 hạt giống (ví dụ khi test đơn vị truyền 2 seeds), fallback an toàn về `max - min`.
  - : Đảo cặp `(wins, losses)` tương ứng cho dòng `"S1"` (`27, 3`) và dòng `"S2"` (`3, 27`).
  - : Gộp `**row` với độ lệch chuẩn mẫu `statistics.stdev(aucs)` (`0.001221` ở `S1` so với `0.017482` ở `S2`), `min`, `max`, `iqr` và tỷ số `wins/ties/losses`.

> [!TIP]
> **Vì sao viết như vậy?**
> Đo đồng thời cả **độ lệch chuẩn tham số (`seed_auc_std`)** lẫn **khoảng tứ phân vị phi tham số (`seed_auc_iqr`)** và **tỷ số đối đầu nhị phân (`Wins/Ties/Losses`)** ở  giúp kết luận về độ ổn định của `S1` đứng vững trước mọi trường phái phản biện: dù nhìn qua lăng kính phương sai Gauss (`giảm 14.3× SD`), phân vị bền vững không nhạy ngoại lai (`giảm 9.6× IQR`), hay xác suất thắng theo hạt giống (`90.0%` seeds), `S1` đều áp đảo `S2`.

##### Phần 4H — Hàm Điều phối Chính `run_e3` — Nửa đầu: Đọc Freeze, Sàng lọc 34 Mutants, Cổng Golden `B3` & Vòng lặp 5 Seeds 

[Nguồn hiện hành exp/e3.py L715–L813](../../exp/e3.py#L715-L813)


```python
 715: def run_e3(
 716:     config_path: Path,
 717:     runs_out_path: Path,
 718:     tables_dir: Path,
 719:     figs_dir: Path,
 720: ) -> dict[str, Any]:
 721:     """Execute Experiment E3 (RQ3: S1 vs. S2/B3) over 5 seeds x 300 runs/mutant."""
 722:     cfg = _load_config(config_path)
 723:     validate_cuts_against_config(cfg)
 724:
 725:     base_seed = int(cfg["base_seed"])
 726:     budget = int(cfg.get("e3_budget_per_mutant", 300))
 727:     checkpoints = [int(c) for c in cfg.get("e3_checkpoints", [10, 25, 50, 100, 300])]
 728:     if checkpoints != [10, 25, 50, 100, 300]:
 729:         raise ValueError(f"Expected checkpoints [10, 25, 50, 100, 300], got {checkpoints!r}")
 730:     seeds = [int(s) for s in cfg.get("e3_seeds", [101, 202, 303, 404, 505])]
 731:     norm_level = str(cfg.get("default_norm_level", "N3"))
 732:     noise_level = str(cfg.get("default_noise_level", "Z0"))
 733:     stats_cfg = cfg.get("statistics", {})
 734:     a12_threshold = float(stats_cfg.get("a12_threshold", 0.64))
 735:     a12_trend_threshold = float(stats_cfg.get("a12_trend_threshold", 0.56))
 736:
 737:     n_screen = int(cfg.get("e2_screening_inputs", 50))
 738:     n_eval = int(cfg.get("e2_eval_inputs", 50))
 739:     _, valid_mutants = screen_all_mutants(
 740:         n_inputs=n_screen,
 741:         base_seed=base_seed,
 742:         norm_level=norm_level,
 743:     )
 744:
 745:     inputs_by_wf = {
 746:         "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
 747:         "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
 748:     }
 749:
 750:     e3_records: list[RunRecord] = []
 751:
 752:     # Golden sanity check for S2 (B3) on A and B (0 false alarms required)
 753:     for wf in ("A", "B"):
 754:         s2_gold_scheds = generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seeds[0])
 755:         killed_g, _, rec_g = _run_schedules_until_kill(
 756:             schedules=s2_gold_scheds,
 757:             config_label="B3",
 758:             strategy="S2",
 759:             workflow_id=wf,
 760:             mutant_id="",
 761:             seed=seeds[0],
 762:             norm_level=norm_level,
 763:             noise_level=noise_level,
 764:         )
 765:         e3_records.append(rec_g)
 766:         if killed_g != 0:
 767:             raise AssertionError(f"Golden SUT false alarm under S2 (B3) on workflow={wf}: {rec_g}")
 768:
 769:     # outcomes[strategy][mutant_id] -> list of (killed, rtk_raw) across the 5 seeds
 770:     outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
 771:         strat: {m.mutant_id: [] for m in valid_mutants}
 772:         for strat, _ in E3_STRATEGIES
 773:     }
 774:     cached_by_seed: dict[tuple[str, int, str], tuple[int, int]] = {}
 775:
 776:     for seed in seeds:
 777:         scheds_by_strat_wf: dict[str, dict[str, list[InterruptionSchedule]]] = {
 778:             "S1": {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
 779:             "S2": {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
 780:         }
 781:         for strat, cfg_label in E3_STRATEGIES:
 782:             for spec in valid_mutants:
 783:                 bf, sf = spec.make_factories()
 784:                 killed, rtk, rec = _run_schedules_until_kill(
 785:                     schedules=scheds_by_strat_wf[strat][spec.workflow],
 786:                     config_label=cfg_label,
 787:                     strategy=strat,
 788:                     workflow_id=spec.workflow,
 789:                     mutant_id=spec.mutant_id,
 790:                     seed=seed,
 791:                     norm_level=norm_level,
 792:                     noise_level=noise_level,
 793:                     backend_factory=bf,
 794:                     session_factory=sf,
 795:                 )
 796:                 outcomes[strat][spec.mutant_id].append((killed, rtk))
 797:                 cached_by_seed[(strat, seed, spec.mutant_id)] = (killed, rtk)
 798:                 e3_records.append(rec)
 799:
 800:     by_mutant_rows, by_mutant_lookup, summary_rows, seed_curves = _aggregate_by_mutant_and_summary(
 801:         valid_mutants=valid_mutants,
 802:         outcomes=outcomes,
 803:         checkpoints=checkpoints,
 804:         n_seeds=len(seeds),
 805:         budget=budget,
 806:     )
 807:     stats_rows = _compute_e3_stats(
 808:         valid_mutants=valid_mutants,
 809:         by_mutant_lookup=by_mutant_lookup,
 810:         a12_threshold=a12_threshold,
 811:         a12_trend_threshold=a12_trend_threshold,
 812:     )
 813:
```
**Giải thích từng dòng :**

- : Đọc `configs/freeze.yaml`, đối chiếu nhất quán điểm cắt `validate_cuts_against_config(cfg)`, trích xuất toàn bộ tham số khóa cứng (`base_seed=20261207`, `budget=300`, `checkpoints=[10, 25, 50, 100, 300]`, `seeds=[101, 202, 303, 404, 505]`, `norm_level="N3"`, `noise_level="Z0"`, `a12_threshold=0.64`, `a12_trend_threshold=0.56`).  khóa cứng lưới 5 mốc đo khớp tuyệt đối với lược đồ cột `kr_10..kr_300`.
- : Sàng lọc lấy đúng `34` mutant hợp lệ qua `screen_all_mutants` (dùng tập sàng lọc độc lập `+5100/+5200` bên trong `mut/filter.py`), rồi sinh tập `50` đầu vào đánh giá cố định với độ lệch hạt giống `+2100` (Workflow A) và `+2200` (Workflow B) — **dùng chung chính xác tập đầu vào và tập mutant của E2** để nối kết E2–E3 liền mạch.
- ** (Cổng kiểm tra độ sạch Golden SUT dưới `S2 / B3`)**: Sinh `300` lịch `S2` (`seed = 101`) cho cả Workflow A và Workflow B trên bản chuẩn không cấy lỗi (`mutant_id=""`, không truyền factory mutant), ghi **2 bản ghi đầu tiên** vào `e3_records` và kiểm tra `if killed_g != 0: raise AssertionError(...)`.
- ** (Vòng lặp chính 5 Seeds Đóng băng)**:
  - Duyệt 5 hạt giống `101..505`. Ở mỗi hạt giống, sinh trước bộ `300` lịch cho `S1` và `S2` trên `A` và `B` .
  - Duyệt 2 chiến lược $\times$ 34 mutant (`5 × 2 × 34 = 340` lượt đánh giá): khởi tạo factory sạch `bf, sf = spec.make_factories`, gọi `_run_schedules_until_kill`, ghi vào `outcomes`, điền vào bộ nhớ đệm `cached_by_seed`  và nối `rec` vào `e3_records` (tổng cộng `2 + 340 = 3062` dòng `RunRecord`).
- : Gọi `_aggregate_by_mutant_and_summary` và `_compute_e3_stats` cho bộ 5 seeds đóng băng.

##### Phần 4I — Hàm Điều phối Chính `run_e3` — Nửa sau: Xuất 7 Bảng CSV, Vẽ Hình, In Báo cáo `_print_summary` & CLI `main` 

[Nguồn hiện hành exp/e3.py L814–L1153](../../exp/e3.py#L814-L1153)


```python
 814:     sens_seeds = [int(s) for s in cfg.get("e3_sensitivity_seeds", [101 * i for i in range(1, 31)])]
 815:     sens_summary, sens_by_mutant, sens_by_seed, sens_stats = _run_e3_sensitivity(
 816:         valid_mutants=valid_mutants,
 817:         inputs_by_wf=inputs_by_wf,
 818:         cached_by_seed=cached_by_seed,
 819:         sens_seeds=sens_seeds,
 820:         checkpoints=checkpoints,
 821:         budget=budget,
 822:         norm_level=norm_level,
 823:         noise_level=noise_level,
 824:         a12_threshold=a12_threshold,
 825:         a12_trend_threshold=a12_trend_threshold,
 826:     )
 827:
 828:     # Controlled E3 (S1 vs S2_ctrl): exact 1-to-1 matched inputs, MR distribution, n_interrupts, clock_seed
 829:     ctrl_outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
 830:         strat: {m.mutant_id: [] for m in valid_mutants}
 831:         for strat, _ in E3_CTRL_STRATEGIES
 832:     }
 833:     ctrl_cost_totals: dict[str, dict[str, float]] = {
 834:         strat: {
 835:             "test_checks": 0.0,
 836:             "workflow_executions": 0.0,
 837:             "executed_steps": 0.0,
 838:             "save_ops": 0.0,
 839:             "restore_ops": 0.0,
 840:             "elapsed_ms": 0.0,
 841:         }
 842:         for strat in ("S1", "S2_ctrl", "S2")
 843:     }
 844:     ctrl_rtk_cens: dict[str, list[int]] = {"S1": [], "S2_ctrl": [], "S2": []}
 845:     ctrl_by_seed_rows: list[dict[str, Any]] = []
 846:     ctrl_seed_aucs: dict[str, list[float]] = {strat: [] for strat, _ in E3_CTRL_STRATEGIES}
 847:     n_valid = len(valid_mutants)
 848:
 849:     for seed in sens_seeds:
 850:         scheds_ctrl_wf: dict[str, dict[str, list[InterruptionSchedule]]] = {
 851:             "S1": {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
 852:             "S2_ctrl": {wf: generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
 853:             "S2": {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
 854:         }
 855:         for strat, cfg_label in (("S1", "MR"), ("S2_ctrl", "B3_ctrl"), ("S2", "B3")):
 856:             seed_pairs: list[tuple[int, int]] = []
 857:             for spec in valid_mutants:
 858:                 bf, sf = spec.make_factories()
 859:                 k_res, rtk_res, ctrl_record, cdict = _run_schedules_until_kill_with_cost(
 860:                     schedules=scheds_ctrl_wf[strat][spec.workflow],
 861:                     config_label=cfg_label,
 862:                     strategy=strat,
 863:                     workflow_id=spec.workflow,
 864:                     mutant_id=spec.mutant_id,
 865:                     seed=seed,
 866:                     norm_level=norm_level,
 867:                     noise_level=noise_level,
 868:                     backend_factory=bf,
 869:                     session_factory=sf,
 870:                 )
 871:                 if strat == "S2_ctrl" or seed not in seeds:
 872:                     e3_records.append(ctrl_record)
 873:                 for ck in ctrl_cost_totals[strat]:
 874:                     ctrl_cost_totals[strat][ck] += cdict[ck]
 875:                 ctrl_rtk_cens[strat].append(rtk_res if k_res == 1 else (budget + 1))
 876:                 if strat in ("S1", "S2_ctrl"):
 877:                     ctrl_outcomes[strat][spec.mutant_id].append((k_res, rtk_res))
 878:                     seed_pairs.append((k_res, rtk_res))
 879:
 880:             if strat in ("S1", "S2_ctrl"):
 881:                 cp_rates_raw = [
 882:                     sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_valid)
 883:                     for cp in checkpoints
 884:                 ]
 885:                 auc_seed = round(compute_normalized_auc(cp_rates_raw, checkpoints, budget), 6)
 886:                 cp_rates = [round(r, 4) for r in cp_rates_raw]
 887:                 ctrl_seed_aucs[strat].append(auc_seed)
 888:                 censored = [r if k == 1 else budget + 1 for k, r in seed_pairs]
 889:                 ctrl_by_seed_rows.append(
 890:                     {
 891:                         "seed": seed,
 892:                         "strategy": strat,
 893:                         "config_label": cfg_label,
 894:                         "n_mutants": n_valid,
 895:                         "kr_10": cp_rates[0],
 896:                         "kr_25": cp_rates[1],
 897:                         "kr_50": cp_rates[2],
 898:                         "kr_100": cp_rates[3],
 899:                         "kr_300": cp_rates[4],
 900:                         "auc_norm": auc_seed,
 901:                         "median_rtk": round(float(statistics.median(censored)), 2),
 902:                         "mean_rtk": round(float(statistics.mean(censored)), 2),
 903:                     }
 904:                 )
 905:
 906:     # Controlled 5-seed subset (frozen seeds 101..505)
 907:     ctrl_5_outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
 908:         strat: {m.mutant_id: ctrl_outcomes[strat][m.mutant_id][: len(seeds)] for m in valid_mutants}
 909:         for strat, _ in E3_CTRL_STRATEGIES
 910:     }
 911:     _, ctrl_5_lookup, ctrl_5_summary, ctrl_5_curves = _aggregate_by_mutant_and_summary(
 912:         valid_mutants=valid_mutants,
 913:         outcomes=ctrl_5_outcomes,
 914:         checkpoints=checkpoints,
 915:         n_seeds=len(seeds),
 916:         budget=budget,
 917:         strategies=E3_CTRL_STRATEGIES,
 918:     )
 919:     ctrl_5_stats = _compute_e3_stats(
 920:         valid_mutants=valid_mutants,
 921:         by_mutant_lookup=ctrl_5_lookup,
 922:         a12_threshold=a12_threshold,
 923:         a12_trend_threshold=a12_trend_threshold,
 924:         s1_key="S1",
 925:         s2_key="S2_ctrl",
 926:         comparison_label="S1 vs S2_ctrl (5 seeds)",
 927:         include_checkpoints=True,
 928:         boot_seed=base_seed + 3100,
 929:     )
 930:
 931:     # Controlled 30-seed full audit
 932:     ctrl_30_by_mutant, ctrl_30_lookup, ctrl_30_base_summary, _ = _aggregate_by_mutant_and_summary(
 933:         valid_mutants=valid_mutants,
 934:         outcomes=ctrl_outcomes,
 935:         checkpoints=checkpoints,
 936:         n_seeds=len(sens_seeds),
 937:         budget=budget,
 938:         strategies=E3_CTRL_STRATEGIES,
 939:     )
 940:     ctrl_30_stats = _compute_e3_stats(
 941:         valid_mutants=valid_mutants,
 942:         by_mutant_lookup=ctrl_30_lookup,
 943:         a12_threshold=a12_threshold,
 944:         a12_trend_threshold=a12_trend_threshold,
 945:         s1_key="S1",
 946:         s2_key="S2_ctrl",
 947:         comparison_label="S1 vs S2_ctrl (30 seeds)",
 948:         include_checkpoints=True,
 949:         boot_seed=base_seed + 3200,
 950:     )
 951:
 952:     s1_c_aucs = ctrl_seed_aucs["S1"]
 953:     s2c_aucs = ctrl_seed_aucs["S2_ctrl"]
 954:     c_wins = sum(1 for a, b in zip(s1_c_aucs, s2c_aucs) if a > b)
 955:     c_ties = sum(1 for a, b in zip(s1_c_aucs, s2c_aucs) if a == b)
 956:     c_losses = sum(1 for a, b in zip(s1_c_aucs, s2c_aucs) if a < b)
 957:     ctrl_30_summary: list[dict[str, Any]] = []
 958:     for row in ctrl_30_base_summary:
 959:         strat = row["strategy"]
 960:         aucs = ctrl_seed_aucs[strat]
 961:         quants = statistics.quantiles(aucs, n=4, method="inclusive")
 962:         wins, losses = (c_wins, c_losses) if strat == "S1" else (c_losses, c_wins)
 963:         ctrl_30_summary.append(
 964:             {
 965:                 **row,
 966:                 "seed_auc_std": round(float(statistics.stdev(aucs)), 6),
 967:                 "seed_auc_min": round(float(min(aucs)), 6),
 968:                 "seed_auc_max": round(float(max(aucs)), 6),
 969:                 "seed_auc_iqr": round(float(quants[2] - quants[0]), 6),
 970:                 "seed_auc_wins": wins,
 971:                 "seed_auc_ties": c_ties,
 972:                 "seed_auc_losses": losses,
 973:             }
 974:         )
 975:
 976:     e3_cost_rows: list[dict[str, Any]] = []
 977:     for strat, cfg_label in (("S1", "MR"), ("S2_ctrl", "B3_ctrl"), ("S2", "B3")):
 978:         ct = ctrl_cost_totals[strat]
 979:         checks = ct["test_checks"] if ct["test_checks"] > 0 else 1.0
 980:         tot_sr = ct["save_ops"] + ct["restore_ops"]
 981:         e3_cost_rows.append(
 982:             {
 983:                 "strategy": strat,
 984:                 "config_label": cfg_label,
 985:                 "n_mutants": n_valid,
 986:                 "n_seeds": len(sens_seeds),
 987:                 "total_test_checks": int(ct["test_checks"]),
 988:                 "total_workflow_executions": int(ct["workflow_executions"]),
 989:                 "total_executed_steps": int(ct["executed_steps"]),
 990:                 "total_save_ops": int(ct["save_ops"]),
 991:                 "total_restore_ops": int(ct["restore_ops"]),
 992:                 "total_save_restore_ops": int(tot_sr),
 993:                 "total_elapsed_ms": round(ct["elapsed_ms"], 3),
 994:                 "mean_checks_per_mutant_seed": round(ct["test_checks"] / (n_valid * len(sens_seeds)), 2),
 995:                 "mean_wf_execs_per_check": round(ct["workflow_executions"] / checks, 3),
 996:                 "mean_steps_per_check": round(ct["executed_steps"] / checks, 3),
 997:                 "mean_save_restore_per_check": round(tot_sr / checks, 3),
 998:                 "mean_rtk_censored": round(float(statistics.mean(ctrl_rtk_cens[strat])), 2),
 999:             }
1000:         )
1001:
1002:     # Persist outputs idempotently
1003:     rewrite_runs_csv_for_exp(runs_out_path, "E3", e3_records)
1004:
1005:     _write_csv(
1006:         tables_dir / "e3.csv",
1007:         E3_SUMMARY_COLUMNS,
1008:         [[r[c] for c in E3_SUMMARY_COLUMNS] for r in summary_rows],
1009:     )
1010:     _write_csv(
1011:         tables_dir / "e3_by_mutant.csv",
1012:         E3_BY_MUTANT_COLUMNS,
1013:         [[r[c] for c in E3_BY_MUTANT_COLUMNS] for r in by_mutant_rows],
1014:     )
1015:     _write_csv(
1016:         tables_dir / "e3_stats.csv",
1017:         E3_STATS_COLUMNS,
1018:         [[r[c] for c in E3_STATS_COLUMNS] for r in stats_rows],
1019:     )
1020:     _write_csv(
1021:         tables_dir / "e3_sensitivity_30seeds.csv",
1022:         E3_SENS_SUMMARY_COLUMNS,
1023:         [[r[c] for c in E3_SENS_SUMMARY_COLUMNS] for r in sens_summary],
1024:     )
1025:     _write_csv(
1026:         tables_dir / "e3_sensitivity_by_mutant.csv",
1027:         E3_BY_MUTANT_COLUMNS,
1028:         [[r[c] for c in E3_BY_MUTANT_COLUMNS] for r in sens_by_mutant],
1029:     )
1030:     _write_csv(
1031:         tables_dir / "e3_sensitivity_by_seed.csv",
1032:         E3_SENS_BY_SEED_COLUMNS,
1033:         [[r[c] for c in E3_SENS_BY_SEED_COLUMNS] for r in sens_by_seed],
1034:     )
1035:     _write_csv(
1036:         tables_dir / "e3_sensitivity_stats.csv",
1037:         E3_STATS_COLUMNS,
1038:         [[r[c] for c in E3_STATS_COLUMNS] for r in sens_stats],
1039:     )
1040:     _write_csv(
1041:         tables_dir / "e3_controlled_5seeds.csv",
1042:         E3_SUMMARY_COLUMNS,
1043:         [[r[c] for c in E3_SUMMARY_COLUMNS] for r in ctrl_5_summary],
1044:     )
1045:     _write_csv(
1046:         tables_dir / "e3_controlled_30seeds.csv",
1047:         E3_SENS_SUMMARY_COLUMNS,
1048:         [[r[c] for c in E3_SENS_SUMMARY_COLUMNS] for r in ctrl_30_summary],
1049:     )
1050:     _write_csv(
1051:         tables_dir / "e3_controlled_by_mutant.csv",
1052:         E3_BY_MUTANT_COLUMNS,
1053:         [[r[c] for c in E3_BY_MUTANT_COLUMNS] for r in ctrl_30_by_mutant],
1054:     )
1055:     _write_csv(
1056:         tables_dir / "e3_controlled_by_seed.csv",
1057:         E3_SENS_BY_SEED_COLUMNS,
1058:         [[r[c] for c in E3_SENS_BY_SEED_COLUMNS] for r in ctrl_by_seed_rows],
1059:     )
1060:     _write_csv(
1061:         tables_dir / "e3_controlled_stats.csv",
1062:         E3_STATS_COLUMNS,
1063:         [[r[c] for c in E3_STATS_COLUMNS] for r in (ctrl_5_stats + ctrl_30_stats)],
1064:     )
1065:     _write_csv(
1066:         tables_dir / "e3_cost_comparison.csv",
1067:         E3_COST_COLUMNS,
1068:         [[r[c] for c in E3_COST_COLUMNS] for r in e3_cost_rows],
1069:     )
1070:
1071:     s2_ctrl_5_row = next(r for r in ctrl_5_summary if r["strategy"] == "S2_ctrl")
1072:     plot_e3_kill_curve(
1073:         summary_rows=[*summary_rows, s2_ctrl_5_row],
1074:         seed_curves={**seed_curves, "S2_ctrl": ctrl_5_curves["S2_ctrl"]},
1075:         checkpoints=checkpoints,
1076:         out_pdf=figs_dir / "e3_kill_curve.pdf",
1077:         out_png=figs_dir / "e3_kill_curve.png",
1078:     )
1079:
1080:     return {
1081:         "n_valid_mutants": len(valid_mutants),
1082:         "n_seeds": len(seeds),
1083:         "n_sensitivity_seeds": len(sens_seeds),
1084:         "n_records": len(e3_records),
1085:         "summary_rows": summary_rows,
1086:         "by_mutant_rows": by_mutant_rows,
1087:         "stats_rows": stats_rows,
1088:         "sens_summary_rows": sens_summary,
1089:         "sens_by_mutant_rows": sens_by_mutant,
1090:         "sens_by_seed_rows": sens_by_seed,
1091:         "sens_stats_rows": sens_stats,
1092:         "ctrl_5_summary_rows": ctrl_5_summary,
1093:         "ctrl_30_summary_rows": ctrl_30_summary,
1094:         "ctrl_stats_rows": ctrl_5_stats + ctrl_30_stats,
1095:         "e3_cost_rows": e3_cost_rows,
1096:         "seed_curves": seed_curves,
1097:     }
1098:
1099:
1100: def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
1101:     print(
1102:         f"[E3] Completed {result['n_valid_mutants']} mutants x {result['n_seeds']} seeds "
1103:         f"({result['n_records']} run records -> {runs_out_path})"
1104:     )
1105:     print("-" * 108)
1106:     print(
1107:         f"{'Strat':<6} {'Cfg':<4} {'kr@10':>7} {'kr@25':>7} {'kr@50':>7} {'kr@100':>8} "
1108:         f"{'kr@300':>8} {'AUC':>8} {'MedMutRTK':>10} {'PoolMedRTK':>11}"
1109:     )
1110:     print("-" * 108)
1111:     for r in result["summary_rows"]:
1112:         print(
1113:             f"{r['strategy']:<6} {r['config_label']:<4} {r['kr_10']:>7.4f} {r['kr_25']:>7.4f} "
1114:             f"{r['kr_50']:>7.4f} {r['kr_100']:>8.4f} {r['kr_300']:>8.4f} {r['auc_norm']:>8.4f} "
1115:             f"{r['median_mutant_rtk']:>10.2f} {r['pooled_median_rtk']:>11.2f}"
1116:         )
1117:     print("-" * 108)
1118:     print("[E3] Statistical Tests (S1 vs S2, Holm-adjusted over 2 primary metrics):")
1119:     for r in result["stats_rows"]:
1120:         print(
1121:             f"  - {r['metric']:<14}: S1={r['s1_mean']:.4f} vs S2={r['s2_mean']:.4f}, "
1122:             f"W={r['wilcoxon_stat']:.2f}, p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}, "
1123:             f"A12={r['a12']:.4f} (trend>=0.56? {bool(r['meets_trend_threshold'])}, >=0.64? {bool(r['meets_a12_threshold'])})"
1124:         )
1125:     print(f"[E3] {result['n_sensitivity_seeds']}-Seed Sensitivity (S1 vs S2):")
1126:     for r in result["sens_summary_rows"]:
1127:         print(
1128:             f"  - {r['strategy']} ({r['config_label']}): kr@10={r['kr_10']:.4f}, kr@25={r['kr_25']:.4f}, "
1129:             f"kr@300={r['kr_300']:.4f}, AUC={r['auc_norm']:.4f} (std={r['seed_auc_std']:.4f}, "
1130:             f"W/T/L={r['seed_auc_wins']}/{r['seed_auc_ties']}/{r['seed_auc_losses']})"
1131:         )
1132:     for r in result["sens_stats_rows"]:
1133:         print(
1134:             f"  - {r['metric']:<14}: p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}, "
1135:             f"A12={r['a12']:.4f}, sig005={bool(r['significant_005'])}"
1136:         )
1137:     print(f"[E3] Outputs -> {tables_dir}/e3*.csv & {figs_dir}/e3_kill_curve.pdf")
1138:
1139:
1140: def main() -> None:
1141:     parser = argparse.ArgumentParser(description="Run Experiment E3 (RQ3: S1 stratified vs. S2 random cut).")
1142:     parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
1143:     parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
1144:     parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
1145:     parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
1146:     args = parser.parse_args()
1147:
1148:     result = run_e3(args.config, args.out, args.tables_dir, args.figs_dir)
1149:     _print_summary(result, args.out, args.tables_dir, args.figs_dir)
1150:
1151:
1152: if __name__ == "__main__":
1153:     main()
```
### 5.4. Tầng 4 (Đỉnh 2) — Kiểm chứng Bất biến Thứ hạng Đa Hạt giống Toàn cục (`exp/e3_stress.py`)

#### File 5: `exp/e3_stress.py` (256 dòng)

Liên kết nguồn: [`../exp/e3_stress.py`](../../exp/e3_stress.py)

Ở tầng cao nhất của kiến trúc Bottom-Up, `exp/e3_stress.py` nhập trực tiếp hàm `compute_normalized_auc` từ `exp/e3.py` (Tầng 3) và hai bộ sinh lịch `generate_s1_schedules`, `generate_s2_schedules` từ `gen/schedules.py` (Tầng 1), đồng thời kéo thêm hàm đánh giá baseline `evaluate_config_on_target` của E2 để hợp nhất **cả 5 phương pháp của E2 và E3 (`MR`, `B3`, `B4`, `B2`, `B1`)** trên cùng một bảng kiểm chứng 30 hạt giống (`tables/e2_e3_multiseed_ranking.csv`).

##### Phần 5A — Import Liên Tầng (Kế thừa `compute_normalized_auc`), Khung 21 Cột & Helper `_run_schedule_strategy` 

[Nguồn hiện hành exp/e3_stress.py L1–L61](../../exp/e3_stress.py#L1-L61)


```python
   1: """Multi-seed E2/E3 ranking stability stress harness across all seven methods (MR, B3_ctrl, B3, B5, B4, B2, B1)."""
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
  13: from base.baselines import evaluate_config_on_target, execute_mr_schedule
  14: from exp.e3 import compute_normalized_auc
  15: from exp.stats import holm_step_down, vargha_delaney_a12, wilcoxon_paired
  16: from gen.cuts import validate_cuts_against_config
  17: from gen.inputs import generate_inputs
  18: from gen.schedules import generate_s1_schedules, generate_s2_controlled_schedules, generate_s2_schedules
  19: from mut.filter import screen_all_mutants
  20:
  21: MULTISEED_RANKING_COLUMNS: tuple[str, ...] = (
  22:     "seed",
  23:     "mr_killed",
  24:     "mr_kr300",
  25:     "mr_auc",
  26:     "mr_mean_rtk",
  27:     "b3_ctrl_killed",
  28:     "b3_ctrl_auc",
  29:     "b3_killed",
  30:     "b3_kr300",
  31:     "b3_auc",
  32:     "b3_mean_rtk",
  33:     "b5_killed",
  34:     "b5_kr300",
  35:     "b4_killed",
  36:     "b4_kr300",
  37:     "b2_killed",
  38:     "b2_kr300",
  39:     "b1_killed",
  40:     "b1_kr300",
  41:     "a12_mr_vs_b1",
  42:     "a12_mr_vs_b2",
  43:     "a12_mr_vs_b4",
  44:     "p_holm_mr_vs_b2",
  45:     "p_holm_mr_vs_b4",
  46:     "strict_kill_rank_holds",
  47: )
  48:
  49:
  50: def _run_schedule_strategy(
  51:     schedules: list[Any],
  52:     bf: Any,
  53:     sf: Any,
  54:     norm_level: str,
  55: ) -> tuple[int, int]:
  56:     for idx_r, sched in enumerate(schedules, start=1):
  57:         if execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level).killed:
  58:             return 1, idx_r
  59:     return 0, 0
  60:
  61:
```
**Giải thích từng dòng :**

- : Nhập các mô-đun bên dưới. Đặc biệt ** (`from exp.e3 import compute_normalized_auc`)** dùng lại nguyên xi hàm tích phân hình thang chuẩn hóa đã học ở Phần 4B thay vì copy-paste lại công thức.
- ** (`MULTISEED_RANKING_COLUMNS`)**: Lược đồ 21 cột của bảng `tables/e2_e3_multiseed_ranking.csv`, ghi nhận trên mỗi hạt giống `seed`: số mutant bị diệt và tỷ lệ diệt `@300` của cả 5 phương pháp (`MR`, `B3`, `B4`, `B2`, `B1`), riêng `MR` và `B3` có thêm `auc` và `mean_rtk`, kèm 3 cột độ lớn hiệu ứng $\hat{A}_{12}$, 2 cột $p_{\text{Holm}}$ và cờ bất biến thứ hạng `strict_kill_rank_holds`.
- ** (`_run_schedule_strategy`)**: Phiên bản tinh gọn không tạo `RunRecord` của vòng lặp dừng sớm: chạy tuần tự `schedules` từ `idx_r = 1`, trả về `(1, idx_r)` ngay khi diệt lỗi hoặc `(0, 0)` khi hết ngân sách.

##### Phần 5B — Hàm `run_multiseed_ranking` — Nửa đầu: Tiền tính toán `B1` Tất định & Vòng lặp Đánh giá 5 Phương pháp qua 30 Seeds 

[Nguồn hiện hành exp/e3_stress.py L62–L181](../../exp/e3_stress.py#L62-L181)


```python
  62: def run_multiseed_ranking(
  63:     config_path: Path,
  64:     out_csv: Path,
  65:     max_seeds: int | None = None,
  66:     verbose: bool = True,
  67: ) -> list[dict[str, Any]]:
  68:     """Evaluate MR (S1), B3 (S2), B4, B2, and B1 across all sensitivity seeds."""
  69:     with config_path.open("r", encoding="utf-8") as handle:
  70:         cfg = yaml.safe_load(handle)
  71:     validate_cuts_against_config(cfg)
  72:
  73:     base_seed = int(cfg["base_seed"])
  74:     budget = int(cfg.get("e3_budget_per_mutant", 300))
  75:     checkpoints = [int(c) for c in cfg.get("e3_checkpoints", [10, 25, 50, 100, 300])]
  76:     norm_level = str(cfg.get("default_norm_level", "N3"))
  77:     n_screen = int(cfg.get("e2_screening_inputs", 50))
  78:     n_eval = int(cfg.get("e2_eval_inputs", 50))
  79:     seeds = [int(s) for s in cfg.get("e3_sensitivity_seeds", [101 * i for i in range(1, 31)])]
  80:     if max_seeds is not None:
  81:         seeds = seeds[:max_seeds]
  82:
  83:     _, valid_mutants = screen_all_mutants(n_inputs=n_screen, base_seed=base_seed, norm_level=norm_level)
  84:     n_valid = len(valid_mutants)
  85:     inputs_by_wf = {
  86:         "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
  87:         "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
  88:     }
  89:
  90:     # B1 is deterministic across schedule seeds on the fixed evaluation inputs.
  91:     b1_kill_vec: list[float] = []
  92:     for spec in valid_mutants:
  93:         bf, sf = spec.make_factories()
  94:         out_b1 = evaluate_config_on_target(
  95:             config_name="B1",
  96:             workflow_id=spec.workflow,
  97:             inputs=inputs_by_wf[spec.workflow],
  98:             budget=budget,
  99:             seed=base_seed + (2100 if spec.workflow == "A" else 2200),
 100:             backend_factory=bf,
 101:             session_factory=sf,
 102:             norm_level=norm_level,
 103:         )
 104:         b1_kill_vec.append(float(out_b1.killed))
 105:     b1_killed_total = int(sum(b1_kill_vec))
 106:
 107:     rows: list[dict[str, Any]] = []
 108:     for seed in seeds:
 109:         s1_scheds = {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
 110:         s2_ctrl_scheds = {wf: generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
 111:         s2_scheds = {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
 112:
 113:         mr_kills: list[float] = []
 114:         mr_rtks: list[int] = []
 115:         b3_ctrl_kills: list[float] = []
 116:         b3_ctrl_rtks: list[int] = []
 117:         b3_kills: list[float] = []
 118:         b3_rtks: list[int] = []
 119:         b5_kills: list[float] = []
 120:         b4_kills: list[float] = []
 121:         b2_kills: list[float] = []
 122:
 123:         for spec in valid_mutants:
 124:             bf, sf = spec.make_factories()
 125:             wf = spec.workflow
 126:
 127:             k_mr, rtk_mr = _run_schedule_strategy(s1_scheds[wf], bf, sf, norm_level)
 128:             mr_kills.append(float(k_mr))
 129:             mr_rtks.append(rtk_mr if k_mr else budget + 1)
 130:
 131:             k_b3c, rtk_b3c = _run_schedule_strategy(s2_ctrl_scheds[wf], bf, sf, norm_level)
 132:             b3_ctrl_kills.append(float(k_b3c))
 133:             b3_ctrl_rtks.append(rtk_b3c if k_b3c else budget + 1)
 134:
 135:             k_b3, rtk_b3 = _run_schedule_strategy(s2_scheds[wf], bf, sf, norm_level)
 136:             b3_kills.append(float(k_b3))
 137:             b3_rtks.append(rtk_b3 if k_b3 else budget + 1)
 138:
 139:             out_b5 = evaluate_config_on_target(
 140:                 config_name="B5",
 141:                 workflow_id=wf,
 142:                 inputs=inputs_by_wf[wf],
 143:                 budget=budget,
 144:                 seed=seed,
 145:                 backend_factory=bf,
 146:                 session_factory=sf,
 147:                 norm_level=norm_level,
 148:             )
 149:             b5_kills.append(float(out_b5.killed))
 150:
 151:             out_b4 = evaluate_config_on_target(
 152:                 config_name="B4",
 153:                 workflow_id=wf,
 154:                 inputs=inputs_by_wf[wf],
 155:                 budget=budget,
 156:                 seed=seed,
 157:                 backend_factory=bf,
 158:                 session_factory=sf,
 159:                 norm_level=norm_level,
 160:             )
 161:             b4_kills.append(float(out_b4.killed))
 162:
 163:             out_b2 = evaluate_config_on_target(
 164:                 config_name="B2",
 165:                 workflow_id=wf,
 166:                 inputs=inputs_by_wf[wf],
 167:                 budget=budget,
 168:                 seed=seed,
 169:                 backend_factory=bf,
 170:                 session_factory=sf,
 171:                 norm_level=norm_level,
 172:             )
 173:             b2_kills.append(float(out_b2.killed))
 174:
 175:         mr_killed = int(sum(mr_kills))
 176:         b3_ctrl_killed = int(sum(b3_ctrl_kills))
 177:         b3_killed = int(sum(b3_kills))
 178:         b5_killed = int(sum(b5_kills))
 179:         b4_killed = int(sum(b4_kills))
 180:         b2_killed = int(sum(b2_kills))
 181:
```

Harness xét đủ bảy phương pháp MR, B3_ctrl, B3, B5, B4, B2 và B1 trên 30 seed. Điều kiện thứ hạng hiện kiểm tra `MR = B3_ctrl = B3 = 34 > B5 > B4 > B2 > B1`. Không còn bỏ qua B5/B3_ctrl trong cờ `strict_kill_rank_holds`. Các cột AUC và RTK vẫn giúp phân biệt các chiến lược cùng đạt 34/34 ở ngân sách cuối.

##### Phần 5C — Hàm `run_multiseed_ranking` — Nửa sau: Kiểm định Wilcoxon/Holm/A12 theo Từng Seed, Cổng Bất biến Thứ hạng & CLI `main` 

[Nguồn hiện hành exp/e3_stress.py L182–L256](../../exp/e3_stress.py#L182-L256)


```python
 182:         mr_cp = [sum(1.0 for r in mr_rtks if r <= c) / float(n_valid) for c in checkpoints]
 183:         b3_ctrl_cp = [sum(1.0 for r in b3_ctrl_rtks if r <= c) / float(n_valid) for c in checkpoints]
 184:         b3_cp = [sum(1.0 for r in b3_rtks if r <= c) / float(n_valid) for c in checkpoints]
 185:         mr_auc = round(compute_normalized_auc(mr_cp, checkpoints, budget), 6)
 186:         b3_ctrl_auc = round(compute_normalized_auc(b3_ctrl_cp, checkpoints, budget), 6)
 187:         b3_auc = round(compute_normalized_auc(b3_cp, checkpoints, budget), 6)
 188:
 189:         _, p_b1 = wilcoxon_paired(mr_kills, b1_kill_vec, alternative="two-sided")
 190:         _, p_b2 = wilcoxon_paired(mr_kills, b2_kills, alternative="two-sided")
 191:         _, p_b4 = wilcoxon_paired(mr_kills, b4_kills, alternative="two-sided")
 192:         _, p_b2_holm, p_b4_holm = holm_step_down([p_b1, p_b2, p_b4])
 193:
 194:         a12_b1 = round(vargha_delaney_a12(mr_kills, b1_kill_vec), 4)
 195:         a12_b2 = round(vargha_delaney_a12(mr_kills, b2_kills), 4)
 196:         a12_b4 = round(vargha_delaney_a12(mr_kills, b4_kills), 4)
 197:         rank_ok = int(mr_killed == b3_ctrl_killed == b3_killed == n_valid and mr_killed > b5_killed > b4_killed > b2_killed > b1_killed_total)
 198:
 199:         row = {
 200:             "seed": seed,
 201:             "mr_killed": mr_killed,
 202:             "mr_kr300": round(mr_killed / float(n_valid), 4),
 203:             "mr_auc": mr_auc,
 204:             "mr_mean_rtk": round(float(statistics.mean(mr_rtks)), 2),
 205:             "b3_ctrl_killed": b3_ctrl_killed,
 206:             "b3_ctrl_auc": b3_ctrl_auc,
 207:             "b3_killed": b3_killed,
 208:             "b3_kr300": round(b3_killed / float(n_valid), 4),
 209:             "b3_auc": b3_auc,
 210:             "b3_mean_rtk": round(float(statistics.mean(b3_rtks)), 2),
 211:             "b5_killed": b5_killed,
 212:             "b5_kr300": round(b5_killed / float(n_valid), 4),
 213:             "b4_killed": b4_killed,
 214:             "b4_kr300": round(b4_killed / float(n_valid), 4),
 215:             "b2_killed": b2_killed,
 216:             "b2_kr300": round(b2_killed / float(n_valid), 4),
 217:             "b1_killed": b1_killed_total,
 218:             "b1_kr300": round(b1_killed_total / float(n_valid), 4),
 219:             "a12_mr_vs_b1": a12_b1,
 220:             "a12_mr_vs_b2": a12_b2,
 221:             "a12_mr_vs_b4": a12_b4,
 222:             "p_holm_mr_vs_b2": round(p_b2_holm, 8),
 223:             "p_holm_mr_vs_b4": round(p_b4_holm, 8),
 224:             "strict_kill_rank_holds": rank_ok,
 225:         }
 226:         rows.append(row)
 227:
 228:     out_csv.parent.mkdir(parents=True, exist_ok=True)
 229:     with out_csv.open("w", newline="", encoding="utf-8") as handle:
 230:         writer = csv.writer(handle)
 231:         writer.writerow(MULTISEED_RANKING_COLUMNS)
 232:         for row in rows:
 233:             writer.writerow([row[col] for col in MULTISEED_RANKING_COLUMNS])
 234:
 235:     if any(r["strict_kill_rank_holds"] != 1 for r in rows):
 236:         raise AssertionError("Multi-seed ranking invariant MR=B3_ctrl=B3(34) > B5 > B4 > B2 > B1 failed on at least one seed")
 237:
 238:     if verbose:
 239:         n_ok = sum(r["strict_kill_rank_holds"] for r in rows)
 240:         print(
 241:             f"[STRESS-E3] Verified {len(rows)} seeds: strict ranking MR=B3_ctrl=B3=34 > B5 > B4 > B2 > B1 held on {n_ok}/{len(rows)} seeds -> {out_csv}"
 242:         )
 243:     return rows
 244:
 245:
 246: def main() -> None:
 247:     parser = argparse.ArgumentParser(description="Run multi-seed E2/E3 ranking stability stress check.")
 248:     parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
 249:     parser.add_argument("--out", type=Path, default=Path("tables/e2_e3_multiseed_ranking.csv"))
 250:     parser.add_argument("--max-seeds", type=int, default=None)
 251:     args = parser.parse_args()
 252:     run_multiseed_ranking(args.config, args.out, max_seeds=args.max_seeds, verbose=True)
 253:
 254:
 255: if __name__ == "__main__":
 256:     main()
```
## Kết quả E3 và đối chứng kiểm soát

Số dòng dưới đây không tính header.

| exp | rows |
| --- | --- |
| E1 | 814 |
| E2 | 316 |
| E3 | 3062 |
| E4 | 9804 |
| Tổng | 13996 |

Nguồn là [data/runs.csv](../../data/runs.csv).

E3 có 3.062 dòng, bằng 30 seed × 34 mutant × ba cấu hình MR/B3/B3_ctrl + hai golden. Năm seed đầu của MR/B3 được ghi ở vòng chính thức. Vòng controlled chỉ ghi bổ sung seed còn thiếu và toàn bộ B3_ctrl để tránh trùng.

### Các bảng đầu ra

| file | rows | columns |
| --- | --- | --- |
| [tables/e3.csv](../../tables/e3.csv) | 2 | 14 |
| [tables/e3_by_mutant.csv](../../tables/e3_by_mutant.csv) | 68 | 15 |
| [tables/e3_stats.csv](../../tables/e3_stats.csv) | 2 | 22 |
| [tables/e3_sensitivity_30seeds.csv](../../tables/e3_sensitivity_30seeds.csv) | 2 | 21 |
| [tables/e3_sensitivity_by_mutant.csv](../../tables/e3_sensitivity_by_mutant.csv) | 68 | 15 |
| [tables/e3_sensitivity_by_seed.csv](../../tables/e3_sensitivity_by_seed.csv) | 60 | 12 |
| [tables/e3_sensitivity_stats.csv](../../tables/e3_sensitivity_stats.csv) | 2 | 22 |
| [tables/e3_controlled_5seeds.csv](../../tables/e3_controlled_5seeds.csv) | 2 | 14 |
| [tables/e3_controlled_30seeds.csv](../../tables/e3_controlled_30seeds.csv) | 2 | 21 |
| [tables/e3_controlled_by_mutant.csv](../../tables/e3_controlled_by_mutant.csv) | 68 | 15 |
| [tables/e3_controlled_by_seed.csv](../../tables/e3_controlled_by_seed.csv) | 60 | 12 |
| [tables/e3_controlled_stats.csv](../../tables/e3_controlled_stats.csv) | 14 | 22 |
| [tables/e3_cost_comparison.csv](../../tables/e3_cost_comparison.csv) | 3 | 16 |
| [tables/e2_e3_multiseed_ranking.csv](../../tables/e2_e3_multiseed_ranking.csv) | 30 | 25 |

### Phân biệt hai thiết kế

S2 gốc khác S1 đồng thời về đầu vào, MR, số lần ngắt và cách chọn điểm cắt. S2_ctrl ghép slot với S1, giữ nguyên input_idx, mr_name, n_interrupts và clock_seed. Chỉ điểm cắt được lấy ngẫu nhiên. Cả hai dùng cùng ngân sách và tập mutant.

| strategy | n_seeds | kr_10 | kr_25 | kr_50 | kr_300 | auc_norm |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 5 | 0.8294 | 1.0 | 1.0 | 1.0 | 0.9762 |
| S2 | 5 | 0.8059 | 0.9059 | 0.9529 | 1.0 | 0.9631 |
| strategy | n_seeds | kr_25 | kr_300 | auc_norm |
| --- | --- | --- | --- | --- |
| S1 | 5 | 1.0 | 1.0 | 0.9762 |
| S2_ctrl | 5 | 0.9471 | 1.0 | 0.97 |
| strategy | n_seeds | kr_25 | kr_300 | auc_norm | seed_auc_std | seed_auc_wins | seed_auc_ties | seed_auc_losses |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 30 | 1.0 | 1.0 | 0.9757 | 0.001221 | 20 | 4 | 6 |
| S2_ctrl | 30 | 0.948 | 1.0 | 0.9707 | 0.006418 | 6 | 4 | 20 |

### Thống kê và đơn vị phân tích

| comparison | metric | n_mutants | diff_mean | ci_low | ci_high | p_value_holm | a12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 vs S2_ctrl (5 seeds) | kill_rate_10 | 34 | 0.0118 | -0.0176 | 0.0412 | 1.0 | 0.5303 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_25 | 34 | 0.0529 | 0.0 | 0.1235 | 0.33305807 | 0.5441 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_50 | 34 | 0.0176 | 0.0 | 0.0412 | 0.33305807 | 0.5441 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_100 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (5 seeds) | kill_rate_300 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (5 seeds) | auc_norm | 34 | 0.0062 | 0.0012 | 0.0124 | 0.01874954 | 0.5433 |
| S1 vs S2_ctrl (5 seeds) | mean_rtk | 34 | -1.9588 | -3.8353 | -0.3941 | 0.01437403 | 0.4576 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_10 | 34 | 0.0049 | -0.0353 | 0.0471 | 1.0 | 0.5303 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_25 | 34 | 0.052 | 0.0078 | 0.1069 | 0.15373572 | 0.5735 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_50 | 34 | 0.0108 | 0.0029 | 0.0216 | 0.15373572 | 0.5735 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_100 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (30 seeds) | kill_rate_300 | 34 | 0.0 | -0.1015 | 0.1015 | 1.0 | 0.5 |
| S1 vs S2_ctrl (30 seeds) | auc_norm | 34 | 0.005 | 0.0014 | 0.0091 | 0.02221845 | 0.5467 |
| S1 vs S2_ctrl (30 seeds) | mean_rtk | 34 | -1.6382 | -2.9794 | -0.5392 | 0.00580723 | 0.4429 |

Các vector kiểm định ghép cặp có 34 phần tử theo mutant, mỗi phần tử đã tổng hợp trên tập seed tương ứng. Không gọi n=34 trong bảng này là 30 seed độc lập. CI dùng Newcombe khi vector nhị phân, bootstrap ghép cặp 5.000 lần khi không nhị phân. AUC và kill rate ở 300 là họ chỉ tiêu chính, các checkpoint/RTK được hiệu chỉnh trong họ riêng.

Thực nghiệm S1/S2 gốc trên năm seed chưa đạt ý nghĩa sau Holm (p=0,0698). Phân tích 30 seed gốc là hậu nghiệm. Đối chứng S1/S2_ctrl trên 30 seed tăng AUC khoảng 0,0050, Holm p=0,0222 nhưng A12=0,5467, thấp hơn cả ngưỡng xu hướng 0,56. Do đó kết luận là lợi ích phân lớp nhỏ trong tập thí nghiệm.

AUC dùng hình thang qua các checkpoint 10, 25, 50, 100, 300, neo tại (0,0). Trần 0,983333 là đặc tính lưới checkpoint này. Code giữ tỷ lệ, AUC và RTK chưa làm tròn để gộp và kiểm định; chỉ làm tròn khi xuất CSV.

### Chi phí và stress

| strategy | n_seeds | total_test_checks | total_workflow_executions | total_executed_steps | total_save_restore_ops |
| --- | --- | --- | --- | --- | --- |
| S1 | 30 | 5321 | 11962 | 54224 | 16506 |
| S2_ctrl | 30 | 6992 | 15750 | 69836 | 22710 |
| S2 | 30 | 9968 | 20704 | 89431 | 42836 |

Harness stress xét đủ MR = B3_ctrl = B3 = 34 > B5 > B4 > B2 > B1 ở 30/30 seed. Đây là thứ hạng kill rate ở ngân sách cuối. AUC/RTK tiếp tục phân biệt các phương pháp cùng đạt 34/34.

```bash
make e3
make stress-e3
```
