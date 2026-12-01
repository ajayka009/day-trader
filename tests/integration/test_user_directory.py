"""Sign-in finds users by identity-provider subject in `app_user` (T-1.3; DATA-MODEL 2)."""

from __future__ import annotations

import uuid

from sqlalchemy import Engine, text

from tc.api.auth import Role, SqlUserDirectory, UserRecord


def test_user_directory_reads_app_user(db: Engine) -> None:
    tenant, user = uuid.uuid4(), uuid.uuid4()
    subject = f"sub-{uuid.uuid4().hex}"
    with db.begin() as c:
        c.execute(text("insert into tenant (id, name) values (:t, 'directory test')"), {"t": tenant})
        c.execute(
            text("insert into app_user (id, tenant_id, subject, role) values (:u, :t, :s, 'reviewer')"),
            {"u": user, "t": tenant, "s": subject},
        )
    directory = SqlUserDirectory(db)
    assert directory.by_subject(subject) == UserRecord(tenant_id=tenant, user_id=user, role=Role.REVIEWER)
    assert directory.by_subject("nobody") is None
