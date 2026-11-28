# SpreadsheetBench Verified 400 Subset (N = 56): Error & Pattern Taxonomy

All 56 frozen tasks use functions within the 36-function Excel allow-list. Overall headline accuracy reaches **17/56 (30.4%)** for shipped **FormulaLM `v3 Q5_K_M`** (up from **12/56 (21.4%)** for `v2 Q5_K_M`, vs **6/56 (10.7%)** for Base `Qwen3-1.7B` 0-shot and 5-shot). The tables below decompose *every* prediction and *every* task without filtering.

## 1. Mutually Exclusive Outcome & Failure Breakdown (All 56 Tasks)

| Outcome / Failure Mode | Base 1.7B (0-shot) | Base 1.7B (5-shot) | FormulaLM v2 Q5_K_M | **FormulaLM v3 Q5_K_M** |
|---|---:|---:|---:|---:|
| Correct (execution match) | 6 (10.7%) | 6 (10.7%) | 12 (21.4%) | 17 (30.4%) |
| Valid execution, wrong range/logic | 15 (26.8%) | 16 (28.6%) | 22 (39.3%) | 18 (32.1%) |
| Circular reference to target cell | 15 (26.8%) | 13 (23.2%) | 13 (23.2%) | 8 (14.3%) |
| Syntax / parse error | 6 (10.7%) | 7 (12.5%) | 4 (7.1%) | 3 (5.4%) |
| Unsupported / out-of-allowlist function | 12 (21.4%) | 13 (23.2%) | 2 (3.6%) | 4 (7.1%) |
| Runtime Excel error (#N/A, #VALUE!) | 2 (3.6%) | 1 (1.8%) | 3 (5.4%) | 6 (10.7%) |
| Non-formula output | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| **Total** | **56** | **56** | **56** | **56** |

Key takeaways:
- **Execution accuracy rose 2.83x over base (`p = 0.0074`):** 6/56 -> 12/56 (`v2`) -> **17/56 (`v3`, 30.4%)** on local CPU.
- **Circular target-cell references cut 38% from `v2`:** 15 (base 0-shot) / 13 (`v2`) -> **8 (`v3`)**.
- **Unsupported/hallucinated functions dropped 3x–6x:** 12 (0-shot) / 13 (5-shot) -> 2 (`v2`) / **4 (`v3`)**.
- **Syntax errors fell** from 6 / 7 -> **3 (`v3`)** (`87.5%` syntax valid).

## 2. Structural Pattern Breakdown (Trained Grammar vs Complex Excel Idioms)

| Task Structural Pattern | N | Base 1.7B (0-shot) | Base 1.7B (5-shot) | FormulaLM v2 Q5_K_M | **FormulaLM v3 Q5_K_M** |
|---|---:|---:|---:|---:|---:|
| Standard single-formula patterns (trained grammar) | 37 | 6/37 (16.2%) | 5/37 (13.5%) | 11/37 (29.7%) | **14/37 (37.8%)** |
| Drag-down running anchored window ($D$2:D2) | 6 | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | **1/6 (16.7%)** |
| 2D matrix lookup (INDEX + dual MATCH) | 5 | 0/5 (0.0%) | 0/5 (0.0%) | 0/5 (0.0%) | **1/5 (20.0%)** |
| Dynamic wildcard criteria ("*"&cell&"*") | 4 | 0/4 (0.0%) | 1/4 (25.0%) | 1/4 (25.0%) | **1/4 (25.0%)** |
| Boolean array multiplication ((A=x)*(B=y)) | 2 | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) | **0/2 (0.0%)** |
| Deep nested IF chains (3+ nested IFs) | 2 | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) | **0/2 (0.0%)** |

### Scope Summary

- **Standard single-formula patterns (`N = 37`):** Base 0-shot `6/37` (`16.2%`), Base 5-shot `5/37` (`13.5%`), FormulaLM `v2` `11/37` (`29.7%`), **FormulaLM `v3` `14/37` (`37.8%`)**.
- **Complex multi-table / anchored idioms (`N = 19` — 2D matrix INDEX/MATCH/MATCH, drag-down running anchors, CSE boolean arrays, dynamic wildcards, 3+ nested IFs):** Base 0-shot `0/19` (`0.0%`), Base 5-shot `1/19` (`5.3%`), FormulaLM `v2` `1/19` (`5.3%`), **FormulaLM `v3` `3/19` (`15.8%`)**.
