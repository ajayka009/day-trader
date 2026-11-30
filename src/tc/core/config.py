"""Configuration loading (TECH-DESIGN 12).

`config/defaults.yaml` holds every tunable value and is loaded, unchanged, into `Settings`. The settings
classes are generated from that file (tools/gen_settings.py), so a missing or unknown key is refused.
`TC_CONFIG` may point to another file with the same shape.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import ValidationError

from tc.core.errors import ConfigError
from tc.core.settings_models import Settings

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULTS_PATH = REPO_ROOT / "config" / "defaults.yaml"

__all__ = ["DEFAULTS_PATH", "Settings", "load_settings"]


def load_settings(path: Path | None = None) -> Settings:
    p = path or Path(os.environ.get("TC_CONFIG", str(DEFAULTS_PATH)))
    try:
        raw = yaml.safe_load(p.read_text())
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"cannot read settings from {p}: {exc}") from exc
    try:
        return Settings.model_validate(raw)
    except ValidationError as exc:
        raise ConfigError(f"settings in {p} do not match config/defaults.yaml: {exc}") from exc
