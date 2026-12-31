# Latency report

Measured on Kaggle, one Tesla T4, on 31 December 2026. Times in seconds, recorded by the harness with its demo script.

| Candidate | Preparation (start) | Suggestion, mean / max | Checking an answer, mean / max | Report, mean / max |
| --- | --- | --- | --- | --- |
| candidate_01 | 43.7 | 0.00 / 0.00 | 3.43 / 3.53 | 0.00 / 0.00 |
| candidate_02 | 50.6 | 0.00 / 0.00 | 3.88 / 4.47 | 0.00 / 0.00 |
| candidate_03 | 47.1 | 0.00 / 0.00 | 2.88 / 3.34 | 0.00 / 0.00 |
| candidate_04 | 37.6 | 0.00 / 0.00 | 2.83 / 3.22 | 0.00 / 0.00 |
| candidate_05 | 48.3 | 0.00 / 0.00 | 3.16 / 3.29 | 0.00 / 0.00 |
| candidate_06 | 38.5 | 0.00 / 0.00 | 3.41 / 3.60 | 0.00 / 0.00 |

These times are from before the resume check got up to 12 extra short model calls, so preparation is now slightly longer. Checking an answer now also starts with one extra short call that reads what the candidate means. Neither change has been timed on the T4 yet.

Limits: 600 s for preparation, 20 s for every other call. All six runs finished with exit code 0.

Peak GPU memory: 3835 MiB of the T4's 16 GB. Model file: 2.5 GB.

Suggestions take almost no time because the questions are written during preparation, and the follow-up is written while an answer is checked.

To repeat this, set `MEASURE = True` in the notebook, or run `python measure.py path/to/starter-kit docs/latency.md`.
