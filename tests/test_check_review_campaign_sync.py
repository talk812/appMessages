#!/usr/bin/env python3
"""Prove the campaign check against the split iOS and Android updates."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_review_campaign_sync.py"
BUG = "c588cd23a43fcf05c11144f19314e116d101014f"
FIX = "7edc55ccd30064ed023f1734323ab378b82b209a"


def run(*args: str, script: Path = CHECK) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout + proc.stderr


class CampaignSyncTests(unittest.TestCase):
    def test_split_update(self):
        code, out = run("--commit", BUG)
        self.assertEqual(code, 1, out)
        self.assertIn("reviewCampaignV2 differs", out)
        self.assertIn("prompt", out)
        self.assertIn("threadsShare", out)

    def test_synced_update_and_working_tree(self):
        for args in (("--commit", FIX), ()):
            with self.subTest(args=args):
                code, out = run(*args)
                self.assertEqual(code, 0, out)
                self.assertEqual(out.strip(), "ok")

    def check_pair(self, ios, android):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / CHECK.name
            script.parent.mkdir()
            script.write_bytes(CHECK.read_bytes())
            for path, data in (("AppMessages.json", ios), ("AndroidAppMessages.json", android)):
                (root / path).write_text(json.dumps(data), encoding="utf-8")
            return run(script=script)

    def test_platform_content_and_key_order_are_independent(self):
        ios = {"version": 4, "messages": [], "versionTour": {"latestVersion": "2.0"},
               "reviewCampaignV2": {"prompt": {"zh": "甲", "en": "A"}}}
        android = {"version": 2, "messages": [{"id": "android"}],
                   "versionTour": {"latestVersion": "1.0"},
                   "reviewCampaignV2": {"prompt": {"en": "A", "zh": "甲"}}}
        self.assertEqual(self.check_pair(ios, android), (0, "ok\n"))

    def test_both_disabled(self):
        self.assertEqual(self.check_pair({}, {}), (0, "ok\n"))

    def test_one_sided_campaign(self):
        active = {"reviewCampaignV2": {"id": "test"}}
        for ios, android in ((active, {}), ({}, active)):
            code, out = self.check_pair(ios, android)
            self.assertEqual(code, 1, out)
            self.assertIn("missing reviewCampaignV2", out)

    def test_nested_boolean_is_distinct_from_number(self):
        ios = {"reviewCampaignV2": {"threadsShare": {"enabled": True}}}
        android = {"reviewCampaignV2": {"threadsShare": {"enabled": 1}}}
        code, out = self.check_pair(ios, android)
        self.assertEqual(code, 1, out)
        self.assertIn("threadsShare", out)


if __name__ == "__main__":
    unittest.main()
