# FUNCTIONAL REQUIREMENTS v3

- Status: draft v3.0, 2026-11-29. Source: `SPEC.md` and `UI-SPEC.md` (§ references; "UI §" means `UI-SPEC.md`). Tasks are in `TASKS.md`.
- How each requirement is implemented is in `TECH-DESIGN.md`, `DATA-MODEL.md`, `API.md`, and `ALGORITHMS.md`. How each is proven is in `TEST-PLAN.md`: every requirement gets at least one automated test marked with its id.
- Every requirement has one statement, one acceptance test (given / when / then), and the tasks that deliver it.
- Priority: **P0** — no recommendation is trustworthy without it. **P1** — required for v1.0. **P2** — later.
- Values come from the spec. Where the spec tags a value `⟨Q-nn⟩` it is provisional; the requirement follows the spec when the answer changes it.

## F1 — Universe

- **FR-1.1** (P0 · §5.2) The system shall keep point-in-time S&P 500 membership, rebuilt from dated add and remove events, each with source and as-of date. *Accept:* given a past date, when membership is queried, then names later removed are included and names not yet added are excluded. *Tasks:* T-1.9.
- **FR-1.2** (P0 · §5.1) The system shall apply the liquidity filter on the first session of each month from the prior 20 sessions, point-in-time in backtests. *Accept:* given a symbol below a threshold in the measuring window, when the month begins, then it is untradable that month and the failing filter is logged. *Tasks:* T-1.9.
- **FR-1.3** (P0 · §5.2) The system shall check membership daily against two independent sources. *Accept:* given the sources disagree on a symbol, when the pre-open check runs, then the symbol is untradable and the disagreement is reported. *Tasks:* T-1.9.
- **FR-1.4** (P0 · §5.2) A removed symbol, or one with an unreconciled corporate action, shall become untradable at once, and an open position in it shall be closed as `index_removal`. *Accept:* given an open position in a symbol removed today, when the removal is recorded, then no new signal is produced and the position exits as a risk exit. *Tasks:* T-1.9, T-4.3, T-4.4.
- **FR-1.5** (P0 · §5.3) Any signal on a context instrument shall be rejected at stage 0. *Accept:* given a signal for SPY, when stage 0 runs, then it is dropped with a logged reason. *Tasks:* T-1.9.

## F2 — Market data

- **FR-2.1** (P0 · §6.1) The system shall ingest consolidated 1-minute bars, regular and pre-market, for the subscribed symbols and context instruments from every configured feed: one on the free tier, two from upgrade step U4. *Accept:* given a session, when it ends, then each subscribed symbol has bars from each configured feed with source, exchange time, and first-seen time. *Tasks:* T-1.6.
- **FR-2.2** (P0 · §6.1) The system shall capture quotes sufficient to compute `spread_bps`. *Accept:* given a symbol at a bar close, when spread is requested, then a 60-second time-weighted value is returned, or null with a reason. *Tasks:* T-1.6.
- **FR-2.3** (P0 · §6.1) The system shall record halts, resumptions, limit bands, and short-sale-restriction flags. *Accept:* given a halt message, when it is processed, then entries in that symbol are blocked within one bar. *Tasks:* T-1.6, T-4.3.
- **FR-2.4** (P0 · §6.1) The system shall backfill bar and quote history to the chosen depth, at least 3 years. *Accept:* given the backfill completes, when coverage is reported, then every eligible symbol-day is present or listed as missing with a reason. *Tasks:* T-1.7.
- **FR-2.5** (P0 · §6.1) The system shall store raw prices and point-in-time adjustment factors and apply adjustments on read. *Accept:* given a split, when earlier bars are read as of a date before the split, then they are unadjusted. *Tasks:* T-1.7.
- **FR-2.6** (P0 · §6.2) The system shall pin a versioned exchange calendar including early closes and define every session time relative to `T_open` and `T_close`. *Accept:* given an early-close day, when the schedule is built, then every window shifts with the close. *Tasks:* T-1.7.
- **FR-2.7** (P0 · §6.3) The system shall monitor completeness, cross-feed differences, and bad ticks, and alert beyond tolerance. *Accept:* given a bar whose close differs between feeds beyond tolerance, when the monitor runs, then the difference is logged and counted toward the alert threshold. *Tasks:* T-1.8.
- **FR-2.8** (P1 · §6.3) The system shall fetch final data nightly and keep it beside the first-print data. *Accept:* given a session, when the nightly job finishes, then both versions exist and their differences are reported. *Tasks:* T-1.8.

## F3 — Event pillars

- **FR-3.1** (P0 · §7.3) The system shall detect new EDGAR filings for universe symbols and store each with accession number and acceptance timestamp. *Accept:* given a new 8-K, when it appears on EDGAR, then an event record exists within the latency target. *Tasks:* T-2.1.
- **FR-3.2** (P0 · §7.3) The system shall parse 8-K Item numbers and the structured fields of Form 4 and Schedule 13D, and store routine filings as ineligible with a reason. *Accept:* given an 8-K with only Item 9.01, when parsed, then it is stored ineligible with the reason. *Tasks:* T-2.1.
- **FR-3.3** (P0 · §7.2) The system shall maintain earnings calendar and result records, each with source and as-of time. *Accept:* given a calendar row without a source or as-of time, when loaded, then it is rejected as unusable. *Tasks:* T-2.2.
- **FR-3.4** (P0 · §7.2) The system shall enforce the earnings-avoidance rule. *Accept:* given a symbol reporting after today's close, when a signal fires at 14:30, then the risk gate blocks it with the avoidance reason. *Tasks:* T-2.2, T-4.3.
- **FR-3.5** (P1 · §7.4) The system shall ingest news with publisher, source id, timestamp, and text, and mark items missing any of these ineligible. *Accept:* given an item without a timestamp, when stored, then it can never attach as a catalyst. *Tasks:* T-2.3.
- **FR-3.6** (P1 · §7.4) The system shall de-duplicate news and classify novelty. *Accept:* given one story from five outlets, when ingested, then there is one canonical record and four linked duplicates. *Tasks:* T-2.3.
- **FR-3.7** (P0 · §7.5) The system shall load macro release schedules from the publishing agencies and record actual values, never hard-coding dates. *Accept:* given a scheduled CPI release, when the calendar loads, then a macro event exists with scheduled time, tier, and source. *Tasks:* T-2.4.
- **FR-3.8** (P0 · §7.1) The system shall compute `available_at` for live and backfilled records and never use a record before it. *Accept:* given a backfilled filing, when a backtest is at a time before its event time plus the allowance, then the record is not visible. *Tasks:* T-2.7.
- **FR-3.9** (P0 · §7) The system shall backfill each pillar's history across the bar-history range. *Accept:* given the backfill completes, when coverage is reported, then each pillar's first date, last date, and gaps are listed. *Tasks:* T-2.1, T-2.2, T-2.3, T-2.4.

## F4 — Event extraction

- **FR-4.1** (P0 · §8.1) Extraction shall run in three tiers, and a higher tier shall never override a lower one. *Accept:* given a field set by a parser, when the language model returns a different value, then the parser's value stands. *Tasks:* T-2.5.
- **FR-4.2** (P0 · §8.2) Language-model output shall be validated against the schema, and any field whose evidence quote is not verbatim in the source shall be discarded. *Accept:* given a returned quote absent from the document, when validated, then that field is discarded. *Tasks:* T-2.5.
- **FR-4.3** (P0 · §8.2) Each extraction shall be stored once as an immutable record, and replays shall read the stored record. *Accept:* given a replay of a past session, when extraction is needed, then no model call is made. *Tasks:* T-2.5.
- **FR-4.4** (P0 · §8.2) An abstained extraction shall make its event ineligible and place it in the review queue. *Accept:* given a declined or low-confidence response, when processed, then the event is ineligible and appears in the queue. *Tasks:* T-2.5, T-2.8.
- **FR-4.5** (P1 · §8.3) The system shall provide a labeling tool and a gold set per family. *Accept:* given a family, when its labeling page opens, then the labeled count against the target is shown. *Tasks:* T-2.6.
- **FR-4.6** (P0 · §8.3) A family shall be eligible only after its extraction passes the accuracy gate, and any version change shall re-gate. *Accept:* given a new prompt version that has not passed, when its outputs arrive, then they are not eligible. *Tasks:* T-2.6.
- **FR-4.7** (P0 · §8.4) The system shall detect broken catalysts. *Accept:* given an open position and a superseding record that reverses direction, when recorded, then a catalyst-break exit is issued. *Tasks:* T-2.7.
- **FR-4.8** (P0 · §7.6) Events shall be mapped to families, and only enabled families shall produce recommendations. *Accept:* given an event in a research-only family, when a rule would fire, then no recommendation is produced. *Tasks:* T-2.7.

## F5 — Features and shared definitions

- **FR-5.1** (P0 · §6.4) Every input to a rule, model, regime, or risk check shall be a registered feature. *Accept:* given a rule reading an unregistered input, when Gate 0 runs, then it fails naming the input. *Tasks:* T-3.1.
- **FR-5.2** (P0 · §6.4) Each shared definition shall be implemented exactly as `ALGORITHMS.md` §2 defines it. *Accept:* given the inputs of golden vectors GV-01, GV-02, and GV-05, when features are computed, then they equal the stated values. *Tasks:* T-3.1.
- **FR-5.3** (P0 · §6.4) A value shall be null until its warm-up is complete, and a null input shall make a rule false. *Accept:* given 10 minutes of bars, when a rule needing `OR15` is evaluated, then it is false. *Tasks:* T-3.1.
- **FR-5.4** (P0 · §6.4, §17.3) No feature shall use data after `t`, and replay shall be identical. *Accept:* given a planted future timestamp, when a run executes, then it fails; given the same inputs twice, then outputs match exactly. *Tasks:* T-3.1.

## F6 — Quant models

- **FR-6.1** (P0 · §9.3) The system shall run the M1 event study per family with bootstrap intervals, a placebo comparison, and multiple-testing correction. *Accept:* given a family with at least 100 traded events, when the study runs, then it reports the traded-result mean with interval, the placebo difference, and the adjusted decision. *Tasks:* T-3.6, T-4.5.
- **FR-6.2** (P1 · §9.4) The system shall fit and validate M2 and produce `p_win` and `EV_R` per candidate. *Accept:* given a candidate at level L2, when scored, then `p_win`, `EV_R`, and the model version are stored. *Tasks:* T-4.6.
- **FR-6.3** (P0 · §9.5) The system shall produce `sigma_d` and `sigma_H` for every symbol and minute, with the benchmark as fallback, and report coverage. *Accept:* given the HAR model fails its gate, when `sigma_H` is requested, then the benchmark value is returned and flagged. *Tasks:* T-3.2.
- **FR-6.4** (P0 · §9.6) The system shall provide `cost_ps` from the stage-1 prior, refit it after 100 fills, and enforce the participation cap. *Accept:* given fewer than 100 fills, when cost is requested, then the stage-1 formula is used. *Tasks:* T-3.3, T-6.5.
- **FR-6.5** (P1 · §9.2) Every model version shall have an immutable artifact and a model card in a registry. *Accept:* given a model version, when its card opens, then data snapshot, method, validation results, and sign-off are present. *Tasks:* T-3.5, T-4.6.
- **FR-6.6** (P0 · §9.9) The system shall operate at level L0, L1, or L2 per playbook and show the level on every recommendation. *Accept:* given M2 is not promoted, when a recommendation is produced, then it is marked L1 with base-rate expected value and half risk. *Tasks:* T-4.6.
- **FR-6.7** (P1 · §9.2, §9.4) The system shall monitor models live and demote automatically, never promote automatically. *Accept:* given Brier skill at or below zero over the last 100 scored candidates, when monitoring runs, then the playbook drops to L1 and an alert is sent. *Tasks:* T-6.5.

## F7 — Catalyst Quality Score

- **FR-7.1** (P0 · §10) The system shall compute the score from the five rubric components. *Accept:* given the worked-example inputs, when scored, then the result is 100, and 94 with the filing alone. *Tasks:* T-4.1.
- **FR-7.2** (P0 · §10) The system shall enforce freshness windows, playbook minimums, and the single-source cap. *Accept:* given an intraday catalyst from the prior session, when attached, then it is ineligible. *Tasks:* T-4.1.
- **FR-7.3** (P0 · §10) Every score shall store its breakdown, and a score without one shall be invalid. *Accept:* given a score without component values, when a signal is formed, then it is rejected. *Tasks:* T-4.1.
- **FR-7.4** (P0 · §10) The system shall select a primary catalyst and apply the conflict rule. *Accept:* given opposite-direction eligible catalysts scoring 50 or more in one session, when a rule fires, then no trade results, with reason `catalyst_conflict`. *Tasks:* T-4.1.
- **FR-7.5** (P2 · §10) Re-estimated score weights shall replace the priors only if they improve out-of-sample log loss. *Accept:* given re-estimated weights that do not improve log loss, when evaluated, then the priors remain. *Tasks:* T-4.6.

## F8 — Regime and health

- **FR-8.1** (P0 · §11.1) The calendar layer shall set release days to at least AMBER and enforce release blackouts, the pre-open rule, and the FOMC rule. *Accept:* given a 10:00 release, when a signal fires at 09:50, then it is blocked as a release blackout. *Tasks:* T-3.4.
- **FR-8.2** (P0 · §9.7, §11.1) The statistical layer shall set the regime from point-in-time percentiles and move only toward caution within a session. *Accept:* given the regime is RED, when conditions ease the same session, then it stays RED. *Tasks:* T-3.4.
- **FR-8.3** (P0 · §11.2) System health shall be a separate state machine with debounced triggers and automatic recovery after ten healthy minutes. *Accept:* given EDGAR is unreachable for 6 minutes, when health is evaluated, then filing families pause and the regime is unchanged. *Tasks:* T-5.2.
- **FR-8.4** (P0 · §11.2) The system shall fail over to the secondary feed within 30 seconds. *Accept:* given the primary feed stops, when 30 seconds pass, then the engine reads the secondary and entries stay paused until healthy. *Tasks:* T-5.2.

## F9 — Playbooks

- **FR-9.1** (P0 · §12.1) The common rules shall apply to every playbook. *Accept:* given a symbol stopped out today, when its rule fires again, then no recommendation is produced. *Tasks:* T-4.2.
- **FR-9.2** (P0 · §12.2) PB1 shall implement the catalyst, window, six conditions, stop, and exits of §12.2. *Accept:* given worked scenario WS-02, when PB1 runs, then the score, levels, shares, both exits, and net result equal the stated values. *Tasks:* T-4.2, T-4.4.
- **FR-9.3** (P0 · §12.3) PB2 shall implement both variants of §12.3. *Accept:* given worked scenario WS-01, when PB2 runs, then the score, levels, shares, exit, and net result equal the stated values; and given an overnight catalyst, when the next-open variant runs, then it uses `OR15`, the 09:45 to 10:30 window, and a score minimum of 50. *Tasks:* T-4.2, T-4.4.
- **FR-9.4** (P0 · §12.4) PB3 shall implement the rule, selection, and exits of §12.4. *Accept:* given worked scenario WS-03, when PB3 runs, then the score, levels, shares, the `spy_failure` exit, and net result equal the stated values. *Tasks:* T-4.2, T-4.4.
- **FR-9.5** (P0 · §12.1) Stop distance shall be bounded by `sigma_H` and by the cost floor. *Accept:* given a structural distance inside the lower bound, when the stop is set, then it sits at the bound; given one beyond the upper bound, then no trade. *Tasks:* T-4.2.
- **FR-9.6** (P0 · §12.1) Signals shall be grouped into episodes, each with an entry band and validity. *Accept:* given a rule true for 6 consecutive bars, when processed, then exactly one recommendation exists. *Tasks:* T-4.2.
- **FR-9.7** (P0 · §11.1, §12.1) The regime matrix and automatic suspension shall be enforced. *Accept:* given 40 closed trades whose mean result plus 1.645 standard errors is below zero, when evaluated, then the playbook is suspended. *Tasks:* T-4.2.
- **FR-9.8** (P1 · §12.5) A rule change shall require a new version, a hypothesis record, and re-entry at Gate 0. *Accept:* given a changed threshold with no hypothesis record, when the gate runner starts, then it refuses to run. *Tasks:* T-4.5.

## F10 — Risk, sizing, breakers

- **FR-10.1** (P0 · §13.2) The system shall size positions by the sizing formula in whole shares. *Accept:* given the §13.3 example inputs, when sized, then the result is 124 shares and planned risk of $190.96. *Tasks:* T-4.3.
- **FR-10.2** (P0 · §13.1) The system shall enforce the position cap, total exposure cap, and open-risk cap. *Accept:* given $90,000 already open, when a candidate needing $25,000 arrives, then its size is cut to fit $10,000 or it is skipped as too small. *Tasks:* T-4.3.
- **FR-10.3** (P0 · §13.1) The system shall enforce sector, industry-group, correlation, and net-exposure limits. *Accept:* given two open positions in one sector, when a third in that sector qualifies, then it is blocked as `correlation_block`. *Tasks:* T-4.3.
- **FR-10.4** (P0 · §13.1) The system shall enforce open-position and entry-count limits. *Accept:* given 3 entries today and a negative session result, when a 4th qualifies, then it is blocked as `entry_cap`. *Tasks:* T-4.3.
- **FR-10.5** (P0 · §13.1, §13.4) The system shall enforce the daily loss halt, the loss-streak halt, and the per-symbol session loss. *Accept:* given the marked result reaches −2% of session equity, when the bar closes, then positions flatten and entries lock until the next pre-market. *Tasks:* T-4.3.
- **FR-10.6** (P0 · §13.1) The system shall enforce the profit lock and give-back guard when they are switched on. *Accept:* given a peak of +1.2% and a fall to +0.7%, when the bar closes, then positions flatten with `giveback_stop`. *Tasks:* T-4.3.
- **FR-10.7** (P0 · §13.4) The system shall enforce the weekly and 20-session breakers with their unlock rules. *Accept:* given the weekly breaker trips, when the next two sessions occur, then there are no entries; after that, risk is halved until the rolling result is above −2%. *Tasks:* T-4.3.
- **FR-10.8** (P0 · §13.4) The kill switch shall flatten and lock, and no lock shall be cleared early except the kill switch by the owner with a reason. *Accept:* given the kill switch is triggered, when it completes, then positions are flattened or exit instructions issued, and entries stay locked until the owner clears it with a reason. *Tasks:* T-4.3, T-5.7.
- **FR-10.9** (P1 · §13.5) The system shall produce the breaker calibration report and the lock ablation report. *Accept:* given walk-forward results, when the reports run, then each breaker's trip frequency and the lock on/off comparison are shown. *Tasks:* T-4.7.
- **FR-10.10** (P1 · §17.6) The system shall apply the real-money ramp multiplier and its advance and step-back rules. *Accept:* given the first 20 real-money sessions, when size is computed, then `ramp_mult` is 0.25. *Tasks:* T-7.5.
- **FR-10.11** (P0 · §13.1, §15.1) Each venue shall have its own ledger, and limits shall use that ledger's prior-close equity. *Accept:* given prior-close equity of $101,200 in a venue, when the session starts, then that venue's limits use $101,200. *Tasks:* T-4.3.

## F11 — Autonomy

- **FR-11.1** (P0 · §14.1) The system shall support `MANUAL`, `ASSISTED`, and `AUTO` entry approval. *Accept:* given `AUTO` in SIM, when a recommendation passes the gate, then it is approved by policy with no person involved. *Tasks:* T-5.4.
- **FR-11.2** (P0 · §14.2) The mode shall resolve from global, venue, and playbook settings, and escalators shall only make it stricter. *Accept:* given `AUTO`, the AMBER escalator switched on, and an AMBER regime, when a recommendation is created, then its mode is at least `ASSISTED` and the escalator is recorded. *Tasks:* T-5.4.
- **FR-11.3** (P0 · §14.3) `ASSISTED` shall give a veto window that ends before the validity ends. *Accept:* given `ASSISTED`, when the owner vetoes inside the window, then the status is `vetoed` and nothing executes. *Tasks:* T-5.4.
- **FR-11.4** (P0 · §14.4) Every approval shall trigger full re-validation. *Accept:* given the price has left the entry band, when Approve is pressed, then the status becomes `expired` with that reason. *Tasks:* T-5.3.
- **FR-11.5** (P0 · §14.6) The pre-market confirmation policy shall be enforced, and the system shall never begin trading by default. *Accept:* given confirmation is required and not given by the deadline, when the session opens, then no entries occur until it is given. *Tasks:* T-5.4.
- **FR-11.6** (P0 · §14.7) Pause and resume shall be available, mode changes shall be audit-logged, and each recommendation shall store its mode, escalators, and approver. *Accept:* given a mode change, when saved, then an audit event exists and existing recommendations keep their original mode. *Tasks:* T-5.4.
- **FR-11.7** (P0 · §14.5) Exits in automated venues shall never wait for approval. *Accept:* given `MANUAL` in SIM, when a stop is reached, then the exit executes without approval. *Tasks:* T-5.4.

## F12 — Venues and execution

- **FR-12.1** (P0 · §15.2) The SIM fill model shall follow `ALGORITHMS.md` §12 for entries, stops, targets, same-bar conflicts, halts, and costs. *Accept:* given the inputs of golden vectors GV-11a to GV-11g, when the fill model runs, then each fill equals the stated value. *Tasks:* T-4.4.
- **FR-12.2** (P0 · §4.4) Backtest, replay, and live shall run one engine. *Accept:* given one session, when run as a backtest and as a replay of live inputs, then the signals are identical. *Tasks:* T-4.4.
- **FR-12.3** (P0 · §18, UI §7) Each recommendation shall have exactly one status and only valid transitions. *Accept:* given any recommendation at any time, when inspected, then it has one status and a valid transition history. *Tasks:* T-5.3.
- **FR-12.4** (P1 · §15.3) The BROKER_PAPER adapter shall send bracket orders to the paper endpoint and reconcile every minute. *Accept:* given a position the broker does not show, when reconciliation runs, then entries pause and an incident opens. *Tasks:* T-6.1.
- **FR-12.5** (P0 · §15.3, §15.5) A build shall fail if any live trading host or live key is present. *Accept:* given a live host in configuration, when the build runs, then it fails. *Tasks:* T-6.1.
- **FR-12.6** (P1 · §15.4) ADVISORY approval shall produce an order ticket specifying a bracket order. *Accept:* given approval in ADVISORY, when the ticket opens, then it shows side, shares, limit, stop, target, and validity. *Tasks:* T-7.1.
- **FR-12.7** (P1 · §15.4) The system shall capture real fills by confirmation or manual entry. *Accept:* given "filled differently" with a price and share count, when saved, then risk and R are recomputed from the real fill. *Tasks:* T-7.1.
- **FR-12.8** (P1 · §15.4, UI §8) ADVISORY exits shall be issued as instructions that require acknowledgement and escalate when unacknowledged. *Accept:* given a critical exit instruction unacknowledged for 60 seconds, when the timer ends, then the alert repeats and escalates. *Tasks:* T-7.1.
- **FR-12.9** (P2 · §15.4) Where the owner's broker supports read-only access, fills shall be detected automatically. *Accept:* given a broker fill matching an open ticket, when detected, then the confirmation is pre-filled. *Tasks:* T-7.2.
- **FR-12.10** (P1 · §15.4) Every gated recommendation shall also be filled in a SIM shadow book. *Accept:* given a dismissed recommendation, when the session ends, then its simulated result is recorded for decision-value analysis. *Tasks:* T-7.3.

## F13 — Session loop

- **FR-13.1** (P0 · §16) The session timeline shall be enforced. *Accept:* given 15:31 on a normal day, when a rule fires, then no entry is produced. *Tasks:* T-5.1.
- **FR-13.2** (P0 · §16) The pre-market checklist shall gate each venue. *Accept:* given an unreconciled ledger from the prior session, when the checklist runs, then the venue stays waiting and the failure is named in the brief. *Tasks:* T-5.1.
- **FR-13.3** (P0 · §16) The end-of-day exit and hard-flat check shall run every session. *Accept:* given a SIM position open at the hard-flat time, when the check runs, then it is flattened, an incident opens, and next-session entries are blocked. *Tasks:* T-5.1.
- **FR-13.4** (P0 · §6.2, §16) Early-close days and holidays shall be handled from the calendar. *Accept:* given a 13:00 close, when the session runs, then exits-only begins at 12:30 and the hard-flat check runs at 12:55. *Tasks:* T-5.1.
- **FR-13.5** (P1 · §18) Every closed trade shall produce a review row, and a daily review shall be drafted. *Accept:* given a closed trade, when the session ends, then a review row exists with excursions, costs, and shadow result. *Tasks:* T-5.11.

## F14 — Research and gates

- **FR-14.1** (P0 · §9.8) No test shall run without a hypothesis record containing a written prediction. *Accept:* given no hypothesis record, when a test is launched, then it is refused. *Tasks:* T-3.5.
- **FR-14.2** (P0 · §9.8) Every run shall be logged, and the run count shall feed G5. *Accept:* given 12 runs of a hypothesis, when G5 computes, then it uses a trial count of 12. *Tasks:* T-3.5.
- **FR-14.3** (P0 · §17.3) G2 shall enable or exclude each family from its event study. *Accept:* given a family failing G2, when the playbook is evaluated, then that family is excluded. *Tasks:* T-3.6, T-4.5.
- **FR-14.4** (P0 · §4.4) Backtests shall use the live engine with no second implementation. *Accept:* given a rule change, when deployed, then backtest and live both use it from the same code. *Tasks:* T-4.4.
- **FR-14.5** (P0 · §17.2) The system shall enforce the data partitions and single use of the sealed set. *Accept:* given a sealed set already used for a lineage, when a second run is attempted, then it is refused. *Tasks:* T-4.5.
- **FR-14.6** (P0 · §17.3, §17.4) The gate runner shall compute G3 and G4. *Accept:* given walk-forward results, when G3 runs, then trade count against the minimum, mean with interval, profit factor, drawdown, and worst run are reported with pass or fail for each. *Tasks:* T-4.5.
- **FR-14.7** (P0 · §17.3) The gate runner shall compute G5. *Accept:* given the experiment log, when G5 runs, then the deflated Sharpe ratio, overfitting probability, and neighbouring-parameter results are reported. *Tasks:* T-4.5.
- **FR-14.8** (P0 · §17.3) The gate runner shall compute G6 and run G7 once. *Accept:* given doubled costs, when G6 runs, then the net result and pass or fail are reported. *Tasks:* T-4.5.
- **FR-14.9** (P1 · §17.3) Live signals shall be compared with a next-day replay on final data. *Accept:* given a live session, when replayed the next day, then the share of matching signals is reported against 99.5%. *Tasks:* T-6.2.
- **FR-14.10** (P1 · §17.3) G8 shall be evaluated per venue and latency class. *Accept:* given 20 sessions and 30 trades, when G8 is evaluated, then violations, parity, net result, and position inside the G3 interval are reported. *Tasks:* T-6.3.
- **FR-14.11** (P1 · §17.6) A shadow-advisory period shall measure the owner's decision delay. *Accept:* given the 20-session period ends, when processed, then the delay distribution is stored and the human-latency stress is re-run with it. *Tasks:* T-7.4.
- **FR-14.12** (P0 · §17.6) ADVISORY shall stay locked until every G9 prerequisite is met. *Accept:* given any prerequisite unmet, when ADVISORY is requested, then it stays locked and names what is missing. *Tasks:* T-7.5.
- **FR-14.13** (P1 · §24) v1.0 shall require 40 consecutive sessions with no spec violation. *Accept:* given a violation on session 31, when counted, then the count restarts. *Tasks:* T-8.2.
- **FR-14.14** (P1 · §17.7) Rejections shall be kept with their numbers and failing gate. *Accept:* given a rejected bundle, when stored, then its numbers and failing gate can be retrieved. *Tasks:* T-4.5.
- **FR-14.15** (P1 · §9.8) A daily-horizon premise pre-screen shall be run and recorded as advisory. *Accept:* given PB1, when the pre-screen runs on daily bars, then the result is recorded beside the prediction and is not counted as gate evidence. *Tasks:* T-2.9.
- **FR-14.16** (P1 · §17.5) The shock-day test shall run inside G6. *Accept:* given the shock set, when G6 runs, then per-playbook results on shock sessions and the worst session are reported with pass or fail. *Tasks:* T-3.8, T-4.5.
- **FR-14.17** (P1 · §9.8) A challenge review shall precede G7. *Accept:* given an unanswered material objection, when G7 is requested, then it is refused. *Tasks:* T-4.8.
- **FR-14.18** (P1 · §17.7) Promoted playbooks shall be re-tested every quarter. *Accept:* given a promoted playbook failing its re-test, when the result is recorded, then it is suspended pending review. *Tasks:* T-8.3.

## F15 — Configuration and versioning

- **FR-15.1** (P0 · §19) Every signal and recommendation shall carry the bundle hash and config version. *Accept:* given any recommendation, when inspected, then it carries both and they reproduce it on replay. *Tasks:* T-4.4.
- **FR-15.2** (P0 · §19) Runtime config shall be versioned. *Accept:* given a config save, when stored, then a new version exists and the old one is retrievable. *Tasks:* T-5.9.
- **FR-15.3** (P0 · §19) The risk overlay shall only narrow limits. *Accept:* given a per-trade risk of 0.6%, when saved, then the save is refused whole, naming the field. *Tasks:* T-5.9.
- **FR-15.4** (P1 · §19) Evidence-affecting settings shall be frozen during a forward test. *Accept:* given a forward test in progress, when a playbook is switched off and on, then the UI warned first and its G8 clock restarts. *Tasks:* T-5.9, T-6.3.
- **FR-15.5** (P0 · §0, §17.6) Every provisional value shall trace to a question id, and real-money use shall stay locked while a ★ question is unanswered. *Accept:* given a ★ question unanswered, when ADVISORY is requested, then it stays locked naming the question. *Tasks:* T-0.1, T-7.5.

## F16 — Platform

- **FR-16.1** (P1 · §20.1) The system shall meet the latency targets. *Accept:* given a full-universe replay at live speed, when measured, then bar-to-recommendation is within 2 seconds at the 95th percentile. *Tasks:* T-5.13.
- **FR-16.2** (P0 · §20.3) Commands shall be idempotent. *Accept:* given the same approve command sent twice, when processed, then one order results. *Tasks:* T-5.5.
- **FR-16.3** (P0 · §20.3) On restart the engine shall reconcile before allowing entries. *Accept:* given a restart with open positions, when the engine returns, then it reconciles first and detects any stop reached while it was down. *Tasks:* T-5.2.
- **FR-16.4** (P1 · §20.1) The platform shall meet the availability and recovery targets. *Accept:* given a database restore drill, when performed, then data loss is at most 1 minute and service returns within 10 minutes. *Tasks:* T-10.8, T-6.4.
- **FR-16.5** (P0 · §20.2) The API shall push changes in real time and resync after a disconnect. *Accept:* given a dropped connection, when it returns, then client state equals server state within 3 seconds. *Tasks:* T-5.5.
- **FR-16.6** (P1 · §20.4) The system shall emit metrics, logs, and traces and alert on the listed conditions. *Accept:* given a reconciliation mismatch, when it occurs, then an alert fires and a trace links to the cause. *Tasks:* T-1.10.
- **FR-16.7** (P0 · §20.4) An external monitor shall alert when the engine's heartbeat stops. *Accept:* given the engine stops in market hours, when 2 minutes pass, then the external monitor alerts the owner. *Tasks:* T-1.10.
- **FR-16.8** (P1 · §20.5) Delivery shall use continuous integration, separate environments, and the market-hours deploy rule. *Accept:* given a deploy request in market hours not flagged as an emergency fix, when submitted, then it is refused. *Tasks:* T-1.1, T-10.8.
- **FR-16.9** (P1 · §20.7) Every tenant-scoped table shall carry its tenant key, and every account-scoped table its account key. *Accept:* given each table marked [T] or [A] in `DATA-MODEL.md`, when inspected, then it has the marked keys, and shared market and event tables have neither. *Tasks:* T-1.2, T-9.1.
- **FR-16.10** (P1 · §20.6) The reliability drills shall be run and recorded. *Accept:* given G9 is requested, when the drill list is checked, then each drill has a dated written result. *Tasks:* T-6.4.
- **FR-16.11** (P0 · §20.1) Clock skew shall be monitored. *Accept:* given skew above 250 ms, when detected, then health is DEGRADED. *Tasks:* T-1.10.
- **FR-16.12** (P0 · §22) The API shall conform to `API.md`, with a committed OpenAPI document and a web client generated from it. *Accept:* given a change to an API schema, when the committed OpenAPI document is not updated in the same change, then the build fails. *Tasks:* T-1.5, T-5.5.
- **FR-16.13** (P1 · §25) Continuous integration shall check that every completed task's requirements have passing tests. *Accept:* given a task marked done whose requirement has no passing test, when the traceability check runs, then it fails naming the requirement. *Tasks:* T-1.1.
- **FR-16.14** (P1 · §4.4) The whole stack shall run locally in SAMPLE mode with no vendor account and no network. *Accept:* given a clean checkout with no credentials, when `make dev` runs, then every view loads with the SAMPLE label. *Tasks:* T-1.5, T-5.1.

## F17 — Security and compliance

- **FR-17.1** (P0 · §21.1) Sign-in shall require passkeys or one-time codes, with re-authentication for sensitive actions. *Accept:* given a request to clear the kill switch, when made, then re-authentication is required. *Tasks:* T-1.3.
- **FR-17.2** (P1 · §21.1) Roles shall restrict actions. *Accept:* given a reviewer role, when it attempts an approval, then it is refused. *Tasks:* T-1.3.
- **FR-17.3** (P0 · §21.1) Secrets shall live only in a managed secret store. *Accept:* given the repository and logs, when scanned, then no secret is found. *Tasks:* T-1.1.
- **FR-17.4** (P0 · §21.1) The server shall hold paper keys only, and any real-broker connection shall be read-only. *Accept:* given the server's secret store, when listed, then it holds no live-trading key. *Tasks:* T-6.1.
- **FR-17.5** (P1 · §21.1) A security review shall precede v1.0. *Accept:* given v1.0 sign-off is requested, when checked, then a dated review with resolved findings exists. *Tasks:* T-8.1.
- **FR-17.6** (P1 · §21.3) Each vendor's licence terms shall be recorded. *Accept:* given a vendor in use, when its record opens, then permitted use and subscriber status are recorded. *Tasks:* T-0.4.
- **FR-17.7** (P2 · §21.2) A second user shall require legal and licensing review. *Accept:* given a second user is requested, when either review is missing, then the request is refused. *Tasks:* T-9.1.
- **FR-17.8** (P0 · §18) The audit log shall be append-only and hash-chained. *Accept:* given an altered audit row, when the chain is verified, then the break is detected. *Tasks:* T-1.2.

## F18 — UI shell and design system

- **FR-18.1** (P0 · UI §9) The UI shall be built from a token-based design system. *Accept:* given any component, when inspected, then it uses tokens only. *Tasks:* T-0.3, T-1.4.
- **FR-18.2** (P0 · UI §5.1) The status bar shall appear on every view and match engine state within 1 second. *Accept:* given a regime change, when it occurs, then every view's status bar shows it within 1 second. *Tasks:* T-1.4, T-1.5.
- **FR-18.3** (P1 · UI §5.2, UI §10.1) A command palette and full keyboard operation shall be provided. *Accept:* given the Cockpit, when used without a mouse, then every action is reachable. *Tasks:* T-1.4.
- **FR-18.4** (P0 · UI §5.1, UI §10.2) Venue, mode, and the kill switch shall be present on every view. *Accept:* given any view, when the kill control is held for 1 second, then the kill switch triggers. *Tasks:* T-1.4, T-1.5.
- **FR-18.5** (P0 · UI §15) A clickable prototype of every view on labeled sample data shall ship in M1. *Accept:* given the prototype, when any view opens, then it is navigable and shows the SAMPLE label. *Tasks:* T-1.5.
- **FR-18.6** (P1 · UI §6.9) A responsive phone companion shall be provided. *Accept:* given a 390-pixel screen, when the app opens, then the phone layout appears with slide-to-approve. *Tasks:* T-5.12.
- **FR-18.7** (P1 · UI §11) The UI shall meet WCAG 2.2 AA. *Accept:* given the audit, when run, then no AA failure remains. *Tasks:* T-5.13.
- **FR-18.8** (P1 · UI §12, UI §14) The UI shall meet the performance budgets and UX quality gates. *Accept:* given a milestone close, when checked, then U-1 to U-14 pass. *Tasks:* T-5.13.
- **FR-18.9** (P0 · UI §9) The UI shall implement the Terminal design system from `DESIGN-SYSTEM.md` and hold its appearance under visual regression. *Accept:* given the Cockpit in the fixed sample state at 1440 by 960, when compared with the stored baseline, then the difference is at most 0.1% of pixels. *Tasks:* T-1.4, T-5.13.

## F19 — Cockpit

- **FR-19.1** (P0 · UI §6.1) The queue shall list every recommendation of the session, actionable first. *Accept:* given 3 actionable and 5 finished recommendations, when the queue loads, then the actionable ones come first by time remaining. *Tasks:* T-5.6.
- **FR-19.2** (P0 · UI §6.1) The recommendation panel shall show the complete field list. *Accept:* given a recommendation, when opened, then every listed field is present. *Tasks:* T-5.6.
- **FR-19.3** (P0 · UI §3, UI §6.1) Probabilities shall always show sample size and interval, and the three "why" checklists shall be available. *Accept:* given an L1 recommendation, when shown, then its probability is labeled a base rate with sample size and interval. *Tasks:* T-5.6.
- **FR-19.4** (P1 · UI §6.1) The chart shall draw the trade's levels and the catalyst marker. *Accept:* given a PB2 recommendation, when the chart draws, then the pre-event range, entry band, stop, target, and catalyst marker are visible. *Tasks:* T-5.6.
- **FR-19.5** (P0 · UI §6.2) Approval flows shall follow the mode, and dismissal shall require a reason. *Accept:* given a dismissal, when made, then a reason is required and it can be undone while the recommendation is valid. *Tasks:* T-5.6.
- **FR-19.6** (P0 · UI §6.1) Age and validity shall be shown as a live countdown, separate from catalyst age. *Accept:* given a pending recommendation with 30 seconds left, when shown, then the countdown changes appearance and matches the server deadline within 1 second. *Tasks:* T-5.6.
- **FR-19.7** (P1 · UI §6.1) The positions strip shall show each open position's result, stop, and next exit. *Accept:* given an open position, when its stop moves, then the strip shows the new stop within 1 second. *Tasks:* T-5.6.
- **FR-19.8** (P0 · UI §5.1, UI §10.3) Stale and unhealthy states shall be shown and shall disable Approve. *Accept:* given feed `DOWN`, when the Cockpit is shown, then Approve is disabled with the reason and marks are labeled stale. *Tasks:* T-5.6.
- **FR-19.9** (P1 · UI §6.9) Approval on the phone shall require a slide. *Accept:* given an action alert tapped on the phone, when the card opens, then approval needs a slide and the ticket follows. *Tasks:* T-5.12.

## F20 — Other views

- **FR-20.1** (P0 · UI §6.3) The Positions view shall show positions, instructions, orders, fills, and ledger, with close, flatten, pause, and kill actions. *Accept:* given an ADVISORY position, when Close is chosen, then an exit instruction is issued and fill capture is requested. *Tasks:* T-5.7.
- **FR-20.2** (P1 · UI §6.5) The Review view shall provide the daily review, decision value, trade replay, journal, and equity curve. *Accept:* given a session with dismissed recommendations, when the daily review opens, then each shows what the shadow book recorded. *Tasks:* T-5.11, T-7.3.
- **FR-20.3** (P1 · UI §6.6) The Research view shall show hypotheses with predictions, event studies, the gate board, model cards, and experiments. *Accept:* given a hypothesis, when opened, then its written prediction and actual result appear side by side. *Tasks:* T-3.7.
- **FR-20.4** (P1 · UI §6.4) The Events view shall provide the calendar, catalyst inbox, review queue, and labeling tool. *Accept:* given an abstained extraction, when the review queue opens, then the document and extracted fields are shown with evidence highlighted. *Tasks:* T-2.8.
- **FR-20.5** (P1 · UI §6.7) The System view shall show health, feeds, incidents, drills, audit log, versions, and integration status. *Accept:* given a feed failover, when the health timeline opens, then the event appears with its times. *Tasks:* T-5.10.
- **FR-20.6** (P0 · UI §6.8) The Settings view shall edit autonomy, risk overlay, playbooks, universe overlay, attended windows, and alerts, and state the effective mode and why. *Accept:* given an AMBER regime with `AUTO` configured and the AMBER escalator on, when the autonomy panel opens, then it states the effective mode is `ASSISTED` and names the escalator. *Tasks:* T-5.9.

## F21 — Alerts

- **FR-21.1** (P0 · UI §8) Alerts shall be delivered by push, in-app, text, and voice as configured. *Accept:* given a critical alert, when raised, then push and text are sent within the dispatch target. *Tasks:* T-5.8.
- **FR-21.2** (P0 · UI §8) Alerts shall carry one of four priorities and state the action first. *Accept:* given an exit instruction, when alerted, then the first words name the action and symbol. *Tasks:* T-5.8.
- **FR-21.3** (P0 · UI §8) Critical alerts shall require acknowledgement and escalate until acknowledged. *Accept:* given a critical alert unacknowledged for 60 seconds, when the timer ends, then it repeats and a voice call follows. *Tasks:* T-5.8.
- **FR-21.4** (P1 · UI §8) Alert preferences, de-duplication, and the daily channel test shall be provided. *Accept:* given quiet hours are set, when a critical alert is raised, then it is still delivered. *Tasks:* T-5.8.

## F22 — Integrations

- **FR-22.1** (P0 · §23) Every vendor shall sit behind an adapter interface. *Accept:* given a second market-data vendor, when configured, then no code outside its adapter changes. *Tasks:* T-1.6.
- **FR-22.2** (P0 · §23) No vendor fact shall be relied on until verified, and competing candidates shall be chosen by bake-off. *Accept:* given a vendor fact still labeled web-checked or needs-check, when M0 closes, then it is verified or the dependency is removed. *Tasks:* T-0.2, T-1.8.
- **FR-22.3** (P0 · §21.3) Vendor terms of use and rate limits shall be respected, including the SEC's. *Accept:* given EDGAR requests, when measured, then the rate stays within the published limit and each carries the required identification. *Tasks:* T-2.1.

## F23 — Data tiers and free-data operation

- **FR-23.1** (P0 · `FREE-TIER-PLAN.md` §4) Every provider shall declare its capabilities, and the engine shall merge them at start-up into one set that is stored and shown. *Accept:* given the free providers only, when the engine starts, then the capability set lacks `realtime_consolidated` and the System view lists it as missing. *Tasks:* T-10.1, T-10.6.
- **FR-23.2** (P0 · `FREE-TIER-PLAN.md` §4) A rule, family, or playbook whose required capability is missing and has no fallback shall be disabled with a visible reason. *Accept:* given no licensed news capability, when a news-based family would fire, then no recommendation is produced and the family shows as disabled with the missing capability named. *Tasks:* T-10.1, T-4.2.
- **FR-23.3** (P0 · `FREE-TIER-PLAN.md` §4) Every signal and recommendation shall carry its data tier and degraded inputs, and the UI shall show them. *Accept:* given a recommendation produced on the free tier, when opened, then its banner lists `single_exchange_price` and `no_second_feed` in plain words and cannot be dismissed. *Tasks:* T-4.4, T-10.6.
- **FR-23.4** (P0 · `FREE-TIER-PLAN.md` §4) Promotion shall be recorded per data tier, and a change of capability set shall not carry a promotion over. *Accept:* given a playbook promoted on the free tier, when a paid feed is enabled, then the playbook is not promoted on the new tier until its gates are re-run there. *Tasks:* T-10.1, T-10.9.
- **FR-23.5** (P0 · `FREE-TIER-PLAN.md` §5) The system shall run on the free sources alone. *Accept:* given only free accounts, when the engine starts in live mode, then the watchlist stream, delayed bars, filings, earnings dates, macro schedule, membership, and daily VIX all load. *Tasks:* T-10.2, T-10.8.
- **FR-23.6** (P0 · `FREE-TIER-PLAN.md` §4) Live features and their baselines shall come from the same feed. *Accept:* given the single-exchange feed, when `rel_vol` is computed, then its baseline is built from single-exchange history and the feature records which feed it used. *Tasks:* T-10.7.
- **FR-23.7** (P0 · `FREE-TIER-PLAN.md` §6) The watchlist manager shall fill at most 29 slots plus SPY in the priority order of that section and shall never drop a symbol with an open position or a pending recommendation. *Accept:* given a full watchlist and a new intraday catalyst, when it arrives, then the lowest-priority symbol without a position or pending recommendation is replaced, or the candidate is logged as `watchlist_full`. *Tasks:* T-10.7.
- **FR-23.8** (P1 · `FREE-TIER-PLAN.md` §6) Each session's intraday signals shall be replayed nightly on consolidated data and the agreement reported. *Accept:* given a completed session, when the nightly job finishes, then a comparison row exists with the agreement rate and each differing signal. *Tasks:* T-10.7.
- **FR-23.9** (P1 · `FREE-TIER-PLAN.md` §12) Adding a paid source shall need only a subscription, configuration, and its adapter. *Accept:* given a consolidated real-time adapter is enabled, when the engine restarts, then the capability set gains `realtime_consolidated`, the degraded rules switch to their full form, and no file outside the adapter and configuration changed. *Tasks:* T-10.9.
- **FR-23.10** (P0 · `FREE-TIER-PLAN.md` §8) Real-money use on free data shall obey the seven conditions of that section. *Accept:* given the ADVISORY venue unlocked on the free tier, when the ramp would rise above 0.5, then it stays at 0.5 and names the missing capability; and given feed agreement below 95% over the forward test, when G9 is requested for the intraday product, then it is refused. *Tasks:* T-7.5.

## F24 — Daily Picks

- **FR-24.1** (P0 · `FREE-TIER-PLAN.md` §7.1) Daily Picks shall run its evening run, morning check, and entry window at the times of that section. *Accept:* given a pick not approved by `T_open + 30m`, when that time passes, then its status is `expired`; and given an approved pick that opens above its entry limit and never trades back inside the window, then its status is `unfilled`. *Tasks:* T-10.4.
- **FR-24.2** (P0 · `FREE-TIER-PLAN.md` §7.2) DP1 shall implement the event and the four conditions of `ALGORITHMS.md` §22. *Accept:* given worked scenario WS-04, when DP1 runs, then the abnormal return, levels, shares, and planned risk equal the stated values. *Tasks:* T-10.4.
- **FR-24.3** (P1 · `FREE-TIER-PLAN.md` §7.2) DP2 shall rank the universe with a model over the fixed registered feature list and pick at most five. *Accept:* given a fitted model and a session, when the evening run finishes, then at most five picks exist, each with score at or above the training-fold 90th percentile, and the feature list equals the registered one. *Tasks:* T-10.5.
- **FR-24.4** (P0 · `FREE-TIER-PLAN.md` §7.3) Daily Picks shall use its own levels, caps, and exits. *Accept:* given equity of 100,000 and a pick with entry limit 100.00, when sized, then notional is at most 10,000 and total Daily Picks exposure stays within 50,000. *Tasks:* T-10.4.
- **FR-24.5** (P0 · `FREE-TIER-PLAN.md` §7.4) Simulated fills on daily bars shall follow the four rules of that section. *Accept:* given worked scenario WS-04, when session D+3 opens below the stop, then the exit fills at 96.45, not at 98.00, and the net result is −1.355 R. *Tasks:* T-10.4.
- **FR-24.6** (P0 · `FREE-TIER-PLAN.md` §7) Daily Picks shall run on the same engine, account, risk gate, and breakers as the intraday product. *Accept:* given a daily halt tripped by intraday losses, when it trips, then open Daily Picks are flattened and no new pick can be entered until the lock clears. *Tasks:* T-10.4.
- **FR-24.7** (P0 · UI §6.11) The Daily tab shall show each pick with its holding period and the overnight-gap notice. *Accept:* given a Daily Pick, when shown, then the notice that a gap can exceed planned risk is visible and cannot be dismissed. *Tasks:* T-10.6.

## F25 — Free-tier delivery

- **FR-25.1** (P0 · `FREE-TIER-PLAN.md` §11) A research report with a go or no-go for each hypothesis shall precede the product phases, and an idea with a no-go shall not be offered for execution. *Accept:* given a hypothesis recorded as no-go, when its playbook is enabled in configuration, then it runs only at level L0 with no Approve control. *Tasks:* T-10.3.
- **FR-25.2** (P1 · UI §6.11) Any stored session shall be replayable through the full UI, labeled REPLAY, on a separate simulated account. *Accept:* given a replay in progress, when a recommendation is approved, then it executes only in the replay account and the ADVISORY venue is refused. *Tasks:* T-10.6.
- **FR-25.3** (P1 · `FREE-TIER-PLAN.md` §10) The system shall deploy to one Google Cloud virtual machine with sign-in restricted to the owner and nightly backups. *Accept:* given a deployed instance, when a different Google account signs in, then access is refused; and given a nightly backup, when restored to a fresh machine, then the ledger matches. *Tasks:* T-10.8.
- **FR-25.4** (P1 · `FREE-TIER-PLAN.md` §9) The choice between an open-source engine and the in-house engine shall be made by a recorded trial before the engine task starts. *Accept:* given task T-4.4 is about to start, when the decision records are checked, then one exists comparing the options against stated criteria. *Tasks:* T-10.10.
