"""E2 experiment scaffold (scheduled 19-20/12/2026)."""

from __future__ import annotations

from exp.schema import run_scaffold_cli


def main() -> None:
    run_scaffold_cli("E2", "Fault detection MR1-MR4 vs B1/B2/B4 (scheduled 19-20/12)")


if __name__ == "__main__":
    main()
