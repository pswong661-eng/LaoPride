"""Apply native Lao reviewer feedback (CSV exported from Google Sheets / Drive) to SounadaConcept splits.

Supports both updating existing rows AND ingesting newly added DPO/benchmark rows (e.g., v0.3):
- Applies APPROVE / EDIT / REJECT decisions to `dpo_v0.1.jsonl` and `benchmark_v0.1.jsonl`
- Appends new reviewed DPO or benchmark rows present in the CSV
- Rebuilds `sft_native_v0.1.jsonl` from approved/edited DPO `chosen` responses
- Enforces Rule 3 (docs/LICENSE_AND_ATTRIBUTION_RULES.md):
  * Every approved/edited native Lao row MUST pass ThaiCreepDetector (0 Thai chars, 0.0 creep score)
  * Zero prompt overlap between training (`dpo`/`sft_native`) and evaluation (`benchmark`)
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


def _assert_pure_lao(detector: ThaiCreepDetector, text: str, row_id: str) -> None:
    cr = detector.analyze(text)
    st = compute_script_stats(text)
    assert cr.thai_creep_score == 0.0 and st.thai_chars == 0, (
        f"Row {row_id} failed Thai-creep QA gate: {cr.to_dict()}"
    )


def apply_review(review_csv: Path) -> dict[str, Any]:
    detector = ThaiCreepDetector()
    dpo_path = DATA_DIR / "dpo_v0.1.jsonl"
    sft_path = DATA_DIR / "sft_native_v0.1.jsonl"
    bench_path = DATA_DIR / "benchmark_v0.1.jsonl"

    dpo_by_id = {r["id"]: r for r in _load_jsonl(dpo_path)}
    bench_by_id = {r["id"]: r for r in _load_jsonl(bench_path)}
    cand_meta_path = DATA_DIR / "benchmark_v0.4_candidates_meta.json"
    cand_meta: dict[str, dict[str, Any]] = (
        json.loads(cand_meta_path.read_text(encoding="utf-8")) if cand_meta_path.exists() else {}
    )

    stats = {
        "dpo_approved": 0,
        "dpo_edited": 0,
        "dpo_rejected": 0,
        "dpo_added": 0,
        "dpo_unreviewed": 0,
        "benchmark_approved": 0,
        "benchmark_edited": 0,
        "benchmark_rejected": 0,
        "benchmark_added": 0,
        "benchmark_unreviewed": 0,
    }

    updated_dpo: list[dict[str, Any]] = []
    updated_bench: list[dict[str, Any]] = []
    seen_dpo_ids: set[str] = set()
    seen_bench_ids: set[str] = set()

    with review_csv.open("r", encoding="utf-8-sig") as fh:
        for rev in csv.DictReader(fh):
            rid = (rev.get("id") or "").strip()
            split = (rev.get("split") or "").strip().lower()
            status = (rev.get("reviewer_status (APPROVE/EDIT/REJECT)") or "").strip().upper()
            prompt = normalize_lao_text(rev.get("prompt") or "")
            proposed = normalize_lao_text(rev.get("proposed_pure_lao") or "")
            rejected_ex = normalize_lao_text(rev.get("thai_crept_example") or "")
            edited = normalize_lao_text(rev.get("native_edited_lao") or "")
            notes = (rev.get("notes") or "").strip()
            rev_notes = (rev.get("reviewer_notes") or "").strip()
            category = (rev.get("category") or "").strip()

            if not rid or split not in ("dpo", "benchmark"):
                continue

            if split == "dpo":
                seen_dpo_ids.add(rid)
                is_new = rid not in dpo_by_id
                row = dict(dpo_by_id.get(rid) or {
                    "id": rid,
                    "prompt": prompt,
                    "chosen": proposed,
                    "rejected": rejected_ex,
                    "creep_types": [c.strip() for c in category.split(",") if c.strip()],
                    "rejected_creep_score": detector.analyze(rejected_ex).thai_creep_score if rejected_ex else 0.0,
                    "notes": notes,
                    "license": "CC-BY-4.0",
                    "verified_by_native": False,
                })
                if status == "REJECT":
                    stats["dpo_rejected"] += 1
                    continue
                if is_new:
                    stats["dpo_added"] += 1
                if status == "EDIT" and edited:
                    _assert_pure_lao(detector, edited, rid)
                    row["chosen"] = edited
                    row["verified_by_native"] = True
                    if rev_notes:
                        row["reviewer_notes"] = rev_notes
                    stats["dpo_edited"] += 1
                elif status == "APPROVE":
                    _assert_pure_lao(detector, row["chosen"], rid)
                    row["verified_by_native"] = True
                    if rev_notes:
                        row["reviewer_notes"] = rev_notes
                    stats["dpo_approved"] += 1
                else:
                    stats["dpo_unreviewed"] += 1
                updated_dpo.append(row)

            elif split == "benchmark":
                seen_bench_ids.add(rid)
                is_new = rid not in bench_by_id
                meta = cand_meta.get(rid, {})
                row = dict(bench_by_id.get(rid) or {
                    "id": rid,
                    "prompt": prompt,
                    "reference_answer": proposed,
                    "category": category or "general",
                    "trap_type": meta.get("trap_type", "native_curated"),
                    "must_avoid_terms": meta.get("must_avoid_terms", []),
                    "expected_lao_terms": meta.get("expected_lao_terms", []),
                    "license": "CC-BY-4.0",
                    "verified_by_native": False,
                })
                if status == "REJECT":
                    stats["benchmark_rejected"] += 1
                    continue
                if is_new:
                    stats["benchmark_added"] += 1
                if status == "EDIT" and edited:
                    _assert_pure_lao(detector, edited, rid)
                    row["reference_answer"] = edited
                    row["verified_by_native"] = True
                    if rev_notes:
                        row["reviewer_notes"] = rev_notes
                    stats["benchmark_edited"] += 1
                elif status == "APPROVE":
                    _assert_pure_lao(detector, row["reference_answer"], rid)
                    row["verified_by_native"] = True
                    if rev_notes:
                        row["reviewer_notes"] = rev_notes
                    stats["benchmark_approved"] += 1
                else:
                    stats["benchmark_unreviewed"] += 1
                updated_bench.append(row)

    # Preserve any existing rows not listed in the CSV, then sort cleanly by ID
    for rid, row in dpo_by_id.items():
        if rid not in seen_dpo_ids:
            updated_dpo.append(row)
    for rid, row in bench_by_id.items():
        if rid not in seen_bench_ids:
            updated_bench.append(row)

    updated_dpo.sort(key=lambda r: r["id"])
    updated_bench.sort(key=lambda r: r["id"])

    # Enforce zero prompt leakage between DPO training and Gold Benchmark
    dpo_prompts = {r["prompt"] for r in updated_dpo}
    bench_prompts = {r["prompt"] for r in updated_bench}
    overlap = dpo_prompts & bench_prompts
    assert not overlap, f"Train/test prompt leakage detected: {overlap}"

    _write_jsonl(dpo_path, updated_dpo)
    _write_jsonl(bench_path, updated_bench)

    # Rebuild sft_native strictly from DPO chosen rows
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

    return {
        "dataset": "SounadaConcept",
        "dpo_total": len(updated_dpo),
        "dpo_verified": sum(1 for r in updated_dpo if r.get("verified_by_native")),
        "sft_native_total": len(updated_sft),
        "sft_native_verified": sum(1 for r in updated_sft if r.get("verified_by_native")),
        "benchmark_total": len(updated_bench),
        "benchmark_verified": sum(1 for r in updated_bench if r.get("verified_by_native")),
        "zero_train_test_leakage": True,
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
