# Chương 00: Lộ Trình Tổng Quan E4 & Kiến Trúc Nhiễu – Chuẩn Hóa

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Bảng thành phần có 24 ô cumulative và 24 ô leave-one-out. Safety có 34 mutant × ba mức nhiễu; mỗi tổ hợp tìm witness đầu tiên rồi kiểm tra golden và hợp đồng độc lập cùng lịch/seed. CSV vẫn xuất Wilson cho 102 tổ hợp và kiểm định với hằng số DLD 0,104. Đây là mô tả cách code tính; suy luận quần thể từ các quan sát lặp theo mutant cần thận trọng. DLD gốc báo tỷ lệ vi phạm giả trung bình theo ứng dụng, khác mẫu số lịch golden của P0.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E4 đánh giá 24 ô chính, 48 ô trong bảng thành phần (24 cumulative và 24 leave-one-out) và 102 tổ hợp safety trên đủ 34 mutant × Z0/Z1/Z2. Lỗi N3 được phát lại bằng oracle độc lập tại đúng lịch và seed nhiễu. Log có 9.804 dòng E4 trên tổng 13.996 dòng. N3 vẫn xác nhận 102/102 lỗi và không có báo động giả trên golden.

---

## 1. Điểm Kích Hoạt Từ Dòng Lệnh: `Makefile` & `configs/freeze.yaml`

Toàn bộ chu trình thực thi E4, tái tạo toàn bộ 4 thực nghiệm E1–E4, và biên dịch bản thảo bài báo 8 trang chuẩn Springer LNCS/CCIS đều được khóa cứng qua [`Makefile`](../../../Makefile) và [`configs/freeze.yaml`](../../../configs/freeze.yaml).

### 1.1 Giải phẫu `Makefile` cho E4, Tổ hợp `all` và Bản thảo `paper` ([Makefile:L35-L47](../../../Makefile#L35-L47))

```makefile
e4:
	$(PYTHON) -m exp.e4 --config $(CONFIG) --out $(OUT)

all: e1 e2 e3 e4

paper:
	cd paper && PATH="/Library/TeX/texbin:$$PATH" pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
	cd paper && PATH="/Library/TeX/texbin:$$PATH" bibtex paper
	cd paper && PATH="/Library/TeX/texbin:$$PATH" pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
	cd paper && PATH="/Library/TeX/texbin:$$PATH" pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
	$(PYTHON) -c "import pathlib, re; log = pathlib.Path('paper/paper.log').read_text(errors='ignore'); blg = pathlib.Path('paper/paper.blg').read_text(errors='ignore'); assert 'Warning--' not in blg and 'error message' not in blg.lower, blg; bad = [w for w in ('LaTeX Warning: Citation', 'LaTeX Warning: Reference', 'There were undefined', 'multiply-defined labels') if w in log]; assert not bad, bad; ov = [float(x) for x in re.findall(r'Overfull \\\\hbox \(([0-9.]+)pt too wide\)', log) if float(x) > 2.0]; assert not ov, f'Overfull > 2pt: {ov}'; assert re.search(r'Output written on paper\.pdf \(8 pages,', log), 'paper.pdf is not exact 8 pages'; print('[paper] Build OK: exact 8 pages, 0 bib/ref warnings, 0 overfull > 2.0pt')"
	rm -f paper/paper.aux paper/paper.bbl paper/paper.blg paper/paper.log paper/paper.out paper/paper.toc paper/paper.fls paper/paper.fdb_latexmk paper/paper.synctex.gz
```

* **`make e4` :** Chạy module `exp.e4` từ thư mục gốc dự án với `--config configs/freeze.yaml` và `--out data/runs.csv` (cùng 2 tham số mặc định `--tables-dir tables` và `--figs-dir figs`). Lệnh này cập nhật lũy đẳng phân vùng `exp == "E4"` (`9.804` dòng) trong `data/runs.csv`, xuất 5 bảng `tables/e4*.csv` và vẽ 2 cặp biểu đồ PDF/PNG trong `figs/`.
* **`make all` :** Mục tiêu gom nhóm (*aggregate target*) chạy tuần tự `e1 -> e2 -> e3 -> e4`. Nhờ hàm `rewrite_runs_csv_for_exp` trong [`exp/schema.py`](../../../exp/schema.py) luôn sắp xếp lại thứ tự `E1 -> E2 -> E3 -> E4`, việc chạy `make all` hay chạy lẻ `make e4` đều giữ nguyên thứ tự chuẩn tắc của `13.996` dòng dữ liệu trong `data/runs.csv`.
* **`make paper` :** Quy trình biên dịch và kiểm định tự động bản thảo LaTeX (Wave 3 Hardening):
  1. Chạy chu trình 4 bước chuẩn `pdflatex -> bibtex -> pdflatex -> pdflatex` với cờ `-interaction=nonstopmode -halt-on-error` (dừng ngay lập tức nếu có bất kỳ lỗi cú pháp TeX nào, không treo chờ nhập phím). Ký hiệu `$$PATH` trong `Makefile` thoát dấu `$` của Make để truyền nguyên biến môi trường `$PATH` xuống shell `zsh`/`sh`.
  2. Chạy đoạn script `$(PYTHON) -c "..."` kiểm định trực tiếp `paper/paper.log` và `paper/paper.blg`: cấm mọi `Warning--` hay `error message` của BibTeX, cấm mọi trích dẫn/tham chiếu chéo chưa định nghĩa (`LaTeX Warning: Citation`, `Reference`, `There were undefined`, `multiply-defined labels`), cấm tràn lề ngang `Overfull \hbox` vượt quá `2.0pt`, và bắt buộc khớp biểu thức chính quy `Output written on paper.pdf (8 pages,`.
  3. Dọn sạch toàn bộ tệp tạm biên dịch (`.aux`, `.bbl`, `.blg`, `.log`, ...) để kho mã nguồn luôn sạch sẽ.

### 1.2 Giải phẫu `configs/freeze.yaml` cho E4 ([freeze.yaml:L1-L47](../../../configs/freeze.yaml#L1-L47))

Khi [`exp/e4.py`](../../../exp/e4.py) đọc [`configs/freeze.yaml`](../../../configs/freeze.yaml), các tham số điều khiển trực tiếp thực nghiệm E4 gồm:

| Khóa trong YAML | Giá trị đóng băng | Vai trò kỹ thuật trong E4 |
| :--- | :--- | :--- |
| `frozen` & `frozen_at_stage` | `true`, `"WAVE2_REFREEZE"` | Xác nhận cấu hình đã đóng băng có kiểm soát ở Wave 2 (bổ sung bảng cắt bỏ thành phần E4 và độ nhạy 30 seed E3) |
| `freeze_hash` | `"460ca275...6b9"` (64 ký tự hex) | Chữ ký SHA-256 chuẩn tắc bảo vệ toàn bộ tham số thực nghiệm khỏi mọi chỉnh sửa âm thầm |
| `base_seed` | `20261207` | Hạt giống gốc để dẫn xuất tách biệt hoàn toàn các luồng sinh input (`+4100/+4200`), lịch S1 (`+4301..+4402`), và nhiễu (`+900_000`) |
| `e4_schedules_per_cell` | `200` | Số lịch ngắt S1 cho **mỗi workflow** trong 1 ô $\Rightarrow$ mỗi ô có $200 (\text{A}) + 200 (\text{B}) = 400$ lịch ngắt |
| `normalization_levels` | `["N0", "N1", "N2", "N3"]` | 4 cấp chuẩn hóa tích lũy tạo nên 24 ô chính tắc trong `tables/e4.csv` và `data/runs.csv` |
| `e4_ablation_profiles` | `["N0", "N1", "N2", "N3", "N3_no_timestamps", "N3_no_ids", "N3_no_tokens", "N3_no_unordered"]` | Toàn bộ 8 hồ sơ chuẩn hóa (4 tích lũy + 4 cắt bỏ từng thành phần Leave-One-Out) tạo nên 48 ô trong `tables/e4_component_ablation.csv` |
| `noise_levels` | `["Z0", "Z1", "Z2"]` | 3 mức nhiễu môi trường: `Z0` (không tiêm nhiễu ngoài), `Z1` (nhiễu xác suất vừa phải), `Z2` (nhiễu tất định cường độ mạnh) |
| `e2_screening_inputs`, `e2_eval_inputs`, `e2_max_runs_per_mutant` | `50`, `50`, `300` | Dùng cho pha **Safety Check** cuối E4: sàng lọc 34 mutant hợp lệ, lấy một nửa (`34 mutant × ba mức nhiễu), chạy đánh giá ở `N0` vs `N3` với ngân sách `300` runs/mutant |
| `statistics.correction` | `"holm"` | Áp dụng hiệu chỉnh bội Holm–Bonferroni step-down trong từng họ kiểm định giả thuyết thống kê |
| `statistics.dld_false_alarm_reference` | `0.104` | Ngưỡng báo động giả thực nghiệm `10.4%` (`18/173` ứng dụng Android) của công cụ Data Loss Detector (DLD — Riganelli et al.) |

---

## 2. Sơ Đồ Kiến Trúc & Luồng Gọi Hàm Toàn Cục Của E4

Sơ đồ dưới đây mô tả trọn vẹn đường đi dữ liệu từ file cấu hình đóng băng qua bộ tiêm nhiễu, bộ chuẩn hóa 8 hồ sơ, các kiểm định thống kê và cổng gác nghiệm thu tới 6 file CSV và 4 file đồ thị đầu ra:

```mermaid
flowchart TD
A["Golden A/B"] --> B["24 ô chính và 48 ablation"]
C["34 mutant x Z0/Z1/Z2"] --> D["102 tổ hợp N0/N3"]
D --> E["Golden cùng lịch và replay SPEC độc lập"]
B --> F["9804 dòng E4"]
E --> F
F --> G["FAR, masking và metadata witness"]
```

---

## 3. Từ Điển 12 Cú Pháp Python Nâng Cao Đặc Trưng Trong E4 & Wave 1–3

Bên cạnh các cú pháp cơ bản đã trình bày ở bộ tài liệu E1 (`@dataclass`, `Path`, `csv`, `f-string`), mã nguồn của E4 và bộ kiểm thử Wave 1–3 sử dụng 12 kỹ thuật Python nâng cao rất đáng học hỏi dưới đây.

### 3.1 Class lồng bên trong hàm (*Nested Wrapper Class*) & Bao đóng từ vựng (*Lexical Closure*)

* **Xuất hiện ở:** [`mr/noise.py:L1–L439`](../../../mr/noise.py#L1-L439).
* **Ví dụ trích nguyên văn:**
  ```python
  def make_noisy_factories(noise_level: str, seed: int) -> tuple[BackendFactory, SessionFactory]:
      ...
      rng = random.Random(seed)

      class _NoisyWorkflowA(WorkflowA):
          def __init__(self, *args: Any, **kwargs: Any) -> None:
              super.__init__(*args, **kwargs)
              ...
              if noise_level == "Z2":
                  self._ui_rec_id = f"ui_rec_{rng.randint(1000, 99999)}"
  ```
* **Ý nghĩa cú pháp:**
  * Python cho phép khai báo một `class` **ngay bên trong thân một hàm**. Mỗi lần `make_noisy_factories` được gọi với một `seed` mới, nó tạo ra một bộ sinh ngẫu nhiên độc lập `rng = random.Random(seed)` và định nghĩa lớp con `_NoisyWorkflowA` **khép kín (close over)** hai biến cục bộ `noise_level` và `rng` của lần gọi đó.
  * `*args: Any, **kwargs: Any` kết hợp `super.__init__(*args, **kwargs)` giúp lớp vỏ bọc chuyển tiếp nguyên vẹn mọi đối số khởi tạo xuống lớp cha `WorkflowA` mà không cần lặp lại danh sách tham số dài dòng, giữ cho thư mục `sut/` bất biến 100% từng bit!

### 3.2 Sinh bit ngẫu nhiên `rng.getrandbits(64)` & Định dạng thập lục phân `:016x`

* **Xuất hiện ở:** [`mr/noise.py:L1–L439`](../../../mr/noise.py#L1-L439).
* **Ví dụ:**
  ```python
  salt = f"{rng.getrandbits(64):016x}"
  self.session_token = hashlib.sha256(f"z:{salt}:{self.session_token}".encode("utf-8")).hexdigest[:24]
  ```
* **Ý nghĩa cú pháp:** `rng.getrandbits(64)` rút một số nguyên không dấu 64-bit tất định từ `rng`. Bộ định dạng `:016x` đổi số đó sang chuỗi hệ 16 (*lowercase hexadecimal*) dài đúng `16` ký tự, tự đệm số `0` ở đầu nếu thiếu ($16 \times 4\text{ bit} = 64\text{ bit}$), rồi băm SHA-256 và cắt lát `[:24]` lấy 24 ký tự đầu làm `session_token` nhiễu.

### 3.3 Dịch vòng danh sách bằng phép cắt lát `perm[1:] + perm[:1]` (*Cyclic Shift*)

* **Xuất hiện ở:** [`mr/noise.py:L1–L439`](../../../mr/noise.py#L1-L439).
* **Ví dụ:**
  ```python
  rng.shuffle(perm)
  if perm == out:
      perm = perm[1:] + perm[:1]
  ```
* **Ý nghĩa cú pháp:** Khi một danh sách có `len >= 2` (ví dụ 2 phần tử `["step_1", "step_2"]`), hàm `rng.shuffle(perm)` có tới $1/2 = 50\%$ xác suất xáo trộn xong vẫn rơi đúng về thứ tự ban đầu (`perm == out`). Phép nối hai lát cắt `perm[1:]` (từ phần tử thứ hai đến cuối) với `perm[:1]` (phần tử đầu tiên) xoay vòng danh sách sang trái 1 vị trí (`["step_2", "step_1"]`), **ép buộc 100% phải tạo ra hoán vị khác đồng nhất (non-identity permutation)**.

### 3.4 `frozenset` & Toán tử hợp tập hợp `|` (*Set Union*)

* **Xuất hiện ở:** [`mr/normalize.py:L1–L172`](../../../mr/normalize.py#L1-L172) và [`mr/normalize.py:L1–L172`](../../../mr/normalize.py#L1-L172).
* **Ví dụ:**
  ```python
  _ID_KEYS: frozenset[str] = frozenset({"record_id", "submission_ids", "order_id", "ledger_entry_ids"})
  _INVOICE_KEYS: frozenset[str] = frozenset({"invoice_no"})
  ...
  id_and_invoice_keys = _ID_KEYS | _INVOICE_KEYS
  ```
* **Ý nghĩa cú pháp:** `frozenset` là tập hợp băm bất biến — tốc độ tra cứu `key in _ID_KEYS` đạt $O(1)$ và không ai có thể vô tình `.add` hay `.remove` làm lệch quy tắc chuẩn hóa lúc runtime. Khi đặt giữa hai `set`/`frozenset`, toán tử `|` thực hiện phép **hợp tập hợp** ($\cup$).

### 3.5 Sắp xếp danh sách các `dict` bằng khóa JSON chuẩn tắc (`key=lambda item: json.dumps(...)`)

* **Xuất hiện ở:** [`mr/normalize.py:L1–L172`](../../../mr/normalize.py#L1-L172).
* **Ví dụ:**
  ```python
  norm_child = sorted(
      norm_child,
      key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")),
  )
  ```
* **Ý nghĩa cú pháp:** Trong Python 3, nếu bạn gọi `sorted(list_of_dicts)` trực tiếp trên danh sách các từ điển (như `dependents` hay `items`), Python sẽ ném lỗi `TypeError: '<' not supported between instances of 'dict' and 'dict'`. Hàm ẩn danh `lambda item: json.dumps(item, sort_keys=True, separators=(",", ":"))` chuyển mỗi phần tử thành một chuỗi JSON chuẩn tắc không khoảng trắng thừa và đã sắp khóa theo bảng chữ cái, tạo ra khóa so sánh chuỗi tất định 100% cho mọi cấu trúc lồng nhau.

### 3.6. Duyệt đủ ma trận mutant và nhiễu

run_e4 dùng vòng lặp qua noise_levels và toàn bộ valid_mutants. Với 34 mutant và ba mức nhiễu, có 102 tổ hợp. Hai lần đánh giá N0/N3 trên mỗi tổ hợp tạo 204 dòng safety. Việc lấy lát cắt [::2] không còn được dùng.

### 3.7 Dấu gạch dưới phân tách hàng nghìn trong hằng số nguyên (`900_000`, `500_000`)

* **Xuất hiện ở:** [`exp/e4.py:L1–L976, L1–L976`](../../../exp/e4.py#L1-L976).
* **Ví dụ:**
  ```python
  noise_seed = base_seed + 900_000 + wf_offset + idx * 17
  ...
  noise_seed=noise_seed + 500_000
  ```
* **Ý nghĩa cú pháp:** Từ Python 3.6 (PEP 515), trình thông dịch bỏ qua dấu `_` bên trong hằng số số học (`900_000 == 900000`), giúp đọc ngay độ lệch `900 nghìn` và `500 nghìn` mà không sợ đếm nhầm số chữ số `0`.

### 3.8 List Comprehension gộp 3 vòng lặp `for` phẳng

* **Xuất hiện ở:** [`exp/e4.py:L1–L976`](../../../exp/e4.py#L1-L976) và [`exp/e4.py:L1–L976`](../../../exp/e4.py#L1-L976).
* **Ví dụ:**
  ```python
  ablation_rows: list[dict[str, Any]] = [
      ablation_lookup[(oracle, noise_level, prof)]
      for oracle in ORACLES
      for noise_level in noise_levels
      for prof in ablation_profiles
  ]
  ```
* **Ý nghĩa cú pháp:** Các mệnh đề `for` trong một list comprehension được đọc **từ trên xuống dưới giống hệt thứ tự vòng lặp lồng nhau** (`oracle` ngoài cùng $\to$ `noise_level` ở giữa $\to$ `prof` trong cùng), giúp tái sắp xếp 48 ô từ bảng băm `ablation_lookup` về đúng trật tự chuẩn tắc `2 × 3 × 8 = 48` dòng chỉ trong 6 dòng code.

### 3.9 Hàm phân phối chuẩn tắc `scipy.stats.norm` (`cdf`, `sf`, `ppf`)

* **Xuất hiện ở:** [`exp/e4.py:L1–L976`](../../../exp/e4.py#L1-L976) và [`exp/stats.py:L1–L243, L1–L243`](../../../exp/stats.py#L1-L243).
* **Ba hàm cốt lõi trên phân phối chuẩn tắc $\mathcal{N}(0, 1)$:**
  * `norm.cdf(z)` (*Cumulative Distribution Function*): Tính xác suất đuôi trái $\Phi(z) = P(Z \le z)$, dùng cho kiểm định một phía `H1: p < p0` (`_one_proportion_less_z_test`).
  * `norm.sf(z)` (*Survival Function*): Tính xác suất đuôi phải $1 - \Phi(z) = P(Z \ge z)$ với độ chính xác dấu phẩy động cao hơn `1.0 - norm.cdf(z)` ở vùng đuôi rất nhỏ ($z > 8$), dùng cho `alternative="greater"` và `"two-sided"` (`2.0 * norm.sf(abs(z))`).
  * `norm.ppf(q)` (*Percent Point Function* — hàm ngược $\Phi^{-1}(q)$): Tìm phân vị $z_{1-\alpha/2} \approx 1.959964$ ứng với độ tin cậy `95%` (`q = 0.975`) trong công thức khoảng tin cậy Wilson (`wilson_ci`).

### 3.10 Headless Matplotlib `matplotlib.use("Agg")` & Thanh sai số bất đối xứng `yerr=[err_low, err_high]`

* **Xuất hiện ở:** [`exp/plots.py:L1–L403, L1–L403, L1–L403, L1–L403`](../../../exp/plots.py#L1-L403).
* **Ý nghĩa cú pháp:**
  * `matplotlib.use("Agg")` đặt trước `import matplotlib.pyplot as plt` ép Matplotlib vẽ đồ thị hoàn toàn trong bộ nhớ đệm (*off-screen raster/vector backend*), không mở cửa sổ GUI nên chạy mượt trên mọi máy chủ CI/headless terminal.
  * `fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.5), sharey=True)` tạo lưới 1 hàng × 2 cột dùng chung trục tung `Y`.
  * Khoảng tin cậy Wilson $[L, U]$ quanh tỉ lệ $\hat{p}$ **không đối xứng** (ví dụ tại $\hat{p} = 0.0$, nhánh dưới bằng `0.0` còn nhánh trên bằng `0.0095`). Truyền mảng 2 hàng `yerr=[err_low, err_high]` vào `ax.bar(...)` cho phép vẽ chính xác nhánh dưới $\hat{p} - L$ và nhánh trên $U - \hat{p}$ riêng biệt.
  * `fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})` xóa dấu thời gian tạo file nhúng trong header PDF, giúp việc xuất đồ thị PDF mang tính tái lập sạch sẽ.

### 3.11 Băm nhị phân `Path.read_bytes` & Sinh hoán vị `itertools.permutations`

* **Xuất hiện ở:** [test_revision_completeness.py](../../../tests/test_revision_completeness.py).
* **Ý nghĩa cú pháp:**
  * `(PROJECT_ROOT / rel_path).read_bytes` đọc nguyên mảng `bytes` thô trên đĩa (không qua giải mã ký tự hay đổi dấu xuống dòng) rồi đưa thẳng vào `hashlib.sha256(...).hexdigest` để khóa bất biến từng byte của 6 file `sut/*.py`.
  * `itertools.permutations(("I", "D", "P", "R"))` sinh lười toàn bộ $4! = 24$ hoán vị thứ tự khóa của trạng thái biên $B_k$ để kiểm chứng toàn diện `MR5`.

### 3.12 Kiểm thử ngoại lệ `pytest.raises(..., match=...)` & Gọi lệnh ngoài `subprocess.run`

* **Xuất hiện ở:** [test_revision_completeness.py](../../../tests/test_revision_completeness.py) và [test_paper_and_bib.py](../../../tests/test_paper_and_bib.py).
* **Ý nghĩa cú pháp:**
  * `with pytest.raises(ValueError, match="Freeze hash mismatch"):` coi bài test là **ĐẠT** khi và chỉ khi khối lệnh bên trong ném đúng kiểu lỗi `ValueError` có thông điệp khớp biểu thức chính quy `"Freeze hash mismatch"`.
  * `subprocess.run(["pdfinfo", str(PDF_PATH)], capture_output=True, text=True, check=True)` gọi công cụ hệ thống `pdfinfo` / `pdftotext`, thu toàn bộ `stdout` dưới dạng chuỗi `str` (`text=True`) và tự động văng `CalledProcessError` nếu tiến trình trả mã thoát khác `0` (`check=True`).

---

## 4. Bản Đồ Điều Hướng 5 Chương Tài Liệu E4 (`00..04`)

Đọc tuần tự từ Chương 00 đến Chương 04 kết hợp bấm vào các liên kết tương đối để đối chiếu trực tiếp với mã nguồn Python và dữ liệu CSV trong kho:

| Chương | File tài liệu | File code / CSV / Test được giải phẫu | Câu hỏi trọng tâm được giải đáp |
| :---: | :--- | :--- | :--- |
| **00** | *(File hiện tại)* | [`Makefile`](../../../Makefile), [`configs/freeze.yaml`](../../../configs/freeze.yaml) | E4 giải quyết bài toán gì, chạy từ đâu, sơ đồ luồng gọi hàm và 12 cú pháp Python nâng cao hoạt động thế nào? |
| **01** | [01_Mo_Dun_Tiem_Nhieu_Va_8_Ho_So_Chuan_Hoa_noise_normalize.md](01_Mo_Dun_Tiem_Nhieu_Va_8_Ho_So_Chuan_Hoa_noise_normalize.md) | [`mr/noise.py`](../../../mr/noise.py) , [`mr/__init__.py`](../../../mr/__init__.py) , [`mr/normalize.py`](../../../mr/normalize.py)  | `_NoisyWorkflowA/B` tiêm 4 nguồn nhiễu `Z0–Z2` không xâm lấn `sut/` ra sao? 8 hồ sơ `N0..N3` & `N3_no_*` cô lập từng nguồn nhiễu thế nào? |
| **02** | [02_Giai_Phau_Chi_Tiet_exp_e4_py_Va_Do_Thi_E4.md](02_Giai_Phau_Chi_Tiet_exp_e4_py_Va_Do_Thi_E4.md) | [`exp/e4.py`](../../../exp/e4.py) , [`exp/plots.py`](../../../exp/plots.py)  | Toàn bộ 950 dòng `exp/e4.py` điều phối lưới 48 ô, `SameSeed` vs `EnvResample`, kiểm tra an toàn 34 mutant × ba mức nhiễu, các họ kiểm định z-test + Holm và vẽ 2 biểu đồ Wilson CI như thế nào? |
| **03** | [03_Giai_Ma_6_File_CSV_E4_Va_Doi_Soat_11070_Dong_runs_csv.md](03_Giai_Ma_6_File_CSV_E4_Va_Doi_Soat_11070_Dong_runs_csv.md) | [`data/runs.csv`](../../../data/runs.csv), [`e4.csv`](../../../tables/e4.csv), [`e4_stats.csv`](../../../tables/e4_stats.csv), [`e4_safety_check.csv`](../../../tables/e4_safety_check.csv), [`e4_component_ablation.csv`](../../../tables/e4_component_ablation.csv), [`e4_component_stats.csv`](../../../tables/e4_component_stats.csv) | Từng cột, từng công thức và con số trong bảy file CSV của E4 nói lên điều gì? Vì sao tổng kho dữ liệu khớp chính xác `814 + 316 + 3.062 + 9.804 = 13.996` dòng? |
| **04** | [04_Bo_Kiem_Thu_Toan_Cuc_test_e4_Va_Wave_1_2_3_Hardening.md](04_Bo_Kiem_Thu_Toan_Cuc_test_e4_Va_Wave_1_2_3_Hardening.md) | [`test_e4.py`](../../../tests/test_e4.py) , [test_revision_completeness.py](../../../tests/test_revision_completeness.py) , [test_revision_completeness.py](../../../tests/test_revision_completeness.py) , [test_paper_and_bib.py](../../../tests/test_paper_and_bib.py)  | Bộ 73 bài test `pytest` khóa chặt bất biến SHA-256 `sut/`, 24 hoán vị `MR5`, không rò rỉ seed, chống sửa `freeze_hash`, đối soát ngược từ `runs.csv` tới 25 file CSV và đồng bộ bài báo 8 trang ra sao? |
