# FREE-TIER-PLAN v3.1 — Free Data First, Paid Data Added Step by Step

- Status: draft v3.1, 2026-11-30. Part of the v3 spec set. Labels mean what `SPEC.md` §0 says.
- This file re-plans the build. It does three things: it sets the **build sequence** (§11), it defines how the system runs on **free data** (§4–§6, §8), and it adds a second product, **Daily Picks** (§7).
- **Precedence.** Where this file narrows, re-orders, or overrides another v3 file for the free tier, this file wins. Every override is listed in §6 or §8, not implied. Everything not mentioned here stands as written.

## 1. Why the re-plan

1. **Evidence before building.** The earlier order put the first test of the trading ideas months into the build. Here a research report with a go or no-go per idea comes at the end of phase F1.
2. **No fixed cost until something works.** The earlier recommended data tier was about $9,156 a year. This plan starts at $0 for data.
3. **A demo at every phase.** Each phase ends with something that can be shown running.
4. **Nothing is thrown away.** Paid sources are added later as configuration plus an adapter. No other code changes (§4, §12).

## 2. Decisions recorded on 2026-11-30

| ID | Decision |
|---|---|
| A-10 | Build on free data and open-source software first, research first. Paid data is added step by step. This supersedes the earlier answers to Q-25, Q-27, and Q-28 |
| A-11 | Two products: the **Intraday Catalyst Watchlist** (flat by the close) and **Daily Picks** (may hold overnight, up to a set number of sessions) |
| A-12 | Real-money recommendations are allowed on free data, with permanent warnings, once the gates pass on that same data (§8) |
| A-13 | Deployed on Google Cloud for the owner's own use, on the free tier where it fits (§10) |

## 3. The two products on free data

| | Intraday Catalyst Watchlist | Daily Picks |
|---|---|---|
| What it does | Each morning it selects up to 29 stocks with fresh catalysts, watches only those in real time, and applies playbooks PB1–PB3 of `SPEC.md` §12 | After each close it produces a ranked list for the next session from end-of-day data (§7) |
| Holding period | Minutes to hours; flat by the close | Up to 5 sessions ⟨Q-49⟩ |
| Free data it runs on | Single-exchange real-time prices for the watchlist; 15-minute-delayed consolidated data for everything else | End-of-day consolidated bars; filings; earnings dates; macro calendar |
| What is weaker than on paid data | Prices and volume come from one exchange; no second feed; no intraday VIX; no halt feed | Earnings estimates may not be point-in-time; index membership history is unofficial |
| Demo | Live in market hours, or any past session in replay | Every evening; history browsable |

## 4. Data tiers and capabilities (binding design)

The system never asks "which vendor is this?". It asks "what can today's data do?".

- Every provider adapter declares its **capabilities**. At start-up the engine merges them into one capability set, logs it, and shows it in the System view.
- Every feature, rule, risk check, and gate declares the capabilities it **requires** and, where one exists, its **fallback**.
- When a required capability is missing and there is no fallback, the rule, family, or playbook is **disabled with a visible reason**. Nothing silently substitutes worse data.
- Every signal and recommendation carries `data_quality`: the tier and the list of degraded inputs. The UI shows it on every recommendation (`UI-SPEC.md` §6.11).
- **Evidence is specific to the data.** A gate passed on one capability set is not evidence for another. Promotion is recorded per playbook, venue, latency class, **and data tier**. After an upgrade, gates are re-run on the new data (§12).
- **Feed parity.** Live features and their historical baselines must come from the same feed. On the free tier the intraday product computes volume baselines from the same single-exchange feed it watches live.

| Capability | Free tier | Unlocked by |
|---|---|---|
| `realtime_single_exchange` (≤ 30 symbols) | Yes | — |
| `delayed_consolidated_15m` (all symbols) | Yes | — |
| `history_consolidated_1m` since 2016 | Yes | — |
| `history_single_exchange_1m` (for volume baselines) | Yes `[needs-check: confirm the free plan serves single-exchange history]` | — |
| `realtime_consolidated` (all symbols) | No | U1 |
| `quotes_nbbo` | No (single-exchange quotes only) | U1 |
| `halts_luld` | Not confirmed `[needs-check]` | U1 |
| `second_feed` | No | U4 |
| `vix_intraday` | No (daily close only) | U3 |
| `membership_point_in_time_licensed` | No (unofficial history) | U2 |
| `estimates_point_in_time` | No | U2 or U5 |
| `guidance_structured` | No (parsed from filings) | U5 |
| `news_realtime_licensed` | No | U5 |
| `alerts_sms_voice` | No (push and email only) | U6 |

**Tier names.** The data tier is `free` when `realtime_consolidated` is absent, `consolidated` when it is present, and `consolidated_redundant` when `second_feed` is present as well. Evidence and promotion are keyed by this name, and the full capability list is stored beside it.

| Missing capability | Degradation code |
|---|---|
| `realtime_consolidated` | `single_exchange_price`, `single_exchange_volume`, `delayed_breadth` |
| `quotes_nbbo` | `no_nbbo_spread` |
| `second_feed` | `no_second_feed` |
| `vix_intraday` | `no_intraday_vix` |
| `halts_luld` | `no_halt_feed` |
| `membership_point_in_time_licensed` | `membership_history_unofficial` |
| `estimates_point_in_time` | `estimates_not_point_in_time` |
| `guidance_structured` | `guidance_parsed` |
| `news_realtime_licensed` | `news_limited` |
| `alerts_sms_voice` | `alerts_push_only` |

A signal's `data_quality.degraded` holds the codes of missing capabilities that its rule, a feature it read, or a gate check it ran declares (required with a fallback). The System view shows the codes of every missing capability.

Degradation codes shown to the owner: `single_exchange_price`, `single_exchange_volume`, `no_second_feed`, `no_nbbo_spread`, `delayed_breadth`, `no_intraday_vix`, `no_halt_feed`, `membership_history_unofficial`, `estimates_not_point_in_time`, `guidance_parsed`, `news_limited`, `alerts_push_only`.

## 5. Free sources

| Need | Free source | What was confirmed | Limits that matter |
|---|---|---|---|
| Real-time prices | Alpaca Basic plan | Free; real-time from the IEX exchange only; 30 streaming symbols; 200 historical calls a minute `[web-checked 2026-11-30: docs.alpaca.markets/docs/about-market-data-api]` | One exchange is a small share of total volume. Prices track the market closely in liquid names but are not the consolidated quote |
| Delayed and historical bars | Alpaca Basic plan | Consolidated history since 2016, excluding the latest 15 minutes; the same page describes the free plan as "real time IEX or 15 mins delayed SIP" `[web-checked 2026-11-30: same page]` | Whether delisted symbols are included is `[needs-check]` |
| Paper trading | Alpaca Paper | Free; separate host and keys `[web-checked 2026-11-29]` | Simulation ignores impact and queue position |
| Filings | SEC EDGAR | Free; 10 requests a second; identification header required `[web-checked 2026-11-29]` | None beyond fair use |
| Earnings dates and results | EDGAR 8-K Item 2.02 for timing; a free earnings-calendar tier for dates and estimates | FMP free: 250 calls a day; Finnhub free: one month of calendar and four quarters of surprises `[web-checked 2026-11-29]` | Estimates are not point-in-time; history is shallow |
| Guidance direction | Parsed from the earnings press release attached to the 8-K (`SPEC.md` §8, Tiers A and B) | — | Lower recall than a licensed guidance dataset |
| Macro calendar | BLS calendar file, Federal Reserve calendar, ISM date rule | `[web-checked 2026-11-29]` | Actual values and consensus need manual or vendor input; the free tier uses schedule only |
| Index membership today | Daily holdings files of the SPY and IVV funds | `[web-checked 2026-11-29]` | Current membership only |
| Index membership history | A public change log of index additions and removals `[needs-check: choose and verify the source]` | — | Unofficial; errors possible; flagged `membership_history_unofficial` |
| VIX | FRED daily close series `[needs-check]` | — | No intraday value |
| News | Alpaca's included news feed | Provider and depth not stated in current documentation `[web-checked 2026-11-29]` | Context only on the free tier; not a catalyst source |
| Language model | None by default. Optional: an open-source model run on the owner's own machine in batch ⟨Q-52⟩ | — | Without one, only parser-based extraction runs |

## 6. What changes on the free tier, rule by rule

Each row overrides the named clause **only while the capability is missing**.

| Clause | On paid data | On the free tier |
|---|---|---|
| `SPEC.md` §6.1, consolidated real-time bars | Whole universe | Watchlist of up to 29 symbols plus SPY on the single-exchange feed; all else 15 minutes delayed |
| `SPEC.md` §23, two market-data sources | Required | One source, flagged `no_second_feed`; the cross-feed check of `SPEC.md` §6.3 is replaced by the nightly comparison below |
| `SPEC.md` §5.1, liquidity filter | Spread ≤ 5 basis points on the national quote | Spread test uses delayed consolidated bars' high-low proxy `[calibrate: G1]`; intraday candidates also need single-exchange minute completeness ≥ 90% |
| `ALGORITHMS.md` §2, `rel_vol` | Consolidated volume | Single-exchange volume against a single-exchange baseline (feed parity) |
| `ALGORITHMS.md` §2, `spread_bps`, and gate RG-05 spread check | National best bid and offer | Not evaluated; shown as a warning `no_nbbo_spread`. The owner checks the quote at the broker |
| `ALGORITHMS.md` §2, `breadth` | Real time over the universe | From delayed data, labeled; not used as an intraday RED or AMBER trigger |
| `SPEC.md` §9.7, VIX triggers | Intraday VIX | Prior-close VIX percentile and SPY-based triggers only (already the stated fallback) |
| `SPEC.md` §11.2, feed failover | To the second feed | None. A stalled feed means DEGRADED, no entries, and open positions protected by broker-side stops |
| Halts | From the status feed | If `halts_luld` is absent: a symbol with no trade for 3 minutes in the session is treated as possibly halted, and entries in it are blocked with reason `possibly_halted` |
| `SPEC.md` §8, extraction Tier C | Language model | Off by default. Fields the parsers cannot fill stay empty, and those events are ineligible |
| `SPEC.md` §7.4, news as catalyst | Licensed real-time news | News is context only. PB2 runs on filing-based families |
| `SPEC.md` §5.2, membership cross-check | Two licensed sources | Two fund holdings files for today; unofficial history for backtests |
| `UI-SPEC.md` §8, critical alert escalation | Push, text, then voice | Push and email, repeated. `alerts_push_only` |
| `TECH-DESIGN.md` §5.2, bar barrier | 99% of the universe's bars, or the grace time | 99% of the **subscribed watchlist's** bars, or the grace time. A watchlist symbol with no trade in a minute has no bar for it; its features are null for that minute and it is not treated as stale |
| `SPEC.md` §11.2, stale-symbol rule | Compared with the other feed | There is no second feed to compare with. The feed counts as healthy while SPY bars arrive; a single quiet symbol is handled by the 3-minute rule in the Halts row |
| Volume baselines for a symbol joining the watchlist | Not needed | The prior 20 sessions of single-exchange minute bars are fetched when the symbol joins (`history_single_exchange_1m`). Until they load, `rel_vol` is null and volume-based conditions cannot pass |
| `SPEC.md` §10, catalyst freshness, for Daily Picks | — | Those freshness windows govern the intraday product only. For DP1 the earnings result stays eligible through the evening run of its reaction day. DP2 uses no catalyst |

**Watchlist manager** (new). 29 slots plus SPY. Priority, highest first: open positions; pending or working recommendations; PB1 candidates (overnight earnings result, ranked by size of `gap_z` × quality score); PB2 next-open candidates; PB3 candidates on a release day (most liquid, highest `beta_60`); new intraday catalysts as they arrive. A symbol with an open position or a pending recommendation is never dropped. A candidate that does not fit is logged as `watchlist_full`.

**Nightly comparison** (new). After the close, each session's intraday signals are replayed on the consolidated data that the 15-minute delay has by then released. The report shows which signals would have differed. This measures what the free feed costs, and it is the evidence for or against upgrade step U1.

## 7. Daily Picks

A second product on the same engine, running with a daily step instead of a minute step. It shares the account, the risk gate, the breakers, the recommendation lifecycle, the approval modes, and the UI.

### 7.1 Timing

| When | What |
|---|---|
| `T_close + 45m` | Evening run on end-of-day data. Produces next-session picks, status `pending` |
| 08:45 ET next session | Morning check: drop any pick with an adverse overnight catalyst, an earnings date inside its holding period, or a failed pre-market checklist |
| `T_open` to `T_open + 30m` | Entry window. A pick not entered by then is `expired` |
| Each close while held | Exit checks |

### 7.2 Hypotheses

Both are registered and gated exactly like the intraday ones (`SPEC.md` §9.8, §17), each with a written prediction.

- **DP1 — earnings drift over days.** After an earnings result, a stock whose reaction-day move agrees with the news tends to keep drifting for several sessions `[reference: Bernard & Thomas, 1989]`.
  - Event: an earnings result with a guidance direction; where guidance could not be parsed, the sign of the earnings surprise, as a separately tested family.
  - Rule, on the reaction day's close: abnormal return (stock minus `beta_60` × SPY) in the direction of the news of at least 1.0 × `sigma_d`; volume at least 1.5 × the 20-session median; quality score ≥ 55.
- **DP2 — cross-sectional ranking.** A model ranks the universe each evening by expected 5-session return relative to the universe median. DP2 is the one defined exception to the rule that every trade needs an event catalyst (`SPEC.md` §2): it trades a model ranking. Its picks carry no catalyst and no quality score.
  - Features: a fixed, pre-registered list of at most 30, all from daily bars and event dates: returns over 5, 20, 60, and 120 sessions; 1-session reversal; 20-session volatility; 5-over-20-session volume ratio; distance from the 52-week high; latest gap; `beta_60`; 20-session return relative to sector; sessions since earnings; sign of the last earnings surprise.
  - Method: ridge regression as baseline; gradient-boosted trees as challenger under the same rules as `SPEC.md` §9.4. Refit monthly.
  - Pick: the top 5 by score, with score at or above the 90th percentile of the training fold, and the concentration limits of `SPEC.md` §13.1.
  - Extra gate: mean daily rank correlation between score and realized return above zero, with its 95% session-block interval above zero.

### 7.3 Levels, sizing, exits

```text
sigma_d$    = prior close × sigma_d
entry_limit = prior close + 0.5 × sigma_d$        (long; a pick that opens above this is not chased)
stop        = entry_limit − 1.5 × sigma_d$
risk_dist   = entry_limit − stop
hold        = 5 sessions
```

- Sizing uses `ALGORITHMS.md` §10 with these overrides ⟨Q-48⟩: position cap 10% of equity; Daily Picks in total at most 50% of equity; the intraday product at most 50%; at most 5 open picks.
- Long only on the free tier ⟨Q-50⟩.
- Exits: the stop; the close of the 5th session; before the stock's next earnings date; a broken catalyst (DP1); any account breaker.
- **Overnight gaps.** A stop does not protect against a gap. Planned risk on a pick is therefore an estimate, not a ceiling. The UI says so on every pick.
- All values above are starting points `[calibrate: G3]`.

**How the shared limits apply** ⟨Q-48⟩

| Limit | Intraday product | Daily Picks |
|---|---|---|
| Position cap | 25% of equity | 10% of equity |
| Product exposure | At most 50% of equity | At most 50% of equity |
| Open planned risk | 1.5% of equity, counted over intraday positions | 1.5% of equity, counted over picks |
| Open positions and entries (gate RG-08) | 4 open, 5 entries a session; picks are not counted | 5 open picks, 5 new picks a session; intraday positions are not counted |
| Concentration and net market exposure (gate RG-09) | Counted over both products together | Counted over both products together |
| End-of-day exit, hard-flat check, and "no overnight" | Apply | Do not apply |
| Account breakers | One account and one set of breakers for both products. Today's result = realized today + intraday unrealized + for each held pick `(mark − reference) × shares`, where the reference is the prior close, or the fill price for a pick entered today | Same |
| Flatten by a breaker or the kill switch | Market exit at the next minute bar | The same when minute data exists for the symbol; in daily-bar backtests, at that session's close less cost |
| Watchlist | — | Every open pick holds a watchlist slot at the top priority, so its stop is watched in real time |

**Statuses.** A pick not approved by `T_open + 30m` becomes `expired` (`entry_window_ended`). An approved pick whose order does not fill inside the window becomes `unfilled`. A pick dropped by the morning check becomes `cancelled`, with reason `morning_adverse_catalyst`, `morning_earnings_in_hold`, or `morning_checklist_failed`. Until the full pre-market checklist exists (task T-5.1), the morning check tests only that the data feed is healthy, the calendars are fresh, and the ledger is reconciled.

### 7.4 Simulated fills on daily bars

- These rules apply to backtests on daily bars. When minute bars exist (live SIM and replay), `ALGORITHMS.md` §22 applies.
- Entry: at the next session's open plus cost if the open is at or below `entry_limit`; otherwise `unfilled`.
- Stop: if the session's low is at or below the stop, fill at the lower of the stop and that session's open, less cost.
- Time exit: at the close, less cost.
- Cost per share per side: the larger of $0.01 and 5 basis points of price `[calibrate: G8]`.

### 7.5 Gates

G0–G9 apply unchanged, with two additions to G6: every historical overnight gap larger than 3 × `sigma_d` on a held position is listed with its loss; and results are re-run with entries delayed by one session.

## 8. Real money on free data ⟨A-12⟩

The owner has chosen to allow this. The conditions:

1. Every gate, G0 to G9, must pass **on free-tier data**. A pass on paid data does not count, and the reverse.
2. `SPEC.md` §17.6 applies in full, except that its two-feed and consolidated-data assumptions are replaced by this section.
3. Every recommendation and order ticket shows a permanent banner listing its degradation codes in plain words, for example: "Free data: price from one exchange; no second feed; spread not checked."
4. The order ticket tells the owner to confirm the current quote at the broker before placing the order. The limit price is the protection: an order that cannot fill inside the band is left unfilled.
5. A broker-side bracket order is mandatory on every real trade ⟨Q-34⟩, because on the free tier the system cannot fail over to a second feed.
6. The ramp of `SPEC.md` §17.6 starts at 0.25 and may not pass 0.5 while `no_second_feed` or `single_exchange_price` applies. Full size needs upgrade step U1.
7. The nightly comparison (§6) must show signal agreement of at least 95% between the free feed and consolidated data over the forward test, or the intraday product stays on paper.

## 9. Open-source stack

Everything is open source and free to run: Python, Polars, DuckDB for research queries, statsmodels, scikit-learn, LightGBM, FastAPI, PostgreSQL, React, Vite, Lightweight Charts, `exchange_calendars`, the Alpaca Python SDK, Docker Compose, and a reverse proxy with automatic certificates.

**Engine: build or reuse.** A trial (task T-10.10) decides before the engine task starts.

- NautilusTrader lists no Alpaca integration; it does list Interactive Brokers and Databento `[web-checked 2026-11-30: nautilustrader.io/docs/latest/integrations]`. Using it on free data would mean writing and maintaining two adapters inside its framework.
- LEAN's fit with Alpaca data and paper trading is `[needs-check]`.
- Default if the trial is inconclusive: the in-house engine of `TECH-DESIGN.md`, which is small because it steps on minute and daily bars only.

**Not adopted:** language-model agents that issue buy or sell verdicts, automated factor mining, and reinforcement learning. Reasons are in the review of 2026-11-30: they cannot be honestly backtested or they multiply the number of things tried.

## 10. Deployment on Google Cloud at no cost ⟨A-13⟩

- **Serving** runs on one small virtual machine with Docker Compose: PostgreSQL, the engine (with the collector and scheduled jobs in the same process to save memory), the API, and the web app behind a reverse proxy.
  - Google's always-free allowance includes one `e2-micro` machine a month in `us-west1`, `us-central1`, or `us-east1`, with 30 GB of standard disk and 1 GB of outbound traffic `[web-checked 2026-11-30: cloud.google.com/free/docs/free-cloud-features]`.
  - Whether the whole stack fits that machine's memory is `[needs-check: measure in task T-10.8]`. If it does not, the choice is the owner's ⟨Q-53⟩.
- **Research** — history downloads, backtests, model fitting — runs on the owner's own computer. Only the resulting artifacts are uploaded. The small machine never fits a model.
- **Sign-in:** Google sign-in restricted to the owner's account, with two-step verification on that account.
- **Address and certificate:** ⟨Q-51⟩.
- **Backups:** nightly database dump to a storage bucket; free allowance `[needs-check]`.
- **Managed database, load balancer, text and voice alerts:** not used on the free tier. Each is an upgrade (§12).
- `TECH-DESIGN.md` §17 remains the target for the paid, more resilient deployment.

## 11. Build sequence

This replaces the milestone order of `SPEC.md` §24 and `TASKS.md` for the free-tier build. Task ids are from `TASKS.md`; scope changes are in §13. Within a phase, tasks are in order.

| Phase | Tasks, in order | Ends with |
|---|---|---|
| **F0 — Skeleton and prototype** | T-1.1, T-1.2, T-1.3, T-1.4, T-1.5 | **Demo 1:** the Terminal cockpit, every view, on labeled sample data |
| **F1 — Free data and research** | T-1.6, T-10.1, T-1.7, T-1.9, T-10.2, T-2.1, T-2.2, T-2.4, T-2.5, T-2.7, T-3.5, T-3.1, T-3.2, T-3.3, T-3.6, T-2.9, T-10.3 | **Research report:** go or no-go for each of H1–H3, DP1, DP2, from free data. Costs nothing but time |
| **F2 — Strategy core and Daily Picks** | T-3.4, T-4.1, T-4.2, T-4.3, T-5.3, T-10.10, T-4.4, T-10.4, T-10.5, T-3.8, T-4.5, T-4.6, T-5.4, T-5.5, T-10.6, T-5.7, T-5.9, T-5.8, T-10.8 | **Demo 2:** Daily Picks running every evening on Google Cloud, with paper results, and any past session in replay |
| **F3 — Intraday watchlist live** | T-10.7, T-1.8, T-1.10, T-5.1, T-5.2, T-5.6, T-5.10, T-5.11, T-5.12, T-5.13, T-2.8, T-3.7 | **Demo 3:** live intraday recommendations in market hours on free data |
| **F4 — Evidence, then real money with warnings** | T-6.1, T-6.2, T-4.7, T-4.8, T-6.3, T-6.5, T-7.1, T-7.3, T-7.4, T-6.4, T-7.5, T-8.1, T-8.2, T-8.3 | Gates G8 and G9 on free data; advisory mode unlocked under §8, or kept on paper |
| **Upgrades** | T-10.9 for each step of §12; T-2.3, T-2.6, T-7.2 when their data arrives | — |

Rules:

- **F1's report decides F2 and F3.** An idea that gets a no-go is not built into the product. If all five get a no-go, the product stops at Demo 1 plus the research tooling, and the owner decides what to test next.
- A demo may show an idea at level L0 ("research — not validated"), clearly labeled. Nothing at L0 is ever offered for execution.
- M0's owner tasks (T-0.2, T-0.4) shrink to the free vendors and happen during F0. T-0.1 and T-0.3 are already done.
- **Owner steps do not hold up the agent.** A task with an owner part is `agent_done` when the agent's part is finished. A later task may start on `agent_done` unless it needs what only the owner step provides.
- **What F1 tests for the daily ideas**, before any Daily Picks code exists. For DP1: a daily event study of the reaction-day conditions, measuring abnormal return from the next open to the close five sessions later. For DP2: the per-session rank correlation between each registered feature, and their equal-weight composite, and the 5-session target. Both run as research code in `tc.research.sprint`, not as product code.
- **The engine is built after the recommendation lifecycle** (T-5.3 before T-4.4), because every fill belongs to a recommendation. Until the full approval policy exists (T-5.4), the engine approves with a built-in automatic policy.
- **Model values before the model tasks.** Until T-4.6 (M2 and levels) and T-3.8 exist, engine and scenario tests take model values from the `stub_models` fixture (`TEST-PLAN.md` §4). Outside tests, a candidate with no promoted model and no base-rate table is level L0 and is never offered.
- **Session timeline before the session task.** T-4.4 builds a minimal session timeline in `src/tc/engine/state.py` from the calendar and configured offsets: `OPEN_NO_ENTRY` until `T_open + 5m`, `OPEN`, `EXITS_ONLY` from `T_close − 30m`, `FLATTENING` from `T_close − 15m`, then `POST_CLOSE`; locks clear at the next session's start. T-5.1 extends the same module with pre-market, confirmation, the checklist, and `LOCKED`.
- **Health before the health task.** Until T-5.2, health is derived from feed freshness alone: `HEALTHY` while each minute's barrier completes, otherwise `DOWN`. In backtest and replay it is `HEALTHY` unless the fixture says otherwise.
- **Dependency overrides on the free tier:** T-2.5 does not wait for T-2.3, and T-3.6 does not wait for T-2.6, because both of those are deferred to upgrades (§13).

## 12. Upgrade ladder

Each step is: subscribe, enable the adapter, restart. The capability set changes, rules that were disabled or degraded switch on, and the listed evidence is earned again on the new data. Prices are as checked on 2026-11-29 and must be re-confirmed.

| Step | Add | About | Unlocks | Evidence to re-earn |
|---|---|---|---|---|
| U1 | Alpaca Algo Trader Plus | $99 a month | Consolidated real-time for the whole universe; national quotes; no 30-symbol limit; real `rel_vol`, spread check, breadth | Intraday gates G3–G8 on consolidated data; lifts the ramp ceiling of §8 |
| U2 | FMP Premium | $69 a month | Licensed membership history; deeper earnings calendar and estimates; macro values | G1 for the universe; DP1 and DP2 backtests on corrected membership |
| U3 | Real-time VIX | $99 a month | Intraday VIX regime triggers | Regime validation GM5 |
| U4 | A second market-data feed | $199 a month | Cross-feed check; feed failover; removes `no_second_feed` | Reliability drills |
| U5 | Licensed news, earnings, and guidance datasets | $99 a month each | News families for PB2; structured guidance; point-in-time estimates | Extraction gates; G2 for the affected families |
| U6 | Text and voice alerts; managed database; larger machine | Varies `[needs-check]` | Full alert escalation; managed backups and failover | Alert and restore drills |
| U7 | A language model for extraction (local open-source, or a paid service) | Free to usage-based | Tier C extraction; more eligible events | Extraction gate per family |

The nightly comparison (§6) and the research report tell the owner which step is worth paying for first. Nothing is bought on a guess.

## 13. Task scope on the free tier

Tasks not listed are done as written in `TASKS.md`.

| Task | Free-tier scope |
|---|---|
| T-0.2 | Verify only the free sources of §5; open the free accounts |
| T-1.1 | Local development and continuous integration only. Deployment, the restore drill, and the market-hours deploy rule move to T-10.8 |
| T-1.3 | Google sign-in restricted to the owner |
| T-1.6 | One provider: Alpaca Basic (single-exchange stream, delayed consolidated history) plus the sample provider. The second-feed half moves to U4. The owner runs the capture script once so real responses are recorded |
| T-1.8 | Completeness and bad-tick checks only. The cross-feed check and bake-off move to U4 |
| T-1.9 | Fund holdings files for today's membership; unofficial history for backtests, flagged |
| T-2.2 | Free calendar tier plus EDGAR timing; guidance parsed from the 8-K exhibit |
| T-2.3 | Deferred to U5; the free news feed is stored as context only |
| T-2.5 | Tiers A and B only; the Tier C path is built behind its interface and left off |
| T-2.6 | Deferred to U7; parser accuracy is checked on a small hand-labeled sample instead |
| T-5.2 | No failover. Stall detection, DEGRADED handling, and restart recovery as written |
| T-5.8 | Push and email only |
| T-6.4 | Drills that apply to one feed and one machine |
| T-7.2 | Deferred until the owner names a broker ⟨Q-02⟩ |
| T-9.1 | Unchanged and still last |

## 14. Demo script

| Demo | Shows, in about ten minutes |
|---|---|
| 1 (end of F0) | The cockpit on sample data: read a recommendation, approve by keyboard, the order ticket, a critical exit alert, why an entry is locked, the kill switch |
| 2 (end of F2) | Last night's real Daily Picks with reasons, base rates, and the free-data banner; the paper ledger; replay of a past session with the engine deciding bar by bar |
| 3 (end of F3) | Morning brief and watchlist; a live recommendation on a catalyst stock; approval on the phone; the nightly free-versus-consolidated comparison |

## 15. Risks, stated plainly

1. **Free real-time prices come from one exchange.** A level can trade on the consolidated tape without printing there, and the reverse. Recommendations can be early, late, or missed.
2. **There is no second feed.** Bad or stalled data cannot be cross-checked. Broker-side stops are the only protection that does not depend on this system.
3. **Thirty symbols.** A catalyst that arrives when the watchlist is full is not traded.
4. **Free fundamentals are not point-in-time.** Backtests of earnings ideas on them look better than they were.
5. **Unofficial membership history** can put a stock in the universe on a day it was not in the index.
6. **One small machine.** A restart during the session relies on recovery, and there is no standby.
7. **Daily Picks hold overnight.** A gap can lose more than the planned risk.
8. **None of this shows an edge exists.** The research report at the end of F1 is the first evidence either way.
