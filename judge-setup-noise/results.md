# Judge setup experiment: results (2026-12-09)

Same 32 saved ShopBot answers and 6 labeled probes for every judge; 3 repeats each.
Thresholds: Facts 0.8, answer relevancy 0.3. Source: `results.csv` (built by `compare_judges.py`).

## Table 1: does each judge repeat itself? (32 cases, 3 repeats)

| Judge                   | Facts: cases with a score change | Facts: cases with a verdict change | Relevancy: cases with a score change | Relevancy: cases with a verdict change | Time for 96 results |
| ----------------------- | -------------------------------- | ---------------------------------- | ------------------------------------ | -------------------------------------- | ------------------- |
| 12B full GPU (-ngl 999) | 0 of 32                          | 0 of 32                            | 0 of 32                              | 0 of 32                                | 768 s               |
| 12B shared (-ngl 24)    | 0 of 32                          | 0 of 32                            | 0 of 32                              | 0 of 32                                | 3133 s              |
| Haiku 5.5 (Agent SDK)   | 21 of 32                         | 1 of 32                            | 17 of 32                             | 0 of 32                                | 980 s               |

## Table 2: 12B full GPU (-ngl 999) vs 12B shared (-ngl 24) (only `-ngl` changed): cases with a different score

| Metric           | Case | Full GPU  | Shared    | Verdict changed? |
| ---------------- | ---- | --------- | --------- | ---------------- |
| Facts [GEval]    | 4    | 0.60 FAIL | 0.40 FAIL | no               |
| Facts [GEval]    | 17   | 0.40 FAIL | 0.70 FAIL | no               |
| Facts [GEval]    | 29   | 0.70 FAIL | 0.80 PASS | **yes**          |
| Facts [GEval]    | 30   | 0.40 FAIL | 0.60 FAIL | no               |
| Answer Relevancy | 16   | 0.75 PASS | 1.00 PASS | no               |
| Answer Relevancy | 21   | 0.60 PASS | 0.40 PASS | no               |

6 of 64 case-metric pairs changed score.

## Table 3: Haiku 5.5 (Agent SDK) vs 12B full GPU (-ngl 999): Facts cases with a different verdict

| Case | 12B full GPU | Haiku (3 repeats)     |
| ---- | ------------ | --------------------- |
| 5    | 1.00 PASS    | 0.50 FAIL             |
| 21   | 1.00 PASS    | 0.70–0.90 2 of 3 PASS |
| 24   | 1.00 PASS    | 0.20 FAIL             |
| 25   | 1.00 PASS    | 0.70 FAIL             |

No human labels on the 32 cases: this table shows disagreement, not which judge is right.

## Table 4: 6 labeled probes, answer relevancy (threshold 0.3)

| Probe                           | Human label | 12B full GPU (-ngl 999) | 12B shared (-ngl 24) | Haiku 5.5 (Agent SDK) |
| ------------------------------- | ----------- | ----------------------- | -------------------- | --------------------- |
| london                          | FAIL        | 0.00 FAIL               | 0.00 FAIL            | 0.00 FAIL             |
| trail                           | FAIL        | 0.33 PASS               | 0.33 PASS            | 0.00 FAIL             |
| exchange+register               | FAIL        | 0.60 PASS               | 0.33 PASS            | 0.25 FAIL             |
| worn                            | FAIL        | 1.00 PASS               | 0.50 PASS            | 0.33–0.50 PASS        |
| polite                          | PASS        | 1.00 PASS               | 0.50 PASS            | 0.40–0.67 PASS        |
| question                        | PASS        | 1.00 PASS               | 1.00 PASS            | 1.00 PASS             |
| Missed fails (of 4 FAIL labels) |             | 3                       | 3                    | 1                     |
| False alarms (of 2 PASS labels) |             | 0                       | 0                    | 0                     |

A verdict like '2 of 3 PASS' counts as a missed fail (FAIL label) or a false alarm (PASS label).
