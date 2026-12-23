# Chương 05: Bộ Oracle Biến Hình & Chuẩn Hóa (`mr/normalize.py`, `mr/relations.py`)

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Phần A: Giải Phẫu [`mr/normalize.py`](../../../mr/normalize.py) 

### A.1 Tại sao không thể so sánh thô `obs_w == obs_post`?

Khi chạy liền mạch $W(x)$, `FakeClock` chỉ tiến `+1s` mỗi bước (`4` hoặc `5` giây). Khi chạy có ngắt quãng `Save -> Restore`, hàm `restore` tự tiến `+60s` và sinh lại `session_token` + `nonce` mới! Vì vậy nếu so sánh thô (`N0`), **100% các lần khôi phục đúng đều báo lỗi giả** do khác `timestamps`, `session_token` và `nonce`. Chuẩn hóa `N3` giải quyết chính xác bài toán này.

### A.2 Các cấu hình chuẩn hóa & Bộ quy tắc phân loại khóa 

#### 1. Trích đoạn code gốc ([normalize.py:L9–L33](../../../mr/normalize.py#L9-L33))


```python
VALID_NORM_LEVELS: tuple[str, ...] = ("N0", "N1", "N2", "N3")
NORM_PROFILE_FLAGS: dict[str, tuple[bool, bool, bool, bool]] = {
    "N0": (False, False, False, False),
    "N1": (True, False, False, False),
    "N2": (True, True, False, False),
    "N3": (True, True, True, True),
    "N3_no_timestamps": (False, True, True, True),
    "N3_no_ids": (True, False, True, True),
    "N3_no_tokens": (True, True, False, True),
    "N3_no_unordered": (True, True, True, False),
}
VALID_NORM_PROFILES: tuple[str, ...] = tuple(NORM_PROFILE_FLAGS.keys())

_TIMESTAMP_KEYS: frozenset[str] = frozenset(
    {"timestamps", "created_at", "updated_at", "submitted_at"}
)
_ID_KEYS: frozenset[str] = frozenset(
    {"record_id", "submission_ids", "order_id", "ledger_entry_ids"}
)
_INVOICE_KEYS: frozenset[str] = frozenset({"invoice_no"})
_EPHEMERAL_KEYS: frozenset[str] = frozenset({"session_token", "nonce"})
_UNORDERED_LIST_KEYS: frozenset[str] = frozenset({"unordered_tags", "dependents", "items"})
_DRILL_KEYS: frozenset[str] = frozenset({"final_record", "final_order"})
_NESTED_STRUCT_KEYS: frozenset[str] = frozenset({"personal_info"})

```
#### 2. Giải phẫu Cú pháp Python

* **`frozenset({...})`:** Tập hợp **bất biến**. So với `list`, toán tử `key in _TIMESTAMP_KEYS` trên `frozenset` có tốc độ tra cứu $O(1)$ (hằng số) và không thể bị code khác vô tình `.add` hay `.remove`.
* **4 bậc chuẩn hóa `(use_ts, use_ids, use_tokens, use_unordered)`:**
  * `N0`: Tắt hết (`False, False, False, False`) — giữ nguyên dữ liệu thô.
  * `N1`: Bỏ các khóa thời gian (`_TIMESTAMP_KEYS`).
  * `N2`: Bỏ thời gian + Chuẩn hóa ID/số hóa đơn (`_ID_KEYS`, `_INVOICE_KEYS`).
  * `N3`: Bật cả 4 — Bỏ thời gian + Chuẩn hóa ID + Bỏ token/nonce (`_EPHEMERAL_KEYS`) + Sắp xếp danh sách không thứ tự (`_UNORDERED_LIST_KEYS`). *(E1 dùng `N3` làm mặc định).*

---

### A.3 Chuẩn hóa ID tự sinh (`_IdCanonicalizer`, ``) & Đệ quy `_normalize_value` 

#### 1. Trích đoạn code gốc ([normalize.py:L35–L111](../../../mr/normalize.py#L35-L111))


```python
class _IdCanonicalizer:
    """Assigns deterministic sequential tags ('id_0', 'inv_0', ...) within one Obs."""

    def __init__(self) -> None:
        self._id_map: dict[str, str] = {}
        self._inv_map: dict[str, str] = {}

    def canonical_id(self, value: Any) -> Any:
        if not isinstance(value, str) or value == "":
            return value
        key = f"s:{value}"
        if key not in self._id_map:
            self._id_map[key] = f"id_{len(self._id_map)}"
        return self._id_map[key]

    def canonical_invoice(self, value: Any) -> Any:
        if not isinstance(value, str) or value == "":
            return value
        key = f"s:{value}"
        if key not in self._inv_map:
            self._inv_map[key] = f"inv_{len(self._inv_map)}"
        return self._inv_map[key]


def _normalize_value(
    value: Any,
    flags: tuple[bool, bool, bool, bool],
    canon: _IdCanonicalizer,
    parent_key: str | None = None,
) -> Any:
    use_ts, use_ids, use_tokens, use_unordered = flags
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key in sorted(value.keys()):
            if use_ts and key in _TIMESTAMP_KEYS:
                continue
            if use_tokens and key in _EPHEMERAL_KEYS:
                continue

            raw_child = value[key]
            if use_ids and key in _ID_KEYS:
                if isinstance(raw_child, list):
                    norm_child = [canon.canonical_id(item) for item in raw_child]
                else:
                    norm_child = canon.canonical_id(raw_child)
            elif use_ids and key in _INVOICE_KEYS:
                if isinstance(raw_child, list):
                    norm_child = [canon.canonical_invoice(item) for item in raw_child]
                else:
                    norm_child = canon.canonical_invoice(raw_child)
            else:
                norm_child = _normalize_value(raw_child, flags, canon, parent_key=key)

            if use_unordered and key in _UNORDERED_LIST_KEYS and isinstance(norm_child, list):
                norm_child = sorted(
                    norm_child,
                    key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")),
                )
            result[key] = norm_child
        return result

    if isinstance(value, list):
        return [_normalize_value(item, flags, canon, parent_key=parent_key) for item in value]

    return copy.deepcopy(value)


def normalize_obs(obs: dict[str, Any], level: str = "N3") -> dict[str, Any]:
    """Normalize an observation dictionary according to profile ``N0``..``N3`` or ``N3_no_*``."""
    if level not in NORM_PROFILE_FLAGS:
        raise ValueError(f"Unsupported norm_level={level!r}; expected one of {VALID_NORM_PROFILES}")
    flags = NORM_PROFILE_FLAGS[level]
    if not any(flags):
        return copy.deepcopy(obs)

    canon = _IdCanonicalizer()
    return _normalize_value(obs, flags, canon)
```
#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **`if value is None or value == "": return value` (``, ``):** Rất quan trọng! Nếu chưa có hồ sơ nộp nào (`record_id == ""`), hàm **giữ nguyên `""`**, không biến `""` thành `"id_0"` (vì nếu biến `""` thành `"id_0"` thì trường hợp *chưa nộp* sẽ trùng với trường hợp *đã nộp `rec_0001` $\to$ `id_0`*!).
* **Bảo toàn số lượng phần tử khi chuẩn hóa ID:** Nếu có 1 bản ghi `["rec_0001"]` $\to$ trở thành `["id_0"]`. Nếu lỗi `-R` gây nộp 2 lần `["rec_0001", "rec_0002"]` $\to$ trở thành `["id_0", "id_1"]`. So sánh `["id_0"] != ["id_0", "id_1"]` vẫn phát hiện chính xác lỗi trùng lặp!
* **`sorted(norm_child, key=lambda item: json.dumps(...))` :** Sắp xếp danh sách có thể chứa `dict` (như `items`, `dependents`) bằng cách chuyển tạm mỗi phần tử sang chuỗi JSON chuẩn rồi sắp theo bảng chữ cái.

#### 3. Minh họa Thực Tế `Obs` Trước và Sau Chuẩn Hóa `N3` (Workflow A)

| Trường trong `obs` | Trước (`N0` — thô) | Sau (`N3` — đã chuẩn hóa) |
| :--- | :--- | :--- |
| `timestamps` | `["2026-12-07T00:00:01Z", ...]` | *(bị xóa bởi `use_ts=True`)* |
| `session_token`, `nonce` | `"a94f..."`, `"7c11..."` | *(bị xóa bởi `use_tokens=True`)* |
| `record_id` | `"rec_0001"` | `"id_0"` |
| `submission_ids` | `["rec_0001"]` | `["id_0"]` |
| `unordered_tags` | `["step_3", "step_1", "step_4", "step_5"]` | `["step_1", "step_3", "step_4", "step_5"]` (đã sắp thứ tự) |
| `final_record` | `{"personal_info": {...}, ...}` | *(giữ nguyên từng giá trị nghiệp vụ)* |

---

### A.4 Máy soi lệch cấp trường lá (`_collect_struct_diffs` & `diff_normalized_obs`, ``)

#### 1. Trích đoạn code gốc ([normalize.py:L141–L172](../../../mr/normalize.py#L141-L172))


```python
def _collect_struct_diffs(
    expected: dict[str, Any],
    actual: dict[str, Any],
    diffs: set[str],
    prefix: str = "",
) -> None:
    """Collect differing keys, unwrapping record containers and dotting nested struct leaves."""
    all_keys = sorted(set(expected.keys()) | set(actual.keys()))
    for key in all_keys:
        label = f"{prefix}.{key}" if prefix else key
        if key not in expected or key not in actual:
            diffs.add(label)
            continue

        exp_val = expected[key]
        act_val = actual[key]
        if json_values_equal(exp_val, act_val):
            continue

        if not prefix and key in _DRILL_KEYS and isinstance(exp_val, dict) and isinstance(act_val, dict):
            _collect_struct_diffs(exp_val, act_val, diffs, prefix="")
        elif key in _NESTED_STRUCT_KEYS and isinstance(exp_val, dict) and isinstance(act_val, dict):
            _collect_struct_diffs(exp_val, act_val, diffs, prefix=label)
        else:
            diffs.add(label)


def diff_normalized_obs(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    """Return sorted differing field paths, drilling into record containers and ``personal_info`` leaves."""
    diffs: set[str] = set()
    _collect_struct_diffs(expected, actual, diffs)
    return sorted(diffs)
```
#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **`set(expected.keys) | set(actual.keys)` :** Phép toán tử `|` giữa 2 `set` là **hợp tập hợp (set union)** — lấy toàn bộ khóa xuất hiện ở `expected` hoặc `actual`.
* **Cơ chế khoan sâu 2 tầng :**
  1. Nếu `key` là `"final_record"` hoặc `"final_order"` (`_DRILL_KEYS`) và cả hai bên đều là `dict` (tức đã có bản ghi được nộp), hàm **đệ quy vào bên trong** với `prefix=""` để bóc tách thẳng tên các trường con như `"attachment_name"`, `"file_hash"`, `"customer_id"`. (Còn nếu một bên là `None` — chưa có bản ghi nào được nộp — thì `isinstance(None, dict)` là `False` $\to$ rơi xuống `else` và báo luôn `"final_record"`!)
  2. Nếu `key` là `"personal_info"` (`_NESTED_STRUCT_KEYS`), hàm đệ quy với `prefix="personal_info"`, tạo ra tên trường lá có dấu chấm: **`"personal_info.email"`**, **`"personal_info.full_name"`**, **`"personal_info.national_id"`**!

---

## Phần B: Giải Phẫu [`mr/relations.py`](../../../mr/relations.py) 

### B.1 Cấu trúc dữ liệu kết quả & Các hàm nền 

#### 1. Trích đoạn code gốc ([relations.py:L1–L1038](../../../mr/relations.py#L1-L1038))

* **`CheckResult` :** Dataclass lưu kết quả của mọi hàm `check_mr*`:
  * `killed: int` (`0` = đạt/pass, `1` = phát hiện vi phạm/lỗi)
  * `mr_violated: str` (`""` hoặc `"MR1"`, `"MR3"`, `"MR4"`, `"MR5"`, `"IDEMPOTENCE"`)
  * `diff_fields: list[str]` (danh sách các trường bị lệch)
  * `bk_bytes`, `save_all_bytes`, `structural_bytes` (kích thước JSON đo bằng byte)
  * `details: str` (chuỗi mô tả phục vụ debug)
* **`_resolve_factories` :** Nếu không truyền `backend_factory`/`session_factory` (như trong E1 luôn dùng Golden SUT), hàm nạp mặc định `sut.create_backend` và `sut.create_session`. *(Trong E2/E3, tham số này sẽ được thay bằng nhà máy của Mutant!)*
* **`_make_clock(clock_seed)` :** Tạo `FakeClock` và đẩy tiến thêm `clock_seed % 86400` giây (trong phạm vi 1 ngày = 86.400 giây).
* **`_close_backend(backend)` :** Dùng `getattr(backend, "close", None)` và `if callable(close_fn): close_fn` — kiểm tra động xem `backend` có phương thức `.close` không (`SQLiteLedger` có, `SubmissionStore` không), nếu có thì gọi để đóng kết nối SQLite trong khối `finally:`.
* **`_run_remaining_steps(sut_post, input_data, remaining)` :** Sau khi `restore`, vòng lặp chạy đúng `remaining = m - j` lần: mỗi lần hỏi `next_step = sut_post.get_next_step`, tra payload, rồi gọi `sut_post.run_step(next_step, payload)`.
* **`run_continuous(...)` :** Chạy quy trình liền mạch $W(x)$ từ đầu đến cuối **không hề ngắt quãng**, trả về `(obs_w, m)` (ảnh quan sát chuẩn và tổng số bước `m`). Đây là **mốc tham chiếu vàng** cho tất cả `MR1–MR5`.

---

### B.2 Bốn Hàm Kiểm Chứng Chính Dùng Trong E1

#### 1. `check_mr1` ([relations.py:L151–L271](../../../mr/relations.py#L151-L271)) — Tương đương 1 lần ngắt


```python
def check_mr1(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR1: Single-cut equivalence Norm(Obs(Resume_k(x))) == Norm(Obs(W(x)))."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        sut_pre = sf(
            workflow_id,
            backend,
            clock,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        snap = sut_pre.save(cut_k, flags)
        save_ops = 1
        full_dump = sut_pre.save_all()
        structural_dump = sut_pre.save_all_structural()
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(full_dump)
        structural_bytes = WorkflowSUT.serialized_size_bytes(structural_dump)

        sut_post = sf(
            workflow_id,
            backend,
            clock,
            input_data["user_id"],
            input_data["device_id"],
            1,
        )
        accepted = sut_post.restore(snap, input_data["user_id"], input_data["device_id"])
        restore_ops = 1
        if not accepted:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"restore rejected valid user at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
        sut_post.finalize_resumed_session()

        obs_post = sut_post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_post, norm_level)
        diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR1 mismatch at cut_k={cut_k}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR1 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)

```

MR1 chạy một quỹ đạo liên tục và một quỹ đạo có Save/Restore tại điểm cắt. So sánh `normalize_obs(..., norm_level)` của hai kết quả, trả các trường sai lệch trong `diff_fields`. Kích thước boundary, dump đầy đủ và dump cấu trúc phục vụ E1. `CheckResult` còn ghi số quỹ đạo, bước và thao tác Save/Restore để đối chiếu chi phí giữa các phương pháp.

#### 2. `check_idempotence` ([relations.py:L273–L408](../../../mr/relations.py#L273-L408)) — Lũy đẳng 2 lần `Restore ∘ Save`


```python
def check_idempotence(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """Lemma check: Save(Restore(Save(k))) preserves (I, D, P, R) and final Obs == W(x)."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        s1 = sut_pre.save(cut_k)
        save_ops = 1
        restore_ops = 0
        bk_bytes = WorkflowSUT.serialized_size_bytes(s1)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())

        sut_r1 = sf(workflow_id, backend, clock, user_id, device_id, 1)
        restore_ops += 1
        if not sut_r1.restore(s1, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"r1 restore rejected at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        s2 = sut_r1.save(cut_k)
        save_ops += 1

        sut_r2 = sf(workflow_id, backend, clock, user_id, device_id, 2)
        restore_ops += 1
        if not sut_r2.restore(s2, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"r2 restore rejected at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        s3 = sut_r2.save(cut_k)
        save_ops += 1
        step_err, rem_steps = _run_remaining_steps_counted(sut_r2, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_r2.get_next_step() is not None else []
        sut_r2.finalize_resumed_session()

        snap_diffs = sorted(
            set(
                _compare_snapshots_idempotence(s1, s2, norm_level)
                + _compare_snapshots_idempotence(s2, s3, norm_level)
            )
        )
        obs_r2 = sut_r2.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_r2)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_r2 = normalize_obs(obs_r2, norm_level)
        obs_diffs = diff_normalized_obs(norm_w, norm_r2)
        all_diffs = sorted(set(snap_diffs + obs_diffs + inv_diffs + term_diffs))

        if all_diffs:
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=all_diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"Idempotence failed at cut_k={cut_k}: {all_diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"Idempotence passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)

```

Kiểm tra tạo ba phiên và ba snapshot. So sánh `s1 ↔ s2` và `s2 ↔ s3`, sau đó đối chiếu quan sát cuối với chạy liên tục. Vì có thêm `sut_r2.save(cut_k)`, bộ đếm ghi nhận ba lần Save và hai lần Restore. Sai lệch ở lần Restore thứ hai, chẳng hạn làm đổi `op_id`, phải xuất hiện trong `idempotence_R`. Đây là kiểm chứng thực nghiệm trên ca đã chạy, không thay thế chứng minh tổng quát.

#### 3. `check_mr3` ([relations.py:L595–L784](../../../mr/relations.py#L595-L784)) — Cách ly Danh tính (`Identity`) qua 2 Backend độc lập


```python
def check_mr3(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR3: Same-user alt_device_id succeeds; different other_user_id must be rejected."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    # (a) Same user on alt_device_id must succeed and yield equivalent Obs.
    wf_execs = 2
    exec_steps = m
    save_ops = 0
    restore_ops = 0
    clock_a = _make_clock(clock_seed)
    backend_a = bf(workflow_id, input_data, clock_a)
    try:
        sut_pre_a = sf(
            workflow_id,
            backend_a,
            clock_a,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        j = execute_prefix_steps(sut_pre_a, input_data, cut_k)
        exec_steps += j
        snap_a = sut_pre_a.save(cut_k, flags)
        save_ops += 1
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap_a)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre_a.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre_a.save_all_structural())

        sut_post_a = sf(
            workflow_id,
            backend_a,
            clock_a,
            input_data["user_id"],
            input_data["alt_device_id"],
            1,
        )
        restore_ops += 1
        if not sut_post_a.restore(snap_a, input_data["user_id"], input_data["alt_device_id"]):
            return CheckResult(
                killed=1,
                mr_violated="MR3",
                diff_fields=["alt_device_restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR3 same-user alt_device_id restore rejected at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post_a, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR3",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post_a.get_next_step() is not None else []
        sut_post_a.finalize_resumed_session()

        obs_a = sut_post_a.observe()
        inv_diffs_a = check_persistent_invariants(workflow_id, backend_a, obs_a)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_a = normalize_obs(obs_a, norm_level)
        diffs_a = sorted(set(diff_normalized_obs(norm_w, norm_a) + inv_diffs_a + term_diffs))
        if diffs_a:
            return CheckResult(
                killed=1,
                mr_violated="MR3",
                diff_fields=diffs_a,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR3 cross-device obs mismatch at cut_k={cut_k}: {diffs_a}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
    finally:
        _close_backend(backend_a)

    # (b) Different user on both original device_id and other_device_id must be rejected without mutating persistent state.
    wf_execs += 1
    clock_b = _make_clock(clock_seed)
    backend_b = bf(workflow_id, input_data, clock_b)
    try:
        sut_pre_b = sf(
            workflow_id,
            backend_b,
            clock_b,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        j_b = execute_prefix_steps(sut_pre_b, input_data, cut_k)
        exec_steps += j_b
        snap_b = sut_pre_b.save(cut_k, flags)
        save_ops += 1
        for attempt_idx, attempt_device in enumerate(
            (input_data["device_id"], input_data["alt_device_id"], input_data["other_device_id"]),
            start=1,
        ):
            sut_post_b = sf(
                workflow_id,
                backend_b,
                clock_b,
                input_data["other_user_id"],
                attempt_device,
                attempt_idx,
            )
            restore_ops += 1
            durable_before = snapshot_persistent_state(backend_b)
            try:
                accepted_b = sut_post_b.restore(
                    snap_b,
                    input_data["other_user_id"],
                    attempt_device,
                )
            except PermissionError:
                accepted_b = False

            durable_after = snapshot_persistent_state(backend_b)
            unauthorized_mutation = durable_before != durable_after
            if accepted_b or unauthorized_mutation:
                diffs_b: list[str] = []
                if accepted_b:
                    diffs_b.append("cross_user_restore_allowed")
                if unauthorized_mutation:
                    diffs_b.append("unauthorized_store_mutation")
                return CheckResult(
                    killed=1,
                    mr_violated="MR3",
                    diff_fields=sorted(diffs_b),
                    bk_bytes=bk_bytes,
                    save_all_bytes=save_all_bytes,
                    structural_bytes=structural_bytes,
                    details=(
                        f"MR3 unauthorized restore or persistent mutation for "
                        f"{input_data['other_user_id']} on {attempt_device} at cut_k={cut_k}"
                    ),
                    workflow_executions=wf_execs,
                    executed_steps=exec_steps,
                    save_ops=save_ops,
                    restore_ops=restore_ops,
                )

        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR3 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend_b)

```

MR3 dùng hai backend riêng cho hai kịch bản. Cùng người dùng đổi thiết bị phải tiếp tục và cho quan sát tương đương chạy liên tục. Người dùng khác phải bị từ chối và không được sửa trạng thái bền vững. `snapshot_persistent_state(backend_b)` chụp dữ liệu trước và sau Restore, bao gồm số dư, tồn kho, các bản ghi và receipt. Chỉ kiểm tra `accepted_b == False` chưa đủ. Nhánh vi phạm trả `cross_user_restore_allowed` hoặc `unauthorized_store_mutation`. Một phản ví dụ hồi quy từ chối người dùng nhưng sửa số dư nay bị phát hiện.

#### 4. `check_mr4` ([relations.py:L786–L903](../../../mr/relations.py#L786-L903)) — Tính Lũy Đẳng Tác Động Ngoài (`Multiplicity`)


```python
def check_mr4(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR4: Replaying effect-bearing request with resumed op_id must not duplicate effects."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        snap = sut_pre.save(cut_k, flags)
        save_ops = 1
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())

        sut_post = sf(workflow_id, backend, clock, user_id, device_id, 1)
        restore_ops = 1
        if not sut_post.restore(snap, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="MR4",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR4 restore rejected valid user at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR4",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
        sut_post.finalize_resumed_session()
        before_replay = normalize_obs(sut_post.observe(), norm_level)
        sut_post.replay_effect()
        sut_post.replay_effect()
        exec_steps += 2

        obs_after = sut_post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_after)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_after, norm_level)
        diffs = sorted(
            set(
                diff_normalized_obs(norm_w, norm_post)
                + diff_normalized_obs(before_replay, norm_post)
                + inv_diffs
                + term_diffs
            )
        )
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR4",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR4 replay_effect caused divergence at cut_k={cut_k}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR4 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)

```

Sau khi chạy tiếp, MR4 chụp `before_replay`, gọi `replay_effect()` hai lần liên tiếp, rồi chụp `norm_post`. Danh sách lỗi là hợp của hai phép so sánh, gồm kết quả sau retry với chạy liên tục và kết quả ngay trước với ngay sau retry. Như vậy retry không thể bù cho một lần commit trước đó đã bị bỏ sót mà vẫn được báo qua. Receipt dùng cùng `op_id` để kiểm tra chống lặp tác động. Bộ đếm `executed_steps` cộng hai bước tác động cho hai lần retry.

#### 5. `is_mr5_applicable`, `reorder_boundary_snapshot` & `check_mr5` ([relations.py:L905–L1038](../../../mr/relations.py#L905-L1038))


```python
def is_mr5_applicable(flags: BoundaryFlags = (True, True, True, True)) -> bool:
    """MR5 applies when at least two independent boundary components in (I, D, P, R) are present."""
    return sum(1 for flag in flags if flag) >= 2


def reorder_boundary_snapshot(
    snapshot: dict[str, Any],
    component_order: tuple[str, ...] = ("R", "P", "I", "D"),
) -> dict[str, Any]:
    """Permute boundary component key order and reverse nested dict keys across JSON roundtrip."""
    reordered: dict[str, Any] = {}
    ordered_keys = [k for k in component_order if k in snapshot]
    remaining_keys = [k for k in reversed(list(snapshot.keys())) if k not in ordered_keys]
    for key in ordered_keys + remaining_keys:
        val = snapshot[key]
        if isinstance(val, dict):
            reordered[key] = {sk: val[sk] for sk in reversed(list(val.keys()))}
        else:
            reordered[key] = val
    return json.loads(json.dumps(reordered, sort_keys=False))


def check_mr5(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    component_order: tuple[str, ...] = ("R", "P", "I", "D"),
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR5: Reordering independent boundary components on Restore preserves Obs == W(x)."""
    if not is_mr5_applicable(flags):
        raise ValueError(
            f"MR5 precondition violated: requires >= 2 enabled boundary components, got flags={flags!r}"
        )
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        snap = sut_pre.save(cut_k, flags)
        save_ops = 1
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())

        perm_snap = reorder_boundary_snapshot(snap, component_order=component_order)
        sut_post = sf(workflow_id, backend, clock, user_id, device_id, 1)
        restore_ops = 1
        if not sut_post.restore(perm_snap, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="MR5",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR5 restore rejected valid user at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR5",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
        sut_post.finalize_resumed_session()

        obs_post = sut_post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_post, norm_level)
        diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR5",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR5 component reordering mismatch at cut_k={cut_k}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR5 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)
```

MR5 kiểm tra đảo thứ tự khóa JSON của các thành phần trạng thái và các từ điển con. Guard hiện tại yêu cầu ít nhất hai thành phần đang bật. Sau Restore từ snapshot đã đổi thứ tự khóa, workflow phải cho kết quả nghiệp vụ tương đương chạy liên tục. Đây là yêu cầu về giải tuần tự hóa dữ liệu độc lập thứ tự khóa.

#### 6. `check_mr2` ([relations.py:L410–L593](../../../mr/relations.py#L410-L593)) — Ngắt nhiều lần liên tiếp (`Multi-Cut Chain`)


```python
def check_mr2(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_chain: list[int],
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR2: Repeated sequential pause-save-restore across ``cut_chain`` (including 0-cut base case) preserves Obs."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    if not cut_chain:
        obs_w, m_w = run_continuous(
            workflow_id,
            input_data,
            clock_seed=clock_seed,
            backend_factory=bf,
            session_factory=sf,
        )
        obs_0, m_0 = run_continuous(
            workflow_id,
            input_data,
            clock_seed=clock_seed,
            backend_factory=bf,
            session_factory=sf,
        )
        diffs = diff_normalized_obs(
            normalize_obs(obs_w, norm_level),
            normalize_obs(obs_0, norm_level),
        )
        return CheckResult(
            killed=1 if diffs else 0,
            mr_violated="MR2" if diffs else "",
            diff_fields=diffs,
            bk_bytes=0,
            save_all_bytes=0,
            structural_bytes=0,
            details="MR2 0-interruption base case",
            workflow_executions=2,
            executed_steps=m_w + m_0,
            save_ops=0,
            restore_ops=0,
        )

    if cut_chain != sorted(cut_chain):
        raise ValueError(f"cut_chain must be sorted non-decreasing, got {cut_chain!r}")

    valid_cut_set = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
    invalid_cuts = [k for k in cut_chain if k not in valid_cut_set]
    if invalid_cuts:
        raise ValueError(
            f"Invalid cut(s) {invalid_cuts!r} in cut_chain={cut_chain!r} for workflow={workflow_id!r}; "
            f"valid={sorted(valid_cut_set)}"
        )

    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]
        valid_steps = steps_for_input(workflow_id, input_data)

        sut_curr = sf(workflow_id, backend, clock, user_id, device_id, 0)
        executed_count = 0
        wf_execs = 2
        exec_steps = m
        save_ops = 0
        restore_ops = 0
        bk_bytes = 0
        save_all_bytes = 0
        structural_bytes = 0

        for idx, cut_k in enumerate(cut_chain):
            target_j = len([s for s in valid_steps if s <= cut_k])
            delta = target_j - executed_count
            if idx == 0:
                executed_count = execute_prefix_steps(sut_curr, input_data, cut_k)
                exec_steps += executed_count
            else:
                step_err, step_cnt = _run_remaining_steps_counted(sut_curr, input_data, delta)
                exec_steps += step_cnt
                if step_err is not None:
                    return CheckResult(
                        killed=1,
                        mr_violated="MR2",
                        diff_fields=["invalid_next_step"],
                        bk_bytes=bk_bytes,
                        save_all_bytes=save_all_bytes,
                        structural_bytes=structural_bytes,
                        details=step_err,
                        workflow_executions=wf_execs,
                        executed_steps=exec_steps,
                        save_ops=save_ops,
                        restore_ops=restore_ops,
                    )
                executed_count = target_j

            snap = sut_curr.save(cut_k, flags)
            save_ops += 1
            bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
            save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_curr.save_all())
            structural_bytes = WorkflowSUT.serialized_size_bytes(sut_curr.save_all_structural())

            sut_next = sf(workflow_id, backend, clock, user_id, device_id, idx + 1)
            restore_ops += 1
            if not sut_next.restore(snap, user_id, device_id):
                return CheckResult(
                    killed=1,
                    mr_violated="MR2",
                    diff_fields=["restore_rejected"],
                    bk_bytes=bk_bytes,
                    save_all_bytes=save_all_bytes,
                    structural_bytes=structural_bytes,
                    details=f"MR2 restore rejected at cut_k={cut_k} (chain index {idx})",
                    workflow_executions=wf_execs,
                    executed_steps=exec_steps,
                    save_ops=save_ops,
                    restore_ops=restore_ops,
                )
            sut_curr = sut_next

        step_err, rem_steps = _run_remaining_steps_counted(sut_curr, input_data, m - executed_count)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR2",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_curr.get_next_step() is not None else []
        sut_curr.finalize_resumed_session()

        obs_post = sut_curr.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_post, norm_level)
        diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR2",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR2 mismatch on cut_chain={cut_chain}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR2 passed on cut_chain={cut_chain}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)

```

Chuỗi điểm cắt phải hợp lệ và không giảm. S1 dùng các điểm cắt phân biệt, còn S2 gốc có thể lặp điểm cắt. Mỗi lần lưu tạo một phiên mới để Restore và tiếp tục đúng số bước trên nhánh thực thi. Chuỗi rỗng là ca cơ sở chạy liên tục hai lần. Khi có gián đoạn, kết quả cuối phải tương đương quỹ đạo liên tục theo N3.


## Phần C. Snapshot backend phục vụ kiểm tra cách ly

MR3 và hợp đồng AUTH dùng helper dưới đây để so trạng thái bền vững. Đọc dữ liệu không được làm thay đổi RNG hay thêm bước nghiệp vụ.


### Toàn bộ mô-đun

[sut/inspection.py L1–L119](../../../sut/inspection.py#L1-L119)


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
