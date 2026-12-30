# Data flow

1. Brief to frame (`problem_frame`).
2. Frame to prompt (`divergence`, `seed_engine`); generation reads `data/operators.json` only.
3. Model reply to structural validation.
4. Separate verification (`novelty`), which reads `data/meta_cliche_rules.json` and ledger history.
5. Domain checks (`design`, `check`, `lint`).
6. Real feedback to `ledger.jsonl`; `genome.json` is recomputed from it.

The model runs outside the code. The only network use is `aa bench generate/judge`, through `claude -p`.
