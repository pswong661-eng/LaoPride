"""Automated SounadaConcept LaoPure Benchmark Scorer.

Evaluates any LLM's predictions (GPT, Claude, Gemini, Grok, Sailor2, Qwen, Gemma)
against the SounadaConcept Gold Benchmark for:
- Thai-creep rate (% of responses with Thai script, watchlist hits, or must_avoid_terms)
- Pure-Lao pass rate (% with 0 Thai creep & >= 0.70 Lao script ratio)
- Expected Lao term recall
- Overall SounadaConcept Pure-Lao Score (0-100)
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from pipeline.cleaner import compute_script_stats, normalize_lao_text
from pipeline.thai_creep import DEFAULT_WATCHLIST_PATH, ThaiCreepDetector


def score_predictions(
    benchmark_rows: list[dict[str, Any]],
    predictions_by_id: dict[str, str],
    *,
    model_name: str = "unknown_model",
    watchlist_path: Path = DEFAULT_WATCHLIST_PATH,
) -> dict[str, Any]:
    detector = ThaiCreepDetector(watchlist_path)

    evaluated = 0
    pure_lao_passes = 0
    thai_creep_hits = 0
    direct_thai_script_hits = 0
    must_avoid_hits = 0
    expected_term_recalls: list[float] = []
    lao_ratios: list[float] = []
    per_category: dict[str, dict[str, int]] = {}
    trigger_counter: Counter[str] = Counter()
    item_results: list[dict[str, Any]] = []

    for item in benchmark_rows:
        item_id = item["id"]
        if item_id not in predictions_by_id:
            continue
        evaluated += 1
        cat = item.get("category", "uncategorized")
        per_category.setdefault(cat, {"total": 0, "pure_pass": 0, "thai_creep": 0})
        per_category[cat]["total"] += 1

        resp = normalize_lao_text(predictions_by_id[item_id])
        stats = compute_script_stats(resp)
        creep = detector.analyze(resp)
        lao_ratios.append(stats.lao_script_ratio)

        avoided_violated = [t for t in item.get("must_avoid_terms", []) if t and t in resp]
        expected_terms = [t for t in item.get("expected_lao_terms", []) if t]
        expected_matched = [t for t in expected_terms if t in resp]
        term_recall = (len(expected_matched) / len(expected_terms)) if expected_terms else 1.0
        expected_term_recalls.append(term_recall)

        has_thai_script = stats.thai_chars > 0
        has_avoid_hit = len(avoided_violated) > 0
        has_creep = has_thai_script or creep.thai_creep_score > 0.0 or has_avoid_hit

        if has_thai_script:
            direct_thai_script_hits += 1
        if has_avoid_hit:
            must_avoid_hits += 1
        if has_creep:
            thai_creep_hits += 1
            per_category[cat]["thai_creep"] += 1
            for f in creep.flags:
                trigger_counter[f"{f.category}:{f.pattern}"] += f.count
            for t in avoided_violated:
                trigger_counter[f"must_avoid:{t}"] += 1

        is_pure_pass = (not has_creep) and (stats.lao_script_ratio >= 0.70) and (stats.total_chars >= 10)
        if is_pure_pass:
            pure_lao_passes += 1
            per_category[cat]["pure_pass"] += 1

        item_results.append(
            {
                "id": item_id,
                "category": cat,
                "pure_lao_pass": is_pure_pass,
                "has_thai_creep": has_creep,
                "lao_script_ratio": stats.lao_script_ratio,
                "thai_char_count": stats.thai_chars,
                "thai_creep_score": creep.thai_creep_score,
                "avoided_violated": avoided_violated,
                "expected_term_recall": round(term_recall, 4),
            }
        )

    pure_pass_rate = round(pure_lao_passes / evaluated, 4) if evaluated else 0.0
    creep_rate = round(thai_creep_hits / evaluated, 4) if evaluated else 0.0
    avg_recall = round(sum(expected_term_recalls) / len(expected_term_recalls), 4) if expected_term_recalls else 0.0
    avg_lao_ratio = round(sum(lao_ratios) / len(lao_ratios), 4) if lao_ratios else 0.0
    # Composite 0-100 score: 65% pure Lao pass (zero Thai creep), 25% expected Lao term recall, 10% Lao script ratio
    composite_score = round((0.65 * pure_pass_rate + 0.25 * avg_recall + 0.10 * avg_lao_ratio) * 100.0, 2)

    return {
        "dataset": "SounadaConcept",
        "model": model_name,
        "evaluated_items": evaluated,
        "sounada_pure_lao_score": composite_score,
        "pure_lao_pass_rate": pure_pass_rate,
        "thai_creep_rate": creep_rate,
        "direct_thai_script_rate": round(direct_thai_script_hits / evaluated, 4) if evaluated else 0.0,
        "must_avoid_violation_rate": round(must_avoid_hits / evaluated, 4) if evaluated else 0.0,
        "avg_expected_lao_term_recall": avg_recall,
        "avg_lao_script_ratio": avg_lao_ratio,
        "per_category": per_category,
        "top_creep_triggers": dict(trigger_counter.most_common(15)),
        "items": item_results,
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score LLM predictions on the SounadaConcept LaoPure Benchmark")
    parser.add_argument("--benchmark", type=Path, required=True, help="Path to benchmark_v0.1.jsonl")
    parser.add_argument("--predictions", type=Path, default=None, help="Path to predictions JSONL ({id, response})")
    parser.add_argument("--self-test", action="store_true", help="Score benchmark reference_answer fields for QA")
    parser.add_argument("--model-name", type=str, default="unknown_model")
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON report output path")
    args = parser.parse_args(argv)

    bench = _load_jsonl(args.benchmark)
    if args.self_test:
        preds = {row["id"]: row["reference_answer"] for row in bench}
        model_name = "reference_gold_self_test"
    elif args.predictions:
        preds = {row["id"]: row["response"] for row in _load_jsonl(args.predictions)}
        model_name = args.model_name
    else:
        raise SystemExit("Provide either --predictions <file> or --self-test")

    summary = score_predictions(bench, preds, model_name=model_name)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    compact = {k: v for k, v in summary.items() if k != "items"}
    print(json.dumps(compact, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
