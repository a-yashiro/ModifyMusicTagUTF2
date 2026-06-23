from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from modify_music_tag_utf2.scanner import find_mp3_files


class ScannerTests(unittest.TestCase):
    def test_find_mp3_files(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.mp3").write_bytes(b"")
            (root / "b.txt").write_text("x", encoding="utf-8")
            sub = root / "sub"
            sub.mkdir()
            (sub / "c.mp3").write_bytes(b"")

            files = find_mp3_files(root)
            self.assertEqual([item.name for item in files], ["a.mp3", "c.mp3"])


if __name__ == "__main__":
    unittest.main()








