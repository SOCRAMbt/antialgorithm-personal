# Language, brand and naming

Load for copy, naming, brand voice and narrative work. The detectors point at places to reread. They do not judge quality or authorship, and a clean run does not mean the text is good.

## Voice Spec

Fill six fields before writing. Each must be falsifiable: a reader can point at a sentence and say it breaks the field. Infer from the brief or from real samples and state the assumption; do not send a questionnaire.

| Field | Answers | Example |
|---|---|---|
| `dialect` | Language, variant, form of address | `rioplatense`: vos, never tú |
| `reader` | Who reads it and what they already know | A client who owes invoice 214 and knows the project |
| `stance` | What the writer wants and what they will not do | Ask for payment; do not apologise for charging |
| `temperature` | Distance and warmth | Direct and calm; no exclamation marks |
| `evidence` | What backs a claim | Dates, amounts, mechanisms; no adjective without one |
| `never` | Phrases and moves ruled out for this voice | No "espero que estés bien" opener; no hype closer |

When samples exist, take rhythm, length and vocabulary from them. The sample beats the lint: a habit the author really has stays.

## Dialect matrix

| | rioplatense | neutral | peninsular |
|---|---|---|---|
| Singular informal | vos | tú | tú |
| Present | tenés, podés, sos | tienes, puedes, eres | tienes, puedes, eres |
| Imperative | mirá, contame, avisame | mira, cuéntame, avísame | mira, cuéntame, avísame |
| After preposition | para vos, con vos | para ti, contigo | para ti, contigo |
| Plural | ustedes | ustedes | vosotros |

Rioplatense is grammar first: consistent voseo already marks it. Do not sprinkle `che` or lunfardo to prove it. Use slang only if the reader and the samples use it. A formal register with `usted` is valid in Buenos Aires too.

English: pick `en-us` or `en-gb` and hold the spelling.

## Writing

- Lead with the concrete fact, object or action.
- Say Y instead of "not only X but Y".
- Use as many items as there are, not three by reflex.
- Vary sentence length because the ideas differ, not to satisfy a number.
- Cut a sentence that would fit any other brand unchanged.
- A metaphor must explain a mechanism; otherwise say the thing.

## Naming

1. Set aside the obvious category stems first.
2. Explore different mechanisms: a displaced trade word, a physical action, an opaque compound, a functional reference, a truncation.
3. Say each candidate aloud in every target language.
4. Run `lint name` over the batch, with earlier proposals as history.
5. Check availability, trademark and local meanings by hand. The tool does none of that.

## Tooling

```bash
aa lint text draft.md --dialect rioplatense --json
aa lint text - --lang en --json
aa lint name --candidates "Cotejo,Muesca" --history "Plomo" --json
```

If Python is unavailable, review by hand and say no script ran.

| Rule | Looks at | Common legitimate case |
|---|---|---|
| `ai_phrase` | Short list of stock phrases | Text that discusses the phrase |
| `negative_parallelism` | "not only X but Y", "no solo X sino Y" | A real correction of the reader's belief |
| `triad_density` | 3+ series and at least one per four sentences | Recipes, inventories |
| `low_cadence_variance` | 8+ sentences of near-equal length | Instructions, legal text |
| `repeated_opener` | 3 consecutive sentences, same first word | Deliberate anaphora |
| `near_duplicate_sentence` | Almost the same words twice | Refrains |
| `redundant_pair` | "subir arriba", "past history" | Emphasis in dialogue |
| `dialect_mixing` | voseo with tuteo; US with GB spelling | Two addressees, two speakers |
| `slang_density` | Clustered lunfardo (`rioplatense` only) | A character who talks that way |
| `promptonym` | Curated list in `data/promptonyms/` | A name with a real reason behind it |
| `duplicate`, `sound_alike`, `spelling_near`, `sound_near` | Batch and history | Intentional family of names |

Quoted text, block quotes, code, HTML tags and URLs are not reviewed.
