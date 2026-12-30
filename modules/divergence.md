# Divergence

Load when a creative choice is open. The Python code builds prompts and checks replies; you do the thinking.
Without Python, follow the same steps by hand and say that nothing was verified by script.

1. **Frame.** `aa frame --objective "..."` (or `--context-json FILE`). The objective is enough to start. Ask one question only when a missing fact would change the answer.
2. **Assumptions.** Run the returned `assumption_prompt`, then `--response-json`. Challenge items marked `question`, check items marked `verify`, respect items marked `keep`.
3. **Mode.** `aa diverge` picks `bypass_conventional`, `fast` or `deep` and says why. When convention is the best answer, deliver it well and explain in two sentences.
4. **Hypotheses.** Answer the `prompt`, then validate with `--response-json`. Each hypothesis carries its own mechanism and a causal link to the brief. Replace rejected ones.
5. **Seeds** (when ideas cluster). `aa seed --context-json FILE --rng-seed N`; answer the three fertility questions; pass them with `--fertility-json` and the same `--rng-seed`. Develop `next_run`, adding `--exclude` with the returned ids.
6. **Counterfactual.** `aa counterfactual --objective "..." --decision A --alternative B` before committing to A.

Keep these apart: exploration (more options), randomness (tie-breaking), originality (distance from the default), relevance (link to the brief), usefulness (solves it for the person). Choose by usefulness.
`verbalized_p_uncalibrated` is a sampling aid, so report it under that name or leave it out.
