# TECH-DESIGN v3 — How the System Is Built

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set. `SPEC.md` says **what** the system must do; this file says **how it is structured** so that any competent coding agent builds the same thing.
- Everything here is binding unless tagged `[needs-check]`. A change to this file is a design change and needs a decision record (`AGENTS.md` §6).
- Section references without a file name point into this file.

## 1. Design goals

1. **One writer.** Exactly one process, the engine, changes trading state. Everything else reads, or sends it commands.
2. **One code path.** Backtest, replay, and live use the same feature, rule, model, risk, and fill code (`SPEC.md` §4.4). Only the clock and the data source differ.
3. **Deterministic core.** Core logic is pure: no wall clock, no network, no randomness without a passed seed.
4. **Runs on a laptop.** The whole system starts locally in SAMPLE mode with no vendor account (§5.5).
5. **Replaceable edges.** Every vendor is behind an interface (§10).

## 2. Stack

| Layer | Choice | Notes |
|---|---|---|
| Backend language | Python 3.12 | One language for engine, API, research |
| Packaging | `uv` with a committed lockfile | Exact versions are pinned at project start and listed in `docs/STACK-VERSIONS.md`; none are fixed in this spec |
| Data frames | Polars | NumPy and SciPy for numerics |
| Statistics and models | statsmodels, scikit-learn, LightGBM (challenger only) | `SPEC.md` §9 |
| Schemas and config | Pydantic v2 | Also generates JSON Schema for the API and config |
| API | FastAPI on Uvicorn | REST and WebSocket (`API.md`) |
| Database | PostgreSQL 16 or later | SQLAlchemy 2 Core, `psycopg` 3, Alembic migrations |
| History store | Parquet through a `BlobStore` interface | Google Cloud Storage in production, a local folder in development |
| HTTP and streams | `httpx`, `websockets` | Retries with `tenacity` |
| Calendar | `exchange_calendars` | Cross-checked against the exchange's published calendar `[needs-check: early-close coverage]` |
| Logging and telemetry | `structlog`, OpenTelemetry | §16 |
| Quality | `ruff` (lint and format), `mypy --strict` on `core`, `risk`, `strategy`, `execution`, `engine`; `pytest`, `hypothesis` | `TEST-PLAN.md` |
| Frontend | TypeScript (strict), React, Vite | TanStack Query and Table, Lightweight Charts, CSS Modules with CSS custom properties |
| Frontend tests | Vitest, Testing Library, Playwright with axe | |
| Infrastructure | Terraform; Google Cloud ⟨Q-41 ✓⟩ | §17 |
| CI | GitHub Actions ⟨Q-46 ✓⟩ | |

## 3. Repository layout

```text
/
├── AGENTS.md                  operating rules for coding agents (copy of the spec's)
├── Makefile                   every command an agent needs (AGENTS.md §4)
├── pyproject.toml  uv.lock
├── docs/
│   ├── spec/                  this spec set, copied verbatim
│   ├── decisions/             one file per design decision or ambiguity
│   └── STACK-VERSIONS.md
├── config/
│   ├── defaults.yaml          every tunable value in SPEC, with its Q tag
│   └── schema/                generated JSON Schema
├── db/migrations/             Alembic
├── src/tc/
│   ├── core/                  types, time, calendar, config, ids, errors, blob store
│   ├── data/                  provider interfaces and adapters, ingest, quality, universe
│   ├── events/                pillars, extraction, families, quality score
│   ├── features/              registry and definitions
│   ├── models/                M1–M5, registry, monitoring
│   ├── strategy/              playbooks, signal episodes
│   ├── risk/                  sizing, limits, breakers, ledger
│   ├── execution/             fill model, venues, advisory workflow
│   ├── engine/                clock, loop, session orchestrator, health, recommendations, autonomy
│   ├── research/              experiment log, backtest runner, gates, reports
│   ├── api/                   FastAPI app, auth, stream
│   └── jobs/                  nightly and scheduled jobs
├── web/                       React application (§18)
├── infra/                     Terraform
├── fixtures/                  synthetic generators and golden sessions
├── tools/                     traceability check, spec lints
└── tests/                     mirrors src/tc, plus golden/, integration/, e2e/
```

The Python distribution is named `tc`. The product has no brand name yet; nothing user-visible may depend on `tc`.

## 4. Modules and dependency rules

Imports may only point **down** this list. `import-linter` enforces it in CI.

```text
api, jobs
engine
research            (may import everything below; nothing imports research)
execution
risk
strategy
models
features, events
data
core
```

| Module | Owns | Must not |
|---|---|---|
| `core` | Domain types (§9), `Clock`, `Calendar`, config loading, id generation, `BlobStore`, error types | Import any other `tc` module |
| `data` | Provider interfaces and adapters, live and historical ingest, canonical bar and quote stores, corporate actions, data-quality monitor, universe service | Contain strategy logic |
| `events` | Pillar ingest, the event envelope, extraction tiers, families, catalyst-break detection, quality score | Call a model to predict prices |
| `features` | The registry and every shared definition (`ALGORITHMS.md` §2) | Read anything after `t` |
| `models` | M1–M5 fitting and serving, model registry, cards, monitoring | Place or size trades |
| `strategy` | Playbooks, signal episodes, stop and target construction | Know about venues or ledgers |
| `risk` | The risk gate, sizing, breakers, locks, per-venue ledgers | Change a stop to fit a size |
| `execution` | Fill model, venue adapters, advisory tickets and instructions, reconciliation | Hold live-trading credentials |
| `engine` | The event loop, session orchestrator, health state, recommendation lifecycle, autonomy policy, command handling | Contain numerical logic that belongs below |
| `research` | Hypothesis registry, experiment log, backtest runner, gate runner, reports | Have its own copy of any rule, model, or fill logic |
| `api` | HTTP and WebSocket surface, authentication, read models | Write trading state directly |
| `jobs` | Nightly reconcile, parity replay, monitoring, backups check, re-validation | Run during the session hot path |

## 5. Runtime processes

| Process | Count | Does | Writes trading state |
|---|---|---|---|
| `engine` | Exactly one active | Market-data ingest, features, models serving, signals, risk gate, recommendations, autonomy, venue adapters, breakers | **Yes — the only one** |
| `api` | One or more | REST and WebSocket; turns user actions into commands | No |
| `collector` | One | Filings, news, earnings, and macro ingest | No (event tables only) |
| `extractor` | One or more | Tier A/B/C extraction of new event records | No (extraction tables only) |
| `jobs` | On schedule | Nightly and periodic work | No |
| `web` | Static | The UI bundle | No |

### 5.1 Single-writer guarantee

On start the engine takes the PostgreSQL advisory lock `tc_engine_leader`. If it cannot, it stays passive and retries every 5 seconds. A standby therefore takes over only when the active engine's connection drops. The engine refuses to act on a command or a bar unless it holds the lock.

### 5.2 The hot path

Per minute, in the engine:

```text
minute boundary
  └─ wait for the bar barrier: ≥ 99% of universe bars received, or bar_grace_ms elapsed (default 1500)
       1. update bar and quote buffers; write bars through to the store (async)
       2. health check (SPEC 11.2); stale symbols are skipped this minute
       3. features for symbols with an open episode, an open position, or an attached eligible catalyst;
          cheap pre-filters first, full feature rows only for candidates
       4. regime evaluation (SPEC 11.1 and 9.7)
       5. manage open positions: stops, targets, trails, time stops, catalyst-break, regime exits
       6. playbook rules → signal episodes → new signals
       7. model scoring (M2 or base rates), quality score already attached
       8. risk gate → recommendation created (pending or blocked)
       9. autonomy policy: AUTO approves now; ASSISTED starts its timer; MANUAL waits
      10. breakers evaluated on marked results
      11. write state and outbox events in one transaction
```

Latency in `SPEC.md` §20.1 is measured from the **barrier**, not from the wall-clock minute. Vendor delivery delay before the barrier is measured separately as feed latency. A bar arriving after the barrier but within 10 seconds is processed as a late bar for that symbol alone; later than that, the symbol is stale for the minute.

Position management (step 5) runs before new signals so that freed capacity is visible to the gate in the same minute.

### 5.3 Commands: how anything asks the engine to act

```text
UI ──POST /v1/commands──► api ──INSERT command + NOTIFY tc_command──► engine
engine: validate → act → INSERT command_result + outbox events (same transaction) ─► NOTIFY tc_outbox
api ──WebSocket──► UI
```

- Every command carries a client-generated `idempotency_key`. A repeated key returns the first result and does nothing else.
- Commands are processed in arrival order between hot-path steps, never inside one.
- Command types and payloads are in `API.md` §4.

### 5.4 Events: how anything learns what happened

Every state change writes a row to `event_outbox` with a gap-free increasing `seq`, in the same transaction as the change. The API tails the outbox and fans out to WebSocket clients. A client reconnects with its last `seq` and receives everything after it, or a `resync.required` if the gap is too old (`API.md` §5).

### 5.5 SAMPLE mode

The whole stack runs locally with no vendor account and no network. The feed status is always `SAMPLE`. Sample and replay data run only against accounts whose `kind` is `sample` or `replay`, so they can never write to a live or real-money ledger. A sample ADVISORY account exists so that the advisory workflow can be built, tested, and demonstrated.

- **Until M5:** `make dev` starts the **contract server** (`tc.api.sample`). It serves the `API.md` contract from a scripted sample session in `fixtures/sample_session/`, plays a scripted stream, and answers commands with scripted results. The M1 prototype is built on it, so the UI is written against the real contract from the first day.
- **From M5:** `TC_MODE=sample` starts the real engine with `SampleMarketDataProvider` and sample event providers, which replay a deterministic synthetic session at real or accelerated speed. `make dev` switches to this. The UI cannot tell the two apart.

## 6. Session and venue state

Each venue has one state per session:

```text
CLOSED → PREMARKET → AWAITING_CONFIRM → READY → OPEN_NO_ENTRY → OPEN → EXITS_ONLY → FLATTENING → POST_CLOSE → CLOSED
                         │                                  ▲   │
                         └── (policy auto) ─────────────────┘   └─► LOCKED (breaker or kill) ─► next session
```

| State | Entries | Exits managed |
|---|---|---|
| `PREMARKET`, `AWAITING_CONFIRM`, `READY` | No | — |
| `OPEN_NO_ENTRY` (before `T_open + 5m`, blackouts, health not HEALTHY, paused) | No | Yes |
| `OPEN` | Yes | Yes |
| `EXITS_ONLY` (from `T_close − 30m`) | No | Yes |
| `FLATTENING` (from `T_close − 15m`) | No | Forced |
| `LOCKED` | No | Yes, then none |

`AWAITING_CONFIRM` is skipped only when the venue's confirmation policy is `auto` and the checklist passes (`SPEC.md` §14.6, §16).

## 7. Other state machines

- **Recommendation:** `UI-SPEC.md` §7 is the single definition. `engine/recommendations.py` holds the transition table; an illegal transition raises and is logged as a defect.
- **Health:** `SPEC.md` §11.2. Implemented as a reducer over health signals with per-signal debounce timers.
- **Order:** `new → sent → working → filled | partially_filled → filled | cancelled | rejected | expired`.
- **Exit instruction (ADVISORY):** `issued → delivered → acknowledged → filled | superseded | expired`.
- **Lock:** `clear → tripped → (unlock condition met) → clear`; the kill switch is a lock whose unlock condition is an owner command with a reason.
- **Signal episode:** `inactive → active (rule true) → ended (rule false or window end)`; exactly one recommendation per `active` period.

## 8. Persistence and recovery

- PostgreSQL is the system of record for operational state (`DATA-MODEL.md`). Parquet is the store for history and research.
- The engine keeps hot data in memory: today's bars and quotes, feature buffers, open episodes, positions, locks. All of it can be rebuilt from the database plus today's stored bars.
- **Recovery sequence** (`SPEC.md` §20.3), state `RECOVERING`:
  1. Take the leader lock.
  2. Load session state, positions, working orders, locks, open recommendations.
  3. Reload today's bars from the store; request any gap from the provider.
  4. BROKER_PAPER: reconcile with the broker. SIM: replay missed bars through the fill model to settle stops and targets.
  5. Expire recommendations whose validity passed.
  6. Recompute breakers.
  7. Health must be HEALTHY for 60 consecutive seconds, then normal operation.
- No entry is created in `RECOVERING`. An incident row is written for every restart inside market hours.

## 9. Core types

All in `tc.core.types`, as frozen Pydantic models or `StrEnum`s. Names are binding; `DATA-MODEL.md` and `API.md` use the same ones.

```python
class Venue(StrEnum):      SIM = "SIM"; BROKER_PAPER = "BROKER_PAPER"; ADVISORY = "ADVISORY"
class Mode(StrEnum):       MANUAL = "MANUAL"; ASSISTED = "ASSISTED"; AUTO = "AUTO"
class Direction(StrEnum):  LONG = "LONG"; SHORT = "SHORT"
class Playbook(StrEnum):   PB1 = "PB1"; PB2 = "PB2"; PB3 = "PB3"
class Regime(StrEnum):     GREEN = "GREEN"; AMBER = "AMBER"; RED = "RED"
class Health(StrEnum):     HEALTHY = "HEALTHY"; DEGRADED = "DEGRADED"; DOWN = "DOWN"; RECOVERING = "RECOVERING"
class Level(StrEnum):      L0 = "L0"; L1 = "L1"; L2 = "L2"
class RecStatus(StrEnum):  blocked, pending, approved, working, open, closed, dismissed, vetoed, expired, unfilled, cancelled
class Pillar(StrEnum):     news, earnings, sec, macro
class LatencyClass(StrEnum): instant, human

class Bar:        symbol: str; t_open: datetime; o: float; h: float; l: float; c: float; v: int
                  trades: int | None; vwap_bar: float | None; source: str; exch_ts: datetime | None; first_seen: datetime
class Quote:      symbol: str; ts: datetime; bid: float; ask: float; bid_size: int; ask_size: int; source: str
class TradingStatus: symbol: str; ts: datetime; halted: bool; luld_lower: float | None; luld_upper: float | None; ssr: bool
class Session:    date: date; t_open: datetime; t_close: datetime; early_close: bool
class EventRecord: ...          # SPEC 7.1 envelope plus a typed payload
class FeatureRow: symbol: str; t: datetime; values: dict[str, float | None]; registry_version: str
class Signal:     ...           # SPEC 18
class GateCheck:  id: str; passed: bool; value: str; limit: str; reason: str | None
class GateResult: passed: bool; checks: list[GateCheck]; shares: int; r_trade: Decimal; block_reason: str | None
class Recommendation: ...       # SPEC 18
```

## 10. Provider interfaces

All in `tc.data.providers.base` (and `tc.events.providers.base` for event sources). Each is a `typing.Protocol`. Every adapter also implements `async def health() -> ProviderHealth`.

```python
class MarketDataProvider(Protocol):
    name: str
    def stream_bars(self, symbols: Sequence[str]) -> AsyncIterator[Bar]: ...
    def stream_quotes(self, symbols: Sequence[str]) -> AsyncIterator[Quote]: ...
    def stream_status(self, symbols: Sequence[str]) -> AsyncIterator[TradingStatus]: ...
    async def get_bars(self, symbol: str, start: datetime, end: datetime, timeframe: str = "1m",
                       feed: str = "consolidated") -> list[Bar]: ...   # raw, unadjusted; feed is "consolidated" or "single_exchange"
    async def get_quotes(self, symbol: str, start: datetime, end: datetime) -> list[Quote]: ...
    async def get_corporate_actions(self, symbols: Sequence[str], start: date, end: date) -> list[CorporateAction]: ...

class IndexDataProvider(Protocol):
    def stream_index(self, symbol: str) -> AsyncIterator[IndexTick]: ...
    async def get_index_daily(self, symbol: str, start: date, end: date) -> list[IndexDaily]: ...

class ConstituentsProvider(Protocol):
    async def current(self) -> list[Constituent]: ...
    async def changes(self, start: date, end: date) -> list[MembershipEvent]: ...

class FilingsProvider(Protocol):
    async def poll_new(self, since: datetime, forms: Sequence[str]) -> list[FilingRef]: ...
    async def fetch(self, accession: str) -> FilingDocument: ...
    async def backfill(self, cik: str, start: date, end: date) -> list[FilingRef]: ...

class NewsProvider(Protocol):
    def stream(self, symbols: Sequence[str]) -> AsyncIterator[NewsItem]: ...
    async def backfill(self, symbols: Sequence[str], start: datetime, end: datetime) -> list[NewsItem]: ...

class EarningsProvider(Protocol):
    async def calendar(self, start: date, end: date) -> list[EarningsCalendarRow]: ...
    async def results(self, symbols: Sequence[str], start: date, end: date) -> list[EarningsResultRow]: ...
    async def guidance(self, symbols: Sequence[str], start: date, end: date) -> list[GuidanceRow]: ...

class MacroCalendarProvider(Protocol):
    async def schedule(self, start: date, end: date) -> list[MacroEvent]: ...
    async def actuals(self, start: date, end: date) -> list[MacroActual]: ...

class PaperBrokerProvider(Protocol):
    async def submit_bracket(self, order: BracketOrder) -> BrokerOrderRef: ...
    async def cancel(self, ref: BrokerOrderRef) -> None: ...
    async def positions(self) -> list[BrokerPosition]: ...
    async def orders(self, since: datetime) -> list[BrokerOrder]: ...
    async def fills(self, since: datetime) -> list[BrokerFill]: ...
    async def account(self) -> BrokerAccount: ...

class ReadOnlyBrokerProvider(Protocol):          # the owner's real broker; never has order methods
    async def fills(self, since: datetime) -> list[BrokerFill]: ...
    async def positions(self) -> list[BrokerPosition]: ...

class LLMProvider(Protocol):
    async def extract(self, document: str, schema: dict, prompt_version: str) -> ExtractionOutput: ...
    async def extract_batch(self, items: Sequence[ExtractionRequest]) -> BatchRef: ...

class NotificationProvider(Protocol):
    channel: str                                   # push | sms | voice | chat | email
    async def send(self, alert: Alert, recipient: Recipient) -> DeliveryReceipt: ...

class IdentityProvider(Protocol):
    async def verify(self, token: str) -> Principal: ...
```

Rules for every adapter:

- Read the vendor's current documentation before writing it, and record what was verified (`AGENTS.md` §5).
- Map vendor errors to `ProviderError` subclasses: `RateLimited`, `Unavailable`, `AuthFailed`, `BadResponse`.
- Never return adjusted prices from `get_bars`; adjustment is applied on read by `tc.data` (`SPEC.md` §6.1).
- Record the vendor's timestamp and the local receive time on every item.
- Ship with a recorded-response test double under `tests/data/recorded/`.

`ReadOnlyBrokerProvider` deliberately has no order method. A class that adds one fails review.

## 11. Internal interfaces

```python
class Clock(Protocol):
    def now(self) -> datetime: ...                 # UTC. LiveClock, ReplayClock, FrozenClock

class Calendar(Protocol):
    def session(self, d: date) -> Session | None: ...
    def next_session(self, d: date) -> Session: ...
    def prior_sessions(self, d: date, n: int) -> list[Session]: ...

class BlobStore(Protocol):
    def read_parquet(self, path: str) -> pl.DataFrame: ...
    def write_parquet(self, path: str, df: pl.DataFrame) -> None: ...
    def exists(self, path: str) -> bool: ...

class FeatureService(Protocol):
    def row(self, symbol: str, t: datetime) -> FeatureRow: ...
    def value(self, feature_id: str, symbol: str, t: datetime) -> float | None: ...

class ModelService(Protocol):
    def sigma_d(self, symbol: str, session: date) -> float | None: ...
    def sigma_h(self, symbol: str, t: datetime, horizon_min: int) -> float | None: ...
    def cost_ps(self, symbol: str, t: datetime, shares: int) -> float | None: ...
    def regime(self, t: datetime) -> RegimeState: ...
    def score(self, candidate: Candidate) -> ModelOutput: ...       # level, p_win, ev_r, n, intervals

class PlaybookRule(Protocol):
    playbook: Playbook
    def evaluate(self, symbol: str, t: datetime, ctx: RuleContext) -> RuleResult: ...   # conditions with values

class RiskGate(Protocol):
    def evaluate(self, signal: Signal, ctx: GateContext) -> GateResult: ...           # GateContext: §22

class FillModel(Protocol):
    def step(self, working: Sequence[WorkingOrder], bar: Bar, cost_ps: float) -> list[Fill]: ...

class VenueAdapter(Protocol):
    venue: Venue
    async def submit_entry(self, rec: Recommendation) -> None: ...
    async def submit_exit(self, position: Position, reason: str, urgent: bool) -> None: ...
    async def cancel(self, order_id: UUID) -> None: ...
    async def reconcile(self) -> ReconcileReport: ...

class ApprovalPolicy(Protocol):
    def resolve(self, rec: Recommendation, ctx: PolicyContext) -> ResolvedMode: ...     # mode plus escalators applied
```

All protocols in this section live in `tc.core.interfaces`, so every module may depend on them without importing upward.

`RuleContext` gives a rule access to `FeatureService`, `ModelService`, attached catalysts, and the session; it gives no access to the ledger, the venue, or the clock other than `t`.

## 12. Configuration

- `config/defaults.yaml` holds every tunable value in `SPEC.md`, each with a comment naming its section and, where provisional, its question id. It is loaded into a Pydantic model, `tc.core.config.Settings`. Its full content is supplied in this spec set at `config/defaults.yaml`; the build copies it unchanged.
- **Three layers:**
  1. *Strategy bundle* — rule parameters, model artifacts, score weights, extraction versions, feature registry. Immutable, hashed (`SPEC.md` §19).
  2. *Runtime config* — risk overlay, autonomy, venue settings, universe overlay, alerts, attended windows. Versioned rows in `config_version`. Changed only through the `config.save` command.
  3. *Deployment config* — environment variables for hosts, bucket names, and secret names. Never secrets themselves.
- No tunable number may appear as a literal in code outside `config/defaults.yaml` and tests. `tools/check_literals.py` enforces it: it parses each Python file under `src/` and flags any numeric constant equal in value to a number in the `account`, `risk`, `breakers`, `levels`, `regime`, or `daily_picks` sections of `config/defaults.yaml`, except the integers −1 to 10. A line ending in `# literal-ok: <reason>` is exempt and is listed in the report. The same tool flags `datetime.now(` and `datetime.utcnow(` outside `src/tc/core/clock.py`.
- **Bundle hash** = SHA-256 of a canonical JSON document (keys sorted, UTF-8, no insignificant whitespace, numbers exactly as written in the file) holding:
  - `strategy_version`: a hand-maintained string in `src/tc/strategy/VERSION`, raised whenever feature, rule, model-serving, risk, or fill logic changes. It is never a commit hash. A CI check fails when a file under `src/tc/{features,strategy,models,risk,execution}` changes and `VERSION` does not.
  - the feature registry version;
  - the **bundle sections** of `config/defaults.yaml`, listed there under `bundle_sections`;
  - the SHA-256 of each promoted model artifact;
  - the extraction prompt, schema, and model ids.
- The other sections of `config/defaults.yaml` are deployment or runtime settings and are not hashed.

## 13. Conventions

- **Time:** all stored and passed datetimes are timezone-aware UTC. Conversion to America/New_York happens only in `tc.core.time` helpers and at the UI edge. No naive datetimes; a lint forbids `datetime.now()` and `datetime.utcnow()` outside `LiveClock`.
- **Money and prices:** ledger amounts, fills, stops, limits, and targets are `Decimal`, quantized to cents for prices sent to a venue or shown to the owner (stops rounded away from the entry, targets and limits toward it). Analytics and features use `float64`.
- **Shares:** `int`.
- **Ids:** UUIDv7, generated in the application. Event record ids are deterministic hashes (`SPEC.md` §7.1).
- **Reason codes:** lower snake case, from one registry in `tc.core.reasons` (`ALGORITHMS.md` §9 lists the gate codes).
- **Errors:** domain errors subclass `TcError`. Core logic raises; only the engine loop, command handlers, and API layer catch.
- **Randomness:** only through an explicitly passed `numpy.random.Generator`.

## 14. Failure handling

- Provider calls: bounded retries with jitter for `Unavailable` and `RateLimited`; none for `AuthFailed` or `BadResponse`. Failures feed health signals.
- Database: every hot-path write is one transaction. On failure the engine goes `DEGRADED`, retries, and never continues with unwritten state.
- A defect in one symbol's processing is caught per symbol, logged with context, and marks that symbol stale for the minute; it never stops the loop.
- An unhandled exception in the loop itself stops entries, raises a P1 alert, and restarts into `RECOVERING`.

## 15. Research and backtests

- `tc.research.runner` drives the same engine with a `ReplayClock` and historical providers that read Parquet. There is no separate backtest engine.
- A run is identified by hypothesis id, bundle hash, config version, and data snapshot hash, and is recorded in `experiment_run` before it starts.
- Outputs go to Parquet under `runs/<run_id>/` and summary rows to `gate_result`.
- CLI: `tc backtest`, `tc gates`, `tc event-study`, `tc replay`, `tc fit <model>`; each is wrapped by a Makefile target.

## 16. Observability

- Metrics, prefixed `tc_`: `tc_bar_barrier_ms`, `tc_hot_path_ms{step}`, `tc_feed_latency_ms{source}`, `tc_feed_stale_symbols{source}`, `tc_outbox_lag`, `tc_command_ms{type}`, `tc_recs_total{status}`, `tc_breaker_tripped{name}`, `tc_health_state`, `tc_reconcile_mismatch_total`, `tc_extraction_abstain_total{family}`, `tc_model_brier_skill{playbook}`.
- Every log line carries: `ts`, `level`, `event`, `session_date`, `venue`, and where relevant `symbol`, `rec_id`, `command_id`, `bundle_hash`.
- One trace per minute of the hot path, with a span per step; one trace per command.
- The engine writes a heartbeat row every 15 seconds and pings the external monitor (`SPEC.md` §20.4).

## 17. Deployment on Google Cloud

`[needs-check: confirm each service's limits and regional availability at M1]`

| Component | Runs on | Notes |
|---|---|---|
| `engine` | Compute Engine managed instance group, size 1, auto-healing, one container | A stateful single writer needs a stable long-lived process. A standby instance in a second zone starts passive and takes the leader lock on failover |
| `api`, `collector`, `extractor` | Cloud Run services | `api` scales horizontally; the other two are single-instance |
| `jobs` | Cloud Run jobs triggered by Cloud Scheduler | |
| `web` | Static bundle behind the load balancer | |
| Database | Cloud SQL for PostgreSQL, regional high availability, point-in-time recovery | |
| History | Cloud Storage buckets: `raw`, `parquet`, `artifacts`, `backups` | |
| Secrets | Secret Manager | Referenced by name only |
| Images | Artifact Registry | |
| Deploy identity | Workload identity federation from GitHub Actions | No long-lived cloud keys |
| Region | A US East region | |

Environments: `dev` (local, SAMPLE), `staging` (live feeds, SIM only), `prod`.

## 18. Frontend structure

```text
web/src/
├── tokens/tokens.css          design tokens (DESIGN-SYSTEM.md)
├── ds/                        design-system components
├── api/                       client generated from the OpenAPI document
├── stream/                    WebSocket client: resume by seq, resync, heartbeat
├── state/                     normalized stores fed by snapshot + stream
├── views/                     cockpit, positions, events, review, research, system, settings
├── shell/                     status bar, alert centre, command palette, kill switch
├── chart/                     Lightweight Charts wrapper with the fixed level styles
└── pwa/                       service worker, push registration
```

- Server state comes from one snapshot request per view plus the stream. The UI never polls.
- The UI computes nothing that the engine owns: sizes, checks, countdown deadlines, and lock states all arrive from the server. Countdowns render from a server deadline and a measured clock offset.
- Every money action sends a command and shows the pending state until `command.result` arrives.

## 19. Security notes for implementers

- `api` validates the identity provider's token on every request and WebSocket connect, and maps it to a `Principal` with `tenant_id`, `user_id`, and role.
- Every query is scoped by `tenant_id`; a repository helper adds it, and a test asserts no query bypasses it.
- Sensitive commands (`config.save` touching risk or autonomy, `kill.clear`) require a recent re-authentication claim.
- The build fails if a live trading host or key pattern appears anywhere (`tools/check_live_hosts.py`). It scans every tracked text file except its own two lists: hosts in `config/forbidden_hosts.txt`, matched as a whole host name (not preceded by a letter, digit, dot, or hyphen, so a paper host that ends with the same words does not match); and regular expressions in `config/secret_patterns.txt` (private-key blocks, cloud and source-host token formats, and quoted key or secret assignments of 20 or more characters). The initial host list is the paper broker's live trading host, taken from its current documentation. `make guard` runs this tool.
- Audit rows are hash-chained: `hash = SHA-256(prev_hash || canonical_json(row))`, per tenant, with the exact rules beside the `audit_event` table in `DATA-MODEL.md`.

## 20. Extension points

- **Automated live orders (later project, ⟨Q-01 ✓⟩):** a fourth `VenueAdapter`. Nothing in v1 implements it, and the build guard in §19 stays until that project's own spec removes it.
- **A few users (M9):** tenant and account ids are already on every row; roles exist in the model; per-account ledgers and gates already separate state.
- **Own bar construction from trades:** a `MarketDataProvider` implementation detail that would lower feed latency. Not in v1.

## 21. Free-tier additions

Added with `FREE-TIER-PLAN.md`; everything above stands unless that file overrides it.

- **Types.** `Playbook` gains `DP1` and `DP2`. New `Product(StrEnum)`: `INTRADAY`, `DAILY`. New `Capability(StrEnum)` with the values of `FREE-TIER-PLAN.md` §4. New `DataQuality`: `tier: str`, `degraded: list[str]`. `Capability`, `CapabilitySet`, and `DataQuality` live in `tc.core.capabilities`, because core types such as `RuleContext` and `GateContext` hold them. `Signal` and `Recommendation` carry `product` and `data_quality`.
- **Providers.** Every provider protocol in §10 gains `def capabilities(self) -> set[Capability]`. `tc.data.capabilities` merges them at start-up into one `CapabilitySet`, stores a snapshot, and exposes `require(cap, fallback=None)`.
- **Requirements declared in code.** A feature, rule, risk check, or gate declares its required capabilities in its registry entry. The registry, not the caller, applies the fallback or disables the item with a reason.
- **Engine step.** The loop of §5.2 runs with a step of one minute for `INTRADAY` and one session for `DAILY`. The same risk gate, ledger, breakers, recommendation lifecycle, and autonomy policy serve both.
- **Watchlist manager.** `tc.engine.watchlist` owns the stream subscriptions on the free tier, with the priority order of `FREE-TIER-PLAN.md` §6.
- **Replay.** A replay runs the engine with `ReplayClock` against a separate simulated account and its own outbox channel; it runs only on an account of kind `replay`.
- **Processes on the free virtual machine.** `collector` and `jobs` run inside the engine process as scheduled tasks; `api` serves the static web bundle. The layout of §5 and §17 returns with upgrade step U6.
- **Research plane.** History downloads, backtests, and model fitting run on the owner's computer through the `tc` command line and write artifacts to the blob store. The serving machine only loads artifacts.

## 22. Field lists for the types named above

Every type used in §9 to §11 and §21, with its fields. All live in `tc.core.types` unless a module is shown. Types that mirror a table take their fields from `DATA-MODEL.md` and are listed by name only.

```python
# ---- provider data
CorporateAction:   symbol, kind, ex_date, factor, cash_amount, new_symbol, source
IndexTick:         symbol, ts, value, source
IndexDaily:        symbol, date, close, source
Constituent:       symbol, name, sector, industry_group, date_added
MembershipEvent:   symbol, action, effective_date, source, asof
FilingRef:         accession, cik, symbol, form, accepted_at, url
FilingDocument:    ref: FilingRef, primary_text, exhibits: list[Exhibit], items_8k: list[str], raw_sha256
Exhibit:           name, text
NewsItem:          source, source_id, publisher, headline, summary, url, published_at, symbols: list[str]
EarningsCalendarRow, EarningsResultRow: the columns of earnings_calendar and of EarningsResultPayload
GuidanceRow:       symbol, fiscal_label, metric, old_low, old_high, new_low, new_high, announced_at, source
MacroEvent:        name, tier, scheduled_at, source, asof
MacroActual:       name, actual_at, actual, consensus, source
ProviderHealth:    ok: bool, last_message_at, detail

# ---- broker
BracketOrder:      client_order_id, symbol, side, qty, entry_limit, stop, target, time_in_force
BrokerOrderRef:    broker_id, client_order_id
BrokerOrder:       ref: BrokerOrderRef, status, filled_qty, avg_fill_price, updated_at
BrokerFill:        broker_id, client_order_id, symbol, side, qty, price, ts
BrokerPosition:    symbol, qty, avg_price
BrokerAccount:     equity, cash, status

# ---- extraction, alerts, identity
ExtractionRequest: record_id, document, schema, prompt_version
ExtractedField:    value, quote
ExtractionOutput:  fields: dict[str, ExtractedField], confidence, declined: bool, raw
BatchRef:          id
Alert:             the fields of API.md section 3.3
Recipient:         user_id, channel, address
DeliveryReceipt:   provider_id, sent_at, ok: bool
Principal:         tenant_id, user_id, role, reauth_at

# ---- capabilities: types in tc.core.capabilities; merging, snapshot, and require() in tc.data.capabilities
CapabilitySet:     capabilities: frozenset[Capability], tier: str, degraded: list[str], providers: dict[str, list[Capability]]
DataQuality:       tier: str            # "free" | "consolidated" | "consolidated_redundant"
                   degraded: list[str]  # codes of FREE-TIER-PLAN.md section 4

# ---- strategy
RegimeState:       state: Regime, revision: int, reasons: list[str], set_by: str, at
AttachedCatalyst:  record_id, family, direction, available_at, score, breakdown: dict[str, float]
Condition:         id, value, threshold, passed: bool
RuleContext:       session: Session, features: FeatureService, models: ModelService,
                   catalysts: list[AttachedCatalyst], regime: RegimeState, capabilities: CapabilitySet, settings
RuleResult:        conditions: list[Condition], rule_true: bool, direction, structural_level: Decimal | None,
                   primary: AttachedCatalyst | None
Candidate:         symbol, product, playbook, direction, t, features: FeatureRow, family, score_breakdown
ModelOutput:       level: Level, p_win, ev_r, n, interval: tuple[float, float], is_base_rate: bool, model_versions

# ---- risk
PositionView:      symbol, product, playbook, direction, qty_open, avg_entry, stop, mark,
                   sector, industry_group, beta_60, planned_risk
LedgerView:        equity, positions: list[PositionView], open_gross_notional, open_planned_risk,
                   realized_today, marked_today, peak_today, entries_today, consecutive_losses,
                   stopped_out_symbols: set[str], symbol_result_today: dict[str, Decimal], locks: list[str]
                   # exposure, planned risk, and entry counts are also available per product
GateContext:       now, account_id, venue, product, session_state, health: Health, feed_state,
                   regime: RegimeState, ledger: LedgerView, model: ModelOutput,
                   status: TradingStatus | None, universe_eligible: bool, spread_bps: float | None,
                   catalyst_ok: bool, catalyst_reason: str | None, family_enabled: bool, playbook_enabled: bool,
                   in_window: bool, window_reason: str | None, attended: bool, confirmed: bool, paused: bool,
                   shorts_enabled: bool, cost_ps, participation_cap: int, capabilities: CapabilitySet, settings

# ---- execution
WorkingOrder:      order_id, position_id, role, side, type, limit_price, stop_price, qty, valid_until, placed_bar
Fill:              order_id, qty, price, ts, reason
ReconcileReport:   matched: bool, differences: list[str]

# ---- autonomy
PolicyContext:     venue, product, playbook, regime, level, planned_risk_pct, session_losses, bundle_trade_count, settings
ResolvedMode:      mode: Mode, escalators: list[str], latency_class: LatencyClass
```

`GateContext` is assembled by the engine before each gate evaluation, so the gate itself stays a pure function of `(signal, ctx)`. Each check in `ALGORITHMS.md` §9 reads only the fields named for it there.
