"""Session calendar and session-relative time helpers (TECH-DESIGN 11, 13; ALGORITHMS 19 GV-12)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from tc.core import time as tct
from tc.core.calendar import ExchangeCalendar
from tc.core.config import load_settings
from tc.core.errors import TcError

CAL = ExchangeCalendar()
S = load_settings()


def et(s: datetime) -> str:
    return tct.to_et(s).strftime("%H:%M")


def test_normal_session_bounds_in_utc() -> None:
    s = CAL.session(date(2026, 11, 30))
    assert s is not None and not s.early_close
    assert s.t_open == datetime(2026, 11, 30, 14, 30, tzinfo=UTC)
    assert s.t_close == datetime(2026, 11, 30, 21, 0, tzinfo=UTC)


def test_summer_session_follows_daylight_saving() -> None:
    s = CAL.session(date(2026, 7, 1))
    assert s is not None and s.t_open == datetime(2026, 7, 1, 13, 30, tzinfo=UTC)


def test_holidays_and_early_closes() -> None:
    assert CAL.session(date(2026, 11, 26)) is None  # Thanksgiving
    friday = CAL.session(date(2026, 11, 27))
    assert friday is not None and friday.early_close and et(friday.t_close) == "13:00"
    assert CAL.session(date(2026, 11, 28)) is None  # Saturday


def test_next_and_prior_sessions_skip_closed_days() -> None:
    assert CAL.next_session(date(2026, 11, 25)).date == date(2026, 11, 27)
    prior = CAL.prior_sessions(date(2026, 11, 30), 3)
    assert [p.date for p in prior] == [date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 27)]


def windows(d: date) -> dict[str, str]:
    s = CAL.session(d)
    assert s is not None
    pb = S.playbooks
    cut = tct.earlier(
        tct.at_et(s, S.events.earnings_avoidance.cutoff_et),
        tct.before_close(s, S.events.earnings_avoidance.cutoff_before_close_min),
    )
    return {
        "entries_from": et(tct.after_open(s, S.session.entries_from_open_min)),
        "pb1": et(tct.after_open(s, pb.pb1.window_from_open_min))
        + "–"
        + et(tct.after_open(s, pb.pb1.window_to_open_min)),
        "pb2_intraday_to": et(tct.before_close(s, pb.pb2.intraday_to_close_min)),
        "pb3_to": et(tct.before_close(s, pb.pb3.window_to_close_min)),
        "earnings_cutoff": et(cut),
        "exits_only": et(tct.before_close(s, S.session.exits_only_before_close_min)),
        "eod_exit": et(tct.before_close(s, S.session.eod_exit_before_close_min)),
        "hard_flat": et(tct.before_close(s, S.session.hard_flat_before_close_min)),
    }


def test_gv12_early_close_windows() -> None:
    # ALGORITHMS 19, GV-12: early close 13:00 ET
    assert windows(date(2026, 11, 27)) == {
        "entries_from": "09:35",
        "pb1": "09:45–11:30",
        "pb2_intraday_to": "12:00",
        "pb3_to": "11:00",
        "earnings_cutoff": "11:00",
        "exits_only": "12:30",
        "eod_exit": "12:45",
        "hard_flat": "12:55",
    }


def test_normal_day_windows_match_the_clock_times_in_spec() -> None:
    w = windows(date(2026, 11, 30))
    assert w["pb2_intraday_to"] == "15:00" and w["pb3_to"] == "14:00" and w["earnings_cutoff"] == "14:00"
    assert w["exits_only"] == "15:30" and w["eod_exit"] == "15:45" and w["hard_flat"] == "15:55"


def test_naive_datetimes_are_refused() -> None:
    with pytest.raises(TcError):
        tct.to_et(datetime(2026, 11, 30, 10, 0))
    with pytest.raises(TcError):
        tct.ensure_utc(datetime(2026, 11, 30, 10, 0))


def test_at_et_handles_the_daylight_saving_switch() -> None:
    before = CAL.session(date(2026, 3, 6))
    after = CAL.session(date(2026, 3, 9))
    assert before is not None and after is not None
    gap = tct.at_et(after, "07:00") - tct.at_et(before, "07:00")
    assert gap == timedelta(days=3) - timedelta(hours=1)
