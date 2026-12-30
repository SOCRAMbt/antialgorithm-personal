# Card plan and file ownership

Status: executed with plain subagents, not AI-OFFICE. See `docs/FINAL_REPORT.md`.

Master plan: `antialgorithm_evolution_plan_maestro.md`
Upstream (read only): `~/antialgorithm` at 71e13cd.
Full directive: the `/ai-office:run` message of 2026-12-30.

| Card | Agent | Objective | Owned paths |
|---|---|---|---|
| 1 | `aa-architect` | Reverse-engineer mankidev/antialgorithm from its real source and specify a safe migration and core contract. | `docs/research/ORIGINAL_REPOSITORY_AUDIT.md`, `docs/architecture/**`, `docs/decisions/**`, `tests/regression/**` |
| 2 | `aa-divergence` | Build exploration: problem frame, assumption discovery, divergence, seed engine, counterfactual testing. | `src/aa_core/problem_frame.py`, `src/aa_core/divergence.py`, `src/aa_core/seed_engine.py`, `data/operators.json`, `tests/unit/test_divergence*.py`, `tests/unit/test_seed*.py` |
| 3 | `aa-novelty` | Detect structural cliches and repetition; build collision and signature analysis; attack the divergence work. | `src/aa_core/novelty.py`, `src/aa_core/structural_fp.py`, `src/aa_core/creative_collision.py`, `src/aa_core/signature.py`, `data/meta_cliche_rules.json`, `modules/creative_collision.md`, `tests/unit/test_novelty*.py`, `tests/unit/test_collision*.py` |
| 4 | `aa-memory` | Build the local-first decision ledger and creative genome: auditable, reversible, isolated per project. | `src/aa_core/paths.py`, `src/aa_core/store.py`, `src/aa_core/ledger.py`, `src/aa_core/genome.py`, `modules/creative_memory.md`, `tests/unit/test_ledger*.py`, `tests/unit/test_genome*.py`, `tests/security/**` |
| 5 | `aa-artux` | Build the DesignProgram, functional UX contract and visual checks without harming product function. | `src/aa_core/art_direction.py`, `src/aa_core/svg_dom.py`, `src/aa_core/svg_check.py`, `modules/art_direction.md`, `modules/ui_functional.md`, `tests/unit/test_art*.py`, `tests/unit/test_svg*.py` |
| 6 | `aa-language` | Build voice spec, text linting and name checking, including natural rioplatense Spanish. | `src/aa_core/text_lint.py`, `src/aa_core/name_check.py`, `modules/language_brand.md`, `data/promptonyms/**`, `tests/unit/test_text_lint*.py`, `tests/unit/test_name_check*.py` |
| 7 | `aa-validation` | Build the blind A/B benchmark and acceptance criteria, and examine the other components adversarially. | `benchmarks/**`, `src/aa_core/evaluation.py`, `modules/evaluation.md`, `tests/integration/**`, `docs/research/BENCHMARK_METHODOLOGY.md` |

Coordinator owns: `SKILL.md`, `README.md`, `CHANGELOG.md`, `AGENTS.md`, `pyproject.toml`, `src/aa_core/__init__.py`, `cli.py`, `doctor.py`, `schema.py`, `scripts/`, `adapters/`.

Order: card 1 first (contract), then 2, 4, 5, 6, then 3 and 7.

Upstream facts seen so far (to be verified by card 1): there is a `scripts/history.py` that the master plan does not list; `rough.py` has 934 lines, `check.py` 612.
