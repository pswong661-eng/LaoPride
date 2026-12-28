# SounadaConcept (LaoPride) — Native Lao Dataset & Anti-Thai-Creep Initiative

**SounadaConcept** is an open-source Lao language dataset and evaluation benchmark designed for Hugging Face so frontier and open-weight LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma) generate accurate, natural Lao without Thai-language creep.

---

## 5-Phase Status (v0.1 E2E Ready)

- [x] **Phase 1 — Standards & Schemas:** Pure Native Lao rubric ([`docs/LAO_THAI_CREEP_RUBRIC.md`](docs/LAO_THAI_CREEP_RUBRIC.md)), 45-rule Thai-creep watchlist ([`lexicon/thai_creep_watchlist.json`](lexicon/thai_creep_watchlist.json)), and Hugging Face schemas ([`docs/DATASET_SCHEMA.md`](docs/DATASET_SCHEMA.md)).
- [x] **Phase 2 — High-Speed Cleaning Pipeline:** Single-pass regex `ThaiCreepDetector`, mid-syllable Lao cutoff detector, concurrent HF fetching, and Parquet export ([`pipeline/`](pipeline/)).
- [x] **Phase 3 — `SounadaConcept` v0.3 Native-Verified Assets (`100% CC-BY-4.0`, 1,323 rows):**
  - **36 Native-Verified Gold Benchmark prompts** ([`data/sounadaconcept/benchmark_v0.1.jsonl`](data/sounadaconcept/benchmark_v0.1.jsonl)) + automated scorer ([`evaluation/score_benchmark.py`](evaluation/score_benchmark.py))
  - **48 Native-Verified Anti-Thai-Creep DPO pairs** ([`data/sounadaconcept/dpo_v0.1.jsonl`](data/sounadaconcept/dpo_v0.1.jsonl)) + **48 Native-Verified SFT rows** ([`data/sounadaconcept/sft_native_v0.1.jsonl`](data/sounadaconcept/sft_native_v0.1.jsonl))
  - **1,191 Filtered `CC-BY-4.0` SFT rows** (`AOYPSK/lao_pairs_final` cleaned) + companion `CC-BY-SA-4.0` Lao Wiki (`1,747` rows in [`pswong661/SounadaConcept-Wiki`](https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki))
- [x] **Phase 4 — Google Colab Fine-Tune Proof (`sail/Sailor2-8B-Chat`, Apache-2.0):** Completed v0.3 QLoRA SFT + 48-pair Anti-Thai-Creep DPO ([`notebooks/SounadaConcept_Sailor2_8B_Colab.ipynb`](notebooks/SounadaConcept_Sailor2_8B_Colab.ipynb)) — **Pure-Lao Score `82.44 → 91.54` (+9.10)**, **Pure-Lao Pass Rate `88.89% → 100.00%` (36/36)**, **Thai-Creep Rate `11.11% → 0.00%`** (none detected on 36 questions), **Expected Lao Term Recall `60.65% → 66.20%`** ([before](evaluation/results/sailor2_8b_v0.3_before.json), [after](evaluation/results/sailor2_8b_v0.3_after.json)).
- [x] **Phase 5 — Hugging Face Release & Outreach:** Live at [**`pswong661/SounadaConcept`**](https://huggingface.co/datasets/pswong661/SounadaConcept) (`100% CC-BY-4.0`, `1,323` rows across 4 Parquet configs); researcher & frontier-lab outreach kit in [`docs/OUTREACH_PACKAGE.md`](docs/OUTREACH_PACKAGE.md).

---

## Quickstart

```bash
# 1. Run full unit & E2E smoke test suite
python3 -m unittest discover -s tests -v

# 2. Rebuild Phase 3 assets & verify Gold Benchmark purity (100% pass, 0% Thai creep)
python3 -m pipeline.build_phase3_assets
python3 -m evaluation.score_benchmark --benchmark data/sounadaconcept/benchmark_v0.1.jsonl --self-test

# 3. Rebuild Phase 5 Hugging Face Parquet release (3,022 rows across 5 configs)
python3 -m pipeline.build_hf_release

# 4. Publish SounadaConcept to Hugging Face Hub (requires HF_TOKEN write token)
export HF_TOKEN="hf_..."
python3 -m pipeline.publish_to_hf --repo-id "pswong661/SounadaConcept"
```

## License & Governance Rules

- Code: **Apache-2.0**
- `SounadaConcept` main repo ([`pswong661/SounadaConcept`](https://huggingface.co/datasets/pswong661/SounadaConcept)): **100% pure `CC-BY-4.0`**
- `SounadaConcept-Wiki` companion repo ([`pswong661/SounadaConcept-Wiki`](https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki)): **`CC-BY-SA-4.0`**
- Permanent licensing, Sailor2 Apache-2.0 attribution, and native-verification rules: [`docs/LICENSE_AND_ATTRIBUTION_RULES.md`](docs/LICENSE_AND_ATTRIBUTION_RULES.md)

## Contributors & Acknowledgements

- **Eric Wong** — Project Lead, Pipeline Engineering & Pilot Fine-Tuning
- **Natty** — **Native Lao Linguistic Reviewer** (100% native Lao verification, editing & Anti-Thai-Creep QA on `dpo`, `sft_native`, and `benchmark`)
