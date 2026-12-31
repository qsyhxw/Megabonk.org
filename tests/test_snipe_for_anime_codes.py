"""Unit tests for Snipe for Anime dual-clock codes logic (zero third-party deps)."""
import copy
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_snipe_for_anime as mod


class TestSnipeForAnimeCodes(unittest.TestCase):
    def setUp(self):
        self.data = mod.load_data()
        self.codes_data = mod.load_codes()

    def test_current_active_and_expired_split(self):
        active, expired, stale = mod.partition_codes(self.codes_data, dt.date(2027, 1, 1))
        self.assertEqual(
            [c["code"] for c in active],
            ["20KLIKES", "150KMEMBERS", "10KCCU", "PVP", "GOBLINRUSH", "1MILVISITS", "10KLIKES", "100KFAVS", "5KLIKES", "2KCCU"],
        )
        self.assertEqual([c["code"] for c in expired], ["RELEASE"])
        self.assertFalse(stale)

    def test_historical_replay_unmodified_before_launch(self):
        # Raw unmodified JSON on 2026-12-01 (before any code added): zero future codes leak
        active, expired, stale = mod.partition_codes(self.codes_data, dt.date(2026, 12, 1))
        self.assertEqual(active, [])
        self.assertEqual(expired, [])
        self.assertFalse(stale)

    def test_historical_replay_unmodified_before_release_observed_expired(self):
        # Raw unmodified JSON on 2026-12-25 (before Dec 30 codes added & before RELEASE expired on Dec 28)
        active, expired, stale = mod.partition_codes(self.codes_data, dt.date(2026, 12, 25))
        self.assertEqual([c["code"] for c in active], ["1MILVISITS", "10KLIKES", "100KFAVS", "5KLIKES", "2KCCU", "RELEASE"])
        self.assertEqual(expired, [])
        self.assertFalse(stale)

    def test_review_by_overdue_triggers_stale_notice_on_codes_and_hub(self):
        active, _expired, stale = mod.partition_codes(self.codes_data, dt.date(2027, 1, 10))
        self.assertTrue(stale)
        self.assertEqual(len(active), 10)
        outputs, _faqs, _m = mod.render_all(self.data, self.codes_data, "contact@megabonk.org", dt.date(2027, 1, 10))
        self.assertIn("last checked January 1, 2027", outputs["snipe-for-anime/codes/index.html"])
        self.assertIn("Verification due", outputs["snipe-for-anime/index.html"])

    def test_zero_active_codes_state(self):
        c = copy.deepcopy(self.codes_data)
        for item in c["codes"]:
            item["status"] = "expired"
            item["expired_observed"] = "2026-12-28"
        active, expired, _stale = mod.partition_codes(c, dt.date(2027, 1, 1))
        self.assertEqual(len(active), 0)
        self.assertEqual(len(expired), 11)
        outputs, _faqs, m = mod.render_all(self.data, c, "contact@megabonk.org", dt.date(2027, 1, 1))
        self.assertEqual(m["active_codes_count"], 0)
        self.assertIn("0 active codes", outputs["snipe-for-anime/codes/index.html"])
        self.assertIn("No active codes listed", outputs["snipe-for-anime/index.html"])

    def test_all_gamepasses_sum_exact(self):
        m = mod.compute_metrics(self.data, self.codes_data, dt.date(2027, 1, 1))
        self.assertEqual(m["gamepasses_count"], 7)
        self.assertEqual(m["gamepasses_total_robux"], 633)
        self.assertEqual(m["badges_count"], 5)


if __name__ == "__main__":
    unittest.main()
