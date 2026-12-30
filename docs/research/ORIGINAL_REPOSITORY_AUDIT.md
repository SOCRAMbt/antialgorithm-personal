# Audit of mankidev/antialgorithm (upstream)

Date: 2026-12-30. Source: local clone `~/antialgorithm`, commit `71e13cd`
(2026-12-23), remote `https://github.com/mankidev/antialgorithm`. The clone was not modified.

Labels used here: **code** = read in the source; **run** = observed by executing it
(see `tests/regression/`); **prompt** = text the model is asked to follow, not enforced;
**inference** = reasoning, not verified.

## 1. Limits of this audit

- The clone is shallow (`git rev-list --count HEAD` = 1) and has no tags. Commit history,
  PR #8 and other commits named by the master plan could not be verified.
- Version `1.1.0` comes from `.claude-plugin/plugin.json`. `scripts/pyproject.toml` says `0.0.1`.
- The nine translated READMEs were only checked for existence, line count (96, same as
  English) and section count. Their wording was not read. Images were not analysed.
- `check.py` rendering paths were not executed: this machine has numpy and Pillow but
  neither `rsvg-convert` nor `cairosvg`.

## 2. Inventory

| Path | Lines | What it is |
|---|---|---|
| `SKILL.md` | 103 | Core prompt. Frontmatter `name`, `description` (auto-loads). |
| `visuals.md` | 63 | Prompt read only for visual work, including an "Interfaces" section. |
| `scripts/seed.py` | 305 | Random starting point. stdlib + `history`. |
| `scripts/history.py` | 138 | Shared JSONL persistence. **Not listed by the master plan.** |
| `scripts/moves.py` | 37 | Show or add the "main move" of an answer. |
| `scripts/rough.py` | 934 | Hand-made distortion of SVG geometry and letters. stdlib. |
| `scripts/check.py` | 612 | Text checks on a rendered SVG. numpy, Pillow, renderer. |
| `scripts/pyproject.toml` | 15 | Dependencies `numpy`, `Pillow`; extra `cairo`; `requires-python = ">=3"`; uv `package = false`. |
| `.claude-plugin/` | | `plugin.json` (`skills: ["./"]`), `marketplace.json`, icon. |
| `README.md`, `docs/README_*.md`, `CONTRIBUTING.md`, `LICENSE` (MIT, 2026 mankidev), `.gitignore`, `images/` | | Documentation and support. |

There is no test suite, no CI configuration and no benchmark in the tree.

## 3. Current flows

```text
request -> SKILL.md (prompt)
  rich context  -> start from it
  thin, short   -> answer from a seed or stated guess, ask one question at the end
  thin, long    -> ask one question first
  thin, "now"   -> seed.py visual|text|idea  -> history.jsonl
  visual work   -> visuals.md -> rough.py (hand-made methods only) -> check.py -> look at renders
  off-default   -> moves.py (list) before showing -> moves.py add (record) after showing
```

Only the four script calls are executable. Whether the model makes them is up to the model.

## 4. Script behaviour

### 4.1 history.py (code, run)

- File: `$ANTIALGORITHM_HISTORY` (a file, or a directory that gets `history.jsonl`);
  otherwise `<state>/antialgorithm/history.jsonl`, where `<state>` is `$XDG_STATE_HOME`
  only when absolute, else `~/.local/state`. The same rule applies on Windows.
- Row: `{"date": "YYYY-MM-DD", "type": "seed"|"move", ...}`. Seed rows add `kind` and
  `seed` (object axis to string); move rows add `move` (string). No time, project,
  outcome or schema version.
- Cap of 300 rows **shared by both types**: seeds evict moves and the reverse.
- Writes: lock file `<path>.lock` (`O_CREAT|O_EXCL`, wait 15 s, stale after 10 s), rewrite to
  `<path>.<pid>.tmp`, `os.replace`. No `fsync`, so atomic against readers but not
  guaranteed durable after power loss.
- Reads tolerate UTF-8 BOM, UTF-16, CRLF and invalid bytes; unparseable rows are skipped on
  read but kept on rewrite.
- Legacy migration: if the target is missing and `<scripts>/../history.jsonl` exists, it is
  copied. This runs on any read, **including `seed.py --no-log`**, so `--no-log` is not a
  strict "write nothing".

### 4.2 seed.py (code, run)

- Usage: `seed.py [visual|text|idea] [--only AXIS] [--keep AXIS=VALUE]... [--no-log]`,
  default `visual`. Output: one `axis: value` line per axis, plain text only.
- Axes, in order:
  - visual: `method, color, layout, type, verb, scale, setting, region, anchor`
  - text: `voice, entry, register, setting, region, anchor`
  - idea: `verb, constraint, scale, pressure, setting, region, anchor`
- `random.SystemRandom`. There is **no seed option**: rolls cannot be reproduced.
- `method` picks a family uniformly (4 families), then a method.
- `anchor` is always printed. For visual seeds it is, with probability 0.5, one of six
  "no single object, ..." values instead of an object.
- Anti-repetition: from the last 12 seed rows, per axis, exclude up to `len(pool)//2` of the
  most recent distinct values. Exact string match only.
- Fixed clash rules (4 pairs) plus colour rules for methods with their own colours; up to
  200 retries, then exit 1.
- `--keep` matches known values case-insensitively and accepts any free text otherwise.
- `--only` prints and logs only that axis (`method` also rolls `color`). Clashes are checked
  only against the kept and rolled axes, so without `--keep` a rolled value can clash with
  the seed the user still holds.
- Exit: 0; 1 for bad `--keep`, unknown axis or unsatisfiable keeps; 2 for argparse errors.
  A failed history write prints a warning on stderr and still exits 0.

### 4.3 moves.py (code, run)

- `moves.py [show|add] [text...] [--last N]`, default `show`, `N=12`.
- `add` joins the words with spaces, prints `saved: <text>`. `show` prints
  `<date>  <move>` newest first, or `no moves saved yet`.
- Exit: 1 for empty text or failed write; 2 for `--last` below 1.
- It stores and lists. It performs **no comparison**; judging repetition is prompt-only.

### 4.4 rough.py (code, run except where noted)

- `rough.py SRC DST [--amount 1.0] [--seed INT]`; prints `wrote DST (amp X)`.
- Turns line, rect, polygon, polyline, circle and ellipse into wobbled paths, roughens path
  data, shifts `use`, jitters letters (`rotate`, `dy`), and adds a displacement filter to
  large text. A rect covering at least 90 % of the canvas is left alone (code).
- Skips `defs, clipPath, mask, pattern, filter, marker, symbol`, gradients, `style, title,
  desc`, and any element with `data-rough="off"` (an opt-out the prompts never mention).
- Re-resolves the SVG's CSS so tag changes do not alter the style (`Sheet.keep_values`).
- Reproducible with `--seed`. Refuses nesting over 500 levels and svgz. Overwrites `DST`
  without asking, and `DST` may equal `SRC`.

### 4.5 check.py (code; argument and missing-renderer errors run)

- `check.py SVG [--out DIR] [--width 800 (100..4000)] [--small 64 (8..1024)]
  [--min-text 1.2 (0..100)]`.
- Needs numpy and Pillow (exit 1 at import otherwise). Renderer: `rsvg-convert` if on PATH,
  else `cairosvg`; on Windows it searches common folders for `libcairo-2.dll`.
- Renders full size and icon size; then **one extra render per `<text>` element** (plus
  more for filtered or translucent text). This explains why dense screens are slow
  (inference; not timed). `visuals.md` itself says "minutes".
- Reports per text: draws nothing, off an edge, too small, covered, low contrast; also
  missing CJK fonts (only when `fc-list` exists). Contrast threshold is 3:1, or 2:1 for text
  at twice `--min-text`. **These are below WCAG 2.2 AA (4.5:1, large text 3:1)** and must
  never be reported as WCAG conformance.
- It does not check non-text elements, letters drawn as paths, or text overflowing its box.
- Output: `render:`, `small Npx:`, `texts checked:`, `note:`, then `problems:` (exit 1) or
  `no text problems found. Now look at both renders yourself.`
- Without `--out`, PNGs go to `<tmp>/antialgorithm_check/<name>-*` and are never deleted.

## 5. Code, prompt and documentation

| Concern | Where it lives |
|---|---|
| Name the default and move for a project reason | prompt |
| Not swapping a cliche for its opposite; "escape becomes a default" | prompt |
| Seed to idea, local detail, language of the output | prompt |
| Comparing with past moves | prompt (code only lists) |
| Interface three-layer redesign, poster scale, 200 KB SVG limit | prompt (nothing enforces them) |
| Random start, literal non-repetition | code |
| SVG roughening, text legibility checks | code |
| Text/naming checks, feedback, project isolation, JSON output, benchmark | absent |

Documentation versus code:

- README describes the text seed as "a voice, a way in and a register"; the axis is named
  `entry`, and text and idea seeds also print `setting, region, anchor` (README says so two
  sentences later, calling the last one "object").
- README omits `ANTIALGORITHM_HISTORY`; only CONTRIBUTING mentions it.
- README's showcase compares six unfiltered runs with a selection of about twelve. It says so
  itself; it is not evidence of an average improvement.

## 6. Dependencies, debt and risks

- Runtime: Python 3; numpy + Pillow + renderer for `check.py` only.
- Debt (code): module-level `history.PATH` fixed at import; global `RECENT`; `check.py` and
  `rough.py` duplicate SVG parsing with different rules; no comments by project policy.
- `SKILL.md` names stock cliches (cream/beige grounds, sea and tide names...) in the same
  prompt that generates, which the master plan flags as a possible rebound effect. The
  effect itself was not tested here.
- Worth preserving: the "default is X" rule, user rules override the skill, the bypass for
  explicit standard requests, seeds usable without any state, history outside the plugin
  folder, locking, `check.py`'s honesty ("Now look at both renders yourself").

## 7. Corrections to the master plan

| Plan says | Source says |
|---|---|
| Four scripts | Five files: `history.py` holds all persistence. |
| Visual seed: "50% object" | `anchor` is always present; half the time it is a "no single object" phrase. |
| No `--rng-seed` anywhere | True for `seed.py`; `rough.py` already has `--seed`. |
| `check.py` needs `cairo`/`rsvg-convert` | numpy and Pillow are mandatory; `rsvg-convert` is preferred, cairo is only the fallback. |
| `moves.py` avoids literal repetition | It never compares. Only `seed.py` avoids recent literal values. |
| Version v1.1.0 verified with PR/commit history | Version only from `plugin.json`; history not verifiable in this clone. |
| "~200 KB SVG limit" | Prompt guidance only. |
| `pyproject` deps are for `check.py` | Confirmed; also `version = "0.0.1"`. |

Plan statements about stars, showcase runs beyond the README text, and cited papers were not
checked.

## 8. Compatibility matrix (v1 to v2)

"Legacy script" means the verbatim v1 script kept under `scripts/` (ADR-0002). The `aa`
column is the contract in `docs/architecture/INTERFACES.md`, **not a statement that it is
implemented**.

| v1 behaviour | Legacy script | `aa` equivalent | Note |
|---|---|---|---|
| `seed.py [kind]`, `--keep`, `--only`, `--no-log` | unchanged | `aa seed` | Different axes/output allowed in `aa`; `--incognito` must be stricter than `--no-log`. |
| `moves.py show/add` | unchanged | `aa ledger` | Free text does not convert to a fingerprint. |
| `rough.py` | unchanged | none planned in INTERFACES | Removing the script would lose the feature. |
| `check.py` | unchanged | `aa check` | New command must keep the render checks or delegate to the script; static-only mode must be labelled degraded. |
| `history.jsonl` path and format | unchanged | new state dir | Separate files, no shared writes. |
| `SKILL.md` + `visuals.md` | n/a | coordinator's `SKILL.md` | Keep the rules listed under "worth preserving". |

## 9. Behaviours the `scripts/` wrappers must preserve

Run `AA_COMPAT_SCRIPTS=scripts python -m pytest tests/regression` to verify.

1. File names, flags, defaults, positional arguments (sections 4.1 to 4.5).
2. seed: axis names and order per kind, `axis: value` lines, keep/only semantics, clash
   rules, 12-seed anti-repetition, exit codes 0/1/2.
3. moves: `saved:` line, newest-first `date  move`, `no moves saved yet`, default 12.
4. history: location rules including `ANTIALGORITHM_HISTORY` and absolute-only
   `XDG_STATE_HOME`, row format, 300 cap, concurrent appends, tolerant reads.
5. rough: `--seed` reproducibility, `data-rough="off"`, pattern tiles untouched.
6. check: stdout lines, exit 1 on problems, `--min-text`, `--out` with `full.png` and
   `small.png`.
7. `history.py` must stay importable next to `seed.py` and `moves.py`
   (`history.load`, `history.add`).

## 10. Migration plan

1. Keep upstream scripts verbatim in `scripts/` with the MIT notice; no behaviour change
   (ADR-0002). If the coordinator writes delegating wrappers instead, they must pass section 9.
2. Build `aa_core` beside them with its own state (ADR-0003). Nothing reads or rewrites v1
   history automatically.
3. No automatic import. On Windows the v1 file (`~/.local/state/...`) and the v2 default
   (`%LOCALAPPDATA%\antialgorithm`) differ, so any future importer must resolve the v1 path
   with the v1 rules, read only, and import moves as summaries with no invented fingerprint,
   project or outcome.
4. Switch `SKILL.md` to call `aa` command by command only after each command passes tests;
   keep the script calls as fallback.
5. Rollback: delete the v2 state directory and reinstall upstream; v1 data was never touched.
