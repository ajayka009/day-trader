"""Internal protocols (TECH-DESIGN 11). They live in core so any module may depend on them.

Only the protocols whose types exist so far are declared here; each later task adds the ones it builds
(FeatureService in T-3.1, ModelService in T-3.4 and T-4.6, PlaybookRule in T-4.2, RiskGate in T-4.3,
FillModel and VenueAdapter in T-4.4, ApprovalPolicy in T-5.4).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Protocol

import polars as pl

from tc.core.types import Session


class Clock(Protocol):
    def now(self) -> datetime: ...  # UTC. LiveClock, ReplayClock, FrozenClock


class Calendar(Protocol):
    def session(self, d: date) -> Session | None: ...
    def next_session(self, d: date) -> Session: ...
    def prior_sessions(self, d: date, n: int) -> list[Session]: ...


class BlobStore(Protocol):
    def read_parquet(self, path: str) -> pl.DataFrame: ...
    def write_parquet(self, path: str, df: pl.DataFrame) -> None: ...
    def exists(self, path: str) -> bool: ...
