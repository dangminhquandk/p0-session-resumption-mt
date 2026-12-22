# Chương 00: Lộ Trình Tổng Quan E1 & Từ Điển Cú Pháp Python Cốt Lõi

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## 1. Điểm Kích Hoạt Từ Dòng Lệnh: `Makefile` & `configs/freeze.yaml`

Mỗi khi bạn gõ `make e1` hoặc `make stress-e1` trong terminal, hệ thống thực chất không làm phép màu gì cả — nó chỉ dịch lệnh rút gọn đó thành một lệnh Python chuẩn mực trỏ vào file [`exp/e1.py`](../../../exp/e1.py) hoặc [`exp/e1_stress.py`](../../../exp/e1_stress.py).

### 1.1 Giải phẫu `Makefile` ([Makefile:L1-L25](../../../Makefile#L1-L25))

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

e1:
 $(PYTHON) -m exp.e1 --config $(CONFIG) --out $(OUT)

stress-e1:
 $(PYTHON) -X dev -m exp.e1_stress --rounds 120 --config $(CONFIG) --out tables/e1_stress_120.csv
```

* **Biến `PYTHON ?=`**: Dấu `?=` nghĩa là "gán giá trị mặc định nếu chưa có biến môi trường ghi đè". Nó tự tìm `.venv/bin/python` (môi trường ảo Python của dự án) trước, rồi mới rơi về `python3.11` hoặc `python3`.
* **`$(PYTHON) -m exp.e1`**: Tại sao lại dùng cờ `-m exp.e1` thay vì `python exp/e1.py`?
  * Khi chạy `python exp/e1.py`, Python chỉ đưa thư mục `exp/` vào đường dẫn tìm kiếm module (`sys.path`), nên câu lệnh `from gen.inputs import generate_inputs` bên trong `e1.py` sẽ **bị lỗi `ModuleNotFoundError: No module named 'gen'`**.
  * Khi chạy `python -m exp.e1` từ thư mục gốc `p0-session-resumption-mt/`, cờ **`-m` (module mode)** báo cho Python coi thư mục hiện tại là gói gốc, cho phép `exp/e1.py` import chéo sang `gen/`, `sut/`, `mr/` một cách hợp lệ.
* **Cờ `-X dev` trong `make stress-e1`**: Kích hoạt **Python Development Mode** — bật toàn bộ cảnh báo rò rỉ tài nguyên (`ResourceWarning`, ví dụ nếu quên `.close` kết nối SQLite `SQLiteLedger`) và kiểm tra bộ nhớ nghiêm ngặt hơn.
* **Các tham số `--config`, `--out`**: Là các **tham số dòng lệnh (CLI flags)** được thư viện `argparse` ở cuối `exp/e1.py` đọc vào.

### 1.2 Giải phẫu `configs/freeze.yaml` ([freeze.yaml:L1-L47](../../../configs/freeze.yaml#L1-L47))

YAML là định dạng file cấu hình dạng `key: value` (tương tự dictionary của Python). Khi `exp/e1.py` đọc [`configs/freeze.yaml`](../../../configs/freeze.yaml), các khóa mà E1 trực tiếp sử dụng gồm:

| Khóa trong YAML | Giá trị đóng băng | Ý nghĩa trong E1 |
| :-------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------- |
| `frozen` | `true` | Đánh dấu cấu hình đã khóa cứng cho bản nộp bài báo CCIS |
| `freeze_hash` | `"460ca275...6b9"` (64 ký tự hex) | Chữ ký SHA-256 của toàn bộ YAML (trừ dòng `freeze_hash`), được `make check` kiểm tra để chống sửa nhầm tham số |
| `base_seed` | `20261207` | Hạt giống ngẫu nhiên gốc. E1 dùng `20261207` cho Workflow A và `20261207 + 100 = 20261307` cho Workflow B |
| `e1_random_inputs_per_workflow` | `5` | Sinh đúng 5 đầu vào ngẫu nhiên tất định cho mỗi workflow A và B |
| `workflows.A` | `valid_cuts_without_dependents: 4`, `valid_cuts_with_dependents: 5`, `cut_classes: {1: start, 2: middle, 3: middle, 4: pre-effect, 5: post-commit}` | Quy định Workflow A có 4 hoặc 5 điểm cắt tùy nhánh `has_dependents` |
| `workflows.B` | `valid_cuts: 3`, `cut_classes: {1: start, 2: pre-effect, 3: post-commit}` | Quy định Workflow B luôn có 3 điểm cắt cố định |
| `default_norm_level` | `"N3"` | Bật cả 4 bộ lọc chuẩn hóa quan sát (bỏ timestamp, chuẩn hóa ID, bỏ token/nonce, sắp xếp danh sách không thứ tự) |
| `default_noise_level` | `"Z0"` | Không bơm nhiễu đồng hồ/trễ ghi ở E1 (nhiễu `Z1, Z2` dành riêng cho E4) |

---

## 2. Sơ Đồ Kiến Trúc & Luồng Gọi Hàm Toàn Cục Của E1

Sơ đồ dưới đây cho thấy toàn bộ "hệ mạch máu" bắt đầu từ `exp/e1.py` tỏa đi các file Python khác và kết thúc tại các file CSV đầu ra:

```mermaid
flowchart TD
    CFG["configs/freeze.yaml"] --> E1["exp/e1.py: run_e1"]
    E1 -->|"1. Kiểm tra YAML & cut"| CUTS["gen/cuts.py: validate_cuts_against_config, get_valid_cuts"]
    E1 -->|"2. Sinh 5 inputs/WF"| INP["gen/inputs.py: generate_inputs"]
    E1 -->|"3. Chạy MR1, MR3, MR4, MR5 & Idempotence"| REL["mr/relations.py: check_mr1..5, check_idempotence"]
    REL -->|"Tạo FakeClock"| CLK["sut/clock.py: FakeClock"]
    REL -->|"Tạo backend & session"| FAC["sut/__init__.py: create_backend, create_session"]
    FAC -->|"Workflow A"| WFA["sut/workflow_a.py: SubmissionStore, WorkflowA"]
    FAC -->|"Workflow B"| WFB["sut/workflow_b.py: WorkflowB"]
    WFB -->|"Ghi/đọc SQLite :memory:"| SQL["sut/sqlite_ledger.py: SQLiteLedger"]
    WFA -.->|"Kế thừa khung chuẩn"| BASE["sut/base.py: WorkflowSUT, CONFIG_TO_FLAGS"]
    WFB -.->|"Kế thừa khung chuẩn"| BASE
    REL -->|"Chuẩn hóa N3 & tìm trường lệch"| NORM["mr/normalize.py: normalize_obs, diff_normalized_obs"]
    E1 -->|"4. Đóng gói 17 cột & ghi lũy đẳng"| SCH["exp/schema.py: RunRecord, RUNS_CSV_COLUMNS"]
    E1 -->|"Xuất dữ liệu thô"| CSV1["data/runs.csv (814 dòng E1)"]
    E1 -->|"Xuất bảng tổng hợp"| CSV2["tables/e1.csv (12 dòng)"]
    E1 -->|"Xuất bảng kích thước theo lớp cắt"| CSV3["tables/e1_snapshot_by_cut.csv (7 dòng)"]
    E1 -->|"Xuất 8 phản ví dụ"| CSV4["tables/e1_counterexamples.csv (8 dòng)"]
    STRESS["exp/e1_stress.py: 120 vòng"] --> REL
    STRESS -->|"Xuất log stress"| CSV5["tables/e1_stress_120.csv (120 dòng)"]
```

---

## 3. Từ Điển 22 Cú Pháp Python Cốt Lõi Xuất Hiện Trong E1

Trước khi mổ xẻ từng dòng code của `exp/e1.py`, hãy nắm chắc 22 cấu trúc cú pháp Python xuất hiện lặp đi lặp lại trong toàn bộ mã nguồn E1. Mỗi mục đều lấy **ví dụ trích nguyên văn** từ chính repo này.

### 3.1 `from __future__ import annotations`

* **Xuất hiện ở:** Dòng đầu của hầu hết mọi file (`exp/e1.py:`, `sut/workflow_a.py:`...).
* **Ý nghĩa cú pháp:** Bảo Python **trì hoãn đánh giá các gợi ý kiểu (type hints)** sang dạng chuỗi, giúp viết gọn kiểu hiện đại như `str | None` hoặc `list[dict[str, Any]]` mà không bị lỗi cú pháp trên các phiên bản Python cũ hơn hoặc khi hai class tham chiếu chéo nhau.

### 3.2 Type Hints (Gợi ý kiểu dữ liệu)

Python là ngôn ngữ kiểu động (*dynamically typed*), nhưng codebase P0 viết rất chuẩn mực bằng cách gắn nhãn kiểu dữ liệu để người đọc và IDE biết rõ biến chứa gì:

* `n_cuts: int = 0` — Biến `n_cuts` là số nguyên.
* `tuple[str, ...]` — Bộ giá trị (`tuple`) chứa toàn chuỗi (`str`), số lượng phần tử tùy ý (`...`), ví dụ `WORKFLOWS: tuple[str, ...] = ("A", "B")` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)).
* `tuple[bool, bool, bool, bool]` — Bộ cố định đúng 4 giá trị `True`/`False`, đặt bí danh là `BoundaryFlags` ([sut/base.py:L1–L81](../../../sut/base.py#L1-L81)).
* `dict[str, Any]` — Từ điển có khóa là chuỗi (`str`), còn giá trị là kiểu bất kỳ (`Any` — có thể là số, chuỗi, list, dict lồng nhau).
* `str | None` — Dấu `|` nghĩa là **"hoặc"**: giá trị có thể là một chuỗi `str` HOẶC `None` (rỗng).
* `Callable[[str, dict[str, Any], FakeClock], Any]` — Kiểu hàm số: nhận 3 tham số có kiểu `(str, dict, FakeClock)` và trả về `Any` ([mr/relations.py:L1–L1038](../../../mr/relations.py#L1-L1038)).
* `-> None` — Hàm không trả về giá trị gì (chỉ thực hiện hành động phụ như ghi file hoặc in ra màn hình).

### 3.3 `@dataclass` và `@dataclass(frozen=True)`

* **Ví dụ:** `CounterexampleSpec` ([e1.py:L86–L92](../../../exp/e1.py#L86-L92)), `RunRecord` ([schema.py:L39–L84](../../../exp/schema.py#L39-L84)), `CheckResult` ([relations.py:L26–L43](../../../mr/relations.py#L26-L43)).
* **Ý nghĩa cú pháp:** Ký hiệu `@...` gọi là **Decorator** (bộ trang trí tự động sinh code bọc quanh class). `@dataclass` tự sinh sẵn hàm khởi tạo `__init__`, hàm in đẹp `__repr__`, và phép so sánh `==` dựa trên các thuộc tính khai báo bên trong. Thêm `frozen=True` biến đối tượng thành **bất biến (read-only)**: tạo xong không ai sửa được trường bên trong (nếu cố tình sửa sẽ văng lỗi `FrozenInstanceError`).

### 3.4 Lập trình Hướng đối tượng (`class`, `self`, `__init__`, `_private`)

* `class WorkflowA(WorkflowSUT):` — Định nghĩa lớp `WorkflowA` **kế thừa** từ lớp cha `WorkflowSUT`.
* `def __init__(self, ...)`: **Hàm dựng (Constructor)**, tự động chạy ngay khi tạo đối tượng mới (ví dụ `WorkflowA(...)`).
* `self`: Tham chiếu trỏ tới **chính đối tượng đang chạy** (tương đương `this` trong C++/Java). Mọi hàm thuộc class đều phải nhận `self` làm tham số đầu tiên (nhưng khi gọi như `sess.save(3)` thì Python tự truyền `sess` vào `self`).
* **Quy ước dấu gạch dưới `_` ở đầu tên:** Như `_load_config`, `_records`, `_event_log` — Python không khóa cứng quyền `private` như C++/Java, mà dùng dấu `_` đầu tên như **quy ước ngầm**: *"đây là biến/hàm nội bộ, code bên ngoài không nên gọi trực tiếp"*.

### 3.5 `ABC`, `@abstractmethod` và `@staticmethod`

* **Ví dụ:** [`sut/base.py:L1–L81`](../../../sut/base.py#L1-L81).
* `ABC` (*Abstract Base Class*): Lớp trừu tượng đóng vai trò **bản hợp đồng**. Không thể khởi tạo trực tiếp `WorkflowSUT`, mà các lớp con (`WorkflowA`, `WorkflowB`) **bắt buộc phải cài đặt** đủ mọi hàm gắn nhãn `@abstractmethod` (`run_step`, `save`, `restore`, `observe`...).
* `@staticmethod`: Hàm gắn trực tiếp vào class cho gọn tổ chức nhưng **không cần `self`** (không phụ thuộc trạng thái riêng của từng phiên), có thể gọi thẳng qua tên class như `WorkflowSUT.serialized_size_bytes(snap)`.

### 3.6 `pathlib.Path` và Toán tử `/` ghép đường dẫn

* **Ví dụ:** `tables_dir / "e1.csv"` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)).
* Trong Python hiện đại, dấu `/` giữa một đối tượng `Path` và một chuỗi không phải phép chia toán học, mà là **nối đường dẫn thư mục** an toàn trên cả macOS/Linux và Windows.
* `path.exists`: Kiểm tra file có tồn tại không.
* `path.parent.mkdir(parents=True, exist_ok=True)`: Lấy thư mục cha (`tables/`), tạo toàn bộ cây thư mục nếu thiếu (`parents=True`), và không báo lỗi nếu thư mục đã có sẵn (`exist_ok=True`).

### 3.7 Context Manager `with ... as handle:`

* **Ví dụ:** `with config_path.open("r", encoding="utf-8") as handle:` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)) và `with self._conn:` ([sqlite_ledger.py:L1–L364](../../../sut/sqlite_ledger.py#L1-L364)).
* **Ý nghĩa cú pháp:**
  * Với file: tự động gọi `.close` đóng file ngay khi thoát khối `with`, **kể cả khi bên trong xảy ra lỗi**.
  * Với kết nối SQLite `self._conn`: tự động mở một **giao dịch (transaction)** — chạy hết khối `with` không lỗi thì `COMMIT` (lưu vĩnh viễn), có lỗi thì `ROLLBACK` (hoàn tác sạch sẽ).

### 3.8 Năm cấu trúc tập hợp cốt lõi: `tuple`, `list`, `dict`, `set`, `frozenset`

* **`tuple (...)`**: Danh sách **cố định, không sửa được** sau khi tạo — ví dụ `("A", "B")`. Lưu ý: tuple có **1 phần tử** bắt buộc phải có dấu phẩy thừa như `(op_id,)` trong truy vấn SQL!
* **`list [...]`**: Danh sách **thay đổi được** (`.append`, `.extend`), giữ nguyên thứ tự thêm vào.
* **`dict {k: v}`**: Bảng băm ánh xạ khóa `k` $\to$ giá trị `v`. Truy cập `d[k]` sẽ báo lỗi `KeyError` nếu thiếu `k`; còn `d.get(k, default)` trả về `default` nếu thiếu `k`.
* **`set {...}`**: Tập hợp **không trùng lặp, không thứ tự**. Trong `e1.py:`, `diff_fields_set.update(res.diff_fields)` tự động gom tất cả tên trường bị lỗi qua nhiều lượt cắt mà không bao giờ bị trùng tên.
* **`frozenset`**: Giống `set` nhưng **bất biến**, dùng làm danh sách từ khóa chuẩn hóa cố định trong `mr/normalize.py`.

### 3.9 `collections.defaultdict(list)`

* **Ví dụ:** `cut_class_stats: dict[str, list[tuple[int, int, int]]] = defaultdict(list)` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)).
* **Tại sao dùng nó?** Với `dict` thường, nếu bạn viết `d["start"].append(x)` khi khóa `"start"` chưa từng tồn tại, Python báo ngay `KeyError`. `defaultdict(list)` tự động tạo sẵn một danh sách rỗng `[]` cho khóa mới ngay lần đầu bạn truy cập vào nó.

### 3.10 Giải nén Tuple & Unpacking (`enumerate`, `zip`, `*`, `**`)

* **`for idx, inp in enumerate(inputs):`** — `enumerate` vừa đếm chỉ số `0, 1, 2...` (`idx`) vừa lấy từng phần tử `inp`.
* **`use_i, use_d, use_p, use_r = flags`** — Rã một tuple 4 phần tử thành 4 biến rời cùng lúc.
* **`for b, s in zip(bks, structs)`** — `zip` ghép đôi phần tử thứ `i` của `bks` với phần tử thứ `i` của `structs`.
* **`(eff_warehouse_id, *item_ids)`** — Dấu `*` bung các phần tử của list `item_ids` thành các phần tử phẳng nối tiếp vào tuple.
* **`{**r, "dependents": ...}`** — Dấu `**` trải toàn bộ cặp `key: value` của dictionary `r` vào một dictionary mới (dùng để tạo bản sao nông không chung tham chiếu).

### 3.11 Comprehensions (List / Dict / Set Comprehension) & Generator Expression

Đây là cú pháp rút gọn cực kỳ phổ biến trong Python:

* **List comprehension:** `bks = [e[0] for e in entries]` — Duyệt từng bộ `e` trong `entries`, lấy phần tử đầu `e[0]` gom thành một `list` mới.
* **List comprehension lồng 2 lớp:** `[[row[col] for col in E1_TABLE_COLUMNS] for row in summary_rows]` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)) — Chuyển danh sách dictionary thành bảng 2 chiều (list các hàng) đúng thứ tự 18 cột để ghi CSV.
* **Dict comprehension:** `cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)) — Tạo từ điển ánh xạ số bước cắt (`1, 2, ...`) sang nhãn lớp cắt (`"start"`, `"middle"`, ...).
* **Generator expression (biểu thức sinh lười):** `sum(b / s for b, s in zip(bks, structs))` — Không tạo list trung gian trong RAM mà tính lần lượt từng tỉ số `b / s` rồi cộng dồn trực tiếp vào `sum(...)`.

### 3.12 `next(...)`, `any(...)`, `all(...)`

* `full_row = next(r for r in summary_rows if r["config"] == "full")` — Tìm **phần tử đầu tiên** thỏa điều kiện rồi dừng ngay (nếu không tìm thấy sẽ báo lỗi `StopIteration`).
* `any(f.startswith("personal_info") for f in diff_fields)` — Trả về `True` ngay khi gặp **ít nhất 1** phần tử thỏa điều kiện.
* `all(len(r) == 17 for r in rows)` — Chỉ trả về `True` khi **100% phần tử** đều thỏa điều kiện.

### 3.13 f-string & Định dạng Chuỗi / Số

* `f"op_A_{session_seq:04d}"` — `:04d` ép số nguyên đủ **4 chữ số**, thiếu thì chèn số `0` ở đầu (`0` $\to$ `"0000"`, `1` $\to$ `"0001"`).
* `f"{self.time_ms:.3f}"` — Làm tròn hiển thị đúng 3 chữ số thập phân.
* `f"{'WF':<3} {'Cuts':>4}"` — `<3` căn lề trái độ rộng 3 ký tự; `>4` căn lề phải độ rộng 4 ký tự (dùng trong `_print_summary`).
* `";".join(res.diff_fields)` — Nối một danh sách chuỗi thành 1 chuỗi duy nhất ngăn bởi dấu `;` (nếu list rỗng thì trả về `""`).
* `cfg_name.lstrip("-")` — Cắt ký tự `"-"` ở đầu chuỗi (`"-I"` $\to$ `"I"`).

### 3.14 Bắt & Ném Ngoại Lệ (`try ... except ... finally` và `raise`)

* `raise ValueError(...)` / `raise AssertionError(...)`: Chủ động dừng chương trình và báo lỗi rõ ràng khi dữ liệu đầu vào sai hoặc tiêu chí nghiệm thu của E1 bị vi phạm.
* `try: ... finally: _close_backend(backend)` ([mr/relations.py:L67–L71](../../../mr/relations.py#L67-L71)): Khối `finally` **luôn luôn được thực thi** dù khối `try` trả về kết quả sớm bằng `return` hay văng lỗi — bảo đảm kết nối SQLite `:memory:` luôn được đóng sạch sẽ.

### 3.15 Biểu thức điều kiện một dòng (Ternary Operator)

* `1 if res.killed else 0` ([e1.py:L1–L716](../../../exp/e1.py#L1-L716)) — Nếu `res.killed` khác `0` (đúng/Truthy) thì lấy `1`, ngược lại lấy `0`.

### 3.16 Khối `if __name__ == "__main__": main`

* Trong Python, nếu một file được file khác `import` vào, biến đặc biệt `__name__` mang tên module (vd `"exp.e1"`). Chỉ khi người dùng chạy trực tiếp `python -m exp.e1` thì `__name__` mới bằng `"__main__"`. Nhờ câu `if` này, các file test (`tests/test_e1.py`) có thể `from exp.e1 import run_e1` thoải mái mà không vô tình kích hoạt hàm `main`.

---

## 4. Bản Đồ Điều Hướng 8 Chương Tài Liệu

Bạn nên đọc tuần tự từ Chương 00 đến Chương 07, vừa đọc vừa mở file code gốc tương ứng bằng các đường dẫn bên dưới:

| Chương | File tài liệu | File code / CSV được giải phẫu | Câu hỏi trọng tâm được giải đáp |
| :----------: | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------- |
| **00** | *(File hiện tại)* | [`Makefile`](../../../Makefile), [`freeze.yaml`](../../../configs/freeze.yaml) | E1 làm gì, chạy từ đâu, 22 cú pháp Python nền tảng đọc như thế nào? |
| **01** | [01_Giai_Phau_Chi_Tiet_exp_e1_py_Tu_Dau_Den_Cuoi.md](01_Giai_Phau_Chi_Tiet_exp_e1_py_Tu_Dau_Den_Cuoi.md) | [`exp/e1.py`](../../../exp/e1.py)  | Toàn bộ 716 dòng của nhạc trưởng `e1.py` chạy từng bước ra sao? |
| **02** | [02_Bo_Sinh_Dau_Vao_Va_Diem_Cat_gen_inputs_cuts_schema.md](02_Bo_Sinh_Dau_Vao_Va_Diem_Cat_gen_inputs_cuts_schema.md) | [`exp/schema.py`](../../../exp/schema.py), [`gen/inputs.py`](../../../gen/inputs.py), [`gen/cuts.py`](../../../gen/cuts.py) | Tại sao 5 input tạo ra `23` cuts ở A và `15` cuts ở B? `RunRecord` 17 cột & `freeze_hash` hoạt động thế nào? |
| **03** | [03_Nen_Tang_SUT_Va_Workflow_A_base_clock_workflow_a.md](03_Nen_Tang_SUT_Va_Workflow_A_base_clock_workflow_a.md) | [`sut/base.py`](../../../sut/base.py), [`sut/clock.py`](../../../sut/clock.py), [`sut/__init__.py`](../../../sut/__init__.py), [`sut/workflow_a.py`](../../../sut/workflow_a.py) | `save`, `save_all_structural`, `save_all`, `restore`, `observe` bên trong Workflow A xử lý 4 khối `I, D, P, R` thế nào? |
| **04** | [04_So_Cai_SQLite_Va_Workflow_B_sqlite_ledger_workflow_b.md](04_So_Cai_SQLite_Va_Workflow_B_sqlite_ledger_workflow_b.md) | [`sut/sqlite_ledger.py`](../../../sut/sqlite_ledger.py), [`sut/workflow_b.py`](../../../sut/workflow_b.py) | SQLite `:memory:` trừ tiền, trừ kho, chống trùng `op_id` và xác nhận đơn trong Workflow B hoạt động ra sao? |
| **05** | [05_Bo_Oracle_Bien_Hinh_Va_Chuan_Hoa_mr_relations_normalize.md](05_Bo_Oracle_Bien_Hinh_Va_Chuan_Hoa_mr_relations_normalize.md) | [`mr/normalize.py`](../../../mr/normalize.py), [`mr/relations.py`](../../../mr/relations.py) | Tại sao `MR1`, `MR3`, `MR4`, `MR5` lại trực giao tuyệt đối và `N3` chuẩn hóa những gì? |
| **06** | [06_Giai_Ma_Toan_Bo_5_File_CSV_Output_Cua_E1.md](06_Giai_Ma_Toan_Bo_5_File_CSV_Output_Cua_E1.md) | [`runs.csv`](../../../data/runs.csv), [`e1.csv`](../../../tables/e1.csv), [`e1_snapshot_by_cut.csv`](../../../tables/e1_snapshot_by_cut.csv), [`e1_counterexamples.csv`](../../../tables/e1_counterexamples.csv), [`e1_stress_120.csv`](../../../tables/e1_stress_120.csv) | Từng cột, từng dòng và từng con số trong cả 5 file CSV đầu ra chứa thông tin gì? |
| **07** | [07_Stress_Test_120_Vong_Va_Bo_Unit_Test_e1_stress_test_e1.md](07_Stress_Test_120_Vong_Va_Bo_Unit_Test_e1_stress_test_e1.md) | [`exp/e1_stress.py`](../../../exp/e1_stress.py), [`tests/test_e1.py`](../../../tests/test_e1.py), [test_revision_completeness.py](../../../tests/test_revision_completeness.py) | `106,165` phép kiểm tra stress test chạy gì và bộ `pytest` khóa chặt những bất biến nào? |
