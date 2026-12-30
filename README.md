# antialgorithm Personal Edition

Local-first creative exploration and decision engine. Fork of [antialgorithm](https://github.com/mankidev/antialgorithm) v1.1.0 (MIT).

The Python code calls no model. It builds prompts, checks replies, stores decisions and runs deterministic checks.

## Requirements
Python 3.10+. No dependencies. SVG rendering needs `resvg-py` (or `rsvg-convert`/`cairosvg`) plus Pillow.

## Install as a Claude Code skill
Copy or link this folder to `~/.claude/skills/antialgorithm-personal`. See `adapters/claude/`.

## Use
    python scripts/aa.py doctor --json
    python scripts/aa.py diverge --objective "Name a CAD diff tool"
    python scripts/aa.py lint name --candidates "Alpha,Beta"
    python scripts/aa.py design contrast -h
    python scripts/aa.py ledger inspect

`pip install -e .` gives the `aa` command. Use an editable install: a wheel does not yet include `data/`.

## Memory
Plain files on your machine. Inspect, edit, forget and export with `aa memory`. `--incognito` writes nothing.
`forget` cannot reach exports, v1 history, backups or disk snapshots.

## Docs
`docs/architecture/`, `docs/user-guide/`, `docs/research/`, `docs/implementation/`, `docs/decisions/ADR/`.

## Limits
Detectors are review signals. Thresholds, half-lives and epsilon are unvalidated defaults.
No claim of superiority over v1.1.0 or the base model: see `docs/research/BENCHMARK_METHODOLOGY.md`.
