import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NITROPAY_JS = ROOT / "assets" / "nitropay-units.js"


class TestNitroPayUnitsGridGuard(unittest.TestCase):
    def setUp(self) -> None:
        self.src = NITROPAY_JS.read_text(encoding="utf-8")

    def test_layout_container_helper_checks_grid_and_flex(self) -> None:
        self.assertIn("function isLayoutContainer(", self.src)
        self.assertRegex(
            self.src,
            r"grid\|flex|flex\|grid",
            "isLayoutContainer must guard both grid and flex display modes",
        )

    def test_filter_and_insert_both_skip_layout_containers(self) -> None:
        m_filter = re.search(
            r"function filterContentSections\(list\)\s*\{.*?\n  \}",
            self.src,
            flags=re.S,
        )
        self.assertIsNotNone(m_filter, "filterContentSections not found")
        self.assertIn("isLayoutContainer(s.parentNode)", m_filter.group(0))

        m_inject = re.search(
            r"function injectInContentAds\(nitro\)\s*\{.*?\n  \}",
            self.src,
            flags=re.S,
        )
        self.assertIsNotNone(m_inject, "injectInContentAds not found")
        self.assertIn("!isLayoutContainer(target.parentNode)", m_inject.group(0))
        self.assertIn("!isLayoutContainer(fallback)", m_inject.group(0))

    def test_trust_and_noindex_pages_still_excluded(self) -> None:
        self.assertIn("about|contact|privacy|privacy-policy|404", self.src)
        self.assertIn("noindex", self.src)


if __name__ == "__main__":
    unittest.main()
