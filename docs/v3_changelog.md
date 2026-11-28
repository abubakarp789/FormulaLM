# FormulaLM v3 Changelog (Real-Workbook Generalization)

**Date:** 28 Nov 2026  
**Author:** Abu Bakar (`abubakarp789` / `abubakar56`)  
**Release Tag:** `v3-ship`

---

## 1. Diagnosis from `v2` Error Taxonomy

Our transparent failure-mode taxonomy on the 56 frozen tasks from NeurIPS 2024 `SpreadsheetBench Verified 400` ([`results/external_bench/error_taxonomy.md`](../results/external_bench/error_taxonomy.md)) showed why `v2 Q5_K_M` (`12/56 = 21.4%`, `p = 0.1460` vs base `10.7%`) hit a ceiling on messy real-world forum workbooks:

1. **Circular self-references (`13/56 = 23.2%`):** `v2` had never seen explicit target-cell coordinates (`Write the formula for cell F2`) or `Sample cells:` previews, so it frequently referenced the target column/cell inside the formula itself.
2. **Untrained real-workbook structural idioms (`18/19` failed):** `v2` was trained purely on clean row-1-header single tables (`rows 2..N`), leaving 0/6 on drag-down running anchored windows (`$D$2:D2`), 0/5 on 2D matrix lookups (`INDEX` + dual `MATCH`), and weak performance on side-by-side criteria tables and non-row-1 start rows.
3. **Context length cap (`512` tokens):** Multi-table real workbooks with `Sample cells:` previews run up to ~500 tokens, leaving little margin under `max_seq_length=512`.

---

## 2. Targeted Zero-Leakage `v3` Changes

### Data ([`src/data/v3_realwb_generator.py`](../src/data/v3_realwb_generator.py))
- Built **`train_v3.jsonl` (`10,000` rows)** = `6,500` stratified `train_v2` rows (retaining all 36 in-scope functions and clean schema mastery) + **`3,500` 100% synthetic, execution-verified real-workbook-style rows** across 6 structural families ([`data/processed/v3_dataset_stats.json`](../data/processed/v3_dataset_stats.json)):
  - `side_by_side_agg`: `989` (multi-table `SUMIF`/`SUMIFS`/`COUNTIF`/`COUNTIFS`/`AVERAGEIFS` with criteria cell references in adjacent tables)
  - `running_anchored`: `710` (drag-down anchored windows `$A$2:A2` for cumulative sums, running counts, running min/max)
  - `row_logic_and_text`: `660` (blank-guarded `IF`/`AND`/`OR`/`IFS` and row-level text formulas with non-circular target cells)
  - `matrix_2d_lookup`: `502` (2D grid `INDEX(..., MATCH(...), MATCH(...))` lookups with row/column headers)
  - `date_and_wildcard`: `473` (dynamic wildcard criteria `"*"&cell&"*"` and date-part extractions on varied start rows `2..4`)
  - `lookup_table_cell`: `166` (`VLOOKUP`/`XLOOKUP`/`INDEX+MATCH` against side lookup tables)
- Built **`val_v3.jsonl` (`700` rows)** = `500` frozen `val.jsonl` + `200` disjoint synthetic real-workbook validation rows.
- **Zero-leakage enforcement ([`tests/test_v3_dataset.py`](../tests/test_v3_dataset.py)):** automated tests confirm zero held-out test sheets (`sales_retail_store`, `hr_employee_roster`, `inventory_stock_movements`, `grades_course_scores`, `orders_ecommerce`), zero prompt overlap with `external_bench.csv` / `test_real_v2.csv` / `test_real_DRAFT.csv`, and 100% execution verification (including circular-reference rejection).

### Training ([`config/train_qlora_v3.yaml`](../config/train_qlora_v3.yaml), [`notebooks/06_train_export_v3.ipynb`](../notebooks/06_train_export_v3.ipynb))
- `Unsloth 2026.11.12` on free Google Colab Tesla T4 (`14.56 GB` VRAM), pinned `Qwen/Qwen3-1.7B@70d244cc` (non-thinking mode).
- `max_seq_length=1024`, 4-bit QLoRA (`r=16`, `lora_alpha=32`, all 7 linear layers), `train_on_responses_only=True`, 1 epoch (`625` steps), `lr=1.5e-4` cosine, `warmup_ratio=0.06`, `weight_decay=0.05`, `seed=42`.
- Runtime: **26.1 min** (`1,566.78 s`), peak **4.24 GB VRAM**, best `checkpoint-300` (**`eval_loss = 0.00155`** vs `v2`'s `0.003975`).
- Merged explicitly into fp16 `Qwen/Qwen3-1.7B@70d244cc` and quantized with `llama.cpp` `b12728` to `Q5_K_M` (`1,199.61 MB`).

---

## 3. Verified `v2 → v3` Improvements

| Metric | `v2 Q5_K_M` (Local CPU) | **`v3 Q5_K_M` (Local CPU)** | **`v3` (Merged FP16, T4)** | Exact McNemar (`v3 Q5_K_M` vs Base) |
|---|---:|---:|---:|---|
| `test_real_v2` (`N=50`) Exec. Acc | 86.0% (`43/50`) | **90.0% (`45/50`, `2/0` vs `v2`)** | **94.0% (`47/50`)** | vs 1.7B 0-shot: **`p = 2.98e-06`**<br>vs 4B 0-shot: **`p = 7.63e-05`** |
| `test_real_v2` `lookup` category (`N=5`) | 80.0% (`4/5`, missed `real_v2_050`) | **100.0% (`5/5`, fixed `real_v2_050`)** | **100.0% (`5/5`)** | — |
| `SpreadsheetBench` (`N=56`) Exec. Acc | 21.4% (`12/56`, `p = 0.146`) | **30.4% (`17/56`, `2.83×` base)** | **32.1% (`18/56`, `3.0×` base)** | vs 0-shot: **`p = 0.0074`**<br>vs 5-shot: **`p = 0.0034`** |
| `SpreadsheetBench` circular references | 13 (`23.2%`) | **8 (`14.3%`, `-38%`)** | **8 (`14.3%`)** | — |
| `SpreadsheetBench` standard patterns (`N=37`) | 29.7% (`11/37`) | **37.8% (`14/37`)** | — | — |
| `SpreadsheetBench` complex idioms (`N=19`) | 5.3% (`1/19`) | **15.8% (`3/19`, `3.0×` vs `v2`)** | — | — |
| Local CPU footprint (`i5-8365U`, Ollama `0.40.18`) | 1,476.5 MB / 11.3 tok/s | **1,702.5 MB / 10.7 tok/s** (`1,909 MB` @ 4K ctx) | — | — |

---

## 4. Remaining Failure Modes (Honest Assessment)

- **`test_real_v2` (`5` local CPU errors):** `AVERAGEIF` vs `AVERAGEIFS` on multi-condition averages (`real_v2_025`, `035`), abbreviated category string (`"<>C"` vs `"<>Sec C"` on `real_v2_034`), missing space in `CONCAT` (`real_v2_018`), and quoted `"0"` in `IF` (`real_v2_016`).
- **`SpreadsheetBench` (`39/56` remaining errors):** `18` valid-execution wrong-range/logic, `8` circular target-cell references, `6` runtime Excel errors, `4` unsupported functions, `3` syntax errors; CSE boolean array multiplication (`0/2`) and deeply nested 3+ IFs (`0/2`) remain unsolved at 1.7B scale.
