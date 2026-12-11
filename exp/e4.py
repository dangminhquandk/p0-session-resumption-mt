"""E4 experiment scaffold (scheduled 19-20/12/2026)."""

from __future__ import annotations

from exp.schema import run_scaffold_cli


def main() -> None:
    run_scaffold_cli("E4", "False alarms and flakiness across N0-N3 x Z0-Z2 (scheduled 19-20/12)")


if __name__ == "__main__":
    main()
