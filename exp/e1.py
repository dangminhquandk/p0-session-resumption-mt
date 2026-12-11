"""E1 experiment scaffold (scheduled 13-14/12/2026)."""

from __future__ import annotations

from exp.schema import run_scaffold_cli


def main() -> None:
    run_scaffold_cli("E1", "Boundary-state sufficiency B_k ablation (scheduled 13-14/12)")


if __name__ == "__main__":
    main()
