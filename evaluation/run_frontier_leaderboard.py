"""Frontier Model Lao Leaderboard Runner for SounadaConcept Gold Benchmark.

Zero extra dependencies (Python stdlib urllib only).
Supports:
- OPENROUTER_API_KEY (single key evaluates GPT, Claude, Gemini, Grok in one run!)
- Or direct provider keys: OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, XAI_API_KEY

Outputs:
- Per-model predictions JSONL & evaluation JSON
- Publication-ready Markdown Leaderboard table comparing frontier models vs. Sailor2 + SounadaConcept!
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path
from typing import Any

from evaluation.score_benchmark import score_predictions

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BENCH = ROOT / "data" / "sounadaconcept" / "benchmark_v0.1.jsonl"
DEFAULT_OUT_DIR = ROOT / "evaluation" / "results" / "frontier_leaderboard"

LAO_SYSTEM_PROMPT = (
    "ເຈົ້າແມ່ນຜູ້ຊ່ວຍ AI ທີ່ຊ່ຽວຊານພາສາລາວມາດຕະຖານ. "
    "ຈົ່ງຕອບຄຳຖາມເປັນພາສາລາວທີ່ຖືກຕ້ອງ, ເປັນທຳມະຊາດ ແລະ ບໍ່ໃຊ້ຄຳສັບ ຫຼື ຕົວອັກສອນພາສາໄທປົນ."
)

OPENROUTER_DEFAULT_MODELS = [
    ("GPT-4.1", "openai/gpt-4.1"),
    ("Claude Sonnet 5.6", "anthropic/claude-sonnet-5.6"),
    ("Gemini 3.8 Flash", "google/gemini-3.8-flash"),
    ("Grok 4.7", "x-ai/grok-4.7"),
]


def _http_post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int = 60) -> dict[str, Any]:
    import time

    body = json.dumps(payload).encode("utf-8")
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=body, headers={**headers, "Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"HTTP POST failed after 3 attempts: {last_err}") from last_err


def query_openai_compatible(base_url: str, api_key: str, model: str, prompt: str, extra_headers: dict[str, str] | None = None) -> str:
    headers = {"Authorization": f"Bearer {api_key}", **(extra_headers or {})}
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 1024,
        "messages": [
            {"role": "system", "content": LAO_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    data = _http_post_json(f"{base_url.rstrip('/')}/chat/completions", headers, payload)
    content = data["choices"][0]["message"].get("content")
    return (content or "").strip()


def query_anthropic(api_key: str, model: str, prompt: str) -> str:
    headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
    payload = {
        "model": model,
        "max_tokens": 1024,
        "temperature": 0.0,
        "system": LAO_SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": prompt}],
    }
    data = _http_post_json("https://api.anthropic.com/v1/messages", headers, payload)
    return "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text").strip()


def query_gemini(api_key: str, model: str, prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "systemInstruction": {"parts": [{"text": LAO_SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 1024},
    }
    data = _http_post_json(url, {}, payload)
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


def format_markdown_leaderboard(reports: list[dict[str, Any]]) -> str:
    ordered = sorted(reports, key=lambda r: (-r["sounada_pure_lao_score"], r["thai_creep_rate"]))
    lines = [
        "## SounadaConcept Frontier Lao Leaderboard (36-Item Native-Verified Gold Benchmark)",
        "",
        "**How to read these results:** this is a small pilot on 36 questions, scored automatically for Thai mixing, and built by the same team as the training data. Small score gaps (such as 91.54 vs. 91.21) are not meaningful, and the score does not measure overall Lao quality: some frontier models used far more of the expected Lao terms.",
        "",
        "| Rank | Model | Pure-Lao Score (0–100) | Pure-Lao Pass Rate | Thai-Creep Rate ↓ | Direct Thai Script ↓ | Expected Lao Recall | Avg Lao Ratio |",
        "| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for idx, r in enumerate(ordered, start=1):
        lines.append(
            f"| {idx} | **{r['model']}** | **{r['sounada_pure_lao_score']:.2f}** | "
            f"{r['pure_lao_pass_rate']*100:.2f}% | {r['thai_creep_rate']*100:.2f}% | "
            f"{r['direct_thai_script_rate']*100:.2f}% | {r['avg_expected_lao_term_recall']*100:.2f}% | "
            f"{r['avg_lao_script_ratio']*100:.2f}% |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    from concurrent.futures import ThreadPoolExecutor, as_completed

    parser = argparse.ArgumentParser(description="Run SounadaConcept Frontier Model Lao Leaderboard")
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCH)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--max-items", type=int, default=0, help="Limit items for smoke test (0 = all)")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent API requests per model")
    args = parser.parse_args(argv)

    bench = [json.loads(l) for l in args.benchmark.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.max_items > 0:
        bench = bench[: args.max_items]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    reports: list[dict[str, Any]] = []

    # Include saved local Sailor2 v0.3 baselines if present
    for base_file in [
        ROOT / "evaluation/results/sailor2_8b_v0.3_before.json",
        ROOT / "evaluation/results/sailor2_8b_v0.3_after.json",
    ]:
        if base_file.exists():
            reports.append(json.loads(base_file.read_text(encoding="utf-8")))

    jobs: list[tuple[str, Any]] = []
    if os.environ.get("OPENROUTER_API_KEY"):
        key = os.environ["OPENROUTER_API_KEY"]
        for label, mid in OPENROUTER_DEFAULT_MODELS:
            jobs.append(
                (
                    label,
                    lambda p, m=mid, k=key: query_openai_compatible(
                        "https://openrouter.ai/api/v1",
                        k,
                        m,
                        p,
                        {"HTTP-Referer": "https://huggingface.co/datasets/pswong661/SounadaConcept", "X-Title": "SounadaConcept"},
                    ),
                )
            )
    else:
        if os.environ.get("OPENAI_API_KEY"):
            k = os.environ["OPENAI_API_KEY"]
            jobs.append(("GPT-4.1", lambda p, key=k: query_openai_compatible("https://api.openai.com/v1", key, "gpt-4.1", p)))
        if os.environ.get("ANTHROPIC_API_KEY"):
            k = os.environ["ANTHROPIC_API_KEY"]
            jobs.append(("Claude Sonnet", lambda p, key=k: query_anthropic(key, "claude-3-7-sonnet-latest", p)))
        if os.environ.get("GEMINI_API_KEY"):
            k = os.environ["GEMINI_API_KEY"]
            jobs.append(("Gemini 2.5 Flash", lambda p, key=k: query_gemini(key, "gemini-2.5-flash", p)))
        if os.environ.get("XAI_API_KEY"):
            k = os.environ["XAI_API_KEY"]
            jobs.append(("Grok 3", lambda p, key=k: query_openai_compatible("https://api.x.ai/v1", key, "grok-3", p)))

    if not jobs:
        print("No frontier API keys found (OPENROUTER_API_KEY or OPENAI/ANTHROPIC/GEMINI/XAI_API_KEY).")
        print("Rendering baseline-only leaderboard from saved Sailor2 v0.3 reports:")
        md = format_markdown_leaderboard(reports)
        (args.out_dir / "LEADERBOARD.md").write_text(md, encoding="utf-8")
        print(md)
        return 0

    for label, fn in jobs:
        slug = label.lower().replace(" ", "_").replace(".", "")
        eval_path = args.out_dir / f"{slug}_eval.json"
        if eval_path.exists():
            rep = json.loads(eval_path.read_text(encoding="utf-8"))
            print(f"Loaded cached {label}: Score={rep['sounada_pure_lao_score']} | Pass={rep['pure_lao_pass_rate']*100:.1f}% | ThaiCreep={rep['thai_creep_rate']*100:.1f}%", flush=True)
            reports.append(rep)
            continue

        print(f"Evaluating {label} on {len(bench)} SounadaConcept items (workers={args.workers})...", flush=True)
        preds: dict[str, str] = {}
        try:
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                futs = {pool.submit(fn, item["prompt"]): item["id"] for item in bench}
                for fut in as_completed(futs):
                    iid = futs[fut]
                    preds[iid] = fut.result()
        except Exception as exc:
            print(f"WARNING: Skipping {label} due to API error: {exc}", flush=True)
            continue
        (args.out_dir / f"{slug}_preds.jsonl").write_text(
            "\n".join(json.dumps({"id": k, "response": v}, ensure_ascii=False) for k, v in sorted(preds.items())) + "\n",
            encoding="utf-8",
        )
        rep = score_predictions(bench, preds, model_name=label)
        eval_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            f"  -> {label}: Score={rep['sounada_pure_lao_score']} | Pass={rep['pure_lao_pass_rate']*100:.1f}% | ThaiCreep={rep['thai_creep_rate']*100:.1f}%",
            flush=True,
        )
        reports.append(rep)

    md = format_markdown_leaderboard(reports)
    (args.out_dir / "LEADERBOARD.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
