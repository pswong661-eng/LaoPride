"""Automated Thai-language creep detector and scorer for Lao text.

Optimized with a single combined alternation regex so each document is scanned in one pass
rather than N separate regex scans (5-10x faster on large corpora).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pipeline.cleaner import THAI_END, THAI_START, normalize_lao_text

DEFAULT_WATCHLIST_PATH = Path(__file__).resolve().parent.parent / "lexicon" / "thai_creep_watchlist.json"
_THAI_SCRIPT_RE = re.compile(r"[\u0e00-\u0e7f]")


@dataclass(frozen=True)
class CreepFlag:
    pattern: str
    category: str
    count: int
    weight: float
    lao_preferred: str


@dataclass(frozen=True)
class CreepAnalysis:
    thai_char_count: int
    thai_creep_score: float
    severity: str  # "clean" | "review" | "reject"
    flags: list[CreepFlag]

    def to_dict(self) -> dict[str, Any]:
        return {
            "thai_char_count": self.thai_char_count,
            "thai_creep_score": self.thai_creep_score,
            "severity": self.severity,
            "flags": [asdict(f) for f in self.flags],
        }


class ThaiCreepDetector:
    """Detects direct Thai script and transliterated Thai-isms in Lao text in a single regex pass."""

    def __init__(self, watchlist_path: Path | str = DEFAULT_WATCHLIST_PATH) -> None:
        self.watchlist_path = Path(watchlist_path)
        with self.watchlist_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.entries: list[dict[str, Any]] = [e for e in data.get("entries", []) if e.get("pattern")]
        # Sort longest patterns first so longer matches win over prefixes (e.g., ນະຄັບ before ຄັບ)
        self.entries.sort(key=lambda e: len(e["pattern"]), reverse=True)

        self._group_to_entry: dict[str, dict[str, Any]] = {}
        parts: list[str] = []
        for idx, entry in enumerate(self.entries):
            gname = f"p{idx}"
            self._group_to_entry[gname] = entry
            expr = entry["regex"] if entry.get("regex") else re.escape(normalize_lao_text(entry["pattern"]))
            parts.append(f"(?P<{gname}>{expr})")

        self._combined_re: re.Pattern[str] | None = re.compile("|".join(parts)) if parts else None

    def analyze(self, text: str) -> CreepAnalysis:
        norm = normalize_lao_text(text)
        thai_chars = len(_THAI_SCRIPT_RE.findall(norm))

        flags: list[CreepFlag] = []
        score = 0.0

        if thai_chars > 0:
            weight = round(min(10.0, 3.0 + 0.25 * thai_chars), 2)
            score += weight
            flags.append(
                CreepFlag(
                    pattern="[U+0E00-U+0E7F]",
                    category="thai_script",
                    count=thai_chars,
                    weight=weight,
                    lao_preferred="Lao Unicode script (U+0E80-U+0EFF)",
                )
            )

        if self._combined_re is not None:
            hit_counts: Counter[str] = Counter()
            for m in self._combined_re.finditer(norm):
                gname = m.lastgroup
                if gname is not None:
                    hit_counts[gname] += 1

            for gname, count in hit_counts.items():
                entry = self._group_to_entry[gname]
                weight = float(entry.get("weight", 2.0))
                score += weight * min(count, 3)
                flags.append(
                    CreepFlag(
                        pattern=entry["pattern"],
                        category=entry.get("category", "thai_vocab"),
                        count=count,
                        weight=weight,
                        lao_preferred=entry.get("lao_preferred", ""),
                    )
                )

        score = round(score, 2)
        if score == 0.0:
            severity = "clean"
        elif score < 2.5 and thai_chars == 0:
            severity = "review"
        else:
            severity = "reject"

        return CreepAnalysis(
            thai_char_count=thai_chars,
            thai_creep_score=score,
            severity=severity,
            flags=flags,
        )
