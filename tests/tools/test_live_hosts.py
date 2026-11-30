"""Tests for tools/check_live_hosts.py: the live-host and secret scans (AGENTS 3, FR-17.3).

Planted values are assembled at run time so that this file never contains a forbidden host or a
secret-shaped string itself; the repository scan would otherwise flag it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import check_live_hosts as lh

ROOT = Path(__file__).resolve().parents[2]


def lists() -> tuple[list[str], list[str]]:
    return (
        lh.load_list(ROOT / "config" / "forbidden_hosts.txt"),
        lh.load_list(ROOT / "config" / "secret_patterns.txt"),
    )


def planted_host() -> str:
    hosts, _ = lists()
    assert hosts, "config/forbidden_hosts.txt must list at least one live trading host"
    return hosts[0]


def scan_dir(d: Path) -> list[lh.Finding]:
    hosts, patterns = lists()
    return lh.scan(d, hosts, patterns, lh.files_to_scan(d, []))


def test_planted_live_host_fails(tmp_path: Path) -> None:
    (tmp_path / "settings.py").write_text(f'BASE_URL = "https://{planted_host()}/v2"\n')
    found = scan_dir(tmp_path)
    assert [f.kind for f in found] == ["host"]
    assert found[0].path.endswith("settings.py") and found[0].line == 1


def test_paper_host_sharing_the_same_ending_passes(tmp_path: Path) -> None:
    (tmp_path / "settings.py").write_text(f'BASE_URL = "https://paper-{planted_host()}/v2"\n')
    assert scan_dir(tmp_path) == []


def test_every_listed_host_is_caught(tmp_path: Path) -> None:
    hosts, _ = lists()
    (tmp_path / "hosts.yaml").write_text("".join(f"- {h}\n" for h in hosts))
    assert len(scan_dir(tmp_path)) == len(hosts)


@pytest.mark.fr("FR-17.3")
def test_planted_secrets_fail_and_are_not_echoed(tmp_path: Path) -> None:
    key = "AKIA" + "Q" * 16
    pem = "-----BEGIN " + "RSA PRIVATE KEY-----"
    assignment = 'api_key = "' + "x7" * 12 + '"'
    (tmp_path / "a.py").write_text(f'K = "{key}"\n')
    (tmp_path / "b.txt").write_text(pem + "\n")
    (tmp_path / "c.py").write_text(assignment + "\n")
    found = scan_dir(tmp_path)
    assert sorted(f.path for f in found) == ["a.py", "b.txt", "c.py"]
    assert all(f.kind == "secret" for f in found)
    assert all(key not in f.render() and "x7x7x7x7" not in f.render() for f in found)


@pytest.mark.fr("FR-17.3")
def test_secret_in_a_log_file_is_found(tmp_path: Path) -> None:
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "engine.log").write_text('{"event": "start", "token": "' + "Z9" * 15 + '"}\n')
    hosts, patterns = lists()
    found = lh.scan(tmp_path, hosts, patterns, lh.files_to_scan(tmp_path, [logs]))
    assert [f.kind for f in found] == ["secret"]


@pytest.mark.fr("FR-17.3")
def test_repository_has_no_live_host_or_secret() -> None:
    hosts, patterns = lists()
    found = lh.scan(ROOT, hosts, patterns, lh.files_to_scan(ROOT, []))
    assert found == [], "\n".join(f.render() for f in found)


def test_own_lists_and_binary_files_are_not_scanned(tmp_path: Path) -> None:
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "forbidden_hosts.txt").write_text(planted_host() + "\n")
    (tmp_path / "blob.bin").write_bytes(b"\x00\x01" + planted_host().encode())
    assert scan_dir(tmp_path) == []


def test_main_exit_codes(tmp_path: Path) -> None:
    hosts_file = ROOT / "config" / "forbidden_hosts.txt"
    patterns_file = ROOT / "config" / "secret_patterns.txt"
    args = ["--root", str(tmp_path), "--hosts", str(hosts_file), "--patterns", str(patterns_file)]
    assert lh.main(args) == 0
    (tmp_path / "x.py").write_text(f"H = '{planted_host()}'\n")
    assert lh.main(args) == 1
