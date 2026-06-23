from __future__ import annotations

from pathlib import Path


def find_mp3_files(root: Path) -> list[Path]:
    if not root.exists():
        raise FileNotFoundError(f"Input folder does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Input path is not a folder: {root}")

    return sorted(p for p in root.rglob("*.mp3") if p.is_file())









