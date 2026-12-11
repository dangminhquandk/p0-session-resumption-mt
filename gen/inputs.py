"""Deterministic input generators for Workflow A (5-step application) and Workflow B (TPC-C order entry)."""

from __future__ import annotations

import random
import string
from typing import Any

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


def _generate_workflow_a_input(rng: random.Random, idx: int, has_dependents: bool) -> dict[str, Any]:
    """Build a single deterministic input dictionary for Workflow A."""
    uid_num = rng.randint(1000, 9999)
    other_uid_num = rng.randint(1000, 9999)
    while other_uid_num == uid_num:
        other_uid_num = rng.randint(1000, 9999)

    dev_num = rng.randint(100, 999)
    alt_dev_num = rng.randint(100, 999)
    while alt_dev_num == dev_num:
        alt_dev_num = rng.randint(100, 999)
    other_dev_num = rng.randint(100, 999)

    first = rng.choice(_FIRST_NAMES)
    last = rng.choice(_LAST_NAMES)
    full_name = f"{last} {first}"
    email = f"{first.lower()}.{last.lower()}.{idx}.{rng.randint(10, 99)}@example.edu"
    national_id = f"{rng.randint(100000000000, 999999999999)}"

    dependents: list[dict[str, Any]] = []
    if has_dependents:
        n_deps = rng.randint(1, 3)
        for dep_idx in range(n_deps):
            dep_first = rng.choice(_FIRST_NAMES)
            relation = rng.choice(_RELATIONS)
            age = rng.randint(2, 68) if relation != "child" else rng.randint(1, 17)
            dependents.append(
                {
                    "name": f"{last} {dep_first} {dep_idx}",
                    "relation": relation,
                    "age": age,
                }
            )

    attachment_name = f"dossier_{idx}_{rng.randint(1000, 9999)}.pdf"
    raw_content = _make_attachment_payload(rng, target_len=1500)

    return {
        "user_id": f"user_a_{idx}_{uid_num}",
        "device_id": f"dev_a_{idx}_primary_{dev_num}",
        "alt_device_id": f"dev_a_{idx}_alt_{alt_dev_num}",
        "other_user_id": f"user_a_other_{idx}_{other_uid_num}",
        "other_device_id": f"dev_a_other_{idx}_{other_dev_num}",
        "has_dependents": has_dependents,
        "steps": {
            1: {
                "full_name": full_name,
                "email": email,
                "national_id": national_id,
                "has_dependents": has_dependents,
            },
            2: {
                "dependents": dependents,
            },
            3: {
                "attachment_name": attachment_name,
                "raw_content": raw_content,
            },
            4: {
                "declared": True,
            },
            5: {
                "submit": True,
            },
        },
    }


def _generate_workflow_b_input(rng: random.Random, idx: int) -> dict[str, Any]:
    """Build a single deterministic input dictionary for Workflow B with >=5x headroom."""
    uid_num = rng.randint(1000, 9999)
    other_uid_num = rng.randint(1000, 9999)
    while other_uid_num == uid_num:
        other_uid_num = rng.randint(1000, 9999)

    dev_num = rng.randint(100, 999)
    alt_dev_num = rng.randint(100, 999)
    while alt_dev_num == dev_num:
        alt_dev_num = rng.randint(100, 999)
    other_dev_num = rng.randint(100, 999)

    customer_id = f"cust_{idx}_{rng.randint(1000, 9999)}"
    warehouse_id = f"wh_{idx % 4 + 1}"

    n_catalog = rng.randint(3, 5)
    catalog_items: list[dict[str, Any]] = []
    for item_idx in range(n_catalog):
        unit_price = rng.randint(15, 250)
        catalog_items.append(
            {
                "warehouse_id": warehouse_id,
                "item_id": f"item_{idx}_{item_idx}_{rng.randint(100, 999)}",
                "unit_price": unit_price,
            }
        )

    n_ordered = rng.randint(1, min(3, n_catalog))
    chosen_catalog = rng.sample(catalog_items, k=n_ordered)
    order_items: list[dict[str, Any]] = []
    qty_by_item: dict[str, int] = {}
    order_total = 0

    for entry in chosen_catalog:
        qty = rng.randint(1, 5)
        item_id = entry["item_id"]
        unit_price = entry["unit_price"]
        qty_by_item[item_id] = qty
        order_total += qty * unit_price
        order_items.append(
            {
                "item_id": item_id,
                "qty": qty,
                "unit_price": unit_price,
            }
        )

    inventory: list[dict[str, Any]] = []
    for entry in catalog_items:
        ordered_qty = qty_by_item.get(entry["item_id"], 0)
        stock = max(ordered_qty * 5, 10) + rng.randint(5, 40)
        inventory.append(
            {
                "warehouse_id": entry["warehouse_id"],
                "item_id": entry["item_id"],
                "stock": stock,
                "unit_price": entry["unit_price"],
            }
        )

    initial_balance = order_total * 5 + rng.randint(100, 1000)

    return {
        "user_id": f"user_b_{idx}_{uid_num}",
        "device_id": f"dev_b_{idx}_primary_{dev_num}",
        "alt_device_id": f"dev_b_{idx}_alt_{alt_dev_num}",
        "other_user_id": f"user_b_other_{idx}_{other_uid_num}",
        "other_device_id": f"dev_b_other_{idx}_{other_dev_num}",
        "seed_state": {
            "customers": [
                {
                    "customer_id": customer_id,
                    "balance": initial_balance,
                }
            ],
            "inventory": inventory,
        },
        "steps": {
            1: {
                "customer_id": customer_id,
                "warehouse_id": warehouse_id,
            },
            2: {
                "items": order_items,
            },
            3: {
                "confirm_payment": True,
            },
            4: {
                "confirmed": True,
            },
        },
    }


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
