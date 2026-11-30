# Stack versions

Pinned at project start (2026-11-30). The lockfile `uv.lock` is the source of truth; this file says what each
dependency is for (`AGENTS.md` §8: no dependency without a line here). Add a line in the same change that
adds a dependency.

## Toolchain

| Tool | Version | For |
|---|---|---|
| Python | 3.12.16 (`.python-version`) | Backend language (`TECH-DESIGN.md` §2) |
| uv | 0.13.10 | Environments and the lockfile |
| GNU Make | 3.81 or later | Every command (`AGENTS.md` §4) |
| PostgreSQL | 16 (local: Homebrew `postgresql@16`; CI: `postgres:16` image) | Operational database |

## Python runtime dependencies

| Package | Locked | For |
|---|---|---|
| pydantic | 2.14.4 | Domain types, settings, API schemas |
| PyYAML | 6.0.4 | Reading `config/defaults.yaml`; the literal lint |
| exchange-calendars | 4.13.4 | Session calendar with early closes (`tc.core.calendar`) |
| Polars | 2.2.0 | Data frames; Parquet in the blob store |
| SQLAlchemy | 2.1.9 | Database access (Core only) |
| psycopg (binary) | 3.3.9 | PostgreSQL driver |
| Alembic | 1.20.1 | Schema migrations |

## Python development dependencies

| Package | Locked | For |
|---|---|---|
| pytest | 9.2.0 | Every Python test layer |
| ruff | 0.17.6 | Lint and format |
| mypy | 2.4.1 | Types; `--strict` on core, risk, strategy, execution, engine |
| import-linter | 2.17 | The module order of `TECH-DESIGN.md` §4 |
| types-PyYAML | 6.0.12.20261122 | Type stubs for PyYAML |

## Continuous integration

| Action | Version | For |
|---|---|---|
| actions/checkout | v4 | Check out the repository |
| astral-sh/setup-uv | v6 | Install uv and Python 3.12 |

`[needs-check]` The two action versions have not been run yet. Confirm them on the first CI run after the
owner creates the GitHub repository.
