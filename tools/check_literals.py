"""Literal lint (TECH-DESIGN 12, 13; AGENTS 3 rule 5).

Flags, in every Python file under src/:

- a numeric constant equal in value to a number in the `account`, `risk`, `breakers`, `levels`, `regime`
  or `daily_picks` sections of config/defaults.yaml, except whole numbers from -1 to 10;
- a call to `datetime.now(` or `datetime.utcnow(` outside src/tc/core/clock.py.

A line carrying `# literal-ok: <reason>` is exempt and is listed in the report.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

SECTIONS = ("account", "risk", "breakers", "levels", "regime", "daily_picks")
CLOCK_FILE = "src/tc/core/clock.py"
EXEMPT = re.compile(r"#\s*literal-ok:\s*\S")


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str  # "literal" or "wall_clock"
    value: str

    def render(self) -> str:
        if self.kind == "literal":
            return f"{self.path}:{self.line}: tunable number {self.value} must come from config/defaults.yaml"
        return f"{self.path}:{self.line}: {self.value} outside {CLOCK_FILE}; inject a Clock"


def _numbers(node: Any) -> list[float]:
    if isinstance(node, bool):
        return []
    if isinstance(node, int | float):
        return [float(node)]
    if isinstance(node, dict):
        return [n for v in node.values() for n in _numbers(v)]
    if isinstance(node, list):
        return [n for v in node for n in _numbers(v)]
    return []


def forbidden_numbers(defaults: Path) -> set[float]:
    cfg = yaml.safe_load(defaults.read_text())
    nums: set[float] = set()
    for sec in SECTIONS:
        for v in _numbers(cfg.get(sec, {})):
            if not (v.is_integer() and -1 <= v <= 10):
                nums.add(v)
    return nums


def _constant_value(node: ast.AST) -> float | None:
    """Absolute value of a numeric constant; `-0.02` parses as a minus sign around 0.02."""
    if not isinstance(node, ast.Constant) or isinstance(node.value, bool):
        return None
    if isinstance(node.value, int | float):
        return abs(float(node.value))
    return None


def _is_wall_clock(node: ast.AST) -> str | None:
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
        return None
    if node.func.attr not in ("now", "utcnow"):
        return None
    owner = node.func.value
    name = owner.id if isinstance(owner, ast.Name) else owner.attr if isinstance(owner, ast.Attribute) else ""
    return f"datetime.{node.func.attr}()" if name == "datetime" else None


def _scan_file(path: Path, rel: str, forbidden: set[float]) -> tuple[list[Finding], list[Finding]]:
    text = path.read_text()
    lines = text.splitlines()
    found: list[Finding] = []
    for node in ast.walk(ast.parse(text, filename=rel)):
        if not isinstance(node, ast.expr):
            continue
        value = _constant_value(node)
        if value is not None and value in forbidden:
            shown = ast.get_source_segment(text, node) or str(value)
            found.append(Finding(rel, node.lineno, "literal", shown))
        clock = _is_wall_clock(node)
        if clock and rel != CLOCK_FILE:
            found.append(Finding(rel, node.lineno, "wall_clock", clock))
    flagged: list[Finding] = []
    exempt: list[Finding] = []
    for f in found:
        (exempt if EXEMPT.search(lines[f.line - 1]) else flagged).append(f)
    return flagged, exempt


def scan_with_exemptions(root: Path) -> tuple[list[Finding], list[Finding]]:
    forbidden = forbidden_numbers(root / "config" / "defaults.yaml")
    flagged: list[Finding] = []
    exempt: list[Finding] = []
    src = root / "src"
    for p in sorted(src.rglob("*.py")) if src.exists() else []:
        f, e = _scan_file(p, p.relative_to(root).as_posix(), forbidden)
        flagged += f
        exempt += e
    return sorted(flagged, key=lambda f: (f.path, f.line)), exempt


def scan(root: Path) -> list[Finding]:
    return scan_with_exemptions(root)[0]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fail on tunable numbers and wall-clock calls in src/.")
    ap.add_argument("--root", type=Path, default=Path("."))
    args = ap.parse_args(argv)
    flagged, exempt = scan_with_exemptions(args.root)
    for e in exempt:
        print(f"literals: exempt {e.path}:{e.line} {e.value}")
    if flagged:
        print(f"literals: {len(flagged)} finding(s)")
        for f in flagged:
            print(f"  - {f.render()}")
        return 1
    print("literals: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
