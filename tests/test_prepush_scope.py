"""按改动范围选择重建步骤的自测（scripts/prepush_scope.py）。

运行：python -m unittest tests.test_prepush_scope
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import prepush_scope as S  # noqa: E402


def step(name, run=''):
    return {'name': name, 'run': run or f'echo {name}'}


def fake_steps():
    return [
        step('Verify guard rejects integration defects', 'python scripts/test_integration_guard.py'),
        step('Rebuild PokeBonk from versioned source',
             'python scripts/derive_pokebonk_evolution.py\npython scripts/build_pokebonk.py'),
        step('Rebuild PokeRogue decision guides', 'python scripts/build_pokerogue.py'),
        step('Rebuild Risk of Rain 2 lightweight tasks',
             'python scripts/build_risk_of_rain_2.py\nnode scripts/test_ror2_compatibility.cjs'),
        step('Rebuild main-site longtail guides', 'python scripts/build_longtail_main.py'),
        step('Rebuild PokeDive lightweight tasks', 'python scripts/build_pokedive.py'),
        step('Build and verify game-scoped discovery', 'python scripts/build_game_discovery.py'),
        step('Verify page-specific game images', 'python scripts/check_guide_images.py'),
        step('Verify clean URLs and matching sitemap and page inventories',
             'python -m unittest tests.test_url_suffix_policy'),
    ]


def names(steps):
    return [s['name'] for s in steps]


class SelectTests(unittest.TestCase):
    def test_empty_or_unknown_runs_full(self):
        kept, _ = S.select_steps([], fake_steps())
        self.assertEqual(len(kept), len(fake_steps()))
        kept, _ = S.select_steps(['*'], fake_steps())
        self.assertEqual(len(kept), len(fake_steps()))

    def test_single_game_keeps_only_that_rebuild(self):
        kept, note = S.select_steps(['risk-of-rain-2/index.html', 'assets/risk-of-rain-2/hub.css'], fake_steps())
        n = names(kept)
        self.assertIn('Rebuild Risk of Rain 2 lightweight tasks', n)
        self.assertNotIn('Rebuild PokeRogue decision guides', n)
        self.assertNotIn('Rebuild PokeBonk from versioned source', n)
        # 校验步骤、主站长尾（写共享目录）、发现页始终保留
        self.assertIn('Verify page-specific game images', n)
        self.assertIn('Rebuild main-site longtail guides', n)
        self.assertIn('Rebuild PokeDive lightweight tasks', n)
        self.assertIn('Build and verify game-scoped discovery', n)
        self.assertIn('跳过 2 个', note)

    def test_data_file_owned_by_game(self):
        kept, _ = S.select_steps(['data/pokebonk-evolution.json'], fake_steps())
        n = names(kept)
        self.assertIn('Rebuild PokeBonk from versioned source', n)
        self.assertNotIn('Rebuild PokeRogue decision guides', n)

    def test_two_games_keep_both(self):
        kept, _ = S.select_steps(['pokerogue/index.html', 'risk-of-rain-2/index.html'], fake_steps())
        n = names(kept)
        self.assertIn('Rebuild PokeRogue decision guides', n)
        self.assertIn('Rebuild Risk of Rain 2 lightweight tasks', n)
        self.assertNotIn('Rebuild PokeBonk from versioned source', n)

    def test_shared_paths_force_full(self):
        for path in ['scripts/prepush_scope.py', 'scripts/register_page.py', 'index.html', 'sitemap.xml',
                     'pages_list.txt', 'guides/builds/x.html', 'config/integrations.json',
                     'data/game-seo.json', 'tests/test_x.py', '.githooks/pre-push']:
            kept, note = S.select_steps(['risk-of-rain-2/index.html', path], fake_steps())
            self.assertEqual(len(kept), len(fake_steps()), path)
            self.assertIn('全量', note, path)

    def test_unknown_new_directory_forces_full(self):
        kept, _ = S.select_steps(['newgame/index.html'], fake_steps())
        self.assertEqual(len(kept), len(fake_steps()))

    def test_unknown_rebuild_step_is_always_kept(self):
        steps = fake_steps() + [step('Rebuild Future Game', 'python scripts/build_future_game.py')]
        kept, _ = S.select_steps(['pokerogue/index.html'], steps)
        self.assertIn('Rebuild Future Game', names(kept))

    def test_check_steps_are_never_dropped(self):
        steps = fake_steps()
        checks = [s['name'] for s in steps if not S.is_rebuild(s)]
        kept, _ = S.select_steps(['risk-of-rain-2/index.html'], steps)
        for c in checks:
            self.assertIn(c, names(kept))


class RealWorkflowTests(unittest.TestCase):
    @staticmethod
    def _parse_workflow_steps(text):
        """Zero-dependency stdlib parser for GitHub Actions workflow steps (name + run)."""
        steps = []
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            m = __import__('re').match(r'^(\s*)-\s+name:\s*(.+?)\s*$', line)
            if not m:
                i += 1
                continue
            indent = len(m.group(1))
            name = m.group(2).strip().strip('"\'')
            run_chunks = []
            i += 1
            while i < len(lines):
                cur = lines[i]
                if cur.strip() and not cur.lstrip().startswith('#'):
                    cur_indent = len(cur) - len(cur.lstrip(' '))
                    if cur_indent <= indent and cur.lstrip().startswith('- '):
                        break
                    if cur_indent < indent:
                        break
                rm = __import__('re').match(r'^\s+run:\s*(.*)$', cur)
                if rm:
                    val = rm.group(1).strip()
                    if val in ('|', '|-', '>', '>-'):
                        run_indent = len(cur) - len(cur.lstrip(' '))
                        i += 1
                        while i < len(lines):
                            bl = lines[i]
                            if bl.strip() and (len(bl) - len(bl.lstrip(' '))) <= run_indent:
                                break
                            run_chunks.append(bl.strip())
                            i += 1
                        continue
                    else:
                        run_chunks.append(val)
                i += 1
            run_text = '\n'.join(run_chunks).strip()
            if run_text and 'ci_summary.py' not in run_text:
                steps.append({'name': name, 'run': run_text})
        return steps

    def test_real_workflow_single_game_keeps_all_checks(self):
        steps = self._parse_workflow_steps(
            (ROOT / '.github/workflows/validate-integrations.yml').read_text(encoding='utf-8')
        )
        self.assertGreater(len(steps), 20)
        kept, note = S.select_steps(['risk-of-rain-2/crossplay/index.html'], steps)
        self.assertLess(len(kept), len(steps))
        checks_all = [s for s in steps if not S.is_rebuild(s)
                      and not any(k in s['name'] for k in S.SYNC_STEPS)]  # 同步测试按专区跳过
        checks_kept = [s for s in kept if not S.is_rebuild(s)]
        self.assertEqual(len(checks_all), len(checks_kept))
        self.assertIn('Rebuild Risk of Rain 2 lightweight tasks', names(kept))

    def test_registered_scripts_exist(self):
        for game, spec in S.GAMES.items():
            for sc in spec['scripts']:
                self.assertTrue((ROOT / 'scripts' / sc).exists(), f'{game}: {sc}')


class RegistryTests(unittest.TestCase):
    """登记文件（pages_list/sitemap/content-dates/game-seo）按条目归属。"""

    def expand(self, path, old, new):
        return S.expand_registry([path], lambda p: old, lambda p: new)

    def test_pages_list_new_game_line_is_scoped(self):
        out = self.expand('pages_list.txt', 'https://megabonk.org/a/\n',
                          'https://megabonk.org/a/\nhttps://megabonk.org/risk-of-rain-2/x/\n')
        self.assertEqual(out, ['risk-of-rain-2/x/'])
        self.assertEqual(S.owner_of(out[0]), 'risk-of-rain-2')

    def test_pages_list_other_area_stays_shared(self):
        out = self.expand('pages_list.txt', 'https://megabonk.org/a/\n',
                          'https://megabonk.org/a/\nhttps://megabonk.org/guides/new/\n')
        self.assertIsNone(S.owner_of(out[0]))

    def test_content_dates_changed_keys_only(self):
        old = '{"https://megabonk.org/pokepath/": "1", "https://megabonk.org/risk-of-rain-2/": "1"}'
        new = '{"https://megabonk.org/pokepath/": "1", "https://megabonk.org/risk-of-rain-2/": "2"}'
        self.assertEqual(self.expand('data/content-dates.json', old, new), ['risk-of-rain-2/'])

    def test_game_seo_pages_only(self):
        old = '{"pages": {"risk-of-rain-2/index.html": {"q": 1}, "brotato/index.html": {"q": 1}}}'
        new = '{"pages": {"risk-of-rain-2/index.html": {"q": 2}, "brotato/index.html": {"q": 1}}}'
        self.assertEqual(self.expand('data/game-seo.json', old, new), ['risk-of-rain-2/index.html'])
        self.assertEqual(self.expand('data/game-seo.json', '{"pages": {}, "x": 0}', '{"pages": {}, "x": 1}'),
                         ['data/game-seo.json'])

    def test_sitemap_added_url_block(self):
        base = '<urlset>\n<url><loc>https://megabonk.org/a/</loc></url>\n'
        new = base + '<url><loc>https://megabonk.org/brotato/z/</loc><lastmod>d</lastmod></url>\n'
        self.assertEqual(self.expand('sitemap.xml', base + '</urlset>', new + '</urlset>'), ['brotato/z/'])
        self.assertEqual(self.expand('sitemap.xml', base + '</urlset>',
                                     new.replace('<urlset>', '<urlset x="1">') + '</urlset>'), ['sitemap.xml'])

    def test_unparseable_or_missing_stays_shared(self):
        self.assertEqual(self.expand('data/content-dates.json', '{', '{}'), ['data/content-dates.json'])
        self.assertEqual(self.expand('pages_list.txt', None, 'x'), ['pages_list.txt'])

    def test_end_to_end_single_game_with_registry(self):
        changed = ['risk-of-rain-2/index.html', 'assets/risk-of-rain-2/hub.css', 'pages_list.txt']
        scoped = S.expand_registry(changed, lambda p: 'https://megabonk.org/a/\n',
                                   lambda p: 'https://megabonk.org/a/\nhttps://megabonk.org/risk-of-rain-2/n/\n')
        kept, note = S.select_steps(scoped, fake_steps())
        self.assertIn('Rebuild Risk of Rain 2 lightweight tasks', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))


class CheckScopeTests(unittest.TestCase):
    def test_touched_games(self):
        self.assertEqual(S.touched_games(['risk-of-rain-2/a/index.html', 'assets/risk-of-rain-2/x.css']), {'risk-of-rain-2'})
        self.assertIsNone(S.touched_games(['risk-of-rain-2/a.html', 'scripts/x.py']))
        self.assertIsNone(S.touched_games([]))
        self.assertIsNone(S.touched_games(['*']))

    def test_env_and_route_filter(self):
        import os
        import check_scope as C
        old = os.environ.pop('PREPUSH_GAMES', None)
        try:
            self.assertIsNone(C.scoped_games())
            self.assertTrue(C.route_in_scope('/anything/x/', None))
            os.environ['PREPUSH_GAMES'] = 'pokepath, brotato'
            g = C.scoped_games()
            self.assertEqual(g, {'pokepath', 'brotato'})
            self.assertTrue(C.route_in_scope('/pokepath/x/', g))
            self.assertTrue(C.route_in_scope('brotato/index.html', g))
            self.assertFalse(C.route_in_scope('/pokerogue/x/', g))
        finally:
            os.environ.pop('PREPUSH_GAMES', None)
            if old is not None:
                os.environ['PREPUSH_GAMES'] = old


class GeneratorOwnershipTests(unittest.TestCase):
    def test_game_generator_scripts_belong_to_game(self):
        self.assertEqual(S.owner_of('scripts/build_risk_of_rain_2.py'), 'risk-of-rain-2')
        self.assertEqual(S.owner_of('scripts/ror2_bulwark.py'), 'risk-of-rain-2')
        self.assertEqual(S.owner_of('scripts/build_pokepath.py'), 'pokepath')

    def test_shared_scripts_stay_shared(self):
        for p in ('scripts/register_page.py', 'scripts/prepush_ci.py', 'scripts/site_analytics.py'):
            self.assertIsNone(S.owner_of(p))


class IntegrationsRegistryTests(unittest.TestCase):
    @staticmethod
    def cfg(include, sha='a', ref='r'):
        import json
        return json.dumps({'version': 1, 'change_reference': ref, 'integrations': [
            {'id': 'adsense-1', 'enabled': True, 'include': include, 'exclude': [],
             'checks': [{'tag': 'script', 'text_sha256': sha, 'count': 1}]}]})

    def expand(self, old, new):
        return S.expand_registry(['config/integrations.json'], lambda p: old, lambda p: new)

    def test_new_page_in_include_list_is_scoped(self):
        out = self.expand(self.cfg(['a/index.html']), self.cfg(['a/index.html', 'risk-of-rain-2/x/index.html']))
        self.assertEqual(out, ['risk-of-rain-2/x/index.html'])
        self.assertEqual(S.owner_of(out[0]), 'risk-of-rain-2')

    def test_other_area_page_stays_full(self):
        out = self.expand(self.cfg(['a/index.html']), self.cfg(['a/index.html', 'guides/new/index.html']))
        self.assertIsNone(S.owner_of(out[0]))

    def test_non_list_changes_stay_shared(self):
        base = self.cfg(['a/index.html'])
        self.assertEqual(self.expand(base, self.cfg(['a/index.html'], sha='b')), ['config/integrations.json'])
        self.assertEqual(self.expand(base, self.cfg(['a/index.html'], ref='other')), ['config/integrations.json'])

    def test_unchanged_lists_give_no_entries(self):
        base = self.cfg(['a/index.html'])
        self.assertEqual(self.expand(base, base), [])

    def test_review_date_and_new_local_functional_rule_stay_scoped(self):
        import json
        old = json.dumps({
            'version': 1, 'review_date': '2026-12-21',
            'integrations': [
                {'id': 'adsense-1', 'kind': 'adsense', 'enabled': True, 'include': ['poke-survivor/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://example.com/ads.js'}, 'count': 1}]},
            ],
        })
        new = json.dumps({
            'version': 1, 'review_date': '2026-12-23',
            'integrations': [
                {'id': 'adsense-1', 'kind': 'adsense', 'enabled': True,
                 'include': ['poke-survivor/index.html', 'poke-survivor/abilities/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://example.com/ads.js'}, 'count': 1}]},
                {'id': 'poke-survivor-abilities-filter', 'kind': 'functional', 'enabled': True,
                 'include': ['poke-survivor/abilities/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': '/assets/poke-survivor/abilities.js'}, 'count': 1}]},
            ],
        })
        out = self.expand(old, new)
        self.assertEqual(S.touched_games(out), {'poke-survivor'})

    def test_new_non_functional_or_external_script_rule_forces_full(self):
        import json
        old = json.dumps({'version': 1, 'review_date': '2026-12-21', 'integrations': []})
        # 非 functional 新规则必须全量
        new_ads = json.dumps({'version': 1, 'review_date': '2026-12-23', 'integrations': [
            {'id': 'adsense-2', 'kind': 'adsense', 'enabled': True, 'include': ['poke-survivor/abilities/index.html'], 'exclude': [],
             'checks': [{'tag': 'script', 'attrs': {'src': '/assets/poke-survivor/abilities.js'}, 'count': 1}]},
        ]})
        self.assertEqual(self.expand(old, new_ads), ['config/integrations.json'])
        # 外域脚本必须全量
        new_ext = json.dumps({'version': 1, 'review_date': '2026-12-23', 'integrations': [
            {'id': 'ps-ext', 'kind': 'functional', 'enabled': True, 'include': ['poke-survivor/abilities/index.html'], 'exclude': [],
             'checks': [{'tag': 'script', 'attrs': {'src': 'https://cdn.example.com/x.js'}, 'count': 1}]},
        ]})
        self.assertEqual(self.expand(old, new_ext), ['config/integrations.json'])
        # 仅改 review_date 无任何条目变动必须全量
        only_date = json.dumps({'version': 1, 'review_date': '2026-12-23', 'integrations': []})
        self.assertEqual(self.expand(old, only_date), ['config/integrations.json'])

    def test_game_seo_single_game_hreflang_group_stays_scoped(self):
        import json
        old = json.dumps({'pages': {'poke-survivor/codes/index.html': {'q': 1}}, 'groups': []})
        new = json.dumps({
            'pages': {'poke-survivor/codes/index.html': {'q': 1}, 'poke-survivor/zh/codes/index.html': {'q': 1}},
            'groups': [{'reason': 'codes', 'pages': {'en': 'poke-survivor/codes/index.html', 'zh-Hans': 'poke-survivor/zh/codes/index.html'}}],
        })
        out = S.expand_registry(['data/game-seo.json'], lambda p: old, lambda p: new)
        self.assertEqual(S.touched_games(out), {'poke-survivor'})
        # 含主站页面的 group 仍判共享
        bad = json.dumps({
            'pages': {}, 'groups': [{'reason': 'x', 'pages': {'en': 'guides/x/index.html'}}],
        })
        out_bad = S.expand_registry(['data/game-seo.json'], lambda p: old, lambda p: bad)
        self.assertIsNone(S.touched_games(out_bad))


class SyncStepAndFileScopeTests(unittest.TestCase):
    SYNC = {'name': 'Verify public-source sync rejects unsafe updates', 'run': 'python scripts/test_pokebonk_sync.py'}

    def test_sync_step_skipped_for_unrelated_game(self):
        kept, _ = S.select_steps(['risk-of-rain-2/a/index.html'], [self.SYNC])
        self.assertEqual(kept, [])

    def test_sync_step_kept_for_pokebonk_and_full(self):
        kept, _ = S.select_steps(['pokebonk/index.html'], [self.SYNC])
        self.assertEqual(kept, [self.SYNC])
        kept, _ = S.select_steps(['scripts/x.py'], [self.SYNC])
        self.assertEqual(kept, [self.SYNC])

    def test_file_in_scope(self):
        import check_scope as C
        g = {'risk-of-rain-2'}
        self.assertTrue(C.file_in_scope('index.html', g))
        self.assertTrue(C.file_in_scope('risk-of-rain-2/a/index.html', g))
        self.assertFalse(C.file_in_scope('pokepath/index.html', g))
        self.assertTrue(C.file_in_scope('pokepath/index.html', None))



class BrotatoHelperOwnershipTest(unittest.TestCase):
    """brotato 的生成辅助模块与数据文件必须归属 brotato，否则单专区推送会回退全量（2026-11-26 修复）。"""

    def test_helper_modules_and_data_belong_to_brotato(self):
        self.assertEqual(S.touched_games(['scripts/brotato_content.py', 'brotato/co-op/index.html']), {'brotato'})
        self.assertEqual(S.touched_games(['data/brotato-pages.json', 'data/brotato-media.json']), {'brotato'})
        self.assertIsNone(S.touched_games(['scripts/brotato_content.py', 'scripts/unknown_shared.py']))


class AllGamesManifestAndHelperOwnershipTests(unittest.TestCase):
    """全部已登记专区的 pages.json 清单、专属数据文件与辅助生成模块必须归属对应专区，且无歧义冲突（2026-12-20 补齐）。"""

    def test_manifest_and_helper_ownership_examples(self):
        self.assertEqual(
            S.touched_games([
                'data/d2-survivors-pages.json', 'data/d2-media.json',
                'scripts/d2_hub_home.py', 'scripts/d2_buquan_pages.py', 'd2-survivors/index.html',
            ]),
            {'d2-survivors'},
        )
        self.assertEqual(
            S.touched_games([
                'data/poke-survivor-pages.json', 'data/poke-survivor-rules.json',
                'scripts/poke_survivor_v320.py', 'scripts/poke_survivor_buquan.py', 'poke-survivor/events/index.html',
            ]),
            {'poke-survivor'},
        )
        self.assertEqual(
            S.touched_games([
                'data/d2-survivors-pages.json', 'scripts/d2_hub_content.py',
                'data/poke-survivor-pages.json', 'scripts/poke_survivor_v320.py',
            ]),
            {'d2-survivors', 'poke-survivor'},
        )
        self.assertEqual(S.touched_games(['data/pokemon-battlegrounds-pages.json', 'scripts/pbg_trust.py']),
                         {'pokemon-battlegrounds'})
        self.assertEqual(S.touched_games(['data/azeroth-survivors-pages.json', 'scripts/azeroth_theme.py']),
                         {'azeroth-survivors'})
        self.assertEqual(S.touched_games(['data/warhammer-survivors-pages.json', 'scripts/warhammer_home.py']),
                         {'warhammer-survivors'})
        self.assertEqual(S.touched_games(['data/soulstone-survivors-pages.json', 'scripts/soulstone_pages_data.py']),
                         {'soulstone-survivors'})

    def test_every_registered_game_manifest_is_owned(self):
        for game in S.GAMES:
            manifest = ROOT / 'data' / f'{game}-pages.json'
            if manifest.exists():
                self.assertEqual(S.owner_of(f'data/{game}-pages.json'), game)

    def test_no_ambiguous_ownership_and_shared_files_stay_unowned(self):
        for rel in [
            'data/content-dates.json', 'data/game-seo.json', 'data/guide-images.json',
            'data/game-sections.json', 'data/play-games.json', 'data/live-versions.json',
            'scripts/register_page.py', 'scripts/build_game_discovery.py', 'scripts/verify_integrations.py',
            'scripts/check_guide_layout.py', 'scripts/check_guide_images.py',
        ]:
            self.assertIsNone(S.owner_of(rel), rel)
        for p in sorted((ROOT / 'data').glob('*.json')) + sorted((ROOT / 'scripts').glob('*.py')):
            rel = p.relative_to(ROOT).as_posix()
            matches = [
                g for g, spec in S.GAMES.items()
                if any(rel.startswith(d) for d in spec['dirs'])
                or any(rel.startswith(f) for f in spec['files'])
                or (rel.startswith('scripts/') and rel[len('scripts/'):] in spec['scripts'])
            ]
            self.assertLessEqual(len(matches), 1, f'{rel} matched multiple games: {matches}')


class AssetDirectoryOwnershipTests(unittest.TestCase):
    """无跨专区脚本依赖的专属 assets/<game>/ 归属对应专区，共用资产保持共享（2026-12-22 补齐）。"""

    def test_exclusive_game_assets_are_owned(self):
        self.assertEqual(
            S.touched_games([
                'azeroth-survivors/onyxia/index.html',
                'assets/azeroth-survivors/images/az-onyxia-lair-800.webp',
                'scripts/azeroth_buquan_1221.py',
            ]),
            {'azeroth-survivors'},
        )
        for game in (
            'azeroth-survivors', 'poke-survivor', 'survivor-ace', 'ball-x-pit',
            'soulstone-survivors', 'warhammer-survivors', 'd2-survivors',
            'spires-of-azeroth', 'pokepath', 'revenant-survivors',
            'midgard-survivors', 'brotato', 'pokemon-battlegrounds', 'pokerogue',
        ):
            self.assertEqual(S.owner_of(f'assets/{game}/sample.webp'), game)

    def test_shared_assets_stay_unowned(self):
        # assets/pokebonk/site.css is referenced by legacy/other generators; keep unowned for safety
        for rel in (
            'assets/pokebonk/site.css',
            'assets/guide-article-layout.css',
            'assets/fonts/cinzel-latin.woff2',
        ):
            self.assertIsNone(S.owner_of(rel), rel)


if __name__ == '__main__':
    unittest.main()
