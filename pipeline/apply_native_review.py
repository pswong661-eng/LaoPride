"""Apply native Lao reviewer feedback (CSV exported from Google Sheets) to SounadaConcept splits.

- Applies APPROVE / EDIT / REJECT decisions to `dpo_v0.1.jsonl` and `benchmark_v0.1.jsonl`
- Leaves blank/unreviewed rows untouched (`verified_by_native` unchanged)
- Rebuilds `sft_native_v0.1.jsonl` from approved/edited DPO `chosen` responses
- Verifies every approved/edited native Lao text passes ThaiCreepDetector (0 Thai chars, 0.0 creep score)
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from pipeline.cleaner import compute_script_stats, normalize_lao_text
from pipeline.thai_creep import ThaiCreepDetector

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "sounadaconcept"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )


def apply_review(review_csv: Path) -> dict[str, Any]:
    detector = ThaiCreepDetector()
    dpo_path = DATA_DIR / "dpo_v0.1.jsonl"
    sft_path = DATA_DIR / "sft_native_v0.1.jsonl"
    bench_path = DATA_DIR / "benchmark_v0.1.jsonl"

    dpo_rows = _load_jsonl(dpo_path)
    bench_rows = _load_jsonl(bench_path)

    reviews_by_id: dict[str, dict[str, str]] = {}
    with review_csv.open("r", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            rid = (row.get("id") or "").strip()
            if rid:
                reviews_by_id[rid] = row

    stats = {
        "dpo_approved": 0,
        "dpo_edited": 0,
        "dpo_rejected": 0,
        "dpo_unreviewed": 0,
        "benchmark_approved": 0,
        "benchmark_edited": 0,
        "benchmark_rejected": 0,
        "benchmark_unreviewed": 0,
    }

    # 1. Update DPO
    updated_dpo: list[dict[str, Any]] = []
    for row in dpo_rows:
        rev = reviews_by_id.get(row["id"])
        status = ((rev or {}).get("reviewer_status (APPROVE/EDIT/REJECT)") or "").strip().upper()
        edited = ((rev or {}).get("native_edited_lao") or "").strip()
        notes = ((rev or {}).get("reviewer_notes") or "").strip()

        if status == "REJECT":
            stats["dpo_rejected"] += 1
            continue
        elif status == "EDIT" and edited:
            clean_edited = normalize_lao_text(edited)
            cr = detector.analyze(clean_edited)
            st = compute_script_stats(clean_edited)
            assert cr.thai_creep_score == 0.0 and st.thai_chars == 0, (
                f"Edited DPO {row['id']} failed Thai-creep check: {cr.to_dict()}"
            )
            row["chosen"] = clean_edited
            row["verified_by_native"] = True
            if notes:
                row["reviewer_notes"] = notes
            stats["dpo_edited"] += 1
        elif status == "APPROVE":
            row["verified_by_native"] = True
            if notes:
                row["reviewer_notes"] = notes
            stats["dpo_approved"] += 1
        else:
            stats["dpo_unreviewed"] += 1

        updated_dpo.append(row)

    _write_jsonl(dpo_path, updated_dpo)

    # 2. Rebuild sft_native from updated DPO chosen rows
    updated_sft = [
        {
            "id": f"sounada_sft_native_{idx:04d}",
            "messages": [
                {"role": "user", "content": r["prompt"]},
                {"role": "assistant", "content": r["chosen"]},
            ],
            "category": "anti_thai_creep_native",
            "register": "polite_everyday",
            "license": "CC-BY-4.0",
            "verified_by_native": bool(r.get("verified_by_native", False)),
        }
        for idx, r in enumerate(updated_dpo, start=1)
    ]
    _write_jsonl(sft_path, updated_sft)

    # 3. Update Benchmark (only reviewed rows; keep blank rows untouched)
    updated_bench: list[dict[str, Any]] = []
    for row in bench_rows:
        rev = reviews_by_id.get(row["id"])
        status = ((rev or {}).get("reviewer_status (APPROVE/EDIT/REJECT)") or "").strip().upper()
        edited = ((rev or {}).get("native_edited_lao") or "").strip()
        notes = ((rev or {}).get("reviewer_notes") or "").strip()

        if status == "REJECT":
            stats["benchmark_rejected"] += 1
            continue
        elif status == "EDIT" and edited:
            clean_edited = normalize_lao_text(edited)
            cr = detector.analyze(clean_edited)
            st = compute_script_stats(clean_edited)
            assert cr.thai_creep_score == 0.0 and st.thai_chars == 0, (
                f"Edited Benchmark {row['id']} failed Thai-creep check: {cr.to_dict()}"
            )
            row["reference_answer"] = clean_edited
            row["verified_by_native"] = True
            if notes:
                row["reviewer_notes"] = notes
            stats["benchmark_edited"] += 1
        elif status == "APPROVE":
            row["verified_by_native"] = True
            if notes:
                row["reviewer_notes"] = notes
            stats["benchmark_approved"] += 1
        else:
            stats["benchmark_unreviewed"] += 1

        updated_bench.append(row)

    _write_jsonl(bench_path, updated_bench)

    return {
        "dataset": "SounadaConcept",
        "dpo_total": len(updated_dpo),
        "sft_native_total": len(updated_sft),
        "benchmark_total": len(updated_bench),
        "stats": stats,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply native Lao review CSV to SounadaConcept splits")
    parser.add_argument("--review-csv", type=Path, required=True)
    args = parser.parse_args(argv)
    res = apply_review(args.review_csv)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
