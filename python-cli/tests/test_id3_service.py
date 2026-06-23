import unittest

from modify_music_tag_utf2.id3_service import _detect_empty_title_change
from modify_music_tag_utf2.models import Decision


class ID3ServiceTests(unittest.TestCase):
    def test_ignore_v1_empty_when_v2_has_content(self) -> None:
        change = _detect_empty_title_change(v1_title_is_empty=True, v2_title_has_content=True)
        self.assertIsNone(change)

    def test_record_empty_title_when_both_v1_and_v2_are_empty(self) -> None:
        change = _detect_empty_title_change(v1_title_is_empty=True, v2_title_has_content=False)
        self.assertIsNotNone(change)
        assert change is not None
        self.assertEqual(change.decision, Decision.EMPTY_TAG_TITLE)
        self.assertEqual(change.field_name, "TIT2")


if __name__ == "__main__":
    unittest.main()



