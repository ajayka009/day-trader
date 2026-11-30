"""pytest plugin: collects `@pytest.mark.fr(...)` markers and their outcomes (TEST-PLAN 3).

Options:
  --fr-report PATH   write {"tests": [{nodeid, fr, partial, outcome}]} for tools/check_traceability.py
  --fr-only FR-x.y   run only the tests marked with that requirement (`make test-fr fr=FR-x.y`)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

FR_ID = re.compile(r"^FR-\d+\.\d+$")
_RANK = {"passed": 0, "skipped": 1, "failed": 2}


class _Collector:
    def __init__(self) -> None:
        self.markers: dict[str, tuple[list[str], bool]] = {}
        self.outcomes: dict[str, str] = {}

    def record(self, nodeid: str, outcome: str) -> None:
        old = self.outcomes.get(nodeid)
        if old is None or _RANK[outcome] > _RANK[old]:
            self.outcomes[nodeid] = outcome


_collector = _Collector()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("traceability")
    group.addoption("--fr-report", default=None, help="write requirement test results to this JSON file")
    group.addoption("--fr-only", default=None, help="run only tests marked with this requirement id")


def _marker_ids(item: pytest.Item) -> tuple[list[str], bool]:
    ids: list[str] = []
    partial = False
    for mark in item.iter_markers("fr"):
        for arg in mark.args:
            if not isinstance(arg, str) or not FR_ID.match(arg):
                raise pytest.UsageError(f"{item.nodeid}: bad requirement id in fr marker: {arg!r}")
            ids.append(arg)
        partial = partial or bool(mark.kwargs.get("partial", False))
        unknown = set(mark.kwargs) - {"partial"}
        if unknown:
            raise pytest.UsageError(f"{item.nodeid}: unknown fr marker option(s) {sorted(unknown)}")
    return ids, partial


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    only = config.getoption("--fr-only")
    keep: list[pytest.Item] = []
    dropped: list[pytest.Item] = []
    for item in items:
        ids, partial = _marker_ids(item)
        if ids:
            _collector.markers[item.nodeid] = (ids, partial)
        if only and only not in ids:
            dropped.append(item)
        else:
            keep.append(item)
    if only:
        config.hook.pytest_deselected(items=dropped)
        items[:] = keep


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.nodeid not in _collector.markers:
        return
    if report.when == "call":
        _collector.record(report.nodeid, report.outcome)
    elif report.skipped:
        _collector.record(report.nodeid, "skipped")
    elif report.failed:
        _collector.record(report.nodeid, "failed")


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    path = session.config.getoption("--fr-report")
    if not path:
        return
    tests: list[dict[str, Any]] = []
    for nodeid, (ids, partial) in sorted(_collector.markers.items()):
        outcome = _collector.outcomes.get(nodeid)
        if outcome is None:  # collected but not run (deselected or interrupted)
            continue
        tests.append({"nodeid": nodeid, "fr": ids, "partial": partial, "outcome": outcome})
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"tests": tests}, indent=2) + "\n")
