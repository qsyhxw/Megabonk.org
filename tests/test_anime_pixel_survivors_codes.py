"""Unit tests for Anime Pixel Survivors dual-clock codes & single-source rendering."""
import copy
import datetime as dt
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_anime_pixel_survivors as aps


class AnimePixelSurvivorsCodesTests(unittest.TestCase):
    def setUp(self):
        self.data = aps.load_data()
        self.codes = aps.load_codes()
        self.email = aps.load_contact_email()

    def test_zero_active_codes_baseline(self):
        as_of = aps.parse_iso_date(self.codes["updated"])
        active, expired, overdue = aps.partition_codes(self.codes, as_of)
        self.assertEqual(len(active), 0)
        self.assertEqual(len(expired), 0)
        self.assertFalse(overdue)

    def test_review_by_overdue_flag(self):
        past_review = aps.parse_iso_date(self.codes["review_by"]) + dt.timedelta(days=1)
        active, expired, overdue = aps.partition_codes(self.codes, past_review)
        self.assertEqual(len(active), 0)
        self.assertTrue(overdue)

    def test_historical_replay_and_expiry(self):
        mut_c = copy.deepcopy(self.codes)
        mut_c["codes"] = [
            {
                "code": "UPD5LIVE",
                "reward": "200 Gems",
                "added": "2027-01-05",
                "status": "active",
                "expires_at": "2027-01-20",
            },
            {
                "code": "OLDTEST",
                "reward": "100 Silver",
                "added": "2027-01-01",
                "status": "active",
                "expires_at": "2027-01-04",
            },
        ]
        # Before UPD5LIVE added
        a1, e1, _ = aps.partition_codes(mut_c, dt.date(2027, 1, 3))
        self.assertEqual([x["code"] for x in a1], ["OLDTEST"])
        self.assertEqual(len(e1), 0)

        # After OLDTEST expired & UPD5LIVE active
        a2, e2, _ = aps.partition_codes(mut_c, dt.date(2027, 1, 6))
        self.assertEqual([x["code"] for x in a2], ["UPD5LIVE"])
        self.assertEqual([x["code"] for x in e2], ["OLDTEST"])

    def test_render_zero_code_and_active_code_states(self):
        out0, _, m0 = aps.render_all(self.data, self.codes, self.email, dt.date(2027, 1, 2))
        self.assertEqual(m0["active_codes_count"], 0)
        self.assertIn("0 Verified Public Codes", out0["anime-pixel-survivors/codes/index.html"])
        self.assertIn("OPENBETA", out0["anime-pixel-survivors/codes/index.html"])

        mut_c = copy.deepcopy(self.codes)
        mut_c["codes"].append({
            "code": "PIXELHERO",
            "reward": "300 Gems",
            "added": "2027-01-04",
            "status": "active",
            "expires_at": None,
        })
        out1, _, m1 = aps.render_all(self.data, mut_c, self.email, dt.date(2027, 1, 4))
        self.assertEqual(m1["active_codes_count"], 1)
        self.assertIn("PIXELHERO", out1["anime-pixel-survivors/codes/index.html"])
        self.assertIn("1 Verified Public Codes", out1["anime-pixel-survivors/index.html"])


if __name__ == "__main__":
    unittest.main()
