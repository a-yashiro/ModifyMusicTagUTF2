from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil


def create_backup(file_path: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = file_path.with_suffix(file_path.suffix + f".{timestamp}.bak")
    shutil.copy2(file_path, backup_path)
    return backup_path









