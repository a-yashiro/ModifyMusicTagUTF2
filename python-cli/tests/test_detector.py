import unittest

from modify_music_tag_utf2.models import Decision
from modify_music_tag_utf2.sjis_detector import detect_candidate, is_ascii_only


class DetectorTests(unittest.TestCase):
    def test_ascii_detection(self) -> None:
        self.assertTrue(is_ascii_only("ABC123"))

    def test_utf8_mojibake_recovery(self) -> None:
        original = "\u3042\u3044\u3046"
        mojibake = original.encode("utf-8").decode("latin-1")
        result = detect_candidate(mojibake)
        self.assertEqual(result.decision, Decision.CONVERT_FROM_UTF8)
        self.assertEqual(result.converted_text, original)

    def test_shift_jis_mojibake_recovery(self) -> None:
        original = "\u3042\u3044\u3046"
        mojibake = original.encode("cp932").decode("latin-1")
        result = detect_candidate(mojibake)
        self.assertEqual(result.decision, Decision.CONVERT_FROM_SHIFT_JIS)
        self.assertEqual(result.converted_text, original)


if __name__ == "__main__":
    unittest.main()







