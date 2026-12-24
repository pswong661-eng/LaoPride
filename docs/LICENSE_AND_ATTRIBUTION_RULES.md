# SounadaConcept — Permanent Licensing, Attribution & Quality Rules

These rules apply to all future versions (`v0.2`, `v1.0+`) of **SounadaConcept** and any companion datasets or fine-tuned models.

---

## Rule 1 — Strict License Separation (Zero ShareAlike in Main Repo)
- **`pswong661/SounadaConcept`** MUST remain **100% pure `CC-BY-4.0`** (or `CC0`) so commercial frontier labs (OpenAI, Anthropic, Google, xAI) and open-source teams can adopt it with zero ShareAlike friction.
- Any `CC-BY-SA-4.0` derived data (e.g., Lao Wikipedia, FLORES) MUST be published separately in **`pswong661/SounadaConcept-Wiki`** (`license: cc-by-sa-4.0`).

## Rule 2 — Base Model Attribution (`sail/Sailor2-8B-Chat`, Apache 2.0)
- `sail/Sailor2-8B-Chat` is licensed under **Apache 2.0** (free for research & commercial fine-tuning, evaluation, and redistribution — no prior permission required from Sea AI Lab).
- Whenever publishing any LoRA adapter or fine-tuned model derived from `sail/Sailor2-8B-Chat` (e.g., `pswong661/Sailor2-8B-SounadaConcept-LoRA`), ALWAYS:
  1. Keep `license: apache-2.0` in the model card YAML.
  2. Set `base_model: sail/Sailor2-8B-Chat`.
  3. Include Sea AI Lab's Sailor2 citation (`arXiv:2502.12982`).

## Rule 3 — Native Lao Verification Gate
- Never mark any row `"verified_by_native": true` without explicit native Lao human review (`APPROVE` or `EDIT` via `pipeline/apply_native_review.py`).
- Every approved/edited native Lao row MUST pass `ThaiCreepDetector` with **0 Thai script characters** and **0.0 Thai-creep score**.
- Never leak `benchmark` items into `sft` or `dpo` training splits.

## Rule 4 — v0.2 Release & Community Outreach
- Once all 36 `benchmark` rows are native-verified, publish **`pswong661/SounadaConcept` v0.2**, re-run the Phase 4 evaluation on the saved Colab LoRA adapter, and share the verified release + Before/After proof with **Sea AI Lab (Sailor2 team)** and **SEACrowd**.
