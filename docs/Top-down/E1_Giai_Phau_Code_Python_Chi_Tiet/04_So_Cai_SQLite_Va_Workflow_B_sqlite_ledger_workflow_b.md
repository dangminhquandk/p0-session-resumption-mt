# Chương 04: Sổ Cái Giao Dịch SQLite & Workflow B (`sut/sqlite_ledger.py`, `sut/workflow_b.py`)

## Đồng bộ theo code `426dbca`

Workflow A đi qua thông tin cá nhân, người phụ thuộc có điều kiện, tệp, khai báo rồi nộp. Workflow B đi qua khách/kho, dòng hàng, commit và xác nhận. `op_id` đã có từ bản E1 ngày 08/12/2026. Backend dùng cùng mã để trả giao dịch cũ khi retry. Khối R giữ mã này qua Save/Restore. Mã mặc định sinh từ `session_seq`, trong phạm vi mô hình một phiên.

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E1 kiểm tra trạng thái biên I/D/P/R, so kết quả gián đoạn với liên tục dưới N3, đối chiếu lũy đẳng bằng ba snapshot và đo kích thước trạng thái. MR3 kiểm tra cả backend khi từ chối user khác, MR4 so trước/sau retry. E1 vẫn có 814 dòng và stress 120 vòng vẫn có 106.165 phép kiểm tra, không vi phạm trên bản đúng.

---

## Phần A: Giải Phẫu [`sut/sqlite_ledger.py`](../../../sut/sqlite_ledger.py) 

### A.1 Khởi tạo SQLite `:memory:` & Lược đồ 4 Bảng 

#### 1. Trích đoạn code gốc ([sqlite_ledger.py:L10–L66](../../../sut/sqlite_ledger.py#L10-L66))


```python
class SQLiteLedger:
    """In-memory SQLite ledger backing customers, inventory, orders, and ledger_entries."""

    def __init__(self) -> None:
        self._conn = sqlite3.connect(":memory:")
        self._conn.row_factory = sqlite3.Row
        self._order_seq = 0
        self._entry_seq = 0
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS customers (
                    customer_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL DEFAULT '',
                    balance REAL NOT NULL DEFAULT 0.0,
                    credit_limit REAL NOT NULL DEFAULT 0.0
                );

                CREATE TABLE IF NOT EXISTS inventory (
                    warehouse_id TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    item_name TEXT NOT NULL DEFAULT '',
                    stock INTEGER NOT NULL DEFAULT 0,
                    unit_price REAL NOT NULL DEFAULT 0.0,
                    PRIMARY KEY (warehouse_id, item_id)
                );

                CREATE TABLE IF NOT EXISTS orders (
                    order_id TEXT PRIMARY KEY,
                    op_id TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    warehouse_id TEXT NOT NULL,
                    items_json TEXT NOT NULL,
                    total_amount REAL NOT NULL,
                    confirmed INTEGER NOT NULL DEFAULT 0,
                    invoice_no TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ledger_entries (
                    entry_id TEXT PRIMARY KEY,
                    op_id TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    warehouse_id TEXT NOT NULL,
                    amount REAL NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

```
#### 2. Giải phẫu Cú pháp Python & SQL

* **`sqlite3.connect(":memory:")` :** Tạo một cơ sở dữ liệu SQLite nằm hoàn toàn trong bộ nhớ RAM (tốc độ cực nhanh, không tạo file rác trên ổ cứng, và khi gọi `self._conn.close` ở cuối mỗi check thì toàn bộ DB tự giải phóng sạch sẽ).
* **`self._conn.row_factory = sqlite3.Row` :** Bình thường, SQLite trả kết quả từng dòng dưới dạng tuple vô danh như `('ord_0001', 716.0)` khiến bạn phải nhớ chỉ số `row[0]`, `row[1]`. Gán `row_factory = sqlite3.Row` cho phép đọc theo **tên cột như dictionary**: `row["order_id"]`, `row["balance"]`!
* **`with self._conn:` :** Mở một giao dịch SQLite tự động `COMMIT` khi chạy xong và `ROLLBACK` nếu có lỗi giữa chừng.
* **`executescript(...)` :** Thực thi một chuỗi nhiều câu lệnh SQL cách nhau bởi dấu `;` cùng lúc (khác với `.execute(...)` chỉ chạy được đúng 1 câu lệnh SQL).

#### 3. Ý nghĩa của 4 Bảng SQLite

1. **`customers`**: Lưu số dư `balance` của từng khách hàng (`PRIMARY KEY` là `customer_id`).
2. **`inventory`**: Lưu tồn kho `stock` và đơn giá `unit_price`. Khóa chính kép `PRIMARY KEY (warehouse_id, item_id)` nghĩa là mỗi món hàng ở mỗi kho có một dòng tồn kho riêng biệt.
3. **`orders`**: Lưu đơn hàng (`order_id`, danh sách món dạng JSON `items_json`, tổng tiền `total_amount`, cờ xác nhận `confirmed` kiểu `0/1`, số hóa đơn `invoice_no`).
4. **`ledger_entries`**: Sổ cái kế toán ghi nhận từng bút toán thanh toán (`entry_id`, `op_id`, `amount`, trạng thái `'COMMITTED'` rồi chuyển sang `'CONFIRMED'`).

---

### A.2 Nạp dữ liệu khởi tạo (`seed_customer`, `seed_item`, ``)

#### 1. Trích đoạn code gốc ([sqlite_ledger.py:L67–L108](../../../sut/sqlite_ledger.py#L67-L108))


```python
    def seed_customer(
        self,
        customer_id: str,
        balance: float = 10000.0,
        name: str = "",
        credit_limit: float = 10000.0,
    ) -> None:
        """Insert or update a customer balance record."""
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO customers (customer_id, name, balance, credit_limit)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(customer_id) DO UPDATE SET
                    name = excluded.name,
                    balance = excluded.balance,
                    credit_limit = excluded.credit_limit
                """,
                (customer_id, name, float(balance), float(credit_limit)),
            )

    def seed_item(
        self,
        warehouse_id: str,
        item_id: str,
        stock: int = 100,
        unit_price: float = 10.0,
        item_name: str = "",
    ) -> None:
        """Insert or update a warehouse inventory item."""
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO inventory (warehouse_id, item_id, item_name, stock, unit_price)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(warehouse_id, item_id) DO UPDATE SET
                    item_name = excluded.item_name,
                    stock = excluded.stock,
                    unit_price = excluded.unit_price
                """,
                (warehouse_id, item_id, item_name, int(stock), float(unit_price)),
            )
```

#### 2. Giải phẫu Cú pháp Python & SQL

* **Dấu `?` (Parameterized Query):** Tuyệt đối không nối chuỗi f-string vào giá trị SQL để tránh lỗi cú pháp/SQL injection; thay vào đó đặt dấu `?` và truyền tuple tham số `(customer_id, name, ...)` vào đối số thứ hai của `.execute(...)`.
* **`ON CONFLICT(...) DO UPDATE SET ... = excluded....`:** Cú pháp **UPSERT** chuẩn của SQLite: nếu `customer_id` (bảng `customers`) hoặc cặp `(warehouse_id, item_id)` (bảng `inventory`) chưa có thì thêm mới (`INSERT`), nếu đã trùng khóa chính thì cập nhật đè bằng giá trị mới (`excluded.balance` / `excluded.stock` là giá trị vừa truyền vào ở vế `VALUES`).
* **Ép kiểu tường minh (`int(stock)`, `float(unit_price)`):** Bảo đảm dữ liệu lưu xuống cột `INTEGER` và `REAL` của SQLite luôn đúng kiểu kể cả khi đầu vào đọc từ YAML/JSON là chuỗi số.

---

### A.3 Giao Dịch Thanh Toán Nguyên Tử & Chống Trùng (`commit_payment`, ``)

#### 1. Trích đoạn code gốc ([sqlite_ledger.py:L110–L227](../../../sut/sqlite_ledger.py#L110-L227))


```python
    def commit_payment(
        self,
        op_id: str,
        owner: str,
        customer_id: str,
        warehouse_id: str,
        items: list[dict[str, Any]],
        total_amount: float,
        created_at: str,
        dedupe_enabled: bool = True,
    ) -> dict[str, Any]:
        """Atomically record order + ledger entry and deduct customer balance & inventory stock."""
        with self._conn:
            if dedupe_enabled:
                row = self._conn.execute(
                    """
                    SELECT l.entry_id, l.order_id, o.invoice_no, l.status
                    FROM ledger_entries l
                    LEFT JOIN orders o ON o.order_id = l.order_id
                    WHERE l.op_id = ?
                    LIMIT 1
                    """,
                    (op_id,),
                ).fetchone()
                if row is not None:
                    return {
                        "entry_id": row["entry_id"],
                        "order_id": row["order_id"],
                        "invoice_no": row["invoice_no"] or "",
                        "op_id": op_id,
                        "status": row["status"],
                        "deduplicated": True,
                    }

            cust = self._conn.execute(
                "SELECT balance FROM customers WHERE customer_id = ?",
                (customer_id,),
            ).fetchone()
            if cust is None:
                self._conn.execute(
                    "INSERT INTO customers (customer_id, name, balance, credit_limit) VALUES (?, '', 0.0, 0.0)",
                    (customer_id,),
                )
            self._conn.execute(
                "UPDATE customers SET balance = round(balance - ?, 2) WHERE customer_id = ?",
                (float(total_amount), customer_id),
            )

            for item in items:
                item_id = str(item["item_id"])
                qty = int(item["qty"])
                unit_price = float(item.get("unit_price", 0.0))
                inv = self._conn.execute(
                    "SELECT stock FROM inventory WHERE warehouse_id = ? AND item_id = ?",
                    (warehouse_id, item_id),
                ).fetchone()
                if inv is None:
                    self._conn.execute(
                        "INSERT INTO inventory (warehouse_id, item_id, item_name, stock, unit_price) VALUES (?, ?, '', 0, ?)",
                        (warehouse_id, item_id, unit_price),
                    )
                self._conn.execute(
                    "UPDATE inventory SET stock = stock - ? WHERE warehouse_id = ? AND item_id = ?",
                    (qty, warehouse_id, item_id),
                )

            self._order_seq += 1
            self._entry_seq += 1
            order_id = f"ord_{self._order_seq:04d}"
            invoice_no = f"inv_{self._order_seq:04d}"
            entry_id = f"led_{self._entry_seq:04d}"

            self._conn.execute(
                """
                INSERT INTO orders (
                    order_id, op_id, owner, customer_id, warehouse_id,
                    items_json, total_amount, confirmed, invoice_no, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    order_id,
                    op_id,
                    owner,
                    customer_id,
                    warehouse_id,
                    json.dumps(items, sort_keys=True),
                    float(total_amount),
                    invoice_no,
                    created_at,
                ),
            )
            self._conn.execute(
                """
                INSERT INTO ledger_entries (
                    entry_id, op_id, order_id, owner, customer_id,
                    warehouse_id, amount, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'COMMITTED', ?)
                """,
                (
                    entry_id,
                    op_id,
                    order_id,
                    owner,
                    customer_id,
                    warehouse_id,
                    float(total_amount),
                    created_at,
                ),
            )

            return {
                "entry_id": entry_id,
                "order_id": order_id,
                "invoice_no": invoice_no,
                "op_id": op_id,
                "status": "COMMITTED",
                "deduplicated": False,
            }
```
#### 2. Giải phẫu Cú pháp Python & SQL

* **`(op_id,)` :** Dấu phẩy thừa sau `op_id` cực kỳ quan trọng! Trong Python, `(op_id)` chỉ là cặp ngoặc nhóm bình thường (kiểu `str`), còn `(op_id,)` mới tạo ra một **tuple 1 phần tử** đúng chuẩn `.execute` yêu cầu.
* **`.fetchone` (``, ``):** Lấy 1 dòng đầu tiên từ kết quả truy vấn SQLite (trả về `None` nếu không có dòng nào).
* **`round(balance - ?, 2)` :** Làm tròn ngay trong SQL tới 2 chữ số thập phân để tránh sai số dấu phẩy động kiểu `3159.0000000000005`.

#### 3. Ý nghĩa Kỹ thuật

Toàn bộ 4 hành động (trừ tiền khách hàng, trừ tồn kho từng món, tạo dòng trong `orders`, tạo bút toán trong `ledger_entries`) nằm trong **1 transaction duy nhất `with self._conn:`**. Nếu `dedupe_enabled=True` và `op_id` đã từng commit, SQLite trả về ngay `"deduplicated": True` mà không trừ tiền thêm lần nào.

---

### A.4 Xác nhận đơn hàng (`confirm_order`, ``) & Đọc ảnh chụp (`get_snapshot`, ``)

#### 1. Trích đoạn code gốc ([sqlite_ledger.py:L229–L364](../../../sut/sqlite_ledger.py#L229-L364))


```python
    def confirm_order(
        self,
        op_id: str,
        customer_id: str = "",
        warehouse_id: str = "",
    ) -> dict[str, Any] | None:
        """Mark the order and ledger entry for ``op_id`` (or latest matching customer/warehouse) as confirmed."""
        with self._conn:
            cur = self._conn.execute(
                "UPDATE orders SET confirmed = 1 WHERE op_id = ?",
                (op_id,),
            )
            self._conn.execute(
                "UPDATE ledger_entries SET status = 'CONFIRMED' WHERE op_id = ?",
                (op_id,),
            )
            row = self._conn.execute(
                "SELECT order_id, op_id, confirmed, invoice_no FROM orders WHERE op_id = ? ORDER BY rowid DESC LIMIT 1",
                (op_id,),
            ).fetchone()
            if cur.rowcount == 0 and customer_id and warehouse_id:
                row = self._conn.execute(
                    "SELECT order_id, op_id, confirmed, invoice_no FROM orders "
                    "WHERE customer_id = ? AND warehouse_id = ? ORDER BY rowid DESC LIMIT 1",
                    (customer_id, warehouse_id),
                ).fetchone()
                if row is not None:
                    self._conn.execute(
                        "UPDATE orders SET confirmed = 1 WHERE order_id = ?",
                        (row["order_id"],),
                    )
                    self._conn.execute(
                        "UPDATE ledger_entries SET status = 'CONFIRMED' WHERE order_id = ?",
                        (row["order_id"],),
                    )
                    row = self._conn.execute(
                        "SELECT order_id, op_id, confirmed, invoice_no FROM orders WHERE order_id = ?",
                        (row["order_id"],),
                    ).fetchone()
            if row is None:
                return None
            return {
                "order_id": row["order_id"],
                "op_id": row["op_id"],
                "confirmed": bool(row["confirmed"]),
                "invoice_no": row["invoice_no"],
            }

    def get_snapshot(
        self,
        customer_id: str,
        warehouse_id: str,
        item_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Read current customer balance, warehouse inventory, and ledger summary."""
        entry_rows = self._conn.execute(
            "SELECT entry_id FROM ledger_entries ORDER BY rowid ASC"
        ).fetchall()
        ledger_entry_ids = [r["entry_id"] for r in entry_rows]

        latest_order_row = self._conn.execute(
            "SELECT order_id, op_id, owner, customer_id, warehouse_id, items_json, "
            "total_amount, confirmed, invoice_no "
            "FROM orders ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        latest_order = (
            {
                "order_id": latest_order_row["order_id"],
                "op_id": latest_order_row["op_id"],
                "owner": latest_order_row["owner"],
                "customer_id": latest_order_row["customer_id"],
                "warehouse_id": latest_order_row["warehouse_id"],
                "items": json.loads(latest_order_row["items_json"]),
                "total_amount": float(latest_order_row["total_amount"]),
                "confirmed": bool(latest_order_row["confirmed"]),
                "invoice_no": latest_order_row["invoice_no"],
            }
            if latest_order_row is not None
            else None
        )

        eff_customer_id = customer_id or (latest_order["customer_id"] if latest_order is not None else "")
        eff_warehouse_id = warehouse_id or (latest_order["warehouse_id"] if latest_order is not None else "")

        cust_row = self._conn.execute(
            "SELECT customer_id, name, balance, credit_limit FROM customers WHERE customer_id = ?",
            (eff_customer_id,),
        ).fetchone()
        customer = (
            {
                "customer_id": cust_row["customer_id"],
                "name": cust_row["name"],
                "balance": float(cust_row["balance"]),
                "credit_limit": float(cust_row["credit_limit"]),
            }
            if cust_row is not None
            else None
        )

        if item_ids:
            placeholders = ",".join("?" for _ in item_ids)
            inv_rows = self._conn.execute(
                f"SELECT item_id, item_name, stock, unit_price FROM inventory "
                f"WHERE warehouse_id = ? AND item_id IN ({placeholders}) ORDER BY item_id",
                (eff_warehouse_id, *item_ids),
            ).fetchall()
        else:
            inv_rows = self._conn.execute(
                "SELECT item_id, item_name, stock, unit_price FROM inventory "
                "WHERE warehouse_id = ? ORDER BY item_id",
                (eff_warehouse_id,),
            ).fetchall()

        inventory = {
            r["item_id"]: {
                "item_name": r["item_name"],
                "stock": int(r["stock"]),
                "unit_price": float(r["unit_price"]),
            }
            for r in inv_rows
        }
        inventory_stock = {r["item_id"]: int(r["stock"]) for r in inv_rows}

        return {
            "customer": customer,
            "warehouse_id": eff_warehouse_id,
            "inventory": inventory,
            "inventory_stock": inventory_stock,
            "ledger_count": len(ledger_entry_ids),
            "ledger_entry_ids": ledger_entry_ids,
            "latest_order": latest_order,
        }

    def close(self) -> None:
        """Close underlying SQLite connection."""
        self._conn.close()
```



```python
    def get_snapshot(
        self,
        customer_id: str,
        warehouse_id: str,
        item_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Read current customer balance, warehouse inventory, and ledger summary."""
        entry_rows = self._conn.execute(
            "SELECT entry_id FROM ledger_entries ORDER BY rowid ASC"
        ).fetchall()
        ledger_entry_ids = [r["entry_id"] for r in entry_rows]

        latest_order_row = self._conn.execute(
            "SELECT order_id, op_id, owner, customer_id, warehouse_id, items_json, "
            "total_amount, confirmed, invoice_no "
            "FROM orders ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        latest_order = (
            {
                "order_id": latest_order_row["order_id"],
                "op_id": latest_order_row["op_id"],
                "owner": latest_order_row["owner"],
                "customer_id": latest_order_row["customer_id"],
                "warehouse_id": latest_order_row["warehouse_id"],
                "items": json.loads(latest_order_row["items_json"]),
                "total_amount": float(latest_order_row["total_amount"]),
                "confirmed": bool(latest_order_row["confirmed"]),
                "invoice_no": latest_order_row["invoice_no"],
            }
            if latest_order_row is not None
            else None
        )

        eff_customer_id = customer_id or (latest_order["customer_id"] if latest_order is not None else "")
        eff_warehouse_id = warehouse_id or (latest_order["warehouse_id"] if latest_order is not None else "")

        cust_row = self._conn.execute(
            "SELECT customer_id, name, balance, credit_limit FROM customers WHERE customer_id = ?",
            (eff_customer_id,),
        ).fetchone()
        customer = (
            {
                "customer_id": cust_row["customer_id"],
                "name": cust_row["name"],
                "balance": float(cust_row["balance"]),
                "credit_limit": float(cust_row["credit_limit"]),
            }
            if cust_row is not None
            else None
        )

        if item_ids:
            placeholders = ",".join("?" for _ in item_ids)
            inv_rows = self._conn.execute(
                f"SELECT item_id, item_name, stock, unit_price FROM inventory "
                f"WHERE warehouse_id = ? AND item_id IN ({placeholders}) ORDER BY item_id",
                (eff_warehouse_id, *item_ids),
            ).fetchall()
        else:
            inv_rows = self._conn.execute(
                "SELECT item_id, item_name, stock, unit_price FROM inventory "
                "WHERE warehouse_id = ? ORDER BY item_id",
                (eff_warehouse_id,),
            ).fetchall()

        inventory = {
            r["item_id"]: {
                "item_name": r["item_name"],
                "stock": int(r["stock"]),
                "unit_price": float(r["unit_price"]),
            }
            for r in inv_rows
        }
        inventory_stock = {r["item_id"]: int(r["stock"]) for r in inv_rows}

        return {
            "customer": customer,
            "warehouse_id": eff_warehouse_id,
            "inventory": inventory,
            "inventory_stock": inventory_stock,
            "ledger_count": len(ledger_entry_ids),
            "ledger_entry_ids": ledger_entry_ids,
            "latest_order": latest_order,
        }

    def close(self) -> None:
        """Close underlying SQLite connection."""
        self._conn.close()
```

#### 2. Giải phẫu Cú pháp Python & SQL trong `get_snapshot`

* **`.fetchall` vs `.fetchone` (``, ``):** `.fetchall` trả về toàn bộ danh sách các dòng (`list[sqlite3.Row]`), dùng cho `ledger_entry_ids` và `inv_rows`; `.fetchone` chỉ lấy 1 dòng đầu tiên (`latest_order_row` với `ORDER BY rowid DESC LIMIT 1`).
* **`placeholders = ",".join("?" for _ in item_ids)`  & `(eff_warehouse_id, *item_ids)` :** Kỹ thuật tạo mệnh đề SQL `IN (?, ?, ?)` động khớp đúng số phần tử của `item_ids`, rồi dùng toán tử `*` bung list `item_ids` nối tiếp sau `eff_warehouse_id` vào cùng 1 tuple tham số!
* **Dict comprehension 2 tầng :** Biến bảng `inv_rows` thành 2 dạng: `inventory` (chi tiết tên, tồn kho, giá — dùng cho Bước 1 & `save_all`) và `inventory_stock` (`{item_id: stock}` — dùng cho `observe`).

#### 3. Hai Chi Tiết "Chết Người" Khi Kết Hợp `confirm_order` & `get_snapshot`

1. **Tại sao `confirm_order` có nhánh dự phòng `if cur.rowcount == 0` ?**
   * Hãy xét thử nghiệm `-R` tại điểm cắt `post-commit` (`cut_k = 3`) của Workflow B:
   * Trước khi ngắt, Bước 3 đã thanh toán với `op_id = "op_B_0000"`.
   * Sau khi `restore` với `-R`, phiên mới không có `R` nên mang `op_id = "op_B_0001"`.
   * Phiên mới chạy tiếp Bước 4 (`confirm`). Nếu `confirm_order` chỉ tìm `WHERE op_id = 'op_B_0001'`, nó sẽ không cập nhật được `confirmed = 1` cho đơn cũ, dẫn tới **`MR1` bắt nhầm lỗi `-R`**!
   * Nhờ nhánh dự phòng `cur.rowcount == 0` (khi không thấy `op_B_0001`, tìm đơn gần nhất theo `(customer_id, warehouse_id)` để xác nhận), Bước 4 vẫn hoàn thành bình thường (`MR1` trả về `0` vi phạm), giữ cho lỗi mất `op_id` (`-R`) **chỉ bộc lộ duy nhất qua `MR4` (`replay_effect`)**!
2. **Tại sao `get_snapshot` dùng `eff_customer_id = customer_id or (latest_order["customer_id"] ...)` ?**
   * Tương tự với `-D` tại điểm cắt `post-commit` (`cut_k = 3`): khi khôi phục thiếu `D`, biến RAM `self.customer_id` và `self.warehouse_id` bị reset về `""`. Nhờ lấy lại `customer_id`/`warehouse_id` từ `latest_order` đã commit trong bảng `orders`, `get_snapshot` vẫn đọc đúng số dư & tồn kho thực dưới SQLite!

---

## Phần B: Giải Phẫu [`sut/workflow_b.py`](../../../sut/workflow_b.py) 

### B.1 Các bước nghiệp vụ `run_step`, `replay_effect` & `save_all` 

#### 1. Trích đoạn code gốc ([workflow_b.py:L93–L184](../../../sut/workflow_b.py#L93-L184))


```python
    @staticmethod
    def _normalize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "item_id": str(it["item_id"]),
                "qty": int(it["qty"]),
                "unit_price": float(it["unit_price"]),
            }
            for it in raw_items
        ]

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        if step_idx not in self._STEP_ACTIONS:
            raise ValueError(f"Invalid WorkflowB step index: {step_idx}")

        self.clock.advance(1.0)
        ts = self.clock.now_iso()
        if op_id is not None:
            self.op_id = op_id

        result: dict[str, Any] = {"step": step_idx, "timestamp": ts}

        if step_idx == 1:
            self.customer_id = str(payload.get("customer_id", ""))
            self.warehouse_id = str(payload.get("warehouse_id", ""))
            snap = self.ledger.get_snapshot(self.customer_id, self.warehouse_id)
            self._warehouse_inventory_view = snap["inventory"]
        elif step_idx == 2:
            self.items = self._normalize_items(payload.get("items", []))
            self.total_amount = round(
                sum(it["qty"] * it["unit_price"] for it in self.items),
                2,
            )
        elif step_idx == 3:
            effective_op_id = op_id if op_id is not None else self.op_id
            commit_res = self._commit_payment(effective_op_id)
            result.update(commit_res)
        elif step_idx == 4:
            self.confirmed = True
            confirm_res = self.ledger.confirm_order(
                self.op_id,
                customer_id=self.customer_id,
                warehouse_id=self.warehouse_id,
            )
            if confirm_res is not None:
                result.update(confirm_res)

        self.current_step = step_idx
        if step_idx not in self.completed_steps:
            self.completed_steps.append(step_idx)

        self._event_log.append(
            {
                "step": step_idx,
                "action": self._STEP_ACTIONS[step_idx],
                "timestamp": ts,
                "payload_keys": sorted(payload.keys()),
            }
        )
        self._validation_cache[f"step_{step_idx}"] = {
            "valid": True,
            "validated_at": ts,
        }
        self._draft_history.append(
            {
                "step": step_idx,
                "timestamp": ts,
                "total_amount": self.total_amount,
            }
        )
        return result

    def get_next_step(self) -> int | None:
        if self.current_step < 4:
            return self.current_step + 1
        return None

    def finalize_resumed_session(self) -> None:
        """No-op after resumption; missing (R) faults surface on effect replay."""
        return None

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        effective_op_id = op_id if op_id is not None else self.op_id
        result = self._commit_payment(effective_op_id)
        if self.confirmed:
            self.ledger.confirm_order(
                effective_op_id,
                customer_id=self.customer_id,
                warehouse_id=self.warehouse_id,
            )
        return result

```
#### 2. Giải phẫu Cú pháp Python & Ý nghĩa Kỹ thuật

* **`result.update(commit_res)` :** Gộp toàn bộ các khóa/giá trị trong từ điển `commit_res` (`entry_id`, `order_id`, `status`...) vào từ điển `result`.
* **Bước 1 đọc ảnh kho thật :** Ngay ở Bước 1, Workflow B truy vấn bảng `inventory` thật từ `SQLiteLedger` vào biến tạm `self._warehouse_inventory_view`. Biến này **không** đưa vào $B_k$ và **không** đưa vào `save_all_structural`, mà chỉ đưa vào `save_all`  nếu `1 in self.completed_steps`. Đó là lý do ở `tables/e1_snapshot_by_cut.csv`, ngay tại lớp `start (k=1)` của B đã có sự chênh lệch giữa `mean_structural_bytes = 684.0` và `mean_save_all_bytes = 947.2`!
* **Làm tròn `round(..., 2)` ở ``:** Chống sai số dấu phẩy động IEEE-754 khi tính tổng tiền (ví dụ `0.1 + 0.2 = 0.30000000000000004` sẽ được làm tròn thành `0.3`).

---

### B.2 Lưu biên `B_k`, Khôi phục `restore` & Quan sát `observe` 

* **`_build_boundary_dict` :**
  * `"I"`: `user_id`, `device_id`, `session_id`
  * `"D"`: `customer_id`, `warehouse_id`, `items`, `total_amount`
  * `"P"`: `current_step`, `completed_steps`
  * `"R"`: `op_id`, `effect_committed`
* **`restore` :** Giống hệt cơ chế của Workflow A:
  * Thiếu `"I"` $\to$ gán thẳng `self.user_id = user_id` của caller mà không kiểm tra chủ sở hữu.
  * Thiếu `"D"` $\to$ reset 4 trường dữ liệu về rỗng/`0.0`.
  * Thiếu `"P"` $\to$ `current_step = 0`, `completed_steps = []`, `confirmed = False` (còn khi có `"P"`, `self.confirmed = 4 in self.completed_steps`).
  * Thiếu `"R"` $\to$ giữ `op_B_0001` của phiên mới, `effect_committed = False`.
  * Tiến đồng hồ `+60.0s` và làm mới `session_token`/`nonce`.
* **`observe` :** Đọc trực tiếp từ `snap = self.ledger.get_snapshot(self.customer_id, self.warehouse_id)`. Các trường chính gồm: `final_order`, `current_step`, `ledger_count`, `customer_balance`, `inventory_stock`, `order_id`, `invoice_no`, `ledger_entry_ids`, `timestamps`, `session_token`, `nonce`, `unordered_tags`.

---

## Phần C: Bảng Đối Chiếu Trực Diện Workflow A vs. Workflow B

| Tiêu chí | Workflow A ([`workflow_a.py`](../../../sut/workflow_a.py)) | Workflow B ([`workflow_b.py`](../../../sut/workflow_b.py)) |
| :--- | :--- | :--- |
| **Nghiệp vụ mô phỏng** | Nộp hồ sơ 5 bước có rẽ nhánh | Đặt hàng TPC-C 4 bước tuyến tính |
| **Kho lưu trữ ngoài** | `SubmissionStore` (list trong RAM) | `SQLiteLedger` (`sqlite3` `:memory:` 4 bảng) |
| **Cấu trúc rẽ nhánh** | Có cờ `has_dependents`: nếu `True` chạy `[1,2,3,4,5]`, nếu `False` nhảy `[1,3,4,5]` | Tuyến tính cố định `[1,2,3,4]` |
| **Các điểm cắt hợp lệ** | `1 (start), [2 (middle)], 3 (middle), 4 (pre-effect), 5 (post-commit)` | `1 (start), 2 (pre-effect), 3 (post-commit)` |
| **Bước tạo tác động ngoài** | Bước 5 (`submit` $\to$ ghi hồ sơ) | Bước 3 (`payment` $\to$ trừ tiền, trừ kho, ghi sổ cái) |
| **Bộ đệm live trong `save_all`** | `raw_attachment_buffer` (~1.500 B sau Bước 3) | `warehouse_inventory_view` (truy vấn SQLite sau Bước 1) |
| **Dữ liệu khối `(D)`** | `full_name, email, national_id, dependents, attachment_name, file_hash, declared` | `customer_id, warehouse_id, items, total_amount` |
| **Cơ sở dữ liệu trong `observe`** | `final_record`, `submitted_count`, `record_id`, `submission_ids` | `final_order`, `ledger_count`, `customer_balance`, `inventory_stock`, `order_id`, `invoice_no`, `ledger_entry_ids` |
