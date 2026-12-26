"""Regression tests for scripts/v320_present.py Steam Workshop action-link guard."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import v320_present as vp


class SteamWorkshopLinkGuardTests(unittest.TestCase):
    def test_workshop_action_urls_are_not_evidence(self):
        for url in (
            "https://steamcommunity.com/app/1942280/workshop/",
            "https://steamcommunity.com/app/1942280/workshop/?l=english",
            "https://steamcommunity.com/app/1942280/workshop",
            "https://steamcommunity.com/workshop/browse/?appid=1942280",
            "https://steamcommunity.com/sharedfiles/filedetails/?id=12345",
        ):
            with self.subTest(url=url):
                self.assertFalse(vp.is_evidence(url))

    def test_steam_community_discussions_and_announcements_remain_evidence(self):
        for url in (
            "https://steamcommunity.com/app/1942280/discussions/0/123/",
            "https://steamcommunity.com/app/1942280/announcements/?l=english",
            "https://steamcommunity.com/app/1942280/workshop/discussions/0/123/",
            "https://steamcommunity.com/games/1942280/announcements/detail/123",
        ):
            with self.subTest(url=url):
                self.assertTrue(vp.is_evidence(url))

    def test_transform_preserves_workshop_app_link_and_unwraps_discussion(self):
        html = (
            "<!doctype html><html><body><main>"
            '<p>Open <a href="https://steamcommunity.com/app/1942280/workshop/?l=english">Brotato Workshop</a> '
            'and skip <a href="https://steamcommunity.com/app/1942280/discussions/0/123/">Steam thread</a>.</p>'
            "</main></body></html>"
        )
        out = vp.transform(html, "megabonk.org")
        self.assertIn('href="https://steamcommunity.com/app/1942280/workshop/?l=english"', out)
        self.assertNotIn('href="https://steamcommunity.com/app/1942280/discussions/0/123/"', out)
        self.assertIn("Steam thread", out)


if __name__ == "__main__":
    unittest.main()
