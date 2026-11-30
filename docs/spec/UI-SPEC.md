# UI-SPEC v3 — The Trading Cockpit

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set; `SPEC.md` § references point there. Labels (`⟨A-n⟩`, `⟨Q-nn⟩`, `[calibrate]`, `[needs-check]`) mean what `SPEC.md` §0 says.
- Priority: the UI is the first-priority deliverable ⟨A-8⟩. Design work starts in M0, a clickable prototype of every view ships in M1, and no milestone closes without its UI quality gates (§14).
- Change from v2: v2 banned every chart. v3 keeps the rule that every element must support a decision, and allows the charts that do.

## 1. Experience goals (measurable)

| # | Goal | How it is measured |
|---|---|---|
| X1 | **Understand in 10 seconds.** A recommendation's side, size, entry limit, stop, and reason are read correctly at a glance | Usability test: at least 90% of test recommendations read correctly within 10 s |
| X2 | **Act in 15 seconds.** From alert tap to an approved ticket on the phone | Median ≤ 15 s in testing |
| X3 | **Always know if it is safe to act.** Feed, health, regime, venue, and mode are answerable from the status bar alone | Tested by asking, with the rest of the screen hidden |
| X4 | **No accidental money actions** | Zero unintended approvals, dismissals, or kill-switch triggers across test sessions |
| X5 | **Fast** | Budgets in §12 met on a 13-inch laptop and a mid-range phone |
| X6 | **Trustworthy numbers.** Any figure on screen traces to its source in at most two interactions | Audit of every figure in the Cockpit |
| X7 | **Usable by everyone** | WCAG 2.2 AA audit passed (§11) |
| X8 | **Calm.** Nothing on screen urges a trade | Review against the banned list in §3 |

## 2. Who uses it, where, and on what

- One owner at launch ⟨A-4⟩, trading real money on the recommendations ⟨A-7⟩. A few users later; the role model in `SPEC.md` §21.1 is designed for now and switched on at M9.
- Devices ⟨Q-36 ✓⟩: a desktop or laptop is the main surface during market hours; a phone is the companion for alerts, approvals, and exits when away from the desk.
- Delivery: one responsive web application, installable on the phone as a progressive web app. No native app in v1 ⟨Q-36 ✓⟩.
- Conditions to design for: time pressure, split attention, a phone used one-handed, bright light, and a patchy mobile connection.

## 3. Experience principles

1. **Decision-first.** Every element supports a decision or an action. If nobody can say which, it is removed.
2. **Glanceable hierarchy.** What to do, at what price, with what risk comes first. Why comes second. Everything else is one step away.
3. **Honest uncertainty.** A probability never appears without its sample size and interval. A base rate is labeled a base rate. Level L1 or L2 is always shown.
4. **State is never ambiguous.** Each recommendation has exactly one status. Stale data looks stale. Sample data says SAMPLE.
5. **Safe by design.** Money actions need a deliberate gesture. Protective actions (pause, kill) are always one step away.
6. **Keyboard-first on desktop, thumb-first on phone.**
7. **Calm.** Motion is functional and brief. Colour means something.
8. **Explain, then get out of the way.** No paragraphs in the working views. Help lives behind a key.

**Banned:** decorative imagery, news thumbnails, logos in data rows, sentiment gauges, streaks, badges, confetti, leaderboards, countdowns that are not real deadlines, and any wording that implies certainty ("sure", "safe", "guaranteed").

**Allowed because they carry decisions:** a price chart with the trade's levels; an equity curve in Review; calibration and event-study charts in Research; the status colours.

## 4. Information architecture

```text
Cockpit        today's recommendations and open positions          (home)
Positions      open positions, orders, exits, the day's ledger
Events         calendar · catalyst inbox · review queue · labeling
Review         daily review · journal · trade replay · analytics
Research       hypotheses · event studies · gates · models · experiments
System         health · feeds · incidents · drills · audit log · versions
Settings       autonomy · risk · playbooks · universe · alerts · integrations · account
```

The status bar, alert centre, command palette, and kill switch are present on every view.

## 5. Global shell

### 5.1 Status bar (always visible, every view)

| Item | Shows | Why it is there |
|---|---|---|
| Feed | `LIVE` / `DELAYED` / `SAMPLE` / `DOWN` plus data age | Is the data current enough to act on |
| Health | `HEALTHY` / `DEGRADED` / `DOWN` / `RECOVERING` (`SPEC.md` §11.2) | Is the system able to protect positions |
| Regime | `GREEN` / `AMBER` / `RED` plus revision count | How much risk today allows |
| Session | Pre-market, open, exits-only, closed; next deadline | What is allowed right now |
| Clock | Eastern time, to the second | The reference for every age and deadline |
| Venue · mode | For example `ADVISORY · MANUAL`, with the reason if an escalator applies | Who approves, and where it executes |
| Day result | Dollars and percent of equity | Position against the breakers |
| Risk used | Open planned risk and exposure against their caps | Room for the next trade |
| Locks | Any tripped breaker, with its unlock condition | Why entries are blocked |
| Kill switch | Press-and-hold control | Stop everything |

Feed states: `LIVE` when the last market message is at most 10 s old in the regular session; `DELAYED` at 11–120 s or under a delayed entitlement; `DOWN` beyond 120 s or disconnected; `SAMPLE` for fixture data, always labeled. When the market is closed and the engine is connected, the label reads `quiet — market closed`.

Rules: `DOWN` or a health state other than `HEALTHY` disables Approve and says why. Closing and flattening still work, on the last marks, labeled stale. `SAMPLE` is never presented as live.

### 5.2 Command palette and keyboard

A command palette (`Ctrl/Cmd + K`) reaches every view, symbol, recommendation, setting, and action. Full key map in §10.1. Every action available by mouse is available by keyboard.

### 5.3 Alert centre

A drawer listing alerts by priority (§8), each linking to the exact object. Unacknowledged critical alerts stay pinned above the content on every view.

## 6. Views

### 6.1 Cockpit

The home view. Three columns on desktop: the queue, the selected recommendation, and its context. A strip of open positions sits below.

```text
┌ Status ───────────────────────────────────────────────────────────────────────────────────────┐
│ ● LIVE 2s │ HEALTHY │ AMBER r2 │ Open · exits-only 15:30 │ 10:42:07 ET │ ADVISORY·MANUAL │      │
│ Day +$310 (+0.31%) │ Risk $304 of $1,500 · Exposure 49% │ No locks │                 [■ KILL]  │
├ Queue ─────────────────┬ Recommendation ───────────────────────┬ Context ──────────────────────┤
│ ▸ NVDA  PB2  Long      │ NVDA · Long · PB2 · Level L2          │ Chart 1m | 5m                 │
│   EV +0.24R   2:41 left│ BUY 60 @ limit 412.30                 │  price · VWAP · pre-event     │
│ ▸ JPM   PB3  Short     │ Stop 409.85    Target 415.97          │  range · entry band · stop ·  │
│   blocked: sector cap  │ Risk $149 (0.15%)   Reward 1.5 R      │  target · catalyst marker     │
│ ▸ LLY   PB1  Long      │ Win 54%  (n 212, 47–61%)  EV +0.24 R  │                               │
│   expired 10:31        │ Why   ✓ rule 4/4  ✓ catalyst 94       │ Catalyst                      │
│                        │       ✓ risk 10/10                    │  8-K Item 1.01 · 10:03 ET     │
│                        │ Age 19s · valid until 10:45:07        │  "…evidence quote…"  source ↗ │
│                        │ [ Approve  A ]   [ Dismiss  D ]       │ Similar past trades (table)   │
├ Positions ─────────────┴───────────────────────────────────────┴───────────────────────────────┤
│ MSFT Long 58 · +0.6 R · stop 421.10 · half taken │ XOM Short 210 · −0.2 R · 34m to time stop   │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

All values in the sketch are illustrative.

**Queue.** Every recommendation of the session, one status each (§7). Default order: actionable first by time remaining, then blocked, then finished. Each row: symbol, playbook, direction, expected value, and either time remaining or the reason it is not actionable. Filters by status, playbook, and venue.

**Recommendation panel — complete field list, in reading order:**

1. Symbol, direction, playbook, level (L1 or L2).
2. The order: side, shares, limit price, stop, target or targets, time limit.
3. Risk in dollars and percent of equity; reward in R.
4. Model line: win probability with sample size and interval; expected value in R; at L1, the words "base rate".
5. **Why** — three collapsible checklists:
   - *Rule:* each rule condition with its live value against its threshold.
   - *Catalyst:* family, quality score with its S, R, N, C, G parts, source, event time, the evidence quote, and a link to the source document.
   - *Risk:* every risk-gate check with its value and pass or fail (limits, exposure, concentration, regime, breakers, size).
6. Age since creation and the validity deadline, as a countdown that changes appearance in its last 30 seconds.
7. Venue, autonomy mode, and any escalator that applied.
8. Actions (§6.2).

Recommendation age and catalyst age are separate numbers and are never merged.

**Context panel.**

- *Chart* (built in ⟨Q-38⟩): 1-minute and 5-minute candles for the session with volume; VWAP; the opening range or pre-event range the rule used; the entry band; stop and target lines; a marker at the catalyst's time. Nothing else is drawn by default.
- *Catalyst card:* as above, with the full extraction record one step away.
- *Similar past trades:* the base-rate table for this family and playbook — count, win rate, average win, average loss, expected value, intervals — and the ten most recent instances with their results.

**Positions strip.** One chip per open position: symbol, direction, shares, result in R, stop, and the next scheduled exit. Selecting a chip opens it in Positions.

### 6.2 Approval flows

| Mode | What the owner sees and does |
|---|---|
| `MANUAL` | **Approve** runs the full re-validation (`SPEC.md` §14.4). Pass: the order is sent, or in ADVISORY the ticket opens. Fail: the status becomes `blocked` or `expired` and the failing check is named |
| `ASSISTED` | A countdown ring on the recommendation. **Veto** stops it. If the countdown ends, the system re-validates and executes |
| `AUTO` | The recommendation appears already `approved`. The owner is informed, and can pause entries or use the kill switch |

**Dismiss** always asks for a reason: one tap from a short list, with optional text. A dismissal can be undone while the recommendation is still valid. An approval cannot.

**ADVISORY ticket.** After Approve:

```text
┌ Place this at your broker ─────────────────────────────┐
│ BUY 60 NVDA   LIMIT 412.30   Day order                 │
│ Attach:  STOP 409.85     TARGET 415.97   (bracket)     │
│ Valid for 2:22                              [ Copy ]   │
├────────────────────────────────────────────────────────┤
│ [ Filled as ticketed ]  [ Filled differently… ]        │
│ [ Not taken ]                                          │
└────────────────────────────────────────────────────────┘
```

- "Filled differently" takes the actual price and shares; risk and R are recomputed from the real fill.
- "Not taken" records a reason and sets `dismissed`.
- If nothing is confirmed before the validity ends, the status becomes `expired` and the owner is told to cancel any resting order.
- Where a read-only broker connection exists ⟨Q-02⟩, a detected fill pre-fills the confirmation.

### 6.3 Positions

- **Open positions:** symbol, playbook, direction, shares, entry, mark, stop, targets, unrealized result in dollars and R, time to the time stop, and the next instruction.
- **Exit instructions (ADVISORY):** each shown as an action card with what to do, at what price, and why; **Acknowledge**, then fill capture.
- **Orders and fills:** the working order list and the session's fills with their source.
- **Ledger:** the day's realized result, costs, and each breaker's distance to trigger.
- **Actions:** close a position; flatten all; pause entries; kill switch. In ADVISORY, close and flatten produce instructions and ask for fill capture.
- With no feed, marks may be entered by hand and are labeled manual.

### 6.4 Events and the review queue

- **Calendar:** earnings dates with before-open or after-close timing and status; macro releases with their blackout windows; early-close days; avoidance blocks in force today.
- **Catalyst inbox:** the stream of event records with family, quality score, eligibility, and the reason when ineligible. Filters by pillar, family, symbol, and eligibility.
- **Review queue:** abstained extractions and the sampled 5% (`SPEC.md` §8.3). Each item shows the source document beside the extracted fields, with every evidence quote highlighted in place. Actions: accept, correct a field, or mark ineligible. Corrections are stored as labels, not as edits to the original record.
- **Labeling tool:** the same layout, used to build the gold sets ⟨Q-19⟩, with progress per family against the target count.

### 6.5 Review and journal

- **Daily review**, drafted by the system after the close: trades and results in dollars and R; rule adherence; recommendations that were blocked, expired, dismissed, or vetoed, each with what the shadow book says would have happened; the execution gap between real and simulated fills; breaker events; data and health incidents.
- **Decision value:** over a chosen period, the result of approved recommendations against dismissed and expired ones. This tells the owner whether their own filtering is helping.
- **Trade replay:** any trade bar by bar, showing only what the system knew at each moment.
- **Journal** ⟨Q-40⟩: notes and tags per trade and per day.
- **Equity curve and drawdown**, per venue, with the breaker levels drawn.

### 6.6 Research

- **Hypotheses:** each record with its written prediction beside the actual result (`SPEC.md` §9.8), pre-screen result, and trial count.
- **Event studies:** per family — reaction curves, traded results, placebo comparison, intervals.
- **Gate board:** a grid of playbooks by gates G0–G9 showing pass, fail, pending, or insufficient, each linking to its report. Includes the shock-day report and the challenge review with its answers.
- **Models:** a card per model version with validation metrics, the calibration plot, live monitoring against expectation, and demotion history.
- **Experiments:** the full run log.
- **Re-validation:** the quarterly schedule and results.

### 6.7 System

- **Health timeline** for the session; feed latency and completeness for both feeds; cross-feed differences.
- **Incidents**, with status and resolution notes.
- **Drills:** the reliability-drill history (`SPEC.md` §20.6).
- **Audit log:** searchable by time, actor, action, and object.
- **Versions:** the strategy bundle and runtime config in force, with history.
- **Integrations:** each vendor connection's status and last successful call.

### 6.8 Settings

One page per group. Every field shows its allowed range and the spec default. A save is validated as a whole; a rejected save names the field and writes nothing.

- **Autonomy** (`SPEC.md` §14): default mode per venue and per playbook; the escalator list with on/off where the spec allows; the veto window; the pre-market confirmation policy. A panel states **the effective mode right now and why**.
- **Risk:** the overlay on `SPEC.md` §13.1. It can only narrow. A widening value is refused with an explanation of what a spec change would involve.
- **Playbooks:** on or off; score minimums; current level and gate status, read-only.
- **Universe:** the current tradable list with reasons for exclusions; a per-symbol deactivate overlay.
- **Attended windows** for ADVISORY ⟨Q-21⟩.
- **Alerts:** channels, per-priority routing, quiet hours, escalation contacts, and a "send test" button.
- **Integrations:** vendor status and key names; never the secrets themselves.
- **Account:** sign-in methods and session list.

Any change to an evidence-affecting setting during a forward test shows a warning that it restarts the test, before the save (`SPEC.md` §19).

### 6.9 Phone companion

The phone is for alerts, approvals, exits, and a glance at state. It is not a reduced desktop.

```text
┌──────────────────────────────┐
│ ● LIVE  AMBER  ADVISORY·MAN  │
│ Day +$310      No locks      │
├──────────────────────────────┤
│ NVDA  Long  PB2  L2          │
│ BUY 60 @ ≤ 412.30            │
│ Stop 409.85  Target 415.97   │
│ Risk $149 · EV +0.24 R       │
│ Win 54% (n 212, 47–61%)      │
│ Why ▸   Chart ▸              │
│ ⏳ 2:41                      │
│ ┌──────────────────────────┐ │
│ │  slide to approve  ▶▶    │ │
│ └──────────────────────────┘ │
│        Dismiss               │
└──────────────────────────────┘
```

- Approve is a slide, not a tap. Dismiss is a tap followed by a reason.
- Critical exit instructions open full screen with **Acknowledge** as the only primary action.
- The kill switch is reachable from the status area with press-and-hold.
- Research, Settings beyond alerts, and the labeling tool are desktop-only in v1.

### 6.10 First run, empty, and sample states

- **First run:** a short checklist — connect data, confirm risk limits, choose autonomy modes, test alerts — each linking to its setting.
- **Empty states** say what will appear and when ("No recommendations yet. Entries can begin at 09:35 ET.").
- **Blocked states** say why and what clears them ("Entries locked: daily halt. Unlocks at tomorrow's pre-market.").
- **Sample mode:** a persistent SAMPLE label; actions work on sample data only.

### 6.11 Daily Picks, data quality, and replay

Added with `FREE-TIER-PLAN.md`.

- **Daily Picks tab.** The Cockpit has two tabs, `Intraday` and `Daily`. The Daily tab lists the picks for the next or current session with the same recommendation panel, plus: holding period, sessions held so far, and a fixed notice that an overnight gap can lose more than the planned risk. The chart shows daily candles with entry limit, stop, and the planned exit date.
- **Data-quality banner.** Every recommendation and every order ticket shows the data tier and, in plain words, each degraded input (for example "price from one exchange", "no second feed", "spread not checked"). The banner cannot be dismissed. On the free tier the order ticket adds: "Confirm the current quote at your broker before placing this order."
- **Feed cell.** The status bar's Feed cell names what the feed is: `LIVE · one exchange`, `DELAYED 15m`, `SAMPLE`, `REPLAY`, or `DOWN`. `REPLAY` is a sixth feed state.
- **Watchlist.** On the free tier the Intraday tab shows the day's watchlist, each symbol's reason and priority, and any candidate that did not fit.
- **Replay mode.** Any stored session can be replayed from the System view at 1× to 60× speed. The whole UI behaves as live, with a permanent `REPLAY` label and the replayed date and time in the clock cell. Replay runs on its own replay account and never touches a live or real-money account.
- **Capabilities.** The System view lists what today's data can and cannot do, which rules are disabled or degraded as a result, and which upgrade step would change each.
- **Level L0.** A playbook shown for demonstration before it has passed its gates is labeled "Research — not validated" and has no Approve control.

## 7. Recommendation lifecycle

Exactly one status at any moment.

| From | To | Cause |
|---|---|---|
| (created) | `pending` | Signal passed the risk gate |
| (created) | `blocked` | Risk gate refused; reason shown |
| `blocked` | `pending` | Gate passes at a later bar within the same episode; the recommendation is re-priced |
| `blocked` | `expired` | Episode, window, or freshness ended |
| `pending` | `approved` | Owner approved, or policy (`AUTO`, or `ASSISTED` after the veto window) |
| `pending` | `dismissed` | Owner dismissed, with a reason |
| `dismissed` | `pending` | Owner undid the dismissal while the recommendation was still valid |
| `pending` | `vetoed` | Owner vetoed during the `ASSISTED` window |
| `pending` | `expired` | Validity, window, or freshness ended |
| `pending` | `cancelled` | A lock, the kill switch, a regime downgrade, or a health change |
| `approved` | `working` | Order sent, or ADVISORY ticket shown |
| `approved` | `blocked` or `expired` | Re-validation failed at approval |
| `working` | `open` | Filled |
| `working` | `unfilled` | Not filled within validity |
| `working` | `expired` | ADVISORY: the ticket was not confirmed before validity ended |
| `working` | `dismissed` | ADVISORY: owner chose "not taken" |
| `working` | `cancelled` | A lock, the kill switch, or a health change |
| `open` | `closed` | Position fully exited |

Final statuses: `closed`, `vetoed`, `expired`, `unfilled`, `cancelled`, and `dismissed` once its validity has ended. Each stores its time, actor, and reason.

## 8. Alerts and escalation

| Priority | Examples | Delivery ⟨Q-33⟩ | If not acknowledged |
|---|---|---|---|
| P1 Critical | Exit now; system DOWN with open positions; residual position at the hard-flat check; a breaker tripped with ADVISORY positions open | Push with sound, in-app takeover, text message | Repeats at 60 s; then a voice call; continues until acknowledged |
| P2 Action | New recommendation in `MANUAL` or `ASSISTED`; move stop; take partial | Push with sound, in-app | Expires with the item's validity |
| P3 Notice | Fill; auto-approved entry; regime change; breaker state; model demotion; family paused; feed failover | In-app; push optional | — |
| P4 Digest | Pre-market brief; daily review ready | Push at a set time; email optional | — |

Rules:

- The first words of an alert state the action ("Exit XOM now — time stop").
- Every alert links to the exact object.
- Quiet hours never apply to P1.
- Duplicates collapse into one alert with a count.
- Acknowledgements are recorded with time and device.
- The alert path is tested each morning in ADVISORY (`SPEC.md` §16, checklist item 8).

## 9. Design system

- **Tokens** for colour, type, spacing, radius, elevation, and motion. No hard-coded values in components.
- **Colour roles:** surface, text, border, accent, long, short, gain, loss, warning, critical, info, and the four feed and three regime states. Direction and outcome are never shown by colour alone; each is paired with a label or a sign. The palette is checked for the common colour-vision deficiencies.
- **Theme:** the **Terminal** direction — near-black, dense, monospaced figures, square edges, amber accent — is the v1 theme ⟨Q-37 ✓⟩. Its tokens and component rules are in `DESIGN-SYSTEM.md`, and the chosen mock-ups are saved in `design/reference/`. A light theme is not built in v1.
- **Type:** one interface family with tabular numerals for every figure, so columns of numbers align and do not jitter as they update.
- **Density:** comfortable and compact.
- **Spacing:** a 4-point grid.
- **Motion:** at most 200 ms, only to show a change of state. Honours the reduced-motion setting.
- **Components:** status pill, countdown, recommendation card, checklist, order ticket, action card, table, chart frame, drawer, dialog, toast, form field with range hint, press-and-hold button, slide-to-confirm.
- **Charts:** one charting component with fixed line styles for VWAP, range, entry band, stop, and target, so the same line always means the same thing.

## 10. Interaction standards

### 10.1 Keyboard (desktop)

| Key | Action |
|---|---|
| `J` / `K` | Next / previous recommendation |
| `Enter` | Open the selected item |
| `A` | Approve |
| `D` | Dismiss |
| `V` | Veto |
| `C` | Copy the ticket |
| `F` | Filled as ticketed |
| `P` | Pause or resume entries |
| `G` then `C` `P` `E` `R` `H` `S` `T` | Go to Cockpit, Positions, Events, Review, Research, System, Settings |
| `Ctrl/Cmd + K` | Command palette |
| `Shift + K`, hold 1 s | Kill switch |
| `?` | Key map and help |
| `Esc` | Close the current layer |

Single-key shortcuts are inactive while a text field has focus.

### 10.2 Confirmation

- **Money actions** (approve, close, flatten): one deliberate action — a named key, a button, or a slide on the phone. Never a default-focused button, never triggered by `Enter` alone.
- **Kill switch:** press and hold for one second, on every device. No typed confirmation; speed matters more.
- **Config changes** affecting risk or autonomy: a review step showing before and after.

### 10.3 Errors, loading, and connection

- An error says what happened, what state things are in now, and what to do next.
- Loading uses layout-matching placeholders, never a blank view.
- On connection loss: a banner within 2 seconds; money actions disabled; automatic reconnection; a full state resync on return, with anything that changed while away called out.
- Stale figures show their age and are styled as stale. A stale number is never shown as if it were current.

## 11. Accessibility

WCAG 2.2 level AA.

- Everything operable by keyboard, with a visible focus indicator.
- Text contrast at least 4.5 to 1; interface elements at least 3 to 1.
- Screen-reader names for every control. New recommendations are announced politely; P1 alerts are announced assertively.
- No information by colour alone.
- Touch targets at least 44 pixels on the phone.
- Usable at 200% zoom and at a 320-pixel width.
- Reduced-motion and high-contrast settings honoured.
- Deadlines are real trading deadlines and cannot be extended; this is stated in the accessibility notes, and alerts give as much lead time as the rules allow.

## 12. Performance budgets

| Measure | Budget |
|---|---|
| First load, largest content visible | ≤ 2.0 s on broadband; ≤ 3.5 s on a mid-range phone on 4G |
| Response to any interaction | ≤ 100 ms |
| Server event to visible update | ≤ 1 s at the 95th percentile |
| Approve round trip | ≤ 500 ms at the 95th percentile |
| Chart draw or timeframe switch | ≤ 300 ms |
| Queue scrolling | 60 frames per second with 200 rows |
| Reconnect and resync | ≤ 3 s after the network returns |

Budgets are enforced in continuous integration on a fixed test profile.

## 13. Content rules

- **Numbers:** prices to 2 decimals; shares as whole numbers; money with sign and currency; percentages to 1 or 2 decimals; R to 2 decimals with sign; probabilities as whole percentages followed by sample size and interval.
- **Time:** Eastern time everywhere, with local time on hover or tap ⟨Q-39⟩. Ages as `42s`, `7m`, `1h 05m`.
- **Words:** plain verbs for actions (Approve, Dismiss, Close, Flatten). The same word for the same thing on every view.
- **Reasons:** every block, expiry, lock, and refusal shows its reason in plain language, with the value that caused it.
- **Never:** "guaranteed", "safe", "sure", "can't lose", or a probability without its sample size.

## 14. UX quality gates

A milestone with UI in it does not close until these pass.

| # | Gate |
|---|---|
| U-1 | Every recommendation on screen has exactly one status from §7 |
| U-2 | Every probability shows sample size and interval; L1 figures are labeled base rates |
| U-3 | The status bar is present on every view and matches engine state within 1 s |
| U-4 | Approve is disabled, with a reason, whenever feed is `DOWN` or health is not `HEALTHY` |
| U-5 | Sample data is labeled on every view where it appears |
| U-6 | Every state-changing action writes one audit event with actor, time, and reason |
| U-7 | Lock and breaker displays equal a recomputation from the ledger |
| U-8 | Recommendation age and catalyst age are separate; countdowns match server deadlines within 1 s |
| U-9 | Settings saves that widen risk or are out of range are refused whole, naming the field |
| U-10 | The UI holds no credentials and has no path that sends a live order |
| U-11 | Goals X1, X2, and X4 met in a scripted usability round with the owner |
| U-12 | Accessibility audit (§11) and performance budgets (§12) passed |
| U-13 | Decision-first audit: every element names its decision; nothing from the banned list in §3 is present |
| U-14 | The alert ladder (§8) delivers, escalates, and records acknowledgement in an end-to-end test |

## 15. Design process and deliverables

| When | Deliverable |
|---|---|
| M0 | Discovery session with the owner covering ⟨Q-36 ✓⟩–⟨Q-40⟩; a review of reference products the owner likes; three visual directions; one chosen |
| M1 | Tokens and component library; a clickable prototype of every view on sample data; usability round 1 with five scripted tasks (read a recommendation, approve by keyboard, capture a fill, respond to an exit alert, find why an entry is locked); the phone flow is tested in round 2 |
| M2–M4 | Events, Research views built against real data as each backend lands |
| M5 | Live Cockpit and remaining views; usability round 2 on the live build; gates U-1 to U-14 |
| M7 | Usability round 3 during the shadow-advisory period, on the real workflow; the measured decision delays feed `SPEC.md` §17.6 |
| Ongoing | A design-debt list reviewed at each milestone close |
