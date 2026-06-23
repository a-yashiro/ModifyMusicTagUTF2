from pathlib import Path
import unittest

from modify_music_tag_utf2.id3_service import parse_filename_to_tags_placeholder


class NoTagHookTests(unittest.TestCase):
    def test_no_tag_placeholder_returns_empty_dict(self) -> None:
        result = parse_filename_to_tags_placeholder(Path("dummy.mp3"))
        self.assertEqual(result, {})


if __name__ == "__main__":
    unittest.main()








