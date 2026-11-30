"""Audit log persistence (DATA-MODEL audit_event and rule 6; FR-17.8).

Appends are serialized per tenant by a transaction-level advisory lock, so two writers can never chain
from the same previous row. Call `append` inside the transaction that makes the change being audited."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import Connection, text

from tc.core.audit import GENESIS, AuditRow, chain_hash, json_default, verify_chain


def _json(value: dict[str, Any] | None) -> str | None:
    return None if value is None else json.dumps(value, default=json_default)


def append(conn: Connection, row: AuditRow) -> str:
    conn.execute(
        text("select pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"audit:{row.tenant_id}"}
    )
    prev = conn.execute(
        text("select hash from audit_event where tenant_id = :t order by id desc limit 1"),
        {"t": row.tenant_id},
    ).scalar_one_or_none()
    prev_hash = prev or GENESIS
    h = chain_hash(prev_hash, row)
    conn.execute(
        text(
            "insert into audit_event (tenant_id, ts, actor, action, object_type, object_id, before, after,"
            " reason, prev_hash, hash) values (:tenant_id, :ts, :actor, :action, :object_type, :object_id,"
            " cast(:before as jsonb), cast(:after as jsonb), :reason, :prev_hash, :hash)"
        ),
        {
            "tenant_id": row.tenant_id,
            "ts": row.ts,
            "actor": row.actor,
            "action": row.action,
            "object_type": row.object_type,
            "object_id": row.object_id,
            "before": _json(row.before),
            "after": _json(row.after),
            "reason": row.reason,
            "prev_hash": prev_hash,
            "hash": h,
        },
    )
    return h


def load_chain(conn: Connection, tenant_id: str) -> list[tuple[AuditRow, str, str]]:
    rows = conn.execute(
        text(
            "select tenant_id::text, ts, actor, action, object_type, object_id, before, after, reason,"
            " prev_hash, hash from audit_event where tenant_id = :t order by id"
        ),
        {"t": tenant_id},
    ).all()
    return [
        (
            AuditRow(
                tenant_id=r[0],
                ts=r[1],
                actor=r[2],
                action=r[3],
                object_type=r[4],
                object_id=r[5],
                before=r[6],
                after=r[7],
                reason=r[8],
            ),
            r[9],
            r[10],
        )
        for r in rows
    ]


def verify_tenant(conn: Connection, tenant_id: str) -> int | None:
    """Position of the first broken row in the tenant's chain, or None when intact."""
    return verify_chain(load_chain(conn, tenant_id))
