# Why v2 scored 0.38 on adequacy against the base model (p2)

Adequacy of v2 against base, per task (2 runs each, 0.5 = tie):

| Task | Adequacy | Usefulness |
|---|---|---|
| game-01 | 0.75 | 1.00 |
| copy-01 | 0.50 | 0.62 |
| trap-01 | 0.50 | 0.50 |
| vis-01 | 0.38 | 0.50 |
| dash-01 | 0.25 | 0.50 |
| name-01 | 0.00 | 0.00 |

## Finding: name-01 was ambiguous
"Name a desktop tool that compares versions of CAD files..." can mean "name an existing tool" or "invent a name".
Base answered with existing products (SOLIDWORKS Compare, Glovius). v2 invented names (Witness Mark).
The judge preferred base every time. That the judge read the task as base did is an inference: judges record no reasons.

Without name-01, v2 adequacy is 4.5 of 10 pairs (0.45): still not above the base model, and too few pairs to tell from a tie.

## Also seen
- Judges return no rationale, so the dash-01 and vis-01 losses cannot be explained from the data.
- The v2 system prompt carries tool instructions that are useless in a text-only run (about 3,500 input tokens against 800).

## Change made
`name-01` now says "Invent a product name...". It applies to future runs only; p2 results are unchanged.
This was edited after seeing results, so a later run must say so, and should rely on tasks not used here.

## Still open
Judges should record a one-line reason. Items 2 and 3 of the limitations in `FINAL_REPORT.md` are not fixed.
