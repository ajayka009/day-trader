"""Traceability check (TEST-PLAN 3; FR-16.13).

Reads docs/spec/FUNCTIONAL-REQUIREMENTS.md, docs/spec/TASKS.md and docs/spec/TASK-STATUS.md, plus one or
more result files written by tools/fr_plugin.py, and fails when:

- a marker names a requirement id that does not exist;
- a P0 or P1 requirement has tests and every one of them was skipped;
- a task marked `done` or `agent_done` maps to a requirement with no passing test;
- the last task, in build order, mapped to a requirement is done and the requirement has no passing
  full test (staged proofs carry `partial=True`; AGENTS 7);
- a requirement has a failing test.

Tasks whose Type is `owner`, or whose Tests line is `none`, are proven by their Verify line and are not
held to these rules (TEST-PLAN 3). Build order is the row order of TASK-STATUS.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

DONE = {"done", "agent_done"}
STATUSES = {"todo", "in_progress", "blocked", "agent_done", "done"}


@dataclass(frozen=True)
class Requirement:
    id: str
    priority: str
    tasks: tuple[str, ...]


@dataclass(frozen=True)
class Task:
    id: str
    type: str
    exempt: bool
    frs: tuple[str, ...]


@dataclass
class Result:
    nodeid: str
    outcome: str
    partial: bool


@dataclass
class Evidence:
    passed_full: list[str] = field(default_factory=list)
    passed_partial: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

    @property
    def any_passed(self) -> bool:
        return bool(self.passed_full or self.passed_partial)


_FR_LINE = re.compile(r"^- \*\*(FR-\d+\.\d+)\*\* \((P[012]) · [^)]*\) .*\*Tasks:\* (.*?)\.\s*$", re.M)
_TASK_HEAD = re.compile(r"^- \*\*(T-\d+\.\d+)\*\* .*\*FR:\* (.*?)\.\s*$")


def _ids(text: str, prefix: str) -> tuple[str, ...]:
    return tuple(x.strip() for x in text.split(",") if x.strip().startswith(prefix))


def load_requirements(path: Path) -> dict[str, Requirement]:
    reqs: dict[str, Requirement] = {}
    for m in _FR_LINE.finditer(path.read_text()):
        reqs[m.group(1)] = Requirement(m.group(1), m.group(2), _ids(m.group(3), "T-"))
    if not reqs:
        raise ValueError(f"no requirements found in {path}")
    return reqs


def load_tasks(path: Path) -> dict[str, Task]:
    tasks: dict[str, Task] = {}
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        m = _TASK_HEAD.match(line)
        if not m:
            continue
        sub: list[str] = []
        for nxt in lines[i + 1 :]:
            if not nxt.startswith("  - "):
                break
            sub.append(nxt)
        body = "\n".join(sub)
        tm = re.search(r"Type: (\w+)", body)
        ttype = tm.group(1) if tm else "agent"
        tests = [s for s in sub if s.startswith("  - Tests:")]
        no_tests = not tests or tests[0][len("  - Tests:") :].strip().lower().startswith("none")
        tasks[m.group(1)] = Task(m.group(1), ttype, ttype == "owner" or no_tests, _ids(m.group(2), "FR-"))
    if not tasks:
        raise ValueError(f"no tasks found in {path}")
    return tasks


def load_status(path: Path) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in path.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.fullmatch(r"T-\d+\.\d+", cells[2]):
            status = cells[5].strip("`")
            if status not in STATUSES:
                raise ValueError(f"{path}: {cells[2]} has unknown status {status!r}")
            rows.append((cells[2], status))
    if not rows:
        raise ValueError(f"no status rows found in {path}")
    return rows


def load_results(paths: list[Path], problems: list[str]) -> dict[str, list[Result]]:
    by_fr: dict[str, list[Result]] = {}
    for p in paths:
        if not p.exists():
            problems.append(f"test results file {p} not found: run the tests with --fr-report first")
            continue
        for t in json.loads(p.read_text()).get("tests", []):
            for fr in t["fr"]:
                by_fr.setdefault(fr, []).append(Result(t["nodeid"], t["outcome"], bool(t.get("partial"))))
    return by_fr


def _evidence(results: list[Result]) -> Evidence:
    ev = Evidence()
    for r in results:
        if r.outcome == "passed":
            (ev.passed_partial if r.partial else ev.passed_full).append(r.nodeid)
        elif r.outcome == "skipped":
            ev.skipped.append(r.nodeid)
        else:
            ev.failed.append(r.nodeid)
    return ev


def check(spec_dir: Path, result_paths: list[Path]) -> list[str]:
    problems: list[str] = []
    reqs = load_requirements(spec_dir / "FUNCTIONAL-REQUIREMENTS.md")
    tasks = load_tasks(spec_dir / "TASKS.md")
    order = load_status(spec_dir / "TASK-STATUS.md")
    status = dict(order)
    position = {tid: i for i, (tid, _) in enumerate(order)}
    by_fr = load_results(result_paths, problems)

    for tid in tasks:
        if tid not in status:
            problems.append(f"{tid} is in TASKS.md but not in TASK-STATUS.md")
    for fid, req in reqs.items():
        for tid in req.tasks:
            if tid not in tasks:
                problems.append(f"{fid} maps to unknown task {tid}")

    evidence = {fid: _evidence(rs) for fid, rs in by_fr.items()}
    for fid, ev in sorted(evidence.items()):
        if fid not in reqs:
            tests = ev.passed_full + ev.passed_partial + ev.skipped + ev.failed
            problems.append(f"a test marker names unknown requirement {fid}: {tests}")
            continue
        if ev.failed:
            problems.append(f"{fid} has failing tests: {ev.failed}")
        if reqs[fid].priority in ("P0", "P1") and ev.skipped and not ev.any_passed and not ev.failed:
            problems.append(f"{fid} ({reqs[fid].priority}) has only skipped tests: {ev.skipped}")

    for fid, req in sorted(reqs.items()):
        mapped = sorted(
            (t for t in req.tasks if t in tasks and not tasks[t].exempt and t in position),
            key=lambda t: position[t],
        )
        if not mapped:
            continue
        ev = evidence.get(fid, Evidence())
        done = [t for t in mapped if status[t] in DONE]
        last = mapped[-1]
        if status[last] in DONE and not ev.passed_full:
            problems.append(
                f"{fid}: last mapped task {last} is {status[last]} but there is no passing full "
                f"(non-partial) test"
            )
        elif done and not ev.any_passed:
            names = ", ".join(done)
            problems.append(f"{fid}: task(s) {names} marked done but the requirement has no passing test")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    ap.add_argument("--spec", type=Path, default=Path("docs/spec"))
    ap.add_argument("--results", type=Path, action="append", default=None)
    args = ap.parse_args(argv)
    results = args.results or [Path("build/fr-results.json")]
    problems = check(args.spec, results)
    if problems:
        print(f"traceability: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("traceability: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
