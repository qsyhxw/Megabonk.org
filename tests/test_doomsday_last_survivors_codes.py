"""Dual-clock and rendering regression tests for Doomsday: Last Survivors codes & hub."""
import datetime
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_doomsday_last_survivors as dls  # noqa: E402
import site_watch as sw  # noqa: E402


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
        # Earliest active review_by is 2026-12-31 (DLSWORLDRECORD)
        on_day = datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc)
        st_on = dls.filter_codes(self.payload, on_day)
        self.assertFalse(st_on["needs_review"])
        self.assertEqual(st_on["disputed_count"], 3)
        self.assertIn("DLSWORLDRECORD", {c["code"] for c in st_on["active"]})
        self.assertIn("DLSXMAS2026", {c["code"] for c in st_on["active"]})

        # After 2026-12-31T23:59:59Z, DLSWORLDRECORD moves to expired automatically
        after_wr = datetime.datetime(2027, 1, 1, 0, 5, tzinfo=datetime.timezone.utc)
        st_after_wr = dls.filter_codes(self.payload, after_wr)
        self.assertNotIn("DLSWORLDRECORD", {c["code"] for c in st_after_wr["active"]})
        self.assertIn("DLSWORLDRECORD", {c["code"] for c in st_after_wr["expired"]})

        # Disputed codes share payload review_by (2027-01-12); exact day is clean, next day triggers needs_review
        rb_date = datetime.date.fromisoformat(self.payload["review_by"])
        rb_day = datetime.datetime(rb_date.year, rb_date.month, rb_date.day, 12, 0, tzinfo=datetime.timezone.utc)
        st_rb = dls.filter_codes(self.payload, rb_day)
        self.assertFalse(st_rb["needs_review"])

        next_day = rb_day + datetime.timedelta(days=1)
        st_next = dls.filter_codes(self.payload, next_day)
        self.assertTrue(st_next["needs_review"])
        overdue_codes = {c["code"] for c in st_next["active"] if c["overdue_review"]}
        self.assertEqual(overdue_codes, {"THX2ALL2026WCS", "FIELDOFPASSION", "DLSFAIRYTAIL"})

    def test_overdue_review_by_flags_without_expiring_and_xmas_expires_after_jan31(self):
        # Two days past review_by, disputed codes remain active (no official expires_at) but set needs_review=True
        rb_date = datetime.date.fromisoformat(self.payload["review_by"])
        dt = datetime.datetime(rb_date.year, rb_date.month, rb_date.day, 12, 0, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=2)
        st = dls.filter_codes(self.payload, dt)
        self.assertTrue(st["needs_review"])
        self.assertGreater(len(st["active"]), 0)
        html, faqs = dls.build_codes(self.data, st)
        self.assertIn("manual verification due", html)
        # After 2027-01-31T23:59:59Z, DLSXMAS2026 automatically moves to expired
        after_xmas = datetime.datetime(2027, 2, 1, 0, 5, tzinfo=datetime.timezone.utc)
        st_after = dls.filter_codes(self.payload, after_xmas)
        self.assertNotIn("DLSXMAS2026", {c["code"] for c in st_after["active"]})
        self.assertIn("DLSXMAS2026", {c["code"] for c in st_after["expired"]})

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

    def test_buquan_new_pages_and_single_source_math(self):
        dt = dls.parse_as_of(self.payload["updated"], self.payload["updated"])
        outputs, faqs, _ = dls.render_all(dt)
        self.assertEqual(len(outputs), 21)
        self.assertEqual(len(self.data["heroes"]), 60)
        self.assertEqual(len(self.data["combinations"]), 12)
        self.assertEqual(len(self.data["commander_equipment"]), 18)
        self.assertEqual(len(self.data["equipment_alloy_costs"]), 20)
        self.assertEqual(sum(r["step_alloy"] for r in self.data["equipment_alloy_costs"]), 27850)
        self.assertEqual(self.data["equipment_alloy_costs"][-1]["total_alloy"], 27850)
        self.assertEqual(len(self.data["events"]), 12)
        self.assertEqual(len(self.data["top_commander_challenges"]), 9)
        self.assertEqual(len(self.data["planner_presets"]), 8)
        self.assertEqual(len(self.data["talent_trees"]), 16)
        self.assertEqual(len(self.data["boss_guides"]["hivemind_points"]), 7)
        self.assertEqual(len(self.data["boss_guides"]["titan_counters"]), 4)

        felix_entry = next(h for h in self.data["heroes"] if h["slug"] == "felix")
        self.assertEqual(felix_entry["talents"], ["Rider Squad", "General", "Skills"])

        equip_html = outputs["doomsday-last-survivors/equipment-and-armaments/index.html"]
        events_html = outputs["doomsday-last-survivors/events/index.html"]
        beg_html = outputs["doomsday-last-survivors/beginners-guide/index.html"]
        mig_html = outputs["doomsday-last-survivors/migration/index.html"]
        combos_html = outputs["doomsday-last-survivors/hero-combinations/index.html"]
        beasts_html = outputs["doomsday-last-survivors/beasts/index.html"]
        dl_html = outputs["doomsday-last-survivors/download-and-mods/index.html"]
        felix_html = outputs["doomsday-last-survivors/felix-build/index.html"]
        sophie_html = outputs["doomsday-last-survivors/sophie-build/index.html"]
        sakura_html = outputs["doomsday-last-survivors/sakura-build/index.html"]
        cath_html = outputs["doomsday-last-survivors/catherine-build/index.html"]
        talents_html = outputs["doomsday-last-survivors/talent-trees/index.html"]
        troops_html = outputs["doomsday-last-survivors/troops-and-speedups/index.html"]
        boss_html = outputs["doomsday-last-survivors/antpede-and-bosses/index.html"]

        self.assertIn("27,850", equip_html)
        self.assertIn("alloy-calc-app", equip_html)
        self.assertIn("Vanguard Helmet", equip_html)
        self.assertIn("3,000,000", events_html)
        self.assertIn("tc-calc-app", events_html)
        self.assertIn("630,000", events_html)
        self.assertIn("VIP 13", beg_html)
        self.assertIn("3 Legendary Fragments / day", beg_html)
        self.assertIn("Federation History &gt; 150 days", mig_html)
        self.assertIn("30-day immigration cooldown", mig_html)
        self.assertIn("Chasey", combos_html)
        self.assertIn("squad-planner-app", combos_html)
        self.assertIn("beast-calc-app", beasts_html)
        self.assertIn("Troop Type x Biochemical Beast Element", combos_html)
        self.assertIn("How to Fix Crashing on iPad, Android &amp; Windows PC", dl_html)
        self.assertIn("Accelerate and Overtake", felix_html)
        self.assertIn("Rapid Duel", felix_html)
        self.assertIn("?preset=felix-chasey#squad-planner", felix_html)
        self.assertIn("Giant&#x27;s Wrath", sophie_html)
        self.assertIn("900 Rage", sophie_html)
        self.assertIn("?preset=sophie-charon#squad-planner", sophie_html)
        self.assertIn("Seismic Wave Trap", boss_html)
        self.assertIn("13,440", boss_html)
        self.assertIn("Blood Spider", boss_html)
        self.assertIn("?preset=antpede-dps#squad-planner", boss_html)
        self.assertIn("First Form: Deadwood Slash", sakura_html)
        self.assertIn("Akatombo", sakura_html)
        self.assertIn("?preset=sakura-bodala#squad-planner", sakura_html)
        self.assertIn("primary=boyd-warden&amp;assistant=sakura&amp;lbeast=gaia-deer&amp;sbeast=hammer-pangolin", sakura_html)
        self.assertIn("primary=sakura&amp;assistant=isabella-vincens&amp;lbeast=gaia-deer&amp;sbeast=hurricane-draco", sakura_html)
        self.assertIn("Bloody Saw", cath_html)
        self.assertIn("Heroic Legacy", cath_html)
        self.assertIn("?preset=catherine-cynthia#squad-planner", cath_html)
        self.assertIn("primary=felix&amp;assistant=catherine-calamity&amp;lbeast=pluto-jellyfish&amp;sbeast=blaze-sabretooth", cath_html)
        self.assertIn("talent-planner-app", talents_html)
        self.assertIn("74 talent points", talents_html)
        self.assertIn("45 Ranged Squad + 0 Siege + 29 Attack", talents_html)
        self.assertNotIn("standard 33 Ranged Squad + 41 Skills", talents_html)
        self.assertIn("troop-calc-app", troops_html)
        self.assertIn("90,000", troops_html)
        self.assertIn('step="any"', troops_html)
        self.assertIn("1,000-troop batch heals", events_html)
        self.assertNotIn("Archipelago Raid (Island Raid)", events_html)
        self.assertNotIn("only drain heal speedups", events_html)
        cassius = next(h for h in self.data["heroes"] if h["slug"] == "cassius")
        self.assertEqual(cassius["talents"], ["Infantry Squad", "Garrison", "Skills"])

    def test_latest_code_selects_newest_added_date_regardless_of_order(self):
        unsorted_payload = {
            "updated": "2026-12-21",
            "patch": "1.64.0",
            "review_by": "2026-12-28",
            "codes": [
                {
                    "code": "OLDERFIRST",
                    "reward": "Older pack",
                    "category": "limited",
                    "added": "2026-11-01",
                    "expires_at": None,
                    "review_by": "2026-12-31",
                    "source_status": "Tracked.",
                },
                {
                    "code": "NEWESTSECOND",
                    "reward": "Newest pack",
                    "category": "limited",
                    "added": "2026-12-20",
                    "expires_at": None,
                    "review_by": "2027-01-15",
                    "source_status": "Tracked.",
                },
            ],
        }
        dt = datetime.datetime(2026, 12, 21, 12, 0, tzinfo=datetime.timezone.utc)
        st = dls.filter_codes(unsorted_payload, dt)
        home_html, _ = dls.build_home(self.data, st)
        self.assertIn("latest: <code>NEWESTSECOND</code>", home_html)
        self.assertNotIn("latest: <code>OLDERFIRST</code>", home_html)

    def test_sentinel_config_and_steam_title_match_regression(self):
        cfg = json.loads((ROOT / "config" / "sentinel.json").read_text(encoding="utf-8"))
        by_id = {s["id"]: s for s in cfg["sources"]}
        for sid in (
            "doomsday-last-survivors-appstore",
            "doomsday-last-survivors-steam",
            "doomsday-last-survivors-steam-app",
        ):
            self.assertIn(sid, by_id)
            self.assertTrue(by_id[sid].get("affected"))

        appstore = by_id["doomsday-last-survivors-appstore"]
        self.assertEqual(appstore["type"], "json")
        self.assertIn("results.0.version", appstore["monotonic_fields"])
        # Verify monotonic rollback guard rejects stale CDN downgrade
        prev = {"summary": {"values": {"results.0.version": "1.65.0"}}}
        stale = {"values": {"results.0.version": "1.64.0"}}
        self.assertIsNotNone(sw._is_monotonic_rollback(appstore, prev, stale))
        newer = {"values": {"results.0.version": "1.66.0"}}
        self.assertIsNone(sw._is_monotonic_rollback(appstore, prev, newer))

        steam_src = by_id["doomsday-last-survivors-steam"]
        self.assertEqual(steam_src["appid"], 2439510)
        pat = re.compile(steam_src["title_match"], re.I)

        should_keep = [
            "Version 1.49.0 Update Notice",
            "Version 1.65.0 Patch Notes & Hero Balance",
            "v1.65.2 Hotfix Maintenance",
            "Winter Sale & Optimization Patch",
            "OST Release + Balance Update",
            "Merchant Hero Balance & Bugfix",
            "New Crossover Collab & Gift Code",
            "Biochemical Beast & Chip Rework",
            "macOS Steam Platform Support Roadmap",
            "Dune Part 3 Event Notice",
            "New Ranged Heroes Joining the Roster",
            "Emergency Server Fix & Compensation",
        ]
        should_drop = [
            "50% Off Summer Sale Bundle",
            "Black Friday Top-Up Sale",
            "Official Merch Store Launch",
            "Original Soundtrack (OST) Now Available",
            "Collector Vinyl Pre-Order",
            "Community Giveaway & Sweepstakes",
            "Nominate Us for Steam Awards",
            "Wishlist Now on Steam",
        ]
        for title in should_keep:
            self.assertRegex(title, pat, f"Expected keep: {title}")
        for title in should_drop:
            self.assertNotRegex(title, pat, f"Expected drop: {title}")


if __name__ == "__main__":
    unittest.main()
