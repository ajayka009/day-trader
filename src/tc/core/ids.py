"""Identifiers (TECH-DESIGN 13): UUIDv7 generated in the application (RFC 9562 section 5.7).

Time comes from an injected clock and randomness from an injected generator, so ids are reproducible in
tests and replays. Within one millisecond, ids from one factory keep increasing (RFC 9562 section 6.2,
method 1: a 12-bit counter in `rand_a`)."""

from __future__ import annotations

import random
import uuid
from datetime import UTC, datetime
from typing import Protocol


class _Clock(Protocol):
    def now(self) -> datetime: ...


def _millis(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


class IdFactory:
    def __init__(self, clock: _Clock, rng: random.Random) -> None:
        self._clock = clock
        self._rng = rng
        self._last_ms = -1
        self._counter = 0

    def new(self) -> uuid.UUID:
        ms = _millis(self._clock.now())
        if ms <= self._last_ms:
            ms = self._last_ms
            self._counter += 1
            if self._counter > 0xFFF:  # counter exhausted: borrow the next millisecond
                ms += 1
                self._counter = self._rng.getrandbits(11)
        else:
            self._counter = self._rng.getrandbits(11)  # leave headroom for increments
        self._last_ms = ms
        rand_b = self._rng.getrandbits(62)
        value = (ms & 0xFFFF_FFFF_FFFF) << 80 | 0x7 << 76 | self._counter << 64 | 0b10 << 62 | rand_b
        return uuid.UUID(int=value)


def uuid7_time(u: uuid.UUID) -> datetime:
    """The millisecond timestamp carried by a UUIDv7."""
    return datetime.fromtimestamp((u.int >> 80) / 1000, tz=UTC)
