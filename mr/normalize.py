"""Observation normalization (N0-N3) and field-level diffing for metamorphic checks."""

from __future__ import annotations

import copy
import json
from typing import Any, Sequence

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


class _IdCanonicalizer:
    """Assigns deterministic sequential tags ('id_0', 'inv_0', ...) within one Obs."""

    def __init__(self) -> None:
        self._id_map: dict[str, str] = {}
        self._inv_map: dict[str, str] = {}

    def canonical_id(self, value: Any) -> Any:
        if value is None or value == "":
            return value
        key = repr(value) if not isinstance(value, str) else f"s:{value}"
        if key not in self._id_map:
            self._id_map[key] = f"id_{len(self._id_map)}"
        return self._id_map[key]

    def canonical_invoice(self, value: Any) -> Any:
        if value is None or value == "":
            return value
        key = repr(value) if not isinstance(value, str) else f"s:{value}"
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


def classify_spurious_diff_components(diff_fields: Sequence[str]) -> set[str]:
    """Map diff field names to the normalization component categories that trigger them."""
    triggered: set[str] = set()
    id_and_invoice_keys = _ID_KEYS | _INVOICE_KEYS
    for field in diff_fields:
        if field in _TIMESTAMP_KEYS:
            triggered.add("timestamps")
        elif field in id_and_invoice_keys:
            triggered.add("ids_invoices")
        elif field in _EPHEMERAL_KEYS:
            triggered.add("tokens_nonces")
        elif field in _UNORDERED_LIST_KEYS:
            triggered.add("unordered_lists")
    return triggered


def json_values_equal(a: Any, b: Any) -> bool:
    """Strict JSON equality distinguishing bool from int/float (True != 1, False != 0)."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_values_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_values_equal(x, y) for x, y in zip(a, b))
    return a == b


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
