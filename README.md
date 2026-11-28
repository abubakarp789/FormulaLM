# FormulaLM

**One-line pitch:** A QLoRA-tuned, `Q5_K_M`-quantized `Qwen3-1.7B` model that turns a spreadsheet schema and plain-English request into an executable Excel formula (`=...`), verified by running every formula against the sheet — locally on a CPU-only laptop.

- **Fresh held-out set (`test_real_v2`, `N = 50`, 95% Wilson CIs & exact McNemar tests):** Shipped **`v3 Q5_K_M` GGUF (`1.20 GB`, `1.7B`)** scores **45/50 (90.0%, `[78.6%, 95.7%]`)** on local CPU Ollama (up from `v2` local **43/50 = 86.0%, `[73.8%, 93.0%]`**, and **47/50 = 94.0%** in `v3` FP16) — significantly beating base `Qwen3-1.7B` zero-shot **23/50 (46.0%, `[33.0%, 59.6%]`, `p = 2.98e-06`)**, base `Qwen3-1.7B` five-shot **29/50 (58.0%, `[44.2%, 70.6%]`, `p = 0.0001`)**, **and the 2.4× larger stock `Qwen3-4B-Instruct-2507` (`Q4_K_M`, `2.50 GB`, `3.04 GB` RAM)** at **28/50 (56.0%, `[42.3%, 68.8%]`, `+34.0 pp`, `p = 7.63e-05`)** at **nearly half the RAM and 2.0× faster generation** ([`results/stats_summary.md`](results/stats_summary.md)).
- **Why FormulaLM stands out:**
  1. **True modest-hardware proof:** benchmarked on a real 2019 **Intel Core i5-8365U, 8 GB RAM, CPU-only (0 GPU)** Windows 11 laptop — **`Q5_K_M` (`1,199.6 MB`)** runs in **1,476.5 MB–1,702.5 MB (~1.5–1.7 GB) RAM** at **10.7–11.3 tok/s** (`Ollama 0.40.18`; `v2` loaded in **2.64 s**, `1,476.5 MB` peak, `11.3 tok/s`; `v3` loaded `1,702.5 MB`, `10.7 tok/s`).
  2. **Statistically significant on BOTH benchmarks (`p < 0.01`):** on independent NeurIPS 2024 [`SpreadsheetBench Verified 400`](https://huggingface.co/datasets/KAKA22/SpreadsheetBench) (`N=56`, real MrExcel forum workbooks), **`v3 Q5_K_M` reaches 17/56 (30.4%, `2.83×` base `1.7B` `10.7%`, exact McNemar `13/2`, `p = 0.0074` vs 0-shot, `p = 0.0034` vs 5-shot)** on local CPU (`18/56 = 32.1%` in FP16), cutting circular self-references by **38%** (`13` → `8`) vs `v2` (`12/56 = 21.4%`).
  3. **Statistically verified quantization engineering:** `Q4_K_M` drops significantly vs `Q5_K_M` (`val` `N=500`: `97.4%` vs `99.6%`, `11/0` wins, `p = 0.0010`; `test_synthetic` `N=500`: `95.4%` vs `98.4%`, `18/3` wins, `p = 0.0015`); shipping `Q5_K_M` recovers full accuracy for only `+143.5 MB`.
  4. **End-to-end local tool + dual hosting:** Gradio web UI with **safe `.xlsx` formula injection & download**, one-command **`formulalm` CLI**, and all artifacts (`v3` + `v2` + `v1`) hosted on **both Hugging Face & ModelScope** (`abubakar56`, 8 repos verified).
- **Links:** [GitHub Repo](https://github.com/abubakarp789/FormulaLM) · [Hugging Face GGUF](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-gguf) ([v3 LoRA](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora-v3) · [v2 LoRA](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora-v2) · [v1 LoRA](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora)) · [ModelScope GGUF](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-gguf) ([v3 LoRA](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-lora-v3) · [v2 LoRA](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-lora-v2) · [v1 LoRA](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-lora)) · [Demo Video (X)](https://x.com/abubakarp56/status/2126392963379179557)
- **Author:** Abu Bakar ([`abubakarp789`](https://github.com/abubakarp789); Hugging Face & ModelScope: `abubakar56`)
- **Model weights:** Large files (GGUF weights and LoRA adapters) are hosted on Hugging Face and ModelScope and are not stored in this repository.

| Hackathon Deliverable | Status | Location |
|---|---|---|
| Fine-tuned + quantized model published | Done | HF & ModelScope `abubakar56/formulalm-qwen3-1.7b-{gguf,lora-v3,lora-v2,lora}` (`Apache-2.0`) |
| Public GitHub repository + reproducible README | Done | [`abubakarp789/FormulaLM`](https://github.com/abubakarp789/FormulaLM) (`MIT`), all numbers from [`results/`](results/) |
| 2–3 minute local demo video | Done | [Watch local demo on X](https://x.com/abubakarp56/status/2126392963379179557) (recorded on local `i5-8365U` Gradio + Ollama) |

---

## Problem & Why Running Locally Matters

Spreadsheet users usually know the question they want answered (*"Total Shipping Fee for Marketplace orders that are Shipped"*) rather than exact `SUMIFS`, `INDEX`+`MATCH`, or `XLOOKUP` argument order. Cloud LLMs can write formulas, but real workbooks hold payroll, invoices, student grades, and inventory ledgers that often cannot be sent to external APIs, and offline/low-budget workflows cannot depend on paid endpoints. A **1.20 GB** local model running in **~1.5–1.7 GB RAM** answers formula queries offline in a few seconds while keeping spreadsheet data on the machine.

---

## Quick-Start (5 Steps)

Exact workflow verified from a clean temporary folder by [`scripts/verify_published_download.py`](scripts/verify_published_download.py):

1. **Install [Ollama](https://ollama.com)** (`0.40+`).
2. **Download `formulalm-qwen3-1.7b-v3-q5_k_m.gguf` (1.20 GB) and `Modelfile`** into an empty folder:
   ```bash
   # Option A — Hugging Face:
   curl -LO https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-gguf/resolve/main/formulalm-qwen3-1.7b-v3-q5_k_m.gguf
   curl -LO https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-gguf/resolve/main/Modelfile
   # Option B — ModelScope:
   curl -LO https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-gguf/resolve/master/formulalm-qwen3-1.7b-v3-q5_k_m.gguf
   curl -LO https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-gguf/resolve/master/Modelfile
   ```
3. **Create the local Ollama model:**
   ```bash
   ollama create formulalm -f Modelfile
   ```
4. **Run an example (`--think=false` keeps Qwen3 in non-thinking formula-only mode):**
   ```bash
   ollama run --think=false formulalm $'Sheet: sales_retail_store (rows 2..115)\nColumns:\nA: Receipt Code (text)\nB: Sale Date (date)\nC: Store Branch (category)\nD: Item Name (text)\nE: Quantity (integer)\nF: Net Amount (decimal)\n\nRequest: Total Net Amount for the Mirehaven branch'
   # Expected output: =SUMIF(C2:C115,"Mirehaven",F2:F115)
   ```
5. **Optional — one-command CLI (`formulalm`) or local Gradio web app:**
   ```powershell
   git clone https://github.com/abubakarp789/FormulaLM.git
   cd FormulaLM
   uv sync

   # One-command CLI: generate + execution-verify + inject formula into a real .xlsx workbook
   uv run formulalm "Total Net Amount for Brinport sales" `
     --file data/sheets/sales_retail_store.xlsx --cell K2 --out sales_out.xlsx
   # Output: =SUMIF(C2:C115,"Brinport",F2:F115)  (# verified value=11575.72, wrote K2 -> sales_out.xlsx)

   # Or launch the 2-tab local Gradio web app (with .xlsx upload & download):
   .\scripts\run_demo.ps1   # uses existing 'formulalm' Ollama tag, or auto-downloads v3 Q5_K_M into models\gguf_v3\
   ```
   *(Note: bare `ollama run hf.co/...` without our `Modelfile` lacks the baked FormulaLM system prompt and falls back to prose; use `ollama create formulalm -f Modelfile` for bare `ollama run` and exact benchmark parity, or pass `--model` to `uv run formulalm`, which sends the system prompt and `think=False` automatically.)*

---

## Headline Results (All Numbers from `results/`)

Every formula is executed in Python `formulas` 1.3.4 on the `.xlsx` sheet and compared against an independent pandas ground truth (`tol=1e-6`). Brackets show **95% Wilson CIs** ([`results/stats_summary.md`](results/stats_summary.md), [`results/final_headline.md`](results/final_headline.md), [`results/quant_comparison.md`](results/quant_comparison.md), [`results/local_benchmark/local_benchmark.md`](results/local_benchmark/local_benchmark.md), [`results/external_bench/comparison.md`](results/external_bench/comparison.md)).

![Before vs after execution-verified accuracy](docs/charts/headline_accuracy.png)
![Quantization accuracy and local CPU footprint](docs/charts/quant_pareto.png)

### 1. Base vs Fine-Tuned (`v1 → v2 → v3`) & Quantization Ladder

| System | Size (MB) | `test_real_v2` Exec Acc (`N=50`) | `test_real_v2` Exact | `test_real` Exec Acc (`N=80`)\* | `test_synthetic` Exec Acc (`N=500`)\* | `val` Exec Acc (`N=500`) |
|---|---:|---|---:|---|---|---|
| Base `Qwen3-1.7B` (0-shot, fp16) | — | **46.0%** `[33.0%, 59.6%]` | 40.0% | **50.0%** `[39.3%, 60.7%]` | **44.6%** `[40.3%, 49.0%]` | _n/a_ |
| Base `Qwen3-1.7B` (5-shot, fp16) | — | **58.0%** `[44.2%, 70.6%]` | 46.0% | **51.2%** `[40.5%, 61.9%]` | **60.2%** `[55.9%, 64.4%]` | _n/a_ |
| Fine-tuned `v1` (`v1-frozen`, fp16) | 66.6 (LoRA) | **88.0%** `[76.2%, 94.4%]` | 82.0% | **91.2%** `[83.0%, 95.7%]` | **97.6%** `[95.9%, 98.6%]` | **99.6%** `[98.6%, 99.9%]` |
| Fine-tuned `v2` (`v2-ship`, fp16) | 66.6 (LoRA) | **88.0%** `[76.2%, 94.4%]` | 86.0% | **93.8%** `[86.2%, 97.3%]`\* | **98.8%** `[97.4%, 99.5%]`\* | **99.6%** `[98.6%, 99.9%]` |
| `v2` Merged `F16` / `Q8_0` / `Q4_K_M` | 3,287.7 / 1,749.5 / 1,056.1 | **88.0% / 86.0% / 90.0%** | 86.0% / 82.0% / 86.0% | **93.8% / 93.8% / 88.8%**\* | **98.8% / 98.6% / 95.4%**\* | **99.8% / 99.8% / 97.4%** |
| `v2` `Q5_K_M` GGUF (Colab `llama-server`) | 1,199.6 | **90.0%** `[78.6%, 95.7%]` | 88.0% | **93.8%** `[86.2%, 97.3%]`\* | **98.4%** `[96.9%, 99.2%]`\* | **99.6%** `[98.6%, 99.9%]` |
| **Fine-tuned `v3` (`v3-ship`, Merged FP16)** | **66.6 (LoRA)** | **94.0%** `[83.8%, 97.9%]` | **88.0%** | — | — | *val_v3 loss `0.00155`* |
| **`v3` `Q5_K_M` GGUF (Shipped, Local CPU)** | **1,199.6** | **90.0%** `[78.6%, 95.7%]` | **84.0%** | — | — | *100.0% syntax* |

### 2. Local CPU Benchmark & Larger-Model Comparison (Windows 11, Intel Core i5-8365U, 8 GB RAM, No GPU, Ollama `0.40.18`)

| Model / Quantization | File Size | Peak / Loaded RAM | Speed | Local `test_real_v2` (`N=50`) | Local `test_real` (`N=80`)\* | Combined 130-ex Exec Acc |
|---|---:|---:|---:|---|---|---|
| Base `Qwen3-4B-Instruct-2507` (`Q4_K_M`, 0-shot) | 2,497.0 MB | 3,038.5 MB | 5.5 tok/s | **56.0%** (28/50, exact 22.0%, syn 66.0%) | — | — |
| FormulaLM `v2 Q4_K_M` GGUF (`1.7B`) | 1,056.1 MB | 1,333.0 MB | 12.7 tok/s | 88.0% (44/50, exact 84.0%) | 90.0% (72/80, exact 90.0%)\* | **89.2%** `[82.7%, 93.5%]` |
| FormulaLM `v2 Q5_K_M` GGUF (`1.7B`) | 1,199.6 MB | 1,476.5 MB | 11.3 tok/s | 86.0% (43/50, exact 84.0%, syn 100.0%) | **93.8%** (75/80, exact 93.8%)\* | **90.8%** `[84.6%, 94.6%]` |
| FormulaLM `v2 Q8_0` GGUF (`1.7B`) | 1,749.5 MB | 2,026.4 MB | 7.8 tok/s | 88.0% (44/50, exact 86.0%) | 93.8% (75/80, exact 93.8%)\* | **91.5%** `[85.5%, 95.2%]` |
| **FormulaLM `v3 Q5_K_M` GGUF (`1.7B`, Shipped)** | **1,199.6 MB** | **1,702.5 MB** | **10.7 tok/s** | **90.0%** (45/50, exact 84.0%, syn 100.0%) | — | — |

*(CPU load times for `v2`: `Q4_K_M` 4.60 s, `Q5_K_M` **2.64 s**, `Q8_0` 5.93 s. Paired exact McNemar tests on `test_real_v2` [`results/stats_summary.md`](results/stats_summary.md): local CPU **`v3 Q5_K_M`** vs Base `1.7B` 0-shot `+44.0 pp`, `23/1`, **`p = 2.98e-06`**; vs Base `1.7B` 5-shot `+32.0 pp`, `17/1`, **`p = 0.0001`**; vs Base `Qwen3-4B-Instruct-2507` 0-shot `+34.0 pp`, `18/1`, **`p = 7.63e-05`**; vs local `v2 Q5_K_M` `+4.0 pp`, `2/0` wins/losses, `p = 0.5000`.)*

### 3. External Real-Workbook Benchmark (`SpreadsheetBench Verified 400`, `N = 56`, Same-Size `1.7B`, Local CPU)

To test genuine out-of-distribution transfer beyond synthetic data, we deterministically filtered [`KAKA22/SpreadsheetBench`](https://huggingface.co/datasets/KAKA22/SpreadsheetBench) (`spreadsheetbench_verified_400`, NeurIPS 2024, `CC-BY-SA-4.0`, pinned `ab0b742b` — real MrExcel/ExcelForum workbooks & human-authored questions) to **56** single-sheet `Cell-Level Manipulation` formulas inside our 36 allowed functions (`<= 20` cols, `56/56` verified gold execution, circular-reference guarded), SHA-256 frozen in [`data/external_bench/manifest.sha256`](data/external_bench/manifest.sha256) **before** inference ([`data/external_bench/README.md`](data/external_bench/README.md)):

| System (`1.7B`, Local CPU `i5-8365U`, `Ollama 0.40.18`) | N | Correct | **Exec. Accuracy (95% CI)** | Syntax Valid | Single-Cell | Col-Fill | Avg Latency | Gen tok/s | Peak RAM |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Base `Qwen3-1.7B` (0-shot, Q4_K_M) | 56 | 6/56 | **10.7%** `[5.0%, 21.5%]` | 67.9% | 2/11 (18.2%) | 4/45 (8.9%) | 10.89 s | 9.8 | 2,986 MB |
| Base `Qwen3-1.7B` (5-shot, Q4_K_M) | 56 | 6/56 | **10.7%** `[5.0%, 21.5%]` | 64.3% | 1/11 (9.1%) | 5/45 (11.1%) | 11.65 s | 8.8 | 2,012 MB |
| FormulaLM `v2 Q5_K_M` (0-shot, CPU) | 56 | 12/56 | **21.4%** `[12.7%, 33.8%]` | **89.3%** | 3/11 (27.3%) | 9/45 (20.0%) | 12.16 s | 9.0 | 2,006 MB |
| **FormulaLM `v3 Q5_K_M` (Shipped, 0-shot, CPU)** | 56 | **17/56** | **30.4%** `[19.9%, 43.3%]` | **87.5%** | **4/11 (36.4%)** | **13/45 (28.9%)** | 11.70 s | **9.9** | **1,909 MB** |
| *FormulaLM `v3` (Merged FP16, Colab T4 ref)* | 56 | *18/56* | ***32.1%*** `[21.4%, 45.2%]` | *87.5%* | — | — | — | — | — |

On unseen messy real-world forum sheets, **shipped `v3 Q5_K_M` achieves 2.83× Base `Qwen3-1.7B` accuracy** (`30.4%` vs `10.7%`, exact McNemar `13/2`, **`p = 0.0074`** vs 0-shot; `12/1`, **`p = 0.0034`** vs 5-shot — statistically significant at `p < 0.01`), lifts syntax validity to **87.5%** (`p = 0.0127` vs 0-shot; `p = 0.0072` vs 5-shot), and reaches **100.0%** syntax / **36.4%** execution accuracy on single-cell tasks.

#### Transparent Error & Structural-Pattern Taxonomy (`SpreadsheetBench`, all `56/56` tasks — [`results/external_bench/error_taxonomy.md`](results/external_bench/error_taxonomy.md))

| Breakdown (All 56 Frozen Tasks — Zero Filtering) | Base `1.7B` (0-shot) | Base `1.7B` (5-shot) | `v2 Q5_K_M` | **`v3 Q5_K_M` (Shipped)** |
|---|---:|---:|---:|---:|
| **Correct (exact execution match)** | 6 (10.7%) | 6 (10.7%) | 12 (21.4%) | **17 (30.4%)** |
| Valid execution, wrong range / logic | 15 (26.8%) | 16 (28.6%) | 22 (39.3%) | **18 (32.1%)** |
| **Circular self-reference to target cell** | 15 (26.8%) | 13 (23.2%) | 13 (23.2%) | **8 (14.3%) — 38% drop** |
| Syntax / parse error | 6 (10.7%) | 7 (12.5%) | 4 (7.1%) | **3 (5.4%)** |
| Unsupported / hallucinated function | 12 (21.4%) | 13 (23.2%) | **2 (3.6%)** | **4 (7.1%)** |
| Runtime Excel error (`#N/A`, `#VALUE!`) | 2 (3.6%) | 1 (1.8%) | 3 (5.4%) | 6 (10.7%) |
| *Pattern split: Standard trained single-formula grammar (`N = 37`)* | *6/37 (16.2%)* | *5/37 (13.5%)* | *11/37 (29.7%)* | ***14/37 (37.8%)*** |
| *Pattern split: Complex idioms (`N = 19`: 2D matrix, `$D$2:D2` running anchors, CSE arrays, wildcards, 3+ IFs)* | *0/19 (0.0%)* | *1/19 (5.3%)* | *1/19 (5.3%)* | ***3/19 (15.8%)*** |

**Key findings & honest caveats (not buried):**
- **`v1 → v2 → v3` engineering arc:** `v1` and `v2` were **statistically tied** on `val` (`99.6%`) and `test_real_v2` (`88.0%` fp16); `v2` passed all pre-registered gates (`SHIP_V2`, [`docs/DECISION.md`](docs/DECISION.md)) by eliminating Epoch-2 overfitting. Targeted **v3** (`v3-ship`) then added `3,500` zero-leakage synthetic real-workbook-style examples (non-row-1 headers, side lookup tables, target-cell anti-circularity, anchored running windows, 2D `INDEX/MATCH/MATCH`, dynamic wildcards), lifting `test_real_v2` to **90.0% local CPU / 94.0% FP16** (`2/0` wins/losses vs `v2` local) and `SpreadsheetBench` to **30.4% local CPU (`p = 0.0074`) / 32.1% FP16 (`p = 0.0042`)**.
- **\*Analysis-informed v2 splits:** `v2`'s small gains on `test_real` (+2.5 pp) and `test_synthetic` (+1.2 pp) have overlapping 95% Wilson CIs and are **informed by v1 error analysis**.
- **Why `Q5_K_M` over `Q4_K_M`:** 4-bit `Q4_K_M` loses **2.4–5.0 pp** vs `F16` (`-2.4 pp` on `val`, `-3.4 pp` on `test_synthetic`, `-5.0 pp` on `test_real`), whereas `Q5_K_M` stays within **-0.4 to +2.0 pp** (sampling noise) of `F16` for only **+143.5 MB** extra disk/RAM.
- **Colab vs local Ollama variance:** local CPU Ollama (`0.40.18`) and Colab CUDA `llama-server` (`b12728`) can differ by **1–2 examples** (`v2 Q5_K_M` scored 45/50 on Colab vs 43/50 locally on `test_real_v2`; `v3` scores 47/50 FP16 vs 45/50 locally on `Q5_K_M`).

---

## Base Model, Data & Authorship

- **Base model:** [`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B) pinned at revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` (`Apache-2.0`), run strictly in **non-thinking mode** (`enable_thinking=False`) so output is only `=...` ([`docs/MODEL_PROVENANCE.md`](docs/MODEL_PROVENANCE.md)).
- **Synthetic dataset ([`data/DATASET_CARD.md`](data/DATASET_CARD.md)):** 100% synthetic across **25 generated `.xlsx` sheets** spanning 11 domains (**20 training sheets**, **5 held-out test sheets**: `sales_retail_store`, `hr_employee_roster`, `inventory_stock_movements`, `grades_course_scores`, `orders_ecommerce`), covering **36 non-volatile Excel functions** with zero personal/private data. No model-generated paraphrase augmentation or scraped data was used; templates, phrasing patterns, and code were written with an AI coding assistant.
  - **Splits:** `train.jsonl` (8,000), `train_v2.jsonl` (9,000, train sheets only), **`train_v3.jsonl` (10,000 = 6,500 stratified `train_v2` + 3,500 execution-verified synthetic real-workbook rows from [`src/data/v3_realwb_generator.py`](src/data/v3_realwb_generator.py))**, frozen `val.jsonl` (500) / `val_v3.jsonl` (700), frozen `test_synthetic.jsonl` (500), `data/test_real/test_real_DRAFT.csv` (80 requests: AI-drafted, reviewed and approved by Abu Bakar on 26 November 2026), and `data/test_real_v2/test_real_v2.csv` (50 fresh held-out requests: AI-drafted with access to the repository including the v1 error analysis, reviewed and approved by Abu Bakar on 26 November 2026; therefore not fully independent, and small, `N = 50`).
  - **Leakage checks:** automated tests (`tests/test_dataset.py`, `tests/test_v2_iteration.py`, `tests/test_v3_dataset.py`) enforce zero sheet overlap, zero phrasing-template leakage, zero prompt overlap with `external_bench.csv` / `test_real_v2.csv` / `test_real_DRAFT.csv`, and 100% executor ground-truth agreement.
- **Authorship statement:** Author and repository owner: Abu Bakar (GitHub: `abubakarp789`; Hugging Face and ModelScope: `abubakar56`). Abu Bakar conceived the project and defined the task, scope, evaluation design and all engineering decisions; ran all training, evaluation, quantization and local CPU benchmarks; published the models; and reviewed and approved all code, synthetic data, test sets and results in this repository. An AI coding assistant (Google Antigravity) was used under his direction to help generate code and synthetic data (templates, phrasing patterns, sheets) and to draft test requests; all AI-assisted output was reviewed and approved by Abu Bakar. Code and synthetic data: MIT. Fine-tuned adapters and quantized GGUF weights are Apache-2.0 derivatives of `Qwen/Qwen3-1.7B`.

---

## Method, Evaluation & Error Analysis

- **QLoRA training (Unsloth `2026.11.10`–`2026.11.12`, Google Colab Tesla T4 14.56 GB VRAM):** 4-bit QLoRA (`r=16`, `lora_alpha=32`, `lora_dropout=0.0`, all 7 linear projections `q/k/v/o/gate/up/down_proj`), `train_on_responses_only=True`, effective batch size 16 (`4 × 4`), `adamw_8bit`, cosine schedule, `seed=42`.
  - **`qlora_v1` (`v1-frozen`, `results/train_qlora_v1/run_summary.json`):** 2 epochs (1,000 steps), `max_seq_length=512`, `lr=2e-4`, **34.6 min** (`2,073 s`), peak **1.65 GB VRAM**, best `checkpoint-200` (`val_loss = 0.004240`).
  - **`qlora_v2` (`v2-ship`, `results/train_qlora_v2/run_summary.json`):** 1 epoch (563 steps), `max_seq_length=512`, `lr=1e-4`, `weight_decay=0.05`, **19.0 min** (`1,138 s`), peak **4.19 GB VRAM**, best `checkpoint-400` (`val_loss = 0.003975`).
  - **`qlora_v3` (`v3-ship`, `results/train_qlora_v3/run_summary.json`):** 1 epoch (625 steps, 10,000 rows), `max_seq_length=1024`, `lr=1.5e-4`, `weight_decay=0.05`, **26.1 min** (`1,567 s`), peak **4.24 GB VRAM**, best `checkpoint-300` (**`val_loss = 0.00155`**).
- **Merge & GGUF quantization (`notebooks/05_merge_quantize.ipynb`, `notebooks/06_train_export_v3.ipynb`):** LoRA adapters merged explicitly into fp16 `Qwen/Qwen3-1.7B@70d244cc` and quantized via `llama.cpp` `b12728`. Prompt-format parity check (`results/quant_parity/parity_report.md`) confirmed **20/20 (100.0%)** exact output agreement between HF FP16 and GGUF F16.
- **Executable evaluation (`src/eval/executor.py`):** static safety/allow-list validator (rejects `eval`/`exec`, external refs, URLs, DDE, and out-of-scope functions) + cached `formulas` 1.3.4 AST execution + type-aware comparison (`tol=1e-6`). Syntax validity on `test_real_v2` moved from **76.0%** (base 0-shot) to **100.0%** (`v2` & `v3` `Q5_K_M`).

---

## Local Gradio Demo (`app/app.py`)

```powershell
.\scripts\run_demo.ps1                 # sets OLLAMA_MAX_LOADED_MODELS=1, opens http://127.0.0.1:7860
.\scripts\run_demo.ps1 -Backend mock   # offline UI smoke mode (no Ollama server needed)
```

- **Features:** Compact 2-tab 1080p layout (**Held-out examples** + **Your own sheet** with CSV/XLSX upload `<= 1.0 MB` or pasted column headers synthesizing 5 sample rows, plus safe `.xlsx` formula injection & download via [`src/eval/xlsx_writer.py`](src/eval/xlsx_writer.py)); 8 short example buttons including 1 red-outlined honest failure (`real_v2_050`); formula copy button; live `formulas` verdict pill + ground truth; one-line latency/quantization meta with background startup warm-up (`keep_alive=30m`); and offline **saved Base `Qwen3-1.7B`** side-by-side cards (`results/baseline_*`, never loads a second model on 8 GB RAM).
- **Local screenshots (`Q5_K_M` on local Ollama):**
  1. **Held-out win + saved Base `Qwen3-1.7B` failures (`docs/screenshots/demo_win.png`):** `real_v2_005` (`=COUNTIFS(...)` → `16`, `3.2 s`, `9.4 tok/s`)
     ![FormulaLM held-out win](docs/screenshots/demo_win.png)
  2. **Honest failure caught by execution (`docs/screenshots/demo_honest_failure.png`):** `real_v2_050` (`v2` `VLOOKUP` column `6` vs `7`: `11 ≠ 533`, `3.4 s`, `9.8 tok/s` — fixed in `v3`, where `lookup` is 5/5)
     ![FormulaLM honest failure](docs/screenshots/demo_honest_failure.png)
  3. **Custom uploaded sheet (`docs/screenshots/demo_custom_headers.png`):** `demo_orders.csv` (`Highest price` → `=MAX(D2:D7)` → `Executed: 59.99 on 6 rows`, `1.8 s`, `7.1 tok/s`)
     ![FormulaLM custom sheet](docs/screenshots/demo_custom_headers.png)

---

## Reproduce from a Clean Clone

```powershell
git clone https://github.com/abubakarp789/FormulaLM.git
cd FormulaLM
uv sync

# 1. Run uv run pytest (full unit & zero-leakage test suite, CPU-only, about 1 minute)
uv run pytest

# 2. Regenerate synthetic sheets (25 .xlsx) and verified JSONL splits (train / train_v2 / train_v3)
uv run python -m src.data.sheets
uv run python scripts/generate_data.py
uv run python -m src.data.build_dataset --version v2
uv run python -m src.data.v3_realwb_generator

# 3. Smoke-test evaluator offline, and regenerate all comparison reports, stats, taxonomy & charts
uv run python -m src.eval.run_eval --run-name repro_mock --backend mock --dataset data/test_real_v2/test_real_v2.csv --limit 10
uv run python scripts/eval_external_bench.py --summarize
uv run python scripts/analyze_external_errors.py
uv run python scripts/compute_stats.py
uv run --with matplotlib python scripts/plot_results.py
```

**GPU stages (free Google Colab Tesla T4, 14.56 GB VRAM):** `notebooks/01_baseline_eval.ipynb` (~12 min), `notebooks/train_qlora.ipynb` (`v1`: 34.6 min; `v2`: 19.0 min), `notebooks/05_merge_quantize.ipynb` (`v2` GGUF + 16-run quant eval, ~25 min), and `notebooks/06_train_export_v3.ipynb` (`v3` QLoRA 26.1 min + FP16 merge + GGUF Q5_K_M export).

---

## Limitations, Concrete Failure Modes & Future Work

- **Excel dialect & ~35 functions only (36 exact):** single-sheet, single-cell formulas (`<= 96` tokens). No multi-sheet joins, no `SUMPRODUCT` / `FILTER` / `LET` / `LAMBDA`, no Google Sheets `QUERY` / `ARRAYFORMULA`, and no volatile `TODAY` / `NOW` / `RAND`.
- **Concrete failure cases:** in `v2` (`real_v2_050`, shown in screenshot above), `Q5_K_M` output valid `VLOOKUP` with `col_index_num=6` (`Item Count`, `11.0`) instead of `7` (`Order Total`, `533.0`); **`v3` fixes `real_v2_050` (`lookup` 5/5 = 100%)**, leaving 5 local `test_real_v2` errors: `AVERAGEIF` vs `AVERAGEIFS` on multi-condition averages (`real_v2_025`, `035`), abbreviated category string (`"<>C"` vs `"<>Sec C"` on `real_v2_034`), missing space in `CONCAT` (`real_v2_018`), and quoted `"0"` in `IF` (`real_v2_016`). On `SpreadsheetBench`, `8/56` circular references and `18/56` valid-exec wrong-range formulas remain.
- **Benchmark constraints:** the fresh held-out set `test_real_v2` has `N = 50` examples (95% Wilson CIs about 17-20 pp wide (roughly ±9 pp)), training data is 100% synthetic, and `test_real_v2` was drafted by an AI assistant with access to the repository including the v1 error analysis (reviewed and approved by Abu Bakar on 26 November 2026) and is therefore not fully independent.
- **Future work:** expand multi-condition `AVERAGEIFS` and messy multi-table `SpreadsheetBench` idioms (CSE arrays, deep nested IFs); add explicit 1-based column indices to prompts; and support modern Excel dynamic arrays (`FILTER`, `LET`).

---

## Credits & License

- **Credits:** [Qwen Team](https://github.com/QwenLM) (`Qwen/Qwen3-1.7B`); [Unsloth](https://github.com/unslothai/unsloth) for fast T4 QLoRA; Junaid Shaukat & Qwen Pakistan for the organizer starter repo [`junaiddshaukat/finetune-anywhere`](https://github.com/junaiddshaukat/finetune-anywhere); [`llama.cpp`](https://github.com/ggml-org/llama.cpp); [Ollama](https://github.com/ollama/ollama); [`formulas`](https://github.com/vinci1it2000/formulas); and [Gradio](https://github.com/gradio-app/gradio).
- **Licenses & Ownership:** Copyright (c) 2026 Abu Bakar. Repository source code and synthetic data are licensed under **MIT** ([`LICENSE`](LICENSE)). Fine-tuned LoRA adapters and quantized GGUF weights inherit **Apache-2.0** from [`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B).
