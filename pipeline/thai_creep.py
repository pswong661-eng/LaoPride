"""Automated Thai-language creep detector and scorer for Lao text."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pipeline.cleaner import THAI_END, THAI_START, normalize_lao_text

DEFAULT_WATCHLIST_PATH = Path(__file__).resolve().parent.parent / "lexicon" / "thai_creep_watchlist.json"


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
    """Detects direct Thai script and transliterated Thai-isms in Lao text."""

    def __init__(self, watchlist_path: Path | str = DEFAULT_WATCHLIST_PATH) -> None:
        self.watchlist_path = Path(watchlist_path)
        with self.watchlist_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.entries: list[dict[str, Any]] = data.get("entries", [])
        self._compiled: list[tuple[re.Pattern[str], dict[str, Any]]] = [
            (
                re.compile(entry["regex"]) if entry.get("regex") else re.compile(re.escape(normalize_lao_text(entry["pattern"]))),
                entry,
            )
            for entry in self.entries
            if entry.get("pattern")
        ]

    def analyze(self, text: str) -> CreepAnalysis:
        norm = normalize_lao_text(text)
        thai_chars = sum(1 for ch in norm if THAI_START <= ord(ch) <= THAI_END)

        flags: list[CreepFlag] = []
        score = 0.0

        if thai_chars > 0:
            # Direct Thai script is always high severity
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

        for pattern_re, entry in self._compiled:
            matches = pattern_re.findall(norm)
            if matches:
                count = len(matches)
                weight = float(entry.get("weight", 2.0))
                # Cap repeated weight per single term so long docs don't explode unfairly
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
