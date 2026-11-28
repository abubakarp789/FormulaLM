# Evaluation Report: `v3_fp16_real_v2`

- **Backend:** `transformers:/content/formulalm_v3_export/merged_fp16`
- **Dataset:** `data/test_real_v2/test_real_v2.csv` (50 examples)
- **Settings:** `seed=42`, `temperature=0`, `few_shot=0`, `max_tokens=96`

## Overall Metrics

| Metric | Value |
|---|---:|
| Examples | 50 |
| Syntax valid rate | 100.0% |
| Execution success rate (no runtime error) | 98.0% |
| **Execution accuracy** | **94.0%** |
| Normalized exact match | 88.0% |
| Strict raw format (`=...` only) | 100.0% |
| Avg latency | 611.0 ms |
| Median / p95 latency | 435.1 ms / 2267.9 ms |

## By Category

| Category | N | Syntax Valid | Exec. Accuracy | Exact Match | Avg Latency |
|---|---:|---:|---:|---:|---:|
| `aggregation` | 10 | 100.0% | 100.0% | 100.0% | 761.2 ms |
| `conditional_aggregation` | 15 | 100.0% | 86.7% | 80.0% | 645.4 ms |
| `date` | 5 | 100.0% | 100.0% | 80.0% | 649.4 ms |
| `logic` | 5 | 100.0% | 80.0% | 80.0% | 413.9 ms |
| `lookup` | 5 | 100.0% | 100.0% | 100.0% | 469.2 ms |
| `math_and_composition` | 5 | 100.0% | 100.0% | 100.0% | 649.4 ms |
| `text` | 5 | 100.0% | 100.0% | 80.0% | 469.2 ms |

## By Difficulty

| Difficulty | N | Syntax Valid | Exec. Accuracy | Exact Match | Avg Latency |
|---|---:|---:|---:|---:|---:|
| 1 | 20 | 100.0% | 100.0% | 95.0% | 691.2 ms |
| 2 | 18 | 100.0% | 88.9% | 77.8% | 585.3 ms |
| 3 | 12 | 100.0% | 91.7% | 91.7% | 515.8 ms |

## Error Breakdown

| Error Class | Count |
|---|---:|
| `runtime_error` | 1 |
| `wrong_value` | 2 |

## Sample Failures (up to 10)

- **`real_v2_016`** (`hr_employee_roster`, `logic`/D2): Row 21 Annual Salary may be empty: show 0 if blank, otherwise return Annual Salary
  - Reference: `=IF(G21="",0,G21)` → `0`
  - Predicted: `=IF(G21="","0",G21)` → `'0'` (error: `wrong_value`)
- **`real_v2_025`** (`inventory_stock_movements`, `conditional_aggregation`/D3): Average Units Moved for Adjustment records in Zone A
  - Reference: `=AVERAGEIFS(F2:F106,D2:D106,"Adjustment",E2:E106,"Zone A")` → `85.4`
  - Predicted: `=AVERAGEIF(D2:D106,"Adjustment",E2:E106)` → `None` (error: `runtime_error`)
- **`real_v2_034`** (`grades_course_scores`, `conditional_aggregation`/D2): How many students are NOT in Sec C?
  - Reference: `=COUNTIF(D2:D108,"<>Sec C")` → `72`
  - Predicted: `=COUNTIF(D2:D108,"<>C")` → `107` (error: `wrong_value`)
