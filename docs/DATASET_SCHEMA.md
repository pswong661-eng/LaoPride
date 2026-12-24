# LaoPride Dataset Schemas (Hugging Face Ready)

All LaoPride datasets use **UTF-8 JSONL** during curation and export cleanly to **Parquet** for Hugging Face Datasets.

---

## 1. Clean Lao Corpus (`corpus.jsonl`)
Used for continual pre-training, tokenizer evaluation, and language modeling.

```json
{
  "id": "wiki_lo_000001",
  "text": "ນະຄອນຫຼວງວຽງຈັນ ແມ່ນນະຄອນຫຼວງຂອງ ສາທາລະນະລັດ ປະຊາທິປະໄຕ ປະຊາຊົນລາວ...",
  "source": "wikimedia/wikipedia:20231101.lo",
  "license": "CC-BY-SA-4.0",
  "domain": "encyclopedia",
  "lao_script_ratio": 0.94,
  "thai_char_count": 0,
  "thai_creep_score": 0.0,
  "thai_creep_flags": []
}
```

---

## 2. Native Lao Instruction / Chat (`sft.jsonl`)
Standard `messages` format compatible with `trl.SFTTrainer`, `Sailor2-8B-Chat`, `Qwen`, `Gemma`, and OpenAI/Anthropic fine-tuning APIs.

```json
{
  "id": "sft_000001",
  "messages": [
    {"role": "user", "content": "ຊ່ວຍແນະນຳອາຫານລາວທີ່ແຊບໆ 3 ຢ່າງແດ່"},
    {"role": "assistant", "content": "ອາຫານລາວທີ່ຂຶ້ນຊື່ ແລະ ແຊບຫຼາຍມີ:\n1. ລາບ (ລາບຊີ້ນ, ລາບປາ ຫຼື ລາບໄກ່)..."}
  ],
  "category": "culture_food",
  "register": "polite_everyday",
  "license": "CC-BY-4.0",
  "verified_by_native": true
}
```

---

## 3. Anti-Thai-Creep Preference Pairs (`dpo.jsonl`)
Standard `prompt / chosen / rejected` format for `trl.DPOTrainer`, RLHF, and preference alignment.

```json
{
  "id": "dpo_000001",
  "prompt": "ມື້ນີ້ອາກາດຮ້ອນຫຼາຍ ໄປກິນຫຍັງດີ?",
  "chosen": "ອາກາດຮ້ອນແບບນີ້ ໄປກິນຕຳໝາກຫຸ່ງ ຫຼື ນ້ຳໝາກພ້າວເຢັນໆ ກໍແຊບດີໃດ!",
  "rejected": "วันนี้อากาศร้อนมาก ໄປທານສົ້ມຕຳ ຫຼື ນ້ຳມະພ້າວເຢັນໆ ກໍອະຫຼ່ອຍດີນະຄັບ!",
  "creep_types": ["thai_script", "thai_vocab_translit", "thai_particle"],
  "notes": "Replaced Thai script, ທານ->ກິນ, ສົ້ມຕຳ->ຕຳໝາກຫຸ່ງ, ອະຫຼ່ອຍ->ແຊບ, ນະຄັບ->ໃດ.",
  "license": "CC-BY-4.0",
  "verified_by_native": true
}
```

---

## 4. LaoPure Evaluation Benchmark (`benchmark.jsonl`)
Gold-standard test set (never used in training!) to evaluate GPT, Claude, Gemini, Grok, Sailor2, Qwen, etc.

```json
{
  "id": "bench_000001",
  "prompt": "ອະທິບາຍຄວາມແຕກຕ່າງລະຫວ່າງ ບຸນປີໃໝ່ລາວ ກັບ ບຸນອອກພັນສາ ແບບສັ້ນໆ.",
  "reference_answer": "ບຸນປີໃໝ່ລາວຈັດຂຶ້ນໃນເດືອນເມສາ...",
  "category": "culture_history",
  "trap_type": "thai_vocab_substitution",
  "must_avoid_terms": ["สงกรานต์", "ສົງການ", "อร่อย", "ครับ", "ค่ะ"],
  "expected_lao_terms": ["ປີໃໝ່ລາວ", "ອອກພັນສາ"],
  "license": "CC-BY-4.0",
  "verified_by_native": true
}
```

---

## License Hygiene Rule (Important for Frontier Lab Adoption)
- Keep **`CC-BY-4.0`** (original LaoPride curated SFT, DPO, Benchmark) in separate files/configs from **`CC-BY-SA-4.0`** (Wikipedia/FLORES derived corpus).
- Many commercial AI labs prefer `CC-BY-4.0` / `Apache-2.0` / `CC0` over ShareAlike (`CC-BY-SA`), so keeping splits cleanly separated maximizes adoption!
