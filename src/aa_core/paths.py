"""Where state lives, and which project ids may name a file."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .schema import AAError

APP = "antialgorithm"
_PROJECT = re.compile(r"[a-z0-9](?:[a-z0-9._-]{0,62}[a-z0-9_-])?")
_RESERVED = {"con", "prn", "aux", "nul", *(f"{d}{n}" for d in ("com", "lpt") for n in range(10))}


def state_dir() -> Path:
    """$AA_STATE_HOME, $XDG_STATE_HOME/antialgorithm, %LOCALAPPDATA%, then ~/.local/state."""
    override = os.environ.get("AA_STATE_HOME")
    if override:
        return Path(override).expanduser().resolve()
    xdg = os.environ.get("XDG_STATE_HOME", "")
    if os.path.isabs(xdg):
        return Path(xdg) / APP
    local = os.environ.get("LOCALAPPDATA", "")
    if os.path.isabs(local):
        return Path(local) / APP
    return Path.home() / ".local" / "state" / APP


def project_id(value) -> str:
    """Canonical (lower case) project id; anything that could escape or alias a file is rejected.

    Lower-casing keeps "Acme" and "acme" one project on every filesystem.
    """
    if isinstance(value, str) and value.isascii():
        candidate = value.lower()
        if _PROJECT.fullmatch(candidate) and candidate.split(".")[0] not in _RESERVED:
            return candidate
    raise AAError(f"invalid project id {value!r}: use 1-64 of a-z 0-9 . _ - (not a path or reserved name)")


def ledger_file() -> Path:
    return state_dir() / "ledger.jsonl"


def genome_file() -> Path:
    return state_dir() / "genome.json"


def preferences_file() -> Path:
    return state_dir() / "preferences.json"


def projects_dir() -> Path:
    return state_dir() / "projects"


def project_file(value) -> Path:
    return projects_dir() / f"{project_id(value)}.json"
