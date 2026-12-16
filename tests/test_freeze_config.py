"""Tests for 18/12 frozen configuration integrity and SHA-256 verification."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from exp.schema import compute_freeze_hash, validate_freeze_config

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_freeze_yaml_valid_and_tamper_detected(tmp_path: Path) -> None:
    """Verify configs/freeze.yaml passes integrity check and detects tampering."""
    freeze_path = PROJECT_ROOT / "configs" / "freeze.yaml"
    digest = validate_freeze_config(freeze_path)
    assert len(digest) == 64

    with freeze_path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    assert cfg["frozen"] is True
    assert cfg["statistics"]["a12_threshold"] == 0.64
    assert cfg["statistics"]["a12_trend_threshold"] == 0.56
    assert cfg["e3_budget_per_mutant"] == 300
    assert cfg["e3_seeds"] == [101, 202, 303, 404, 505]
    assert cfg["e3_checkpoints"] == [10, 25, 50, 100, 300]
    assert compute_freeze_hash(cfg) == digest

    tampered = dict(cfg)
    tampered["e3_budget_per_mutant"] = 999
    tampered_path = tmp_path / "freeze_tampered.yaml"
    tampered_path.write_text(yaml.safe_dump(tampered, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Freeze hash mismatch"):
        validate_freeze_config(tampered_path)
