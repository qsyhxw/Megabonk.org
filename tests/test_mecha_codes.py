import copy
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_mecha as bm


class TestMechaCodes(unittest.TestCase):
    def setUp(self):
        self.data = bm.load_data()
        self.codes = bm.load_codes()
        self.email = bm.load_contact_email()

    def test_zero_active_state_clean(self):
        as_of = dt.date(2027, 1, 3)
        active, expired, stale = bm.partition_codes(self.codes, as_of)
        self.assertEqual(len(active), 0)
        self.assertEqual(len(expired), 0)
        self.assertFalse(stale)
        outputs, _faqs, _m = bm.render_all(self.data, self.codes, self.email, as_of)
        self.assertIn("0 active codes", outputs["mecha/codes/index.html"].lower())
        self.assertIn("0 Active Codes", outputs["mecha/index.html"])
        self.assertNotIn("data-copy-code=", outputs["mecha/codes/index.html"])

    def test_review_by_past_flags_stale(self):
        as_of = dt.date(2027, 1, 11)
        _active, _expired, stale = bm.partition_codes(self.codes, as_of)
        self.assertTrue(stale)
        outputs, _faqs, _m = bm.render_all(self.data, self.codes, self.email, as_of)
        self.assertIn("Recheck due after January 10, 2027", outputs["mecha/codes/index.html"])

    def test_future_added_code_filtered_on_earlier_date(self):
        mut = copy.deepcopy(self.codes)
        mut["codes"].append({
            "code": "NEWYEAR27",
            "reward": "250 Cash",
            "added": "2027-01-01",
            "status": "active",
            "expires_at": None,
        })
        active_before, _, _ = bm.partition_codes(mut, dt.date(2026, 12, 31))
        active_on, _, _ = bm.partition_codes(mut, dt.date(2027, 1, 1))
        self.assertEqual(len(active_before), 0)
        self.assertEqual(len(active_on), 1)
        self.assertEqual(active_on[0]["code"], "NEWYEAR27")

    def test_expires_at_moves_code_to_expired(self):
        mut = copy.deepcopy(self.codes)
        mut["codes"].append({
            "code": "WINTERMECH",
            "reward": "300 Cash",
            "added": "2026-12-29",
            "status": "active",
            "expires_at": "2027-01-08",
        })
        a1, e1, _ = bm.partition_codes(mut, dt.date(2027, 1, 7))
        a2, e2, _ = bm.partition_codes(mut, dt.date(2027, 1, 8))
        self.assertEqual(len(a1), 1)
        self.assertEqual(len(e1), 0)
        self.assertEqual(len(a2), 0)
        self.assertEqual(len(e2), 1)
        outputs, _faqs, _m = bm.render_all(self.data, mut, self.email, dt.date(2027, 1, 8))
        self.assertIn("Expired MECHA Codes", outputs["mecha/codes/index.html"])
        self.assertIn("WINTERMECH", outputs["mecha/codes/index.html"])

    def test_active_code_renders_copy_button_and_hub_count(self):
        mut = copy.deepcopy(self.codes)
        mut["codes"].append({
            "code": "PROWLER100",
            "reward": "100 Cash",
            "added": "2026-12-29",
            "status": "active",
            "expires_at": None,
        })
        outputs, _faqs, _m = bm.render_all(self.data, mut, self.email, dt.date(2026, 12, 29))
        self.assertIn('data-copy-code="PROWLER100"', outputs["mecha/codes/index.html"])
        self.assertIn("1 Active Codes", outputs["mecha/index.html"])

    def test_holiday_map_expiry_switches_copy(self):
        out_active, _f1, m1 = bm.render_all(self.data, self.codes, self.email, dt.date(2027, 1, 8))
        out_ended, _f2, m2 = bm.render_all(self.data, self.codes, self.email, dt.date(2027, 1, 9))
        self.assertTrue(m1["holiday_active"])
        self.assertEqual(m1["active_maps_count"], 5)
        self.assertFalse(m2["holiday_active"])
        self.assertEqual(m2["active_maps_count"], 4)
        self.assertIn("4 Maps", out_ended["mecha/index.html"])
        self.assertIn("Seasonal rotation ended January 8, 2027", out_ended["mecha/mechs-and-maps/index.html"])

    def test_self_test_passes(self):
        bm.self_test()


if __name__ == "__main__":
    unittest.main()
