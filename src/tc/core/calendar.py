"""Exchange session calendar over `exchange_calendars` (TECH-DESIGN 2, 11; SPEC 6.1).

The library version is pinned in uv.lock. Early-close coverage is cross-checked against the exchange's
published calendar by T-1.7 `[needs-check: early-close coverage]`.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from typing import Any

import exchange_calendars as xcals
import pandas as pd

from tc.core.errors import CalendarError
from tc.core.time import to_et
from tc.core.types import Session

NORMAL_CLOSE_ET = (16, 0)
CALENDAR_START = "2010-01-01"  # history since 2016 (SPEC 6.1) plus warm-up


@lru_cache(maxsize=2)
def _calendar(code: str) -> Any:
    return xcals.get_calendar(code, start=CALENDAR_START)


class ExchangeCalendar:
    """Implements the `Calendar` protocol (TECH-DESIGN 11) for the New York Stock Exchange."""

    def __init__(self, code: str = "XNYS") -> None:
        self._cal = _calendar(code)

    def _check_range(self, d: date) -> None:
        first, last = self._cal.first_session.date(), self._cal.last_session.date()
        if not first <= d <= last:
            raise CalendarError(f"{d} is outside the calendar range {first}..{last}")

    def _make(self, label: pd.Timestamp) -> Session:
        t_open = self._cal.session_open(label).to_pydatetime().astimezone(UTC)
        t_close = self._cal.session_close(label).to_pydatetime().astimezone(UTC)
        close_et = to_et(t_close)
        return Session(
            date=label.date(),
            t_open=t_open,
            t_close=t_close,
            early_close=(close_et.hour, close_et.minute) < NORMAL_CLOSE_ET,
        )

    def session(self, d: date) -> Session | None:
        self._check_range(d)
        label = pd.Timestamp(d)
        return self._make(label) if self._cal.is_session(label) else None

    def next_session(self, d: date) -> Session:
        self._check_range(d)
        label = self._cal.date_to_session(pd.Timestamp(d + timedelta(days=1)), direction="next")
        return self._make(label)

    def prior_sessions(self, d: date, n: int) -> list[Session]:
        """The `n` sessions before `d`, oldest first; `d` itself is excluded."""
        self._check_range(d)
        if n <= 0:
            return []
        last = self._cal.date_to_session(pd.Timestamp(d - timedelta(days=1)), direction="previous")
        labels = self._cal.sessions_window(last, -n)
        return [self._make(x) for x in labels]

    def session_at(self, t: datetime) -> Session | None:
        """The session whose regular hours contain `t`, if any."""
        s = self.session(to_et(t).date())
        return s if s is not None and s.t_open <= t < s.t_close else None
