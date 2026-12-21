"""Dual-clock and rendering regression tests for Doomsday: Last Survivors codes & hub."""
import datetime
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_doomsday_last_survivors as dls  # noqa: E402


class TestDoomsdayCodesDualClock(unittest.TestCase):
    def setUp(self):
        self.payload = dls.load_codes_data()
        self.data = dls.load_data()

    def test_historical_replay_hides_future_codes(self):
        # On 2026-11-20, DLSDUNE3 (added 2026-12-10) and DLSWORLDRECORD (added 2026-12-01) must NOT appear
        dt = datetime.datetime(2026, 11, 20, 12, 0, tzinfo=datetime.timezone.utc)
        st = dls.filter_codes(self.payload, dt)
        active_codes = {c["code"] for c in st["active"]}
        self.assertNotIn("DLSDUNE3", active_codes)
        self.assertNotIn("DLSWORLDRECORD", active_codes)
        self.assertIn("DLSFAIRYTAIL", active_codes)
        self.assertIn("2026THANKSGIVING", active_codes)

    def test_review_by_exact_day_and_next_day_boundary(self):
        # Earliest active review_by is 2026-12-28 (THX2ALL2026WCS, DLSFAIRYTAIL)
        on_day = datetime.datetime(2026, 12, 28, 12, 0, tzinfo=datetime.timezone.utc)
        st_on = dls.filter_codes(self.payload, on_day)
        self.assertFalse(st_on["needs_review"])
        self.assertEqual(st_on["disputed_count"], 1)

        next_day = datetime.datetime(2026, 12, 29, 12, 0, tzinfo=datetime.timezone.utc)
        st_next = dls.filter_codes(self.payload, next_day)
        self.assertTrue(st_next["needs_review"])
        overdue_codes = {c["code"] for c in st_next["active"] if c["overdue_review"]}
        self.assertEqual(overdue_codes, {"THX2ALL2026WCS", "DLSFAIRYTAIL"})

    def test_overdue_review_by_flags_without_expiring(self):
        # On 2027-01-05, codes with review_by 2026-12-31 remain active (no official expires_at) but set needs_review=True
        dt = datetime.datetime(2027, 1, 5, 12, 0, tzinfo=datetime.timezone.utc)
        st = dls.filter_codes(self.payload, dt)
        self.assertTrue(st["needs_review"])
        self.assertGreater(len(st["active"]), 0)
        html, faqs = dls.build_codes(self.data, st)
        self.assertIn("manual verification due", html)

    def test_zero_active_codes_renders_cleanly_across_hub_codes_and_discovery(self):
        empty_payload = {
            "updated": "2026-12-21",
            "patch": "1.64.0",
            "review_by": "2026-12-28",
            "codes": [
                {
                    "code": "EXPIREDTEST",
                    "reward": "Test bundle",
                    "category": "limited",
                    "added": "2026-01-01",
                    "expires_at": "2026-06-01T00:00:00+00:00",
                    "review_by": "2026-06-02",
                    "source_status": "Expired by explicit UTC timestamp.",
                }
            ],
        }
        dt = datetime.datetime(2026, 12, 21, 12, 0, tzinfo=datetime.timezone.utc)
        st = dls.filter_codes(empty_payload, dt)
        self.assertEqual(len(st["active"]), 0)
        self.assertEqual(st["disputed_count"], 0)
        self.assertEqual(len(st["expired"]), 1)

        home_html, _ = dls.build_home(self.data, st)
        codes_html, codes_faq = dls.build_codes(self.data, st)
        disc_text = dls.discovery_summary(self.data, st)
        self.assertIn("0 active", home_html)
        self.assertIn("No active gift codes on record as of 2026-12-21", home_html)
        self.assertIn("0 active gift codes on record as of 2026-12-21", home_html)
        self.assertNotIn("DLSDUNE3", home_html)
        self.assertIn("0 active codes", codes_html)
        self.assertIn("No active promotional gift codes are on record", codes_html)
        self.assertIn("0 active gift codes on record", codes_faq[0][1])
        self.assertIn('name="description" content="0 active Doomsday: Last Survivors gift codes on record', codes_html)
        self.assertNotIn("working gift codes", codes_html.lower())
        self.assertIn("0 active gift codes on record", disc_text)
        self.assertNotIn("disputed", disc_text)

    def test_counts_disputed_and_chips_match_json_single_source_of_truth(self):
        dt = dls.parse_as_of(self.payload["updated"], self.payload["updated"])
        outputs, faqs, st = dls.render_all(dt)
        n_active = len(st["active"])
        n_disputed = st["disputed_count"]
        n_heroes = len(self.data["heroes"])
        n_pairs = len(self.data["combinations"])
        n_beasts = len(self.data["beasts"])
        n_chips = len(self.data["beast_chips"])
        codes_html = outputs["doomsday-last-survivors/codes/index.html"]
        home_html = outputs["doomsday-last-survivors/index.html"]
        beasts_html = outputs["doomsday-last-survivors/beasts/index.html"]
        hq_html = outputs["doomsday-last-survivors/hq-upgrade-requirements/index.html"]
        self.assertIn(f"{n_active} tracked codes ({n_disputed} disputed", codes_html)
        self.assertIn("Verify in-game", codes_html)
        self.assertIn("<code>THX2ALL2026WCS</code><span>Verify in-game · ", home_html)
        self.assertIn("Observed Expired", codes_html)
        self.assertNotIn("working gift codes", codes_html.lower())
        err_html = outputs["doomsday-last-survivors/404.html"]
        self.assertIn("Tracked Gift Codes", err_html)
        self.assertNotIn("Active Gift Codes", err_html)
        self.assertIn(f"Gift Codes ({n_active} Tracked)", home_html)
        self.assertIn(f"Hero Tier List ({n_heroes} Heroes)", home_html)
        self.assertIn("S/A/B/C", home_html)
        self.assertIn(f"Best Hero Pairs ({n_pairs} Duos)", home_html)
        self.assertIn(f"Beasts &amp; Chips ({n_beasts} Beasts)", home_html)
        self.assertEqual(n_chips, 30)
        self.assertIn("Rank 5 (0)", beasts_html)
        self.assertIn("503,000", beasts_html)
        self.assertIn("625,000", beasts_html)
        self.assertIn("HQ 4 and HQ 5", hq_html)
        self.assertIn("from <strong>HQ 6 onward</strong>", hq_html)
        self.assertIn(f"({n_heroes} heroes)", outputs["doomsday-last-survivors/tier-list/index.html"])
        self.assertIn(f"{n_active} tracked gift codes ({n_disputed} disputed)", dls.discovery_summary(self.data, st))


if __name__ == "__main__":
    unittest.main()
