# SounadaConcept (LaoPride) — Native Lao Dataset & Anti-Thai-Creep Initiative

**SounadaConcept** is an open-source Lao language dataset and evaluation benchmark designed for Hugging Face so frontier and open-weight LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma) generate accurate, natural Lao without Thai-language creep.

---

## 5-Phase Status (v0.1 E2E Ready)

- [x] **Phase 1 — Standards & Schemas:** Pure Native Lao rubric ([`docs/LAO_THAI_CREEP_RUBRIC.md`](docs/LAO_THAI_CREEP_RUBRIC.md)), 45-rule Thai-creep watchlist ([`lexicon/thai_creep_watchlist.json`](lexicon/thai_creep_watchlist.json)), and Hugging Face schemas ([`docs/DATASET_SCHEMA.md`](docs/DATASET_SCHEMA.md)).
- [x] **Phase 2 — High-Speed Cleaning Pipeline:** Single-pass regex `ThaiCreepDetector`, mid-syllable Lao cutoff detector, concurrent HF fetching, and Parquet export ([`pipeline/`](pipeline/)).
- [x] **Phase 3 — `SounadaConcept` v0.1 Assets:**
  - **36 Gold Benchmark prompts** ([`data/sounadaconcept/benchmark_v0.1.jsonl`](data/sounadaconcept/benchmark_v0.1.jsonl)) + automated scorer ([`evaluation/score_benchmark.py`](evaluation/score_benchmark.py))
  - **24 Anti-Thai-Creep DPO pairs** ([`data/sounadaconcept/dpo_v0.1.jsonl`](data/sounadaconcept/dpo_v0.1.jsonl))
  - **24 Native SFT + 1,191 Filtered `CC-BY-4.0` SFT + 1,747 Clean Lao Wiki (`CC-BY-SA-4.0`)** = **3,022 total v0.1 rows**
  - **60-row Native Reviewer CSV Kit** ([`data/sounadaconcept/SounadaConcept_Native_Review_Kit_v0.1.csv`](data/sounadaconcept/SounadaConcept_Native_Review_Kit_v0.1.csv))
- [x] **Phase 4 — Google Colab Pilot Fine-Tune (`sail/Sailor2-8B-Chat`):** Completed QLoRA SFT + Anti-Thai-Creep DPO run ([`notebooks/SounadaConcept_Sailor2_8B_Colab.ipynb`](notebooks/SounadaConcept_Sailor2_8B_Colab.ipynb)) — **Pure-Lao Score `82.44 → 88.02` (+5.58)**, **Pure-Lao Pass Rate `88.89% → 97.22%`**, **Thai-Creep Rate `11.11% → 2.78%` (-75% relative)**, **Direct Thai Script `2.78% → 0.00%`** ([before](evaluation/results/sailor2_8b_pilot_before.json), [after](evaluation/results/sailor2_8b_pilot_after.json)).
- [x] **Phase 5 — Hugging Face Release:** Live at [**`pswong661/SounadaConcept`**](https://huggingface.co/datasets/pswong661/SounadaConcept) (`3,022` rows across 5 Parquet configs; Dataset Card [`hf_release/SounadaConcept/README.md`](hf_release/SounadaConcept/README.md), publisher [`pipeline/publish_to_hf.py`](pipeline/publish_to_hf.py)).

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
