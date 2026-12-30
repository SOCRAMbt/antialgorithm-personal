# Interface contract (all modules)

Python >= 3.10, standard library only in `src/aa_core`. UTF-8 everywhere. Must work on Windows and POSIX.
Already written, read before coding: `src/aa_core/schema.py`, `tests/conftest.py`, `pyproject.toml`.

## CLI registration
Each CLI-facing module exposes:

    def register(subparsers, common): ...

`common` is an argparse parent parser owned by `cli.py` with `--json`, `--project ID`, `--incognito`.
Use `subparsers.add_parser(name, parents=[common])`, then `set_defaults(handler=fn)` on the leaf parser.
`fn(args) -> dict` returns the envelope `data`. Raise `schema.AAError` for expected failures.
To report warnings or degraded mode, include `"warnings": [...]` / `"degraded": true` keys in the returned dict; `cli.py` lifts them.
Modules never print and never call `sys.exit`. `cli.py`, `doctor.py` belong to the coordinator.

## Command ownership
| Module | Commands |
|---|---|
| problem_frame, divergence, seed_engine | `frame`, `diverge`, `seed`, `counterfactual` |
| novelty, creative_collision, signature | `novelty`, `collision`, `signature` |
| ledger, genome | `ledger`, `genome`, `memory` |
| svg_check, art_direction | `check`, `design` |
| text_lint, name_check | `lint text`, `lint name` (both register under one `lint` parser: `text_lint.register` creates it and calls `name_check.register_lint(lint_subparsers, common)`) |
| evaluation | `bench` |

## Data shapes
- Fingerprint: dict with exactly `schema.FINGERPRINT_FIELDS`, each a short string; `surface` is stored separately. `structural_fp.py` owns the vocabulary and `validate(fp) -> list[str]` problems.
- Problem frame: dict with `objective, audience, context, domain, components[], hard_constraints[], soft_constraints[], assumptions[], contradictions[], open_axes[], success_criteria[]`. Only `objective` is required.
- Persistence: only `store.py` (memory) writes state. `paths.state_dir()` resolves `$AA_STATE_HOME`, then `$XDG_STATE_HOME/antialgorithm`, then `%LOCALAPPDATA%\antialgorithm`, then `~/.local/state/antialgorithm`.
- Ledger public API (memory): `ledger.add(event: dict) -> dict`, `ledger.events(project: str | None = None) -> list[dict]`. An event has `id, ts, project, fingerprint, surface, summary, outcome (accepted|edited|rejected|abandoned|None), attribution (context_mismatch|execution_error|saturation|global_dislike|None)`.
- `incognito` means nothing is written.

## Rules
- Generation code never reads `data/meta_cliche_rules.json`.
- Never report a render, script or write that did not happen.
- Tests live in `tests/unit/test_<your module>*.py`; do not edit `conftest.py`.
