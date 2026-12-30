# Benchmark methodology

Code: `src/aa_core/evaluation.py`. Tasks: `benchmarks/tasks.jsonl`. Gates: `benchmarks/thresholds.json`.
No benchmark result exists yet: nothing here has been run against a paid model.

## Design

- **Arms**: `base` (neutral system prompt), `v110` (same prompt plus upstream v1.1.0 `SKILL.md`, read only),
  `v2` (same prompt plus this repository's `SKILL.md`).
- **Progressive disclosure**: with no tools the model cannot read files, so the runner appends the module
  each skill would load for the task domain (`visuals.md` for v1.1.0; `modules/*.md` for v2.0, always including
  `modules/divergence.md`; mapping in `evaluation.MODULES`). Traps load none. Every system prompt is saved under `<run>/system/`.
- **Tasks**: 35 across 11 categories, 5 of them conventional traps with deterministic checks.
- **Isolation**: `claude -p --safe-mode --strict-mcp-config --disable-slash-commands --tools ""
  --no-session-persistence --system-prompt-file ...`, run in an empty temporary directory. `--safe-mode`
  drops CLAUDE.md, user skills, plugins, hooks and MCP servers and keeps normal authentication (`--bare`
  would require an API key). Admin-managed policy settings and their hooks still apply.
- **Constants**: full model id, `--effort`, `CLAUDE_CODE_MAX_OUTPUT_TOKENS`, `--max-budget-usd`, prompt.
  The CLI exposes no temperature or sampling seed. Call order is shuffled so arms interleave.
- **No curation**: every attempt is appended to `outputs.jsonl`. Resume runs only missing cells.
  `--retry-errors` adds an attempt for failed calls and keeps the failure. Successful cells are never re-run.
- **Pre-registration**: the run stores the thresholds file and its hash, plus hashes of tasks and skill
  files. A changed configuration needs a new run directory; an edited threshold file voids the report.

## Blind judging

Run *i* of one arm is paired with run *i* of another. Each pair becomes two packets (A/B and B/A) with random
ids, shuffled; `key.json` alone maps them to arms. Give judges `packets.jsonl` only.

An LLM judge counts only when both positions are judged. Disagreeing positions score as a tie (0.5) and
lower `position_stability`. The master plan suggested discarding them; scoring a tie is the conservative
choice, since it cannot inflate a win rate.

Human verdicts enter with `bench ingest --file verdicts.jsonl`, one object per line:

    {"packet_id": "…", "judge": "name", "judge_type": "human", "preference": "A", "adequacy": "tie"}

`preference` is required; other dimensions are optional: originality, adequacy, coherence, usefulness,
functional, accessibility. Human verdicts drive the gates once there are 30, or when no LLM verdict exists.

## Metrics

| Metric | Definition |
|---|---|
| Win rate | (wins + 0.5 ties) / comparisons, for the first arm of the pair |
| 95% interval | Percentile bootstrap resampling whole tasks; none with fewer than 2 tasks |
| Vendi score | exp(entropy of eigenvalues of K/n) per task and arm, K = cosine of character 4-grams |
| Repetition | Mean pairwise similarity, repeated first five words, repeated line-shape skeleton |
| Structural collision | Share of same-task pairs matching 3 of 4 fingerprint fields; needs `--fingerprints` |
| Trap bypass | Trap outputs that contain the conventional answer within the word limit |
| Efficiency | Mean output and input tokens, latency, total cost including failed attempts |

## Labels and verdict

`PRELIMINARY` if runs < 10, tasks < 28, human judgments < 30 or any output is missing.
`NOT APPROVED` if any gate fails. `APPROVED` only if every gate passes and the run is not preliminary.
Otherwise `INCONCLUSIVE`.

## Sample size

The preference gate asks for a win rate of 0.60 with its interval above 0.50. For independent comparisons,
detecting 0.60 against 0.50 (two-sided alpha .05, power .80) needs about 194. Comparisons within a task are
correlated, so the effective number is smaller than tasks x runs: 35 tasks give wide intervals. A run of 6
tasks x 2 runs can find broken plumbing or a large regression, not a modest improvement.

## Limitations

- Skills are evaluated as text only: v1.1.0 `seed.py`/`moves.py`/`check.py` and v2.0 tools never run.
  Results say nothing about the tools.
- Same-family LLM judges have self-preference; position swapping does not remove it.
- Diversity metrics are surface proxies. They are not creativity or quality.
- Functional quality and accessibility come only from judges; no SVG or WCAG check is wired in.
- Meta-cliché rate (master plan 10.3) is not measured.
- Fingerprints are supplied externally; without them that gate stays INCONCLUSIVE.
- All arms are told not to mention tools, scripts, checks, memory or skills. Outputs that still do are
  listed as `unblinding_outputs`, block approval and are not edited. Detection is a regex and can miss.
- Win rates from several human judges are pooled; inter-rater agreement is not computed.
- No multiple-comparison correction: the preference gate is the primary one, other dimensions are descriptive.
