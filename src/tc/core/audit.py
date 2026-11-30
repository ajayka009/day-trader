"""Hash-chained audit log (SPEC 18, 21.1; TECH-DESIGN 19; DATA-MODEL audit_event; FR-17.8).

Rules, from DATA-MODEL.md beside the `audit_event` table:
- the chain is per tenant, and the first row's `prev_hash` is 64 zeros;
- hash = hex(SHA-256(prev_hash || canonical_json(row))), where row is every column except `id` and `hash`;
- `ts` is RFC 3339 UTC with microseconds; decimals are strings; canonical JSON has sorted keys, UTF-8, and
  no insignificant whitespace.

The database writer, which serializes appends per tenant, is in tc.core.audit_store.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass, fields
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from tc.core.time import ensure_utc

GENESIS = "0" * 64


@dataclass(frozen=True)
class AuditRow:
    tenant_id: str
    ts: datetime
    actor: str
    action: str
    object_type: str
    object_id: str
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    reason: str | None


def format_ts(dt: datetime) -> str:
    return ensure_utc(dt).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def json_default(o: Any) -> Any:
    if isinstance(o, Decimal):
        return str(o)
    if isinstance(o, datetime):
        return format_ts(o)
    if isinstance(o, date):
        return o.isoformat()
    if isinstance(o, UUID):
        return str(o)
    raise TypeError(f"not serializable in an audit row: {type(o).__name__}")


def canonical_json(row: AuditRow, prev_hash: str) -> str:
    doc: dict[str, Any] = {f.name: getattr(row, f.name) for f in fields(row)}
    doc["ts"] = format_ts(row.ts)
    doc["prev_hash"] = prev_hash
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=json_default)


def chain_hash(prev_hash: str, row: AuditRow) -> str:
    return hashlib.sha256((prev_hash + canonical_json(row, prev_hash)).encode("utf-8")).hexdigest()


def verify_chain(rows: Sequence[tuple[AuditRow, str, str]]) -> int | None:
    """Index of the first row that breaks the chain, or None when the chain is intact.

    `rows` are one tenant's (row, prev_hash, hash) in append order."""
    expected_prev = GENESIS
    for i, (row, prev_hash, stored) in enumerate(rows):
        if prev_hash != expected_prev or chain_hash(prev_hash, row) != stored:
            return i
        expected_prev = stored
    return None
