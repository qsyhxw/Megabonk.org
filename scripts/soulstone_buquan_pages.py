"""Soulstone Survivors 补全页面（2026-12-04）：Tier List、Characters、Runes、Titan Hunt、Portals、Artifact Power、Necromancer Build、Monkey King Build。"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/soulstone-survivors/'
ICONS = '/assets/soulstone-survivors/icons/'
UPDATED = '4 December 2026'


def _load(name):
    return json.loads((ROOT / 'data' / name).read_text(encoding='utf-8'))


def icon_img(fname, alt='', size=40, cls=''):
    manifest = _load('soulstone-icons-manifest.json')
    if fname not in manifest:
        return ''
    c = f' class="{cls}"' if cls else ''
    return f'<img src="{ICONS}{fname}" width="{size}" height="{size}" alt="{escape(alt, quote=True)}" loading="lazy"{c}>'


def chip(fname, label, sub=''):
    img = icon_img(fname, label, 32)
    extra = f' <small>{escape(sub)}</small>' if sub else ''
    return f'<span class="icon-chip">{img}<strong>{escape(label)}</strong>{extra}</span>'


def comp_card(fname, title, desc):
    img = icon_img(fname, title, 44)
    return f'<div class="component-card">{img}<div><h3>{escape(title)}</h3><p>{desc}</p></div></div>'


def table(head, rows, tbody_id=''):
    tid = f' id="{tbody_id}"' if tbody_id else ''
    ths = ''.join(f'<th scope="col">{x}</th>' for x in head)
    trs = []
    for row in rows:
        if isinstance(row, dict):
            attrs = ' '.join(f'data-{k}="{escape(str(v), quote=True)}"' for k, v in row.get('attrs', {}).items())
            tds = ''.join(f'<td>{c}</td>' for c in row['cells'])
            trs.append(f'<tr {attrs}>{tds}</tr>')
        else:
            tds = ''.join(f'<td>{c}</td>' for c in row)
            trs.append(f'<tr>{tds}</tr>')
    return (
        '<div class="table-wrap" role="region" aria-label="Data table; scroll horizontally" tabindex="0">'
        f'<table><thead><tr>{ths}</tr></thead><tbody{tid}>{"".join(trs)}</tbody></table></div>'
    )


def toc(items):
    links = ''.join(f'<a href="#{aid}">{escape(lbl)}</a>' for aid, lbl in items)
    return f'<aside class="toc" aria-label="On this page"><strong>On this page</strong>{links}</aside>'


def page_wrap(h1, meta, lead_html, sections, toc_items=None):
    t_html = toc(toc_items) if toc_items and len(toc_items) >= 4 else ''
    sec_html = ''.join(f'<section id="{sid}"><h2>{stitle}</h2>{scontent}</section>' for sid, stitle, scontent in sections)
    return (
        f'<header class="article-head" id="guide"><span class="tag">Soulstone Survivors guide</span>'
        f'<h1>{h1}</h1><p class="meta">Megabonk.org · Updated {UPDATED} · Patch 1.0+</p>'
        f'{lead_html}</header>'
        f'<div class="article-layout">{t_html}<article class="prose">{sec_html}</article></div>'
    )


# ---------------------------------------------------------------------------
# 1. F3 Tier List (/soulstone-survivors/tier-list/)
# ---------------------------------------------------------------------------
TIER_DATA = [
    ('S', 'tier-s', 'S-Tier — Meta Dominators', [
        ('arcane-weaver', 'The Arcane Weaver', 'Top beam and multicast scaler; melts High-Curse bosses with Arcane Beam, Arcane Orb and fast cast speed.'),
        ('elementalist', 'The Elementalist', 'Unmatched elemental beam chaining across Ice, Fire, Electric and Earth for fast Overlord and Titan Hunt clears.'),
        ('pyromancer', 'The Pyromancer', 'High base damage and area bonuses make Burn and Fire/Chaos status stacks clear whole arenas effortlessly.'),
        ('spellblade', 'The Spellblade', 'Tanky melee-mage hybrid with high health, armor and Arcane/Fire/Ice access that scales safely into deep cycles.'),
        ('death-knight', 'The Death Knight', 'Cannot dash, but stun immunity, +90% movement speed and massive Doom/Shadow scaling carry high-curse runs.'),
        ('blacksmith', 'The Blacksmith', 'Endgame reward unlocked after maxing the Skill Tree; huge base stat bonuses (+75% damage, +60% crit, +50% cast speed).'),
    ]),
    ('A', 'tier-a', 'A-Tier — Reliable High-Curse & Titan Hunt Picks', [
        ('barbarian', 'The Barbarian', 'Starter melee powerhouse; Bladestorm, Ground Slam and Bleed or Holy routes clear Red Portals with low setup friction.'),
        ('necromancer', 'The Necromancer', '+20% Multicast and +15% Cast Frequency drive Chaos/Summon and Arcane Beam builds with strong boss safety.'),
        ('monkey-king', 'The Monkey King', '+25% Area and Bomb/Earth/Slam synergies scale into explosive Bleed-to-Poison clears in Titan Hunt.'),
        ('paladin', 'The Paladin', 'High armor, healing bonus and Holy/Electric/Arcane skills make Paladin one of the safest learners for Curse VII.'),
        ('assassin', 'The Assassin', 'Extra dash, +25% movement speed and +15% cast frequency excel at fast Poison/Shadow single-target melts.'),
        ('sentinel', 'The Sentinel', 'High crit stats, extra dash and Projectile/Nature kits shine once critical chance crosses 100%.'),
        ('samurai', 'The Samurai', 'Extra dash with Chaos/Fire/Shadow Swing and Slam skills; bursts bosses rapidly in Titan Hunt.'),
    ]),
    ('B', 'tier-b', 'B-Tier — Strong With Specific Weapons or Runes', [
        ('hound-master', 'The Hound Master', 'High area and Bomb/Blast tools; strong farming damage but lower base speed and survivability.'),
        ('engineer', 'The Engineer', 'Turret and Blast/Bomb kits offer safe AFK-style farming, though scaling needs multicast and crit investment.'),
        ('demon-hunter', 'The Demon Hunter', 'Fast Chaos/Shadow projectile burst unlocked in Unholy Cathedral; fragile without Dash Mastery.'),
        ('cursed-captain', 'The Cursed Captain', 'Mixed melee/ranged Blast and Bomb kit with +15% XP; shines for prestige farming once weapons are upgraded.'),
        ('myrmidon', 'The Myrmidon', 'Armor and +15% crit chance with Ice/Holy/Earth Thrust skills; solid bruiser with slightly slower base cast speed.'),
        ('shaman', 'The Shaman', 'Arcane/Nature/Fire/Holy summoner unlocked via Titan Hunt; versatile but slower movement speed.'),
        ('machinist', 'The Machinist', '+15% Multicast and Arcane/Ice/Fire/Electric Blast kit; scales well once weapon skills and runes are unlocked.'),
    ]),
    ('C', 'tier-c', 'C-Tier — Niche or High-Investment Picks', [
        ('beastmaster', 'The Beastmaster', 'Summon-focused Nature/Fire kit with -10% base damage and XP; needs dedicated summon runes to match A-tier clears.'),
        ('chaoswalker', 'The Chaoswalker', 'High variance Chaos/Holy kit; explosive ceiling with Controlled Chaos, inconsistent without reroll runes.'),
        ('legionnaire', 'The Legionnaire', 'Highest baseline armor and damage reduction, but -10% area and -5% crit slow down early wave clear.'),
    ]),
]


def build_tier_list():
    chars = {c['id']: c for c in _load('soulstone-characters.json')}
    grid_rows = []
    for code, cls, _title, items in TIER_DATA:
        picks = ''.join(
            f'<a class="tier-pick" href="#tier-{code.lower()}">{icon_img(chars[cid]["icon"], name, 36)}<span>{escape(name.replace("The ", ""))}</span></a>'
            for cid, name, _why in items
        )
        grid_rows.append(f'<div class="tier-row {cls}"><div class="tier-badge">{code}</div><div class="tier-items">{picks}</div></div>')

    lead = (
        '<div class="answer"><p><strong>Arcane Weaver, Elementalist, Pyromancer, Spellblade, Death Knight, and Blacksmith</strong> lead Soulstone Survivors 1.0+ for high-Curse, Overlord, and Titan Hunt clears. Rankings combine 1.0+ high-curse clear routes and community tier consensus as of 4 December 2026.</p></div>'
        f'<div class="tier-grid" aria-label="Character tier list"><h2 class="sr-only">S to C Character Tier Grid</h2>{"".join(grid_rows)}</div>'
    )

    goals = table(
        ['Goal', 'Best Picks', 'Why They Win', 'Main Trade-off'],
        [
            ['First clear & learning', 'Barbarian, Paladin, Spellblade', 'High base health/armor and forgiving melee or Holy skills.', 'Slightly slower clear speed than glass-cannon mages.'],
            ['High Curse & Overlord', 'Arcane Weaver, Elementalist, Death Knight', 'Beam chaining, multicast scaling, or stun-immune Doom stacks melt bosses.', 'Mages require Dash Mastery and positioning; Death Knight cannot dash.'],
            ['Titan Hunt & Void King', 'Elementalist, Pyromancer, Monkey King, Samurai', 'Fast status stacking and wide AoE clear Void Fragment tasks quickly.', 'Boss arenas punish low mobility or unoptimized passive pools.'],
            ['Prestige & material farming', 'Necromancer, Cursed Captain, Engineer', 'Minions, +15% XP bonuses, and automatic attacks speed up repeated runs.', 'Need multicast and damage runes for deep cycles.'],
        ],
    )

    sections = [('by-goal', 'Best Characters by Goal', goals + f'<p>Need exact unlock conditions for any Void Hunter? Use the <a href="{P}characters/">all 23 characters unlock database</a>, or open a full loadout for <a href="{P}builds/barbarian/">Barbarian</a>, <a href="{P}builds/necromancer/">Necromancer</a>, or <a href="{P}builds/monkey-king/">Monkey King</a>.</p>')]
    for code, _cls, title, items in TIER_DATA:
        cards = ''.join(
            comp_card(chars[cid]['icon'], name, f'{escape(why)} <strong>Skill types:</strong> {", ".join(chars[cid]["skill_types"]) or "All / Mixed"}.')
            for cid, name, why in items
        )
        sections.append((f'tier-{code.lower()}', title, f'<div class="component-grid">{cards}</div>'))

    sections.append((
        'how-to-pick',
        'How to Turn Any Tier Pick Into a Clear',
        '<ol>'
        f'<li>Equip <strong>Weapon Expert</strong>, <strong>Dash Mastery</strong>, and <strong>Reroll Mastery</strong> from the <a href="{P}runes/">Runes guide</a> so your skill pool stays consistent.</li>'
        '<li>Commit to one or two matching skill types (such as Arcane + Fire beams, or Bomb + Earth slams) instead of mixing six unrelated tags.</li>'
        f'<li>Push Critical Chance past 100% for multicrits and check the <a href="{P}builds/">builds overview</a> for skill-chain rules.</li>'
        '</ol>'
    ))

    toc_items = [('by-goal', 'By Goal'), ('tier-s', 'S-Tier'), ('tier-a', 'A-Tier'), ('tier-b', 'B-Tier'), ('tier-c', 'C-Tier'), ('how-to-pick', 'Setup Tips')]
    return page_wrap('Soulstone Survivors Tier List: All 23 Characters Ranked', UPDATED, lead, sections, toc_items)


# ---------------------------------------------------------------------------
# 2. F4 Characters Database (/soulstone-survivors/characters/)
# ---------------------------------------------------------------------------
def build_characters():
    chars = _load('soulstone-characters.json')
    classes = sorted(set(c['class'] for c in chars))
    routes = sorted(set(c['unlock_route'] for c in chars))

    controls = (
        '<div class="db-controls" data-db-filter="char-rows">'
        '<input type="search" placeholder="Search character, skill type, or unlock condition…" aria-label="Search characters">'
        '<select data-col="class" aria-label="Filter by class"><option value="">All classes</option>'
        + ''.join(f'<option value="{escape(x)}">{escape(x)}</option>' for x in classes) + '</select>'
        '<select data-col="route" aria-label="Filter by unlock route"><option value="">All unlock routes</option>'
        + ''.join(f'<option value="{escape(x)}">{escape(x)}</option>' for x in routes) + '</select>'
        '<span class="db-count" data-db-count>23 / 23 shown</span></div>'
    )

    lead = (
        '<div class="answer"><p>Soulstone Survivors 1.0+ includes <strong>23 playable Void Hunters</strong>. The Barbarian is unlocked by default; the rest unlock through kill milestones, Curse tiers, Endless/Overlord cycles, Unholy Cathedral rituals, Titan Hunt sigils, and completing the Skill Tree for The Blacksmith.</p></div>'
        '<p class="meta">Data: 23 characters · Soulstone Survivors 1.0+ · Filterable offline table</p>'
        + controls
    )

    rows = []
    for c in chars:
        build_link = ''
        if c['id'] in ('barbarian', 'necromancer', 'monkey-king'):
            build_link = f' <small><a href="{P}builds/{c["id"]}/">Open build →</a></small>'
        name_cell = f'<div class="icon-cell">{icon_img(c["icon"], c["name"], 40)}<div><strong>{escape(c["name"])}</strong>{build_link}</div></div>'
        types_html = ''.join(f'<span class="pill">{escape(t)}</span>' for t in c['skill_types']) or '<span class="pill">Mixed</span>'
        stats_html = '; '.join(escape(s) for s in c['stats'])
        search_txt = f"{c['name']} {c['class']} {' '.join(c['skill_types'])} {c['unlock']} {c['unlock_route']}"
        rows.append({
            'attrs': {'search': search_txt, 'class': c['class'], 'route': c['unlock_route']},
            'cells': [name_cell, escape(c['class']), types_html, stats_html, escape(c['unlock'])],
        })

    tbl = table(['Character', 'Class', 'Skill Types', 'Base Stats', 'Unlock Condition'], rows, tbody_id='char-rows')

    key_unlocks = (
        '<ul>'
        f'<li><strong>The Blacksmith (final unlock):</strong> Fully complete the main <a href="{P}beginners-guide/#spend">Skill Tree</a> to unlock The Blacksmith.</li>'
        f'<li><strong>The Shaman, Machinist &amp; Samurai:</strong> Unlocked inside <a href="{P}titan-hunt/">Titan Hunt mode</a> by clearing Titan Hunt, Sigil of Vileness, and Sigil of Wickedness.</li>'
        '<li><strong>The Demon Hunter &amp; Cursed Captain:</strong> Complete the Ritual of Hate and Ritual of Heresy in the Unholy Cathedral.</li>'
        '<li><strong>The Monkey King &amp; Myrmidon:</strong> Win with all Curses up to Tier VI on The Whispering Grove (Monkey King) and The Frozen Wastelands (Myrmidon).</li>'
        f'<li><strong>The Chaoswalker &amp; Legionnaire:</strong> Complete Overlord Cycle 2 (Red Portal) and Endless Cycle 2 (Yellow Portal) — see the <a href="{P}portals/">Portals guide</a> for timers.</li>'
        '</ul>'
    )

    weapons_note = (
        '<p>Every Void Hunter can craft 5 weapons (Common through Legendary at Prestige Level 100). '
        f'Upgrading a weapon to Relic Tier unlocks its unique <a href="{P}artifact-power/">Artifact Power</a>, '
        'while reaching Prestige Level 20 after finishing the initial Skill Tree unlocks that character’s Ascension ability.</p>'
    )

    sections = [
        ('roster', 'All 23 Characters & Unlock Table', tbl),
        ('hardest-unlocks', 'Fastest Route to Late-Game Characters', key_unlocks),
        ('weapons-ascension', 'Weapons, Prestige & Ascension', weapons_note),
    ]
    return page_wrap('Soulstone Survivors Characters: All 23 Unlocks & Stats', UPDATED, lead, sections)


# ---------------------------------------------------------------------------
# 3. F4 Runes Database (/soulstone-survivors/runes/)
# ---------------------------------------------------------------------------
def build_runes():
    runes = _load('soulstone-runes.json')
    cats = sorted(set(r['category'] for r in runes))

    templates = table(
        ['Setup Goal', 'Versatility (0 Power)', 'Tenacity (Up to 10 Power)', 'Why It Works'],
        [
            ['High-Curse & Overlord DPS', 'Weapon Expert, Reroll Mastery, Endless Refill', 'Executioner (2), Multicast Mastery (3), Dash Mastery (2), Generalist (3)', 'Stacks multiplicative damage, multicast frequency, and dodge mobility.'],
            ['Summon & Chaos Builds', 'Weapon Expert, Reroll Mastery, Unexpected Arsenal', 'Controlled Chaos (2), Overwhelming Chaos (3), Harmony (2), Commanding Presence (3)', 'Triggers chaotic cross-casts while boosting minion counts and uptime.'],
            ['Fast Clear & Material Farm', 'Material Harvest, Efficient Extraction, Reroll Mastery', 'Dash Mastery (2), Glass Cannon (3), Battle Proficiency (1), Amplified Power (3)', 'Maximizes clear speed and mineral/soulstone drops on comfortable curses.'],
        ],
    )

    controls = (
        '<div class="db-controls" data-db-filter="rune-rows">'
        '<input type="search" placeholder="Search rune name, effect, or character tree…" aria-label="Search runes">'
        '<select data-col="section" aria-label="Filter by section"><option value="">All sections</option><option value="Versatility">Versatility (0 Power)</option><option value="Tenacity">Tenacity</option></select>'
        '<select data-col="cat" aria-label="Filter by category"><option value="">All categories</option>'
        + ''.join(f'<option value="{escape(x)}">{escape(x)}</option>' for x in cats) + '</select>'
        '<span class="db-count" data-db-count>83 / 83 shown</span></div>'
    )

    lead = (
        '<div class="answer"><p>Runes apply <strong>multiplicatively</strong> with in-run passives. You can equip up to <strong>3 Versatility runes</strong> (0 Runic Power) and <strong>4 Tenacity runes</strong> up to your <strong>10 Runic Power</strong> cap (5 from the Skill Tree + 5 from achievements). Prioritize Weapon Expert, Reroll Mastery, Dash Mastery, and multiplicative damage runes like Executioner or Generalist.</p></div>'
        + controls
    )

    rows = []
    for r in runes:
        name_cell = f'<div class="icon-cell">{icon_img(r["icon"], r["name"], 40)}<div><strong>{escape(r["name"])}</strong><small>{escape(r["rarity"])} · {escape(r["category"])}</small></div></div>'
        cost_txt = '0 (Versatility)' if r['section'] == 'Versatility' else f'{r["cost"]} Power'
        unlock_txt = r['source_tree'] + (f' ({r["unlock_cost"]})' if r['unlock_cost'] else '')
        search_txt = f"{r['name']} {r['section']} {r['category']} {r['description']} {r['source_tree']}"
        rows.append({
            'attrs': {'search': search_txt, 'section': r['section'], 'cat': r['category']},
            'cells': [name_cell, escape(cost_txt), escape(r['description']), escape(unlock_txt)],
        })

    rune_tbl = table(['Rune', 'Slot / Cost', 'Effect', 'Unlock Source'], rows, tbody_id='rune-rows')

    runic_power = (
        '<p>You earn <strong>5 Runic Power</strong> from the main Skill Tree and <strong>5 more</strong> from these achievements (10 total):</p>'
        '<ol>'
        '<li>Win a match with all Curse tiers up to <strong>Tier VI</strong> enabled on <strong>The Scorching Valley</strong>.</li>'
        f'<li>Complete 100% of <strong>Overlord Mode Cycle 3</strong> (enter via the <a href="{P}portals/">Red Portal</a>).</li>'
        '<li>Eliminate a total of <strong>600 Lords of the Void</strong>.</li>'
        '<li>Eliminate a total of <strong>500,000 enemies</strong>.</li>'
        '<li>Complete any match in <strong>under 8:00 minutes</strong>.</li>'
        '</ol>'
    )

    sections = [
        ('best-loadouts', 'Best Rune Loadouts (1.0+)', templates),
        ('runic-power', 'How to Get All 10 Runic Power', runic_power),
        ('all-runes', 'All 83 Runes Database', '<p class="meta">Data: 83 Versatility &amp; Tenacity runes · Soulstone Survivors 1.0+</p>' + rune_tbl),
    ]
    toc_items = [('best-loadouts', 'Best Loadouts'), ('runic-power', '10 Runic Power'), ('all-runes', 'All 83 Runes')]
    return page_wrap('Soulstone Survivors Runes: Best Loadouts, 10 Runic Power & Full List', UPDATED, lead, sections, toc_items)


# ---------------------------------------------------------------------------
# 4. F4 Titan Hunt Guide & Powers Database (/soulstone-survivors/titan-hunt/)
# ---------------------------------------------------------------------------
def build_titan_hunt():
    powers = _load('soulstone-titan-hunt.json')
    sources = sorted(set(p['source'] for p in powers))

    controls = (
        '<div class="db-controls" data-db-filter="th-rows">'
        '<input type="search" placeholder="Search power name, status effect, or Titan…" aria-label="Search Titan Hunt powers">'
        '<select data-col="group" aria-label="Filter by power tier"><option value="">All power types</option><option value="Titanic">Titanic Powers (56)</option><option value="Corrupted">Corrupted Powers (8)</option><option value="Void">Void Powers (8)</option></select>'
        '<select data-col="source" aria-label="Filter by boss"><option value="">All bosses</option>'
        + ''.join(f'<option value="{escape(x)}">{escape(x)}</option>' for x in sources) + '</select>'
        '<span class="db-count" data-db-count>72 / 72 shown</span></div>'
    )

    lead = (
        '<div class="answer"><p>In <strong>Titan Hunt</strong>, choose one of three offered Titans, complete map skull tasks to collect <strong>15 Void Fragments</strong>, open the arena to defeat the Titan for <strong>Titan Blood</strong> and a <strong>Titanic Power</strong>, and pour <strong>4 Titan Blood</strong> into the sigils to open the Primordial Portal to The Netherworld and the <strong>Void King</strong>.</p></div>'
        + controls
    )

    loop_html = (
        '<ol>'
        '<li><strong>Pick a Titan arena:</strong> Choose from the 3 offered Titans (7 total: Aruanak, Bro’Kenth, Mhyzahet, Valkage &amp; Vyvolt, Midorahk, Fellipox, Faydum) based on the elemental or status powers your build scales.</li>'
        '<li><strong>Collect 15 Void Fragments:</strong> Clear skull-marked tasks on the minimap — White (1), Green (2), Blue (3), or Purple (4 Void Fragments).</li>'
        '<li><strong>Slay the Titan &amp; claim Titanic Power:</strong> Defeat the Titan to earn Titan Blood and choose a persistent Titanic Power. Equipping the <strong>Synergetic</strong> rune boosts chain-effect powers by 50%.</li>'
        '<li><strong>Unlock The Netherworld (4 Titan Blood):</strong> After 4 Titan kills, enter the Primordial Portal to fight a Corrupted Void Hunter for a Corrupted Power.</li>'
        '<li><strong>Defeat the Void King (Sigil of the Void):</strong> On Sigil of the Void, defeating the Corrupted Void Hunter leads directly into the three-phase Void King encounter for a Void Power and unlocks Endless Titan Hunt (+1 cycles).</li>'
        '</ol>'
    )

    sigils = table(
        ['Sigil', 'Enemy Health', 'Boss Extra Health', 'Minor Soulstones', 'Prestige Bonus', 'Character Unlock'],
        [
            ['Sigil of Corruption', '+100%', '+900%', '+100%', '+80%', 'The Shaman (complete Titan Hunt)'],
            ['Sigil of Vileness', '+200%', '+1,800%', '+160%', '+120%', 'The Machinist'],
            ['Sigil of Wickedness', '+300%', '+2,700%', '+220%', '+190%', 'The Samurai'],
            ['Sigil of Hate', '+400%', '+3,600%', '+280%', '+260%', 'Unlocks Sigil of the Void'],
            ['Sigil of the Void', '+500%', '+4,500%', '+340%', '+330%', 'Void King &amp; Endless Titan Hunt'],
        ],
    )

    rows = []
    for p in powers:
        name_cell = f'<div class="icon-cell">{icon_img(p["icon"], p["name"], 40)}<div><strong>{escape(p["name"])}</strong><small>{escape(p["group"])} Power</small></div></div>'
        search_txt = f"{p['name']} {p['group']} {p['source']} {p['description']} {p['stats']}"
        rows.append({
            'attrs': {'search': search_txt, 'group': p['group'], 'source': p['source']},
            'cells': [name_cell, escape(p['source']), escape(p['description']), escape(p['stats'])],
        })

    ptbl = table(['Power', 'Boss / Source', 'Effect', 'Key Stats'], rows, tbody_id='th-rows')

    sections = [
        ('powers', 'All 72 Titanic, Corrupted & Void Powers', '<p class="meta">Data: 56 Titanic + 8 Corrupted + 8 Void Powers · Checked 4 Dec 2026</p>' + ptbl),
        ('loop', 'How Titan Hunt Works (Step-by-Step)', loop_html),
        ('sigils', '5 Sigils Scaling & Character Unlocks', sigils + f'<p>Check the <a href="{P}tier-list/">character tier list</a> for top Titan Hunt clearers, or see <a href="{P}characters/">all 23 character unlocks</a>.</p>'),
    ]
    toc_items = [('powers', 'All 72 Powers'), ('loop', 'Mode Loop'), ('sigils', '5 Sigils & Unlocks')]
    return page_wrap('Soulstone Survivors Titan Hunt Guide: Bosses, Sigils & All 72 Powers', UPDATED, lead, sections, toc_items)


# ---------------------------------------------------------------------------
# 5. Portals Guide (/soulstone-survivors/portals/)
# ---------------------------------------------------------------------------
def build_portals():
    lead = (
        '<div class="answer"><p><strong>Red Portal (Overlord)</strong> spawns when you clear Void Fields in <strong>under 13 minutes</strong> and throws bosses at you faster in a compact arena for high scaling. <strong>Yellow Portal (Endless)</strong> spawns <strong>under 15 minutes</strong> and resets enemy density across full cycles for kill-count and achievement farming. <strong>Blue Portal</strong> always spawns so you can bank your materials safely.</p></div>'
    )

    portal_rows = [
        [f'<div class="icon-cell">{icon_img("portal-blue.webp", "Blue Portal", 40)}<strong>Blue Portal (Home)</strong></div>', 'Standard', 'Always spawns after completing any game mode.', 'Ends the run safely and banks all collected Soulstones and materials.'],
        [f'<div class="icon-cell">{icon_img("portal-red.webp", "Red Portal", 40)}<strong>Red Portal (Overlord)</strong></div>', 'Standard', 'Clear Void Fields in under 13:00 minutes.', 'Enters Overlord Mode: smaller arena, rapid boss waves, unlocks Chaoswalker (Cycle 2) and +1 Runic Power (Cycle 3).'],
        [f'<div class="icon-cell">{icon_img("portal-yellow.webp", "Yellow Portal", 40)}<strong>Yellow Portal (Endless)</strong></div>', 'Standard', 'Clear Void Fields in under 15:00 minutes.', 'Enters Endless Mode: full-map cycles with scaling health/damage; unlocks Legionnaire (Cycle 2).'],
        [f'<div class="icon-cell">{icon_img("portal-ritual.webp", "Ritual Portal", 40)}<strong>Ritual Portal</strong></div>', 'Standard', 'Complete a cycle in Unholy Cathedral.', 'Advances to the next Cathedral cycle for Demon Hunter and Cursed Captain ritual unlocks.'],
        [f'<div class="icon-cell">{icon_img("portal-unstable.webp", "Unstable Portal", 40)}<strong>Unstable Portal</strong></div>', 'Standard', 'Defeat a Titan in Titan Hunt.', 'Moves to the next Titan encounter with increased difficulty and another Titanic Power.'],
        [f'<div class="icon-cell">{icon_img("portal-primordial.webp", "Primordial Portal", 40)}<strong>Primordial Portal</strong></div>', 'Standard', 'Pour 4 Titan Blood into the sigils in Titan Hunt.', 'Opens The Netherworld to fight a Corrupted Void Hunter and (on Sigil of the Void) the Void King.'],
        [f'<div class="icon-cell">{icon_img("portal-gold.webp", "Gold Portal", 40)}<strong>Gold Portal</strong></div>', 'Bonus / Secret', 'Defeat a Loot Goblin, or finish the Caves of Dhal Zhog secret event.', 'Leads to a bonus XP chest room (Loot Goblin) or the secret boss Ruanok, the Broodlord.'],
        [f'<div class="icon-cell">{icon_img("portal-christmas.webp", "Christmas Portal", 40)}<strong>Christmas Portal</strong></div>', 'Secret', 'Activate all 5 Winter Sigils in The Frozen Wastelands (Red → Blue → Yellow → Green → Purple).', f'Leads to Bumble, the Abominable. Follow the <a href="{P}bumble-crystal-order/">Bumble crystal order guide</a>.'],
    ]

    decision = table(
        ['Your Goal Right Now', 'Take This Portal', 'Why'],
        [
            ['Unlock Chaoswalker (Cycle 2) or +1 Runic Power (Cycle 3)', 'Red Portal (Overlord)', 'Requires Overlord cycles; faster boss kills per minute than Endless.'],
            ['Unlock Legionnaire (Cycle 2) or farm 500k kills', 'Yellow Portal (Endless)', 'Maintains high normal-enemy density for XP, kills, and Endless cycle achievements.'],
            ['Craft a new weapon or spend Skill Tree points', 'Blue Portal (Home)', 'Never risk a shaky build in deep cycles when your run already earned the materials you needed.'],
            ['Push Void King & endgame Titanic Powers', 'Unstable → Primordial Portal', f'Play <a href="{P}titan-hunt/">Titan Hunt</a> rather than standard Void Fields.'],
        ],
    )

    sections = [
        ('all-portals', 'All 8 Portals & Spawn Conditions', table(['Portal', 'Type', 'How to Spawn', 'Destination & Rewards'], portal_rows)),
        ('red-vs-yellow', 'Red Portal vs Yellow Portal Decision Table', decision),
    ]
    return page_wrap('Soulstone Survivors Portals: Red vs Yellow Portal & All 8 Triggers', UPDATED, lead, sections)


# ---------------------------------------------------------------------------
# 6. Artifact Power Guide (/soulstone-survivors/artifact-power/)
# ---------------------------------------------------------------------------
def build_artifact_power():
    lead = (
        '<div class="answer"><p>To unlock a weapon’s <strong>Artifact Power</strong>, you must: (1) <strong>craft all four base weapons</strong> for that character, (2) reach <strong>Prestige Level 70</strong> with that character, and (3) upgrade the weapon to <strong>Relic Tier</strong> at the Blacksmith. Artifact Powers trigger automatically once skill casts build 20–30 internal stacks.</p></div>'
        f'<div class="loadout"><div class="loadout-head">{icon_img("ap-icon.webp", "Artifact Power", 64, "avatar")}<div><h3>Artifact Power Unlock Checklist</h3><p class="loadout-sub">Craft 4 weapons · Reach Prestige 70 · Upgrade to Relic Tier at the Blacksmith</p></div></div></div>'
    )

    mech = (
        '<ul>'
        '<li><strong>Automatic stack trigger:</strong> Casting active skills builds hidden Artifact Power stacks. Once you hit the threshold (typically 20–30 stacks), the weapon’s Artifact Power fires automatically.</li>'
        '<li><strong>Cooldown weighting:</strong> Higher-cooldown skills have a higher chance per cast to grant a stack than ultra-low-cooldown skills, keeping trigger rates balanced across builds.</li>'
        '<li><strong>Best scaling stats:</strong> <strong>Cast Frequency</strong> and <strong>Multi Cast Chance</strong> accelerate stack generation. Ordinary Powers and Runes do not directly modify an Artifact Power’s base behavior.</li>'
        '</ul>'
    )

    examples = table(
        ['Character & Weapon', 'Artifact Power', 'Debuff / Effect', 'Best Synergy'],
        [
            [f'<div class="icon-cell">{icon_img("char-necromancer.webp", "Necromancer", 40)}<strong>Grimtalon’s Scourge</strong></div>', 'Death’s Owner (Chaos)', 'Summons wraiths (max 6) that deal 1–950 damage (+5% per unit) and apply Disarray.', f'<a href="{P}builds/necromancer/">Necromancer Chaos Summon Build</a>'],
            [f'<div class="icon-cell">{icon_img("char-necromancer.webp", "Necromancer", 40)}<strong>Noxious Reaper</strong></div>', 'Death’s Owner (Nature)', 'Summons wraiths that apply Weakness (+3.6% negative-effect damage per stack).', 'Plague &amp; Poison DOT Necromancer'],
            [f'<div class="icon-cell">{icon_img("char-monkey-king.webp", "Monkey King", 40)}<strong>Trickster’s Boomstick</strong></div>', 'King’s Illusion (Bomb)', 'Summons static clones (max 6) that deal 550 damage and apply Disoriented (+8% Crit Damage).', f'<a href="{P}builds/monkey-king/">Monkey King Bomb/Poison Build</a>'],
            [f'<div class="icon-cell">{icon_img("char-monkey-king.webp", "Monkey King", 40)}<strong>Might of the Mountains</strong></div>', 'King’s Illusion (Earth)', 'Summons static clones that deal 800 damage and apply Brittle (+12 damage taken).', 'Earth Slam &amp; Brittle Titan Hunt setups'],
        ],
    )

    fast_p70 = (
        '<ol>'
        f'<li>Run high-Curse Void Fields or <a href="{P}titan-hunt/">Titan Hunt</a> sigils (+80% to +330% Prestige bonus) once your character can clear cleanly.</li>'
        f'<li>Equip <strong>Material Harvest</strong> and <strong>Efficient Extraction</strong> from the <a href="{P}runes/">Versatility runes</a> to gather the minerals needed to craft all 4 weapons and Relic upgrades simultaneously.</li>'
        '<li>Upgrade your preferred endgame weapon to Relic Tier first — each weapon variant applies a different debuff (such as Disarray, Brittle, or Disoriented) through its Artifact Power.</li>'
        '</ol>'
    )

    sections = [
        ('mechanics', 'How Artifact Power Stacks & Triggers', mech),
        ('examples', 'Example Weapon Artifact Powers', examples),
        ('fast-unlock', 'Fastest Way to Reach Prestige 70 & Relic Tier', fast_p70),
    ]
    return page_wrap('Soulstone Survivors Artifact Power: How to Unlock & Best Upgrades', UPDATED, lead, sections)


# ---------------------------------------------------------------------------
# 7. F2 Build: Necromancer (/soulstone-survivors/builds/necromancer/)
# ---------------------------------------------------------------------------
def build_necromancer():
    loadout = (
        '<div class="loadout">'
        f'<div class="loadout-head">{icon_img("char-necromancer.webp", "The Necromancer", 64, "avatar")}<div>'
        '<h2>Chaos Beam &amp; Summon Necromancer (1.0+)</h2>'
        '<p class="loadout-sub">Weapon: <strong>Grimtalon’s Scourge</strong> (or Noxious Reaper) · Ascension: <strong>Reanimation</strong> · Best for High-Curse &amp; Overlord</p>'
        '</div></div>'
        '<div class="loadout-group"><span class="loadout-label">Core Active Skills (6 Slots)</span><div class="chip-row">'
        + chip('skill-arcane-beam.webp', 'Arcane Beam', 'Boss Melter')
        + chip('skill-magic-missiles.webp', 'Magic Missiles', 'Fast Trigger')
        + chip('skill-murder-of-crows.webp', 'Murder of Crows', 'Weapon Core')
        + chip('skill-skeletal-archers.webp', 'Skeletal Archers', 'Ranged Summon')
        + chip('skill-chaos-golem.webp', 'Chaos Golem', 'Frontline Tank')
        + chip('skill-putrefy.webp', 'Putrefy', 'Status Payoff')
        + '</div></div>'
        '<div class="loadout-group"><span class="loadout-label">Recommended Runes</span><div class="chip-row">'
        + chip('rune-harmony.webp', 'Harmony', '2 Power')
        + chip('rune-overwhelming-chaos.webp', 'Overwhelming Chaos', '3 Power')
        + chip('rune-controlled-chaos.webp', 'Controlled Chaos', '2 Power')
        + chip('rune-extended-reach.webp', 'Extended Reach', '2 Power')
        + chip('rune-weapon-expert.webp', 'Weapon Expert', '0 Power')
        + chip('rune-reroll-mastery.webp', 'Reroll Mastery', '0 Power')
        + '</div></div></div>'
    )

    lead = (
        '<div class="answer"><p>Use <strong>Grimtalon’s Scourge</strong> (+25% Cast Frequency, +20% Multicast) with <strong>Arcane Beam, Magic Missiles, Murder of Crows, Skeletal Archers, Chaos Golem, and Putrefy</strong>. Pair <strong>Harmony</strong> with <strong>Overwhelming Chaos</strong> and <strong>Controlled Chaos</strong> so rapid missile and summon casts continuously trigger Arcane Beam and Reanimation golems.</p></div>'
        + loadout
    )

    core = '<div class="component-grid">' + ''.join([
        comp_card('skill-arcane-beam.webp', 'Arcane Beam', 'Primary boss-melting payoff; scales explosively with Multicast, Cast Frequency, and Extended Reach.'),
        comp_card('skill-magic-missiles.webp', 'Magic Missiles', 'Rapid low-cooldown projectile spell that triggers Chaotic cross-casts and maintains constant hits.'),
        comp_card('skill-murder-of-crows.webp', 'Murder of Crows', 'Built-in Grimtalon’s Scourge starter; adds swarm uptime and feeds Death’s Owner wraith damage per unit.'),
        comp_card('skill-skeletal-archers.webp', 'Skeletal Archers', 'Unlocked at Prestige 20; safe ranged minions that keep DPS flowing while you dodge red zones.'),
        comp_card('skill-chaos-golem.webp', 'Chaos Golem', 'Absorbs aggro and enables Chaos synergy chains alongside your Reanimation Abominations.'),
        comp_card('skill-putrefy.webp', 'Putrefy', 'Converts negative effects into burst damage; swap for Shadow Orb if focusing pure Arcane/Shadow.'),
    ]) + '</div>'

    order = (
        '<ol>'
        '<li><strong>Ban unused status effects early:</strong> Banish Fire, Burn, or Doom passives so level-ups concentrate on Critical Chance, Multicast, Cast Frequency, and Arcane/Chaos damage.</li>'
        '<li><strong>Push Critical Chance past 100%:</strong> Excess crit chance rolls into multicrits, multiplying Arcane Beam ticks.</li>'
        '<li><strong>Stack Multicast and Cast Frequency first:</strong> Necromancer already starts with +20% Multicast and +15% Cast Frequency; compounding both triggers Reanimation body-part drops and Death’s Owner wraiths faster.</li>'
        '<li><strong>Keep collecting Reanimation parts:</strong> Every 8 body parts summons an undead Abomination (up to 8 active), each granting +5% Damage, +5% Cast Frequency, and +5% Movement Speed.</li>'
        '</ol>'
    )

    phases = (
        '<ul>'
        '<li><strong>Early (0–4 min):</strong> Keep Murder of Crows active, pick Magic Missiles and Skeletal Archers, and grab Movement Speed early to offset Necromancer’s -10% base speed.</li>'
        '<li><strong>Mid (4–9 min):</strong> Lock in Arcane Beam and Chaos Golem. Start prioritizing Multicast, Cast Frequency, and Area upgrades so beams sweep entire waves.</li>'
        '<li><strong>Late / Overlord (9+ min):</strong> Circle bosses at max beam range while Reanimation Abominations and Chaos Golem hold attention. Pick defensive Armor or Block only if boss AoEs threaten one-shots.</li>'
        '</ul>'
    )

    alts = table(
        ['Missing Component', 'Use Instead', 'What Changes'],
        [
            ['Grimtalon’s Scourge (R4)', 'Noxious Reaper (R3) or Guardian of Souls (R2)', 'Lower base Multicast; lean harder into Poison/Putrefy or Soul Release.'],
            ['Controlled / Overwhelming Chaos', 'Executioner + Multicast Mastery + Dash Mastery', 'Drops chaotic cross-casts for steadier direct beam DPS and extra safety.'],
            ['Skeletal Archers (Prestige 20)', 'Skeletal Warriors or Shadow Orb', 'Slightly less ranged uptime early; still feeds Death’s Owner unit count.'],
        ],
    )

    mistakes = (
        '<ul>'
        '<li>Ignoring Necromancer’s <strong>-10% base movement speed</strong> and skipping Dash Mastery or Movement Speed passives on high Curses.</li>'
        '<li>Taking random Poison, Ice, and Burn passives that dilute your Multicast and Crit Damage pool.</li>'
        '<li>Forgetting to pick up Reanimation body parts — leaving up to +40% Damage, Cast Frequency, and Speed on the ground.</li>'
        '</ul>'
    )

    sections = [
        ('core-setup', 'Core Skills & Synergies', core),
        ('upgrade-order', 'Stat & Upgrade Priority', order),
        ('phases', 'Early, Mid & Late-Game Playstyle', phases),
        ('alternatives', 'Substitutions & Budget Options', alts),
        ('mistakes', 'Common Mistakes to Avoid', mistakes),
    ]
    toc_items = [('core-setup', 'Core Setup'), ('upgrade-order', 'Upgrade Order'), ('phases', 'Phases'), ('alternatives', 'Alternatives'), ('mistakes', 'Mistakes')]
    return page_wrap('Soulstone Survivors Necromancer Build: Best 1.0+ Chaos & Summon Setup', UPDATED, lead, sections, toc_items)


# ---------------------------------------------------------------------------
# 8. F2 Build: Monkey King (/soulstone-survivors/builds/monkey-king/)
# ---------------------------------------------------------------------------
def build_monkey_king():
    loadout = (
        '<div class="loadout">'
        f'<div class="loadout-head">{icon_img("char-monkey-king.webp", "The Monkey King", 64, "avatar")}<div>'
        '<h2>Bomb &amp; Bleed-to-Poison Monkey King (1.0+)</h2>'
        '<p class="loadout-sub">Weapon: <strong>Trickster’s Boomstick</strong> (or Cloudseeker) · Ascension: <strong>Twilight Harmony</strong> · Best for Titan Hunt &amp; High Curse</p>'
        '</div></div>'
        '<div class="loadout-group"><span class="loadout-label">Core Active Skills (6 Slots)</span><div class="chip-row">'
        + chip('skill-gunpowder-strike.webp', 'Gunpowder Strike', 'Bleed + Weakness')
        + chip('skill-bomb-barrage.webp', 'Bomb Barrage', 'Multi-Hit Bombs')
        + chip('skill-explosive-trap.webp', 'Explosive Trap', 'AoE Debuffs')
        + chip('skill-whirling-defense.webp', 'Whirling Defense', 'Rapid Procs')
        + chip('skill-armor-shatter.webp', 'Armor Shatter', 'Shattered + Prowess')
        + chip('skill-earthquake.webp', 'Earthquake', 'Heavy Slam')
        + '</div></div>'
        '<div class="loadout-group"><span class="loadout-label">Recommended Runes</span><div class="chip-row">'
        + chip('rune-multicast-mastery.webp', 'Multicast Mastery', '3 Power')
        + chip('rune-executioner.webp', 'Executioner', '2 Power')
        + chip('rune-battle-proficiency.webp', 'Battle Proficiency', '1 Power')
        + chip('rune-dash-mastery.webp', 'Dash Mastery', '2 Power')
        + chip('rune-weapon-expert.webp', 'Weapon Expert', '0 Power')
        + chip('rune-reroll-mastery.webp', 'Reroll Mastery', '0 Power')
        + '</div></div></div>'
    )

    lead = (
        '<div class="answer"><p>Equip <strong>Trickster’s Boomstick</strong> (+25% Area, +10% Cast Frequency) and build around <strong>Gunpowder Strike, Bomb Barrage, Explosive Trap, Whirling Defense, Armor Shatter, and Earthquake</strong>. Convert rapid bomb Bleed hits into <strong>Poison</strong> through passive synergies so bosses melt even in high Titan Hunt sigils.</p></div>'
        + loadout
    )

    core = '<div class="component-grid">' + ''.join([
        comp_card('skill-gunpowder-strike.webp', 'Gunpowder Strike', 'Trickster’s Boomstick starter; high hit rate that applies Bleed and Weakness across wide zones.'),
        comp_card('skill-bomb-barrage.webp', 'Bomb Barrage', 'Fires clusters of bombs that multiply status-conversion triggers on every multicast.'),
        comp_card('skill-explosive-trap.webp', 'Explosive Trap', 'Blankets boss paths with secondary bomb blasts and consistent Bleed stacks.'),
        comp_card('skill-whirling-defense.webp', 'Whirling Defense', 'Unlocked at Prestige 20; ultra-fast melee ticks that apply Poison and shred close threats.'),
        comp_card('skill-armor-shatter.webp', 'Armor Shatter', 'Applies Shattered to cut boss armor and feeds Prowess damage scaling.'),
        comp_card('skill-earthquake.webp', 'Earthquake', 'Wide Earth slam that scales with Monkey King’s +25% Area bonus and staggers packs.'),
    ]) + '</div>'

    order = (
        '<ol>'
        '<li><strong>Prioritize Bleed-to-Poison &amp; Bomb passives:</strong> Direct physical/Earth damage plateaus in deep Titan Hunt cycles, whereas converting rapid bomb Bleed hits into Poison scales exponentially.</li>'
        '<li><strong>Stack Multicast and Cast Frequency:</strong> More bomb volleys mean faster King’s Illusion clone triggers (Disoriented +8% Crit Damage) and higher Battle Proficiency Prowess uptime.</li>'
        '<li><strong>Collect Yin &amp; Yang orbs for Twilight Harmony:</strong> Every 6 orbs (order does not matter) summons melee White Clones with Taunt and ranged Black Clones that apply Disoriented.</li>'
        '<li><strong>Lean into Area Modifier:</strong> Monkey King starts with +25% Area and Trickster’s Boomstick adds another +25%, letting overlapping blasts hit bosses multiple times.</li>'
        '</ol>'
    )

    phases = (
        '<ul>'
        '<li><strong>Early (0–4 min):</strong> Clear packs with Gunpowder Strike and add Bomb Barrage plus Whirling Defense as soon as offered.</li>'
        '<li><strong>Mid (4–9 min):</strong> Lock in Armor Shatter and Bleed-to-Poison passives. Grab Yin &amp; Yang orbs whenever safe so White Clones draw elite aggro.</li>'
        '<li><strong>Late / Titan Hunt (9+ min):</strong> Target Poison or Bleed Titans (such as Aruanak or Mhyzahet) for matching Titanic Powers, and keep dashing around boss telegraphs while traps and bombs tick.</li>'
        '</ul>'
    )

    alts = table(
        ['Missing Component', 'Use Instead', 'What Changes'],
        [
            ['Trickster’s Boomstick (Prestige 40)', 'Cloudseeker (Electric, Prestige 10)', 'Switches to Crit/Electric scaling with Tempestuous Slash and Nimbus Lightning.'],
            ['Whirling Defense (Prestige 20)', 'Surprise Gift or Massive Slam', 'Keeps full Bomb/Slam coverage while leveling Monkey King to Prestige 20.'],
            ['Focused Mind (4-skill variant)', 'Drop Explosive Trap &amp; Earthquake, equip Focused Mind (+70% damage)', 'Higher burst on 4 core skills once you have strong multicast runes.'],
        ],
    )

    mistakes = (
        '<ul>'
        '<li>Trying to collect Yin &amp; Yang orbs in a strict alternating order — Twilight Harmony only counts total orbs (6), not order.</li>'
        '<li>Investing heavily in Critical Damage early without crit-chance sources (Monkey King starts with -10% base Crit Damage).</li>'
        '<li>Standing still inside Titan telegraphs to force melee hits instead of letting Bomb Barrage and clones deal damage while moving.</li>'
        '</ul>'
    )

    sections = [
        ('core-setup', 'Core Skills & Synergies', core),
        ('upgrade-order', 'Stat & Upgrade Priority', order),
        ('phases', 'Early, Mid & Late-Game Playstyle', phases),
        ('alternatives', 'Substitutions & Budget Options', alts),
        ('mistakes', 'Common Mistakes to Avoid', mistakes),
    ]
    toc_items = [('core-setup', 'Core Setup'), ('upgrade-order', 'Upgrade Order'), ('phases', 'Phases'), ('alternatives', 'Alternatives'), ('mistakes', 'Mistakes')]
    return page_wrap('Soulstone Survivors Monkey King Build: Best 1.0+ Bomb & Poison Setup', UPDATED, lead, sections, toc_items)


NEW_PAGES = [
    {
        'slug': 'tier-list',
        'format': 'tier',
        'title': 'Soulstone Survivors Tier List: All 23 Characters Ranked (1.0+)',
        'desc': 'Soulstone Survivors 1.0+ character tier list ranking all 23 Void Hunters from S to C tier for High Curse, Overlord, Titan Hunt, and farming.',
        'image': 'combat',
        'builder': build_tier_list,
    },
    {
        'slug': 'characters',
        'format': 'database',
        'filter_js': True,
        'title': 'Soulstone Survivors Characters: All 23 Unlocks & Base Stats',
        'desc': 'Search and filter all 23 Soulstone Survivors characters by class and unlock route, including Blacksmith, Samurai, Machinist, and Monkey King.',
        'image': 'tree',
        'builder': build_characters,
    },
    {
        'slug': 'runes',
        'format': 'database',
        'filter_js': True,
        'title': 'Soulstone Survivors Runes: Best Loadouts, 10 Runic Power & Full List',
        'desc': 'Filter all 83 Soulstone Survivors Versatility and Tenacity runes, unlock all 10 Runic Power, and copy meta 1.0+ rune loadouts.',
        'image': 'runes',
        'builder': build_runes,
    },
    {
        'slug': 'titan-hunt',
        'format': 'database',
        'filter_js': True,
        'title': 'Soulstone Survivors Titan Hunt Guide: Bosses, Sigils & All 72 Powers',
        'desc': 'Complete Soulstone Survivors Titan Hunt guide covering Void Fragments, all 5 Sigils, Void King, and a searchable list of all 72 Titanic, Corrupted, and Void Powers.',
        'image': 'combat',
        'builder': build_titan_hunt,
    },
    {
        'slug': 'portals',
        'format': 'other',
        'title': 'Soulstone Survivors Portals: Red vs Yellow Portal & All 8 Triggers',
        'desc': 'Compare Soulstone Survivors Red Portal (Overlord) vs Yellow Portal (Endless) and check spawn conditions for all 8 standard and secret portals.',
        'image': 'combat',
        'builder': build_portals,
    },
    {
        'slug': 'artifact-power',
        'format': 'other',
        'title': 'Soulstone Survivors Artifact Power: How to Unlock & Best Upgrades',
        'desc': 'Learn how to unlock Artifact Power in Soulstone Survivors (4 weapons, Prestige 70, Relic Tier), how stacks trigger, and top weapon powers.',
        'image': 'skills',
        'builder': build_artifact_power,
    },
    {
        'slug': 'builds/necromancer',
        'format': 'build',
        'title': 'Soulstone Survivors Necromancer Build: Best 1.0+ Chaos & Summon Setup',
        'desc': 'Copy the best Soulstone Survivors Necromancer build for 1.0+ with Grimtalon’s Scourge, Arcane Beam, Chaos runes, Reanimation tips, and alternatives.',
        'image': 'skills',
        'builder': build_necromancer,
    },
    {
        'slug': 'builds/monkey-king',
        'format': 'build',
        'title': 'Soulstone Survivors Monkey King Build: Best 1.0+ Bomb & Poison Setup',
        'desc': 'Copy the best Soulstone Survivors Monkey King build for 1.0+ using Trickster’s Boomstick, Bomb Barrage, Bleed-to-Poison synergy, and Twilight Harmony.',
        'image': 'runes',
        'builder': build_monkey_king,
    },
]
