import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import warhammer_secrets_codes as wsc  # noqa: E402


class TestWarhammerSecretsCodes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data" / "warhammer-codes.json").read_text(encoding="utf-8"))
        cls.html = (ROOT / "warhammer-survivors" / "secrets" / "index.html").read_text(encoding="utf-8")

    def test_data_integrity_and_no_duplicate_universe_codes(self):
        seen = set()
        for row in self.data["codes"]:
            self.assertEqual(row["code"], row["code"].lower().strip())
            self.assertNotIn(" ", row["code"])
            key = (row["universe"], row["code"])
            self.assertNotIn(key, seen, f"Duplicate code in universe: {key}")
            seen.add(key)
        self.assertGreaterEqual(len(self.data["codes"]), 130)
        self.assertEqual(len(self.data["riddles"]), 15)

    def test_tdk_and_canonical_preserved(self):
        self.assertIn("<title>Warhammer Survivors Secrets Menu and Incantations</title>", self.html)
        self.assertIn(
            '<meta name="description" content="Find the relic that opens Secrets in each universe, distinguish incantations from riddles, and check selected reported launch unlock codes.">',
            self.html,
        )
        self.assertIn("<h1>Warhammer Survivors Secrets menu</h1>", self.html)
        self.assertIn('<link rel="canonical" href="https://megabonk.org/warhammer-survivors/secrets/">', self.html)
        self.assertIn('data-format="codes"', self.html)

    def test_block_level_dynamic_counts_match_json(self):
        as_of_dt = wsc.parse_as_of(self.data["updated"], self.data["updated"])
        active, needs_review = wsc.filter_codes(self.data, as_of_dt)
        self.assertFalse(needs_review)
        stats = wsc.compute_stats(active, self.data["riddles"])

        # Answer box check
        ans_m = re.search(r'<div class="answer">(.*?)</div>', self.html, re.S)
        self.assertIsNotNone(ans_m)
        self.assertIn(f"all {stats['total']} codes", ans_m.group(1))
        self.assertIn(f"{stats['c40k']} Warhammer 40,000", ans_m.group(1))
        self.assertIn(f"{stats['caos']} Age of Sigmar", ans_m.group(1))
        self.assertIn(f"{stats['cuni']} universal Paint Pots", ans_m.group(1))

        # Status line & tabs check
        status_m = re.search(r'<p class="wh-codes-status">(.*?)</p>', self.html, re.S)
        self.assertIsNotNone(status_m)
        self.assertIn(f"{stats['total']} active incantation codes", status_m.group(1))
        self.assertIn(f"All ({stats['total']})", self.html)
        self.assertIn(f"Warhammer 40,000 ({stats['c40k']})", self.html)
        self.assertIn(f"Age of Sigmar ({stats['caos']})", self.html)
        self.assertIn(f"Paint Pots ({stats['cuni']})", self.html)
        self.assertIn(f"Free Update 1 ({stats['cfu1']})", self.html)

        # Table rows count
        row_matches = re.findall(r'<tr data-code="[^"]+"', self.html)
        self.assertEqual(len(row_matches), stats["total"])

        # FAQ block check
        faq_m = re.search(r'<section id="faq">(.*?)</section>', self.html, re.S)
        self.assertIsNotNone(faq_m)
        self.assertIn(f"{stats['total']} permanent in-game Secrets incantation codes", faq_m.group(1))
        self.assertIn(f"added {stats['cfu1']} incantation codes", faq_m.group(1))

        # Table appears before first H2 (F1 codes format gate)
        main_m = re.search(r'<main id="main"[^>]*>(.*?)</main>', self.html, re.S)
        self.assertIsNotNone(main_m)
        main_html = main_m.group(1)
        self.assertLess(main_html.find("<table"), main_html.find("<h2"))

    def test_dual_clock_regression_three_scenarios(self):
        # 1. Historical replay before Free Update 1 (2026-12-08): 5 FU1 codes must NOT leak
        pre_fu1, review_pre = wsc.filter_codes(self.data, wsc.parse_as_of("2026-12-08", self.data["updated"]))
        self.assertFalse(review_pre)
        self.assertEqual(len(pre_fu1), len(self.data["codes"]) - 5)
        self.assertNotIn("primehelix", {r["code"] for r in pre_fu1})
        self.assertNotIn("bloodstalker", {r["code"] for r in pre_fu1})

        # 2. Past review_by (2027-02-15): needs_review must be True and rendered in status line
        past_active, review_past = wsc.filter_codes(self.data, wsc.parse_as_of("2027-02-15", self.data["updated"]))
        self.assertTrue(review_past)
        self.assertEqual(len(past_active), len(self.data["codes"]))
        rendered_past = wsc.render_secrets_main(self.data, past_active, review_past)
        self.assertIn(f"Review pending after {self.data['review_by']}", rendered_past)

        # 3. Zero active codes (replay before launch 2026-11-01): 0 active codes renders cleanly
        zero_active, _ = wsc.filter_codes(self.data, wsc.parse_as_of("2026-11-01", self.data["updated"]))
        self.assertEqual(len(zero_active), 0)
        rendered_zero = wsc.render_secrets_main(self.data, zero_active, False)
        self.assertIn("0 active incantation codes", rendered_zero)
        self.assertIn("No active incantation codes are available", rendered_zero)


if __name__ == "__main__":
    unittest.main()
