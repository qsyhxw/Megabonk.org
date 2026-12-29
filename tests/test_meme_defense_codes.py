"""Unit tests for Meme Defense dual-clock code filtering & data integrity (stdlib only)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_meme_defense as bmd


class TestMemeDefenseCodes(unittest.TestCase):
    def setUp(self):
        self.data = bmd.load_data()
        self.cm = self.data["codes_meta"]

    def test_current_active_codes_on_updated_date(self):
        dt = bmd.parse_iso_dt(self.data["updated"])
        active, overdue = bmd.filter_active_codes(self.cm, dt)
        self.assertEqual(len(active), 3)
        self.assertFalse(overdue)
        gems, shards = bmd.sum_code_rewards(active)
        self.assertEqual(gems, 1750)
        self.assertEqual(shards, 25)

    def test_historical_replay_before_added(self):
        dt = bmd.parse_iso_dt("2026-12-20T00:00:00Z")
        active, overdue = bmd.filter_active_codes(self.cm, dt)
        self.assertEqual(active, [])
        self.assertFalse(overdue)

    def test_review_by_overdue_without_auto_expiry(self):
        dt = bmd.parse_iso_dt("2027-01-20T00:00:00Z")
        active, overdue = bmd.filter_active_codes(self.cm, dt)
        self.assertEqual(len(active), 3)
        self.assertTrue(overdue)

    def test_single_expired_code_excluded(self):
        mut = dict(self.cm)
        mut["active_codes"] = [
            dict(c, expires_at="2026-12-28T00:00:00Z") if c["code"] == "3MVISITS" else dict(c)
            for c in self.cm["active_codes"]
        ]
        dt = bmd.parse_iso_dt(self.data["updated"])
        active, _ = bmd.filter_active_codes(mut, dt)
        codes = [c["code"] for c in active]
        self.assertNotIn("3MVISITS", codes)
        self.assertEqual(len(codes), 2)

    def test_zero_active_no_code_leaks_anywhere(self):
        hashes = {"theme": "00000000", "hub": "00000000", "tools": "00000000"}
        shell = bmd.make_shell(hashes)
        bmd.verify_code_clocks(self.data, shell)

    def test_unit_slugs_unique_and_icons_exist(self):
        slugs = [u["slug"] for u in self.data["units"]]
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertGreaterEqual(len(slugs), 18)
        for u in self.data["units"]:
            p = ROOT / u["icon"].lstrip("/")
            self.assertTrue(p.is_file(), f"Missing unit icon: {u['icon']}")


if __name__ == "__main__":
    unittest.main()
