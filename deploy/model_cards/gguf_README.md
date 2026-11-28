---
license: apache-2.0
base_model: Qwen/Qwen3-1.7B
language:
- en
pipeline_tag: text-generation
library_name: gguf
tags:
- qwen3
- excel
- spreadsheet
- formula-generation
- qlora
- gguf
- ollama
- llama.cpp
- qwen-local-hackathon-2026
---

# FormulaLM — Qwen3-1.7B v3 (GGUF)

**FormulaLM** is a 1.7B Qwen3 model fine-tuned with QLoRA and quantized to GGUF to run locally on CPU-only laptops. Given a spreadsheet schema and a plain-English request, it outputs **only a single executable Excel formula starting with `=`** (no prose, no markdown), evaluated by actually executing formulas against independent pandas ground truths and real workbooks.

- **Primary shipping file (`v3-ship`):** `formulalm-qwen3-1.7b-v3-q5_k_m.gguf` (**1,199.6 MB**, `Q5_K_M`, LFS SHA-256 `b61d7cfbdf2266a4...`) — **90.0% (45/50)** on `test_real_v2` locally on CPU (`94.0%` FP16; beats 2.4× larger stock `Qwen3-4B-Instruct-2507` `56.0%` by **`+34.0 pp`**, exact McNemar `p = 7.63e-05`) and **30.4% (17/56, `2.83×` base, `p = 0.0074`)** on independent NeurIPS 2024 `SpreadsheetBench Verified 400` (`32.1%` FP16 = `3.0×` base).
- **Previous `v2` quantization study files in this repo:** `formulalm-qwen3-1.7b-v2-q5_k_m.gguf` (`1,199.6 MB`), `formulalm-qwen3-1.7b-v2-q8_0.gguf` (`1,749.5 MB`), and `formulalm-qwen3-1.7b-v2-q4_k_m.gguf` (`1,056.1 MB`)
- **Ollama Modelfiles included:** `Modelfile` (primary `v3` `Q5_K_M`), `Modelfile.v3.Q5_K_M`, `Modelfile.Q5_K_M` (`v2`), `Modelfile.Q8_0` (`v2`), `Modelfile.Q4_K_M` (`v2`)
- **Base model:** [`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B) (revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`, **Apache-2.0**)
- **LoRA adapters (Hugging Face):** [`v3-ship`](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora-v3) · [`v2`](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora-v2) (`e2dd7e81`) · [`v1-frozen`](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora) (`d9909249`)
- **ModelScope mirrors:** [GGUF](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-gguf) · [v3 LoRA](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-lora-v3) · [v2 LoRA](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-lora-v2) · [v1 LoRA](https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-lora)
- **Source code, `formulalm` CLI & Gradio `.xlsx` web app:** [`abubakarp789/FormulaLM`](https://github.com/abubakarp789/FormulaLM) (MIT code license)
- **Demo video:** [Watch local CPU demo on X](https://x.com/abubakarp56/status/2126392963379179557)
- **Author:** Abu Bakar (GitHub: [`abubakarp789`](https://github.com/abubakarp789); Hugging Face and ModelScope: `abubakar56`)
- **License:** **Apache-2.0**, inherited from [`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B). Full credit to the Qwen team for Qwen3 and to Junaid Shaukat & Qwen Pakistan ([`junaiddshaukat/finetune-anywhere`](https://github.com/junaiddshaukat/finetune-anywhere)) for the hackathon starter approach.

---

## Quick Start — Run Locally with Ollama (`v3 Q5_K_M`)

Requires [Ollama](https://ollama.com) (tested on **Windows 11, Intel Core i5-8365U, 8 GB RAM, CPU-only, Ollama `0.40.18`** — uses **1,703 MB RAM** / **10.7 tok/s** on `v3 Q5_K_M`; `1,476 MB` / `11.3 tok/s` on `v2 Q5_K_M`).

```bash
# 1. Download the primary v3 Q5_K_M GGUF and Modelfile into a clean folder
mkdir formulalm-local && cd formulalm-local
curl -L -o formulalm-qwen3-1.7b-v3-q5_k_m.gguf \
  https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-gguf/resolve/main/formulalm-qwen3-1.7b-v3-q5_k_m.gguf
curl -L -o Modelfile \
  https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-gguf/resolve/main/Modelfile

# 2. Register the model in Ollama (reproduces exact Qwen3 non-thinking training template)
ollama create formulalm -f Modelfile

# 3. Run a test query (--think=false keeps Qwen3 in non-thinking formula-only mode)
ollama run --think=false formulalm "Sheet: sales_retail_store (rows 2..115)
Columns:
A: Receipt Code (text)
B: Sale Date (date)
C: Store Branch (category)
D: Item Name (text)
E: Quantity (integer)
F: Net Amount (decimal)

Request: Total Net Amount for the Mirehaven branch"
# Expected output: =SUMIF(C2:C115,"Mirehaven",F2:F115)
```

*(ModelScope users can download `formulalm-qwen3-1.7b-v3-q5_k_m.gguf` and `Modelfile` from `https://www.modelscope.ai/models/abubakar56/formulalm-qwen3-1.7b-gguf` and run the exact same `ollama create formulalm -f Modelfile` step. For end-to-end `.xlsx` formula verification and cell injection, install the companion `formulalm` CLI and Gradio UI from [`abubakarp789/FormulaLM`](https://github.com/abubakarp789/FormulaLM).)*

## Quick Start — Run Locally with `llama.cpp`

```bash
# Start llama-server (CPU-only laptop: -ngl 0; GPU: -ngl 99)
llama-server -m formulalm-qwen3-1.7b-v3-q5_k_m.gguf -ngl 0 -c 2048 --port 8080

# Query via /completion using the exact Qwen3 non-thinking prompt format
curl http://127.0.0.1:8080/completion -H "Content-Type: application/json" -d '{
  "prompt": "<|im_start|>system\nYou are FormulaLM. Given a spreadsheet schema and a user request, reply with only the Excel formula starting with '\''='\''. No explanation, no markdown.<|im_end|>\n<|im_start|>user\nSheet: demo (rows 2..50)\nColumns:\nA: Region (category)\nB: Revenue (decimal)\n\nRequest: Total Revenue for North<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n",
  "temperature": 0.0,
  "n_predict": 96,
  "stop": ["<|im_end|>", "<|endoftext|>"]
}'
```

---

## Exact Prompt Format (Qwen3 Non-Thinking Mode)

The model was trained with `enable_thinking=False` and loss computed on assistant formula tokens only:

- **System message (verbatim):**
  ```text
  You are FormulaLM. Given a spreadsheet schema and a user request, reply with only the Excel formula starting with '='. No explanation, no markdown.
  ```
- **User message:**
  ```text
  Sheet: <sheet_id> (rows 2..<last_row>)
  Columns:
  A: <Header 1> (<type>)
  B: <Header 2> (<type>)
  ...

  Request: <plain-English request>
  ```
  *(In `v3`, the model also handles real-workbook `Sample cells:` previews, varied start rows `2..4`, side-by-side criteria tables, and explicit target-cell coordinates without self-referencing the target cell.)*
- **Rendered ChatML prefix before assistant output:**
  ```text
  <|im_start|>assistant
  <think>

  </think>

  ```
- **Prompt-format parity verification:** Comparing the merged HF FP16 model against the exported GGUF F16 on 20 fixed examples from `test_real_v2` achieved **20/20 (100.0%)** raw string match, normalized formula match, and executed value agreement.

---

## Training Data & Method (`v1 → v2 → v3`)

- **Synthetic dataset:** 100% synthetic across 25 generated spreadsheets (11 business/academic domains; 20 training sheets, 5 held-out test sheets) plus zero-leakage synthetic real-workbook-style tables in `v3`, covering 36 in-scope Excel functions (volatile functions `TODAY`, `NOW`, `RAND` excluded) with zero real/personal data. No model-generated paraphrase augmentation or scraped data was used; templates, phrasing patterns, and code were written with an AI coding assistant.
  - **v1 (`train.jsonl`):** 8,000 verified examples (60 templates, 422 phrasing patterns + 10 deterministic rewrite rules; 0 dropped).
  - **v2 (`train_v2.jsonl`):** 9,000 verified examples on the 20 training sheets only (adds 58 train-only phrasings + 2 ratio templates targeting v1 error clusters; `val.jsonl` 500 and `test_synthetic.jsonl` 500 stay bit-for-bit frozen; 0 dropped).
  - **v3 (`train_v3.jsonl`, primary):** 10,000 verified examples = 6,500 stratified `train_v2` rows + 3,500 execution-verified synthetic real-workbook-style rows targeting non-row-1 headers, `Sample cells:` previews, side lookup/criteria tables, target-cell anti-circularity, drag-down running anchors (`$A$2:A2`), 2D `INDEX+MATCH+MATCH` lookups, dynamic wildcards (`"*"&cell&"*"`), and blank-guarded nested `IF`s (`val_v3.jsonl`: 700 rows = 500 frozen `val.jsonl` + 200 disjoint synthetic real-workbook rows; automated leakage tests confirm zero held-out sheets and zero prompt overlap with `SpreadsheetBench`, `test_real_v2`, or `test_real`).
  - **Authorship statement:** Author and repository owner: Abu Bakar (GitHub: `abubakarp789`; Hugging Face and ModelScope: `abubakar56`). Abu Bakar conceived the project and defined the task, scope, evaluation design and all engineering decisions; ran all training, evaluation, quantization and local CPU benchmarks; published the models; and reviewed and approved all code, synthetic data, test sets and results in this repository. An AI coding assistant (Google Antigravity) was used under his direction to help generate code and synthetic data (templates, phrasing patterns, sheets) and to draft test requests; all AI-assisted output was reviewed and approved by Abu Bakar. Code and synthetic data: MIT. Fine-tuned adapters and quantized GGUF weights are Apache-2.0 derivatives of `Qwen/Qwen3-1.7B`.
  - **Held-out realistic test sets:** `test_real` (80 requests, file `test_real_DRAFT.csv`, filename kept for compatibility with saved results): AI-drafted, reviewed and approved by Abu Bakar on 26 November 2026. `test_real_v2` (50 requests): AI-drafted with access to the repository including the v1 error analysis, reviewed and approved by Abu Bakar on 26 November 2026; therefore not fully independent, and small (`N=50`). Independent external benchmark: 56 frozen tasks from NeurIPS 2024 `KAKA22/SpreadsheetBench` (`spreadsheetbench_verified_400`, `CC-BY-SA-4.0`, real MrExcel/ExcelForum workbooks).
- **QLoRA training (Unsloth `2026.11.10`–`2026.11.12`, free Google Colab Tesla T4, 14.56 GB VRAM):** 4-bit QLoRA (`r=16`, `lora_alpha=32`, `lora_dropout=0.0`, all 7 linear layers `q/k/v/o/gate/up/down_proj`), `train_on_responses_only`, effective batch 16 (`4 × 4`), `adamw_8bit`, cosine schedule, `seed=42`.
  - **`qlora_v1` (`v1-frozen`):** 2 epochs (1,000 steps), `max_seq_length=512`, `lr=2e-4`, **34.6 min**, peak **1.65 GB VRAM**, best `checkpoint-200` (`val_loss=0.004240`).
  - **`qlora_v2` (`v2-ship`):** 1 epoch (563 steps), `max_seq_length=512`, `lr=1e-4`, `weight_decay=0.05`, **19.0 min**, peak **4.19 GB VRAM**, best `checkpoint-400` (`val_loss=0.003975`).
  - **`qlora_v3` (`v3-ship`, primary):** 1 epoch (625 steps, 10,000 rows), `max_seq_length=1024`, `lr=1.5e-4`, `weight_decay=0.05`, **26.1 min**, peak **4.24 GB VRAM**, best `checkpoint-300` (**`val_loss=0.00155`**).
- **Merge & GGUF export:** Each shipping LoRA adapter is merged explicitly into pinned fp16 `Qwen/Qwen3-1.7B@70d244cc` (overriding the 4-bit mirror in `adapter_config.json`), then converted and quantized with `llama.cpp` release `b12728`.

---

## Evaluation Results

Every formula is executed in Python `formulas` 1.3.4 on the target `.xlsx` sheet and checked against an independent pandas ground truth (`tol=1e-6`, type-aware). Brackets show exact **95% Wilson confidence intervals**, with paired two-sided **exact McNemar tests**.

### 1. Fresh Held-Out Set (`test_real_v2`, `N = 50`) & Larger-Model Comparison

| System | Runtime | Size / RAM | Correct | **Exec. Accuracy (95% CI)** | Exact Match | Syntax Valid | Exact McNemar vs Local `v3 Q5_K_M` |
|---|---|---:|---:|---|---:|---:|---|
| Base `Qwen3-1.7B` (0-shot, fp16) | Colab T4 | — | 23/50 | **46.0%** `[33.0%, 59.6%]` | 40.0% | 76.0% | `+44.0 pp` (`23/1`, **`p = 2.98e-06`**) |
| Base `Qwen3-1.7B` (5-shot, fp16) | Colab T4 | — | 29/50 | **58.0%** `[44.2%, 70.6%]` | 46.0% | 88.0% | `+32.0 pp` (`17/1`, **`p = 0.0001`**) |
| **Base `Qwen3-4B-Instruct-2507` (0-shot, `Q4_K_M`)** | **Local CPU Ollama** | **2.50 GB / 3.04 GB** | **28/50** | **56.0%** `[42.3%, 68.8%]` | 22.0% | 66.0% | **`+34.0 pp` (`18/1`, `p = 7.63e-05`)** |
| Fine-tuned `v1` (`v1-frozen`, fp16) | Colab T4 | 66.6 MB LoRA | 44/50 | **88.0%** `[76.2%, 94.4%]` | 82.0% | 100.0% | — |
| Fine-tuned `v2` (`v2-ship`, fp16) | Colab T4 | 66.6 MB LoRA | 44/50 | **88.0%** `[76.2%, 94.4%]` | 86.0% | 100.0% | — |
| `v2 Q5_K_M` GGUF | Local CPU Ollama | 1.20 GB / 1.48 GB | 43/50 | **86.0%** `[73.8%, 93.0%]` | 84.0% | 100.0% | `+4.0 pp` (`2/0`, `p = 0.5000`) |
| **`v3 Q5_K_M` GGUF (Primary, Shipped)** | **Local CPU Ollama** | **1.20 GB / 1.70 GB** | **45/50** | **90.0%** `[78.6%, 95.7%]` | **84.0%** | **100.0%** | **Shipped (10.7 vs 5.5 tok/s, 2.0× faster than 4B)** |
| **`v3` (Merged FP16)** | **Colab T4** | **66.6 MB LoRA** | **47/50** | **94.0%** `[83.8%, 97.9%]` | **88.0%** | **100.0%** | vs 4B: `+38.0 pp` (`19/0`, **`p = 3.81e-06`**) |

- **Honest `v1`-vs-`v2` note:** `v1` (`v1-frozen`) and `v2` (`v2-ship`) are **statistically indistinguishable** on `val` (both **99.6%**, 498/500, `[98.6%, 99.9%]`) and `test_real_v2` (both **88.0%**, 44/50, `[76.2%, 94.4%]`). `v2`'s gains on `test_synthetic` (+1.2 pp: 97.6% → 98.8%) and `test_real` (+2.5 pp: 91.2% → 93.8%) have overlapping 95% Wilson CIs and were **informed by v1 error analysis**. Frozen `v1` remains public as `v1-frozen`.

### 2. Independent External Benchmark (`SpreadsheetBench Verified 400`, `N = 56`, Local CPU)

Evaluated on 56 SHA-256-frozen single-sheet tasks from real MrExcel/ExcelForum workbooks (`KAKA22/SpreadsheetBench`, NeurIPS 2024, `CC-BY-SA-4.0`, pinned `ab0b742b`):

| System (`1.7B`, Local CPU `i5-8365U`, Ollama `0.40.18`) | N | Correct | **Exec. Accuracy (95% CI)** | Syntax Valid | Single-Cell | Col-Fill | Circular Refs | Avg tok/s | Peak RAM |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Base `Qwen3-1.7B` (0-shot, Q4_K_M) | 56 | 6/56 | **10.7%** `[5.0%, 21.5%]` | 67.9% | 2/11 (18.2%) | 4/45 (8.9%) | 15 (26.8%) | 9.8 | 2,986 MB |
| Base `Qwen3-1.7B` (5-shot, Q4_K_M) | 56 | 6/56 | **10.7%** `[5.0%, 21.5%]` | 64.3% | 1/11 (9.1%) | 5/45 (11.1%) | 13 (23.2%) | 8.8 | 2,012 MB |
| FormulaLM `v2 Q5_K_M` (0-shot, CPU) | 56 | 12/56 | **21.4%** `[12.7%, 33.8%]` | **89.3%** | 3/11 (27.3%) | 9/45 (20.0%) | 13 (23.2%) | 9.0 | 2,006 MB |
| **FormulaLM `v3 Q5_K_M` (Primary, 0-shot, CPU)** | **56** | **17/56** | **30.4%** `[19.9%, 43.3%]` | **87.5%** | **4/11 (36.4%)** | **13/45 (28.9%)** | **8 (14.3%)** | **9.9** | **1,909 MB** |
| *FormulaLM `v3` (Merged FP16, Colab T4 ref)* | *56* | *18/56* | ***32.1%*** `[21.4%, 45.2%]` | *87.5%* | — | — | *8 (14.3%)* | — | — |

- **Statistical significance (`SpreadsheetBench`, `N = 56`):** Local CPU **`v3 Q5_K_M`** achieves **2.83×** base `Qwen3-1.7B` accuracy (`+19.6 pp`, exact McNemar `13/2`, **`p = 0.0074`** vs 0-shot; `12/1`, **`p = 0.0034`** vs 5-shot — statistically significant at `p < 0.01`), cuts circular target-cell references by **38%** (`13` → `8`), lifts standard trained single-formula patterns to **37.8% (`14/37`)**, and triples complex multi-table/anchored idioms to **15.8% (`3/19`)**.

### 3. Quantization Quality Comparison (`v2` Full Ladder on Colab T4 `llama-server`, 95% Wilson CIs)

*\*`v2-ship` results on `test_real` and `test_synthetic` are **informed by v1 error analysis**.*

| System | Size (MB) | `val` (500) | `test_real_v2` (50) | `test_real` (80)\* | `test_synthetic` (500)\* |
|---|---:|---|---|---|---|
| `v2` Merged `F16` GGUF *(reference, not shipped)* | 3,287.7 | **99.8%** `[98.9%, 100.0%]` | **88.0%** `[76.2%, 94.4%]` | **93.8%** `[86.2%, 97.3%]` | **98.8%** `[97.4%, 99.5%]` |
| `v2` `Q8_0` GGUF | 1,749.5 | **99.8%** `[98.9%, 100.0%]` | **86.0%** `[73.8%, 93.0%]` | **93.8%** `[86.2%, 97.3%]` | **98.6%** `[97.1%, 99.3%]` |
| **`v2` `Q5_K_M` GGUF (Pareto knee)** | **1,199.6** | **99.6%** `[98.6%, 99.9%]` | **90.0%** `[78.6%, 95.7%]` | **93.8%** `[86.2%, 97.3%]` | **98.4%** `[96.9%, 99.2%]` |
| `v2` `Q4_K_M` GGUF | 1,056.1 | **97.4%** `[95.6%, 98.5%]` | **90.0%** `[78.6%, 95.7%]` | **88.8%** `[80.0%, 94.0%]` | **95.4%** `[93.2%, 96.9%]` |

**Key quantization finding:** `Q4_K_M` loses **2.4–5.0 pp** relative to `F16` (`-2.4 pp` on `val`, `p = 0.0010` vs `Q5_K_M`; `-5.0 pp` on `test_real`; `-3.4 pp` on `test_synthetic`, `p = 0.0015` vs `Q5_K_M`), whereas **`Q5_K_M`** adds only **143.5 MB** (`1,199.6 MB`, 36% of F16) and stays **within sampling noise (`-0.4 to +2.0 pp`) of F16** across all 4 splits — which is why **`v3`** ships in **`Q5_K_M`**.

### 4. Local CPU-Only Laptop Benchmarks

Measured locally on **Windows 11 (10.0.26300), Intel Core i5-8365U (4 cores / 8 threads), 8 GB RAM, no GPU, Ollama `0.40.18`**:

| File | Quant | Size (MB) | Cold Load | Peak / Loaded RAM | Gen tok/s | Local Accuracy |
|---|---|---:|---:|---:|---:|---|
| **`formulalm-qwen3-1.7b-v3-q5_k_m.gguf`** | **`v3 Q5_K_M` (Primary)** | **1,199.6** | — | **1,703 MB** (`1,909 MB` @ 4K ctx) | **10.7 tok/s** | **`test_real_v2`: 90.0% (45/50); `SpreadsheetBench`: 30.4% (17/56)** |
| `formulalm-qwen3-1.7b-v2-q4_k_m.gguf` | `v2 Q4_K_M` | 1,056.1 | 4.60 s | 1,333 MB | **12.7 tok/s** | 130-ex (`real`+`real_v2`): **89.2%** (116/130, `[82.7%, 93.5%]`) |
| `formulalm-qwen3-1.7b-v2-q5_k_m.gguf` | `v2 Q5_K_M` | 1,199.6 | **2.64 s** | **1,476 MB** | **11.3 tok/s** | 130-ex (`real`+`real_v2`): **90.8%** (118/130, `[84.6%, 94.6%]`) |
| `formulalm-qwen3-1.7b-v2-q8_0.gguf` | `v2 Q8_0` | 1,749.5 | 5.93 s | 2,026 MB | 7.8 tok/s | 130-ex (`real`+`real_v2`): **91.5%** (119/130, `[85.5%, 95.2%]`) |

*Runtime variance note:* Local CPU Ollama / `llama.cpp` results can differ by **1–2 examples** from Colab T4 CUDA runs due to CPU vs CUDA quantized matmul kernel rounding (e.g., on `test_real_v2`, `v2 Q5_K_M` scored 45/50 on Colab CUDA `llama-server` vs 43/50 on Windows CPU Ollama; `v3` scores 47/50 FP16 vs 45/50 local CPU `Q5_K_M`).

---

## Intended Use & Limitations

- **Intended use:** Local, offline generation of single-sheet Microsoft Excel formulas from column schemas and plain-English descriptions, ideal for private business spreadsheets where cloud APIs are undesirable or unavailable.
- **Limitations:**
  - **Excel dialect only:** Not trained for Google Sheets-specific functions (`QUERY`, `FILTER`, `ARRAYFORMULA`, `REGEXMATCH`) or VBA/PowerQuery.
  - **~35 in-scope functions (36 exact):** Covers `SUM`, `SUMIF`, `SUMIFS`, `COUNT`, `COUNTIF`, `COUNTIFS`, `AVERAGE`, `AVERAGEIF`, `AVERAGEIFS`, `MIN`, `MAX`, `IF`, `IFS`, `AND`, `OR`, `VLOOKUP`, `XLOOKUP`, `INDEX`, `MATCH`, `LEFT`, `RIGHT`, `MID`, `LEN`, `CONCAT`, `TEXTJOIN`, `UPPER`, `LOWER`, `PROPER`, `TRIM`, `TEXT`, `DATE`, `YEAR`, `MONTH`, `DAY`, `ROUND`, `IFERROR`. Volatile functions (`TODAY`, `NOW`, `RAND`) and pivot/dynamic-array functions are excluded.
  - **Synthetic training data:** Trained on synthetic single-sheet schemas and synthetic real-workbook-style layouts. Multi-sheet workbook references, CSE boolean array formulas, or deeply ambiguous business jargon can still fail.
  - **Small fresh held-out set (`N=50`):** `test_real_v2` has 50 post-v2 requests (95% Wilson CIs about 17-20 pp wide (roughly ±9 pp)): AI-drafted with access to the repository including the v1 error analysis, reviewed and approved by Abu Bakar on 26 November 2026; therefore not fully independent, and small (`N=50`). Always verify generated formulas before using them in financial or compliance-critical spreadsheets.
