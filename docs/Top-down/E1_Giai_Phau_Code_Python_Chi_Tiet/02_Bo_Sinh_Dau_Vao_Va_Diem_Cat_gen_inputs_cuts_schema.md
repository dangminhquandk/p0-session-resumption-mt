# Chương 02: Bộ Sinh Đầu Vào, Điểm Cắt & Schema 17 Cột (`exp/schema.py`, `gen/inputs.py`, `gen/cuts.py`)

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Phần A: Giải Phẫu [`exp/schema.py`](../../../exp/schema.py) 

### A.1 Khai báo 17 cột & lớp `RunRecord` 

#### 1. Trích đoạn code gốc ([schema.py:L17–L85](../../../exp/schema.py#L17-L85))


```python
RUNS_CSV_COLUMNS: tuple[str, ...] = (
    "exp",
    "workflow",
    "mutant_id",
    "config",
    "strategy",
    "seed",
    "schedule_id",
    "cut_k",
    "cut_class",
    "n_interrupts",
    "killed",
    "mr_violated",
    "diff_fields",
    "runs_to_kill",
    "time_ms",
    "norm_level",
    "noise_level",
)


@dataclass(frozen=True)
class RunRecord:
    """Single execution row matching the 17-column ``data/runs.csv`` specification."""

    exp: str
    workflow: str
    mutant_id: str
    config: str
    strategy: str
    seed: int
    schedule_id: str
    cut_k: str
    cut_class: str
    n_interrupts: int
    killed: int
    mr_violated: str
    diff_fields: str
    runs_to_kill: int
    time_ms: float
    norm_level: str
    noise_level: str

    def to_row(self) -> list[str]:
        """Validate invariants and serialize fields in exact column order."""
        if self.killed not in (0, 1):
            raise ValueError(f"killed must be 0 or 1, got {self.killed!r}")
        if self.n_interrupts < 0:
            raise ValueError(f"n_interrupts must be >= 0, got {self.n_interrupts!r}")
        return [
            self.exp,
            self.workflow,
            self.mutant_id,
            self.config,
            self.strategy,
            str(self.seed),
            self.schedule_id,
            self.cut_k,
            self.cut_class,
            str(self.n_interrupts),
            str(self.killed),
            self.mr_violated,
            self.diff_fields,
            str(self.runs_to_kill),
            f"{self.time_ms:.3f}",
            self.norm_level,
            self.noise_level,
        ]

```
#### 2. Giải phẫu Cú pháp Python

* **`RUNS_CSV_COLUMNS`:** Tuple bất biến gồm đúng 17 tên cột chuẩn dùng chung cho cả E1, E2, E3, E4.
* **`@dataclass(frozen=True) class RunRecord:`** Định nghĩa một "bản ghi dòng" với 17 thuộc tính có kiểu rõ ràng (`str`, `int`, `float`).
* **`def to_row(self) -> list[str]:`** Phương thức chuyển đổi đối tượng `RunRecord` thành một danh sách 17 chuỗi `str` để `csv.writer.writerow(...)` ghi xuống đĩa.
  * Trước khi chuyển, hàm tự kiểm tra hai bất biến (`self.killed not in (0, 1)` và `self.n_interrupts < 0`).
  * `f"{self.time_ms:.3f}"`: Ép số thực `time_ms` thành chuỗi có đúng 3 chữ số sau dấu phẩy (vd `0.258`).

#### 3. Ý nghĩa Kỹ thuật

Mọi lượt chạy trong `exp/e1.py` đều phải tạo một `RunRecord(...)` và gọi `.to_row`. Nhờ lớp bọc này, `exp/e1.py` không bao giờ ghi nhầm thứ tự cột hay ghi giá trị `killed = 2` vào `data/runs.csv`.

---

### A.2 Khởi tạo, kiểm tra header & ghi lũy đẳng `runs.csv` 

#### 1. Trích đoạn code gốc ([schema.py:L87–L153](../../../exp/schema.py#L87-L153))


```python
def init_runs_csv(path: Path, overwrite: bool = False) -> None:
    """Create ``runs.csv`` with the canonical 17-column header."""
    if path.exists() and not overwrite:
        validate_runs_csv_header(path)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(RUNS_CSV_COLUMNS)


def validate_runs_csv_header(path: Path) -> None:
    """Raise ``ValueError`` or ``FileNotFoundError`` if CSV header mismatches schema."""
    if not path.exists():
        raise FileNotFoundError(f"runs.csv not found at: {path}")
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise ValueError(f"runs.csv is empty: {path}") from exc
    if tuple(header) != RUNS_CSV_COLUMNS:
        raise ValueError(
            f"Invalid runs.csv header in {path}.\n"
            f"Expected: {list(RUNS_CSV_COLUMNS)}\n"
            f"Actual:   {header}"
        )


def append_records(path: Path, records: Iterable[RunRecord]) -> None:
    """Validate header and append serialized ``RunRecord`` rows to ``path``."""
    validate_runs_csv_header(path)
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for record in records:
            writer.writerow(record.to_row())


_EXP_ORDER: dict[str, int] = {"E1": 1, "E2": 2, "E3": 3, "E4": 4}


def rewrite_runs_csv_for_exp(path: Path, exp_name: str, exp_records: Iterable[RunRecord]) -> None:
    """Idempotently replace all ``exp == exp_name`` rows in ``path`` while keeping canonical E1..E4 order."""
    init_runs_csv(path, overwrite=False)
    validate_runs_csv_header(path)

    preserved_rows: list[list[str]] = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if tuple(header) != RUNS_CSV_COLUMNS:
            raise ValueError(f"Unexpected header in {path}: {header}")
        for row in reader:
            if row and row[0] != exp_name:
                preserved_rows.append(row)

    new_rows = [rec.to_row() for rec in exp_records]
    all_rows = preserved_rows + new_rows
    all_rows.sort(key=lambda r: _EXP_ORDER.get(r[0], 99))

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(RUNS_CSV_COLUMNS)
        writer.writerows(all_rows)

    validate_runs_csv_header(path)

```



```python
def append_records(path: Path, records: Iterable[RunRecord]) -> None:
    """Validate header and append serialized ``RunRecord`` rows to ``path``."""
    validate_runs_csv_header(path)
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for record in records:
            writer.writerow(record.to_row())


_EXP_ORDER: dict[str, int] = {"E1": 1, "E2": 2, "E3": 3, "E4": 4}


def rewrite_runs_csv_for_exp(path: Path, exp_name: str, exp_records: Iterable[RunRecord]) -> None:
    """Idempotently replace all ``exp == exp_name`` rows in ``path`` while keeping canonical E1..E4 order."""
    init_runs_csv(path, overwrite=False)
    validate_runs_csv_header(path)

    preserved_rows: list[list[str]] = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if tuple(header) != RUNS_CSV_COLUMNS:
            raise ValueError(f"Unexpected header in {path}: {header}")
        for row in reader:
            if row and row[0] != exp_name:
                preserved_rows.append(row)

    new_rows = [rec.to_row() for rec in exp_records]
    all_rows = preserved_rows + new_rows
    all_rows.sort(key=lambda r: _EXP_ORDER.get(r[0], 99))

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(RUNS_CSV_COLUMNS)
        writer.writerows(all_rows)

    validate_runs_csv_header(path)
```

#### 2. Giải phẫu Cú pháp Python

* **`except StopIteration as exc: raise ValueError(...) from exc` :** Khi file CSV hoàn toàn rỗng (0 byte), hàm `next(reader)` ném lỗi `StopIteration`. Khối `except ... from exc` bắt lỗi đó và **chuỗi hóa ngoại lệ (exception chaining)** thành `ValueError` có thông báo dễ hiểu hơn (`runs.csv is empty`).
* **`tuple(header) != RUNS_CSV_COLUMNS` :** `csv.reader` trả về `list[str]`, nên phải bọc `tuple(header)` trước khi so sánh bằng `!=` với `RUNS_CSV_COLUMNS` (vốn là `tuple[str, ...]`), vì trong Python `["a"] == ("a",)` luôn trả về `False`!
* **`records: Iterable[RunRecord]` (``, ``):** `Iterable` là kiểu dữ liệu tổng quát cho bất kỳ thứ gì duyệt qua bằng vòng `for` được (`list`, `tuple`, hoặc generator).
* **`all_rows.sort(key=lambda r: _EXP_ORDER.get(r[0], 99))` :** Sắp xếp danh sách các hàng theo thứ tự thực nghiệm `E1 -> E2 -> E3 -> E4`. `lambda r: ...` là hàm ẩn danh 1 dòng lấy cột đầu `r[0]` tra vào từ điển `_EXP_ORDER`; nếu gặp nhãn lạ thì gán số `99` để đẩy xuống cuối. Lưu ý: `exp/e1.py` tự dùng hàm riêng `_rewrite_runs_csv_for_e1`, còn E2–E4 dùng `rewrite_runs_csv_for_exp` để giữ thứ tự chuẩn trong `data/runs.csv`.

---

### A.3 Kiểm chứng chữ ký đóng băng `freeze_hash` & CLI 

#### 1. Trích đoạn code gốc ([schema.py:L180–L271](../../../exp/schema.py#L180-L271))


```python
def compute_freeze_hash(cfg: dict[str, Any]) -> str:
    """Compute canonical SHA-256 hex digest of freeze configuration excluding ``freeze_hash``."""
    payload = {k: v for k, v in cfg.items() if k != "freeze_hash"}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_freeze_config(path: Path) -> str:
    """Validate frozen YAML integrity, SHA-256 ``freeze_hash``, and workflow cut definitions."""
    if not path.exists():
        raise FileNotFoundError(f"Freeze config not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    if not isinstance(cfg, dict):
        raise ValueError(f"Invalid YAML structure in {path}")
    if cfg.get("frozen") is not True:
        raise ValueError(f"Config {path} is not frozen (expected frozen: true)")

    recorded = cfg.get("freeze_hash")
    if not isinstance(recorded, str) or len(recorded) != 64:
        raise ValueError(f"Config {path} missing valid 64-char SHA-256 freeze_hash: {recorded!r}")
    expected = compute_freeze_hash(cfg)
    if recorded != expected:
        raise ValueError(
            f"Freeze hash mismatch in {path}: recorded={recorded}, computed={expected}"
        )

    validate_cuts_against_config(cfg)
    return expected


def run_scaffold_cli(exp_name: str, description: str) -> None:
    """Shared Day-1 CLI stub for ``exp/e1.py``..``exp/e4.py``."""
    parser = argparse.ArgumentParser(description=f"{exp_name}: {description}")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/default.yaml"),
        help="Path to experiment YAML configuration.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/runs.csv"),
        help="Path to output runs.csv file.",
    )
    args = parser.parse_args()
    validate_config(args.config)
    validate_runs_csv_header(args.out)
    print(
        f"[{exp_name}] Scaffold ready ({description}). "
        f"Config={args.config}, Output={args.out} (17-column header valid)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize or validate data/runs.csv schema and configuration."
    )
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument("--init", type=Path, help="Create runs.csv header if missing.")
    group.add_argument("--check", type=Path, help="Validate existing runs.csv header.")
    parser.add_argument("--check-config", type=Path, help="Validate YAML config structure.")
    parser.add_argument("--check-freeze", type=Path, help="Validate frozen YAML config and freeze_hash.")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing file when used with --init.",
    )
    args = parser.parse_args()

    if args.init is None and args.check is None and args.check_config is None and args.check_freeze is None:
        parser.error("one of --init, --check, --check-config, or --check-freeze is required")

    if args.init is not None:
        init_runs_csv(args.init, overwrite=args.overwrite)
        print(f"[schema] Initialized {args.init} with {len(RUNS_CSV_COLUMNS)} columns.")
    elif args.check is not None:
        validate_runs_csv_header(args.check)
        print(f"[schema] Validated {args.check}: {len(RUNS_CSV_COLUMNS)} columns OK.")

    if args.check_config is not None:
        validate_config(args.check_config)
        print(f"[schema] Validated config {args.check_config}: OK.")

    if args.check_freeze is not None:
        digest = validate_freeze_config(args.check_freeze)
        print(f"[schema] Validated freeze config {args.check_freeze}: sha256={digest[:16]}... OK.")


if __name__ == "__main__":
    main()
```

Schema runs.csv giữ 17 cột. Các phép chạy lại ghi thay thế theo exp, bảo toàn dòng của thực nghiệm khác. Toàn bộ file hiện có 13.996 dòng dữ liệu, chưa tính header. Hash cấu hình hiện là 460ca27545f631aa26823a0edf7d947b5094dd196316839e0336cd19f3e2d6b9. Kiểm tra hash xác nhận nội dung cấu hình, không tự chứng minh thiết kế thực nghiệm là công bằng.

## Phần B: Giải Phẫu [`gen/inputs.py`](../../../gen/inputs.py) 

### B.1 Hằng số từ vựng & Hàm sinh tệp đính kèm 1.500 byte 

#### 1. Trích đoạn code gốc ([inputs.py:L9–L31](../../../gen/inputs.py#L9-L31))


```python
_FIRST_NAMES = (
    "An", "Binh", "Chi", "Dung", "Giang", "Hai", "Khanh", "Linh", "Minh", "Nam",
    "Phuong", "Quan", "Thao", "Trang", "Tuan", "Vy",
)
_LAST_NAMES = (
    "Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu", "Dang", "Bui",
)
_RELATIONS = ("spouse", "child", "parent")
_PAYLOAD_ALPHABET = string.ascii_letters + string.digits + " _-.,;:"


def _make_attachment_payload(rng: random.Random, target_len: int = 1500) -> str:
    """Generate a deterministic ~1500-char payload using only the provided RNG."""
    chunks: list[str] = []
    current_len = 0
    block_idx = 0
    while current_len < target_len:
        token = "".join(rng.choices(_PAYLOAD_ALPHABET, k=48))
        line = f"REC{block_idx:03d}:{token}\n"
        chunks.append(line)
        current_len += len(line)
        block_idx += 1
    return "".join(chunks)[:target_len]
```
#### 2. Giải phẫu Cú pháp Python

* **`string.ascii_letters + string.digits + " _-.,;:"` :** Ghép bảng chữ cái `a-zA-Z`, chữ số `0-9` và vài ký tự dấu câu thành tập ký tự mẫu.
* **`rng.choices(_PAYLOAD_ALPHABET, k=48)` :** Rút ngẫu nhiên **có hoàn lại** 48 ký tự từ bảng chữ cái trên bằng bộ sinh `rng` cục bộ (tức đối tượng `random.Random(seed)` được truyền từ ngoài vào, tuyệt đối không dùng `random.choices` toàn cục!).
* **`"".join(chunks)[:target_len]` :** Nối tất cả các dòng lại rồi dùng **slicing `[:1500]`** cắt lấy đúng 1.500 ký tự đầu tiên.

#### 3. Ý nghĩa Kỹ thuật

Chuỗi 1.500 byte này đóng vai trò dữ liệu tệp đính kèm thô (`raw_content`) ở Bước 3 của Workflow A. Khi chạy bình thường, Workflow A chỉ giữ mã băm SHA-256 dài 64 ký tự trong trạng thái biên $B_k$, còn toàn bộ 1.500 ký tự thô nằm trong `_raw_attachment_buffer` (chỉ xuất hiện trong `save_all`, không nằm trong $B_k$ hay `save_all_structural`).

---

### B.2 Hàm sinh 1 input cho Workflow A (`_generate_workflow_a_input`, ``)

#### 1. Trích đoạn code gốc ([inputs.py:L34–L99](../../../gen/inputs.py#L34-L99))


```python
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
```
#### 2. Giải phẫu Cú pháp Python

* **`while other_uid_num == uid_num:` (``, ``):** Vòng lặp chống trùng ngẫu nhiên — bảo đảm `other_user_id` luôn khác `user_id` và `alt_device_id` luôn khác `device_id`.
* **`age = rng.randint(2, 68) if relation != "child" else rng.randint(1, 17)` :** Biểu thức điều kiện 1 dòng: nếu quan hệ là `"child"` thì tuổi chỉ nằm trong `1..17`, ngược lại nằm trong `2..68`.
* **Từ điển lồng nhau `steps` :** Khóa ngoài là số nguyên `1, 2, 3, 4, 5`, giá trị của mỗi bước là một dictionary chứa đúng dữ liệu cần gửi vào hàm `run_step(step_idx, payload)`.

#### 3. Ý nghĩa Kỹ thuật & Giá trị thực tế

Với `seed = 20261207`, `inputs[0]` của Workflow A (khi chạy thực tế) có:
* `user_id = "user_a_0_3340"`, `device_id = "dev_a_0_primary_418"`, `alt_device_id = "dev_a_0_alt_406"` (dùng cho nhánh (a) của `MR3`), `other_user_id = "user_a_other_0_6386"` & `other_device_id = "dev_a_other_0_185"` (dùng cho nhánh (b) của `MR3`).
* `has_dependents = False` (nên Bước 2 bị bỏ qua).
* Còn `inputs[2]` có `has_dependents = True` với 2 người phụ thuộc: `[{'name': 'Tran Dung 0', 'relation': 'spouse', 'age': 18}, {'name': 'Tran Dung 1', 'relation': 'spouse', 'age': 29}]`.

---

### B.3 Hàm sinh 1 input cho Workflow B (`_generate_workflow_b_input`, ``)

#### 1. Trích đoạn code gốc ([inputs.py:L102–L195](../../../gen/inputs.py#L102-L195))


```python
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
```
#### 2. Giải phẫu Cú pháp Python

* **`idx % 4 + 1` :** Phép chia lấy dư `%`: với `idx = 0..4` thì `warehouse_id` xoay vòng `wh_1, wh_2, wh_3, wh_4, wh_1`.
* **`rng.sample(catalog_items, k=n_ordered)` :** Khác với `rng.choices` (có thể bốc trùng 1 phần tử nhiều lần), `rng.sample` rút **không hoàn lại**, bảo đảm các mặt hàng được chọn trong 1 đơn hàng không bị trùng `item_id`.
* **`qty_by_item.get(entry["item_id"], 0)` :** Danh mục kho có 3–5 món (`catalog_items`), nhưng đơn hàng chỉ mua 1–3 món (`chosen_catalog`). Những món **không được mua** sẽ không có trong `qty_by_item`, nên `.get(..., 0)` trả về `0` thay vì lỗi `KeyError`.

#### 3. Ý nghĩa Kỹ thuật — Bất biến Dự phòng `>= 5x` (`Headroom`)

* Hãy nhìn `` và ``: tồn kho ban đầu `stock >= ordered_qty * 5` và số dư ban đầu `initial_balance > order_total * 5`.
* **Tại sao lại nhân 5?** Khi kiểm thử lỗi trùng lặp thanh toán (`-R` ở `MR4`, hoặc mutant thanh toán 2–3 lần), tiền và hàng trong SQLite bị trừ 2–3 lần liên tiếp. Nếu số dư chỉ đủ 1 lần, lần trừ thứ 2 sẽ bị âm và văng ngoại lệ sớm hoặc sai lệch không kiểm soát được. Dự phòng `>= 5x` bảo đảm tiền & kho luôn dương để oracle `MR4` ghi nhận **chính xác độ lệch định lượng** (`customer_balance`, `inventory_stock`, `ledger_count = 2`).
* Ví dụ thực tế trên `inputs[0]` của Workflow B (`seed = 20261307`): tổng đơn hàng `order_total = 1*158 + 4*97 + 1*170 = 716`, nên `initial_balance = 716 * 5 + 295 = 3875`.

---

### B.4 Hàm điều phối `generate_inputs` 

#### 1. Trích đoạn code gốc ([inputs.py:L198–L218](../../../gen/inputs.py#L198-L218))


```python
def generate_inputs(workflow_id: str, n: int, seed: int) -> list[dict[str, Any]]:
    """Generate ``n`` deterministic workflow inputs using ``random.Random(seed)`` only."""
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n!r}")
    if workflow_id not in ("A", "B"):
        raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
    if n == 0:
        return []

    rng = random.Random(seed)

    if workflow_id == "A":
        if n >= 2:
            n_true = (n + 1) // 2
            dep_flags = [True] * n_true + [False] * (n - n_true)
            rng.shuffle(dep_flags)
        else:
            dep_flags = [rng.choice([True, False])]
        return [_generate_workflow_a_input(rng, idx, dep_flags[idx]) for idx in range(n)]

    return [_generate_workflow_b_input(rng, idx) for idx in range(n)]
```
#### 2. Giải phẫu Cú pháp Python

* **`rng = random.Random(seed)` :** Tạo một máy sinh số ngẫu nhiên **độc lập cục bộ**, không chia sẻ trạng thái với phần còn lại của chương trình.
* **`n_true = (n + 1) // 2` :** Phép chia lấy phần nguyên `//`. Với `n = 5`, `(5 + 1) // 2 = 3`.
* **`[True] * 3 + [False] * 2` :** Toán tử `*` trên list nhân bản phần tử; toán tử `+` nối 2 list thành `[True, True, True, False, False]`.
* **`rng.shuffle(dep_flags)` :** Xáo trộn tại chỗ danh sách cờ trên. Với `seed = 20261207`, kết quả cố định luôn là `[False, False, True, True, True]`.

---

## Phần C: Giải Phẫu [`gen/cuts.py`](../../../gen/cuts.py) 

### C.1 Định nghĩa các điểm cắt hợp lệ 

#### 1. Trích đoạn code gốc ([cuts.py:L11–L78](../../../gen/cuts.py#L11-L78))


```python
@dataclass(frozen=True)
class CutPoint:
    """Valid interruption cut point and its semantic cut class."""

    cut_k: int
    cut_class: str


_CUTS_A_WITH_DEP: tuple[CutPoint, ...] = (
    CutPoint(1, "start"),
    CutPoint(2, "middle"),
    CutPoint(3, "middle"),
    CutPoint(4, "pre-effect"),
    CutPoint(5, "post-commit"),
)

_CUTS_A_NO_DEP: tuple[CutPoint, ...] = (
    CutPoint(1, "start"),
    CutPoint(3, "middle"),
    CutPoint(4, "pre-effect"),
    CutPoint(5, "post-commit"),
)

_CUTS_B: tuple[CutPoint, ...] = (
    CutPoint(1, "start"),
    CutPoint(2, "pre-effect"),
    CutPoint(3, "post-commit"),
)


def _resolve_has_dependents(input_data: dict[str, Any] | None) -> bool:
    """Resolve Workflow A branch flag consistently with WorkflowA.run_step(1)."""
    if input_data is None:
        return True
    s1 = get_step_payload(input_data, 1)
    has_s1 = isinstance(s1, dict) and "has_dependents" in s1
    s1_val = bool(s1["has_dependents"]) if has_s1 else False
    if "has_dependents" in input_data and bool(input_data["has_dependents"]) != s1_val:
        raise ValueError("Inconsistent has_dependents between input_data and steps[1]")
    return s1_val


def get_valid_cuts(workflow_id: str, input_data: dict[str, Any] | None = None) -> list[CutPoint]:
    """Return valid cut points for ``workflow_id`` (filtered by branching if ``input_data`` given)."""
    if workflow_id == "A":
        if input_data is not None and not _resolve_has_dependents(input_data):
            return list(_CUTS_A_NO_DEP)
        return list(_CUTS_A_WITH_DEP)
    if workflow_id == "B":
        return list(_CUTS_B)
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def steps_for_input(workflow_id: str, input_data: dict[str, Any]) -> list[int]:
    """Return the ordered list of step indices executed in a normal run of ``input_data``."""
    if workflow_id == "A":
        if _resolve_has_dependents(input_data):
            return [1, 2, 3, 4, 5]
        return [1, 3, 4, 5]
    if workflow_id == "B":
        return [1, 2, 3, 4]
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def total_steps_for_input(workflow_id: str, input_data: dict[str, Any]) -> int:
    """Return total step count ``m`` required to complete ``input_data``."""
    return len(steps_for_input(workflow_id, input_data))

```
#### 2. Giải phẫu Cú pháp Python

* `list(_CUTS_A_NO_DEP)` : Ép kiểu `tuple` sang `list` mới khi trả về để bên ngoài không sửa được tuple gốc.
* `input_data: dict[str, Any] | None = None`: Cho phép gọi `get_valid_cuts("A")` không cần truyền `input_data` (khi đó mặc định lấy đủ 5 điểm cắt).

#### 3. Bảng Giải Thích Con Số `23` (A) và `15` (B)

Với 5 đầu vào của E1 (`base_seed = 20261207`):

| Workflow | `input_idx` | `has_dependents` | Chuỗi bước chạy (`steps_for_input`) | Các điểm cắt hợp lệ (`get_valid_cuts`) | Số cắt |
| :---: | :---: | :---: | :--- | :--- | :---: |
| **A** | `0` | `False` | `[1, 3, 4, 5]` (4 bước) | `1 (start), 3 (middle), 4 (pre-effect), 5 (post-commit)` | `4` |
| **A** | `1` | `False` | `[1, 3, 4, 5]` (4 bước) | `1 (start), 3 (middle), 4 (pre-effect), 5 (post-commit)` | `4` |
| **A** | `2` | `True` | `[1, 2, 3, 4, 5]` (5 bước) | `1 (start), 2 (middle), 3 (middle), 4 (pre-effect), 5 (post-commit)` | `5` |
| **A** | `3` | `True` | `[1, 2, 3, 4, 5]` (5 bước) | `1 (start), 2 (middle), 3 (middle), 4 (pre-effect), 5 (post-commit)` | `5` |
| **A** | `4` | `True` | `[1, 2, 3, 4, 5]` (5 bước) | `1 (start), 2 (middle), 3 (middle), 4 (pre-effect), 5 (post-commit)` | `5` |
| **Tổng A** | **5 inputs** | `2 False, 3 True` | — | `start: 5, middle: 8, pre-effect: 5, post-commit: 5` | **`23`** |
| **B** | `0..4` | *(tuyến tính)* | `[1, 2, 3, 4]` (4 bước) | `1 (start), 2 (pre-effect), 3 (post-commit)` | `5 × 3 =` **`15`** |

*Lưu ý tại Workflow B:* Điểm cắt `k = 4` không tồn tại vì sau bước 4 (`confirm`) quy trình đã kết thúc hoàn toàn; điểm cắt `k = 3` (ngay sau bước 3 thanh toán, ngay trước bước 4 xác nhận) chính là lớp `post-commit`.

---

### C.2 Hàm tra payload, chạy tiền tố `execute_prefix_steps` & kiểm khớp YAML 

#### 1. Trích đoạn code gốc ([cuts.py:L80–L139](../../../gen/cuts.py#L80-L139))


```python
def get_step_payload(input_data: dict[str, Any], step_idx: int) -> dict[str, Any] | None:
    """Look up payload for ``step_idx`` supporting int or JSON-stringified dict keys."""
    steps = input_data.get("steps", {})
    if step_idx in steps:
        return steps[step_idx]
    str_key = str(step_idx)
    if str_key in steps:
        return steps[str_key]
    return None


def execute_prefix_steps(sut: WorkflowSUT, input_data: dict[str, Any], cut_k: int) -> int:
    """Execute workflow steps up to ``cut_k`` on ``sut`` and return count ``j`` executed."""
    workflow_id = sut.workflow_id
    valid_cuts = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
    if cut_k not in valid_cuts:
        raise ValueError(
            f"Invalid cut_k={cut_k!r} for workflow={workflow_id!r}; valid={sorted(valid_cuts)}"
        )

    prefix = [step for step in steps_for_input(workflow_id, input_data) if step <= cut_k]
    for step_idx in prefix:
        payload = get_step_payload(input_data, step_idx)
        if payload is None:
            raise KeyError(f"Missing payload for step {step_idx} in input_data")
        sut.run_step(step_idx, payload)
    return len(prefix)


def validate_cuts_against_config(cfg: dict[str, Any]) -> None:
    """Validate that YAML ``workflows`` cut definitions match canonical generator cuts."""
    workflows = cfg.get("workflows", {})
    if not workflows:
        return

    expected_by_wf: dict[str, dict[int, str]] = {
        "A": {cp.cut_k: cp.cut_class for cp in _CUTS_A_WITH_DEP},
        "B": {cp.cut_k: cp.cut_class for cp in _CUTS_B},
    }
    for wf_id, expected_map in expected_by_wf.items():
        if wf_id not in workflows:
            continue
        raw_classes = workflows[wf_id].get("cut_classes", {})
        parsed = {int(k): str(v) for k, v in raw_classes.items()}
        if parsed != expected_map:
            raise ValueError(
                f"Config workflows.{wf_id}.cut_classes mismatch: expected {expected_map}, got {parsed}"
            )
        if wf_id == "A":
            n_no_dep = int(workflows["A"].get("valid_cuts_without_dependents", len(_CUTS_A_NO_DEP)))
            n_with_dep = int(workflows["A"].get("valid_cuts_with_dependents", len(_CUTS_A_WITH_DEP)))
            if n_no_dep != len(_CUTS_A_NO_DEP) or n_with_dep != len(_CUTS_A_WITH_DEP):
                raise ValueError(
                    f"Config workflows.A cut counts mismatch: got ({n_no_dep}, {n_with_dep}), "
                    f"expected ({len(_CUTS_A_NO_DEP)}, {len(_CUTS_A_WITH_DEP)})"
                )
        elif wf_id == "B":
            n_cuts = int(workflows["B"].get("valid_cuts", len(_CUTS_B)))
            if n_cuts != len(_CUTS_B):
                raise ValueError(f"Config workflows.B.valid_cuts mismatch: got {n_cuts}, expected {len(_CUTS_B)}")
```



```python
def validate_cuts_against_config(cfg: dict[str, Any]) -> None:
    """Validate that YAML ``workflows`` cut definitions match the canonical generator cuts."""
    workflows = cfg.get("workflows", {})
    if not workflows:
        return

    expected_by_wf: dict[str, dict[int, str]] = {
        "A": {cp.cut_k: cp.cut_class for cp in _CUTS_A_WITH_DEP},
        "B": {cp.cut_k: cp.cut_class for cp in _CUTS_B},
    }
    for wf_id, expected_map in expected_by_wf.items():
        if wf_id not in workflows:
            continue
        raw_classes = workflows[wf_id].get("cut_classes", {})
        parsed = {int(k): str(v) for k, v in raw_classes.items()}
        if parsed != expected_map:
            raise ValueError(
                f"Config workflows.{wf_id}.cut_classes mismatch: expected {expected_map}, got {parsed}"
            )
        if wf_id == "A":
            n_no_dep = int(workflows["A"].get("valid_cuts_without_dependents", len(_CUTS_A_NO_DEP)))
            n_with_dep = int(workflows["A"].get("valid_cuts_with_dependents", len(_CUTS_A_WITH_DEP)))
            if n_no_dep != len(_CUTS_A_NO_DEP) or n_with_dep != len(_CUTS_A_WITH_DEP):
                raise ValueError(
                    f"Config workflows.A cut counts mismatch: got ({n_no_dep}, {n_with_dep}), "
                    f"expected ({len(_CUTS_A_NO_DEP)}, {len(_CUTS_A_WITH_DEP)})"
                )
        elif wf_id == "B":
            n_cuts = int(workflows["B"].get("valid_cuts", len(_CUTS_B)))
            if n_cuts != len(_CUTS_B):
                raise ValueError(f"Config workflows.B.valid_cuts mismatch: got {n_cuts}, expected {len(_CUTS_B)}")
```

#### 2. Giải phẫu Cú pháp Python & Điểm Rất Tinh Tế

* **`get_step_payload` :** Kiểm tra cả khóa kiểu số nguyên `step_idx` (`1`) lẫn khóa kiểu chuỗi `str(step_idx)` (`"1"`), phòng trường hợp `input_data` từng được lưu ra JSON (vốn ép mọi khóa dictionary thành chuỗi).
* **`valid_cuts = {cp.cut_k for cp in ...}` :** Set comprehension thu thập tập số nguyên các điểm cắt hợp lệ.
* **`validate_cuts_against_config` :** Dùng dict comprehension `{int(k): str(v) for k, v in raw_classes.items}` ép mọi khóa trong YAML về `int` rồi so sánh trực tiếp với bảng điểm cắt chuẩn trong code (`expected_by_wf`). Nếu ai đó sửa `freeze.yaml` sai số lượng hoặc nhãn `cut_classes`, `run_e1` sẽ dừng ngay trước khi chạy thí nghiệm.
* **Phân biệt `cut_k` và `j = len(prefix)` :**
  * Ví dụ: Với Workflow A `inputs[0]` (`has_dependents = False`), `steps_for_input` là `[1, 3, 4, 5]`, tổng số bước thực tế `m = 4`.
  * Nếu cắt tại **`cut_k = 3`**, danh sách `prefix` chỉ gồm `[1, 3]`, nên số bước đã chạy là **`j = 2`** (chứ không phải 3!).
  * Sau khi `restore`, số bước còn lại truyền vào `_run_remaining_steps(..., m - j)` là `4 - 2 = 2` bước (`4` và `5`), cực kỳ chính xác kể cả khi quy trình có rẽ nhánh bỏ qua bước 2!
