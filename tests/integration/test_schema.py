"""Schema built from DATA-MODEL.md: tenant and account keys, append-only triggers, audit chain
(TASKS T-1.2; DATA-MODEL 1 and 11 rule 6; FR-16.9, FR-17.8)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from ddl_from_spec import parse, tenancy
from tc.core.audit import AuditRow
from tc.core.audit_store import append, verify_tenant

SPEC = (Path(__file__).resolve().parents[2] / "docs" / "spec" / "DATA-MODEL.md").read_text()
T0 = datetime(2026, 11, 30, 15, 0, tzinfo=UTC)


def columns(db: Engine) -> dict[str, set[str]]:
    with db.connect() as c:
        rows = c.execute(
            text(
                "select table_name, column_name from information_schema.columns where table_schema = 'public'"
            )
        ).all()
    out: dict[str, set[str]] = {}
    for t, col in rows:
        out.setdefault(t, set()).add(col)
    return out


def new_tenant(db: Engine) -> str:
    tid = str(uuid.uuid4())
    with db.begin() as c:
        c.execute(text("insert into tenant (id, name) values (:i, :n)"), {"i": tid, "n": f"t-{tid[:8]}"})
    return tid


@pytest.mark.fr("FR-16.9", partial=True)
def test_tenant_and_account_keys_follow_the_markers(db: Engine) -> None:
    cols = columns(db)
    marks = tenancy(SPEC)
    assert set(marks) <= set(cols), sorted(set(marks) - set(cols))
    for table, (has_t, has_a) in marks.items():
        assert ("tenant_id" in cols[table]) == has_t, table
        assert ("account_id" in cols[table]) == has_a or table in (
            "equity_snapshot",
            "session_state",
            "breaker_state",
        ), table
    shared = [t for t, (has_t, has_a) in marks.items() if not has_t and not has_a]
    assert {"bar_1m", "event_record", "symbol"} <= set(shared)


def test_every_spec_table_exists(db: Engine) -> None:
    tables, _, _ = parse(SPEC)
    assert {t.name for t in tables} <= set(columns(db))


def test_append_only_tables_have_the_trigger(db: Engine) -> None:
    _, _, append_only = parse(SPEC)
    assert len(append_only) == 8
    with db.connect() as c:
        have = {
            r[0]
            for r in c.execute(
                text(
                    "select c.relname from pg_trigger t join pg_class c on c.oid = t.tgrelid"
                    " where t.tgname like '%_append_only'"
                )
            ).all()
        }
    assert set(append_only) == have


def test_append_only_rejects_update_and_delete(db: Engine) -> None:
    tid = new_tenant(db)
    with db.begin() as c:
        c.execute(
            text("insert into event_outbox (tenant_id, ts, type, data) values (:t, :ts, 'x', '{}')"),
            {"t": tid, "ts": T0},
        )
    for stmt in (
        "update event_outbox set type = 'y' where tenant_id = :t",
        "delete from event_outbox where tenant_id = :t",
    ):
        with pytest.raises(DBAPIError, match="append-only"), db.begin() as c:
            c.execute(text(stmt), {"t": tid})


def test_intraday_signal_needs_its_intraday_fields(db: Engine) -> None:
    with db.connect() as c:
        defn = c.execute(
            text(
                "select pg_get_constraintdef(oid) from pg_constraint where conname = 'signal_intraday_fields'"
            )
        ).scalar_one()
    assert "INTRADAY" in defn and "score_breakdown IS NOT NULL" in defn


def audit_row(tid: str, n: int) -> AuditRow:
    return AuditRow(
        tenant_id=tid,
        ts=T0 + timedelta(seconds=n),
        actor="owner",
        action="config.save",
        object_type="config_version",
        object_id=f"v{n}",
        before={"n": n - 1},
        after={"n": n},
        reason=None,
    )


@pytest.mark.fr("FR-17.8")
def test_audit_chain_in_the_database_detects_an_altered_row(db: Engine) -> None:
    a, b = new_tenant(db), new_tenant(db)
    for n in range(3):
        with db.begin() as c:
            append(c, audit_row(a, n))
            append(c, audit_row(b, n))
    with db.connect() as c:
        assert verify_tenant(c, a) is None and verify_tenant(c, b) is None
        first = c.execute(
            text("select prev_hash from audit_event where tenant_id = :t order by id limit 1"), {"t": a}
        ).scalar_one()
    assert first == "0" * 64  # each tenant's chain starts from the genesis value
    with pytest.raises(DBAPIError, match="append-only"), db.begin() as c:
        c.execute(text("update audit_event set reason = 'x' where tenant_id = :t"), {"t": a})
    with db.begin() as c:  # a superuser bypassing the trigger is still caught by the chain
        c.execute(text("alter table audit_event disable trigger audit_event_append_only"))
        c.execute(
            text("update audit_event set reason = 'edited' where tenant_id = :t and object_id = 'v1'"),
            {"t": a},
        )
        c.execute(text("alter table audit_event enable trigger audit_event_append_only"))
    with db.connect() as c:
        assert verify_tenant(c, a) == 1
        assert verify_tenant(c, b) is None
