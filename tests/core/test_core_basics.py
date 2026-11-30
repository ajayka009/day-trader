"""Clock, ids, reason codes, settings, and blob store (TECH-DESIGN 9-13; AGENTS 8)."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

import polars as pl
import pytest
import yaml
from pydantic import ValidationError

from tc.core import ids, reasons
from tc.core.blobstore import LocalBlobStore
from tc.core.clock import FrozenClock, LiveClock, ReplayClock
from tc.core.config import DEFAULTS_PATH, Settings, load_settings
from tc.core.errors import TcError
from tc.core.types import Bar, Direction, Level, Playbook, RecStatus, Venue

T0 = datetime(2026, 11, 30, 14, 30, tzinfo=UTC)


# ---------------------------------------------------------------- clock
def test_frozen_and_replay_clocks() -> None:
    fc = FrozenClock(T0)
    assert fc.now() == T0
    fc.advance(timedelta(minutes=1))
    assert fc.now() == T0 + timedelta(minutes=1)
    rc = ReplayClock(T0)
    rc.advance_to(T0 + timedelta(minutes=5))
    with pytest.raises(TcError):
        rc.advance_to(T0)  # replay time never moves backwards
    assert LiveClock().now().tzinfo is UTC


def test_clocks_refuse_naive_times() -> None:
    with pytest.raises(TcError):
        FrozenClock(datetime(2026, 11, 30, 9, 30))


# ---------------------------------------------------------------- ids
def test_uuid7_is_version_7_and_ordered_by_time() -> None:
    gen = ids.IdFactory(FrozenClock(T0), random.Random(7))
    a = gen.new()
    b = gen.new()  # same millisecond: still increasing
    assert a.version == 7 and b.version == 7 and a < b
    gen2 = ids.IdFactory(FrozenClock(T0 + timedelta(milliseconds=1)), random.Random(7))
    assert gen2.new() > b
    assert ids.uuid7_time(a) == T0


def test_ids_are_deterministic_for_a_seeded_generator() -> None:
    a = ids.IdFactory(FrozenClock(T0), random.Random(1)).new()
    b = ids.IdFactory(FrozenClock(T0), random.Random(1)).new()
    assert a == b


# ---------------------------------------------------------------- reasons
def test_every_gate_and_expiry_code_is_registered() -> None:
    for code in (
        "advisory_locked",
        "possibly_halted",
        "heat_cap",
        "size_too_small",
        "price_left_band",
        "entry_window_ended",
        "index_removal",
        "morning_checklist_failed",
        "watchlist_full",
    ):
        assert reasons.is_valid(code), code
    assert reasons.is_valid("lock_daily_halt") and reasons.is_valid("breaker_weekly")
    assert not reasons.is_valid("made_up_code") and not reasons.is_valid("lock_")
    assert reasons.kind_of("heat_cap") == "gate"


# ---------------------------------------------------------------- settings
def test_defaults_load_into_settings() -> None:
    s = load_settings()
    assert isinstance(s, Settings)
    assert s.risk.risk_per_trade == 0.005 and s.account.equity_basis_usd == 100000
    assert s.levels.validity_min.PB2 == 3
    assert "risk" in s.bundle_sections and "account" not in s.bundle_sections


def test_settings_are_frozen() -> None:
    s = load_settings()
    with pytest.raises(ValidationError):
        s.risk.risk_per_trade = 0.01  # type: ignore[misc]


def test_unknown_or_missing_keys_are_refused(tmp_path: Path) -> None:
    raw = yaml.safe_load(DEFAULTS_PATH.read_text())
    raw["risk"]["made_up"] = 1
    p = tmp_path / "bad.yaml"
    p.write_text(yaml.safe_dump(raw))
    with pytest.raises(TcError):
        load_settings(p)
    del raw["risk"]["made_up"]
    del raw["risk"]["position_cap"]
    p.write_text(yaml.safe_dump(raw))
    with pytest.raises(TcError):
        load_settings(p)


def test_generated_settings_models_match_defaults_yaml() -> None:
    from gen_settings import render  # tools/gen_settings.py

    generated = Path(__file__).resolve().parents[2] / "src" / "tc" / "core" / "settings_models.py"
    assert generated.read_text() == render(yaml.safe_load(DEFAULTS_PATH.read_text())), (
        "config/defaults.yaml changed: run `make settings` and commit the result"
    )


# ---------------------------------------------------------------- types
def test_core_enums_use_the_spec_names() -> None:
    assert [v.value for v in Venue] == ["SIM", "BROKER_PAPER", "ADVISORY"]
    assert {p.value for p in Playbook} == {"PB1", "PB2", "PB3", "DP1", "DP2"}
    assert Direction.LONG == "LONG" and Level.L1 == "L1"
    assert RecStatus.blocked == "blocked" and len(RecStatus) == 11


def test_bar_requires_utc_times() -> None:
    bar = Bar(
        symbol="SPY",
        t_open=T0,
        o=1,
        h=2,
        l=0.5,
        c=1.5,
        v=10,
        trades=None,
        vwap_bar=None,
        source="sample",
        exch_ts=None,
        first_seen=T0,
    )
    assert bar.t_open == T0
    with pytest.raises(ValidationError):
        Bar(
            symbol="SPY",
            t_open=datetime(2026, 11, 30, 9, 30),
            o=1,
            h=2,
            l=0.5,
            c=1.5,
            v=10,
            trades=None,
            vwap_bar=None,
            source="sample",
            exch_ts=None,
            first_seen=T0,
        )


# ---------------------------------------------------------------- blob store
def test_local_blobstore_round_trip(tmp_path: Path) -> None:
    store = LocalBlobStore(tmp_path)
    df = pl.DataFrame({"symbol": ["SPY"], "c": [600.5]})
    path = "bars_1m/source=sample/final=0/date=2026-11-30/part.parquet"
    assert not store.exists(path)
    store.write_parquet(path, df)
    assert store.exists(path) and store.read_parquet(path).equals(df)


def test_blobstore_refuses_paths_outside_its_root(tmp_path: Path) -> None:
    store = LocalBlobStore(tmp_path / "root")
    with pytest.raises(TcError):
        store.write_parquet("../escape.parquet", pl.DataFrame({"a": [1]}))
