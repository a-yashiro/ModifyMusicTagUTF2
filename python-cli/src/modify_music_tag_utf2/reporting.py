from __future__ import annotations

import json
from pathlib import Path

from .models import Decision, FileResult


def render_summary(results: list[FileResult], apply_mode: bool) -> str:
    changed = 0
    skipped = 0
    ascii_no_change = 0
    utf16_no_change = 0
    empty_tag_title = 0
    no_tag = 0
    errors = 0

    lines: list[str] = []
    lines.append(f"Mode: {'apply' if apply_mode else 'dry-run'}")
    lines.append("")

    for result in results:
        lines.append(f"[FILE] {result.file_path}")
        if result.backup_path is not None:
            lines.append(f"  backup: {result.backup_path}")

        if result.no_tag:
            no_tag += 1
            lines.append("  no_tag: ID3v1 and ID3v2 are missing")

        for item in result.changes:
            if item.decision in {Decision.CONVERT_FROM_SHIFT_JIS, Decision.CONVERT_FROM_UTF8}:
                changed += 1
            elif item.decision == Decision.ASCII_NO_CHANGE:
                ascii_no_change += 1
            elif item.decision == Decision.ALREADY_UTF16_NO_CHANGE:
                utf16_no_change += 1
            elif item.decision == Decision.EMPTY_TAG_TITLE:
                empty_tag_title += 1
            elif item.decision in {Decision.SKIP, Decision.NO_TAG}:
                skipped += 1

            if item.decision in {
                Decision.CONVERT_FROM_SHIFT_JIS,
                Decision.CONVERT_FROM_UTF8,
                Decision.NO_TAG,
                Decision.EMPTY_TAG_TITLE,
            }:
                lines.append(
                    f"  {item.tag_version}:{item.field_name} [{item.decision.value}] "
                    f"'{item.original_text}' -> '{item.converted_text}' ({item.reason})"
                )

        for error in result.errors:
            errors += 1
            lines.append(f"  error: {error}")

        lines.append("")

    lines.append("=== Summary ===")
    lines.append(f"convert_candidates: {changed}")
    lines.append(f"ascii_no_change: {ascii_no_change}")
    lines.append(f"utf16_no_change: {utf16_no_change}")
    lines.append(f"empty_tag_title: {empty_tag_title}")
    lines.append(f"skipped_or_no_tag: {skipped}")
    lines.append(f"no_tag_files: {no_tag}")
    lines.append(f"errors: {errors}")
    return "\n".join(lines)


def write_json_report(output_path: Path, results: list[FileResult], apply_mode: bool, detailed: bool = False) -> None:
    payload = build_json_report(results, apply_mode=apply_mode, detailed=detailed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_json_report(results: list[FileResult], apply_mode: bool, detailed: bool = False) -> dict[str, object]:
    conversion_required_files: list[dict[str, object]] = []
    no_conversion_needed_files: list[dict[str, object]] = []
    empty_tag_files: list[dict[str, object]] = []
    error_files: list[dict[str, object]] = []

    for result in results:
        item = _serialize_file_result(result, detailed=detailed)
        if result.errors:
            error_files.append(item)
        if result.no_tag:
            empty_tag_files.append(item)
            continue
        if _has_empty_tag_title(result):
            empty_tag_files.append(item)
            continue
        if result.has_actionable_changes:
            conversion_required_files.append(item)
        elif _is_no_conversion_file(result):
            no_conversion_needed_files.append(item)
        else:
            empty_tag_files.append(item)

    return {
        "mode": "apply" if apply_mode else "dry-run",
        "detailed": detailed,
        "summary": {
            "conversion_required_file_count": len(conversion_required_files),
            "no_conversion_needed_file_count": len(no_conversion_needed_files),
            "empty_tag_file_count": len(empty_tag_files),
            "error_file_count": len(error_files),
            "total_file_count": len(results),
        },
        "conversion_required_files": conversion_required_files,
        "no_conversion_needed_files": no_conversion_needed_files,
        "empty_tag_files": empty_tag_files,
        "error_files": error_files,
    }


def _is_no_conversion_file(result: FileResult) -> bool:
    no_change_decisions = {Decision.ASCII_NO_CHANGE, Decision.ALREADY_UTF16_NO_CHANGE}
    decisions = [change.decision for change in result.changes if change.decision != Decision.NO_TAG]
    return bool(decisions) and all(decision in no_change_decisions for decision in decisions)


def _has_empty_tag_title(result: FileResult) -> bool:
    return any(change.decision == Decision.EMPTY_TAG_TITLE for change in result.changes)


def _serialize_file_result(result: FileResult, detailed: bool) -> dict[str, object]:
    change_items = [
        {
            "tag_version": change.tag_version,
            "field_name": change.field_name,
            "decision": change.decision.value,
            "reason": change.reason,
            "original_text": change.original_text,
            "converted_text": change.converted_text,
        }
        for change in result.changes
        if detailed or change.decision not in {Decision.ASCII_NO_CHANGE, Decision.ALREADY_UTF16_NO_CHANGE}
    ]
    return {
        "file_path": str(result.file_path),
        "applied": result.applied,
        "backup_path": str(result.backup_path) if result.backup_path is not None else None,
        "no_tag": result.no_tag,
        "errors": list(result.errors),
        "changes": change_items,
    }





