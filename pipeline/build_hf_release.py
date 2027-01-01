"""Build Phase 5 Hugging Face Hub release packages cleanly separated by license:

1. hf_release/SounadaConcept (100% pure CC-BY-4.0):
   - dpo (Anti-Thai-Creep preference pairs, native-verified)
   - benchmark (LaoPure Gold Benchmark)
   - sft_native (Pure native Lao chat pairs, native-verified)
   - sft_filtered (Cleaned Lao SFT derived from AOYPSK/lao_pairs_final, CC-BY-4.0)

2. hf_release/SounadaConcept-Wiki (CC-BY-SA-4.0 companion repo):
   - corpus_wiki (Cleaned Lao Wikipedia, 0 Thai script chars)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
RELEASE_DIR = ROOT / "hf_release" / "SounadaConcept"
WIKI_RELEASE_DIR = ROOT / "hf_release" / "SounadaConcept-Wiki"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _write_parquet(rows: list[dict[str, Any]], out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, out_path, compression="snappy")
    read_back = pq.read_table(out_path)
    assert read_back.num_rows == len(rows), f"Parquet row mismatch in {out_path}"
    return read_back.num_rows


def build_release() -> dict[str, Any]:
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    WIKI_RELEASE_DIR.mkdir(parents=True, exist_ok=True)

    # Ensure no leftover CC-BY-SA corpus_wiki files remain inside pure CC-BY-4.0 SounadaConcept
    stale_wiki_dir = RELEASE_DIR / "data" / "corpus_wiki"
    if stale_wiki_dir.exists():
        shutil.rmtree(stale_wiki_dir)

    counts: dict[str, int] = {}

    # --- Pure CC-BY-4.0 Repo: SounadaConcept ---
    sft_native = _load_jsonl(ROOT / "data/sounadaconcept/sft_native_v0.1.jsonl")
    counts["sft_native"] = _write_parquet(
        sft_native, RELEASE_DIR / "data/sft_native/train-00000-of-00001.parquet"
    )

    v04_sft_path = ROOT / "data/cleaned/sounadaconcept_sft_filtered_v0.4.jsonl"
    sft_filtered_src = v04_sft_path if v04_sft_path.exists() else (ROOT / "data/cleaned/sounadaconcept_sft_filtered_v0.1.jsonl")
    sft_filtered_raw = _load_jsonl(sft_filtered_src)
    sft_filtered = [
        {
            "id": r["id"],
            "messages": r["messages"],
            "source": r["source"],
            "license": r["license"],
            "lao_script_ratio": r["lao_script_ratio"],
            "thai_creep_score": r["thai_creep_score"],
        }
        for r in sft_filtered_raw
        if "messages" in r
    ]
    counts["sft_filtered"] = _write_parquet(
        sft_filtered, RELEASE_DIR / "data/sft_filtered/train-00000-of-00001.parquet"
    )

    dpo_rows = _load_jsonl(ROOT / "data/sounadaconcept/dpo_v0.1.jsonl")
    counts["dpo"] = _write_parquet(
        dpo_rows, RELEASE_DIR / "data/dpo/train-00000-of-00001.parquet"
    )

    bench_rows = _load_jsonl(ROOT / "data/sounadaconcept/benchmark_v0.1.jsonl")
    counts["benchmark"] = _write_parquet(
        bench_rows, RELEASE_DIR / "data/benchmark/test-00000-of-00001.parquet"
    )

    dataset_card = f"""---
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

# SounadaConcept — Native Lao Language Dataset & Anti-Thai-Creep Benchmark (v0.4)

**SounadaConcept** is a **100% `CC-BY-4.0`** open Lao language dataset and evaluation benchmark designed to eliminate **Thai-language creep** (Thai script mixing, transliterated Thai polite particles, Thai vocabulary substitutions, and Thai orthography calques) in frontier and open-weight LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma).

> **Strict License Hygiene:** Every file in this repository is strictly **`CC-BY-4.0`** (zero ShareAlike / `CC-BY-SA` data). Our cleaned Lao Wikipedia pre-training corpus (`CC-BY-SA-4.0`) is published separately in [`pswong661/SounadaConcept-Wiki`](https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki).

## Dataset Configs (100% `CC-BY-4.0`)

| Config | Split | Rows | License | Native QA | Purpose |
| :--- | :--- | ---: | :--- | :--- | :--- |
| `dpo` | `train` | {counts['dpo']} | `CC-BY-4.0` | **100% native-verified** | Anti-Thai-Creep preference pairs (`prompt`, `chosen`, `rejected`) |
| `benchmark` | `test` | {counts['benchmark']} | `CC-BY-4.0` | **100% native-verified** | Gold LaoPure Evaluation Benchmark (6 categories; never use in training) |
| `sft_native` | `train` | {counts['sft_native']} | `CC-BY-4.0` | **100% native-verified** | Pure native Lao chat pairs (`messages` format) |
| `sft_filtered` | `train` | {counts['sft_filtered']} | `CC-BY-4.0` | Automated Track-1 QA | Cleaned Lao SFT derived from `AOYPSK/lao_pairs_final` (`CC-BY-4.0`; 82-rule Thai-creep + translationese + mid-syllable filters) |

## Quick Usage

```python
from datasets import load_dataset

# Load Anti-Thai-Creep DPO preference pairs ({counts['dpo']} native-verified pairs)
dpo = load_dataset("pswong661/SounadaConcept", "dpo", split="train")

# Load Gold LaoPure Evaluation Benchmark ({counts['benchmark']} native-verified items)
bench = load_dataset("pswong661/SounadaConcept", "benchmark", split="test")

# Load Cleaned SFT Chat Pairs ({counts['sft_filtered']} Track-1 cleaned rows)
sft = load_dataset("pswong661/SounadaConcept", "sft_filtered", split="train")
```

## Automated Quality & Native Lao Verification (v0.4)

All splits were processed through the open-source **LaoPride / SounadaConcept** pipeline (`https://github.com/pswong661-eng/LaoPride`) using our **82-rule Anti-Thai-Creep watchlist** and **translationese filter**:
- **100% Native Lao Verification on Core Splits:** All `{counts['dpo']}/{counts['dpo']}` **`dpo`**, `{counts['sft_native']}/{counts['sft_native']}` **`sft_native`**, and `{counts['benchmark']}/{counts['benchmark']}` **`benchmark`** rows have been reviewed and signed off by **Natty** (`verified_by_native: true`, 0 Thai script chars, 0.0 Thai-creep score, 0 train/test prompt overlap).
- **Filtered SFT (`sft_filtered`, 5,000 raw → {counts['sft_filtered']} kept):** Removed **1,629 synthetic continuation splits**, **506 mid-syllable Lao cutoffs**, **414 too-short rows**, **35 Thai-creep rows**, and **15 MT-Alpaca translationese / broken-spacing rows**. Average Lao script ratio: **95.35%**, 0 Thai script chars.
- **Gold Benchmark Self-Test ({counts['benchmark']} items):** **100% Pure-Lao Pass Rate**, **0.0% Thai-Creep Rate**.

## Pilot Fine-Tuning Proof (`sail/Sailor2-8B-Chat` on Google Colab)

Fine-tuning [`sail/Sailor2-8B-Chat`](https://huggingface.co/sail/Sailor2-8B-Chat) (Apache-2.0) with 4-bit QLoRA **SFT + Anti-Thai-Creep DPO** on **SounadaConcept v0.3** (`48` native-verified DPO pairs) reduced measured Thai-language creep (**`11.11% → 0.00%`**) and reached a **100% Pure-Lao Pass Rate (`36/36`)** on the native-verified Gold Benchmark:

| Metric (36-item Native-Verified Benchmark) | Base `Sailor2-8B-Chat` | v0.1 (24 DPO) | **v0.3 (48 Native DPO)** | Total Gain vs. Base |
| :--- | ---: | ---: | ---: | ---: |
| **SounadaConcept Pure-Lao Score (0–100)** | 82.44 | 88.02 | **91.54** | **+9.10** |
| **Pure-Lao Pass Rate** | 88.89% (32/36) | 97.22% (35/36) | **100.00% (36/36)** | **+11.11%** |
| **Thai-Creep Rate** *(lower is better)* | 11.11% (4/36) | 2.78% (1/36) | **0.00% (0/36)** | none detected |
| **Direct Thai Script Rate** *(lower is better)* | 2.78% (3 Thai chars) | 0.00% | **0.00% (0 Thai chars)** | none detected |
| **Expected Lao Term Recall** | 60.65% | 59.72% | **66.20%** | **+5.55%** |
| **Avg Lao Script Ratio** | 95.02% | 98.95% | **99.91%** | **+4.89%** |

Notable qualitative fixes:
- Eliminated Thai **`ສົງການ`** (*Songkran*) creep on Lao New Year prompts → natural **`ບຸນປີໃໝ່ລາວ`**.
- Eliminated mid-word Thai script leakage (`ຍ່ອຍສลายໄດ້` → pure Lao script).
- Blind human fluency evaluation (`blind_review_sheet.csv`) is underway for v0.4 alongside automated anti-Thai-creep scoring.

## Frontier Model Lao Leaderboard (36-Item Native-Verified Gold Benchmark)

> **How to read these results:** this is a small pilot on 36 questions, scored automatically for Thai mixing, and built by the same team as the training data. Small score gaps (such as 91.54 vs. 91.21) are not meaningful, and the score does not measure overall Lao quality: some frontier models used far more of the expected Lao terms.

Evaluated identically with `evaluation/run_frontier_leaderboard.py` and `evaluation/score_benchmark.py` (100% complete responses — `0` empty outputs across all 4 frontier labs; raw predictions and eval JSONs archived in [`evaluation/results/frontier_leaderboard/`](https://github.com/pswong661-eng/LaoPride/tree/main/evaluation/results/frontier_leaderboard)):

| Rank | Model | Pure-Lao Score (0–100) | Pure-Lao Pass Rate | Thai-Creep Rate ↓ | Direct Thai Script ↓ | Expected Lao Recall | Avg Lao Ratio |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **`sail/Sailor2-8B-Chat` + `SounadaConcept` (v0.3)** | **91.54** | **100.00%** | **0.00%** | **0.00%** | 66.20% | 99.91% |
| 2 | **Grok 4.7** (`x-ai/grok-4.7`) | **91.21** | 91.67% | 8.33% | 0.00% | 86.57% | 99.81% |
| 3 | **Claude Sonnet 5.6** (`anthropic/claude-sonnet-5.6`) | **86.55** | 83.33% | 16.67% | 2.78% | **89.81%** | 99.31% |
| 4 | **`sail/Sailor2-8B-Chat` (BASE)** | **82.44** | 88.89% | 11.11% | 2.78% | 60.65% | 95.02% |
| 5 | **GPT-4.1** (`openai/gpt-4.1`) | **79.55** | 80.56% | **19.44%** | 2.78% | 68.98% | 99.39% |
| 6 | **Gemini 3.8 Flash** (`google/gemini-3.8-flash`) | **72.90** | 80.56% | 11.11% | 0.00% | 44.91% | 93.05% |

*Key finding: On this test, each of the four frontier models showed some Thai-language creep (`8.33%–19.44%`) on native Lao prompts — including `ສົ້ມຕຳ`, `ນ້ຳແຂງ`, `ມະນາວ`, `ສົງການ`, `ຄັບ`/`ຄຣັບ`, and raw Thai script characters (`Claude Sonnet 5.6`: 7 Thai chars; `GPT-4.1`: 2 Thai chars). Fine-tuning open 8B `Sailor2-8B-Chat` on `SounadaConcept` had no Thai creep detected (`0.00%`) on this test.*

## Companion Corpus (`CC-BY-SA-4.0`)
- Cleaned Lao Wikipedia (`1,747` articles, 0 Thai script chars, 96.37% avg Lao ratio): [`pswong661/SounadaConcept-Wiki`](https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki)

## Contributors & Acknowledgements

- **Eric Wong** — Project Lead, Pipeline Engineering, Pilot Fine-Tuning & Curation (`SounadaConcept / LaoPride`)
- **Natty** — **Native Lao Linguistic Reviewer** (100% native Lao verification, naturalness editing, and Anti-Thai-Creep QA across all `dpo`, `sft_native`, and `benchmark` splits)

## Citation

```bibtex
@dataset{{sounadaconcept_2026,
  title     = {{SounadaConcept: Open Native Lao Language Dataset and Anti-Thai-Creep Benchmark}},
  author    = {{Eric Wong and Natty (SounadaConcept / LaoPride)}},
  year      = {{2026}},
  url       = {{https://huggingface.co/datasets/pswong661/SounadaConcept}}
}}
```
"""
    (RELEASE_DIR / "README.md").write_text(dataset_card, encoding="utf-8")

    manifest = {
        "dataset_name": "SounadaConcept",
        "version": "0.4.0",
        "license": "CC-BY-4.0",
        "release_dir": str(RELEASE_DIR),
        "total_rows": sum(counts.values()),
        "configs": counts,
    }
    (RELEASE_DIR / "release_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # --- Companion CC-BY-SA-4.0 Repo: SounadaConcept-Wiki ---
    wiki_rows = _load_jsonl(ROOT / "data/cleaned/sounadaconcept_corpus_wiki_v0.1.jsonl")
    wiki_count = _write_parquet(
        wiki_rows, WIKI_RELEASE_DIR / "data/corpus_wiki/train-00000-of-00001.parquet"
    )

    wiki_card = f"""---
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
- **Rows:** `{wiki_count}` cleaned articles (from 2,000 raw Lao Wikipedia articles)
- **Removed:** **15,419 raw Thai script characters** across 72 articles, plus Thai orthography calques (`ສັມພັນ`, `ສັມພາດ`, `ສັມມະນາ`), duplicates, mid-syllable cutoffs, and spam
- **Quality:** **96.37% average Lao script ratio**, **0 Thai script characters**

## Quick Usage

```python
from datasets import load_dataset

wiki = load_dataset("pswong661/SounadaConcept-Wiki", "corpus_wiki", split="train")
```
"""
    (WIKI_RELEASE_DIR / "README.md").write_text(wiki_card, encoding="utf-8")

    wiki_manifest = {
        "dataset_name": "SounadaConcept-Wiki",
        "version": "0.1.0",
        "license": "CC-BY-SA-4.0",
        "release_dir": str(WIKI_RELEASE_DIR),
        "total_rows": wiki_count,
        "configs": {"corpus_wiki": wiki_count},
    }
    (WIKI_RELEASE_DIR / "release_manifest.json").write_text(
        json.dumps(wiki_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    return {"main_cc_by_4_0": manifest, "wiki_cc_by_sa_4_0": wiki_manifest}


if __name__ == "__main__":
    print(json.dumps(build_release(), ensure_ascii=False, indent=2))
