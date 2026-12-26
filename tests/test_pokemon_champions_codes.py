import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_pokemon_champions as bpc


class TestPokemonChampionsCodes(unittest.TestCase):
    def setUp(self):
        self.codes_raw = bpc.load_codes_raw()
        self.game_data = bpc.load_data()

    def test_pre_launch_excludes_unreleased_codes(self):
        st = bpc.resolve_codes(self.codes_raw, "2026-04-07")
        self.assertEqual(st["active"], [])
        self.assertEqual(st["expired"], [])

    def test_release_day_activates_only_launch_code(self):
        st = bpc.resolve_codes(self.codes_raw, "2026-04-08")
        self.assertEqual([c["code"] for c in st["active"]], ["CHAMP10N"])
        self.assertEqual(st["expired"], [])

    def test_historical_date_has_multiple_active(self):
        st = bpc.resolve_codes(self.codes_raw, "2026-11-15")
        active_codes = {c["code"] for c in st["active"]}
        self.assertIn("10M1NTRNR", active_codes)
        self.assertIn("LA1CTRA1N1NG27", active_codes)

    def test_expiry_day_inclusive_and_next_day_zero_active(self):
        st_last = bpc.resolve_codes(self.codes_raw, "2026-12-31")
        self.assertEqual([c["code"] for c in st_last["active"]], ["10M1NTRNR"])
        st_after = bpc.resolve_codes(self.codes_raw, "2027-01-01")
        self.assertEqual(st_after["active"], [])
        self.assertEqual(len(st_after["expired"]), len(self.codes_raw["codes"]))

    def test_review_by_overdue_flags_active_code(self):
        sample = copy.deepcopy(self.codes_raw)
        sample["codes"].append({
            "code": "TESTREVIEW",
            "reward": "Test Item",
            "added": "2026-12-01",
            "expires_at": "2027-03-01",
            "review_by": "2026-12-20",
            "notes": "Synthetic fixture",
        })
        st = bpc.resolve_codes(sample, "2026-12-26")
        flagged = [c["code"] for c in st["needs_review"]]
        self.assertIn("TESTREVIEW", flagged)

    def test_home_bonus_vivillon_expires_after_jan_31(self):
        hb_jan = bpc.resolve_home_bonuses(self.game_data["home_bonuses"], "2027-01-31")
        viv_jan = [h for h in hb_jan if "Vivillon" in h["title"]][0]
        self.assertEqual(viv_jan["resolved_status"], "active")
        hb_feb = bpc.resolve_home_bonuses(self.game_data["home_bonuses"], "2027-02-01")
        viv_feb = [h for h in hb_feb if "Vivillon" in h["title"]][0]
        self.assertEqual(viv_feb["resolved_status"], "expired")


if __name__ == "__main__":
    unittest.main()
