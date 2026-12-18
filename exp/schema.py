"""Shared 17-column runs.csv schema, config validator, and Day-1 experiment CLI."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

import yaml

from gen.cuts import validate_cuts_against_config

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


def validate_config(path: Path) -> dict[str, Any]:
    """Validate draft experiment YAML configuration and workflow cut definitions."""
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    if not isinstance(cfg, dict):
        raise ValueError(f"Invalid YAML structure in {path}")

    required_keys = ("base_seed", "workflows", "normalization_levels", "noise_levels")
    missing = [key for key in required_keys if key not in cfg]
    if missing:
        raise ValueError(f"Config {path} missing required keys: {missing}")

    if not isinstance(cfg["base_seed"], int):
        raise ValueError(f"base_seed must be an integer, got {cfg['base_seed']!r}")

    workflows = cfg["workflows"]
    if not isinstance(workflows, dict) or "A" not in workflows or "B" not in workflows:
        raise ValueError(f"Config {path} must define workflows 'A' and 'B'")

    validate_cuts_against_config(cfg)
    return cfg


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
