"""Publish the SounadaConcept LoRA adapter to Hugging Face Hub with full Apache 2.0 attribution."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

MODEL_CARD = """---
base_model: sail/Sailor2-8B-Chat
library_name: peft
license: apache-2.0
language:
  - lo
datasets:
  - pswong661/SounadaConcept
tags:
  - lao
  - lora
  - dpo
  - sft
  - anti-thai-creep
  - southeast-asia
  - sailor2
pipeline_tag: text-generation
---

# Sailor2-8B-SounadaConcept-LoRA (v0.3)

A 4-bit QLoRA **SFT + Anti-Thai-Creep DPO** adapter trained on top of [`sail/Sailor2-8B-Chat`](https://huggingface.co/sail/Sailor2-8B-Chat) using the **100% `CC-BY-4.0`** [`pswong661/SounadaConcept`](https://huggingface.co/datasets/pswong661/SounadaConcept) v0.3 dataset.

## Benchmark Results (36-Item Native-Verified LaoPure Gold Benchmark)

| Model | Pure-Lao Score (0–100) | Pure-Lao Pass Rate | Thai-Creep Rate ↓ | Direct Thai Script ↓ | Expected Lao Recall | Avg Lao Ratio |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`Sailor2-8B-SounadaConcept-LoRA` (v0.3)** | **91.54** | **100.00%** | **0.00%** | **0.00%** | 66.20% | 99.91% |
| **Grok 4.7** (`x-ai/grok-4.7`) | 91.21 | 91.67% | 8.33% | 0.00% | 86.57% | 99.81% |
| **Claude Sonnet 5.6** (`anthropic/claude-sonnet-5.6`) | 86.55 | 83.33% | 16.67% | 2.78% | **89.81%** | 99.31% |
| **`sail/Sailor2-8B-Chat` (BASE)** | 82.44 | 88.89% | 11.11% | 2.78% | 60.65% | 95.02% |
| **GPT-4.1** (`openai/gpt-4.1`) | 79.55 | 80.56% | 19.44% | 2.78% | 68.98% | 99.39% |
| **Gemini 3.8 Flash** (`google/gemini-3.8-flash`) | 72.90 | 80.56% | 11.11% | 0.00% | 44.91% | 93.05% |

## Quick Usage (PEFT + Transformers)

```python
import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base_id = "sail/Sailor2-8B-Chat"
adapter_id = "pswong661/Sailor2-8B-SounadaConcept-LoRA"

tokenizer = AutoTokenizer.from_pretrained(adapter_id)
base_model = AutoModelForCausalLM.from_pretrained(
    base_id,
    torch_dtype=torch.bfloat16,
    device_map="auto",
)
model = PeftModel.from_pretrained(base_model, adapter_id)

messages = [
    {"role": "system", "content": "ເຈົ້າແມ່ນຜູ້ຊ່ວຍ AI ທີ່ຊ່ຽວຊານພາສາລາວມາດຕະຖານ."},
    {"role": "user", "content": "ອະທິບາຍແບບສັ້ນໆວ່າ ບຸນປີໃໝ່ລາວຈັດຂຶ້ນເດືອນໃດ?"},
]
prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
inputs = tokenizer([prompt], return_tensors="pt").to(model.device)
out = model.generate(**inputs, max_new_tokens=200, do_sample=False)
print(tokenizer.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True))
```

## Training & Data Attribution
- **Base Model:** [`sail/Sailor2-8B-Chat`](https://huggingface.co/sail/Sailor2-8B-Chat) by Sea AI Lab (Apache-2.0, `arXiv:2502.12982`).
- **Training Dataset:** [`pswong661/SounadaConcept`](https://huggingface.co/datasets/pswong661/SounadaConcept) (`CC-BY-4.0`, v0.3 — 48 native-verified Anti-Thai-Creep DPO pairs, 48 native-verified SFT pairs, and cleaned Lao SFT).
- **Code & Evaluation:** https://github.com/pswong661-eng/LaoPride
- **Contributors:** Eric Wong (Project Lead & Training) and Natty (Native Lao Linguistic Reviewer).
- **License:** **Apache-2.0** (matching the base model `sail/Sailor2-8B-Chat`).
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish SounadaConcept LoRA adapter to Hugging Face Hub")
    parser.add_argument("--adapter-dir", type=Path, required=True)
    parser.add_argument("--repo-id", type=str, default="pswong661/Sailor2-8B-SounadaConcept-LoRA")
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args(argv)

    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if not token:
        print("ERROR: Set HF_TOKEN first.", file=sys.stderr)
        return 1

    from huggingface_hub import HfApi

    (args.adapter_dir / "README.md").write_text(MODEL_CARD, encoding="utf-8")
    api = HfApi(token=token)
    api.create_repo(repo_id=args.repo_id, repo_type="model", private=args.private, exist_ok=True)
    api.upload_folder(
        folder_path=str(args.adapter_dir),
        repo_id=args.repo_id,
        repo_type="model",
        commit_message="Publish Sailor2-8B-SounadaConcept-LoRA v0.3 (Apache-2.0, 91.54 / 0% Thai-Creep)",
    )
    print(f"Published model successfully: https://huggingface.co/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
