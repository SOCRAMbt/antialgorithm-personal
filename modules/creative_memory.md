# Creative memory

Local only. Nothing is sent anywhere. Read and write it through `aa` or `aa_core.ledger` / `aa_core.genome`;
never claim something was saved unless the command said so.

## When to record
Record only real feedback (`accepted`, `edited`, `rejected`, `abandoned`). No answer means no event.
Explicit preferences are stored only when the user states one. Never infer them.

| Attribution | Effect on the genome |
|---|---|
| `context_mismatch` | counts against that context only, never globally |
| `execution_error` | no penalty |
| `saturation` | 21-day cooldown, no dislike |
| `global_dislike` | lowers global affinity |
| none, on a rejection | local to its context or project; global only if it has neither |

## Precedence
Current request > project preference > global preference > genome (context score) > genome (global score).

## Files (state dir: `$AA_STATE_HOME`, `$XDG_STATE_HOME/antialgorithm`, `%LOCALAPPDATA%\antialgorithm`, `~/.local/state/antialgorithm`)
`ledger.jsonl` (append-only events), `preferences.json` (explicit, no decay), `projects/<id>.json`
(project preferences, closing date), `genome.json` (derived snapshot, safe to delete).

## Isolation
Project ids are lower-cased; path-like and reserved names are rejected. A project's events shape the global
genome only if promoted (`--promote`), if they are an explicit global dislike, or if the same value has
evidence in 3+ projects. Another project's context labels are never shown.
`events()` without a project returns every project: callers working for a project must pass it.

## Decay and exploration
Half-life 90 days (circumstantial), 180 days (stable: 3+ evidences spanning 30+ days). A closed project
also decays with a 14-day half-life. Exploration share ε = 0.25. These are starting hypotheses, not validated.
Configure with `aa memory prefer --key genome.epsilon --value 0.3`
(also `genome.half_life_circumstantial_days`, `genome.half_life_stable_days`).
Fingerprint values must come from the `structural_fp` vocabulary.
`avoid.<fingerprint field>` and `prefer.<fingerprint field>` take comma-separated values.

## Commands
```
aa ledger add --fp-json fp.json --outcome rejected --attribution context_mismatch --context fintech --project acme
aa ledger inspect [--all] [--project ID]
aa ledger forget|export|import          (same as the memory forms)
aa memory inspect [--project ID]
aa memory edit --event ID --outcome accepted
aa memory prefer [--key K (--value V | --unset)] [--project ID]
aa memory forget (--project ID | --event ID | --before DATE | --all)
aa memory export [--out FILE [--force]]
aa memory import FILE
aa memory import-v1 path/to/history.jsonl
aa memory close-project --project ID
aa genome build [--half-life 90 180] | inspect
aa genome suggest --field aesthetic_philosophy --values a,b,c [--context X] [--n 3] [--epsilon 0.25]
```
`--incognito` writes nothing: `ledger add` returns the event with `persisted: false`, `genome build`
computes without writing, and edit, forget, import, export `--out` and preference changes are refused.

## Forgetting
`forget` rewrites the ledger without the data, deletes `genome.json` and rebuilds it from what remains,
and removes temp and backup copies of state files. `--event` removes its whole edit history.
Unreadable ledger lines (corrupt or from a newer version) are kept; only `--all`, or forgetting the whole
project named in the line, removes them.
`edit` alone keeps the old record (auditable); use `forget` to erase it.

Not covered: files you exported, the original v1 `history.jsonl`, OS or cloud backups, and disk blocks
on SSDs or filesystem snapshots. State is stored in plain text.
