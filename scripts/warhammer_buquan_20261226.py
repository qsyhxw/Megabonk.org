"""Warhammer Survivors buquan batch (2026-12-26, hero tier list & German boss guide).

Creates 1 localized German guide (F+C+E, reciprocal 4-way hreflang with EN /bosses/, RU /ru/extremis-bosses/ & ES /es/jefes-extremis/):
- /warhammer-survivors/de/bosse-besiegen/

Updates 4 existing guides in place (strictly preserving existing TDK/H1/canonical, SOP 00 §5A,
with explicit match assertions per SOP 00 §0.2 #10):
- /warhammer-survivors/tier-list/          (Full 44-hero S/A/B/C Community-Reported Hero & Champion Tier List for 23 40K + 21 AoS heroes, Codex Astartes MAX fix, goal matrix & 4 FAQs)
- /warhammer-survivors/bosses/             (Add German reciprocal body link & date sync)
- /warhammer-survivors/ru/extremis-bosses/ (Add German reciprocal body link & date sync)
- /warhammer-survivors/es/jefes-extremis/  (Add German reciprocal body link & date sync)
"""
from html import escape
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
A = '/assets/warhammer-survivors/'
UPDATED = '26 December 2026'
VERSION = 'Hotfix v3.0.2 (Steam)'
STEAM_URL = 'https://store.steampowered.com/app/3669620/Warhammer_Survivors/'

TIER_EXTRA_CSS = (
    '<style>'
    '.t-b{color:#b7e4c7;border-color:#3a7d5c;background:#13261d}'
    '.t-c{color:#e6d5b8;border-color:#7d6b4d;background:#241f16}'
    '.wh-callout{background:var(--plate,#17191c);border-left:3px solid var(--brass,#c99a45);padding:14px 16px;margin:16px 0}'
    '.wh-callout strong{color:var(--parch,#f2e8d5)}'
    '.wh-faq-list details{border:1px solid var(--edge,#2c2e33);background:var(--plate,#17191c);padding:12px 16px;margin:10px 0}'
    '.wh-faq-list summary{cursor:pointer;font-weight:700;color:var(--parch,#f2e8d5)}'
    '.wh-faq-list p{margin:10px 0 0}'
    '@media(max-width:640px){#champions table,#heroes-40k table,#heroes-aos table{min-width:640px}#heroes-40k td:last-child,#heroes-aos td:last-child{min-width:300px}}'
    '</style>'
)

DE_FAQ_CSS = (
    '<style>'
    '.wh-callout{background:var(--plate,#17191c);border-left:3px solid var(--brass,#c99a45);padding:14px 16px;margin:16px 0}'
    '.wh-callout strong{color:var(--parch,#f2e8d5)}'
    '.wh-tag{display:inline-block;font-size:11px;letter-spacing:.08em;padding:2px 6px;border:1px solid;margin-left:6px;vertical-align:middle}'
    '.wh-40k{color:#e07a6a;border-color:#7b2b22}.wh-aos{color:#8ec5e0;border-color:#2c5a70}'
    '.wh-faq-list details{border:1px solid var(--edge,#2c2e33);background:var(--plate,#17191c);padding:12px 16px;margin:10px 0}'
    '.wh-faq-list summary{cursor:pointer;font-weight:700;color:var(--parch,#f2e8d5)}'
    '.wh-faq-list p{margin:10px 0 0}'
    '@media(max-width:640px){#tabelle table{min-width:620px}}'
    '</style>'
)


def must_replace(html: str, old: str, new: str, label: str) -> str:
    if old not in html:
        raise RuntimeError(f'warhammer_buquan_20261226: target not found for {label}')
    return html.replace(old, new, 1)


def must_sub(pattern: str, repl, html: str, label: str, flags: int = 0) -> str:
    out, n = re.subn(pattern, repl, html, count=1, flags=flags)
    if n < 1:
        raise RuntimeError(f'warhammer_buquan_20261226: regex not matched for {label}')
    return out


def hbadge(t: str) -> str:
    cls = {'S': 't-s', 'A': 't-a', 'B': 't-b', 'C': 't-c'}.get(t, 't-d')
    return f'<span class="tier-badge {cls}">{escape(t)}</span>'


# ---------------------------------------------------------------------------
# Data: Complete 44-Hero & Champion Community Tier List (23 40K + 21 AoS)
# ---------------------------------------------------------------------------
HERO_GOALS = [
    ('Best 40K starter', 'Sister Superior Amalia Novena (400 coins) or Brother Luca Amasius (200 coins)',
     'Amalia brings Shield of Faith plus +10% Range every 10 levels; Luca adds -20% Reload and Boltgun into Heavy Bolter.'),
    ('Best AoS starter', 'Neave Blacktalon (default free)',
     'Starts unlocked with Tempest Axes, +20% Move and up to +30% Range for fast early Whirlwind Axes clears.'),
    ('Best late-game / endless', 'Celestant-Prime (AoS) & High Abbess Morvenn Vahl / Chief Librarian Mephiston (40K)',
     'Celestant-Prime scales every stat per 1,000 kills; Vahl scales all stats per Sororitas follower; Mephiston triggers Red Thirst.'),
    ('Best boss slayers', 'Yndrasta (AoS) & Saint Celestine (40K)',
     'Yndrasta deals +50% boss damage; Celestine brings +40% Move, +2 Redeployments and Ardent Blade (Great Unclean One / Mortarion carry).'),
    ('Best gold farming', 'Technoarcheologist Daedalosus (40K) & Ulgromthier (AoS)',
     'Daedalosus guarantees 4 level-up choices and coin drops from enemies; Ulgromthier gains random stat buffs per 100 coins.'),
    ('Best Free Update 1 picks', 'Brother Vesparin & Inquisitor Greyfax (40K); Kyrae & Lugash (AoS)',
     'Vesparin anchors high-Corruption survival with Narthecium; Greyfax controls packs with Vortex Grenade; Kyrae & Lugash bring burst and lane clear.'),
]

HEROES_40K = [
    ('S', 'High Abbess Morvenn Vahl', 'Fidelis', 'All stats improve for every Adepta Sororitas follower recruited; top late-game 40K generalist once standard 40K heroes are unlocked.'),
    ('S', 'Saint Celestine', 'Ardent Blade', '+40% Move, +2 Redeployments, gains Chance/Strength per level and stronger redeploys; premier Great Unclean One counter & Mortarion pick.'),
    ('S', 'Technoarcheologist Daedalosus', 'Archeotech', 'Always gets 4 level-up choices and enemies can drop Coins instead of Gems; best 40K gold farmer and consistent evolution builder.'),
    ('S', 'Chief Librarian Mephiston', 'Smite', 'Scales stronger every level and triggers Red Thirst at high kill counts; dominant late-run wave clearer.'),
    ('S', 'Sister Superior Amalia Novena', 'Shield of Faith', '+10% Range every 10 levels (max +30%) and +10% Chance below 50% Wounds; best 400-coin early carry and S-tier defensive starter.'),
    ('A', 'Lieutenant Demetrian Titus', 'Chainsword', 'Corruption scales with equipped weapons and gains special Archaeotech at Level 13; high-ceiling endless scaler.'),
    ('A', 'Knight-Commander Pask', 'Battle Cannon', '350 base Wounds, +2 Save, +0.1 Toughness/level and crushes enemies while moving (-25% Move); strongest 40K tank for tight corridors.'),
    ('A', 'Malum Caedo', 'Chainsword', 'Free starter with +3% Strength per equipped weapon & passive and +1 Save; reliable across all 25-minute stages after v3.0.2 Chainsword buff.'),
    ('A', 'Brother Luca Amasius', 'Boltgun', '200-coin unlock with -20% Reload and +1 Save; smooth early ranged progression into Heavy Bolter.'),
    ('A', 'Canoness Aurora Veritas', 'Flamer', '+10% Sustain every 10 levels (max +30%); melts early and mid-game swarms cleanly with Heavy Flamer.'),
    ('A', 'Brother Vesparin', 'Narthecium', 'Free Update 1: +20 Wounds every 10 levels (max +100) and +1% Veterancy at low Wounds; top healing sustain for high-Corruption runs.'),
    ('A', 'Inquisitor Katarinya Greyfax', 'Condemnor Boltgun', 'Free Update 1: +25% damage vs Psykers (explode on death) and +5 Banish; strong crowd pull via Vortex Grenade.'),
    ('A', 'Chapter Master Marneus Calgar', 'Power Fist', '180 Wounds, +1 Save; Range & Strength scale from Chance–Corruption gap; mandatory base weapon for Norn Emissary (extra-Chainsword bug fixed v3.0.2).'),
    ('A', 'Captain Tor Garadon', 'Whirlwind Battery', 'Starts with S-tier Whirlwind Battery and gains temporary Attacks on levels containing 3 (3, 13, 23…); excels in late-wave screen clear.'),
    ('B', 'Trooper Bartosz Kozlowski', 'Lasgun', '+1 Redeployment every 15 levels (max 2) and +5% Veterancy per Follower; strong boss-beam evolution and follower-objective helper.'),
    ('B', 'Max Mahon', 'Combat Shotgun', '+1% Strength per level (fixed in Hotfix v3.0.2) and temporary Warded on level-up; solid mid-to-late brawler.'),
    ('B', 'Sergeant Furan', 'Storm Bolter', '+1% Skill/level above 50% Wounds or +1% Strength/level below 50% Wounds; flexible Assault Cannon user.'),
    ('B', "Chaplain Fo'Baran", 'Crozius Arcanum', '+5% Range and +0.1 Toughness per Follower, plus more Hellfire Ammo; starts with reliable S-tier Crozius Arcanum.'),
    ('B', 'Celestian Sacresant Aveline Aboyé', 'Spear of the Faithful', '+5% Range & Move per boss defeated and bonus damage vs Daemons; ramps steadily on boss-heavy maps.'),
    ('B', 'Black Templars Castellan', 'Boltgun', '+10% Skill per Follower; fast Abaddon Black Paint Pot unlock that rewards multi-follower squads.'),
    ('B', 'Commissar Sebastian Yarrick', 'Power Klaw', 'Consuming a Redeployment boosts Strength, Toughness & Corruption; essential for Ghazghkull Thraka counter runs (Bale Eye).'),
    ('B', 'The Legend of Catachan', 'Frag Grenade', 'Inflicts Battleshocked at critical Wounds and finds extra explosive pickups; solid mid-tier specialist once rescued on Imperial Bastion.'),
    ('C', 'K9 Mastiff', 'Mechanical Bite', 'Retaliates on hit and triggers Frenzied at critical Wounds; inconsistent starting weapon until Auroch Digital\'s planned 2027 K9 rework.'),
]

HEROES_AOS = [
    ('S', 'Celestant-Prime, Hammer of Sigmar', 'Ghal Maraz', 'Starts with super-evolved Ghal Maraz and boosts all stats for every 1,000 enemies defeated; undisputed #1 AoS endgame hero.'),
    ('S', 'Yndrasta, the Celestial Spear', 'Blade of the High Heavens', 'Deals +50% damage to bosses and gains +0.5% Sustain & Chance per level; premier AoS Extremis & Nagash boss slayer.'),
    ('S', 'Lord-Commander Bastian Carthalos', 'Uskavar the Sunderer', 'Starts with pre-evolved Skarbrand counter, +33% Strength, -20% Reload and 180 Wounds; dominant stage pusher and Necropolis carry.'),
    ('S', 'Neave Blacktalon', 'Tempest Axes', 'Free starter with +20% Move and +10% Range every 5 levels (max +30%); best first-hour AoS hero and effortless Whirlwind Axes kiter.'),
    ('S', 'Hendrick, the Silver Wolf', 'Cyclone Sword', 'Starts with S-tier Cyclone Sword, gains +5% Aura every 5 levels (max +30%) and Warded on new Followers; huge XP pickup & clear speed.'),
    ('A', 'Sharynn Azurwrath', 'Grandblade', 'Starts with S-tier Grandblade and gains Strength & Reload at critically low Wounds; shreds dense waves once evolved to Celestial Greatsword.'),
    ('A', 'Lorai, Child of the Abyss', 'Nebulous Sea-Fog', '+5% Chance every 5 levels (max +30%) and extra Endless Spells; shines in multi-evolution and Endless War runs.'),
    ('A', 'Kyrae', 'Heartseeker Bow', 'Free Update 1: consuming Blood Drops triggers Berserk; rewards stationary critical-bleed bursts with Blood Arrows.'),
    ('A', 'Lugash', 'War-Iron', 'Free Update 1: Ur-Gold Runes add +1% random stat (up to +20% each) and 10% Wounds triggers 10s Berserk (+100% Skill, -50% Reload).'),
    ('A', 'Maleneth Witchblade', 'Poisoned Throwing Knives', '+5% Move, Strength & Sustain per boss defeated; easy Leadbelcher Paint Pot unlock with strong Bladed Vortex scaling.'),
    ('A', 'Armand Callis', 'Brace of Pistols', 'Starts with S-tier Brace of Pistols, +5% Reload every 10 levels (max +15%) and +2 Attacks with exactly 1 Follower.'),
    ('A', 'Gotrek Gurnisson', 'Fyrestorm Greataxe', 'Gains +1 Redeployment at kill milestones with Berserk on redeploy; durable Trugg counter and Runelord Brass Paint Pot pick.'),
    ('A', 'Hanniver Toll', 'Flintlock Pistols', '+5% Sustain every 5 levels (max +30%) and +10% boss damage; smooth Vizzik Skour counter hero.'),
    ('B', 'Rostus Oxenhammer', 'Stormcharged Warhammer', '+10 Max Wounds per 1,000 kills; key unlock path to evolve Stormcharged Warhammer (Skarbrand counter & Bastian unlock).'),
    ('B', 'Ulgromthier', 'Brazier Staff', 'Random stat buff per 100 Coins collected and extra Ur-Gold runes; fun AoS economy scaler.'),
    ('B', 'Major Docheval', 'Long-Fusil', 'Strength scales dynamically with Save stat; strong armored-sniper niche once morphed from Juntar Bernskyn via Amberbone.'),
    ('B', 'Shakana Goldenblade', 'Boltstorm Pistol', '+5% Skill every 10 levels (max +30%) and +5% Veterancy per equipped weapon; solid fast-leveling ranged pick.'),
    ('B', 'Mistress Verentia', 'Twin-Tailed Cat', '+5% Move, Wounds & Skill per starting-weapon level-up; scales nicely if you prioritize early Twin-Tailed Cat ranks.'),
    ('B', 'Lyssa Revenya', 'Rope & Grapnel', 'Chance & Move bonuses during high on-screen enemy density; thrives in late swarms but needs strong secondary weapons.'),
    ('C', 'Juntar Bernskyn', 'Fusil-Cannon', '+1 Save & +10% Reload while standing still; mainly used to collect Amberbone and morph into Major Docheval.'),
    ('C', 'Valius, the Keeper Aqshian', 'Mystical Ward', '+5% Strength/Reload/Range/Move every 10 levels with Corruption scaling (Paint Pot count fixed v3.0.2), but starts with D-tier Mystical Ward.'),
]


# ---------------------------------------------------------------------------
# 1. UPDATE /warhammer-survivors/tier-list/ (preserve TDK/H1/canonical)
# ---------------------------------------------------------------------------
def update_tier_list():
    path = ROOT / 'warhammer-survivors/tier-list/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="heroes-40k"' in html:
        return

    # 1a. Update answer box to cover both weapons & hero/champion tier list explicitly
    old_ans = (
        '<div class="answer"><p><strong>In 40K, prioritize Shield of Faith, Whirlwind Battery, Lasgun (Meltagun) and Flamer; '
        'in Age of Sigmar, prioritize Grandblade, Cyclone Sword, Tempest Axes and Stormcharged Warhammer.</strong> '
        'For champions, start with <strong>Sister Superior Amalia Novena</strong> (40K) or <strong>Neave Blacktalon</strong> (AoS), '
        'then move to <strong>Celestant-Prime</strong> and <strong>Daedalosus</strong> for late-game clears.</p></div>'
    )
    new_ans = (
        '<div class="answer"><p><strong>Best heroes (S-tier): High Abbess Morvenn Vahl, Saint Celestine, Daedalosus, Mephiston and Amalia Novena in 40K; '
        'Celestant-Prime, Yndrasta, Bastian Carthalos, Neave Blacktalon and Hendrick in Age of Sigmar.</strong> '
        'For weapons, prioritize <strong>Shield of Faith, Whirlwind Battery, Lasgun and Flamer</strong> (40K) or '
        '<strong>Grandblade, Cyclone Sword, Tempest Axes and Stormcharged Warhammer</strong> (AoS).</p></div>'
    )
    html = must_replace(html, old_ans, new_ans, 'tier-list: answer box')

    # 1b. Fix Codex Astartes (max) in 40K weapons table
    html = must_replace(
        html,
        '<td><strong>Power Fist</strong></td><td>Gauntlets of Ultramar</td><td>Codex Astartes</td>',
        '<td><strong>Power Fist</strong></td><td>Gauntlets of Ultramar</td><td>Codex Astartes (max)</td>',
        'tier-list: codex astartes max',
    )

    # 1c. Replace #champions section with full 44-hero S/A/B/C Community-Reported Hero Tier List (23 40K + 21 AoS)
    goal_rows = ''.join(
        f'<tr><td><strong>{escape(g)}</strong></td><td>{escape(picks)}</td><td>{escape(why)}</td></tr>'
        for g, picks, why in HERO_GOALS
    )
    rows_40k = ''.join(
        f'<tr><td>{hbadge(t)}</td><td><strong>{escape(name)}</strong></td><td>{escape(weap)}</td><td>{escape(role)}</td></tr>'
        for t, name, weap, role in HEROES_40K
    )
    rows_aos = ''.join(
        f'<tr><td>{hbadge(t)}</td><td><strong>{escape(name)}</strong></td><td>{escape(weap)}</td><td>{escape(role)}</td></tr>'
        for t, name, weap, role in HEROES_AOS
    )

    new_champions_sec = (
        '<section id="champions"><h2>Warhammer Survivors hero &amp; champion tier list (all 44 heroes)</h2>'
        f'<p class="wh-callout"><strong>Patch {VERSION} · Community-Reported Rankings:</strong> Ranked for standard 25-minute clears, '
        'Extremis boss counter utility, survivability and late-game scaling across all <strong>44 playable heroes</strong> '
        '(23 Warhammer 40,000 + 21 Age of Sigmar, including Free Update 1). Heroes cannot cross between universes, but any hero can pick up '
        'weapons unlocked by other champions in the same universe—so passive scaling and survivability decide top tiers.</p>'
        '<h3>Quick hero picks by goal</h3>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Best Warhammer Survivors heroes by goal, scroll horizontally">'
        f'<table><thead><tr><th>Goal</th><th>Best heroes</th><th>Why they win</th></tr></thead><tbody>{goal_rows}</tbody></table></div>'
        '<figure><img src="/assets/warhammer-survivors/catachan/character-select.webp" width="975" height="485" '
        'alt="Warhammer Survivors champion selection screen showing stats and passive traits" loading="lazy" decoding="async"></figure>'
        '</section>'
        '<section id="heroes-40k"><h2>Warhammer 40,000 hero tier list (23 champions)</h2>'
        '<p>Start with <strong>Sister Superior Amalia Novena</strong> (400 coins) or <strong>Brother Luca Amasius</strong> (200 coins) while funding '
        '<a href="/warhammer-survivors/enhancements/">Enhancements</a>, then transition into <strong>Saint Celestine</strong>, '
        '<strong>Daedalosus</strong>, <strong>Mephiston</strong> and <strong>High Abbess Morvenn Vahl</strong>. '
        '<em>Note:</em> Secret merchant hero <strong>Balphamus Vaulk</strong> (Reliquary, unlocked after activating all 6 Astropathic Relays) '
        'functions as a bonus utility specialist outside the 23 core 40K combat champions.</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer 40,000 all 23 heroes tier list, scroll horizontally">'
        f'<table><thead><tr><th>Community Tier</th><th>Hero / Champion</th><th>Starting weapon</th><th>Passive trait &amp; role</th></tr></thead><tbody>{rows_40k}</tbody></table></div>'
        '</section>'
        '<section id="heroes-aos"><h2>Age of Sigmar hero tier list (21 champions)</h2>'
        '<p><strong>Neave Blacktalon</strong> carries early Age of Sigmar runs straight out of the box. Once you evolve '
        '<em>Stormcharged Warhammer</em> and defeat the three AoS Extremis bosses, <strong>Celestant-Prime</strong>, '
        '<strong>Yndrasta</strong> and <strong>Lord-Commander Bastian Carthalos</strong> dominate every late-game stage.</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Age of Sigmar all 21 heroes tier list, scroll horizontally">'
        f'<table><thead><tr><th>Community Tier</th><th>Hero / Champion</th><th>Starting weapon</th><th>Passive trait &amp; role</th></tr></thead><tbody>{rows_aos}</tbody></table></div>'
        '<p>Need exact rescue locations, Paint Pots or objective unlocks for all 44 heroes? Open the '
        '<a href="/warhammer-survivors/characters/">all champions &amp; unlocks guide →</a>.</p>'
        '</section>'
    )
    html = must_sub(
        r'<section id="champions">.*?</section>',
        lambda _m: new_champions_sec,
        html,
        'tier-list: champions to 44-hero tier list',
        flags=re.S,
    )

    # 1d. Add visible FAQ section right before related-tasks / Back to top
    faq_sec = (
        '<section id="faq"><h2>Warhammer Survivors hero &amp; weapon tier list FAQ</h2><div class="wh-faq-list">'
        '<details><summary>Who is the strongest hero in Warhammer Survivors right now?</summary>'
        '<p>In Age of Sigmar, Celestant-Prime, Hammer of Sigmar leads the roster because he starts with the super-evolved Ghal Maraz and scales all stats every 1,000 kills, while Yndrasta (+50% boss damage) is the premier boss slayer. In Warhammer 40,000, High Abbess Morvenn Vahl, Saint Celestine, Daedalosus and Chief Librarian Mephiston sit at the top of S-tier.</p></details>'
        '<details><summary>Which starter heroes should beginners unlock first?</summary>'
        '<p>Buy Sister Superior Amalia Novena (400 coins) first in Warhammer 40,000 for Shield of Faith and +10% Range every 10 levels, or Brother Luca Amasius (200 coins) for -20% Reload and Heavy Bolter clears. In Age of Sigmar, stick with free default starter Neave Blacktalon (+20% Move and Tempest Axes) until you unlock Hendrick or Sharynn Azurwrath.</p></details>'
        '<details><summary>Where do the four Free Update 1 heroes rank on the tier list?</summary>'
        '<p>All four Free Update 1 champions (Brother Vesparin, Inquisitor Greyfax, Kyrae and Lugash) land solidly in A-tier as of Hotfix v3.0.2. Brother Vesparin excels at high-Corruption survival with Narthecium healing, Greyfax brings crowd control with Vortex Grenade, and Kyrae and Lugash add strong burst and vertical lane clear in Age of Sigmar.</p></details>'
        '<details><summary>Do starting weapons lock a hero into one build?</summary>'
        '<p>No. Any hero in Warhammer 40,000 or Age of Sigmar can roll other unlocked weapons from that same universe during a run. A hero&#x27;s tier rating therefore depends mostly on passive scaling, movement speed, redeployments and whether their starting weapon doubles as a 25:00 Extremis boss counter.</p></details>'
        '</div></section>'
    )
    html = must_replace(
        html,
        '<p><a href="#guide">Back to top',
        faq_sec + '<p><a href="#guide">Back to top',
        'tier-list: faq section',
    )

    # 1e. Inject CSS, update TOC and byline date
    if '.t-b{' not in html:
        html = must_replace(html, '</head>', TIER_EXTRA_CSS + '</head>', 'tier-list: extra css')

    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page">'
        '<a href="#weapons-40k">40K weapon tiers</a>'
        '<a href="#weapons-aos">AoS weapon tiers</a>'
        '<a href="#champions">Hero tier overview</a>'
        '<a href="#heroes-40k">40K heroes (23)</a>'
        '<a href="#heroes-aos">AoS heroes (21)</a>'
        '<a href="#avoid">Traps to avoid</a>'
        '<a href="#faq">Tier list FAQ</a>'
        '</nav>',
        html,
        'tier-list: toc update',
        flags=re.S,
    )
    html = must_sub(
        r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+',
        f'Updated {UPDATED} · {VERSION}',
        html,
        'tier-list: byline date',
    )
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# 2. CREATE /warhammer-survivors/de/bosse-besiegen/ (Native German F+C+E)
# ---------------------------------------------------------------------------
DE_EXTREMIS_ROWS = [
    ('Norn Emissary', 'Tyraniden-Extremis', '40K', 'Imperial Bastion, Death World Invasion, Desert Wasteland',
     'Gauntlets of Ultramar', 'Power Fist (St. 8) + Codex Astartes (MAX St. 6)', 'Stufe × 500 (min. 10.000)'),
    ('Great Unclean One', 'Großer Verpester', '40K', 'Gallowdark, Imperial Shipyard',
     'Weapon of the Matriarch', 'Ardent Blade (St. 8) + Tactical Rock (MAX)', 'Stufe × 700 (min. 10.000)'),
    ('Ghazghkull Thraka', 'Ork-Waaaghboss', '40K', 'Ork Stronghold',
     'Bale Eye', 'Power Klaw (St. 8) + Da Lucky Stikk (MAX)', 'Stufe × 500 (min. 10.000)'),
    ('Vizzik Skour', 'Prophet der Gehörnten Ratte', 'AoS', 'The Great Parch, Under-Empire, The Twin-Tailed City',
     'Anti-Wizard Flintlock', 'Flintlock Pistols (St. 8) + Ardcoat (St. 1+)', 'Stufe × 650 (min. 10.000)'),
    ('Skarbrand', 'Blutdämon des Khorne', 'AoS', 'Bloodwind Spoil, The Twin-Tailed City',
     'Uskavar the Sunderer', 'Stormcharged Warhammer (St. 8) + Tactical Rock (MAX)', 'Stufe × 300 (min. 10.000)'),
    ('Trugg the Troggoth King', 'Troggoth-König', 'AoS', 'Skrappa Spill, Gnarlwood',
     'Zangrom-Thaz', "Fyrestorm Greataxe (St. 8) + Kragg Blackhammer's Master Rune (St. 1+)", 'Stufe × 230 (min. 10.000)'),
]


def de_bosse_body():
    rows = ''.join(
        f'<tr><td><strong>{escape(en)}</strong><br><small>{escape(de_sub)}</small>'
        f'<span class="wh-tag {"wh-40k" if u == "40K" else "wh-aos"}">{u}</span></td>'
        f'<td>{escape(st)}</td>'
        f'<td><strong>{escape(evo)}</strong><br><small>{escape(rec)}</small></td>'
        f'<td>{escape(hp)}</td></tr>'
        for en, de_sub, u, st, evo, rec, hp in DE_EXTREMIS_ROWS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · BOSS-GUIDE (DEUTSCH)</p>
<h1>Warhammer Survivors: Bosse besiegen – alle 6 Extremis-Bosse, Schwächen &amp; Konter</h1>
<div class="answer"><p><strong>Jeder 25:00-Extremis-Boss nimmt ausschließlich Schaden durch eine einzige, fest vorgeschriebene Konter-Waffen-Evolution.</strong> Ohne diese exakte Evolution sinkt seine Lebensleiste nicht: Bereite die passende Konter-Waffe aus der Tabelle vor und deaktiviere vor dem Start <em>Endless War</em> sowie <em>Fast Attack</em>.</p></div>
<p class="byline">Megabonk.org · Aktualisiert 26. Dezember 2026 · Hotfix v3.0.2 (Steam)</p></header>
<nav class="toc" aria-label="Auf dieser Seite"><a href="#tabelle">Alle 6 Extremis-Bosse</a><a href="#schwaechen">Schwächen &amp; 4 Schritte</a><a href="#taktiken">Taktik pro Boss</a><a href="#endbosse">Mortarion &amp; Nagash</a><a href="#majoris">15:00-Majoris-Bosse</a><a href="#faq">Häufige Fragen</a></nav>
<div class="article-layout"><article class="prose">
<section id="tabelle"><h2>Alle 6 Extremis-Bosse und ihre Pflicht-Konter-Evolutionen</h2>
<p>Karten-, Waffen- und Passiv-Namen stehen im englischen Original, damit du sie im Spielmenü direkt wiederfindest (alle 43 Rezepte: <a href="/warhammer-survivors/evolutions/#combos">Waffen-Evolutionen &amp; Kombos</a> · <a href="/warhammer-survivors/bosses/">English bosses guide</a> · <a href="/warhammer-survivors/ru/extremis-bosses/">Русский гайд</a> · <a href="/warhammer-survivors/es/jefes-extremis/">Guía en español</a>).</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Alle 6 Extremis-Bosse in Warhammer Survivors, horizontal scrollbar"><table><thead><tr><th>Extremis-Boss</th><th>Karten</th><th>Pflicht-Konter-Evolution</th><th>HP-Formel</th></tr></thead><tbody>{rows}</tbody></table></div>
<figure><img src="{A}bosses/norn-emissary-fight.webp" width="1001" height="626" alt="Kampf gegen den Extremis-Boss Norn Emissary bei Minute 25:30 in Warhammer Survivors mit sichtbarer Boss-Lebensleiste am unteren Bildschirmrand" loading="eager" decoding="async"></figure>
</section>
<section id="schwaechen"><h2>Boss-Schwächen, Immunitäten &amp; Ablauf in 4 Schritten</h2>
<p>In <em>Warhammer Survivors</em> besitzen Gegner aus <strong>Warhammer 40,000</strong> keine regulären Elementar-Schwächen – die einzige echte Schwachstelle jedes 25:00-Extremis-Bosses ist seine <strong>vorgeschriebene Konter-Evolution</strong>. In <strong>Age of Sigmar</strong> ist <strong>Skarbrand</strong> zusätzlich <strong>schwach gegen Frost-, Null- und Holy-Schaden</strong>, aber immun gegen Verbrennung (<em>Burning</em>), Gift (<em>Poison</em>) und Betäubung (<em>Stun</em>).</p>
<ol>
<li><strong>Champion mit der Basiswaffe freischalten:</strong> Rette <em>Marneus Calgar</em> (Power Fist), <em>Saint Celestine</em> (Ardent Blade), <em>Commissar Yarrick</em> (Power Klaw), <em>Hanniver Toll</em> (Flintlock Pistols), <em>Rostus Oxenhammer</em> (Stormcharged Warhammer) oder <em>Gotrek Gurnisson</em> (Fyrestorm Greataxe). Alle 44 Freischaltungen: <a href="/warhammer-survivors/characters/">Champions-Guide</a> (für Catachan auf Deutsch: <a href="/warhammer-survivors/de/legende-von-catachan/">Die Legende von Catachan</a>).</li>
<li><strong>Konter-Evolution vor Minute 25:00 abschließen:</strong> Bringe die Basiswaffe auf Maximalstufe, halte das passende Passiv-Item und öffne eine Elite- oder Mini-Boss-Truhe. <strong>Wichtige Ausnahme:</strong> <strong>Codex Astartes</strong> (Stufe 6 MAX), <strong>Tactical Rock</strong> (MAX) und <strong>Da Lucky Stikk</strong> (MAX) müssen auf <strong>Maximalstufe</strong> sein, bevor die Truhe die Evolution auslöst; bei <em>Ardcoat</em> und <em>Kragg Blackhammer&#x27;s Master Rune</em> genügt Stufe 1.</li>
<li><strong>Modus-Fallen ausschalten:</strong> <strong>Endless War</strong> entfernt den Endboss komplett, und <strong>Fast Attack</strong> verdoppelt die Missionsuhr, sodass dir Zeit zum Entwickeln fehlt. Schalte beide Modifikatoren aus.</li>
<li><strong>Siegprämie kassieren:</strong> Jeder besiegte Extremis-Boss bringt 500 Münzen. Besiegst du alle drei Extremis-Bosse eines Universums, öffnet sich die geheime Endkarte: <strong>Perils of the Warp</strong> (40K) oder <strong>Necropolis</strong> (Age of Sigmar).</li>
</ol>
</section>
<section id="taktiken"><h2>Einzeltaktik &amp; Vorbereitung für jeden Extremis-Boss</h2>
<ul>
<li><strong>Norn Emissary (Imperiale Bastion / Death World Invasion):</strong> Immun gegen <em>Stun</em>, <em>Vulnerable</em> und Soforttod (<em>Instant Kill</em>). Sammle das versteckte Passiv <em>Codex Astartes</em> auf <em>Death World Invasion</em> mithilfe des <em>Auspex</em>-Relikts und maximiere es auf Stufe 6; ziehe weite Kreise fernab der Wände.</li>
<li><strong>Great Unclean One (Gallowdark / Imperial Shipyard):</strong> Höchster Lebenspunkte-Pool aller sechs Bosse (Stufe × 700). Maximiere <em>Tactical Rock</em> frühzeitig, damit <em>Weapon of the Matriarch</em> pünktlich vor 25:00 fertig ist.</li>
<li><strong>Ghazghkull Thraka (Ork Stronghold):</strong> Rette <em>Commissar Yarrick</em> oben links auf <em>Ork Stronghold</em> und schalte <em>Da Lucky Stikk</em> über Makari (mit <em>Auspex</em>) frei; Passiv zwingend maximieren.</li>
<li><strong>Vizzik Skour (The Great Parch / Under-Empire):</strong> Immun gegen <em>Stun</em> und Soforttod. Rette <em>Hanniver Toll</em> auf <em>The Great Parch</em>; <em>Ardcoat</em> reicht auf Stufe 1 für <em>Anti-Wizard Flintlock</em>.</li>
<li><strong>Skarbrand (Bloodwind Spoil / Twin-Tailed City):</strong> Immun gegen <em>Burning</em>, <em>Poison</em> und <em>Stun</em>, aber <strong>anfällig für Frost, Null und Holy</strong>. Verzichte auf Feuer-/Gift-Builds und maximiere <em>Tactical Rock</em> für <em>Uskavar the Sunderer</em>.</li>
<li><strong>Trugg the Troggoth King (Skrappa Spill / Gnarlwood):</strong> Niedrigste HP (Stufe × 230), doch sein Keulenschlag deckt einen großen Warnkreis mit starkem Rückstoß ab – weiche rechtzeitig aus dem markierten Kreis aus.</li>
</ul>
</section>
<section id="endbosse"><h2>Geheime Endbosse besiegen: Mortarion &amp; Nagash</h2>
<ul>
<li><strong>Mortarion (Perils of the Warp, 40K):</strong> Freigeschaltet nach dem Sieg über alle drei 40K-Extremis-Bosse. <strong>Sonderregel: Waffen-Evolutionen sind deaktiviert</strong> und die Boss-Leiste startet ab Stufe 20. Nimm <em>Saint Celestine</em> (hohes Tempo + zusätzliche Redeployments) mit zuverlässigen Basiswaffen wie <em>Flamer, Lasgun, Chainsword, Nuln Oil</em> plus <em>Sabaton</em> und laufe in einer ruhigen vertikalen Linie nach unten statt im Zickzack. Belohnung: <strong>Standard of the Emperor Ascendant</strong> (<em>Purity Mode</em>).</li>
<li><strong>Nagash (Necropolis, Age of Sigmar):</strong> 3-Phasen-Kampf nach allen drei AoS-Extremis-Bossen. In Phase 1 füllst du an den Skelettwellen deine Waffen- und Passiv-Slots (z. B. <em>Bastian Carthalos</em> mit entwickeltem Stormcharged Warhammer); in Phase 2 weichst du den Knochenhänden aus; in Phase 3 <strong>brich die Runde beim geskripteten Todesstrahl nicht ab</strong>, da Stormcast-Verstärkung dich sofort wiederbelebt. Belohnung: <strong>Oathstone</strong> (<em>Purity Mode</em>) und das Passiv <strong>Null Pendant</strong>.</li>
</ul>
<p>Hotfix v3.0.2 hat den 30-Minuten-Softlock auf <em>Perils of the Warp</em> behoben und HP bei <em>Beast of Nurgle</em> sowie <em>Malevolent Moon</em> gesenkt; ein eigenes Mortarion-Rebalance folgt 2027 (<a href="/warhammer-survivors/updates/">Patch-Notes &amp; Roadmap</a> · <a href="{STEAM_URL}" target="_blank" rel="noopener noreferrer">Steam-Seite ↗</a>).</p>
</section>
<section id="majoris"><h2>Unterschied zu 15:00-Majoris-Bossen &amp; Geheimcodes</h2>
<p><strong>Majoris-Bosse</strong> (wie <em>Carnifex</em> auf Imperial Bastion oder <em>Plague Furnace</em> in Age of Sigmar) erscheinen bereits bei <strong>Minute 15:00</strong>, brauchen <strong>keine spezielle Konter-Evolution</strong> und schalten den Modus <em>&#x27;Eavy Metal</em> frei. Wenn du einen Majoris-Boss auf <strong>Stufe 20 oder niedriger</strong> für die Tarot-Karte <em>XIV — The Young Warrior</em> besiegen willst, nutze unseren <a href="/warhammer-survivors/majoris-boss/">Majoris-Boss-Guide (Stufe 20)</a>. Alle 137 deutschen Geheimcodes findest du im <a href="/warhammer-survivors/de/geheimnisse/">Geheimnisse-Guide (Deutsch)</a>.</p>
</section>
<section id="faq"><h2>Häufige Fragen zum Besiegen von Bossen in Warhammer Survivors</h2>
<div class="wh-faq-list">
<details><summary>Warum nimmt der Boss bei Minute 25 keinen Schaden?</summary><p>Alle sechs Extremis-Bosse bei Minute 25:00 sind immun gegen normalen Schaden und können nur durch ihre fest zugeordnete Konter-Evolution verwundet werden (zum Beispiel Gauntlets of Ultramar gegen Norn Emissary oder Bale Eye gegen Ghazghkull Thraka).</p></details>
<details><summary>Welche Passiv-Items müssen für Boss-Evolutionen auf Maximalstufe sein?</summary><p>Vier der sechs Extremis-Konter verlangen ein maximiertes Passiv vor dem Öffnen der Evolutions-Truhe: Codex Astartes (Gauntlets of Ultramar), Tactical Rock (Weapon of the Matriarch und Uskavar the Sunderer) sowie Da Lucky Stikk (Bale Eye). Ardcoat und Kragg Blackhammer&#x27;s Master Rune genügen auf Stufe 1.</p></details>
<details><summary>Wie besiegt man Mortarion auf Perils of the Warp ohne Waffen-Evolutionen?</summary><p>Weil Waffen-Evolutionen gegen Mortarion gesperrt sind, setze auf mobile Basiswaffen (Flamer, Lasgun, Chainsword, Nuln Oil), maximiere Sabaton für Bewegungstempo, wähle Saint Celestine für extra Redeployments und kite in einer geraden vertikalen Linie.</p></details>
<details><summary>Brauchen 15:00-Majoris-Bosse ebenfalls eine Konter-Waffe?</summary><p>Nein. Majoris-Bosse bei Minute 15:00 (etwa Carnifex oder Plague Furnace) nehmen Schaden von jeder normalen oder entwickelten Waffe und skalieren ihre Lebenspunkte mit deiner aktuellen Charakterstufe.</p></details>
</div></section>
<p><a href="#guide">Nach oben ↑</a></p></article></div>'''


def build_de_bosse_besiegen():
    template = (ROOT / 'warhammer-survivors/tips/index.html').read_text(encoding='utf8')
    head0, rest = template.split('<main id="main"', 1)
    footer = '<footer' + rest.split('<footer', 1)[1]

    slug = 'de/bosse-besiegen'
    route = f'/warhammer-survivors/{slug}/'
    title = 'Warhammer Survivors: Bosse besiegen (Extremis & Schwächen)'
    desc = 'Alle 6 Extremis-Bosse in Warhammer Survivors besiegen: Pflicht-Konter-Evolutionen, Schwächen, HP-Formeln, Mortarion, Nagash und 15:00-Majoris-Bosse.'
    og_rel = 'bosses/norn-emissary-fight.webp'

    head = re.sub(r'<html lang="[^"]+"', '<html lang="de"', head0, count=1)
    head = re.sub(r'<title>.*?</title>', f'<title>{escape(title)}</title>', head, count=1)
    head = re.sub(
        r'(<meta name="description" content=")[^"]*',
        lambda m: m[1] + escape(desc, quote=True),
        head,
        count=1,
    )
    for prop, val in (
        ('title', title),
        ('description', desc),
        ('url', 'https://megabonk.org' + route),
        ('image', 'https://megabonk.org' + A + og_rel),
    ):
        head = re.sub(
            r'(<meta property="og:' + prop + r'" content=")[^"]*',
            lambda m, v=val: m[1] + escape(v, quote=True),
            head,
            count=1,
        )
    head = re.sub(
        r'(<link rel="canonical" href=")[^"]*',
        lambda m: m[1] + 'https://megabonk.org' + route,
        head,
        count=1,
    )
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', '', head, flags=re.S)
    head = re.sub(
        r'<script defer src="/assets/yt-embed\.js(?:\?[^"]*)?"></script>|<link rel="stylesheet" href="/assets/yt-embed\.css[^"]*">\n?',
        '',
        head,
    )
    head = must_replace(head, '</head>', DE_FAQ_CSS + '</head>', 'de/bosse-besiegen: extra css')
    head = re.sub(
        r'<body[^>]*>',
        '<body data-v321="1" data-format="database" class="guide-layout wh-theme wh-guide">',
        head,
        count=1,
    )
    path = ROOT / 'warhammer-survivors' / slug / 'index.html'
    path.parent.mkdir(parents=True, exist_ok=True)
    out = head + '<main id="main" class="wrap">' + de_bosse_body() + '</main>' + footer
    out = '\n'.join(line.rstrip() for line in out.splitlines())
    write_html(path, out, encoding='utf8')


# ---------------------------------------------------------------------------
# 3. Add German reciprocal body links on EN, RU & ES boss guides (preserve TDK)
# ---------------------------------------------------------------------------
def update_boss_lang_links():
    # EN /bosses/
    p_en = ROOT / 'warhammer-survivors/bosses/index.html'
    h_en = p_en.read_text(encoding='utf8')
    if 'Deutsch: Bosse besiegen' not in h_en:
        h_en = must_replace(
            h_en,
            '<a href="/warhammer-survivors/es/jefes-extremis/">Español: los 6 Jefes Extremis, debilidades y combinaciones →</a></p>',
            '<a href="/warhammer-survivors/es/jefes-extremis/">Español: los 6 Jefes Extremis, debilidades y combinaciones →</a> · '
            '<a href="/warhammer-survivors/de/bosse-besiegen/">Deutsch: Bosse besiegen (alle 6 Extremis-Bosse &amp; Konter) →</a></p>',
            'bosses: german language link',
        )
        h_en = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', h_en, 'bosses: byline date')
        write_html(p_en, h_en, encoding='utf8')

    # RU /ru/extremis-bosses/
    p_ru = ROOT / 'warhammer-survivors/ru/extremis-bosses/index.html'
    h_ru = p_ru.read_text(encoding='utf8')
    if 'Deutsch: Bosse besiegen' not in h_ru:
        h_ru = must_replace(
            h_ru,
            '<a href="/warhammer-survivors/es/jefes-extremis/">Español: Jefes Extremis</a>).</p>',
            '<a href="/warhammer-survivors/es/jefes-extremis/">Español: Jefes Extremis</a> · '
            '<a href="/warhammer-survivors/de/bosse-besiegen/">Deutsch: Bosse besiegen</a>).</p>',
            'ru/extremis-bosses: german language link',
        )
        h_ru = must_replace(h_ru, 'Обновлено 25 декабря 2026', 'Обновлено 26 декабря 2026', 'ru/extremis-bosses: byline date')
        write_html(p_ru, h_ru, encoding='utf8')

    # ES /es/jefes-extremis/
    p_es = ROOT / 'warhammer-survivors/es/jefes-extremis/index.html'
    h_es = p_es.read_text(encoding='utf8')
    if 'Deutsch: Bosse besiegen' not in h_es:
        h_es = must_replace(
            h_es,
            '<a href="/warhammer-survivors/ru/extremis-bosses/">Русский гайд</a>).</p>',
            '<a href="/warhammer-survivors/ru/extremis-bosses/">Русский гайд</a> · '
            '<a href="/warhammer-survivors/de/bosse-besiegen/">Deutsch: Bosse besiegen</a>).</p>',
            'es/jefes-extremis: german language link',
        )
        h_es = must_replace(h_es, 'Actualizado 25 de diciembre de 2026', 'Actualizado 26 de diciembre de 2026', 'es/jefes-extremis: byline date')
        write_html(p_es, h_es, encoding='utf8')


def build():
    update_tier_list()
    build_de_bosse_besiegen()
    update_boss_lang_links()


if __name__ == '__main__':
    build()
