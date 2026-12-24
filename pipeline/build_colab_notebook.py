"""Generate and syntax-validate the Phase 4 Google Colab notebook for SounadaConcept + Sailor2-8B-Chat."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

NOTEBOOK_PATH = Path(__file__).resolve().parent.parent / "notebooks" / "SounadaConcept_Sailor2_8B_Colab.ipynb"


def _md(source: str) -> dict[str, Any]:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.strip().splitlines()],
    }


def _code(source: str) -> dict[str, Any]:
    src = source.strip()
    # Validate Python syntax (skipping IPython magic/shell lines starting with ! or %)
    py_lines = [line for line in src.splitlines() if not line.lstrip().startswith(("!", "%"))]
    ast.parse("\n".join(py_lines))
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in src.splitlines()],
    }


def build_notebook() -> Path:
    cells = [
        _md(
            """
# SounadaConcept — Pilot Lao Fine-Tune & Anti-Thai-Creep Proof (`sail/Sailor2-8B-Chat`)

This notebook executes **Phase 4** of the **SounadaConcept** (LaoPride) initiative:
1. Auto-detects your Colab GPU (`T4 16GB`, `L4 24GB`, or `A100 40/80GB`) and tunes QLoRA hyperparameters automatically.
2. Pulls the **SounadaConcept** cleaned Lao datasets & Gold Benchmark from GitHub (`pswong661-eng/LaoPride`).
3. Runs a **BEFORE baseline evaluation** of `sail/Sailor2-8B-Chat` on the 36-item `SounadaConcept` LaoPure Benchmark.
4. Fine-tunes with **4-bit QLoRA SFT + Anti-Thai-Creep DPO** (saving checkpoints to Google Drive).
5. Runs an **AFTER evaluation** and prints the exact **Before vs. After Thai-Creep reduction** table.
6. Exports the LoRA adapter to Google Drive and optionally pushes to **Hugging Face Hub**.

> **Quick 5-Minute Smoke Test:** Change `MODEL_ID` in Cell 2 to `"sail/Sailor2-1B-Chat"` to test the entire pipeline end-to-end in ~5 minutes before running the full 8B pilot!
            """
        ),
        _code(
            """
#@title 1. Configuration, GPU Auto-Detection & Google Drive Mount
import os
import torch
from pathlib import Path

# --- User Config ---
MODEL_ID = "sail/Sailor2-8B-Chat"  # Swap to "sail/Sailor2-1B-Chat" for a 5-min smoke test
REPO_URL = "https://github.com/pswong661-eng/LaoPride.git"
HF_DATASET_REPO = ""  # Optional: e.g. "your-hf-username/SounadaConcept"
HF_MODEL_REPO = ""    # Optional: e.g. "your-hf-username/Sailor2-8B-SounadaConcept-LoRA"
INCLUDE_AOYPSK_FILTERED_SFT = True
AOYPSK_MAX_ROWS = 1000
SFT_EPOCHS = 2
DPO_EPOCHS = 2

# --- Detect GPU & Optimal Precision ---
assert torch.cuda.is_available(), "No GPU detected! In Colab, go to Runtime -> Change runtime type -> T4 / L4 / A100 GPU."
gpu_name = torch.cuda.get_device_name(0)
vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 1)
USE_BF16 = torch.cuda.is_bf16_supported()
MAX_SEQ_LEN = 1024 if vram_gb < 20 else 2048
BATCH_SIZE = 1 if vram_gb < 20 else 2
GRAD_ACCUM = 8 if vram_gb < 20 else 4

print(f"GPU: {gpu_name} ({vram_gb} GB VRAM) | bf16={USE_BF16} | max_seq_len={MAX_SEQ_LEN} | batch={BATCH_SIZE}x{GRAD_ACCUM}")

# Mount Google Drive for persistent checkpoints
try:
    from google.colab import drive
    drive.mount("/content/drive")
    DRIVE_OUT = Path("/content/drive/MyDrive/SounadaConcept_Pilot")
except ImportError:
    DRIVE_OUT = Path("./SounadaConcept_Pilot")
DRIVE_OUT.mkdir(parents=True, exist_ok=True)
print(f"Checkpoints & reports will be saved to: {DRIVE_OUT}")
            """
        ),
        _code(
            """
#@title 2. Install Dependencies (Transformers, TRL, PEFT, BitsAndBytes)
!pip install -q -U "transformers>=4.46.3" "trl>=0.12.0" "peft>=0.13.0" "bitsandbytes>=0.44.0" "accelerate>=1.0.0" "datasets>=2.20.0" "huggingface_hub>=0.24.0" "pyarrow>=16.0.0"
            """
        ),
        _code(
            """
#@title 3. Pull SounadaConcept Repo & Prepare Clean Training/Eval Splits
import json
import subprocess
import sys

REPO_DIR = Path("/content/LaoPride")
if REPO_DIR.exists():
    subprocess.run(["git", "-C", str(REPO_DIR), "pull", "--ff-only"], check=True)
else:
    subprocess.run(["git", "clone", REPO_URL, str(REPO_DIR)], check=True)

if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

BENCH_PATH = REPO_DIR / "data/sounadaconcept/benchmark_v0.1.jsonl"
DPO_PATH = REPO_DIR / "data/sounadaconcept/dpo_v0.1.jsonl"
SFT_NATIVE_PATH = REPO_DIR / "data/sounadaconcept/sft_native_v0.1.jsonl"

sft_records = [json.loads(line) for line in SFT_NATIVE_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]

if INCLUDE_AOYPSK_FILTERED_SFT:
    filtered_out = DRIVE_OUT / "aoypsk_sft_clean.jsonl"
    filtered_rep = DRIVE_OUT / "aoypsk_sft_clean_report.json"
    subprocess.run(
        [
            sys.executable, "-m", "pipeline.run_pipeline",
            "--hf-preset", "aoypsk-lao-pairs",
            "--max-rows", str(AOYPSK_MAX_ROWS),
            "--exclude-synthetic-continuations",
            "--preserve-sft-messages",
            "--output", str(filtered_out),
            "--report", str(filtered_rep),
        ],
        cwd=str(REPO_DIR),
        check=True,
    )
    extra = [json.loads(line) for line in filtered_out.read_text(encoding="utf-8").splitlines() if line.strip()]
    sft_records.extend([{"messages": r["messages"]} for r in extra if "messages" in r])

dpo_records = [json.loads(line) for line in DPO_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
bench_records = [json.loads(line) for line in BENCH_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]

print(f"Loaded SounadaConcept v0.1 -> SFT: {len(sft_records)} | DPO: {len(dpo_records)} | Gold Benchmark: {len(bench_records)}")
            """
        ),
        _code(
            """
#@title 4. Load Sailor2-8B-Chat in 4-bit QLoRA
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16 if USE_BF16 else torch.float16,
)

tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=False)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
tokenizer.padding_side = "right"

model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    quantization_config=bnb_config,
    device_map="auto",
    torch_dtype=torch.bfloat16 if USE_BF16 else torch.float16,
)
model.config.use_cache = False
print(f"Loaded {MODEL_ID} successfully!")
            """
        ),
        _code(
            """
#@title 5. Helper: Run SounadaConcept Gold Benchmark Evaluation
from evaluation.score_benchmark import score_predictions

LAO_SYSTEM_PROMPT = (
    "ເຈົ້າແມ່ນຜູ້ຊ່ວຍ AI ທີ່ຊ່ຽວຊານພາສາລາວມາດຕະຖານ. "
    "ຈົ່ງຕອບຄຳຖາມເປັນພາສາລາວທີ່ຖືກຕ້ອງ, ເປັນທຳມະຊາດ ແລະ ບໍ່ໃຊ້ຄຳສັບ ຫຼື ຕົວອັກສອນພາສາໄທປົນ."
)

def evaluate_on_sounadaconcept(eval_model, model_label: str, max_new_tokens: int = 160):
    eval_model.eval()
    preds = {}
    for item in bench_records:
        messages = [
            {"role": "system", "content": LAO_SYSTEM_PROMPT},
            {"role": "user", "content": item["prompt"]},
        ]
        prompt_text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer([prompt_text], return_tensors="pt").to(eval_model.device)
        with torch.no_grad():
            out = eval_model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
            )
        gen = tokenizer.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True).strip()
        preds[item["id"]] = gen
    report = score_predictions(bench_records, preds, model_name=model_label)
    return report, preds

baseline_report, baseline_preds = evaluate_on_sounadaconcept(model, f"{MODEL_ID} (BASE)")
(DRIVE_OUT / "eval_before.json").write_text(json.dumps(baseline_report, ensure_ascii=False, indent=2), encoding="utf-8")
print("=== BEFORE FINE-TUNING (BASELINE) ===")
print(json.dumps({k: v for k, v in baseline_report.items() if k != "items"}, ensure_ascii=False, indent=2))
            """
        ),
        _code(
            """
#@title 6. Stage 1: QLoRA SFT on SounadaConcept Clean Lao Data
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTConfig, SFTTrainer

model = prepare_model_for_kbit_training(model)
lora_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
)
model = get_peft_model(model, lora_config)
model.print_trainable_parameters()

def format_sft(example):
    msgs = [{"role": "system", "content": LAO_SYSTEM_PROMPT}] + example["messages"]
    return {"text": tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False)}

sft_ds = Dataset.from_list(sft_records).map(format_sft)

sft_args = SFTConfig(
    output_dir=str(DRIVE_OUT / "checkpoints_sft"),
    num_train_epochs=SFT_EPOCHS,
    per_device_train_batch_size=BATCH_SIZE,
    gradient_accumulation_steps=GRAD_ACCUM,
    learning_rate=2e-4,
    lr_scheduler_type="cosine",
    warmup_ratio=0.05,
    logging_steps=10,
    save_strategy="epoch",
    bf16=USE_BF16,
    fp16=not USE_BF16,
    gradient_checkpointing=True,
    optim="paged_adamw_8bit",
    max_seq_length=MAX_SEQ_LEN,
    dataset_text_field="text",
    report_to="none",
)

sft_trainer = SFTTrainer(
    model=model,
    args=sft_args,
    train_dataset=sft_ds,
    processing_class=tokenizer,
)
sft_trainer.train()
sft_trainer.save_model(str(DRIVE_OUT / "sounadaconcept_sft_lora"))
print("Stage 1 SFT complete!")
            """
        ),
        _code(
            """
#@title 7. Stage 2: Anti-Thai-Creep DPO Preference Alignment
from trl import DPOConfig, DPOTrainer

dpo_ds = Dataset.from_list([
    {
        "prompt": tokenizer.apply_chat_template(
            [{"role": "system", "content": LAO_SYSTEM_PROMPT}, {"role": "user", "content": r["prompt"]}],
            tokenize=False,
            add_generation_prompt=True,
        ),
        "chosen": r["chosen"] + tokenizer.eos_token,
        "rejected": r["rejected"] + tokenizer.eos_token,
    }
    for r in dpo_records
])

dpo_args = DPOConfig(
    output_dir=str(DRIVE_OUT / "checkpoints_dpo"),
    num_train_epochs=DPO_EPOCHS,
    per_device_train_batch_size=1,
    gradient_accumulation_steps=4,
    learning_rate=5e-5,
    beta=0.1,
    logging_steps=5,
    save_strategy="epoch",
    bf16=USE_BF16,
    fp16=not USE_BF16,
    gradient_checkpointing=True,
    optim="paged_adamw_8bit",
    max_length=MAX_SEQ_LEN,
    max_prompt_length=MAX_SEQ_LEN // 2,
    report_to="none",
)

dpo_trainer = DPOTrainer(
    model=model,
    ref_model=None,
    args=dpo_args,
    train_dataset=dpo_ds,
    processing_class=tokenizer,
)
dpo_trainer.train()
FINAL_ADAPTER_DIR = DRIVE_OUT / "sounadaconcept_final_lora"
dpo_trainer.save_model(str(FINAL_ADAPTER_DIR))
tokenizer.save_pretrained(str(FINAL_ADAPTER_DIR))
print(f"Stage 2 Anti-Thai-Creep DPO complete! Saved adapter to {FINAL_ADAPTER_DIR}")
            """
        ),
        _code(
            r"""
#@title 8. AFTER Evaluation & Before-vs-After Proof Table
after_report, after_preds = evaluate_on_sounadaconcept(model, f"{MODEL_ID} + SounadaConcept (SFT+DPO)")
(DRIVE_OUT / "eval_after.json").write_text(json.dumps(after_report, ensure_ascii=False, indent=2), encoding="utf-8")

print("=== SOUNADACONCEPT PILOT PROOF: BEFORE vs AFTER ===")
metrics = [
    ("SounadaConcept Pure-Lao Score (0-100)", "sounada_pure_lao_score"),
    ("Pure-Lao Pass Rate", "pure_lao_pass_rate"),
    ("Thai-Creep Rate (lower is better)", "thai_creep_rate"),
    ("Direct Thai Script Rate (lower is better)", "direct_thai_script_rate"),
    ("Expected Lao Term Recall", "avg_expected_lao_term_recall"),
]
for label, key in metrics:
    b_val = baseline_report[key]
    a_val = after_report[key]
    delta = round(a_val - b_val, 4)
    print(f"{label:42s} | Before: {b_val:<8} | After: {a_val:<8} | Delta: {delta:+}")

print("\n=== SAMPLE SIDE-BY-SIDE LAO GENERATIONS ===")
for item in bench_records[:5]:
    iid = item["id"]
    print(f"\n[{iid}] Prompt: {item['prompt']}")
    print(f"  BEFORE: {baseline_preds.get(iid, '')}")
    print(f"  AFTER : {after_preds.get(iid, '')}")
            """
        ),
        _code(
            """
#@title 9. Optional: Push Fine-Tuned LoRA Adapter to Hugging Face Hub
from huggingface_hub import login

if HF_MODEL_REPO:
    login()  # Enter your Hugging Face write token
    model.push_to_hub(HF_MODEL_REPO)
    tokenizer.push_to_hub(HF_MODEL_REPO)
    print(f"Pushed adapter to https://huggingface.co/{HF_MODEL_REPO}")
else:
    print("Set HF_MODEL_REPO in Cell 1 to push your fine-tuned LoRA adapter to Hugging Face Hub.")
            """
        ),
    ]

    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.10.0"},
            "accelerator": "GPU",
            "colab": {"gpuType": "T4", "provenance": []},
        },
        "cells": cells,
    }

    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    NOTEBOOK_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return NOTEBOOK_PATH


if __name__ == "__main__":
    out = build_notebook()
    print(f"Built & syntax-validated Colab notebook: {out}")
