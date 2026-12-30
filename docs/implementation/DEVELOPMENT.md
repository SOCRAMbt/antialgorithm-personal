# Development

    npm test                      # python -m pytest -q
    AA_COMPAT_SCRIPTS=scripts python -m pytest tests/regression -q

Add a command: expose `register(subparsers, common)` in a module and list it in `cli.MODULES`.
Add tests under `tests/unit/`; `conftest.py` redirects state to a temp dir.
Specialist roles used to build this: `.claude/agents/aa-*.md`.
