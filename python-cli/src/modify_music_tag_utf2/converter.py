from __future__ import annotations

from pathlib import Path

from .backup import create_backup
from .id3_service import apply_changes, inspect_file, parse_filename_to_tags_placeholder
from .models import Decision, FileResult, TagChange


def process_file(file_path: Path, apply: bool, create_backup_file: bool) -> FileResult:
    result = FileResult(file_path=file_path)
    try:
        changes, work_items, has_v1, has_v2 = inspect_file(file_path)
        result.changes.extend(changes)

        if not has_v1 and not has_v2:
            result.no_tag = True
            result.changes.append(
                TagChange(
                    tag_version="none",
                    field_name="all",
                    original_text="",
                    converted_text="",
                    decision=Decision.NO_TAG,
                    reason="ID3v1 and ID3v2 tags are both missing",
                )
            )
            parse_filename_to_tags_placeholder(file_path)
            return result

        if apply and work_items:
            if create_backup_file:
                result.backup_path = create_backup(file_path)
            apply_changes(file_path, work_items)
            result.applied = True

    except (OSError, RuntimeError, ValueError, UnicodeError) as exc:
        result.errors.append(str(exc))

    return result






