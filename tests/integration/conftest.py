"""Integration fixtures: a fresh, migrated PostgreSQL database per test session (TEST-PLAN 2).

The server comes from TC_DATABASE_URL (`make db-up` starts a local one; CI uses a service container).
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import URL, Engine, create_engine, make_url

from tc.core.db import migrate


@pytest.fixture(scope="session")
def db_url() -> Iterator[URL]:
    base = os.environ.get("TC_DATABASE_URL")
    if not base:
        pytest.skip("TC_DATABASE_URL is not set: run `make db-up` first")
    name = f"tc_test_{uuid.uuid4().hex[:10]}"
    admin = create_engine(make_url(base), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.exec_driver_sql(f'create database "{name}"')
    url = make_url(base).set(database=name)
    try:
        migrate(url)
        yield url
    finally:
        with admin.connect() as c:
            c.exec_driver_sql(f'drop database if exists "{name}" with (force)')
        admin.dispose()


@pytest.fixture(scope="session")
def db(db_url: URL) -> Iterator[Engine]:
    eng = create_engine(db_url)
    yield eng
    eng.dispose()
