# TEST-PLAN v3 — How "Done" Is Proven

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set.
- A task is done when its tests pass in CI, not when its code exists. This file defines the tests, the fixtures they share, and the check that ties every requirement to a test.

## 1. Principles

1. **Test first.** For each task, write the tests from the requirement's acceptance line and the relevant golden vectors before the implementation.
2. **Deterministic.** No test reads the wall clock, the network, or an unseeded random source. Time comes from `FrozenClock` or `ReplayClock`.
3. **One engine.** Scenario tests drive the real engine with replayed data. They do not call internal functions in an order the engine would not.
4. **Numbers are exact.** Golden vectors compare with `Decimal` equality for prices and money, and a tolerance of 1e-9 for floats.
5. **A failing test is information.** Never weaken, skip, or delete a test to make a task pass. If a test contradicts the spec, follow `AGENTS.md` §6.

## 2. Layers

| Layer | Tool | Location | Runs |
|---|---|---|---|
| Unit | pytest | `tests/<module>/` | Every push |
| Golden vectors | pytest | `tests/golden/test_gv_*.py` | Every push |
| Property-based | hypothesis | `tests/property/` | Every push (200 examples), nightly (5,000) |
| Scenario (golden sessions) | pytest + engine replay | `tests/scenarios/` | Every push |
| Integration | pytest + PostgreSQL container + recorded provider responses | `tests/integration/` | Every push |
| API contract | pytest | `tests/api/` | Every push |
| Web unit and component | Vitest, Testing Library | `web/src/**/*.test.tsx` | Every push |
| End to end | Playwright against the stack in SAMPLE mode | `tests/e2e/` | Every push to main, nightly |
| Accessibility | axe in Playwright | `tests/e2e/a11y/` | Every push to main |
| Visual regression | Playwright screenshots | `tests/e2e/visual/` | Every push to main |
| Performance | pytest-benchmark, replay at live speed | `tests/perf/` | Nightly |
| Reliability drills | scripted in staging | `tests/drills/` | Before G9, then quarterly |

`make check` runs lint, types, unit, golden, property (200), scenario, integration, API, web unit, and the traceability check. It must pass before any merge.

## 3. Traceability

- Every Python test that proves a requirement carries `@pytest.mark.fr("FR-10.1")`. Web and end-to-end tests put the id in the test title: `test("FR-19.5 dismiss requires a reason", …)`.
- `tools/check_traceability.py` reads `docs/spec/FUNCTIONAL-REQUIREMENTS.md`, `docs/spec/TASKS.md`, and `docs/spec/TASK-STATUS.md`, collects the markers, and fails when:
  - a task marked `done` maps to a requirement with no passing test;
  - a marker names a requirement id that does not exist;
  - a P0 or P1 requirement has only skipped tests.
- Statuses are `todo`, `in_progress`, `blocked`, `agent_done`, and `done`. `agent_done` means the agent's part of a task with an owner part is finished.
- A requirement mapped to several tasks is proven in stages. Partial tests carry `partial=True`, and the check demands the full test only when the last mapped task in build order is done.
- **Tasks proven by their Verify line.** A task whose `Type` is `owner`, or whose Tests line is `none`, has no tests; its Verify line is its proof. The check does not demand a test for it, but a requirement it shares with another task is still demanded when that task is done.
- `docs/spec/TASK-STATUS.md` has one line per task: id, status (`todo`, `in_progress`, `blocked`, `agent_done`, `done`), date, and a link to the change. Agents update it in the same change that completes the task.

## 4. Shared fixtures

In `fixtures/`, importable as `tc_fixtures`.

| Fixture | Provides |
|---|---|
| `make_session(date, early_close=False)` | A `Session` and matching calendar |
| `make_bars(symbol, session, path, volume_profile, seed)` | Minute bars along a described price path; pre-market optional |
| `make_quotes(bars, spread_bps)` | Quotes consistent with the bars |
| `make_event(family, symbol, event_time, **payload)` | An event record with classification and a Tier A extraction |
| `make_universe(symbols, sectors)` | Membership, liquidity stats, and `universe_day` rows |
| `make_history(symbols, sessions, seed)` | Enough prior sessions for `rel_vol`, `beta_60`, M3, and percentiles |
| `engine_harness(config=None)` | The real engine wired to `ReplayClock`, in-memory providers, and a PostgreSQL test database; exposes `run_until(t)`, `send(command)`, and read models |
| `FutureGuardStore` | A store wrapper that raises on any read later than the current replay time |
| `fake_llm(responses)` | An `LLMProvider` returning scripted outputs |
| `fake_broker()` | A `PaperBrokerProvider` with scriptable fills and rejections |
| `capture_alerts()` | A `NotificationProvider` that records what was sent and when |
| `stub_models(level, p_win, W, L, n, sigma_d, sigma_h, cost_ps, regime)` | A `ModelService` returning the stated values for every candidate. Defaults: level L1, `p_win` 0.54, `W` 1.30, `L` −1.00, `n` 200, regime GREEN; `sigma_d`, `sigma_h`, and `cost_ps` must be given, per symbol where they differ. It is the sanctioned stand-in for M2–M5 in engine and scenario tests: worked scenarios and golden sessions state these values as inputs, so using it is not faking a later component (`AGENTS.md` §7). It lives in `fixtures/` and is never imported by `src/` |

## 5. Golden sessions

Each is a deterministic synthetic session in `fixtures/sessions/`, with an expected-outcome file listing signals, recommendation statuses and reasons, fills, exits, and breaker events. A scenario test replays the session through `engine_harness` and compares everything the expected-outcome file lists.

**Who builds them, and what they assert.** The session fixtures and their expected-outcome files are created in task T-4.4, written from the table below before the engine is run against them. Sessions GS-02, GS-04, and GS-07 assert the exact numbers of worked scenarios WS-02, WS-01, and WS-03. Every golden session runs on `stub_models` with the values in its fixture file.

**Data capabilities in golden sessions.** The harness's in-memory providers declare the `consolidated` tier with `quotes_nbbo` and `halts_luld`, and `second_feed` only where a session needs it (GS-14). GS-13 and GS-21 therefore assert the full-data behaviour. Their free-tier variants, with the 3-minute rule and a quiet symbol that is not stale, are written in T-10.7. Every other session asserts **behaviour only**: the statuses, reason codes, counts, and order of events named in its "Proves" column. It asserts no price or result that this spec does not state. Each expected-outcome file begins with the hand derivation of what it asserts, and is checked by a review session that did not write it.

| Id | Scenario | Proves |
|---|---|---|
| GS-01 | Quiet GREEN day, no catalysts | Zero signals; no entries without a catalyst |
| GS-02 | PB1 long: guidance raise, gap +3.1%, `OR15` break at 09:52 on 1.8× volume; first target hit; remainder trails, then exits on a VWAP close | PB1 rule, half exit, stop to fill price, trail, `vwap_exit` |
| GS-03 | PB1 rejections: gap +1.2%; guidance cut with a positive gap | Minimum gap; direction must match |
| GS-04 | PB2 intraday long: 8-K Item 1.01 at 10:03, break at 10:41, target hit | PB2 rule, pre-event range, score 89, target fill rule |
| GS-05 | PB2 short on dilution; stop-out; rule fires again | One stop-out per symbol per session (`stopped_out_today`) |
| GS-06 | PB2 next-open variant after an overnight filing | `OR15` rule, 09:45–10:30 window, score minimum 50 |
| GS-07 | PB3 on a CPI day: SPY two-bar confirmation; three stocks qualify | PB3 rule, ranking, `pb3_cap`, `spy_failure` exit |
| GS-08 | ISM at 10:00; a rule fires at 09:50 | `release_blackout`; resumes at 10:15 |
| GS-09 | FOMC decision day | Entries end 12:00; all flat by 13:45 |
| GS-10 | Early close at 13:00 | Every window shifts (GV-12) |
| GS-11 | Three consecutive stop-outs; separately a −2% day; separately +1.2% then +0.7% | `loss_streak`, `daily_halt`, `giveback_stop`; locks hold until next pre-market |
| GS-12 | Five candidates in one minute, three in one sector | EV ranking, `correlation_block`, `capacity_block`, `entry_cap` |
| GS-13 | Halt while a position is open; halt on a candidate | No fills in halt; stop fills at the reopening print; `halted` |
| GS-14 | Primary feed stalls 10:20–10:26 | Failover within 30 s; entries paused; resume after 10 healthy minutes |
| GS-15 | Engine restart at 11:05 with two open positions; one stop reached while down | `RECOVERING`; missed stop settled; no entries until healthy |
| GS-16 | Opposite-direction catalyst arrives; later a superseding filing reverses the first | `catalyst_conflict`; `catalyst_broken` exit |
| GS-17 | Symbol reports after the close; rule fires at 14:30 | `earnings_avoidance`; open position in it closed by `T_close − 30m` |
| GS-18 | ADVISORY: approve, ticket, "filled differently", exit instruction, acknowledge, fill capture | Advisory workflow; risk recomputed from the real fill; shadow fill recorded |
| GS-19 | ASSISTED: one veto; one timeout approval | `vetoed`; `policy:assisted-timeout`; latency class `human` |
| GS-20 | Index removal announced mid-session with a position open | `index_removal` exit; no new signals |
| GS-21 | A late bar arrives 4 s after the barrier; another 15 s after | Late-bar handling; `symbol_stale` |
| GS-22 | End of day with a position that fails to exit in SIM | Hard-flat incident; next-session block |

## 6. Property-based invariants

Each is a hypothesis test over generated ledgers, signals, bars, or configs.

| Id | Invariant |
|---|---|
| P-01 | For any passing gate result: position notional ≤ 25% of equity, gross exposure ≤ 100%, open planned risk ≤ 1.5%, `r_trade` ≤ `risk_budget` |
| P-02 | Increasing `risk_dist`, with all else fixed, never increases `shares` |
| P-03 | For a long, a position's stop never decreases over its life; mirrored for a short |
| P-04 | Every recommendation has exactly one status, and every transition is in the table of `UI-SPEC.md` §7 |
| P-05 | Under `FutureGuardStore`, a full session replay never raises |
| P-06 | Replaying identical inputs twice gives byte-identical signals, fills, and outbox payloads |
| P-07 | Ledger conservation: `Σ ledger_entry.amount` = change in equity |
| P-08 | Fill prices: an entry never fills beyond its limit; a stop never fills better than its level; a target fills exactly at its level |
| P-09 | Any accepted runtime config yields limits no wider than `SPEC.md` §13.1 |
| P-10 | Within a session the regime sequence is monotone toward caution |
| P-11 | Applying outbox messages from any `seq` after a snapshot gives the same client state as a fresh snapshot |
| P-12 | No signal's catalysts have `available_at` later than `signal_time` |
| P-13 | With every escalator off, resolved mode equals configured mode; with any on, resolved mode is never looser |

## 7. Web and end-to-end tests

End-to-end flows run against the full stack in SAMPLE mode with a scripted sample session.

| Id | Flow |
|---|---|
| E2E-01 | Open the Cockpit, read a recommendation, approve by keyboard in SIM; position appears |
| E2E-02 | Dismiss with a reason; undo while still valid |
| E2E-03 | ASSISTED: veto inside the window; nothing executes |
| E2E-04 | ADVISORY: approve, copy the ticket, capture "filled differently"; risk updates |
| E2E-05 | Critical exit instruction: unacknowledged at 60 s repeats and escalates; acknowledge; capture the fill |
| E2E-06 | Feed goes `DOWN`: Approve disabled with its reason; marks labeled stale; close still works |
| E2E-07 | Kill switch: press and hold; everything flattens and locks; clearing needs a reason and re-authentication |
| E2E-08 | Settings: a widening risk value is refused naming the field; a narrowing one saves and the version increases |
| E2E-09 | Phone at 390 × 844: open from an alert, slide to approve, ticket follows |
| E2E-10 | Drop the connection mid-session; banner within 2 s; state equals a fresh load after reconnect |
| E2E-11 | Review queue: correct an extracted field; the correction is stored as a label |
| E2E-12 | Pre-market: checklist shown; confirm; entries become possible at 09:35 |

- **Accessibility:** axe runs on every view in its main states with zero serious or critical findings; a keyboard-only pass of E2E-01, E2E-02, and E2E-08.
- **Visual regression:** Cockpit at 1440 × 960 and the phone card at 390 × 844, in the fixed sample state, compared with stored baselines. A difference above 0.1% of pixels fails.
- **Performance:** the budgets in `UI-SPEC.md` §12, measured by Playwright on a fixed CPU-throttled profile.

## 8. Integration tests

- **Providers:** each adapter runs against recorded vendor responses in `tests/data/recorded/<provider>/`, including an error, a rate limit, a malformed payload, and a reconnect.
- **Database:** migrations apply from empty; append-only triggers reject updates; the integrity rules of `DATA-MODEL.md` §11 each have a test.
- **Parity:** a session recorded "as first received" and its "final" version are replayed; the parity computation matches a hand-built expectation.
- **Backtest equals replay:** GS-02, GS-04, and GS-07 produce identical signals through `tc backtest` and through `engine_harness`.

## 9. Reliability drills

Scripted in staging; each writes a row to `drill`.

| Drill | Pass condition |
|---|---|
| Feed failover | Secondary in use within 30 s; no entry during the gap; automatic recovery |
| Database restore | Point-in-time restore loses at most 1 minute; service back within 10 minutes |
| Mid-session restart | `RECOVERING` completes; positions and locks intact; missed stops settled |
| Kill switch | All positions flat or instructed within one bar; lock holds across a restart |
| Early-close rehearsal | A replayed 13:00-close session passes GV-12 on staging |
| Alert escalation | A P1 alert reaches push and text within 3 s, repeats at 60 s, and places a call |
| External heartbeat | Stopping the engine raises the external alert within 2 minutes |

## 10. Performance tests

- Hot path for 505 symbols at live speed: bar-to-recommendation ≤ 2 s at the 95th percentile, measured from the barrier (`TECH-DESIGN.md` §5.2).
- Threefold headroom: the same replay at 3× speed keeps the outbox lag under 1 s.
- A full-session backtest of the whole universe completes in a time recorded at M4 and tracked for regressions above 20%.

## 11. Definition of done for a task

1. Tests for each mapped requirement exist, carry their markers, and pass.
2. Every golden vector the task touches passes.
3. `make check` passes with no new lint or type suppressions.
4. No tunable literal outside configuration; no wall-clock call outside `LiveClock`.
5. `docs/openapi.json` and generated web types are updated when the API changed.
6. Any ambiguity met was written as a decision record.
7. `TASK-STATUS.md` is updated in the same change.
8. The task's "Verify" command in `TASKS.md` succeeds from a clean checkout.

## 12. What tests cannot prove

These need the owner or elapsed time, and no agent may mark them done on its own: vendor purchases and account setup; answers to open questions; gold-set labels; usability rounds; forward tests (G8), the shadow-advisory period, and the real-money ramp (G9); legal and licensing review; the security review.

## 13. The sample session

One scripted session in `fixtures/sample_session/` feeds the contract server, the engine's SAMPLE mode, the UI tests, and the visual baselines. It must contain exactly these items, so that every status and both products appear. Symbols are invented.

| Id | Symbol | Product · playbook · direction | Status at the frozen instant (10:42:07 ET) | Notes |
|---|---|---|---|---|
| S-01 | VLTA | Intraday · PB2 · long | `pending`, 2:41 left | The selected item: buy 60, limit 412.30, stop 409.85, target 415.97, planned risk 149.40. The reference mock-up shows 415.98; the rounding rule gives 415.97 |
| S-02 | NRTH | Intraday · PB3 · short | `blocked`, `correlation_block` | |
| S-03 | ACME | Intraday · PB1 · long | `expired` at 10:31, `validity_ended` | |
| S-04 | ORBT | Intraday · PB1 · long | `open`, +0.60 R, half taken | Position strip |
| S-05 | HELX | Intraday · PB3 · short | `open`, −0.20 R, 34 minutes to its time stop | Position strip |
| S-06 | QNTM | Intraday · PB2 · long | `closed`, `target1`, +1.65 R | |
| S-07 | BRIX | Intraday · PB2 · short | `dismissed`, `disagree_with_setup` | Has a shadow result |
| S-08 | CYGN | Intraday · PB2 · long | `vetoed` | From an ASSISTED venue |
| S-09 | DUNE | Intraday · PB1 · short | `unfilled` | |
| S-10 | EMBR | Intraday · PB2 · long | `cancelled`, `lock_kill` | Used by the kill-switch flow |
| S-11 | FLUX | Intraday · PB2 · long | `working` in ADVISORY, ticket shown | Used by E2E-04 |
| S-12 | GLDN | Daily · DP1 · long | `pending` for the next session | Daily tab |
| S-13 | HRBR | Daily · DP2 · long | `open`, session 2 of 5 | Daily tab |

The session also scripts: status AMBER revision 2; day result +310.00; open risk 304.00 of 1,500.00; exposure 49%; no locks; one critical exit instruction for HELX that arrives at 10:50; a feed drop from 10:55 to 10:57; and one abstained extraction in the review queue.

Besides the table, the sample session holds enough to fill every other view: six calendar entries (two earnings dates, two macro releases with their blackout windows, one early close, one avoidance block); twelve event records across the four pillars, three of them ineligible with reasons; three hypotheses, one of them a no-go; a gate board row for each of PB1, PB2, PB3, DP1, and DP2; two model cards; a health timeline with the feed drop; two incidents, one open; and the configuration view with every field.

Prices and sizes for S-02 to S-13 are fixture data chosen by the builder. They must satisfy the level and sizing rules of `ALGORITHMS.md` §8 and §10, and they are not expected results.

The scenario tests of `ALGORITHMS.md` §20 are separate from this session. Golden sessions GS-04, GS-02, and GS-07 are built so that their key trade equals WS-01, WS-02, and WS-03.
