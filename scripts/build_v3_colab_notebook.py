"""Generate the all-in-one Colab T4 notebook for FormulaLM v3 training, GGUF export & GPU eval.

Self-contained for BOTH Google Colab web AND the Antigravity / VS Code Colab extension:
- Embeds `src/data/v3_realwb_generator.py` and `config/train_qlora_v3.yaml` directly inside
  Cell 3 (base64-encoded), so ZERO browser file upload widget, ZERO Google Drive mount, and
  ZERO GitHub push are required!
- Builds `train_v2.jsonl` + `val.jsonl` + `train_v3.jsonl` (10,000 rows) + `val_v3.jsonl`
  (700 rows) right inside Colab in ~2 minutes.
- Trains QLoRA v3 (`max_seq_length=1024`, 1 epoch = 625 steps, ~22-25 min on T4).
- Merges fp16 + exports `formulalm-qwen3-1.7b-v3-q5_k_m.gguf` via prebuilt llama.cpp b12728.
- Evaluates v3 Q5_K_M on GPU `llama-server` on BOTH `test_real_v2` (N=50) AND frozen
  `data/external_bench/external_bench.csv` (N=56) in ~90 seconds!
- Saves GGUF + results to Google Drive if mounted, or optionally stages to a private HF repo.

Usage:
    uv run python scripts/build_v3_colab_notebook.py
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def _code(text: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": text.splitlines(keepends=True),
    }


def _b64_file(rel_path: str) -> str:
    raw = (REPO_ROOT / rel_path).read_bytes()
    return base64.b64encode(raw).decode("ascii")


def build_notebook() -> dict:
    gen_b64 = _b64_file("src/data/v3_realwb_generator.py")
    cfg_b64 = _b64_file("config/train_qlora_v3.yaml")

    cell3_src = f"""# 3. Clone FormulaLM & build train_v3.jsonl (10,000 rows) + val_v3.jsonl (700 rows) self-contained
# Works directly inside Antigravity / VS Code Colab extension — NO upload widget or Drive needed!
import base64, os, pathlib, subprocess, sys

REPO_DIR = pathlib.Path('/content/FormulaLM')
if not REPO_DIR.exists():
    subprocess.run(
        ['git', 'clone', '--depth', '1', 'https://github.com/abubakarp789/FormulaLM.git', str(REPO_DIR)],
        check=True,
    )
os.chdir(REPO_DIR)
for _p in (str(REPO_DIR), str(REPO_DIR / 'src')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Write embedded v3 generator and v3 training config into the Colab clone
_GEN_B64 = {gen_b64!r}
_CFG_B64 = {cfg_b64!r}
(REPO_DIR / 'src/data/v3_realwb_generator.py').write_bytes(base64.b64decode(_GEN_B64))
(REPO_DIR / 'config/train_qlora_v3.yaml').write_bytes(base64.b64decode(_CFG_B64))

# Build base v2 splits (train_v2.jsonl 9k + frozen val.jsonl 500) if not present (~25s)
_SUB_ENV = dict(os.environ)
_SUB_ENV['PYTHONPATH'] = f"{{REPO_DIR}}:{{REPO_DIR / 'src'}}" + (':' + _SUB_ENV['PYTHONPATH'] if _SUB_ENV.get('PYTHONPATH') else '')

if not (REPO_DIR / 'data/processed/train_v2.jsonl').is_file() or not (REPO_DIR / 'data/processed/val.jsonl').is_file():
    print('Building v2 splits (train_v2.jsonl + val.jsonl) from tracked data/sheets/...', flush=True)
    subprocess.run([sys.executable, '-m', 'src.data.build_dataset', '--version', 'v2'], env=_SUB_ENV, check=True)

# Build zero-leakage v3 real-workbook splits (~90s)
if not (REPO_DIR / 'data/processed/train_v3.jsonl').is_file() or not (REPO_DIR / 'data/processed/val_v3.jsonl').is_file():
    print('Building v3 real-workbook splits (train_v3.jsonl 10k + val_v3.jsonl 700)...', flush=True)
    subprocess.run(
        [
            sys.executable, '-m', 'src.data.v3_realwb_generator',
            '--v2-keep', '6500', '--realwb-train', '3500', '--realwb-val', '200', '--seed', '42',
        ],
        env=_SUB_ENV,
        check=True,
    )

assert (REPO_DIR / 'data/processed/train_v3.jsonl').is_file(), 'Missing train_v3.jsonl!'
assert (REPO_DIR / 'data/processed/val_v3.jsonl').is_file(), 'Missing val_v3.jsonl!'
print('train_v3 lines:', sum(1 for _ in (REPO_DIR / 'data/processed/train_v3.jsonl').open(encoding='utf-8')))
print('val_v3 lines:  ', sum(1 for _ in (REPO_DIR / 'data/processed/val_v3.jsonl').open(encoding='utf-8')))
"""

    cells = [
        _md(
            """# FormulaLM v3 — Real-Workbook Generalization Sprint (All-in-One Free Colab T4)

**Works in both Colab Web AND Antigravity / VS Code Colab extension (zero file-upload widgets required!):**
1. Installs the verified Unsloth + `transformers==4.57.6` + `trl==0.22.2` stack.
2. Clones `abubakarp789/FormulaLM` and builds `train_v3.jsonl` (`10,000` rows) + `val_v3.jsonl` (`700` rows) right inside Colab (~2 min).
3. Trains **QLoRA v3** (`Qwen/Qwen3-1.7B`, non-thinking, `max_seq_length=1024`, 1 epoch = 625 steps, ~22 min on T4).
4. Merges LoRA into fp16 and exports **`formulalm-qwen3-1.7b-v3-q5_k_m.gguf`** (`~1.20 GB`) using prebuilt `llama.cpp b12728` (zero C++ compile).
5. Runs **instant GPU `llama-server` evaluation** on BOTH `test_real_v2` (`N=50`) AND frozen `SpreadsheetBench Verified 400` (`N=56`) (~90 seconds total!) so you immediately see `v3` vs `v2`.
6. Saves artifacts to Google Drive (if mounted) or optionally to a private Hugging Face staging repo.

**Zero-leakage guarantee:** `train_v3.jsonl` uses only the 20 training sheets + brand-new synthetic multi-table workbooks — never touching `test_real_v2` or `SpreadsheetBench Verified 400`.
"""
        ),
        _code(
            """# 1. Verify NVIDIA T4 GPU
import torch
assert torch.cuda.is_available(), "No CUDA GPU detected! Switch Runtime -> Change runtime type -> T4 GPU."
print("GPU:", torch.cuda.get_device_name(0), "| VRAM:", round(torch.cuda.get_device_properties(0).total_memory / 1e9, 2), "GB")
!nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv
"""
        ),
        _code(
            """# 2. Optional Google Drive mount + install verified Unsloth stack
MOUNT_DRIVE = True
if MOUNT_DRIVE:
    try:
        from google.colab import drive
        drive.mount('/content/drive')
    except Exception as exc:
        print("Drive mount skipped (normal in Antigravity/VS Code Colab extension):", exc)

%pip install -q sentencepiece protobuf "datasets==4.3.0" "huggingface_hub>=0.34.0" hf_transfer pyyaml formulas openpyxl pandas psutil requests
%pip install -q --no-deps unsloth_zoo bitsandbytes accelerate peft trl triton unsloth
!unsloth install-kernels
%pip install -q --no-deps --upgrade "torchao>=0.16.0"
%pip install -q transformers==4.57.6
%pip install -q --no-deps trl==0.22.2
"""
        ),
        _code(cell3_src),
        _code(
            """# 4. Train QLoRA v3 (10,000 rows, max_seq_length=1024, 1 epoch = 625 steps, ~22-25 min on T4)
import pathlib

DRIVE_OUT = pathlib.Path('/content/drive/MyDrive/FormulaLM/v3')
OUTPUT_DIR = str(DRIVE_OUT / 'qlora_v3') if pathlib.Path('/content/drive/MyDrive').is_dir() else '/content/formulalm_v3/qlora_v3'
pathlib.Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
print("Training output dir:", OUTPUT_DIR)

!PYTHONPATH=/content/FormulaLM:/content/FormulaLM/src python scripts/train_qlora.py --config config/train_qlora_v3.yaml --run-name qlora_v3 --output-dir {OUTPUT_DIR} --resume auto

print("\\n=== Training loss_log.csv ===")
!cat results/train_qlora_v3/loss_log.csv
print("\\n=== Training run_summary.json ===")
!cat results/train_qlora_v3/run_summary.json
"""
        ),
        _code(
            """# 5. Merge v3 LoRA into FP16 & export Q5_K_M GGUF using prebuilt llama.cpp b12728 (~5 min, zero compile)
import gc, hashlib, json, os, pathlib, shutil, subprocess, tarfile, torch, urllib.request
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE_MODEL_ID = 'Qwen/Qwen3-1.7B'
BASE_REVISION = '70d244cc86ccca08cf5af4e1e306ecf908b1ad5e'

DRIVE_OUT = pathlib.Path('/content/drive/MyDrive/FormulaLM/v3')
ADAPTER_DIR = (DRIVE_OUT / 'qlora_v3' / 'adapter') if (DRIVE_OUT / 'qlora_v3' / 'adapter').is_dir() else pathlib.Path('/content/formulalm_v3/qlora_v3/adapter')
if not ADAPTER_DIR.is_dir():
    ADAPTER_DIR = ADAPTER_DIR.parent
print("Using v3 adapter from:", ADAPTER_DIR)

WORK_DIR = pathlib.Path('/content/formulalm_v3_export')
MERGED_DIR = WORK_DIR / 'merged_fp16'
GGUF_DIR = WORK_DIR / 'gguf'
LLAMA_DIR = WORK_DIR / 'llama.cpp'
BIN_DIR = WORK_DIR / 'llama_bin'
GGUF_DIR.mkdir(parents=True, exist_ok=True)
BIN_DIR.mkdir(parents=True, exist_ok=True)

if not (MERGED_DIR / 'model.safetensors').is_file() and not (MERGED_DIR / 'model.safetensors.index.json').is_file():
    print("Loading FP16 base model + merging v3 LoRA...", flush=True)
    tok = AutoTokenizer.from_pretrained(BASE_MODEL_ID, revision=BASE_REVISION)
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL_ID, revision=BASE_REVISION, torch_dtype=torch.float16, device_map="cpu")
    model = PeftModel.from_pretrained(base, str(ADAPTER_DIR))
    merged = model.merge_and_unload()
    MERGED_DIR.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(MERGED_DIR, safe_serialization=True)
    tok.save_pretrained(MERGED_DIR)
    del merged, model, base
    gc.collect()
    torch.cuda.empty_cache()

if not (LLAMA_DIR / 'convert_hf_to_gguf.py').is_file():
    subprocess.run(['git', 'clone', '--depth', '1', 'https://github.com/ggml-org/llama.cpp.git', str(LLAMA_DIR)], check=True)

LLAMA_TAG = 'b12728'
BASE_DL = f'https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}'
for tb in [f'llama-{LLAMA_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz', f'cudart-llama-{LLAMA_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz']:
    dst = WORK_DIR / tb
    if not dst.is_file():
        print("Downloading", tb, flush=True)
        urllib.request.urlretrieve(f'{BASE_DL}/{tb}', dst)
    with tarfile.open(dst, 'r:gz') as tf:
        tf.extractall(BIN_DIR)

QUANTIZE_BIN = next(BIN_DIR.rglob('llama-quantize'))
SERVER_BIN = next(BIN_DIR.rglob('llama-server'))
QUANTIZE_BIN.chmod(0o755)
SERVER_BIN.chmod(0o755)
so_dirs = sorted({str(p.parent) for p in BIN_DIR.rglob('*.so*')})
LLAMA_ENV = dict(os.environ)
LLAMA_ENV['LD_LIBRARY_PATH'] = ':'.join(so_dirs + ([os.environ['LD_LIBRARY_PATH']] if os.environ.get('LD_LIBRARY_PATH') else []))

F16_GGUF = GGUF_DIR / 'formulalm-qwen3-1.7b-v3-f16.gguf'
Q5_GGUF = GGUF_DIR / 'formulalm-qwen3-1.7b-v3-q5_k_m.gguf'
if not F16_GGUF.is_file():
    subprocess.run(['python', str(LLAMA_DIR / 'convert_hf_to_gguf.py'), str(MERGED_DIR), '--outfile', str(F16_GGUF), '--outtype', 'f16'], check=True)
if not Q5_GGUF.is_file():
    subprocess.run([str(QUANTIZE_BIN), str(F16_GGUF), str(Q5_GGUF), 'Q5_K_M'], env=LLAMA_ENV, check=True)

h = hashlib.sha256()
with Q5_GGUF.open('rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''):
        h.update(chunk)
print(f"Exported {Q5_GGUF.name} | {Q5_GGUF.stat().st_size/(1024*1024):.2f} MB | sha256={h.hexdigest()[:16]}...")
"""
        ),
        _code(
            """# 6. Instant GPU llama-server evaluation of v3 Q5_K_M on BOTH test_real_v2 (N=50) AND SpreadsheetBench (N=56) (~90s!)
import csv, json, pathlib, requests, subprocess, time
from src.data.build_dataset import SYSTEM_PROMPT, build_user_prompt
from src.eval.executor import run_formula
from src.eval.normalize import exact_match, values_equal
from src.eval.prompt_parity import STOP_TOKENS, render_qwen3_non_thinking_prompt
from src.eval.run_eval import LlamaCppBackend, evaluate, extract_formula
from scripts.eval_external_bench import parse_expected_value

LLAMA_PORT = 18080
subprocess.run(['pkill', '-9', '-f', 'llama-server'], check=False)
time.sleep(1)

proc = subprocess.Popen(
    [str(SERVER_BIN), '-m', str(Q5_GGUF), '-ngl', '99', '-c', '4096', '--port', str(LLAMA_PORT), '--host', '127.0.0.1'],
    env=LLAMA_ENV,
    stdout=open('/tmp/llama_v3.log', 'w'),
    stderr=subprocess.STDOUT,
)

for _ in range(60):
    try:
        if requests.get(f'http://127.0.0.1:{LLAMA_PORT}/health', timeout=2).status_code == 200:
            break
    except Exception:
        pass
    time.sleep(1)
print("llama-server healthy on port", LLAMA_PORT, flush=True)

try:
    # A. Evaluate test_real_v2 (N=50)
    backend = LlamaCppBackend(base_url=f'http://127.0.0.1:{LLAMA_PORT}', model='v3-q5_k_m', use_raw_prompt=True)
    m_rv2 = evaluate(
        backend=backend,
        dataset_path='data/test_real_v2/test_real_v2.csv',
        run_name='v3_gpu_q5_k_m_real_v2',
        seed=42,
        max_tokens=96,
        few_shot=0,
        overwrite=True,
    )
    ov = m_rv2['overall']
    print(f"\\n>>> v3 Q5_K_M on test_real_v2 (N={ov['n']}): {ov['execution_accuracy']*100:.1f}% ({int(round(ov['execution_accuracy']*ov['n']))}/{ov['n']}) | exact={ov['exact_match_rate']*100:.1f}% | syntax={ov['syntax_valid_rate']*100:.1f}% (v2 Colab was 90.0%, local 86.0%)")

    # B. Evaluate frozen SpreadsheetBench Verified 400 subset (N=56)
    with open('data/external_bench/external_bench.csv', 'r', encoding='utf-8', newline='') as f:
        ext_rows = list(csv.DictReader(f))

    ext_correct = 0
    ext_syntax = 0
    ext_circ = 0
    ext_recs = []
    for row in ext_rows:
        msgs = [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': build_user_prompt(row['schema_text'], row['request'])},
        ]
        prompt = render_qwen3_non_thinking_prompt(msgs)
        r = requests.post(
            f'http://127.0.0.1:{LLAMA_PORT}/completion',
            json={'prompt': prompt, 'temperature': 0.0, 'n_predict': 96, 'seed': 42, 'stop': list(STOP_TOKENS)},
            timeout=60,
        ).json()
        raw = str(r.get('content', '')).strip()
        form = extract_formula(raw)
        res = run_formula(form, row['workbook_path'], target_cell=row['target_cell'])
        exp_val = parse_expected_value(row['expected_value'], row['expected_type'])
        syn_ok = res.error_type not in ('syntax_error', 'unsupported_function')
        ok_match = bool(res.ok and values_equal(res.value, exp_val, tol=1e-6))
        if syn_ok: ext_syntax += 1
        if ok_match: ext_correct += 1
        if res.error_message and 'circular' in res.error_message.lower(): ext_circ += 1
        ext_recs.append({
            'id': row['id'], 'reference_formula': row['reference_formula'], 'extracted_formula': form,
            'syntax_valid': syn_ok, 'exec_ok': res.ok, 'exec_correct': ok_match,
            'error_type': res.error_type, 'error_message': res.error_message,
        })

    out_ext = pathlib.Path('results/v3_gpu_external_bench')
    out_ext.mkdir(parents=True, exist_ok=True)
    (out_ext / 'predictions.jsonl').write_text('\\n'.join(json.dumps(x) for x in ext_recs) + '\\n', encoding='utf-8')
    print(f">>> v3 Q5_K_M on SpreadsheetBench (N={len(ext_rows)}): {ext_correct}/{len(ext_rows)} ({ext_correct/len(ext_rows)*100:.1f}%) | syntax={ext_syntax}/{len(ext_rows)} ({ext_syntax/len(ext_rows)*100:.1f}%) | circular_refs={ext_circ} (v2 was 12/56 = 21.4%, circular=13)")
finally:
    proc.terminate()
"""
        ),
        _code(
            """# 7. Save Q5_K_M GGUF & results (Drive if mounted, OR optional private HF staging repo for Colab extension)
import getpass, os, pathlib, shutil

DRIVE_OUT = pathlib.Path('/content/drive/MyDrive/FormulaLM/v3')
if pathlib.Path('/content/drive/MyDrive').is_dir():
    DRIVE_OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Q5_GGUF, DRIVE_OUT / Q5_GGUF.name)
    for res_name in ('train_qlora_v3', 'v3_gpu_q5_k_m_real_v2', 'v3_gpu_external_bench'):
        src_d = pathlib.Path('results') / res_name
        if src_d.is_dir():
            dst_d = DRIVE_OUT / 'results' / res_name
            if dst_d.exists():
                shutil.rmtree(dst_d)
            shutil.copytree(src_d, dst_d)
    print("Saved v3 Q5_K_M GGUF + results to Google Drive:", DRIVE_OUT)
else:
    print("Google Drive not mounted (normal in Antigravity Colab extension).")
    print("Exported GGUF is ready at:", Q5_GGUF)
    # Set UPLOAD_PRIVATE_STAGING = True ONLY if Cell 6 beat v2 and you want to pull the GGUF locally!
    UPLOAD_PRIVATE_STAGING = False
    if UPLOAD_PRIVATE_STAGING:
        from huggingface_hub import HfApi
        hf_token = os.environ.get('HF_TOKEN') or getpass.getpass('HF write token (hidden): ').strip()
        api = HfApi(token=hf_token)
        STAGING_REPO = 'abubakar56/formulalm-qwen3-1.7b-v3-staging'
        api.create_repo(STAGING_REPO, exist_ok=True, private=True, repo_type='model')
        api.upload_file(path_or_fileobj=str(Q5_GGUF), path_in_repo=Q5_GGUF.name, repo_id=STAGING_REPO)
        api.upload_folder(folder_path=str(ADAPTER_DIR), path_in_repo='adapter_v3', repo_id=STAGING_REPO)
        print("Uploaded v3 GGUF + adapter to PRIVATE staging repo:", STAGING_REPO)
"""
        ),
    ]
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
            "accelerator": "GPU",
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def main() -> int:
    out_path = REPO_ROOT / "notebooks" / "06_train_export_v3.ipynb"
    out_path.write_text(json.dumps(build_notebook(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path.relative_to(REPO_ROOT)} ({out_path.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
