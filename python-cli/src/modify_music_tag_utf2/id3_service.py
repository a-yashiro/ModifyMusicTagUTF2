from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import Decision, TagChange
from .sjis_detector import detect_candidate, is_ascii_only

try:
    from mutagen.id3 import ID3, ID3NoHeaderError, COMM, TALB, TCON, TIT2, TPE1, TPE2
except Exception:  # pragma: no cover - handled in runtime message
    ID3 = None
    ID3NoHeaderError = Exception
    COMM = TALB = TCON = TIT2 = TPE1 = TPE2 = None


@dataclass(slots=True)
class ID3WorkItem:
    change: TagChange
    apply_to: str
    frame_id: str
    index: int = 0


FIELD_TO_FRAME = {
    "title": "TIT2",
    "artist": "TPE1",
    "album": "TALB",
    "albumartist": "TPE2",
    "genre": "TCON",
    "comment": "COMM",
}


def parse_filename_to_tags_placeholder(file_path: Path) -> dict[str, str]:
    _ = file_path
    return {}


def _read_id3v1_raw(file_path: Path) -> dict[str, bytes] | None:
    data = file_path.read_bytes()
    if len(data) < 128:
        return None
    block = data[-128:]
    if block[0:3] != b"TAG":
        return None
    return {
        "title": block[3:33].rstrip(b"\x00 ").rstrip(),
        "artist": block[33:63].rstrip(b"\x00 ").rstrip(),
        "album": block[63:93].rstrip(b"\x00 ").rstrip(),
        "comment": block[97:127].rstrip(b"\x00 ").rstrip(),
        "genre": block[127:128],
    }


def _decode_v1_value(raw: bytes) -> tuple[Decision, str, str]:
    if raw == b"":
        return (Decision.SKIP, "", "empty value")

    if all(byte < 0x80 for byte in raw):
        return (Decision.ASCII_NO_CHANGE, raw.decode("ascii"), "ASCII bytes")

    for codec, decision in (("cp932", Decision.CONVERT_FROM_SHIFT_JIS), ("utf-8", Decision.CONVERT_FROM_UTF8)):
        try:
            return (decision, raw.decode(codec), f"decoded as {codec}")
        except UnicodeDecodeError:
            continue

    return (Decision.SKIP, raw.decode("latin-1", errors="replace"), "v1 bytes are not valid Shift-JIS/UTF-8")


def inspect_file(file_path: Path) -> tuple[list[TagChange], list[ID3WorkItem], bool, bool]:
    changes: list[TagChange] = []
    work_items: list[ID3WorkItem] = []
    has_v1 = False
    has_v2 = False
    v1_title_is_empty = False
    v2_title_has_content = False

    v1_values = _read_id3v1_raw(file_path)
    if v1_values is not None:
        has_v1 = True
        for field_name, raw in v1_values.items():
            decision, decoded, reason = _decode_v1_value(raw)
            if decision == Decision.SKIP and reason == "empty value":
                if field_name == "title":
                    v1_title_is_empty = True
                continue
            change = TagChange(
                tag_version="v1",
                field_name=field_name,
                original_text=raw.decode("latin-1", errors="replace"),
                converted_text=decoded,
                decision=decision,
                reason=reason,
            )
            changes.append(change)
            if decision in {Decision.CONVERT_FROM_SHIFT_JIS, Decision.CONVERT_FROM_UTF8} and field_name in FIELD_TO_FRAME:
                work_items.append(
                    ID3WorkItem(change=change, apply_to="v2", frame_id=FIELD_TO_FRAME[field_name], index=0)
                )

    if ID3 is not None:
        try:
            tag = ID3(file_path)
            has_v2 = True
        except ID3NoHeaderError:
            tag = None

        if tag is not None:
            for frame_id in ("TIT2", "TPE1", "TALB", "TPE2", "TCON"):
                frames = tag.getall(frame_id)
                for idx, frame in enumerate(frames):
                    text_values = list(getattr(frame, "text", []))
                    for text in text_values:
                        text_value = str(text)
                        if frame_id == "TIT2" and text_value != "":
                            v2_title_has_content = True
                        if is_ascii_only(text_value):
                            decision = Decision.ASCII_NO_CHANGE
                            converted = text_value
                            reason = "ASCII only"
                        elif getattr(frame, "encoding", 1) == 3:
                            decision = Decision.CONVERT_FROM_UTF8
                            converted = text_value
                            reason = "v2 frame encoding is UTF-8"
                        elif getattr(frame, "encoding", 1) == 0:
                            detect = detect_candidate(text_value)
                            decision = detect.decision
                            converted = detect.converted_text
                            reason = detect.reason
                        else:
                            decision = Decision.ALREADY_UTF16_NO_CHANGE
                            converted = text_value
                            reason = "already UTF-16/UTF-16BE"

                        change = TagChange(
                            tag_version="v2",
                            field_name=frame_id,
                            original_text=text_value,
                            converted_text=converted,
                            decision=decision,
                            reason=reason,
                        )
                        changes.append(change)
                        if decision in {Decision.CONVERT_FROM_SHIFT_JIS, Decision.CONVERT_FROM_UTF8}:
                            work_items.append(
                                ID3WorkItem(change=change, apply_to="v2", frame_id=frame_id, index=idx)
                            )

            comments = tag.getall("COMM")
            for idx, frame in enumerate(comments):
                text_values = list(getattr(frame, "text", []))
                text_value = str(text_values[0]) if text_values else ""
                if is_ascii_only(text_value):
                    decision = Decision.ASCII_NO_CHANGE
                    converted = text_value
                    reason = "ASCII only"
                elif getattr(frame, "encoding", 1) == 3:
                    decision = Decision.CONVERT_FROM_UTF8
                    converted = text_value
                    reason = "v2 frame encoding is UTF-8"
                elif getattr(frame, "encoding", 1) == 0:
                    detect = detect_candidate(text_value)
                    decision = detect.decision
                    converted = detect.converted_text
                    reason = detect.reason
                else:
                    decision = Decision.ALREADY_UTF16_NO_CHANGE
                    converted = text_value
                    reason = "already UTF-16/UTF-16BE"

                change = TagChange(
                    tag_version="v2",
                    field_name="COMM",
                    original_text=text_value,
                    converted_text=converted,
                    decision=decision,
                    reason=reason,
                )
                changes.append(change)
                if decision in {Decision.CONVERT_FROM_SHIFT_JIS, Decision.CONVERT_FROM_UTF8}:
                    work_items.append(ID3WorkItem(change=change, apply_to="v2", frame_id="COMM", index=idx))

    empty_title_change = _detect_empty_title_change(v1_title_is_empty, v2_title_has_content)
    if empty_title_change is not None:
        changes.append(empty_title_change)
    return changes, work_items, has_v1, has_v2


def _detect_empty_title_change(v1_title_is_empty: bool, v2_title_has_content: bool) -> TagChange | None:
    if v1_title_is_empty and not v2_title_has_content:
        return TagChange(
            tag_version="v2",
            field_name="TIT2",
            original_text="",
            converted_text="",
            decision=Decision.EMPTY_TAG_TITLE,
            reason="title is empty in both v1 and v2",
        )
    return None


def apply_changes(file_path: Path, work_items: list[ID3WorkItem]) -> None:
    if ID3 is None:
        raise RuntimeError("mutagen is not available. Install dependencies first.")

    try:
        tag = ID3(file_path)
    except ID3NoHeaderError:
        tag = ID3()

    grouped: dict[tuple[str, int], ID3WorkItem] = {}
    for item in work_items:
        key = (item.frame_id, item.index)
        grouped[key] = item

    for (frame_id, index), item in grouped.items():
        value = item.change.converted_text
        if frame_id == "TIT2":
            _set_text_frame(tag, TIT2, frame_id, index, value)
        elif frame_id == "TPE1":
            _set_text_frame(tag, TPE1, frame_id, index, value)
        elif frame_id == "TALB":
            _set_text_frame(tag, TALB, frame_id, index, value)
        elif frame_id == "TPE2":
            _set_text_frame(tag, TPE2, frame_id, index, value)
        elif frame_id == "TCON":
            _set_text_frame(tag, TCON, frame_id, index, value)
        elif frame_id == "COMM":
            frames = tag.getall("COMM")
            if index < len(frames):
                frame = frames[index]
                frame.encoding = 1
                frame.text = [value]
            else:
                tag.add(COMM(encoding=1, lang="eng", desc="", text=[value]))

    tag.save(file_path, v2_version=3)


def _set_text_frame(tag: Any, frame_ctor: Any, frame_id: str, index: int, value: str) -> None:
    frames = tag.getall(frame_id)
    if index < len(frames):
        frame = frames[index]
        frame.encoding = 1
        frame.text = [value]
    else:
        tag.add(frame_ctor(encoding=1, text=[value]))





