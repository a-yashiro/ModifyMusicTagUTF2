from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .converter import process_file
from .reporting import render_summary, write_json_report
from .scanner import find_mp3_files


def _emit_line(text: str) -> None:
    if sys.stdout.isatty():
        print(text)
        return
    sys.stdout.buffer.write(text.encode("utf-8", errors="backslashreplace"))
    sys.stdout.buffer.write(b"\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="modify-music-tag-utf2",
        description="Normalize mp3 ID3 tags to UTF-16 with dry-run safety.",
    )
    parser.add_argument("folder", type=Path, help="Target folder to scan recursively")
    parser.add_argument("--apply", action="store_true", help="Write changes to files")
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Disable backup file creation in --apply mode",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        help="Write grouped JSON report to this file path",
    )
    parser.add_argument(
        "--detailed-report",
        action="store_true",
        help="Include no-conversion tag details in JSON report output",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        files = find_mp3_files(args.folder)
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if not files:
        if args.json_output is not None:
            write_json_report(args.json_output, [], apply_mode=args.apply, detailed=args.detailed_report)
            _emit_line(f"JSON report written: {args.json_output}")
        else:
            _emit_line("No mp3 files found.")
        return 0

    results = [process_file(file_path, apply=args.apply, create_backup_file=not args.no_backup) for file_path in files]
    if args.json_output is not None:
        write_json_report(args.json_output, results, apply_mode=args.apply, detailed=args.detailed_report)
        _emit_line(f"JSON report written: {args.json_output}")
    else:
        _emit_line(render_summary(results, apply_mode=args.apply))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())






