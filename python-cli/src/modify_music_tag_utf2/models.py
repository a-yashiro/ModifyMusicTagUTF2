from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Decision(str, Enum):
    ASCII_NO_CHANGE = "ascii_no_change"
    ALREADY_UTF16_NO_CHANGE = "already_utf16_no_change"
    EMPTY_TAG_TITLE = "empty_tag_title"
    CONVERT_FROM_SHIFT_JIS = "convert_from_shift_jis"
    CONVERT_FROM_UTF8 = "convert_from_utf8"
    SKIP = "skip"
    NO_TAG = "no_tag"


@dataclass(slots=True)
class TagChange:
    tag_version: str
    field_name: str
    original_text: str
    converted_text: str
    decision: Decision
    reason: str


@dataclass(slots=True)
class FileResult:
    file_path: Path
    changes: list[TagChange] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    no_tag: bool = False
    applied: bool = False
    backup_path: Path | None = None

    @property
    def has_actionable_changes(self) -> bool:
        return any(
            item.decision in {Decision.CONVERT_FROM_SHIFT_JIS, Decision.CONVERT_FROM_UTF8}
            for item in self.changes
        )







