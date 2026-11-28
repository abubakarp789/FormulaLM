---
license: apache-2.0
base_model: Qwen/Qwen3-1.7B
language:
- en
pipeline_tag: text-generation
library_name: peft
tags:
- qwen3
- excel
- spreadsheet
- formula-generation
- lora
- qlora
- unsloth
- qwen-local-hackathon-2026
---

# FormulaLM — Qwen3-1.7B LoRA Adapter (`v3-ship`)

PEFT LoRA adapter (`r=16`, `lora_alpha=32`, `lora_dropout=0.0`, all 7 linear layers) trained with Unsloth QLoRA (`max_seq_length=1024`) on `Qwen/Qwen3-1.7B` in **non-thinking mode** to convert spreadsheet schemas (including real-workbook `Sample cells:` previews and multi-table layouts) + plain-English requests into single executable Excel formulas (`=...`).

- **Recommended local GGUF release (`v3 Q5_K_M`, 1.20 GB):** [`abubakar56/formulalm-qwen3-1.7b-gguf`](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-gguf) (`formulalm-qwen3-1.7b-v3-q5_k_m.gguf`)
- **Earlier adapters:** [`v2`](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora-v2) · [`v1-frozen`](https://huggingface.co/abubakar56/formulalm-qwen3-1.7b-lora)
- **Base model:** [`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B) (revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`, **Apache-2.0**)
- **Source code:** [`abubakarp789/FormulaLM`](https://github.com/abubakarp789/FormulaLM) (MIT code license)
- **Author:** Abu Bakar (GitHub: [`abubakarp789`](https://github.com/abubakarp789); Hugging Face and ModelScope: `abubakar56`)
- **License:** **Apache-2.0**, inherited from [`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B).

## What Improved in `v3` (Zero-Leakage Real-Workbook Generalization)

- **Training data (`train_v3.jsonl`, 10,000 rows; `val_v3.jsonl`, 700 rows):** 6,500 stratified `train_v2` rows + 3,500 brand-new, 100% synthetic, execution-verified real-workbook examples covering `Sample cells:` previews, varied start rows (`2..4`), explicit non-circular target-cell phrasing, side-by-side criteria tables, drag-down running anchors (`$A$2:A2`), 2D `INDEX+MATCH+MATCH` lookups, dynamic wildcards (`"*"&cell&"*"`), and blank-guarded nested `IF`s. Automated tests verify zero held-out sheets and zero prompt overlap with `SpreadsheetBench`, `test_real_v2`, or `test_real`.
- **Training (`config/train_qlora_v3.yaml`):** Unsloth `2026.11.12` on free Google Colab Tesla T4 (`14.56 GB` VRAM), `max_seq_length=1024`, 1 epoch (625 steps), `lr=1.5e-4` cosine, `weight_decay=0.05`, `seed=42`, **26.1 min**, peak **4.24 GB VRAM**, best `checkpoint-300` (`eval_loss = 0.00155`).

## Verified Results (`v3` vs `v2` & Baselines)

| Benchmark | Base `1.7B` (0-shot / 5-shot) | Base `Qwen3-4B-Instruct` (CPU) | FormulaLM `v2` (`Q5_K_M` CPU) | **FormulaLM `v3` (`Q5_K_M` CPU)** | **FormulaLM `v3` (FP16)** |
|---|---:|---:|---:|---:|---:|
| **`test_real_v2` (`N=50`)** | 46.0% / 58.0% | 56.0% (`28/50`) | 86.0% (`43/50`) | **90.0% (`45/50`, `p = 7.63e-05` vs 4B)** | **94.0% (`47/50`)** |
| **External `SpreadsheetBench` (`N=56`)** | 10.7% / 10.7% | — | 21.4% (`12/56`, `p = 0.146`) | **30.4% (`17/56`, `2.83×`, `p = 0.0074`)** | **32.1% (`18/56`, `3.0×`)** |

## Limitations

Excel dialect only (36 non-volatile single-sheet functions), synthetic training data only, and `test_real_v2` is small (`N=50`) and AI-drafted with author review. Always verify generated formulas before production use.
