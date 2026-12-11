"""Deterministic fake clock so workflow tests never read system wall-clock time."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


class FakeClock:
    """Controllable monotonic/skewable UTC clock for reproducible runs."""

    def __init__(self, initial_iso: str = "2026-12-07T00:00:00Z") -> None:
        normalized = initial_iso.replace("Z", "+00:00")
        self._now = datetime.fromisoformat(normalized).astimezone(timezone.utc)

    def now(self) -> datetime:
        """Return current deterministic UTC timestamp."""
        return self._now

    def now_iso(self) -> str:
        """Return current deterministic timestamp in ISO-8601 UTC format."""
        return self._now.isoformat().replace("+00:00", "Z")

    def advance(self, seconds: float) -> datetime:
        """Advance clock forward by ``seconds``."""
        if seconds < 0:
            raise ValueError("FakeClock.advance requires non-negative seconds")
        self._now += timedelta(seconds=seconds)
        return self._now

    def apply_skew(self, seconds: float) -> datetime:
        """Shift clock by positive or negative ``seconds``."""
        self._now += timedelta(seconds=seconds)
        return self._now
