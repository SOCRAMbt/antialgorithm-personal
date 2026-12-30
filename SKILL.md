---
name: antialgorithm-personal
description: 'Explores and decides when a creative choice is left open: ideas, names, story, game mechanics, visual style, layout, interface design, slogans, copy. Finds better options than the average first answer and picks the conventional one when it is best. Not for code identifiers, bug fixes, choices the user already made, or forms fixed by standing rules. Also use for "too generic", "typical AI", "cliche".'
---

# antialgorithm Personal Edition

The goal is a better option that the average answer is not considering. Conventional wins when it solves the problem best.

The user's standing rules (CLAUDE.md, AGENTS.md, memory) and the current request win over this skill.

## Tools
`python <this folder>/scripts/aa.py <command> --json` (use `py` on Windows if needed). Run `doctor` once.
No Python or no filesystem: follow the same steps by hand and say that no script, memory or render check ran.
Say a tool ran only when its output is in front of you.

## Steps

1. **Frame.** Objective, audience, constraints, what is open. Start from what is given; ask one question only when a missing fact would change the answer. Long work (full design, game system): ask it before starting.
2. **Route.** Explicit request for the standard version, safety-critical or legal wording, or a place where convention is what users need: deliver the conventional answer well and say why in two sentences. Stop here.
3. **Memory** (optional). `memory inspect --project ID`, `genome inspect --project ID`. Skip when the user asks for incognito.
4. **Default.** Note the obvious solution and the two or three assumptions holding it up. Question only those worth questioning.
5. **Explore.** Read `modules/divergence.md`. Write hypotheses with different mechanisms, each tied causally to the brief. Work affirmatively from the brief, in closed world: its real components first.
6. **Verify, as a separate pass.** `novelty check --candidates-json FILE --project ID` (without a project it compares against every project's history: say so, or pass `--history-json` with an empty list). Treat hits as signals to judge. Keep rule files out of step 5.
7. **Gate.** Drop anything that fails fit, coherence, accessibility or function, however original.
8. **Recommend one**, with the fact from this case that makes it better. Offer a contrast only if it differs in mechanism.
9. **Record** only real feedback: `ledger add`. No feedback, no entry.

## Load only what the task needs
| Task | File | Check |
|---|---|---|
| Visual piece, identity, poster | `modules/art_direction.md` | `design program`, `check FILE.svg` |
| App, web, dashboard | `modules/ui_functional.md` | `design contract`, `design contrast` |
| Copy, naming, voice | `modules/language_brand.md` | `lint text`, `lint name` |
| Stuck in one domain | `modules/creative_collision.md` | `collision check` |
| Remembering preferences | `modules/creative_memory.md` | `memory`, `genome` |
| Comparing versions | `modules/evaluation.md` | `bench` |

## Delivery
Answer in the user's language and dialect. Keep the length and format asked for. Use real facts; mark invented ones when they could pass as true. A string of rare choices is its own habit: check `signature` when results start to look alike.
