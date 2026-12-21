import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import site_watch


class DummyIssues:
    def __init__(self, states=None):
        self.states = states or {}
        self.created = []

    def ensure_label(self, label, color):
        pass

    def last_state(self, label, key):
        return self.states.get(key, (None, None))

    def create(self, title, body, label, key, state, close=False):
        self.created.append((title, key, state, close))
        return f"https://example.test/issues/{len(self.created)}"


class SiteWatchTests(unittest.TestCase):
    def setUp(self):
        site_watch.NOTICES.clear()

    def test_monotonic_rollback_versions_and_timestamps(self):
        src = {"monotonic_fields": ["results.0.currentVersionReleaseDate", "results.0.version"]}
        prev = {
            "summary": {
                "values": {
                    "results.0.currentVersionReleaseDate": "2026-12-21T02:53:17Z",
                    "results.0.version": "1.7.0",
                }
            }
        }
        stale = {
            "values": {
                "results.0.currentVersionReleaseDate": "2026-12-04T09:44:31Z",
                "results.0.version": "1.6.0",
            }
        }
        self.assertIsNotNone(site_watch._is_monotonic_rollback(src, prev, stale))

        # Semver double-digit minor must NOT be treated as a rollback (1.10.0 > 1.9.0)
        prev_v9 = {
            "summary": {
                "values": {
                    "results.0.currentVersionReleaseDate": "2026-12-21T02:53:17Z",
                    "results.0.version": "1.9.0",
                }
            }
        }
        next_v10 = {
            "values": {
                "results.0.currentVersionReleaseDate": "2027-01-05T02:53:17Z",
                "results.0.version": "1.10.0",
            }
        }
        self.assertIsNone(site_watch._is_monotonic_rollback(src, prev_v9, next_v10))

        # Version rollback alone is caught even if timestamp is equal
        stale_ver_only = {
            "values": {
                "results.0.currentVersionReleaseDate": "2026-12-21T02:53:17Z",
                "results.0.version": "1.6.9",
            }
        }
        self.assertIn("results.0.version regressed", site_watch._is_monotonic_rollback(src, prev, stale_ver_only))

    def test_soft_fail_source_warns_without_failing_run(self):
        cfg = {
            "site": "megabonk.org",
            "sources": [
                {"id": "aux-src", "type": "page_hash", "url": "https://example.test", "soft_fail": True},
                {"id": "ok-src", "type": "page_hash", "url": "https://example.test/ok"},
            ],
        }
        issues = DummyIssues({
            "sentinel:ok-src": ({"fp": "abc", "summary": {}, "at": "2026-12-21T00:00Z"}, "https://example.test/1")
        })

        def fake_snapshot(src):
            if src["id"] == "aux-src":
                raise site_watch.WatchError("blocked [title='One moment, please...']")
            return "abc", {"chars": 300, "head": "ok"}, []

        err = io.StringIO()
        out = io.StringIO()
        with mock.patch.object(site_watch, "snapshot", side_effect=fake_snapshot):
            with redirect_stderr(err), redirect_stdout(out):
                failures, warnings = site_watch.run_sentinel(cfg, issues)

        self.assertEqual(failures, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("aux-src", warnings[0])
        self.assertIn("::warning::aux-src: SOFT-FAILED", err.getvalue())

        # Only warnings (no notices, no hard failures) should not emit a digest email
        mail_out = io.StringIO()
        with redirect_stdout(mail_out):
            site_watch.send_digest(cfg, "sentinel", failures, dry=True, warnings=warnings)
        self.assertEqual(mail_out.getvalue(), "")

        # When there is a notice, warnings are appended to the digest
        site_watch.note("Demo update", "https://example.test/issues/1", "   - changed")
        mail_out2 = io.StringIO()
        with redirect_stdout(mail_out2):
            site_watch.send_digest(cfg, "sentinel", failures, dry=True, warnings=warnings)
        self.assertIn("可选辅助源抓取告警", mail_out2.getvalue())
        self.assertIn("aux-src", mail_out2.getvalue())

    def test_main_exits_zero_on_soft_fail_only_and_writes_summary(self):
        cfg = {
            "site": "megabonk.org",
            "sources": [{"id": "aux-src", "type": "page_hash", "url": "https://example.test", "soft_fail": True}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "sentinel.json"
            summary_path = Path(tmp) / "summary.md"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
            with mock.patch.object(site_watch, "snapshot", side_effect=site_watch.WatchError("429")), \
                 mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary_path)}, clear=False), \
                 mock.patch.object(sys, "argv", ["site_watch.py", "sentinel", "--config", str(cfg_path), "--dry-run"]):
                with self.assertRaises(SystemExit) as cm:
                    site_watch.main()
            self.assertEqual(cm.exception.code, 0)
            self.assertIn("Soft-fail warnings:", summary_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
