"""Ode to Castlevania Map, Evolutions (incl. 1.14 Unions), and Spell Codes & 96 Characters guides."""
from html import escape
import json
from pathlib import Path
from game_sections import navigation
from vampire_entities_20261230 import quick_bar

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / 'data' / 'vampire-survivors-otc-data.json'
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)
TOOLS_JS = '<script defer src="/assets/vampire-survivors/otc-tools.js"></script>'
STEAM_DLC = 'https://store.steampowered.com/app/3210350/Vampire_Survivors_Ode_to_Castlevania/'


def load_data():
    return json.loads(DATA_PATH.read_text(encoding='utf-8'))


def fig(src, alt, eager=False, width=960, height=540):
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        f'<figure class="game-image">'
        f'<img src="{src}" width="{width}" height="{height}" {load} alt="{escape(alt, quote=True)}">'
        f'</figure>'
    )


def faq_block(items):
    rows = ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in items
    )
    return f'<section id="faq"><h2>Quick answers</h2><div class="vh-faq">{rows}</div></section>'


def otc_shell(route, fmt, eyebrow, title, desc, h1, answer, lead_block, parts, faq_items, og_img):
    nav = navigation(route)
    toc_links = ''.join(f'<a href="#{i}">{escape(h)}</a>' for i, h, _ in parts)
    if faq_items:
        toc_links += '<a href="#faq">Quick answers</a>'
    body = ''.join(f'<section id="{i}"><h2>{escape(h)}</h2>{content}</section>' for i, h, content in parts)
    faq_html = faq_block(faq_items) if faq_items else ''
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org{og_img}">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/vampire-survivors/theme.css">'
        f'{AD}{TOOLS_JS}</head>'
        f'<body class="guide-layout vs-theme vs-guide" data-format="{fmt}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/vampire-survivors/"><span>Vampire Survivors<small>Independent player guides</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide">'
        f'<p class="eyebrow">{escape(eyebrow)}</p>'
        f'<h1>{escape(h1)}</h1>'
        f'<div class="answer">{answer}</div>'
        f'<p class="byline">Megabonk.org · Updated 26 December 2026 · Patch 1.17.127</p>'
        f'</header>'
        f'{lead_block}'
        f'<div class="article-layout">'
        f'<nav class="toc" aria-label="On this page"><strong>On this page</strong>{toc_links}</nav>'
        f'<article class="prose">{body}{faq_html}</article>'
        f'</div></main>'
        f'<footer class="footer"></footer>'
        f'</body></html>'
    )


def map_page(data, table):
    route = '/vampire-survivors/ode-to-castlevania-map/'
    relics = data['relics']
    biomes = data['biomes']
    coffins = data['coffins']
    pickups = data['stage_pickups']

    answer = (
        '<p><strong>Walk southwest from the starting bridge into the Forest, due west of the Stone Rose boss trap, to pick up the Castlevania Map relic.</strong> '
        'You must already own the base-game <strong>Milky Way Map</strong> from Dairy Plant before the Castlevania Map displays on your pause screen. '
        'If you want to skip the walk, enter <code class="spell-code">entityofchaos</code> in the Secrets menu.</p>'
    )
    hero = quick_bar(
        'Jump to filtered Ode to Castlevania guides',
        [
            ('/vampire-survivors/ode-to-castlevania-map/?phase=Post-Black+Disk#gates-relics', 'Filter Post-Black Disk →', 'Serpent Gate, Beast Gate & Beelzebub'),
            ('/vampire-survivors/ode-to-castlevania-evolutions/', 'All 60 OTC Evolutions →', 'Filter 40 evos, 18 unions & 2 Gifts'),
            ('/vampire-survivors/ode-to-castlevania-codes/#relic-weapon-spells', 'Map & Gate Spells (19) →', 'Jump to entityofchaos & Gate Key spells'),
            ('/vampire-survivors/relics/?q=Milky+Way+Map#all-relics', 'Need Milky Way Map? →', 'Required base relic for map frame'),
        ],
    )
    hero_img = fig(
        '/assets/vampire-survivors/frames/otc-map-pickup.webp',
        'Vampire Survivors Ode to Castlevania forest crossroads with a character, experience gems, and directional HUD arrows',
        eager=True,
    )

    phases = ['Pre-Black Disk', 'Midgame Pivot', 'Post-Black Disk', 'Post-Pile of Secrets']
    biome_names = [b['name'] for b in biomes]
    relic_rows = []
    for r in relics:
        relic_rows.append(
            f'<tr data-row data-order="{r["order"]}" data-name="{escape(r["name"], quote=True)}" '
            f'data-group="{escape(r["biome"], quote=True)}" data-phase="{escape(r["phase"], quote=True)}" '
            f'data-biome="{escape(r["biome"], quote=True)}">'
            f'<td><strong>{escape(r["name"])}</strong></td>'
            f'<td>{escape(r["phase"])}</td>'
            f'<td>{escape(r["biome"])}</td>'
            f'<td>{escape(r["source"])}</td>'
            f'<td>{escape(r["prereq"])}</td>'
            f'<td>{escape(r["effect"])}</td>'
            f'<td><code class="spell-code">{escape(r["spell"])}</code></td>'
            f'</tr>'
        )
    relic_toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="otc-relics-table">'
        '<div class="filter-field"><label for="map-search">Search relic, boss or area</label>'
        '<input id="map-search" type="search" data-search placeholder="e.g. Menace, Sewer, Beelzebub"></div>'
        '<div class="filter-field"><label for="map-phase">Progression phase</label>'
        '<select id="map-phase" data-filter="phase" data-param="phase"><option value="">All phases</option>'
        + ''.join(f'<option value="{escape(p, quote=True)}">{escape(p)}</option>' for p in phases)
        + '</select></div>'
        '<div class="filter-field"><label for="map-biome">Castle biome</label>'
        '<select id="map-biome" data-filter="biome" data-param="biome"><option value="">All 9 biomes</option>'
        + ''.join(f'<option value="{escape(b, quote=True)}">{escape(b)}</option>' for b in biome_names)
        + '</select></div>'
        '<div class="filter-field"><label for="map-sort">Sort order</label>'
        '<select id="map-sort" data-sort>'
        '<option value="default">Progression order (1-11)</option>'
        '<option value="name-asc">Relic name (A-Z)</option>'
        '<option value="group-asc">Biome (A-Z)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {len(relics)} of {len(relics)} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )
    relic_table = (
        '<div class="table-wrap" role="region" aria-label="All 11 Ode to Castlevania relics and 6 Gate Keys" tabindex="0">'
        '<table id="otc-relics-table"><thead><tr>'
        '<th scope="col">Relic</th><th scope="col">Phase</th><th scope="col">Biome</th>'
        '<th scope="col">Boss &amp; Location</th><th scope="col">Prerequisite</th>'
        '<th scope="col">What It Unlocks</th><th scope="col">Spell</th>'
        '</tr></thead><tbody>'
        + ''.join(relic_rows)
        + '<tr class="otc-empty" data-empty hidden><td colspan="7">No matching castle relic or gate found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'get-map',
            'How to unlock and read the Castlevania Map',
            hero_img + '<ol>'
            '<li><strong>Unlock Milky Way Map first.</strong> If your pause screen shows no map grid at all, collect the base-game Milky Way Map in Dairy Plant before hunting relics in Dracula\'s Castle.</li>'
            '<li><strong>Enter Ode to Castlevania and head southwest.</strong> From the starting forest path, move southwest past the outer trees until you are directly west of the Stone Rose pentagram trap.</li>'
            '<li><strong>Pick up the Castlevania Map relic.</strong> Once collected, pausing displays the full layout, floor pickups, coffins, and teleporter gates.</li>'
            '<li><strong>Unlock Hyper Mode at 25:00.</strong> Defeat Malphas in normal mode to unlock Hyper Mode (+90% Greed and +10% Luck) for faster castle traversal.</li>'
            '</ol>'
            '<p>Need the broader DLC progression roadmap before hunting every secret? Jump to our <a href="/vampire-survivors/ode-to-castlevania/">Ode to Castlevania progression and gates overview</a>.</p>'
        ),
        (
            'gates-relics',
            'All 11 relics and 6 Gate Keys (searchable route)',
            '<p>Dracula\'s Castle expands in four clear phases: four early Gate Keys open the upper castle to the Throne Room, defeating Death as Richter drops the <strong>Black Disk</strong> to open the Sewers, <strong>Serpent Gate</strong> and <strong>Beast Gate</strong> unlock the deep castle wings, and <strong>Pile of Secrets</strong> unlocks 50 extra secret hints plus the Treant trap.</p>'
            + relic_toolbar
            + relic_table
            + fig(
                '/assets/vampire-survivors/frames/otc-serpent-gate.webp',
                'Dracula\'s Castle outer grounds with directional icons pointing toward eastern boss rooms, floor pickups, and gate routes'
            )
            + '<p>Always walk directly over the glowing relic after a Gate boss falls. Leaving a relic on the ground does not register the gate or warp point for future runs.</p>'
        ),
        (
            'biomes',
            'All 9 Dracula\'s Castle biomes at a glance',
            '<p>Ode to Castlevania divides its stage into 9 distinct biomes and 30 spawnable boss encounters. Wave spawns stay locked to the biome you occupied when each minute ticked over, except for fixed pentagram traps and unique room encounters.</p>'
            + table(
                ['Biome', 'Castle Sector', 'Key Landmarks, Bosses & Unlocks'],
                [(b['name'], b['region'], b['highlights']) for b in biomes]
            )
            + fig(
                '/assets/vampire-survivors/castlevania-gate-1280.webp',
                'Shanoa standing before a glowing warp gate portal inside Dracula\'s Castle corridor surrounded by enemy waves',
                width=1280,
                height=720,
            )
        ),
        (
            'coffins',
            'All 4 coffin locations',
            '<p>Four character coffins are hidden across Dracula\'s Castle. Leon Belmont and Julius Belmont can be opened right away; the third coffin (Vlad Tepes Dracula) opens when Richter Belmont reaches the Throne Room with King\'s Gate—before the Death fight that drops the Black Disk—while the fourth coffin (Reinhardt Schneider) opens in the lower castle after Dracula and the Black Disk unlock the deeper wings.</p>'
            + table(
                ['#', 'Character', 'Biome', 'Map Location', 'Requirement'],
                [(str(c['order']), c['character'], c['biome'], c['location'], c['prereq']) for c in coffins]
            )
            + '<p>Looking for every non-coffin character unlock and Update 1.14 secret? Use our <a href="/vampire-survivors/ode-to-castlevania-codes/">Ode to Castlevania codes and all 96 characters guide</a>.</p>'
        ),
        (
            'items',
            'Floor pickups, boss drops, and Yellow Sign items',
            '<p>Use this summary to decide which weapons to grab off the floor instead of spending level-up slots. After obtaining the <strong>Serpent Gate</strong>, all four Clockwork weapons spawn permanently inside the Clock Tower.</p>'
            + table(
                ['Pickup Group', 'Items Included'],
                [(p['category'], p['items']) for p in pickups]
            )
            + '<p>Pair floor weapons with the right passives using the <a href="/vampire-survivors/ode-to-castlevania-evolutions/">Ode to Castlevania all 60 evolutions and 1.14 unions chart</a>. Need the <a href="/vampire-survivors/infinite-corridor/">Yellow Sign prerequisite route</a> first for Silver Ring, Gold Ring, and Metaglios? Follow our base-game ring guide.</p>'
        ),
    ]

    faqs = [
        (
            'Where is the Castlevania Map relic in Vampire Survivors?',
            'Walk southwest from the Ode to Castlevania starting point into the Forest biome, directly west of the Stone Rose boss trap. Picking up the scroll permanently adds the detailed castle layout to your pause menu.'
        ),
        (
            'Why is my Ode to Castlevania map still blank after picking it up?',
            'You must own the base-game Milky Way Map relic from Dairy Plant before the Castlevania Map functions. Collect Milky Way Map first, then pause again inside Ode to Castlevania.'
        ),
        (
            'How do I open the bottom and lower castle areas in Ode to Castlevania?',
            'Unlock King\'s Gate from Abaddon, enter the Throne Room as Richter Belmont to defeat Death and claim the Black Disk, then follow the opened Sewer path to Menace (Serpent Gate) and Eligor (Beast Gate).'
        ),
        (
            'How do I unlock the Master Librarian merchant in every stage?',
            'Obtain the Black Disk and all six Gate Keys, defeat Beelzebub in the far northwest for Pile of Secrets, then defeat the newly spawned Treant boss southeast of the starting woods to collect Wood Carving Score.'
        ),
    ]

    return (
        route,
        otc_shell(
            route=route,
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · ODE TO CASTLEVANIA MAP',
            title='Ode to Castlevania Map: Gates, Relics & Coffins',
            desc='Find the Castlevania Map relic southwest of start, track all 9 biomes, 6 Gate Keys, 11 relics, and 4 coffins in Vampire Survivors Ode to Castlevania.',
            h1='Vampire Survivors Ode to Castlevania Map: Relics, Gates & Coffins',
            answer=answer,
            lead_block=hero,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/otc-map-pickup.webp',
        ),
    )


def evolutions_page(data, table):
    route = '/vampire-survivors/ode-to-castlevania-evolutions/'
    evos = data['evolutions']
    counts = data['meta']['counts']
    std_evos = [e for e in evos if e['type'] == 'Evolution']
    max_pass_count = sum(1 for e in std_evos if e['passive_max'])
    self_evo_count = sum(1 for e in std_evos if 'self-evolves' in e['requirement'])
    any_pass_count = len(std_evos) - max_pass_count - self_evo_count

    answer = (
        f'<p><strong>Ode to Castlevania includes {counts["evolutions_total"]} total weapon recipes: '
        f'{counts["evolutions_standard"]} standard evolutions, {counts["unions_total"]} weapon unions '
        f'(including 15 catalogued in Update 1.14), and {counts["gifts_total"]} Gifts.</strong> '
        f'Unlike early base-game weapons, {max_pass_count} Castlevania evolutions require their matching passive at <strong>Max level</strong>—check the requirement column below before opening a chest.</p>'
    )

    lead_summary = (
        quick_bar(
            'Jump to filtered Castlevania recipe groups',
            [
                ('/vampire-survivors/ode-to-castlevania-evolutions/?release=Update+1.14#all-recipes', 'Filter Update 1.14 (16) →', 'Pocket Knife & 15 crossover unions'),
                ('/vampire-survivors/ode-to-castlevania-evolutions/?maxreq=max#all-recipes', 'Filter Max-Passive Evos →', 'Spellbooks, Glyphs & Claimh Solais'),
                ('/vampire-survivors/ode-to-castlevania-codes/', '113 OTC Codes & 96 Chars →', 'Copy spells & filter character unlocks'),
                ('/vampire-survivors/evolutions/', 'Base Game 33 Evolutions →', 'Filter base-game union partners'),
            ],
        )
        + table(
        ['Recipe Type', 'Count', 'Key Rule to Watch'],
        [
            ('Standard Evolutions', f'{counts["evolutions_standard"]} recipes', f'{any_pass_count} accept any passive level, {max_pass_count} require a Max-level passive, and {self_evo_count} self-evolve (Alucart Sworb, Confodere, Vol Confodere). Includes Update 1.14 Pocket Knife + Max Torrona\'s Box -> Claimh Solais.'),
            ('Weapon Unions', f'{counts["unions_total"]} recipes', '3 launch unions (Trinum Custodem, Power of Sire, Clock Tower) plus 15 catalogued Update 1.14 crossover unions pairing Castlevania weapons with evolved base-game weapons.'),
            ('Gifts', f'{counts["gifts_total"]} recipes', 'Alucard Shield requires Alucard Swords + 6 maxed passives + 6 evolutions + a chest; Universitas combines Vol Luminatio + Vol Umbra via chest.'),
        ],
    ))

    groups = [
        'Whip', 'Coat of Arms', "Belnades' Spellbook", 'Arms & Shields',
        'Glyphs', 'Weapon Union (Launch)', 'Weapon Union (1.14)', 'Gift',
    ]
    rows_html = []
    for idx, e in enumerate(evos, 1):
        rel_badge = ' <span class="badge-114">1.14</span>' if e['release'] == 'Update 1.14' else ''
        max_flag = 'max' if e['passive_max'] else 'any'
        rows_html.append(
            f'<tr data-row data-order="{idx}" data-name="{escape(e["base"], quote=True)}" '
            f'data-group="{escape(e["group"], quote=True)}" data-release="{escape(e["release"], quote=True)}" '
            f'data-maxreq="{max_flag}">'
            f'<td><strong>{escape(e["base"])}</strong>{rel_badge}</td>'
            f'<td>{escape(e["requirement"])}</td>'
            f'<td><strong>{escape(e["result"])}</strong></td>'
            f'<td>{escape(e["group"])}</td>'
            f'<td>{escape(e["release"])}</td>'
            f'</tr>'
        )

    toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="otc-evo-table">'
        '<div class="filter-field"><label for="evo-search">Search weapon, passive or result</label>'
        '<input id="evo-search" type="search" data-search placeholder="e.g. Claimh Solais, Spinach, Whip"></div>'
        '<div class="filter-field"><label for="evo-group">Weapon group</label>'
        '<select id="evo-group" data-filter="group" data-param="group"><option value="">All 8 groups</option>'
        + ''.join(f'<option value="{escape(g, quote=True)}">{escape(g)}</option>' for g in groups)
        + '</select></div>'
        '<div class="filter-field"><label for="evo-release">Release batch</label>'
        '<select id="evo-release" data-filter="release" data-param="release">'
        '<option value="">Launch + Update 1.14</option>'
        '<option value="Launch">Launch (Oct 2024)</option>'
        '<option value="Update 1.14">Update 1.14 (Oct 2025)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="evo-maxreq">Passive requirement</label>'
        '<select id="evo-maxreq" data-filter="maxreq" data-param="maxreq">'
        '<option value="">Any requirement</option>'
        '<option value="max">Needs Max-level passive / maxed union</option>'
        '<option value="any">Any passive level or self-evolves</option>'
        '</select></div>'
        '<div class="filter-field"><label for="evo-sort">Sort table</label>'
        '<select id="evo-sort" data-sort>'
        '<option value="default">Default weapon order</option>'
        '<option value="name-asc">Base weapon (A-Z)</option>'
        '<option value="name-desc">Base weapon (Z-A)</option>'
        '<option value="group-asc">Group (A-Z)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {len(evos)} of {len(evos)} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    evo_table = (
        '<div class="table-wrap" role="region" aria-label="Complete Ode to Castlevania 60 weapon evolutions and unions table" tabindex="0">'
        '<table id="otc-evo-table"><thead><tr>'
        '<th scope="col">Base Weapon</th><th scope="col">Required Passive / Partner</th>'
        '<th scope="col">Evolution / Union</th><th scope="col">Group</th><th scope="col">Release</th>'
        '</tr></thead><tbody>'
        + ''.join(rows_html)
        + '<tr class="otc-empty" data-empty hidden><td colspan="5">No matching evolution or union found. Try another weapon name or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    u114_unions = [e for e in evos if e['group'] == 'Weapon Union (1.14)']
    parts = [
        (
            'all-recipes',
            'Filter all 60 Ode to Castlevania evolutions, unions & Gifts',
            '<p>Use the filters below to isolate whips, Belnades\' Spellbooks, Glyphs, or the 16 new recipes added in the October 2025 Update 1.14 DLC expansion. Every weapon in a union must reach its maximum level before opening a qualifying chest.</p>'
            + toolbar
            + evo_table
            + fig(
                '/assets/vampire-survivors/frames/otc-evolutions-combat.webp',
                'Ode to Castlevania forest gameplay showing weapon icons in the HUD, a red boss pentagram on the ground, and an on-screen Rock Riot boss location caption',
                eager=True,
            )
        ),
        (
            'update-114',
            'What Update 1.14 added: Pocket Knife & 15 catalogued Weapon Unions',
            '<p>The free October 2025 Update 1.14 expansion for Ode to Castlevania added three new weapons—<strong>Anura</strong>, <strong>Kaiser Knuckle</strong>, and <strong>Pocket Knife</strong>—alongside one standard evolution (<strong>Pocket Knife + Max Torrona\'s Box → Claimh Solais</strong>) and <strong>15 catalogued Update 1.14 crossover Weapon Unions</strong> (13 were highlighted in the initial release notes, while all 15 verified recipes below combine Castlevania arms with already-evolved base-game weapons):</p>'
            + table(
                ['Castlevania Weapon', 'Evolved Base Weapon', '1.14 Union Result'],
                [(u['base'], u['requirement'].replace(' (All maxed)', ''), u['result']) for u in u114_unions]
            )
            + '<p>To pair these weapons reliably in a run, unlock the Master Librarian merchant via <a href="/vampire-survivors/ode-to-castlevania-map/#gates-relics">Wood Carving Score</a> or use the weapon family spells on our <a href="/vampire-survivors/ode-to-castlevania-codes/">Ode to Castlevania codes page</a>.</p>'
        ),
        (
            'gifts',
            'How Alucard Shield and Universitas Gifts work',
            '<ol>'
            '<li><strong>Alucard Shield (6-slot absorption):</strong> First self-evolve <strong>Alucart Sworb → Alucard Swords</strong>. Then fill your run with <strong>6 max-level passives</strong> and <strong>6 evolved weapons</strong> (counting Alucard Swords). Open a qualifying chest to absorb all six weapons into Alucard Shield, freeing five weapon slots while keeping their attacks active.</li>'
            '<li><strong>Universitas:</strong> Evolve <strong>Luminatio + Max Crown → Vol Luminatio</strong> and <strong>Umbra + Max Attractorb → Vol Umbra</strong>, max both evolved weapons, and open a chest to receive Universitas.</li>'
            '<li><strong>Clock Tower union:</strong> Collect the four Clockwork weapons in the Clock Tower after opening <a href="/vampire-survivors/ode-to-castlevania-map/#gates-relics">Serpent Gate</a>—Endo Gears, Peri Pendulum, Myo Lift, and Epi Head—max all four, and open a chest.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/evolution-chest-1280.webp',
                'Vampire Survivors Treasure Found chest screen ready to open for a weapon evolution or union',
                width=1280,
                height=800,
            )
        ),
        (
            'troubleshoot',
            'Why an Ode to Castlevania weapon will not evolve',
            table(
                ['Symptom', 'Most Common Cause', 'How to Fix It'],
                [
                    ('Spellbook or Glyph stays at max level', f'All 8 Belnades\' Spellbooks, 5 Glyphs, Discus, Hand Grenade, Wine Glass, Mace, Star Flail, Trident, and Pocket Knife ({max_pass_count} recipes total) require a Max-level passive.', 'Keep leveling the matching passive until it hits its maximum rank before opening the next boss chest.'),
                    ('Sonic Whip will not evolve', 'Sonic Whip or Skull O\'Maniac is sealed in Collection, or Skull O\'Maniac is missing.', 'Check Collection seals and verify Skull O\'Maniac is owned; see our Sonic Whip evolution route.'),
                    ('1.14 Union will not trigger', 'The base-game partner weapon is still in its unevolved form.', 'Evolve the base-game partner first (for example, Knife -> Thousand Edge before fusing with Valmanway -> Million Cut).'),
                    ('Chest gave gold or regular upgrades', 'The chest dropped before evolution-eligible waves, or another ready evolution claimed the chest first.', 'Defeat a pentagram trap boss or a later-minute boss for a qualifying evolution chest.'),
                ]
            )
            + '<p>Need base-game evolution pairs like Thousand Edge, Unholy Vespers, or Soul Eater? Open our <a href="/vampire-survivors/evolutions/">base-game weapon evolutions chart</a> or the dedicated <a href="/vampire-survivors/sonic-whip/">Sonic Whip guide</a>.</p>'
        ),
    ]

    faqs = [
        (
            'How many weapon evolutions and unions are in Ode to Castlevania?',
            'Including Update 1.14, Ode to Castlevania has 60 weapon recipes in total: 40 standard evolutions, 18 weapon unions (3 from launch and 15 added in Update 1.14), and 2 Gifts (Alucard Shield and Universitas).'
        ),
        (
            'Which Ode to Castlevania evolutions require a max-level passive item?',
            f'{max_pass_count} standard evolutions require a maxed passive, including all 8 Belnades\' Spellbooks, Globus, Optical Shot, Sonic Dash, Luminatio, Umbra, Discus, Hand Grenade, Wine Glass, Mace, Star Flail, Trident, and Update 1.14\'s Pocket Knife (Max Torrona\'s Box).'
        ),
        (
            'How do you evolve Pocket Knife into Claimh Solais?',
            'Level Pocket Knife to maximum and max out Torrona\'s Box in the same run, then open an evolution-capable treasure chest to obtain Claimh Solais.'
        ),
        (
            'Do 1.14 Ode to Castlevania unions need evolved base-game weapons?',
            'Yes. All 15 Update 1.14 crossover unions combine a maxed Castlevania weapon with an already-evolved base-game weapon—such as Valmanway plus Thousand Edge for Million Cut, or Anura plus Soul Eater for Dark Frogamorphosis.'
        ),
    ]

    return (
        route,
        otc_shell(
            route=route,
            fmt='entry',
            eyebrow='VAMPIRE SURVIVORS · ODE TO CASTLEVANIA EVOLUTIONS',
            title='Ode to Castlevania Evolutions: All 60 Recipes (1.14)',
            desc='Filter all 60 Vampire Survivors Ode to Castlevania weapon recipes: 40 evolutions, 18 unions (15 from Update 1.14), and 2 Gifts with passive checks.',
            h1='Vampire Survivors Ode to Castlevania Evolutions & 1.14 Unions',
            answer=answer,
            lead_block=lead_summary,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/otc-evolutions-combat.webp',
        ),
    )


def codes_page(data, table):
    route = '/vampire-survivors/ode-to-castlevania-codes/'
    chars = data['characters']
    extra = data['extra_spells']
    counts = data['meta']['counts']
    total_spells = len({c['spell'] for c in chars} | {e['spell'] for e in extra})

    answer = (
        f'<p><strong>Enter these {total_spells} unique Ode to Castlevania spell codes in the Secrets menu (unlocked via Forbidden Scrolls of Morbane) to unlock all {counts["characters_total"]} characters, 11 relics, 7 weapon families, and Dark Lord Soma Cruz.</strong> '
        'Every character except <strong>Ruler Sword</strong> (<code class="spell-code">rulersword</code>, spell-only) also has a gameplay unlock route listed alongside its spell below.</p>'
    )

    quick_codes = [
        ('rulersword', 'Ruler Sword (Spell-only character)', 'Update 1.14 · Only obtainable via Secrets spell'),
        ('entityofchaos', 'Castlevania Map relic', 'Requires Milky Way Map to display'),
        ('disobeyalucard', 'Black Disk relic', 'Reveals 20 hidden characters + opens Sewers'),
        ('isthiswhatamanis', 'Pile of Secrets relic', 'Reveals 50 Ode to Castlevania secret hints'),
        ('readerspartita', 'Wood Carving Score relic', 'Summons Master Librarian in all stages'),
        ('becomeanvampiyre', 'Ebony and Crimson Stones', 'Enables 4 Megalo morphs and Megalo secrets'),
        ('doesnthaveuno', 'Richter Belmont', 'Required for the Throne Room showdown'),
        ('notinthisgame', 'Vlad Tepes Dracula', '3rd coffin character in Throne Room'),
        ('draculasdungeon', "Master Librarian's 13 weapons", 'Unlocks Valmanway through Sword Brothers'),
        ('notwhatyouthinkiam', 'Dark Lord Soma Cruz skin', 'Alternative to finishing the OtC Adventure'),
    ]
    quick_rows = ''.join(
        f'<tr><td><code class="spell-code">{escape(code)}</code></td>'
        f'<td><strong>{escape(reward)}</strong></td>'
        f'<td>{escape(note)}</td>'
        f'<td><button type="button" class="copy-btn" data-copy="{escape(code, quote=True)}">Copy</button></td></tr>'
        for code, reward, note in quick_codes
    )
    lead_codes = (
        quick_bar(
            'Jump to filtered Castlevania character tiers',
            [
                ('/vampire-survivors/ode-to-castlevania-codes/?release=Update+1.14#all-characters', 'Filter 16 Patch 1.14 Secrets →', 'Includes spell-only Ruler Sword'),
                ('/vampire-survivors/ode-to-castlevania-codes/?tier=Hidden+(20)#all-characters', 'Filter 20 Hidden Chars →', 'Unlocked after Black Disk'),
                ('/vampire-survivors/ode-to-castlevania-map/', 'Castle Map & 6 Gates →', 'Relics, biomes & 4 coffins'),
                ('/vampire-survivors/codes/', 'Base & 1.17 Spell Codes →', '248 non-Castlevania codes'),
            ],
        )
        + f'<p><strong>{total_spells} verified Ode to Castlevania spells</strong> · Patch 1.17.127 · Updated 30 December 2026</p>'
        '<div class="table-wrap" role="region" aria-label="Most requested Ode to Castlevania spell codes" tabindex="0">'
        '<table><thead><tr><th scope="col">Spell Code</th><th scope="col">Unlocks</th><th scope="col">Notes</th><th scope="col">Copy</th></tr></thead>'
        f'<tbody>{quick_rows}</tbody></table></div>'
    )

    tiers = ['Visible (20)', 'Hidden (20)', 'Secret · Launch (40)', 'Secret · Update 1.14 (16)']
    char_rows = []
    for idx, c in enumerate(chars, 1):
        badge = ' <span class="badge-114">1.14</span>' if c['release'] == 'Update 1.14' else ''
        char_rows.append(
            f'<tr data-row data-order="{idx}" data-name="{escape(c["name"], quote=True)}" '
            f'data-group="{escape(c["tier"], quote=True)}" data-tier="{escape(c["tier"], quote=True)}" '
            f'data-release="{escape(c["release"], quote=True)}">'
            f'<td><strong>{escape(c["name"])}</strong>{badge}</td>'
            f'<td>{escape(c["tier"])}</td>'
            f'<td>{escape(c["unlock"])}</td>'
            f'<td><code class="spell-code">{escape(c["spell"])}</code></td>'
            f'<td><button type="button" class="copy-btn" data-copy="{escape(c["spell"], quote=True)}">Copy</button></td>'
            f'</tr>'
        )

    char_toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="otc-chars-table">'
        '<div class="filter-field"><label for="char-search">Search character, unlock or spell</label>'
        '<input id="char-search" type="search" data-search placeholder="e.g. Dracula, Richter, Genya, rulersword"></div>'
        '<div class="filter-field"><label for="char-tier">Unlock tier</label>'
        '<select id="char-tier" data-filter="tier" data-param="tier"><option value="">All 96 characters</option>'
        + ''.join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in tiers)
        + '</select></div>'
        '<div class="filter-field"><label for="char-release">Release batch</label>'
        '<select id="char-release" data-filter="release" data-param="release">'
        '<option value="">Launch (80) + Update 1.14 (16)</option>'
        '<option value="Launch">Launch roster (80)</option>'
        '<option value="Update 1.14">Update 1.14 secrets (16)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="char-sort">Sort order</label>'
        '<select id="char-sort" data-sort>'
        '<option value="default">Character Select order</option>'
        '<option value="name-asc">Name (A-Z)</option>'
        '<option value="name-desc">Name (Z-A)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {len(chars)} of {len(chars)} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    char_table = (
        '<div class="table-wrap" role="region" aria-label="All 96 Ode to Castlevania characters and spell codes" tabindex="0">'
        '<table id="otc-chars-table"><thead><tr>'
        '<th scope="col">Character</th><th scope="col">Tier</th><th scope="col">Gameplay Unlock / Secret Hint</th>'
        '<th scope="col">Spell Code</th><th scope="col">Copy</th>'
        '</tr></thead><tbody>'
        + ''.join(char_rows)
        + '<tr class="otc-empty" data-empty hidden><td colspan="5">No matching character or spell found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    extra_rows = ''.join(
        f'<tr><td>{escape(e["category"])}</td>'
        f'<td><strong>{escape(e["name"])}</strong></td>'
        f'<td><code class="spell-code">{escape(e["spell"])}</code></td>'
        f'<td>{escape(e["note"])}</td>'
        f'<td><button type="button" class="copy-btn" data-copy="{escape(e["spell"], quote=True)}">Copy</button></td></tr>'
        for e in extra
    )
    extra_table = (
        '<div class="table-wrap" role="region" aria-label="Relic, weapon family, and skin spell codes" tabindex="0">'
        '<table><thead><tr><th scope="col">Category</th><th scope="col">Reward</th>'
        '<th scope="col">Spell Code</th><th scope="col">Effect</th><th scope="col">Copy</th></tr></thead>'
        f'<tbody>{extra_rows}</tbody></table></div>'
    )

    parts = [
        (
            'how-to-redeem',
            'How to enter Ode to Castlevania spell codes',
            '<ol>'
            '<li><strong>Own and enable the Ode to Castlevania DLC.</strong> DLC spells will not activate on a copy without the expansion installed.</li>'
            '<li><strong>Open the Secrets menu.</strong> Defeat Sketamari in The Bone Zone to collect the <strong>Forbidden Scrolls of Morbane</strong> permanently (see our <a href="/vampire-survivors/secret-characters/#menu">Secrets menu unlock route</a>).</li>'
            '<li><strong>Select Cast Spell at the bottom of Secrets.</strong> Type or paste the exact lowercase string without spaces or quotes—for example, <code class="spell-code">rulersword</code>.</li>'
            '<li><strong>Confirm the chime and check Character Selection.</strong> Spells bypass unlock conditions immediately and are listed by the developer in the game\'s built-in Cast Spell system.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/otc-secrets-menu.webp',
                'Ode to Castlevania gameplay showing Simon Belmont unlock requirement and spell code peterdante alongside castle map markers',
                eager=True,
            )
        ),
        (
            'all-characters',
            'All 96 Ode to Castlevania characters & spell codes',
            '<p>The roster is split into four layers: <strong>20 Visible</strong> characters shown in Character Selection right away (each still requires completing its listed gameplay unlock—such as opening a coffin, collecting post-gate pickups, defeating a boss, evolving weapons, or clearing a stage—before purchase), <strong>20 Hidden</strong> characters revealed by the Black Disk, <strong>40 Launch Secrets</strong> unlocked via Pile of Secrets and Ebony &amp; Crimson Stones, and <strong>16 Update 1.14 Secrets</strong> added in October 2025. Because <code class="spell-code">twinnado</code> covers both Stella &amp; Loretta Lecarde and Stella Lecarde while <code class="spell-code">cooltwin</code> covers both Loretta &amp; Stella Lecarde and Loretta Lecarde, the 96 character rows correspond to <strong>94 unique character spells</strong> (plus 19 relic, weapon-family, and skin spells below for <strong>113 unique spells total</strong>).</p>'
            + char_toolbar
            + char_table
            + fig(
                '/assets/vampire-survivors/castlevania-roster-1280.webp',
                'Vampire Survivors Ode to Castlevania Character Selection screen displaying Belmonts, Morris, Belnades, and Alucard',
                width=1280,
                height=720,
            )
        ),
        (
            'relic-weapon-spells',
            'Relic, weapon family, and skin spell codes (19 codes)',
            '<p>Beyond character unlocks, 19 additional spells unlock every castle Gate Key, map relic, weapon selector family, and the Dark Lord Soma Cruz skin.</p>'
            + extra_table
            + '<p>Prefer unlocking gates and weapons through normal runs? Follow the <a href="/vampire-survivors/ode-to-castlevania-map/">Ode to Castlevania map and gate route</a> and our <a href="/vampire-survivors/ode-to-castlevania-evolutions/">all 60 weapon evolutions guide</a>.</p>'
        ),
        (
            'update-114-notes',
            'Update 1.14 secret highlights & Ruler Sword rule',
            '<ul>'
            '<li><strong>Ruler Sword is spell-only:</strong> Its official Secrets hint reads "Spell the ruler\'s word." Entering <code class="spell-code">rulersword</code> is the intended unlock method.</li>'
            '<li><strong>Chaos requires all prior launch secrets:</strong> Its spell is the 55-character Roman-numeral string <code class="spell-code">iiiiiiivvviviiviiiixxxixiixiiixivxvxvixviixviiixixxxxxi</code>.</li>'
            '<li><strong>Jiangshi spell length:</strong> Type <code class="spell-code">hop</code> thirteen times consecutively (<code class="spell-code">hophophophophophophophophophophophophop</code>) or use the Copy button in the table above.</li>'
            '<li><strong>Pair character unlocks:</strong> Stella &amp; Loretta Lecarde and Jonathan &amp; Charlotte share the Sanctuary twin-souls secret during normal play, while each individual spell unlocks its named character directly.</li>'
            '</ul>'
        ),
    ]

    faqs = [
        (
            'How many characters are in Vampire Survivors Ode to Castlevania?',
            'There are 96 playable characters in total: 20 visible characters, 20 hidden characters revealed by the Black Disk, 40 launch secret characters, and 16 additional secret characters added in Update 1.14.'
        ),
        (
            'Which Ode to Castlevania character can only be unlocked with a spell code?',
            'Ruler Sword, added in Update 1.14, can only be unlocked by entering the spell rulersword inside the Secrets menu.'
        ),
        (
            'Do Ode to Castlevania spell codes disable achievements?',
            'No. Cast Spell is a built-in Vampire Survivors accessibility feature unlocked through the Forbidden Scrolls of Morbane and does not lock out normal progression or Steam achievements.'
        ),
        (
            'Why is a Castlevania spell code not working when I type it?',
            'Verify that the Ode to Castlevania DLC is installed and enabled on your platform, remove all spaces or quotation marks, and check long strings like Chaos or Jiangshi using the Copy button.'
        ),
    ]

    return (
        route,
        otc_shell(
            route=route,
            fmt='codes',
            eyebrow='VAMPIRE SURVIVORS · ODE TO CASTLEVANIA CODES & ROSTER',
            title='Ode to Castlevania Codes & All 96 Character Unlocks',
            desc='Copy all 113 Ode to Castlevania spell codes and unlock all 96 characters in Vampire Survivors, including the 16 Update 1.14 secrets and Ruler Sword.',
            h1='Vampire Survivors Ode to Castlevania Codes & All 96 Characters',
            answer=answer,
            lead_block=lead_codes,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/otc-secrets-menu.webp',
        ),
    )


def pages(shell, ext, table):
    data = load_data()
    return [
        map_page(data, table),
        evolutions_page(data, table),
        codes_page(data, table),
    ]
