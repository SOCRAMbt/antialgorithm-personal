# ADR-0002: Keep the v1 scripts verbatim as the compatibility layer

Date: 2026-12-30. Status: proposed. Deciders: Agent 01; needs the coordinator's agreement.

## Context
`SKILL.md` calls `seed.py`, `moves.py`, `rough.py`, `check.py`; the first two depend on
`history.py`. `rough.py` and `check.py` are about 1,500 lines of tested-in-use SVG logic with
no upstream tests. `aa_core` has no equivalent for roughening.

## Decision
Copy the five files unchanged into `scripts/`, with the upstream MIT notice. They do not
import `aa_core`. This is an explicit exception to "only store.py writes state": they keep
writing their own v1 history file.

## Alternatives considered
- Delegating wrappers over `aa_core`: must re-create output, exit codes and clash rules;
  high risk of silent behaviour loss.
- Drop the scripts: loses features.

## Consequences
No behaviour change and nothing to migrate. Two memories exist side by side until a later,
tested switch. Known v1 limits (no reproducible seed, `--no-log` may still copy a legacy
history) remain. `tests/regression` verifies any replacement via `AA_COMPAT_SCRIPTS`.
