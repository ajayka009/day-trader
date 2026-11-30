"""Tests for tools/check_literals.py (TECH-DESIGN 12 and 13; AGENTS 3 rule 5)."""

from __future__ import annotations

import shutil
from pathlib import Path

import check_literals as cl

ROOT = Path(__file__).resolve().parents[2]


def project(tmp_path: Path, files: dict[str, str]) -> Path:
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "defaults.yaml", tmp_path / "config" / "defaults.yaml")
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp_path


def test_planted_risk_fraction_in_src_fails(tmp_path: Path) -> None:
    root = project(tmp_path, {"src/tc/risk/sizing.py": "RISK = 0.005\n"})
    found = cl.scan(root)
    assert [(f.path, f.line, f.value) for f in found] == [("src/tc/risk/sizing.py", 1, "0.005")]


def test_equal_value_in_another_spelling_and_negative_values_fail(tmp_path: Path) -> None:
    src = "A = 5e-3\nB = -0.02\nC = 100_000\n"
    root = project(tmp_path, {"src/tc/risk/x.py": src})
    assert [f.line for f in cl.scan(root)] == [1, 2, 3]


def test_small_integers_strings_and_tests_are_not_flagged(tmp_path: Path) -> None:
    root = project(
        tmp_path,
        {
            "src/tc/core/x.py": 'N = 4\nM = 10\nS = "0.005"\n# 0.005 in a comment\n',
            "tests/test_x.py": "RISK = 0.005\n",
        },
    )
    assert cl.scan(root) == []


def test_literal_ok_comment_exempts_and_is_reported(tmp_path: Path) -> None:
    root = project(tmp_path, {"src/tc/core/x.py": "HALF = 0.5  # literal-ok: rounding to the nearest half\n"})
    found, exempt = cl.scan_with_exemptions(root)
    assert found == [] and len(exempt) == 1


def test_wall_clock_outside_live_clock_fails(tmp_path: Path) -> None:
    root = project(
        tmp_path,
        {
            "src/tc/engine/loop.py": "from datetime import datetime, UTC\nT = datetime.now(UTC)\n",
            "src/tc/core/clock.py": "import datetime\nT = datetime.datetime.now(datetime.UTC)\n",
            "src/tc/data/x.py": "import datetime as dt\nT = dt.datetime.utcnow()\n",
        },
    )
    found = cl.scan(root)
    assert sorted((f.path, f.kind) for f in found) == [
        ("src/tc/data/x.py", "wall_clock"),
        ("src/tc/engine/loop.py", "wall_clock"),
    ]


def test_forbidden_numbers_come_from_the_named_sections() -> None:
    nums = cl.forbidden_numbers(ROOT / "config" / "defaults.yaml")
    for v in (0.005, 0.25, 0.015, 0.02, 0.0005, 100000):
        assert float(v) in nums
    for v in (1, 4, 5, 10, 1.0):
        assert float(v) not in nums


def test_repository_src_is_clean() -> None:
    found = cl.scan(ROOT)
    assert found == [], "\n".join(f.render() for f in found)
