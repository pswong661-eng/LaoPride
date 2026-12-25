---
pretty_name: SounadaConcept
language:
  - lo
license: cc-by-4.0
task_categories:
  - text-generation
  - question-answering
  - text-classification
tags:
  - lao
  - southeast-asia
  - anti-thai-creep
  - dpo
  - sft
  - benchmark
  - low-resource
configs:
  - config_name: dpo
    data_files:
      - split: train
        path: data/dpo/train-*.parquet
  - config_name: benchmark
    data_files:
      - split: test
        path: data/benchmark/test-*.parquet
  - config_name: sft_native
    data_files:
      - split: train
        path: data/sft_native/train-*.parquet
  - config_name: sft_filtered
    data_files:
      - split: train
        path: data/sft_filtered/train-*.parquet
---

# SounadaConcept — Native Lao Language Dataset & Anti-Thai-Creep Benchmark (v0.3)

**SounadaConcept** is a **100% `CC-BY-4.0`** open Lao language dataset and evaluation benchmark designed to eliminate **Thai-language creep** (Thai script mixing, transliterated Thai polite particles, Thai vocabulary substitutions, and Thai orthography calques) in frontier and open-weight LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma).

> **Strict License Hygiene:** Every file in this repository is strictly **`CC-BY-4.0`** (zero ShareAlike / `CC-BY-SA` data). Our cleaned Lao Wikipedia pre-training corpus (`CC-BY-SA-4.0`) is published separately in [`pswong661/SounadaConcept-Wiki`](https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki).

## Dataset Configs (100% `CC-BY-4.0`)

| Config | Split | Rows | License | Native QA | Purpose |
| :--- | :--- | ---: | :--- | :--- | :--- |
| `dpo` | `train` | 48 | `CC-BY-4.0` | **100% native-verified** | Anti-Thai-Creep preference pairs (`prompt`, `chosen`, `rejected`) |
| `benchmark` | `test` | 36 | `CC-BY-4.0` | **100% native-verified** | Gold LaoPure Evaluation Benchmark (6 categories; never use in training) |
| `sft_native` | `train` | 48 | `CC-BY-4.0` | **100% native-verified** | Pure native Lao chat pairs (`messages` format) |
| `sft_filtered` | `train` | 1191 | `CC-BY-4.0` | Automated QA | Cleaned Lao SFT derived from `AOYPSK/lao_pairs_final` (`CC-BY-4.0`; mid-syllable cutoffs, synthetic splits, and Thai creep removed) |

## Quick Usage

```python
from datasets import load_dataset

# Load Anti-Thai-Creep DPO preference pairs (48 native-verified pairs)
dpo = load_dataset("pswong661/SounadaConcept", "dpo", split="train")

# Load Gold LaoPure Evaluation Benchmark (36 native-verified items)
bench = load_dataset("pswong661/SounadaConcept", "benchmark", split="test")

# Load Cleaned SFT Chat Pairs
sft = load_dataset("pswong661/SounadaConcept", "sft_filtered", split="train")
```

## Automated Quality & Native Lao Verification (v0.3)

All splits were processed through the open-source **LaoPride / SounadaConcept** pipeline (`https://github.com/pswong661-eng/LaoPride`):
- **100% Native Lao Verification on Core Splits:** All `48/48` **`dpo`**, `48/48` **`sft_native`**, and `36/36` **`benchmark`** rows have been reviewed and signed off by a native Lao speaker (`verified_by_native: true`, 0 Thai script chars, 0.0 Thai-creep score, 0 train/test prompt overlap).
- **Filtered SFT (`sft_filtered`, 2,000 raw → 1191 kept):** Removed **663 synthetic continuation splits**, **215 mid-syllable Lao cutoffs**, **168 too-short rows**, and Thai-creep rows. Average Lao script ratio: **95.28%**.
- **Gold Benchmark Self-Test:** **100% Pure-Lao Pass Rate**, **0.0% Thai-Creep Rate**.

## Pilot Fine-Tuning Proof (`sail/Sailor2-8B-Chat` on Google Colab)

Fine-tuning [`sail/Sailor2-8B-Chat`](https://huggingface.co/sail/Sailor2-8B-Chat) (Apache-2.0) with 4-bit QLoRA **SFT + Anti-Thai-Creep DPO** on **SounadaConcept** achieved a **75% relative reduction in Thai-language creep** and **eliminated direct Thai script leakage** on the 36-item LaoPure Benchmark:

| Metric | Base `Sailor2-8B-Chat` | `+ SounadaConcept (SFT+DPO)` | Change |
| :--- | ---: | ---: | ---: |
| **SounadaConcept Pure-Lao Score (0–100)** | 82.44 | **88.02** | **+5.58** |
| **Pure-Lao Pass Rate** | 88.89% (32/36) | **97.22% (35/36)** | **+8.33%** |
| **Thai-Creep Rate** *(lower is better)* | 11.11% (4/36) | **2.78% (1/36)** | **-75% relative** |
| **Direct Thai Script Rate** *(lower is better)* | 2.78% (3 Thai chars) | **0.00% (0 Thai chars)** | **Eliminated** |
| **Avg Lao Script Ratio** | 95.02% | **98.95%** | **+3.93%** |

Notable qualitative fixes:
- Eliminated Thai **`ສົງການ`** (*Songkran*) creep on Lao New Year prompts → natural **`ບຸນປີໃໝ່ລາວ`**.
- Eliminated mid-word Thai script leakage (`ຍ່ອຍສลายໄດ້` → pure Lao script).

## Companion Corpus (`CC-BY-SA-4.0`)
- Cleaned Lao Wikipedia (`1,747` articles, 0 Thai script chars, 96.37% avg Lao ratio): [`pswong661/SounadaConcept-Wiki`](https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki)

## Citation

```bibtex
@dataset{sounadaconcept_2026,
  title     = {SounadaConcept: Open Native Lao Language Dataset and Anti-Thai-Creep Benchmark},
  author    = {SounadaConcept / LaoPride Contributors},
  year      = {2026},
  url       = {https://github.com/pswong661-eng/LaoPride}
}
```
