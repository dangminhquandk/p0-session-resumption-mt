"""In-memory SQLite transactional ledger for Workflow B (TPC-C style order entry)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any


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
