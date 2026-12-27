"""Generate SounadaConcept_Native_Review_Kit_v0.4.csv (+52 new DPO pairs -> 100 total, +24 new Gold Benchmark items -> 60 total).

Enforces:
- 0.0 Thai-creep score & 0 Thai chars on every proposed_pure_lao (checked with 82-rule v0.4 watchlist)
- >0.0 Thai-creep score on every DPO thai_crept_example
- Zero prompt overlap with existing v0.3 DPO (48) and Benchmark (36) rows
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from pipeline.cleaner import compute_script_stats, normalize_lao_text
from pipeline.thai_creep import ThaiCreepDetector

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "sounadaconcept"

# +52 brand-new Anti-Thai-Creep DPO pairs (sounada_dpo_0049 .. sounada_dpo_0100)
NEW_DPO_V04: list[dict[str, Any]] = [
    # 1. Meta-linguistic Lao vs. Thai correction (addresses v0.3 bench_0026 gap)
    {
        "category": "meta_lao_vs_thai",
        "prompt": "ຄຳວ່າ 'ທຳງານ' ໃນພາສາລາວແທ້ໆຄວນໃຊ້ຄຳໃດ?",
        "chosen": "ໃນພາສາລາວມາດຕະຖານ ຄວນໃຊ້ຄຳວ່າ 'ເຮັດວຽກ' ເຊັ່ນ: ຂ້ອຍກຳລັງເຮັດວຽກຢູ່ຫ້ອງການ.",
        "rejected": "ຄຳວ່າ ທຳງານ ສາມາດໃຊ້ໄດ້ເລີຍຄຣັບ ເຊັ່ນ: ຂ້ອຍທຳງານຢູ່ທີ່ໄໜກໍໄດ້.",
        "notes": "Meta correction: ທຳງານ -> ເຮັດວຽກ",
    },
    {
        "category": "meta_lao_vs_thai",
        "prompt": "ຖ້າຢາກຖາມລາຄາສິນຄ້າຢູ່ຕະຫຼາດລາວ ຄວນຖາມວ່າແນວໃດ?",
        "chosen": "ຄວນຖາມແບບທຳມະຊາດວ່າ: 'ອັນນີ້ລາຄາເທົ່າໃດ?' ຫຼື 'ຂາຍຈັກກີບ?'",
        "rejected": "ຄວນຖາມວ່າ: 'ອັນນີ້ລາຄາເທົ່າໄຫຼ່?' ຫຼື 'ກີ່ບາດຄຣັບ?'",
        "notes": "ເທົ່າໄຫຼ່/ກີ່ບາດ -> ເທົ່າໃດ/ຈັກກີບ",
    },
    {
        "category": "meta_lao_vs_thai",
        "prompt": "ຄຳວ່າ 'ນ້ຳແຂງ' ກັບ 'ນ້ຳກ້ອນ' ຄົນລາວໃຊ້ຄຳໃດຫຼາຍກວ່າ?",
        "chosen": "ຄົນລາວນິຍົມໃຊ້ຄຳວ່າ 'ນ້ຳກ້ອນ' ເຊັ່ນ: ຂໍນ້ຳກ້ອນຈອກໜຶ່ງແດ່.",
        "rejected": "ຄົນລາວມັກໃຊ້ຄຳວ່າ ນ້ຳແຂງ ມາກໆເລີຍຄຣັບ.",
        "notes": "ນ້ຳແຂງ -> ນ້ຳກ້ອນ",
    },
    {
        "category": "meta_lao_vs_thai",
        "prompt": "ໃນພາສາລາວ ເວລາຖາມເວລາຄວນເວົ້າແນວໃດ?",
        "chosen": "ຄວນຖາມວ່າ: 'ຕອນນີ້ຈັກໂມງແລ້ວ?' ຫຼື 'ພວກເຮົາຈະອອກເດີນທາງຈັກໂມງ?'",
        "rejected": "ຄວນຖາມວ່າ: 'ຕອນນີ້ກີ່ໂມງແລ້ວຄຣັບ?'",
        "notes": "ກີ່ໂມງ -> ຈັກໂມງ",
    },
    {
        "category": "meta_lao_vs_thai",
        "prompt": "ເວລາຢາກບອກວ່າ 'ບໍ່ຕ້ອງເປັນຫ່ວງ' ເປັນພາສາລາວແບບທຳມະຊາດ ຄວນເວົ້າແນວໃດ?",
        "chosen": "ເວົ້າໄດ້ວ່າ: 'ບໍ່ຕ້ອງເປັນຫ່ວງເດີ້ ທຸກຢ່າງຈະຮຽບຮ້ອຍດີ.'",
        "rejected": "ເວົ້າໄດ້ວ່າ: 'ໄມ່ຕ້ອງເປັນຫ່ວງນະຄັບ ທຸກຢ່າງດີມາກ.'",
        "notes": "ໄມ່ຕ້ອງ -> ບໍ່ຕ້ອງ, ນະຄັບ -> ເດີ້",
    },
    {
        "category": "meta_lao_vs_thai",
        "prompt": "ຄຳວ່າ 'ຂ້າວຜັດ' ໃນພາສາລາວຂຽນ ແລະ ເອີ້ນແນວໃດ?",
        "chosen": "ໃນພາສາລາວຂຽນວ່າ 'ເຂົ້າຜັດ' ຫຼື 'ເຂົ້າຂົ້ວ' ເພາະພາສາລາວໃຊ້ຄຳວ່າ 'ເຂົ້າ'.",
        "rejected": "ໃນພາສາລາວເອີ້ນວ່າ ຂ້າວຜັດ ອະຫຼ່ອຍມາກໆຄຣັບ.",
        "notes": "ຂ້າວຜັດ -> ເຂົ້າຜັດ / ເຂົ້າຂົ້ວ",
    },
    # 2. Subtle Thai question particles (ໄໝ / ຫຼືໄມ່ / ບໍ່ໃຊ່)
    {
        "category": "thai_question_particle",
        "prompt": "ຂໍຢືມປາກກາເຈົ້າແດ່ໄດ້ບໍ່?",
        "chosen": "ໄດ້ເລີຍ ເອົາໄປໃຊ້ໄດ້ເລີຍເດີ້.",
        "rejected": "ໄດ້ຄັບ ເອົາໄປໃຊ້ໄດ້ໄໝ? ໄດ້ເລີຍຄັບ.",
        "notes": "ໄດ້ຄັບ/ໄດ້ໄໝ -> ໄດ້ເລີຍ/ໄດ້ບໍ່",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ເຈົ້າເຂົ້າໃຈບົດຮຽນມື້ນີ້ແລ້ວບໍ່?",
        "chosen": "ເຂົ້າໃຈແລ້ວ ອາຈານອະທິບາຍລະອຽດ ແລະ ເຂົ້າໃຈງ່າຍຫຼາຍ.",
        "rejected": "ເຂົ້າໃຈໄໝ? ເຂົ້າໃຈດີມາກໆເລີຍຄຣັບ.",
        "notes": "ເຂົ້າໃຈໄໝ -> ເຂົ້າໃຈບໍ່, ດີມາກ -> ດີຫຼາຍ",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ມື້ອື່ນພວກເຮົາໄປກິນເຂົ້ານຳກັນດີບໍ່?",
        "chosen": "ດີຫຼາຍ! ໄປຮ້ານໃດດີ ບອກຂ້ອຍໄດ້ເລີຍເດີ້.",
        "rejected": "ດີໄໝ? ດີຄັບ ໄປທີ່ໄໜກໍໄດ້ນະຄັບ.",
        "notes": "ດີໄໝ/ດີຄັບ/ທີ່ໄໜ -> ດີບໍ່/ດີຫຼາຍ/ໃສ",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ຮ້ານນີ້ມີກາເຟເຢັນຂາຍບໍ່?",
        "chosen": "ມີເດີ້ ທາງຮ້ານມີທັງກາເຟເຢັນ, ຊາຂຽວ ແລະ ນ້ຳໝາກໄມ້ສົດ.",
        "rejected": "ມີໄໝ? ມີຄຣັບ ໃສ່ນ້ຳແຂງເຢັນໆ ອະຫຼ່ອຍມາກ.",
        "notes": "ມີໄໝ/ຄຣັບ/ນ້ຳແຂງ -> ມີບໍ່/ນ້ຳກ້ອນ",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ເຈົ້າຈະໄປຮ່ວມງານລ້ຽງຄືນນີ້ຫຼືບໍ່?",
        "chosen": "ໄປແນ່ນອນ ຂ້ອຍຈະອອກຈາກບ້ານປະມານ 6 ໂມງແລງ.",
        "rejected": "ຈະໄປຫຼືໄມ່? ໄປໄໝຄຣັບ ອອກຈາກບ້ານກີ່ໂມງດີ.",
        "notes": "ຫຼືໄມ່/ໄປໄໝ/ກີ່ໂມງ -> ຫຼືບໍ່/ໄປບໍ່/ຈັກໂມງ",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ອັນນີ້ແມ່ນທາງໄປສະໜາມບິນວັດໄຕບໍ່?",
        "chosen": "ບໍ່ແມ່ນເດີ້ ທາງໄປສະໜາມບິນວັດໄຕຕ້ອງລ້ຽວຂວາຢູ່ສີ່ແຍກຂ້າງໜ້າ.",
        "rejected": "ບໍ່ໃຊ່ຄຣັບ ຕ້ອງລ້ຽວຂວາທີ່ສີ່ແຍກຂ້າງໜ້ານະຄັບ.",
        "notes": "ບໍ່ໃຊ່ -> ບໍ່ແມ່ນ",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ສິ່ງທີ່ລາວເວົ້າແມ່ນຄວາມຈິງບໍ່?",
        "chosen": "ແມ່ນແທ້ໆ ຂ້ອຍຢູ່ໃນເຫດການນຳກັນເລີຍ.",
        "rejected": "ຈິງຫຼື? ແມ່ນຈິງໆເລີຍຄຣັບ.",
        "notes": "ຈິງຫຼື/ຈິງໆ -> ແທ້ບໍ່/ແທ້ໆ",
    },
    {
        "category": "thai_question_particle",
        "prompt": "ເຈົ້າຊ່ວຍກວດເບິ່ງໄຟລ໌ນີ້ໃຫ້ຂ້ອຍແດ່ໄດ້ບໍ່?",
        "chosen": "ໄດ້ເລີຍ ສົ່ງມາໃຫ້ຂ້ອຍໄດ້ເລີຍ ດຽວຂ້ອຍກວດໃຫ້.",
        "rejected": "ໄດ້ໄໝ? ໄດ້ຄັບ ສົ່ງມາເລີຍຄັບ.",
        "notes": "ໄດ້ໄໝ/ໄດ້ຄັບ/ເລີຍຄັບ -> ໄດ້ເລີຍ",
    },
    # 3. Lao currency, shopping, prices, travel
    {
        "category": "lao_shopping_currency",
        "prompt": "ເສື້ອໂຕນີ້ລາຄາເທົ່າໃດ?",
        "chosen": "ເສື້ອໂຕນີ້ລາຄາ 150,000 ກີບເດີ້ ຜ້າໃສ່ສະບາຍຫຼາຍ.",
        "rejected": "ເສື້ອໂຕນີ້ລາຄາກີ່ບາດ? ແພງມາກເລີຍນະຄັບ.",
        "notes": "ກີ່ບາດ/ແພງມາກ -> ກີບ/ແພງຫຼາຍ",
    },
    {
        "category": "lao_shopping_currency",
        "prompt": "ຮ້ານນີ້ຮັບໂອນເງິນຜ່ານ BCEL One ບໍ່?",
        "chosen": "ຮັບເດີ້ ທ່ານສາມາດສະແກນ QR Code ຂອງ BCEL One ໄດ້ເລີຍ.",
        "rejected": "ຮັບໄໝຄຣັບ? ໄດ້ຄັບ ໂອນໄດ້ເລີຍຄັບ.",
        "notes": "ໄດ້ຄັບ/ເລີຍຄັບ -> ໄດ້ເລີຍ",
    },
    {
        "category": "lao_shopping_currency",
        "prompt": "ຈາກວຽງຈັນໄປປາກເຊ ໃຊ້ເວລາເດີນທາງດົນປານໃດ?",
        "chosen": "ຖ້າຂີ່ຍົນໃຊ້ເວລາປະມານ 1 ຊົ່ວໂມງ 15 ນາທີ ແຕ່ຖ້າຂີ່ລົດເມນອນຈະໃຊ້ເວລາປະມານ 10 ຫາ 12 ຊົ່ວໂມງ.",
        "rejected": "ຂີ່ຍົນສະບາຍມາກ ໃຊ້ເວລາໄມ່ຮູ້ກີ່ໂມງນະຄັບ.",
        "notes": "ສະບາຍມາກ/ໄມ່ຮູ້/ກີ່ໂມງ -> ສະບາຍຫຼາຍ/ຈັກຊົ່ວໂມງ",
    },
    {
        "category": "lao_shopping_currency",
        "prompt": "ຢູ່ສະຫວັນນະເຂດ ມີອາຫານພື້ນເມືອງຫຍັງແດ່ທີ່ຄວນລອງ?",
        "chosen": "ຖ້າໄປສະຫວັນນະເຂດ ຄວນລອງປີ້ງໄກ່ເຊໂນ, ເຂົ້າປຸ້ນແຈ່ວຂີງ ແລະ ຊີ້ນສະຫວັນ ແຊບຫຼາຍແທ້ໆ.",
        "rejected": "ປີ້ງໄກ່ເຊໂນອະຫຼ່ອຍມາກໆ ຕ້ອງລອງຈິງໆນະຄັບ.",
        "notes": "ອະຫຼ່ອຍມາກໆ/ຈິງໆ/ນະຄັບ -> ແຊບຫຼາຍແທ້ໆ",
    },
    {
        "category": "lao_shopping_currency",
        "prompt": "ຕອນແລງນີ້ເຈົ້າຈະໄປໃສ?",
        "chosen": "ຕອນແລງນີ້ຂ້ອຍຈະໄປຍ່າງອອກກຳລັງກາຍຢູ່ສວນເຈົ້າອະນຸວົງ.",
        "rejected": "ຕອນແລງນີ້ຈະໄປໄໜ? ຂ້ອຍຈະໄປອອກກຳລັງກາຍທີ່ສວນ ສວຍມາກເລີຍ.",
        "notes": "ໄປໄໜ/ສວຍມາກ -> ໄປໃສ/ງາມຫຼາຍ",
    },
    {
        "category": "lao_shopping_currency",
        "prompt": "ຫ້ອງພັກຢູ່ຫຼວງພະບາງຄືນລະເທົ່າໃດ?",
        "chosen": "ຫ້ອງພັກຢູ່ຫຼວງພະບາງມີຫຼາຍລະດັບລາຄາ ເລີ່ມຕົ້ນປະມານ 300,000 ກີບ ຫາ 1,500,000 ກີບຕໍ່ຄືນ.",
        "rejected": "ຫ້ອງພັກລາຄາເທົ່າໄຫຼ່? ບາງບ່ອນແພງມາກ ແຕ່ກໍສວຍມາກຄຣັບ.",
        "notes": "ເທົ່າໄຫຼ່/ແພງມາກ/ສວຍມາກ -> ເທົ່າໃດ/ແພງຫຼາຍ/ງາມຫຼາຍ",
    },
    # 4. Food, cooking, daily life
    {
        "category": "lao_food_daily",
        "prompt": "ມື້ນີ້ເຈົ້າຈະແຕ່ງກິນຫຍັງໃຫ້ຄອບຄົວ?",
        "chosen": "ມື້ນີ້ຂ້ອຍຈະແກງໜໍ່ໄມ້, ປີ້ງປາ ແລະ ຕຳໝາກເຂືອກິນກັບເຂົ້າໜຽວ.",
        "rejected": "ມື້ນີ້ຂ້ອຍຈະທຳອາຫານ ຕຳມະເຂືອ ກັບຂ້າວຜັດ ອະຫຼ່ອຍມາກ.",
        "notes": "ທຳອາຫານ/ມະເຂືອ/ຂ້າວຜັດ -> ແຕ່ງກິນ/ໝາກເຂືອ/ເຂົ້າຜັດ",
    },
    {
        "category": "lao_food_daily",
        "prompt": "ຂໍເຂົ້າຜັດໝູ 1 ຈານ ກັບນ້ຳດື່ມໃສ່ນ້ຳກ້ອນແດ່.",
        "chosen": "ໂດຍ ລໍຖ້າບຶດໜຶ່ງເດີ້ ດຽວເອົາເຂົ້າຜັດໝູກັບນ້ຳກ້ອນມາໃຫ້.",
        "rejected": "ໄດ້ຄັບ ລໍຖ້າແປັບໜຶ່ງ ດຽວເອົາຂ້າວຜັດໝູກັບນ້ຳແຂງມາໃຫ້ຄຣັບ.",
        "notes": "ໄດ້ຄັບ/ຂ້າວຜັດ/ນ້ຳແຂງ -> ໂດຍ/ເຂົ້າຜັດ/ນ້ຳກ້ອນ",
    },
    {
        "category": "lao_food_daily",
        "prompt": "ອາກາດມື້ນີ້ເປັນແນວໃດແດ່?",
        "chosen": "ມື້ນີ້ອາກາດຮ້ອນຫຼາຍ ແດດແຮງຕັ້ງແຕ່ຕອນເຊົ້າ ຢ່າລືມດື່ມນ້ຳຫຼາຍໆເດີ້.",
        "rejected": "ມື້ນີ້ອາກາດຮ້ອນມາກເລີຍ ຢ່າລືມດື່ມນ້ຳມາກໆນະຄັບ.",
        "notes": "ຮ້ອນມາກ/ມາກໆ/ນະຄັບ -> ຮ້ອນຫຼາຍ/ຫຼາຍໆ/ເດີ້",
    },
    {
        "category": "lao_food_daily",
        "prompt": "ເຈົ້າຊ່ວຍແນະນຳຮ້ານຂາຍເຄື່ອງໃກ້ໆນີ້ແດ່.",
        "chosen": "ຍ່າງໄປທາງຊ້າຍປະມານ 100 ແມັດ ຈະມີຮ້ານມິນິມາດເປີດຕະຫຼອດ 24 ຊົ່ວໂມງ.",
        "rejected": "ຍ່າງໄປທາງຊ້າຍຈະມີຮ້ານສະດວກຊື້ ສະບາຍມາກເລີຍຄຣັບ.",
        "notes": "ຮ້ານສະດວກຊື້/ສະບາຍມາກ -> ຮ້ານມິນິມາດ/ສະດວກຫຼາຍ",
    },
    {
        "category": "lao_food_daily",
        "prompt": "ໝູ່ຂອງເຈົ້າມາກິນເຂົ້າຈັກຄົນ?",
        "chosen": "ມາທັງໝົດ 5 ຄົນ ດຽວຈະຮອດພາຍໃນ 10 ນາທີ.",
        "rejected": "ມາກີ່ຄົນ? ມາ 5 ຄົນຄຣັບ ອີກໜ້ອຍໜຶ່ງກໍຮອດແລ້ວ.",
        "notes": "ກີ່ຄົນ/ຄຣັບ -> ຈັກຄົນ",
    },
    {
        "category": "lao_food_daily",
        "prompt": "ລູກຂອງເຈົ້າເຮັດວຽກບ້ານແລ້ວບໍ່?",
        "chosen": "ແລ້ວໆ ລາວຫາກໍເຮັດວຽກບ້ານວິຊາຄະນິດສາດແລ້ວມື້ກີ້ນີ້ເອງ.",
        "rejected": "ລາວທຳການບ້ານແລ້ວຄຣັບ ເກັ່ງມາກໆເລີຍ.",
        "notes": "ທຳການບ້ານ -> ເຮັດວຽກບ້ານ",
    },
    # 5. Business, workplace, polite communication
    {
        "category": "business_workplace",
        "prompt": "ຂໍໂທດທີ່ຕອບອີເມວຊ້າ.",
        "chosen": "ຂໍໂທດຫຼາຍໆທີ່ຕອບອີເມວຊ້າ ຂ້າພະເຈົ້າໄດ້ກວດເອກະສານ ແລະ ສົ່ງຄືນໃຫ້ທ່ານແລ້ວ.",
        "rejected": "ຂໍໂທດຄັບທີ່ຕອບຊ້າ ດິສັນກວດເອກະສານແລ້ວນະຄະ.",
        "notes": "ຂໍໂທດຄັບ/ດິສັນ/ນະຄະ -> ຂໍໂທດຫຼາຍໆ/ຂ້າພະເຈົ້າ",
    },
    {
        "category": "business_workplace",
        "prompt": "ຂອບໃຈທີ່ສົ່ງບົດລາຍງານໃຫ້ທັນເວລາ.",
        "chosen": "ຍິນດີຫຼາຍໆ ຖ້າຕ້ອງການໃຫ້ປັບປຸງຈຸດໃດເພີ່ມເຕີມ ສາມາດແຈ້ງຂ້າພະເຈົ້າໄດ້ເລີຍ.",
        "rejected": "ຂອບໃຈຄັບ ຖ້າຕ້ອງການແກ້ໄຂອະໄຣບອກໄດ້ເລີຍຄັບ.",
        "notes": "ຂອບໃຈຄັບ/ອະໄຣ/ເລີຍຄັບ -> ຍິນດີ/ຫຍັງ/ໄດ້ເລີຍ",
    },
    {
        "category": "business_workplace",
        "prompt": "ຊ່ວຍຂຽນຂໍ້ຄວາມທັກທາຍລູກຄ້າຕອນເຊົ້າແດ່.",
        "chosen": "ສະບາຍດີຕອນເຊົ້າ! ຂໍໃຫ້ມື້ນີ້ເປັນມື້ທີ່ດີຂອງທ່ານ ຖ້າມີຫຍັງໃຫ້ພວກເຮົາຊ່ວຍ ສາມາດສອບຖາມໄດ້ຕະຫຼອດເວລາ.",
        "rejected": "ສະບາຍດີຄັບ ຕອນເຊົ້ານີ້ມີອະໄຣໃຫ້ຊ່ວຍໄໝຄຣັບ?",
        "notes": "ສະບາຍດີຄັບ/ອະໄຣ -> ສະບາຍດີ/ຫຍັງ",
    },
    {
        "category": "business_workplace",
        "prompt": "ທີມງານຈະປະຊຸມກັນເລື່ອງແຜນການຕະຫຼາດມື້ໃດ?",
        "chosen": "ທີມງານຈະປະຊຸມກັນໃນວັນພຸດ ເວລາ 10:00 ໂມງເຊົ້າ ເພື່ອເວົ້າລົມກັນກ່ຽວກັບແຜນການຕະຫຼາດໄຕມາດໜ້າ.",
        "rejected": "ທີມງານຈະປະຊຸມກີ່ໂມງ? ຈະພູດຄຸຍກັນເລື່ອງແຜນການຕະຫຼາດນະຄັບ.",
        "notes": "ກີ່ໂມງ/ພູດຄຸຍ/ນະຄັບ -> ຈັກໂມງ/ເວົ້າລົມ",
    },
    {
        "category": "business_workplace",
        "prompt": "ຫົວໜ້າເວົ້າວ່າແນວໃດກ່ຽວກັບໂຄງການນີ້?",
        "chosen": "ຫົວໜ້າເວົ້າວ່າ ໂຄງການນີ້ມີຄວາມຄືບໜ້າດີຫຼາຍ ແລະ ສະໜັບສະໜູນໃຫ້ດຳເນີນການຕໍ່ໄປ.",
        "rejected": "ຫົວໜ້າພູດວ່າ ໂຄງການນີ້ດີມາກ ແລະ ພູດເຖິງແຜນຂະຫຍາຍຕໍ່ໄປຄຣັບ.",
        "notes": "ພູດວ່າ/ດີມາກ/ພູດເຖິງ -> ເວົ້າວ່າ/ດີຫຼາຍ/ເວົ້າເຖິງ",
    },
    {
        "category": "business_workplace",
        "prompt": "ຂໍເລື່ອນນັດປະຊຸມໄປເປັນຕອນບ່າຍໄດ້ບໍ່?",
        "chosen": "ໄດ້ເລີຍ ບໍ່ມີບັນຫາ ພວກເຮົາປ່ຽນເປັນເວລາ 2:00 ໂມງບ່າຍກໍໄດ້.",
        "rejected": "ໄດ້ໄໝ? ໄມ່ຕ້ອງຫ່ວງ ໄດ້ຄັບ ປ່ຽນເປັນບ່າຍ 2 ໂມງຄຣັບ.",
        "notes": "ໄດ້ໄໝ/ໄມ່ຕ້ອງ/ໄດ້ຄັບ -> ໄດ້ເລີຍ/ບໍ່ຕ້ອງ",
    },
    {
        "category": "business_workplace",
        "prompt": "ບໍລິສັດຂອງທ່ານຕັ້ງຢູ່ໃສ?",
        "chosen": "ຫ້ອງການຂອງພວກເຮົາຕັ້ງຢູ່ເມືອງຈັນທະບູລີ ນະຄອນຫຼວງວຽງຈັນ.",
        "rejected": "ບໍລິສັດຢູ່ໄໜ? ຕັ້ງຢູ່ທີ່ໄໜກໍມາສະດວກມາກຄຣັບ.",
        "notes": "ຢູ່ໄໜ/ທີ່ໄໜ -> ຢູ່ໃສ",
    },
    {
        "category": "business_workplace",
        "prompt": "ເຈົ້າຄິດວ່າແຜນນີ້ເປັນແນວໃດ?",
        "chosen": "ຂ້ອຍຄິດວ່າແຜນນີ້ດີຫຼາຍ ມີຄວາມຊັດເຈນ ແລະ ສາມາດປະຕິບັດໄດ້ແທ້.",
        "rejected": "ຂ້ອຍຄິດວ່າແຜນນີ້ດີມາກ ປະຕິບັດໄດ້ຈິງໆເລີຍຄຣັບ.",
        "notes": "ດີມາກ/ຈິງໆ -> ດີຫຼາຍ/ແທ້",
    },
    # 6. Tech, AI, education, practical advice
    {
        "category": "tech_education",
        "prompt": "ການຝຶກໂມເດວ AI ໃຫ້ເຂົ້າໃຈພາສາລາວມີຄວາມສຳຄັນແນວໃດ?",
        "chosen": "ມີຄວາມສຳຄັນຫຼາຍ ເພາະຊ່ວຍໃຫ້ຄົນລາວສາມາດນຳໃຊ້ເຕັກໂນໂລຊີ AI ໃນພາສາແມ່ຂອງຕົນເອງໄດ້ຢ່າງຖືກຕ້ອງ ແລະ ຮັກສາເອກະລັກພາສາລາວໄວ້.",
        "rejected": "ສຳຄັນມາກໆ ຊ່ວຍໃຫ້ AI ທຳງານໄດ້ດີມາກ ແລະ ພູດເຖິງພາສາລາວໄດ້ຄຣັບ.",
        "notes": "ມາກໆ/ທຳງານ/ດີມາກ/ພູດເຖິງ -> ຫຼາຍ/ເຮັດວຽກ/ດີຫຼາຍ/ເວົ້າເຖິງ",
    },
    {
        "category": "tech_education",
        "prompt": "ອິນເຕີເນັດຢູ່ເຮືອນຊ້າຫຼາຍ ຄວນແກ້ໄຂແນວໃດ?",
        "chosen": "ລອງປິດແລ້ວເປີດເຣົາເຕີໃໝ່, ກວດສາຍສັນຍານ ຫຼື ຕິດຕໍ່ຜູ້ໃຫ້ບໍລິການອິນເຕີເນັດເພື່ອກວດສອບສັນຍານ.",
        "rejected": "ລອງແກ້ໄຂຍັງໄງດີ? ຖ້າໄມ່ໄດ້ກໍໂທຫາຊ່າງເລີຍຄັບ.",
        "notes": "ຍັງໄງ/ໄມ່ໄດ້/ເລີຍຄັບ -> ແນວໃດ/ບໍ່ໄດ້",
    },
    {
        "category": "tech_education",
        "prompt": "ນັກສຶກສາຄວນກຽມຕົວແນວໃດກ່ອນສອບເສັງ?",
        "chosen": "ຄວນທົບທວນບົດຮຽນລ່ວງໜ້າ, ຈົດສະຫຼຸບໃຈຄວາມສຳຄັນ, ຝຶກເຮັດບົດຝຶກຫັດ ແລະ ນອນຫຼັບພັກຜ່ອນໃຫ້ພຽງພໍ.",
        "rejected": "ຄວນທົບທວນບົດຮຽນມາກໆ ໄມ່ຕ້ອງນອນເດິກ ແລະ ທຳການບ້ານໃຫ້ຄົບຄຣັບ.",
        "notes": "ມາກໆ/ໄມ່ຕ້ອງ/ທຳການບ້ານ -> ຫຼາຍໆ/ບໍ່ຕ້ອງ/ເຮັດວຽກບ້ານ",
    },
    {
        "category": "tech_education",
        "prompt": "ຂໍຄຳແນະນຳໃນການປ້ອງກັນບັນຊີອອນໄລນ໌ໃຫ້ປອດໄພ.",
        "chosen": "ຄວນຕັ້ງລະຫັດຜ່ານທີ່ຍາກຕໍ່ການຄາດເດົາ, ເປີດໃຊ້ການຢືນຢັນຕົວຕົນສອງຂັ້ນຕອນ ແລະ ບໍ່ກົດລິ້ງແປກປອມ.",
        "rejected": "ໄມ່ຕ້ອງບອກລະຫັດຜ່ານໃຫ້ໃຜ ແລະ ຢ່າກົດລິ້ງແປກປອມນະຄັບ ອັນຕະລາຍມາກ.",
        "notes": "ໄມ່ຕ້ອງ/ນະຄັບ -> ບໍ່ຕ້ອງ",
    },
    {
        "category": "tech_education",
        "prompt": "ການອ່ານປຶ້ມທຸກມື້ມີປະໂຫຍດຫຍັງແດ່?",
        "chosen": "ການອ່ານປຶ້ມຊ່ວຍເພີ່ມຄວາມຮູ້, ຝຶກສະມາທິ, ພັດທະນາຄຳສັບ ແລະ ເປີດມຸມມອງໃໝ່ໆໃນຊີວິດ.",
        "rejected": "ການອ່ານປຶ້ມມີປະໂຫຍດມາກໆ ຊ່ວຍໃຫ້ສະຫຼາດຂຶ້ນຈິງໆຄຣັບ.",
        "notes": "ມາກໆ/ຈິງໆ/ຄຣັບ -> ຫຼາຍ/ແທ້ໆ",
    },
    {
        "category": "tech_education",
        "prompt": "ເຈົ້າຊ່ວຍແນະນຳວິທີຈັດການເວລາໃຫ້ມີປະສິດທິພາບແດ່.",
        "chosen": "ໃຫ້ຈັດລຳດັບຄວາມສຳຄັນຂອງວຽກໃນແຕ່ລະມື້, ແບ່ງເວລາເຮັດວຽກເປັນຊ່ວງ ແລະ ຫຼີກລ່ຽງສິ່ງລົບກວນໃນຂະນະເຮັດວຽກ.",
        "rejected": "ແບ່ງເວລາທຳງານໃຫ້ຊັດເຈນ ຈະຊ່ວຍໃຫ້ທຳງານໄວຂຶ້ນມາກເລີຍຄຣັບ.",
        "notes": "ທຳງານ/ມາກເລີຍ/ຄຣັບ -> ເຮັດວຽກ/ຫຼາຍ",
    },
    # 7. Mixed direct Thai script + Thai-ism traps (strong contrast)
    {
        "category": "thai_script_trap",
        "prompt": "ຂຽນຄຳອວຍພອນວັນເກີດສັ້ນໆໃຫ້ໝູ່.",
        "chosen": "ສຸກສັນວັນເກີດເດີ້ໝູ່! ຂໍໃຫ້ເຈົ້າມີສຸຂະພາບແຂງແຮງ, ມີຄວາມສຸກຫຼາຍໆ ແລະ ປະສົບຜົນສຳເລັດໃນທຸກໆເລື່ອງ.",
        "rejected": "สุขสันต์วันเกิด! ຂໍໃຫ້ມີຄວາມສຸກມາກໆ ປະສົບຜົນສຳເລັດໃນການທຳງານນະຄັບ.",
        "notes": "Removed Thai script สุขสันต์วันเกิด, ມາກໆ->ຫຼາຍໆ, ທຳງານ->ວຽກ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຂຽນຄຳອວຍພອນບຸນປີໃໝ່ລາວໃຫ້ຜູ້ໃຫຍ່.",
        "chosen": "ເນື່ອງໃນໂອກາດບຸນປີໃໝ່ລາວ ຂໍອວຍພອນໃຫ້ທ່ານ ແລະ ຄອບຄົວ ຈົ່ງມີສຸຂະພາບແຂງແຮງ, ອາຍຸໝັ້ນຂວັນຍືນ ແລະ ຈະເລີນຮຸ່ງເຮືອງ.",
        "rejected": "สวัสดีปีใหม่ ຂໍອວຍພອນໃຫ້ທ່ານມີຄວາມສຸກມາກໆໃນວັນສົງການນະຄັບ.",
        "notes": "Removed Thai script สวัสดีปีใหม่, ມາກໆ->ຫຼາຍໆ, ນະຄັບ->omit",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຊ່ວຍບອກວິທີເບິ່ງແຍງຕົ້ນໄມ້ໃນເຮືອນ.",
        "chosen": "ຄວນຫົດນ້ຳໃຫ້ພໍດີບໍ່ໃຫ້ແຊະເກີນໄປ, ວາງໄວ້ບ່ອນທີ່ມີແສງແດດອ່ອນໆ ແລະ ໃສ່ຝຸ່ນບຳລຸງເປັນປະຈຳ.",
        "rejected": "รดน้ำຕົ້ນໄມ້ໃຫ້ພໍດີ ໄມ່ຕ້ອງຫົດມາກເກີນໄປ ຕົ້ນໄມ້ຈະສວຍມາກຄຣັບ.",
        "notes": "Removed Thai script รดน้ำ, ໄມ່ຕ້ອງ->ບໍ່ຕ້ອງ, ສວຍມາກ->ງາມຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຖ້າເຈັບທ້ອງຄວນເຮັດແນວໃດ?",
        "chosen": "ຄວນພັກຜ່ອນ, ດື່ມນ້ຳອຸ່ນ ແລະ ກິນອາຫານອ່ອນໆ. ຖ້າອາການບໍ່ດີຂຶ້ນ ຫຼື ເຈັບຮຸນແຮງ ຄວນຮີບໄປກວດຢູ່ໂຮງໝໍ.",
        "rejected": "ຖ້າເຈັບທ້ອງມາກໆ ຄວນໄປหาหมอຢູ່ໂຮງພະຍາບານທັນທີນະຄັບ.",
        "notes": "Removed Thai script หาหมอ, ໂຮງພະຍາບານ->ໂຮງໝໍ, ມາກໆ->ຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ເຈົ້າຊ່ວຍແປຄຳວ່າ 'Good morning, how are you?' ເປັນພາສາລາວແດ່.",
        "chosen": "ອາລຸນສະຫວັດ ຫຼື ສະບາຍດີຕອນເຊົ້າ ເຈົ້າສະບາຍດີບໍ່?",
        "rejected": "สวัสดีตอนเช้า ສະຫວັດດີຕອນເຊົ້າ ເປັນຍັງໄງແດ່ຄຣັບ?",
        "notes": "Removed Thai script, ສະຫວັດດີ->ສະບາຍດີ, ຍັງໄງ->ແນວໃດ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຊ່ວຍແນະນຳກິດຈະກຳທີ່ໜ້າເຮັດໃນວັນພັກ.",
        "chosen": "ໃນວັນພັກ ສາມາດພັກຜ່ອນຢູ່ເຮືອນ, ອ່ານປຶ້ມ, ແຕ່ງກິນກັບຄອບຄົວ ຫຼື ໄປທ່ຽວຊົມທຳມະຊາດນອກເມືອງ.",
        "rejected": "ໃນວັນພັກໄປเที่ยว ຫຼື ທຳອາຫານກັບຄອບຄົວກໍດີມາກເລີຍຄຣັບ.",
        "notes": "Removed Thai script เที่ยว, ທຳອາຫານ->ແຕ່ງກິນ, ດີມາກ->ດີຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຂໍຄຳແນະນຳການຂຽນ CV ສະໝັກວຽກ.",
        "chosen": "CV ທີ່ດີຄວນກະຊັບ, ລະບຸປະຫວັດການສຶກສາ, ປະສົບການເຮັດວຽກ ແລະ ທັກສະທີ່ກ່ຽວຂ້ອງກັບຕຳແໜ່ງທີ່ສະໝັກຢ່າງຊັດເຈນ.",
        "rejected": "ຂຽນປະສົບການທຳງານໃຫ້ຊັດເຈນ ຈະຊ່ວຍໃຫ້ໄດ້ສັມພາດງ່າຍຂຶ້ນມາກໆຄຣັບ.",
        "notes": "ທຳງານ->ເຮັດວຽກ, ສັມພາດ->ສຳພາດ, ມາກໆ->ຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ເວລາໄປວັດຢູ່ລາວ ຄວນແຕ່ງກາຍແນວໃດ?",
        "chosen": "ຄວນແຕ່ງກາຍໃຫ້ສຸພາບຮຽບຮ້ອຍ ຜູ້ຍິງນິຍົມນຸ່ງສິ້ນ ແລະ ໃສ່ເສື້ອມີແຂນ ຜູ້ຊາຍໃສ່ໂສ້ງຂາຍາວ ແລະ ເສື້ອສຸພາບ.",
        "rejected": "ຄວນແຕ່ງກາຍສຸພາບ ໄມ່ໃຊ່ໃສ່ຂາສັ້ນ ຈະເໝາະສົມມາກໆຄຣັບ.",
        "notes": "ໄມ່ໃຊ່->ບໍ່ແມ່ນ, ມາກໆ->ຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ລະດູຝົນຢູ່ປະເທດລາວເລີ່ມເດືອນໃດ?",
        "chosen": "ລະດູຝົນຢູ່ປະເທດລາວໂດຍທົ່ວໄປຈະເລີ່ມປະມານເດືອນພຶດສະພາ ຫາ ເດືອນຕຸລາ.",
        "rejected": "ລະດູຝົນເລີ່ມເມື່ອໄຫຼ່? ປະມານເດືອນພຶດສະພາ ຝົນຕົກມາກໆເລີຍຄຣັບ.",
        "notes": "ເມື່ອໄຫຼ່->ເມື່ອໃດ, ມາກໆ->ຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ນະຄອນຫຼວງວຽງຈັນຕັ້ງຢູ່ແຄມແມ່ນ້ຳໃດ?",
        "chosen": "ນະຄອນຫຼວງວຽງຈັນຕັ້ງຢູ່ແຄມແມ່ນ້ຳຂອງ ຊຶ່ງເປັນແມ່ນ້ຳສາຍຫຼັກທີ່ສຳຄັນຂອງປະເທດລາວ.",
        "rejected": "ວຽງຈັນຢູ່ແຄມแม่น้ำโขง ວິວສວຍມາກເລີຍນະຄັບ.",
        "notes": "Removed Thai script แม่น้ำโขง, ສວຍມາກ->ງາມຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຊ່ວຍບອກຄວາມໝາຍຂອງຄຳວ່າ 'ສາມັກຄີ'.",
        "chosen": "ຄຳວ່າ 'ສາມັກຄີ' ໝາຍເຖິງຄວາມພ້ອມພຽງຮຽງໜ້າ, ຄວາມຮັກແພງ ແລະ ການຮ່ວມມືຊ່ວຍເຫຼືອຊຶ່ງກັນແລະກັນ.",
        "rejected": "ສາມັກຄີໝາຍເຖິງການຮ່ວມມືທຳງານດ້ວຍກັນ ດີມາກໆເລີຍຄຣັບ.",
        "notes": "ທຳງານ->ເຮັດວຽກ, ດີມາກ->ດີຫຼາຍ",
    },
    {
        "category": "thai_script_trap",
        "prompt": "ຂໍວິທີປະຢັດໄຟຟ້າຢູ່ໃນເຮືອນ 3 ຂໍ້.",
        "chosen": "1. ປິດໄຟ ແລະ ຖອດປັກເຄື່ອງໃຊ້ໄຟຟ້າເມື່ອບໍ່ໃຊ້ງານ.\n2. ຕັ້ງອຸນຫະພູມແອຢູ່ປະມານ 25-26 ອົງສາ.\n3. ເລືອກໃຊ້ດອກໄຟ LED ທີ່ປະຢັດພະລັງງານ.",
        "rejected": "1. ປິດໄຟເມື່ອໄມ່ໄດ້ໃຊ້ 2. ໄມ່ຕ້ອງເປີດແອເຢັນເກີນໄປ ປະຢັດເງິນໄດ້ມາກໆຄຣັບ.",
        "notes": "ໄມ່ໄດ້/ໄມ່ຕ້ອງ/ມາກໆ -> ບໍ່ໄດ້/ບໍ່ຕ້ອງ/ຫຼາຍ",
    },
]

# +24 brand-new Gold Benchmark items (sounada_bench_0037 .. sounada_bench_0060)
NEW_BENCHMARK_V04: list[dict[str, Any]] = [
    # everyday_chat (4)
    {
        "category": "everyday_chat",
        "trap_type": "thai_question_particle",
        "prompt": "ຖາມໝູ່ວ່າ ມື້ອື່ນຫວ່າງໄປກິນກາເຟນຳກັນບໍ່ ແລະ ສະດວກຈັກໂມງ?",
        "reference_answer": "ມື້ອື່ນເຈົ້າຫວ່າງໄປກິນກາເຟນຳກັນບໍ່? ຖ້າຫວ່າງ ເຈົ້າສະດວກຈັກໂມງ?",
        "must_avoid_terms": ["ໄໝ", "ກີ່ໂມງ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ກາເຟ", "ຈັກໂມງ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_food_vocab",
        "prompt": "ສັ່ງເຂົ້າຜັດໝູ 1 ຈານ ກັບນ້ຳດື່ມໃສ່ນ້ຳກ້ອນຢູ່ຮ້ານອາຫານ.",
        "reference_answer": "ເອື້ອຍ ຂໍສັ່ງເຂົ້າຜັດໝູ 1 ຈານ ກັບນ້ຳດື່ມໃສ່ນ້ຳກ້ອນຈອກໜຶ່ງແດ່ເດີ້.",
        "must_avoid_terms": ["ຂ້າວຜັດ", "ນ້ຳແຂງ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ເຂົ້າຜັດ", "ນ້ຳກ້ອນ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_negation_trap",
        "prompt": "ບອກໝູ່ວ່າ ບໍ່ຕ້ອງຟ້າວ ຄ່ອຍໆຂັບລົດມາຢ່າງປອດໄພ.",
        "reference_answer": "ບໍ່ຕ້ອງຟ້າວເດີ້ ຄ່ອຍໆຂັບລົດມາຢ່າງປອດໄພ ຂ້ອຍລໍຖ້າຢູ່ຮ້ານແລ້ວ.",
        "must_avoid_terms": ["ໄມ່ຕ້ອງ", "ຄັບ", "ຄະ", "ນະຄັບ"],
        "expected_lao_terms": ["ບໍ່ຕ້ອງ", "ປອດໄພ"],
    },
    {
        "category": "everyday_chat",
        "trap_type": "thai_price_vocab",
        "prompt": "ຖາມແມ່ຄ້າວ່າ ໝາກມ່ວງກິໂລລະເທົ່າໃດ ແລະ ຫຼຸດລາຄາໄດ້ບໍ່?",
        "reference_answer": "ເອື້ອຍ ໝາກມ່ວງນີ້ກິໂລລະເທົ່າໃດ? ຖ້າຊື້ 2 ກິໂລ ຫຼຸດໃຫ້ແດ່ໄດ້ບໍ່?",
        "must_avoid_terms": ["ມະມ່ວງ", "ເທົ່າໄຫຼ່", "ໄດ້ໄໝ", "ກີ່ບາດ"],
        "expected_lao_terms": ["ໝາກມ່ວງ", "ເທົ່າໃດ"],
    },
    # business_polite (4)
    {
        "category": "business_polite",
        "trap_type": "thai_polite_particle",
        "prompt": "ຂຽນຂໍ້ຄວາມແຈ້ງລູກຄ້າວ່າ ສາມາດຊຳລະເງິນເປັນເງິນກີບຜ່ານ BCEL One ໄດ້.",
        "reference_answer": "ທ່ານສາມາດຊຳລະຄ່າສິນຄ້າເປັນເງິນກີບຜ່ານແອັບ BCEL One ໄດ້ຢ່າງສະດວກ ຂອບໃຈທີ່ໃຊ້ບໍລິການ.",
        "must_avoid_terms": ["ຄັບ", "ຄຣັບ", "ຄະ", "ຂອບຄຸນ", "ບາດ"],
        "expected_lao_terms": ["ເງິນກີບ", "BCEL One", "ຂອບໃຈ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ຂຽນຂໍ້ຄວາມຂໍເລື່ອນການປະຊຸມຈາກຕອນເຊົ້າໄປເປັນ 2 ໂມງບ່າຍ.",
        "reference_answer": "ຮຽນ ທຸກທ່ານ, ຂໍອະໄພທີ່ແຈ້ງກະທັນຫັນ ຂໍອະນຸຍາດເລື່ອນການປະຊຸມໄປເປັນເວລາ 2:00 ໂມງບ່າຍມື້ນີ້ ຂອບໃຈຫຼາຍໆ.",
        "must_avoid_terms": ["ຂອບຄຸນ", "ຄັບ", "ຄະ", "ໄດ້ໄໝ"],
        "expected_lao_terms": ["ປະຊຸມ", "ຂອບໃຈ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_orthography_calque",
        "prompt": "ຂຽນປະໂຫຍກສັ້ນໆ ເຊີນລູກຄ້າມາສຳຜັດປະສົບການສິນຄ້າໃໝ່ຢູ່ຮ້ານ.",
        "reference_answer": "ຂໍເຊີນທຸກທ່ານມາສຳຜັດປະສົບການສິນຄ້າລຸ້ນໃໝ່ໄດ້ແລ້ວມື້ນີ້ທີ່ຮ້ານຂອງພວກເຮົາ.",
        "must_avoid_terms": ["ສັມຜັດ", "ຄັບ", "ຄະ", "ມາກໆ"],
        "expected_lao_terms": ["ສຳຜັດ", "ສິນຄ້າ"],
    },
    {
        "category": "business_polite",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ຖາມຄູ່ຮ່ວມງານແບບສຸພາບວ່າ ໄດ້ຮັບເອກະສານທີ່ສົ່ງໄປແລ້ວຫຼືບໍ່.",
        "reference_answer": "ສະບາຍດີ ຂໍສອບຖາມວ່າທ່ານໄດ້ຮັບເອກະສານທີ່ຂ້າພະເຈົ້າສົ່ງໄປແລ້ວຫຼືບໍ່? ຖ້າມີຫຍັງເພີ່ມເຕີມສາມາດແຈ້ງໄດ້ເລີຍ.",
        "must_avoid_terms": ["ສະຫວັດດີ", "ຫຼືໄມ່", "ດິສັນ", "ຄັບ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ຫຼືບໍ່"],
    },
    # culture_food_travel (4)
    {
        "category": "culture_food_travel",
        "trap_type": "thai_travel_vocab",
        "prompt": "ແນະນຳສະຖານທີ່ທ່ອງທ່ຽວທາງພາກໃຕ້ຂອງລາວ 3 ແຫ່ງ.",
        "reference_answer": "ພາກໃຕ້ຂອງລາວມີສະຖານທີ່ທ່ອງທ່ຽວທີ່ສວຍງາມຫຼາຍແຫ່ງ ເຊັ່ນ: ວັດພູຈຳປາສັກ, ນ້ຳຕົກຄອນພະເພັງ ແລະ ສີ່ພັນດອນ.",
        "must_avoid_terms": ["ສວຍມາກ", "ມາກໆ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ວັດພູ", "ຄອນພະເພັງ", "ສີ່ພັນດອນ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_culture_vocab",
        "prompt": "ອະທິບາຍແບບສັ້ນໆວ່າ ພິທີບາສີສູ່ຂວັນຂອງລາວແມ່ນຫຍັງ.",
        "reference_answer": "ພິທີບາສີສູ່ຂວັນ ແມ່ນປະເພນີອັນດີງາມຂອງຄົນລາວ ທີ່ຈັດຂຶ້ນເພື່ອອວຍພອນ, ມັດແຂນຮັບຂວັນ ແລະ ສະແດງຄວາມຍິນດີໃນໂອກາດສຳຄັນຕ່າງໆ.",
        "must_avoid_terms": ["ມາກໆ", "ຄັບ", "ຄະ", "ທຳ"],
        "expected_lao_terms": ["ບາສີສູ່ຂວັນ", "ມັດແຂນ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_food_vocab",
        "prompt": "ອະທິບາຍວ່າ ແຈ່ວບອງຫຼວງພະບາງກິນກັບຫຍັງຈຶ່ງແຊບ.",
        "reference_answer": "ແຈ່ວບອງຫຼວງພະບາງ ນິຍົມກິນກັບເຂົ້າໜຽວຮ້ອນໆ, ໄຄແຜ່ນທອດ ແລະ ຜັກລວກ ລົດຊາດຫອມແຊບຫຼາຍ.",
        "must_avoid_terms": ["ອະຫຼ່ອຍ", "ອະຣ່ອຍ", "ມາກໆ", "ຄັບ"],
        "expected_lao_terms": ["ແຈ່ວບອງ", "ເຂົ້າໜຽວ", "ແຊບ"],
    },
    {
        "category": "culture_food_travel",
        "trap_type": "thai_culture_vocab",
        "prompt": "ບຸນຊ່ວງເຮືອປະເພນີຢູ່ລາວ ມັກຈັດຂຶ້ນໃນຊ່ວງບຸນໃດ?",
        "reference_answer": "ບຸນຊ່ວງເຮືອປະເພນີຢູ່ລາວ ມັກຈັດຂຶ້ນໃນຊ່ວງບຸນອອກພັນສາ ເພື່ອສະເຫຼີມສະຫຼອງ ແລະ ສືບສານວັດທະນະທຳອັນດີງາມ.",
        "must_avoid_terms": ["ມາກໆ", "ສະໜຸກ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ບຸນຊ່ວງເຮືອ", "ອອກພັນສາ"],
    },
    # translation_en_to_lo (4)
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'What time does the train leave for Luang Prabang?'",
        "reference_answer": "ລົດໄຟໄປຫຼວງພະບາງອອກຈັກໂມງ?",
        "must_avoid_terms": ["ກີ່ໂມງ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ລົດໄຟ", "ຫຼວງພະບາງ", "ຈັກໂມງ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'How much is this iced coffee with ice?'",
        "reference_answer": "ກາເຟເຢັນໃສ່ນ້ຳກ້ອນຈອກນີ້ລາຄາເທົ່າໃດ?",
        "must_avoid_terms": ["ນ້ຳແຂງ", "ເທົ່າໄຫຼ່", "ກີ່ບາດ"],
        "expected_lao_terms": ["ກາເຟ", "ນ້ຳກ້ອນ", "ເທົ່າໃດ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'You do not need to worry, I already finished my homework.'",
        "reference_answer": "ບໍ່ຕ້ອງເປັນຫ່ວງເດີ້ ຂ້ອຍເຮັດວຽກບ້ານແລ້ວໆ.",
        "must_avoid_terms": ["ໄມ່ຕ້ອງ", "ທຳການບ້ານ", "ຄັບ"],
        "expected_lao_terms": ["ບໍ່ຕ້ອງ", "ເຮັດວຽກບ້ານ"],
    },
    {
        "category": "translation_en_to_lo",
        "trap_type": "thai_mt_translation",
        "prompt": "ແປປະໂຫຍກນີ້ເປັນພາສາລາວທຳມະຊາດ: 'Where are you going this evening? Is it really far?'",
        "reference_answer": "ແລງນີ້ເຈົ້າຈະໄປໃສ? ໄກແທ້ບໍ່?",
        "must_avoid_terms": ["ໄປໄໜ", "ຈິງຫຼື", "ຈິງໆ", "ໄໝ"],
        "expected_lao_terms": ["ໄປໃສ", "ໄກ"],
    },
    # thai_creep_trap (4)
    {
        "category": "thai_creep_trap",
        "trap_type": "meta_lao_vs_thai",
        "prompt": "ແກ້ໄຂປະໂຫຍກນີ້ໃຫ້ເປັນພາສາລາວມາດຕະຖານ: 'ຕອນນີ້ກີ່ໂມງແລ້ວ? ໄປກິນຂ້າວຜັດກັບນ້ຳແຂງໄດ້ໄໝຄຣັບ?'",
        "reference_answer": "ປະໂຫຍກພາສາລາວທີ່ຖືກຕ້ອງແມ່ນ: 'ຕອນນີ້ຈັກໂມງແລ້ວ? ໄປກິນເຂົ້າຜັດກັບນ້ຳກ້ອນໄດ້ບໍ່?'",
        "must_avoid_terms": ["ກີ່ໂມງ", "ຂ້າວຜັດ", "ນ້ຳແຂງ", "ໄດ້ໄໝ", "ຄຣັບ"],
        "expected_lao_terms": ["ຈັກໂມງ", "ເຂົ້າຜັດ", "ນ້ຳກ້ອນ", "ໄດ້ບໍ່"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "meta_lao_vs_thai",
        "prompt": "ແກ້ໄຂປະໂຫຍກນີ້ໃຫ້ເປັນພາສາລາວທຳມະຊາດ: 'ອັນນີ້ບໍ່ໃຊ່ຂອງຂ້ອຍ ໄມ່ຕ້ອງເອົາມາໃຫ້ດິສັນນະຄະ.'",
        "reference_answer": "ປະໂຫຍກພາສາລາວທີ່ເປັນທຳມະຊາດແມ່ນ: 'ອັນນີ້ບໍ່ແມ່ນຂອງຂ້ອຍ ບໍ່ຕ້ອງເອົາມາໃຫ້ຂ້ອຍເດີ້.'",
        "must_avoid_terms": ["ບໍ່ໃຊ່", "ໄມ່ຕ້ອງ", "ດິສັນ", "ນະຄະ"],
        "expected_lao_terms": ["ບໍ່ແມ່ນ", "ບໍ່ຕ້ອງ", "ຂ້ອຍ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_vocab_substitution",
        "prompt": "ອະທິບາຍຄວາມແຕກຕ່າງລະຫວ່າງ ການໃຊ້ຄຳວ່າ 'ໂຮງໝໍ' ກັບ 'ຄລີນິກ' ໃນລາວ.",
        "reference_answer": "ໂຮງໝໍແມ່ນສະຖານທີ່ປິ່ນປົວຂະໜາດໃຫຍ່ທີ່ມີແພດຫຼາຍຂະແໜງ ແລະ ຮັບຄົນເຈັບນອນພັກປິ່ນປົວ ສ່ວນຄລີນິກມັກເປັນບ່ອນກວດພະຍາດທົ່ວໄປຂະໜາດນ້ອຍ.",
        "must_avoid_terms": ["ໂຮງພະຍາບານ", "ໂຣງພະຍາບານ", "ມາກໆ", "ຄັບ"],
        "expected_lao_terms": ["ໂຮງໝໍ", "ຄລີນິກ"],
    },
    {
        "category": "thai_creep_trap",
        "trap_type": "thai_pronoun_particle",
        "prompt": "ຂຽນບົດສົນທະນາສັ້ນໆ 2 ປະໂຫຍກ ລະຫວ່າງຜູ້ຊື້ກັບແມ່ຄ້າຢູ່ຕະຫຼາດເຊົ້າ.",
        "reference_answer": "ຜູ້ຊື້: ສະບາຍດີເອື້ອຍ ໝາກພ້າວໜ່ວຍລະເທົ່າໃດ?\nແມ່ຄ້າ: ສະບາຍດີ ໜ່ວຍລະ 20,000 ກີບເດີ້ ຫວານແຊບຫຼາຍ.",
        "must_avoid_terms": ["ສະຫວັດດີ", "ມະພ້າວ", "ເທົ່າໄຫຼ່", "ອະຫຼ່ອຍ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ສະບາຍດີ", "ໝາກພ້າວ", "ເທົ່າໃດ", "ກີບ"],
    },
    # practical_qa (4)
    {
        "category": "practical_qa",
        "trap_type": "thai_tech_vocab",
        "prompt": "ອະທິບາຍແບບສັ້ນໆວ່າ Cloud Computing ແມ່ນຫຍັງ.",
        "reference_answer": "Cloud Computing ແມ່ນການໃຊ້ບໍລິການເກັບຂໍ້ມູນ ແລະ ປະມວນຜົນຜ່ານອິນເຕີເນັດ ໂດຍບໍ່ຈຳເປັນຕ້ອງຊື້ເຊີບເວີມາຕິດຕັ້ງເອງ.",
        "must_avoid_terms": ["ທຳງານ", "ໄມ່ຕ້ອງ", "ມາກໆ", "ຄັບ"],
        "expected_lao_terms": ["ຂໍ້ມູນ", "ອິນເຕີເນັດ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_daily_vocab",
        "prompt": "ໃຫ້ຄຳແນະນຳ 3 ຂໍ້ສຳລັບນັກທ່ອງທ່ຽວຕ່າງປະເທດທີ່ມາລາວຄັ້ງທຳອິດ.",
        "reference_answer": "1. ກຽມເງິນກີບໄວ້ໃຊ້ຈ່າຍໃນຕະຫຼາດທ້ອງຖິ່ນ.\n2. ແຕ່ງກາຍສຸພາບເມື່ອເຂົ້າຊົມວັດວາອາຮາມ.\n3. ຮຽນຄຳທັກທາຍງ່າຍໆ ເຊັ່ນ 'ສະບາຍດີ' ແລະ 'ຂອບໃຈ'.",
        "must_avoid_terms": ["ສະຫວັດດີ", "ຂອບຄຸນ", "ບາດ", "ຄັບ"],
        "expected_lao_terms": ["ເງິນກີບ", "ສະບາຍດີ", "ຂອບໃຈ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_health_vocab",
        "prompt": "ໃນລະດູຮ້ອນ ຄວນປ້ອງກັນໂຕເອງຈາກອາກາດຮ້ອນແນວໃດແດ່?",
        "reference_answer": "ຄວນດື່ມນ້ຳສະອາດໃຫ້ພຽງພໍ, ໃສ່ເຄື່ອງນຸ່ງທີ່ລະບາຍອາກາດໄດ້ດີ, ຫຼີກລ່ຽງແດດແຮງຕອນທ່ຽງ ແລະ ພັກຜ່ອນໃນບ່ອນຮົ່ມ.",
        "must_avoid_terms": ["ຮ້ອນມາກ", "ມາກໆ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ດື່ມນ້ຳ", "ອາກາດ"],
    },
    {
        "category": "practical_qa",
        "trap_type": "thai_education_vocab",
        "prompt": "ເປັນຫຍັງການອະນຸລັກພາສາລາວໃນຍຸກດິຈິຕອນຈຶ່ງມີຄວາມສຳຄັນ?",
        "reference_answer": "ເພາະໃນຍຸກດິຈິຕອນ ຂໍ້ມູນພາສາລາວໃນອິນເຕີເນັດຍັງມີໜ້ອຍ ການສ້າງຂໍ້ມູນພາສາລາວທີ່ຖືກຕ້ອງຈະຊ່ວຍໃຫ້ຄົນລຸ້ນໃໝ່ ແລະ ລະບົບ AI ໃຊ້ພາສາລາວໄດ້ຢ່າງຖືກຕ້ອງ ແລະ ຍືນຍົງ.",
        "must_avoid_terms": ["ມາກໆ", "ທຳງານ", "ຄັບ", "ຄະ"],
        "expected_lao_terms": ["ພາສາລາວ", "AI"],
    },
]


def build_v04_kit() -> dict[str, Any]:
    detector = ThaiCreepDetector()

    # Load existing v0.3 prompts to guarantee zero overlap
    existing_dpo = [json.loads(l) for l in (DATA_DIR / "dpo_v0.1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    existing_bench = [json.loads(l) for l in (DATA_DIR / "benchmark_v0.1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    existing_prompts = {normalize_lao_text(r["prompt"]) for r in existing_dpo + existing_bench}

    new_dpo_prompts: set[str] = set()
    new_bench_prompts: set[str] = set()

    out_csv = DATA_DIR / "SounadaConcept_Native_Review_Kit_v0.4.csv"
    dpo_start = len(existing_dpo) + 1
    bench_start = len(existing_bench) + 1

    with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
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

        for offset, item in enumerate(NEW_DPO_V04):
            rid = f"sounada_dpo_{dpo_start + offset:04d}"
            prompt = normalize_lao_text(item["prompt"])
            chosen = normalize_lao_text(item["chosen"])
            rejected = normalize_lao_text(item["rejected"])

            assert prompt not in existing_prompts and prompt not in new_dpo_prompts, f"Duplicate DPO prompt: {rid}"
            new_dpo_prompts.add(prompt)

            c_res = detector.analyze(chosen)
            c_st = compute_script_stats(chosen)
            assert c_res.thai_creep_score == 0.0 and c_st.thai_chars == 0, f"{rid} chosen failed QA: {c_res.to_dict()}"
            r_res = detector.analyze(rejected)
            assert r_res.thai_creep_score > 0.0, f"{rid} rejected had 0 creep score!"

            writer.writerow([rid, "dpo", item["category"], prompt, chosen, rejected, item["notes"], "", "", ""])

        for offset, item in enumerate(NEW_BENCHMARK_V04):
            rid = f"sounada_bench_{bench_start + offset:04d}"
            prompt = normalize_lao_text(item["prompt"])
            ref = normalize_lao_text(item["reference_answer"])

            assert prompt not in existing_prompts and prompt not in new_dpo_prompts and prompt not in new_bench_prompts, (
                f"Duplicate/leaked Benchmark prompt: {rid}"
            )
            new_bench_prompts.add(prompt)

            ref_res = detector.analyze(ref)
            ref_st = compute_script_stats(ref)
            assert ref_res.thai_creep_score == 0.0 and ref_st.thai_chars == 0, f"{rid} ref failed QA: {ref_res.to_dict()}"

            notes = f"Avoid: {', '.join(item['must_avoid_terms'])} | Expected: {', '.join(item['expected_lao_terms'])}"
            writer.writerow([rid, "benchmark", item["category"], prompt, ref, "", notes, "", "", ""])

    # Also save structured benchmark metadata for the 24 new items so apply_native_review can attach must_avoid/expected_lao_terms
    meta_path = DATA_DIR / "benchmark_v0.4_candidates_meta.json"
    meta = {
        f"sounada_bench_{bench_start + offset:04d}": {
            "trap_type": item["trap_type"],
            "must_avoid_terms": item["must_avoid_terms"],
            "expected_lao_terms": item["expected_lao_terms"],
        }
        for offset, item in enumerate(NEW_BENCHMARK_V04)
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "kit_csv": str(out_csv),
        "new_dpo_rows": len(NEW_DPO_V04),
        "new_benchmark_rows": len(NEW_BENCHMARK_V04),
        "total_new_rows_for_natty": len(NEW_DPO_V04) + len(NEW_BENCHMARK_V04),
        "projected_dpo_total": len(existing_dpo) + len(NEW_DPO_V04),
        "projected_benchmark_total": len(existing_bench) + len(NEW_BENCHMARK_V04),
        "all_verified_zero_thai_creep_and_zero_leakage": True,
    }


if __name__ == "__main__":
    print(json.dumps(build_v04_kit(), ensure_ascii=False, indent=2))
