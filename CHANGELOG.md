# Changelog

## 2.0.0 (unreleased)
Fork of mankidev/antialgorithm v1.1.0 (MIT).

### Added
- `aa` CLI with versioned JSON envelope (`schema_version` 2.0) and `doctor`.
- Problem frame, assumption discovery, divergence, seed engine, counterfactual testing.
- Structural fingerprints, repetition and cliche signals, collision and signature analysis.
- Decision ledger, derived genome, project memory, forget/export/import.
- DesignProgram, WCAG 2.2 contrast, complementary APCA, UX contract, static SVG checks.
- Text linting and name checking (ES/EN).
- Blind three-arm benchmark runner.

### Kept
- v1 scripts `seed.py`, `moves.py`, `history.py`, `rough.py`, `check.py`, copied unchanged.

### Changed
- v2 state lives in its own directory; v1 history is imported with `aa memory import-v1`.
