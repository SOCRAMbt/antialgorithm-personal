<p align="center">
  <img src="assets/readme/hero.svg" width="100%" alt="antialgorithm Personal Edition: most answers pile up at the average, one point off the peak is chosen for fit">
</p>

<h1 align="center">antialgorithm Personal Edition</h1>

<p align="center">
  <strong>A local-first engine for creative choices that are still open.</strong><br>
  It looks past the average first answer, and keeps the conventional one when that is best.
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#use-it-as-a-claude-code-skill">Claude Code skill</a> ·
  <a href="#capability-map">Capabilities</a> ·
  <a href="#honest-status">Status</a> ·
  <a href="#resumen-en-español">Español</a>
</p>

<p align="center">
  <code>v2.0.0</code> &nbsp;·&nbsp; <code>Python 3.10+</code> &nbsp;·&nbsp; <code>zero dependencies</code> &nbsp;·&nbsp; <code>MIT</code> &nbsp;·&nbsp; <code>benchmark: NOT APPROVED</code>
</p>

<p align="center"><img src="assets/readme/divider.svg" width="100%" alt="Section divider"></p>

## What it is

A skill (`SKILL.md` plus on-demand modules) and a Python CLI, `aa`, for ideas, names, visual style, interface design and copy.

**The Python code calls no model.** It builds prompts, checks replies, stores decisions and runs deterministic checks. Your agent does the thinking; `aa` keeps the record and runs the checks.

It is not meant for code identifiers, bug fixes, choices you already made, or forms fixed by standing rules.

<p align="center">
  <img src="assets/readme/pipeline.svg" width="100%" alt="Nine-step decision flow from Frame to Record, with an early exit at Route when convention is needed">
</p>

<details>
<summary><strong>The pipeline, step by step</strong></summary>

| # | Step | What happens |
|---|---|---|
| 1 | Frame | Objective, audience, constraints, what is open |
| 2 | Route | If convention is what users need, deliver it well and stop |
| 3 | Memory | Optional: read stored project preferences |
| 4 | Default | Name the obvious solution and the assumptions holding it up |
| 5 | Explore | Hypotheses with different mechanisms, each tied to the brief |
| 6 | Verify | A separate pass for repetition and cliche signals |
| 7 | Gate | Drop anything that fails fit, coherence, accessibility or function |
| 8 | Recommend | One option, with the fact that makes it better |
| 9 | Record | Only real feedback reaches the ledger |

</details>

<p align="center"><img src="assets/readme/divider.svg" width="100%" alt="Section divider"></p>

## Quick start

No install is needed. Clone the repository and run from its root. `AA_STATE_HOME` sends all state to a temporary folder, so your first run leaves your personal memory alone.

```bash
# POSIX shell or Git Bash
export AA_STATE_HOME="$(mktemp -d)"
python scripts/aa.py doctor --json
```

```powershell
# PowerShell
$env:AA_STATE_HOME = Join-Path $env:TEMP "aa-try"
python scripts/aa.py doctor --json
```

Output from a Windows machine without an SVG rasterizer (abridged):

```json
{"schema_version": "2.0", "ok": true, "command": "doctor", "degraded": true,
 "warnings": ["no SVG rasterizer with Pillow: visual checks are static only"]}
```

### Try three checks

**Contrast.** Gray `#777777` on white misses WCAG 2.2 AA by 0.02.

```bash
python scripts/aa.py design contrast "#777777" "#ffffff"
```

```json
"wcag22": { "ratio": 4.48, "required": 4.5, "passes": false, "level": "AA" }
```

**Copy.** The linter points at places to reread.

```bash
echo "Not only fast but also secure." | python scripts/aa.py lint text - --lang en
```

```json
"rule": "negative_parallelism", "excerpt": "Not only fast but",
"message": "'not only X but Y' frame; consider stating Y directly"
```

**Divergence.** Get a prompt that asks your agent for hypotheses with distinct mechanisms.

```bash
python scripts/aa.py diverge --objective "Name a CAD diff tool"
```

```text
"mode": "fast",
"expected_hypotheses": [4, 6],
"reasons": ["small problem: one pass is enough"]
```

<details>
<summary><strong>More commands</strong></summary>

```bash
python scripts/aa.py lint name --candidates "Alpha,Beta"
python scripts/aa.py ledger inspect
python scripts/aa.py memory inspect
python scripts/aa.py design contrast -h
```

`lint name` returns review signals only. It does not check availability or trademarks.

</details>

### Install the `aa` command

```bash
python -m pip install -e .
aa --version        # 2.0.0
```

Use an editable install: a wheel does not yet include `data/`.

SVG rendering is optional. It needs `resvg-py` (or `rsvg-convert` / `cairosvg`) plus Pillow.

## Use it as a Claude Code skill

Link this folder into your skills directory. Run one of these from the repository root:

```powershell
# PowerShell
New-Item -ItemType Junction -Path $HOME\.claude\skills\antialgorithm-personal -Target (Get-Location)
```

```bash
# macOS / Linux
ln -s "$(pwd)" ~/.claude/skills/antialgorithm-personal
```

Then ask your agent for something creative, and give feedback such as "keep this" or "not this, too corporate". The agent records it with `ledger add`.

The skill name differs from upstream `antialgorithm`, so both can be installed. Loading it as an installed skill is **not verified**. The POSIX link command has not been run.

Other hosts: [Gemini and hosts without local execution](adapters/gemini/README.md) (not verified), [MCP](adapters/mcp/README.md) (not implemented).

<p align="center"><img src="assets/readme/divider.svg" width="100%" alt="Section divider"></p>

## Capability map

<p align="center">
  <img src="assets/readme/capabilities.svg" width="100%" alt="Map of the 15 aa commands in three groups: Explore, Inspect, and Remember and prove">
</p>

The `aa` CLI has 15 commands. The core uses the Python standard library only. Run `python scripts/aa.py <command> --help` for any of them.

| Area | Command | What it does |
|---|---|---|
| Explore | `frame` | Builds a problem frame |
| Explore | `diverge` | Scaffolds divergent hypotheses |
| Explore | `counterfactual` | Compares two decisions |
| Explore | `seed` | Gives structured exploration seeds |
| Explore | `collision` | Transfers structure across domains |
| Inspect | `novelty` | Flags repetition and cliche signals |
| Inspect | `signature` | Shows habits of past outputs |
| Inspect | `check` | Checks an SVG's text, contrast and safety |
| Inspect | `lint` | Reviews text or names (`lint text`, `lint name`) |
| Inspect | `design` | Art direction, tokens, contrast, UX contract |
| Remember and prove | `memory` | Creative memory: inspect, edit, forget, export, import |
| Remember and prove | `ledger` | Creative ledger of decisions |
| Remember and prove | `genome` | Derived creative preferences |
| Remember and prove | `bench` | Blind three-arm benchmark |
| Remember and prove | `doctor` | Reports real capabilities |

The skill loads only the module the task needs:

| Task | Module |
|---|---|
| Visual piece, identity, poster | [`modules/art_direction.md`](modules/art_direction.md) |
| App, web, dashboard | [`modules/ui_functional.md`](modules/ui_functional.md) |
| Copy, naming, voice | [`modules/language_brand.md`](modules/language_brand.md) |
| Stuck in one domain | [`modules/creative_collision.md`](modules/creative_collision.md) |
| Remembering preferences | [`modules/creative_memory.md`](modules/creative_memory.md) |
| Comparing versions | [`modules/evaluation.md`](modules/evaluation.md) |

### Your memory is plain files

State lives on your machine. Inspect, correct, forget and export it with `aa memory`. Add `--incognito` after a subcommand to write nothing.

`forget` cannot reach exports, v1 history, backups or disk snapshots. Nothing is encrypted.

<p align="center"><img src="assets/readme/divider.svg" width="100%" alt="Section divider"></p>

## Honest status

The core is built and tested. The preliminary benchmark says **NOT APPROVED**: there is no evidence that v2.0 is better than the base model.

<p align="center">
  <img src="assets/readme/benchmark.svg" width="100%" alt="Chart of the preliminary benchmark, verdict NOT APPROVED, with win rates and 95% intervals">
</p>

| Comparison (win rate of v2 unless noted) | Value | 95% interval | Gate |
|---|---|---|---|
| Usefulness vs v1.1.0 | 0.83 | 0.67 to 1.00 | Pass |
| Adequacy vs v1.1.0 | 0.75 | 0.58 to 0.92 | Pass |
| Preference vs v1.1.0 | 0.71 | 0.50 to 0.88 | Inconclusive |
| Usefulness vs base model | 0.54 | 0.29 to 0.79 | Inconclusive |
| Adequacy vs base model | 0.38 | 0.17 to 0.58 | **Fail** |
| Originality vs v1.1.0 | 0.25 | 0.04 to 0.50 | v2 worse |
| Diversity ratio, v2 / base (minimum 1.25) | 0.96 | n/a | **Fail** |
| Conventional-trap bypass (all three arms score 1.00) | 1.00 | n/a | Pass |

Scope of that run: 6 tasks, 2 runs per cell, LLM judges of the same model, 0 human judges. The skills ran as text only, so scripts, memory and verifiers were not measured. Details: [final report](docs/FINAL_REPORT.md) (Spanish), [benchmark report](benchmarks/reports/p2-preliminary.md), [method](docs/research/BENCHMARK_METHODOLOGY.md).

<details>
<summary><strong>Verification level by feature</strong></summary>

"Tested" means automated tests. "Verified" means an independent reviewer also reproduced it.

| Feature | Status |
|---|---|
| CLI, JSON envelope, flags | Verified |
| Project isolation, incognito | Verified (see the `--project` limit below) |
| Ledger, import, forget | Verified |
| WCAG 2.2 / APCA contrast, static SVG checks | Verified |
| UX contract | Verified |
| Problem frame, divergence, seeds, counterfactual, assumptions | Tested |
| Novelty, fingerprints, collision, signature | Tested; rules experimental |
| Genome, decay, epsilon | Tested; parameters experimental |
| Text and name lint | Tested; word lists experimental |
| Benchmark runner | Tested |
| Raster rendering | Not verified |
| POSIX file locking | Not verified (Windows only) |
| Installed Claude Code skill; level 0 (Gemini) | Not verified |
| MCP, MAP-Elites, HTML/DOM audit, embeddings | Not implemented |

</details>

### Known limits

- Novelty detectors can be dodged with synonyms, false labels or omitted relations.
- Four cosmetic variants of one idea can pass response validation.
- The divergence prompt names the default before sampling, and some perturbations feed its own habits.
- Without `--project`, `novelty` and `signature` read every project.
- The ledger rewrites its whole file on each new entry.
- Thresholds, half-lives and epsilon are unvalidated defaults.

## Layout

```text
.
├── SKILL.md          entry point for agents
├── modules/          loaded on demand, one per kind of task
├── src/aa_core/      standard-library core and the aa CLI
├── scripts/          aa.py launcher and the v1 scripts, unchanged
├── data/             operators, cliche rules, promptonym lists
├── adapters/         Claude Code, Gemini, MCP
├── benchmarks/       tasks, thresholds, runner, reports
├── tests/            automated tests
└── docs/             architecture, ADRs, research, user guide
```

Start with the [user guide](docs/user-guide/README.md), then the [system overview](docs/architecture/SYSTEM_OVERVIEW.md) and the [decision records](docs/decisions/ADR/).

## Tests

```bash
python -m pip install "pytest>=8"
python -m pytest -q
```

```text
422 passed, 1 skipped
```

Run on Windows with Python 3.12.

## Resumen en español

**antialgorithm Personal Edition** es un motor local para explorar y decidir cuando una elección creativa sigue abierta: ideas, nombres, diseño, textos. El código Python no llama a ningún modelo: arma prompts, revisa respuestas, guarda decisiones y ejecuta chequeos deterministas.

Para probarlo, definí `AA_STATE_HOME` con una carpeta temporal y ejecutá `python scripts/aa.py doctor --json`. No tiene dependencias y requiere Python 3.10 o superior.

El estado es honesto: el núcleo está implementado y testeado, pero el benchmark preliminar da **NOT APPROVED**. No hay evidencia de que la v2.0 sea mejor que el modelo base.

## License and credit

MIT. See [LICENSE](LICENSE).

This is a fork of [antialgorithm](https://github.com/mankidev/antialgorithm) v1.1.0 by **mankidev** (MIT, copyright 2026). The v1 scripts `seed.py`, `moves.py`, `history.py`, `rough.py` and `check.py` are copied unchanged. What v2.0 adds is listed in the [changelog](CHANGELOG.md).

<p align="center"><img src="assets/readme/divider.svg" width="100%" alt="Section divider"></p>
