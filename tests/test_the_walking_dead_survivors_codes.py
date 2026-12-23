import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_the_walking_dead_survivors as b


class TestTwdsCodes(unittest.TestCase):
    def test_self_test_suite(self):
        b.run_self_test()

    def test_categories_and_dates(self):
        payload = b.load_codes_data()
        dt = b.parse_as_of(payload["updated"], payload["updated"])
        st = b.filter_codes(payload, dt)
        self.assertGreaterEqual(len(st["active"]), 1)
        self.assertIn("Event", st["categories"])
        self.assertTrue(any(c.get("category") == "Creator" for c in st["expired"]))


if __name__ == "__main__":
    unittest.main()
