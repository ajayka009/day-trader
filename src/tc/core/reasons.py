"""The one registry of reason codes (TECH-DESIGN 13; ALGORITHMS 9 and 23).

Codes are lower snake case. A few are templates (`lock_<kind>`, `breaker_<name>`); any non-empty lower
snake suffix is accepted for those."""

from __future__ import annotations

import re

GATE = frozenset(
    {
        # RG-01 .. RG-10 (ALGORITHMS 9)
        "advisory_locked",
        "paused",
        "awaiting_confirm",
        "health_degraded",
        "health_down",
        "symbol_stale",
        "outside_window",
        "release_blackout",
        "fomc_cutoff",
        "earnings_avoidance",
        "unattended",
        "regime_red",
        "regime_not_applicable",
        "not_eligible",
        "halted",
        "possibly_halted",
        "limit_band",
        "spread_too_wide",
        "shorts_disabled",
        "ssr_active",
        "position_exists",
        "stopped_out_today",
        "per_symbol_loss",
        "catalyst_ineligible",
        "catalyst_conflict",
        "family_disabled",
        "playbook_suspended",
        "ev_below_min",
        "capacity_block",
        "entry_cap",
        "pb3_cap",
        "correlation_block",
        "beta_cap",
        "exposure_cap",
        "heat_cap",
        "size_too_small",
    }
)

BY_KIND: dict[str, frozenset[str]] = {
    "gate": GATE,
    "signal_not_formed": frozenset(
        {
            "stop_too_wide",
            "cost_dominates",
            "score_below_min",
            "no_catalyst",
            "outside_window",
            "capability_missing",
        }
    ),
    "expiry": frozenset(
        {
            "validity_ended",
            "window_ended",
            "episode_ended",
            "freshness_ended",
            "price_left_band",
            "rule_no_longer_true",
            "catalyst_changed",
            "entry_window_ended",
        }
    ),
    "exit": frozenset(
        {
            "stop",
            "target1",
            "target2",
            "time_stop",
            "vwap_exit",
            "spy_failure",
            "catalyst_broken",
            "regime_exit",
            "end_of_day",
            "hard_flat",
            "index_removal",
            "hold_complete",
            "earnings_exit",
            "kill",
            "manual_close",
        }
    ),
    "cancellation": frozenset(
        {
            "kill",
            "regime_red",
            "health_changed",
            "paused",
            "morning_adverse_catalyst",
            "morning_earnings_in_hold",
            "morning_checklist_failed",
        }
    ),
    "dismissal": frozenset(
        {"not_at_desk", "disagree_with_setup", "enough_risk_today", "know_something_else", "other"}
    ),
    "watchlist": frozenset({"watchlist_full", "replaced_by_higher_priority"}),
}

TEMPLATES: dict[str, str] = {"lock_": "gate", "breaker_": "exit"}  # lock_<kind>; breaker_<name>

_SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
ALL = frozenset().union(*BY_KIND.values())


def is_valid(code: str) -> bool:
    if code in ALL:
        return True
    for prefix in TEMPLATES:
        rest = code.removeprefix(prefix)
        if rest != code and _SNAKE.match(rest):
            return True
    return False


def kind_of(code: str) -> str:
    """The first kind a code belongs to, in registry order."""
    for kind, codes in BY_KIND.items():
        if code in codes:
            return kind
    for prefix, kind in TEMPLATES.items():
        if code.startswith(prefix) and is_valid(code):
            return kind
    raise KeyError(code)
