# Chương 00: Lộ Trình Tổng Quan E3, Toán Học Lịch Cắt `S1` vs. `S2` & Từ Điển Cú Pháp Python Cốt Lõi

## Đồng bộ theo code `426dbca`

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E3 giữ S1/S2 gốc và bổ sung S1/S2_ctrl ghép slot. S2_ctrl giữ đầu vào, MR, số lần ngắt và seed đồng hồ, chỉ đổi cách chọn điểm cắt. Log có 3.062 dòng cho ba cấu hình qua 30 seed và hai golden. Kết quả AUC kiểm soát 30 seed là 0,9757/0,9707 với Holm p=0,0222 và A12=0,5467.

---

## 1. Điểm Kích Hoạt Từ Dòng Lệnh: `Makefile` & `configs/freeze.yaml`

Toàn bộ thực nghiệm E3 và bài kiểm tra áp lực ổn định thứ hạng 30 seeds được kích hoạt qua hai mục tiêu (`targets`) chuẩn hóa trong [`Makefile`](../../../Makefile).

### 1.1 Giải phẫu `Makefile` ([Makefile:L1-L39](../../../Makefile#L1-L39))

```makefile
PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; elif command -v python3.11 >/dev/null 2>&1; then command -v python3.11; else command -v python3; fi)
CONFIG ?= configs/freeze.yaml
OUT ?= data/runs.csv

PY_FILES := $(shell find sut mr gen mut base exp -name '*.py' | sort)

check:
	$(PYTHON) -m exp.schema --check $(OUT) --check-freeze $(CONFIG)
	$(PYTHON) -m py_compile $(PY_FILES)
	@echo "[check] Python compilation OK ($(words $(PY_FILES)) files)"

test:
	$(PYTHON) -m pytest -v

e3:
	$(PYTHON) -m exp.e3 --config $(CONFIG) --out $(OUT)

stress-e3:
	$(PYTHON) -X dev -m exp.e3_stress --config $(CONFIG) --out tables/e2_e3_multiseed_ranking.csv
```

* **`make e3` (`$(PYTHON) -m exp.e3 --config configs/freeze.yaml --out data/runs.csv`)**:
  * Chạy [`exp/e3.py`](../../../exp/e3.py) ở chế độ module (`-m exp.e3`) để Python nhận thư mục gốc của repo làm package root, cho phép `exp/e3.py` import trực tiếp từ `base/`, `gen/`, `mut/`, `exp/`.
  * Chỉ với **một lệnh duy nhất** này, `exp/e3.py` thực thi cả hai tầng đánh giá: (1) Thực nghiệm đóng băng **5 seeds** (`[101, 202, 303, 404, 505]`) ghi `3062` dòng `exp=E3` vào [`data/runs.csv`](../../../data/runs.csv), xuất 3 bảng [`tables/e3.csv`](../../../tables/e3.csv), [`tables/e3_by_mutant.csv`](../../../tables/e3_by_mutant.csv), [`tables/e3_stats.csv`](../../../tables/e3_stats.csv) và vẽ biểu đồ [`figs/e3_kill_curve.pdf`](../../../figs/e3_kill_curve.pdf) (kèm `.png`); (2) Kiểm toán độ nhạy **30 seeds** (`101..3030`) tái sử dụng kết quả của 5 seeds đầu tiên trong RAM (không ghi phình `data/runs.csv`) và xuất tiếp 4 bảng [`tables/e3_sensitivity_*.csv`](../../../tables/e3_sensitivity_30seeds.csv).
* **`make stress-e3` (`$(PYTHON) -X dev -m exp.e3_stress ...`)**:
  * Kích hoạt [`exp/e3_stress.py`](../../../exp/e3_stress.py) với cờ **`-X dev` (Python Development Mode)** nhằm bật cảnh báo rò rỉ tài nguyên (`ResourceWarning`, đặc biệt giám sát việc đóng kết nối SQLite `:memory:` của Workflow B qua hàng chục nghìn phiên chạy).
  * Đặt cả 5 phương pháp của E2 và E3 (`MR`, `B3`, `B4`, `B2`, `B1`) lên cùng bàn cân trên đủ **30 seeds**, xuất bảng [`tables/e2_e3_multiseed_ranking.csv`](../../../tables/e2_e3_multiseed_ranking.csv) và kiểm tra bất biến thứ hạng nghiêm ngặt trên từng seed.
* **`make check` & `make test`**:
  * `make check` xác thực header 17 cột của `data/runs.csv`, kiểm tra chữ ký SHA-256 `freeze_hash` của `configs/freeze.yaml`, và biên dịch kiểm tra cú pháp toàn bộ file `.py`.
  * `make test` chạy toàn bộ bộ kiểm thử tự động `pytest`, trong đó [`tests/test_e3.py`](../../../tests/test_e3.py) khóa chặt mọi bất biến riêng của E3.

### 1.2 Giải phẫu các tham số E3 trong `configs/freeze.yaml` ([freeze.yaml:L1-L47](../../../configs/freeze.yaml#L1-L47))

| Khóa trong YAML | Giá trị đóng băng | Ý nghĩa kỹ thuật trong E3 |
| :--- | :--- | :--- |
| `frozen` & `freeze_hash` | `true`, `"460ca275...6b9"` | Khóa cứng cấu hình Wave 2 bằng mã băm SHA-256 dài 64 ký tự hex |
| `base_seed` | `20261207` | Hạt giống gốc để sàng lọc mutant và sinh tập đầu vào đánh giá (`base_seed + 2100` cho A, `base_seed + 2200` cho B — dùng chung chính xác tập input đánh giá của E2) |
| `e2_screening_inputs` / `e2_eval_inputs` | `50` / `50` | `50` input sàng lọc chọn ra đúng `34` mutant không tương đương; `50` input độc lập dùng để đánh giá `S1` và `S2` |
| `e3_budget_per_mutant` | `300` | Ngân sách tối đa `300` lịch kiểm thử (`InterruptionSchedule`) cho mỗi cặp `(strategy, seed, mutant)` |
| `e3_checkpoints` | `[10, 25, 50, 100, 300]` | 5 mốc ngân sách để trích xuất đường cong tỉ lệ diệt tích lũy `kr@c` và tính diện tích hình thang `AUC` |
| `e3_seeds` | `[101, 202, 303, 404, 505]` | 5 hạt giống đóng băng chính thức tạo lập dữ liệu trong `data/runs.csv`, `tables/e3*.csv` và `figs/e3_kill_curve.pdf` |
| `e3_sensitivity_seeds` | `[101, 202, ..., 3030]` | Dãy cấp số cộng $101 \times i$ ($i = 1..30$, gồm đúng 30 seeds không trùng, chứa 5 seeds đóng băng ở 5 vị trí đầu) phục vụ kiểm toán độ nhạy |
| `default_norm_level` / `default_noise_level` | `"N3"` / `"Z0"` | Chuẩn hóa đầy đủ 4 thành phần `N3` và môi trường chuẩn không tiêm nhiễu đồng hồ/trễ ghi `Z0` |
| `statistics.a12_threshold` | `0.64` | Ngưỡng kích thước hiệu ứng Vargha–Delaney $\hat{A}_{12}$ mức trung bình-lớn (dùng chung toàn dự án) |
| `statistics.a12_trend_threshold` | `0.56` | Ngưỡng kích thước hiệu ứng nhỏ (*small/directional trend threshold* theo phân loại gốc của Vargha & Delaney: $0.56 / 0.64 / 0.71$) để đánh giá lợi thế tốc độ hội tụ `AUC` |
| `statistics.correction` | `"holm"` | Hiệu chỉnh bội số Holm-Bonferroni bậc thang cho đúng 2 chỉ số suy diễn chính (`kill_rate_300` và `auc_norm`) |

---

## 2. Bản Chất Toán Học Của E3: Phân Lớp `S1` vs. Bẫy "Coupon Collector" Ở `S2` & Tích Phân Hình Thang `AUC`

### 2.1 Tại sao cùng bộ `MR1–MR5` mà `S1` và `S2` lại có tốc độ diệt lỗi khác nhau?

Trong E2, ta so sánh **các bộ oracle khác nhau** (`MR` đầy đủ vs `B1`, `B2`, `B4`). Bước sang E3, **bộ oracle được giữ giống hệt nhau** (`MR1, MR2, MR3, MR4, MR5`), chỉ thay đổi **thuật toán chọn lịch ngắt (cut-point scheduling strategy)**:

1. **Chiến lược `S1` (Stratified Cut-Class Round-Robin — Cấu hình `MR`)**:
   * Duyệt tuần tự qua từng đầu vào `inp_idx = 0, 1, ...`, mỗi đầu vào quét qua thứ tự chuẩn `MR1 -> MR3 -> MR4 -> MR2 -> MR5`, và bên trong mỗi MR quét vòng tròn qua đủ 4 lớp ngữ nghĩa điểm cắt: `start` $\to$ `middle` $\to$ `pre-effect` $\to$ `post-commit` (nếu một lớp có nhiều bước cắt như `middle` gồm `k=2, 3` ở Workflow A khi `has_dependents=True`, `rng.choice` mới chọn ngẫu nhiên giữa các bước trong cùng lớp đó).
   * **Hệ quả toán học:** Với Workflow A (tối đa 4 lớp cắt/MR $\times$ 5 MR = `20` lịch/input; hoặc 3 lớp cắt khi `has_dependents=False` $\times$ 5 MR = `15` lịch/input) và Workflow B (3 lớp cắt/MR $\times$ 5 MR = `15` lịch/input), **chỉ trong `15–20` lượt chạy đầu tiên**, `S1` **chắc chắn 100%** đã phủ qua **mọi tổ hợp `(MR_i, cut_class)`** ít nhất một lần mà không bỏ sót bất kỳ góc khuất nào!

2. **Chiến lược `S2` (Uniform Random Cut — Baseline `B3`)**:
   * Ở mỗi lượt $r \in \{0, \dots, 299\}$, bốc ngẫu nhiên độc lập: một đầu vào `inp_idx` $\in [0, 49]$, số lần ngắt `n_int` $\in \{1, 2, 3\}$ (xác suất `1/3` là ngắt đơn `1`, `2/3` là ngắt đa điểm `MR2` dài `2` hoặc `3`), rồi nếu `n_int == 1` mới chọn ngẫu nhiên 1 trong 4 quan hệ đơn `("MR1", "MR3", "MR4", "MR5")` và 1 điểm cắt hợp lệ `cp` $\in \text{valid\_cuts}$.
   * **Hiệu ứng Coupon Collector (Bài toán sưu tập tem):** Xét các mutant lỗi bội số sau khi chốt giao dịch như `M05_A`, `M11_A`, hoặc `P02` trên Workflow A — chúng **chỉ bị tiêu diệt** khi chạy đúng quan hệ **`MR4`** tại đúng điểm cắt **`post-commit` (`k = 5`)**. Xác suất để một lượt bốc ngẫu nhiên của `S2` rơi trúng tổ hợp này là:

$$
P(\text{hit}) = P(n_{\text{int}} = 1) \times P(\text{MR} = \text{MR4} \mid n_{\text{int}} = 1) \times P(k = 5) = \frac{1}{3} \times \frac{1}{4} \times \left(\frac{p_{\text{no-dep}}}{4} + \frac{p_{\text{dep}}}{5}\right) \approx \frac{1}{12} \times 0.22 = 0.0183 \text{ (chỉ } \approx 1.83\% \text{ mỗi lượt!)}
$$

   * Với xác suất trúng mỗi lượt dưới `2%`, kỳ vọng số lượt chạy của phân phối hình học $E[\text{RTK}] = 1 / P(\text{hit})$ rơi vào khoảng **`45–55` runs**, và phân vị đuôi có thể vọt lên **`87` runs** (ở 5 seeds) hoặc **`165` runs** (ở 30 seeds)! Ngược lại, `S1` đặt lịch tất định nên bắt gọn `M05_A`, `M11_A`, `P02` tại **đúng lượt thứ `12` (`RTK = 12`) trên cả `30/30` seeds** với phương sai bằng `0`!

### 2.2 Công thức Diện tích dưới đường cong chuẩn hóa (`auc_norm`) và Trần Lý Thuyết `295/300`

Với ngân sách tối đa $B = 300$ và 5 mốc kiểm tra $(c_1, c_2, c_3, c_4, c_5) = (10, 25, 50, 100, 300)$, gọi $y_j \in [0, 1]$ là tỉ lệ diệt tại mốc $c_j$. Hàm `compute_normalized_auc` trong [`exp/e3.py:L182–L205`](../../../exp/e3.py#L182-L205) **neo cứng điểm xuất phát tại gốc tọa độ $(c_0, y_0) = (0, 0.0)$** (vì khi ngân sách bằng `0` lượt chạy thì chưa thể diệt được mutant nào), rồi tính tổng diện tích 5 hình thang chia cho $B$:

$$
\text{AUC}_{\text{norm}} = \frac{1}{B} \sum_{i=0}^{4} \frac{y_i + y_{i+1}}{2} (c_{i+1} - c_i)
$$

> **Câu hỏi kinh điển khi đọc bảng số liệu E3:** *Tại sao một mutant bị diệt ngay ở lượt đầu tiên (`RTK = 1` trên mọi seed, tức `kr@10 = kr@25 = kr@50 = kr@100 = kr@300 = 1.0`) lại có `auc_norm = 0.983333` chứ không phải `1.000000`?*
>
> **Chứng minh trực tiếp từ công thức:** Vì đường cong chỉ được lấy mẫu rời rạc tại mốc sớm nhất là $c_1 = 10$ và nối thẳng về gốc $(0, 0.0)$, đoạn đầu tiên $[0, 10]$ tạo thành một tam giác vuông có diện tích $\frac{0.0 + 1.0}{2} \times (10 - 0) = 5.0$ (mất đi tam giác góc trên rộng $5.0$ đơn vị so với hình chữ nhật $10 \times 1.0 = 10.0$), còn đoạn $[10, 300]$ là hình chữ nhật diện tích $1.0 \times (300 - 10) = 290.0$. Tổng diện tích cực đại có thể đạt được trên lưới mốc `[10, 25, 50, 100, 300]` là:

$$
\text{AUC}_{\max} = \frac{5.0 + 290.0}{300} = \frac{295}{300} = \frac{59}{60} \approx 0.983333
$$

### 2.3 Kiểm duyệt phải (`Right-Censoring`) cho `runs_to_kill` và Tính chất Tuyến tính của `AUC`

* **Quy ước `RunRecord.runs_to_kill` vs. Thống kê `censored_rtks`:**
  * Trong log thô [`data/runs.csv`](../../../data/runs.csv), nếu hết `300` lịch mà không diệt được (`killed == 0`, ví dụ 2 dòng chạy trên Golden SUT), cột `runs_to_kill` ghi `0` theo chuẩn schema chung của E1–E4.
  * Nhưng khi tính trung vị/trung bình số lượt cần để diệt (`median_runs_to_kill`, `mean_runs_to_kill`), nếu để số `0` vào hàm `mean` thì một lần **thất bại không diệt được** lại kéo số lượt chạy trung bình xuống thấp hơn cả diệt ở lượt `1`! Do đó [`exp/e3.py:L1–L1153`](../../../exp/e3.py#L1-L1153) áp dụng **kiểm duyệt phải (right-censoring tại `budget + 1 = 301`)**: `censored_rtks = [r if k == 1 else budget + 1 for k, r in seed_pairs]`.
* **Ba chỉ số RTK trong bảng tổng hợp (`tables/e3.csv`):**
  1. `median_mutant_rtk`: Lấy trung vị qua 5 seeds cho từng mutant trước, rồi lấy trung vị trên 34 giá trị trung vị mutant.
  2. `mean_mutant_rtk`: Lấy trung bình qua 5 seeds cho từng mutant trước, rồi lấy trung bình cộng trên 34 mutant (`5.19` ở `S1` vs `8.49` ở `S2`).
  3. `pooled_median_rtk`: Gộp phẳng toàn bộ $34 \times 5 = 170$ giá trị `censored_rtks` thành một danh sách duy nhất rồi lấy trung vị.

---

## 3. Sơ Đồ Kiến Trúc & Luồng Gọi Hàm Toàn Cục Của E3

```mermaid
flowchart TD
A["Cùng 34 mutant và 50 đầu vào mỗi workflow"] --> B["S1 và S2 gốc"]
A --> C["S1 và S2_ctrl ghép slot"]
C --> D["Giữ input/MR/số lần ngắt/clock seed"]
B --> E["5 seed chính và 30 seed mở rộng"]
D --> E
E --> F["3062 dòng E3, AUC, RTK và CI"]
```

---

## 4. Từ Điển Cú Pháp Python Trọng Tâm Của E3

Ngoài các cú pháp nền tảng như `@dataclass(frozen=True)`, `Path`, `csv.writer` và list comprehension, mã nguồn E3 sử dụng đậm nét 6 mẫu kỹ thuật Python rất đáng học hỏi sau đây:

### 4.1 Giải nén sao `*` vào đầu danh sách & Tích phân hình thang với `sum(...)`

* **Ví dụ ([exp/e3.py:L1–L1153](../../../exp/e3.py#L1-L1153)):**
  ```python
  xs = [0, *[int(c) for c in checkpoints]]
  ys = [0.0, *[float(v) for v in kill_rates]]
  area = sum(0.5 * (ys[i] + ys[i + 1]) * (xs[i + 1] - xs[i]) for i in range(len(xs) - 1))
  ```
* **Ý nghĩa cú pháp:** Toán tử `*` bên trong `[0, *danh_sách]` trải phẳng toàn bộ phần tử của danh sách nối tiếp ngay sau số `0`, biến `[10, 25, 50, 100, 300]` thành `[0, 10, 25, 50, 100, 300]` dài `6` phần tử. Sau đó `range(len(xs) - 1)` chạy `i = 0, 1, 2, 3, 4`, ghép cặp `(i, i + 1)` tương ứng với đúng 5 hình thang liên tiếp mà không bao giờ bị lỗi tràn chỉ số `IndexError`.

### 4.2 Ghép cặp song song bằng `zip(...)`

* **Ví dụ ([exp/e3.py:L1–L1153](../../../exp/e3.py#L1-L1153) và [L1–L1153](../../../exp/e3.py#L1-L1153)):**
  ```python
  for entry, p_adj in zip(raw_stats, adj_pvals):
      entry["p_value_holm"] = round(p_adj, 8)
  s1_wins = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a > b)
  ```
* **Ý nghĩa cú pháp:** `zip(A, B)` khóa chặt phần tử thứ $k$ của danh sách `A` với phần tử thứ $k$ của danh sách `B` (ví dụ ghép `AUC` của `S1` ở `seed=707` với đúng `AUC` của `S2` ở `seed=707` để đếm số hạt giống mà `S1` thắng `a > b`).

### 4.3 Bộ tứ hàm thống kê chuẩn trong module `statistics` (`mean`, `median`, `stdev`, `quantiles`)

* **Ví dụ ([exp/e3.py:L1–L1153](../../../exp/e3.py#L1-L1153), [L1–L1153](../../../exp/e3.py#L1-L1153)):**
  * `statistics.mean(seq)`: Trung bình cộng $\frac{1}{n}\sum x_i$.
  * `statistics.median(seq)`: Trung vị — tự động lấy trung bình cộng 2 số đứng giữa khi $n$ chẵn (ví dụ $n = 30$ hoặc $n = 34$), và lấy đúng số đứng giữa khi $n$ lẻ (ví dụ $n = 5$ seeds).
  * `statistics.stdev(aucs)`: Độ lệch chuẩn mẫu hiệu chỉnh Bessel chia cho $\sqrt{n - 1}$ (yêu cầu `len(aucs) > 1`).
  * `quants = statistics.quantiles(aucs, n=4, method="inclusive")`: Chia dữ liệu thành `n = 4` phần bằng nhau (tứ phân vị), trả về danh sách 3 điểm cắt `[Q1, Q2, Q3]`. Hiệu `quants[2] - quants[0]` chính là **khoảng tứ phân vị `IQR = Q3 - Q1`** (`method="inclusive"` tương đương chuẩn `R-7` / `numpy.percentile` mặc định khi dữ liệu là tập mẫu đã quan sát).

### 4.4 Bộ nhớ đệm khóa Tuple (`cached_by_seed`) & Khởi tạo lười (`Lazy Initialization`)

* **Ví dụ ([exp/e3.py:L1–L1153](../../../exp/e3.py#L1-L1153), [L1–L1153](../../../exp/e3.py#L1-L1153)):**
  * Trong Python, `tuple` là bất biến (*hashable*) nên dùng làm khóa `dict` cực kỳ gọn: `cached_by_seed[(strat, seed, spec.mutant_id)] = (killed, rtk)`.
  * Khi `_run_e3_sensitivity` duyệt qua 30 seeds `[101..3030]`, 5 seeds đầu `[101..505]` đều khớp `if cache_key in cached_by_seed:`. Nhờ đặt `scheds_cache = None` ở đầu vòng lặp seed và chỉ gọi `generate_s1_schedules`/`generate_s2_schedules` khi rơi vào nhánh `else:` (`if scheds_cache is None:`), chương trình **tiết kiệm 100% chi phí vừa sinh lịch vừa chạy lại SUT** cho 5 seeds đầu tiên!

### 4.5 Trải từ điển bất biến (`Dictionary Unpacking` `{**row, ...}`)

* **Ví dụ ([exp/e3.py:L1–L1153](../../../exp/e3.py#L1-L1153)):**
  ```python
  sens_summary.append({**row, "seed_auc_std": ..., "seed_auc_wins": wins, ...})
  ```
* **Ý nghĩa cú pháp:** Tạo một dictionary mới copy toàn bộ 14 trường có sẵn từ `base_summary` (`row`) rồi gắn nối thêm 7 trường thống kê độ nhạy (`seed_auc_std`, `min`, `max`, `iqr`, `wins`, `ties`, `losses`) thành đủ 21 cột của `tables/e3_sensitivity_30seeds.csv` mà không sửa đổi đối tượng `row` gốc.

### 4.6 Bộ sinh số giả ngẫu nhiên cô lập `random.Random(seed)`

* **Ví dụ ([gen/schedules.py:L1–L272, L1–L272](../../../gen/schedules.py#L1-L272)):**
  * Toàn bộ dự án **cấm tuyệt đối** việc gọi hàm ngẫu nhiên toàn cục `random.randint(...)` hay `random.choice(...)` (được kiểm tra tự động bằng biểu thức chính quy trong `tests/test_e3.py:`).
  * Thay vào đó, mỗi lần sinh lịch tạo riêng một thực thể `rng = random.Random(seed)` độc lập, đảm bảo thứ tự gọi hàm trước đó ở E1/E2 hay thứ tự chạy test không bao giờ làm xê dịch dù chỉ 1 số ngẫu nhiên của E3.

---

## 5. Bản Đồ Điều Hướng 5 Chương Giải Phẫu Code E3

| Chương | File tài liệu | File code / CSV được giải phẫu | Câu hỏi kỹ thuật trọng tâm được giải đáp |
| :---: | :--- | :--- | :--- |
| **00** | *(File hiện tại)* | [`Makefile`](../../../Makefile), [`configs/freeze.yaml`](../../../configs/freeze.yaml) | E3 trả lời câu hỏi gì, tại sao `S1` thắng `S2` ở ngân sách nhỏ, công thức `AUC` có trần `295/300` từ đâu ra? |
| **01** | [01_Bo_Sinh_Lich_Ngau_Nhien_S2_gen_schedules.md](01_Bo_Sinh_Lich_Ngau_Nhien_S2_gen_schedules.md) | [`gen/__init__.py`](../../../gen/__init__.py) , [`gen/schedules.py`](../../../gen/schedules.py)  | `generate_s2_schedules` bốc `1/3` ngắt đơn vs `2/3` `MR2` có hoàn lại ra sao? Tại sao `S2` sinh được chuỗi cắt trùng `[k, k]`? |
| **02** | [02_Giai_Phau_Chi_Tiet_exp_e3_py_Tu_Dau_Den_Cuoi.md](02_Giai_Phau_Chi_Tiet_exp_e3_py_Tu_Dau_Den_Cuoi.md) | [`exp/e3.py`](../../../exp/e3.py)  | Toàn bộ 1143 dòng `exp/e3.py` chạy dừng sớm, tính `AUC`, cache 5 seeds sang 30 seeds và kiểm định Wilcoxon + Holm như thế nào? |
| **03** | [03_Kiem_Chung_Da_Hat_Giong_30_Seeds_Va_Bieu_Do_e3_stress_plots.md](03_Kiem_Chung_Da_Hat_Giong_30_Seeds_Va_Bieu_Do_e3_stress_plots.md) | [`exp/e3_stress.py`](../../../exp/e3_stress.py) , [`exp/plots.py`](../../../exp/plots.py)  | `make stress-e3` khóa chặt thứ hạng `MR > B4 > B2 > B1` trên `30/30` seeds thế nào và Matplotlib vẽ dải bao `min–max` ra sao? |
| **04** | [04_Giai_Ma_9_File_CSV_E3_Va_Bo_Unit_Test_test_e3.md](04_Giai_Ma_9_File_CSV_E3_Va_Bo_Unit_Test_test_e3.md) | [`data/runs.csv`](../../../data/runs.csv), 8 bảng `tables/e3*.csv` & `e2_e3_multiseed_ranking.csv`, [`tests/test_e3.py`](../../../tests/test_e3.py)  | Tại sao có đúng `3062` dòng `E3` trong `runs.csv`? Vì sao `0.9572` khác `0.9571` đúng `0.0001`? 5 bài test trong `test_e3.py` bảo vệ điều gì? |
