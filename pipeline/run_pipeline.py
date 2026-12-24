"""CLI runner for SounadaConcept (LaoPride) cleaning, Thai-creep filtering, and open-data ingestion.

Optimizations:
- Concurrent Hugging Face Datasets Server page fetching via ThreadPoolExecutor
- Optional Parquet export via pyarrow for direct Hugging Face Hub readiness
- Synthetic continuation filtering for AOYPSK/lao_pairs_final SFT cleaning
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Iterator

from pipeline.cleaner import check_quality_filters, compute_script_stats, dedup_key, normalize_lao_text
from pipeline.thai_creep import DEFAULT_WATCHLIST_PATH, ThaiCreepDetector

HF_DATASETS_SERVER = "https://datasets-server.huggingface.co/rows"
SYNTHETIC_CONTINUATION_INSTRUCTION = "ສືບຕໍ່ຂຽນຕໍ່ຈາກຂໍ້ຄວາມນີ້"

HF_PRESETS: dict[str, dict[str, str]] = {
    "wikipedia-lo": {
        "dataset": "wikimedia/wikipedia",
        "config": "20231101.lo",
        "split": "train",
        "text_field": "text",
        "license": "CC-BY-SA-4.0",
        "domain": "encyclopedia",
    },
    "flores-lo": {
        "dataset": "openlanguagedata/flores_plus",
        "config": "lao_Laoo",
        "split": "dev",
        "text_field": "text",
        "license": "CC-BY-SA-4.0",
        "domain": "general_translation",
    },
    "aoypsk-lao-pairs": {
        "dataset": "AOYPSK/lao_pairs_final",
        "config": "default",
        "split": "train",
        "text_field": "output",
        "license": "CC-BY-4.0",
        "domain": "sft_reference",
    },
}


def _fetch_hf_page(dataset: str, config: str, split: str, offset: int, length: int) -> tuple[int, list[dict[str, Any]]]:
    params = urllib.parse.urlencode(
        {
            "dataset": dataset,
            "config": config,
            "split": split,
            "offset": offset,
            "length": length,
        }
    )
    url = f"{HF_DATASETS_SERVER}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "SounadaConcept-Pipeline/0.2"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return offset, [item.get("row", {}) for item in payload.get("rows", [])]


def iter_hf_rows(
    dataset: str,
    config: str,
    split: str,
    *,
    max_rows: int = 200,
    page_size: int = 100,
    fetch_workers: int = 4,
) -> Iterator[dict[str, Any]]:
    """Fetch rows concurrently from the public Hugging Face Datasets Server REST API."""
    offsets = list(range(0, max_rows, page_size))
    pages: dict[int, list[dict[str, Any]]] = {}

    if fetch_workers <= 1 or len(offsets) == 1:
        for off in offsets:
            length = min(page_size, max_rows - off)
            _, rows = _fetch_hf_page(dataset, config, split, off, length)
            if not rows:
                break
            pages[off] = rows
            if len(rows) < length:
                break
    else:
        with ThreadPoolExecutor(max_workers=fetch_workers) as pool:
            futures = {
                pool.submit(_fetch_hf_page, dataset, config, split, off, min(page_size, max_rows - off)): off
                for off in offsets
            }
            for fut in as_completed(futures):
                off, rows = fut.result()
                pages[off] = rows

    emitted = 0
    for off in sorted(pages.keys()):
        for row in pages[off]:
            yield row
            emitted += 1
            if emitted >= max_rows:
                return


def iter_local_rows(input_path: Path) -> Iterator[dict[str, Any]]:
    """Yield dict records from a local .jsonl or .txt file."""
    with input_path.open("r", encoding="utf-8") as fh:
        if input_path.suffix.lower() == ".jsonl":
            for idx, line in enumerate(fh, start=1):
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                if isinstance(obj, dict):
                    obj.setdefault("id", f"{input_path.stem}_{idx:06d}")
                    yield obj
        else:
            for idx, line in enumerate(fh, start=1):
                line = line.strip()
                if line:
                    yield {"id": f"{input_path.stem}_{idx:06d}", "text": line}


def extract_text(record: dict[str, Any], text_field: str) -> str:
    """Extract cleanable text from corpus, SFT messages, or DPO records."""
    if text_field in record and isinstance(record[text_field], str):
        return record[text_field]
    if "messages" in record and isinstance(record["messages"], list):
        parts = [m.get("content", "") for m in record["messages"] if isinstance(m, dict)]
        return "\n".join(p for p in parts if p)
    if "chosen" in record and isinstance(record["chosen"], str):
        prompt = record.get("prompt", "")
        return f"{prompt}\n{record['chosen']}".strip()
    return ""


def write_parquet(records: list[dict[str, Any]], parquet_path: Path) -> bool:
    """Write records to Parquet if pyarrow is available. Returns True if written."""
    if not records:
        return False
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError:
        return False
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(records)
    pq.write_table(table, parquet_path, compression="snappy")
    return True


def run_pipeline(
    records: Iterator[dict[str, Any]],
    *,
    output_path: Path,
    flagged_path: Path | None,
    report_path: Path,
    source_name: str,
    license_name: str,
    domain_name: str,
    text_field: str = "text",
    min_chars: int = 30,
    max_chars: int = 20000,
    min_lao_ratio: float = 0.65,
    max_thai_chars: int = 0,
    max_creep_score: float = 2.0,
    exclude_synthetic_continuations: bool = False,
    preserve_sft_messages: bool = False,
    parquet_path: Path | None = None,
    watchlist_path: Path = DEFAULT_WATCHLIST_PATH,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    detector = ThaiCreepDetector(watchlist_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    if flagged_path:
        flagged_path.parent.mkdir(parents=True, exist_ok=True)

    seen_hashes: set[str] = set()
    kept_records: list[dict[str, Any]] = []
    total = 0
    kept = 0
    rejected = 0
    rejection_reasons: Counter[str] = Counter()
    creep_patterns: Counter[str] = Counter()
    lao_ratios: list[float] = []
    char_lengths: list[int] = []

    flagged_fh = flagged_path.open("w", encoding="utf-8") if flagged_path else None
    try:
        with output_path.open("w", encoding="utf-8") as out_fh:
            for idx, rec in enumerate(records, start=1):
                total += 1
                instruction_raw = rec.get("instruction", "")
                input_raw = rec.get("input", "")
                raw_text = extract_text(rec, text_field)
                norm_text = normalize_lao_text(raw_text)
                stats = compute_script_stats(norm_text)
                creep = detector.analyze(norm_text)

                reasons = check_quality_filters(
                    norm_text,
                    stats,
                    min_chars=min_chars,
                    max_chars=max_chars,
                    min_lao_ratio=min_lao_ratio,
                    max_thai_chars=max_thai_chars,
                )
                if exclude_synthetic_continuations and isinstance(instruction_raw, str):
                    if SYNTHETIC_CONTINUATION_INSTRUCTION in instruction_raw:
                        reasons.append("synthetic_continuation")
                if creep.thai_creep_score > max_creep_score:
                    reasons.append(f"thai_creep(score={creep.thai_creep_score})")

                h = dedup_key(norm_text)
                if h in seen_hashes:
                    reasons.append("duplicate")

                for flag in creep.flags:
                    creep_patterns[f"{flag.category}:{flag.pattern}"] += flag.count

                rec_id = str(rec.get("id") or f"{source_name}_{idx:06d}")
                enriched: dict[str, Any] = {
                    "id": rec_id,
                    "text": norm_text,
                    "source": rec.get("source", source_name),
                    "license": rec.get("license", license_name),
                    "domain": rec.get("domain", domain_name),
                    "lao_script_ratio": stats.lao_script_ratio,
                    "thai_char_count": stats.thai_chars,
                    "thai_creep_score": creep.thai_creep_score,
                    "thai_creep_severity": creep.severity,
                    "thai_creep_flags": [f.pattern for f in creep.flags],
                }
                if preserve_sft_messages and isinstance(instruction_raw, str) and instruction_raw.strip():
                    user_prompt = normalize_lao_text(
                        f"{instruction_raw}\n{input_raw}".strip() if input_raw else instruction_raw
                    )
                    enriched["messages"] = [
                        {"role": "user", "content": user_prompt},
                        {"role": "assistant", "content": norm_text},
                    ]
                if "title" in rec and isinstance(rec["title"], str):
                    enriched["title"] = normalize_lao_text(rec["title"])
                if "url" in rec and isinstance(rec["url"], str):
                    enriched["url"] = rec["url"]

                if reasons:
                    rejected += 1
                    for r in reasons:
                        rejection_reasons[r.split("(")[0]] += 1
                    if flagged_fh:
                        enriched["rejection_reasons"] = reasons
                        flagged_fh.write(json.dumps(enriched, ensure_ascii=False) + "\n")
                else:
                    seen_hashes.add(h)
                    kept += 1
                    lao_ratios.append(stats.lao_script_ratio)
                    char_lengths.append(stats.total_chars)
                    out_fh.write(json.dumps(enriched, ensure_ascii=False) + "\n")
                    if parquet_path is not None:
                        kept_records.append(enriched)
    finally:
        if flagged_fh:
            flagged_fh.close()

    parquet_written = write_parquet(kept_records, parquet_path) if parquet_path else False
    elapsed_sec = round(time.perf_counter() - t0, 3)

    report: dict[str, Any] = {
        "dataset_name": "SounadaConcept",
        "source": source_name,
        "license": license_name,
        "total_input_rows": total,
        "kept_rows": kept,
        "rejected_rows": rejected,
        "keep_rate": round(kept / total, 4) if total else 0.0,
        "avg_lao_script_ratio_kept": round(sum(lao_ratios) / len(lao_ratios), 4) if lao_ratios else 0.0,
        "avg_char_length_kept": round(sum(char_lengths) / len(char_lengths), 1) if char_lengths else 0.0,
        "elapsed_seconds": elapsed_sec,
        "rows_per_second": round(total / elapsed_sec, 1) if elapsed_sec > 0 else 0.0,
        "parquet_written": parquet_written,
        "rejection_breakdown": dict(rejection_reasons.most_common()),
        "top_thai_creep_triggers": dict(creep_patterns.most_common(15)),
        "thresholds": {
            "min_chars": min_chars,
            "max_chars": max_chars,
            "min_lao_ratio": min_lao_ratio,
            "max_thai_chars": max_thai_chars,
            "max_creep_score": max_creep_score,
            "exclude_synthetic_continuations": exclude_synthetic_continuations,
        },
        "output_path": str(output_path),
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SounadaConcept Lao Data Cleaning & Anti-Thai-Creep Pipeline")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="Local .jsonl or .txt file to clean")
    src.add_argument("--hf-preset", choices=sorted(HF_PRESETS.keys()), help="Built-in open-licensed HF Lao preset")
    src.add_argument("--hf-dataset", type=str, help="Custom Hugging Face dataset repo ID")

    parser.add_argument("--hf-config", type=str, default="default")
    parser.add_argument("--hf-split", type=str, default="train")
    parser.add_argument("--text-field", type=str, default="text")
    parser.add_argument("--max-rows", type=int, default=200)
    parser.add_argument("--fetch-workers", type=int, default=4)
    parser.add_argument("--license", type=str, default="CC-BY-4.0")
    parser.add_argument("--domain", type=str, default="general")

    parser.add_argument("--output", type=Path, required=True, help="Output path for cleaned JSONL")
    parser.add_argument("--parquet-output", type=Path, default=None, help="Optional Parquet output path")
    parser.add_argument("--flagged-output", type=Path, default=None, help="Optional JSONL for rejected/flagged rows")
    parser.add_argument("--report", type=Path, required=True, help="Output path for JSON QA report")

    parser.add_argument("--min-chars", type=int, default=30)
    parser.add_argument("--max-chars", type=int, default=20000)
    parser.add_argument("--min-lao-ratio", type=float, default=0.65)
    parser.add_argument("--max-thai-chars", type=int, default=0)
    parser.add_argument("--max-creep-score", type=float, default=2.0)
    parser.add_argument("--exclude-synthetic-continuations", action="store_true")
    parser.add_argument("--preserve-sft-messages", action="store_true")
    parser.add_argument("--watchlist", type=Path, default=DEFAULT_WATCHLIST_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.input:
        records = iter_local_rows(args.input)
        source_name = args.input.name
        license_name = args.license
        domain_name = args.domain
        text_field = args.text_field
    elif args.hf_preset:
        preset = HF_PRESETS[args.hf_preset]
        records = iter_hf_rows(
            preset["dataset"],
            preset["config"],
            preset["split"],
            max_rows=args.max_rows,
            fetch_workers=args.fetch_workers,
        )
        source_name = f"{preset['dataset']}:{preset['config']}"
        license_name = preset["license"]
        domain_name = preset["domain"]
        text_field = preset["text_field"]
    else:
        records = iter_hf_rows(
            args.hf_dataset,
            args.hf_config,
            args.hf_split,
            max_rows=args.max_rows,
            fetch_workers=args.fetch_workers,
        )
        source_name = f"{args.hf_dataset}:{args.hf_config}"
        license_name = args.license
        domain_name = args.domain
        text_field = args.text_field

    report = run_pipeline(
        records,
        output_path=args.output,
        flagged_path=args.flagged_output,
        report_path=args.report,
        source_name=source_name,
        license_name=license_name,
        domain_name=domain_name,
        text_field=text_field,
        min_chars=args.min_chars,
        max_chars=args.max_chars,
        min_lao_ratio=args.min_lao_ratio,
        max_thai_chars=args.max_thai_chars,
        max_creep_score=args.max_creep_score,
        exclude_synthetic_continuations=args.exclude_synthetic_continuations,
        preserve_sft_messages=args.preserve_sft_messages,
        parquet_path=args.parquet_output,
        watchlist_path=args.watchlist,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
