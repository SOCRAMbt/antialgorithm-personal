# AGENTS

- Read `SKILL.md` for creative behaviour, `docs/architecture/INTERFACES.md` before changing code.
- `src/aa_core` is standard library only. Only `store.py` writes state; `scripts/` v1 copies are the recorded exception (ADR-0002).
- Test: `npm test` or `python -m pytest -q`. Tests never touch the real state directory.
- Upstream `mankidev/antialgorithm` is read only.
