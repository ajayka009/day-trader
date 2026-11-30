"""Tests for tools/check_traceability.py (TEST-PLAN 3, FR-16.13)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import check_traceability as ct

FRS = """\
# FUNCTIONAL REQUIREMENTS (test copy)

- **FR-1.1** (P0 · §1) Alpha. *Accept:* given a, when b, then c. *Tasks:* T-1.1.
- **FR-1.2** (P1 · §1) Beta, staged. *Accept:* given a, when b, then c. *Tasks:* T-1.1, T-1.2.
- **FR-1.3** (P0 · §1) Owner only. *Accept:* given a, when b, then c. *Tasks:* T-0.1.
- **FR-1.4** (P2 · §1) Gamma. *Accept:* given a, when b, then c. *Tasks:* T-1.2.
"""

TASKS = """\
# TASKS (test copy)

- **T-0.1** Owner task. *Deps:* none. *Done:* x. *FR:* FR-1.3.
  - Phase: Done · Type: owner · Depth: normal · Reads: none
  - Verify: by hand.
- **T-1.1** First task. *Deps:* T-0.1. *Done:* x. *FR:* FR-1.1, FR-1.2.
  - Phase: F0 · Type: agent · Depth: normal · Reads: none
  - Tests: some.
  - Verify: make test
- **T-1.2** Second task. *Deps:* T-1.1. *Done:* x. *FR:* FR-1.2, FR-1.4.
  - Phase: F0 · Type: agent · Depth: normal · Reads: none
  - Tests: some.
  - Verify: make test
"""


def status_table(statuses: dict[str, str]) -> str:
    rows = [
        "# TASK-STATUS (test copy)",
        "",
        "| # | Phase | Task | Title | Who | Status | Date | Note |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for n, (tid, st) in enumerate(statuses.items(), 1):
        rows.append(f"| {n} | F0 | {tid} | Title | agent | {st} |  |  |")
    return "\n".join(rows) + "\n"


def make_spec(tmp_path: Path, statuses: dict[str, str]) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "FUNCTIONAL-REQUIREMENTS.md").write_text(FRS)
    (spec / "TASKS.md").write_text(TASKS)
    (spec / "TASK-STATUS.md").write_text(status_table(statuses))
    return spec


def results(tmp_path: Path, tests: list[dict[str, object]]) -> Path:
    p = tmp_path / "fr-results.json"
    p.write_text(json.dumps({"tests": tests}))
    return p


def t(nodeid: str, fr: list[str], outcome: str = "passed", partial: bool = False) -> dict[str, object]:
    return {"nodeid": nodeid, "fr": fr, "outcome": outcome, "partial": partial}


ALL_TODO = {"T-0.1": "done", "T-1.1": "todo", "T-1.2": "todo"}


def test_nothing_done_but_owner_task_passes(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, ALL_TODO)
    assert ct.check(spec, [results(tmp_path, [])]) == []


@pytest.mark.fr("FR-16.13")
def test_done_task_whose_requirement_has_no_passing_test_fails_naming_it(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, {"T-0.1": "done", "T-1.1": "done", "T-1.2": "todo"})
    res = results(tmp_path, [t("tests/a.py::x", ["FR-1.2"], partial=True)])
    problems = ct.check(spec, [res])
    assert any("FR-1.1" in p and "T-1.1" in p for p in problems), problems
    assert not any("FR-1.2" in p for p in problems), problems


@pytest.mark.fr("FR-16.13")
def test_failing_or_skipped_only_tests_do_not_count(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, {"T-0.1": "done", "T-1.1": "done", "T-1.2": "todo"})
    res = results(
        tmp_path,
        [
            t("tests/a.py::x", ["FR-1.1"], outcome="failed"),
            t("tests/a.py::y", ["FR-1.2"], outcome="skipped", partial=True),
        ],
    )
    problems = ct.check(spec, [res])
    assert any("FR-1.1" in p for p in problems)
    assert any("FR-1.2" in p and "skipped" in p for p in problems)


def test_staged_requirement_needs_full_test_when_last_task_is_done(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, {"T-0.1": "done", "T-1.1": "done", "T-1.2": "done"})
    partial_only = results(
        tmp_path, [t("a::x", ["FR-1.1"]), t("a::y", ["FR-1.2"], partial=True), t("a::z", ["FR-1.4"])]
    )
    problems = ct.check(spec, [partial_only])
    assert any("FR-1.2" in p and "full" in p for p in problems), problems
    full = results(tmp_path, [t("a::x", ["FR-1.1"]), t("a::y", ["FR-1.2"]), t("a::z", ["FR-1.4"])])
    assert ct.check(spec, [full]) == []


def test_agent_done_is_held_to_the_same_standard_as_done(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, {"T-0.1": "done", "T-1.1": "agent_done", "T-1.2": "todo"})
    problems = ct.check(spec, [results(tmp_path, [])])
    assert any("FR-1.1" in p for p in problems)


def test_marker_naming_unknown_requirement_fails(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, ALL_TODO)
    problems = ct.check(spec, [results(tmp_path, [t("a::x", ["FR-9.9"])])])
    assert any("FR-9.9" in p and "unknown" in p for p in problems)


def test_p0_requirement_with_only_skipped_tests_fails_even_before_done(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, ALL_TODO)
    problems = ct.check(spec, [results(tmp_path, [t("a::x", ["FR-1.1"], outcome="skipped")])])
    assert any("FR-1.1" in p and "skipped" in p for p in problems)
    p2 = ct.check(spec, [results(tmp_path, [t("a::x", ["FR-1.4"], outcome="skipped")])])
    assert p2 == []  # P2 is not held to that rule


def test_missing_results_file_is_a_problem(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, ALL_TODO)
    problems = ct.check(spec, [tmp_path / "absent.json"])
    assert any("results" in p for p in problems)


def test_owner_task_requirement_is_proven_by_verify_line(tmp_path: Path) -> None:
    spec = make_spec(tmp_path, {"T-0.1": "done", "T-1.1": "todo", "T-1.2": "todo"})
    assert ct.check(spec, [results(tmp_path, [])]) == []
    assert ct.load_tasks(spec / "TASKS.md")["T-0.1"].exempt


def test_real_spec_parses(tmp_path: Path) -> None:
    spec = Path(__file__).resolve().parents[2] / "docs" / "spec"
    reqs = ct.load_requirements(spec / "FUNCTIONAL-REQUIREMENTS.md")
    tasks = ct.load_tasks(spec / "TASKS.md")
    order = ct.load_status(spec / "TASK-STATUS.md")
    assert len(reqs) >= 180 and len(tasks) >= 70
    assert {tid for tid, _ in order} == set(tasks)
    assert tasks["T-0.2"].exempt and not tasks["T-1.1"].exempt
