# SPEC v3 — Quant-Model-Driven, Event-Driven Intraday Recommendation Engine (S&P 500)

## 0. Document control

- Status: draft v3.1, 2026-11-30. Supersedes SPEC-v2.1.
- The v2 files (spec, summary, requirements, tasks, the 12-name `universe.yaml`, and the original spec-writing prompt) were removed from the project on 2026-11-30. Mentions of v2 in this set are history only; nothing here reads a v2 file.

| File | Purpose |
|---|---|
| `SPEC.md` (this file) | Core spec: data, events, quant models, playbooks, risk, autonomy, execution, validation, production requirements |
| `UI-SPEC.md` | The user experience, treated as the first-priority deliverable |
| `INTEGRATIONS.md` | Recommended external vendors, with what was checked and what was not |
| `QUESTIONS.md` | Decisions already made (A-n) and open questions (Q-nn) with a recommended answer each |
| `FUNCTIONAL-REQUIREMENTS.md` | Testable requirements, each with acceptance and task links |
| `TASKS.md` | Work packages in dependency order, each with files to build, tests to write, and a verify command |
| `TECH-DESIGN.md` | Stack, repository layout, modules, processes, interfaces, deployment |
| `DATA-MODEL.md` | Every table, file layout, and record shape |
| `API.md` | The contract between the engine and the UI |
| `ALGORITHMS.md` | Exact formulas, ordering rules, reason codes, and golden test vectors |
| `DESIGN-SYSTEM.md` | The chosen Terminal look: tokens and components. Mock-ups in `design/reference/` |
| `TEST-PLAN.md` | Fixtures, golden sessions, invariants, and the definition of done |
| `AGENTS.md` | Operating rules for any coding agent building the system |
| `PROMPT-BUILD-AGENT.md` | Prompts to paste into a coding agent |
| `TASK-STATUS.md` | One line per task with its current status |
| `FREE-TIER-PLAN.md` | The build sequence, how the system runs on free data, the upgrade ladder, and the Daily Picks product. It overrides the other files where it says so |
| `config/defaults.yaml` | Every tunable value in one file, each with its source section and question tag. The build copies it unchanged |

`SPEC.md` and `UI-SPEC.md` say what the system must do. The technical files say how, precisely enough that a coding agent needs to make no design decision of its own. Where a technical file and this file disagree, the builder stops and writes a decision record (`AGENTS.md` §6).

Labels used in every v3 file:

- `⟨A-n⟩` — decided by the owner. Binding.
- `⟨Q-nn⟩` — a **provisional default**, used only so the spec is complete. It is not a decision. The owner's answer in `QUESTIONS.md` replaces it. Nothing tagged this way may be relied on for real-money use until answered.
- `⟨Q-nn ✓⟩` — that question has been answered by the owner, and the value beside it is decided. The answer and its date are in `QUESTIONS.md`.
- `[calibrate: Gn]` — a starting value that must be confirmed or replaced by evidence at the named gate (§17). Starting values are not evidence.
- `[web-checked 2026-11-29: source]` — read on the vendor's or regulator's own page by a research pass on that date. Must be re-confirmed at milestone M0 before money is spent or a rule relies on it.
- `[needs-check: what]` — not confirmed. Treat as unknown.
- `[reference: citation]` — a published method this spec adopts. The method is established; whether it works *here* is what the gates test.

## 1. Purpose, scope, and honest limits

### 1.1 Purpose

A production-grade engine that produces intraday trade **recommendations** on liquid S&P 500 stocks and presents them through a first-class UI. Every recommendation carries five things:

1. A dated, sourced **event catalyst**.
2. A written **rule** that is true at that moment (hard gate).
3. A fitted **model estimate**: probability of success, expected value after costs, and the sample size behind both.
4. A pre-defined **invalidation** (stop), **target**, and **time limit**.
5. A **size** derived from risk limits.

Recommendations can be executed three ways (§15): on an internal simulator, on a broker's paper account, or by the owner **manually with real money** at their own broker ⟨A-7⟩. Whether a human approves each one or a policy does is configuration (§14) ⟨A-6⟩.

### 1.2 Does this use quant models?

v2 did not: it was fixed thresholds plus a hand-weighted score. v3 does ⟨A-1⟩. §9 specifies five fitted models (event-study edge, trade-outcome probability, volatility forecast, transaction cost, market regime) plus a measured extraction model (§8). Rules still gate every trade; models rank, size, and decide whether the expected value is worth taking. A model is only used after it passes its own validation gate, and the system is defined to keep working, at reduced risk, when a model has not yet passed (§9.9).

### 1.3 Honest limits

- Nothing in this document shows that an edge exists. The three playbooks are **hypotheses**. A likely outcome of honest testing is that one or more are rejected.
- The system never sends an order to a live account ⟨Q-01 ✓⟩. Real-money trades are placed by the owner. Automated live orders are planned as a separate, gated project after v1.0 with its own spec; nothing here builds them.
- Real-money use is locked until readiness gate G9 (§17) passes, and then ramps from quarter size.
- Risk limits bound losses only if exits are executed. In manual execution that depends on the owner and on a broker-side stop order (§15.4).
- This is a system specification, not financial advice. Recommendations can be wrong and money can be lost.

### 1.4 In scope / out of scope

In scope: long and short ⟨Q-05⟩ intraday positions in liquid S&P 500 common stocks, flat by the close every day; single user, cloud-hosted, built to production standard ⟨A-4⟩; a data model ready to extend to a few users later.

A second product, Daily Picks, and the free-data build order are defined in `FREE-TIER-PLAN.md` ⟨A-10⟩ ⟨A-11⟩.

Out of scope: see §26.

## 2. Principles

1. **Evidence before capital.** Default verdict is REJECT. Close enough rejects.
2. **Rule gates, model ranks and sizes, policy or human approves.** No single layer can trade alone.
3. **No catalyst, no rule, no invalidation, no estimate — no trade.** The one defined exception is the Daily Picks ranking product DP2, which trades a model ranking without an event (`FREE-TIER-PLAN.md` §7.2).
4. **S&P 500 only**, judged point-in-time, including in backtests.
5. **Flat by the close** for the intraday product: no overnight positions. Daily Picks, added in `FREE-TIER-PLAN.md` §7, may hold for a set number of sessions ⟨A-11⟩.
6. **Costs are real.** Every test and every fill carries spread and slippage.
7. **Point-in-time everything.** A value is usable only from the moment it could really have been known. Any run can be replayed to the identical result.
8. **Show uncertainty honestly.** A probability is never shown without its sample size and interval.
9. **Fail safe.** When data is stale, a model is stale, or state is unknown: no new entries, protect open positions.
10. **Configuration, not code.** Autonomy, venue, risk overlay, and vendors are versioned settings.
11. **Decision-first UI.** Every element on screen supports a decision or an action (see `UI-SPEC.md`).
12. **No silent assumptions.** Unanswered choices are tagged `⟨Q-nn⟩`; unverified facts are labeled.

## 3. Decisions made and how open questions work

| ID | Decision | Effect in this spec |
|---|---|---|
| A-1 | Rules plus fitted models | §9, §17 |
| A-2 | No leverage; total exposure ≤ 100% of equity; one position ≤ 25% | §13 |
| A-3 | Universe = liquid subset of the S&P 500 | §5 |
| A-4 | Single user, hosted, production-grade; later a few users | §20, §21, §24 |
| A-5 | Capital basis $100,000 | §13 |
| A-6 | Human-in-the-loop or automated approval is configurable | §14 |
| A-7 | The owner will trade real money on the recommendations | §1.3, §15.4, §17 G9 |
| A-8 | UI is the top priority and must be world class | §24; `UI-SPEC.md` |
| A-9 | Adopt four practices from the reviewed external article: daily-horizon premise pre-screen, shock-day stress test, written prediction plus challenge review, scheduled re-test | §9.8, §17.5, §17.7 |
| A-10 | Build on free data and open-source software first, research first; add paid data step by step | `FREE-TIER-PLAN.md` |
| A-11 | Two products: the Intraday Catalyst Watchlist and Daily Picks, which may hold overnight | `FREE-TIER-PLAN.md` §3, §7 |
| A-12 | Real-money recommendations allowed on free data, with permanent warnings, once the gates pass on that data | `FREE-TIER-PLAN.md` §8 |
| A-13 | Deployed on Google Cloud for the owner's own use, on the free tier where it fits | `FREE-TIER-PLAN.md` §10 |

Open questions live in `QUESTIONS.md`. Each has a recommended answer and the provisional default this spec uses meanwhile. Answering a question edits the tagged values; it does not restructure the spec.

## 4. System overview

### 4.1 Components

```text
 Vendor adapters ──► Raw store ──► Canonical store ──► Feature service ─┐
 (bars, quotes,      (immutable)   (bars, events)      (registry, §6)   │
  filings, news,                        │                               ▼
  earnings, macro)                      ▼                        Model service (§9)
                               Extraction service (§8)                  │
                                        │                               ▼
                                        └────────────► Signal engine (playbooks, §12)
                                                                │
                                                        Risk gate (§13)
                                                                │
                                                 Recommendation service (§18)
                                                                │
                                                  Approval policy (autonomy, §14)
                                                                │
                                              Execution adapter (venue, §15)
                                                                │
                                              Ledger ► Review ► Analytics
 Cross-cutting: Scheduler (§16) · Health monitor (§11.2) · Notifications ·
 API gateway (REST + WebSocket) ► UI · Research/backtest (same engine, §17)
```

### 4.2 Pipeline stages

| # | Stage | Output | Hard rule |
|---|---|---|---|
| 0 | Universe filter | Tradable yes/no | Point-in-time S&P 500 member passing liquidity filters (§5) |
| 1 | Ingest | Raw records | Immutable; source timestamp and our first-seen time both kept |
| 2 | Canonicalize | Bars, events | De-duplicated; corporate actions applied on read; nothing overwritten |
| 3 | Extract | Structured event fields | §8; low confidence abstains |
| 4 | Features | Registered features | Only data available at or before `t` (§6.4) |
| 5 | Attach | Candidate + catalyst | Catalyst available, fresh, unconflicted (§10) |
| 6 | Rule | Signal episode | Playbook rule true at bar close (§12) |
| 7 | Model | p, EV, size tier | Uses promoted models or the defined fallback (§9.9) |
| 8 | Risk gate | Approved size or block reason | §13; every block is logged |
| 9 | Approve | Approved / vetoed / expired | Per autonomy mode; full re-validation at the instant of approval (§14.4) |
| 10 | Execute | Orders, fills, or a manual ticket | Per venue (§15) |
| 11 | Manage | Exits | Stops, targets, time stops, catalyst-break, end of day |
| 12 | Review | Review row | Feeds monitoring and the next gate cycle |

### 4.3 Two independent dials

- **Venue** (where it executes): `SIM`, `BROKER_PAPER`, `ADVISORY` (owner executes with real money). §15.
- **Autonomy** (who approves an entry): `MANUAL`, `ASSISTED`, `AUTO`. §14.

`ADVISORY` is always `MANUAL`, because the owner places the order. All other combinations are allowed.

### 4.4 One engine

Backtest, replay, and live trading run the **same** feature, rule, model, risk, and execution-simulation code, driven by a pluggable clock and data source. A separate backtest implementation is not permitted.

## 5. Universe

### 5.1 Eligibility ⟨A-3⟩

A symbol is tradable at time `t` only if all hold at `t`:

1. It is a current S&P 500 constituent (point-in-time membership).
2. It is common stock on its primary listing. Where an issuer has more than one class in the index, only the most liquid class is eligible.
3. It passes the liquidity filter, recomputed on the first session of each month from the prior 20 sessions ⟨Q-17⟩ `[calibrate: G1]`:
   - last close ≥ $10;
   - median daily dollar volume ≥ $50M;
   - median regular-session quoted spread ≤ 5 basis points;
   - 1-minute bar completeness ≥ 99%.
4. It has at least 60 sessions of bar history.
5. It has no unreconciled corporate action (split, spin-off, symbol change, merger closing).

The number of names that pass is not assumed here; it is measured and reported at M1 `[needs-check: count after filters]`.

### 5.2 Membership data

- Point-in-time membership is rebuilt from dated add and remove events and stored with source and as-of date.
- Membership is checked **daily** before the open against two independent sources (see `INTEGRATIONS.md`). A symbol on which the sources disagree is untradable until resolved.
- Removal: the symbol becomes untradable immediately; an open position is closed as a risk exit with reason `index_removal`.
- Backtests use point-in-time membership and the point-in-time liquidity filter, so removed and failed names are included where they belonged.

### 5.3 Context instruments

SPY and the VIX index are context only. Any signal with a context symbol is rejected at stage 0.

## 6. Market data and shared definitions

### 6.1 Required data

| Data | Detail |
|---|---|
| 1-minute bars | Regular session and pre-market from 04:00 ET; consolidated tape ⟨Q-27 ✓⟩ (free tier: `FREE-TIER-PLAN.md` §6); fields `symbol, t_open, o, h, l, c, v, trades, vwap_bar` |
| Quotes | National best bid and offer, at least once per second or at each bar close, for spread |
| Status | Trading halts, resumptions, limit-up/limit-down bands, short-sale-restriction flag |
| Daily bars, corporate actions | Raw prices stored; adjustment factors stored point-in-time and applied on read |
| Index | VIX level, intraday when live |
| Depth of history | Target 5 years, minimum 3 ⟨Q-16⟩ |

5-minute bars are derived from 1-minute bars, never ingested separately.

### 6.2 Time and calendar

- All timestamps are stored in UTC with the source's exchange timestamp, the vendor's receive time when given, and our first-seen time. All rules are evaluated in America/New_York.
- The exchange calendar, **including early-close days**, is pinned and versioned. Each session has `T_open` and `T_close`. Every time in this spec is defined relative to those; clock times shown are for a normal 09:30–16:00 session.
- No signals on closed days.

### 6.3 Data quality

- **Completeness:** each eligible symbol must have a bar for every regular-session minute in which it traded. Completeness below 99% for a symbol-day excludes that symbol-day from features that need it.
- **Cross-feed check:** primary and secondary feeds are compared per bar. A close differing by more than 5 basis points, or volume by more than 20%, on more than 1% of a symbol's bars in a session raises a data-quality alert `[calibrate: G1]`.
- **Bad ticks:** a bar whose range exceeds 10 times the median range of the prior 20 bars with no halt and no matching print on the second feed is quarantined, not used, and logged.
- **First print versus final:** live decisions use data as first received. A nightly job fetches the vendor's final data and stores both. Differences are measured by the signal-parity check (§17 G8).

### 6.4 Shared definitions (frozen per strategy bundle)

| Name | Definition |
|---|---|
| `vwap_session` | Volume-weighted average price from `T_open`, from bars at or before `t`. Pre-market excluded. |
| `RV_d` | Realized variance of a session: sum of squared 5-minute log returns, regular session. |
| `sigma_d` | Forecast daily return standard deviation for the session, from model M3 (§9.5), made at the prior close and updated at the open. |
| `sigma_H(t)` | **The unit for every distance in this spec.** M3's forecast of the dollar standard deviation of the price change from `t` over the next `H` minutes. |
| `ATR_D` | 14-session Wilder average true range on daily bars. Reporting and sanity checks only. |
| `OR5`, `OR15` | High and low of the first 5 and first 15 regular-session minutes. Not defined until those minutes are complete. |
| `rel_vol(t, w)` | Volume in the last `w` minutes divided by the median volume of the same clock window over the prior 20 sessions. Sessions with missing minutes are excluded, never filled. Early-close sessions are excluded for windows after 13:00. |
| `gap_pct` | `(open − prior close) / prior close` on raw prices. |
| `gap_z` | `ln(open / prior close) / sigma_d` using the forecast made at the prior close. |
| `spread_bps` | Time-weighted quoted spread over the last 60 seconds divided by the mid price. |
| `pre_event_range` | High and low of the 15 one-minute bars ending at the event minute. |
| `premarket_high/low` | Extremes of the symbol's 04:00–`T_open` bars that day; null if none. |
| `beta_60` | Slope of daily returns on SPY daily returns over the prior 60 sessions. |
| `breadth(t)` | Share of the tradable universe above its own `vwap_session` at `t`. |
| `cost_ps` | Expected one-way cost per share from model M4 (§9.6). |
| Entry | An opened position. Scale-outs, stops, and targets are exits. |

**Warm-up and nulls.** A value that needs `N` observations is null until `N` exist. A null input makes any rule that reads it false. Nothing is forward-filled or borrowed from another session unless its definition says so.

**Feature registry.** Every input read by a rule, a model, the regime logic, or the risk gate must be a registered feature with an id, definition, inputs, version, and null policy. A rule or model that reads an unregistered input fails Gate 0. This is what "frozen" means in v3: the registry, not a fixed count.

## 7. Event pillars

Four pillars: news, earnings, SEC filings, market-wide releases. Records are immutable; corrections arrive as new records that point at the old one.

### 7.1 Common envelope

```yaml
event_record:
  record_id: string          # deterministic hash of source + source_id + event_time
  pillar: enum               # news | earnings | sec | macro
  event_family: enum | null  # §7.6, set by extraction
  symbol: string | null      # null only for macro and sector items
  event_time: datetime       # the source's own timestamp
  first_seen_at: datetime    # when this system first received it
  available_at: datetime     # when a decision may use it (below)
  source: string
  source_id: string
  url: string | null
  supersedes: string | null  # record_id corrected or updated by this one
  extraction_id: string | null
  catalyst_eligible: bool
  ineligibility_reason: string | null
```

**Availability rule.** Live: `available_at = max(event_time, first_seen_at)`. Backfilled history has no true first-seen time, so `available_at = event_time + allowance(source)`, where the allowance is the 95th-percentile delay measured live for that source `[calibrate: G1]`. Until measured, the allowances are 60 s for EDGAR, 30 s for news, 120 s for earnings data, 5 s for macro releases `[needs-check: measured at M2]`. No record is ever used before its `available_at`.

### 7.2 Earnings

Two halves, both required: the **calendar** (date, before-open or after-close, consensus, status confirmed/expected/unknown, source, as-of) and the **result** (actuals, surprise, guidance change with a verbatim quote, source).

Avoidance rule ⟨Q-23⟩ (replaces v2's two conflicting rules with one):

- On the **last session before a print** (the session of an after-close print, or the session before a before-open print): no new entries in that symbol after 14:00 ET, and any open position in it is closed by `T_close − 30m`.
- A date that is unknown or unconfirmed and could fall within the next 3 sessions makes each of those sessions a "last session before a print".
- A calendar row not refreshed in 5 sessions while its date is within 10 sessions is stale; a stale row is treated as unknown.

Guidance direction is the primary earnings fact. Withdrawn guidance is scored as a cut. A result with no guidance change belongs to a research-only family (§7.6).

### 7.3 SEC filings

EDGAR is the text of record. `event_time` is EDGAR's acceptance timestamp. An 8-K without parsed Item numbers is unusable.

| 8-K Item | Short meaning | Default family |
|---|---|---|
| 1.01 | Material agreement | `CONTRACT_WIN` when economics are stated; else none |
| 1.02 | Agreement terminated | `AGREEMENT_END` |
| 2.02 | Results of operations | Earnings pillar |
| 3.02 | Unregistered equity sale | `DILUTION` |
| 4.02 | Non-reliance on prior financials | `RESTATEMENT` |
| 5.02 | Officer or director change | `EXEC_DEPARTURE` only for CEO or CFO with no named successor |
| 7.01, 8.01 | Reg FD, other events | By content; guidance updates become `GUIDANCE_UPDATE` |
| 5.07, 9.01 | Vote results, exhibits | Never a catalyst alone |

Item glosses are short summaries, not legal definitions `[needs-check: current SEC Form 8-K instructions before coding the parser]`. Unlisted Items are parsed and stored and are ineligible until a gated revision enables them.

Other forms: Form 4 (insider transactions), Schedule 13D/G (ownership), 424B/S-3/FWP (offerings), 10-Q/10-K (only when the filing itself is the news). Routine filings are stored with `catalyst_eligible=false` and a reason; nothing is deleted.

An **insider cluster** is defined as: at least 3 distinct officers or directors reporting open-market purchases within 10 sessions, totalling at least $1M, none under a 10b5-1 plan `[calibrate: G2]`.

### 7.4 News

A news item needs a publisher, a URL or wire id, a timestamp with time zone, and a headline plus body or summary. Missing any of these makes it ineligible.

- De-duplication key: normalized-headline hash, symbol or sector, and a rolling 24-hour window. The first record is canonical; later copies link to it.
- Novelty: `new`, `update` (new facts), or `recap`. Only `new` and material `update` can be catalysts.
- Rumor, opinion, and unsourced items are stored as context and are never catalysts.
- Sentiment may be stored as a feature. It never triggers, sizes, or vetoes a trade.

### 7.5 Market-wide releases

Covered: FOMC decisions, CPI, employment report, PPI, retail sales, ISM manufacturing and services. Tier 1: FOMC, CPI, employment. Tier 2: the rest. Dates and times come from the publishing agencies' own schedules and are never hard-coded.

```yaml
macro_event:   # in addition to the envelope
  name: string
  tier: enum              # tier1 | tier2
  scheduled_at: datetime
  actual_at: datetime | null
  consensus: string | null
  actual: string | null
  surprise_dir: enum | null   # hot | cold | inline | unknown
```

### 7.6 Event families

A family is the unit that is studied, gated, and enabled. **A family is tradable only after its own event study passes Gate G2.**

| Family | Pillar | Direction | Playbook | Starts as |
|---|---|---|---|---|
| `EARN_GUIDE_UP` / `EARN_GUIDE_DOWN` | Earnings | Long / short | PB1 | Candidate |
| `EARN_SURPRISE_ONLY` | Earnings | By surprise sign | — | Research only |
| `GUIDANCE_UPDATE` | SEC / news | By guidance direction | PB2 | Candidate |
| `CONTRACT_WIN` | SEC / news | Long | PB2 | Candidate |
| `AGREEMENT_END` | SEC | Short | PB2 | Candidate |
| `DILUTION` | SEC | Short | PB2 | Candidate |
| `RESTATEMENT` | SEC | Short | PB2 | Candidate |
| `EXEC_DEPARTURE` | SEC / news | Short | PB2 | Candidate |
| `ACTIVIST_STAKE` | SEC | Long | PB2 | Candidate |
| `INSIDER_CLUSTER_BUY` | SEC | Long | PB2 | Candidate |
| `REGULATORY_LEGAL` | News / SEC | By extracted outcome | PB2 | Candidate |
| `MNA` | News / SEC | — | — | Excluded (price pins to deal terms) |
| `ANALYST_ACTION` | News | — | — | Feature only |
| `SECTOR_NEWS` | News | — | — | Feature only |
| `MACRO_RELEASE` | Macro | Market direction after the release | PB3 | Candidate |

Pillar-specific schemas (`news_event`, `earnings_calendar`, `earnings_result`, `sec_filing`) keep the v2 field lists and add the envelope above plus `event_family`, `direction`, and `extraction_id`.

## 8. Event extraction and classification (model M6)

Turning a filing, release, or article into structured fields is the step v2 left undefined. It is specified here as a measured component.

### 8.1 Three tiers

| Tier | Method | Used for |
|---|---|---|
| A — deterministic | Parsers over structured sources | Form type, 8-K Item numbers, EDGAR timestamps, Form 4 XML (role, transaction code, 10b5-1 flag), XBRL facts, vendor actuals and consensus, vendor guidance ranges, macro actuals |
| B — rule-based text | Versioned patterns | Offering size, named successor present, explicit "raises / lowers / withdraws guidance" phrasing |
| C — language model | Schema-constrained extraction | Family, direction, materiality, novelty versus prior records, guidance direction when A and B are silent |

A higher tier never overrides a lower one. Tier C runs only where A and B leave a field unset ⟨Q-18⟩.

### 8.2 Rules for Tier C

1. Output must validate against a fixed JSON schema.
2. Every extracted field carries an **evidence quote** that must appear verbatim in the source document. A field whose quote is not found is discarded.
3. The model is asked only what the document says. It is never asked to predict a price move, a direction of trade, or an outcome.
4. Each output is stored once as an immutable `extraction_record` with document hash, prompt version, schema version, model id, and time. Replays and backtests read the stored record; they never call the model again. Determinism comes from storage, not from sampling settings.
5. A declined, malformed, or low-confidence response is an **abstain**. An abstained event is ineligible and goes to the human review queue (`UI-SPEC.md` §6.4).
6. **Leakage control.** A language model may have seen what happened after a historical document was published. Fields are therefore restricted to document-grounded facts with quotes, and Tier C accuracy on historical documents is compared with accuracy on documents published after the model's training cut-off. A material gap blocks use of Tier C fields in backtests for that family.

### 8.3 Measurement

- A human-labeled **gold set** per family: at least 150 documents to start, growing to 300 ⟨Q-19⟩.
- Gate for a family to be eligible: on the gold set, direction-critical fields (family, direction, guidance direction, dilution flag) reach precision ≥ 0.95 and recall ≥ 0.85; other fields precision ≥ 0.90 `[calibrate: G1]`.
- Any change of prompt, schema, or model id is a new extraction version and must re-pass the gate before its outputs are eligible.
- Live monitoring: a random 5% of extractions plus every abstain is sampled for human review; precision below the gate on a rolling 100 reviewed items suspends that family.

### 8.4 Catalyst-break and conflict detection

A catalyst is **broken** when any of these is recorded after entry: a record that `supersedes` it with a changed direction or materiality; a trading halt in the symbol; an eligible opposite-direction catalyst with quality score ≥ 50. A broken catalyst triggers the catalyst-break exit (§12).

## 9. Quant model layer ⟨A-1⟩

### 9.1 The models

| ID | Model | Question it answers | Used for | If not yet validated |
|---|---|---|---|---|
| M1 | Event-study edge | Does this event family, traded by this rule, have a positive expected result after costs? | Enabling a family (G2); base rates shown on every recommendation | Family stays off |
| M2 | Trade-outcome probability | For this candidate, how likely is the target before the stop, and what is the expected value? | Ranking, minimum-EV filter, size tier | M1 base rates at half risk (§9.9) |
| M3 | Volatility forecast | How far is this stock likely to move over the holding horizon? | `sigma_d`, `sigma_H`: every stop, target, and distance | Benchmark forecast, always available |
| M4 | Transaction cost | What will this fill cost? | `cost_ps`, cost floors, simulated fills | Conservative prior |
| M5 | Market regime | Is today normal, cautious, or no-trade? | Risk multiplier, playbook matrix | Calendar layer plus fixed conservative thresholds |
| M6 | Extraction (§8) | What does this document say? | Event fields | Tiers A and B only |

### 9.2 Rules common to all models

- **Point-in-time datasets.** Each training row uses only data whose `available_at` is at or before the decision time. Each dataset snapshot is hashed.
- **Time-ordered validation only.** Anchored walk-forward by date; no shuffling. All samples from one session sit in the same fold. A one-session embargo separates training from test blocks `[reference: López de Prado, Advances in Financial Machine Learning, 2018 — purged and embargoed cross-validation]`.
- **Fit inside the fold.** Scaling, imputation, and probability calibration are fitted on training data only.
- **Simple first.** A more complex model replaces the baseline only if it is better out of sample by a statistically significant margin.
- **Model card** for every version: purpose, data snapshot, features, method, settings, validation results with intervals, known limits, sign-off.
- **Registry.** Model artifacts are immutable and are part of the strategy bundle hash (§19).
- **Monitoring.** Live results are compared with validation expectations; inputs are checked for drift. Demotion is automatic. Promotion is never automatic.
- **Refit** monthly ⟨Q-22⟩. A refit is a new bundle version. It replaces the current one only if its latest-fold metrics are within tolerance of the current version's.

### 9.3 M1 — event-study edge

- **Sample:** every event of the family in the development set (§17.2), on symbols eligible at that time.
- **Two measurements per event:**
  1. *Raw reaction* — abnormal return from the first tradable bar after `available_at` over 5, 15, 30, 60, 120 minutes and to the close. Abnormal = stock return minus `beta_60` × SPY return, expressed in units of `sigma_H`.
  2. *Traded result* — the outcome in R (§13.3) of the playbook's exact entry, stop, target, and exits after costs, for events where the rule fired.
- **Intervals:** block bootstrap over sessions, 10,000 resamples, so many events on one day count as one cluster.
- **Placebo:** the same rule on matched non-event sessions (same symbol, similar `gap_z` and `rel_vol`, no eligible catalyst within 2 sessions). The mean traded result with a catalyst minus the placebo must have a 90% interval above zero. This tests the premise that the event matters, not just the price pattern.
- **Multiple testing:** all family-by-direction tests declared in the registry are corrected together, false-discovery rate q ≤ 0.10 `[reference: Benjamini & Hochberg, 1995]`.
- **Pass (G2):** at least 100 traded events; 95% interval of the mean traded result above zero after costs; placebo test passed.
- **Output:** a base-rate table per family (count, win rate, average win, average loss, expected value, intervals). It is M2's fallback and is displayed in the UI.

### 9.4 M2 — trade-outcome probability

- **Unit:** one rule-qualified candidate (the first bar of a signal episode, §12.1).
- **Label:** triple barrier `[reference: López de Prado, 2018]` — target first is a win; stop first is a loss; time limit first is a timeout recorded with its realized result.
- **Outputs:** `p_win`, and `EV_R = p_win × W + (1 − p_win) × L`, where `W` is the mean net result of wins and `L` the mean net result of non-wins, both in R, estimated per playbook on the training fold.
- **Features** (at most 25, all registered): `gap_z`; `rel_vol`; distance from VWAP and opening-range width in `sigma_H`; minutes since open; minutes since the catalyst became available; SPY session return in sigma units; `breadth`; regime state; `spread_bps`; `beta_60`; return relative to sector; the five quality-score components (§10); family; earnings surprise size and guidance direction where they apply; pre-event drift; today's `sigma_d` as a percentile of the symbol's own history.
- **Method:** baseline is regularized logistic regression. Challenger is gradient-boosted trees (depth ≤ 3, ≤ 200 trees, monotone constraints where the sign is known in advance), allowed only with at least 2,000 labeled candidates. Selection by out-of-sample log loss. Probability calibration by Platt scaling below 1,000 samples and isotonic regression above.
- **Sample-size rule:** at least 20 events per feature, counting the smaller of wins and non-wins. If not met, features are removed or the playbook stays at level L1.
- **Day weighting:** the total weight of one session is capped at five candidates' worth.
- **Model gate GM2** (all out of sample):
  - Brier skill score against the family base rate above zero, 95% bootstrap lower bound above zero;
  - calibration slope between 0.8 and 1.2, expected calibration error ≤ 0.05;
  - trades kept by the EV filter beat rule-only trades in mean net R (paired session-block bootstrap, p < 0.05);
  - the top third by EV outperforms the bottom third.
- **Use:** minimum `EV_R` of +0.10 after costs `[calibrate: G3]`; ranking when candidates compete for capacity; size tier (§13.2).
- **Demotion:** Brier skill at or below zero over the last 100 scored candidates demotes the playbook to L1 automatically. A feature population-stability index above 0.25 raises an alert.

### 9.5 M3 — volatility forecast

- **Benchmark (always available):** exponentially weighted average of daily `RV_d`, decay 0.94.
- **Model:** HAR-RV `[reference: Corsi, 2009]` — next-session variance regressed on the last session's variance, the 5-session mean, and the 22-session mean, plus the squared overnight gap, an earnings-day flag, and a macro-release-day flag. Fitted pooled by liquidity tercile with symbol-level scaling, and updated at the open with the realized gap.
- **Intraday shape:** the share of a session's variance in each of 78 five-minute buckets, from the trailing 60 sessions, pooled by liquidity tercile. Early-close sessions have their own shape.
- **Result:** `sigma_H(t) = price × sqrt(forecast RV_d × sum of bucket shares in (t, t + H])`.
- **Model gate GM3:** lower QLIKE loss than the benchmark out of sample (Diebold–Mariano p < 0.05); and **coverage** — the realized move over `H` falls within one `sigma_H` in 68% ± 5 points of cases and within two in 95% ± 3. If the model fails, the benchmark is used. If the benchmark's coverage fails, the unit is rescaled before any playbook is tested, because every stop depends on it.

### 9.6 M4 — transaction cost

- **Stage 1 (before the system has its own fills):** one-way cost per share = half the quoted spread + the larger of $0.01 and 0.10 × the one-minute dollar standard deviation. Deliberately conservative `[calibrate: G8]`.
- **Stage 2 (after 100 fills in BROKER_PAPER or ADVISORY):** realized shortfall (fill price against decision price) regressed on spread, short-horizon volatility, time of day, and participation, by liquidity bucket.
- **Participation cap:** an order may not exceed 1% of the median volume of the next five minutes (same clock window, prior 20 sessions).
- **Model gate GM4:** realized mean cost ≤ 1.25 × modeled cost over the latest 100 fills; otherwise refit and repeat the cost stress in G6.

### 9.7 M5 — market regime

Layer 1 is the calendar (§11.1): binding, not fitted. Layer 2 is statistical, using percentiles over the trailing 252 sessions, computed point-in-time `[calibrate: G4]`:

- **AMBER** if any: prior-close VIX at or above its 80th percentile; overnight VIX change at or above the 90th percentile of its changes; SPY `gap_z` beyond ±1.5; `breadth` at `T_open + 15m` at or above 80% or at or below 20%.
- **RED** if any: VIX at or above its 97.5th percentile; SPY down more than 2 × its `sigma_d` from the open; a market-wide circuit breaker; 10% or more of the universe halted at once.

**Model gate GM5:** playbook results and realized volatility must differ between states (Kruskal–Wallis, p < 0.05). A state that does not differ from its neighbour is merged with it; decorative regimes are not kept.

Intraday, the market regime moves only toward caution. Live VIX comes from a real-time index feed ⟨Q-30⟩. Where intraday VIX history is too short at the vendor (`INTEGRATIONS.md` §9), backtests use the prior-close VIX percentile and the SPY-based triggers only, and the gate report says so.

### 9.8 Hypothesis registry, pre-screen, and challenge ⟨A-9⟩

- **Pre-registration.** Before any test, a hypothesis record states: family, direction, rule, parameters and their allowed grid, the metric, the minimum sample, the stopping rule, and a **written prediction** of the result and the reasoning. No run without a record.
- **Grid limits.** At most 5 tunable parameters per playbook and 3 values each.
- **Experiment log.** Every run records its id, bundle hash, data snapshot hash, parameters, and results. The number of runs per hypothesis is the trial count used in G5.
- **Premise pre-screen.** Before intraday build effort is spent on a hypothesis that has a daily-horizon analogue, the analogue is tested on daily bars with point-in-time membership. For PB1: do S&P 500 stocks still move in the direction of the guidance change and surprise from the open of the reaction day through day +5? The result is recorded beside the prediction. It is **advisory**: it sets build priority, and continuing after a failed pre-screen needs a written reason. It never counts as gate evidence, because daily drift and intraday continuation are different claims. It runs on this system's own daily data; no third-party hosted tool is used ⟨Q-47 ✓⟩ (`INTEGRATIONS.md` §10).
- **Challenge review.** Before the sealed test (G7), a reviewer who did not build the playbook — a second person, or a language model given the gate report and asked for its strongest objections first — writes objections. Each is answered in writing with evidence. An unanswered material objection blocks G7.

### 9.9 Operating levels

| Level | Condition | Behaviour |
|---|---|---|
| L0 Research | Family or playbook has not passed G2–G7 | Studies only; nothing offered for execution |
| L1 Rules + base rates | Playbook passed its gates on M1 base rates; M2 not promoted, or demoted | Expected value shown from base rates; risk multiplier 0.5 |
| L2 Rules + model | M2 promoted for this playbook | Ranked by `EV_R`; size tiers up to 1.0 |

The level is shown on every recommendation.

## 10. Catalyst Quality Score

A deterministic 0–100 score. Its jobs are eligibility, explanation, and supplying five features to M2. It is not a predictor.

```text
Score = clamp(0, 100, 100 × (0.30·S + 0.25·R + 0.15·N + 0.15·C + 0.15·G))
```

The weights are starting priors `[calibrate: G3]`. They are re-estimated from outcomes during M2 work and replace the priors only if they improve out-of-sample log loss.

| Component | 1.0 | Middle values | 0.0 (ineligible unless noted) |
|---|---|---|---|
| S — source | EDGAR filing or agency release | 0.8 company IR release · 0.6 named wire with timestamp · 0.4 single reputable outlet · 0.2 aggregator | Unsourced or undated |
| R — recency (signal time − `available_at`) | ≤ 30 min | 0.8 ≤ 120 min · 0.6 later the same session · 0.4 overnight under next-open rules | Older |
| N — novelty | New | 0.6 material update | Recap or duplicate |
| C — corroboration | Two independent primaries agree | 0.6 one filed or agency primary alone, or one primary plus an independent secondary · 0.3 one non-primary source, internally consistent | Conflicting reports (eligible, scores 0) |
| G — clarity | Guidance change with quote, or economics with figures | 0.7 clear direction without figures, or a clear macro surprise with figures · 0.3 mixed | No directional content (eligible, scores 0) |

Rules:

- **Freshness (binding).** Intraday company catalyst: the same session. Overnight catalyst: the next session, entries in its first 60 minutes only. Earnings result: the next full session only. Macro release: the same session, PB3 only. Anything older is ineligible.
- **Minimums.** PB1 55. PB2 60 intraday, 50 next-open. PB3 45. A single non-primary source is capped at 60. The regime does not change minimums; it acts through the risk multiplier.
- **Primary catalyst.** When several eligible catalysts attach, the highest score is primary and the others feed C.
- **Conflict.** An eligible opposite-direction catalyst with score ≥ 50 in the same session means no trade (`catalyst_conflict`), in every playbook.
- **Logging.** Each score stores its component values, record ids, and rubric rows. A score without its breakdown is invalid.

Worked example (illustrative, not a real event): an 8-K Item 1.01 accepted at 10:03, an IR release at 10:05 confirming the contract with figures, signal at 10:20. S 1.0, R 1.0, N 1.0, C 1.0, G 1.0 → **100**. With the filing alone, C is 0.6 → 100 × (0.30 + 0.25 + 0.15 + 0.09 + 0.15) = **94**.

## 11. Market regime and system health

These are two separate things. The regime is about the market and only ratchets toward caution within a session. Health is about this system's data and infrastructure and can recover.

### 11.1 Market regime

States: GREEN, AMBER, RED. Proposed in the pre-market brief (§16), re-evaluated after each release and at every bar.

Calendar layer:

- A session with a tier-1 or tier-2 release is at least AMBER.
- **Release blackout:** no new entries from 15 minutes before to 15 minutes after a scheduled release inside the session (a 10:00 release blocks 09:45–10:15).
- **Pre-open releases (08:30):** no entries before `T_open + 15m` that day. The owner's original rule — no new positions in the 15 minutes before an 08:30 release — holds by construction, because the system never enters pre-market. It becomes an active rule if pre-market entries are ever enabled.
- **FOMC decision days** ⟨Q-24⟩: entries end at 12:00 ET; all positions are flat by 13:45; no entries for the rest of the session.

Statistical layer: §9.7.

| Regime | PB1 | PB2 | PB3 | Risk multiplier |
|---|---|---|---|---|
| GREEN | Allowed | Allowed | Not applicable (needs a release day) | 1.0 |
| AMBER | Allowed | Allowed | Allowed | PB1, PB2: 0.5 · PB3: 1.0 |
| RED | Blocked | Blocked | Blocked | 0 |

Daily Picks follow PB1's column: allowed in GREEN at 1.0 and AMBER at 0.5, blocked in RED (`ALGORITHMS.md` §22).

On a downgrade to RED: no new entries; open positions exit at market in automated venues; ADVISORY receives an urgent exit instruction.

### 11.2 System health

States: HEALTHY, DEGRADED, DOWN, RECOVERING.

| Trigger | Result |
|---|---|
| A symbol has no bar within 75 s of a minute close in which the other feed shows trades | That symbol is stale: no entries in it |
| Primary feed stale for more than 20% of the universe, or SPY stale for more than 120 s | DEGRADED; fail over to the secondary feed within 30 s; no new entries |
| Both feeds stale for more than 120 s | DOWN; no entries; exits per §15; top-level alert |
| Clock skew above 250 ms, or queue or database lag above 5 s | DEGRADED; no new entries |
| EDGAR unreachable for more than 5 minutes | Filing-based families paused; others continue |
| News or earnings feed down | Those families paused; others continue |
| Model service unavailable | L1 fallback or pause, per configuration |
| Process restart | RECOVERING; no entries until reconciliation completes (§20.3) |

Recovery to HEALTHY is automatic after ten consecutive healthy minutes and is logged. A failed probe never changes the market regime.

## 12. Playbooks

Three hypotheses ⟨Q-20⟩. None is offered for execution until its families pass G2 and the playbook passes G3–G7.

### 12.1 Common rules

1. Rules are evaluated at each 1-minute bar close.
2. **Signal episode:** begins at the first bar where the whole rule is true and ends when it becomes false or the window ends. One recommendation per episode. A recommendation blocked by the risk gate is re-gated at each bar while its episode lasts.
3. **Entry band:** the entry reference `entry_ref` is the signal bar's close. The order's limit is `entry_limit = entry_ref + max_chase` for longs and `entry_ref − max_chase` for shorts, where `max_chase = 0.25 × stop_dist`. No fill is allowed at a worse price. **Validity:** 5 minutes for PB1 and PB3, 3 minutes for PB2, never past the playbook window.
4. **Stop distance:** `stop_dist = clip(structural distance, 0.5 × sigma_H, 1.5 × sigma_H)` `[calibrate: G3]`. A structural distance beyond the upper bound means no trade (`stop_too_wide`). One inside the lower bound is widened to the bound, never tightened. A `stop_dist` below 8 × `cost_ps` means no trade (`cost_dominates`). The stop level is `entry_ref − stop_dist` for longs and `entry_ref + stop_dist` for shorts.
5. **Planning at the limit:** `risk_dist = |entry_limit − stop| = 1.25 × stop_dist`. Every target and trail is a multiple of `risk_dist` measured from `entry_limit`, and sizing uses `risk_dist` (§13.2). Stop and targets are fixed when the recommendation is created, so a better fill can only improve the trade. After entry a stop never moves away from price.
6. One position per symbol. One stop-out per symbol per session. No adding to a position.
7. No entry: before `T_open + 5m`; after `T_close − 30m`; while the symbol is halted, stale, or at a limit band; when `spread_bps` is above 8 `[calibrate: G3]`; for shorts, while a short-sale restriction is active on the symbol `[needs-check: Regulation SHO Rule 201 mechanics]`.
8. Earnings avoidance (§7.2), release blackouts and the regime matrix (§11.1), and the conflict rule (§10) apply to every playbook.
9. The EV filter (§9.4) applies at L1 (base-rate EV) and L2.
10. Every position also has: catalyst-break exit (§8.4), regime exit, a time stop, and the end-of-day exit (§16).
11. **Automatic suspension:** a playbook whose rolling 40-trade mean result has a 90% interval entirely below zero is suspended until reviewed. The interval is the mean ± 1.645 × the standard deviation ÷ √40 of the last 40 closed trades' results in R.

### 12.2 PB1 — post-earnings continuation

**One sentence:** the session after earnings, trade continuation in the direction of the guidance change when the stock gaps that way and breaks its 15-minute opening range on volume, above VWAP for longs and below for shorts.

**Basis:** post-earnings drift is documented at daily horizon `[reference: Bernard & Thomas, 1989]`. Whether it shows up intraday in today's large caps is what is being tested, and the daily premise is pre-screened first (§9.8).

**Catalyst:** `EARN_GUIDE_UP` (long) or `EARN_GUIDE_DOWN` (short), available between the prior close and today's open; score ≥ 55.

**Window:** `T_open + 15m` to `T_open + 120m` (09:45–11:30). Horizon `H` = 180 minutes.

**Rule (all true):**

1. `gap_pct` of at least 2.0% in size and `gap_z` of at least 1.0 in size, both in the catalyst direction.
2. Close beyond the `OR15` extreme in that direction.
3. Close on the correct side of `vwap_session` on the signal bar and the two bars before it.
4. `rel_vol(t, 5)` ≥ 1.5.
5. SPY's session return is not against the trade by more than 0.5 × SPY's `sigma_d`.
6. Distance from `vwap_session` ≤ 1.5 × `sigma_H`.

**Structural stop:** the `OR15` midpoint, less 0.1 × `sigma_H` for longs (mirrored for shorts).

**Exits:** at 1.5 × `risk_dist` beyond `entry_limit`, close half and move the stop on the rest to the fill price. The rest trails 1.0 × `risk_dist` behind the best price, or exits on a 5-minute close through VWAP, or at `T_close − 30m`.

| Parameter | Default | Registered grid |
|---|---|---|
| Minimum gap | 2.0% | 1.5%, 2.0%, 3.0% |
| Relative volume | 1.5 | 1.25, 1.5, 2.0 |
| First target | 1.5 × `risk_dist` | 1.0, 1.5, 2.0 |
| Window end | open + 120m | +90m, +120m, +180m |

### 12.3 PB2 — fresh-catalyst breakout

**One sentence:** trade the first volume-confirmed break of the pre-event range in the direction of a fresh company catalyst.

**Catalyst:** any enabled PB2 family (§7.6). *Intraday variant:* available during this session, score ≥ 60. *Next-open variant:* available after the prior close, score ≥ 50.

**Window:** intraday `T_open + 5m` to `T_close − 60m` (09:35–15:00); next-open `T_open + 15m` to `T_open + 60m` (09:45–10:30). Horizon `H` = 90 minutes.

**Rule, intraday variant (all true):**

1. Catalyst age ≤ 120 minutes.
2. Close beyond the `pre_event_range` extreme in the catalyst direction.
3. `rel_vol(t, 5)` ≥ 2.0, and signal-bar volume ≥ 1.5 × the average bar volume of the pre-event window.
4. Signal-bar true range ≤ 0.75 × `sigma_H` (an orderly tape) `[calibrate: G3]`.

**Next-open variant:** rule 2 uses `OR15`; rule 3 uses relative volume only; rule 1 does not apply.

**Structural stop:** the far side of the range used in rule 2, plus 0.1 × `sigma_H`.

**Exits:** full exit at 1.5 × `risk_dist` beyond `entry_limit`; time stop 90 minutes after entry.

| Parameter | Default | Registered grid |
|---|---|---|
| Relative volume | 2.0 | 1.5, 2.0, 3.0 |
| Maximum catalyst age | 120 min | 60, 120 |
| Target | 1.5 × `risk_dist` | 1.5, 2.0 |
| Range guard | 0.75 × `sigma_H` | 0.5, 0.75, 1.0 |

### 12.4 PB3 — macro-day range break with market confirmation

**One sentence:** on a macro-release day, once the release has settled, trade an opening-range break in a liquid stock when SPY has broken its own range the same way and held.

**Catalyst:** a `MACRO_RELEASE` with `actual_at` today; score ≥ 45; regime AMBER.

**Window:** from the later of `T_open + 15m` and release + 15 minutes, to `T_close − 120m` (14:00). Horizon `H` = 120 minutes. The FOMC rule (§11.1) applies.

**Rule (all true):**

1. A SPY 1-minute close beyond SPY's `OR15` extreme, and the next bar also closes beyond it.
2. The stock's close is beyond its own `OR15` extreme on the same side.
3. `rel_vol(t, 5)` ≥ 1.25.
4. Distance from `vwap_session` ≤ 1.5 × `sigma_H`.
5. No earnings result in the symbol today and no eligible opposite-direction company catalyst.

**Selection:** when several stocks qualify in the same minute, rank by `EV_R` at L2, or by `rel_vol` × `beta_60` at L1. At most 2 PB3 positions are open at once; they are one market bet.

**Structural stop:** the stock's `OR15` midpoint, less 0.1 × `sigma_H` for longs (mirrored for shorts).

**Exits:** full exit at 1.5 × `risk_dist` beyond `entry_limit`; a 5-minute SPY close back inside its `OR15` exits at once; time stop 120 minutes after entry.

| Parameter | Default | Registered grid |
|---|---|---|
| Relative volume | 1.25 | 1.0, 1.25, 1.5 |
| Extension limit | 1.5 × `sigma_H` | 1.0, 1.5, 2.0 |
| Target | 1.5 × `risk_dist` | 1.5, 2.0 |

### 12.5 Changing a rule

Any change to a threshold, window, or exit is a new rule version. It needs a hypothesis record with a written prediction (§9.8) and re-enters at Gate 0. There is no other route to a fourth playbook or a variant.

## 13. Risk, sizing, and breakers ⟨A-2⟩ ⟨A-5⟩

### 13.1 Limits at $100,000

| Limit | Value | Origin | On breach |
|---|---|---|---|
| Equity basis | $100,000, re-based each session from that venue ledger's prior-close equity ⟨Q-04⟩ | A-5 | — |
| Risk ceiling per trade | 0.5% = $500 ⟨Q-08⟩ | Carried from v2 | Size reduced |
| Position cap | 25% = $25,000 | A-2 | Size clipped |
| Total gross exposure | 100% = $100,000 | A-2 | `exposure_cap` |
| Open planned risk | 1.5% = $1,500 ⟨Q-08⟩ | New | `heat_cap` |
| Open positions | 4 ⟨Q-09⟩ | Follows from A-2 | `capacity_block` |
| Entries per session | 5; the 4th and 5th only while the session's result is ≥ 0 ⟨Q-10⟩ | Carried, simplified | `entry_cap` |
| Concentration | At most 2 open per GICS sector and 1 per industry group; two symbols with 60-session return correlation above 0.8 count as one group ⟨Q-14⟩ | New | `correlation_block` |
| Net market exposure | Sum of signed notional × `beta_60` within ±75% of equity ⟨Q-14⟩ | New | `beta_cap` |
| Per-symbol session loss | −1% = −$1,000 | Carried | Flatten the symbol; no re-entry today |
| Daily loss halt | −2% = −$2,000, realized plus unrealized ⟨Q-11⟩ | Carried | Flatten all; lock (`daily_halt`) |
| Loss streak | 3 consecutive losing closed trades in a session ⟨Q-11⟩ | New | Lock (`loss_streak`) |
| Daily profit lock | +1.5% = +$1,500 ⟨Q-12⟩ | Carried, same % as v2 | Flatten; lock (`profit_lock`) |
| Give-back guard | Arms at +1.0% (+$1,000); floor at peak − 0.5% ($500) ⟨Q-12⟩ | Carried, same % as v2 | Flatten; lock (`giveback_stop`) |
| Weekly breaker | Rolling 5 sessions ≤ −4% = −$4,000 ⟨Q-13⟩ | Carried | §13.4 |
| 20-session breaker | Rolling 20 sessions ≤ −8% = −$8,000 ⟨Q-13⟩ | Carried | §13.4 |
| Minimum trade | Planned risk below 0.05% = $50 | New | Skip (`size_too_small`) |
| Overnight | Forbidden | Carried | Hard-flat check (§16) |

### 13.2 Sizing

```text
risk_budget    = equity × 0.005 × regime_mult × level_mult × ramp_mult
  regime_mult  : per the §11.1 table
  level_mult   : L1 → 0.5
                 L2 → 1.0 if EV_R ≥ +0.30 | 0.75 if +0.15 ≤ EV_R < +0.30 | 0.5 if EV_min ≤ EV_R < +0.15
  ramp_mult    : 1.0, except during the real-money ramp (§17.6): 0.25 → 0.5 → 1.0

risk_dist      = |entry_limit − stop|            # 1.25 × stop_dist, §12.1 rule 5
per_share_risk = risk_dist + 2 × cost_ps

shares = min(
    floor(risk_budget / per_share_risk),                              # risk
    floor(equity × 0.25 / entry_limit),                               # position cap
    floor((equity − open_gross_notional) / entry_limit),              # total exposure
    floor((equity × 0.015 − open_planned_risk) / per_share_risk),     # open risk
    participation cap from §9.6 )

if shares × per_share_risk < equity × 0.0005  →  no trade (size_too_small)
```

Whole shares only. Everything is priced at `entry_limit`, the worst fill allowed, so the planned risk is a ceiling on the real one (a gap through the stop excepted). Costs enter through `cost_ps`. A stop is never padded or moved to make a size fit.

### 13.3 The risk unit, and what $500 really means

`R_trade = shares × per_share_risk` is the planned loss of that trade including costs. Every R multiple for a trade is in that trade's own `R_trade`.

Worked example (a long). `entry_ref` = $200.00; `sigma_H` = $2.40; structural distance $1.00, which is inside the lower bound of 0.5 × $2.40 = $1.20, so `stop_dist` = $1.20 and the stop is $198.80. `cost_ps` = $0.02, and 8 × $0.02 = $0.16 is below $1.20, so the cost floor passes. `max_chase` = 0.25 × $1.20 = $0.30, so `entry_limit` = $200.30 and `risk_dist` = $1.50. `per_share_risk` = $1.50 + $0.04 = $1.54. GREEN, L2 top tier: `risk_budget` = $500.

- Risk: floor(500 / 1.54) = 324 shares.
- Position cap: floor(25,000 / 200.30) = 124 shares.
- Result: **124 shares, $24,837.20 notional at the limit, `R_trade` = 124 × $1.54 = $190.96 (0.191% of equity)**. Target = $200.30 + 1.5 × $1.50 = $202.55, which is $279.00 before exit costs.

**Read this plainly:** with no leverage and a 25% position cap (A-2), the position cap sets the size on most trades. The $500 ceiling is reached only when the risk distance is at least 2% of the price ($500 ÷ $25,000). Planned risk per trade is expected to fall mostly between about $75 and $475 `[needs-check: this is an estimate; the real distribution is measured at G3]`. It follows that the dollar breakers in §13.1 may rarely bind at these sizes. That is why §13.1 adds a loss-streak breaker and §13.5 requires breakers to be calibrated against the measured distribution.

### 13.4 Breaker behaviour

- Breakers are evaluated on the venue ledger's marked result at every bar close and every fill. The first to trip wins.
- "Flatten" means market exits in SIM and BROKER_PAPER, and an urgent exit instruction in ADVISORY. The lock applies in every venue.
- Daily halt, loss streak, profit lock, give-back: locked until the next session's pre-market. They cannot be cleared the same day.
- **Weekly breaker:** sit out the next 2 sessions, then trade at half risk until the rolling 5-session result is above −2%. Sat-out sessions count as sessions with a zero result.
- **20-session breaker:** all playbooks suspended until a written review is recorded and at least one playbook re-passes the forward test (G8).
- Three daily halts in 10 sessions, or two weekly breakers in 20 sessions: the same suspension.
- **Kill switch:** the owner can trigger it at any time. It flattens and locks. Only the owner clears it, with a written reason.
- The UI shows each breaker's state, its tripping value, and its exact unlock condition.

### 13.5 Calibration and ablation (required before promotion)

- **Breaker calibration report (G4):** how often each breaker tripped in the walk-forward results. A breaker that never tripped is tightened to the more conservative of its §13.1 value and the 2.5th percentile of the matching simulated result distribution.
- **Lock ablation (G4):** results with and without the profit lock and the give-back guard, showing their effect on expectancy, drawdown, and variance. Whether they stay on is the owner's decision ⟨Q-12⟩, made with that report in hand.

### 13.6 What the risk gate never does

It never averages down, widens or removes a stop, overrides the regime, a blackout, or earnings avoidance, or sizes by conviction, sentiment, or language-model output.

## 14. Autonomy: who approves an entry ⟨A-6⟩

### 14.1 Modes

| Mode | Entry approval |
|---|---|
| `MANUAL` | A person approves each recommendation |
| `ASSISTED` | Approved automatically when a short veto window ends, unless the person vetoes |
| `AUTO` | Approved by policy at once; the person can pause or kill at any time |

### 14.2 Where the mode is set

The most specific setting wins: global default, then venue, then playbook. After that, **escalators** apply. An escalator can only make the mode stricter (AUTO → ASSISTED → MANUAL), never looser.

One escalator is fixed: the ADVISORY venue is always MANUAL.

The rest are optional and each can be switched on or off per venue ⟨Q-31⟩. They are provisionally **off**, so that an automated paper venue really is automated:

- Regime AMBER → at least ASSISTED.
- First 20 trades of a new strategy bundle → MANUAL.
- After 2 consecutive losses in the session → MANUAL for the rest of it.
- Planned risk above 0.4% of equity → at least ASSISTED.
- Playbook at level L1 → at least ASSISTED.

An escalator that moves a trade from AUTO to a stricter mode also moves its evidence into the `human` latency class (§14.8).

Provisional starting modes ⟨Q-31⟩: SIM `AUTO`, BROKER_PAPER `AUTO`, ADVISORY `MANUAL`.

### 14.3 The ASSISTED veto window

20 seconds by default ⟨Q-31⟩. It must end before the recommendation's validity ends and is shown as a countdown. No veto leads to re-validation (§14.4) and then execution. A veto sets the status to `vetoed`.

### 14.4 Re-validation at approval (every mode)

At the instant of approval, whoever or whatever approves, the system re-checks:

1. Rule invariants: price inside the entry band, the correct side of VWAP, the breakout level not lost.
2. The catalyst is still eligible, unbroken, and unconflicted.
3. The full risk gate re-run, with size recomputed at the entry limit (`ALGORITHMS.md` §14, step 5).
4. Health is HEALTHY and the symbol's data is fresh.
5. The time is inside the window and the validity.

Any failure sets `expired` or `blocked` with the reason. The age of a recommendation never approves, dismisses, or extends anything.

### 14.5 Exits

In SIM and BROKER_PAPER, exits never wait for approval. In ADVISORY they are instructions that need acknowledgement (§15.4).

### 14.6 Pre-market confirmation

Per venue, `required` or `auto` ⟨Q-32⟩. ADVISORY is always `required`. If confirmation is required and has not been given by `T_open − 15m`, the venue stays in `AWAITING_CONFIRM` with no entries until it is given. The system never begins trading by default.

### 14.7 Controls and record

Pause entries (exits continue to be managed), resume, and the kill switch (§13.4). Every mode change is audit-logged and affects new recommendations only. Each recommendation stores the mode in force, the escalators that applied, and the approver (`user:<id>`, `policy:auto`, or `policy:assisted-timeout`).

### 14.8 Evidence is specific to the mode

Human approval adds delay, and delay changes fills. A playbook is promoted for a **latency class**: `instant` (AUTO) or `human` (MANUAL and ASSISTED). Passing in one class is not evidence for the other (§17.3 G6 and G8).

## 15. Execution venues

### 15.1 The venues

| Venue | What executes | Ledger |
|---|---|---|
| `SIM` | The internal fill model (§15.2) | Simulated account |
| `BROKER_PAPER` | A broker's paper endpoint (§15.3) | Paper account, reconciled |
| `ADVISORY` | The owner, with real money, at their own broker (§15.4) | Real fills as captured |

Automated live order routing is not a venue in this spec ⟨Q-01 ✓⟩. It is planned as a separate project after v1.0. The venue adapter is where it would attach, and the live-host build guard (§15.3) stays in force until then.

### 15.2 SIM fill model (also the backtest fill model)

- **Entry:** a marketable limit at the edge of the entry band. It fills at the next bar's open plus `cost_ps` if that open is inside the band. Otherwise it rests at the band limit and fills only if a later bar within the validity trades through the limit by at least one tick. Otherwise the status is `unfilled`.
- **Stop:** triggers when a bar trades at or through the stop. The fill is the worse of the stop price and that bar's open, less `cost_ps`. A gap through the stop fills at the open, not at the stop.
- **Target:** a limit. It fills at the limit only when a bar trades through it by at least one tick. No price improvement.
- **Same bar reaches both stop and target:** the stop is assumed first.
- **Market exits** (time stop, end of day, regime, catalyst-break, breaker): the next bar's open less `cost_ps`.
- **Halts:** no fills during a halt. Stops and market exits fill at the reopening print less `cost_ps`.
- **Size:** capped by participation (§9.6); any remainder is cancelled.
- No midpoint fills. No zero-cost fills.

### 15.3 BROKER_PAPER

- Orders go only to the broker's paper endpoint: a marketable-limit entry with attached stop and target where the broker supports bracket orders.
- The paper host is on an allow-list. A scan fails the build if any live trading host or live key appears in code or configuration.
- Positions, orders, and fills are reconciled against the internal ledger every minute and at the close. A mismatch pauses entries and opens an incident.
- A broker's paper simulation has its own limits (`INTEGRATIONS.md` §7). Its fills are compared with SIM shadow fills.

### 15.4 ADVISORY — the owner executes with real money ⟨A-7⟩

Locked until G9 passes (§17.6).

1. **Recommendation** arrives with an alert (`UI-SPEC.md` §8).
2. **Approve** shows an **order ticket**: symbol, side, shares, limit price, stop price, target price, time limit, laid out for copying. The ticket specifies a **bracket order** at the broker — entry with attached stop and target ⟨Q-34⟩. A broker-side stop is the only protection that still works if this system or the owner is offline.
3. **Fill capture:** one tap for "filled as ticketed", or entry of the actual price and shares, or automatic capture through a read-only broker connection where the owner's broker supports one ⟨Q-02⟩. A ticket not confirmed inside its validity becomes `expired`, and the owner is told to cancel any resting order.
4. **Management:** the position is tracked on the ADVISORY ledger at the real fill. The system issues **exit instructions** (move stop, take partial, time stop, catalyst-break, regime, breaker, end of day). Each needs an acknowledgement and a fill capture. Unacknowledged urgent instructions escalate.
5. **Attended windows** ⟨Q-21⟩: ADVISORY recommendations are produced only during hours the owner has marked as attended.
6. **Shadow book:** every recommendation that passes the risk gate is also filled in SIM, whether or not it was approved. This measures the execution gap between real and simulated fills, and the value added or lost by the owner's approvals and dismissals.

### 15.5 What no venue does

No venue holds live-trading credentials. No component can place, modify, or cancel a live order.

## 16. Session timeline

Times are relative to `T_open` and `T_close`. Clock times are for a normal session. On early-close days every relative time shifts with the close, and a window that would be empty simply does not open. End-of-day buffers are provisional ⟨Q-15⟩.

| When | Normal day (ET) | What happens |
|---|---|---|
| Pre-market job | 07:00 | Overnight filings, earnings, and news swept and extracted; calendars refreshed; universe checked; bundle and config loaded and hash-verified; model freshness checked |
| Pre-market brief | 08:00 | Proposed regime with reasons, today's releases and blackouts, avoidance list, overnight catalysts, readiness. Alert sent |
| After an 08:30 release | 08:45 | Regime re-evaluated |
| Confirmation deadline | `T_open − 15m` (09:15) | Per §14.6 |
| Open | `T_open` (09:30) | Opening ranges form. No entries |
| | `T_open + 5m` (09:35) | PB2 intraday entries may begin |
| | `T_open + 15m` (09:45) | `OR15` complete. PB1, PB2 next-open, PB3 may begin |
| | `T_open + 60m` (10:30) | PB2 next-open window ends |
| | `T_open + 120m` (11:30) | PB1 window ends |
| FOMC days only | 12:00 and 13:45 | Entries end; then all flat |
| Earnings-avoidance cut-off | 14:00, or `T_close − 120m` if earlier | §7.2 |
| | `T_close − 120m` (14:00) | PB3 window ends |
| | `T_close − 60m` (15:00) | PB2 window ends |
| Exits only | `T_close − 30m` (15:30) | No entries. PB1 remainder time stop |
| End-of-day exit | `T_close − 15m` (15:45) | Every remaining position gets a market exit, or an urgent instruction in ADVISORY |
| Hard-flat check | `T_close − 5m` (15:55) | A residual automated position is flattened, an incident is opened, and that venue's entries are blocked next session until it is resolved. A residual ADVISORY position raises the top alert level |
| After the close | — | Ledger reconciliation, review rows, nightly data reconcile, signal-parity replay, model monitoring, backups, next-day calendars |

**Pre-market checklist.** All must pass for a venue to leave its waiting state. Failures are named in the brief.

1. Both market-data feeds healthy; clock in sync.
2. Exchange, earnings, and macro calendars refreshed within 24 hours.
3. Universe cross-check passed.
4. Prior session's ledger reconciled and no open incident. The journal review is a reminder, not a block.
5. Breaker states evaluated and shown.
6. Strategy bundle and runtime config loaded, hashes matching the promoted versions.
7. Models inside their freshness limits.
8. ADVISORY only: an alert-channel test delivered and acknowledged.

EDGAR or a news feed being down pauses those families (§11.2). It does not fail the checklist.

## 17. Validation and promotion gates

### 17.1 Default REJECT

A playbook, family, model, or parameter is rejected unless it passes every gate in order. Skipping a gate, tuning on sealed data, or promoting on a good-looking chart is a rejection.

### 17.2 Data partitions

- **Development set:** the first 80% of history by date. All fitting, tuning, and walk-forward testing happen here.
- **Sealed set:** the final 20%. Used once per playbook lineage, at G7. A revised playbook cannot reuse it; its sealed data is whatever has accrued since, plus its forward test.
- **Walk-forward:** anchored. The first training window is the first 40% of history. Four test folds of 10% each follow (40–50, 50–60, 60–70, 70–80), each trained on everything before it. "WF-OOS" means those four test folds joined.

### 17.3 The gates

| Gate | Question | Pass requires |
|---|---|---|
| G0 | Is it specified and registered? | Hypothesis record with written prediction (§9.8); exact rule; every input a registered feature; invalidation, target, exits, window, score minimum, and regime entry all set |
| G1 | Is the data sound? | Point-in-time membership and availability verified; bar completeness ≥ 99%; a planted future timestamp fails the run; replay identical; extraction gate (§8.3) passed for the families involved |
| G2 | Does the event matter? | §9.3, per family. Failed families are excluded; the playbook continues with the rest |
| G3 | Does it make money out of sample, after costs? | On WF-OOS: trade count at or above the minimum (§17.4); mean result above zero with its 95% session-block bootstrap interval above zero; profit factor ≥ 1.3; maximum drawdown ≤ 8% of equity; worst 20-trade run no worse than −8 × the average `R_trade` |
| G4 | Is it stable and spread out? | At least 3 of 4 folds with profit factor ≥ 1.0 and none below 0.8; no symbol above 15% of net profit; no session above 10%; any regime slice with 50 or more trades and profit factor below 1.0 is removed from the matrix; GM5 regime validation (§9.7); breaker calibration and lock ablation reports (§13.5) |
| G5 | Is it overfitted? | Deflated Sharpe ratio ≥ 0.95 using the logged trial count `[reference: Bailey & López de Prado, 2014]`; probability of backtest overfitting ≤ 0.25 `[reference: Bailey, Borwein, López de Prado & Zhu, 2017]`; one grid step either side of each parameter is still net positive (a plateau, not a spike) |
| G6 | Does it survive stress? | Costs doubled → net above zero. Entry delayed one bar → net above zero. For the `human` latency class: entry at signal time plus a sampled decision delay, taken only if still valid → net above zero and profit factor ≥ 1.15. Shock-day test passed (§17.5) |
| G7 | Does it hold on data never touched? | Challenge review answered (§9.8). Then one run on the sealed set: net above zero; profit factor ≥ 1.15; mean result inside G3's 90% bootstrap interval |
| G8 | Does it hold live? | Forward test on live data in the target venue and latency class: at least 20 sessions and 30 trades (60 sessions without 30 trades fails as `insufficient`); zero spec violations (§17.8); signal parity ≥ 99.5% against next-day replay on final data; net ≥ 0; mean result inside G3's 90% interval; in BROKER_PAPER, realized cost ≤ 1.25 × modeled (GM4) |
| G9 | Is it ready for real money? | §17.6 |

The G5 thresholds follow common practice `[needs-check: confirm both thresholds against the cited papers before G5 is coded]`.

### 17.4 Minimum trades

`n ≥ ((1.645 + 0.842) × s / d)²`, where `s` is the standard deviation of per-trade results in R and `d` is the smallest mean result worth trading (one-sided 5% test, 80% power). With `s` = 1.25: 300 trades can detect `d` of about 0.18 R, and about 430 are needed for 0.15 R. `s` is measured from the data, not assumed.

Floors: 300 WF-OOS trades per playbook, and 100 traded events per family (G2). A playbook that cannot reach its floor stays in research. A floor is never lowered to make something pass.

### 17.5 Shock-day test ⟨A-9⟩

- **Shock set** = (a) the top 1% of sessions in the available history by absolute SPY return, by VIX change, and by count of universe halts; plus (b) a dated registry of market-moving events — war onsets, tariff announcements, oil shocks, emergency central-bank actions — compiled from the public record `[needs-check: registry compiled and sourced at M3]`.
- **Reported per playbook:** results on shock sessions against all others; when the regime turned AMBER or RED relative to the move; the worst session.
- **Pass:** on every shock session the simulated loss stayed within the daily halt plus one maximum-risk trade, and nothing was carried past the hard-flat check. Results on shock days need not be positive. They must be reported.
- **Limit:** intraday history covers only the last 3–5 years. For older shocks only the regime logic can be checked, on daily bars, and the report says so.

### 17.6 G9 — real-money readiness

Prerequisites, all required:

1. G8 passed in BROKER_PAPER in the `human` latency class (or in SIM if no paper broker is chosen ⟨Q-02⟩).
2. A 20-session **shadow-advisory** period: the owner approves in MANUAL on paper under real conditions. This produces a measured decision-delay distribution.
3. The G6 human-latency stress re-run with that measured distribution, and passed.
4. Reliability drills passed (§20.6) and alert channels tested.
5. Every question marked "needed for real money" in `QUESTIONS.md` answered.
6. Owner sign-off recorded.

**Ramp.** `ramp_mult` is 0.25 for the first 20 sessions and 30 trades, 0.5 for the next 20 sessions, then 1.0. A step up requires the mean gap between real and shadow results to be within ±0.15 R per trade and no breaker rule bypassed. A breach steps back one level.

On free data the owner has allowed real-money use with warnings ⟨A-12⟩. The extra conditions, including a lower ramp ceiling, are in `FREE-TIER-PLAN.md` §8.

### 17.7 Re-validation and rejection ⟨A-9⟩

- **Scheduled re-test:** each promoted playbook re-runs G3–G6 every quarter on history extended with the new data. A failure suspends it pending review. This is in addition to continuous monitoring (§9.2) and automatic suspension (§12.1, rule 11).
- Rejections are kept with their numbers and the failing gate. Nothing rejected is deleted.
- A revision re-enters at G0 with a new version and a new written prediction.
- Two consecutive G3 failures on one playbook freeze its revisions for 4 weeks.

### 17.8 Spec violations

An entry outside a window, a missing invalidation, an unlogged override, a bypassed breaker, or a position past the hard-flat check is a spec violation. Any violation fails G8 regardless of profit.

## 18. Canonical output records

Every record carries `tenant_id` and `account_id` (§20.7). Field lists are the minimum.

| Record | Fields |
|---|---|
| `signal` | id, episode id, symbol, playbook, rule version, direction, signal time, entry reference, stop, targets, `sigma_H`, feature hash, catalyst record ids, primary catalyst, score with breakdown, model outputs (level, `p_win`, `EV_R`, base-rate count and intervals, model versions), bundle hash, config version |
| `recommendation` | id, signal id, venue, status, created, re-priced, valid until, entry band, shares, `R_trade`, each risk-gate check with value and pass/fail, autonomy mode, escalators applied, approver, decision time and reason, expiry reason |
| `order`, `fill` | ids, venue, client order id (idempotency key), type, limit or stop price, quantity, timestamps, fill price, fill source (`sim`, `broker`, `manual`, `broker_sync`) |
| `position` | venue ledger, entry, quantity, stop, targets, marks, unrealized and realized result, exit reason |
| `exit_instruction` | id, position, kind, urgency, issued, acknowledged, resulting fill (ADVISORY) |
| `review_row` | entry, exit, stop, target, best and worst excursion, realized R, modeled and realized cost, catalyst, rule version, level, mode, approver, shadow result, notes, tags |
| `audit_event` | append-only and hash-chained: time, actor, action, object, before, after, reason |
| Others | `extraction_record` (§8.2), `model_card` (§9.2), `hypothesis` and `experiment_run` (§9.8), `incident`, `config_version` |

Recommendation statuses: `blocked`, `pending`, `approved`, `working`, `open`, `closed`, `dismissed`, `vetoed`, `expired`, `unfilled`, `cancelled`. Exactly one at a time. Transitions are in `UI-SPEC.md` §7.

## 19. Configuration and versioning

- **Strategy bundle** = code version + feature registry + rule parameters + model artifacts + score weights + extraction prompt, schema, and model versions. One hash. A change to anything in it is a new bundle and goes through the gates. `TECH-DESIGN.md` §12 defines exactly what is hashed.
- **Runtime config** = risk overlay, autonomy settings, venue settings, universe overlay (deactivating symbols), playbook on/off, alert preferences, attended windows. Versioned.
- Every signal and recommendation stores the bundle hash and the config version, so a replay uses both.
- The risk overlay can only **narrow** the limits in §13.1. A save that widens a limit or is out of range is rejected whole, naming the field.
- Changes apply to new recommendations only. Narrowing risk, pausing, and the kill switch apply at once.
- **Evidence-affecting settings** — latency class, venue, playbook on/off, universe overlay, score minimums, risk multipliers — are frozen during a forward test. Changing one restarts the G8 clock for the affected playbooks, and the UI warns before the save.

## 20. Production requirements ⟨A-4⟩

### 20.1 Targets

| Area | Target |
|---|---|
| Availability | 99.9% of market minutes for engine, API, and UI ⟨Q-43⟩ — about 98 minutes a year of roughly 98,280 |
| Bar close → features | ≤ 1 s at the 95th percentile |
| Bar close → gated recommendation | ≤ 2 s at the 95th percentile, whole universe |
| Recommendation → UI | ≤ 1 s at the 95th percentile |
| Alert dispatch | ≤ 3 s at the 95th percentile |
| Approve round trip | ≤ 500 ms at the 95th percentile |
| New EDGAR filing → event record | ≤ 60 s; extraction complete ≤ 120 s `[needs-check: polling rate allowed under SEC fair-access rules]` |
| Durability | Recovery point ≤ 1 minute; recovery time ≤ 10 minutes in market hours |
| Clock | Synchronized; skew above 250 ms degrades health |
| Capacity | 1-minute processing for 505 symbols with threefold headroom |
| Retention | Raw data kept indefinitely; audit log kept at least 7 years ⟨Q-45⟩ |

Processing latencies are measured from the bar barrier defined in `TECH-DESIGN.md` §5.2. Vendor delivery delay before the barrier is tracked separately as feed latency.

### 20.2 Architecture

`TECH-DESIGN.md` is the full technical design. This is the summary.

- Hosted on Google Cloud in a US East region ⟨Q-41 ✓⟩. Source code and build pipeline on GitHub ⟨Q-46 ✓⟩.
- Engine and API in Python (Polars, NumPy, statsmodels, scikit-learn, a gradient-boosting library), with a pinned lockfile.
- PostgreSQL for operational state: managed, multi-zone, point-in-time recovery. v2's SQLite is dropped because a hosted, concurrent, recoverable service needs a server database.
- Parquet on object storage for history and research.
- React and TypeScript for the UI; REST plus WebSocket API.
- Containers, infrastructure as code, and a staging environment fed by the live feed.

### 20.3 Recovery

State is persisted as it changes. On restart the engine enters RECOVERING: it loads the ledger, orders, and locks; reconciles with the broker in BROKER_PAPER; replays missed bars to detect stops and targets reached while it was down in SIM; verifies data freshness; and only then returns to HEALTHY. No entries while RECOVERING. Every command carries a client-generated key so that nothing is executed twice.

### 20.4 Observability

Metrics, structured logs, and traces. Alerts on health transitions, lag, error rates, reconciliation mismatches, breaker trips, and model demotions. An **external dead-man check**: if the engine's heartbeat is missing for 2 minutes in market hours, an independent service alerts the owner, who is the incident responder ⟨Q-35⟩.

### 20.5 Delivery

Continuous integration with unit tests, property-based tests of risk-gate invariants, golden-day replays, integration tests on recorded feeds, and UI end-to-end and accessibility tests. Deploys happen outside market hours, except emergency fixes made behind the kill switch. Database migrations are backward compatible.

### 20.6 Reliability drills

Before G9 and every quarter after: feed failover; database restore to a point in time; restart mid-session with open positions; kill switch; an early-close-day rehearsal; alert-escalation test. Each produces a written result.

### 20.7 Path to a few users

Every record carries tenant and account ids from the first migration. The API is stateless. Ledgers and risk gates are per account. Roles are defined in §21.1. Multi-user operation stays off until §21.2 and §21.3 are satisfied (milestone M9).

## 21. Security, compliance, and licensing

### 21.1 Security

- A managed identity provider with passkeys or one-time codes mandatory ⟨Q-44⟩; re-authentication for config changes and for clearing the kill switch.
- Roles: `owner` now; `trader`, `reviewer`, and `admin` when users are added.
- Secrets in a managed secret store, never in the repository, configuration, or logs.
- Broker credentials: paper keys only on the server. A connection to the real broker is read-only where the broker supports that, and is otherwise not made `[needs-check: read-only scopes per broker]`.
- Encryption in transit and at rest. Append-only, hash-chained audit log.
- Dependency and container scanning. A security review before v1.0 and before a second user.

### 21.2 Regulatory notes (not legal advice)

- **Pattern-day-trader rule.** Per FINRA Regulatory Notice 26-10, the PDT designation and the $25,000 minimum were replaced by an intraday-margin standard effective 2026-06-04, with a phase-in to 2027-10-20 `[web-checked 2026-11-29: finra.org/rules-guidance/notices/26-10]`. v3 therefore does not count day trades. It uses no leverage (A-2), and the house rules of the owner's broker must be confirmed ⟨Q-03⟩.
- **Other users.** One person using their own tool is the assumed case. Giving recommendations to other people can raise investment-adviser questions. Legal review is required before any second user ⟨Q-06⟩.

### 21.3 Data licensing

Market-data and index-constituent terms differ for personal, display, and redistribution use, and by professional status. The owner is a non-professional subscriber based in the United States ⟨Q-07 ✓⟩, so each vendor's non-professional terms are the ones recorded at M0. Adding users re-opens every data licence.

## 22. UI

`UI-SPEC.md` is binding. In short: the UI is built first, with the design system and a clickable prototype in M1; it is decision-first and real-time; keyboard-first on desktop with a phone companion; every probability is shown with its sample size and interval; and autonomy mode, venue, system health, and the kill switch are always visible.

## 23. Integrations

`INTEGRATIONS.md` holds the recommendations. Binding rules:

- Every vendor sits behind an adapter interface — market data, news, earnings, filings, macro calendar, constituents, broker, language model, notifications, identity — so it can be replaced.
- Two independent market-data sources ⟨Q-28 ✓⟩, from upgrade step U4; the free tier runs on one (`FREE-TIER-PLAN.md` §6).
- No vendor fact is relied on until it is `[verified]` at M0.
- Where two candidates fit, the choice is made by a measured bake-off.

## 24. Milestones

UI work begins in M1 and continues in every milestone ⟨A-8⟩. The free-tier build follows the sequence in `FREE-TIER-PLAN.md` §11, which re-orders the milestones below and ends each phase with a demo.

| Milestone | Delivers |
|---|---|
| M0 Decisions and discovery | Blocking questions answered; vendor facts verified and evaluation accounts opened (`INTEGRATIONS.md` §13); UX discovery and a chosen visual direction; licensing checklist |
| M1 Foundation | Environments, CI, identity; data model; design system, API schemas, a contract server, and a clickable prototype of every view on labeled sample data, with a first usability round; live bars, quotes, and status from two feeds; history backfill; universe service; data-quality monitor and the two-feed bake-off |
| M2 Events | Four pillar adapters with backfill; extraction service; gold sets and labeling tool; Events view; premise pre-screens (§9.8) |
| M3 Features and base models | Feature registry; M3, M4, M5; experiment tracker; event studies (G2); shock registry; Research view |
| M4 Strategy core | Quality score; playbooks; risk gate; the single engine and SIM; gate runner G0–G7; M2 |
| M5 Live system | Session orchestrator; health and recovery; recommendation service; autonomy engine; API; Cockpit, Positions, Review, System, Settings; alerts; phone companion; second usability round |
| M6 Forward test and hardening | BROKER_PAPER; signal parity; G8; reliability drills; cost refit; live monitoring |
| M7 Advisory | Order ticket, fill capture, exit instructions, read-only broker sync, shadow book; shadow-advisory period; G9 |
| M8 v1.0 | Security review; 40 consecutive clean sessions; published performance and attribution; quarterly re-validation scheduled |
| M9 A few users (later, gated) | Isolation, roles, licensing and legal review |

**Calendar honesty.** The builder is the owner working with an AI coding assistant ⟨Q-42 ✓⟩. That means one work stream, tasks in the listed order, and the same person as incident responder. Build time is forecast after M1 from the measured pace; it is not assumed here. What is fixed by the gates: G8 needs at least 20 sessions, the shadow-advisory period 20 more, and the ramp to full size at least 40 more. So even if every gate passes first time, full-size real-money use is at least 16 weeks after M5 is complete.

## 25. Acceptance criteria for this spec set

1. Every file listed in §0 exists, and they agree on every number in §13.1 and every threshold in §17.
2. Every provisional value is tagged `⟨Q-nn⟩`, and every such id exists in `QUESTIONS.md` with a recommended answer.
3. Every vendor fact carries a label.
4. Every functional requirement has acceptance and at least one task, and every task maps to requirements.
5. Each playbook is stated in one sentence, and one trade can be priced from §12 and §13 alone (§13.3 does this).
6. Every gap in §27 names where it is closed.
7. No file contains live-order capability or credentials.
8. The technical files fix the stack, repository layout, schema, API, algorithms with golden vectors, and per-task build and verify steps, so that a coding agent can build the system without making a design decision of its own.

## 26. Out of scope

Automated live order routing ⟨Q-01 ✓⟩ (a separate, gated project after v1.0). Overnight or multi-day positions in the intraday product (Daily Picks is the defined exception, `FREE-TIER-PLAN.md` §7). Options, futures, ETFs, crypto, or non-S&P names as positions. Leverage. A fourth playbook by any route other than §12.5. Sentiment or language-model output as a trigger or a sizer. Portfolio hedging. Tax-lot or entity accounting. Multi-user operation before M9.

## 27. Gap closure

| Earlier finding | Closed in |
|---|---|
| No real quant model | §9 |
| Risk ladder could not trigger; R was nominal | §13.2–§13.5 |
| 1-minute ATR as the unit; no minimum stop distance | §6.4 (`sigma_H`), §9.5, §12.1 rule 4 |
| PB1 could not reach its sample size | §5, §17.4 |
| Recommendation flow conflicted with unattended execution | §14, §15, §17.3 G6 and G8 |
| Event-to-field extraction undefined; untestable terms | §8, §7.3, §7.6 |
| Slippage gate empty inside a simulator | §17.3 G8 |
| Macro catalyst contradiction | §7.6, §10 |
| Earnings-avoidance contradiction | §7.2 |
| Blackout inconsistencies and empty windows | §11.1, §16 |
| Walk-forward folds impossible as written | §17.2 |
| Fill-model holes | §15.2 |
| Early-close days | §6.2, §16 |
| One failed probe made the whole day RED | §11.2 |
| Weekly lock release ambiguous | §13.4 |
| VIX and breadth sources undefined | §6.4, §9.7, `INTEGRATIONS.md` §9 |
| Delayed data against freshness windows | §6.1 ⟨Q-27 ✓⟩ |
| Frozen feature list incomplete | §6.4 (feature registry) |
| No output schemas | §18 |
| No production requirements, sign-in, or recovery | §20, §21 |
| Config outside the bundle | §19 |
| Requirements without acceptance or task links; ordering errors; missing backfill, API, and audit tasks | `FUNCTIONAL-REQUIREMENTS.md`, `TASKS.md` |
| Practices adopted from the external article | §9.8, §17.5, §17.7 |


