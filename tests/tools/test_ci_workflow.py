"""The CI workflow runs the checks on every push and pull request (FR-16.8, first stage).

Separate environments and the market-hours deploy rule are proven in T-10.8.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def workflow() -> dict[Any, Any]:
    data = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text())
    assert isinstance(data, dict)
    return data


@pytest.mark.fr("FR-16.8", partial=True)
def test_ci_runs_on_push_and_pull_request() -> None:
    wf = workflow()
    triggers = wf.get("on", wf.get(True))  # YAML 1.1 reads a bare `on` key as True
    assert "push" in triggers and "pull_request" in triggers


@pytest.mark.fr("FR-16.8", partial=True)
def test_ci_runs_check_guard_and_trace() -> None:
    runs = [s.get("run", "") for job in workflow()["jobs"].values() for s in job["steps"]]
    for cmd in ("make setup", "make check", "make guard", "make trace"):
        assert cmd in runs, f"CI does not run {cmd!r}"


def test_makefile_has_every_command_in_agents_md() -> None:
    make = (ROOT / "Makefile").read_text()
    for target in (
        "setup",
        "check",
        "test",
        "test-fr",
        "golden",
        "scenario",
        "web-test",
        "e2e",
        "a11y",
        "visual",
        "dev",
        "db-migrate",
        "db-reset",
        "replay",
        "backtest",
        "event-study",
        "gates",
        "openapi",
        "trace",
        "guard",
    ):
        assert f"\n{target}:" in make, f"Makefile lacks target {target}"
