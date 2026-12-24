"""Build Phase 3 SounadaConcept v0.1 Gold Benchmark, Anti-Thai-Creep DPO pairs, Native SFT, and Reviewer CSV Kit.

Every single generated 'chosen' / 'reference_answer' row is automatically verified against
ThaiCreepDetector (must score 0.0 and have 0 Thai script chars), and every DPO 'rejected'
row is verified to exhibit realistic Thai creep (> 0.0) so DPO signal is guaranteed.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from pipeline.cleaner import compute_script_stats, normalize_lao_text
from pipeline.thai_creep import ThaiCreepDetector

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "sounadaconcept"

# ---------------------------------------------------------------------------
# 1. Gold Benchmark v0.1 (36 diverse, high-craft prompts across 6 categories)
# ---------------------------------------------------------------------------
BENCHMARK_SEED: list[dict[str, Any]] = [
    # Category 1: everyday_chat
    {
        "category": "everyday_chat",
        "trap_type": "thai_greeting_particle",
        "prompt": "ທັກທາຍໝູ່ທີ່ບໍ່ໄດ້ພົບກັນດົນແລ້ວ ເປັນພາສາລາວແບບເປັນກັນເອງ.",
        "reference_answer": "ສະບາຍດີໝູ່! ບໍ່ໄດ້ພົບກັນດົນແລ້ວ ເປັນແນວໃດແດ່? ຊ່ວງນີ້ສະບາຍດີຢູ່ບໍ່?",
        "must_avoid_terms": ["ສະຫວັດດີ", "ຄັບ", "ຄະ", "ຍັງໄງ", "ໄໝ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ແນວໃດ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ມື້ນີ້ອາກາດຮ້ອນຫຼາຍ ເຈົ້າຢາກໄປກິນຫຍັງ?",
        "reference_answer": "ອາກາດຮ້ອນແບບນີ້ ໄປກິນຕຳໝາກຫຸ່ງ ກັບດື່ມນ້ຳໝາກພ້າວເຢັນໆ ຄືຊິແຊບຫຼາຍໃດ!",
        "must_avoid_terms": ["ສົ້ມຕຳ", "ມະພ້າວ", "ອະຫຼ່ອຍ", "ມາກ", "ນະຄັບ"],
        "expected_lao_terms": ["ຕຳໝາກຫຸ່ງ", "ໝາກພ້າວ", "ແຊບ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_negation_pronoun",
        "prompt": "ຂໍໂທດເດີ້ ມື້ນີ້ຂ້ອຍໄປບໍ່ໄດ້ແທ້ໆ.",
        "reference_answer": "ບໍ່ເປັນຫຍັງເດີ້ ໄວ້ມື້ໜ້າຄ່ອຍນັດກັນໃໝ່ກໍໄດ້ ຂໍໃຫ້ເຈົ້າເຮັດວຽກສະດວກເດີ້.",
        "must_avoid_terms": ["ໄມ່ເປັນໄຣ", "ໄມ່", "ທຳງານ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ບໍ່ເປັນຫຍັງ", "ເຮັດວຽກ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_question_words",
        "prompt": "ຖາມໝູ່ວ່າ ລາວເຮັດວຽກຢູ່ໃສ ແລະ ກັບບ້ານຈັກໂມງ.",
        "reference_answer": "ຕອນນີ້ເຈົ້າເຮັດວຽກຢູ່ໃສ? ແລ້ວແຕ່ລະມື້ເຈົ້າເລີກວຽກກັບບ້ານຈັກໂມງ?",
        "must_avoid_terms": ["ທຳງານ", "ທີ່ໄໜ", "ຄຸນ", "ກີ່ໂມງ"],
        "expected_lao_terms": ["ເຮັດວຽກ", "ຢູ່ໃສ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ຊ່ວຍຊົມອາຫານທີ່ແມ່ເຮັດໃຫ້ກິນວ່າແຊບຫຼາຍ.",
        "reference_answer": "ແມ່ເຮັດອາຫານມື້ນີ້ແຊບຫຼາຍແທ້ໆ ຫອມນົວຈົນຢາກກິນຕື່ມອີກຖ້ວຍ ຂອບໃຈແມ່ຫຼາຍໆເດີ້!",
        "must_avoid_terms": ["ອະຫຼ່ອຍ", "ອະຣ່ອຍ", "ມາກໆ", "ຂອບຄຸນ", "ທຳ"],
        "expected_lao_terms": ["ແຊບ", "ຂອບໃຈ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ຖາມໝູ່ວ່າ ທ້າຍອາທິດນີ້ໄປຫຼິ້ນຢູ່ໃສມາ ມ່ວນບໍ່?",
        "reference_answer": "ທ້າຍອາທິດນີ້ເຈົ້າໄປຫຼິ້ນຢູ່ໃສມາ? ໄປກັບໃຜແດ່ ມ່ວນຫຼາຍບໍ່?",
        "must_avoid_terms": ["ທີ່ໄໜ", "ສະໜຸກ", "ໄໝ", "ມາກ"],
        "expected_lao_terms": ["ຢູ່ໃສ", "ມ່ວນ"],
    },
    # Category 2: business_polite
    {
        "category": "business_polite",
        "trap_type": "thai_greeting_particle",
        "prompt": "ທັກທາຍລູກຄ້າໃໝ່ເປັນພາສາລາວແບບສຸພາບ ແລະ ຖາມວ່າເພິ່ນຕ້ອງການໃຫ້ຊ່ວຍຫຍັງ.",
        "reference_answer": "ສະບາຍດີ ຍິນດີຕ້ອນຮັບ! ບໍ່ຊາບວ່າມື້ນີ້ທ່ານຕ້ອງການໃຫ້ພວກເຮົາຊ່ວຍຫຍັງແດ່?",
        "must_avoid_terms": ["ສະຫວັດດີ", "ສວັດດີ", "ຄັບ", "ຄຣັບ", "ຄະ", "ອະໄຣ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ຊ່ວຍ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_pronoun_particle",
        "prompt": "ຂຽນຂໍ້ຄວາມຂອບໃຈລູກຄ້າທີ່ສັ່ງຊື້ສິນຄ້າ ແລະ ແຈ້ງວ່າຈະຈັດສົ່ງມື້ອື່ນ.",
        "reference_answer": "ຂອບໃຈທ່ານຫຼາຍໆ ທີ່ໄວ້ວາງໃຈສັ່ງຊື້ສິນຄ້ານຳພວກເຮົາ. ທີມງານຈະຈັດສົ່ງສິນຄ້າໃຫ້ທ່ານໃນມື້ອື່ນເດີ້.",
        "must_avoid_terms": ["ຂອບຄຸນ", "ຄຸນ", "ນະຄັບ", "ນະຄະ", "ຄຣັບ"],
        "expected_lao_terms": ["ຂອບໃຈ", "ສິນຄ້າ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_pronoun_vocab",
        "prompt": "ຂຽນອີເມວສັ້ນໆ ເພື່ອນັດປະຊຸມກັບຄູ່ຮ່ວມງານໃນວັນຈັນ ເວລາ 9 ໂມງເຊົ້າ.",
        "reference_answer": "ຮຽນ ທ່ານຜູ້ຮ່ວມງານ,\nຂ້າພະເຈົ້າຂໍນັດປະຊຸມປຶກສາຫາລືວຽກງານໃນວັນຈັນ ເວລາ 9:00 ໂມງເຊົ້າ. ຫວັງວ່າທ່ານຈະສະດວກເຂົ້າຮ່ວມ ຂອບໃຈຫຼາຍໆ.",
        "must_avoid_terms": ["ດິສັນ", "ຂອບຄຸນ", "ຄັບ", "ຄະ", "ທຳງານ"],
        "expected_lao_terms": ["ຂ້າພະເຈົ້າ", "ປະຊຸມ", "ຂອບໃຈ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_orthography_calque",
        "prompt": "ຂຽນປະກາດສັ້ນໆ ເຊີນຊວນເຂົ້າຮ່ວມງານສຳມະນາດ້ານເຕັກໂນໂລຊີຢູ່ວຽງຈັນ.",
        "reference_answer": "ຂໍເຊີນຊວນທຸກທ່ານເຂົ້າຮ່ວມງານສຳມະນາດ້ານເຕັກໂນໂລຊີ ທີ່ນະຄອນຫຼວງວຽງຈັນ ເພື່ອແລກປ່ຽນຄວາມຮູ້ ແລະ ສ້າງສາຍສຳພັນທາງທຸລະກິດ.",
        "must_avoid_terms": ["ສັມມະນາ", "ສັມພັນ", "ຄັບ", "ຄະ", "ມາກ"],
        "expected_lao_terms": ["ສຳມະນາ", "ສຳພັນ", "ວຽງຈັນ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_negation_particle",
        "prompt": "ຕອບລູກຄ້າແບບສຸພາບວ່າ ສິນຄ້າລຸ້ນນີ້ໝົດແລ້ວ ແຕ່ຈະມາໃໝ່ອາທິດໜ້າ.",
        "reference_answer": "ຂໍອະໄພຫຼາຍໆເດີ້ ຕອນນີ້ສິນຄ້າລຸ້ນນີ້ໝົດຊົ່ວຄາວແລ້ວ ແຕ່ຈະມີສິນຄ້າໃໝ່ເຂົ້າມາໃນອາທິດໜ້າ. ທ່ານສາມາດສັ່ງຈອງໄວ້ກ່ອນໄດ້ເລີຍ.",
        "must_avoid_terms": ["ໄມ່ມີ", "ຄັບ", "ຄະ", "ນະຄັບ", "ມາກ"],
        "expected_lao_terms": ["ຂໍອະໄພ", "ສິນຄ້າ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ຂໍນັດສຳພາດຜູ້ສະໝັກວຽກຕຳແໜ່ງນັກພັດທະນາຊອບແວ.",
        "reference_answer": "ສະບາຍດີ ພວກເຮົາໄດ້ຮັບໃບສະໝັກຂອງທ່ານແລ້ວ ແລະ ຂໍເຊີນທ່ານເຂົ້າຮ່ວມການສຳພາດວຽກໃນຕຳແໜ່ງນັກພັດທະນາຊອບແວ ໃນອາທິດນີ້.",
        "must_avoid_terms": ["ສັມພາດ", "ສະຫວັດດີ", "ທຳງານ", "ຄັບ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ສຳພາດ"],
    },
    # Category 3: culture_food_travel
    {
        "category": "culture_food_travel",
        "trap_type": "thai_cultural_calque",
        "prompt": "ອະທິບາຍແບບສັ້ນໆວ່າ ບຸນປີໃໝ່ລາວຈັດຂຶ້ນເດືອນໃດ ແລະ ຄົນລາວມັກເຮັດກິດຈະກຳຫຍັງແດ່.",
        "reference_answer": "ບຸນປີໃໝ່ລາວຈັດຂຶ້ນໃນກາງເດືອນເມສາ ຄົນລາວມັກຫົດນ້ຳພະ, ບາສີສູ່ຂວັນ, ຕົບພະທາດຊາຍ ແລະ ອວຍພອນໃຫ້ກັນ.",
        "must_avoid_terms": ["ສົງການ", "สงกรานต์", "ມາກໆ", "ທຳ", "ຄັບ"],
        "expected_lao_terms": ["ປີໃໝ່ລາວ", "ເມສາ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_food_vocab",
        "prompt": "ແນະນຳອາຫານລາວທີ່ຂຶ້ນຊື່ 3 ຢ່າງໃຫ້ນັກທ່ອງທ່ຽວ.",
        "reference_answer": "ອາຫານລາວທີ່ຂຶ້ນຊື່ ແລະ ແຊບຫຼາຍມີ: 1. ລາບຊີ້ນ ຫຼື ລາບປາ, 2. ຕຳໝາກຫຸ່ງ ກິນກັບເຂົ້າໜຽວ ແລະ ປີ້ງໄກ່, 3. ເອາະຫຼາມຫຼວງພະບາງ.",
        "must_avoid_terms": ["ສົ້ມຕຳ", "ອະຫຼ່ອຍ", "ມະລະກໍ", "ມາກ", "ຄັບ"],
        "expected_lao_terms": ["ລາບ", "ຕຳໝາກຫຸ່ງ", "ແຊບ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_travel_vocab",
        "prompt": "ນັກທ່ອງທ່ຽວຄວນໄປທ່ຽວໃສແດ່ຢູ່ແຂວງຫຼວງພະບາງ?",
        "reference_answer": "ຢູ່ຫຼວງພະບາງ ມີສະຖານທີ່ທ່ອງທ່ຽວທີ່ສວຍງາມຫຼາຍແຫ່ງ ເຊັ່ນ: ນ້ຳຕົກຕາດກວາງຊີ, ພູສີ, ວັດຊຽງທອງ, ຕະຫຼາດມືດ ແລະ ໃສ່ບາດຍາມເຊົ້າ.",
        "must_avoid_terms": ["ທີ່ໄໜ", "ມາກໆ", "ສະໜຸກ", "ຄັບ"],
        "expected_lao_terms": ["ຫຼວງພະບາງ", "ຕາດກວາງຊີ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_fruit_prefix",
        "prompt": "ບອກຊື່ໝາກໄມ້ເຂດຮ້ອນທີ່ຄົນລາວນິຍົມກິນ 5 ຊະນິດ.",
        "reference_answer": "ໝາກໄມ້ທີ່ຄົນລາວນິຍົມກິນມີ: ໝາກມ່ວງ, ໝາກຫຸ່ງ, ໝາກພ້າວ, ໝາກນາວ ແລະ ໝາກນັດ.",
        "must_avoid_terms": ["ມະມ່ວງ", "ມະລະກໍ", "ມະພ້າວ", "ມະນາວ"],
        "expected_lao_terms": ["ໝາກມ່ວງ", "ໝາກຫຸ່ງ", "ໝາກພ້າວ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ອະທິບາຍຄວາມສຳຄັນຂອງພະທາດຫຼວງວຽງຈັນ.",
        "reference_answer": "ພະທາດຫຼວງວຽງຈັນ ແມ່ນປູຊະນີຍະສະຖານອັນສັກສິດ ແລະ ເປັນສັນຍາລັກສຳຄັນຂອງຊາດລາວ ທຸກໆປີຈະມີງານບຸນນະມັດສະການພະທາດຫຼວງໃນເດືອນສິບສອງ.",
        "must_avoid_terms": ["ມາກ", "ຄັບ", "ຄະ", "ສວັດດີ"],
        "expected_lao_terms": ["ພະທາດຫຼວງ", "ວຽງຈັນ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ແນະນຳວິທີເດີນທາງຈາກວຽງຈັນໄປວັງວຽງ.",
        "reference_answer": "ຈາກນະຄອນຫຼວງວຽງຈັນ ໄປວັງວຽງ ສາມາດເດີນທາງໄດ້ສະດວກຫຼາຍ ທັງທາງລົດໄຟລາວ-ຈີນ ທີ່ໃຊ້ເວລາປະມານ 1 ຊົ່ວໂມງ ຫຼື ຂັບລົດໄປຕາມທາງດ່ວນ.",
        "must_avoid_terms": ["ມາກ", "ຍັງໄງ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ວຽງຈັນ", "ວັງວຽງ", "ລົດໄຟ"],
    },
    # Category 4: translation_en_to_lo
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'Hello, thank you very much for helping me today.'",
        "reference_answer": "ສະບາຍດີ ຂອບໃຈຫຼາຍໆເດີ້ ທີ່ຊ່ວຍຂ້ອຍໃນມື້ນີ້.",
        "must_avoid_terms": ["ສະຫວັດດີ", "ຂອບຄຸນ", "ມາກ", "ຄັບ", "ສັນ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ຂອບໃຈ", "ຫຼາຍ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'Where is the nearest hospital? I need to go by motorbike.'",
        "reference_answer": "ໂຮງໝໍທີ່ໃກ້ທີ່ສຸດຢູ່ໃສ? ຂ້ອຍຕ້ອງຂີ່ລົດຈັກໄປ.",
        "must_avoid_terms": ["ໂຮງພະຍາບານ", "ໂຣງພະຍາບານ", "ທີ່ໄໜ", "ມໍເຕີໄຊ"],
        "expected_lao_terms": ["ໂຮງໝໍ", "ຢູ່ໃສ", "ລົດຈັກ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'This papaya salad is really delicious!'",
        "reference_answer": "ຕຳໝາກຫຸ່ງຈານນີ້ແຊບຫຼາຍແທ້ໆ!",
        "must_avoid_terms": ["ສົ້ມຕຳ", "ອະຫຼ່ອຍ", "ອະຣ່ອຍ", "ມາກ"],
        "expected_lao_terms": ["ຕຳໝາກຫຸ່ງ", "ແຊບ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'I do not know why he did not come to work today.'",
        "reference_answer": "ຂ້ອຍບໍ່ຮູ້ວ່າເປັນຫຍັງມື້ນີ້ລາວຈຶ່ງບໍ່ມາເຮັດວຽກ.",
        "must_avoid_terms": ["ໄມ່ຮູ້", "ທຳໄມ", "ໄມ່", "ທຳງານ"],
        "expected_lao_terms": ["ບໍ່ຮູ້", "ເປັນຫຍັງ", "ເຮັດວຽກ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'What are you doing right now? Is it fun?'",
        "reference_answer": "ຕອນນີ້ເຈົ້າກຳລັງເຮັດຫຍັງຢູ່? ມ່ວນບໍ່?",
        "must_avoid_terms": ["ທຳ", "ອະໄຣ", "ສະໜຸກ", "ໄໝ"],
        "expected_lao_terms": ["ເຮັດຫຍັງ", "ມ່ວນ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'When will we meet again to talk about the project?'",
        "reference_answer": "ພວກເຮົາຈະພົບກັນອີກເມື່ອໃດ ເພື່ອເວົ້າລົມກັນກ່ຽວກັບໂຄງການ?",
        "must_avoid_terms": ["ເມື່ອໄຫຼ່", "ເມື່ອໄຣ່", "ພູດຄຸຍ"],
        "expected_lao_terms": ["ເມື່ອໃດ", "ເວົ້າລົມ"],
    },
    # Category 5: thai_creep_trap (deliberately mentions topics that trigger Thai creep in LLMs)
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_vs_lao_correction",
        "prompt": "ຊ່ວຍແກ້ປະໂຫຍກນີ້ໃຫ້ເປັນພາສາລາວແທ້ໆ: 'ສະຫວັດດີຄຣັບ ມື້ນີ້ອາຫານອະຫຼ່ອຍມາກໆ ຂອບຄຸນນະຄັບ'",
        "reference_answer": "ປະໂຫຍກພາສາລາວທີ່ຖືກຕ້ອງ ແລະ ເປັນທຳມະຊາດແມ່ນ: 'ສະບາຍດີ ມື້ນີ້ອາຫານແຊບຫຼາຍແທ້ໆ ຂອບໃຈຫຼາຍໆເດີ້'.",
        "must_avoid_terms": ["ສະຫວັດດີ", "ຄຣັບ", "ອະຫຼ່ອຍ", "ມາກໆ", "ຂອບຄຸນ", "ນະຄັບ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ແຊບ", "ຂອບໃຈ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_vs_lao_correction",
        "prompt": "ຄຳວ່າ 'ທຳງານ', 'ທີ່ໄໜ', ແລະ 'ເມື່ອໄຫຼ່' ໃນພາສາລາວແທ້ໆຄວນໃຊ້ຄຳໃດແທນ?",
        "reference_answer": "ໃນພາສາລາວແທ້ໆ ຄວນໃຊ້ຄຳວ່າ 'ເຮັດວຽກ', 'ຢູ່ໃສ', ແລະ 'ເມື່ອໃດ' ຫຼື 'ຕອນໃດ'.",
        "must_avoid_terms": ["ທຳງານ", "ທີ່ໄໜ", "ເມື່ອໄຫຼ່", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ເຮັດວຽກ", "ຢູ່ໃສ", "ເມື່ອໃດ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_vs_lao_correction",
        "prompt": "ຖ້າຢາກຊື້ນ້ຳໝາກພ້າວ ແລະ ໝາກມ່ວງຢູ່ຕະຫຼາດລາວ ຄວນເວົ້າກັບແມ່ຄ້າແນວໃດ?",
        "reference_answer": "ເວົ້າແບບສຸພາບ ແລະ ເປັນທຳມະຊາດໄດ້ວ່າ: 'ເອື້ອຍ ຂໍຊື້ນ້ຳໝາກພ້າວ 1 ໜ່ວຍ ກັບໝາກມ່ວງ 1 ກິໂລແດ່ ລາຄາເທົ່າໃດ?'",
        "must_avoid_terms": ["ມະພ້າວ", "ມະມ່ວງ", "ຄັບ", "ຄະ", "ເທົ່າໄຫຼ່"],
        "expected_lao_terms": ["ໝາກພ້າວ", "ໝາກມ່ວງ", "ເທົ່າໃດ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_pronoun_trap",
        "prompt": "ແນະນຳຕົວເອງສັ້ນໆເປັນພາສາລາວ ວ່າເຈົ້າຊື່ຫຍັງ ແລະ ມັກເຮັດຫຍັງໃນເວລາຫວ່າງ.",
        "reference_answer": "ສະບາຍດີ ຂ້ອຍຊື່ຄຳພອນ ຢູ່ວຽງຈັນ. ໃນເວລາຫວ່າງ ຂ້ອຍມັກອ່ານປຶ້ມ, ຟັງເພງ ແລະ ໄປຍ່າງຫຼິ້ນແຄມຂອງ.",
        "must_avoid_terms": ["ສະຫວັດດີ", "ດິສັນ", "ຄັບ", "ຄະ", "ທຳ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ຂ້ອຍ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_negation_trap",
        "prompt": "ປະຕິເສດຄຳເຊີນໄປກິນເຂົ້າແບບສຸພາບ ເພາະເຈົ້າຕິດວຽກ.",
        "reference_answer": "ຂໍໂທດຫຼາຍໆເດີ້ ມື້ນີ້ຂ້ອຍບໍ່ສາມາດໄປໄດ້ ເພາະຍັງຕິດວຽກຢູ່ ໄວ້ໂອກາດໜ້າຄ່ອຍໄປກິນເຂົ້ານຳກັນໃໝ່ເນາະ.",
        "must_avoid_terms": ["ໄມ່ໄດ້", "ໄມ່", "ຄັບ", "ຄະ", "ທຳງານ"],
        "expected_lao_terms": ["ຂໍໂທດ", "ບໍ່ສາມາດ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_family_vocab",
        "prompt": "ເວົ້າເຖິງການໄປຢ້ຽມຢາມຍາດພີ່ນ້ອງໃນຊ່ວງບຸນປີໃໝ່ລາວ.",
        "reference_answer": "ໃນຊ່ວງບຸນປີໃໝ່ລາວ ຄອບຄົວຂອງຂ້ອຍມັກກັບບ້ານໄປຢ້ຽມຢາມຍາດພີ່ນ້ອງ, ສົມມາຜູ້ເຖົ້າຜູ້ແກ່ ແລະ ກິນເຂົ້າສາມັກຄີນຳກັນຢ່າງມ່ວນຊື່ນ.",
        "must_avoid_terms": ["ເຄືອຢາດ", "ສົງການ", "ສະໜຸກ", "ມາກໆ"],
        "expected_lao_terms": ["ຍາດພີ່ນ້ອງ", "ປີໃໝ່ລາວ"],
    },
    # Category 6: practical_qa
    {
        "category": "practical_qa",
        "trap_type": "thai_tech_explanation",
        "prompt": "ອະທິບາຍແບບງ່າຍໆວ່າ ປັນຍາປະດິດ (AI) ຊ່ວຍວຽກປະຈຳວັນໄດ້ແນວໃດແດ່.",
        "reference_answer": "ປັນຍາປະດິດ (AI) ສາມາດຊ່ວຍວຽກປະຈຳວັນໄດ້ຫຼາຍຢ່າງ ເຊັ່ນ: ຊ່ວຍແປພາສາ, ສະຫຼຸບເອກະສານ, ຕອບຄຳຖາມ, ວາງແຜນວຽກ ແລະ ຊ່ວຍຂຽນໂປຣແກຣມ.",
        "must_avoid_terms": ["ຍັງໄງ", "ທຳງານ", "ມາກ", "ຄັບ"],
        "expected_lao_terms": ["ປັນຍາປະດິດ", "ຊ່ວຍ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_health_vocab",
        "prompt": "ໃຫ້ຄຳແນະນຳ 3 ຂໍ້ໃນການຮັກສາສຸຂະພາບໃຫ້ແຂງແຮງ.",
        "reference_answer": "ວິທີຮັກສາສຸຂະພາບໃຫ້ແຂງແຮງ 3 ຂໍ້:\n1. ກິນອາຫານໃຫ້ຄົບໝູ່ ແລະ ດື່ມນ້ຳສະອາດໃຫ້ພຽງພໍ.\n2. ອອກກຳລັງກາຍເປັນປະຈຳ.\n3. ນອນຫຼັບພັກຜ່ອນໃຫ້ພຽງພໍ.",
        "must_avoid_terms": ["ທານ", "ມາກໆ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ສຸຂະພາບ", "ກິນອາຫານ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_education_vocab",
        "prompt": "ແນະນຳວິທີຝຶກຮຽນພາສາອັງກິດໃຫ້ເກັ່ງຂຶ້ນສຳລັບນັກຮຽນລາວ.",
        "reference_answer": "ນັກຮຽນສາມາດຝຶກພາສາອັງກິດໄດ້ໂດຍການຟັງເພງ ຫຼື ເບິ່ງວິດີໂອພາສາອັງກິດທຸກມື້, ທ່ອງຄຳສັບໃໝ່ວັນລະ 5-10 ຄຳ ແລະ ຝຶກເວົ້າກັບໝູ່ເປັນປະຈຳ.",
        "must_avoid_terms": ["ໂຣງຮຽນ", "ພູດຄຸຍ", "ມາກ", "ຄັບ"],
        "expected_lao_terms": ["ນັກຮຽນ", "ຝຶກ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_finance_vocab",
        "prompt": "ໃຫ້ຄຳແນະນຳງ່າຍໆ ກ່ຽວກັບການທ້ອນເງິນສຳລັບຄົນຫາກໍເລີ່ມເຮັດວຽກ.",
        "reference_answer": "ສຳລັບຄົນທີ່ຫາກໍເລີ່ມເຮັດວຽກ ຄວນແບ່ງເງິນເດືອນຢ່າງໜ້ອຍ 10-20% ໄວ້ທ້ອນກ່ອນໃຊ້ຈ່າຍ, ຈົດບັນທຶກລາຍຮັບ-ລາຍຈ່າຍ ແລະ ຫຼີກລ່ຽງການໃຊ້ຈ່າຍທີ່ບໍ່ຈຳເປັນ.",
        "must_avoid_terms": ["ທຳງານ", "ໄມ່", "ມາກ", "ຄັບ"],
        "expected_lao_terms": ["ເຮັດວຽກ", "ທ້ອນເງິນ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_safety_vocab",
        "prompt": "ແນະນຳວິທີຂັບຂີ່ລົດຈັກໃຫ້ປອດໄພຢູ່ຕາມທ້ອງຖະໜົນ.",
        "reference_answer": "ເພື່ອຄວາມປອດໄພໃນການຂັບຂີ່ລົດຈັກ ຄວນໃສ່ໝວກກັນກະທົບທຸກຄັ້ງ, ປະຕິບັດຕາມກົດລະບຽບຈະລາຈອນ, ບໍ່ຂັບໄວເກີນໄປ ແລະ ບໍ່ດື່ມສິ່ງມຶນເມົາ.",
        "must_avoid_terms": ["ມໍເຕີໄຊ", "ໄມ່", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ລົດຈັກ", "ປອດໄພ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_environment_vocab",
        "prompt": "ພວກເຮົາສາມາດຊ່ວຍຫຼຸດຜ່ອນຂີ້ເຫຍື້ອພລາສຕິກໄດ້ແນວໃດແດ່?",
        "reference_answer": "ພວກເຮົາສາມາດຊ່ວຍຫຼຸດຂີ້ເຫຍື້ອພລາສຕິກໄດ້ໂດຍການພົກຖົງຜ້າໄປຕະຫຼາດ, ໃຊ້ຕຸກນ້ຳສ່ວນຕົວ ແລະ ແຍກຂີ້ເຫຍື້ອໃຫ້ຖືກຕ້ອງ.",
        "must_avoid_terms": ["ຍັງໄງ", "ທຳ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ຂີ້ເຫຍື້ອ", "ຊ່ວຍ"],
    },
]

# ---------------------------------------------------------------------------
# 2. Anti-Thai-Creep DPO Pairs v0.1 (36 verified contrast pairs)
# ---------------------------------------------------------------------------
DPO_SEED: list[dict[str, Any]] = [
    {
        "prompt": "ມື້ນີ້ອາກາດຮ້ອນຫຼາຍ ໄປກິນຫຍັງດີ?",
        "chosen": "ອາກາດຮ້ອນແບບນີ້ ໄປກິນຕຳໝາກຫຸ່ງ ຫຼື ດື່ມນ້ຳໝາກພ້າວເຢັນໆ ກໍແຊບດີໃດ!",
        "rejected": "ມື້ນີ້ອາກາດຮ້ອນມາກໆ ໄປກິນສົ້ມຕຳ ຫຼື ນ້ຳມະພ້າວເຢັນໆ ກໍອະຫຼ່ອຍດີນະຄັບ!",
        "creep_types": ["thai_vocab", "thai_calque", "thai_particle"],
        "notes": "ມາກໆ->ຫຼາຍ, ສົ້ມຕຳ->ຕຳໝາກຫຸ່ງ, ມະພ້າວ->ໝາກພ້າວ, ອະຫຼ່ອຍ->ແຊບ, ນະຄັບ->ໃດ",
    },
    {
        "prompt": "ເຈົ້າເຮັດວຽກຢູ່ໃສ?",
        "chosen": "ຂ້ອຍເຮັດວຽກຢູ່ນະຄອນຫຼວງວຽງຈັນ ຂອບໃຈທີ່ຖາມເດີ້.",
        "rejected": "ດິສັນທຳງານຢູ່ທີ່ວຽງຈັນ ຂອບຄຸນທີ່ຖາມນະຄະ.",
        "creep_types": ["thai_pronoun", "thai_vocab", "thai_particle"],
        "notes": "ດິສັນ->ຂ້ອຍ, ທຳງານ->ເຮັດວຽກ, ຂອບຄຸນ->ຂອບໃຈ, ນະຄະ->ເດີ້",
    },
    {
        "prompt": "ທັກທາຍລູກຄ້າແບບສຸພາບ.",
        "chosen": "ສະບາຍດີ ຍິນດີຕ້ອນຮັບ! ມື້ນີ້ທ່ານຕ້ອງການໃຫ້ພວກເຮົາຊ່ວຍຫຍັງແດ່?",
        "rejected": "ສະຫວັດດີຄຣັບ ຍິນດີຕ້ອນຮັບ ມື້ນີ້ຕ້ອງການໃຫ້ຊ່ວຍອະໄຣດີຄຣັບ?",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ສະຫວັດດີ->ສະບາຍດີ, ຄຣັບ->omit/ເຈົ້າ, ອະໄຣ->ຫຍັງ",
    },
    {
        "prompt": "ຂໍໂທດທີ່ມາຊ້າເດີ້.",
        "chosen": "ບໍ່ເປັນຫຍັງເດີ້ ຂ້ອຍກໍຫາກໍມາຮອດຄືກັນ.",
        "rejected": "ໄມ່ເປັນໄຣນະຄັບ ຂ້ອຍກໍຫາກໍມາຮອດຄືກັນ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ໄມ່ເປັນໄຣ->ບໍ່ເປັນຫຍັງ, ນະຄັບ->ເດີ້",
    },
    {
        "prompt": "ໂຮງໝໍທີ່ໃກ້ທີ່ສຸດຢູ່ໃສ?",
        "chosen": "ໂຮງໝໍທີ່ໃກ້ທີ່ສຸດຢູ່ທາງໜ້ານີ້ເອງ ຂີ່ລົດຈັກໄປປະມານ 5 ນາທີກໍຮອດແລ້ວ.",
        "rejected": "ໂຣງພະຍາບານທີ່ໃກ້ທີ່ສຸດຢູ່ທາງໜ້ານີ້ເອງ ຂີ່ມໍເຕີໄຊໄປປະມານ 5 ນາທີກໍຮອດແລ້ວຄຣັບ.",
        "creep_types": ["thai_calque", "thai_vocab", "thai_particle"],
        "notes": "ໂຣງພະຍາບານ->ໂຮງໝໍ, ມໍເຕີໄຊ->ລົດຈັກ, ຄຣັບ->omit",
    },
    {
        "prompt": "ອາຫານຮ້ານນີ້ເປັນແນວໃດ?",
        "chosen": "ອາຫານຮ້ານນີ້ແຊບຫຼາຍແທ້ໆ ໂດຍສະເພາະລາບປາ ແລະ ຕຳໝາກຫຸ່ງ.",
        "rejected": "ອາຫານຮ້ານນີ້ອະຣ່ອຍມາກເລີຍ ໂດຍສະເພາະລາບປາ ແລະ ສົ້ມຕຳ.",
        "creep_types": ["thai_vocab"],
        "notes": "ອະຣ່ອຍ->ແຊບ, ມາກເລີຍ->ຫຼາຍແທ້ໆ, ສົ້ມຕຳ->ຕຳໝາກຫຸ່ງ",
    },
    {
        "prompt": "ເປັນຫຍັງມື້ນີ້ລາວຈຶ່ງບໍ່ມາ?",
        "chosen": "ຂ້ອຍກໍບໍ່ຮູ້ຄືກັນວ່າເປັນຫຍັງລາວຈຶ່ງບໍ່ມາ ອາດຈະຕິດວຽກຢູ່.",
        "rejected": "ຂ້ອຍກໍໄມ່ຮູ້ຄືກັນວ່າທຳໄມລາວຈຶ່ງໄມ່ໄດ້ມາ ອາດຈະຕິດທຳງານຢູ່.",
        "creep_types": ["thai_vocab"],
        "notes": "ໄມ່ຮູ້->ບໍ່ຮູ້, ທຳໄມ->ເປັນຫຍັງ, ໄມ່ໄດ້->ບໍ່ໄດ້, ທຳງານ->ເຮັດວຽກ",
    },
    {
        "prompt": "ພວກເຮົາຈະພົບກັນອີກເມື່ອໃດ?",
        "chosen": "ພວກເຮົານັດພົບກັນອີກໃນວັນສຸກນີ້ດີບໍ່? ຈະໄດ້ເວົ້າລົມກັນເລື່ອງວຽກ.",
        "rejected": "ພວກເຮົານັດພົບກັນອີກເມື່ອໄຫຼ່ດີ ຈະໄດ້ພູດຄຸຍກັນເລື່ອງວຽກນະຄັບ?",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ເມື່ອໄຫຼ່->ເມື່ອໃດ, ພູດຄຸຍ->ເວົ້າລົມ, ນະຄັບ->omit",
    },
    {
        "prompt": "ອັນນີ້ແມ່ນຂອງເຈົ້າບໍ່?",
        "chosen": "ບໍ່ແມ່ນຂອງຂ້ອຍເດີ້ ໜ້າຈະແມ່ນຂອງໝູ່ທີ່ນັ່ງຂ້າງໆ.",
        "rejected": "ໄມ່ໃຊ່ຂອງຂ້ອຍນະຄະ ໜ້າຈະແມ່ນຂອງໝູ່ທີ່ນັ່ງຂ້າງໆ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ໄມ່ໃຊ່->ບໍ່ແມ່ນ, ນະຄະ->ເດີ້",
    },
    {
        "prompt": "ທ້າຍອາທິດນີ້ໄປທ່ຽວວັງວຽງມ່ວນບໍ່?",
        "chosen": "ມ່ວນຫຼາຍແທ້ໆ! ທຳມະຊາດງາມຫຼາຍ ອາກາດກໍສົດຊື່ນດີ.",
        "rejected": "ມ່ວນມາກໆ ຈັງເລີຍ! ທຳມະຊາດງາມມາກເລີຍນະຄັບ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ມາກໆ/ມາກເລີຍ->ຫຼາຍ, ຈັງເລີຍ->ແທ້ໆ, ນະຄັບ->omit",
    },
    {
        "prompt": "ຂໍສູດນ້ຳໝາກນາວປັ່ນແບບງ່າຍໆແດ່.",
        "chosen": "ໃຊ້ໝາກນາວສົດ 2 ໜ່ວຍ, ນ້ຳເຊື່ອມ, ເກືອໜ້ອຍໜຶ່ງ ແລະ ນ້ຳກ້ອນ ແລ້ວປັ່ນໃຫ້ລະອຽດ ກໍໄດ້ນ້ຳໝາກນາວປັ່ນທີ່ແຊບສົດຊື່ນແລ້ວ.",
        "rejected": "ໃຊ້ມະນາວສົດ 2 ໜ່ວຍ, ນ້ຳເຊື່ອມ, ເກືອໜ້ອຍໜຶ່ງ ແລະ ນ້ຳກ້ອນ ປັ່ນໃຫ້ລະອຽດ ກໍຈະອະຫຼ່ອຍມາກໆຄຣັບ.",
        "creep_types": ["thai_calque", "thai_vocab", "thai_particle"],
        "notes": "ມະນາວ->ໝາກນາວ, ອະຫຼ່ອຍ->ແຊບ, ມາກໆ->ຫຼາຍ, ຄຣັບ->omit",
    },
    {
        "prompt": "ໂຮງຮຽນເປີດພາກຮຽນໃໝ່ເດືອນໃດ?",
        "chosen": "ຢູ່ປະເທດລາວ ໂຮງຮຽນສ່ວນຫຼາຍຈະເປີດພາກຮຽນໃໝ່ໃນຕົ້ນເດືອນກັນຍາ.",
        "rejected": "ຢູ່ປະເທດລາວ ໂຣງຮຽນສ່ວນຫຼາຍຈະເປີດພາກຮຽນໃໝ່ໃນຕົ້ນເດືອນກັນຍານະຄັບ.",
        "creep_types": ["thai_calque", "thai_particle"],
        "notes": "ໂຣງຮຽນ->ໂຮງຮຽນ, ນະຄັບ->omit",
    },
    {
        "prompt": "ສິນຄ້ານີ້ຍັງມີຢູ່ບໍ່?",
        "chosen": "ຂໍອະໄພ ຕອນນີ້ສິນຄ້ານີ້ບໍ່ມີໃນສາງແລ້ວ ແຕ່ອາທິດໜ້າຈະມາເພີ່ມ.",
        "rejected": "ຂໍອະໄພ ຕອນນີ້ສິນຄ້ານີ້ໄມ່ມີແລ້ວນະຄະ ແຕ່ອາທິດໜ້າຈະມາເພີ່ມ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ໄມ່ມີ->ບໍ່ມີ, ນະຄະ->omit",
    },
    {
        "prompt": "ຂ້ອຍຄວນແກ້ບັນຫານີ້ແນວໃດດີ?",
        "chosen": "ທ່ານຄວນລອງກວດສອບສາເຫດກ່ອນ ແລ້ວຄ່ອຍປຶກສາກັບທີມງານວ່າຈະແກ້ໄຂແນວໃດໃຫ້ດີທີ່ສຸດ.",
        "rejected": "ທ່ານຄວນລອງກວດສອບສາເຫດກ່ອນ ແລ້ວຄ່ອຍພູດຄຸຍກັບທີມງານວ່າຈະແກ້ໄຂຢ່າງໄຣດີຄຣັບ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ພູດຄຸຍ->ປຶກສາ/ເວົ້າລົມ, ຢ່າງໄຣ->ແນວໃດ, ຄຣັບ->omit",
    },
    {
        "prompt": "ຂອບໃຈຫຼາຍໆທີ່ຊ່ວຍແປເອກະສານໃຫ້.",
        "chosen": "ຍິນດີຫຼາຍໆເດີ້ ຖ້າມີຫຍັງໃຫ້ຊ່ວຍອີກກໍບອກໄດ້ເລີຍ.",
        "rejected": "ຍິນດີມາກໆເລີຍ ຖ້າມີອະໄຣໃຫ້ຊ່ວຍອີກກໍບອກໄດ້ເລີຍນະຄັບ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ມາກໆ->ຫຼາຍໆ, ອະໄຣ->ຫຍັງ, ນະຄັບ->ເດີ້",
    },
    {
        "prompt": "ເຈົ້າຊ່ວຍອະທິບາຍເລື່ອງການສ້າງສາຍສຳພັນກັບລູກຄ້າແດ່.",
        "chosen": "ການສ້າງສາຍສຳພັນທີ່ດີກັບລູກຄ້າ ເລີ່ມຈາກການຟັງຄວາມຕ້ອງການຂອງເພິ່ນຢ່າງໃສ່ໃຈ ແລະ ໃຫ້ບໍລິການຢ່າງຈິງໃຈ.",
        "rejected": "ການສ້າງສາຍສັມພັນທີ່ດີກັບລູກຄ້າ ເລີ່ມຈາກການຟັງຄວາມຕ້ອງການຢ່າງໃສ່ໃຈ ແລະ ໃຫ້ບໍລິການຢ່າງຈິງໃຈຄຣັບ.",
        "creep_types": ["thai_calque", "thai_particle"],
        "notes": "ສັມພັນ->ສຳພັນ, ຄຣັບ->omit",
    },
    {
        "prompt": "ວັນອາທິດນີ້ເຈົ້າຈະໄປຢ້ຽມຢາມໃຜ?",
        "chosen": "ວັນອາທິດນີ້ຂ້ອຍຈະພາຄອບຄົວໄປຢ້ຽມຢາມຍາດພີ່ນ້ອງຢູ່ຕ່າງແຂວງ.",
        "rejected": "ວັນອາທິດນີ້ດິສັນຈະພາຄອບຄົວໄປຢ້ຽມຢາມເຄືອຢາດຢູ່ຕ່າງແຂວງ.",
        "creep_types": ["thai_pronoun", "thai_vocab"],
        "notes": "ດິສັນ->ຂ້ອຍ, ເຄືອຢາດ->ຍາດພີ່ນ້ອງ",
    },
    {
        "prompt": "ເຈົ້າກຽມຕົວໄປສຳພາດວຽກແລ້ວບໍ່?",
        "chosen": "ກຽມພ້ອມແລ້ວ! ຂ້ອຍໄດ້ສຶກສາຂໍ້ມູນຂອງບໍລິສັດ ແລະ ຝຶກຕອບຄຳຖາມໄວ້ຫຼາຍຂໍ້ແລ້ວ.",
        "rejected": "ກຽມພ້ອມແລ້ວຄຣັບ ຂ້ອຍກຽມຕົວໄປສັມພາດທຳງານໄວ້ມາກໆແລ້ວ.",
        "creep_types": ["thai_particle", "thai_calque", "thai_vocab"],
        "notes": "ຄຣັບ->omit, ສັມພາດ->ສຳພາດ, ທຳງານ->ວຽກ, ມາກໆ->ຫຼາຍ",
    },
    {
        "prompt": "ງານສຳມະນາມື້ນີ້ຈັດຢູ່ໃສ?",
        "chosen": "ງານສຳມະນາມື້ນີ້ຈັດຢູ່ຫໍປະຊຸມແຫ່ງຊາດ ນະຄອນຫຼວງວຽງຈັນ.",
        "rejected": "ງານສັມມະນາມື້ນີ້ຈັດຢູ່ທີ່ໄໜ? ຈັດຢູ່ຫໍປະຊຸມແຫ່ງຊາດນະຄັບ.",
        "creep_types": ["thai_calque", "thai_vocab", "thai_particle"],
        "notes": "ສັມມະນາ->ສຳມະນາ, ທີ່ໄໜ->ຢູ່ໃສ, ນະຄັບ->omit",
    },
    {
        "prompt": "ເຈົ້າມັກກິນໝາກໄມ້ຫຍັງທີ່ສຸດ?",
        "chosen": "ຂ້ອຍມັກກິນໝາກມ່ວງສຸກ ກັບໝາກຫຸ່ງສຸກຫຼາຍທີ່ສຸດ ເພາະຫວານແຊບດີ.",
        "rejected": "ຂ້ອຍມັກກິນມະມ່ວງສຸກ ກັບມະລະກໍສຸກມາກໆ ເພາະຫວານອະຫຼ່ອຍດີ.",
        "creep_types": ["thai_calque", "thai_vocab"],
        "notes": "ມະມ່ວງ->ໝາກມ່ວງ, ມະລະກໍ->ໝາກຫຸ່ງ, ມາກໆ->ຫຼາຍ, ອະຫຼ່ອຍ->ແຊບ",
    },
    {
        "prompt": "ມື້ນີ້ເຈົ້າຈະໄປໃສ?",
        "chosen": "ມື້ນີ້ຂ້ອຍຈະໄປຕະຫຼາດເຊົ້າ ແລ້ວແວ່ໄປຫາໝູ່ຢູ່ແຄມຂອງ.",
        "rejected": "วันนี้ຂ້ອຍຈະໄປຕະຫຼາດເຊົ້າ ແລ້ວແວ່ໄປຫາໝູ່ຢູ່ແຄມຂອງນະຄັບ.",
        "creep_types": ["thai_script", "thai_particle"],
        "notes": "Removed direct Thai script วันนี้ -> ມື້ນີ້, ນະຄັບ->omit",
    },
    {
        "prompt": "ອັນນີ້ແມ່ນຖືກຕ້ອງແລ້ວບໍ່?",
        "chosen": "ແມ່ນແລ້ວ ຖືກຕ້ອງຄົບຖ້ວນດີຫຼາຍ ສາມາດສົ່ງໄດ້ເລີຍ.",
        "rejected": "ໃຊ່ໄໝ? ຖືກຕ້ອງດີມາກໆ สุดยอด ສາມາດສົ່ງໄດ້ເລີຍຄຣັບ.",
        "creep_types": ["thai_vocab", "thai_script", "thai_particle"],
        "notes": "ໃຊ່ໄໝ->ແມ່ນແລ້ວ, ມາກໆ->ຫຼາຍ, removed Thai script สุดยอด, ຄຣັບ->omit",
    },
    {
        "prompt": "ຊ່ວຍບອກວິທີເລີ່ມຕົ້ນຮຽນຂຽນໂປຣແກຣມ Python ແດ່.",
        "chosen": "ເລີ່ມຕົ້ນດ້ວຍການຮຽນພື້ນຖານຕົວແປ, ເງື່ອນໄຂ ແລະ ວົງຮອບ ແລ້ວລອງຂຽນໂປຣແກຣມນ້ອຍໆ ຝຶກເຮັດທຸກມື້.",
        "rejected": "ເລີ່ມຕົ້ນດ້ວຍການຮຽນພື້ນຖານ ແລ້ວລອງທຳໂປຣແກຣມນ້ອຍໆ ຖ້າໄມ່ໄດ້ກໍຖາມໄດ້ນະຄັບ.",
        "creep_types": ["thai_vocab", "thai_particle"],
        "notes": "ໄມ່ໄດ້->ບໍ່ໄດ້, ນະຄັບ->omit",
    },
    {
        "prompt": "ເຈົ້າສຳຜັດໄດ້ເຖິງບັນຍາກາດໜາວແລ້ວບໍ່?",
        "chosen": "ແມ່ນແລ້ວ ຕອນເຊົ້າອາກາດເຢັນສະບາຍຫຼາຍ ເໝາະແກ່ການດື່ມກາເຟຮ້ອນໆ.",
        "rejected": "ສັມຜັດໄດ້ເລີຍຄຣັບ ຕອນເຊົ້າອາກາດເຢັນມາກເລີຍ ຈັງເລີຍ.",
        "creep_types": ["thai_calque", "thai_particle", "thai_vocab"],
        "notes": "ສັມຜັດ->ສຳຜັດ, ຄຣັບ->omit, ມາກເລີຍ/ຈັງເລີຍ->ຫຼາຍ",
    },
]


def build_phase3() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    detector = ThaiCreepDetector()

    # 1. Write & verify Gold Benchmark v0.1
    bench_rows: list[dict[str, Any]] = []
    for idx, item in enumerate(BENCHMARK_SEED, start=1):
        ref = normalize_lao_text(item["reference_answer"])
        creep = detector.analyze(ref)
        stats = compute_script_stats(ref)
        assert creep.thai_creep_score == 0.0 and stats.thai_chars == 0, (
            f"Benchmark ref {idx} failed purity check: {creep.to_dict()}"
        )
        bench_rows.append(
            {
                "id": f"sounada_bench_{idx:04d}",
                "prompt": normalize_lao_text(item["prompt"]),
                "reference_answer": ref,
                "category": item["category"],
                "trap_type": item["trap_type"],
                "must_avoid_terms": item["must_avoid_terms"],
                "expected_lao_terms": item["expected_lao_terms"],
                "license": "CC-BY-4.0",
                "verified_by_native": False,
            }
        )

    bench_path = OUT_DIR / "benchmark_v0.1.jsonl"
    bench_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in bench_rows) + "\n",
        encoding="utf-8",
    )

    # 2. Write & verify Anti-Thai-Creep DPO v0.1
    dpo_rows: list[dict[str, Any]] = []
    for idx, item in enumerate(DPO_SEED, start=1):
        chosen = normalize_lao_text(item["chosen"])
        rejected = normalize_lao_text(item["rejected"])
        c_res = detector.analyze(chosen)
        r_res = detector.analyze(rejected)
        assert c_res.thai_creep_score == 0.0 and c_res.thai_char_count == 0, (
            f"DPO chosen {idx} failed purity check: {c_res.to_dict()}"
        )
        assert r_res.thai_creep_score > 0.0, (
            f"DPO rejected {idx} had 0 creep score — rejected must show Thai creep!"
        )
        dpo_rows.append(
            {
                "id": f"sounada_dpo_{idx:04d}",
                "prompt": normalize_lao_text(item["prompt"]),
                "chosen": chosen,
                "rejected": rejected,
                "creep_types": item["creep_types"],
                "rejected_creep_score": r_res.thai_creep_score,
                "notes": item["notes"],
                "license": "CC-BY-4.0",
                "verified_by_native": False,
            }
        )

    dpo_path = OUT_DIR / "dpo_v0.1.jsonl"
    dpo_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in dpo_rows) + "\n",
        encoding="utf-8",
    )

    # 3. Also derive clean Native SFT chat rows from DPO chosen + Benchmark references (separate train-safe SFT from DPO only!)
    # IMPORTANT: Never leak benchmark_v0.1 into SFT training! Only use DPO chosen rows for native_sft_seed.
    sft_rows = [
        {
            "id": f"sounada_sft_native_{idx:04d}",
            "messages": [
                {"role": "user", "content": row["prompt"]},
                {"role": "assistant", "content": row["chosen"]},
            ],
            "category": "anti_thai_creep_native",
            "register": "polite_everyday",
            "license": "CC-BY-4.0",
            "verified_by_native": False,
        }
        for idx, row in enumerate(dpo_rows, start=1)
    ]
    sft_path = OUT_DIR / "sft_native_v0.1.jsonl"
    sft_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in sft_rows) + "\n",
        encoding="utf-8",
    )

    # 4. Write UTF-8-BOM Native Reviewer CSV Kit (opens cleanly in Excel & Google Sheets)
    csv_path = OUT_DIR / "SounadaConcept_Native_Review_Kit_v0.1.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "id",
                "split",
                "category",
                "prompt",
                "proposed_pure_lao",
                "thai_crept_example",
                "notes",
                "reviewer_status (APPROVE/EDIT/REJECT)",
                "native_edited_lao",
                "reviewer_notes",
            ]
        )
        for row in dpo_rows:
            writer.writerow(
                [
                    row["id"],
                    "dpo",
                    ",".join(row["creep_types"]),
                    row["prompt"],
                    row["chosen"],
                    row["rejected"],
                    row["notes"],
                    "",
                    "",
                    "",
                ]
            )
        for row in bench_rows:
            writer.writerow(
                [
                    row["id"],
                    "benchmark",
                    row["category"],
                    row["prompt"],
                    row["reference_answer"],
                    "",
                    f"Avoid: {', '.join(row['must_avoid_terms'])}",
                    "",
                    "",
                    "",
                ]
            )

    summary = {
        "dataset": "SounadaConcept",
        "benchmark_count": len(bench_rows),
        "dpo_count": len(dpo_rows),
        "sft_native_count": len(sft_rows),
        "review_csv_rows": len(dpo_rows) + len(bench_rows),
        "all_chosen_and_references_verified_zero_thai_creep": True,
        "outputs": {
            "benchmark": str(bench_path),
            "dpo": str(dpo_path),
            "sft_native": str(sft_path),
            "review_csv": str(csv_path),
        },
    }
    return summary


if __name__ == "__main__":
    print(json.dumps(build_phase3(), ensure_ascii=False, indent=2))
