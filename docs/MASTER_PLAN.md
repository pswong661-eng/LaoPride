# LaoPride — 5-Phase Master Plan

## Mission
Publish a clean, permissively licensed (`CC-BY-4.0`), human-verified **Lao language dataset** and **Anti-Thai-Creep Benchmark** on Hugging Face so major LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma) produce natural, accurate Lao without Thai-language creep.

---

## Core Strategy
1. **The dataset + benchmark is the primary product**, not a standalone model. Frontier labs ingest high-signal, cleanly licensed public datasets and optimize against credible public benchmarks.
2. **Quality beats volume.** 500 human-verified Anti-Thai-Creep DPO pairs + 200 Gold Benchmark prompts have more impact than 200,000 noisy web-scraped rows.
3. **Human-in-the-loop editing shortcut (5x faster):** Generate draft Lao responses from existing LLMs (which naturally exhibit Thai creep → `rejected`), then have a native Lao speaker rewrite them into natural Lao (`chosen`). Each 30–60 second edit produces a complete DPO training pair.
4. **Pilot fine-tune (`Sailor2-8B-Chat` on Colab) = Proof of Value:** Demonstrates quantitatively that training on LaoPride reduces Thai-creep rate and improves native Lao quality.

---

## Phase Breakdown

### Phase 1: Standards, Rubric & Schemas
- Define standard native Lao criteria and Thai-creep taxonomy (`docs/LAO_THAI_CREEP_RUBRIC.md`).
- Build machine-readable Thai-creep watchlist (`lexicon/thai_creep_watchlist.json`).
- Lock standard Hugging Face JSONL/Parquet schemas (`docs/DATASET_SCHEMA.md`) and starter templates (`data/samples/`).

### Phase 2: Automated Lao Cleaning & Thai-Creep Pipeline
- Build reproducible Python pipeline (`pipeline/`):
  - Unicode NFC normalization, zero-width/control char cleanup, whitespace normalization.
  - Strict Lao script ratio check (`U+0E80–U+0EFF`) and Thai script (`U+0E00–U+0E7F`) contamination detection/rejection.
  - Exact & normalized deduplication, boilerplate/spam/URL filtering, length filtering.
  - Automated Thai-creep flagging & severity scoring using `lexicon/thai_creep_watchlist.json`.
  - Open-licensed Hugging Face source ingestion (e.g., Lao Wikipedia `CC-BY-SA-4.0`, FLORES `CC-BY-SA-4.0`, Tatoeba `CC-BY-2.0`).
- Validate on a live sample and generate a QA summary report.

### Phase 3: v0.1 Human-Verified Curation (1–2 Native Lao Reviewers, ~8–15 hrs)
- **Gold Evaluation Benchmark (`benchmark`):** 100–200 prompts across 6 categories (everyday conversation, formal writing, Lao culture/geography, translation EN→LO, Thai-creep trap prompts, practical Q&A).
- **Anti-Thai-Creep DPO Pairs (`dpo`):** 300–500 `(prompt, chosen, rejected)` pairs via the AI-draft → Native-edit workflow.
- **Native Lao SFT (`sft`):** 1,000–2,000 clean native Lao instruction/chat pairs.
- **Strict Licensing Rule:** Never copy copyrighted books/news articles without permission, and never publish raw unedited outputs from proprietary LLMs as `chosen` native Lao.

### Phase 4: Pilot Fine-Tune on Google Colab (`sail/Sailor2-8B-Chat`)
- Run 4-bit QLoRA SFT + DPO on `sail/Sailor2-8B-Chat` in Google Colab (Free T4 or Pro L4/A100, \$0–\$10).
- Evaluate **Base Sailor2 vs. LaoPride-tuned Sailor2** + baseline **GPT / Claude / Gemini / Grok** on the Gold Benchmark.
- Publish quantitative before/after Thai-creep rate and native Lao fluency scores.

### Phase 5: Hugging Face Release & Community Distribution
- Publish dataset repo on Hugging Face Hub (`CC-BY-4.0` for original curated splits; clearly separate `CC-BY-SA-4.0` derived splits so commercial labs have zero license ambiguity).
- Write a thorough Dataset Card with Data Viewer, cleaning metrics, and pilot results.
- Share with **SEACrowd**, **Sea AI Lab (Sailor2)**, **Hugging Face SEA**, and Lao university/developer communities to crowdsource v1.0.
