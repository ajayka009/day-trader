# DESIGN-SYSTEM v3 — Terminal

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set. The owner chose direction **A · Terminal** ⟨Q-37 ✓⟩.
- `UI-SPEC.md` says what each view contains and how it behaves. This file says how it looks. Where they differ on appearance, this file wins; on content and behaviour, `UI-SPEC.md` wins.
- Reference mock-ups, with every value inline: `design/reference/terminal-cockpit.reference.html` and `design/reference/terminal-phone.reference.html`. They are illustrations of this system, not production markup. The tokens below are the authority for appearance, and `TEST-PLAN.md` §13 is the authority for the sample values.

## 1. Character

Near-black, dense, exact. Figures are monospaced and line up in columns. Edges are square. One accent colour, amber, marks what needs the owner's attention now: the selected item, a running deadline, the primary action. Nothing decorative.

## 2. Tokens

Implemented as CSS custom properties in `web/src/tokens/tokens.css`. Components use tokens only; a literal colour, size, or font in a component fails review.

### 2.1 Colour

Contrast ratios were computed against the three surfaces (WCAG 2.x formula).

| Token | Value | Use | On `bg` | On `surface` | On `surface-selected` |
|---|---|---|---|---|---|
| `--tc-bg` | `#0B0E11` | Page background | — | — | — |
| `--tc-surface` | `#11161C` | Panels, status bar | — | — | — |
| `--tc-surface-selected` | `#1B222B` | Selected row, pressed toggle | — | — | — |
| `--tc-text` | `#E8EDF2` | Primary text and figures | 16.4 | 15.4 | 13.6 |
| `--tc-text-muted` | `#9BA7B4` | Labels, secondary text | 7.9 | 7.4 | 6.6 |
| `--tc-accent` | `#F2A93B` | Selection marker, countdown, primary button fill, AMBER regime | 9.7 | 9.1 | 8.0 |
| `--tc-on-accent` | `#0B0E11` | Text on an accent fill | 9.7 on accent | | |
| `--tc-accent-surface` | `#2A2110` | Fill behind accent text (slide track) | accent on it: 7.9 | | |
| `--tc-long` | `#5CC8FF` | Long, favourable result, pass | 10.3 | 9.7 | 8.5 |
| `--tc-short` | `#FF9A5C` | Short, adverse result | 9.2 | 8.7 | 7.7 |
| `--tc-critical` | `#FF6B6B` | Critical borders and fills | 7.0 (non-text) | 6.6 | — |
| `--tc-critical-text` | `#FF9A9A` | Critical text | 9.5 | 9.0 | 7.9 |
| `--tc-border` | `#26303B` | Hairlines between cells and panels (decorative) | 1.5 | 1.4 | — |
| `--tc-border-control` | `#5F6E80` | Outline of any interactive control | 3.7 | 3.5 | — |
| `--tc-band` | `#3A2E14` | Entry band on the chart | — | — | — |

Rules:

- Blue and orange carry direction and outcome, never red and green. Every use is paired with a sign, an arrow (▲ ▼), or a word.
- Red is reserved for critical states and the kill switch.
- The reference mock-ups outline secondary buttons with `#4A5868`, which is only 2.5:1 on the surface. Build with `--tc-border-control` instead.
- No gradients, no shadows, no transparency except the disabled state (§6).

### 2.2 Type

| Token | Value |
|---|---|
| `--tc-font-data` | `'IBM Plex Mono', ui-monospace, 'SF Mono', Menlo, monospace` |
| `--tc-font-text` | `'IBM Plex Sans', system-ui, sans-serif` |
| Weights | 400, 500, 600 |

Fonts are self-hosted in the web bundle, not loaded from a third party at run time.

| Style | Font | Size / line | Weight | Other | Used for |
|---|---|---|---|---|---|
| `label` | data | 10.5 / 14 | 400 | uppercase, tracking 0.08em, muted | Cell labels, panel titles |
| `data-s` | data | 11 / 15 | 400 | | Chips, footers, chart labels |
| `data` | data | 12.5 / 17 | 400 or 500 | | Table rows, status values |
| `data-m` | data | 13 / 18 | 500 | | Status bar values, buttons |
| `data-l` | data | 16 / 20 | 500 or 600 | | Metric values, symbols |
| `order` | data | 30 / 34 | 600 | tracking −0.01em | The order line, countdown on phone |
| `body` | text | 13 / 18 | 400 | | Sentences, quotes, help |
| `body-s` | text | 12 / 16 | 400 | muted | Hints |

Every figure uses the data font, so digits are fixed width. Phone sizes: `label` 11, `data` 13, `data-l` 18–20, `order` 26.

### 2.3 Space, shape, motion

| Token | Value |
|---|---|
| Spacing scale | 2, 4, 6, 8, 10, 12, 14, 16, 24 px (`--tc-space-1 … -9`) |
| Panel gap | 12 px |
| Panel padding | 12 px; header 8 × 12 |
| Row height | 37 px desktop (10 px vertical padding); 44 px minimum on phone |
| Radius | 2 px everywhere (`--tc-radius`) |
| Border | 1 px |
| Motion | 120 ms ease-out for state changes; none for layout. Honours reduced motion |
| Focus ring | 2 px `--tc-accent` outline, 2 px offset, on every focusable element |
| Minimum control height | 36 px desktop, 44 px phone; primary actions 44 px desktop, 60 px phone |

## 3. Meaning of colour by state

| State | Treatment |
|---|---|
| Feed `LIVE` | `text`; `DELAYED` and `SAMPLE` in `accent`; `DOWN` in `critical-text` on a `critical` outline |
| Health `HEALTHY` | `text`; `DEGRADED` and `RECOVERING` in `accent`; `DOWN` in `critical-text` |
| Regime `GREEN` | Outlined chip in `text`; `AMBER` filled `accent` with `on-accent` text; `RED` filled `critical` with `on-accent` text |
| Direction | Long `▲ LONG` in `long`; short `▼ SHORT` in `short` |
| Result | Positive with `+` in `long`; negative with `−` in `short`; zero in `text` |
| Check | `PASS` in `long`; `FAIL` in `short` with the failing value shown |
| Countdown | `accent`; in the last 30 seconds the digits invert to `on-accent` on an `accent` fill |
| Stale data | `text-muted` with the age shown; never the live colour |
| Lock or block | `accent` label with the unlock condition in `text-muted` |
| Critical alert | `critical` outline panel pinned above content, `critical-text` title |

## 4. Layout

- **Desktop, ≥ 1200 px:** status bar across the top; three columns below (queue 1 part, recommendation 2 parts, context 2 parts) with 12 px gaps and 12 px page padding; positions strip across the bottom. See the cockpit reference.
- **900–1199 px:** queue collapses to a 56 px rail of symbols; two columns.
- **< 900 px:** single column in the order status, selected recommendation, positions, queue; the phone reference shows the approval card.
- Panels stretch to fill the height. Only panel bodies scroll, never the page, on desktop.
- The status bar wraps to a second line before any cell is hidden. No cell is ever dropped.

## 5. Components

Each lives in `web/src/ds/` with a test and a story. Names are binding.

| Component | Anatomy and rules |
|---|---|
| `StatusCell` | Stacked `label` and `data-m` value; 8 × 14 padding; 1 px right border. Value colour by §3 |
| `Panel`, `PanelHeader` | `surface` fill, `border`, radius 2. Header: `label` title left, optional count or controls right, 1 px bottom border |
| `DataRow` | A full-width `button`. Grid columns: marker 12 px, symbol 48 px, playbook 34 px, direction 62 px, remainder. Selected: `surface-selected` and an amber `>` marker. 1 px bottom border |
| `Chip` | `data-s`, 1 × 6 padding, 1 px outline in its own text colour, or `border` for neutral |
| `MetricCell` | `label` over a `data-l` value on `bg`; cells sit in a 1 px `border` grid |
| `CheckRow` | Grid: name 84 px, count 44 px, `PASS` or `FAIL` 52 px, detail. Expands to list each condition with value and threshold |
| `OrderLine` | The `order` style: `BUY 60 @ LMT 412.30`. One line; never truncated |
| `Countdown` | `data-l` digits from a server deadline; §3 colour rule; announces at 30 s |
| `Button` | `primary`: `accent` fill, `on-accent` text. `secondary`: transparent, `text`, `border-control` outline. `danger`: transparent, `critical-text`, `critical` outline. All `data-m`, weight 600, tracking 0.06em, uppercase, with the key hint in brackets on desktop |
| `Segmented` | Two or more small buttons; selected one uses `surface-selected` fill |
| `HoldButton` | A `danger` button that fills left to right over 1 second while held, then fires |
| `SlideToApprove` | Phone only. 60 px track in `accent-surface` with an `accent` outline; a 60 px `accent` thumb with a double chevron; fires when dragged past 85% |
| `OrderTicket` | Panel with `OrderLine`, the bracket line, a `Copy` button, validity countdown, and the three fill actions (`UI-SPEC.md` §6.2) |
| `ActionCard` | An exit instruction: `critical` outline when urgent; first line is the action in `data-l`; `Acknowledge` as the primary button |
| `Table` | `data` rows, `label` headers, right-aligned figures, sticky header, row hover in `surface-selected` |
| `Chart` | §7 |
| `AlertBar` | Pinned strip for unacknowledged critical alerts; `critical` outline; `Acknowledge` inside it |
| `Drawer`, `Dialog`, `Toast` | `surface` fill, `border`, radius 2; dialogs trap focus; toasts last 5 seconds and never carry a money action |
| `Field` | `label` above; input on `bg` with `border-control`; allowed range and spec default in `body-s` below; error text in `critical-text` naming the problem |
| `Skeleton` | Blocks in `surface-selected` matching the final layout; no shimmer when reduced motion is on |

## 6. Interaction states

| State | Treatment |
|---|---|
| Hover | Rows: `surface-selected`. Buttons: primary lightens to `#FFC566`; outlined buttons gain a `surface-selected` fill |
| Focus | The focus ring of §2.3, always visible for keyboard focus |
| Pressed | 1 px inward offset; no colour change |
| Disabled | 45% opacity, `not-allowed` cursor, and a visible reason beside or below the control |
| Pending | The control shows its label with a three-dot progress and ignores input until `command.result` arrives |
| Selected | `surface-selected` plus the amber marker |

## 7. Chart

One wrapper around Lightweight Charts in `web/src/chart/`. Styles are fixed so a line always means the same thing.

| Element | Style |
|---|---|
| Background, grid | `surface`; horizontal grid lines in `border`; no vertical grid |
| Price | Candles with `text` wicks and outlines; up bodies hollow, down bodies filled `text-muted`. Colour is not used for candle direction |
| VWAP | 1 px dotted line in `text-muted`, labeled `VWAP` |
| Pre-event range or opening range | Filled box in `surface-selected`, labeled |
| Entry band | Filled box in `band` from `entry_ref` to `entry_limit`, labeled `ENTRY ≤ price` in `accent` |
| Stop | 1 px dashed line in `short`, labeled `STOP price` |
| Target | 1 px dashed line in `long`, labeled `TARGET price` |
| Catalyst marker | 1 px solid vertical line in `accent` with a short label |
| Fills | Small squares in `text` at fill price and time |
| Axes | `data-s` labels in `text-muted`; time axis in Eastern time |
| Attribution | The library's required notice and link, shown in the chart corner |

The static reference mock-ups draw price as a line for simplicity; the built chart uses candles as specified here.

## 8. Phone

- Single column, 16 px page padding, 14 px gaps.
- The status area is two lines: feed, regime, venue and mode, clock; then day result, open risk, locks.
- The approval card follows the phone reference: symbol and chips, `OrderLine`, a 2 × 2 `MetricCell` grid, the win line, three `CheckRow`s collapsed to name and result, `WHY` and `CHART` buttons, the countdown, `SlideToApprove`, `DISMISS`.
- Critical instructions take the full screen with `Acknowledge` as the only primary action.

## 9. Rules for whoever builds it

1. Tokens only. To add a colour or size, add a token here first, with its contrast ratios.
2. Every figure in the data font.
3. Direction and outcome are never shown by colour alone.
4. No element that is not in `UI-SPEC.md`. No decoration.
5. Visual regression tests compare the Cockpit and the phone card against stored baselines at 1440 × 960 and 390 × 844 (`TEST-PLAN.md` §7).
6. A change to a token or component rule here needs a decision record.
