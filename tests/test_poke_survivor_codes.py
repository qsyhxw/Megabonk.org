"""PokéSurvivor dual-clock gift codes regression tests (SOP 00 §0.2.8)."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import poke_survivor_buquan as B  # noqa: E402


class TestPokeSurvivorCodesDualClock(unittest.TestCase):
    def test_utc_equivalent_instants_match_and_do_not_leak_future_codes(self):
        _, a1, o1, e1, d1 = B._load_codes('2026-12-24T00:30:00+01:00')
        _, a2, o2, e2, d2 = B._load_codes('2026-12-23T23:30:00Z')
        self.assertEqual(d1, d2)
        self.assertEqual([x['code'] for x in a1], [x['code'] for x in a2])
        self.assertEqual([x['code'] for x in o1], [x['code'] for x in o2])
        self.assertEqual([x['code'] for x in e1], [x['code'] for x in e2])
        self.assertNotIn('MERRY-CHRISTMAS', [x['code'] for x in a1])
        self.assertNotIn('ZHNRC-NMXTN', [x['code'] for x in a1])

    def test_same_day_timestamp_added_respects_utc_instant(self):
        raw = json.loads((ROOT / 'data/poke-survivor-codes.json').read_text(encoding='utf-8'))
        mut = dict(raw)
        mut['codes'] = [
            dict(raw['codes'][0], code='TIMED-T', added='2026-12-26T15:00:00+00:00'),
            dict(raw['codes'][0], code='TIMED-SPACE', added='2026-12-26 15:00:00+00:00'),
        ]
        with patch.object(Path, 'read_text', return_value=json.dumps(mut)):
            _, a_before, _, _, _ = B._load_codes('2026-12-26T14:59:59Z')
            _, a_after, _, _, _ = B._load_codes('2026-12-26T15:00:00Z')
        self.assertEqual([x['code'] for x in a_before], [])
        self.assertEqual([x['code'] for x in a_after], ['TIMED-T', 'TIMED-SPACE'])

    def test_historical_replay_respects_exact_expires_at(self):
        # UM826-GJVNL added 2026-12-10, expires_at 2026-12-12T01:09:00+01:00 (00:09:00Z)
        _, a_before, _, e_before, _ = B._load_codes('2026-12-12T00:08:59Z')
        _, a_at, _, e_at, _ = B._load_codes('2026-12-12T00:09:00Z')
        self.assertIn('UM826-GJVNL', [x['code'] for x in a_before])
        self.assertNotIn('UM826-GJVNL', [x['code'] for x in e_before])
        self.assertNotIn('UM826-GJVNL', [x['code'] for x in a_at])
        self.assertIn('UM826-GJVNL', [x['code'] for x in e_at])
        # Verify rendered status text in active table has no stale "Expired" wording during replay
        pages_before = {p['slug']: p for p in B.extra_pages(as_of='2026-12-12T00:08:59Z') if p['slug'] in ('codes/', 'zh/codes/', 'es/codes/')}
        self.assertIn('Time-limited code · expires 2026-12-12T01:09:00+01:00', pages_before['codes/']['lead'])
        self.assertNotIn('Expired 12 Dec 2026', pages_before['codes/']['lead'])
        self.assertIn('限时兑换码 · 截止 2026-12-12T01:09:00+01:00', pages_before['zh/codes/']['lead'])
        self.assertNotIn('已于 2026-12-12 过期', pages_before['zh/codes/']['lead'])
        self.assertIn('Código temporal · expira el 2026-12-12T01:09:00+01:00', pages_before['es/codes/']['lead'])
        self.assertNotIn('Expiró el 12 dic 2026', pages_before['es/codes/']['lead'])
        # At exact expiry, code moves to expired section with original expired note intact
        pages_at = {p['slug']: p for p in B.extra_pages(as_of='2026-12-12T00:09:00Z') if p['slug'] in ('codes/', 'zh/codes/', 'es/codes/')}
        self.assertNotIn('UM826-GJVNL', pages_at['codes/']['lead'])
        self.assertIn('Expired 12 Dec 2026 (01:09 CET)', dict((x[0], x[2]) for x in pages_at['codes/']['parts'])['expired'])

    def test_past_review_by_keeps_active_with_pending_notice_in_all_languages(self):
        pages = {p['slug']: p for p in B.extra_pages(as_of='2027-01-03') if p['slug'] in ('codes/', 'zh/codes/', 'es/codes/')}
        self.assertIn('MERRY-CHRISTMAS', pages['codes/']['lead'])
        self.assertIn('Pending re-verification (past review date 2027-01-02)', pages['codes/']['lead'])
        self.assertIn('待复核（已过复核日 2027-01-02）', pages['zh/codes/']['lead'])
        self.assertIn('Pendiente de verificación (fecha de revisión 2027-01-02)', pages['es/codes/']['lead'])

    def test_header_updated_and_counts_derive_from_single_source_on_mutation(self):
        d, a, o, e, rd = B._load_codes('__UPDATED__')
        mut_d = dict(d, updated='2026-12-27')
        with patch.object(B, '_load_codes', return_value=(mut_d, a[:-1], o, e, B.date(2026, 12, 27))):
            pages = {p['slug']: p for p in B.extra_pages(as_of='__UPDATED__') if p['slug'] in ('codes/', 'zh/codes/', 'es/codes/')}
        expected_n = len(a) - 1
        self.assertEqual(pages['codes/']['updated'], 'December 27, 2026')
        self.assertIn(f'({expected_n} listed, checked December 27, 2026)', pages['codes/']['lead'])
        self.assertEqual(pages['zh/codes/']['updated'], '2026年12月27日')
        self.assertIn(f'共 {expected_n} 个，2026-12-27 核对', pages['zh/codes/']['lead'])
        self.assertEqual(pages['es/codes/']['updated'], '27 de diciembre de 2026')
        self.assertIn(f'({expected_n} listados, 27 dic 2026)', pages['es/codes/']['lead'])

    def test_zero_active_codes_renders_cleanly(self):
        d, _, o, e, rd = B._load_codes('__UPDATED__')
        with patch.object(B, '_load_codes', return_value=(d, [], o, e, rd)):
            pages = {p['slug']: p for p in B.extra_pages(as_of='__UPDATED__') if p['slug'] in ('codes/', 'zh/codes/', 'es/codes/')}
        self.assertIn('0 listed', pages['codes/']['lead'])
        self.assertIn('共 0 个', pages['zh/codes/']['lead'])
        self.assertIn('0 listados', pages['es/codes/']['lead'])


if __name__ == '__main__':
    unittest.main()
