"""按改动范围选择推送前预跑的重建步骤（方案见 _private/prepush-scope/PLAN.md，2026-11-23 批准；
2026-12-24 扩展新增专区纯追加 CI 步骤、GAMES 登记、发现卡与隐私单行增量判定）。

规则（默认安全：拿不准一律全量）：
- 改动集合为空、或有任何文件不在某个专区的专属路径内 → 运行全部步骤。
- 改动只落在一个或多个专区的专属路径内（含可严格证明仅变更单专区条目的登记文件、
  仅在 GAMES 字典合法增补的 prepush_scope.py、仅纯净增改单专区 Rebuild 步骤的
  validate-integrations.yml）→ 只保留这些专区的重建步骤；
  其他专区的重建步骤跳过；校验步骤、无法归属的重建步骤、会写共享目录的重建步骤始终保留。

专属路径来自 2026-11-23 的写入探测（修改时间变化法，见 PLAN）。未登记的生成脚本不会被跳过。
本模块是纯函数，不调用 git，便于 tests/test_prepush_scope.py 单独测试。
"""
import ast
import difflib
import json
import re

# 游戏 → 专属路径前缀（以 '/' 结尾为目录，其余为文件名前缀）与其重建脚本。
# 只登记探测确认“写入只落在专属路径”的专区；写共享目录的步骤（主站长尾、PokeDive、Vampire Survivors）
# 不在此表中，因此始终运行。
GAMES = {
    'pokebonk': {'dirs': ['pokebonk/'], 'files': ['data/pokebonk-', 'scripts/pokebonk_'],
                 'scripts': ['derive_pokebonk_evolution.py', 'pokebonk_loadouts.py', 'build_pokebonk.py']},
    'pokedive': {'dirs': ['pokedive/', 'assets/pokedive/'], 'files': ['data/pokedive-', 'scripts/pokedive_'],
                 'scripts': ['pokedive_theme.py']},
    'poke-survivor': {'dirs': ['poke-survivor/', 'assets/poke-survivor/'], 'files': ['data/poke-survivor-abilities.json', 'data/poke-survivor-codes.json', 'data/poke-survivor-items.json', 'data/poke-survivor-moves.json', 'data/poke-survivor-pages.json', 'data/poke-survivor-pokedex.json', 'data/poke-survivor-rules.json', 'data/poke-survivor-tier-list.json', 'scripts/poke_survivor_', 'scripts/sync_poke_survivor_rules.py', 'tests/test_poke_survivor_codes.py', 'tests/test_poke_survivor_rules.py', '.github/workflows/sync-poke-survivor.yml'],
                      'scripts': ['build_poke_survivor.py']},
    'survivor-ace': {'dirs': ['survivor-ace/', 'survivor-ace-guides/', 'assets/survivor-ace/'], 'files': ['data/survivor-ace-', 'scripts/survivor_ace_'],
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
    'azreborn': {'dirs': ['azreborn/', 'assets/azreborn/'], 'files': ['data/azreborn-'], 'scripts': ['build_azreborn.py']},
    'pokelike': {'dirs': ['pokelike/', 'assets/pokelike/'], 'files': ['data/pokelike-'], 'scripts': ['build_pokelike.py']},
    'monster-games-like-pokemon': {'dirs': ['monster-games-like-pokemon/', 'assets/monster-games-like-pokemon/'], 'files': ['data/monster-games-like-pokemon-'], 'scripts': ['build_monster_games_like_pokemon.py']},
    'pokemon-best-starter': {'dirs': ['pokemon-best-starter/', 'assets/pokemon-best-starter/'], 'files': ['data/pokemon-best-starter-'], 'scripts': ['build_pokemon_best_starter.py']},
    'pokemon-champions': {'dirs': ['pokemon-champions/', 'assets/pokemon-champions/'], 'files': ['data/pokemon-champions-', 'tests/test_pokemon_champions_codes.py'], 'scripts': ['build_pokemon_champions.py']},
    'dreamland-survivors': {'dirs': ['dreamland-survivors/', 'assets/dreamland-survivors/'], 'files': ['data/dreamland-survivors-'], 'scripts': ['build_dreamland_survivors.py']},
    'snipe-for-anime': {'dirs': ['snipe-for-anime/', 'assets/snipe-for-anime/'], 'files': ['data/snipe-for-anime-', 'tests/test_snipe_for_anime_codes.py'], 'scripts': ['build_snipe_for_anime.py']},
    'meme-defense': {'dirs': ['meme-defense/', 'assets/meme-defense/'], 'files': ['data/meme-defense-', 'tests/test_meme_defense_codes.py'], 'scripts': ['build_meme_defense.py']},
    'mecha': {'dirs': ['mecha/', 'assets/mecha/'], 'files': ['data/mecha-', 'tests/test_mecha_codes.py'], 'scripts': ['build_mecha.py']},
    'baseball-duels': {'dirs': ['baseball-duels/', 'assets/baseball-duels/'], 'files': ['data/baseball-duels-', 'tests/test_baseball_duels_codes.py'], 'scripts': ['build_baseball_duels.py']},
    'tr': {'dirs': ['tr/', 'assets/tr/'], 'files': ['data/tr-', 'tests/test_tr_buquan.py'], 'scripts': ['build_tr.py']},
    'anime-pixel-survivors': {'dirs': ['anime-pixel-survivors/', 'assets/anime-pixel-survivors/'], 'files': ['data/anime-pixel-survivors-', 'tests/test_anime_pixel_survivors_codes.py', 'tests/test_anime_pixel_survivors_tools.cjs'], 'scripts': ['build_anime_pixel_survivors.py']},
}

_SCRIPT_RE = re.compile(r'scripts/([A-Za-z0-9_]+\.py)')
_SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9-]*$')
_DISCOVERY_IMG_RE = re.compile(r'^assets/game-discovery/([a-z0-9-]+)-\d+\.(?:webp|png|jpe?g)$')
_SCRIPT_NAME_RE = re.compile(r'^[A-Za-z0-9_]+\.py$')
_FORBIDDEN_DIRS = frozenset({
    '', '/', 'assets/', 'data/', 'scripts/', 'tests/', 'config/', '.github/', '.githooks/',
    'guides/', 'functions/', 'about/', 'contact/', 'games/', 'play/',
    'faq/', 'database/', 'download/', 'tier-lists/', 'watch-config/', 'root-home/',
})
# 主站纯静态内容目录（无任何第三方游戏专区生成器写入；guides/ 与 mods/ 含 build_longtail_main 产物不在此列）。
# 仅改动这些目录下的静态页面（.html/.htm 或登记文件展开的 clean URL 路径）时，可安全跳过无关第三方游戏专区的 Rebuild，
# 仍完整保留全部全局校验（integration/contact/captions/url/sitemap/discovery）与主站长尾重建。
MAIN_STATIC_DIRS = frozenset({'faq/', 'database/', 'download/', 'tier-lists/'})
# 纯通知型版本哨兵/同行监控配置文件（永不生成公开 HTML，经严格 JSON 结构校验后走 watch-config 快通路，跳过无关专区 Rebuild，保留全站校验与 test_site_watch）。
WATCH_CONFIG_FILES = frozenset({'config/sentinel.json', 'config/competitor-watch.json'})
WATCH_CONFIG_TOKEN = 'watch-config'
# 首页受控页脚区（<div class="related-sites">，严格白帽上限 ≤3 条纯 https 外链，经逐字节骨架校验后走 root-home 快通路，
# 跳过无关游戏专区 Rebuild，仍保留全部全局校验与主站长尾/发现页检查）。
ROOT_HOME_TOKEN = 'root-home'
MAX_RELATED_SITE_LINKS = 3
_FORBIDDEN_FILE_PREFIXES = frozenset({
    '', '/', 'assets/', 'data/', 'scripts/', 'tests/', 'config/', '.github/', '.githooks/',
    'data/content-dates', 'data/game-seo', 'data/game-sections', 'data/games-index-groups',
    'data/guide-images', 'data/game-image-captions', 'data/play-games', 'data/live-versions',
})
_CORE_SHARED_SCRIPTS = frozenset({
    'register_page.py', 'prepush_scope.py', 'prepush_ci.py', 'verify_integrations.py',
    'ci_integrations.py', 'ci_summary.py', 'build_game_discovery.py', 'site_analytics.py',
    'check_scope.py', 'content_gate.py', 'check_ci_deps.py', 'check_ads.py',
    'check_game_navigation.py', 'check_public_contact.py', 'check_remaining_editorial.py',
    'check_game_seo.py', 'check_guide_images.py', 'check_game_image_captions.py',
    'check_guide_layout.py', 'build_indexing_feeds.py', 'worktree_audit.py',
})
WORKFLOW_ALLOWED_HELPER_SCRIPTS = frozenset({
    'register_page.py', 'content_gate.py',
    'check_azeroth_editorial.py', 'check_pokebonk_editorial.py', 'check_remaining_editorial.py',
})
_UNSAFE_HTML_RE = re.compile(r'(?i)<\s*(?:script|iframe|style|link|object|embed)\b|javascript\s*:|\bon[a-z]+\s*=')
_HREFLANG_HEAD_SPLIT_RE = re.compile(r'(?i)</head>')
_HREFLANG_LINK_RE = re.compile(
    r'^<link\s+rel=(?P<q1>["\'])alternate(?P=q1)\s+hreflang=(?P<q2>["\'])(?P<lang>[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})?|x-default)(?P=q2)'
    r'\s+href=(?P<q3>["\'])https://megabonk\.org(?P<route>/[^\s"\'<>]*)(?P=q3)\s*/?>$',
    re.IGNORECASE,
)
_HREFLANG_UNSAFE_ATTR_RE = re.compile(r'(?i)<\s*(?:script|iframe|style|object|embed)\b|javascript\s*:|\bon[a-z]+\s*=')
_UNSAFE_WORKFLOW_CMD_RE = re.compile(
    r'(?i)(?:ci_summary\.py|\bgit\s+(?:push|reset|checkout|commit)\b|--no-verify|\b(?:curl|wget)\b)'
)


def _gmap(games=None):
    return GAMES if games is None else games


def owner_of(path, games=None):
    """返回改动路径所属的游戏；不属于任何游戏的专属路径返回 None。"""
    gmap = _gmap(games)
    m_disc = _DISCOVERY_IMG_RE.match(path)
    if m_disc:
        slug = m_disc.group(1)
        return slug if slug in gmap else None
    for game, spec in gmap.items():
        if any(path.startswith(d) for d in spec['dirs']) or any(path.startswith(f) for f in spec['files']):
            return game
        # 本专区自己的生成脚本只产出本专区页面（写根目录共享文件的部分由保留的重建步骤和发现页覆盖）
        if path.startswith('scripts/') and path[len('scripts/'):] in spec['scripts']:
            return game
    # 经 expand_registry() 结构校验通过的纯通知型监控配置或首页受控页脚虚拟标记
    if path == f'{WATCH_CONFIG_TOKEN}/':
        return WATCH_CONFIG_TOKEN
    if path == f'{ROOT_HOME_TOKEN}/':
        return ROOT_HOME_TOKEN
    # 主站纯静态页面目录：仅放行 HTML 文件或登记文件展开的 clean URL 路径（无非 HTML 扩展名、无路径穿越）
    if '..' not in path:
        for d in MAIN_STATIC_DIRS:
            if path.startswith(d):
                tail = path[len(d):].rstrip('/')
                last_seg = tail.rsplit('/', 1)[-1] if tail else ''
                if not last_seg or '.' not in last_seg or last_seg.lower().endswith(('.html', '.htm')):
                    return d.rstrip('/')
                return None
    return None


def step_game(step, games=None):
    """重建步骤所属游戏：步骤命令中的生成脚本唯一属于哪个专区。无法归属或跨专区返回 None（始终保留）。"""
    gmap = _gmap(games)
    run = step.get('run') or ''
    scripts = set(_SCRIPT_RE.findall(run))
    matched = [game for game, spec in gmap.items() if scripts & set(spec['scripts'])]
    return matched[0] if len(matched) == 1 else None


def is_rebuild(step):
    name = step.get('name') or ''
    return name.startswith('Rebuild')


def touched_games(changed, games=None):
    """改动全部落在专区专属路径内时返回涉及的专区集合；否则（含未知）返回 None。"""
    if not changed or '*' in changed:
        return None
    touched = set()
    for path in changed:
        game = owner_of(path, games=games)
        if game is None:
            return None
        touched.add(game)
    return touched


# 只与特定专区的同步脚本有关的校验步骤：范围运行且未涉及这些专区时跳过（名称子串 → 专区集合）。
SYNC_STEPS = {'public-source sync rejects unsafe updates': {'pokebonk', 'azeroth-survivors'}}


def select_steps(changed, steps, games=None):
    """返回 (保留的步骤列表, 说明文字)。changed 为改动路径列表，changed 为空或含 '*' 时全量。"""
    if not changed or '*' in changed:
        return list(steps), '改动集合未知，全量运行'
    touched = set()
    for path in changed:
        game = owner_of(path, games=games)
        if game is None:
            return list(steps), f'改动 {path} 不在任何专区的专属路径内，全量运行'
        touched.add(game)
    kept, skipped = [], []
    for step in steps:
        game = step_game(step, games=games)
        if is_rebuild(step) and game is not None and game not in touched:
            skipped.append(step.get('name') or '?')
            continue
        if any(k in (step.get('name') or '') and not (touched & g) for k, g in SYNC_STEPS.items()):
            skipped.append(step.get('name') or '?')
            continue
        kept.append(step)
    note = f'改动仅属于专区 {", ".join(sorted(touched))}；跳过 {len(skipped)} 个其他专区的重建步骤'
    return kept, note


# ---- 登记文件按条目归属（v3.30；2026-12-24 扩展单专区新增场景）----
# 新页/新专区上线必然改这几个全站登记与接线文件；若只看文件名会一律判“共享→全量”，让单专区推送白跑全量。
# 这里逐条/逐结构严格比对新旧内容：只要变化的条目全部可证明落在专区专属路径内，且其余区域逐字/逐节点未变，
# 就把该文件替换成这些条目路径参与归属判断；任何一处无法证明都保留原文件名，仍按共享处理。
REGISTRY_FILES = (
    'pages_list.txt',
    'sitemap.xml',
    'data/content-dates.json',
    'data/game-seo.json',
    'data/game-sections.json',
    'data/games-index-groups.json',
    'data/guide-images.json',
    'data/game-image-captions.json',
    'config/integrations.json',
    'config/sentinel.json',
    'config/competitor-watch.json',
    'index.html',
    'games/index.html',
    'privacy-policy.html',
    'scripts/prepush_scope.py',
    '.github/workflows/validate-integrations.yml',
)
_HOST_RE = re.compile(r'^https?://[^/]+/?')
_URL_BLOCK_RE = re.compile(r'<url>.*?</url>', re.S)
_LOC_RE = re.compile(r'<loc>\s*([^<]+?)\s*</loc>')
_DISCOVERY_SECTION_RE = re.compile(
    r'(<section\s+id="more-games"\s+class="section section-alt game-discovery"\s+aria-labelledby="game-discovery-title">.*?<div\s+class="game-discovery-grid">)(.*?)(</div></div></section>)',
    re.S,
)
_DISCOVERY_HEADING_COUNTS_RE = re.compile(
    r'(<div\s+class="section-heading"><h2\s+id="game-discovery-title">More games</h2>'
    r'<p>Featured &amp; newly added guide hubs\. Browse the full directory for all )(\d+)( games\.</p>'
    r'<p\s+class="game-discovery-all"><a\s+href="/games/">View all )(\d+)( games →</a></p></div>)'
)
_GAMES_INDEX_LEAD_RE = re.compile(
    r'(<p\s+class="lead">Megabonk\.org is an independent guide site\. Besides Megabonk itself, it has start pages for )(\d+)( related games\. Each card opens that game(?:&#x27;|\')s own start page on this site\.</p>)'
)
_GAMES_INDEX_GRID_RE = re.compile(
    r'(<section\s+id="([a-z0-9-]+)"><h2>[^<]+</h2><p\s+class="group-intro">[^<]+</p><div\s+class="games-grid">)(.*?)(</div></section>)',
    re.S,
)
_GAME_CARD_RE = re.compile(
    r'<article\s+class="game-card"\s+data-game="([a-z0-9-]+)"\s+id="game-\1">.*?</article>',
    re.S,
)
_PRIVACY_LINE_RE = re.compile(r'^<h2\s+id="([a-z0-9-]+)">[^<]+</h2><p>.*?</p>$')
_RELATED_SITES_DIV_RE = re.compile(r'(<div\s+class="related-sites">)(.*?)(</div>)', re.S)
_RELATED_SITE_LINK_RE = re.compile(
    r'^<a\s+href="(https://[a-z0-9][a-z0-9.-]*\.[a-z]{2,}(?:/[^"\s<>]*)?)"\s+target="_blank"\s+rel="(noopener(?:\s+noreferrer)?|noopener\s+nofollow|nofollow\s+noopener)">([^<>]{1,80})</a>$'
)
_WORKFLOW_STEP_SPLIT_RE = re.compile(r'(?m)^(?=      - name: )')


def _rel(entry):
    return _HOST_RE.sub('', entry.strip())


def _changed_keys(old, new):
    return {k for k in set(old) | set(new) if old.get(k) != new.get(k)}


def _validate_game_spec(slug, spec):
    """校验单个 GAMES 条目结构与路径边界，防误放宽或覆盖共享目录/核心脚本。"""
    if not isinstance(slug, str) or not _SLUG_RE.match(slug):
        return False
    if not isinstance(spec, dict) or set(spec.keys()) != {'dirs', 'files', 'scripts'}:
        return False
    dirs, files, scripts = spec['dirs'], spec['files'], spec['scripts']
    if not isinstance(dirs, list) or not dirs or not isinstance(files, list) or not isinstance(scripts, list) or not scripts:
        return False
    for d in dirs:
        if not isinstance(d, str) or not d.endswith('/') or '..' in d or d in _FORBIDDEN_DIRS:
            return False
        if not (d == f'{slug}/' or d.startswith(f'{slug}/') or d == f'assets/{slug}/' or d.startswith(f'assets/{slug}/')):
            return False
    for f in files:
        if not isinstance(f, str) or not f or '..' in f or f in _FORBIDDEN_FILE_PREFIXES:
            return False
        if f.startswith('scripts/') and f[len('scripts/'):] in _CORE_SHARED_SCRIPTS:
            return False
        if any(f == bad or bad.startswith(f) for bad in _FORBIDDEN_FILE_PREFIXES if bad):
            return False
        if not (
            f.startswith(f'data/{slug}')
            or f.startswith(f'assets/{slug}/')
            or f.startswith('scripts/')
            or f.startswith('tests/test_')
        ):
            return False
        # 若声明 scripts/<prefix> 前缀，长度须足够具体（不含空前缀或泛前缀）
        if f.startswith('scripts/') and len(f) <= len('scripts/a_'):
            return False
    for sc in scripts:
        if not isinstance(sc, str) or not _SCRIPT_NAME_RE.match(sc) or sc in _CORE_SHARED_SCRIPTS:
            return False
    return True


def _extract_games_ast_and_skeleton(source):
    """解析 prepush_scope.py：返回 (GAMES 字典字面量, 剥离 GAMES 值后的 AST 骨架字符串)。"""
    tree = ast.parse(source)
    games_assign = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            t = node.targets[0]
            if isinstance(t, ast.Name) and t.id == 'GAMES':
                if games_assign is not None:
                    return None, None
                games_assign = node
    if games_assign is None:
        return None, None
    games_val = ast.literal_eval(games_assign.value)
    if not isinstance(games_val, dict):
        return None, None
    games_assign.value = ast.Dict(keys=[], values=[])
    return games_val, ast.dump(tree, include_attributes=False)


def _scope_file_diff(old, new):
    """若 prepush_scope.py 仅在 GAMES 字典合法增补且其余 AST 100% 不变，返回 (new_games, touched_slugs)。"""
    if old is None or new is None:
        return None, None
    try:
        old_g, old_skel = _extract_games_ast_and_skeleton(old)
        new_g, new_skel = _extract_games_ast_and_skeleton(new)
    except (SyntaxError, ValueError, TypeError):
        return None, None
    if old_g is None or new_g is None or old_skel != new_skel:
        return None, None
    # 严禁删除已有专区
    if set(old_g) - set(new_g):
        return None, None
    touched = set()
    for slug in set(new_g):
        if slug not in old_g or old_g[slug] != new_g[slug]:
            if not _validate_game_spec(slug, new_g[slug]):
                return None, None
            if slug in old_g:
                # 已有专区只允许追加路径/脚本，禁止删减既有条目
                for field in ('dirs', 'files', 'scripts'):
                    if not set(old_g[slug].get(field, [])).issubset(set(new_g[slug].get(field, []))):
                        return None, None
            touched.add(slug)
    if not touched:
        return None, None
    # 校验新增/修改后的脚本与目录不与其他专区重叠冲突
    seen_scripts = {}
    seen_dirs = {}
    for slug, spec in new_g.items():
        for sc in spec['scripts']:
            if sc in seen_scripts and seen_scripts[sc] != slug:
                return None, None
            seen_scripts[sc] = slug
        for d in spec['dirs']:
            for prev_d, prev_slug in seen_dirs.items():
                if prev_slug != slug and (d.startswith(prev_d) or prev_d.startswith(d)):
                    return None, None
            seen_dirs[d] = slug
    return new_g, touched


def effective_games(changed, read_old, read_new):
    """若本轮仅安全增补 scripts/prepush_scope.py 的 GAMES 字典，返回新版 GAMES 映射；否则返回当前 GAMES。"""
    if not changed or '*' in changed or 'scripts/prepush_scope.py' not in changed:
        return GAMES
    new_g, _ = _scope_file_diff(read_old('scripts/prepush_scope.py'), read_new('scripts/prepush_scope.py'))
    return new_g if new_g is not None else GAMES


def _split_workflow_steps(text):
    """按 '      - name: ' 严格切分工作流头部与各步骤原始文本块。"""
    norm = text.replace('\r\n', '\n')
    parts = _WORKFLOW_STEP_SPLIT_RE.split(norm)
    if len(parts) < 3:
        return None, None
    return parts[0], parts[1:]


def _parse_single_workflow_block(block):
    """解析单个 workflow step 原始块，返回 dict(name, id, run, unsafe_keys) 或 None。"""
    lines = block.splitlines()
    if not lines:
        return None
    m_name = re.match(r'^      - name:\s*(.+?)\s*$', lines[0])
    if not m_name:
        return None
    name = m_name.group(1).strip().strip('"\'')
    step_id = None
    run_lines = []
    allowed_keys = {'id', 'if', 'run'}
    i = 1
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.lstrip().startswith('#'):
            i += 1
            continue
        # 若缩进小于 8 空格，说明块后混入了新 job / 顶层字段，拒绝
        if len(line) - len(line.lstrip(' ')) < 8:
            return None
        mk = re.match(r'^        ([A-Za-z0-9_-]+):\s*(.*)$', line)
        if not mk:
            return None
        key, rhs = mk.group(1), mk.group(2).strip()
        if key not in allowed_keys:
            return None
        if key == 'id':
            if step_id is not None or not rhs:
                return None
            step_id = rhs.strip('"\'')
            i += 1
        elif key == 'if':
            i += 1
        elif key == 'run':
            if rhs in ('|', '|-', '|+', '>', '>-'):
                i += 1
                while i < len(lines):
                    bl = lines[i]
                    if not bl.strip():
                        run_lines.append('')
                        i += 1
                        continue
                    if len(bl) - len(bl.lstrip(' ')) < 10:
                        break
                    run_lines.append(bl[10:])
                    i += 1
            else:
                run_lines.append(rhs.strip('"\''))
                i += 1
    run_text = '\n'.join(run_lines).strip()
    if not run_text:
        return None
    return {'name': name, 'id': step_id, 'run': run_text}


def _workflow_entries(old, new, gmap):
    """若 validate-integrations.yml 仅纯净增改单/多专区的 Rebuild 步骤且其余区域一字不改，返回专区路径集合。"""
    old_head, old_blocks = _split_workflow_steps(old)
    new_head, new_blocks = _split_workflow_steps(new)
    if old_head is None or new_head is None or old_head != new_head:
        return None
    # 检查新工作流全部步骤的显式 id 无重复
    seen_ids = set()
    for blk in new_blocks:
        m_id = re.search(r'(?m)^        id:\s*(\S+)\s*$', blk)
        if m_id:
            sid = m_id.group(1).strip('"\'')
            if sid in seen_ids:
                return None
            seen_ids.add(sid)

    sm = difflib.SequenceMatcher(None, old_blocks, new_blocks)
    entries = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        # 只允许在 Rebuild 步上做增/改（删除任意步骤一律保守回退全量）
        if tag == 'delete':
            return None
        diff_blocks = old_blocks[i1:i2] + new_blocks[j1:j2]
        for blk in diff_blocks:
            parsed = _parse_single_workflow_block(blk)
            if parsed is None or not is_rebuild(parsed):
                return None
            if _UNSAFE_WORKFLOW_CMD_RE.search(parsed['run']):
                return None
            gid = step_game(parsed, games=gmap)
            if gid is None:
                return None
            # 校验 run 里所有 scripts/*.py 只能是该专区脚本或明确白名单只读门禁脚本
            for sc in _SCRIPT_RE.findall(parsed['run']):
                if sc in WORKFLOW_ALLOWED_HELPER_SCRIPTS:
                    continue
                if owner_of(f'scripts/{sc}', games=gmap) != gid:
                    return None
            entries.add(f'{gid}/')
    return entries if entries else None


def _guide_images_entries(old, new, gmap):
    """校验 data/guide-images.json 仅改动明确专区归属的 pages/media 条目（可选同步 reviewed 日期）。"""
    o, n = json.loads(old), json.loads(new)
    if not isinstance(o, dict) or not isinstance(n, dict):
        return None
    top_o = {k: v for k, v in o.items() if k not in ('media', 'pages', 'reviewed')}
    top_n = {k: v for k, v in n.items() if k not in ('media', 'pages', 'reviewed')}
    if top_o != top_n:
        return None
    if o.get('reviewed') != n.get('reviewed'):
        rv = n.get('reviewed')
        if not isinstance(rv, str) or not re.match(r'^\d{4}-\d{2}-\d{2}$', rv):
            return None
    om, nm = o.get('media'), n.get('media')
    op, np_ = o.get('pages'), n.get('pages')
    if not all(isinstance(x, dict) for x in (om, nm, op, np_)):
        return None

    def stem_rel(item):
        if not isinstance(item, dict):
            return None
        stem = item.get('stem')
        if not isinstance(stem, str) or not stem.startswith('/assets/') or '://' in stem or '..' in stem:
            return None
        return stem.lstrip('/')

    entries = set()
    for mk in _changed_keys(om, nm):
        for item in (om.get(mk), nm.get(mk)):
            if item is None:
                continue
            sr = stem_rel(item)
            if sr is None:
                return None
            entries.add(sr)

    for pk in _changed_keys(op, np_):
        if not isinstance(pk, str) or not pk.startswith('/') or '://' in pk or '..' in pk:
            return None
        rel_p = pk.lstrip('/')
        if not rel_p:
            return None
        entries.add(rel_p)
        for val, media_src in ((op.get(pk), om), (np_.get(pk), nm)):
            if val is None:
                continue
            items = val if isinstance(val, list) else [val]
            if not items:
                return None
            for entry in items:
                if not isinstance(entry, dict):
                    return None
                img_id = entry.get('image')
                if not isinstance(img_id, str) or img_id not in media_src:
                    return None
                sr = stem_rel(media_src[img_id])
                if sr is None:
                    return None
                entries.add(sr)

    if not entries and o.get('reviewed') != n.get('reviewed'):
        return None
    return entries


def _game_image_captions_entries(old, new, gmap):
    """校验 data/game-image-captions.json 仅改动明确专区归属的页面键与站内图片路径。"""
    o, n = json.loads(old), json.loads(new)
    if not isinstance(o, dict) or not isinstance(n, dict):
        return None
    entries = set()
    for pk in _changed_keys(o, n):
        if (
            not isinstance(pk, str)
            or not pk
            or pk.startswith('/')
            or '://' in pk
            or '..' in pk
            or not pk.endswith('.html')
        ):
            return None
        entries.add(pk)
        for val in (o.get(pk), n.get(pk)):
            if val is None:
                continue
            if not isinstance(val, list) or not val:
                return None
            for item in val:
                if not isinstance(item, dict):
                    return None
                img = item.get('image')
                if not isinstance(img, str) or not img.startswith('/assets/') or '://' in img or '..' in img:
                    return None
                entries.add(img.lstrip('/'))
    return entries


def _game_sections_entries(old, new, gmap):
    """校验 data/game-sections.json 仅增删/修改归属明确专区的发现卡片条目。"""
    o, n = json.loads(old), json.loads(new)
    if not isinstance(o, list) or not isinstance(n, list):
        return None

    def to_map(lst):
        out = {}
        for item in lst:
            if not isinstance(item, dict):
                raise ValueError('section not dict')
            gid = item.get('id')
            if not isinstance(gid, str) or not _SLUG_RE.match(gid) or gid in out:
                raise ValueError('invalid or duplicate section id')
            out[gid] = item
        return out

    om, nm = to_map(o), to_map(n)
    entries = set()
    for gid in _changed_keys(om, nm):
        for item in (om.get(gid), nm.get(gid)):
            if item is None:
                continue
            if item.get('url') != f'/{gid}/':
                return None
            img = item.get('image')
            if img is not None:
                if not isinstance(img, str) or not (
                    img == f'/assets/game-discovery/{gid}'
                    or img.startswith(f'/assets/game-discovery/{gid}-')
                    or img.startswith(f'/assets/{gid}/')
                ):
                    return None
            orig = item.get('original_image')
            if orig is not None:
                if not isinstance(orig, str):
                    return None
                rel_orig = orig.lstrip('/')
                if not (rel_orig.startswith(f'assets/game-discovery/{gid}') or owner_of(rel_orig, games=gmap) == gid):
                    return None
        entries.add(f'{gid}/')
    return entries


def _games_index_groups_entries(old, new):
    """校验 data/games-index-groups.json 仅在既有分组的 ids 列表中增删归属明确专区的条目。"""
    o, n = json.loads(old), json.loads(new)
    if not isinstance(o, dict) or not isinstance(n, dict):
        return None
    if {k: v for k, v in o.items() if k != 'groups'} != {k: v for k, v in n.items() if k != 'groups'}:
        return None
    og, ng = o.get('groups'), n.get('groups')
    if not isinstance(og, list) or not isinstance(ng, list) or not og or len(og) != len(ng):
        return None

    def parse_groups(groups):
        seen_group_ids = set()
        seen_game_ids = set()
        parsed = []
        for grp in groups:
            if not isinstance(grp, dict) or set(grp.keys()) != {'id', 'title', 'intro', 'ids'}:
                return None
            gid, title, intro, ids = grp['id'], grp['title'], grp['intro'], grp['ids']
            if not isinstance(gid, str) or not _SLUG_RE.match(gid) or gid in seen_group_ids:
                return None
            if not isinstance(title, str) or not isinstance(intro, str) or not isinstance(ids, list):
                return None
            seen_group_ids.add(gid)
            for slug in ids:
                if not isinstance(slug, str) or not _SLUG_RE.match(slug) or slug in seen_game_ids:
                    return None
                seen_game_ids.add(slug)
            parsed.append((gid, title, intro, ids))
        return parsed

    po, pn = parse_groups(og), parse_groups(ng)
    if po is None or pn is None:
        return None

    entries = set()
    order_changed_without_diff = False
    for (ogid, otitle, ointro, oids), (ngid, ntitle, nintro, nids) in zip(po, pn):
        if (ogid, otitle, ointro) != (ngid, ntitle, nintro):
            return None
        diff = set(oids) ^ set(nids)
        if diff:
            for slug in diff:
                entries.add(f'{slug}/')
        elif oids != nids:
            order_changed_without_diff = True
    if order_changed_without_diff and not entries:
        return None
    return entries


def _validate_discovery_card(gid, card, gmap, allow_subpaths=False):
    """校验单张发现页卡片安全且所有链接与图片均归属 gid。"""
    if _UNSAFE_HTML_RE.search(card):
        return False
    hrefs = re.findall(r'href="([^"]+)"', card)
    if not hrefs:
        return False
    for h in hrefs:
        if '..' in h or '://' in h:
            return False
        if allow_subpaths:
            if not (h == f'/{gid}/' or h.startswith(f'/{gid}/')):
                return False
        elif h != f'/{gid}/':
            return False
    for src in re.findall(r'src="([^"]+)"', card):
        rel_src = src.lstrip('/')
        if owner_of(rel_src, games=gmap) != gid:
            return False
    for srcset in re.findall(r'srcset="([^"]+)"', card):
        for part in srcset.split(','):
            tok = part.strip().split()
            if not tok or owner_of(tok[0].lstrip('/'), games=gmap) != gid:
                return False
    return True


def _parse_card_grid(grid_html):
    """把紧密拼接的 <article class="game-card"> 网格解析为 [(slug, html), ...]；含多余内容返回 None。"""
    items = []
    reconstructed = []
    for m in _GAME_CARD_RE.finditer(grid_html):
        items.append((m.group(1), m.group(0)))
        reconstructed.append(m.group(0))
    if ''.join(reconstructed) != grid_html:
        return None
    return items


def _validate_related_sites_inner(inner_html):
    """严格校验首页页脚 <div class="related-sites"> 内容：仅允许 Related Sites: + 1~3 条纯 https 外链，禁脚本/事件/超额堆链。"""
    if not isinstance(inner_html, str) or _UNSAFE_HTML_RE.search(inner_html):
        return False
    s = inner_html.strip()
    if not s.startswith('Related Sites:'):
        return False
    body = s[len('Related Sites:'):].strip()
    if not body:
        return False
    parts = [p.strip() for p in body.split('·')]
    if not parts or len(parts) > MAX_RELATED_SITE_LINKS:
        return False
    seen_hosts = set()
    for part in parts:
        m = _RELATED_SITE_LINK_RE.match(part)
        if not m:
            return False
        url, label = m.group(1), m.group(2).strip()
        if not label or '..' in url:
            return False
        host = _HOST_RE.match(url).group(0).lower() if _HOST_RE.match(url) else ''
        if not host or host in seen_hosts:
            return False
        seen_hosts.add(host)
    return True


def _index_discovery_entries(old, new, gmap):
    """校验 index.html 仅改动 #more-games 单专区卡片（及同步总计数字）和/或页脚 <div class="related-sites">（≤3 条白帽 https 外链），页面其余字节 100% 不变。"""
    o_norm = old.replace('\r\n', '\n')
    n_norm = new.replace('\r\n', '\n')
    mo = list(_DISCOVERY_SECTION_RE.finditer(o_norm))
    mn = list(_DISCOVERY_SECTION_RE.finditer(n_norm))
    if len(mo) != 1 or len(mn) != 1:
        return None

    def normalize_heading_counts(prefix):
        hits = list(_DISCOVERY_HEADING_COUNTS_RE.finditer(prefix))
        if not hits:
            return prefix, None
        if len(hits) != 1:
            return None, None
        c1, c2 = int(hits[0].group(2)), int(hits[0].group(4))
        if c1 != c2 or c1 <= 0:
            return None, None
        norm_prefix = _DISCOVERY_HEADING_COUNTS_RE.sub(
            r'\1__DISCOVERY_COUNT__\3__DISCOVERY_COUNT__\5', prefix, count=1,
        )
        return norm_prefix, c1

    o_prefix_norm, o_count = normalize_heading_counts(mo[0].group(1))
    n_prefix_norm, n_count = normalize_heading_counts(mn[0].group(1))
    if o_prefix_norm is None or n_prefix_norm is None:
        return None
    if (o_count is None) != (n_count is None):
        return None

    o_skel = o_norm[:mo[0].start()] + o_prefix_norm + '__DISCOVERY_GRID_PLACEHOLDER__' + mo[0].group(3) + o_norm[mo[0].end():]
    n_skel = n_norm[:mn[0].start()] + n_prefix_norm + '__DISCOVERY_GRID_PLACEHOLDER__' + mn[0].group(3) + n_norm[mn[0].end():]

    related_changed = False
    if o_skel != n_skel:
        ro = list(_RELATED_SITES_DIV_RE.finditer(o_skel))
        rn = list(_RELATED_SITES_DIV_RE.finditer(n_skel))
        if len(ro) != 1 or len(rn) != 1:
            return None
        if not (_validate_related_sites_inner(ro[0].group(2)) and _validate_related_sites_inner(rn[0].group(2))):
            return None
        o_skel2 = o_skel[:ro[0].start()] + ro[0].group(1) + '__RELATED_SITES_PLACEHOLDER__' + ro[0].group(3) + o_skel[ro[0].end():]
        n_skel2 = n_skel[:rn[0].start()] + rn[0].group(1) + '__RELATED_SITES_PLACEHOLDER__' + rn[0].group(3) + n_skel[rn[0].end():]
        if o_skel2 != n_skel2:
            return None
        related_changed = (ro[0].group(2) != rn[0].group(2))

    def parse_cards(grid_html):
        items = _parse_card_grid(grid_html)
        if items is None:
            return None
        cards = {}
        for gid, card_html in items:
            if gid in cards:
                return None
            cards[gid] = card_html
        return cards

    oc = parse_cards(mo[0].group(2))
    nc = parse_cards(mn[0].group(2))
    if oc is None or nc is None:
        return None
    entries = set()
    for gid in _changed_keys(oc, nc):
        for card in (oc.get(gid), nc.get(gid)):
            if card is None:
                continue
            if not _validate_discovery_card(gid, card, gmap, allow_subpaths=False):
                return None
        entries.add(f'{gid}/')
    # 若仅改动总计数而未改动任何卡片，回退全量
    if not entries and o_count != n_count:
        return None
    if related_changed:
        entries.add(f'{ROOT_HOME_TOKEN}/')
    return entries


def _games_index_html_entries(old, new, gmap):
    """校验 games/index.html 仅改动分组网格内单专区卡片与同步的总计数字，其余字节 100% 不变。"""
    o_norm = old.replace('\r\n', '\n')
    n_norm = new.replace('\r\n', '\n')
    lo = list(_GAMES_INDEX_LEAD_RE.finditer(o_norm))
    ln = list(_GAMES_INDEX_LEAD_RE.finditer(n_norm))
    if len(lo) != 1 or len(ln) != 1:
        return None
    go = list(_GAMES_INDEX_GRID_RE.finditer(o_norm))
    gn = list(_GAMES_INDEX_GRID_RE.finditer(n_norm))
    if not go or len(go) != len(gn):
        return None

    def skeleton(text):
        t = _GAMES_INDEX_LEAD_RE.sub(r'\1__GAMES_COUNT__\3', text, count=1)
        return _GAMES_INDEX_GRID_RE.sub(r'\1__GAMES_GRID__\4', t)

    if skeleton(o_norm) != skeleton(n_norm):
        return None

    def extract_cards(matches):
        by_id = {}
        orders = {}
        for m in matches:
            grp_id = m.group(2)
            items = _parse_card_grid(m.group(3))
            if items is None:
                return None, None
            grp_order = []
            for gid, card_html in items:
                if gid in by_id:
                    return None, None
                by_id[gid] = (grp_id, card_html)
                grp_order.append(gid)
            orders[grp_id] = grp_order
        return by_id, orders

    oc, o_orders = extract_cards(go)
    nc, n_orders = extract_cards(gn)
    if oc is None or nc is None:
        return None
    if int(lo[0].group(2)) != len(oc) or int(ln[0].group(2)) != len(nc):
        return None

    entries = set()
    for gid in _changed_keys(oc, nc):
        for pair in (oc.get(gid), nc.get(gid)):
            if pair is None:
                continue
            if not _validate_discovery_card(gid, pair[1], gmap, allow_subpaths=True):
                return None
        entries.add(f'{gid}/')
    if not entries and o_orders != n_orders:
        return None
    return entries


def _privacy_policy_entries(old, new):
    """校验 privacy-policy.html 仅增删/修改合法的 <h2 id="<slug>">...</h2><p>...</p> 单行。"""
    ol = old.replace('\r\n', '\n').splitlines()
    nl = new.replace('\r\n', '\n').splitlines()
    sm = difflib.SequenceMatcher(None, ol, nl)
    entries = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        for line in ol[i1:i2] + nl[j1:j2]:
            m = _PRIVACY_LINE_RE.match(line.strip())
            if not m or _UNSAFE_HTML_RE.search(line):
                return None
            entries.add(f'{m.group(1)}/')
    return entries


_LOCAL_SCRIPT_KINDS = frozenset({'functional', 'local-script', 'local-functional', 'local-ui'})


def _local_script_rule_entries(rule, require_enabled=True):
    """校验单条纯本地 functional/local-script/local-functional/local-ui 规则，返回其全部页面与本地脚本路径；不合规返回 None。"""
    if not isinstance(rule, dict) or rule.get('kind') not in _LOCAL_SCRIPT_KINDS:
        return None
    if require_enabled and rule.get('enabled') is not True:
        return None
    inc = rule.get('include')
    checks = rule.get('checks')
    if not isinstance(inc, list) or not inc or not isinstance(checks, list) or not checks:
        return None
    exc = rule.get('exclude')
    if exc is not None and not isinstance(exc, list):
        return None
    out = set()
    for p in inc + list(exc or []):
        if not isinstance(p, str) or not p.strip() or '..' in p:
            return None
        out.add(_rel(p))
    for chk in checks:
        if not isinstance(chk, dict) or chk.get('tag') != 'script' or 'text_sha256' in chk:
            return None
        attrs = chk.get('attrs')
        src = attrs.get('src') if isinstance(attrs, dict) else None
        if not isinstance(src, str) or not src.startswith('/assets/') or '://' in src or '..' in src:
            return None
        out.add(src.lstrip('/').split('?', 1)[0])
    return out


def _protected_container_signature(item):
    """生成保护容器条目的安全结构签名（仅剥离本地化展示属性 title/aria-label，锁定 tag/src/data-src/sandbox/allow 等）。"""
    if not isinstance(item, dict):
        return None
    attrs = item.get('attrs')
    if not isinstance(attrs, dict):
        return None
    norm_attrs = {}
    for k, v in attrs.items():
        if k in ('title', 'aria-label'):
            if not isinstance(v, str) or not v.strip() or '<' in v or '>' in v:
                return None
            continue
        norm_attrs[k] = v
    norm_item = dict(item)
    norm_item['attrs'] = norm_attrs
    return json.dumps(norm_item, sort_keys=True, ensure_ascii=False)


def _protected_containers_entries(old_pc, new_pc, gmap):
    """校验 protected_containers 仅在单专区新增复用既有已审核容器的条目（禁删改既有项、禁引入新外域）。"""
    if old_pc == new_pc:
        return set()
    if not isinstance(old_pc, dict) or not isinstance(new_pc, dict):
        return None
    # 严禁删除或修改任何既有保护容器
    for k, v in old_pc.items():
        if k not in new_pc or new_pc[k] != v:
            return None
    added = set(new_pc) - set(old_pc)
    if not added:
        return set()
    # 按专区索引既有已审核保护容器签名
    existing_sigs_by_game = {}
    for ok, oval in old_pc.items():
        if not isinstance(ok, str) or not isinstance(oval, list):
            continue
        oslug = owner_of(_rel(ok), games=gmap)
        if oslug is None:
            continue
        sigs = existing_sigs_by_game.setdefault(oslug, set())
        for item in oval:
            sig = _protected_container_signature(item)
            if sig is not None:
                sigs.add(sig)
    entries = set()
    for k in added:
        if not isinstance(k, str) or not k.strip() or '..' in k:
            return None
        rel_k = _rel(k)
        slug = owner_of(rel_k, games=gmap)
        if slug is None:
            return None
        allowed_sigs = existing_sigs_by_game.get(slug)
        if not allowed_sigs:
            return None
        val = new_pc[k]
        if not isinstance(val, list) or not val:
            return None
        for item in val:
            sig = _protected_container_signature(item)
            if sig is None or sig not in allowed_sigs:
                return None
        entries.add(rel_k)
    return entries


def _watch_config_entries(path, new):
    """校验纯通知型监控配置（config/sentinel.json / config/competitor-watch.json）结构合法性；不合规返回 None 强制全量。"""
    obj = json.loads(new)
    if not isinstance(obj, dict):
        return None
    if path == 'config/sentinel.json':
        sources = obj.get('sources')
        if not isinstance(sources, list) or not sources:
            return None
        for item in sources:
            if not isinstance(item, dict):
                return None
            if not isinstance(item.get('id'), str) or not item['id'].strip():
                return None
            if not isinstance(item.get('type'), str) or not item['type'].strip():
                return None
        return {f'{WATCH_CONFIG_TOKEN}/'}
    if path == 'config/competitor-watch.json':
        comps = obj.get('competitors')
        if not isinstance(comps, list) or not comps:
            return None
        for item in comps:
            if not isinstance(item, dict):
                return None
            if not isinstance(item.get('name'), str) or not item['name'].strip():
                return None
            if not isinstance(item.get('sitemap'), str) or not item['sitemap'].strip():
                return None
        return {f'{WATCH_CONFIG_TOKEN}/'}
    return None


def registry_entries(path, old, new, games=None):
    """返回该登记文件中变化的条目（相对站点根的路径）；无法证明时返回 None。"""
    if old is None or new is None:
        return None
    gmap = _gmap(games)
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
        if path == 'data/game-sections.json':
            return _game_sections_entries(old, new, gmap)
        if path == 'data/games-index-groups.json':
            return _games_index_groups_entries(old, new)
        if path == 'data/guide-images.json':
            return _guide_images_entries(old, new, gmap)
        if path == 'data/game-image-captions.json':
            return _game_image_captions_entries(old, new, gmap)
        if path == 'index.html':
            return _index_discovery_entries(old, new, gmap)
        if path == 'games/index.html':
            return _games_index_html_entries(old, new, gmap)
        if path == 'privacy-policy.html':
            return _privacy_policy_entries(old, new)
        if path == 'scripts/prepush_scope.py':
            _, touched = _scope_file_diff(old, new)
            return {f'{slug}/' for slug in touched} if touched else None
        if path == '.github/workflows/validate-integrations.yml':
            return _workflow_entries(old, new, gmap)
        if path in WATCH_CONFIG_FILES:
            return _watch_config_entries(path, new)
        if path == 'config/integrations.json':
            # 单专区变更常见五类安全修改：
            # 1) 顶层仅 review_date / change_reference 审计备注更新（须为合法格式/非空串；baseline_revision 等其他顶层字段变化仍强制全量）；
            # 2) 已有规则仅 include/exclude 列表增删页面路径；
            # 3) 已有纯本地 functional / local-script / local-functional / local-ui 脚本规则刷新 ?v=<hash>、include/exclude 或非空 authorization
            #    （不得关闭 enabled、不得改 kind、不得引入外域脚本、路径穿越或内联 text_sha256）；
            # 4) 新增或删除纯本地专区 functional / local-script / local-functional / local-ui 脚本规则（include 非空，checks 全为站内 /assets/ 脚本）；
            # 5) protected_containers 仅在单专区新增复用本专区既有已审核容器结构的页面（如多语言游玩页仅改 title，禁删改既有项、禁引入新外域/放宽 sandbox）。
            # 所有涉及的页面路径与本地脚本路径均提取参与 owner_of() 归属判定；任何无法证明之处（或仅改审计备注无条目变动）一律返回 None 强制全量。
            o, n = json.loads(old), json.loads(new)
            top_o = {k: v for k, v in o.items() if k not in ('integrations', 'review_date', 'change_reference', 'protected_containers')}
            top_n = {k: v for k, v in n.items() if k not in ('integrations', 'review_date', 'change_reference', 'protected_containers')}
            if top_o != top_n:
                return None
            if o.get('review_date') != n.get('review_date'):
                rd = n.get('review_date')
                if not isinstance(rd, str) or not re.match(r'^\d{4}-\d{2}-\d{2}$', rd):
                    return None
            if o.get('change_reference') != n.get('change_reference'):
                cr = n.get('change_reference')
                if not isinstance(cr, str) or not cr.strip():
                    return None
            entries = set()
            if 'protected_containers' in o or 'protected_containers' in n:
                pc_ent = _protected_containers_entries(
                    o.get('protected_containers', {}),
                    n.get('protected_containers', {}),
                    gmap,
                )
                if pc_ent is None:
                    return None
                entries |= pc_ent
            oi = {it['id']: it for it in o.get('integrations', [])}
            ni = {it['id']: it for it in n.get('integrations', [])}
            for ident in set(oi) & set(ni):
                orule, nrule = oi[ident], ni[ident]
                o_rest = {k: v for k, v in orule.items() if k not in ('include', 'exclude')}
                n_rest = {k: v for k, v in nrule.items() if k not in ('include', 'exclude')}
                if o_rest == n_rest:
                    for key in ('include', 'exclude'):
                        entries |= {_rel(x) for x in (set(orule.get(key, [])) ^ set(nrule.get(key, [])))}
                    continue
                # 仅放行既有纯本地 functional/local-script/local-functional/local-ui 规则的 checks(?v=)/authorization/include/exclude 更新
                o_fixed = {k: v for k, v in orule.items() if k not in ('include', 'exclude', 'checks', 'authorization')}
                n_fixed = {k: v for k, v in nrule.items() if k not in ('include', 'exclude', 'checks', 'authorization')}
                if o_fixed != n_fixed:
                    return None
                if orule.get('authorization') != nrule.get('authorization'):
                    auth = nrule.get('authorization')
                    if not isinstance(auth, str) or not auth.strip():
                        return None
                o_ent = _local_script_rule_entries(orule, require_enabled=True)
                n_ent = _local_script_rule_entries(nrule, require_enabled=True)
                if o_ent is None or n_ent is None:
                    return None
                entries |= o_ent | n_ent
            for ident in set(oi) ^ set(ni):
                rule = ni.get(ident) or oi.get(ident)
                r_ent = _local_script_rule_entries(rule, require_enabled=ident in ni)
                if r_ent is None:
                    return None
                entries |= r_ent
            # 仅改了 review_date / change_reference 而无任何条目变动时按共享处理，避免空变更绕过全量
            if not entries and (
                o.get('review_date') != n.get('review_date')
                or o.get('change_reference') != n.get('change_reference')
            ):
                return None
            return entries
    except (ValueError, AttributeError, TypeError, KeyError):
        return None
    return None


def _clean_route_for_html_path(path):
    """将仓库 HTML 相对路径转为规范 clean route（与 test_url_suffix_policy 一致）。"""
    p = path.strip('/')
    if p == 'index.html':
        return '/'
    if p.endswith('/index.html'):
        return '/' + p[:-len('index.html')]
    if p.endswith('.html'):
        return '/' + p[:-len('.html')]
    if p.endswith('.htm'):
        return '/' + p[:-len('.htm')]
    return None


def _hreflang_only_entries(path, old, new, gmap):
    """校验主站静态 HTML 是否仅在 </head> 前增删/修改纯 hreflang 互链行。

    仅当：
    1) old 与 new 均为非空已有 HTML，且 </head> 之后全部字节 100% 未变；
    2) </head> 之前所有变动行均严格匹配纯 <link rel="alternate" hreflang="..." href="https://megabonk.org/..." />；
    3) 允许包含指向本页自身的 en / x-default 自链（须精确匹配本页 clean route）；
    4) 其余全部非自链 URL 均无路径穿越且严格归属已登记的 GAMES 专区，且至少有 1 条非自链归属条目；
    返回归属条目路径集合；任何不合规之处一律返回 None 强制回退全量。
    """
    if old is None or new is None or '..' in path:
        return None
    self_route = _clean_route_for_html_path(path)
    if not self_route:
        return None
    o_norm = old.replace('\r\n', '\n')
    n_norm = new.replace('\r\n', '\n')
    o_parts = _HREFLANG_HEAD_SPLIT_RE.split(o_norm)
    n_parts = _HREFLANG_HEAD_SPLIT_RE.split(n_norm)
    if len(o_parts) != 2 or len(n_parts) != 2:
        return None
    if o_parts[1] != n_parts[1]:
        return None

    ol = o_parts[0].splitlines()
    nl = n_parts[0].splitlines()
    sm = difflib.SequenceMatcher(None, ol, nl)
    entries = set()
    saw_diff = False
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        saw_diff = True
        for raw_line in ol[i1:i2] + nl[j1:j2]:
            stripped = raw_line.strip()
            if not stripped:
                continue
            if _HREFLANG_UNSAFE_ATTR_RE.search(stripped):
                return None
            m = _HREFLANG_LINK_RE.match(stripped)
            if not m:
                return None
            lang = m.group('lang').lower()
            route = m.group('route')
            if '..' in route or '?' in route or '#' in route or route.lower().endswith(('.html', '.htm')):
                return None
            if lang in ('en', 'x-default') and route == self_route:
                continue
            rel_target = route.lstrip('/')
            if not rel_target or owner_of(rel_target, games=gmap) is None:
                return None
            entries.add(rel_target)
    if not saw_diff or not entries:
        return None
    return entries


def expand_registry(changed, read_old, read_new, games=None):
    """把改动列表里的登记文件换成其变化条目；read_old/read_new(path) 返回文本，不存在返回 None。"""
    if not changed or '*' in changed:
        return list(changed)
    gmap = effective_games(changed, read_old, read_new) if games is None else games
    out = []
    for path in changed:
        if path in REGISTRY_FILES:
            entries = registry_entries(path, read_old(path), read_new(path), games=gmap)
            if entries is not None:
                out.extend(sorted(entries))
                continue
        elif path.lower().endswith(('.html', '.htm')) and owner_of(path, games=gmap) is None:
            entries = _hreflang_only_entries(path, read_old(path), read_new(path), gmap)
            if entries is not None:
                out.extend(sorted(entries))
                continue
        out.append(path)
    return out
