# Chương 07: Kiểm Chứng Áp Lực 120 Vòng & Bộ Unit Test E1 (`exp/e1_stress.py`, `tests/test_e1.py`)

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Phần A: Giải Phẫu [`exp/e1_stress.py`](../../../exp/e1_stress.py) 

### A.1 Liệt kê toàn bộ 15 tập con thiếu bằng phép toán bit (`_all_boundary_subsets`, ``)

#### 1. Trích đoạn code gốc ([e1_stress.py:L50–L63](../../../exp/e1_stress.py#L50-L63))


```python
def _all_boundary_subsets() -> list[BoundaryFlags]:
    """Return all 15 proper non-full subsets of (I, D, P, R)."""
    subsets: list[BoundaryFlags] = []
    for mask in range(15):  # 0..14 excludes 15 == (True, True, True, True)
        subsets.append(
            (
                bool(mask & 8),
                bool(mask & 4),
                bool(mask & 2),
                bool(mask & 1),
            )
        )
    return subsets

```
#### 2. Giải phẫu Cú pháp Python (Phép toán Bitwise `&` — Bitmask)

* Vì $B_k$ có 4 thành phần `(I, D, P, R)`, mỗi thành phần có 2 trạng thái (`True = 1`, `False = 0`), nên có tổng cộng $2^4 = 16$ tổ hợp ứng với các số nguyên từ `0` (`0000` nhị phân) đến `15` (`1111` nhị phân).
* `range(15)` chạy `mask = 0, 1, 2, ..., 14` — tức **cố ý chừa số `15` (`1111` = `full`)**, chỉ lấy đúng **15 tập con thiếu**!
* Toán tử `&` (*bitwise AND*) kiểm tra từng bit của `mask`:
  * `mask & 8` (nhị phân `1000`): kiểm tra bit đầu $\to$ `use_I`
  * `mask & 4` (nhị phân `0100`): kiểm tra bit thứ 2 $\to$ `use_D`
  * `mask & 2` (nhị phân `0010`): kiểm tra bit thứ 3 $\to$ `use_P`
  * `mask & 1` (nhị phân `0001`): kiểm tra bit cuối $\to$ `use_R`
* `bool(...)`: Biến số khác `0` thành `True`, bằng `0` thành `False`. Ví dụ `mask = 11` (`1011`) $\to$ `(True, False, True, True)` chính là cấu hình `-D`!

#### 3. Ý nghĩa Kỹ thuật

Trong `exp/e1.py`, ta mới chỉ cắt từng khối đơn lẻ (`-I, -D, -P, -R`). Nhưng lỡ khi cắt **cùng lúc 2 hoặc 3 khối** (ví dụ `-I-R` hoặc `0000` rỗng hoàn toàn) mà bộ MR lại bỏ sót thì sao? Vòng kiểm tra **Check C ** ép toàn bộ 15 tập con thiếu này phải có **ít nhất 1 MR bắt được (`any_killed == 1`)**!

---

### A.2 Lũy đẳng 3 lần (`_check_idempotence_3x`, ``) & UI RAM (`_check_post_commit_surface_ui_loss`, ``)

* **`_check_idempotence_3x` :** Thay vì chỉ dừng ở 2× như `e1.py`, hàm này thực hiện vòng lặp `for seq in range(1, 4):` — tức **3 lần `Save -> Restore` liên tiếp** tại `cut_k`, lưu lại danh sách `snaps = [s0, s1, s2, s3]`, sau đó kiểm tra `snaps[idx] == snaps[0]` (khớp tuyệt đối từng khóa) VÀ kết quả cuối `observe` khớp $W(x)$.
* **`_check_post_commit_surface_ui_loss` :** Tại `post-commit`, chạy tới `post_cut` rồi lưu với `-D`. Khôi phục lên phiên mới `post` rồi so sánh `expected_ui != actual_ui` qua `observe_surface_ui`. Mục đích: xác nhận hàm `observe_surface_ui` (đọc RAM cho baseline `B2`) vẫn phản ánh trung thực việc UI bị mất trắng dữ liệu khi thiếu `-D`, trong khi `observe` (đọc DB) vẫn nguyên vẹn!

---

### A.3 Các Ca Đầu Vào Đối Nghịch (`_adversarial_input_a` ``, `_adversarial_input_b` ``)

Mỗi vòng `r`, tùy vào giá trị `r % 4`, code chọn 1 trong 4 kiểu dữ liệu "khó chịu" nhất để thử lửa hệ thống:

| `r % 4` | Workflow A (`_adversarial_input_a`) | Workflow B (`_adversarial_input_b`) | Cạm bẫy kỹ thuật được kiểm chứng |
| :---: | :--- | :--- | :--- |
| **`0`** | Tên có tiếng Việt Unicode, dấu `"` và `\n` (`'Nguyễn Đặng "Quân"; \\n'`), `has_dependents=True` nhưng `dependents=[]` | Đơn giá `0.1`, `0.2`, `19.99` (bẫy dấu phẩy động IEEE-754) | Kiểm tra escape JSON, tách trường `;` trong CSV, và làm tròn `round(..., 2)` chống `0.1 + 0.2 != 0.3` |
| **`1`** | `8` người phụ thuộc sắp xếp lộn xộn `(7,2,5,0,6,1,4,3)` | Hai dòng hàng **trùng `item_id`** (`dup_sku` mua 2 rồi mua thêm 3) | Kiểm tra `N3` sắp xếp list nhiều phần tử và SQLite trừ tồn kho tổng `2 + 3 = 5` đúng không |
| **`2`** | Tệp đính kèm rỗng (`""`) và `declared=False` | Đơn `5` món sắp lộn xộn `(4,1,3,0,2)` | Kiểm tra biên rỗng & sắp xếp danh sách `items` trong `N3` |
| **`3`** | Tệp lớn **4 KB** (`4096` byte) + `user_id` tiếng Việt (`người_dùng_{r}`) | Đơn số lượng lớn (`qty = 10` mỗi dòng) | Kiểm tra khả năng co giãn dung lượng $B_k$ khi tệp lớn lên và khóa chính Unicode |

---

### A.4 Bảo Toàn Kế Toán SQLite (`_verify_b_conservation`, ``) & Vòng Lặp Chính (`run_stress_loop`, ``)

#### 1. Trích đoạn code gốc ([e1_stress.py:L230–L270](../../../exp/e1_stress.py#L230-L270))


```python
def _verify_b_conservation(inp: dict[str, Any], clock_seed: int) -> list[str]:
    """Verify exact financial & inventory conservation on B_full and 2x debit on -R MR4."""
    errs: list[str] = []
    init_bal = float(inp["seed_state"]["customers"][0]["balance"])
    init_stock = {row["item_id"]: int(row["stock"]) for row in inp["seed_state"]["inventory"]}
    ordered_qty: dict[str, int] = {}
    for line in inp["steps"][2]["items"]:
        ordered_qty[line["item_id"]] = ordered_qty.get(line["item_id"], 0) + int(line["qty"])
    total_amt = round(sum(it["qty"] * it["unit_price"] for it in inp["steps"][2]["items"]), 2)

    obs_w, _ = run_continuous("B", inp, clock_seed=clock_seed)
    if round(init_bal - obs_w["customer_balance"], 2) != total_amt:
        errs.append(f"B_balance_mismatch: init={init_bal} final={obs_w['customer_balance']} total={total_amt}")
    for item_id, qty0 in init_stock.items():
        expected_stock = qty0 - ordered_qty.get(item_id, 0)
        if obs_w["inventory_stock"].get(item_id) != expected_stock:
            errs.append(f"B_stock_mismatch:{item_id}")

    # Verify -R at cut 3 under MR4 creates exactly 2x debit & stock deduction
    clock = FakeClock()
    clock.advance(clock_seed % 86400)
    backend = create_backend("B", inp, clock)
    try:
        uid = inp["user_id"]
        did = inp["device_id"]
        pre = create_session("B", backend, clock, uid, did, 0)
        execute_prefix_steps(pre, inp, 3)
        snap_no_r = pre.save(3, CONFIG_TO_FLAGS["-R"])
        post = create_session("B", backend, clock, uid, did, 1)
        post.restore(snap_no_r, uid, did)
        post.run_step(4, inp["steps"][4])
        post.replay_effect()
        obs_r = post.observe()
        if obs_r["ledger_count"] != 2:
            errs.append(f"B_no_R_ledger_count={obs_r['ledger_count']}")
        if round(init_bal - obs_r["customer_balance"], 2) != round(2 * total_amt, 2):
            errs.append("B_no_R_double_debit_mismatch")
    finally:
        backend.close()
    return errs

```
#### 2. Giải phẫu Code & 6 Nhóm Kiểm Tra Bên Trong `run_stress_loop` ([e1_stress.py:L272–L512](../../../exp/e1_stress.py#L272-L512))


```python
def run_stress_loop(
    rounds: int,
    base_seed: int,
    config_path: Path,
    out_csv: Path,
    verbose: bool = True,
) -> tuple[list[dict[str, Any]], int, int]:
    """Run ``rounds`` rotating E1 stress-and-audit iterations. Return (rows, total_checks, total_bugs)."""
    with config_path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    validate_cuts_against_config(cfg)

    rows: list[dict[str, Any]] = []
    total_checks = 0
    total_bugs = 0
    subsets = _all_boundary_subsets()

    for r in range(1, rounds + 1):
        t0 = time.perf_counter()
        round_seed = base_seed + r * 997
        round_checks = 0
        round_bugs: list[str] = []

        a_struct_ratios: list[float] = []
        a_buf_ratios: list[float] = []
        b_struct_ratios: list[float] = []
        b_buf_ratios: list[float] = []

        for wf_idx, wf in enumerate(("A", "B")):
            wf_seed = round_seed + wf_idx * 100
            inputs = generate_inputs(wf, 5, seed=wf_seed)

            # Check A & B: Full suite + Idempotence + Orthogonal single ablations
            for idx, inp in enumerate(inputs):
                cuts = get_valid_cuts(wf, inp)
                for cp in cuts:
                    cseed = wf_seed + idx * 10 + cp.cut_k

                    # Full B_k under MR1, Idempotence, MR3, MR4, MR5
                    for mr_name, fn in (
                        ("MR1", check_mr1),
                        ("IDEM", check_idempotence),
                        ("MR3", check_mr3),
                        ("MR4", check_mr4),
                        ("MR5", check_mr5),
                    ):
                        round_checks += 1
                        res = fn(wf, inp, cp.cut_k, clock_seed=cseed)
                        if res.killed != 0:
                            round_bugs.append(f"r{r}:{wf}:in{idx}:k{cp.cut_k}:full_{mr_name}:{res.diff_fields}")
                        if mr_name == "MR1":
                            sr = res.bk_bytes / res.structural_bytes
                            br = res.bk_bytes / res.save_all_bytes
                            if not (0.0 < br <= sr < 1.0):
                                round_bugs.append(f"r{r}:{wf}:k{cp.cut_k}:ratio_bounds:{sr}:{br}")
                            if wf == "A":
                                a_struct_ratios.append(sr)
                                a_buf_ratios.append(br)
                            else:
                                b_struct_ratios.append(sr)
                                b_buf_ratios.append(br)

                    # Orthogonal -I
                    round_checks += 4
                    ri1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    ri3 = check_mr3(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    ri4 = check_mr4(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    ri5 = check_mr5(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    if (
                        ri1.killed != 0
                        or ri4.killed != 0
                        or ri5.killed != 0
                        or ri3.killed != 1
                        or ri3.diff_fields != ["cross_user_restore_allowed"]
                    ):
                        round_bugs.append(
                            f"r{r}:{wf}:k{cp.cut_k}:-I_ortho:{ri1.killed}/{ri3.diff_fields}/{ri4.killed}/{ri5.killed}"
                        )

                    # Orthogonal -D
                    round_checks += 1
                    rd1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-D"], clock_seed=cseed)
                    exp_d = 0 if cp.cut_class == "post-commit" else 1
                    if rd1.killed != exp_d:
                        round_bugs.append(f"r{r}:{wf}:k{cp.cut_k}:-D_ortho:{rd1.killed}!=exp{exp_d}")

                    # Orthogonal -P
                    round_checks += 1
                    rp1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-P"], clock_seed=cseed)
                    if rp1.killed != 1:
                        round_bugs.append(f"r{r}:{wf}:k{cp.cut_k}:-P_ortho:0")

                    # Orthogonal -R
                    round_checks += 4
                    rr1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    rr3 = check_mr3(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    rr4 = check_mr4(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    rr5 = check_mr5(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    exp_r4 = 1 if cp.cut_class == "post-commit" else 0
                    if rr1.killed != 0 or rr3.killed != 0 or rr5.killed != 0 or rr4.killed != exp_r4:
                        round_bugs.append(
                            f"r{r}:{wf}:k{cp.cut_k}:-R_ortho:{rr1.killed}/{rr3.killed}/{rr4.killed}/{rr5.killed}!=exp{exp_r4}"
                        )

                # Check A extra: 3x Idempotence + MR2 (2-cut, 3-cut, and repeated same-cut [k, k])
                rot_cp = cuts[(r + idx) % len(cuts)]
                round_checks += 1
                diffs_3x = _check_idempotence_3x(wf, inp, rot_cp.cut_k, clock_seed=wf_seed + idx)
                if diffs_3x:
                    round_bugs.append(f"r{r}:{wf}:in{idx}:3x_idem:{diffs_3x}")

                cut_ids = [c.cut_k for c in cuts]
                for chain in (
                    [rot_cp.cut_k, rot_cp.cut_k],
                    cut_ids[:2],
                    cut_ids[:3] if len(cut_ids) >= 3 else cut_ids,
                ):
                    round_checks += 1
                    rmr2 = check_mr2(wf, inp, chain, clock_seed=wf_seed + idx)
                    if rmr2.killed != 0 or rmr2.structural_bytes <= 0:
                        round_bugs.append(f"r{r}:{wf}:in{idx}:MR2_{chain}:{rmr2.diff_fields}")

            # Check B extra: surface UI loss at post-commit -D
            rot_inp = inputs[r % len(inputs)]
            rot_cuts = get_valid_cuts(wf, rot_inp)
            post_cut = rot_cuts[-1].cut_k
            round_checks += 1
            if not _check_post_commit_surface_ui_loss(wf, rot_inp, post_cut, clock_seed=wf_seed):
                round_bugs.append(f"r{r}:{wf}:surface_ui_loss_not_detected")

            # Check C: Power-set 15 proper subsets across (pre_cut, post_cut)
            pre_cut = rot_cuts[r % (len(rot_cuts) - 1)].cut_k
            for flags in subsets:
                any_killed = 0
                check_fns = (
                    (check_mr1, check_mr3, check_mr4, check_mr5)
                    if is_mr5_applicable(flags)
                    else (check_mr1, check_mr3, check_mr4)
                )
                for test_k in (pre_cut, post_cut):
                    for fn in check_fns:
                        round_checks += 1
                        res = fn(wf, rot_inp, test_k, flags=flags, clock_seed=wf_seed + 77)
                        any_killed = max(any_killed, res.killed)
                if any_killed != 1:
                    round_bugs.append(f"r{r}:{wf}:powerset_escaped:{flags}")

            # Check D: Rotating adversarial case
            adv_inp = _adversarial_input_a(r, wf_seed) if wf == "A" else _adversarial_input_b(r, wf_seed)
            for cp in get_valid_cuts(wf, adv_inp):
                for mr_name, fn in (
                    ("MR1", check_mr1),
                    ("IDEM", check_idempotence),
                    ("MR3", check_mr3),
                    ("MR4", check_mr4),
                    ("MR5", check_mr5),
                ):
                    round_checks += 1
                    res = fn(wf, adv_inp, cp.cut_k, clock_seed=wf_seed + 55)
                    if res.killed != 0:
                        round_bugs.append(f"r{r}:{wf}:adv_{mr_name}:k{cp.cut_k}:{res.diff_fields}")

            # Check E: Normalization monotonicity + Repeatability (0 flakiness)
            norm_k = rot_cuts[0].cut_k
            round_checks += 4
            lens = [
                len(check_mr1(wf, rot_inp, norm_k, norm_level=lvl, clock_seed=wf_seed + 33).diff_fields)
                for lvl in ("N0", "N1", "N2", "N3")
            ]
            if not (lens[0] > 0 and lens[3] == 0 and lens[3] <= lens[2] <= lens[1] <= lens[0]):
                round_bugs.append(f"r{r}:{wf}:norm_monotonicity:{lens}")

            round_checks += 2
            rep1 = check_mr1(wf, rot_inp, norm_k, clock_seed=wf_seed + 44)
            rep2 = check_mr1(wf, rot_inp, norm_k, clock_seed=wf_seed + 44)
            if (rep1.killed, rep1.diff_fields, rep1.bk_bytes, rep1.structural_bytes, rep1.save_all_bytes) != (
                rep2.killed,
                rep2.diff_fields,
                rep2.bk_bytes,
                rep2.structural_bytes,
                rep2.save_all_bytes,
            ):
                round_bugs.append(f"r{r}:{wf}:flaky_repeat")

        # Check E (Workflow B conservation on both regular and adversarial input)
        round_checks += 2
        round_bugs.extend(_verify_b_conservation(generate_inputs("B", 1, seed=round_seed + 500)[0], round_seed + 500))
        round_bugs.extend(_verify_b_conservation(_adversarial_input_b(r, round_seed + 600), round_seed + 600))

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        total_checks += round_checks
        total_bugs += len(round_bugs)

        row = {
            "round_idx": r,
            "seed": round_seed,
            "checks_run": round_checks,
            "bugs_found": len(round_bugs),
            "a_struct_ratio": round(sum(a_struct_ratios) / len(a_struct_ratios), 4),
            "a_buf_ratio": round(sum(a_buf_ratios) / len(a_buf_ratios), 4),
            "b_struct_ratio": round(sum(b_struct_ratios) / len(b_struct_ratios), 4),
            "b_buf_ratio": round(sum(b_buf_ratios) / len(b_buf_ratios), 4),
            "duration_ms": round(elapsed_ms, 2),
        }
        rows.append(row)

        if round_bugs and verbose:
            print(f"[FAIL] Round {r} (seed={round_seed}): {len(round_bugs)} bugs -> {round_bugs[:3]}")
        elif verbose and (r == 1 or r % 20 == 0 or r == rounds):
            print(
                f"[STRESS] Round {r:>3}/{rounds} (seed={round_seed}) | checks={round_checks} bugs={len(round_bugs)} | "
                f"A(S={row['a_struct_ratio']:.4f}, B={row['a_buf_ratio']:.4f}) | "
                f"B(S={row['b_struct_ratio']:.4f}, B={row['b_buf_ratio']:.4f}) | {elapsed_ms:.1f}ms"
            )

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(STRESS_CSV_COLUMNS)
        for row in rows:
            writer.writerow([row[col] for col in STRESS_CSV_COLUMNS])

    if verbose:
        a_s = [r["a_struct_ratio"] for r in rows]
        a_b = [r["a_buf_ratio"] for r in rows]
        b_s = [r["b_struct_ratio"] for r in rows]
        b_b = [r["b_buf_ratio"] for r in rows]
        print("-" * 100)
        print(f"[STRESS-E1 SUMMARY] Rounds={rounds} | Total Checks={total_checks} | Total Bugs={total_bugs} | CSV={out_csv}")
        for label, vals in (
            ("A Structural", a_s),
            ("A Buffered  ", a_b),
            ("B Structural", b_s),
            ("B Buffered  ", b_b),
        ):
            print(
                f"  {label}: min={min(vals):.4f} mean={statistics.mean(vals):.4f} "
                f"max={max(vals):.4f} std={statistics.stdev(vals) if len(vals) > 1 else 0.0:.4f}"
            )

    return rows, total_checks, total_bugs
```
Với mỗi vòng `r` từ `1` đến `120` (`round_seed = base_seed + r * 997`, dùng bước nhảy nguyên tố `997` để các seed vòng sau không trùng nhau):
1. **Nhóm chính :** Chạy `full` trên 5 MR (`MR1, IDEM, MR3, MR4, MR5`), kiểm tra bất đẳng thức tỉ lệ `0.0 < br <= sr < 1.0`, và kiểm tra tính trực giao của `-I, -D, -P, -R` (`exp_d = 0 if post-commit else 1` và `exp_r4 = 1 if post-commit else 0`).
2. **Nhóm Check A :** Chạy `_check_idempotence_3x` và `check_mr2` trên 3 chuỗi `[rot_cp.cut_k, rot_cp.cut_k]` (ngắt 2 lần liên tiếp tại đúng cùng một bước), `cut_ids[:2]`, `cut_ids[:3]`.
3. **Nhóm Check B :** Chọn đầu vào xoay vòng `rot_inp = inputs[r % len(inputs)]`, lấy điểm cắt cuối `post_cut = rot_cuts[-1].cut_k`, kiểm tra `_check_post_commit_surface_ui_loss`.
4. **Nhóm Check C :** Vét cạn **15 tập con thiếu** trên cặp `(pre_cut, post_cut)`, chọn bộ hàm 3 MR hay 4 MR bằng biểu thức điều kiện 1 dòng dựa vào `is_mr5_applicable(flags)`.
5. **Nhóm Check D :** Chạy toàn bộ 5 kiểm chứng `full` trên ca đối nghịch `_adversarial_input_a` và `_adversarial_input_b`.
6. **Nhóm Check E :**
   * **Đơn điệu chuẩn hóa :** Kiểm tra số lượng trường sai lệch `lens` qua `N0, N1, N2, N3` thỏa `lens[0] > 0` và giảm không tăng `lens[3] == 0 <= lens[2] <= lens[1] <= lens[0]`.
   * **0 Flakiness :** Chạy `check_mr1` 2 lần liên tiếp cùng `clock_seed = wf_seed + 44`, so sánh trực tiếp 2 tuple `(killed, diff_fields, bk_bytes, structural_bytes, save_all_bytes)` phải bằng nhau tuyệt đối.
   * **Bảo toàn tài chính SQLite :** Chạy `_verify_b_conservation` trên cả ca thường lẫn ca đối nghịch.
* Cuối cùng , `statistics.mean(vals)` tính trung bình và `statistics.stdev(vals)` tính độ lệch chuẩn mẫu; nếu `total_bugs > 0`, `main` gọi `raise SystemExit(...)` trả mã lỗi khác `0` cho shell/Makefile.

---

## Phần B: Giải Phẫu Bộ Kiểm Thử Tự Động `pytest` Cho E1

### B.1 13 Test trong [`tests/test_e1.py`](../../../tests/test_e1.py) 

Thư viện `pytest` tự động tìm mọi hàm bắt đầu bằng `test_` và chạy từng hàm độc lập; các lệnh `assert <điều_kiện>` sẽ báo FAIL ngay nếu điều kiện sai.

| STT | Tên hàm test & Tọa độ dòng | Cú pháp `pytest` đáng chú ý | Bất biến kỹ thuật được bảo vệ |
| :---: | :--- | :--- | :--- |
| 1 | `test_no_wall_clock_or_global_random_in_sut_mr_gen` ([L34–L45](../../../tests/test_e1.py#L34-L45)) | `re.compile(...)`, `PROJECT_ROOT.glob("*.py")` | Quét toàn bộ mã nguồn `sut/`, `mr/`, `gen/` cấm tuyệt đối `datetime.now`, `time.time`, `time.sleep` |
| 2 | `test_empty_ids_not_mapped_to_canonical_id` ([L48–L63](../../../tests/test_e1.py#L48-L63)) | `assert norm_empty != norm_real` | Bảo đảm `""` không bị `_IdCanonicalizer` biến nhầm thành `"id_0"` hay `"inv_0"` |
| 3 | `test_workflow_b_seed_state_respected_by_create_backend` ([L66–L81](../../../tests/test_e1.py#L66-L81)) | So sánh từng món kho trong `seed_state` | Khẳng định `create_backend("B", ...)` nạp đúng số dư và đủ 3–5 món từ `seed_state` (vá `[MAJOR-2]`) |
| 4 | `test_n0_vs_n3_normalization_on_b_full` ([L84–L103](../../../tests/test_e1.py#L84-L103)) | Kiểm tra `N0`, `N2`, `N3` trên `full` | Chứng minh `N0` nổ lỗi giả (`timestamps, session_token, nonce`), `N2` bỏ `timestamps`, `N3` đạt `0` lỗi |
| 5 | `test_json_boundary_isolation_and_structural_vs_buffered_sizes` ([L106–L135](../../../tests/test_e1.py#L106-L135)) | Sửa thử `snap["D"]["full_name"] = "MUTATED_EXTERNAL"` | Chứng minh sửa `snap` không làm hỏng `sess_a.full_name` và bất đẳng thức `size(B_k) < size(struct) < size(buf)` |
| 6 | `test_b_full_satisfies_mr1_to_mr4_and_idempotence` ([L138–L155](../../../tests/test_e1.py#L138-L155)) | Vét cạn cả `MR1, IDEM, MR3, MR4, MR5` & `MR2` | Toàn bộ 23 cuts (A) + 15 cuts (B) ở `full` đều trả về `killed == 0` |
| 7 | `test_orthogonal_mr_separation_no_fault_stealing` ([L158–L190](../../../tests/test_e1.py#L158-L190)) | Khẳng định `MR1=0, MR5=0` với `-I` và `-R` | Cấm tuyệt đối `MR1` bắt hộ lỗi của `MR3` (`-I`) hoặc `MR4` (`-R`) |
| 8 | `test_observe_reads_persisted_store_while_surface_ui_reflects_ram` ([L193–L208](../../../tests/test_e1.py#L193-L208)) | So sánh `post.observe` vs `post.observe_surface_ui` | Ở `post-commit` với `-D`, DB vẫn còn tên gốc còn RAM UI bị trắng `""` |
| 9 | `test_run_e1_idempotent_and_preserves_other_experiments` ([L211–L262](../../../tests/test_e1.py#L211-L262)) | `tmp_path: Path` (thư mục tạm của pytest) | Chạy `run_e1` 2 lần liên tiếp trong `tmp_path` ra y hệt bit-for-bit (`814` dòng) và giữ nguyên dòng `E2` giả |
| 10 | `test_docs_have_no_personal_absolute_paths` ([L265–L272](../../../tests/test_e1.py#L265-L272)) | Quét `"<user-home>/" not in text` | Cấm rò rỉ đường dẫn ổ đĩa cá nhân trong `README.md`, `SPEC_Section1.md`, `E1_Results_Summary.md` |
| 11 | `test_continuous_reference_deterministic` ([L275–L281](../../../tests/test_e1.py#L275-L281)) | Chạy `run_continuous` 2 lần | Khẳng định đường tham chiếu $W(x)$ tất định 100% |
| 12 | `test_validate_cuts_against_config_and_mr2_structural_bytes` ([L284–L299](../../../tests/test_e1.py#L284-L299)) | `with pytest.raises(ValueError, match=...)` | Kiểm tra hàm đối khớp YAML phát hiện được khi YAML bị sửa sai, và `MR2` điền đủ `structural_bytes` |
| 13 | `test_stress_loop_5_rounds_zero_bugs` ([L302–L315](../../../tests/test_e1.py#L302-L315)) | Chạy `run_stress_loop(rounds=5, ...)` | Chạy nhanh 5 vòng stress (>3.000 checks) đạt 0 lỗi |

### B.2 Các kiểm tra hồi quy hiện hành

tests/test_revision_completeness.py kiểm tra chi phí MR/baseline, audit độc lập và ghép slot E3. tests/test_audit_regressions.py chứa các ca làm đổi số dư khi user bị từ chối, retry bù commit bị mất và mất op_id ở lần Restore thứ hai. tests/test_freeze_config.py kiểm tra cấu hình. tests/test_paper_and_bib.py đối chiếu paper và PDF. Không dùng các file test_wave1/test_wave2 đã bị loại khỏi nhánh.

## Phần C: 10 Bài Tập Tự Kiểm Tra ("Em Hoàn Toàn Có Thể Tự Code Lại Được")

Hãy thử tự trả lời nhanh trước khi tra ngược lại code, hoặc chạy trực tiếp trong terminal tại thư mục `p0-session-resumption-mt/`:

1. Tại sao chạy `python exp/e1.py` lại báo `ModuleNotFoundError`, còn `python -m exp.e1` thì chạy mượt?
2. Tại sao `data/runs.csv` có đúng **814** dòng `exp=E1`? Hãy tự nhẩm phép tính $460 + 23 + 8 + 300 + 15 + 8$.
3. Trong `gen/inputs.py`, tại sao Workflow A sinh 5 input lại có `2 False` và `3 True` cho cờ `has_dependents`? Và điều đó dẫn đến điều gì tại `tables/e1_counterexamples.csv` dòng `Control Dependency`?
4. Trong `sut/workflow_a.py`, điều gì xảy ra nếu thay `self.json_roundtrip(...)` bằng `return dict(...)`? Biến nào trên `sut_pre` có nguy cơ bị `sut_post` sửa lây?
5. Tại sao trong `tables/e1.csv` dòng `A, full`, phép chia `514.61 / 1354.26 = 0.3800`, nhưng cột `mean_structural_ratio` lại là `0.3971`?
6. Trong `sut/sqlite_ledger.py`, nếu xóa bỏ nhánh dự phòng `if cur.rowcount == 0` bên trong `confirm_order`, thì khi chạy cấu hình `-R` tại `cut_k=3` của Workflow B, quan hệ nào (`MR1` hay `MR4`) sẽ phát hiện lỗi trước?
7. Tại sao trong `mr/normalize.py`, `_IdCanonicalizer` lại phải giữ nguyên `""` mà không ánh xạ `"" -> "id_0"`?
8. Tại sao khi tắt `-D`, tỉ lệ vi phạm của Workflow A là `18/23` (`78.26%`) và Workflow B là `10/15` (`66.67%`) chứ không phải `100%`?
9. Trong `exp/e1_stress.py`, `for mask in range(15):` kết hợp `mask & 8`, `mask & 4`, `mask & 2`, `mask & 1` tạo ra cấu hình nào khi `mask = 5`?
10. **Lệnh thực hành ngay trong terminal:** Chạy thử đoạn Python ngắn sau để tự mình chứng kiến đầu vào, snapshot $B_k$, và kết quả `check_mr3` khi tắt `-I`:
    ```bash
    .venv/bin/python -c '
    from gen.inputs import generate_inputs
    from mr.relations import check_mr1, check_mr3
    from sut.base import CONFIG_TO_FLAGS
    inp = generate_inputs("A", 5, seed=20261207)[0]
    print("MR1 with -I:", check_mr1("A", inp, cut_k=1, flags=CONFIG_TO_FLAGS["-I"], clock_seed=20261208))
    print("MR3 with -I:", check_mr3("A", inp, cut_k=1, flags=CONFIG_TO_FLAGS["-I"], clock_seed=20261208))
    '
    ```
