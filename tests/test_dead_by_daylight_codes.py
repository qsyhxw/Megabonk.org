"""Regression tests for Dead by Daylight dual-clock codes, perk invariants, and mechanic accuracy (stdlib only)."""
import datetime
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_dead_by_daylight as dbd


class DeadByDaylightCodesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = dbd.load_data()
        cls.codes = dbd.load_codes_data()

    def test_roster_and_perk_counts_match_stats(self):
        self.assertEqual(len(self.data["survivors"]), self.data["stats"]["survivors_count"])
        self.assertEqual(len(self.data["killers"]), self.data["stats"]["killers_count"])
        self.assertEqual(len(self.data["survivor_perks"]), self.data["stats"]["survivor_perks_count"])
        self.assertEqual(len(self.data["builds"]), self.data["stats"]["builds_count"])
        self.assertEqual(len(self.data["survivors"]), 55)
        self.assertEqual(len(self.data["killers"]), 45)
        self.assertEqual(len(self.data["survivor_perks"]), 182)
        n_general = sum(1 for p in self.data["survivor_perks"] if p["ownerSlug"] == "general")
        n_unique = len(self.data["survivor_perks"]) - n_general
        self.assertEqual(n_general, 17)
        self.assertEqual(n_unique, 165)

    def test_equivalent_perks_share_tier_and_no_stale_mechanics(self):
        by_name = {p["name"]: p for p in self.data["survivor_perks"]}
        self.assertEqual(by_name["Decisive Strike"]["tier"], by_name["Will to Live"]["tier"])
        self.assertEqual(by_name["Decisive Strike"]["tier"], "S")
        self.assertEqual(by_name["Object of Obsession"]["tier"], by_name["Bound by Obsession"]["tier"])
        self.assertEqual(by_name["Sole Survivor"]["tier"], by_name["Down to the Last"]["tier"])
        # Ensure stale 80-second Off the Record and Hope outrun-4.6 errors cannot regress (word-boundary safe against 180 seconds)
        stale_80 = re.compile(r"\b80[\s-]seconds?\b", re.I)
        data_blob = (ROOT / "data/dead-by-daylight-data.json").read_text(encoding="utf-8")
        self.assertIsNone(stale_80.search(data_blob))
        self.assertNotIn("outrun 4.6 m/s", data_blob)
        for html_fp in sorted((ROOT / "dead-by-daylight").rglob("*.html")):
            txt = html_fp.read_text(encoding="utf-8")
            self.assertIsNone(stale_80.search(txt), html_fp.name)
            self.assertNotIn("outrun 4.6 m/s", txt, html_fp.name)
            self.assertNotIn("Verified active", txt, html_fp.name)

    def test_no_duplicate_code_ids_and_no_extrapolated_active_timestamps(self):
        codes_list = self.codes["codes"]
        ids = [c["code"] for c in codes_list]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate code entry found")
        for c in codes_list:
            self.assertIsNone(c.get("expires_at"), f"Unverified UTC cutoff should be null for {c['code']}")

    def test_historical_replay_hides_future_codes(self):
        as_of = datetime.datetime(2026, 11, 25, 12, 0, tzinfo=datetime.timezone.utc)
        st = dbd.filter_codes(self.codes, as_of)
        active_codes = {c["code"] for c in st["active"]}
        self.assertIn("NOTTODAY", active_codes)
        self.assertNotIn("DBDDY", active_codes)
        self.assertNotIn("SCOOBY", active_codes)
        self.assertEqual(st["total_bp"], 0)

    def test_review_by_boundary_same_day_vs_next_day(self):
        # On review_by day (2026-12-31), DBDDY is not yet overdue; on 2027-01-01 it becomes overdue without auto-expiring
        st_on = dbd.filter_codes(self.codes, datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc))
        map_on = {c["code"]: c for c in st_on["active"]}
        self.assertFalse(map_on["DBDDY"]["overdue_review"])
        st_after = dbd.filter_codes(self.codes, datetime.datetime(2027, 1, 1, 12, 0, tzinfo=datetime.timezone.utc))
        map_after = {c["code"]: c for c in st_after["active"]}
        self.assertIn("DBDDY", map_after)
        self.assertTrue(map_after["DBDDY"]["overdue_review"])
        self.assertTrue(st_after["needs_review"])

    def test_explicit_expires_at_boundary_and_zero_active_codes(self):
        synth = {
            "updated": "2026-12-21",
            "patch": "10.3.2b",
            "review_by": "2026-12-31",
            "codes": [
                {
                    "code": "TIMEDTEST",
                    "reward": "50,000 Bloodpoints",
                    "bloodpoints": 50000,
                    "category": "limited",
                    "added": "2026-12-01",
                    "expires_at": "2026-12-21T12:00:00Z",
                    "review_by": "2026-12-21",
                }
            ],
        }
        before = dbd.filter_codes(synth, datetime.datetime(2026, 12, 21, 11, 59, 59, tzinfo=datetime.timezone.utc))
        self.assertEqual(len(before["active"]), 1)
        self.assertEqual(before["total_bp"], 50000)
        after = dbd.filter_codes(synth, datetime.datetime(2026, 12, 21, 12, 0, 1, tzinfo=datetime.timezone.utc))
        self.assertEqual(len(after["active"]), 0)
        self.assertEqual(len(after["expired"]), 1)
        html, _ = dbd.build_codes(self.data, synth, after)
        self.assertIn("0 Community-Reported Active Codes", html)
        self.assertIn("No active codes in this group", html)
        codes_page = (ROOT / "dead-by-daylight/codes/index.html").read_text(encoding="utf-8")
        self.assertIn("Community-Reported Active Codes", codes_page)
        self.assertNotIn("before the late-December promotional window closes", codes_page)
        self.assertNotIn("Every active code works identically", codes_page)


if __name__ == "__main__":
    unittest.main()
