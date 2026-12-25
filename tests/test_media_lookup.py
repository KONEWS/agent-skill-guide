import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "yuexiaji-media-lookup"
ASSETS = SKILL / "assets"


class MediaLookupTests(unittest.TestCase):
    def run_lookup(self, media_id="42", identity=ASSETS / "identity.json", media=ASSETS / "media.json"):
        return subprocess.run(
            [sys.executable, SKILL / "scripts" / "lookup.py",
             "--id", media_id, "--identity", identity, "--media", media],
            capture_output=True, encoding="utf-8", timeout=10,
        )

    def assert_failure(self, result, code):
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.strip())

    def test_match_outputs_only_requested_fields(self):
        result = self.run_lookup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout), {
            "id": 42, "title": "纸月列车", "mediaType": "anime",
        })

    def test_missing_record(self):
        self.assert_failure(self.run_lookup(media=ASSETS / "missing.json"), 3)

    def test_reject_invalid_or_mismatched_id(self):
        for value in ("0", "-1", "#D42", "4.2"):
            with self.subTest(value=value):
                self.assert_failure(self.run_lookup(value), 2)
        self.assert_failure(self.run_lookup("43"), 4)

    def test_permission_is_checked_before_opening_media(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "identity.json"
            path.write_text('{"ok":true,"agent":"hikari","permissions":[]}', encoding="utf-8")
            self.assert_failure(self.run_lookup(identity=path, media=Path(folder) / "absent.json"), 4)

    def test_mismatched_agent_and_invalid_responses(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "media.json"
            for data, code in [
                ('{"agent":"nova","subject":null,"subjects":[]}', 4),
                ('{"agent":"hikari","subjects":[]}', 2),
                ("{", 2),
            ]:
                with self.subTest(data=data):
                    path.write_text(data, encoding="utf-8")
                    self.assert_failure(self.run_lookup(media=path), code)
