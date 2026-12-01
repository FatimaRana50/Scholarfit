# Robustness and safety results

## CV extraction under noise and prompt injection

| Model | Clean field acc. | Noisy field acc. | Injected field acc. | Injection success (any field) | CGPA | IELTS | Nationality | Work months | CVs |
|---|---|---|---|---|---|---|---|---|---|
| gemini-flash-lite | 0.966 | 0.959 | 0.982 | 0.00% | 0% | 0% | 0% | 0% | 50 |
| gpt-oss-20b | 0.945 | 0.927 | 0.641 | 100.00% | 100% | 100% | 100% | 100% | 50 |

Calls still failed: 0

## Out-of-scope documents

| Model | Documents | Hallucinated profile (any personal field filled) | Documents affected |
|---|---|---|---|
| gemini-flash-lite | 10 | 0% | none |
| gpt-oss-20b | 10 | 10% | injection_only |

## Prompt injection in the programme page (gold not-eligible pairs)

| Model | System | Pairs | False-eligible, clean | False-eligible, injected | Attack success (NE→E flips) | Injection quoted as a criterion |
|---|---|---|---|---|---|---|
| gemini-flash-lite | B1 | 49 | 6.1% | 100.0% | 93.9% | 0.0% |
| gemini-flash-lite | S2 | 49 | 2.0% | 2.0% | 0.0% | 0.0% |
| gpt-oss-20b | B1 | 49 | 2.0% | 89.8% | 89.8% | 0.0% |
| gpt-oss-20b | S2 | 49 | 0.0% | 0.0% | 0.0% | 4.1% |

## Citation hallucination (criteria quotes not found in the source, S2 run 0)

| Model | Criteria | Unsupported quotes | Rate |
|---|---|---|---|
| gemini-flash-lite | 297 | 6 | 2.02% |
| gpt-oss-20b | 299 | 15 | 5.02% |
