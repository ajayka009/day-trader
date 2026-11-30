"""Core domain types (TECH-DESIGN 9 and 21). Names are binding across DATA-MODEL.md and API.md.

Types that mirror a table (Signal, Recommendation, EventRecord, Position, ...) are added by the task that
first writes their table (docs/decisions/0002-table-types-by-owning-task.md).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict

from tc.core.time import ensure_utc

UtcDatetime = Annotated[datetime, AfterValidator(ensure_utc)]


class Venue(StrEnum):
    SIM = "SIM"
    BROKER_PAPER = "BROKER_PAPER"
    ADVISORY = "ADVISORY"


class Mode(StrEnum):
    MANUAL = "MANUAL"
    ASSISTED = "ASSISTED"
    AUTO = "AUTO"


class Direction(StrEnum):
    LONG = "LONG"
    SHORT = "SHORT"


class Playbook(StrEnum):
    PB1 = "PB1"
    PB2 = "PB2"
    PB3 = "PB3"
    DP1 = "DP1"  # FREE-TIER-PLAN 7
    DP2 = "DP2"


class Product(StrEnum):
    INTRADAY = "INTRADAY"
    DAILY = "DAILY"


class Regime(StrEnum):
    GREEN = "GREEN"
    AMBER = "AMBER"
    RED = "RED"


class Health(StrEnum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    DOWN = "DOWN"
    RECOVERING = "RECOVERING"


class Level(StrEnum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"


class RecStatus(StrEnum):
    blocked = "blocked"
    pending = "pending"
    approved = "approved"
    working = "working"
    open = "open"
    closed = "closed"
    dismissed = "dismissed"
    vetoed = "vetoed"
    expired = "expired"
    unfilled = "unfilled"
    cancelled = "cancelled"


class Pillar(StrEnum):
    news = "news"
    earnings = "earnings"
    sec = "sec"
    macro = "macro"


class LatencyClass(StrEnum):
    instant = "instant"
    human = "human"


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Bar(_Frozen):
    symbol: str
    t_open: UtcDatetime
    o: float
    h: float
    l: float  # noqa: E741 - the spec's field name
    c: float
    v: int
    trades: int | None
    vwap_bar: float | None
    source: str
    exch_ts: UtcDatetime | None
    first_seen: UtcDatetime


class Quote(_Frozen):
    symbol: str
    ts: UtcDatetime
    bid: float
    ask: float
    bid_size: int
    ask_size: int
    source: str


class TradingStatus(_Frozen):
    symbol: str
    ts: UtcDatetime
    halted: bool
    luld_lower: float | None
    luld_upper: float | None
    ssr: bool


class Session(_Frozen):
    date: date
    t_open: UtcDatetime
    t_close: UtcDatetime
    early_close: bool


class FeatureRow(_Frozen):
    symbol: str
    t: UtcDatetime
    values: dict[str, float | None]
    registry_version: str


class GateCheck(_Frozen):
    id: str
    passed: bool
    value: str
    limit: str
    reason: str | None


class GateResult(_Frozen):
    passed: bool
    checks: list[GateCheck]
    shares: int
    r_trade: Decimal
    block_reason: str | None
