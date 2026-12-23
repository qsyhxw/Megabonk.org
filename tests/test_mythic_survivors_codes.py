"""Dual-clock, single-source count, and section-level rendering regression tests for Mythic Survivors."""
import datetime
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_mythic_survivors as ms  # noqa: E402


class TestMythicSurvivorsDualClock(unittest.TestCase):
    def setUp(self):
        self.payload = ms.load_codes_data()
        self.data = ms.load_data()
        self.pages_cfg = ms.load_pages()

    def test_historical_replay_hides_future_codes(self):
        # Before ESCAYT added date (2026-10-01), it must not appear in active or expired
        dt = datetime.datetime(2026, 9, 15, 12, 0, tzinfo=datetime.timezone.utc)
        st = ms.filter_codes(self.payload, dt)
        self.assertEqual(len(st["active"]), 0)
        self.assertEqual(len(st["expired"]), 0)

    def test_exact_expiry_timestamp_transitions_immediately(self):
        sample = {
            "updated": "2026-12-23",
            "patch": "1.1.6",
            "review_by": "2026-12-30",
            "portal_url": "https://redeem.mythicsurvivors.games",
            "codes": [
                {
                    "code": "WINTER2026",
                    "reward": "200 Gems",
                    "category": "event",
                    "added": "2026-12-10",
                    "expires_at": "2026-12-25T00:00:00+00:00",
                    "review_by": "2026-12-30",
                    "disputed": False,
                }
            ],
        }
        before = datetime.datetime(2026, 12, 24, 23, 59, 59, tzinfo=datetime.timezone.utc)
        at_exp = datetime.datetime(2026, 12, 25, 0, 0, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(len(ms.filter_codes(sample, before)["active"]), 1)
        st_exp = ms.filter_codes(sample, at_exp)
        self.assertEqual(len(st_exp["active"]), 0)
        self.assertEqual(len(st_exp["expired"]), 1)
        self.assertEqual(st_exp["expired"][0]["code"], "WINTER2026")

    def test_overdue_review_by_flags_without_expiring(self):
        on_day = datetime.datetime(2026, 12, 30, 12, 0, tzinfo=datetime.timezone.utc)
        st_on = ms.filter_codes(self.payload, on_day)
        self.assertFalse(st_on["needs_review"])
        self.assertEqual(len(st_on["active"]), 1)

        next_day = datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc)
        st_next = ms.filter_codes(self.payload, next_day)
        self.assertTrue(st_next["needs_review"])
        self.assertEqual(len(st_next["active"]), 1)
        html, _ = ms.build_codes(self.data, st_next)
        self.assertIn("Manual verification due:", html)

    def test_zero_active_codes_renders_cleanly_across_hub_codes_and_discovery(self):
        empty_payload = {
            "updated": "2026-12-23",
            "patch": "1.1.6",
            "review_by": "2026-12-30",
            "portal_url": "https://redeem.mythicsurvivors.games",
            "codes": [
                {
                    "code": "OLDEXPIRED",
                    "reward": "Past event pack",
                    "category": "event",
                    "added": "2026-06-15",
                    "expires_at": "2026-07-01T00:00:00+00:00",
                    "review_by": "2026-07-02",
                    "disputed": False,
                }
            ],
        }
        dt = datetime.datetime(2026, 12, 23, 12, 0, tzinfo=datetime.timezone.utc)
        st = ms.filter_codes(empty_payload, dt)
        self.assertEqual(len(st["active"]), 0)
        self.assertEqual(len(st["expired"]), 1)

        home_html, _ = ms.build_home(self.data, self.pages_cfg, st)
        codes_html, codes_qs = ms.build_codes(self.data, st)
        disc = ms.discovery_summary(self.data, st)

        self.assertIn("0 active gift codes on record as of 2026-12-23", home_html)
        self.assertIn("Gift Codes (0 Active)", home_html)
        self.assertNotIn("ESCAYT", home_html)
        self.assertIn("0 active codes on record as of 2026-12-23", codes_html)
        self.assertIn("No active promotional gift codes are on record", codes_html)
        self.assertIn("OLDEXPIRED", codes_html)
        self.assertIn("0 active Mythic Survivors gift codes on record as of 2026-12-23", codes_html)
        self.assertNotIn("working gift codes", codes_html.lower())
        self.assertIn("0 active gift codes on record as of 2026-12-23", disc)
        self.assertTrue(len(codes_qs) >= 3)

    def test_cross_page_date_decoupling_and_section_counts(self):
        # Change codes updated date independently of data/pages updated date
        alt_codes = json.loads(json.dumps(self.payload))
        alt_codes["updated"] = "2026-12-29"
        dt = ms.parse_as_of("__UPDATED__", alt_codes["updated"])
        st = ms.filter_codes(alt_codes, dt)
        home_html, _ = ms.build_home(self.data, self.pages_cfg, st)
        codes_html, _ = ms.build_codes(self.data, st)
        self.assertIn("Codes Checked 2026-12-29", home_html)
        self.assertIn("Updated 2026-12-29", codes_html)

        # Single-source counts verified per block (meta description, answer, table/tool, FAQ)
        dt_cur = ms.parse_as_of("__UPDATED__", self.payload["updated"])
        outputs, _, _ = ms.render_all(dt_cur)
        n_cls = len(self.data["classes"])
        n_weap = len(self.data["weapons"])
        n_sets = len(self.data["armor_sets"])
        n_runes = len(self.data["runes"])
        n_forge = len(self.data["forge_levels"])

        tier_html = outputs["mythic-survivors/tier-list/index.html"]
        self.assertIn(f'name="description" content="Mythic Survivors v{self.data["wiki_version"]} tier list ranking all {n_cls} classes, {n_weap} weapons', tier_html)
        self.assertIn(f"All {n_cls} Classes, {n_weap} Weapons &amp; {n_sets} Sets", tier_html)
        self.assertIn(f"Showing {n_weap} of {n_weap} weapons", tier_html)
        self.assertIn('id="faq"', tier_html)

        runes_html = outputs["mythic-survivors/runes-forge/index.html"]
        self.assertIn(f"interactive {n_runes}-rune lookup, Forge Lv.1-{n_forge} table", runes_html)
        self.assertIn(f"All {n_runes} Types", runes_html)
        self.assertIn(f"Level 1-{n_forge} Craft Odds", runes_html)
        self.assertIn('id="faq"', runes_html)

        # Protected legacy TDK/H1/live_versions & B01 dual-prerequisite recipe
        dl_html = outputs["mythic-survivors/download-mod/index.html"]
        self.assertIn("<title>Mythic Survivors Download &amp; Mod APK Identity Checks</title>", dl_html)
        self.assertEqual(dl_html.count('data-live="mythic-ios"'), 1)
        evo_html = outputs["mythic-survivors/evolution/index.html"]
        self.assertIn("<title>Mythic Survivors Evolution: Requirements &amp; Missing Picks</title>", evo_html)
        self.assertIn("Arcane Cut + Kratos &rarr; Dragon&rsquo;s Ashes", evo_html)

    def test_historical_replay_uses_as_of_date_not_updated_date(self):
        # B02: replay on 2026-09-15 must render "as of 2026-09-15" (0 active), never "as of 2026-12-23"
        dt = datetime.datetime(2026, 9, 15, 12, 0, tzinfo=datetime.timezone.utc)
        st = ms.filter_codes(self.payload, dt)
        self.assertEqual(st["as_of_date"], "2026-09-15")
        self.assertEqual(len(st["active"]), 0)
        codes_html, _ = ms.build_codes(self.data, st)
        home_html, _ = ms.build_home(self.data, self.pages_cfg, st)
        disc = ms.discovery_summary(self.data, st)
        self.assertIn("0 active codes on record as of 2026-09-15", codes_html)
        self.assertIn("0 active Mythic Survivors gift codes on record as of 2026-09-15", codes_html)
        self.assertNotIn("0 active codes on record as of 2026-12-23", codes_html)
        self.assertIn("0 active gift codes on record as of 2026-09-15", home_html)
        self.assertIn("0 active gift codes on record as of 2026-09-15", disc)

    def test_mixed_event_and_creator_codes_faq_and_community_scope(self):
        # B03: FAQ separates event/official vs creator codes and keeps community-reported Chapter 5 wording
        mixed = json.loads(json.dumps(self.payload))
        mixed["codes"].append(
            {
                "code": "WINTERFEST26",
                "reward": "500 Gems",
                "category": "event",
                "added": "2026-12-15",
                "expires_at": "2027-01-15T00:00:00+00:00",
                "review_by": "2026-12-30",
                "disputed": False,
            }
        )
        dt = datetime.datetime(2026, 12, 23, 12, 0, tzinfo=datetime.timezone.utc)
        st = ms.filter_codes(mixed, dt)
        codes_html, _ = ms.build_codes(self.data, st)
        self.assertIn("2 codes are tracked (1 event/official code and 1 creator-shared code", codes_html)
        self.assertIn("community notes cite a Chapter 5 claim threshold", codes_html)
        self.assertNotIn("2 creator-shared code", codes_html)

    def test_dynamic_counts_follow_in_memory_data_mutations(self):
        # A01: removing one weapon, armor set, and rune updates all rendered counts dynamically
        mut = json.loads(json.dumps(self.data))
        mut["weapons"].pop()
        mut["armor_sets"].pop()
        mut["runes"].pop()
        dt = ms.parse_as_of("__UPDATED__", self.payload["updated"])
        st = ms.filter_codes(self.payload, dt)
        home_html, _ = ms.build_home(mut, self.pages_cfg, st)
        tier_html, _ = ms.build_tier_list(mut)
        about_html, _, e404_html = ms.build_trust_and_404(mut, "contact@megabonk.org")
        self.assertIn("31 weapons", home_html)
        self.assertNotIn("32 Weapons", home_html)
        self.assertIn("31 Weapons &amp; 6 Sets", tier_html)
        self.assertIn("31 weapon rank effects, 6 armor sets, 17 rune roll ranges", about_html)
        self.assertIn("31 Weapons", e404_html)
        self.assertIn("17-rune lookup", e404_html)


if __name__ == "__main__":
    unittest.main()
