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
        site_watch._FETCH_CACHE.clear()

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

    def test_rss_fallback_html_matches_rss_and_shares_cache_with_page_hash(self):
        html_doc = (
            b'<html><body>'
            b'<div class="formatted_description user_formatted">' + b'A' * 250 + b'</div>'
            b'<div class="more_information"></div>'
            b'<section class="game_devlog">'
            b'<a href="https://clessio.itch.io/poksurvivor-burst/devlog/1878492/1150">11.5.0</a>'
            b'<a href="https://clessio.itch.io/poksurvivor-burst/devlog/1855735/1141">11.4.1</a>'
            b'</section></body></html>'
        )
        cfg = {
            "site": "megabonk.org",
            "sources": [
                {
                    "id": "psb-devlog",
                    "type": "rss",
                    "url": "https://clessio.itch.io/poksurvivor-burst/devlog.rss",
                    "fallback_html": {
                        "url": "https://clessio.itch.io/poksurvivor-burst",
                        "section": r'<section[^>]*class="[^"]*game_devlog[^"]*"[^>]*>(.*?)</section>',
                        "link_pattern": r'<a[^>]+href="([^"]*/devlog/\d+/[^"]+)"[^>]*>(.*?)</a>',
                    },
                    "soft_fail_statuses": [429],
                },
                {
                    "id": "psb-page",
                    "type": "page_hash",
                    "url": "https://clessio.itch.io/poksurvivor-burst",
                    "extract": r'<div class="formatted_description[^"]*"[^>]*>(.*?)</div>\s*<div class="more_information',
                    "min_chars": 200,
                    "soft_fail": True,
                },
            ],
        }
        calls = []

        def fake_http_get(url, headers=None, tries=3):
            calls.append(url)
            if url.endswith("/devlog.rss"):
                raise site_watch.WatchError("fetch failed: HTTP Error 429: Too Many Requests", status=429)
            return html_doc

        issues = DummyIssues({
            "sentinel:psb-devlog": (
                {
                    "fp": "https://clessio.itch.io/poksurvivor-burst/devlog/1878492/1150",
                    "summary": {"ids": ["https://clessio.itch.io/poksurvivor-burst/devlog/1878492/1150"]},
                    "at": "2026-12-19T23:28Z",
                },
                "https://example.test/issues/196",
            )
        })

        err = io.StringIO()
        out = io.StringIO()
        with mock.patch.object(site_watch, "http_get", side_effect=fake_http_get):
            with redirect_stderr(err), redirect_stdout(out):
                failures, warnings = site_watch.run_sentinel(cfg, issues)

        self.assertEqual(failures, [])
        self.assertEqual(warnings, [])
        self.assertIn("psb-devlog: unchanged", out.getvalue())
        self.assertIn("falling back to https://clessio.itch.io/poksurvivor-burst", err.getvalue())
        # The shared HTML page must only be fetched once across devlog fallback + page_hash
        self.assertEqual(calls.count("https://clessio.itch.io/poksurvivor-burst"), 1)

    def test_soft_fail_statuses_only_degrades_matching_http_status(self):
        cfg = {
            "site": "megabonk.org",
            "sources": [
                {
                    "id": "rate-limited-src",
                    "type": "rss",
                    "url": "https://example.test/devlog.rss",
                    "soft_fail_statuses": [429],
                },
                {
                    "id": "broken-404-src",
                    "type": "rss",
                    "url": "https://example.test/missing.rss",
                    "soft_fail_statuses": [429],
                },
            ],
        }

        def fake_http_get(url, headers=None, tries=3):
            if "missing" in url:
                raise site_watch.WatchError("fetch failed: HTTP Error 404: Not Found", status=404)
            raise site_watch.WatchError("fetch failed: HTTP Error 429: Too Many Requests", status=429)

        issues = DummyIssues()
        err = io.StringIO()
        out = io.StringIO()
        with mock.patch.object(site_watch, "http_get", side_effect=fake_http_get):
            with redirect_stderr(err), redirect_stdout(out):
                failures, warnings = site_watch.run_sentinel(cfg, issues)

        self.assertEqual(len(warnings), 1)
        self.assertIn("rate-limited-src", warnings[0])
        self.assertEqual(len(failures), 1)
        self.assertIn("broken-404-src", failures[0])

    def test_http_get_preserves_http_status_on_watch_error(self):
        http_429 = site_watch.urllib.error.HTTPError(
            "https://example.test/devlog.rss", 429, "Too Many Requests", {}, None
        )
        with mock.patch.object(site_watch.urllib.request, "urlopen", side_effect=http_429), \
             mock.patch.object(site_watch.time, "sleep"):
            with self.assertRaises(site_watch.WatchError) as cm:
                site_watch.http_get("https://example.test/devlog.rss", tries=2)
        self.assertEqual(cm.exception.status, 429)

    def test_page_hash_text_mode_ignores_html_attribute_order(self):
        src = {
            "id": "itch-page",
            "type": "page_hash",
            "url": "https://example.test/game",
            "extract": r'<div class="desc">(.*?)</div>',
            "hash_mode": "text",
            "min_chars": 10,
        }
        body_a = b'<div class="desc"><p>Hello <a href="https://d.gg/1" rel="nofollow" referrerpolicy="origin">Discord</a> world</p></div>'
        body_b = b'<div class="desc"><p>Hello <a href="https://d.gg/1" referrerpolicy="origin" rel="nofollow">Discord</a> world</p></div>'
        with mock.patch.object(site_watch, "http_get", return_value=body_a):
            fp_a, sum_a, _ = site_watch.snapshot(src)
        site_watch._FETCH_CACHE.clear()
        with mock.patch.object(site_watch, "http_get", return_value=body_b):
            fp_b, sum_b, _ = site_watch.snapshot(src)
        self.assertEqual(fp_a, fp_b)
        self.assertEqual(sum_a["chars"], sum_b["chars"])

    def test_hyrule_survivors_gamebanana_monotonic_and_empty_guard(self):
        cfg = json.loads((Path(__file__).resolve().parents[1] / "config" / "sentinel.json").read_text(encoding="utf-8"))
        src = next(s for s in cfg["sources"] if s["id"] == "hyrule-survivors-gamebanana")
        payload_new = json.dumps({
            "_aRecords": [{"_idRow": 491113, "_sVersion": "4.3.0", "_sName": "Your own Island"}]
        }).encode("utf-8")
        payload_old = json.dumps({
            "_aRecords": [{"_idRow": 490586, "_sVersion": "4.2.0", "_sName": "Sea & desert map updates"}]
        }).encode("utf-8")
        with mock.patch.object(site_watch, "http_get", return_value=payload_new):
            fp_new, sum_new, _ = site_watch.snapshot(src)
        with mock.patch.object(site_watch, "http_get", return_value=payload_old):
            _, sum_old, _ = site_watch.snapshot(src)
        self.assertIn("4.3.0", fp_new)
        reason = site_watch._is_monotonic_rollback(src, {"summary": sum_new}, sum_old)
        self.assertIsNotNone(reason)
        self.assertIn("regressed", reason)
        with mock.patch.object(site_watch, "http_get", return_value=b'{"_aRecords": []}'):
            with self.assertRaises((IndexError, site_watch.WatchError)):
                site_watch.snapshot(src)

    def test_dawnlight_github_releases_rss_and_empty_guard(self):
        cfg = json.loads((Path(__file__).resolve().parents[1] / "config" / "sentinel.json").read_text(encoding="utf-8"))
        src = next(s for s in cfg["sources"] if s["id"] == "dawnlight-github-releases")
        atom = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<feed xmlns="http://www.w3.org/2005/Atom">'
            b'<entry><id>tag:github.com,2008:Repository/1/v5.4.3</id>'
            b'<title>v5.4.3</title>'
            b'<link rel="alternate" href="https://github.com/BeZide93/dawnlight/releases/tag/v5.4.3"/></entry>'
            b'</feed>'
        )
        with mock.patch.object(site_watch, "http_get", return_value=atom):
            fp, summary, rows = site_watch.snapshot(src)
        self.assertEqual(fp, "tag:github.com,2008:Repository/1/v5.4.3")
        self.assertEqual(len(rows), 1)
        self.assertEqual(summary["ids"], ["tag:github.com,2008:Repository/1/v5.4.3"])
        empty_atom = b'<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'
        with mock.patch.object(site_watch, "http_get", return_value=empty_atom):
            with self.assertRaises(site_watch.WatchError):
                site_watch.snapshot(src)


if __name__ == "__main__":
    unittest.main()
