---
pretty_name: SounadaConcept-Wiki
language:
  - lo
license: cc-by-sa-4.0
task_categories:
  - text-generation
tags:
  - lao
  - wikipedia
  - southeast-asia
  - anti-thai-creep
  - low-resource
configs:
  - config_name: corpus_wiki
    data_files:
      - split: train
        path: data/corpus_wiki/train-*.parquet
---

# SounadaConcept-Wiki — Cleaned Lao Wikipedia Corpus (`CC-BY-SA-4.0`)

Companion pre-training corpus to [**`pswong661/SounadaConcept`**](https://huggingface.co/datasets/pswong661/SounadaConcept) (which is kept 100% pure `CC-BY-4.0` for maximum commercial-lab compatibility).

## Cleaning Summary (`wikimedia/wikipedia:20231101.lo`)
- **Rows:** `1747` cleaned articles (from 2,000 raw Lao Wikipedia articles)
- **Removed:** **15,419 raw Thai script characters** across 72 articles, plus Thai orthography calques (`ສັມພັນ`, `ສັມພາດ`, `ສັມມະນາ`), duplicates, mid-syllable cutoffs, and spam
- **Quality:** **96.37% average Lao script ratio**, **0 Thai script characters**

## Quick Usage

```python
from datasets import load_dataset

wiki = load_dataset("pswong661/SounadaConcept-Wiki", "corpus_wiki", split="train")
```
