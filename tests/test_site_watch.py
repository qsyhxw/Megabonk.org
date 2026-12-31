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
        self.created_bodies = getattr(self, "created_bodies", []) + [body]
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

    def test_is_excluded_url_respects_directory_boundary_and_regex(self):
        prefixes = ["/games/", "/category/", "/zh/privacy/"]
        ex_re = site_watch.re.compile(r"/(?:[a-z]{2}(?:-[a-z]{2})?/)?(?:games|category)(?:/|$)|/terms-of-use/?$", site_watch.re.I)
        self.assertTrue(site_watch.is_excluded_url("https://azerothsurvivors.org/games/backpack-battles/", prefixes, ex_re))
        self.assertTrue(site_watch.is_excluded_url("https://d2survivors.org/games", prefixes, ex_re))
        self.assertTrue(site_watch.is_excluded_url("https://d2survivors.org/es/category/hot-games", prefixes, ex_re))
        self.assertTrue(site_watch.is_excluded_url("https://d2survivors.org/zh-TW/terms-of-use", prefixes, ex_re))
        self.assertTrue(site_watch.is_excluded_url("https://azerothsurvivors.org/zh/privacy/", prefixes, ex_re))
        # Must NOT match sibling paths that merely share the prefix characters
        self.assertFalse(site_watch.is_excluded_url("https://example.test/games-like-vampire-survivors/", prefixes, ex_re))
        self.assertFalse(site_watch.is_excluded_url("https://azerothsurvivors.org/oblivion/", prefixes, ex_re))
        self.assertFalse(site_watch.is_excluded_url("https://d2survivors.org/builds/warlock", prefixes, ex_re))

    def test_competitor_exclude_filters_noise_and_surfaces_note_without_drop_false_alarm(self):
        # Previous baseline had 100 URLs (80 /games/* noise + 20 real guides) without raw_n
        old_urls = {f"https://d2survivors.org/games/g-{i}": "2026-12-20" for i in range(80)}
        old_urls.update({f"https://d2survivors.org/guides/k-{i}": "2026-12-20" for i in range(20)})
        prev_state = {"n": len(old_urls), "packed": site_watch.pack(old_urls), "at": "2026-12-20T00:00Z"}

        # Current sitemap adds 5 noise /games/* + 1 real guide; filtered count drops 100 -> 21 (<50%) but raw_total is 106
        new_urls = dict(old_urls)
        for i in range(5):
            new_urls[f"https://d2survivors.org/games/new-{i}"] = "2026-12-25"
        new_urls["https://d2survivors.org/es/category/hot-games"] = "2026-12-25"
        new_urls["https://d2survivors.org/builds/warlock"] = "2026-12-25"

        cfg = {
            "site": "megabonk.org",
            "label": "competitor-watch",
            "competitors": [
                {
                    "name": "d2survivors.org",
                    "sitemap": "https://d2survivors.org/sitemap.xml",
                    "exclude_prefixes": ["/games/", "/es/category/"],
                    "note": "非官方版本源提示：须以官方 d2survivors.lol 为准。",
                }
            ],
        }
        issues = DummyIssues({"competitor:d2survivors.org": (prev_state, "https://example.test/issues/255")})
        with mock.patch.object(site_watch, "allowed", return_value=True), \
             mock.patch.object(site_watch, "sitemap_urls", return_value=new_urls):
            failures, warnings = site_watch.run_competitors(cfg, issues)

        self.assertEqual(failures, [])
        self.assertEqual(warnings, [])
        self.assertEqual(len(issues.created), 1)
        title, key, state, closed = issues.created[0]
        body = issues.created_bodies[0]
        self.assertFalse(closed)
        self.assertIn("新增 1 / 更新 0", title)
        self.assertEqual(state["n"], 21)
        self.assertEqual(state["raw_n"], 107)
        self.assertIn("https://d2survivors.org/builds/warlock", body)
        self.assertNotIn("/games/new-0", body)
        self.assertNotIn("/es/category/hot-games", body)
        self.assertIn("非官方版本源提示", body)
        self.assertEqual(len(site_watch.NOTICES), 1)
        self.assertIn("非官方版本源提示", site_watch.NOTICES[0][2])

        # Quiet baseline refresh when filter newly activates with 0 added / 0 updated
        site_watch.NOTICES.clear()
        issues_quiet = DummyIssues({"competitor:d2survivors.org": (prev_state, "https://example.test/issues/255")})
        with mock.patch.object(site_watch, "allowed", return_value=True), \
             mock.patch.object(site_watch, "sitemap_urls", return_value=old_urls):
            failures_q, _ = site_watch.run_competitors(cfg, issues_quiet)
        self.assertEqual(failures_q, [])
        self.assertEqual(len(issues_quiet.created), 1)
        self.assertTrue(issues_quiet.created[0][3])
        self.assertIn("[同行基线刷新]", issues_quiet.created[0][0])
        self.assertEqual(site_watch.NOTICES, [])

        # Real fetch drop (<50% of raw_n) must still raise failure
        shrunk = {f"https://d2survivors.org/guides/k-{i}": "2026-12-20" for i in range(10)}
        issues_drop = DummyIssues({"competitor:d2survivors.org": (state, "https://example.test/issues/256")})
        with mock.patch.object(site_watch, "allowed", return_value=True), \
             mock.patch.object(site_watch, "sitemap_urls", return_value=shrunk):
            failures_d, _ = site_watch.run_competitors(cfg, issues_drop)
        self.assertEqual(len(failures_d), 1)
        self.assertIn("URL count dropped", failures_d[0])

    def test_competitor_watch_config_filters_real_noise_paths(self):
        cfg = json.loads((Path(__file__).resolve().parents[1] / "config" / "competitor-watch.json").read_text(encoding="utf-8"))
        by_name = {c["name"]: c for c in cfg["competitors"]}
        az = by_name["azerothsurvivors.org"]
        d2 = by_name["d2survivors.org"]
        az_pref = site_watch._normalize_exclude_prefixes(cfg, az)
        az_re = site_watch.re.compile(az["exclude"], site_watch.re.I)
        self.assertTrue(site_watch.is_excluded_url("https://azerothsurvivors.org/games/backpack-battles/", az_pref, az_re))
        self.assertTrue(site_watch.is_excluded_url("https://azerothsurvivors.org/zh/privacy/", az_pref, az_re))
        self.assertFalse(site_watch.is_excluded_url("https://azerothsurvivors.org/oblivion/", az_pref, az_re))
        self.assertFalse(site_watch.is_excluded_url("https://azerothsurvivors.org/wiki/bosses/onyxia/", az_pref, az_re))
        d2_pref = site_watch._normalize_exclude_prefixes(cfg, d2)
        d2_re = site_watch.re.compile(d2["exclude"], site_watch.re.I)
        self.assertTrue(site_watch.is_excluded_url("https://d2survivors.org/games/10-minutes-till-dawn", d2_pref, d2_re))
        self.assertTrue(site_watch.is_excluded_url("https://d2survivors.org/pt/category/hot-games", d2_pref, d2_re))
        self.assertFalse(site_watch.is_excluded_url("https://d2survivors.org/wiki/quivers", d2_pref, d2_re))
        self.assertIn("d2survivors.lol", d2.get("note", ""))

    def test_steam_achievements_ignores_percent_drift_and_reports_added_removed(self):
        src = {"id": "rs-ach", "name": "RS Achievements", "type": "steam_achievements", "appid": 4617500, "min_count": 2}
        payload_a = json.dumps({
            "achievementpercentages": {
                "achievements": [
                    {"name": "ACH_B", "percent": 12.3},
                    {"name": "ACH_A", "percent": 80.1},
                ]
            }
        }).encode("utf-8")
        # Reordered and percent values drifted — fingerprint must remain identical
        payload_b = json.dumps({
            "achievementpercentages": {
                "achievements": [
                    {"name": "ACH_A", "percent": 81.9},
                    {"name": "ACH_B", "percent": 11.4},
                ]
            }
        }).encode("utf-8")
        with mock.patch.object(site_watch, "http_get", return_value=payload_a):
            fp1, sum1, rows1 = site_watch.snapshot(src)
        with mock.patch.object(site_watch, "http_get", return_value=payload_b):
            fp2, sum2, rows2 = site_watch.snapshot(src)
        self.assertEqual(fp1, fp2)
        self.assertEqual(sum1, {"count": 2, "names": ["ACH_A", "ACH_B"]})
        self.assertEqual(rows1, [])
        self.assertEqual(rows2, [])

        # Adding ACH_C and removing ACH_B must open an issue listing exact API names
        payload_c = json.dumps({
            "achievementpercentages": {
                "achievements": [
                    {"name": "ACH_A", "percent": 82.0},
                    {"name": "ACH_C", "percent": 0.5},
                ]
            }
        }).encode("utf-8")
        cfg = {"site": "megabonk.org", "sources": [dict(src, affected=["/revenant-survivors/achievements/"])]}
        issues = DummyIssues({
            "sentinel:rs-ach": ({"fp": fp1, "summary": sum1, "at": "2026-12-25T00:00Z"}, "https://example.test/issues/1")
        })
        out = io.StringIO()
        with mock.patch.object(site_watch, "http_get", return_value=payload_c), redirect_stdout(out):
            failures, warnings = site_watch.run_sentinel(cfg, issues)
        self.assertEqual(failures, [])
        self.assertEqual(warnings, [])
        self.assertEqual(len(issues.created), 1)
        body = issues.created_bodies[0]
        self.assertIn("`ACH_C`", body)
        self.assertIn("`ACH_B`", body)
        self.assertIn("成就数量：`2` → `2`", body)

    def test_steam_achievements_rejects_invalid_or_shrunk_payloads(self):
        src = {"id": "rs-ach", "type": "steam_achievements", "appid": 4617500, "min_count": 50}
        for bad in (
            b"{}",
            b'{"achievementpercentages": {"achievements": "not-a-list"}}',
            b'{"achievementpercentages": {"achievements": [{"name": "ACH_ONLY_ONE", "percent": 50.0}]}}',
        ):
            with mock.patch.object(site_watch, "http_get", return_value=bad):
                with self.assertRaises(site_watch.WatchError):
                    site_watch.snapshot(src)

    def test_sentinel_config_covers_revenant_survivors_expansion(self):
        cfg = json.loads((Path(__file__).resolve().parents[1] / "config" / "sentinel.json").read_text(encoding="utf-8"))
        by_id = {s["id"]: s for s in cfg["sources"]}
        self.assertIn("revenant-survivors-steam", by_id)
        self.assertIn("revenant-survivors-achievements", by_id)
        steam_aff = by_id["revenant-survivors-steam"]["affected"]
        for expected in (
            "/revenant-survivors/beginners-guide/",
            "/revenant-survivors/platforms-steam-deck/",
            "/revenant-survivors/characters/",
            "/revenant-survivors/worlds-bosses/",
            "/revenant-survivors/achievements/",
            "data/revenant-achievements.json",
        ):
            self.assertIn(expected, steam_aff)
        ach_src = by_id["revenant-survivors-achievements"]
        self.assertEqual(ach_src["type"], "steam_achievements")
        self.assertEqual(ach_src["appid"], 4617500)
        self.assertGreaterEqual(ach_src["min_count"], 50)

    def test_long_json_fingerprint_bounds_issue_title_and_summarizes_changed_fields(self):
        long_desc = ("MECHA survival horror description line.\n" * 35).strip()
        src = {
            "id": "mecha-roblox",
            "name": "MECHA official Roblox title & description",
            "type": "json",
            "url": "https://games.roblox.com/v1/games?universeIds=10782204119",
            "fields": ["data.0.name", "data.0.description"],
            "affected": ["/mecha/"],
        }
        old_vals = {"data.0.name": "MECHA [REBALANCED]", "data.0.description": long_desc}
        new_payload = json.dumps({
            "data": [{"name": "MECHA", "description": long_desc}]
        }).encode("utf-8")
        prev_state = {
            "fp": json.dumps(old_vals, sort_keys=True),
            "summary": {"values": old_vals},
            "at": "2026-12-29T13:56Z",
        }
        issues = DummyIssues({"sentinel:mecha-roblox": (prev_state, "https://example.test/issues/291")})
        cfg = {"site": "megabonk.org", "sources": [src]}
        out = io.StringIO()
        with mock.patch.object(site_watch, "http_get", return_value=new_payload), redirect_stdout(out):
            failures, warnings = site_watch.run_sentinel(cfg, issues)

        self.assertEqual(failures, [])
        self.assertEqual(warnings, [])
        self.assertEqual(len(issues.created), 1)
        title, key, state, closed = issues.created[0]
        self.assertFalse(closed)
        self.assertEqual(key, "sentinel:mecha-roblox")
        self.assertLessEqual(len(title), 256)
        self.assertNotIn("\n", title)
        self.assertIn("data.0.name=MECHA", title)
        # Full fingerprint remains intact in persisted state for backward-compatible comparisons
        self.assertGreater(len(state["fp"]), 1000)

    def test_issues_create_truncates_oversized_multiline_title(self):
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "qsyhxw/Megabonk.org", "GITHUB_TOKEN": "tok"}, clear=False):
            issues = site_watch.Issues(dry_run=False)
        captured = {}

        def fake_call(method, path, payload=None):
            captured["payload"] = payload
            return {"number": 999, "html_url": "https://github.com/qsyhxw/Megabonk.org/issues/999"}

        with mock.patch.object(issues, "_call", side_effect=fake_call):
            url = issues.create("Title\nwith\n" + "x" * 500, "body", "auto-sentinel", "sentinel:demo", {"fp": "1"})

        self.assertEqual(url, "https://github.com/qsyhxw/Megabonk.org/issues/999")
        sent_title = captured["payload"]["title"]
        self.assertLessEqual(len(sent_title), site_watch.TITLE_LIMIT)
        self.assertLessEqual(len(sent_title), 256)
        self.assertNotIn("\n", sent_title)
        self.assertTrue(sent_title.endswith("…"))


if __name__ == "__main__":
    unittest.main()
