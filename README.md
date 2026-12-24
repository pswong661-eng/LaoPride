# LaoPride — Open Native Lao Language Dataset & Anti-Thai-Creep Initiative

**LaoPride** is an open-source initiative to build clean, permissively licensed, human-verified **Lao language datasets** and an **Anti-Thai-Creep Evaluation Benchmark** for Hugging Face — so frontier and open-weight LLMs (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma, etc.) generate accurate, natural Lao without Thai-language creep.

---

## Why LaoPride?

Lao and Thai are closely related languages, but Thai has 50–100x more text on the web. Much of the "Lao" text in common web scrapes is machine-translated from Thai or heavily Thai-influenced, causing modern LLMs to mix Thai vocabulary, particles, and syntax into Lao responses.

LaoPride fixes this with **4 complementary open datasets**:

1. **Clean Lao Corpus** (`corpus`) — Unicode-normalized, deduplicated, Thai-script-free native Lao text.
2. **Native Lao Instruction / Chat (`sft`)** — Natural Lao Q&A, conversation, writing, and Lao cultural/local knowledge.
3. **Anti-Thai-Creep Preference Pairs (`dpo`)** — `(prompt, chosen: natural Lao, rejected: Thai-crept Lao)` pairs for RLHF/DPO alignment.
4. **LaoPure Evaluation Benchmark (`benchmark`)** — Gold-standard human-verified prompts to score LLMs on Lao accuracy and Thai-creep rate.

---

## 5-Phase Roadmap

- [x] **Phase 1:** Define "Pure Native Lao" standard, Thai-creep taxonomy, watchlist, and dataset schemas ([`docs/LAO_THAI_CREEP_RUBRIC.md`](docs/LAO_THAI_CREEP_RUBRIC.md), [`docs/DATASET_SCHEMA.md`](docs/DATASET_SCHEMA.md))
- [x] **Phase 2:** Build automated Lao Unicode cleaning, Thai-creep detection, and open-data ingestion pipeline ([`pipeline/`](pipeline/))
- [ ] **Phase 3:** Curate v0.1 high-signal human-verified sets (100–200 Gold Benchmark prompts, 300–500 Anti-Thai-Creep DPO pairs, 1,000+ SFT rows)
- [ ] **Phase 4:** Pilot fine-tune `sail/Sailor2-8B-Chat` on Google Colab to prove measurable Thai-creep reduction (before vs. after)
- [ ] **Phase 5:** Publish v0.1 on Hugging Face (`CC-BY-4.0`) with Dataset Card, benchmark leaderboard, and SEA-NLP community outreach

See [`docs/MASTER_PLAN.md`](docs/MASTER_PLAN.md) for the full operational plan.

---

## Quickstart (Phase 2 Cleaning Pipeline)

```bash
# Run unit tests
python3 -m unittest discover -s tests -v

# Clean a local JSONL/text file
python3 -m pipeline.run_pipeline \
  --input data/samples/sft_template.jsonl \
  --output data/cleaned/sample_cleaned.jsonl \
  --report data/cleaned/sample_report.json

# Fetch & clean a live open-licensed Lao sample from Hugging Face (Lao Wikipedia / FLORES)
python3 -m pipeline.run_pipeline \
  --hf-preset wikipedia-lo \
  --max-rows 500 \
  --output data/cleaned/wiki_lo_pilot.jsonl \
  --report data/cleaned/wiki_lo_pilot_report.json
```

---

## Repository Layout

- `docs/` — Master plan, Anti-Thai-Creep rubric & reviewer guide, dataset schemas
- `lexicon/` — Machine-readable Thai-creep watchlist (vocabulary, particles, calques, false friends)
- `pipeline/` — Python cleaning, Unicode normalization, Thai-creep scoring, and HF ingestion CLI
- `data/samples/` — Starter templates for Phase 3 native Lao curation (SFT, DPO, Benchmark)
- `tests/` — Automated unit tests for the cleaning & Thai-creep detection pipeline

## License

- Code: **Apache-2.0**
- Original curated datasets (v0.1+): **CC-BY-4.0** (compatible with open-source and frontier LLM training)
