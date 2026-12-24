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
  - config_name: corpus_wiki
    data_files:
      - split: train
        path: data/corpus_wiki/train-*.parquet
---

# SounadaConcept — Native Lao Language Dataset & Anti-Thai-Creep Benchmark (v0.1)

**SounadaConcept** is an open Lao language dataset and evaluation benchmark designed to eliminate **Thai-language creep** (Thai script mixing, transliterated Thai polite particles, Thai vocabulary substitutions, and Thai orthography calques) in frontier and open-weight LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma).

## Dataset Configs & License Separation

To maximize adoption by both open-source and commercial AI labs, `CC-BY-4.0` splits are strictly separated from `CC-BY-SA-4.0` Wikipedia splits:

| Config | Split | Rows | License | Purpose |
| :--- | :--- | ---: | :--- | :--- |
| `dpo` | `train` | 24 | `CC-BY-4.0` | Anti-Thai-Creep preference pairs (`prompt`, `chosen`, `rejected`) |
| `benchmark` | `test` | 36 | `CC-BY-4.0` | Gold LaoPure Evaluation Benchmark (6 categories; never use in training) |
| `sft_native` | `train` | 24 | `CC-BY-4.0` | Pure native Lao chat pairs (`messages` format) |
| `sft_filtered` | `train` | 1191 | `CC-BY-4.0` | Cleaned Lao SFT derived from `AOYPSK/lao_pairs_final` (mid-syllable cutoffs, synthetic splits, and Thai creep removed) |
| `corpus_wiki` | `train` | 1747 | `CC-BY-SA-4.0` | Cleaned Lao Wikipedia (`wikimedia/wikipedia:20231101.lo`, 0 Thai script chars, 96.37% avg Lao script ratio) |

## Quick Usage

```python
from datasets import load_dataset

# Load Anti-Thai-Creep DPO preference pairs
dpo = load_dataset("<YOUR_HF_USERNAME>/SounadaConcept", "dpo", split="train")

# Load Gold LaoPure Evaluation Benchmark
bench = load_dataset("<YOUR_HF_USERNAME>/SounadaConcept", "benchmark", split="test")

# Load Cleaned SFT Chat Pairs
sft = load_dataset("<YOUR_HF_USERNAME>/SounadaConcept", "sft_filtered", split="train")
```

## Automated Quality & Anti-Thai-Creep Pipeline Results (v0.1)

All splits were processed through the open-source **LaoPride / SounadaConcept** pipeline (`https://github.com/pswong661-eng/LaoPride`):
- **Lao Wikipedia (`corpus_wiki`, 2,000 raw → 1747 kept):** Removed **15,419 raw Thai script characters** across 72 articles, plus Thai orthography calques (`ສັມພັນ`, `ສັມພາດ`, `ສັມມະນາ`), duplicates, and spam. Average Lao script ratio: **96.37%**.
- **Filtered SFT (`sft_filtered`, 2,000 raw → 1191 kept):** Removed **663 synthetic continuation splits**, **215 mid-syllable Lao cutoffs**, **168 too-short rows**, and Thai-creep rows. Average Lao script ratio: **95.28%**.
- **Gold Benchmark Self-Test:** **100% Pure-Lao Pass Rate**, **0.0% Thai-Creep Rate**, **99.95% avg Lao script ratio**.

## Citation

```bibtex
@dataset{sounadaconcept_2026,
  title     = {SounadaConcept: Open Native Lao Language Dataset and Anti-Thai-Creep Benchmark},
  author    = {SounadaConcept / LaoPride Contributors},
  year      = {2026},
  url       = {https://github.com/pswong661-eng/LaoPride}
}
```
