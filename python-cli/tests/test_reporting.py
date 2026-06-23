import unittest
from pathlib import Path

from modify_music_tag_utf2.models import Decision, FileResult, TagChange
from modify_music_tag_utf2.reporting import build_json_report


class ReportingTests(unittest.TestCase):
    def test_build_json_report_groups_files(self) -> None:
        conversion_file = FileResult(
            file_path=Path("C:/music/needs_convert.mp3"),
            changes=[
                TagChange(
                    tag_version="v2",
                    field_name="TIT2",
                    original_text="\u00e3\u0081\u0082",
                    converted_text="\u3042",
                    decision=Decision.CONVERT_FROM_UTF8,
                    reason="decoded by convert_from_utf8",
                )
            ],
        )
        no_change_file = FileResult(
            file_path=Path("C:/music/no_change.mp3"),
            changes=[
                TagChange(
                    tag_version="v2",
                    field_name="TPE1",
                    original_text="ARTIST",
                    converted_text="ARTIST",
                    decision=Decision.ASCII_NO_CHANGE,
                    reason="ASCII only",
                ),
                TagChange(
                    tag_version="v2",
                    field_name="TALB",
                    original_text="\u30a2\u30eb\u30d0\u30e0",
                    converted_text="\u30a2\u30eb\u30d0\u30e0",
                    decision=Decision.ALREADY_UTF16_NO_CHANGE,
                    reason="already UTF-16/UTF-16BE",
                ),
            ],
        )
        empty_tag_file = FileResult(
            file_path=Path("C:/music/empty_title.mp3"),
            changes=[
                TagChange(
                    tag_version="v2",
                    field_name="TIT2",
                    original_text="",
                    converted_text="",
                    decision=Decision.EMPTY_TAG_TITLE,
                    reason="title is empty in both v1 and v2",
                )
            ],
        )
        no_tag_file = FileResult(
            file_path=Path("C:/music/no_tag.mp3"),
            no_tag=True,
            changes=[
                TagChange(
                    tag_version="none",
                    field_name="all",
                    original_text="",
                    converted_text="",
                    decision=Decision.NO_TAG,
                    reason="ID3v1 and ID3v2 tags are both missing",
                )
            ],
        )

        payload = build_json_report([conversion_file, no_change_file, empty_tag_file, no_tag_file], apply_mode=False)

        self.assertEqual(payload["mode"], "dry-run")
        self.assertEqual(payload["summary"]["conversion_required_file_count"], 1)
        self.assertEqual(payload["summary"]["no_conversion_needed_file_count"], 1)
        self.assertEqual(payload["summary"]["empty_tag_file_count"], 2)
        self.assertNotIn("no_tag_file_count", payload["summary"])
        self.assertEqual(len(payload["conversion_required_files"]), 1)
        self.assertEqual(len(payload["no_conversion_needed_files"]), 1)
        self.assertEqual(len(payload["empty_tag_files"]), 2)
        self.assertNotIn("no_tag_files", payload)
        self.assertFalse(payload["detailed"])
        self.assertEqual(payload["no_conversion_needed_files"][0]["changes"], [])

    def test_build_json_report_includes_no_change_when_detailed(self) -> None:
        no_change_file = FileResult(
            file_path=Path("C:/music/no_change.mp3"),
            changes=[
                TagChange(
                    tag_version="v2",
                    field_name="TPE1",
                    original_text="ARTIST",
                    converted_text="ARTIST",
                    decision=Decision.ASCII_NO_CHANGE,
                    reason="ASCII only",
                )
            ],
        )

        payload = build_json_report([no_change_file], apply_mode=False, detailed=True)

        self.assertTrue(payload["detailed"])
        self.assertEqual(len(payload["no_conversion_needed_files"][0]["changes"]), 1)
        self.assertEqual(payload["no_conversion_needed_files"][0]["changes"][0]["decision"], "ascii_no_change")


if __name__ == "__main__":
    unittest.main()


