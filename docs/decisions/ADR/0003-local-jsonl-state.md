# ADR-0003: Local JSONL state, separate from v1

Date: 2026-12-30. Status: proposed. Deciders: Agent 01 (from the interface contract).

## Context
v1 keeps one 300-row JSONL mixing seeds and moves, without project or outcome. v2 needs
inspectable, editable, truly deletable memory per project.

## Decision
`aa_core` writes JSONL through `store.py` (lock, temp file, fsync, replace) under
`paths.state_dir()`. It never writes the v1 file. No automatic import. `--incognito` writes
nothing at all.

## Alternatives considered
- SQLite: better queries, harder to inspect by hand; not needed at this size.
- Extend the v1 file: the 300 cap would discard ledger events and v1 rewrites could race.

## Consequences
Simple and auditable. Each write rewrites or appends a text file, so very large ledgers would
need another decision. v1 moves are not visible to `aa` without an explicit importer.
