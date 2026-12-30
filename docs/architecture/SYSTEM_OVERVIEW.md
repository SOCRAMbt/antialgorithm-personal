# System overview

Status on 2026-12-30: this describes the agreed structure. Modules are being written in
parallel; presence here is **not** evidence that a module works. The binding contract is
`INTERFACES.md`; upstream facts are in `../research/ORIGINAL_REPOSITORY_AUDIT.md`.

## Layers

```text
SKILL.md + modules/*.md      prompt layer (works with no Python: level 0)
        |
adapters/                    per-host packaging
        |
aa (src/aa_core/cli.py)      one JSON envelope, schema_version 2.0
        |
  explore      problem_frame, divergence, seed_engine
  verify       structural_fp, novelty, creative_collision, signature,
               svg_check, art_direction, text_lint, name_check
  remember     ledger, genome, store, paths
  measure      evaluation (+ benchmarks/)
  shared       schema, doctor

scripts/                     v1 command lines, independent of aa_core (ADR-0002)
```

Degradation levels: 0 prompt only; 1 Python 3.10+ stdlib; 2 visual extras or an SVG
renderer. A level that cannot run something must say so (`degraded`, `warnings`).

## Flow

```text
brief -> bypass? (conventional is right: deliver it and say why)
      -> frame -> seed / diverge           generation: never reads meta-cliche rules
      -> fingerprint -> novelty, lint, check    verification: separate pass (ADR-0004)
      -> one recommendation
      -> ledger (only on real feedback, never with --incognito)
      -> genome (derived from the ledger, rebuildable)
```

## Invariants

- `aa_core` imports only the standard library.
- Modules return data or raise `schema.AAError`; only the CLI prints and exits.
- Only `store.py` writes `aa_core` state. The legacy scripts keep their own file.
- Fingerprints have exactly `schema.FINGERPRINT_FIELDS`; surface is stored apart.
- Similarity and lint scores are review signals, not measures of creativity or quality.

## Gaps in the contract seen while auditing

- `cli.py` builds the envelope `command` from parser attributes ending in `_command`; nested
  subparsers need `dest="<name>_command"` or the sub-command is missing from the envelope.
- `cli.py` imports every name in `MODULES`, so one missing or broken module stops all
  commands.
- No `aa` command for `rough.py` appears in the command ownership table.

## Decisions

- [ADR-0001](../decisions/ADR/0001-core-and-adapters.md) stdlib core with adapters
- [ADR-0002](../decisions/ADR/0002-v1-scripts-verbatim.md) v1 scripts kept as they are
- [ADR-0003](../decisions/ADR/0003-local-jsonl-state.md) separate local JSONL state
- [ADR-0004](../decisions/ADR/0004-separate-verification.md) verification apart from generation
