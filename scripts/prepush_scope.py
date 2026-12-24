"""按改动范围选择推送前预跑的重建步骤（方案见 _private/prepush-scope/PLAN.md，2026-11-23 批准）。

规则（默认安全：拿不准一律全量）：
- 改动集合为空、或有任何文件不在某个专区的专属路径内 → 运行全部步骤。
- 改动只落在一个或多个专区的专属路径内 → 只保留这些专区的重建步骤；
  其他专区的重建步骤跳过；校验步骤、无法归属的重建步骤、会写共享目录的重建步骤始终保留。

专属路径来自 2026-11-23 的写入探测（修改时间变化法，见 PLAN）。未登记的生成脚本不会被跳过。
本模块是纯函数，不调用 git，便于 tests/test_prepush_scope.py 单独测试。
"""
import json
import re

# 游戏 → 专属路径前缀（以 '/' 结尾为目录，其余为文件名前缀）与其重建脚本。
# 只登记探测确认“写入只落在专属路径”的专区；写共享目录的步骤（主站长尾、PokeDive、Vampire Survivors）
# 不在此表中，因此始终运行。
GAMES = {
    'pokebonk': {'dirs': ['pokebonk/'], 'files': ['data/pokebonk-', 'scripts/pokebonk_'],
                 'scripts': ['derive_pokebonk_evolution.py', 'pokebonk_loadouts.py', 'build_pokebonk.py']},
    'poke-survivor': {'dirs': ['poke-survivor/', 'assets/poke-survivor/'], 'files': ['data/poke-survivor-abilities.json', 'data/poke-survivor-codes.json', 'data/poke-survivor-items.json', 'data/poke-survivor-moves.json', 'data/poke-survivor-pages.json', 'data/poke-survivor-pokedex.json', 'data/poke-survivor-rules.json', 'scripts/poke_survivor_'],
                      'scripts': ['build_poke_survivor.py']},
    'survivor-ace': {'dirs': ['survivor-ace/', 'assets/survivor-ace/'], 'files': ['data/survivor-ace-', 'scripts/survivor_ace_'],
                     'scripts': ['build_survivor_ace.py']},
    'azeroth-survivors': {'dirs': ['azeroth-survivors/', 'assets/azeroth-survivors/'], 'files': ['data/azeroth-', 'scripts/azeroth_'],
                          'scripts': ['build_azeroth_survivors.py']},
    'arena-of-champions': {'dirs': ['arena-of-champions/', 'assets/arena-of-champions/'], 'files': ['data/arena-of-champions-'],
                           'scripts': ['build_arena_champions.py']},
    'ball-x-pit': {'dirs': ['ball-x-pit/', 'assets/ball-x-pit/'], 'files': ['data/ball-x-pit-', 'scripts/ball_x_pit_'],
                   'scripts': ['build_ball_x_pit.py']},
    'soulstone-survivors': {'dirs': ['soulstone-survivors/', 'assets/soulstone-survivors/'], 'files': ['data/soulstone-', 'scripts/soulstone_'],
                            'scripts': ['build_soulstone_survivors.py']},
    'warhammer-survivors': {'dirs': ['warhammer-survivors/', 'assets/warhammer-survivors/'], 'files': ['data/warhammer-', 'scripts/warhammer_', 'tests/test_warhammer_secrets_codes.py'],
                            'scripts': ['build_warhammer_survivors.py']},
    'd2-survivors': {'dirs': ['d2-survivors/', 'assets/d2-survivors/'], 'files': ['data/d2-', 'scripts/d2_'],
                     'scripts': ['build_d2_survivors.py']},
    'spires-of-azeroth': {'dirs': ['spires-of-azeroth/', 'assets/spires-of-azeroth/'], 'files': ['data/spires-', 'scripts/spires_'],
                          'scripts': ['build_spires_of_azeroth.py']},
    'pokearena-2d': {'dirs': ['pokearena-2d/', 'assets/pokearena-2d/'], 'files': ['data/pokearena-2d-'],
                     'scripts': ['build_pokearena.py']},
    'pokepath': {'dirs': ['pokepath/', 'assets/pokepath/'], 'files': ['data/pokepath-', 'scripts/pokepath_'],
                 'scripts': ['build_pokepath.py']},
    'revenant-survivors': {'dirs': ['revenant-survivors/', 'assets/revenant-survivors/'], 'files': ['data/revenant-', 'scripts/revenant_'],
                           'scripts': ['build_revenant_survivors.py']},
    'midgard-survivors': {'dirs': ['midgard-survivors/', 'assets/midgard-survivors/'], 'files': ['data/midgard-', 'scripts/midgard_'],
                          'scripts': ['build_midgard_survivors.py']},
    'brotato': {'dirs': ['brotato/', 'assets/brotato/'], 'files': ['data/brotato-', 'scripts/brotato_'], 'scripts': ['build_brotato.py']},
    'pokelit': {'dirs': ['pokelit/'], 'files': ['data/pokelit-', 'assets/pokelit/'], 'scripts': ['build_pokelit.py']},
    'pokemon-battlegrounds': {'dirs': ['pokemon-battlegrounds/', 'assets/pokemon-battlegrounds/'], 'files': ['data/pokemon-battlegrounds-', 'scripts/pbg_'],
                              'scripts': ['build_pokemon_battlegrounds.py']},
    'poke-isaac': {'dirs': ['poke-isaac/'], 'files': ['data/poke-isaac-', 'assets/poke-isaac/'], 'scripts': ['build_pokeisaac.py']},
    'pokeversus': {'dirs': ['pokeversus/', 'assets/pokeversus/'], 'files': ['data/pokeversus-', 'scripts/pokeversus_'],
                   'scripts': ['build_pokeversus.py']},
    'poke-solaire': {'dirs': ['poke-solaire/', 'assets/poke-solaire/'], 'files': ['data/poke-solaire-'], 'scripts': ['build_poke_solaire.py']},
    'pokerogue': {'dirs': ['pokerogue/', 'assets/pokerogue/'], 'files': ['data/pokerogue-', 'scripts/pokerogue_'],
                  'scripts': ['build_pokerogue.py']},
    'hordes-of-azeroth': {'dirs': ['hordes-of-azeroth/', 'assets/hordes-of-azeroth/'], 'files': ['data/hordes-of-azeroth', 'scripts/hordes_'], 'scripts': ['build_hordes_of_azeroth.py']},
    'risk-of-rain-2': {'dirs': ['risk-of-rain-2/', 'assets/risk-of-rain-2/'], 'files': ['data/risk-of-rain-2', 'scripts/ror2_'],
                       'scripts': ['build_risk_of_rain_2.py']},
    'mythic-survivors': {'dirs': ['mythic-survivors/', 'assets/mythic-survivors/'], 'files': ['data/mythic-', 'scripts/mythic_', 'tests/test_mythic_survivors_codes.py'],
                         'scripts': ['build_mythic_survivors.py']},
    'korridor': {'dirs': ['korridor/', 'assets/korridor/'], 'files': ['data/korridor-'], 'scripts': ['build_korridor.py']},
    'pokemon-go': {'dirs': ['pokemon-go/', 'assets/pokemon-go/'], 'files': ['data/pokemon-go-'], 'scripts': ['build_pokemon_go.py']},
    'pokemon-survivor-burst': {'dirs': ['pokemon-survivor-burst/', 'assets/pokemon-survivor-burst/'], 'files': ['data/pokemon-survivor-burst-'], 'scripts': ['build_pokemon_survivor_burst.py']},
    'dead-by-daylight': {'dirs': ['dead-by-daylight/', 'assets/dead-by-daylight/'], 'files': ['data/dead-by-daylight-', 'tests/test_dead_by_daylight_codes.py'], 'scripts': ['build_dead_by_daylight.py']},
    'delve-survivors-a-dungeon-roguelike': {'dirs': ['delve-survivors-a-dungeon-roguelike/', 'assets/delve-survivors-a-dungeon-roguelike/'], 'files': ['data/delve-survivors-a-dungeon-roguelike-'], 'scripts': ['build_delve_survivors.py']},
    'dead-island-2': {'dirs': ['dead-island-2/', 'assets/dead-island-2/'], 'files': ['data/dead-island-2-'], 'scripts': ['build_dead_island_2.py']},
    'darktide-sister': {'dirs': ['darktide-sister/', 'assets/darktide-sister/'], 'files': ['data/darktide-sister-'], 'scripts': ['build_darktide_sister.py']},
    'doomsday-last-survivors': {'dirs': ['doomsday-last-survivors/', 'assets/doomsday-last-survivors/'], 'files': ['data/doomsday-last-survivors-', 'tests/test_doomsday_last_survivors_codes.py'], 'scripts': ['build_doomsday_last_survivors.py']},
    'hyrule-survivors': {'dirs': ['hyrule-survivors/', 'assets/hyrule-survivors/'], 'files': ['data/hyrule-survivors-'], 'scripts': ['build_hyrule_survivors.py']},
    'pokemon-unite': {'dirs': ['pokemon-unite/', 'assets/pokemon-unite/'], 'files': ['data/pokemon-unite-'], 'scripts': ['build_pokemon_unite.py']},
    'pokemon-platinum': {'dirs': ['pokemon-platinum/', 'assets/pokemon-platinum/'], 'files': ['data/pokemon-platinum-'], 'scripts': ['build_pokemon_platinum.py']},
    'survivors-arsenal': {'dirs': ['survivors-arsenal/', 'assets/survivors-arsenal/'], 'files': ['data/survivors-arsenal-'], 'scripts': ['build_survivors_arsenal.py']},
    'pokemon-survivors': {'dirs': ['pokemon-survivors/', 'assets/pokemon-survivors/'], 'files': ['data/pokemon-survivors-'], 'scripts': ['build_pokemon_survivors.py']},
    'ios-games-like-pokemon': {'dirs': ['ios-games-like-pokemon/', 'assets/ios-games-like-pokemon/'], 'files': ['data/ios-games-like-pokemon-'], 'scripts': ['build_ios_games_like_pokemon.py']},
    'poke-survivor-doof': {'dirs': ['poke-survivor-doof/', 'assets/poke-survivor-doof/'], 'files': ['data/poke-survivor-doof-'], 'scripts': ['build_poke_survivor_doof.py']},
    'pokemon-gamma-emerald': {'dirs': ['pokemon-gamma-emerald/', 'assets/pokemon-gamma-emerald/'], 'files': ['data/pokemon-gamma-emerald-'], 'scripts': ['build_pokemon_gamma_emerald.py']},
    'the-walking-dead-survivors': {'dirs': ['the-walking-dead-survivors/', 'assets/the-walking-dead-survivors/'], 'files': ['data/the-walking-dead-survivors-', 'tests/test_the_walking_dead_survivors_codes.py'], 'scripts': ['build_the_walking_dead_survivors.py']},
    'monster-survivors-best': {'dirs': ['monster-survivors-best/', 'assets/monster-survivors-best/'], 'files': ['data/monster-survivors-best-'], 'scripts': ['build_monster_survivors_best.py']},
    'match-shot-chimera': {'dirs': ['match-shot-chimera/', 'assets/match-shot-chimera/'], 'files': ['data/match-shot-chimera-'], 'scripts': ['build_match_shot_chimera.py']},
    'metro-madness': {'dirs': ['metro-madness/', 'assets/metro-madness/'], 'files': ['data/metro-madness-'], 'scripts': ['build_metro_madness.py']},
    'lexicon-virus': {'dirs': ['lexicon-virus/', 'assets/lexicon-virus/'], 'files': ['data/lexicon-virus-'], 'scripts': ['build_lexicon_virus.py']},
}

_SCRIPT_RE = re.compile(r'scripts/([A-Za-z0-9_]+\.py)')


def owner_of(path):
    """返回改动路径所属的游戏；不属于任何游戏的专属路径返回 None。"""
    for game, spec in GAMES.items():
        if any(path.startswith(d) for d in spec['dirs']) or any(path.startswith(f) for f in spec['files']):
            return game
        # 本专区自己的生成脚本只产出本专区页面（写根目录共享文件的部分由保留的重建步骤和发现页覆盖）
        if path.startswith('scripts/') and path[len('scripts/'):] in spec['scripts']:
            return game
    return None


def step_game(step):
    """重建步骤所属游戏：步骤命令中的生成脚本属于哪个专区。无法归属返回 None（始终保留）。"""
    run = step.get('run') or ''
    scripts = set(_SCRIPT_RE.findall(run))
    for game, spec in GAMES.items():
        if scripts & set(spec['scripts']):
            return game
    return None


def is_rebuild(step):
    name = step.get('name') or ''
    return name.startswith('Rebuild')


def touched_games(changed):
    """改动全部落在专区专属路径内时返回涉及的专区集合；否则（含未知）返回 None。"""
    if not changed or '*' in changed:
        return None
    touched = set()
    for path in changed:
        game = owner_of(path)
        if game is None:
            return None
        touched.add(game)
    return touched


# 只与特定专区的同步脚本有关的校验步骤：范围运行且未涉及这些专区时跳过（名称子串 → 专区集合）。
SYNC_STEPS = {'public-source sync rejects unsafe updates': {'pokebonk', 'azeroth-survivors'}}


def select_steps(changed, steps):
    """返回 (保留的步骤列表, 说明文字)。changed 为改动路径列表，changed 为空或含 '*' 时全量。"""
    if not changed or '*' in changed:
        return list(steps), '改动集合未知，全量运行'
    touched = set()
    for path in changed:
        game = owner_of(path)
        if game is None:
            return list(steps), f'改动 {path} 不在任何专区的专属路径内，全量运行'
        touched.add(game)
    kept, skipped = [], []
    for step in steps:
        game = step_game(step)
        if is_rebuild(step) and game is not None and game not in touched:
            skipped.append(step.get('name') or '?')
            continue
        if any(k in (step.get('name') or '') and not (touched & g) for k, g in SYNC_STEPS.items()):
            skipped.append(step.get('name') or '?')
            continue
        kept.append(step)
    note = f'改动仅属于专区 {", ".join(sorted(touched))}；跳过 {len(skipped)} 个其他专区的重建步骤'
    return kept, note


# ---- 登记文件按条目归属（v3.30）----
# 新页上线必然改这几个全站登记文件；若只看文件名会一律判“共享→全量”，让单专区推送白跑全量。
# 这里逐条比较新旧内容：只要变化的条目全部落在专区专属路径内，就把该文件替换成这些条目路径参与归属判断；
# 任何一处无法证明（解析失败、非条目区域有改动、条目不属于专区）都保留原文件名，仍按共享处理。
REGISTRY_FILES = ('pages_list.txt', 'sitemap.xml', 'data/content-dates.json', 'data/game-seo.json',
                  'config/integrations.json')
_HOST_RE = re.compile(r'^https?://[^/]+/?')
_URL_BLOCK_RE = re.compile(r'<url>.*?</url>', re.S)
_LOC_RE = re.compile(r'<loc>\s*([^<]+?)\s*</loc>')


def _rel(entry):
    return _HOST_RE.sub('', entry.strip())


def _changed_keys(old, new):
    return {k for k in set(old) | set(new) if old.get(k) != new.get(k)}


def registry_entries(path, old, new):
    """返回该登记文件中变化的条目（相对站点根的路径）；无法证明时返回 None。"""
    if old is None or new is None:
        return None
    try:
        if path == 'pages_list.txt':
            a = {l.strip() for l in old.splitlines() if l.strip()}
            b = {l.strip() for l in new.splitlines() if l.strip()}
            return {_rel(x) for x in a ^ b}
        if path == 'sitemap.xml':
            if re.sub(r'\s+', '', _URL_BLOCK_RE.sub('', old)) != re.sub(r'\s+', '', _URL_BLOCK_RE.sub('', new)):
                return None

            def blocks(text):
                out = {}
                for blk in _URL_BLOCK_RE.findall(text):
                    m = _LOC_RE.search(blk)
                    if not m:
                        raise ValueError('url block without loc')
                    out[m.group(1)] = re.sub(r'\s+', ' ', blk)
                return out
            return {_rel(k) for k in _changed_keys(blocks(old), blocks(new))}
        if path == 'data/content-dates.json':
            return {_rel(k) for k in _changed_keys(json.loads(old), json.loads(new))}
        if path == 'data/game-seo.json':
            o, n = json.loads(old), json.loads(new)
            if ({k: v for k, v in o.items() if k not in ('pages', 'groups')}
                    != {k: v for k, v in n.items() if k not in ('pages', 'groups')}):
                return None
            entries = {_rel(k) for k in _changed_keys(o.get('pages', {}), n.get('pages', {}))}
            if o.get('groups') != n.get('groups'):
                og = o.get('groups', [])
                ng = n.get('groups', [])
                if not isinstance(og, list) or not isinstance(ng, list):
                    return None

                def grp_map(lst):
                    out = {}
                    for item in lst:
                        if not isinstance(item, dict) or not isinstance(item.get('pages'), dict) or not item['pages']:
                            raise ValueError('invalid game-seo group')
                        key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                        out[key] = list(item['pages'].values())
                    return out

                om, nm = grp_map(og), grp_map(ng)
                for diff_key in set(om) ^ set(nm):
                    vals = om.get(diff_key) or nm.get(diff_key) or []
                    for v in vals:
                        if not isinstance(v, str) or not v.strip():
                            return None
                        entries.add(_rel(v))
            return entries
        if path == 'config/integrations.json':
            # 单专区变更常见三类安全修改：
            # 1) 顶层仅 review_date 更新（change_reference/baseline_revision/containers 等其他顶层字段变化仍强制全量）；
            # 2) 已有规则仅 include/exclude 列表增删页面路径（脚本哈希/数量/授权/启用状态变化仍强制全量）；
            # 3) 新增或删除纯本地专区 functional 脚本规则（kind=='functional'，include 非空，checks 全为站内 /assets/ 脚本）。
            # 所有涉及的页面路径与本地脚本路径均提取参与 owner_of() 归属判定；任何无法证明之处一律返回 None 强制全量。
            o, n = json.loads(old), json.loads(new)
            top_o = {k: v for k, v in o.items() if k not in ('integrations', 'review_date')}
            top_n = {k: v for k, v in n.items() if k not in ('integrations', 'review_date')}
            if top_o != top_n:
                return None
            if o.get('review_date') != n.get('review_date'):
                rd = n.get('review_date')
                if not isinstance(rd, str) or not re.match(r'^\d{4}-\d{2}-\d{2}$', rd):
                    return None
            oi = {it['id']: it for it in o.get('integrations', [])}
            ni = {it['id']: it for it in n.get('integrations', [])}
            entries = set()
            for ident in set(oi) & set(ni):
                o_rest = {k: v for k, v in oi[ident].items() if k not in ('include', 'exclude')}
                n_rest = {k: v for k, v in ni[ident].items() if k not in ('include', 'exclude')}
                if o_rest != n_rest:
                    return None
                for key in ('include', 'exclude'):
                    entries |= {_rel(x) for x in (set(oi[ident].get(key, [])) ^ set(ni[ident].get(key, [])))}
            for ident in set(oi) ^ set(ni):
                rule = ni.get(ident) or oi.get(ident)
                if not isinstance(rule, dict) or rule.get('kind') != 'functional':
                    return None
                inc = rule.get('include')
                checks = rule.get('checks')
                if not isinstance(inc, list) or not inc or not isinstance(checks, list) or not checks:
                    return None
                for p in inc + list(rule.get('exclude') or []):
                    if not isinstance(p, str) or not p.strip():
                        return None
                    entries.add(_rel(p))
                for chk in checks:
                    if not isinstance(chk, dict) or chk.get('tag') != 'script' or 'text_sha256' in chk:
                        return None
                    attrs = chk.get('attrs')
                    src = attrs.get('src') if isinstance(attrs, dict) else None
                    if not isinstance(src, str) or not src.startswith('/assets/') or '://' in src:
                        return None
                    entries.add(src.lstrip('/').split('?', 1)[0])
            # 仅改了 review_date 而无任何条目变动时按共享处理，避免空变更绕过全量
            if not entries and o.get('review_date') != n.get('review_date'):
                return None
            return entries
    except (ValueError, AttributeError, TypeError, KeyError):
        return None
    return None


def expand_registry(changed, read_old, read_new):
    """把改动列表里的登记文件换成其变化条目；read_old/read_new(path) 返回文本，不存在返回 None。"""
    if not changed or '*' in changed:
        return list(changed)
    out = []
    for path in changed:
        if path in REGISTRY_FILES:
            entries = registry_entries(path, read_old(path), read_new(path))
            if entries is not None:
                out.extend(sorted(entries))
                continue
        out.append(path)
    return out
