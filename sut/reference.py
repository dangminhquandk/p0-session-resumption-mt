"""Independent pure-function reference model for Workflow A (08-09/12 milestone)."""

from __future__ import annotations

import hashlib
from typing import Any


def _lookup_step(input_data: dict[str, Any], step_idx: int) -> dict[str, Any]:
    steps = input_data.get("steps", {})
    if step_idx in steps:
        return steps[step_idx]
    return steps.get(str(step_idx), {})


def reference_workflow_a(input_data: dict[str, Any]) -> dict[str, Any]:
    """Compute expected raw observation for Workflow A directly from input rules."""
    s1 = _lookup_step(input_data, 1)
    s2 = _lookup_step(input_data, 2)
    s3 = _lookup_step(input_data, 3)
    s4 = _lookup_step(input_data, 4)

    has_dependents = bool(s1.get("has_dependents", input_data.get("has_dependents", False)))
    raw_deps = s2.get("dependents", []) if has_dependents else []
    dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]

    if "raw_content" in s3:
        file_hash = hashlib.sha256(str(s3["raw_content"]).encode("utf-8")).hexdigest()
    elif "file_hash" in s3:
        file_hash = str(s3["file_hash"])
    else:
        file_hash = hashlib.sha256(b"").hexdigest()

    completed = [1, 2, 3, 4, 5] if has_dependents else [1, 3, 4, 5]

    return {
        "final_record": {
            "personal_info": {
                "full_name": str(s1.get("full_name", "")),
                "email": str(s1.get("email", "")),
                "national_id": str(s1.get("national_id", "")),
                "has_dependents": has_dependents,
            },
            "dependents": dependents,
            "attachment_name": str(s3.get("attachment_name", "")),
            "file_hash": file_hash,
            "declared": bool(s4.get("declared", True)),
            "owner": str(input_data["user_id"]),
        },
        "current_step": 5,
        "submitted_count": 1,
        "record_id": "rec_ref_0001",
        "submission_ids": ["rec_ref_0001"],
        "timestamps": [],
        "session_token": "",
        "nonce": "",
        "unordered_tags": [f"step_{s}" for s in completed],
    }
