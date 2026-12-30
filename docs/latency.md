# Latency report

**Not measured on a T4 yet.** Run `python measure.py path/to/starter-kit docs/latency.md` on a T4, or set `MEASURE = True` in the notebook.
It replaces this file with preparation time per candidate, time per suggestion, time per answer and peak GPU memory.

Measured so far on a 4-core CPU without a GPU, with the same model:

| Step | Time |
| --- | --- |
| Preparation (candidates 4, 5 and 6) | 181 to 306 s (limit 600 s) |
| Checking one answer | 14 to 60 s (limit 20 s, so a GPU is needed) |

Model file: 2.5 GB. Docker image: 4.1 GB.
