"""Database access helpers and migrations (TECH-DESIGN 2: PostgreSQL, SQLAlchemy 2 Core, psycopg 3, Alembic).

Usage: `python -m tc.core.db migrate` or `python -m tc.core.db reset`, with TC_DATABASE_URL set.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, Engine, create_engine, make_url, text

from tc.core.errors import ConfigError

REPO_ROOT = Path(__file__).resolve().parents[3]


def database_url(url: str | URL | None = None) -> URL:
    raw = url if url is not None else os.environ.get("TC_DATABASE_URL")
    if not raw:
        raise ConfigError("TC_DATABASE_URL is not set (run `make db-up` for a local database)")
    return make_url(raw)


def engine(url: str | URL | None = None) -> Engine:
    return create_engine(database_url(url))


def _alembic_config(url: URL) -> Config:
    cfg = Config()
    cfg.set_main_option("path_separator", "os")
    cfg.set_main_option("script_location", str(REPO_ROOT / "db" / "alembic"))
    cfg.set_main_option("version_locations", str(REPO_ROOT / "db" / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False))
    return cfg


def migrate(url: str | URL | None = None) -> None:
    command.upgrade(_alembic_config(database_url(url)), "head")


def reset(url: str | URL | None = None) -> None:
    """Drop and recreate the public schema, then migrate. Local and test databases only."""
    u = database_url(url)
    if u.host not in ("localhost", "127.0.0.1", "::1"):
        raise ConfigError(f"refusing to reset a non-local database: {u.host}")
    eng = create_engine(u)
    with eng.begin() as conn:
        conn.execute(text("drop schema public cascade"))
        conn.execute(text("create schema public"))
    eng.dispose()
    migrate(u)


def main(argv: list[str]) -> int:
    actions = {"migrate": migrate, "reset": reset}
    if len(argv) != 1 or argv[0] not in actions:
        print("usage: python -m tc.core.db migrate|reset")
        return 2
    actions[argv[0]]()
    print(f"database {argv[0]}: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
