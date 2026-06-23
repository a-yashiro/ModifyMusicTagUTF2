from __future__ import annotations

from dataclasses import dataclass

from .models import Decision


@dataclass(slots=True)
class DetectionResult:
    decision: Decision
    converted_text: str
    reason: str


def is_ascii_only(value: str) -> bool:
    return all(ord(char) < 128 for char in value)


def _score_text(value: str) -> int:
    score = 0
    for char in value:
        code = ord(char)
        if char == "\ufffd":
            score -= 4
        elif 0x3040 <= code <= 0x30FF:  # Hiragana/Katakana
            score += 3
        elif 0x4E00 <= code <= 0x9FFF:  # CJK unified ideographs
            score += 3
        elif char.isprintable():
            score += 1
        else:
            score -= 1
    return score


def detect_candidate(value: str) -> DetectionResult:
    if value == "":
        return DetectionResult(Decision.ASCII_NO_CHANGE, value, "empty string")

    if is_ascii_only(value):
        return DetectionResult(Decision.ASCII_NO_CHANGE, value, "ASCII only")

    try:
        raw_bytes = value.encode("latin-1")
    except UnicodeEncodeError:
        return DetectionResult(Decision.SKIP, value, "cannot reconstruct source bytes")

    best_text = value
    best_decision = Decision.SKIP
    best_score = -10_000

    for codec, decision in (("cp932", Decision.CONVERT_FROM_SHIFT_JIS), ("utf-8", Decision.CONVERT_FROM_UTF8)):
        try:
            decoded = raw_bytes.decode(codec)
        except UnicodeDecodeError:
            continue
        score = _score_text(decoded)
        if score > best_score:
            best_score = score
            best_text = decoded
            best_decision = decision

    if best_decision == Decision.SKIP:
        return DetectionResult(Decision.SKIP, value, "source bytes are not valid Shift-JIS/UTF-8")

    if best_text == value:
        return DetectionResult(Decision.SKIP, value, "decoded value unchanged")

    return DetectionResult(best_decision, best_text, f"decoded by {best_decision.value}")









