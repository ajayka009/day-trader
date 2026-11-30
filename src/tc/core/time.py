"""Time helpers (TECH-DESIGN 13). Everything stored and passed is timezone-aware UTC; conversion to
America/New_York happens only here and at the UI edge. Times in the spec are relative to a session's
`T_open` and `T_close` (SPEC 6.1), so these helpers take the session itself."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from tc.core.errors import InvalidTimeError

if TYPE_CHECKING:
    from tc.core.types import Session

ET = ZoneInfo("America/New_York")


def ensure_utc(dt: datetime) -> datetime:
    """Return `dt` in UTC; refuse naive datetimes."""
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise InvalidTimeError(f"naive datetime refused: {dt!r}")
    return dt.astimezone(UTC)


def to_et(dt: datetime) -> datetime:
    return ensure_utc(dt).astimezone(ET)


def parse_hhmm(text: str) -> time:
    try:
        hh, mm = text.split(":")
        return time(int(hh), int(mm))
    except ValueError as exc:
        raise InvalidTimeError(f"expected HH:MM, got {text!r}") from exc


def at_et(session: Session, hhmm: str) -> datetime:
    """The UTC instant of an Eastern clock time on the session's date."""
    return datetime.combine(session.date, parse_hhmm(hhmm), tzinfo=ET).astimezone(UTC)


def after_open(session: Session, minutes: int) -> datetime:
    return session.t_open + timedelta(minutes=minutes)


def before_close(session: Session, minutes: int) -> datetime:
    return session.t_close - timedelta(minutes=minutes)


def earlier(a: datetime, b: datetime) -> datetime:
    return min(ensure_utc(a), ensure_utc(b))


def later(a: datetime, b: datetime) -> datetime:
    return max(ensure_utc(a), ensure_utc(b))
