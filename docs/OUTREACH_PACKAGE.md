# SounadaConcept — Community & Frontier-Lab Adoption Outreach Package

**Goal:** Get **`pswong661/SounadaConcept`** (`100% CC-BY-4.0`) indexed by SEA-NLP hubs (Sea AI Lab / Sailor, SEACrowd, Hugging Face SEA) and adopted by frontier LLM data & evaluation teams (OpenAI, Anthropic, Google DeepMind, xAI).

---

## 1. Email / Note to Sea AI Lab (Sailor2 Team)
- **Contacts (from `sail/Sailor2-8B-Chat` model card):** `doulx@sea.com`, `liuqian.sea@gmail.com` (or GitHub issue/discussion on `github.com/sail-sg/sailor2`)
- **Subject:** Open `CC-BY-4.0` Native Lao Anti-Thai-Creep DPO Dataset & Benchmark (`SounadaConcept`) — Tested on `Sailor2-8B-Chat`

> Hi Sea AI Lab / Sailor2 team,
>
> Thank you for releasing **Sailor2** under Apache 2.0 (`arXiv:2502.12982`) — `sail/Sailor2-8B-Chat` has been our strongest open-weight foundation for Lao.
>
> We built an open, **100% `CC-BY-4.0`** Lao dataset and evaluation benchmark called **SounadaConcept** specifically targeting **Thai-language creep** in Lao LLM outputs (direct Thai script mixing, transliterated Thai particles/vocabulary, and Thai orthography calques):
> - **Hugging Face Dataset (`CC-BY-4.0`):** https://huggingface.co/datasets/pswong661/SounadaConcept
> - **Companion Cleaned Lao Wiki (`CC-BY-SA-4.0`):** https://huggingface.co/datasets/pswong661/SounadaConcept-Wiki
> - **Open Cleaning & Evaluation Code (Apache-2.0):** https://github.com/pswong661-eng/LaoPride
>
> **v0.3 Pilot Results on `sail/Sailor2-8B-Chat` (4-bit QLoRA SFT + 48 native-verified Anti-Thai-Creep DPO pairs):**
> - **Pure-Lao Pass Rate:** `88.89%` (32/36) → **`100.00%` (36/36)**
> - **Thai-Creep Rate:** `11.11%` (4/36) → **`0.00%` (0/36)**
> - **Direct Thai Script Leakage:** `2.78%` → **`0.00%`**
> - **Expected Lao Term Recall:** `60.65%` → **`66.20%`**
> - **SounadaConcept Pure-Lao Score:** `82.44` → **`91.54`**
>
> This is a small 36-question pilot with automated scoring, not a measure of overall Lao quality.
>
> All `48` DPO pairs, `48` native SFT pairs, and `36` Gold Benchmark items are 100% reviewed and signed off by a native Lao speaker (`verified_by_native: true`), with zero ShareAlike data in the main repo so it is frictionless for future Sailor post-training and SEA evaluation suites.
>
> We would love any feedback and would be thrilled if SounadaConcept is useful for future Sailor / SeaEval benchmarks!
>
> Best regards,
> [Your Name] — SounadaConcept / LaoPride

---

## 2. Submission Pitch for SEACrowd (`SEACrowd/seacrowd-datahub`)
*(Why this matters: Frontier AI labs routinely pull low-resource Southeast Asian benchmarks and preference datasets from SEACrowd + Hugging Face.)*

- **Title:** `[Dataset Submission] SounadaConcept: 100% CC-BY-4.0 Native-Verified Lao Anti-Thai-Creep DPO & Evaluation Benchmark`
- **Summary:**
  - **Language:** Lao (`lo`)
  - **License:** `CC-BY-4.0` (strictly separated from `CC-BY-SA-4.0` Wikipedia in `pswong661/SounadaConcept-Wiki`)
  - **Tasks:** Preference Alignment (`dpo`, 48 native-verified pairs), Instruction Following (`sft_native` 48 + `sft_filtered` 1,191), Evaluation (`benchmark`, 36 native-verified items across 6 categories)
  - **Unique Contribution:** Explicit `(chosen: native Lao, rejected: Thai-crept Lao)` contrastive pairs + automated `ThaiCreepDetector` rubric + reproducible before/after validation on `sail/Sailor2-8B-Chat` (`Thai-Creep Rate: 11.11% → 0.00%`).
  - **Links:** `https://huggingface.co/datasets/pswong661/SounadaConcept` | `https://github.com/pswong661-eng/LaoPride`

---

## 3. Public Launch Post (Hugging Face Community / LinkedIn / X)

> We just released **SounadaConcept v0.3** — an open, **100% `CC-BY-4.0`** Lao language dataset & Anti-Thai-Creep benchmark on Hugging Face!
>
> **The problem:** Because Thai has 50–100x more web text than Lao, most LLMs slip into Thai script, Thai particles (`คັບ`/`ຄະ`), and Thai vocabulary (`ສົງການ`, `ອະຫຼ່ອຍ`, `ທຳງານ`) when answering in Lao.
>
> **What's inside `pswong661/SounadaConcept`:**
> - **48 native-verified Anti-Thai-Creep DPO pairs** (`chosen: pure Lao` vs `rejected: Thai-crept Lao`)
> - **36 native-verified LaoPure Gold Benchmark prompts** across 6 categories
> - **1,191 cleaned `CC-BY-4.0` Lao SFT pairs** (mid-syllable cutoffs & Thai creep stripped)
>
> **Proof on `sail/Sailor2-8B-Chat` (QLoRA SFT + DPO):**
> - Pure-Lao Score: `82.44` → **`91.54`** (+9.10)
> - Pure-Lao Pass Rate: `88.89%` → **`100.00%`** (36/36)
> - Thai-Creep Rate: `11.11%` → **`0.00%`**
> - Direct Thai Script: `2.78%` → **`0.00%`**
>
> Small 36-question pilot, automated scoring.
>
> Dataset: https://huggingface.co/datasets/pswong661/SounadaConcept
> Code & Cleaning Pipeline: https://github.com/pswong661-eng/LaoPride
>
> Looking for native Lao contributors & SEA-NLP collaborators to help scale v1.0 to 500+ DPO pairs and 200+ benchmark prompts! #LaoNLP #OpenSourceAI #HuggingFace #SoutheastAsiaAI

---

## 4. Roadmap to Frontier Lab Adoption (v0.4 → v1.0)
To maximize the odds that **OpenAI (GPT), Anthropic (Claude), Google (Gemini), and xAI (Grok)** ingest `SounadaConcept`:
1. **Publish a Frontier Model Leaderboard (Next Highest-Leverage Move):**
   - Run our 36-item native-verified `benchmark` against **GPT, Claude, Gemini, Grok, and Sailor2** using `evaluation/score_benchmark.py` and publish the public Thai-creep comparison table on the HF Dataset Card. Frontier labs track public benchmarks where their models show measurable defects!
2. **Complete the Blind Native Human Fluency Eval:**
   - Have your native Lao reviewer score `SounadaConcept_v3/blind_review_sheet.csv` (A vs. B win rate) and add human win-rate numbers alongside the automated `0.00%` Thai-creep metric.
3. **Scale to v1.0 (`300–500+` native DPO pairs, `150–200` Gold Benchmark items):**
   - Keep `100% CC-BY-4.0`, zero synthetic proprietary-LLM `chosen` outputs, and zero train/test overlap.
4. **Index in SEACrowd + Short Technical Report:**
   - Submit to `SEACrowd/seacrowd-datahub` and publish a 2–4 page Hugging Face Blog post or arXiv note citing the benchmark & dataset.
