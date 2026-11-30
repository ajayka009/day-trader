"""Hash-chained audit log, pure part (DATA-MODEL audit_event; TECH-DESIGN 19; FR-17.8)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from tc.core.audit import GENESIS, AuditRow, canonical_json, chain_hash, verify_chain

T = datetime(2026, 11, 30, 15, 0, 0, 123456, tzinfo=UTC)
TENANT = "0193b6c2-0000-7000-8000-000000000001"


def row(n: int, after: dict[str, object] | None = None) -> AuditRow:
    return AuditRow(
        tenant_id=TENANT,
        ts=T,
        actor="owner",
        action="config.save",
        object_type="config_version",
        object_id=f"cfg-{n}",
        before=None,
        after=after or {"risk_per_trade": Decimal("0.005")},
        reason=None,
    )


def chain(n: int) -> list[tuple[AuditRow, str, str]]:
    out = []
    prev = GENESIS
    for i in range(n):
        r = row(i)
        h = chain_hash(prev, r)
        out.append((r, prev, h))
        prev = h
    return out


def test_genesis_and_hash_format() -> None:
    assert GENESIS == "0" * 64
    ((_, prev, h),) = chain(1)
    assert prev == GENESIS and len(h) == 64 and int(h, 16) >= 0


def test_canonical_json_rules() -> None:
    text = canonical_json(row(0), GENESIS)
    assert text.startswith('{"action":"config.save","actor":"owner","after":{"risk_per_trade":"0.005"}')
    assert f'"prev_hash":"{GENESIS}"' in text and f'"tenant_id":"{TENANT}"' in text
    assert '"ts":"2026-11-30T15:00:00.123456Z"' in text and " " not in text.replace("config.save", "")


def test_intact_chain_verifies() -> None:
    assert verify_chain(chain(5)) is None


@pytest.mark.fr("FR-17.8")
def test_altered_row_is_detected() -> None:
    rows = chain(5)
    r, prev, h = rows[2]
    tampered = AuditRow(**{**r.__dict__, "reason": "edited later"})
    rows[2] = (tampered, prev, h)
    broken = verify_chain(rows)
    assert broken == 2


@pytest.mark.fr("FR-17.8")
def test_removed_or_reordered_row_is_detected() -> None:
    rows = chain(5)
    assert verify_chain(rows[:2] + rows[3:]) == 2
    assert verify_chain([rows[1], rows[0], *rows[2:]]) == 0
