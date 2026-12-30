# Security

- Core makes no network calls; `bench` sends prompts to the model through `claude -p`.
- State is unencrypted plain text in the user's state directory.
- Project ids reject path-like and reserved names.
- SVG parsing refuses internal DTD subsets and entities.
- `forget` removes records from ledger and derived files; it cannot reach exports, backups or snapshots.
- Tests: `tests/security/`. POSIX locking has not been executed (only Windows).
