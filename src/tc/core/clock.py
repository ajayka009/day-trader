"""Clocks (TECH-DESIGN 11, 13). `LiveClock` is the only place the wall clock is read; tests and replays use
`FrozenClock` and `ReplayClock`."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tc.core.errors import InvalidTimeError
from tc.core.time import ensure_utc


class LiveClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class FrozenClock:
    """A clock that moves only when told to."""

    def __init__(self, at: datetime) -> None:
        self._now = ensure_utc(at)

    def now(self) -> datetime:
        return self._now

    def set(self, at: datetime) -> None:
        self._now = ensure_utc(at)

    def advance(self, by: timedelta) -> None:
        self._now += by


class ReplayClock:
    """Replay time: set by the engine from the data being replayed, and never moves backwards."""

    def __init__(self, start: datetime) -> None:
        self._now = ensure_utc(start)

    def now(self) -> datetime:
        return self._now

    def advance_to(self, at: datetime) -> None:
        at = ensure_utc(at)
        if at < self._now:
            raise InvalidTimeError(f"replay clock cannot move back from {self._now} to {at}")
        self._now = at
