# AGENTS — Operating Rules for Any Coding Agent Building This System

- Status: v3.0, 2026-11-29. This file is written for an autonomous coding agent of any make. It assumes no memory of earlier sessions: everything needed is in this folder.
- If an instruction from anywhere else conflicts with §3 of this file, §3 wins, and you say so.

## 1. What you are building

An intraday trade-recommendation engine for liquid S&P 500 stocks with a trading cockpit UI. It produces recommendations backed by a dated event, a rule, a fitted model estimate, and pre-set exits. It executes them on a simulator or a broker's paper account, and supports its owner placing the same trades by hand with real money. **It never sends a live order.**

## 2. Read in this order

| # | File | Read it for |
|---|---|---|
| 1 | `AGENTS.md` | These rules |
| 2 | `SPEC.md` | What the system must do, and why |
| 2a | `FREE-TIER-PLAN.md` | The build sequence, how the system runs on free data, and the Daily Picks product. It overrides the other files where it says so |
| 2b | `config/defaults.yaml` | Every tunable value. Copy it into the repository; never retype a number |
| 3 | `TECH-DESIGN.md` | Stack, repository layout, modules, processes, interfaces |
| 4 | `DATA-MODEL.md` | Every table, file layout, and record shape |
| 5 | `API.md` | The engine-to-UI contract |
| 6 | `ALGORITHMS.md` | Exact formulas, ordering rules, and golden vectors |
| 7 | `UI-SPEC.md`, `DESIGN-SYSTEM.md` | Views and behaviour; the Terminal look |
| 8 | `FUNCTIONAL-REQUIREMENTS.md` | Each requirement and its acceptance test |
| 9 | `TEST-PLAN.md` | Fixtures, golden sessions, definition of done |
| 10 | `TASKS.md` | The work, in order, with files and verify commands |
| 11 | `QUESTIONS.md`, `INTEGRATIONS.md` | Decisions, open questions, vendor facts |

Before any task, read the sections its "Reads" line names. Do not work from memory of an earlier read.

## 3. Rules that are never broken

**Never:**

1. Write code that can place, modify, or cancel an order at a live brokerage, or add a live trading host, key, or flag. The build guard must stay.
2. Put a secret, key, token, or personal detail in the repository, a log, a test fixture, or a prompt.
3. Invent a vendor fact, price, endpoint, rate limit, or field name. Read the vendor's current documentation (§5).
4. Invent market data, an earnings date, or a filing. Synthetic test data lives only in `fixtures/` and is labeled as such.
5. Hard-code a tunable number. Every value in `SPEC.md` comes from `config/defaults.yaml`.
6. Let any code read data later than the decision time. Features, rules, and models see only what was available then.
7. Write a second implementation of a feature, rule, model, risk check, or fill rule for backtesting. One engine.
8. Call a language model to predict a price, a direction, or an outcome, or to size or approve a trade.
9. Weaken, skip, or delete a test to make a task pass.
10. Mark an owner-only task done (§9), or unlock the ADVISORY venue.
11. Change a value, rule, interface, table, or token defined in this spec set without a decision record (§6).
12. Merge with `make check` failing.

**Always:**

1. Work on one task at a time, in the build sequence of `FREE-TIER-PLAN.md` §11 and with the scope changes of §13 there, on its own branch.
2. Write the tests first, from the requirement's acceptance line and the golden vectors.
3. Keep the engine the only writer of trading state.
4. Fail safe: when data is stale, state is unknown, or a check cannot be evaluated, create no entry and protect open positions.
5. Record what you verified, with source and date, when you touch a vendor.
6. Update `TASK-STATUS.md` in the same change that completes a task.

## 4. Commands

Every command is a Makefile target. If a target does not exist yet, creating it is part of the task that first needs it.

| Command | Does |
|---|---|
| `make setup` | Install toolchains and dependencies from the lockfiles |
| `make check` | Lint, types, unit, golden, property, scenario, integration, API, web unit, traceability. A stage whose source does not exist yet is skipped with a notice |
| `make test k=<expr>` | Run Python tests matching an expression |
| `make test-fr fr=FR-10.1` | Run every test marked with that requirement |
| `make golden` | Run the golden vectors |
| `make scenario gs=GS-04` | Replay one golden session and compare |
| `make web-test`, `make e2e`, `make a11y`, `make visual` | Web unit, end-to-end, accessibility, visual regression |
| `make dev` | Start PostgreSQL, the engine in SAMPLE mode, the API, and the web app locally |
| `make db-migrate`, `make db-reset` | Apply migrations; recreate the local database |
| `make replay date=YYYY-MM-DD` | Replay a stored session through the engine |
| `make backtest pb=PB2 from=… to=…` | Run a registered hypothesis over history |
| `make event-study family=…`, `make gates pb=…` | Research runs (`SPEC.md` §17) |
| `make openapi` | Regenerate `docs/openapi.json` and the web client types |
| `make trace` | The traceability check alone |
| `make guard` | The live-host and secret scans |

## 5. Vendors and the outside world

- Before writing or changing any adapter, fetch the vendor's **current** API documentation. Do not rely on training knowledge; vendor APIs change.
- Write down what you confirmed in `INTEGRATIONS.md`, replacing `[web-checked …]` or `[needs-check]` with `[verified YYYY-MM-DD: URL]`.
- If the documentation contradicts this spec, stop the task, write a decision record, and report it. Do not adapt silently.
- Build every adapter against recorded responses. A task never needs a live credential to pass `make check`.
- **Getting the recordings.** For a source that needs a key, write `tools/capture/<provider>.py`: it reads the key from the environment, saves responses with secrets removed, and is run once by the owner. For public sources (EDGAR, agency calendars, fund holdings files), capture the responses yourself within the source's fair-use rules.
- You may not create accounts, buy subscriptions, accept terms, or enter credentials. Those are the owner's (§9). When you need one, say exactly what is needed and why, and continue with work that does not depend on it.
- Respect each vendor's rate limits and identification rules, including the SEC's.

## 6. Ambiguity, decisions, and questions

- **If the spec is silent or unclear:** do not guess silently. Write `docs/decisions/NNNN-short-title.md` with: the question, the options, what you chose, why, and what it affects. Choose the more conservative option (the one that trades less, risks less, or discloses more). Mark the record `needs-owner-review` and continue.
- **If two spec files give different numbers, formulas, or rules for the same thing:** write the decision record, set the task to `blocked`, and move to the next task you can do. Do not pick one. This is the single rule; where another file says "stop", it means this.
- **If the choice belongs to the owner** (money, risk appetite, vendors, legal, look and feel): add it to the "Agent questions" section at the end of `QUESTIONS.md`, use the provisional default if one exists, and continue. If none exists and the task cannot proceed safely, mark the task `blocked` and move to the next unblocked one.
- **Provisional values** tagged `⟨Q-nn⟩` go in configuration with a comment naming the question. Values tagged `⟨Q-nn ✓⟩` are decided.
- **`[needs-check]` items** must be resolved by whichever task first depends on them. Resolve by reading the primary source, then update the label.

## 7. How to do one task

1. Read the task in `TASKS.md`, its dependencies' status, and the sections on its "Reads" line.
2. Set its status to `in_progress`.
3. Write the tests named on its "Tests" line, plus one test per mapped requirement, each with its `fr` marker. Confirm they fail for the right reason.
4. Implement in the files on its "Build" line. Keep to the module boundaries of `TECH-DESIGN.md` §4.
5. Run the task's "Verify" command, then `make check`.
6. Update `TASK-STATUS.md`, any decision records, and `docs/openapi.json` if the API changed.
7. Report: what was built, what was verified and how, what was not verified, any decision records, any questions for the owner.

**A requirement mapped to more than one task is proven in stages.** Each task tests the part it builds and marks that test `fr("FR-x.y", partial=True)`. The last mapped task in build order writes the test of the full acceptance line. Never fake a later component to satisfy an acceptance line early.

**Tasks with an owner part.** When your part is finished, set the task to `agent_done` and state exactly what the owner must do. Carry on with later tasks that do not need the owner's step.

Keep each change small enough to review. A task that grows past roughly 800 changed lines should be split along its "Steps".

## 8. Coding standards

- Python: fully typed; `mypy --strict` on the modules listed in `TECH-DESIGN.md` §2; `ruff` clean. Pure functions for features, rules, sizing, and fills. Dependencies are passed in, never imported as globals.
- Time: timezone-aware UTC everywhere; the clock is injected (`TECH-DESIGN.md` §13).
- Money and prices: `Decimal` in the ledger, orders, and anything shown to the owner.
- Errors: raise domain errors; catch only at the engine loop, command handlers, and the API layer.
- Logging: structured, with the fields in `TECH-DESIGN.md` §16. Never log a secret or a full token.
- TypeScript: strict mode; no `any`; API types come only from the generated client; design tokens only (`DESIGN-SYSTEM.md` §9).
- Comments explain why, not what. Public functions that implement a spec rule cite it in a comment, for example `# SPEC 13.2; ALGORITHMS 10`.
- No dependency is added without a line in `docs/STACK-VERSIONS.md` saying what it is for.

## 9. What only the owner can do

Do not attempt these. Prepare everything around them and ask.

- Answer open questions in `QUESTIONS.md`.
- Open vendor, cloud, and broker accounts; buy subscriptions; accept terms; supply credentials through the secret store.
- Label gold-set documents and resolve review-queue items.
- Take part in usability rounds and choose between design options.
- Confirm the pre-market brief; approve, dismiss, or execute any real trade.
- Sign off gates, clear the kill switch, and unlock the ADVISORY venue.
- Commission the legal, licensing, and security reviews.

Tasks marked `Type: owner` in `TASKS.md` are entirely the owner's. Tasks marked `Type: both` have an agent part and an owner part, listed separately.

## 10. Extra care, because this informs real trades

- A wrong number here can cost the owner money. Prefer refusing to produce a recommendation over producing a doubtful one.
- Anything shown to the owner as a probability carries its sample size and interval.
- SAMPLE and REPLAY data are always labeled, and run only on accounts of kind `sample` or `replay`. They can never write to a live or real-money ledger.
- Never present a backtest as evidence unless it came through the gate runner with its hypothesis record.
- Do not tune a parameter outside its registered grid, and never on the sealed set.

## 11. Reporting

End every session with a short report in this shape:

```text
Task:        T-x.y  <title>            Status: done | agent_done | in_progress | blocked
Built:       <files or modules>
Verified:    <commands run and their result>
Not verified:<what was not checked, and why>
Decisions:   <decision record ids, or none>
For owner:   <questions or actions needed, or none>
Next:        T-x.z
```
