# ALGORITHMS v3 — Exact Rules and Test Vectors

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set. `SPEC.md` states each rule in words; this file states it precisely enough to code and test.
- Where the two differ, follow `AGENTS.md` §6: write a decision record and set the task to blocked. Do not pick one.
- Every numbered vector in §19 (`GV-nn`) becomes a test in `tests/golden/` that reproduces its numbers exactly.
- Values shown as numbers here are the defaults in `config/defaults.yaml`; code reads them from configuration.

## 1. Notation

- `t` is a 1-minute bar close in UTC. `bar(t)` is the bar that closed at `t`.
- `T_open`, `T_close` are the session's open and close. `m(t)` is whole minutes from `T_open` to `t`.
- "long" formulas are given; a short mirrors every sign and swaps high with low.
- `tick` = 0.01.
- `round_away(x)` rounds a stop to the cent **away** from `entry_ref`. `round_toward(x)` rounds a limit or target to the cent **toward** `entry_ref`.

## 2. Features

All are registered in `tc.features.registry` under the ids shown. Null whenever an input is null or warm-up is incomplete.

| Id | Definition |
|---|---|
| `tp` | Typical price of a bar: `vwap_bar` if present, else `(h + l + c) / 3` |
| `vwap_session` | `Σ tp_i·v_i / Σ v_i` over regular-session bars from `T_open` to `t`. Null if `Σ v_i = 0` |
| `or5_high`, `or5_low` | Max high and min low of bars closing at `T_open+1m … T_open+5m`. Null before `T_open+5m` |
| `or15_high`, `or15_low`, `or15_mid` | Same over 15 bars; `mid = (high + low) / 2`. Null before `T_open+15m` |
| `gap_pct` | `(open_today − close_prev) / close_prev`, raw prices; `open_today` is the open of the first regular bar |
| `gap_z` | `ln(open_today / close_prev) / sigma_d_prev`, where `sigma_d_prev` is the forecast made at the prior close (§3.2) |
| `rel_vol_w` | `Σ v over (t−w, t]` ÷ median over the prior 20 sessions of the same clock-window sum. A session counts only if every minute of the window has a bar. Null with fewer than 15 valid sessions. Early-close sessions are excluded for windows after 13:00 ET |
| `spread_bps` | Time-weighted `(ask − bid) / mid × 10⁴` over the last 60 seconds of quotes |
| `tr_bar` | `max(h, c_prev) − min(l, c_prev)` for the bar; for the first regular bar, `h − l` |
| `dist_vwap` | `c − vwap_session`, in dollars |
| `pre_event_high`, `pre_event_low`, `pre_event_avg_vol` | Over the 15 bars ending at the bar that contains `available_at`. Null if fewer than 15 regular bars exist |
| `premarket_high`, `premarket_low` | Over bars from 04:00 ET to `T_open` |
| `spy_ret_session` | `ln(SPY c(t) / SPY open_today)` |
| `beta_60` | OLS slope of the symbol's daily log returns on SPY's over the prior 60 sessions. Null with fewer than 40 |
| `breadth` | Share of today's eligible symbols with `c > vwap_session` at `t` |
| `corr_60(a, b)` | Pearson correlation of daily log returns over the prior 60 sessions |
| `minutes_since_open`, `minutes_since_catalyst` | Whole minutes |

**No-lookahead rule.** A feature at `t` may read bars with close ≤ `t`, quotes with `ts` ≤ `t`, and event records with `available_at` ≤ `t`. The test double `FutureGuardStore` raises if anything later is requested.

## 3. Volatility (M3)

### 3.1 Realized variance

Five-minute closes `c_1 … c_K` (`K` = session minutes ÷ 5) and `c_0` = `open_today`. `r_k = ln(c_k / c_{k−1})`. `RV_d = Σ r_k²`. A session with any missing 5-minute close is excluded from fitting, not filled.

### 3.2 Benchmark forecast

`var_bench(d+1) = 0.94 · var_bench(d) + 0.06 · RV_d`, initialized as the mean of the first 20 `RV_d`. `sigma_d = sqrt(var)`. The value computed after session `d` is `sigma_d_prev` for session `d+1`.

### 3.3 HAR model

Let `x_d = ln RV_d − μ_s`, where `μ_s` is the symbol's mean of `ln RV` over the prior 250 sessions (point-in-time).

```text
x_{d+1} = b0 + b1·x_d + b2·mean(x_{d−4..d}) + b3·mean(x_{d−21..d})
          + b4·ln(1 + g²_{d+1} / RV22_d) + b5·E_{d+1} + b6·M_{d+1} + e
```

`g` is the overnight log gap, `RV22` the 22-session mean of `RV`, `E` an earnings-reaction-day flag, `M` a macro-release-day flag. Fitted by OLS, pooled within each liquidity tercile. Forecast `RV_hat = exp(x_hat + μ_s + s²/2)`, with `s²` the residual variance. Two forecasts are served: at the prior close with the gap term set to zero, and at the open with the realized gap.

### 3.4 Intraday shape and `sigma_H`

For liquidity tercile `g` and 5-minute bucket `k`: `share_g(k)` = mean over the trailing 60 sessions and the tercile's symbols of `r²_k / RV_d`, then normalized so the shares sum to 1.

```text
frac(t, H) = Σ_k share_g(k) × (fraction of bucket k inside (t, min(t+H, T_close)])
sigma_H(t) = c(t) × sqrt(RV_hat × frac(t, H))          # dollars
sigma_1m(t) = c(t) × sqrt(RV_hat × share_g(k_t) / 5)   # dollars, k_t = bucket containing t
```

### 3.5 Gate GM3

QLIKE for a forecast: `mean(RV / RV_hat − ln(RV / RV_hat) − 1)`. Coverage: share of `(t, H)` samples with `|c(t+H) − c(t)| ≤ sigma_H(t)`, and the same for `2·sigma_H`. Sample `t` every 30 minutes to limit overlap.

## 4. Cost (M4)

Stage 1: `cost_ps = spread_dollars / 2 + max(0.01, 0.10 × sigma_1m)`, with `spread_dollars = spread_bps × mid / 10⁴`. If quotes are missing, `spread_dollars = 0.02`.

Participation cap: `max_shares = floor(0.01 × median over the prior 20 sessions of volume in (t, t+5m])`.

## 5. Regime (M5)

Evaluated in this order; the result is the most cautious state reached, and within a session it never becomes less cautious.

1. Any RED trigger (`SPEC.md` §9.7) or a manual RED → RED.
2. FOMC decision day and time ≥ 12:00 ET → entries blocked (reason `fomc_cutoff`); state stays as computed.
3. Any AMBER trigger, a tier-1 or tier-2 release today, or a manual AMBER → AMBER.
4. Otherwise GREEN.

Percentiles use the trailing 252 sessions ending the prior session. The pre-market value is published in the brief and re-evaluated at 08:45 ET on 08:30-release days, at `T_open + 15m` for breadth, and at every bar for intraday triggers.

## 6. Catalyst Quality Score

```text
score = clamp(0, 100, 100 × (0.30·S + 0.25·R + 0.15·N + 0.15·C + 0.15·G))
if single non-primary source: score = min(score, 60)
```

Component values come from the rubric table in `SPEC.md` §10. `R` uses `age = signal_time − available_at`: ≤ 30 min → 1.0; ≤ 120 min → 0.8; later in the same session → 0.6; overnight under next-open rules → 0.4; otherwise ineligible. The score is rounded to one decimal.

Primary catalyst = highest score among eligible catalysts attached to `(symbol, direction)`; ties broken by the earliest `available_at`. Conflict = any eligible catalyst for the same symbol and session with the opposite direction and score ≥ 50.

## 7. Playbook evaluation and episodes

For each `(symbol, playbook, direction)` each minute:

```text
conditions = playbook.evaluate(symbol, t, ctx)          # list of (id, value, threshold, passed)
rule_true  = all(c.passed) and inside window and primary catalyst exists and score ≥ minimum

if rule_true and episode is inactive:
    episode := active; build levels (§8); if levels ok → emit Signal
if episode is active and not rule_true: episode := ended
if window ended: episode := ended
```

- One signal per episode. A new episode for the same key may start later in the session only if no position was opened and no stop-out occurred from the earlier one.
- A recommendation `blocked` at creation is re-gated at each later bar while its episode is active. If the gate then passes, levels are rebuilt from the current bar (`repriced_at` set) and it becomes `pending`.
- **Automatic suspension:** with `r_1 … r_40` the `net_r` of the playbook's last 40 closed trades, suspend when `mean(r) + 1.645 × sd(r) / sqrt(40) < 0`.
- Condition ids are stable strings: `pb1.r1 … pb1.r6`, `pb2.r1 … pb2.r4`, `pb2o.r2`, `pb2o.r3`, `pb3.r1 … pb3.r5`, in the order of `SPEC.md` §12.

## 8. Stop, limit, and targets

```text
d_struct  = |entry_ref − structural_level|             # entry_ref = c(t) of the signal bar
lo, hi    = 0.5·sigma_H, 1.5·sigma_H
if d_struct > hi:              no signal (stop_too_wide)
stop_dist = max(d_struct, lo)
if stop_dist < 8·cost_ps:      no signal (cost_dominates)

stop        = round_away(entry_ref − stop_dist)
max_chase   = 0.25·stop_dist
entry_limit = round_toward(entry_ref + max_chase)
risk_dist   = entry_limit − stop
target1     = round_toward(entry_limit + m1·risk_dist)   # m1 = 1.5
valid_until = min(t + validity, window_end)
```

Structural levels: PB1 and PB3, `or15_mid − 0.1·sigma_H`; PB2 intraday, `pre_event_low − 0.1·sigma_H`; PB2 next-open, `or15_low − 0.1·sigma_H`.

## 9. Risk gate

All ten checks are always evaluated and reported, in this order. `block_reason` is the code of the first failure.

| Id | Check | Failure codes |
|---|---|---|
| RG-01 | Account and locks: account active; no active lock; entries not paused; pre-market confirmed | `advisory_locked`, `lock_<kind>`, `paused`, `awaiting_confirm` |
| RG-02 | System health: HEALTHY; feed not DOWN; symbol not stale | `health_degraded`, `health_down`, `symbol_stale` |
| RG-03 | Session window: venue state OPEN; inside the playbook window; no release blackout; FOMC rule; earnings avoidance; for ADVISORY, inside an attended window | `outside_window`, `release_blackout`, `fomc_cutoff`, `earnings_avoidance`, `unattended` |
| RG-04 | Regime: playbook allowed and multiplier above zero | `regime_red`, `regime_not_applicable` |
| RG-05 | Instrument: eligible today; not halted; not at a limit band; `spread_bps` ≤ 8; for shorts, shorts enabled on the venue and no short-sale restriction | `not_eligible`, `halted`, `possibly_halted`, `limit_band`, `spread_too_wide`, `shorts_disabled`, `ssr_active` |
| RG-06 | Symbol rules: no open position; no stop-out today; per-symbol loss not reached; catalyst still eligible, unbroken, unconflicted; family and playbook enabled | `position_exists`, `stopped_out_today`, `per_symbol_loss`, `catalyst_ineligible`, `catalyst_conflict`, `family_disabled`, `playbook_suspended` |
| RG-07 | Expected value: `ev_r ≥ 0.10` | `ev_below_min` |
| RG-08 | Capacity: open positions < 4; entries today < 5, and the 4th and 5th only if the session result ≥ 0; at most 2 open PB3 positions. Counts are per product; Daily Picks have their own (`FREE-TIER-PLAN.md` §7.3) | `capacity_block`, `entry_cap`, `pb3_cap` |
| RG-09 | Concentration: after adding this trade, ≤ 2 open per sector, ≤ 1 per industry group or correlation group (`corr_60` > 0.8), and net beta exposure within ±75% of equity | `correlation_block`, `beta_cap` |
| RG-10 | Size (§10) | `exposure_cap`, `heat_cap`, `size_too_small` |

Net beta exposure = `Σ sign·qty·mark·beta_60 / equity` over open positions plus the candidate; a null `beta_60` counts as 1.0.

## 10. Sizing

```text
risk_budget    = equity × 0.005 × regime_mult × level_mult × ramp_mult
per_share_risk = risk_dist + 2·cost_ps
s_risk     = floor(risk_budget / per_share_risk)
s_position = floor(0.25·equity / entry_limit)
s_exposure = floor((equity − open_gross_notional) / entry_limit)
s_heat     = floor((0.015·equity − open_planned_risk) / per_share_risk)
s_part     = participation cap (§4)
shares     = min(s_risk, s_position, s_exposure, s_heat, s_part)

if s_exposure < 1:                          fail exposure_cap
elif s_heat < 1:                            fail heat_cap
elif shares × per_share_risk < 0.0005·equity: fail size_too_small
r_trade = shares × per_share_risk
```

`equity` is the venue ledger's equity at the prior session close. `open_gross_notional` is `Σ qty_open × avg_entry`. `open_planned_risk` is `Σ` over open positions of `qty_open × (|avg_entry − stop| + 2·cost_ps)`, floored at zero per position once its stop is at or beyond the entry.

## 11. Breakers and locks

Evaluated after every fill and at every bar close, in this order; the first to trip acts, and all states are stored.

```text
marked = realized_today + Σ unrealized (mark = last 1-minute close)
         for a held Daily Pick: unrealized today = (mark − prior close, or fill price if entered today) × shares
1. per-symbol:  result in a symbol today ≤ −0.01·equity        → flatten that symbol, block it today
2. daily_halt:  marked ≤ −0.02·equity                           → flatten all, lock
3. loss_streak: 3 consecutive closed trades with realized < 0   → lock (open positions keep being managed)
4. profit_lock: marked ≥ +0.015·equity (if enabled)             → flatten all, lock
5. giveback:    peak = max(peak, marked); armed once peak ≥ +0.010·equity;
                trips when marked ≤ peak − 0.005·equity (if enabled) → flatten all, lock
6. weekly:      Σ of the last 5 sessions' results including today's marked ≤ −0.04·equity → flatten, lock
7. twenty:      Σ of the last 20 sessions ≤ −0.08·equity         → flatten, suspend all playbooks
```

- Locks 2–5 clear at the next session's pre-market.
- Weekly: after it trips, the next 2 sessions have no entries. From the third session, `risk_budget` is halved while the rolling 5-session sum, in which sat-out sessions count as zero, is ≤ −0.02·equity.
- A closed trade's result for the streak counts the whole position, including partial exits.
- Three daily halts in 10 sessions, or two weekly trips in 20, suspend all playbooks.

## 12. Fill model

`step(working_orders, bar, cost_ps)` for a long; applied per bar in this order: entry, then stop, then target, then market exits.

```text
ENTRY (limit L = entry_limit, valid until V):
  first bar after the signal bar:
      if bar.o + cost_ps ≤ L:          fill at bar.o + cost_ps
  any bar while resting (including that first bar when it did not fill at the open):
      if bar.l ≤ L − tick:             fill at L
  if bar.t_close > V and unfilled:     cancel → status unfilled

STOP (level S):
  if bar.l ≤ S:                        fill at min(S, bar.o) − cost_ps
TARGET (level T):
  if bar.h ≥ T + tick:                 fill at T
  if both would fill in one bar:       the stop fills; the target does not
MARKET EXIT requested at bar close t:  fill at next bar.o − cost_ps

ENTRY-BAR RULES:
  entry filled at the open of bar b:   stop and target are both checked on bar b
  entry filled as a resting limit in b: only the stop is checked on bar b
HALT: no fills while halted; on the reopening bar, stops and market exits fill at bar.o − cost_ps
SIZE: fills are capped at the participation cap; an unfilled remainder of an entry is cancelled
```

## 13. Position management

Per bar, per open position, after fills:

1. `best_price = max(best_price, bar.h)`.
2. **PB1 after the first target:** half was sold at `target1`; the stop becomes the entry fill price; then `trail = best_price − 1.0·risk_dist`, and `stop = max(stop, round_away(trail))`. A stop change takes effect from the next bar.
3. **PB1 VWAP exit:** on each 5-minute close, if `c < vwap_session` → market exit, reason `vwap_exit`.
4. **PB3 SPY failure:** on each 5-minute SPY close back inside SPY's `OR15` → market exit, reason `spy_failure`.
5. **Time stop:** PB2 at entry + 90 min; PB3 at entry + 120 min; PB1 at `T_close − 30m`. Reason `time_stop`.
6. **Catalyst break** (`SPEC.md` §8.4) → market exit, reason `catalyst_broken`.
7. **Regime RED** → market exit, reason `regime_exit`.
8. **End of day** (intraday product only): at `T_close − 15m` → market exit, reason `end_of_day`.
9. **Hard-flat check** (intraday product only) at `T_close − 5m`: any `qty_open > 0` → force exit, open an incident, set lock `hard_flat_incident`.

A stop never decreases for a long. In ADVISORY, each exit becomes an `exit_instruction` instead of an order.

## 14. Autonomy and re-validation

```text
mode = first set of: playbook setting, venue setting, global default
if venue == ADVISORY: mode = MANUAL
for each enabled escalator whose condition holds: mode = stricter(mode, escalator.minimum)
latency_class = instant if mode == AUTO else human
```

`on_created`: AUTO → approve now; ASSISTED → `veto_deadline = min(created + 20s, valid_until − 1s)`, approve when it passes with no veto; MANUAL → wait.

`approve(rec, now)` re-validates, in order, and stops at the first failure:

1. `now ≤ valid_until` and the episode's window is open → else `expired` (`validity_ended`).
2. Current price `p` (last trade or last 1-minute close): long needs `stop < p ≤ entry_limit` → else `expired` (`price_left_band`).
3. Rule invariants: the playbook's invariant conditions are still true (PB1: `pb1.r2`, `pb1.r3`; PB2: `pb2.r2`; PB3: `pb3.r1`, `pb3.r2`) → else `expired` (`rule_no_longer_true`).
4. Catalyst eligible, unbroken, unconflicted → else `expired` (`catalyst_changed`).
5. Risk gate re-run with sizing at `entry_limit` → on failure `blocked` with the failing code.
6. Shares may only stay the same or fall on re-validation.

**Daily Picks (product `DAILY`).** A pick is created at the evening run and its entry window is `T_open` to `T_open + 30m` of the next session.

| Step | Daily Picks rule |
|---|---|
| `on_created`, AUTO | Approve at `T_open`, after the morning check passes |
| `on_created`, ASSISTED | The veto window runs from the morning check until `T_open`; approve at `T_open` if no veto |
| `on_created`, MANUAL | The owner may approve from creation until `T_open + 30m` |
| Re-validation step 1 | `now ≤ T_open + 30m` of the entry session → else `expired` (`entry_window_ended`) |
| Re-validation steps 2 and 3 | Not applied before `T_open`; the entry fill rule decides price. From `T_open`, step 2 applies with the current price |
| Re-validation steps 4 to 6 | As above |
| Re-gating while `blocked` | Once, at the morning check. If the gate then passes, the pick becomes `pending` with its levels unchanged; otherwise it stays `blocked` and expires at `T_open + 30m` |

## 15. Labels and M2

For each historical signal, run §12 and §13 forward on stored bars with the stored levels:

- `win = 1` if `target1` filled before the stop and before the time limit; else 0.
- `net_r = realized result ÷ r_trade`, costs included.
- `W` = mean `net_r` of wins; `L` = mean `net_r` of non-wins, per playbook, estimated on the training fold.
- `ev_r = p_win·W + (1 − p_win)·L`.

Base rates (level L1) use the family's training-fold `p_win`, `W`, and `L`. They are stored as an M1 `model_version` row (`DATA-MODEL.md` §6) whose scope is the playbook and family, and whose artifact is a JSON table: for each family `n`, `p_win`, `W`, `L`, `ev_r`, and the 90% interval of `p_win`.

## 16. Event study and placebo (M1)

- `t0` = open time of the first regular bar starting at or after `available_at`; `P0` = that bar's open.
- Abnormal return at horizon `h`: `AR(h) = [ln(P(t0+h)/P0) − beta_60·ln(SPY(t0+h)/SPY0)] ÷ (sigma_H(t0, h)/P0)`.
- Traded result: `net_r` from §15 for events where the rule fired.
- **Placebo set** for a traded event on symbol `s`: sessions of `s` within ±250 sessions, with no eligible catalyst for `s` within ±2 sessions, on which every rule condition **except the catalyst requirement** was true inside the window. Take up to 3 nearest by Euclidean distance on z-scored `(gap_z, rel_vol, minutes_since_open)`. Events with no match are reported and left out of the comparison.
- For PB3 the placebo is the same rule on sessions with no tier-1 or tier-2 release.

## 17. Gate statistics

- **Session-block bootstrap:** resample whole sessions with replacement, 10,000 draws, seed recorded; percentile interval of the statistic.
- **Profit factor:** `Σ positive net_r ÷ |Σ negative net_r|`.
- **Maximum drawdown:** largest peak-to-trough fall of cumulative dollars, as a share of starting equity.
- **Worst 20-trade run:** minimum over all windows of 20 consecutive trades of `Σ net_r`, compared with `−8`.
- **Benjamini–Hochberg:** sort p-values ascending; the largest `k` with `p_(k) ≤ (k/m)·q` rejects hypotheses 1…`k`.
- **Brier score:** `mean((p − y)²)`. Skill = `1 − BS / BS_ref`, where `BS_ref` uses the training-fold base rate as a constant forecast.
- **Expected calibration error:** ten equal-width probability bins; `Σ (n_b/n)·|mean(y)_b − mean(p)_b|`.
- **Calibration slope:** coefficient from a logistic regression of `y` on `logit(p)`.
- **Minimum trades:** `n = ((1.645 + 0.842)·s / d)²`.
- **Deflated Sharpe ratio** `[needs-check: confirm against Bailey & López de Prado (2014) before coding]`. With `SR` the per-period Sharpe ratio of the chosen configuration over `T` periods, skewness `g3`, kurtosis `g4`, `N` trials, and `V` the variance of the trials' Sharpe ratios:

```text
SR0 = sqrt(V) × [ (1 − γ)·Φ⁻¹(1 − 1/N) + γ·Φ⁻¹(1 − 1/(N·e)) ]        γ = 0.5772156649
DSR = Φ( (SR − SR0)·sqrt(T − 1) / sqrt(1 − g3·SR + ((g4 − 1)/4)·SR²) )
```

- **Probability of backtest overfitting** `[needs-check: confirm against Bailey, Borwein, López de Prado & Zhu before coding]`. Arrange per-session returns for all `N` configurations in a `T × N` matrix; split rows into 16 contiguous blocks; for each of the 12,870 ways to choose 8 blocks as in-sample: pick the configuration with the best in-sample Sharpe ratio, find its out-of-sample rank as a fraction `w` in (0, 1), and compute `ln(w / (1 − w))`. PBO is the share of splits where that value is ≤ 0.

## 18. Other measures

- **Signal parity:** key = `(symbol, playbook, direction, signal minute)`. Parity = `|L ∩ R| ÷ |L ∪ R|` for the live set `L` and the next-day replay set `R`.
- **Decision delay for the `human` class:** before it is measured, a log-normal with median 45 s and 90th percentile 120 s (`μ = ln 45`, `σ = 0.765`) `[calibrate: G9]`. The entry is attempted at the first bar opening at or after `signal_time + delay`, through §14's re-validation.
- **Availability for backfilled records:** `available_at = event_time + allowance(source)`.

## 19. Golden vectors

| Id | Inputs | Expected |
|---|---|---|
| GV-01 | Three bars, no `vwap_bar`: (h 100.20, l 99.80, c 100.00, v 1000); (100.60, 100.00, 100.50, 3000); (100.90, 100.40, 100.80, 1000) | `vwap_session` = 100.36 |
| GV-02 | Last-5-minute volume 12,000; the 20 prior same-window sums have median 6,000 | `rel_vol_5` = 2.0. With only 14 valid sessions → null |
| GV-03 | 5-minute log returns 0.001, −0.002, 0.0015. Prior benchmark variance 1.0e-4, `RV_d` 1.44e-4 | `RV` = 7.25e-6. New variance 1.0264e-4, `sigma_d` = 0.010131 |
| GV-04 | `c` = 200, `RV_hat` = 1.44e-4, `frac` = 0.25 | `sigma_H` = 1.20 |
| GV-05 | Open 204.04, prior close 200.00, `sigma_d_prev` = 0.012 | `gap_pct` = 0.0202; `gap_z` = 1.667 |
| GV-06 | Spread $0.02, `c` = 200, `RV_hat` = 1.44e-4, bucket share 0.0125 | `sigma_1m` = 0.12; `cost_ps` = 0.022 |
| GV-07 | Components (S, R, N, C, G): (1, 1, 1, 1, 1); (1, 1, 1, 0.6, 1); (1, 0.8, 1, 0.6, 1); (1, 0.8, 1, 0.6, 0.7); (0.6, 1, 1, 0.3, 1) single non-primary | 100.0; 94.0; 89.0; 84.5; 77.5 capped to 60.0 |
| GV-08a | Long, `entry_ref` 200.00, `sigma_H` 2.40, structural level 199.00, `cost_ps` 0.02 | `stop_dist` 1.20; stop 198.80; `entry_limit` 200.30; `risk_dist` 1.50; `target1` 202.55 |
| GV-08b | As 8a with structural level 196.30 | No signal, `stop_too_wide` (3.70 > 3.60) |
| GV-08c | As 8a with `cost_ps` 0.16 | No signal, `cost_dominates` (1.28 > 1.20) |
| GV-08d | Short, `entry_ref` 50.00, `sigma_H` 0.40, structural level 50.35, `cost_ps` 0.01 | `stop_dist` 0.35; stop 50.35; `entry_limit` 49.92; `risk_dist` 0.43; `target1` 49.28 |
| GV-09a | GV-08a levels, equity 100,000, GREEN, L2 with `ev_r` 0.31, nothing open | `s_risk` 324; `s_position` 124; shares 124; `r_trade` 190.96 |
| GV-09b | As 9a, AMBER, PB2, L1 | Budget 125; shares 81; `r_trade` 124.74 |
| GV-09c | As 9a with open gross notional 90,000 and open planned risk 600 | `s_exposure` 49; `s_heat` 584; shares 49; `r_trade` 75.46 |
| GV-09d | `entry_limit` 400.00, `risk_dist` 0.36, `cost_ps` 0.02, equity 100,000 | `s_position` 62; 62 × 0.40 = 24.80 < 50 → `size_too_small` |
| GV-10a | Equity 100,000; marked result path +1,200 then +700 | Give-back armed at +1,200; floor +700; trips at +700 |
| GV-10b | Closed-trade results −, −, +, −, −, − | `loss_streak` trips on the sixth trade |
| GV-10c | Session results −1,500, −900, −800, −500, −400 | Weekly trips after session 5 (sum −4,100). Sessions 6 and 7: no entries. Session 8: rolling sum of sessions 4–8 so far is −900, so full risk |
| GV-11a | Entry limit 200.30, `cost_ps` 0.02; next bar opens 200.10 | Fill 200.12 |
| GV-11b | Next bar opens 200.40, low 200.25 | Fill 200.30 |
| GV-11c | Next bar opens 200.40, low 200.30; no later bar trades below 200.30 inside validity | `unfilled` |
| GV-11d | Stop 198.80; bar opens 199.50, low 198.70 | Fill 198.78 |
| GV-11e | Stop 198.80; bar opens 198.20 | Fill 198.18 |
| GV-11f | Target 202.55; bar high 202.55, then a bar with high 202.60 | No fill, then fill 202.55 |
| GV-11g | Stop 198.80 and target 202.55; one bar with low 198.70 and high 202.60, open 200.00 | Stop fills at 198.78; target does not |
| GV-12 | Early close 13:00 ET | Entries from 09:35; PB1 09:45–11:30; PB2 intraday to 12:00; PB3 to 11:00; earnings cut-off 11:00; exits-only 12:30; end-of-day exit 12:45; hard-flat check 12:55 |
| GV-13 | `s` = 1.25 | `n` = 300 detects `d` = 0.1795; `d` = 0.15 needs `n` = 430 |
| GV-14 | `net_r` sequence +1.5, −1, −1, +1.5, +0.4, −1 | Profit factor 1.1333; mean 0.0667; cumulative path 1.5, 0.5, −0.5, 1.0, 1.4, 0.4; drawdown 2.0 R |
| GV-15 | p-values 0.001, 0.008, 0.039, 0.041, 0.20; `q` = 0.10 | First four rejected |
| GV-16 | `p` = 0.6, 0.4, 0.7; `y` = 1, 0, 0; base rate 1/3 | Brier 0.27; reference 0.2222; skill −0.215 |
| GV-17 | `p_win` 0.54, `W` 1.30, `L` −1.00 | `ev_r` = 0.242 |
| GV-18 | Backfilled filing with `event_time` 10:03:12 ET, allowance 60 s | `available_at` 10:04:12. Not visible to the bar closing 10:04:00; visible to the bar closing 10:05:00 |
| GV-19 | First real-money session; session 21 with 30 trades done and gap within ±0.15 R | `ramp_mult` 0.25; then 0.5 |
| GV-20 | Live keys {a, b, c, d}; replay keys {a, b, c, e} | Parity 3/5 = 0.60 |

In GV-10c the rolling window at session 8 holds sessions 4 to 8: −500, −400, 0, 0, and session 8's own running result, which starts at 0. The sum is −900, above −2,000, so the half-risk condition does not apply.

## 20. Worked scenarios

Four trades followed from event to result. Each becomes a scenario test in `tests/scenarios/` that builds the stated inputs with the fixtures of `TEST-PLAN.md` §4 and asserts every expected value. All use equity 100,000, nothing else open, ramp 1.0, and level L1 (base-rate `p_win` 0.54, `W` 1.30, `L` −1.00, so `ev_r` 0.242). Symbols are invented. The model values (level, base rates, `sigma_d`, `sigma_H`, `cost_ps`) are supplied by the `stub_models` fixture of `TEST-PLAN.md` §4, exactly as stated in each scenario.

### 20.1 WS-01 — PB2 intraday long, target reached

Inputs:

- Regime GREEN. Catalyst: 8-K Item 1.01, family `CONTRACT_WIN`, direction LONG; EDGAR acceptance 10:03:12 ET, first seen 10:03:40, so `available_at` 10:03:40. Components S 1.0, N 1.0, C 0.6, G 1.0.
- `pre_event_high` 410.40, `pre_event_low` 408.90, `pre_event_avg_vol` 20,000.
- Signal bar closes 10:42:00: `c` 411.69, `v` 60,000, `tr_bar` 0.80, `rel_vol_5` 2.6, `sigma_H(90)` 2.20, `cost_ps` 0.02.
- Next bar: open 411.80, high 412.10, low 411.60. A bar at 11:20 has high 418.20.

Expected:

| Step | Value |
|---|---|
| Age and score | 38 min 20 s → R 0.8 → score 89.0 (minimum 60) |
| Conditions | `pb2.r1` age ≤ 120; `pb2.r2` 411.69 > 410.40; `pb2.r3` 2.6 ≥ 2.0 and 60,000 ≥ 30,000; `pb2.r4` 0.80 ≤ 1.65 |
| Structural level, `d_struct` | 408.68; 3.01 (bounds 1.10 to 3.30) |
| `stop_dist`, stop | 3.01; 408.68 |
| `max_chase`, `entry_limit` | 0.7525; 412.44 |
| `risk_dist`, `target1` | 3.76; 418.08 |
| `valid_until` | 10:45:00 |
| Budget, `per_share_risk` | 250; 3.80 |
| `s_risk`, `s_position`, shares | 65; 60; 60 |
| `r_trade` | 228.00 |
| Entry fill | 411.82 at the 10:42 bar's open |
| Exit | Target at 418.08 on the 11:20 bar; reason `target1` |
| Result | +375.60; `net_r` 1.647 |

### 20.2 WS-02 — PB1 long, half exit, trailing stop

Inputs:

- Regime GREEN. Earnings result after the prior close with a guidance raise: `EARN_GUIDE_UP`. Filed 8-K Item 2.02 and an IR release agree: S 1.0, R 0.4, N 1.0, C 1.0, G 1.0.
- Prior close 400.00, open 412.40, `sigma_d_prev` 0.020. `or15_high` 415.00, `or15_low` 411.00.
- Signal bar closes 09:52:00: `c` 415.60; the two bars before closed 414.20 and 414.90; `vwap_session` 413.40 and below both earlier closes; `rel_vol_5` 1.8; SPY session return +0.001 with SPY `sigma_d` 0.008; `sigma_H(180)` 6.00; `cost_ps` 0.03.
- Next bar opens 415.70. Later a bar's high is 422.50. Later the best price reaches 425.00. Then a bar opens 421.60 with low 420.80. No 5-minute close is below VWAP before that.

Expected:

| Step | Value |
|---|---|
| `gap_pct`, `gap_z` | 0.0310; 1.526 |
| Score | 85.0 (minimum 55) |
| Conditions | `pb1.r1` to `pb1.r6` all pass; extension 2.20 ≤ 9.00 |
| Structural level, `d_struct` | 412.40; 3.20 (bounds 3.00 to 9.00) |
| `stop_dist`, stop | 3.20; 412.40 |
| `entry_limit`, `risk_dist`, `target1` | 416.40; 4.00; 422.40 |
| Budget, `per_share_risk` | 250; 4.06 |
| `s_risk`, `s_position`, shares | 61; 60; 60 |
| `r_trade` | 243.60 |
| Entry fill | 415.73 |
| First target | 30 shares at 422.40 → +200.10. Stop on the rest becomes 415.73 from the next bar |
| Trail | Best price 425.00 → stop 421.00 |
| Second exit | Bar low 420.80 ≤ 421.00 → fill 420.97; +157.20; reason `stop` |
| Result | +357.30; `net_r` 1.467 |

### 20.3 WS-03 — PB3 short, exit on SPY failure

Inputs:

- CPI released 08:30 ET, so the regime is AMBER and PB3's multiplier is 1.0. Macro components S 1.0, N 1.0, C 0.6, G 0.7.
- SPY `OR15` 598.00 to 600.00. SPY closes 597.80 at 09:57 and 597.60 at 09:58.
- Stock: `or15_high` 90.00, `or15_low` 88.80. Signal bar closes 09:58:00: `c` 88.60, `rel_vol_5` 1.4, `vwap_session` 89.20, `sigma_H(120)` 0.90, `cost_ps` 0.01. No earnings today, no opposite catalyst.
- Next bar opens 88.55. The SPY 5-minute bar closing 10:25 closes at 598.40. The stock's next 1-minute bar opens 88.20.

Expected:

| Step | Value |
|---|---|
| Age and score | 88 min → R 0.8 → 84.5 (minimum 45) |
| Conditions | `pb3.r1` two closes below 598.00; `pb3.r2` 88.60 < 88.80; `pb3.r3` 1.4 ≥ 1.25; `pb3.r4` 0.60 ≤ 1.35; `pb3.r5` clear |
| Structural level, `d_struct` | 89.49; 0.89 (bounds 0.45 to 1.35) |
| Stop | 89.49 |
| `entry_limit` | 88.3775 rounded toward the entry reference → 88.38 |
| `risk_dist`, `target1` | 1.11; 86.715 rounded toward the entry reference → 86.72 |
| Budget, `per_share_risk` | 250; 1.13 |
| `s_risk`, `s_position`, shares | 221; 282; 221 |
| `r_trade` | 249.73 |
| Entry fill (sell short) | 88.54 |
| Exit | SPY closes back inside its range → market exit; buy to cover at 88.21; reason `spy_failure` |
| Result | +72.93; `net_r` 0.292 |

### 20.4 WS-04 — DP1 daily pick, gap through the stop

Inputs:

- Earnings after the close of session D−1, so D is the reaction day. On D: close 100.00, prior close 96.00, SPY log return 0.002, `beta_60` 1.1, `sigma_d` 0.020, volume 3.0 million against a 20-session median of 1.6 million. Score 85.0.
- Session D+1 opens 100.60. Session D+3 opens 96.50.

Expected:

| Step | Value |
|---|---|
| Abnormal return | ln(100/96) − 1.1 × 0.002 = 0.0386, which is 1.93 × `sigma_d` (minimum 1.0) |
| Volume multiple | 1.875 (minimum 1.5) |
| `sigma_d$`, `entry_limit`, stop, `risk_dist` | 2.00; 101.00; 98.00; 3.00 |
| Cost per share | 0.05 |
| Budget, `per_share_risk` | 250; 3.10 |
| `s_risk`, `s_position` (10% cap), shares | 80; 99; 80 |
| Notional, `r_trade` | 8,080.00; 248.00 |
| Entry fill | 100.65 on D+1 |
| Exit | D+3 opens below the stop → fill 96.45, not 98.00; reason `stop` |
| Result | −336.00; `net_r` −1.355, a loss larger than planned risk because of the gap |

## 21. Extraction fields by family

Each family has a fixed schema in `tc.events.extraction.schema`. Fields marked * are direction-critical for the accuracy gate (`SPEC.md` §8.3). Every field extracted by Tier B or C carries its evidence quote.

| Family | Fields | Direction and eligibility |
|---|---|---|
| `EARN_GUIDE_UP`, `EARN_GUIDE_DOWN`, `GUIDANCE_UPDATE` | `guidance_dir`* (raise, reaffirm, cut, withdraw, none), `metric` (eps, revenue, other), `period`, `old_low`, `old_high`, `new_low`, `new_high`, `quote`* | raise → LONG; cut or withdraw → SHORT; reaffirm or none → not this family |
| `EARN_SURPRISE_ONLY` | `surprise_eps_pct`*, `surprise_rev_pct` | Sign of the EPS surprise. Research only for intraday; a DP1 variant when the absolute surprise is at least 5% |
| `CONTRACT_WIN` | `counterparty`, `value_usd`*, `term_months`, `is_new`* | LONG. Eligible only when `value_usd` is stated and `is_new` is true |
| `AGREEMENT_END` | `counterparty`, `reason`, `value_usd` | SHORT |
| `DILUTION` | `is_dilutive`*, `amount_usd`, `shares`, `pct_of_shares_outstanding`, `already_disclosed`* | SHORT. Ineligible when `already_disclosed` is true |
| `RESTATEMENT` | `non_reliance`*, `periods_affected` | SHORT when `non_reliance` is true |
| `EXEC_DEPARTURE` | `role`* (CEO, CFO, other), `successor_named`*, `effective_date` | SHORT only for CEO or CFO with no successor named |
| `ACTIVIST_STAKE` | `filer`, `pct`*, `is_new_position`*, `intent` | LONG when new and `pct` ≥ 5 |
| `INSIDER_CLUSTER_BUY` | Derived from Form 4 rows by Tier A; no text extraction | LONG when the cluster rule of `SPEC.md` §7.3 holds |
| `REGULATORY_LEGAL` | `outcome`* (favorable, adverse, mixed), `matter`, `quote`* | favorable → LONG; adverse → SHORT; mixed → ineligible |
| `MACRO_RELEASE` | `actual`, `consensus`, `surprise_dir`* | No stock direction; PB3 takes direction from SPY |

Tier A sources: Item numbers and form types for `AGREEMENT_END` (1.02), `DILUTION` (3.02 and offering forms), `RESTATEMENT` (4.02), `EXEC_DEPARTURE` (5.02), `ACTIVIST_STAKE` (Schedule 13D), and Form 4 fields. The remaining fields come from Tier B patterns, then Tier C where it is enabled.

## 22. Daily Picks definitions

- **Reaction day** for an earnings result: the first session whose open is after the result's `available_at`.
- **Abnormal return on the reaction day:** `ln(c_D / c_{D−1}) − beta_60 × ln(SPY c_D / SPY c_{D−1})`, on adjusted closes.
- **DP1 conditions:** `dp1.r1` abnormal return in the news direction ≥ 1.0 × `sigma_d`; `dp1.r2` volume ≥ 1.5 × the 20-session median; `dp1.r3` quality score ≥ 55; `dp1.r4` no earnings date inside the holding period.
- **Daily cost per share per side:** `round(max(0.01, 0.0005 × entry_limit), 2)`.
- **Which `sigma_d`.** `dp1.r1` uses the M3 prior-close forecast for the reaction day D, made after the close of D−1. Levels and sizing use the prior-close forecast for the entry session D+1, made after the close of D. `σ_d$ = sigma_d × c_D`.
- **Recency for DP1.** At the evening run the result is always older than one session, so the recency component `R` is fixed at 0.4. The score's maximum for a DP1 pick is therefore 85.0.
- **Regime for Daily Picks.** Allowed in GREEN at multiplier 1.0 and in AMBER at 0.5; blocked in RED (`regime_red`). The evening run uses the entry session's calendar layer and the statistical layer as of the close. The morning check re-evaluates with the pre-market regime, and RED then cancels the pick with reason `regime_red`.
- **Fills when minute bars exist** (live SIM and replay). Entry: a buy limit at `entry_limit` works from `T_open` to `T_open + 30m` and fills by the intraday fill model of §12; if it has not filled by then the pick is `unfilled`. Stop: watched on minute bars and filled by §12. The daily cost per share above applies in both cases. `FREE-TIER-PLAN.md` §7.4 governs backtests on daily bars, where an open above the limit is `unfilled` because a daily bar cannot show whether price came back inside the window.
- **DP2 features**, each computed on adjusted daily bars at the close of session `t`, winsorized at the 1st and 99th percentiles and z-scored across that session's universe:

| Id | Definition |
|---|---|
| `ret_5`, `ret_20`, `ret_60`, `ret_120` | `ln(c_t / c_{t−n})` |
| `rev_1` | `−ln(c_t / c_{t−1})` |
| `vol_20` | Standard deviation of daily log returns over 20 sessions |
| `volratio_5_20` | Mean volume over 5 sessions ÷ mean over 20 |
| `dist_52w_high` | `c_t / max(h over 252 sessions) − 1` |
| `gap_last` | `ln(o_t / c_{t−1})` |
| `beta_60` | As §2 |
| `sector_rel_20` | `ret_20` minus the median `ret_20` of the same sector in the universe |
| `days_since_earnings` | Sessions since the last earnings result, capped at 63 |
| `last_surprise_sign` | −1, 0, or +1 |

- **DP2 target:** `ln(c_{t+5} / o_{t+1})` minus the universe median of the same quantity.
- **DP2 score gate:** per-session Spearman correlation between score and target; its mean over sessions, with a session-block bootstrap interval.
- **Hold:** entry on session `t+1`; time exit at the close of session `t+5`, reason `hold_complete`.

## 23. Reason codes

One registry in `tc.core.reasons`. Gate block codes are in §9.

| Kind | Codes |
|---|---|
| Signal not formed | `stop_too_wide`, `cost_dominates`, `score_below_min`, `no_catalyst`, `outside_window`, `capability_missing` |
| Expiry | `validity_ended`, `window_ended`, `episode_ended`, `freshness_ended`, `price_left_band`, `rule_no_longer_true`, `catalyst_changed`, `entry_window_ended` |
| Exit | `stop`, `target1`, `target2`, `time_stop`, `vwap_exit`, `spy_failure`, `catalyst_broken`, `regime_exit`, `end_of_day`, `hard_flat`, `index_removal`, `hold_complete`, `earnings_exit`, `breaker_<name>`, `kill`, `manual_close` |
| Cancellation | `lock_<kind>`, `kill`, `regime_red`, `health_changed`, `paused`, `morning_adverse_catalyst`, `morning_earnings_in_hold`, `morning_checklist_failed` |
| Dismissal (owner picks one) | `not_at_desk`, `disagree_with_setup`, `enough_risk_today`, `know_something_else`, `other` |
| Watchlist | `watchlist_full`, `replaced_by_higher_priority` |

A stop reached after it was trailed or moved to the entry price still exits with `stop`.
