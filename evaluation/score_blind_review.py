"""Score Natty's completed blind_review_sheet.csv against blind_review_KEY_do_not_share.json.

Computes unbiased Before (Base Sailor2) vs. After (Sailor2 + SounadaConcept) human win-rate,
tie-rate, and per-category breakdown.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


def score_blind_review(sheet_csv: Path, key_json: Path) -> dict[str, Any]:
    key_raw = json.loads(key_json.read_text(encoding="utf-8"))
    # Support both {"sounada_bench_0001": {"A": "before", "B": "after"}} and list formats
    key_map: dict[str, dict[str, str]] = {}
    if isinstance(key_raw, dict):
        for k, v in key_raw.items():
            if isinstance(v, dict):
                key_map[k] = {mk.upper(): str(mv).lower() for mk, mv in v.items()}
            elif isinstance(v, str):
                # e.g. {"sounada_bench_0001": "A=after,B=before"} or {"id": "after"} (meaning A is after)
                val = v.lower()
                if val in ("after", "finetuned", "sounadaconcept"):
                    key_map[k] = {"A": "after", "B": "before"}
                elif val in ("before", "base"):
                    key_map[k] = {"A": "before", "B": "after"}
    elif isinstance(key_raw, list):
        for item in key_raw:
            iid = item.get("id")
            if iid:
                key_map[iid] = {
                    "A": str(item.get("A", item.get("a", "before"))).lower(),
                    "B": str(item.get("B", item.get("b", "after"))).lower(),
                }

    counts = Counter()
    by_category: dict[str, Counter[str]] = {}
    evaluated = 0
    blank = 0

    with sheet_csv.open("r", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        winner_col = next((c for c in cols if any(w in c.lower() for w in ("winner", "better", "prefer", "choice", "pick"))), None)
        if not winner_col:
            raise ValueError(f"Could not find winner/preference column in {cols}")

        for row in reader:
            rid = (row.get("id") or "").strip()
            cat = (row.get("category") or "general").strip()
            pick = (row.get(winner_col) or "").strip().upper()
            if not pick:
                blank += 1
                continue
            evaluated += 1
            by_category.setdefault(cat, Counter())

            if pick in ("TIE", "SAME", "BOTH", "EQUAL", "DRAW"):
                outcome = "tie"
            elif pick in ("A", "B") and rid in key_map:
                mapped = key_map[rid].get(pick, "unknown")
                outcome = "after_win" if any(t in mapped for t in ("after", "fine", "sounada")) else "before_win"
            else:
                outcome = "other"

            counts[outcome] += 1
            by_category[cat][outcome] += 1

    decisive = counts["after_win"] + counts["before_win"]
    return {
        "dataset": "SounadaConcept",
        "evaluated_items": evaluated,
        "unscored_blank_items": blank,
        "after_wins": counts["after_win"],
        "before_wins": counts["before_win"],
        "ties": counts["tie"],
        "after_win_rate_overall": round(counts["after_win"] / evaluated, 4) if evaluated else 0.0,
        "after_win_rate_decisive": round(counts["after_win"] / decisive, 4) if decisive else 0.0,
        "per_category": {k: dict(v) for k, v in by_category.items()},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score Natty's blind A/B review sheet for SounadaConcept")
    parser.add_argument("--sheet", type=Path, required=True, help="Path to reviewed blind_review_sheet.csv")
    parser.add_argument("--key", type=Path, required=True, help="Path to blind_review_KEY_do_not_share.json")
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON output report")
    args = parser.parse_args(argv)

    result = score_blind_review(args.sheet, args.key)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
