# API v3 — The Contract Between Engine and UI

- Status: draft v3.0, 2026-11-29. Part of the v3 spec set. Names match `TECH-DESIGN.md` §9 and `DATA-MODEL.md`.
- The API is implemented in `tc.api` (FastAPI). Its OpenAPI document is generated from the Pydantic models and committed at `docs/openapi.json`; the web client is generated from that file. A hand-written client type is a defect.

## 1. Conventions

- Base path `/v1`. JSON only. UTF-8.
- **Authentication:** every request and the WebSocket handshake carry the identity provider's token. The server derives `tenant_id`, `user_id`, and role from it; clients never send them.
- **Times:** ISO 8601 UTC with `Z`, millisecond precision. The UI converts to Eastern time.
- **Prices and money:** JSON strings holding decimals (`"412.30"`), never floats. Shares are integers. Ratios and probabilities are numbers.
- **Ids:** UUID strings.
- **Lists:** `{"items": [...], "next_cursor": "..." | null}`; request with `?cursor=` and `?limit=` (default 100, maximum 500).
- **Errors:** `{"code": "...", "title": "...", "detail": "...", "field": "..." | null}` with a matching HTTP status. Codes are in §6.
- **Writes:** there is exactly one write endpoint, `POST /v1/commands` (§4). Everything else is a read.
- **Versioning:** additive changes only within `/v1`. Removing or renaming a field needs `/v2`.

## 2. Read endpoints

| Method and path | Returns | Notes |
|---|---|---|
| `GET /v1/status` | `Status` (§3.1) | Everything the status bar needs |
| `GET /v1/recommendations?session_date=&venue=&status=` | list of `Recommendation` | Default: today, all venues |
| `GET /v1/recommendations/{id}` | `Recommendation` with full `why` | |
| `GET /v1/recommendations/{id}/similar` | Base-rate table and the ten most recent instances | `UI-SPEC.md` §6.1 |
| `GET /v1/positions?venue=&status=` | list of `Position` | |
| `GET /v1/instructions?status=` | list of `ExitInstruction` | ADVISORY |
| `GET /v1/orders?session_date=` , `GET /v1/fills?session_date=` | lists | |
| `GET /v1/ledger?venue=&session_date=` | Day result, costs, breaker distances | |
| `GET /v1/bars?symbol=&tf=1m\|5m&session_date=` | Bars plus the level overlay for an open recommendation or position | Chart data |
| `GET /v1/calendar?from=&to=` | Earnings dates, macro releases with blackout windows, early closes, avoidance blocks | |
| `GET /v1/events?pillar=&family=&symbol=&eligible=` | list of `EventSummary` | Catalyst inbox |
| `GET /v1/events/{record_id}` | Event with classification, extraction record, and source link | |
| `GET /v1/review-queue?status=` | list of `ReviewItem` | |
| `GET /v1/labels/progress` | Labeled count against target, per family | |
| `GET /v1/reviews/daily?session_date=&venue=` | `DailyReview` | |
| `GET /v1/reviews/decision-value?from=&to=&venue=` | Approved against dismissed, expired, vetoed, with shadow results | |
| `GET /v1/reviews/replay/{position_id}` | Bar-by-bar record of what was known when | |
| `GET /v1/journal?from=&to=` | list of notes | |
| `GET /v1/research/hypotheses`, `/event-studies`, `/gates`, `/models`, `/experiments`, `/revalidation` | Research view data | Read models over `DATA-MODEL.md` §6 |
| `GET /v1/system/health`, `/feeds`, `/incidents`, `/drills`, `/versions`, `/integrations` | System view data | |
| `GET /v1/system/audit?actor=&action=&object=&from=&to=` | list of audit events | |
| `GET /v1/config` | Current runtime config, its version, and per-field allowed ranges and spec defaults | |
| `GET /v1/config/effective-mode?venue=&playbook=` | The mode in force right now and why | `UI-SPEC.md` §6.8 |
| `GET /v1/alerts?unacknowledged=` | list of `Alert` | |
| `GET /v1/commands/{id}` | `CommandResult` | For clients that missed the stream message |
| `GET /v1/healthz` | Liveness, no authentication | |

## 3. Object shapes

Only the main objects are shown. Each is a Pydantic model in `tc.api.schemas`, which is the authority.

### 3.1 Status

```json
{
  "server_time": "2026-11-30T15:42:07.000Z",
  "session_date": "2026-11-30",
  "feed": {"state": "LIVE", "age_ms": 2000, "primary": "alpaca", "secondary": "massive"},
  "health": {"state": "HEALTHY", "signals": [{"name": "edgar", "ok": true, "since": "..."}]},
  "regime": {"state": "AMBER", "revision": 2, "reasons": ["tier2_release"], "set_by": "auto"},
  "session": {"state": "OPEN", "t_open": "...", "t_close": "...",
              "next_deadline": {"name": "exits_only", "at": "..."}},
  "venues": [{
    "venue": "ADVISORY", "account_id": "...", "account_status": "active",
    "mode": "MANUAL", "mode_reason": "venue_rule", "paused": false,
    "day_result": "310.00", "day_result_pct": 0.31,
    "open_risk": "304.00", "open_risk_cap": "1500.00", "exposure_pct": 49.0,
    "entries_today": 2, "entries_cap": 5,
    "locks": [{"kind": "daily_halt", "unlock_condition": "Next session pre-market"}]
  }],
  "bundle_hash": "…", "config_version": 7
}
```

`feed.state` is one of `LIVE`, `DELAYED`, `SAMPLE`, `DOWN`, `QUIET` (`UI-SPEC.md` §5.1).

### 3.2 Recommendation

```json
{
  "id": "…", "venue": "ADVISORY", "status": "pending",
  "symbol": "VLTA", "direction": "LONG", "playbook": "PB2", "level": "L2",
  "order": {"side": "buy", "shares": 60, "entry_limit": "412.30",
            "stop": "409.85", "target1": "415.97", "target2": null, "time_limit_min": 90},
  "risk": {"r_trade": "149.40", "pct_equity": 0.15, "reward_multiple": 1.5},
  "model": {"p_win": 0.54, "n": 212, "interval": [0.47, 0.61], "ev_r": 0.24, "is_base_rate": false},
  "timing": {"created_at": "…", "repriced_at": null, "valid_until": "…", "veto_deadline": null},
  "autonomy": {"mode": "MANUAL", "escalators": [], "latency_class": "human"},
  "decision": {"approver": null, "decided_at": null, "reason": null, "expiry_reason": null},
  "block_reason": null,
  "why": {
    "rule": [{"id": "pb2.r2", "label": "Close beyond pre-event range", "value": "411.69",
              "threshold": "> 410.40", "passed": true}],
    "catalyst": {"record_id": "…", "family": "CONTRACT_WIN", "pillar": "sec", "score": 89.0,
                 "breakdown": {"S": 1.0, "R": 0.8, "N": 1.0, "C": 0.6, "G": 1.0},
                 "source": "EDGAR", "event_time": "…", "available_at": "…", "age_min": 39,
                 "quote": "…", "url": "…"},
    "risk": [{"id": "RG-10", "label": "Size", "passed": true, "value": "60 shares", "limit": "≥ $50 planned risk"}]
  }
}
```

The list endpoint omits `why.rule` and `why.risk` details; the single-item endpoint includes them. `why.risk` always has the ten checks of `ALGORITHMS.md` §9, in order.

### 3.3 Position, exit instruction, alert

```json
{"id": "…", "venue": "SIM", "symbol": "ORBT", "playbook": "PB1", "direction": "LONG",
 "qty_open": 29, "qty_initial": 58, "avg_entry": "418.20", "mark": "421.60", "mark_is_manual": false,
 "stop": "421.10", "target1": "421.95", "target2": null,
 "unrealized": "98.60", "result_r": 0.60, "time_stop_at": "…", "next_event": "trail",
 "opened_at": "…", "status": "open"}

{"id": "…", "position_id": "…", "kind": "exit_now", "reason": "time_stop", "urgency": "P1",
 "payload": {"side": "buy_to_cover", "shares": 210, "order_type": "market"},
 "status": "issued", "issued_at": "…", "acknowledged_at": null}

{"id": "…", "priority": "P1", "title": "Exit HELX now — time stop", "body": "…",
 "object_type": "exit_instruction", "object_id": "…", "created_at": "…",
 "expires_at": null, "acknowledged_at": null, "count": 1}
```

## 4. Commands

`POST /v1/commands`

```json
{"type": "rec.approve", "idempotency_key": "client-generated-uuid", "payload": {"rec_id": "…"}}
```

Response `202`: `{"command_id": "…"}`. The outcome arrives on the stream as `command.result` and is also at `GET /v1/commands/{id}`:

```json
{"command_id": "…", "status": "done", "code": null, "detail": null,
 "effects": [{"type": "recommendation", "id": "…"}]}
```

A rejected command has `status: "rejected"` and a `code` from §6. Repeating an `idempotency_key` returns the original result.

| Type | Payload | Rules |
|---|---|---|
| `rec.approve` | `rec_id` | Full re-validation (`SPEC.md` §14.4). Rejected with `feed_down`, `health_not_ok`, `expired`, `risk_gate_failed`, `locked`, or `already_decided` |
| `rec.dismiss` | `rec_id`, `reason_code`, `note?` | Reason required. Allowed from `pending` |
| `rec.undismiss` | `rec_id` | Only while still valid; returns it to `pending` |
| `rec.veto` | `rec_id`, `note?` | Only in `ASSISTED` before `veto_deadline` |
| `advisory.fill_capture` | `rec_id` or `instruction_id`; `as_ticketed`; else `price`, `shares`, `ts?` | Recomputes risk and R from the real fill |
| `advisory.not_taken` | `rec_id`, `reason_code`, `note?` | From `working`; sets `dismissed` |
| `instruction.ack` | `instruction_id` | Stops escalation; fill capture still required |
| `position.close` | `position_id`, `reason?` | Market exit, or an exit instruction in ADVISORY |
| `positions.flatten` | `account_id` | All positions in that account |
| `position.mark` | `position_id`, `price` | Only when the feed is `DOWN`; stored as a manual mark |
| `entries.pause`, `entries.resume` | `account_id` | Exits continue while paused |
| `kill.trigger` | `account_id` or `"all"` | Flattens and locks |
| `kill.clear` | `account_id`, `reason` | Owner only; needs recent re-authentication |
| `premarket.confirm` | `account_id`, `session_date` | Only when the checklist has passed |
| `regime.downgrade` | `to`, `reason` | Manual, toward caution only |
| `config.save` | `base_version`, `changes`, `reason` | Validated whole; `conflict_stale_version` if `base_version` is not current; re-authentication when risk or autonomy changes |
| `review.resolve` | `review_item_id`, `resolution`, `fields?` | `accept`, `correct`, or `ineligible` |
| `label.save` | `record_id`, `family`, `fields` | Gold-set label |
| `journal.add` | `session_date`, `position_id?`, `body`, `tags` | |
| `alert.ack` | `alert_id` | |
| `alerts.test` | `channel` | Sends a test alert |
| `incident.resolve` | `incident_id`, `resolution` | |

Every accepted command writes one `audit_event` with actor, action, object, before, after, and reason.

Roles: `owner` may send everything. `trader` may send everything except `kill.clear`, `config.save`, and `incident.resolve`. `reviewer` may send only `review.resolve`, `label.save`, `journal.add`, and `alert.ack`. `admin` may send `config.save`, `incident.resolve`, and `alerts.test`, and no trading command.

## 5. Stream

`GET /v1/stream?since_seq=<n>&channel=<name>` upgrades to a WebSocket. `channel` is `live` by default; a replay has its own channel, so replay events never mix with live ones.

Server messages:

```json
{"seq": 18231, "ts": "…", "type": "rec.updated", "data": { … }}
```

| Type | Data |
|---|---|
| `status.updated` | `Status` |
| `rec.created`, `rec.updated` | `Recommendation` (list form) |
| `position.updated` | `Position` |
| `order.updated`, `fill.created` | The order or fill |
| `instruction.created`, `instruction.updated` | `ExitInstruction` |
| `breaker.updated` | Breaker name, state, value, unlock condition |
| `alert.created`, `alert.updated` | `Alert` |
| `bar.closed` | A bar for a subscribed symbol |
| `event.created` | `EventSummary` |
| `command.result` | `CommandResult`, delivered only to the sender's connections |
| `heartbeat` | Server time, every 5 seconds; carries no `seq` |
| `resync.required` | Sent, then the connection closes, when `since_seq` is older than the retained outbox |

Client messages: `{"type": "subscribe", "symbols": ["VLTA"]}`, `{"type": "unsubscribe", "symbols": [...]}`, `{"type": "ping"}`.

Client rules:

1. On load: fetch snapshots, then connect with the highest `seq` seen in them (each snapshot response carries an `X-TC-Seq` header).
2. Apply messages in `seq` order; ignore a `seq` already applied.
3. On disconnect: reconnect with the last applied `seq`, using backoff from 250 ms to 5 s.
4. On `resync.required`: refetch snapshots and reconnect.
5. No heartbeat for 12 seconds means the connection is dead: show the connection banner and disable money actions (`UI-SPEC.md` §10.3).
6. Clock offset = `heartbeat.server_time` minus the local clock, smoothed over the last five heartbeats. Countdowns render from server deadlines and this offset.

## 6. Error and rejection codes

| Code | HTTP | Meaning |
|---|---|---|
| `validation_failed` | 422 | Payload invalid; `field` names the first offender |
| `not_found` | 404 | |
| `unauthenticated` | 401 | No token, or the token is invalid, expired, not from a passkey or one-time code, or for an unregistered user (decision 0003) |
| `forbidden` | 403 | Role does not allow it |
| `reauth_required` | 401 | Sensitive command without a recent re-authentication |
| `conflict_stale_version` | 409 | `config.save` on an old version |
| `already_decided` | 409 | The recommendation is no longer `pending` |
| `expired` | 409 | Validity, window, or freshness ended |
| `locked` | 409 | A breaker, the kill switch, or account status blocks it |
| `advisory_locked` | 409 | ADVISORY not unlocked by G9 |
| `feed_down` | 409 | Feed state is `DOWN` |
| `health_not_ok` | 409 | Health is not `HEALTHY` |
| `outside_window` | 409 | Session state does not allow entries |
| `risk_gate_failed` | 409 | `detail` names the failing check id |
| `widening_not_allowed` | 422 | A config value would widen a spec limit |
| `rate_limited` | 429 | |
| `not_built_yet` | 501 | The command or read is in this contract, but the task that builds it is not done yet |
| `internal` | 500 | |

## 7. Contract tests

- `tests/api/test_openapi_snapshot.py` fails when the generated OpenAPI document differs from `docs/openapi.json` without the file being updated in the same change.
- Every command type has an accepted-path and a rejected-path test.
- A stream test drops the connection mid-session and asserts the client state equals a fresh snapshot after resume.
- A tenancy test calls every read endpoint with a second tenant's token and asserts no row is returned. It iterates the routed endpoints and skips only those answering `not_built_yet`, so it covers each endpoint as soon as it is built.

## 8. Free-tier additions

Added with `FREE-TIER-PLAN.md`.

- **`Status`** gains `data_tier`, `capabilities[]`, and `degraded[]`. `feed.state` may also be `REPLAY`, and `feed` gains `source_label` (for example `"one exchange"`).
- **`Recommendation`** gains `product` (`INTRADAY` or `DAILY`), `data_quality {tier, degraded[]}`, and for Daily Picks `hold_sessions`, `hold_until`, and `gap_risk_notice: true`.
- **New reads:** `GET /v1/watchlist?session_date=`; `GET /v1/system/capabilities`; `GET /v1/reports/feed-comparison?session_date=`; `GET /v1/replay/sessions` (stored sessions available to replay).
- **New commands:** `replay.start` with `session_date` and `speed` (1 to 60); `replay.stop`. A replay runs only on an account of kind `replay`, whose venue is `SIM`; the command is rejected for any other account.
- **New rejection code:** `capability_missing` (409), with `detail` naming the capability.

## 9. Remaining object shapes

Field lists for every response not shown in §3. Types follow §1. Each is a Pydantic model in `tc.api.schemas` with exactly these fields.

| Object | Fields |
|---|---|
| `Order` | `id`, `venue`, `rec_id`, `position_id`, `role`, `side`, `type`, `limit_price`, `stop_price`, `qty`, `status`, `submitted_at`, `updated_at` |
| `Fill` | `id`, `venue`, `order_id`, `position_id`, `side`, `qty`, `price`, `ts`, `source`, `modeled_cost` |
| `Ledger` | `venue`, `session_date`, `start_equity`, `realized`, `unrealized`, `marked`, `costs`, `peak`, `entries_today`, `entries_cap`, `breakers[]` of `{name, state, value, limit, distance, unlock_condition}` |
| `BarsResponse` | `symbol`, `tf`, `session_date`, `bars[]` of `{t, o, h, l, c, v}`, `vwap[]` of `{t, value}`, `overlay` of `{range_label, range_high, range_low, range_from, range_to, entry_ref, entry_limit, stop, target1, target2, catalyst_at, fills[] of {t, price, side}}` |
| `SimilarTrades` | `family`, `playbook`, `n`, `p_win`, `interval`, `avg_win_r`, `avg_loss_r`, `ev_r`, `is_base_rate`, `recent[]` of `{session_date, symbol, direction, result_r, exit_reason}` |
| `CalendarDay` | `date`, `session` of `{t_open, t_close, early_close}` or null, `earnings[]` of `{symbol, timing, status, source}`, `macro[]` of `{name, tier, scheduled_at, blackout_from, blackout_to, actual_at}`, `avoidance[]` of `{symbol, reason, from, until}` |
| `EventSummary` | `record_id`, `pillar`, `family`, `symbol`, `direction`, `event_time`, `available_at`, `source`, `headline`, `score`, `catalyst_eligible`, `ineligibility_reason`, `novelty`, `url` |
| `EventDetail` | Every `EventSummary` field, plus `payload`, `supersedes`, `superseded_by`, `classifications[]` of `{valid_from, family, direction, catalyst_eligible, ineligibility_reason}`, `extraction` of `{id, tier, version, confidence, abstained, abstain_reason, fields[] of {name, value, quote, start, end}}` |
| `ReviewItem` | `id`, `record_id`, `reason`, `status`, `document_url`, `document_text`, `fields[]` of `{name, value, quote, start, end, critical}`, `created_at`, `resolved_at` |
| `LabelProgress` | `families[]` of `{family, labeled, target, gate_passed}` |
| `DailyReview` | `session_date`, `venue`, `result` of `{usd, r}`, `trades[]` of review-row fields, `not_taken[]` of `{rec_id, symbol, status, reason, shadow_r}`, `violations[]`, `execution_gap_r`, `breaker_events[]`, `incidents[]` |
| `DecisionValue` | `from`, `to`, `venue`, and for each of `approved`, `dismissed`, `vetoed`, `expired`: `{n, mean_r, interval}` (shadow results for all but `approved`) |
| `ReplayFrame[]` | `t`, `bar`, `conditions[]` of `{id, value, threshold, passed}`, `status`, `stop`, `mark`, `note` |
| `JournalNote` | `id`, `session_date`, `position_id`, `body`, `tags[]`, `created_at` |
| `Hypothesis` | `id`, `playbook`, `family`, `direction`, `rule_version`, `prediction`, `prescreen`, `status`, `trial_count`, `latest_result` |
| `EventStudyReport` | `family`, `playbook`, `n_events`, `n_traded`, `horizons[]` of `{minutes, mean, interval}`, `traded` of `{mean_r, interval}`, `placebo` of `{diff_r, interval}`, `adjusted_decision` |
| `GateBoard` | `rows[]` of `{playbook, venue, latency_class, data_tier, level, gates: {G0..G9: {status, run_id, report_url}}}` |
| `ModelCard` | `model`, `scope`, `version`, `status`, `data_snapshot`, `method`, `features[]`, `validation` (metric name → value and interval), `monitoring` (metric name → value), `promoted_at` |
| `ExperimentRun` | `id`, `hypothesis_id`, `kind`, `bundle_hash`, `data_snapshot_hash`, `params`, `started_at`, `finished_at`, `summary` |
| `HealthView` | `state`, `signals[]` of `{name, ok, since, detail}`, `timeline[]` of `{ts, signal, from_state, to_state}` |
| `FeedStats` | `feeds[]` of `{source, role, latency_ms_p50, latency_ms_p95, completeness, stale_symbols, last_message_at}` |
| `Incident` | `id`, `opened_at`, `kind`, `severity`, `summary`, `status`, `resolution`, `resolved_at` |
| `Drill` | `id`, `kind`, `run_at`, `passed`, `notes` |
| `Versions` | `bundle_hash`, `code_version`, `registry_version`, `config_version`, `history[]` of `{at, bundle_hash, config_version}` |
| `IntegrationStatus[]` | `name`, `kind`, `capabilities[]`, `ok`, `last_success_at`, `error` |
| `AuditEvent` | `id`, `ts`, `actor`, `action`, `object_type`, `object_id`, `before`, `after`, `reason` |
| `ConfigView` | `version`, `settings`, `fields[]` of `{path, value, spec_default, min, max, narrow_only, evidence_affecting, question}` |
| `EffectiveMode` | `venue`, `playbook`, `configured`, `effective`, `reasons[]` |
| `Watchlist` | `session_date`, `slots[]` of `{symbol, priority, reason, added_at}`, `not_fitted[]` of `{symbol, reason, at}` |
| `Capabilities` | `tier`, `capabilities[]`, `degraded[]`, `disabled[]` of `{item, kind, missing, upgrade_step}` |
| `FeedComparison` | `session_date`, `live_signals`, `replay_signals`, `matched`, `agreement`, `differences[]` of `{key, in_live, in_replay}` |
| `ReplaySession[]` | `session_date`, `has_minute_bars`, `has_events` |

Every snapshot response carries the `X-TC-Seq` header (§5).
