# LaoPride Anti-Thai-Creep Rubric & Native Reviewer Guide

## 1. Objective
Define what qualifies as **Pure Native Lao** for LaoPride datasets and how to identify, score, and fix **Thai-language creep** — without falsely flagging legitimate shared Kra-Dai or Pali/Sanskrit vocabulary.

---

## 2. Target Standard
- **Standard:** Modern standard Lao (Vientiane / national written & spoken standard).
- **Encoding:** Strictly Unicode UTF-8 (NFC normalized), Lao block `U+0E80–U+0EFF`. Zero legacy non-Unicode fonts (e.g., Saysettha OT/96 mapped to Latin codepoints) and zero Thai script (`U+0E00–U+0E7F`).
- **Registers:** Both **formal** (news, education, official, business) and **polite everyday** (conversational assistant, daily life) are welcome and tagged via `register`.

---

## 3. Five Types of Thai Creep

| Code | Category | What it looks like | Natural Lao Equivalent |
| :--- | :--- | :--- | :--- |
| `thai_script` | **Direct Thai Script** | Any Thai characters (`ก-ฮ`, `ะ-์`) mixed into Lao text | Must be 100% Lao script (except explicit technical terms/English loans) |
| `thai_particle` | **Transliterated Thai Particles** | `ຄັບ`, `ຄຣັບ`, `ຄະ`, `ຄ່ະ`, `ນະຄັບ`, `ນະຄະ`, `ຈັງເລີຍ` | `ໂດຍ`, `ເຈົ້າ`, `ເດີ້`, `ໃດ`, `ເນາະ`, `ຫຼາຍ` |
| `thai_vocab` | **Thai Vocabulary Transliterated into Lao** | `ສະຫວັດດີ`, `ຂອບຄຸນ`, `ອະຫຼ່ອຍ`, `ມາກ`, `ທຳງານ`, `ພູດ`, `ໄມ່`, `ໃຊ່`, `ອະໄຣ`, `ທຳໄມ`, `ທີ່ໄໜ`, `ຍັງໄງ`, `ສົ້ມຕຳ`, `ມໍເຕີໄຊ`, `ໂຮງພະຍາບານ`, `ທານ` (eat) | `ສະບາຍດີ`, `ຂອບໃຈ`, `ແຊບ`, `ຫຼາຍ`, `ເຮັດວຽກ`, `ເວົ້າ`, `ບໍ່`, `ແມ່ນ`, `ຫຍັງ`, `ເປັນຫຍັງ`, `ຢູ່ໃສ`, `ແນວໃດ`, `ຕຳໝາກຫຸ່ງ`, `ລົດຈັກ`, `ໂຮງໝໍ`, `ກິນ` |
| `thai_pronoun` | **Thai Pronouns in Lao** | `ສັນ`/`ດິສັນ`, `ຜົມ` (used as "I"), `ຄຸນ` (used as "you") | `ຂ້ອຍ`, `ຂ້າພະເຈົ້າ`, `ເຈົ້າ`, `ທ່ານ` |
| `thai_calque` | **Thai Morphology / Cultural Calque** | `ມະພ້າວ`/`ມະນາວ`/`ມະລະກໍ` instead of `ໝາກ-` prefix; `ໂຣງຮຽນ` instead of `ໂຮງຮຽນ`; `ສົງການ` instead of `ປີໃໝ່ລາວ` in Lao context | `ໝາກພ້າວ`, `ໝາກນາວ`, `ໝາກຫຸ່ງ`, `ໂຮງຮຽນ`, `ປີໃໝ່ລາວ` |

---

## 4. What is NOT Thai Creep (Do Not Over-Flag!)
Lao and Thai share deep historical roots (Kra-Dai + Pali/Sanskrit). Do **not** reject genuine Lao words that happen to resemble Thai:
- Legitimate shared words: `ຂໍໂທດ`, `ຂໍອະໄພ`, `ກັບ`, `ຢາກ`, `ເພາະວ່າ`, `ປະເທດ`, `ວັດທະນະທຳ`, `ເສດຖະກິດ`, `ລັດຖະບານ`, `ການສຶກສາ`, `ສຸຂະພາບ`.
- Legitimate modern international loanwords used naturally in Laos: `ຄອມພິວເຕີ`, `ອິນເຕີເນັດ`, `ໂທລະສັບ`, `ແອັບ`, `AI`.
- Regional Lao dialects (Luang Prabang, Savannakhet, Champasak) are **valid Lao** — do not confuse Lao regional variety with Thai creep.

---

## 5. Quality Rating Scale (for Human Reviewers & Benchmark Scoring)

- **Score 0 — Pure Native Lao (ACCEPT):** Natural Lao vocabulary, particles, grammar, and script. Reads like a native Lao speaker wrote it.
- **Score 1 — Minor Stiffness / Slight Translationese (EDIT):** Grammatically Lao, no obvious Thai words, but phrasing feels slightly robotic or translated. Rewrite slightly for `chosen`.
- **Score 2 — Moderate Thai Creep (USE AS `rejected` IN DPO):** Contains 1–2 Thai-isms (e.g., `ຂອບຄຸນ`, `ມາກ`, `ຄັບ`, `ທຳງານ`, `ມະພ້າວ`). Great raw material for a DPO pair once rewritten into natural Lao!
- **Score 3 — Heavy Thai Creep / Thai Script (USE AS `rejected` OR DISCARD):** Direct Thai characters, multiple transliterated Thai phrases, or obvious Thai-to-Lao machine translation.

---

## 6. Fast Human-in-the-Loop DPO Curation Workflow (30–60 sec/row)
1. Pick a prompt from the prompt pool (e.g., daily life, Lao food, travel, work email, tech Q&A).
2. Generate a draft answer using an existing LLM (e.g., GPT / Gemini / Sailor2).
3. If the draft has Thai creep (Score 2–3):
   - Keep the LLM draft as **`rejected`**.
   - Edit/rewrite it into natural Lao (Score 0) as **`chosen`**.
   - Tag `creep_types` (e.g., `["thai_vocab", "thai_particle"]`).
4. If the draft is already Pure Native Lao (Score 0):
   - Save it directly to the **`sft`** dataset (after verifying factual accuracy).
