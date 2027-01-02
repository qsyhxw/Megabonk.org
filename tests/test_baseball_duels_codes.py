"""Unit tests for Baseball Duels dual-clock codes, zero-leak replay, entity builds & pity derivation (zero third-party deps)."""
import copy
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_baseball_duels as mod


class TestBaseballDuelsCodes(unittest.TestCase):
    def setUp(self):
        self.data = mod.load_data()
        self.codes_data = mod.load_codes()

    def test_current_active_codes_and_rewards(self):
        active, expired, stale = mod.partition_codes(self.codes_data, dt.date(2027, 1, 3))
        self.assertEqual(len(active), 13)
        self.assertEqual(len(expired), 0)
        self.assertFalse(stale)
        m = mod.compute_metrics(self.data, self.codes_data, dt.date(2027, 1, 3))
        self.assertEqual(m["total_lucky"], 15)
        self.assertEqual(m["total_tickets"], 4000)
        self.assertEqual(m["total_release_cases"], 5)
        self.assertEqual(m["total_xmas_cases"], 2)
        self.assertEqual(m["total_allstar_cases"], 5)
        self.assertEqual(m["total_free_cases"], 12)
        self.assertEqual(m["tickets_basic_spins"], 16)
        self.assertEqual(m["code_pity_total"], 91)

    def test_historical_replay_before_launch_zero_leak(self):
        active, expired, stale = mod.partition_codes(self.codes_data, dt.date(2026, 12, 26))
        self.assertEqual(active, [])
        self.assertEqual(expired, [])
        self.assertFalse(stale)
        outputs, _faqs, _m = mod.render_all(self.data, self.codes_data, "contact@megabonk.org", dt.date(2026, 12, 26))
        hub = outputs["baseball-duels/index.html"]
        codes = outputs["baseball-duels/codes/index.html"]
        ab = outputs["baseball-duels/abilities-and-spins/index.html"]
        shop = outputs["baseball-duels/cases-and-shop/index.html"]
        tier = outputs["baseball-duels/tier-list/index.html"]
        self.assertNotIn("Get 0 Active Codes", hub)
        self.assertNotIn("10 Active Codes", hub)
        self.assertNotIn("12 Lucky Spins", hub)
        self.assertNotIn("3,000 Tickets", hub)
        self.assertIn("Check Codes &amp; Redeem Path", hub)
        self.assertIn("0 Basic + 0 Lucky", ab)
        self.assertIn("0 Pity (+0)", ab)
        self.assertNotIn("72 Pity", ab)
        self.assertNotIn("72/250 Pity", tier)
        self.assertNotIn("3,000 code Tickets", codes)
        self.assertNotIn("FIRSTSECRET", codes)
        self.assertNotIn("XMAS2026", codes)
        self.assertNotIn("REQUIEM", codes)
        self.assertNotIn("SORRYFORDELAY", codes)
        self.assertNotIn("2KCCU", codes)
        self.assertNotIn("nearly a third", codes)
        self.assertIn("With 0 active codes listed right now", codes)
        self.assertIn("0 Basic Spins (+0 Pity)", shop)
        self.assertNotIn("6 Release Cases", shop)

    def test_historical_replay_dec27_only_first_seven_and_37_pity(self):
        active, expired, stale = mod.partition_codes(self.codes_data, dt.date(2026, 12, 27))
        self.assertEqual(len(active), 7)
        self.assertNotIn("27", [c["code"] for c in active])
        self.assertIn("FULLCOUNT", [c["code"] for c in active])
        self.assertEqual(expired, [])
        self.assertFalse(stale)
        outputs, _faqs, m = mod.render_all(self.data, self.codes_data, "contact@megabonk.org", dt.date(2026, 12, 27))
        self.assertEqual(m["code_pity_total"], 37)
        ab = outputs["baseball-duels/abilities-and-spins/index.html"]
        codes = outputs["baseball-duels/codes/index.html"]
        self.assertIn("37 / 250 Pity (14.8%)", codes)
        self.assertNotIn("2KCCU", codes)
        self.assertNotIn("SORRYFORDELAY", codes)
        self.assertNotIn("like 27", codes)
        self.assertNotIn("nearly a third", codes)
        self.assertIn("12 Basic + 5 Lucky", ab)
        self.assertIn("37 Pity (+37)", ab)
        self.assertIn("213 Pity left", ab)
        self.assertNotIn("72 Pity", ab)

    def test_review_by_boundary_jan10_hidden_jan11_visible(self):
        out_ok, _f1, m1 = mod.render_all(self.data, self.codes_data, "contact@megabonk.org", dt.date(2027, 1, 10))
        self.assertFalse(m1["codes_stale"])
        self.assertIn('data-review-by="2027-01-10" hidden>', out_ok["baseball-duels/codes/index.html"])
        self.assertIn('data-review-by="2027-01-10" hidden>', out_ok["baseball-duels/index.html"])

        out_due, _f2, m2 = mod.render_all(self.data, self.codes_data, "contact@megabonk.org", dt.date(2027, 1, 11))
        self.assertTrue(m2["codes_stale"])
        self.assertIn('data-review-by="2027-01-10">', out_due["baseball-duels/codes/index.html"])
        self.assertIn('data-review-by="2027-01-10">', out_due["baseball-duels/index.html"])

    def test_zero_active_codes_state(self):
        c = copy.deepcopy(self.codes_data)
        for item in c["codes"]:
            item["status"] = "expired"
            item["expired_observed"] = "2027-01-03"
        active, expired, _stale = mod.partition_codes(c, dt.date(2027, 1, 3))
        self.assertEqual(len(active), 0)
        self.assertEqual(len(expired), 13)
        outputs, _faqs, m = mod.render_all(self.data, c, "contact@megabonk.org", dt.date(2027, 1, 3))
        self.assertEqual(m["active_codes_count"], 0)
        self.assertIn("0 active codes", outputs["baseball-duels/codes/index.html"])
        self.assertIn("No active codes listed", outputs["baseball-duels/index.html"])
        self.assertNotIn("13 Active Codes", outputs["baseball-duels/index.html"])
        self.assertNotIn("15 Lucky Spins", outputs["baseball-duels/index.html"])
        self.assertNotIn("4,000 Tickets", outputs["baseball-duels/index.html"])
        self.assertNotIn("Get 0 Active Codes", outputs["baseball-duels/index.html"])
        self.assertNotIn("Claim 0 Active Codes", outputs["baseball-duels/tier-list/index.html"])

    def test_benchmark_pages_and_presets_rendered(self):
        outputs, _faqs, _m = mod.render_all(self.data, self.codes_data, "contact@megabonk.org", dt.date(2027, 1, 3))
        self.assertEqual(len(outputs), 13)
        for rel in (
            "baseball-duels/tier-list/index.html",
            "baseball-duels/pitching-and-batting/index.html",
            "baseball-duels/abilities/twin-mirage/index.html",
            "baseball-duels/abilities/boomerang/index.html",
            "baseball-duels/abilities/focus-and-small-ball/index.html",
        ):
            self.assertIn(rel, outputs)
            self.assertIn("next-steps-bar", outputs[rel])
        self.assertIn("pity-copy-link", outputs["baseball-duels/abilities-and-spins/index.html"])
        self.assertIn("shop-copy-link", outputs["baseball-duels/cases-and-shop/index.html"])
        self.assertIn("2KCCU payout note", outputs["baseball-duels/codes/index.html"])
        self.assertIn("76 Pity", outputs["baseball-duels/codes/index.html"])
        self.assertIn("2027-01-02 20:27:00 UTC", outputs["baseball-duels/index.html"])

    def test_rarity_odds_sum_exact_100(self):
        total = round(sum(float(r["basic_odds_pct"]) for r in self.data["rarity_odds"]), 2)
        self.assertEqual(total, 100.0)


if __name__ == "__main__":
    unittest.main()
