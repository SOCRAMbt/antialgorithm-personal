# Evaluation

Load this when someone asks whether a skill, prompt or version is actually better.

## Rules

- Register thresholds before generating anything (`benchmarks/thresholds.json`).
- Compare three arms: model alone, the previous version, the new one. Same model, effort, output cap and prompt.
- Keep every output, failures included. Never re-roll a successful cell.
- Judge blind, in pairs, in both positions. A judge that flips with position gives no information.
- Prefer human judges. A model judging its own family is auxiliary evidence only.
- Read adequacy and usefulness first. Diversity or originality never compensates for losing them.
- Count tasks, not runs, as the independent unit.
- Small runs are PRELIMINARY. An unmeasured gate is INCONCLUSIVE, not passed.

## Commands

`aa bench plan|generate|packets|judge|ingest|report` (or `python benchmarks/eval_runner.py ...`).
Only `generate` and `judge` call a model and cost money; both accept `--dry-run`.

Method and limits: `docs/research/BENCHMARK_METHODOLOGY.md`.
