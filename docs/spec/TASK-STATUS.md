# TASK-STATUS v3

- One line per task in `TASKS.md`, **in build order** (`FREE-TIER-PLAN.md` §11). Work from the top: the next task is the first one not finished whose dependencies are `done` or `agent_done`.
- Statuses: `todo`, `in_progress`, `blocked`, `agent_done` (the agent's part is finished and an owner step remains), `done`.
- Whoever completes a task updates its line in the same change (`AGENTS.md` §7). Owner steps are marked by the owner.

| # | Phase | Task | Title | Who | Status | Date | Change or note |
|---|---|---|---|---|---|---|---|
| 1 | Done | T-0.1 | Answer the blocking questions in `QUESTIONS.md` | owner | done | 2026-11-29 | Recorded in `QUESTIONS.md` |
| 2 | Done | T-0.3 | UX discovery and visual direction | both | done | 2026-11-29 | Recorded in `QUESTIONS.md` |
| 3 | F0 (owner) | T-0.2 | Verify vendor facts and open evaluation accounts | both | todo |  |  |
| 4 | F0 (owner) | T-0.4 | Licensing and compliance checklist | both | todo |  |  |
| 5 | F0 | T-1.1 | Repository, continuous integration, and the check tools | both | done | 2026-11-30 | Owner created the private GitHub repository and pushed. First CI run failed: `.gitignore` hid `src/tc/data/`. The fix (with a test that no source file is ignored, and CI actions moved to their Node 24 releases) merged through a pull request with CI passing |
| 6 | F0 | T-1.2 | Core package, data model and migrations, audit log | agent | done | 2026-11-30 | Core package, generated schema (59 tables), append-only triggers, audit chain. Decisions 0001, 0002 |
| 7 | F0 | T-1.3 | Identity, sessions, and roles | both | agent_done | 2026-11-30 | Google ID-token verification requiring a passkey or one-time code, role checks for every command, re-authentication for `kill.clear` and `config.save`, development sign-in. Decision 0003. Owner: publish and verify the Google sign-in app and turn on its *Authentication strength* and *Session age* claims; add a passkey to the account; answer ⟨Q-44⟩ and the three T-1.3 agent questions |
| 8 | F0 | T-1.4 | Design system, application shell, status bar, command palette, kill-switch control | agent | todo |  |  |
| 9 | F0 | T-1.5 | API schemas, contract server, and a clickable prototype of every view on labeled sample data | both | todo |  |  |
| 10 | F1 | T-1.6 | Market-data adapters for two feeds: live bars, quotes, and status | both | todo |  |  |
| 11 | F1 | T-10.1 | Data-tier capability model and data-quality tagging | agent | todo |  |  |
| 12 | F1 | T-1.7 | History backfill, corporate actions, and the exchange calendar | agent | todo |  |  |
| 13 | F1 | T-1.9 | Universe service | agent | todo |  |  |
| 14 | F1 | T-10.2 | Remaining free sources and the free-tier start-up test: daily VIX, unofficial membership history, free earnings-calendar provider | both | todo |  |  |
| 15 | F1 | T-2.1 | EDGAR adapter, Item and form parsers, and filing backfill | agent | todo |  |  |
| 16 | F1 | T-2.2 | Earnings adapter, avoidance calendar, and backfill | agent | todo |  |  |
| 17 | F1 | T-2.4 | Macro calendar adapter and backfill | agent | todo |  |  |
| 18 | F1 | T-2.5 | Extraction service | agent | todo |  |  |
| 19 | F1 | T-2.7 | Event families, the availability rule, and broken-catalyst detection | agent | todo |  |  |
| 20 | F1 | T-3.5 | Hypothesis registry with written predictions, experiment log, dataset snapshots, model registry | agent | todo |  |  |
| 21 | F1 | T-3.1 | Feature registry, shared definitions, null policy, and the no-lookahead and replay tests | agent | todo |  |  |
| 22 | F1 | T-3.2 | M3 volatility: benchmark, HAR model, intraday shape, coverage report | agent | todo |  |  |
| 23 | F1 | T-3.3 | M4 cost model, stage 1, with spread statistics and the participation cap | agent | todo |  |  |
| 24 | F1 | T-3.6 | Event-study engine: raw reactions, intervals, placebo framework, multiple-testing correction | agent | todo |  |  |
| 25 | F1 | T-2.9 | Premise pre-screens on daily bars | both | todo |  |  |
| 26 | F1 | T-10.3 | Research sprint and go or no-go report | both | todo |  |  |
| 27 | F2 | T-3.4 | M5 regime: calendar layer, statistical layer, breadth | agent | todo |  |  |
| 28 | F2 | T-4.1 | Catalyst Quality Score | agent | todo |  |  |
| 29 | F2 | T-4.2 | Playbooks PB1, PB2, PB3 with common rules, signal episodes, and level construction | agent | todo |  |  |
| 30 | F2 | T-4.3 | Risk gate: sizing, caps, concentration, breakers, locks, per-venue ledgers | agent | todo |  |  |
| 31 | F2 | T-5.3 | Recommendation service, lifecycle, and re-validation at approval | agent | todo |  |  |
| 32 | F2 | T-10.10 | Engine trial: open-source engine or in-house | agent | todo |  |  |
| 33 | F2 | T-4.4 | The single engine, the SIM fill model, position management, the golden sessions, and bundle hashing | agent | todo |  |  |
| 34 | F2 | T-10.4 | Daily Picks: daily step in the engine, timetable, DP1, levels, sizing overrides, exits, daily fill rules | agent | todo |  |  |
| 35 | F2 | T-10.5 | DP2 ranking model | agent | todo |  |  |
| 36 | F2 | T-3.8 | Shock-day registry | both | todo |  |  |
| 37 | F2 | T-4.5 | Gate runner for G0 to G7, with partitions, sealed-set control, stress tests, shock-day test, traded-result event studies, and rejection records | agent | todo |  |  |
| 38 | F2 | T-4.6 | M2 outcome model, operating levels, and score-weight re-estimation | agent | todo |  |  |
| 39 | F2 | T-5.4 | Autonomy engine: modes, scopes, escalators, veto window, pre-market confirmation, pause and resume | agent | todo |  |  |
| 40 | F2 | T-5.5 | API gateway on the real engine: REST, WebSocket, resync, idempotent commands | agent | todo |  |  |
| 41 | F2 | T-10.6 | Daily tab, data-quality banner, watchlist panel, capabilities page, and replay mode | agent | todo |  |  |
| 42 | F2 | T-5.7 | Positions view and kill switch | agent | todo |  |  |
| 43 | F2 | T-5.9 | Settings view and config service | agent | todo |  |  |
| 44 | F2 | T-5.8 | Alerts service: channels, priorities, acknowledgement, escalation, preferences, daily test | both | todo |  |  |
| 45 | F2 | T-10.8 | Deployment on one Google Cloud virtual machine | both | todo |  |  |
| 46 | F3 | T-10.7 | Intraday on free data: watchlist manager, feed parity, nightly comparison | agent | todo |  |  |
| 47 | F3 | T-1.8 | Data-quality monitor, nightly reconcile, and the two-feed bake-off | both | todo |  |  |
| 48 | F3 | T-1.10 | Observability, clock monitoring, and the external heartbeat | both | todo |  |  |
| 49 | F3 | T-5.1 | Session orchestrator: timeline, pre-market checklist, end-of-day exit, hard-flat check, early closes, and the engine in SAMPLE mode | agent | todo |  |  |
| 50 | F3 | T-5.2 | Health state machine, feed failover, and restart recovery | agent | todo |  |  |
| 51 | F3 | T-5.6 | Cockpit on live data | agent | todo |  |  |
| 52 | F3 | T-5.10 | System view | agent | todo |  |  |
| 53 | F3 | T-5.11 | Review and journal view, review rows, daily review draft | agent | todo |  |  |
| 54 | F3 | T-5.12 | Phone companion | agent | todo |  |  |
| 55 | F3 | T-5.13 | Usability round 2, accessibility audit, performance budgets, visual regression, UX gates | both | todo |  |  |
| 56 | F3 | T-2.8 | Events view | agent | todo |  |  |
| 57 | F3 | T-3.7 | Research view, first version | agent | todo |  |  |
| 58 | F4 | T-6.1 | BROKER_PAPER adapter, reconciliation, and the live-host guard | both | todo |  |  |
| 59 | F4 | T-6.2 | Signal-parity job | agent | todo |  |  |
| 60 | F4 | T-4.7 | Breaker calibration and lock ablation reports | both | todo |  |  |
| 61 | F4 | T-4.8 | Challenge-review workflow | both | todo |  |  |
| 62 | F4 | T-6.3 | G8 forward tests in SIM and BROKER_PAPER | both | todo |  |  |
| 63 | F4 | T-6.5 | Cost-model refit on real fills, live model monitoring, and automatic demotion | agent | todo |  |  |
| 64 | F4 | T-7.1 | Advisory workflow: order ticket, fill capture, exit instructions, acknowledgement and escalation | agent | todo |  |  |
| 65 | F4 | T-7.3 | Shadow book and decision-value analytics | agent | todo |  |  |
| 66 | F4 | T-7.4 | Shadow-advisory period and decision-delay measurement | both | todo |  |  |
| 67 | F4 | T-6.4 | Reliability drills and runbooks | both | todo |  |  |
| 68 | F4 | T-7.5 | G9 readiness review and the ramp controller | both | todo |  |  |
| 69 | F4 | T-8.1 | Security review | both | todo |  |  |
| 70 | F4 | T-8.2 | v1.0 sign-off | both | todo |  |  |
| 71 | F4 | T-8.3 | Quarterly re-validation job | agent | todo |  |  |
| 72 | Upgrade U5 | T-2.3 | News adapter, de-duplication, novelty, and backfill | agent | todo |  |  |
| 73 | Upgrade U7 | T-2.6 | Gold sets, labeling tool, and the extraction accuracy gate | both | todo |  |  |
| 74 | After Q-02 | T-7.2 | Read-only broker sync, where the owner's broker supports it ⟨Q-02⟩ | both | todo |  |  |
| 75 | Later (M9) | T-9.1 | Multi-user readiness: isolation tests, roles switched on, per-user audit, legal and licensing review | both | todo |  |  |
| 76 | Each upgrade | T-10.9 | Upgrade procedure | agent | todo |  |  |
