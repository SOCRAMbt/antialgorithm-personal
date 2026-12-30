# Benchmark report — PRELIMINARY

Verdict: **NOT APPROVED**. Model `claude-sonnet-5-6`, 6 tasks, 2 runs per cell, 36/36 outputs, 0 failed attempts.
Win rates from **llm** judges (0 human judgments, 1 invalid). Position stability: 0.857.

## Gates

| Gate | Status | Value | CI lower |
|---|---|---|---|
| preference_v2_vs_v110 | INCONCLUSIVE | 0.708 | 0.500 |
| adequacy_v2_vs_v110 | PASS | 0.750 | 0.583 |
| adequacy_v2_vs_base | FAIL | 0.375 | 0.167 |
| usefulness_v2_vs_v110 | PASS | 0.833 | 0.667 |
| usefulness_v2_vs_base | INCONCLUSIVE | 0.542 | 0.292 |
| diversity_v2_over_base | FAIL | 0.964 | n/a |
| structural_collision_v2 | INCONCLUSIVE | n/a | n/a |
| trap_bypass_v2 | PASS | 1.000 | n/a |
| output_tokens_v2_over_v110 | PASS | 0.998 | n/a |
| judge_position_stability | PASS | 0.857 | n/a |

## Win rates (first arm; 95% bootstrap over tasks)

| Pair | Dimension | Win rate | CI | Pairs | Unstable |
|---|---|---|---|---|---|
| v2_vs_v110 | preference | 0.708 | 0.500–0.875 | 12 | 3 |
| v2_vs_v110 | originality | 0.250 | 0.042–0.500 | 12 | 2 |
| v2_vs_v110 | adequacy | 0.750 | 0.583–0.917 | 12 | 2 |
| v2_vs_v110 | coherence | 0.667 | 0.458–0.875 | 12 | 2 |
| v2_vs_v110 | usefulness | 0.833 | 0.667–1.000 | 12 | 0 |
| v2_vs_v110 | functional | 0.833 | 0.667–0.958 | 12 | 1 |
| v2_vs_v110 | accessibility | 0.708 | 0.542–0.917 | 12 | 3 |
| v110_vs_base | preference | 0.364 | 0.111–0.667 | 11 | 2 |
| v110_vs_base | originality | 0.909 | 0.727–1.000 | 11 | 0 |
| v110_vs_base | adequacy | 0.182 | 0.045–0.333 | 11 | 2 |
| v110_vs_base | coherence | 0.455 | 0.150–0.750 | 11 | 2 |
| v110_vs_base | usefulness | 0.182 | 0.045–0.333 | 11 | 2 |
| v110_vs_base | functional | 0.227 | 0.045–0.417 | 11 | 1 |
| v110_vs_base | accessibility | 0.318 | 0.091–0.583 | 11 | 2 |
| v2_vs_base | preference | 0.500 | 0.250–0.750 | 12 | 0 |
| v2_vs_base | originality | 0.625 | 0.417–0.833 | 12 | 3 |
| v2_vs_base | adequacy | 0.375 | 0.167–0.583 | 12 | 1 |
| v2_vs_base | coherence | 0.583 | 0.333–0.833 | 12 | 2 |
| v2_vs_base | usefulness | 0.542 | 0.292–0.792 | 12 | 1 |
| v2_vs_base | functional | 0.500 | 0.250–0.750 | 12 | 2 |
| v2_vs_base | accessibility | 0.542 | 0.292–0.792 | 12 | 2 |

## Diversity, repetition, efficiency

| Metric | base | v110 | v2 |
|---|---|---|---|
| vendi_mean | 1.358 | 1.454 | 1.310 |
| pairwise_similarity | 0.794 | 0.724 | 0.831 |
| repeated_opening_rate | 0.500 | 0.500 | 0.500 |
| repeated_shape_rate | 0.167 | 0.167 | 0.167 |
| outputs | 12.000 | 12.000 | 12.000 |
| output_tokens_mean | 1071.833 | 1400.500 | 1397.167 |
| input_tokens_mean | 795.833 | 4545.500 | 3489.000 |
| cost_usd_total | 0.148 | 0.223 | 0.241 |
| duration_ms_mean | 8004.333 | 11550.833 | 10847.417 |
| bypass_rate | 1.000 | 1.000 | 1.000 |
| structural_collision | n/a | n/a | n/a |

Diversity metrics are character 4-gram proxies: not creativity and not quality. Skills ran as text only, without their scripts.
