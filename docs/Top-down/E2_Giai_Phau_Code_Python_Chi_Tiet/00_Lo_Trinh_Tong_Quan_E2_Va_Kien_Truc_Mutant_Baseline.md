# Chương 00: Lộ Trình Tổng Quan E2 & Kiến Trúc Đột Biến Không Xâm Lấn vs. Baselines

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.


Đọc kèm [Chương 03a về oracle độc lập](03a_Oracle_Dac_Ta_Doc_Lap_va_Reference.md) để theo luồng SPEC và mô hình tham chiếu hiện tại.


---

## 1. Điểm Kích Hoạt Từ Dòng Lệnh: `Makefile` & `configs/freeze.yaml`

Khi bạn gõ `make e2` (hoặc chạy trọn bộ `make all`) ở thư mục gốc của dự án, `Makefile` gọi mô-đun điều phối [`exp/e2.py`](../../../exp/e2.py) bằng trình thông dịch Python trong môi trường ảo cùng cấu hình đóng băng [`configs/freeze.yaml`](../../../configs/freeze.yaml).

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

e2:
	$(PYTHON) -m exp.e2 --config $(CONFIG) --out $(OUT)

all: e1 e2 e3 e4
```

* **`$(PYTHON) -m exp.e2 --config $(CONFIG) --out $(OUT)`**:
  * Cờ `-m exp.e2` chạy `exp/e2.py` ở chế độ **package module** tính từ thư mục gốc repo, giúp Python phân giải trọn vẹn các lệnh import chéo sang `mut.*`, `base.*`, `gen.*`, `mr.*`, `sut.*`.
  * Hai cờ `--config configs/freeze.yaml` và `--out data/runs.csv` được truyền tường minh; hai cờ còn lại của `exp/e2.py` nhận giá trị mặc định từ `argparse` là `--tables-dir tables` và `--figs-dir figs`.
* **`PY_FILES` bao gồm `mut` và `base`**: Khác với nhánh chỉ có E1, lệnh `make check` ở E2 biên dịch kiểm tra cú pháp toàn bộ 6 gói `sut`, `mr`, `gen`, `mut`, `base`, `exp` và xác minh chữ ký SHA-256 `freeze_hash` của `configs/freeze.yaml`.
* **Tính lũy đẳng khi chạy `make all`**: `exp/e2.py` gọi `rewrite_runs_csv_for_exp(runs_out_path, "E2", e2_records)` để chỉ thay thế đúng các dòng `exp == "E2"` (316 dòng) trong `data/runs.csv` mà vẫn bảo toàn nguyên vẹn dữ liệu của `E1`, `E3`, `E4` theo đúng thứ tự chuẩn `E1 -> E2 -> E3 -> E4`.

### 1.2 Giải phẫu các tham số E2 trong `configs/freeze.yaml` ([freeze.yaml:L1-L47](../../../configs/freeze.yaml#L1-L47))

Khi `run_e2` nạp [`configs/freeze.yaml`](../../../configs/freeze.yaml), các tham số điều khiển trực tiếp thực nghiệm E2 gồm:

| Khóa trong YAML | Giá trị đóng băng | Vai trò kỹ thuật trong E2 |
| :--- | :--- | :--- |
| `frozen` / `freeze_hash` | `true` / `"460ca275...6b9"` | Khóa cứng toàn bộ cấu hình thực nghiệm bằng băm SHA-256 chuẩn hóa JSON |
| `base_seed` | `20261207` | Hạt giống gốc dùng để dẫn xuất các luồng sinh đầu vào tách biệt (không rò rỉ dữ liệu) |
| `e2_screening_inputs` | `50` | Số đầu vào ngẫu nhiên/workflow dùng riêng cho bước **sàng lọc mutant tương đương** (`36 -> 34`) |
| `e2_eval_inputs` | `50` | Số đầu vào ngẫu nhiên/workflow dùng riêng cho bước **đánh giá chính thức RQ2** |
| `e2_max_runs_per_mutant` | `300` | Ngân sách tối đa (`budget = 300` lịch kiểm thử) cho mỗi cặp `(config, target)` trước khi dừng |
| `default_norm_level` | `"N3"` | Mức chuẩn hóa đầy đủ 4 thành phần (timestamp, ID tự tăng, token/nonce, danh sách không thứ tự) |
| `default_noise_level` | `"Z0"` | Môi trường không bơm nhiễu đồng hồ/trễ ghi để cô lập thuần túy năng lực phát hiện lỗi ở RQ2 |
| `statistics.a12_threshold` | `0.64` | Ngưỡng kích thước hiệu ứng Vargha–Delaney $\hat{A}_{12} \ge 0.64$ (mức *medium-to-large*) |
| `statistics.correction` | `"holm"` | Hiệu chỉnh bội số Holm–Bonferroni step-down cho họ 3 phép so sánh cặp (`MR` vs `B1, B2, B4, B5`) |

### 1.3 Cơ chế Tách Biệt Hạt Giống (Zero Seed Leakage) Giữa Sàng Lọc và Đánh Giá

Một chi tiết thiết kế chuẩn mực về mặt phương pháp luận thực nghiệm trong E2 là **tập đầu vào dùng để sàng lọc mutant tương đương hoàn toàn rời nhau (disjoint) với tập đầu vào dùng để chấm điểm `MR, B1, B2, B4, B5`**:

| Giai đoạn | Công thức hạt giống Workflow A | Công thức hạt giống Workflow B | Nơi sử dụng |
| :--- | :--- | :--- | :--- |
| **E1 (RQ1)** | `base_seed + 0` (`20261207`) | `base_seed + 100` (`20261307`) | `exp/e1.py` (5 inputs/WF) |
| **Sàng lọc Mutant (Screening)** | `base_seed + 5100` (`20266307`) | `base_seed + 5200` (`20266407`) | `mut/filter.py` (50 inputs/WF; clock base `+6000`) |
| **Đánh giá Chính thức E2 (Eval)** | `base_seed + 2100` (`20263307`) | `base_seed + 2200` (`20263407`) | `exp/e2.py` (50 inputs/WF; lịch `S1` & `B1`) |

Nhờ sự tách biệt `+5100/+5200` với `+2100/+2200`, tập đầu vào sàng lọc tách khỏi đầu vào đánh giá MR/B1/B2/B4/B5. Hai bên vẫn chia sẻ bộ sinh input, mô hình workflow và một số helper, nên seed khác nhau chỉ giảm tái sử dụng mẫu.

---

## 2. Sơ Đồ Kiến Trúc & Luồng Gọi Hàm Toàn Cục Của E2

Sơ đồ dưới đây mô tả trọn vẹn đường đi của dữ liệu từ `configs/freeze.yaml` qua nhạc trưởng `exp/e2.py` tới các mô-đun đột biến `mut/*`, bộ chạy đối chứng `base/baselines.py`, bộ sinh lịch phân lớp `gen/schedules.py`, kiểm định thống kê `exp/stats.py`, vẽ đồ thị `exp/plots.py`, và 8 file CSV + 2 file hình đầu ra:

```mermaid
flowchart TD
A["36 mutant"] --> B["Oracle SPEC độc lập và lập luận tương đương"]
B --> C["34 mutant có lỗi"]
C --> D["MR/B1/B2/B4/B5 và bốn ablation"]
D --> E["316 dòng E2"]
E --> F["Kill rate McNemar, chi phí, RTK phạt"]
```

---

## 3. Từ Điển 14 Cú Pháp & Mẫu Thiết Kế Python Cốt Lõi Trong E2

Bên cạnh các cú pháp nền tảng đã học ở E1 (`@dataclass`, `Path`, `csv`, list/dict comprehension), thực nghiệm E2 sử dụng đậm nét **Lập trình Hướng đối tượng nâng cao (OOP Subclassing)** và **Lập trình Hàm (Closures / Factory Injection)** để đạt được một yêu cầu kỹ thuật khắt khe: **cấy 36 lỗi khác nhau vào hệ thống mà không sửa bất kỳ 1 ký tự nào trong thư mục `sut/`**. Dưới đây là 14 mẫu cú pháp Python bạn cần nắm vững trước khi đọc Chương `01..06`.

### 3.1 Kế thừa lớp con (OOP Subclassing) & Ghi đè phương thức (Method Overriding)

* **Trích đoạn từ [`mut/operators.py:L1–L734`](../../../mut/operators.py#L1-L734):**
  ```python
  class _M01A1WorkflowA(WorkflowA):
      def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
          snap = super.save(cut_k, flags)
          if "D" in snap:
              snap["D"]["email"] = ""
          return snap
  ```
* **Giải nghĩa cú pháp:**
  * `class _M01A1WorkflowA(WorkflowA):` tạo một lớp mới **kế thừa 100% thuộc tính và hàm** (`__init__`, `run_step`, `restore`, `observe`, ...) từ lớp cha `WorkflowA`.
  * Khi định nghĩa lại hàm `def save(...)` trùng tên với lớp cha, Python thực hiện **ghi đè phương thức (method overriding)**: mọi lời gọi `sut.save(...)` trên đối tượng thuộc lớp `_M01A1WorkflowA` sẽ chạy phiên bản hàm mới này thay vì bản gốc của `WorkflowA`.

### 3.2 Hàm `super` — Gọi lại hành vi chuẩn của lớp cha

* **Xuất hiện dày đặc trong `mut/operators.py` và `mut/patterns.py`:** `snap = super.save(cut_k, flags)` hoặc `ok = super.restore(snapshot, user_id, device_id)`.
* **Giải nghĩa cú pháp:** `super` trả về đối tượng ủy quyền trỏ lên lớp cha trực tiếp (`WorkflowA` hoặc `WorkflowB`). Nhờ `super`, lớp mutant **không cần copy-paste hàng chục dòng code `save` hay `restore` của lớp gốc**, mà chỉ cần:
  1. Gọi `super` để thực hiện bước chuẩn (hoặc sửa dữ liệu trước khi đưa vào `super`),
  2. Chọc đúng 1–2 dòng làm hỏng trường mục tiêu (`snap["D"]["email"] = ""`),
  3. Trả kết quả đã bị tiêm lỗi ra ngoài.

### 3.3 Gom và bung đối số vạn năng `*args: Any, **kwargs: Any`

* **Trích đoạn từ [`mut/operators.py:L1–L734`](../../../mut/operators.py#L1-L734) và [`L1–L734`](../../../mut/operators.py#L1-L734):**
  ```python
  class _NoDedupeSubmissionStore(SubmissionStore):
      def submit(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
          kwargs["dedupe_enabled"] = False
          return super.submit(*args, **kwargs)
  ```
* **Giải nghĩa cú pháp:**
  * Trong khai báo hàm `def submit(self, *args, **kwargs)`: `*args` gom toàn bộ **đối số truyền theo vị trí** vào một `tuple`, còn `**kwargs` gom toàn bộ **đối số truyền theo tên khóa (`key=value`)** vào một `dict`.
  * Nhờ vậy `_NoDedupeSubmissionStore.submit` không cần liệt kê lại cả 12 tham số của `SubmissionStore.submit(...)`; nó chỉ cần ép đè `kwargs["dedupe_enabled"] = False` rồi bung ngược `*args, **kwargs` truyền lên `super.submit(*args, **kwargs)`.

### 3.4 Closure & Factory Functions (Tiêm phụ thuộc bằng hàm nhà máy)

* **Trích đoạn từ [`mut/operators.py:L1–L734`](../../../mut/operators.py#L1-L734):**
  ```python
  def _make_session_wrapper_factories(
      target_wf: str,
      mutant_cls: type[WorkflowA] | type[WorkflowB],
  ) -> tuple[BackendFactory, SessionFactory]:
      def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
          return sut_pkg.create_backend(workflow_id, input_data, clock)

      def session_factory(workflow_id: str, backend: Any, clock: FakeClock, ...) -> Any:
          if workflow_id == target_wf:
              ...
              return mutant_cls(...)
          return sut_pkg.create_session(...)

      return backend_factory, session_factory
  ```
* **Giải nghĩa cú pháp:**
  * Python cho phép **định nghĩa hàm bên trong một hàm khác** (`def session_factory` nằm bên trong `def _make_session_wrapper_factories`) và trả hai hàm con đó ra ngoài như giá trị dữ liệu.
  * Khi `session_factory` được trả ra ngoài, nó vẫn **"nhớ" (khép kín / close over)** hai biến `target_wf` và `mutant_cls` của hàm bao ngoài — cấu trúc này gọi là **Closure**.
  * Khi `check_mr1(..., backend_factory=bf, session_factory=sf)` chạy, nó chỉ việc gọi `sf(...)` mà không hề biết bên dưới đang khởi tạo `WorkflowA` chuẩn hay `_M01A1WorkflowA` đột biến!

### 3.5 Gợi ý kiểu `type[ClassA]` — Truyền bản thân Class như một giá trị

* **Ví dụ:** `mutant_cls: type[WorkflowA] | type[WorkflowB]` ([mut/operators.py:L1–L734](../../../mut/operators.py#L1-L734)).
* **Phân biệt cực kỳ quan trọng:**
  * `x: WorkflowA` nghĩa là `x` là **một thể hiện (instance)** đã được tạo ra bằng `WorkflowA(...)`.
  * `mutant_cls: type[WorkflowA]` nghĩa là `mutant_cls` là **bản thân cái khuôn Class** (`WorkflowA` hoặc lớp con `_M01A1WorkflowA`, chưa có dấu ngoặc ``), để bên trong factory mới gọi `mutant_cls(store=..., clock=...)` tạo ra đối tượng mới cho từng phiên!

### 3.6 Biểu thức hàm ẩn danh `lambda`

* **Xuất hiện ở 2 vai trò khác nhau trong E2:**
  1. **Trì hoãn gọi hàm không tham số** ([mut/operators.py:L1–L734](../../../mut/operators.py#L1-L734)):
     `make_factories=lambda: _make_session_wrapper_factories("A", _M01A1WorkflowA)`
     Tạo một hàm ngắn không tên, không nhận tham số (`lambda:`), khi nào gọi `spec.make_factories` thì mới thực sự sinh cặp `(bf, sf)`.
  2. **Hàm trích xuất vector số liệu theo tên baseline `b`** ([exp/e2.py:L1–L710](../../../exp/e2.py#L1-L710)):
     `lambda b: [float(outcomes_by_cfg[b][m.mutant_id].killed) for m in valid_mutants]`
     Tương đương viết `def extract_base(b): return [...]` nhưng gói gọn ngay trong một tuple cấu hình vòng lặp thống kê.

### 3.7 `@dataclass(frozen=True)` kết hợp trường mặc định & trường hàm `Callable`

* **Ví dụ:** `MutantSpec` ([mut/registry.py:L23–L33](../../../mut/registry.py#L23-L33)):
  ```python
  @dataclass(frozen=True)
  class MutantSpec:
      ...
      make_factories: Callable[[], tuple[BackendFactory, SessionFactory]]
      is_equivalent_candidate: bool = False
  ```
* `Callable[[], tuple[BackendFactory, SessionFactory]]`: Danh sách tham số đầu vào `[]` rỗng nghĩa là hàm không nhận đối số nào, và trả về một tuple gồm 2 hàm factory.
* Trường có giá trị mặc định (`is_equivalent_candidate: bool = False`) bắt buộc phải đặt **ở cuối dataclass** (sau tất cả các trường không có mặc định); nhờ vậy 34 mutant thường không cần khai báo trường này, chỉ riêng 2 ứng viên tương đương mới ghi `is_equivalent_candidate=True`.

### 3.8 Ghi đè `@staticmethod` trong lớp con

* **Ví dụ:** `_P03WorkflowB._normalize_items` ([mut/patterns.py:L42–L65](../../../mut/patterns.py#L42-L65)).
* Trong `WorkflowB` gốc ([sut/workflow_b.py:L13–L319](../../../sut/workflow_b.py#L13-L319)), `self._normalize_items(...)` dùng `int(it["qty"])` nên nếu thiếu khóa `"qty"` sẽ ném lỗi `KeyError` ngay. Lớp con `_P03WorkflowB` ghi đè `@staticmethod def _normalize_items(...)` đổi thành `int(it.get("qty", 0))` để mô phỏng lỗi thực tế: di trú schema sai tên trường (`quantity_str` vs `qty`) nhưng hàm đọc lại âm thầm ép về `0` thay vì báo lỗi!

### 3.9 `copy.deepcopy(...)` — Sao chép sâu cây dữ liệu lồng nhau

* **Ví dụ:** `patched = copy.deepcopy(snapshot)` ([mut/operators.py:L1–L734](../../../mut/operators.py#L1-L734)).
* `snapshot` là một dictionary lồng nhiều tầng (`snapshot["I"]["user_id"]`, `snapshot["D"]["items"][0]["qty"]`). Nếu chỉ dùng `dict(snapshot)` (sao chép nông / *shallow copy*), các dictionary con bên trong vẫn trỏ chung vùng nhớ với `snapshot` gốc của bộ kiểm thử! `copy.deepcopy(snapshot)` nhân bản đệ quy toàn bộ các tầng bên trong, giúp mutant thoải mái sửa `patched["I"]["user_id"] = user_id` mà không làm ô nhiễm biến `snapshot` phía người gọi.

### 3.10 `dict.pop(key, default)` — Vừa lấy giá trị vừa xóa khóa

* **Ví dụ:** `d["applicant_name"] = d.pop("full_name", "")` ([mut/operators.py:L1–L734](../../../mut/operators.py#L1-L734)) và `snap["P"].pop("has_dependents", None)` ([mut/operators.py:L1–L734](../../../mut/operators.py#L1-L734)).
* `d.pop("full_name", "")` xóa khóa `"full_name"` khỏi từ điển `d` và trả về giá trị cũ của nó (hoặc `""` nếu không có). Một dòng duy nhất mô phỏng hoàn hảo thao tác **đổi tên khóa schema** (`full_name -> applicant_name`) hoặc **làm rơi cờ rẽ nhánh** (`has_dependents`).

### 3.11 Phản chiếu động `getattr(...)` và `setattr(...)`

* **Ví dụ:** [`mut/operators.py:L1–L734`](../../../mut/operators.py#L1-L734) (mutant `M21_A`):
  ```python
  cached = getattr(self.store, "_first_draft_d", None)
  if cached is None:
      setattr(self.store, "_first_draft_d", copy.deepcopy(snap["D"]))
  ```
* `getattr(obj, "ten_thuoc_tinh", mac_dinh)` đọc thuộc tính `"_first_draft_d"` trên đối tượng `self.store`; nếu chưa tồn tại thì trả về `None` thay vì báo lỗi `AttributeError`.
* `setattr(obj, "ten_thuoc_tinh", gia_tri)` gắn động thuộc tính mới lên `self.store` ngay lúc chạy! Nhờ mẹo này, `M21_A` lưu nháp `D` của lần `Save` đầu tiên vào `SubmissionStore` (vốn sống xuyên suốt nhiều phiên `session_seq = 0, 1, 2...`), để ở lần `Save` thứ hai nó ghi đè bản nháp cũ đè lên dữ liệu mới — một lỗi chỉ có thể bị bắt bởi **ngắt nhiều lần `MR2`**!

### 3.12 Câu lệnh `del` đánh dấu biến không sử dụng

* **Ví dụ:** `del input_data, clock` ([mut/operators.py:L1–L734](../../../mut/operators.py#L1-L734)).
* Hàm `backend_factory(workflow_id, input_data, clock)` bắt buộc phải nhận đủ 3 tham số để khớp chữ ký kiểu `BackendFactory`, nhưng `SubmissionStore` của Workflow A không cần `input_data` hay `clock`. Viết `del input_data, clock` xóa tham chiếu cục bộ ngay đầu hàm, vừa giúp trình kiểm tra mã nguồn (linter) hiểu rõ tác giả cố ý không dùng 2 tham số này, vừa tránh dùng nhầm ở các dòng dưới.

### 3.13 Biểu thức sinh hai vòng lặp phẳng (Double-loop Generator Expression)

* **Ví dụ:** [`exp/e2.py:L1–L710`](../../../exp/e2.py#L1-L710):
  ```python
  any(
      df == tok or (tok.endswith(".") and df.startswith(tok))
      for df in o_mr.diff_fields
      for tok in domain_tokens
  )
  ```
* Hai mệnh đề `for df in ... for tok in ...` nối tiếp nhau tương đương với **2 vòng lặp `for` lồng nhau** (vòng ngoài duyệt từng trường lệch thực tế `df`, vòng trong duyệt từng mẫu tiền tố/tên miền kỳ vọng `tok`). Ngay khi tìm được 1 cặp `(df, tok)` khớp chính xác (`df == tok`) hoặc khớp tiền tố phân cấp (`tok == "personal_info."` và `df == "personal_info.email"`), hàm `any(...)` lập tức trả về `True` (*short-circuit*).

### 3.14 Mô-đun `statistics` và Kiểu giao diện `typing.Sequence`

* `statistics.mean(xs)` và `statistics.median(xs)` ([exp/e2.py:L1–L710](../../../exp/e2.py#L1-L710)): Thư viện thống kê chuẩn của Python tính trung bình cộng và trung vị (nếu số phần tử chẵn thì lấy trung bình của 2 phần tử giữa). Lưu ý cả hai hàm này sẽ ném `StatisticsError` nếu truyền list rỗng, nên code luôn rào điều kiện `if rtk_killed else 0.0` (ví dụ `B1` diệt `0` mutant nên `rtk_killed == []` $\to$ trả về `0.0` an toàn).
* `Sequence[MutantSpec]` ([mut/filter.py:L1–L290](../../../mut/filter.py#L1-L290)): Kiểu tổng quát chấp nhận **mọi dãy có thứ tự, chỉ đọc** (cả `list` lẫn `tuple`), linh hoạt và an toàn hơn việc ép người gọi bắt buộc phải truyền `list[...]`.

---

## 4. Bản Đồ Điều Hướng 7 Chương Tài Liệu Giải Phẫu Code E2

Hãy đọc tuần tự từ Chương `00` đến Chương `06`, kết hợp mở đối chiếu từng dòng code Python gốc qua các liên kết tương đối:

| Chương | File tài liệu | File code / CSV / Đồ thị được giải phẫu | Câu hỏi trọng tâm được giải đáp |
| :---: | :--- | :--- | :--- |
| **00** | *(File hiện tại)* | [`Makefile`](../../../Makefile), [`configs/freeze.yaml`](../../../configs/freeze.yaml) | E2 trả lời câu hỏi gì, tách hạt giống thế nào, và 14 mẫu OOP/Closure cốt lõi hoạt động ra sao? |
| **01** | [01_Giai_Phau_Chi_Tiet_exp_e2_py_Tu_Dau_Den_Cuoi.md](01_Giai_Phau_Chi_Tiet_exp_e2_py_Tu_Dau_Den_Cuoi.md) | [`exp/e2.py`](../../../exp/e2.py)  | Nhạc trưởng `e2.py` điều phối kiểm tra Golden 0-FA, sàng lọc `36 -> 34`, chạy ma trận `34 x 9`, định vị lỗi, kiểm định thống kê và xuất bảng/hình như thế nào? |
| **02** | [02_Kho_Dot_Bien_Khong_Xam_Lan_mut_registry_operators_patterns.md](02_Kho_Dot_Bien_Khong_Xam_Lan_mut_registry_operators_patterns.md) | [`mut/__init__.py`](../../../mut/__init__.py), [`mut/registry.py`](../../../mut/registry.py), [`mut/operators.py`](../../../mut/operators.py) , [`mut/patterns.py`](../../../mut/patterns.py)  | Từng lớp con trong 30 mutant sinh tự động (`M01..M21`, gồm cả 2 ứng viên tương đương) và 6 mutant mẫu lỗi thực tế (`P01..P06`) phá hỏng trạng thái khôi phục bằng cách nào mà không đụng vào `sut/`? |
| **03** | [03_Bo_Sang_Loc_Tuong_Duong_Va_Witness_mut_filter.md](03_Bo_Sang_Loc_Tuong_Duong_Va_Witness_mut_filter.md) | [`mut/filter.py`](../../../mut/filter.py)  | Bộ lọc 50 đầu vào dò tìm bằng chứng tiêu diệt (*witness*) qua `B1, MR1, MR3, MR4, MR5, MR2` và tự phát lại (*replay*) để loại chính xác `M02_A_eq`, `M18_B_eq` ra sao? |
| **04** | [04_Bo_Chay_Baselines_Va_Lich_Phan_Lop_S1_baselines_schedules.md](04_Bo_Chay_Baselines_Va_Lich_Phan_Lop_S1_baselines_schedules.md) | [`base/__init__.py`](../../../base/__init__.py), [`base/baselines.py`](../../../base/baselines.py), [`gen/schedules.py`](../../../gen/schedules.py) | Ba đối chứng `B1, B2, B4, B5` khác `MR` ở điểm nào, và thuật toán lập lịch phân lớp vòng tròn `S1` sinh 300 lịch kiểm thử tất định ra sao? |
| **05** | [05_Thong_Ke_Phi_Tham_So_Va_Do_Thi_E2_stats_plots.md](05_Thong_Ke_Phi_Tham_So_Va_Do_Thi_E2_stats_plots.md) | [`exp/stats.py`](../../../exp/stats.py), [`exp/plots.py`](../../../exp/plots.py) | Phép kiểm Wilcoxon ghép cặp, kích thước hiệu ứng $\hat{A}_{12}$, hiệu chỉnh Holm step-down và biểu đồ `figs/e2_kill_by_class.pdf` được tính toán & vẽ từng pixel thế nào? |
| **06** | [06_Giai_Ma_8_File_CSV_E2_Va_Bo_Unit_Test_test_e2.md](06_Giai_Ma_8_File_CSV_E2_Va_Bo_Unit_Test_test_e2.md) | `data/runs.csv` (316 dòng E2), `tables/mutants_manifest.csv`, 6 bảng `tables/e2_*.csv`, [`tests/test_e2.py`](../../../tests/test_e2.py) | Từng con số trong 8 file CSV đầu ra khớp với nhau như thế nào và bộ unit test `test_e2.py` khóa cứng những bất biến khoa học nào? |
