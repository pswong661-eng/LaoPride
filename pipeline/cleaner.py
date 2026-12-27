"""Unicode normalization, script analysis, spam filtering, and deduplication for Lao text."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass

# Unicode blocks
LAO_START, LAO_END = 0x0E80, 0x0EFF
THAI_START, THAI_END = 0x0E00, 0x0E7F

# Zero-width / invisible junk to remove (note: \u200b ZWSP is often used as a word-break
# hint in Lao; we strip it during normalization so tokenizers/dedup see canonical text).
_INVISIBLE_RE = re.compile(r"[\ufeff\u200b\u200c\u200d\u2060\u00ad]")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MULTI_SPACE_RE = re.compile(r"[ \t\u00a0]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_REPEAT_CHAR_RE = re.compile(r"(.)\1{11,}")

# Decomposed Lao sara am (\u0ecd + \u0eb2 -> \u0eb3)
_DECOMPOSED_SARA_AM_RE = re.compile(r"\u0ecd\u0eb2")


@dataclass(frozen=True)
class ScriptStats:
    total_chars: int
    letter_chars: int
    lao_chars: int
    thai_chars: int
    latin_chars: int
    digit_chars: int
    lao_script_ratio: float


def normalize_lao_text(text: str) -> str:
    """Normalize Lao text to clean UTF-8 NFC without invisible junk."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _INVISIBLE_RE.sub("", text)
    text = _CONTROL_RE.sub("", text)
    text = unicodedata.normalize("NFC", text)
    text = _DECOMPOSED_SARA_AM_RE.sub("\u0eb3", text)
    # Collapse spaces per line while preserving paragraph breaks
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def compute_script_stats(text: str) -> ScriptStats:
    """Count Lao, Thai, Latin, and numeric characters and compute Lao script ratio."""
    lao = 0
    thai = 0
    latin = 0
    digits = 0
    letters = 0

    for ch in text:
        cp = ord(ch)
        if LAO_START <= cp <= LAO_END:
            lao += 1
            # Exclude Lao digits (\u0ed0-\u0ed9) from letter count? Keep them as Lao chars,
            # and count all Lao letters/vowels/marks in both lao and letters for ratio stability.
            letters += 1
        elif THAI_START <= cp <= THAI_END:
            thai += 1
            letters += 1
        elif ch.isdigit():
            digits += 1
        elif ch.isalpha():
            letters += 1
            if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
                latin += 1

    ratio = round(lao / letters, 4) if letters > 0 else 0.0
    return ScriptStats(
        total_chars=len(text),
        letter_chars=letters,
        lao_chars=lao,
        thai_chars=thai,
        latin_chars=latin,
        digit_chars=digits,
        lao_script_ratio=ratio,
    )


# Mid-syllable slicing markers in Lao:
# - Leading dependent vowels/tone marks that can never start a valid Lao syllable
_LEADING_DEPENDENT_LAO_RE = re.compile(r"^[\u0eb0-\u0eb9\u0ebb\u0ebc\u0ec8-\u0ecd]")
# - Trailing preposed vowels (ເ ແ ໂ ໃ ໄ) that must be followed by a consonant
_TRAILING_PREPOSED_LAO_RE = re.compile(r"[\u0ec0-\u0ec4]$")


def has_mid_syllable_cutoff(text: str) -> bool:
    """Return True if text starts or ends mid-syllable (e.g., synthetic character slicing)."""
    stripped = text.strip()
    if not stripped:
        return False
    return bool(
        _LEADING_DEPENDENT_LAO_RE.search(stripped)
        or _TRAILING_PREPOSED_LAO_RE.search(stripped)
    )


# Clunky machine-translated English Alpaca / placeholder tells
_TRANSLATIONESE_PATTERNS = [
    re.compile(r"ປຽບທຽບແລະກົງກັນຂ້າມ"),  # literal MT of "Compare and contrast"
    re.compile(r"ມີໂຕນ"),                  # literal MT of "has tone"
    re.compile(r"\b(?:xyzcorp|example\.com|patricksmith\.com)\b", re.IGNORECASE),
    re.compile(r"\[(?:Your Name|Insert [^\]]+|Company Name)\]", re.IGNORECASE),
]
# Broken MT Lao word-segmentation artifacts like "ນຳ ໃຊ້", "ອາຊະຍາ ກຳ", "ກຳ ລັງ"
_BROKEN_LAO_SPACING_RE = re.compile(r"(?:ນຳ ໃຊ້|ກຳ ລັງ|ອາຊະຍາ ກຳ|ສະ ແດງ|ປະ ຕິບັດ|ສຳ ລັບ)")


def detect_translationese_issues(text: str) -> list[str]:
    """Return translationese / MT-Alpaca quality flags found in text."""
    issues: list[str] = []
    for pat in _TRANSLATIONESE_PATTERNS:
        if pat.search(text):
            issues.append("mt_alpaca_calque")
            break
    if len(_BROKEN_LAO_SPACING_RE.findall(text)) >= 2:
        issues.append("broken_lao_mt_spacing")
    return issues


def check_quality_filters(
    text: str,
    stats: ScriptStats,
    *,
    min_chars: int = 30,
    max_chars: int = 20000,
    min_lao_ratio: float = 0.65,
    max_thai_chars: int = 0,
    reject_mid_syllable_cutoff: bool = True,
    reject_translationese: bool = True,
) -> list[str]:
    """Return a list of rejection reasons (empty list means passed)."""
    reasons: list[str] = []
    if stats.total_chars < min_chars:
        reasons.append(f"too_short(<{min_chars})")
    if stats.total_chars > max_chars:
        reasons.append(f"too_long(>{max_chars})")
    if stats.thai_chars > max_thai_chars:
        reasons.append(f"thai_script({stats.thai_chars})")
    if stats.lao_script_ratio < min_lao_ratio:
        reasons.append(f"low_lao_ratio({stats.lao_script_ratio:.2f}<{min_lao_ratio})")
    if reject_mid_syllable_cutoff and has_mid_syllable_cutoff(text):
        reasons.append("mid_syllable_cutoff")
    if reject_translationese:
        reasons.extend(detect_translationese_issues(text))
    if _REPEAT_CHAR_RE.search(text):
        reasons.append("repeated_char_spam")
    urls = _URL_RE.findall(text)
    if len(urls) >= 5:
        reasons.append(f"excessive_urls({len(urls)})")
    return reasons


def dedup_key(text: str) -> str:
    """Compute a normalized SHA-256 deduplication key."""
    compact = re.sub(r"\s+", "", normalize_lao_text(text)).lower()
    return hashlib.sha256(compact.encode("utf-8")).hexdigest()
