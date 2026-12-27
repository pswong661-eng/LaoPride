"""Unit tests for LaoPride Phase 2 cleaning and Anti-Thai-Creep pipeline."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pipeline.cleaner import (
    check_quality_filters,
    compute_script_stats,
    dedup_key,
    has_mid_syllable_cutoff,
    normalize_lao_text,
)
from pipeline.run_pipeline import run_pipeline
from pipeline.thai_creep import ThaiCreepDetector


class TestLaoCleaner(unittest.TestCase):
    def test_normalize_strips_zwsp_and_fixes_sara_am(self) -> None:
        raw = "\ufeffສະບາຍ\u200bດີ   ຄ\u0ecd\u0eb2   ລາວ\r\n\r\n\r\nແທ້ໆ"
        norm = normalize_lao_text(raw)
        self.assertEqual(norm, "ສະບາຍດີ ຄຳ ລາວ\n\nແທ້ໆ")

    def test_script_stats_pure_lao(self) -> None:
        text = "ນະຄອນຫຼວງວຽງຈັນ ແມ່ນນະຄອນຫຼວງຂອງປະເທດລາວ."
        stats = compute_script_stats(text)
        self.assertEqual(stats.thai_chars, 0)
        self.assertGreater(stats.lao_script_ratio, 0.95)
        self.assertEqual(check_quality_filters(text, stats), [])

    def test_script_stats_detects_thai_script(self) -> None:
        text = "ສະບາຍດີ ນະຄອນຫຼວງວຽງຈັນ สวัสดีครับ ປະເທດລາວ"
        stats = compute_script_stats(text)
        self.assertGreater(stats.thai_chars, 0)
        reasons = check_quality_filters(text, stats)
        self.assertTrue(any(r.startswith("thai_script") for r in reasons))

    def test_mid_syllable_cutoff_detection(self) -> None:
        self.assertTrue(has_mid_syllable_cutoff("ະພໍ່ຂຸນຜາເມືອງ ເຈົ້າເມືອງ"))
        self.assertTrue(has_mid_syllable_cutoff("ໄດ້ນຳກຳລັງເຂົ້າຍຶດເ"))
        self.assertFalse(has_mid_syllable_cutoff("ນະຄອນຫຼວງວຽງຈັນ ແມ່ນນະຄອນຫຼວງຂອງປະເທດລາວ."))

    def test_dedup_key_ignores_whitespace_differences(self) -> None:
        a = "ສະບາຍດີ ປະເທດລາວ"
        b = "ສະບາຍດີ   \u200bປະເທດລາວ\n"
        self.assertEqual(dedup_key(a), dedup_key(b))


class TestThaiCreepDetector(unittest.TestCase):
    def setUp(self) -> None:
        self.detector = ThaiCreepDetector()

    def test_pure_lao_is_clean(self) -> None:
        text = "ສະບາຍດີ! ມື້ນີ້ອາກາດດີຫຼາຍ ພວກເຮົາໄປກິນຕຳໝາກຫຸ່ງ ແລະ ລາບຊີ້ນນຳກັນເດີ້ ຂອບໃຈຫຼາຍໆ."
        res = self.detector.analyze(text)
        self.assertEqual(res.thai_char_count, 0)
        self.assertEqual(res.thai_creep_score, 0.0)
        self.assertEqual(res.severity, "clean")
        self.assertEqual(res.flags, [])

    def test_transliterated_thai_creep_is_rejected(self) -> None:
        text = "ສະຫວັດດີຄຣັບ ມື້ນີ້ອາຫານອະຫຼ່ອຍມາກໆ ຂອບຄຸນນະຄັບ!"
        res = self.detector.analyze(text)
        self.assertEqual(res.thai_char_count, 0)
        self.assertGreaterEqual(res.thai_creep_score, 5.0)
        self.assertEqual(res.severity, "reject")
        patterns = {f.pattern for f in res.flags}
        self.assertIn("ສະຫວັດດີ", patterns)
        self.assertIn("ຄຣັບ", patterns)
        self.assertIn("ອະຫຼ່ອຍ", patterns)
        self.assertIn("ຂອບຄຸນ", patterns)

    def test_subtle_thai_orthography_and_calques_flagged(self) -> None:
        text = "ພວກເຂົາມີສາຍສັມພັນທາງເຄືອຢາດກັນ."
        res = self.detector.analyze(text)
        self.assertEqual(res.severity, "reject")
        patterns = {f.pattern for f in res.flags}
        self.assertIn("ສັມພັນ", patterns)
        self.assertIn("ເຄືອຢາດ", patterns)

    def test_shared_pali_sanskrit_words_not_flagged(self) -> None:
        text = (
            "ລັດຖະບານສົ່ງເສີມການສຶກສາ, ວັດທະນະທຳ, ວັນນະຄະດີ, "
            "ເສດຖະກິດ, ສະຫວັດດີການສັງຄົມ ແລະ ສຸຂະພາບຂອງປະຊາຊົນລາວ."
        )
        res = self.detector.analyze(text)
        self.assertEqual(res.severity, "clean")
        self.assertEqual(res.flags, [])


class TestEndToEndPipeline(unittest.TestCase):
    def test_pipeline_filters_dedups_and_reports(self) -> None:
        records = [
            {"id": "1", "text": "ນະຄອນຫຼວງວຽງຈັນ ແມ່ນນະຄອນຫຼວງຂອງປະເທດລາວ ທີ່ມີວັດທະນະທຳອັນດີງາມ."},
            {"id": "2", "text": "ນະຄອນຫຼວງວຽງຈັນ  ແມ່ນນະຄອນຫຼວງຂອງປະເທດລາວ ທີ່ມີວັດທະນະທຳອັນດີງາມ."},  # duplicate
            {"id": "3", "text": "ສະຫວັດດີຄຣັບ ມື້ນີ້ໄປທຳງານທີ່ໄໜ ອະຫຼ່ອຍມາກໆ ຂອບຄຸນນະຄັບ!"},  # thai creep
            {"id": "4", "text": "ສະບາຍດີ ນີ້ແມ່ນຂໍ້ຄວາມທີ່ມີภาษาไทยປົນຢູ່ໃນປະໂຫຍກນີ້."},  # thai script
            {"id": "5", "text": "ສັ້ນ"},  # too short
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            out_path = tmp_dir / "clean.jsonl"
            flagged_path = tmp_dir / "flagged.jsonl"
            report_path = tmp_dir / "report.json"
            report = run_pipeline(
                iter(records),
                output_path=out_path,
                flagged_path=flagged_path,
                report_path=report_path,
                source_name="unit_test",
                license_name="CC-BY-4.0",
                domain_name="test",
            )
            self.assertEqual(report["total_input_rows"], 5)
            self.assertEqual(report["kept_rows"], 1)
            self.assertEqual(report["rejected_rows"], 4)
            cleaned_lines = [json.loads(line) for line in out_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(cleaned_lines), 1)
            self.assertEqual(cleaned_lines[0]["id"], "1")


class TestPhase3To5Smoke(unittest.TestCase):
    def test_benchmark_scorer_distinguishes_pure_vs_crept(self) -> None:
        from evaluation.score_benchmark import score_predictions

        root = Path(__file__).resolve().parent.parent
        bench_path = root / "data/sounadaconcept/benchmark_v0.1.jsonl"
        bench = [json.loads(line) for line in bench_path.read_text(encoding="utf-8").splitlines() if line.strip()]

        pure_preds = {r["id"]: r["reference_answer"] for r in bench}
        pure_res = score_predictions(bench, pure_preds, model_name="pure_ref")
        self.assertEqual(pure_res["thai_creep_rate"], 0.0)
        self.assertEqual(pure_res["pure_lao_pass_rate"], 1.0)
        self.assertGreaterEqual(pure_res["sounada_pure_lao_score"], 95.0)

        crept_preds = {r["id"]: "ສະຫວັດດີຄຣັບ ອາຫານອະຫຼ່ອຍມາກໆ ຂອບຄຸນນະຄັບ!" for r in bench}
        crept_res = score_predictions(bench, crept_preds, model_name="crept_dummy")
        self.assertEqual(crept_res["thai_creep_rate"], 1.0)
        self.assertEqual(crept_res["pure_lao_pass_rate"], 0.0)
        self.assertLess(crept_res["sounada_pure_lao_score"], 20.0)

    def test_colab_notebook_valid_json_and_python_syntax(self) -> None:
        import ast

        root = Path(__file__).resolve().parent.parent
        nb_path = root / "notebooks/SounadaConcept_Sailor2_8B_Colab.ipynb"
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(nb.get("cells", [])), 8)
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                py_lines = [line for line in cell["source"] if not line.lstrip().startswith(("!", "%"))]
                ast.parse("".join(py_lines))

    def test_hf_release_card_and_manifest_exist(self) -> None:
        root = Path(__file__).resolve().parent.parent
        card = (root / "hf_release/SounadaConcept/README.md").read_text(encoding="utf-8")
        self.assertIn("pretty_name: SounadaConcept", card)
        self.assertIn("license: cc-by-4.0", card)
        manifest = json.loads((root / "hf_release/SounadaConcept/release_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["dataset_name"], "SounadaConcept")
        self.assertGreaterEqual(manifest["total_rows"], 1000)

    def test_v04_expanded_watchlist_and_translationese_filter(self) -> None:
        from pipeline.cleaner import detect_translationese_issues

        det = ThaiCreepDetector()
        self.assertGreaterEqual(len(det.entries), 80)
        res = det.analyze("ຕອນນີ້ກີ່ໂມງແລ້ວ? ໄປກິນຂ້າວຜັດກັບນ້ຳແຂງໄດ້ໄໝຄຣັບ?")
        pats = {f.pattern for f in res.flags}
        self.assertTrue({"ກີ່ໂມງ", "ຂ້າວຜັດ", "ນ້ຳແຂງ", "ໄດ້ໄໝ", "ຄຣັບ"}.issubset(pats))

        self.assertIn("mt_alpaca_calque", detect_translationese_issues("ປຽບທຽບແລະກົງກັນຂ້າມສອງບົດກະວີ"))
        self.assertIn("broken_lao_mt_spacing", detect_translationese_issues("ພວກເຮົາ ນຳ ໃຊ້ ແລະ ກຳ ລັງ ພັດທະນາ"))

    def test_blind_review_scorer_unblinds_correctly(self) -> None:
        from evaluation.score_blind_review import score_blind_review

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            sheet = td / "blind.csv"
            key = td / "key.json"
            sheet.write_text(
                "id,category,winner\n"
                "b1,everyday_chat,A\n"
                "b2,everyday_chat,B\n"
                "b3,practical_qa,TIE\n",
                encoding="utf-8",
            )
            key.write_text(
                json.dumps(
                    {
                        "b1": {"A": "after", "B": "before"},
                        "b2": {"A": "before", "B": "after"},
                        "b3": {"A": "after", "B": "before"},
                    }
                ),
                encoding="utf-8",
            )
            res = score_blind_review(sheet, key)
            self.assertEqual(res["after_wins"], 2)
            self.assertEqual(res["before_wins"], 0)
            self.assertEqual(res["ties"], 1)
            self.assertEqual(res["after_win_rate_decisive"], 1.0)


if __name__ == "__main__":
    unittest.main()
