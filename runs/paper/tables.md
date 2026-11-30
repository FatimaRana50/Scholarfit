## Challenge set (78 pairs)

**Table 1.** Eligibility results, mean ± std over runs

| System | Model | Runs | Accuracy | Macro-F1 | FER | FNER | Over-abstention | Coverage | Risk |
|---|---|---|---|---|---|---|---|---|---|
| B1 end-to-end LLM | Flash-Lite | 3 | 0.705 ± 0.031 | 0.707 ± 0.030 | 0.051 ± 0.036 | 0.000 ± 0.000 | 0.167 ± 0.033 | 0.61 | 0.35 |
| B1 end-to-end LLM | gpt-oss-20b | 3 | 0.590 ± 0.018 | 0.582 ± 0.022 | 0.000 ± 0.000 | 0.147 ± 0.019 | 0.316 ± 0.021 | 0.54 | 0.47 |
| S1 LLM per criterion | Flash-Lite | 3 | 0.598 ± 0.022 | 0.582 ± 0.021 | 0.000 ± 0.000 | 0.293 ± 0.019 | 0.211 ± 0.043 | 0.59 | 0.51 |
| S1 LLM per criterion | gpt-oss-20b | 3 | 0.611 ± 0.006 | 0.570 ± 0.007 | 0.000 ± 0.000 | 0.320 ± 0.000 | 0.298 ± 0.012 | 0.48 | 0.50 |
| S2 neuro-symbolic | Flash-Lite | 3 | 0.590 ± 0.000 | 0.583 ± 0.000 | 0.077 ± 0.000 | 0.160 ± 0.000 | 0.237 ± 0.000 | 0.60 | 0.49 |
| S2 neuro-symbolic | gpt-oss-20b | 3 | 0.487 ± 0.010 | 0.404 ± 0.007 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.763 ± 0.000 | 0.26 | 0.55 |
| S2 on gold criteria | Flash-Lite | 3 | 0.722 ± 0.006 | 0.715 ± 0.005 | 0.000 ± 0.000 | 0.120 ± 0.000 | 0.105 ± 0.000 | 0.62 | 0.36 |
| S2 on gold criteria | gpt-oss-20b | 3 | 0.718 ± 0.000 | 0.707 ± 0.000 | 0.000 ± 0.000 | 0.120 ± 0.000 | 0.132 ± 0.000 | 0.60 | 0.36 |

**Table 2.** Paired comparisons (A − B). Accuracy and FER differences with 95% paired bootstrap CI over pairs (correctness averaged over runs); McNemar p per run (largest shown); Holm over all comparisons in this set using the largest per-run p

| Model | A vs B | Δ accuracy [95% CI] | Δ FER [95% CI] | McNemar p (runs) | Holm p |
|---|---|---|---|---|---|
| Flash-Lite | S2 vs B1 (n=78) | -0.115 [-0.252, +0.021] | +0.026 [-0.154, +0.231] | 0.377, 0.163, 0.0652 | 1 |
| Flash-Lite | S1 vs B1 (n=78) | -0.107 [-0.239, +0.026] | -0.051 [-0.154, +0.000] | 0.392, 0.377, 0.047 | 1 |
| Flash-Lite | S2 vs S1 (n=78) | -0.009 [-0.111, +0.094] | +0.077 [+0.000, +0.231] | 1, 0.648, 1 | 1 |
| Flash-Lite | S2-oracle vs B1 (n=78) | +0.017 [-0.077, +0.111] | -0.051 [-0.154, +0.000] | 0.302, 1, 0.824 | 1 |
| Flash-Lite | S2-oracle vs S2 (n=78) | +0.132 [+0.013, +0.252] | -0.077 [-0.231, +0.000] | 0.0433, 0.0639, 0.0639 | 0.575 |
| gpt-oss-20b | S2 vs B1 (n=78) | -0.103 [-0.235, +0.034] | +0.000 [+0.000, +0.000] | 0.243, 0.281, 0.188 | 1 |
| gpt-oss-20b | S1 vs B1 (n=78) | +0.021 [-0.090, +0.137] | +0.000 [+0.000, +0.000] | 0.664, 0.856, 1 | 1 |
| gpt-oss-20b | S2 vs S1 (n=78) | -0.124 [-0.248, -0.004] | +0.000 [+0.000, +0.000] | 0.0433, 0.122, 0.122 | 0.977 |
| gpt-oss-20b | S2-oracle vs B1 (n=78) | +0.128 [-0.009, +0.261] | +0.000 [+0.000, +0.000] | 0.0895, 0.0801, 0.243 | 1 |
| gpt-oss-20b | S2-oracle vs S2 (n=78) | +0.231 [+0.103, +0.359] | +0.000 [+0.000, +0.000] | 0.000546, 0.00143, 0.00333 | 0.0333 |

## Original test split (109 pairs)

**Table 1.** Eligibility results, mean ± std over runs

| System | Model | Runs | Accuracy | Macro-F1 | FER | FNER | Over-abstention | Coverage | Risk |
|---|---|---|---|---|---|---|---|---|---|
| B1 end-to-end LLM | Flash-Lite | 3 | 0.676 ± 0.017 | 0.643 ± 0.026 | 0.046 ± 0.013 | 0.000 ± 0.000 | 0.163 ± 0.029 | 0.61 | 0.41 |
| B1 end-to-end LLM | gpt-oss-20b | 3 | 0.581 ± 0.024 | 0.511 ± 0.036 | 0.019 ± 0.013 | 0.462 ± 0.063 | 0.184 ± 0.017 | 0.64 | 0.52 |
| S1 LLM per criterion | Flash-Lite | 3 | 0.532 ± 0.013 | 0.565 ± 0.012 | 0.000 ± 0.000 | 0.077 ± 0.000 | 0.082 ± 0.000 | 0.83 | 0.52 |
| S1 LLM per criterion | gpt-oss-20b | 3 | 0.486 ± 0.007 | 0.371 ± 0.007 | 0.000 ± 0.000 | 0.692 ± 0.000 | 0.061 ± 0.000 | 0.83 | 0.59 |
| S2 neuro-symbolic | Flash-Lite | 3 | 0.606 ± 0.000 | 0.566 ± 0.000 | 0.000 ± 0.000 | 0.077 ± 0.000 | 0.388 ± 0.000 | 0.49 | 0.45 |
| S2 neuro-symbolic | gpt-oss-20b | 3 | 0.566 ± 0.004 | 0.432 ± 0.002 | 0.000 ± 0.000 | 0.385 ± 0.000 | 0.469 ± 0.000 | 0.42 | 0.54 |
| S2 on gold criteria (28 pairs) | Flash-Lite | 3 | 0.524 ± 0.017 | 0.467 ± 0.012 | 0.000 ± 0.000 | 0.667 ± 0.000 | 0.083 ± 0.000 | 0.69 | 0.64 |
| S2 on gold criteria (28 pairs) | gpt-oss-20b | 3 | 0.536 ± 0.000 | 0.475 ± 0.000 | 0.000 ± 0.000 | 0.667 ± 0.000 | 0.083 ± 0.000 | 0.68 | 0.63 |

**Table 2.** Paired comparisons (A − B). Accuracy and FER differences with 95% paired bootstrap CI over pairs (correctness averaged over runs); McNemar p per run (largest shown); Holm over all comparisons in this set using the largest per-run p

| Model | A vs B | Δ accuracy [95% CI] | Δ FER [95% CI] | McNemar p (runs) | Holm p |
|---|---|---|---|---|---|
| Flash-Lite | S2 vs B1 (n=109) | -0.070 [-0.187, +0.046] | -0.046 [-0.093, -0.009] | 0.56, 0.243, 0.262 | 1 |
| Flash-Lite | S1 vs B1 (n=109) | -0.144 [-0.245, -0.043] | -0.046 [-0.093, -0.009] | 0.0807, 0.00338, 0.0166 | 0.807 |
| Flash-Lite | S2 vs S1 (n=109) | +0.073 [-0.043, +0.190] | +0.000 [+0.000, +0.000] | 0.349, 0.174, 0.36 | 1 |
| Flash-Lite | S2-oracle vs B1 (n=28) | -0.119 [-0.286, +0.048] | +0.000 [+0.000, +0.000] | 0.219, 0.727, 0.289 | 1 |
| Flash-Lite | S2-oracle vs S2 (n=28) | -0.119 [-0.298, +0.048] | +0.000 [+0.000, +0.000] | 0.219, 0.453, 0.453 | 1 |
| gpt-oss-20b | S2 vs B1 (n=109) | -0.015 [-0.138, +0.107] | -0.019 [-0.056, +0.000] | 1, 0.59, 1 | 1 |
| gpt-oss-20b | S1 vs B1 (n=109) | -0.095 [-0.174, -0.012] | -0.019 [-0.056, +0.000] | 0.11, 0.0294, 0.185 | 1 |
| gpt-oss-20b | S2 vs S1 (n=109) | +0.080 [-0.052, +0.208] | +0.000 [+0.000, +0.000] | 0.289, 0.35, 0.289 | 1 |
| gpt-oss-20b | S2-oracle vs B1 (n=28) | -0.071 [-0.250, +0.107] | +0.000 [+0.000, +0.000] | 1, 0.508, 0.508 | 1 |
| gpt-oss-20b | S2-oracle vs S2 (n=28) | +0.012 [-0.131, +0.155] | +0.000 [+0.000, +0.000] | 1, 1, 1 | 1 |

