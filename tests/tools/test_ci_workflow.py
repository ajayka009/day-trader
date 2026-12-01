"""The CI workflow runs the checks on every push and pull request (FR-16.8, first stage).

Separate environments and the market-hours deploy rule are proven in T-10.8.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIRS = ("src", "tools", "tests", "db", "config", "docs", ".github")
CACHE_DIRS = {"__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache", ".import_linter_cache"}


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


@pytest.mark.fr("FR-16.8", partial=True)
def test_no_source_file_is_ignored_by_git() -> None:
    """CI sees only committed files: an ignored source file passes locally and fails in CI."""
    git = shutil.which("git")
    if git is None or not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    listed = subprocess.run(
        [git, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "--", *SOURCE_DIRS],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    hidden = [p for p in listed if not CACHE_DIRS.intersection(Path(p).parts)]
    assert not hidden, f".gitignore hides source paths, so CI would not see them: {hidden}"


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
