"""Live-host and secret scan (AGENTS 3 rules 1-2; SPEC 15.3, 21.1; TECH-DESIGN 19; FR-17.3).

Scans every tracked or new, non-ignored text file (or every file when the folder is not a git checkout),
plus any extra paths given (for example a log folder), for:

- a host listed in config/forbidden_hosts.txt, matched as a whole host name: not preceded by a letter,
  digit, dot or hyphen, and not followed by a letter, digit or hyphen;
- a regular expression listed in config/secret_patterns.txt.

The two list files themselves are not scanned. A secret is never printed; only its position and the
pattern's label are.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "build",
    "dist",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "__pycache__",
    ".import_linter_cache",
}
OWN_LISTS = {"config/forbidden_hosts.txt", "config/secret_patterns.txt"}
MAX_BYTES = 2_000_000


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str  # "host" or "secret"
    label: str

    def render(self) -> str:
        what = f"live trading host {self.label}" if self.kind == "host" else f"secret matching {self.label}"
        return f"{self.path}:{self.line}: {what}"


def load_list(path: Path) -> list[str]:
    out: list[str] = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def files_to_scan(root: Path, extra: list[Path]) -> list[Path]:
    files: list[Path] = []
    if (root / ".git").exists():
        res = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"],
            capture_output=True,
            check=True,
        )
        files = [root / p for p in res.stdout.decode().split("\0") if p]
    else:
        for p in root.rglob("*"):
            if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS):
                files.append(p)
    for e in extra:
        files.extend(p for p in e.rglob("*") if p.is_file()) if e.is_dir() else files.append(e)
    return sorted(set(files))


def _host_regex(host: str) -> re.Pattern[str]:
    return re.compile(r"(?<![A-Za-z0-9.\-])" + re.escape(host) + r"(?![A-Za-z0-9\-])", re.IGNORECASE)


def _read_text(p: Path) -> str | None:
    try:
        data = p.read_bytes()
    except OSError:
        return None
    if len(data) > MAX_BYTES or b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def scan(root: Path, hosts: list[str], patterns: list[str], files: list[Path]) -> list[Finding]:
    host_res = [(h, _host_regex(h)) for h in hosts]
    secret_res = [(f"pattern {i + 1}", re.compile(p)) for i, p in enumerate(patterns)]
    findings: list[Finding] = []
    for p in files:
        try:
            rel = p.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            rel = p.as_posix()
        if rel in OWN_LISTS:
            continue
        text = _read_text(p)
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for h, rx in host_res:
                if rx.search(line):
                    findings.append(Finding(rel, n, "host", h))
            for label, rx in secret_res:
                if rx.search(line):
                    findings.append(Finding(rel, n, "secret", label))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fail when a live trading host or a secret is present.")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--hosts", type=Path, default=None)
    ap.add_argument("--patterns", type=Path, default=None)
    ap.add_argument("--paths", type=Path, nargs="*", default=[], help="extra files or folders, e.g. logs")
    args = ap.parse_args(argv)
    hosts = load_list(args.hosts or args.root / "config" / "forbidden_hosts.txt")
    patterns = load_list(args.patterns or args.root / "config" / "secret_patterns.txt")
    if not hosts:
        print("guard: config/forbidden_hosts.txt is empty; the live-host guard must stay (AGENTS 3)")
        return 1
    findings = scan(args.root, hosts, patterns, files_to_scan(args.root, args.paths))
    if findings:
        print(f"guard: {len(findings)} finding(s)")
        for f in findings:
            print(f"  - {f.render()}")
        return 1
    print(f"guard: ok ({len(hosts)} live hosts, {len(patterns)} secret patterns)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
