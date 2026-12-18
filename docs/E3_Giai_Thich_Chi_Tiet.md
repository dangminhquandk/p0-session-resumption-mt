# Giải thích Chi tiết Thực nghiệm E3 (RQ3 — Chiến lược Chọn Điểm cắt `S1` vs. `S2`/`B3`)

> Tài liệu này giải phẫu toàn bộ **Thực nghiệm E3** (cập nhật theo commit `8563113` — nhánh `hardening-99-ccis`, bao gồm cả bộ đóng băng chính thức **5 seeds**, kiểm định độ bền **30 seeds** từ Wave 2, và bảng kiểm chứng ổn định thứ hạng toàn cục `MR > B4 > B2 > B1`).
>
> **Các file mã nguồn & dữ liệu chính của E3:**
> * Script chính: [`exp/e3.py`](../exp/e3.py) · Đa hạt giống 30 seeds: [`exp/e3_stress.py`](../exp/e3_stress.py) · Unit test: [`tests/test_e3.py`](../tests/test_e3.py), [`tests/test_wave2_statistical_provenance.py`](../tests/test_wave2_statistical_provenance.py)
> * Bộ sinh lịch `S1` & `S2`: [`gen/schedules.py`](../gen/schedules.py) · Thống kê: [`exp/stats.py`](../exp/stats.py) · Biểu đồ: [`exp/plots.py`](../exp/plots.py)
> * Đầu ra 5 seeds: [`tables/e3.csv`](../tables/e3.csv), [`tables/e3_by_mutant.csv`](../tables/e3_by_mutant.csv), [`tables/e3_stats.csv`](../tables/e3_stats.csv), [`figs/e3_kill_curve.png`](../figs/e3_kill_curve.png)
> * Đầu ra 30 seeds: [`tables/e3_sensitivity_30seeds.csv`](../tables/e3_sensitivity_30seeds.csv), [`tables/e3_sensitivity_by_mutant.csv`](../tables/e3_sensitivity_by_mutant.csv), [`tables/e3_sensitivity_by_seed.csv`](../tables/e3_sensitivity_by_seed.csv), [`tables/e3_sensitivity_stats.csv`](../tables/e3_sensitivity_stats.csv), [`tables/e2_e3_multiseed_ranking.csv`](../tables/e2_e3_multiseed_ranking.csv)

---

## 1. E3 là gì và trả lời câu hỏi gì? (`RQ3`)

Ở `E2`, ta chứng minh **bộ oracle `MR1–MR5`** vượt trội hơn `B1`, `B2`, `B4`. Nhưng một phản biện viên tinh ý sẽ hỏi ngay:
*"Sức mạnh của các bạn đến từ bộ quan hệ `MR1–MR5`, hay còn đến từ cách chọn điểm cắt theo phân lớp `S1`? Nếu giữ nguyên đúng bộ oracle `MR1–MR5` đó nhưng cứ **bốc đại điểm cắt ngẫu nhiên (`S2` / `B3`)** thì kết quả có khác gì không?"*

Đó chính là câu hỏi **RQ3** của thực nghiệm **E3**:

> **RQ3:** *Trong cùng một ngân sách chạy cố định (`budget = 300` runs/mutant) và dùng chung một bộ oracle `MR1–MR5`, chiến lược **liệt kê phân lớp vòng tròn (`S1`)** có diệt mutant sớm hơn và ổn định hơn **chọn điểm cắt ngẫu nhiên (`S2` / `B3`)** không?*

* **Thiết kế kiểm soát biến (Controlled Experiment):** Giữ cố định 100% mọi yếu tố khác — cùng `34` mutant hợp lệ từ `E2`, cùng `50` đầu vào đánh giá (`base_seed + 2100/2200`), cùng bộ oracle `MR1–MR5`, cùng chuẩn hóa `N3` và nhiễu `Z0`. **Biến duy nhất thay đổi** là thuật toán sinh lịch gián đoạn: `S1` vs `S2`.

---

## 2. Cơ chế Khác biệt giữa `S1` và `S2` trong Code (`gen/schedules.py`)

### 2.1. `S1` — Liệt kê Phân lớp Vòng tròn (`generate_s1_schedules`)
* Duyệt từng đầu vào `inp` trong 50 inputs.
* Với mỗi đầu vào, gom các điểm cắt hợp lệ vào 4 rổ lớp chuẩn theo thứ tự cố định:
  `("start", "middle", "pre-effect", "post-commit")` *(lớp nào không tồn tại như `middle` ở Workflow B thì bỏ qua)*.
* Duyệt tuần tự 5 quan hệ theo thứ tự chuẩn: `("MR1", "MR3", "MR4", "MR2", "MR5")`.
* Trong mỗi MR, đi vòng tròn qua từng lớp cắt (bốc 1 điểm đại diện trong lớp bằng `rng.choice`). Riêng `MR2` xen kẽ chuỗi 2 điểm cắt và 3 điểm cắt khác nhau.
* **Hệ quả thiết kế:** Với Workflow A (4 lớp cắt), chỉ trong **20 lượt đầu tiên** ($5 \text{ MR} \times 4 \text{ lớp}$), `S1` **chắc chắn 100%** đã quét qua tất cả 5 quan hệ trên tất cả 4 lớp ranh giới nhạy cảm (kể cả `post-commit` của `MR4` và `start` của `MR5`)! Với Workflow B (3 lớp cắt), chỉ cần **15 lượt đầu tiên** ($5 \times 3$).

### 2.2. `S2` (`B3`) — Chọn Điểm cắt Ngẫu nhiên Đều (`generate_s2_schedules`)
Ở mỗi lượt chạy độc lập `r = 0..299`:
1. Bốc ngẫu nhiên 1 đầu vào trong 50 inputs.
2. Bốc ngẫu nhiên số lần gián đoạn `n_int = rng.randint(1, 3)`:
   * Xác suất $1/3$: `n_int == 1` $\rightarrow$ bốc ngẫu nhiên 1 điểm cắt từ `valid_cuts` và 1 quan hệ từ `("MR1", "MR3", "MR4", "MR5")`.
   * Xác suất $2/3$: `n_int ∈ {2, 3}` $\rightarrow$ chạy **`MR2`** với `n_int` điểm cắt bốc ngẫu nhiên có hoàn lại rồi sắp tăng dần.

### 2.3. Hiện tượng *Coupon-Collector* — Tại sao `S2` hụt hơi ở ngân sách nhỏ?
Hãy tính xác suất để 1 lượt chạy của `S2` bắn trúng đúng 1 lỗi `post-commit` chỉ lộ dưới `MR4` ở Workflow A (như `M05_A`, `M11_A`, `P02`):
$$P(\text{bắn trúng } \text{MR4 tại } k=5) = \underbrace{\frac{1}{3}}_{\text{chọn } n_{\text{int}}=1} \times \underbrace{\frac{1}{4}}_{\text{chọn MR4}} \times \underbrace{\frac{1}{5} \text{ (hoặc } \frac{1}{4})}_{\text{chọn } k=5} \approx \mathbf{1.67\% \text{ – } 2.08\%}$$
Kỳ vọng toán học để bắn trúng là **48–60 lượt chạy**! Và trên thực tế ([`tables/e3_by_mutant.csv`](../tables/e3_by_mutant.csv)):
* Trên `M05_A`, `M11_A`, `P02`: **`S1`** luôn diệt gọn ở đúng **`run 12`** (trên cả 5 seeds: `min = max = 12`), còn **`S2`** cần trung bình **`46.6` runs** (trung vị `40.0`, có seed kéo dài tận **`87` runs**)!
* Tương tự trên `M05_B`, `M11_B`: **`S1`** luôn diệt ở **`run 9`**, còn **`S2`** trung bình **`20.2` runs** (có seed lên tới **`62` runs**).

---

## 3. Thước đo Chính & Cách tính `AUC` Chuẩn hóa (`exp/e3.py`)

Cả hai chiến lược được đo tại **5 mốc ngân sách (checkpoints):** `[10, 25, 50, 100, 300]` runs.
* Với mỗi mutant và mỗi mốc $c \in \{10, 25, 50, 100, 300\}$, tỷ lệ diệt `kr@c` là tỷ lệ số seed diệt được mutant đó trong $\le c$ lần chạy.
* **Diện tích dưới đường cong chuẩn hóa (`auc_norm`, hàm `compute_normalized_auc`):**
  Neo đường cong tại gốc `(0, 0.0)`, nối tuyến tính qua 5 mốc `(10, kr@10), (25, kr@25), (50, kr@50), (100, kr@100), (300, kr@300)`, tính tổng diện tích hình thang rồi chia cho ngân sách `300`:
  $$\text{AUC}_{\text{norm}} = \frac{1}{300} \sum_{i=0}^{4} \frac{y_i + y_{i+1}}{2}(x_{i+1} - x_i) \in [0, 1]$$

> **Giải mã con số `0.983333` xuất hiện liên tục trong `tables/e3_by_mutant.csv`:**
> Nếu một mutant bị diệt ngay ở `run 1` (tức `kr@10 = kr@25 = kr@50 = kr@100 = kr@300 = 1.0`), đoạn `[0, 10]` nối từ `(0, 0)` đến `(10, 1.0)` là tam giác diện tích $0.5 \times 1.0 \times 10 = 5$, phần còn lại `[10, 300]` là hình chữ nhật diện tích $1.0 \times 290 = 290$. Do đó:
> $$\text{AUC}_{\max} = \frac{5 + 290}{300} = \frac{295}{300} = \mathbf{0.983333}$$
> Đây là **giá trị trần lý thuyết** của `auc_norm` với lưới mốc `[10, 25, 50, 100, 300]`.

* **Kỷ luật tránh *p-hacking*:** Theo đặc tả `E3`, kiểm định suy diễn (**Wilcoxon signed-rank cặp** theo mutant `n = 34` + **Vargha–Delaney $\hat{A}_{12}$** + hiệu chỉnh **Holm**) **chỉ chạy trên 2 chỉ số chính** là `kill_rate_300` và `auc_norm`; các mốc trung gian `kr@10..100` chỉ báo cáo mô tả.

---

## 4. Kết quả Đóng băng 5 Seeds (`[101, 202, 303, 404, 505]`)

Trước khi chạy trên mutants, `exp/e3.py` kiểm tra `S2 (B3)` trên bản đúng Workflow A & B: **`0` báo động giả**.

### 4.1. Đường cong Kill Rate theo Ngân sách (`tables/e3.csv`, `figs/e3_kill_curve.png`)

| Chiến lược | Cấu hình | `kr@10` | **`kr@25`** | **`kr@50`** | `kr@100` | `kr@300` | **`AUC` chuẩn hóa** | `Median` RTK (mutant) | **`Mean` RTK (mutant)** | `Pooled Median` RTK |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S1` (Phân lớp vòng tròn)** | `MR` | **0.8294** | **1.0000** | **1.0000** | 1.0000 | 1.0000 | **0.9762** | 2.50 | **5.19** | 3.00 |
| **`S2` (`B3` Cắt ngẫu nhiên)** | `B3` | 0.8059 | 0.9059 | 0.9529 | 1.0000 | 1.0000 | 0.9631 | 2.00 | 8.49 | 2.00 |

#### Hai chi tiết thú vị cần nắm chắc:
1. **`S1` đạt `100.00%` (`34/34`) ngay từ mốc `25` runs trên cả 5 seeds**, trong khi `S2` ở mốc `25` mới đạt `90.59%`, ở mốc `50` mới đạt `95.29%` và phải chờ tới mốc `100` mới chạm `100%`.
2. **Tại sao `Median RTK` của `S2` (`2.0`) lại nhỏ hơn `S1` (`2.5`), trong khi `Mean RTK` của `S1` (`5.19`) lại thắng áp đảo `S2` (`8.49`)?**
   * Vì `S2` bốc `n_int ∈ {2, 3}` (`MR2`) với xác suất tới **`2/3`**, nên trên các mutant cần `MR2` (`M13_B`, `M21_A`, `P06`), `S2` vô tình gặp `MR2` rất sớm (`2–3` runs), còn `S1` đặt `MR2` đứng thứ 4 sau `MR1, MR3, MR4` nên gặp `MR2` ở `run 10–13`. Ngược lại, trên các mutant `MR4`/`MR3`/`MR5` khó (đặc biệt `post-commit`), `S2` bị đuôi dài (*heavy tail*) kéo lên `40–87` runs nên `Mean RTK` tăng vọt lên `8.49` và `AUC` tụt xuống `0.9631`.

### 4.2. Kiểm định Thống kê Cặp trên 5 Seeds (`tables/e3_stats.csv`)

| Chỉ số chính | `S1` Mean (Med) | `S2` Mean (Med) | Wilcoxon $W$ | $p_{\text{raw}}$ | **$p_{\text{Holm}}$** | **$\hat{A}_{12}$** | Đạt $\ge 0.64$ | Xu hướng $\ge 0.56$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`kill_rate_300`** | `1.0000` (`1.0000`) | `1.0000` (`1.0000`) | `0.0` | `1.0000` | `1.0000` | `0.5000` | Không | Hòa 100% |
| **`auc_norm`** | **`0.9762`** (`0.9833`) | `0.9631` (`0.9833`) | `19.0` | `0.03488` | `0.06975` | **`0.5644`** | Không | **Có ($\ge 0.56$)** |

* **Diễn giải trung thực cho 5 seeds:** Với ngân sách dư dả `300` runs cho 2 quy trình 3–5 điểm cắt, cả hai đều hòa ở `100%`. Về tốc độ tích lũy `AUC`, ở bộ đóng băng 5 seeds, `S1` cho thấy **xu hướng thuận lợi** ($\hat{A}_{12} = 0.5644 \ge 0.56$, $p_{\text{raw}} = 0.0349 < 0.05$, nhưng sau khi nhân 2 theo Holm thì $p_{\text{Holm}} = 0.0698 > 0.05$ vì cỡ mẫu 5 seeds còn ít lực thống kê).

---

## 5. Nâng cấp Wave 2: Kiểm định Độ bền 30 Seeds (`101..3030`) & Ổn định Thứ hạng

Để kiểm chứng xem ưu thế `AUC` ở bộ 5 seeds là thật hay do may rủi chọn seed, Wave 2 mở rộng đánh giá lên **30 seeds** (`e3_sensitivity_seeds: [101, 202, ..., 3030]` khóa trong `configs/freeze.yaml`) mà **không sửa đổi kết quả đóng băng 5 seeds** trong `data/runs.csv`:

### 5.1. Tổng hợp 30 Seeds (`tables/e3_sensitivity_30seeds.csv`, `tables/e3_sensitivity_stats.csv`)

| Chiến lược (30 seeds) | `kr@10` | **`kr@25`** | `kr@50` | `kr@100` | `kr@300` | **`AUC` Mean** | **Seed `AUC` Std** | `[Min, Max]` (`IQR`) | `Mean` RTK | Thắng / Hòa / Thua |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S1` (`MR`)** | **0.8176** | **1.0000** | **1.0000** | **1.0000** | 1.0000 | **0.9757** | **`0.001221`** | `[0.9748, 0.9772]` (`0.0025`) | **5.22** | **27 / 0 / 3** |
| **`S2` (`B3`)** | 0.7784 | 0.8873 | 0.9539 | 0.9912 | 1.0000 | 0.9572* | `0.017482` | `[0.9159, 0.9833]` (`0.0235`) | 9.77 | 3 / 0 / 27 |

*\*Ghi chú minh bạch từ Wave 3 (`paper/paper.tex`, Sec. 4.3): `0.9572` là `AUC` tính trên đường cong tổng hợp 30 seeds (`e3_sensitivity_30seeds.csv`), còn `0.9571` là trung bình `auc_norm` theo 34 mutant (`e3_sensitivity_stats.csv`) — chênh `0.0001` thuần túy do làm tròn 4 chữ số ở bước trung gian.*

* **Kiểm định cặp trên 30 seeds (`tables/e3_sensitivity_stats.csv`):**
  * Trên `auc_norm`: **`W = 22.0`**, **`p_raw = 0.01723`**, **`p_Holm = 0.03446 < 0.05` (có ý nghĩa thống kê sau Holm!)**, **$\hat{A}_{12} = 0.5921 \ge 0.56$**.
  * **`S1` thắng `S2` ở `27/30` seeds (`90%`)** và giảm độ lệch chuẩn `AUC` giữa các seed xuống **14.3 lần** (`0.00122` vs `0.01748`) — chứng minh `S1` vừa **nhanh hơn** vừa **ổn định dự đoán được** hơn nhiều so với chạy ngẫu nhiên `S2` (nơi một seed xấu như `1515` tụt `AUC` xuống `0.9159` và vẫn chưa đạt `100%` ngay cả ở mốc `100` runs!).

### 5.2. Ổn định Thứ hạng Toàn cục 5 Phương pháp (`exp/e3_stress.py`, `tables/e2_e3_multiseed_ranking.csv`)
Chạy đồng thời cả 5 phương pháp (`MR`, `B3/S2`, `B4`, `B2`, `B1`) trên đủ `30` seeds:
* Trên **`30/30` seeds (`100%`)**, thứ hạng nghiêm ngặt **`MR (34/34) > B4 (18/34) > B2 (15/34) > B1 (0/34)`** giữ nguyên tuyệt đối (`strict_kill_rank_holds = 1` ở mọi dòng).

---

## 6. Đối soát `342` Dòng `exp=E3` trong `data/runs.csv` & Lệnh Tự Chạy

* **Kiểm tra bản vàng `S2 (B3)`:** `2` dòng (`Workflow A` và `Workflow B`, `mutant_id = ""`, `killed = 0`).
* **Bộ đánh giá đóng băng 5 seeds:** $5 \text{ seeds} \times 2 \text{ chiến lược (S1, S2)} \times 34 \text{ mutants} = \mathbf{340}$ dòng.
* **Tổng cộng:** $2 + 340 = \mathbf{342}$ dòng trong `data/runs.csv` *(30 seeds được xuất riêng vào các file `tables/e3_sensitivity_*.csv` và `tables/e2_e3_multiseed_ranking.csv` để giữ nguyên tính bất biến của dữ liệu đóng băng 5 seeds trong `data/runs.csv`)*.

```bash
make e3          # Chạy E3 (5 seeds đóng băng + 30 seeds sensitivity) -> data/runs.csv, tables/e3*.csv, figs/e3_kill_curve.pdf|.png
make stress-e3   # Chạy bảng ổn định thứ hạng 5 phương pháp trên 30 seeds -> tables/e2_e3_multiseed_ranking.csv
make test        # Chạy pytest (gồm tests/test_e3.py & tests/test_wave2_statistical_provenance.py)
```
