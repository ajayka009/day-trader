"""Generated files stay in step with the spec they come from."""

from __future__ import annotations

from pathlib import Path

from ddl_from_spec import OUT, SPEC, parse, render


def test_migration_sql_matches_data_model() -> None:
    assert OUT.read_text() == render(SPEC.read_text()), (
        "docs/spec/DATA-MODEL.md changed: run `make schema` and commit the result"
    )


def test_parser_reads_markers_adds_and_append_only_tables() -> None:
    tables, adds, append_only = parse(SPEC.read_text())
    by = {t.name: t for t in tables}
    assert by["recommendation"].tenant and by["recommendation"].account
    assert by["bar_1m"].tenant is False and by["bar_1m"].account is False
    assert ("playbook_state", "data_tier text not null", True) in adds
    assert "audit_event" in append_only and "fill" in append_only
    assert any("check (venue in" in i for i in by["account"].items)


def test_sql_has_no_percent_placeholders() -> None:
    assert "%" not in Path(OUT).read_text()


def test_repository_copies_of_spec_files_are_unchanged() -> None:
    root = Path(__file__).resolve().parents[2]
    for copy, source in (
        ("config/defaults.yaml", "docs/spec/config/defaults.yaml"),
        ("AGENTS.md", "docs/spec/AGENTS.md"),
    ):
        assert (root / copy).read_text() == (root / source).read_text(), f"{copy} differs from {source}"
