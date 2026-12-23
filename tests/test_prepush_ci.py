"""Pure-stdlib unit tests for scripts/prepush_ci.py pass-stamp cache and base resolution.

Run: python -m unittest tests.test_prepush_ci
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import prepush_ci as CI  # noqa: E402


COMMIT_A = 'a' * 40
COMMIT_B = 'b' * 40
BASE_1 = '1' * 40
BASE_2 = '2' * 40
WF_SHA_1 = 'f' * 64
WF_SHA_2 = 'e' * 64


class PassStampTests(unittest.TestCase):
    def test_valid_full_stamp_hits_for_both_scoped_and_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            gdir = Path(tmp)
            p = CI.write_pass_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, 'full', 57, now=1000.0)
            self.assertTrue(p.is_file())
            hit_scoped = CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, full=False, now=1300.0, ttl_sec=600)
            hit_full = CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, full=True, now=1599.0, ttl_sec=600)
            self.assertIsNotNone(hit_scoped)
            self.assertIsNotNone(hit_full)
            self.assertEqual(hit_full['step_count'], 57)

    def test_scoped_stamp_rejected_when_full_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            gdir = Path(tmp)
            CI.write_pass_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, 'scoped', 16, now=1000.0)
            self.assertIsNotNone(
                CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, full=False, now=1010.0, ttl_sec=600)
            )
            self.assertIsNone(
                CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, full=True, now=1010.0, ttl_sec=600)
            )

    def test_mismatch_base_commit_workflow_or_expiry_invalidates_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            gdir = Path(tmp)
            CI.write_pass_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, 'full', 57, now=1000.0)
            # Remote main advanced (base changed) -> must NOT reuse
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_2, WF_SHA_1, now=1010.0, ttl_sec=600))
            # Different commit -> must NOT reuse
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_B, BASE_1, WF_SHA_1, now=1010.0, ttl_sec=600))
            # Workflow changed -> must NOT reuse
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_2, now=1010.0, ttl_sec=600))
            # Expired past TTL -> must NOT reuse
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, now=1601.0, ttl_sec=600))
            # Future timestamp (clock skew) -> must NOT reuse
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, now=999.0, ttl_sec=600))
            # TTL disabled (0) -> must NOT reuse
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, now=1001.0, ttl_sec=0))

    def test_corrupt_or_tampered_stamp_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            gdir = Path(tmp)
            p = CI.stamp_path(gdir, COMMIT_A)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{bad json', encoding='utf-8')
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, now=1010.0, ttl_sec=600))
            p.write_text(
                json.dumps({'commit': COMMIT_A, 'base': BASE_1, 'workflow_sha256': WF_SHA_1, 'scope': 'bogus', 'passed_at': 1000.0}),
                encoding='utf-8',
            )
            self.assertIsNone(CI.read_valid_stamp(gdir, COMMIT_A, BASE_1, WF_SHA_1, now=1010.0, ttl_sec=600))


class ResolveManualBaseTests(unittest.TestCase):
    def test_prefers_origin_main_when_strict_ancestor(self):
        def fake_git(*args, check=True):
            if args == ('rev-parse', '--verify', 'origin/main'):
                return BASE_1
            if args == ('merge-base', BASE_1, COMMIT_A):
                return BASE_1
            if args == ('rev-parse', COMMIT_A + '^'):
                return BASE_2
            return ''

        self.assertEqual(CI.resolve_manual_base(COMMIT_A, git_fn=fake_git), BASE_1)

    def test_falls_back_to_parent_when_already_merged_or_diverged(self):
        def fake_git_same(*args, check=True):
            if args == ('rev-parse', '--verify', 'origin/main'):
                return COMMIT_A
            if args == ('rev-parse', COMMIT_A + '^'):
                return BASE_2
            return ''

        def fake_git_diverged(*args, check=True):
            if args == ('rev-parse', '--verify', 'origin/main'):
                return BASE_1
            if args == ('merge-base', BASE_1, COMMIT_A):
                return '3' * 40
            if args == ('rev-parse', COMMIT_A + '^'):
                return BASE_2
            return ''

        self.assertEqual(CI.resolve_manual_base(COMMIT_A, git_fn=fake_git_same), BASE_2)
        self.assertEqual(CI.resolve_manual_base(COMMIT_A, git_fn=fake_git_diverged), BASE_2)


class StdlibWorkflowParserTests(unittest.TestCase):
    def test_parses_real_validate_integrations_workflow(self):
        wf_text = (ROOT / '.github/workflows/validate-integrations.yml').read_text(encoding='utf-8')
        paths, steps = CI.parse_workflow_yaml_stdlib(wf_text)
        self.assertIn('**.html', paths)
        self.assertIn('scripts/**', paths)
        self.assertGreaterEqual(len(steps), 50)
        self.assertFalse(any('ci_summary.py' in s['run'] for s in steps))
        s39 = [s for s in steps if 'Compare integration expectations' in s['name']]
        self.assertEqual(len(s39), 1)
        self.assertIn('BASE_SHA', s39[0].get('env', {}))


if __name__ == '__main__':
    unittest.main()
