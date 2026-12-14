"""Season 5 comprehensive guide (v0.11.26) and Chinese quick summary for PokeBonk."""
from html import escape as e
import re

DATE = 'December 15, 2026'
VERSION = 'v0.11.26'


def _portrait_strip(items):
    cards = []
    for pid, name, note in items:
        cards.append(
            f'<div style="display:flex;align-items:center;gap:10px;padding:8px 12px;border:1px solid rgba(24,45,66,.16);border-radius:10px;background:#fff">'
            f'<img src="/assets/pokebonk/portraits/{pid:03d}.png" width="64" height="64" style="width:64px;height:64px;object-fit:contain;flex:0 0 64px" loading="lazy" alt="{e(name)}">'
            f'<div><strong>{e(name)}</strong><br><small>{e(note)}</small></div></div>'
        )
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:14px 0">' + ''.join(cards) + '</div>'


def _set_format(html, fmt):
    if 'data-format=' in html:
        return re.sub(r'data-format="[^"]*"', f'data-format="{fmt}"', html, count=1)
    return html.replace('<body ', f'<body data-format="{fmt}" ', 1)


def apply_season5(ctx):
    P, pages, article, table, section, ext = (
        ctx['P'], ctx['PAGES'], ctx['article'], ctx['table'], ctx['section'], ctx['ext']
    )
    old_date, old_ver = ctx['DATE'], ctx['VERSION']
    ctx['DATE'], ctx['VERSION'] = DATE, VERSION

    s5_summary = table(
        ['Season 5 pillar', 'What changed (v0.11.0 – v0.11.26)', 'Where to go next'],
        [
            ('Hoenn & 4 new maps', '386 total Pokédex species (Kanto + Johto + Hoenn), 10 Hoenn legendaries/mythicals, Moomoo Farm, Whirl Grotto, Route 119 & Fortree (Kyogre), and Sootopolis City (Rayquaza).', '<a href="#hoenn-maps">Maps &amp; Rayquaza rules ↓</a>'),
            ('Pokémon Day Care', 'Offline Friendship growth by the clock, Poffins (+40% favorite flavor / +20% other for 6 h), Cook, Excursions, Eggs & Nest, plus Golden Berries.', '<a href="#day-care">Day Care &amp; Poffins ↓</a>'),
            ('Ranked, 22 Megas & Max', '22 new Mega Evolutions + Primal Kyogre/Groudon; charge with kills and press F for 2 Mega Evolutions or 4 Max forms per run (unleashes Ultimate on end).', '<a href="#ranked-mega-max">Ranked &amp; Mega/Max ↓</a>'),
            ('VERSUS & Tournament Lab', 'Registered online 1v1 with all 4 new maps in rotation; Tournament Lab equalizes everyone without personal Archives; post-match Honor system.', '<a href="#versus-tournament">VERSUS rules ↓</a>'),
            ('Hoenn Treasures & Rental', '6 Hoenn Treasures wheels (3D frames, auras, 6 gems + 7th set gem) and revamped Builds → Rental with Stardust rewards and 35 Strategist Path cosmetics.', '<a href="/pokebonk/build-codes/">Rental &amp; Build Codes →</a>'),
            ('Delibird’s Christmas', 'PokéDefense 5-world / 35-level tower defense, 50-level free Christmas Pass, and The Great Blizzard endless leaderboard (1-6 & 3-7 eased in v0.11.13).', '<a href="/pokebonk/pokedefense/">PokéDefense guide →</a>'),
        ]
    )

    s5_strip = _portrait_strip([
        (249, 'Lugia', 'Top Hoenn/Johto Rift & Survival carry'),
        (150, 'Mewtwo', 'High-burst boss killer for Sootopolis & Raids'),
        (225, 'Delibird', "Host of Season 5 Delibird's Christmas"),
        (251, 'Celebi', 'Reliable S-tier Rental & PBB1 build anchor'),
    ])

    maps_table = table(
        ['New map', 'Region & gimmick', 'Key boss / mechanic (v0.11.26)'],
        [
            ('Moomoo Farm', 'Johto expansion map; added to Versus rotation', 'Barn roof exploit patched—stay in open lanes and kite around fences.'),
            ('Whirl Grotto', 'Johto expansion map; added to Versus rotation', 'Wall-ledge spawn fixes keep elites, Great Balls and fleeing Shinies reachable.'),
            ('Route 119 & Fortree', 'Hoenn map where Castform shifts the weather', 'Face Kyogre; Weather Institute roof gap patched so you cannot hide inside.'),
            ('Sootopolis City', 'Hoenn map with meteor showers on bunched hordes', 'Touch the Red Orb and Blue Orb in the crater to call Rayquaza; crack its marked meteorite so it chokes and takes far more damage. Mega Rayquaza awaits at Sky Pillar.'),
        ]
    )

    daycare_table = table(
        ['Day Care element', 'How it works (v0.11.15 – v0.11.26)'],
        [
            ('Offline Friendship clock', 'Assign guests to earn Friendship with the clock even while not playing. House upgrades expand guest capacity and offline working hours; crops, ovens and excursions keep running.'),
            ('Poffins & Favorite Flavor', 'Check each Pokémon’s favorite flavor on its card. A matching Poffin grants +40% Friendship for 6 h of Day Care work; any other flavor grants +20%. You can toggle whether the Cook feeds the favorite Poffin.'),
            ('Golden Berries', 'Cannot be planted—earned randomly from harvests, excursions, eggs and visits. Spent on Golden Poffins and three Day Care decorations.'),
            ('Eggs, Nest & sorting', 'Inspect the parents of each egg, hatch via the Day Care Nest, sort guests by Pokédex number, and claim boosted goal rewards (v0.11.19–v0.11.24).'),
        ]
    )

    article(
        'season-5',
        'PokeBonk Season 5 Guide: Hoenn, Maps, Day Care & Versus',
        'PokeBonk Season 5 Guide: Hoenn, Day Care & Ranked',
        'Master PokeBonk Season 5 (v0.11.26): 386-species Hoenn expansion, 4 new maps, Day Care Poffins, Mega vs Max Ranked, Versus Tournament Lab & Clan Raids.',
        'PokeBonk Season 5 (checked against official v0.11.26) expands the Pokédex to 386 species across Kanto, Johto and Hoenn, adds four maps (including Route 119 & Fortree and Sootopolis City), introduces offline Friendship via the Pokémon Day Care, adds 22 Mega Evolutions plus Primal Kyogre/Groudon, and pairs Ranked/Versus Tournament Lab with Hoenn Treasures, Clan Raids and Delibird’s Christmas.',
        [
            ('overview', 'Season 5 overview (v0.11.0 – v0.11.26)',
             s5_summary + s5_strip +
             '<p>All mechanics below are checked against the live ' + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') +
             ' v0.11.26 client dictionary and patch notes (December 15, 2026). For the full patch-by-patch history and live automated sync status, see <a href="/pokebonk/updates/">Patch changes</a>.</p>'),
            ('hoenn-maps', 'Hoenn 386 expansion & the four new maps',
             '<p>Season 5 raises the roster target to <strong>386 Pokémon</strong> across Kanto, Johto and Hoenn, including <strong>10 Hoenn legendary and mythical Pokémon</strong> (21 total across all three regions). Hoenn progression milestones track winning 10 and 100 Classic runs starting with a Hoenn Pokémon, clearing 6 different maps on Nightmare with a Hoenn starter, and playing 40 distinct Hoenn species.</p>'
             + maps_table +
             '<p><strong>Sootopolis City Rayquaza tip:</strong> When Groudon and Kyogre clash in the crater, touch both the <strong>Red Orb</strong> and the <strong>Blue Orb</strong> to summon Rayquaza. During the fight, Rayquaza moves to eat fallen meteorites—attack the <strong>marked meteorite</strong> to crack it first (v0.11.21 gives extra time for this). If Rayquaza eats a cracked meteorite, it chokes and takes dramatically higher damage.</p>'),
            ('day-care', 'Pokémon Day Care: offline Friendship, Poffins & Eggs',
             '<p>The <strong>Pokémon Day Care</strong> is the fastest way to level Friendship toward Mega/Max unlocks without grinding every species manually. Guests gain Friendship automatically during the Day Care’s active hours even while you are offline.</p>'
             + daycare_table +
             '<p><em>Tip:</em> Prioritize upgrading the <strong>House</strong> early so your offline working window covers overnight breaks, and check the pause screen in v0.11.19+ to track your active fusion plan while farming berries and runs.</p>'),
            ('ranked-mega-max', 'Ranked runs, 22 new Mega Evolutions & Mega vs Max',
             '<p>Season 5 adds <strong>22 new Mega Evolutions</strong> alongside the <strong>Primal Reversions of Kyogre and Groudon</strong>. Once a partner hits its Friendship unlock level, you choose whether to bring its <strong>Mega</strong> or <strong>Max</strong> path into a run:</p>'
             '<ul>'
             '<li><strong>In-run activation (<code>F</code>):</strong> The transformation gauge charges automatically during combat (faster from kills, elites and bosses). Press <code>F</code> to transform: you get <strong>2 Mega Evolutions or 4 Max forms per run</strong>, and your <strong>Ultimate unleashes automatically</strong> when the form ends.</li>'
             '<li><strong>Ranked cutoffs &amp; privacy:</strong> Ranked closes ahead of scheduled maintenance and season end—a Ranked run only counts if it finishes before the cutoff. While a season is active, other players see your KOs, time, level and damage, while your exact build stays hidden until the season ends.</li>'
             '<li><strong>Ranked Co-op &amp; Clan Points:</strong> Ranked co-op runs award Clan Points and let rooms invite clan members directly without adding them as friends first.</li>'
             '</ul>'),
            ('versus-tournament', 'VERSUS mode, Tournament Lab & Honor',
             '<p><strong>VERSUS</strong> is a server-connected 1v1 competitive mode for registered accounts (not available in Co-op). All four new maps—Moomoo Farm, Whirl Grotto, Route 119 &amp; Fortree and Sootopolis City—are in the Versus wheel with identical map events for both rivals.</p>'
             '<ul>'
             '<li><strong>Tournament Lab:</strong> Weekly tournament matches use a shared <strong>Tournament Lab</strong> that is identical for every player and disables personal <a href="/pokebonk/archive/">Archives</a> (every item can appear), removing account-grinding advantages.</li>'
             '<li><strong>Post-match Honor:</strong> After a match ends, you can honor your rival with <em>Sportsmanship</em>, <em>Great Rival</em> or <em>Strategist</em> to raise their public profile Honor level.</li>'
             '<li><strong>v0.11.20+ fixes:</strong> Returning to a saved Versus match no longer flags it as suspicious, and the results screen now states why you fainted.</li>'
             '</ul>'),
            ('treasures-rental-clans', 'Hoenn Treasures, Strategist Rental & Clan Raids',
             '<ul>'
             '<li><strong>Hoenn Treasures (v0.11.17):</strong> Six new reward wheels featuring 3D epic frames, auras and six collectible gems. Collecting all six gems unlocks a seventh gem that shines next to your name on your player card and the leaderboard.</li>'
             '<li><strong>Revamped Builds → Rental &amp; Strategist Path (v0.11.15):</strong> Registered accounts can publish builds with goal, level and style tags. Each time another trainer wins with your published build, you earn Stardust (up to the weekly cap) and progress along the <strong>Strategist Path</strong> for <strong>35 exclusive cosmetics</strong>. <a href="/pokebonk/build-codes/">Read the Rental &amp; PBB1 Build Codes guide →</a></li>'
             '<li><strong>Clan Raids &amp; Sponsors:</strong> Season 5 pairs Clan Raids with Ranked Clan Points; v0.11.22–v0.11.24 fixed abandoned-attempt lockouts, long-wait team damage counting, clan shop and clan sponsor issues.</li>'
             '<li><strong>Active holiday event &amp; Relics:</strong> Pair your Season 5 climb with the <a href="/pokebonk/pokedefense/">Delibird’s Christmas &amp; PokéDefense guide</a> and the complete <a href="/pokebonk/relics-rifts/">62 Relics &amp; Mythic Rifts database</a>.</li>'
             '</ul>'),
        ],
        [],
        [('updates/', 'All v0.11.x patch notes'), ('pokedefense/', 'PokéDefense & Christmas event'), ('relics-rifts/', 'All 62 Relics & Mythic Rifts'), ('build-codes/', 'Rental Strategist & PBB1 codes')],
    )
    p_s5 = pages[P + 'season-5/']
    p_s5['html'] = re.sub(r'<figure>.*?</figure>', '', p_s5['html'], count=1, flags=re.S)
    p_s5['html'] = p_s5['html'].replace('https://megabonk.org/assets/pokebonk/forest-1280.webp', 'https://megabonk.org/assets/pokebonk/portraits/249.png')
    p_s5['html'] = _set_format(p_s5['html'], 'other')

    # MERGE: Add concise Season 5 Chinese quick summary to existing /pokebonk/zh/beginners-guide/
    zh_page = pages[P + 'zh/beginners-guide/']
    zh_anchor = 'zh-season-five'
    if f'id="{zh_anchor}"' not in zh_page['html']:
        zh_block = section(
            zh_anchor,
            '第五赛季（v0.11.26）核心速览：丰缘、培育屋、排位与圣诞塔防',
            '<p>原站现已更新至 <strong>第五赛季（v0.11.26）</strong>。如果你正在查找丰缘扩展、培育屋或最新活动，可直接对照以下要点并查看英文完整攻略：</p>'
            '<ul>'
            '<li><strong>丰缘 386 图鉴与 4 张新地图：</strong>新增 Moomoo Farm、Whirl Grotto、Route 119 &amp; Fortree（盖欧卡）与 Sootopolis City（触碰红蓝宝珠召唤烈空坐，击裂标记陨石可使其噎住并大幅增伤）。<a href="/pokebonk/season-5/#hoenn-maps">查看地图与 Boss 机制（英文）→</a></li>'
            '<li><strong>宝可梦培育屋（Day Care）：</strong>离线也会按时间涨亲密度；喂食卡片上标注的最爱口味 Poffin 可获 <strong>+40% 亲密度（持续 6 小时）</strong>，其他口味 +20%；金树果（Golden Berries）不可种植，来自收获、探险与孵蛋。<a href="/pokebonk/season-5/#day-care">培育屋说明 →</a></li>'
            '<li><strong>排位赛、22 个新 Mega 与 Versus 锦标赛：</strong>亲密度达标后可选 Mega（每局 2 次）或 Max（每局 4 次）路线，按 <code>F</code> 触发且结束自动放终结技；Versus 周赛启用统一 Tournament Lab 且禁用个人 Archive。<a href="/pokebonk/season-5/#ranked-mega-max">排位与 Versus 规则 →</a></li>'
            '<li><strong>圣诞塔防与构筑码：</strong>当前季节活动为信使鸟圣诞节（<a href="/pokebonk/pokedefense/">PokéDefense 塔防攻略</a>），构筑分享已升级为 <a href="/pokebonk/build-codes/">Builds → Rental 策略家外观奖励与 PBB1 代码</a>。</li>'
            '</ul>'
        )
        zh_page['html'] = re.sub(r'(<article\b[^>]*>)', lambda m: m[1] + zh_block, zh_page['html'], count=1)
        zh_page['html'] = zh_page['html'].replace(
            '<strong>本页目录</strong>',
            f'<strong>本页目录</strong><a href="#{zh_anchor}">第五赛季（v0.11.26）速览</a>',
            1
        )
        zh_page['html'] = zh_page['html'].replace(
            '<strong>On this page</strong>',
            f'<strong>On this page</strong><a href="#{zh_anchor}">第五赛季（v0.11.26）速览</a>',
            1
        )

    ctx['DATE'], ctx['VERSION'] = old_date, old_ver
