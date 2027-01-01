"""PokeRogue original-host play hub, interactive tools and researched guides (v3.142 benchmark upgrade, 2026-12-31)."""
from pathlib import Path
from html import escape
import hashlib
import json
import struct
import subprocess
import sys
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = '/pokerogue/'
SOURCE = 'https://github.com/pagefaultgames/pokerogue/blob/v1.12.3.1/src/data/mystery-encounters/encounters/'
RELEASE = 'https://github.com/pagefaultgames/pokerogue/blob/v1.12.3.1/src/'
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
SHELL_TOP = '<a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="/pokerogue/"><img src="/assets/pokerogue/logo.svg" width="36" height="36" alt="">PokeRogue</a><nav class="desktop-nav" aria-label="PokeRogue tasks"></nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="PokeRogue tasks"></nav></details></div></header>'


def lf_hash8(rel_path: str) -> str:
    p = ROOT / rel_path.lstrip('/')
    if not p.is_file():
        raise FileNotFoundError(f'Missing versioned asset: {p}')
    raw = p.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def read_image_size(rel_path: str) -> tuple:
    p = ROOT / 'assets/pokerogue' / rel_path.lstrip('/')
    if not p.is_file():
        raise FileNotFoundError(f'Missing pokerogue image: {p}')
    data = p.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n' and len(data) >= 24:
        return struct.unpack('>II', data[16:24])
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        chunk = data[12:16]
        if chunk == b'VP8X' and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], 'little')
            h = 1 + int.from_bytes(data[27:30], 'little')
            return w, h
        if chunk == b'VP8 ' and len(data) >= 30:
            w, h = struct.unpack('<HH', data[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if chunk == b'VP8L' and len(data) >= 25:
            b0, b1, b2, b3 = data[21:25]
            w = 1 + (((b1 & 0x3F) << 8) | b0)
            h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
            return w, h
    raise ValueError(f'Unsupported image format: {rel_path}')


def safe_jsonld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def head_css() -> str:
    tv = lf_hash8('/assets/pokerogue/theme.css')
    return (
        '<link rel="icon" href="/assets/pokerogue/favicon.svg" type="image/svg+xml">'
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/pokerogue/theme.css?v={tv}">'
    )


def tools_script_tag() -> str:
    v = lf_hash8('/assets/pokerogue/tools.js')
    return f'<script defer src="/assets/pokerogue/tools.js?v={v}"></script>'


def link(url, label):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def section(id, title, body):
    return f'<section id="{id}"><h2>{title}</h2>{body}</section>'


def table(head, rows, label='Reference table', table_id=None, row_attrs=None, empty_row=None):
    tid = f' id="{escape(table_id, quote=True)}"' if table_id else ''
    trs = []
    for idx, row in enumerate(rows):
        ra = ''
        if row_attrs and idx < len(row_attrs) and row_attrs[idx]:
            ra = ' ' + ' '.join(f'{k}="{escape(str(v), quote=True)}"' for k, v in row_attrs[idx].items())
        trs.append(f'<tr{ra}>' + ''.join('<td>' + x + '</td>' for x in row) + '</tr>')
    if empty_row:
        em_id, em_text = empty_row
        trs.append(f'<tr id="{escape(em_id, quote=True)}" hidden><td colspan="{len(head)}">{escape(em_text)}</td></tr>')
    return (
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}"><table{tid}><thead><tr>'
        + ''.join('<th>' + x + '</th>' for x in head)
        + '</tr></thead><tbody>'
        + ''.join(trs)
        + '</tbody></table></div>'
    )


def img_tag(rel_path: str, alt: str = '', cls: str = '', eager: bool = False) -> str:
    w, h = read_image_size(rel_path)
    load = 'eager' if eager else 'lazy'
    c = f' class="{escape(cls, quote=True)}"' if cls else ''
    return f'<img src="/assets/pokerogue/{escape(rel_path, quote=True)}" alt="{escape(alt, quote=True)}" width="{w}" height="{h}"{c} loading="{load}">'


def media_grid(items: list) -> str:
    # Default no <figcaption> per SOP 00 §4 & check_game_image_captions.py; descriptive context goes in alt and prose.
    figs = []
    for rel, alt, _cap in items:
        w, h = read_image_size(rel)
        figs.append(f'<figure class="game-image"><img src="/assets/pokerogue/{escape(rel, quote=True)}" alt="{escape(alt, quote=True)}" width="{w}" height="{h}" loading="lazy"></figure>')
    return '<div class="media-grid">' + ''.join(figs) + '</div>'


def entity_strip(items: list) -> str:
    # items: [(img_rel, title, subtitle)]
    cards = []
    for rel, title, sub in items:
        w, h = read_image_size(rel)
        cards.append(
            f'<div class="entity-badge"><img src="/assets/pokerogue/{escape(rel, quote=True)}" alt="" width="{w}" height="{h}" loading="lazy">'
            f'<div><strong>{escape(title)}</strong><span>{escape(sub)}</span></div></div>'
        )
    return '<div class="entity-strip">' + ''.join(cards) + '</div>'


def loadout_card(sprite: str, title: str, subtitle: str, slots: list, ctas: list) -> str:
    # slots: [(icon_rel, label, value)], ctas: [(href, text, secondary)]
    sw, sh = read_image_size(sprite)
    slot_html = []
    for icon, k, v in slots:
        iw, ih = read_image_size(icon)
        slot_html.append(
            f'<div class="loadout-slot"><img src="/assets/pokerogue/{escape(icon, quote=True)}" alt="" width="{iw}" height="{ih}" loading="eager">'
            f'<div><span class="slot-k">{escape(k)}</span><span class="slot-v">{escape(v)}</span></div></div>'
        )
    cta_html = ''.join(
        f'<a class="button{" secondary" if sec else ""}" href="{escape(href, quote=True)}">{escape(txt)}</a>'
        for href, txt, sec in ctas
    )
    return (
        f'<div class="loadout"><div class="loadout-head">'
        f'<img class="loadout-sprite" src="/assets/pokerogue/{escape(sprite, quote=True)}" alt="" width="{sw}" height="{sh}" loading="eager">'
        f'<div class="loadout-title"><strong>{escape(title)}</strong><span>{escape(subtitle)}</span></div></div>'
        f'<div class="loadout-grid">{"".join(slot_html)}</div>'
        f'<div class="loadout-cta">{cta_html}</div></div>'
    )


def next_actions(items: list) -> str:
    # items: [(href, title, desc)]
    links = ''.join(
        f'<a class="next-action" href="{escape(href, quote=True)}"><strong>{escape(title)}</strong><span>{escape(desc)}</span></a>'
        for href, title, desc in items
    )
    return f'<nav class="next-actions" aria-label="Next steps and linked tools">{links}</nav>'


def faq_section(faqs: list, heading: str = 'Frequently asked questions') -> str:
    items = ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faqs
    )
    return f'<section id="faq"><h2>{escape(heading)}</h2><div class="pr-faq-list">{items}</div></section>'


def ref_data():
    return json.loads((ROOT / 'data/pokerogue-reference.json').read_text(encoding='utf8'))


def shell(route, page, body_cls, extra_head, main, og_type='article', data_format='other'):
    """分页/首页/信任页共用外壳；导航与页脚由 register_page.py 最后填充。"""
    t = escape(page['title'])
    d = escape(page['description'], quote=True)
    img = page.get('image', 'original-menu.png')
    df = f' data-format="{escape(data_format, quote=True)}"' if data_format else ''
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{t}</title>'
        f'<meta name="description" content="{d}"><link rel="canonical" href="https://megabonk.org{route}"><meta property="og:title" content="{t}">'
        f'<meta property="og:description" content="{d}"><meta property="og:type" content="{og_type}"><meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org/assets/pokerogue/{img}">{head_css()}{extra_head}</head>'
        f'<body class="guide-layout pr-theme {body_cls}"{df}>{SHELL_TOP}{main}<footer class="footer"></footer></body></html>'
    )


PAGE_FAQS = {}


def render(
    slug, title, desc, h1, lead, parts, img, alt, caption, *,
    checked='31 December 2026', patch='v1.12.3.1', data_format='other',
    above_fold='', actions=None, faqs=None, extra_head=''
):
    toc_items = list(parts)
    faq_html = ''
    if faqs:
        faq_html = faq_section(faqs)
        toc_items.append(('faq', 'FAQ', ''))
        PAGE_FAQS[f'pokerogue/{slug}/index.html'] = [q for q, _ in faqs]
    else:
        PAGE_FAQS[f'pokerogue/{slug}/index.html'] = []
    toc = ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in toc_items)
    act_html = next_actions(actions) if actions else ''
    header_extra = above_fold if data_format in ('build', 'database') or 'pr-tool' in above_fold else ''
    prose_lead_extra = '' if header_extra else above_fold
    # Place prose_lead_extra + next-actions immediately after the first section so mobile 390px first H2 lands inside the first viewport (HERO <844px)
    sections_html = [section(*p) for p in parts]
    if sections_html:
        body = sections_html[0] + prose_lead_extra + act_html + ''.join(sections_html[1:]) + faq_html
    else:
        body = prose_lead_extra + act_html + faq_html
    w, h = read_image_size(img)
    credit = f'<figcaption>{caption}</figcaption>' if caption else ''
    fig = f'<figure class="game-image"><img src="/assets/pokerogue/{escape(img, quote=True)}" alt="{escape(alt, quote=True)}" width="{w}" height="{h}" loading="eager">{credit}</figure>'
    main = (
        f'<main class="wrap" id="main"><header class="article-head" id="guide"><p class="eyebrow">PokéRogue · Independent guide</p><h1>{h1}</h1>'
        f'<p class="answer">{lead}</p><p class="byline">Megabonk.org · Updated {checked}{(" · Patch " + patch) if patch else ""}</p>'
        f'{header_extra}</header>'
        f'<div class="article-layout"><nav class="toc" aria-label="On this page">{toc}</nav><article class="prose">{fig}{body}<p><a href="#guide">Back to top</a></p></article></div></main>'
    )
    return shell(BASE + slug + '/', {'title': title, 'description': desc, 'image': img}, 'pr-guide', extra_head, main, data_format=data_format)


# ================= 3 NEW HIGH-SIGNAL SINGLE-ENTITY PAGES (2026-12-31) =================

def rayquaza_rival():
    card = loadout_card(
        '384-mega.png',
        'Wave 195 Mega Rayquaza Counter Core + Player Carry Build',
        'Classic Wave 145 (Lv 129 Shiny, 3 boss bars) & Wave 195 (Lv 200 Mega, Delta Stream, BST 780) · v1.12.3.1',
        [
            ('959.png', 'Primary Pivot', 'Tinkaton (Fairy/Steel) blocks Dragon STAB & punishes switches'),
            ('934.png', 'Boss Bar Drainer', 'Garganacl (Salt Cure) shreds multi-segment HP shields every turn'),
            ('282.png', 'Fairy / Ice Burst', 'Gardevoir or Ice Beam user (2× under Delta Stream, not 4×)'),
            ('530.png', 'Steel Tank / Hazard', 'Excadrill (Stealth Rock + Rock/Steel pressure on Rival switches)'),
            ('x_speed.png', 'Wave 191–194 Prep', 'Stack X Speed + X Sp. Def + X Attack/Sp. Atk for 5-wave duration'),
            ('mega_bracelet.png', 'Player Carry Trigger', 'Rayquaza (9 pts) + Rayquazite · Passive: Unnerve · Dragon Dance'),
        ],
        [
            ('/pokerogue/dna-splicers/?preset=tinkaton-dachsbun', 'Test Tinkaton + Dachsbun Fusion →', False),
            ('/pokerogue/form-items/?q=Rayquaza', 'Check Rayquazite Trigger', True),
        ],
    )
    actions = [
        ('/pokerogue/dna-splicers/?preset=rayquaza-shedinja', 'Rayquaza Fusion Calc', 'Preview Rayquaza + Shedinja stats & type chart'),
        ('/pokerogue/biomes/?from=town&to=fairy-cave', 'Route to Fairy Cave', 'Shortest Map path for Fairy counters'),
        ('/pokerogue/form-items/?q=Rayquaza', 'Rayquazite Lookup', 'Filter Mega Bracelet & Rayquazite rules'),
        ('/pokerogue/eternatus/', 'Next: Wave 200 Eternatus', 'Full Phase 1 & Eternamax counter table'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Schedule', 'All fixed Rival, Evil Boss & E4 milestones'),
    ]
    frames = media_grid([
        ('frames/wave-195-mega-rayquaza-boss.webp', 'Classic Wave 195 Rival battle against Tier-2 Shiny Mega Rayquaza Level 200 with Delta Stream active', 'Wave 195 live HUD: Rival sends out Tier-2 Blue Shiny Mega Rayquaza (Lv 200) under Delta Stream.'),
        ('frames/wave-195-rival-gmax-battle.webp', 'Wave 195 Rival battle in End biome showing stacked shop items and Gigantamax Venusaur facing Rival starter', 'Rival’s full 6-slot Wave 195 roster starts with a 3-bar Starter and 2-bar Regional Bird before Mega Rayquaza.'),
    ])
    parts = [
        ('boss-diff', 'Wave 145 vs Wave 195 Rival Rayquaza exact stats',
         '<p>Your Rival (Ivy/Finn) introduces a guaranteed Tier-2 Blue Shiny Rayquaza in <strong>Slot 6</strong> on Wave 145 and Mega Evolves it on Wave 195 (checked against <code>rival-party-config.ts</code> in v1.12.3.1). Because it belongs to a trainer, <strong>you cannot catch Rival’s Rayquaza</strong> even with a Master Ball.</p>'
         + frames
         + table(['Attribute', 'Wave 145 (Rival Battle 5)', 'Wave 195 (Rival Battle 6)'], [
             ('Form & Shiny', 'Tier-2 Blue Shiny Rayquaza (Normal)', 'Tier-2 Blue Shiny Mega Rayquaza'),
             ('Level', 'Lv 129 (Slots 3–4 Lv 125, Slot 5 Lv 127)', 'Lv 200 (Slots 3–5 Lv 189)'),
             ('Boss HP Segments', 'Forced 3 boss bars', '<strong>4 boss bars</strong> (computed via encounter boss segment formula; Starter has 3 bars, Bird has 2 bars)'),
             ('Ability', 'Air Lock (suppresses weather effects)', 'Delta Stream (strong winds remove Flying weaknesses while active and unsuppressed)'),
             ('Base Stats (BST)', '105 / 150 / 90 / 150 / 90 / 95 (680)', '105 / 180 / 100 / 180 / 100 / 115 (780)'),
             ('Ice / Rock / Electric damage', '4× Ice · 2× Rock · 1× Electric · 2× Fairy/Dragon', '<strong>2× Ice · 1× Rock · 0.5× Electric</strong> (while Delta Stream holds) · 2× Fairy/Dragon'),
         ], 'Wave 145 vs Wave 195 Rival Rayquaza')),
        ('delta-stream', 'Why Delta Stream breaks normal Ice & Rock checks',
         '<p>On Wave 195, Mega Rayquaza’s <strong>Delta Stream</strong> cancels the Flying-type weaknesses to Ice, Rock and Electric. Ice moves drop from 4× to 2×, Rock drops from 2× to neutral 1×, and Electric deals resisted 0.5× damage. Meanwhile, its 180 Attack, 180 Sp. Atk and 115 Speed punish slow Ice-types with V-create, Hurricane, Dragon Ascent or Outrage.</p>'
         '<ol><li><strong>Buy X Items on Waves 191–194:</strong> Every X Speed, X Sp. Def, X Attack or X Sp. Atk lasts 5 waves—meaning anything bought from Wave 191 onward stays active for the entire Wave 195 battle.</li><li><strong>Set Stealth Rock early:</strong> Rival switches aggressively when facing a Fairy or Steel immunity. Stealth Rock chips Mega Rayquaza’s first boss bar every time it pivots in.</li><li><strong>Force switches with a Fairy + Steel core:</strong> Lead or pivot a Fairy-type on Dragon moves (Outrage locks Rayquaza into an immunity or forces a switch), then pivot Steel on Flying/Fairy answers while watching for Fire coverage.</li></ol>'),
        ('counters', 'Best non-legendary counters & budget alternatives',
         entity_strip([
             ('959.png', 'Tinkaton (Fairy/Steel)', 'Dragon immune + Gigaton Hammer / Play Rough'),
             ('934.png', 'Garganacl (Rock)', 'Sturdy + Salt Cure drains boss bars'),
             ('282.png', 'Gardevoir (Psychic/Fairy)', 'Moonblast + Calm Mind setup'),
             ('530.png', 'Excadrill (Ground/Steel)', 'Stealth Rock + fast Iron Head / Rock Slide'),
             ('384.png', 'Rayquaza (Base, Wave 145)', 'Air Lock · 4× Ice weakness before Mega'),
         ])
         + table(['Missing Role', 'Budget Replacement', 'Trade-off to manage'], [
             ('Tinkaton (Fairy/Steel)', 'Klefki, Mawile, or Dachsbun + Excadrill pivot', 'Needs a second slot to cover both Dragon and Flying/Fire hits.'),
             ('Garganacl (Salt Cure)', 'Venusaur / Whimsicott (Leech Seed) or Ghost Curse', 'Grass-types must survive Flying STAB; apply Leech Seed on a switch-in.'),
             ('Fast Ice Sweeper (Weavile / Baxcalibur)', 'Primal Kyogre (Ice Beam) or Cloyster (Skill Link Icicle Spear)', 'Multi-hit Icicle Spear breaks multiple boss shields in one turn once X Speed is active.'),
         ], 'Wave 195 counter alternatives')),
        ('player-build', 'Player Rayquaza & Mega Rayquaza Carry Build (Classic & Endless)',
         '<p>Once you hatch Rayquaza from a Legendary Egg (or catch it in wild Space/rare tables), it is one of the highest-ceiling carries in v1.12.3.1. Unlike mainline Pokémon games, PokeRogue requires holding the <strong>Mega Bracelet</strong> and then rolling <strong>Rayquazite</strong> (Rogue tier) in the shop rather than knowing Dragon Ascent alone.</p>'
         + table(['Build Element', 'Verified v1.12.3.1 Value', 'How to play it'], [
             ('Starter Cost', '9 pts (8 after 1st reduction, 7 after 2nd)', 'Pair with a 1-pt Pickup/Pokérus utility slot in Classic, or a 3-pt Shiny/support after cost reduction.'),
             ('Passive Ability', 'Unnerve (both Normal & Mega forms)', 'Stops Wave 145/195/200 bosses and Endless enemies from eating healing or stat-boosting Berries.'),
             ('Egg Moves (v1.12.3.1)', 'V-create, Nasty Plot, Core Enforcer, Dragon Darts (Rare)', 'Dragon Darts breaks multi-bar shields cleanly; V-create melts Steel-types; Core Enforcer suppresses enemy abilities.'),
             ('Level-Up Core (4-Move Set)', 'Dragon Dance (Lv 35), Dragon Ascent (Lv 75), Dragon Darts (Egg), V-create (Egg)', 'Run those 4 slots as your main Classic/Endless kit; swap Extreme Speed (Lv 80) in over Dragon Dance or V-create if you prefer priority cleanup.'),
             ('Form Trigger', 'Mega Bracelet → Rayquazite', 'Keep Rayquazite active for 780 BST and Delta Stream; toggle off in Check Team only if you need Air Lock to shut down enemy weather.'),
         ], 'Player Mega Rayquaza build')),
        ('mistakes', 'Common Wave 195 mistakes to avoid',
         '<ul><li><strong>Spending all cash rerolling on Wave 194:</strong> Buying guaranteed X Speed and X Sp. Def beats gambling 10,000+ Pokédollars for one Rogue-tier item.</li><li><strong>Bringing a frail 4× Ice attacker without speed control:</strong> Delta Stream cuts Ice damage to 2×, so an unboosted Ice-type gets outsped and OHKO’d by Dragon Ascent or V-create.</li><li><strong>Throwing Master Balls on Wave 195:</strong> Rival’s Shiny Mega Rayquaza is a trainer Pokémon and cannot be caught—save Master Balls for wild legendaries or eligible Wave 200 Eternatus.</li></ul>'),
    ]
    faqs = [
        ('Can you catch Rival Mega Rayquaza on Wave 195?', 'No. Rival’s Shiny Rayquaza on Wave 145 and Mega Rayquaza on Wave 195 belong to a trainer, so Poké Balls and Master Balls are blocked.'),
        ('Why does Ice only deal 2× damage to Wave 195 Mega Rayquaza?', 'Mega Rayquaza activates Delta Stream, which removes Flying-type weaknesses (Ice, Rock and Electric), leaving only its Dragon-type 2× weakness to Ice, Dragon and Fairy.'),
        ('How do you Mega Evolve your own Rayquaza in PokeRogue?', 'Pick up the Mega Bracelet first, then roll Rayquazite from Rogue-tier shop rewards. Teaching Dragon Ascent alone does not trigger Mega Evolution in PokeRogue.'),
        ('What are Rayquaza’s Passive and Egg Moves in v1.12.3.1?', 'Rayquaza’s Passive is Unnerve in both forms, and its v1.12.3.1 Egg Moves are V-create, Nasty Plot, Core Enforcer and Rare Egg Move Dragon Darts.'),
    ]
    return render(
        'rayquaza-rival',
        'PokeRogue Wave 145 & 195 Mega Rayquaza Boss & Build Guide',
        'Beat Rival Ivy’s Wave 145 Shiny Rayquaza and Wave 195 Mega Rayquaza (Delta Stream), plus the v1.12.3.1 player Mega Rayquaza carry build and egg moves.',
        'Wave 145 & 195 Mega Rayquaza: boss counters & build',
        '<strong>Prepare for Wave 195 Mega Rayquaza (Lv 200, Delta Stream) by buying X Speed and X Sp. Def on Waves 191–194, bringing a Fairy/Steel pivot plus Salt Cure or Stealth Rock, and remembering Ice hits for 2× instead of 4×.</strong> For your own Rayquaza carry, roll Rayquazite after Mega Bracelet and run Dragon Dance + Dragon Ascent + Dragon Darts.',
        parts, '384-mega.png', 'Mega Rayquaza sprite from PokeRogue', '',
        data_format='build', above_fold=card, actions=actions, faqs=faqs,
    )


def kyogre_build():
    card = loadout_card(
        '382-primal.png',
        'Kyogre & Primal Kyogre Carry Build (Classic & Endless)',
        'Cost 9→8→7 · Drizzle → Primordial Sea · Passive: Mold Breaker → Teravolt · v1.12.3.1',
        [
            ('382.png', 'Base → Primal BST', '670 (150 SpA) → 770 (180 SpA / 160 SpD) via Blue Orb'),
            ('blue_orb.png', 'Form Trigger', 'Mega Bracelet → Blue Orb (Primordial Sea nullifies Fire moves)'),
            ('rare_candy.png', 'Core Moveset', 'Water Spout / Origin Pulse + Ice Beam + Hurricane / Wildbolt Storm'),
            ('1018.png', 'Endless Fusion Pivot', 'Primal Kyogre + Archaludon (Water/Dragon + Teravolt + Sturdy; loses Primordial Sea)'),
            ('959.png', 'Classic 10-Pt Partner', '1-pt Pickup/Pokérus (or 2–3 pt Tinkaton / Garganacl after cost cut)'),
            ('lock_capsule.png', 'Shop Priority', 'Mystic Water, Multi-Lens, Leftovers, Soul Dew, Lock Capsule'),
        ],
        [
            ('/pokerogue/dna-splicers/?preset=kyogre-archaludon', 'Open Kyogre + Archaludon in Fusion Calc →', False),
            ('/pokerogue/form-items/?q=Kyogre', 'Verify Blue Orb Rule', True),
        ],
    )
    actions = [
        ('/pokerogue/dna-splicers/?preset=kyogre-archaludon', 'Kyogre Fusion Preset', 'Check Primal Kyogre + Archaludon stats & defenses'),
        ('/pokerogue/biomes/?biome=sea', 'Sea & Seabed Routes', 'Find Water biome loops & Mystic Water targets'),
        ('/pokerogue/form-items/?q=Kyogre', 'Blue Orb Trigger', 'Verify Mega Bracelet & Blue Orb shop pool'),
        ('/pokerogue/endless-guide/', 'Endless 1–5850 Plan', 'Transition from Kyogre carry to Wave 2,500+ Metal Burst'),
        ('/pokerogue/rayquaza-rival/', 'Wave 195 Rayquaza Prep', 'Ice Beam & Primal Sea matchup vs Mega Rayquaza'),
    ]
    frames = media_grid([
        ('frames/endless-sea-wave-103.webp', 'Endless mode Wave 103 in the Sea biome showing stacked charms and enemy tokens', 'Sea biome & Endless progression: Water-boosting rain carries shred Waves 1–2,500 while stacking Shiny and Ability Charms.'),
        ('sea_bg.png', 'Sea biome arena backdrop in PokeRogue where Water-type encounters and bosses appear', 'Sea & Seabed loops supply Mystic Waters, Water-type teammates and rain synergy for Primal Kyogre runs.'),
    ])
    parts = [
        ('stats', 'Kyogre vs Primal Kyogre stats, Passives & Blue Orb (v1.12.3.1)',
         '<p>Kyogre is one of the cleanest solo carries across both Classic (Waves 1–200) and Endless Phase 1 (Waves 1–2,500). In v1.12.3.1, transforming into <strong>Primal Kyogre</strong> via Mega Bracelet + <strong>Blue Orb</strong> upgrades both its regular Ability and its Passive:</p>'
         + frames
         + table(['Attribute', 'Base Kyogre', 'Primal Kyogre (Blue Orb)'], [
             ('Typing', 'Water', 'Water'),
             ('Main Ability', 'Drizzle (summons Rain)', 'Primordial Sea (Heavy Rain: Fire moves fail completely)'),
             ('Passive Ability (v1.12.3.1)', 'Mold Breaker (ignores Water Absorb / Storm Drain / Sturdy)', '<strong>Teravolt</strong> (ignores Water Absorb, Storm Drain, Sturdy, Wonder Guard)'),
             ('Base Stats (HP/Atk/Def/SpA/SpD/Spe)', '100 / 100 / 90 / 150 / 140 / 90 (BST 670)', '100 / 150 / 90 / <strong>180</strong> / <strong>160</strong> / 90 (BST 770)'),
             ('Starter Cost', '9 pts (8 after 1st reduction, 7 after 2nd)', 'Unlocked in-run via Blue Orb after picking Mega Bracelet'),
         ], 'Kyogre vs Primal Kyogre v1.12.3.1')),
        ('moves', 'Best moveset & v1.12.3.1 Egg Move priority',
         '<p>Because Rain makes <strong>Hurricane</strong> and <strong>Wildbolt Storm</strong> bypass accuracy checks, Kyogre’s Egg Moves turn it into a zero-miss spread nuke that deletes Double Battles and Water-resists alike:</p>'
         + table(['Slot', 'Recommended Move', 'Source (v1.12.3.1)', 'Why it wins runs'], [
             ('1. Primary Spread STAB', 'Water Spout (Lv 100) / Origin Pulse (Lv 75)', 'Level-up (Water Pulse Lv 1 → Muddy Water Lv 30 early)', 'Rain-boosted Water Spout OHKOs almost every double wave; keep Origin Pulse or Surf as backup when injured.'),
             ('2. Dragon / Flying Answer', 'Ice Beam (Lv 60) or Freezy Frost (Egg)', 'Level-up Lv 60 / Egg Move', 'Chunks Wave 145/195 Rayquaza and Wave 200 Eternatus; Freezy Frost also resets Eternatus Cosmic Power boosts.'),
             ('3. Water-Resist Coverage', 'Wildbolt Storm (Rare Egg) or Hurricane (Egg)', 'Egg Moves (v1.12.3.1)', 'Both gain 100% accuracy in Rain; Wildbolt Storm is a spread Electric nuke against opposing Water-types.'),
             ('4. Sustain / Setup', 'Calm Mind (Lv 35) or Recover (Egg)', 'Level-up Lv 35 / Egg Move', 'Recover keeps Water Spout at 150 base power; Calm Mind lets Primal Kyogre steamroll Wave 200 Eternatus.'),
         ], 'Kyogre moveset and egg moves')),
        ('teams', 'Classic 10-point starter teams & Endless transition',
         entity_strip([
             ('382-primal.png', 'Primal Kyogre', 'Primary Special Carry (180 SpA)'),
             ('959.png', 'Tinkaton (4→2 pts)', 'Wave 195/200 Fairy/Steel Pivot'),
             ('934.png', 'Garganacl (4→2 pts)', 'Salt Cure + Sturdy Fusion Donor'),
             ('1018.png', 'Archaludon (5→3 pts)', 'Endless Sturdy Metal Burst Base'),
         ])
         + table(['Stage / Budget', 'Recommended Starter Core (Exact Cost ≤10)', 'Execution plan'], [
             ('Base Cost (9 pts, Classic)', 'Kyogre (9) + 1-pt Pickup/Shiny/Pokérus starter = <strong>10 pts</strong>', 'Solo Waves 1–180 with Kyogre, then catch a wild Steel or Fairy type (via <a href="/pokerogue/biomes/?from=town&to=fairy-cave">Fairy Cave</a>) for Wave 200 support.'),
             ('Cost Reduction 1 (8 pts, Classic)', 'Kyogre (8) + Fidough (2) or Zigzagoon (2) = <strong>10 pts</strong>', 'Bring Fidough (evolves to Well-Baked Body Dachsbun) for Wave 200 or Zigzagoon (Pickup) for free berries and Lucky Eggs.'),
             ('Cost Reduction 2 (7 pts, Classic)', 'Kyogre (7) + Fidough (2) + 1-pt Pickup/Shiny (1) = <strong>10 pts</strong>', 'Fits carry + Wave 200 Fire/Dragon wall + utility slot inside 10 points; farm Candies in Classic (3×) with Lures.'),
             ('Endless Waves 1–2,500', 'Primal Kyogre + Pickup + Honey Gather + high-Luck Shinies', 'Over-level with Candy Jars + Rare Candies, stack 4× Shiny Charms, 4× Ability Charms, Mystic Waters and Lock Capsule.'),
             ('Endless Pivot (Wave 2,500+)', 'Pivot to <a href="/pokerogue/dna-splicers/?preset=blissey-garganacl">Blissey + Garganacl</a> Sturdy Metal Burst (note: <a href="/pokerogue/dna-splicers/?preset=kyogre-archaludon">Kyogre + Archaludon</a> replaces Primordial Sea with Sturdy/Stamina)', 'Enemy Damage Reduction Tokens eventually cap direct Water Spout damage; build your Sturdy Metal Burst + Run Away core before Wave 2,500, and remember fusing Kyogre 1st drops its self-set Heavy Rain.'),
         ], 'Kyogre Classic and Endless teams')),
        ('mistakes', 'Common Kyogre mistakes to avoid',
         '<ul><li><strong>Forgetting Passive Mold Breaker / Teravolt:</strong> Unlocking Kyogre’s Passive first lets Water Spout hit Water Absorb, Storm Drain and Sturdy targets cleanly—skip it and Water-immune wilds stall your double-battle sweeps.</li><li><strong>Keeping Water Spout as your only Water move:</strong> Once Kyogre drops below 60% HP, Water Spout loses power; keep Origin Pulse or Surf (or Recover) so chip damage never bricks a boss fight.</li><li><strong>Ignoring Speed Nature / X Speed before Wave 195:</strong> Base 90 Speed is Kyogre’s only weakness—run Timid/Modest with Soul Dew stacks or buy X Speed on Waves 191–194 so Ice Beam moves before Mega Rayquaza.</li></ul>'),
    ]
    faqs = [
        ('How do you get Primal Kyogre in PokeRogue?', 'Pick up the Mega Bracelet (Rogue tier) first, then roll the Blue Orb in later shop rewards. Primal Kyogre stays active until toggled off in Check Team.'),
        ('What is Kyogre’s Passive Ability in PokeRogue v1.12.3.1?', 'Base Kyogre has Mold Breaker and Primal Kyogre upgrades to Teravolt—both ignore Water Absorb, Storm Drain and Sturdy.'),
        ('What are Kyogre’s Egg Moves in v1.12.3.1?', 'Kyogre’s four Egg Moves are Recover, Hurricane, Freezy Frost and Rare Egg Move Wildbolt Storm.'),
        ('How far can Kyogre carry in Endless Mode?', 'With over-leveling (Candy Jars), Mystic Waters and Soul Dew, Primal Kyogre comfortably sweeps Waves 1–2,500 before you pivot to Sturdy Metal Burst or DoT.'),
    ]
    return render(
        'kyogre-build',
        'PokeRogue Kyogre & Primal Kyogre Carry Build Guide',
        'Complete v1.12.3.1 PokeRogue Kyogre & Primal Kyogre build: Blue Orb, Mold Breaker to Teravolt passive, Egg Moves, Classic 10-pt teams and Endless pivot.',
        'PokeRogue Kyogre & Primal Kyogre carry build',
        '<strong>Unlock Kyogre’s Mold Breaker/Teravolt Passive first, chase Mega Bracelet + Blue Orb for 770-BST Primal Kyogre, and pair Rain-boosted Water Spout/Origin Pulse with Ice Beam and Wildbolt Storm.</strong> It clears Classic solo and carries Endless to Wave 2,500 before pivoting to Sturdy Metal Burst.',
        parts, '382-primal.png', 'Primal Kyogre sprite from PokeRogue', '',
        data_format='build', above_fold=card, actions=actions, faqs=faqs,
    )


def clowning_around():
    card = loadout_card(
        'harlequin.png',
        'Clowning Around Decision Card (Waves 80–180 · Ultra Tier)',
        'Verified against clowning-around-encounter.ts (v1.12.3.1) · Disabled in Single-Type Challenges',
        [
            ('806.png', 'Option 1: Battle', 'Double Boss vs Mr. Mime + Blacephalon → Permanent Ability Swap'),
            ('122.png', 'Battle Opening Trap', 'Mr. Mime copies random ability via Role Play; Blacephalon Taunts BOTH slots'),
            ('leftovers.png', 'Option 2: Shuffle Items', 'Picks highest transferable non-berry stack count (ties keep earlier slot); rerolls Berries, Ultra & Rogue items'),
            ('ability_charm.png', 'Option 3: Type Shuffle', 'Replaces/adds Secondary Type for all current party Pokémon (prioritizes coverage moves)'),
            ('x_speed.png', 'Best Default Pick', 'Pick Option 1 if healthy & the rolled ability upgrades a carry or tank'),
            ('map.png', 'Eligibility Window', 'Classic/Challenge Waves 80–180 (blocked in Single-Type runs)'),
        ],
        [
            ('/pokerogue/mystery-encounters/?wave=100', 'Filter All Wave 80–180 Encounters →', False),
            ('/pokerogue/dark-deal/', 'Compare Dark Deal', True),
        ],
    )
    actions = [
        ('/pokerogue/mystery-encounters/?event=clowning-around', 'Open in Encounter Filter', 'Inspect Clowning Around alongside all 31 events'),
        ('/pokerogue/dark-deal/', 'Dark Deal Guide', 'Accept vs Refuse & cost bands (Waves 30–180)'),
        ('/pokerogue/trash-to-treasure/', 'Trash to Treasure Guide', 'Dig 2.5× penalty vs G-Max Garbodor boss'),
        ('/pokerogue/dna-splicers/?preset=blissey-garganacl', 'DNA Splicers Calc', 'Compare ability swaps with fusion inheritance'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Schedule', 'Check upcoming Rival 145/195 & E4 spikes'),
    ]
    parts = [
        ('choices', 'All 3 Clowning Around choices compared (v1.12.3.1)',
         '<p>Clowning Around is an <strong>Ultra-tier Mystery Encounter</strong> eligible from <strong>Wave 80 to 180</strong> in Classic and Challenge runs (disabled in Single-Type Challenges). Before picking, read the exact rolled Ability announced in the Harlequin’s intro dialogue—that is the exact Ability you can permanently transfer after Option 1.</p>'
         + entity_strip([
             ('harlequin.png', 'Harlequin Trainer', 'Announces the rolled Ability before you pick'),
             ('806.png', 'Boss Blacephalon', '2 random distinct types · opens with double Taunt'),
             ('122.png', 'Boss Mr. Mime', 'Opens with Role Play to copy Blacephalon’s ability'),
             ('leftovers.png', 'Item Shuffle Risk', 'Affects Lucky Eggs, Soothe Bells & Golden Eggs'),
         ])
         + table(['Choice', 'What happens immediately', 'When to pick it'], [
             ('Option 1 · Battle Harlequin (Double Boss)', 'Fight Boss Mr. Mime + Boss Blacephalon (with 2 random types & 1 rolled ability). Both your leads are <strong>Taunted</strong> at battle start, and Mr. Mime Role Plays Blacephalon’s ability. Victory offers a permanent Ability override on any 1 party Pokémon.', '<strong>Best default</strong> if your leads use attacking moves (Taunt blocks setup/status) and the announced ability upgrades a teammate (e.g., Sturdy, Magic Guard, Sheer Force, Prankster).'),
             ('Option 2 · Shuffle Held Items', 'Selects the single party Pokémon with the highest <strong>total stack count of transferable non-berry items</strong> (ties keep the earlier party slot), then rerolls all its Berries, Ultra-tier items (including Lucky Eggs &amp; Soothe Bells) and Rogue-tier items (including Golden Eggs) within each pool—stopping early if a tier pool’s max stacks are exhausted. Vitamins &amp; form items are untouched.', 'Only pick if your highest-stack Pokémon holds weak Ultra/Rogue clutter and <strong>does not</strong> rely on Lucky Eggs, Soothe Bells or Leftovers.'),
             ('Option 3 · Shuffle Secondary Types', 'Replaces (or adds) the secondary type of <strong>every Pokémon currently in your party</strong> (including fusions). Prioritizes deduplicated types from non-status attacking moves each Pokémon already knows that differ from its original types, excluding original types on random fallback too.', 'High-variance gamble—only take if you want to skip the boss fight without risking held items, or if your carries hold strong coverage moves like Fairy/Steel/Ground.'),
         ], 'Clowning Around three options')),
        ('boss-fight', 'Option 1 Boss Fight: Mr. Mime + Blacephalon movesets & opening',
         '<p>The battle is a forced Double Battle against two Boss-shielded opponents (v1.12.3.1 source):</p>'
         + table(['Boss Opponent', 'Fixed Moveset (v1.12.3.1)', 'Special Encounter Mechanics'], [
             ('Boss Mr. Mime', 'Teeter Dance, Metronome, Dazzling Gleam, Psychic', 'Starts battle by using <strong>Role Play</strong> on Blacephalon to copy its rolled ability.'),
             ('Boss Blacephalon', 'Trick, Hypnosis, Shadow Ball, Mind Blown', 'Assigned <strong>2 completely random distinct types</strong> plus 1 ability from the 13-ability pool; opens battle by casting <strong>Taunt on both player Pokémon</strong>.'),
         ], 'Clowning Around boss movesets')
         + '<p><strong>Combat tips:</strong> Focus down Blacephalon first before it fires Mind Blown or Hypnosis, and do not rely on Protect, Dragon Dance or Leech Seed on Turn 1 because automatic Taunt blocks status moves immediately. Spread attacks like Surf, Earthquake or Rock Slide bypass single-target confusion from Mr. Mime’s Teeter Dance.</p>'),
        ('ability-pool', 'All 13 abilities in the Option 1 swap pool',
         '<p>Option 1 rolls one Ability from this exact 13-ability pool in v1.12.3.1 (Protean and Magician remain commented out in code). You can decline the swap after winning if you only wanted EXP and shop rewards:</p>'
         + table(['Rolled Ability', 'Best Target Role', 'Value Rating'], [
             ('Sturdy', 'Metal Burst walls, low-bulk sweepers or Wave 200 DoT setters', 'S-tier · guarantees survival against Wave 195/200 OHKOs'),
             ('Magic Guard', 'Life Orb / recoil users, Eternatus stallers immune to Toxic/Leech Seed', 'S-tier · blocks all indirect damage'),
             ('Sheer Force', 'Special/Physical attackers with secondary-effect moves (Ice Beam, Flamethrower, Crunch)', 'S-tier · +30% power on eligible moves'),
             ('Unaware', 'Defensive tanks facing Wave 200 Eternatus Cosmic Power boosts', 'A-tier · ignores boss stat boosts'),
             ('Intimidate / Regenerator / Prankster', 'Support pivots & status setters (Prankster priority Leech Seed/Curse)', 'A-tier · elite Classic & Wave 200 utility'),
             ('Mold Breaker / Download / Guts / Flare Boost / Serene Grace / Opportunist', 'Situational upgrades for carries with weak base abilities (e.g., Pressure, Run Away)', 'B-tier · great on abilities that do nothing in battle'),
         ], 'Clowning Around 13-ability swap pool')),
        ('item-pools', 'Exact Option 2 Ultra & Rogue item shuffle pools',
         '<p>If you choose Option 2, the game only shuffles transferable items on your <strong>single most-equipped Pokémon</strong>. Lucky Eggs and Soothe Bells are treated as Ultra tier, while Golden Eggs are treated as Rogue tier—meaning Option 2 can wipe your EXP/Candy farming stack:</p>'
         + table(['Tier Bucket', 'Items Included in Replacement Pool (Max Stacks)'], [
             ('Ultra Pool (counts Lucky Egg & Soothe Bell)', 'Reviver Seed (1), Golden Punch (5), Attack Type Boosters (99), Quick Claw (3), Wide Lens (3)'),
             ('Rogue Pool (counts Golden Egg)', 'Leftovers (4), Shell Bell (4), Soul Dew (10), Scope Lens (1), Baton (1), Focus Band (5), King’s Rock (3), Grip Claw (5)'),
             ('Berries (11 types)', 'Apicot, Enigma, Ganlon, Lansat, Leppa, Liechi, Lum, Petaya, Salac, Sitrus, Starf'),
         ], 'Clowning Around item shuffle pools')),
    ]
    faqs = [
        ('What waves can Clowning Around appear in PokeRogue?', 'Clowning Around is an Ultra-tier Mystery Encounter eligible from Wave 80 to Wave 180 in Classic and Challenge runs, except Single-Type Challenges.'),
        ('Does Option 2 in Clowning Around delete Lucky Eggs or Soothe Bells?', 'Yes—Lucky Eggs and Soothe Bells count as Ultra-tier transferable items and Golden Eggs count as Rogue-tier items, so Option 2 will reroll them into random items from those pools on your most-equipped Pokémon.'),
        ('Can you refuse the Ability swap after winning the Clowning Around battle?', 'Yes. After beating Boss Mr. Mime and Boss Blacephalon, the game asks Yes/No before applying the rolled ability to a chosen party member.'),
        ('How does Option 3 pick new secondary types?', 'For every party Pokémon, Option 3 prioritizes types matching non-status attacking moves it already knows that differ from its original types, falling back to a random type if none qualify.'),
    ]
    return render(
        'clowning-around',
        'PokeRogue Clowning Around Guide: Choices & Blacephalon',
        'Best choice for PokeRogue Clowning Around (Waves 80–180): Boss Mr. Mime & Blacephalon Taunt fight, 13-ability swap pool, item shuffle traps and type changes.',
        'PokeRogue Clowning Around: best choice & boss guide',
        '<strong>Pick Option 1 (Battle Harlequin) whenever your leads can beat Taunted Double Boss Mr. Mime + Blacephalon and the announced ability upgrades a teammate.</strong> Avoid Option 2 if your carry holds Lucky Eggs, Soothe Bells or Leftovers, and treat Option 3’s party-wide secondary type swap as an emergency skip.',
        parts, '806.png', 'Blacephalon single-frame boss sprite from PokeRogue Clowning Around', '',
        data_format='location', above_fold=card, actions=actions, faqs=faqs,
    )


# ================= 4 UPGRADED INTERACTIVE TOOL PAGES (PROTECTING ORIGINAL TDK!) =================

def dna_splicers():
    rd = ref_data()
    roster = rd['fusion_roster']
    presets = rd['fusion_presets']
    opts_html = ''.join(f'<option value="{escape(r["slug"], quote=True)}">{escape(r["name"])} ({"/".join(r["types"])})</option>' for r in roster)
    opts2_html = ''.join(
        f'<option value="{escape(r["slug"], quote=True)}"{" selected" if r["slug"] == "garganacl" else ""}>{escape(r["name"])} ({"/".join(r["types"])})</option>'
        for r in roster
    )
    opts1_html = ''.join(
        f'<option value="{escape(r["slug"], quote=True)}"{" selected" if r["slug"] == "blissey" else ""}>{escape(r["name"])} ({"/".join(r["types"])})</option>'
        for r in roster
    )
    chips = ''.join(
        f'<button type="button" class="pr-chip" data-fusion-preset="{escape(p["id"], quote=True)}" aria-pressed="false">{escape(p["label"])}</button>'
        for p in presets
    )
    tool_json = safe_jsonld({'roster': roster, 'presets': presets})
    calc_html = (
        '<div class="pr-tool" id="pr-fusion-tool">'
        '<div class="pr-tool-head"><h2>Interactive DNA Splicer Fusion Calculator</h2><span>v1.12.3.1 verified stats · zero-storage URL share</span></div>'
        '<div class="pr-filter-row">'
        f'<div class="pr-filter-field"><label for="pr-fuse-p1">1st Pokémon (Base · keeps Primary Type, Passive, IVs)</label><select id="pr-fuse-p1">{opts1_html}</select></div>'
        f'<div class="pr-filter-field"><label for="pr-fuse-p2">2nd Pokémon (Sacrifice · gives Secondary Type &amp; Main Ability)</label><select id="pr-fuse-p2">{opts2_html}</select></div>'
        '</div>'
        '<div class="pr-tool-actions">'
        '<button type="button" id="pr-fuse-swap" class="secondary">Swap 1st ↔ 2nd</button>'
        '<button type="button" id="pr-fuse-copy" data-label="Copy Share Link">Copy Share Link</button>'
        '</div>'
        f'<div class="pr-chip-row" role="group" aria-label="Popular fusion presets">{chips}</div>'
        '<p class="pr-tool-status" id="pr-fuse-status" aria-live="polite">Select two Pokémon or click a preset above to calculate exact fusion inheritance.</p>'
        '<div class="pr-tool-output" id="pr-fuse-result"></div>'
        f'<script type="application/json" id="pr-fusion-data">{tool_json}</script>'
        '</div>'
    )
    actions = [
        ('/pokerogue/endless-guide/', 'Endless 1–5850 Strategy', 'When to pivot into Sturdy Metal Burst fusions'),
        ('/pokerogue/eternatus/', 'Wave 200 Eternatus Counters', 'Build Dragon + Poison + Fire immunity cores'),
        ('/pokerogue/kyogre-build/', 'Primal Kyogre Carry Build', 'Pair Teravolt Kyogre with Archaludon or Sturdy'),
        ('/pokerogue/rayquaza-rival/', 'Wave 195 Mega Rayquaza', 'Fairy/Steel counter setups for Rival 6'),
        ('/pokerogue/shiny-luck-eggs/', 'Shiny Luck Stacking', 'Combine two shinies into one slot up to SSS (14)'),
    ]
    parts = [
        ('rules', 'DNA Splicers inheritance table (First vs Second Pokémon)',
         '<p><strong>DNA Splicers</strong> (Master-tier shop item) permanently merge two party Pokémon into one slot, freeing a team slot and combining Luck. Always check which Pokémon you pick <strong>first (Base)</strong> versus <strong>second (Sacrifice)</strong>:</p>'
         + entity_strip([
             ('242.png', 'Blissey (1st Base)', '255 Base HP + Fur Coat passive'),
             ('934.png', 'Garganacl (2nd Sacrifice)', 'Sturdy ability + Salt Cure movepool'),
             ('959.png', 'Tinkaton (1st Base)', 'Fairy primary type + Steelworker passive'),
             ('927.png', 'Dachsbun (2nd Sacrifice)', 'Well-Baked Body absorbs Eternatus Fire'),
             ('292.png', 'Shedinja (2nd Sacrifice)', 'Wonder Guard blocks non-super-effective hits'),
         ])
         + table(['Attribute', 'Kept from 1st Pokémon (Base)', 'Taken from 2nd Pokémon (Sacrifice)', 'Combined / Averaged'], [
             ('Typing', 'Primary type (Type 1)', 'Secondary type (or primary if mono-type); falls back to 2nd’s Type 1, then 1st’s Type 2 if duplicate', 'Single type only if no distinct secondary exists'),
             ('Ability & Passive', 'Passive ability (if unlocked)', 'Regular Ability (replaces 1st’s regular ability)', 'Both active at once'),
             ('Base Stats', '—', '—', 'Average of both species’ base stats (rounded up via ceil)'),
             ('Level, IVs & Nature', 'Level, IVs and Nature', 'Discarded', '—'),
             ('Moveset & TMs', 'Keeps moves and learnset', 'Adds moves and learnset', 'Access to both move pools'),
             ('Shiny & Luck', '—', '—', 'Both Luck values add together (up to 14 cap)'),
             ('Held Items', 'Keeps held items', 'Transfers held items to fusion', 'Subject to normal stack caps'),
             ('Unsplicing', 'Returns to party alone', '<strong>Permanently lost</strong>', 'Cannot recover 2nd Pokémon'),
         ], 'DNA Splicers inheritance rules')),
        ('templates', 'Best practical DNA Splicer fusions (click to load in calculator)',
         table(['Mode / Goal', '1st Pokémon (Base)', '2nd Pokémon (Sacrifice)', 'Result & Preset Link'], [
             ('Endless Late-Game', 'Blissey (255 HP, Fur Coat)', 'Garganacl (Sturdy)', 'Survives any Endless hit at 1 HP and reflects lethal Metal Burst. <a href="/pokerogue/dna-splicers/?preset=blissey-garganacl">Load preset →</a>'),
             ('Endless Steel Core', 'Archaludon (Metal Burst)', 'Garganacl (Sturdy + Salt Cure)', 'Steel/Rock Sturdy anchor with passive damage + burst. <a href="/pokerogue/dna-splicers/?preset=archaludon-garganacl">Load preset →</a>'),
             ('Wave 200 Wall', 'Tinkaton (Fairy/Steel primary)', 'Dachsbun (Well-Baked Body)', 'Keeps Fairy/Steel via fallback (BST 493) + Well-Baked Body = Dragon + Poison + Fire triple immunity vs Eternatus. <a href="/pokerogue/dna-splicers/?preset=tinkaton-dachsbun">Load preset →</a>'),
             ('Primal Rain Core', 'Primal Kyogre (Teravolt)', 'Archaludon (Sturdy/Stamina)', 'Water/Dragon bulk (loses Primordial Sea since 2nd gives regular Ability; pair another rain setter if needed). <a href="/pokerogue/dna-splicers/?preset=kyogre-archaludon">Load preset →</a>'),
             ('Luck Compression', 'Any Shiny support / Pickup user', 'Another Shiny bench Pokémon', 'Combines two shinies into one slot so you keep <a href="/pokerogue/shiny-luck-eggs/">party Luck</a> while freeing space.'),
         ], 'Practical fusion templates')),
        ('warnings', 'Mistakes to avoid before splicing',
         '<ul><li><strong>Unsplicing deletes the second Pokémon:</strong> You can unsplice from Check Team to free the base Pokémon, but the second Pokémon disappears for the rest of the run.</li><li><strong>Only the 1st Pokémon can Mega Evolve or Gigantamax:</strong> Always put the form-changing species first (or evolve/transform the 2nd species before splicing).</li><li><strong>Do not fuse a weak-stat Pokémon onto your main carry:</strong> Averaging base stats lowers a 180-SpA Primal Kyogre if paired with a low-stat utility Pokémon.</li><li><strong>Candy gain is split:</strong> Fused Pokémon earn halved Candy friendship per species, so avoid splicing your primary Candy farming target in Classic.</li></ul>'),
    ]
    faqs = [
        ('Which Pokémon should go first in PokeRogue DNA Splicers?', 'Put the Pokémon whose Level, IVs, Nature, Primary Type, Passive Ability and Mega/Gigantamax form you want to keep in the 1st slot; put the Pokémon whose regular Ability (like Sturdy or Huge Power) and Secondary Type you want in the 2nd slot.'),
        ('Does unsplicing return both Pokémon?', 'No. Unsplcing restores only the 1st (Base) Pokémon and permanently deletes the 2nd Pokémon from your current run.'),
        ('Do DNA Splicers stack Shiny Luck?', 'Yes. Both components’ Shiny Luck points add together into the single fused slot, counting toward the party Luck cap of 14 (SSS).'),
    ]
    return render(
        'dna-splicers',
        'PokeRogue DNA Splicers Guide: Fusion Rules, Abilities & Stats',
        'Learn how PokeRogue DNA Splicers work: exact type, ability, passive, base stat, IV, Luck and unsplicing rules plus best Classic and Endless fusions.',
        'PokeRogue DNA Splicers fusion guide',
        '<strong>The 1st Pokémon keeps its Primary Type, Passive, Level, IVs and Nature; the 2nd Pokémon provides the Secondary Type and main Ability; base stats average and Luck values add together.</strong> Use the live calculator below to test any combination or share a ?p1=&amp;p2= link.',
        parts, 'dna_splicers.png', 'DNA Splicers item icon from PokeRogue', '',
        data_format='other', above_fold=calc_html, actions=actions, faqs=faqs, extra_head=tools_script_tag(),
    )


def biomes():
    rd = ref_data()
    blist = rd['biomes']
    from_opts = ''.join(f'<option value="{escape(b["slug"], quote=True)}"{" selected" if b["slug"] == "town" else ""}>{escape(b["biome"])}</option>' for b in blist if b['slug'] != 'end')
    to_opts = ''.join(f'<option value="{escape(b["slug"], quote=True)}"{" selected" if b["slug"] == "space" else ""}>{escape(b["biome"])}</option>' for b in blist)
    quick_routes = [
        ('town:space', 'Town → Space (Legendaries)'),
        ('town:fairy-cave', 'Town → Fairy Cave (Wave 200)'),
        ('town:laboratory', 'Town → Laboratory (Steel/Electric)'),
        ('town:sea', 'Town → Sea (Water/Kyogre)'),
        ('town:wasteland', 'Town → Wasteland (Dragons)'),
    ]
    chips = ''.join(f'<button type="button" class="pr-chip" data-biome-route="{r}">{escape(lbl)}</button>' for r, lbl in quick_routes)
    b_json = safe_jsonld(blist)
    tool_html = (
        '<div class="pr-tool" id="pr-biome-tool">'
        '<div class="pr-tool-head"><h2>Interactive 35-Biome Route Finder &amp; Filter</h2><span>v1.12.3.1 verified exits · BFS shortest path</span></div>'
        '<div class="pr-filter-row">'
        f'<div class="pr-filter-field"><label for="pr-biome-from">Start Biome</label><select id="pr-biome-from">{from_opts}</select></div>'
        f'<div class="pr-filter-field"><label for="pr-biome-to">Target Biome</label><select id="pr-biome-to">{to_opts}</select></div>'
        '<div class="pr-filter-field"><label for="pr-biome-search">Filter Table (Biome, Exit or Boss)</label><input id="pr-biome-search" type="search" placeholder="e.g. Space, Fairy, Rayquaza..."></div>'
        '</div>'
        '<div class="pr-tool-actions">'
        '<button type="button" id="pr-biome-copy" data-label="Copy Share Link">Copy Share Link</button>'
        '<button type="button" id="pr-biome-reset" class="secondary">Reset</button>'
        '</div>'
        f'<div class="pr-chip-row" role="group" aria-label="Popular Map routes">{chips}</div>'
        '<div class="pr-tool-output" id="pr-biome-route"></div>'
        '<p class="pr-tool-status" id="pr-biome-count" aria-live="polite">Showing 35 of 35 biomes.</p>'
        f'<script type="application/json" id="pr-biome-data">{b_json}</script>'
        '</div>'
    )
    actions = [
        ('/pokerogue/biomes/badlands/', 'Badlands Biome Guide', 'Groudon, Landorus & Wasteland loop'),
        ('/pokerogue/biomes/meadow/', 'Meadow & Jungle vs Meadow', 'Shaymin, Blissey & 100% Fairy Cave'),
        ('/pokerogue/biomes/wasteland/', 'Wasteland Dragon Guide', 'Dialga, Regidrago & pseudo-legendaries'),
        ('/pokerogue/biomes/abyss/', 'Abyss Permanent Night', 'Palkia, Yveltal & 50% Space/Wasteland'),
        ('/pokerogue/biomes/slum/', 'Slum Biome Guide', 'Guzzlord, Weavile, Piers & Swamp pivot'),
    ]
    biome_deep_links = {
        'badlands': '/pokerogue/biomes/badlands/',
        'meadow': '/pokerogue/biomes/meadow/',
        'wasteland': '/pokerogue/biomes/wasteland/',
        'abyss': '/pokerogue/biomes/abyss/',
        'slum': '/pokerogue/biomes/slum/',
    }
    rows = []
    rattrs = []
    for b in blist:
        ex_str = ', '.join(b['exits']) if b['exits'] else 'End of Classic (Waves 191–200 forced)'
        boss_str = ', '.join(b.get('notable_bosses', [])) or '—'
        if b['slug'] in biome_deep_links:
            b_cell = f'<a href="{biome_deep_links[b["slug"]]}"><strong>{escape(b["biome"])}</strong> (full guide →)</a>'
        else:
            b_cell = f'<strong>{escape(b["biome"])}</strong>'
        rows.append((b_cell, escape(ex_str), escape(boss_str)))
        rattrs.append({'data-slug': b['slug']})
    frames = media_grid([
        ('frames/endless-sea-wave-103.webp', 'Sea biome Wave 103 in PokeRogue showing biome indicator in upper right corner', ''),
        ('fairy_cave_bg.png', 'Fairy Cave biome arena backdrop in PokeRogue connecting from Meadow to Ice Cave or Space', ''),
        ('abyss_bg.png', 'Abyss biome arena backdrop in PokeRogue branching to Cave 100%, Space 50% and Wasteland 50%', ''),
    ])
    parts = [
        ('map', f'All {len(rows)} Biome connections and exit odds',
         entity_strip([
             ('map.png', 'Map (Great Tier)', 'Unlocks exit choice every 10 waves in Classic'),
             ('space_bg.png', 'Space (50% Abyss/Fairy)', 'Legendary & Cosmic boss biome'),
         ])
         + '<p>Every 10 waves in Classic (or 1–4 waves in Endless), your run transitions to a connected biome. Holding the <strong>Map</strong> item lets you pick among available exits; percentages below come directly from v1.12.3.1 biome link code:</p>'
         + table(['Current Biome', 'Next Biomes (exact appearance chance)', 'Notable Rare Bosses'], rows, 'All 35 PokeRogue biomes and exits', table_id='pr-biome-table', row_attrs=rattrs, empty_row=('pr-biome-empty', 'No biomes matched your filter. Click Reset to view all 35 biomes.'))),
        ('loops', 'Best biome loops for hunting specific types',
         frames
         + table(['Target goal', 'Recommended biome loop', 'Shortcut Link'], [
             ('Water / Ice / Dragon / Space', 'Town → Plains → Lake → Beach → Sea → Seabed → Cave (or Fairy Cave → Space 50%)', '<a href="/pokerogue/biomes/?from=town&to=sea">Plan Town → Sea →</a>'),
             ('Steel / Electric / Ground', 'Town → Plains → Metropolis → Slum → Construction Site → Power Plant → Factory → Laboratory (50%)', '<a href="/pokerogue/biomes/?from=town&to=laboratory">Plan Town → Laboratory →</a>'),
             ('Fairy / Grass (Wave 200 Prep)', 'Town → Plains → Grass → Tall Grass → Forest → Meadow → Fairy Cave (100%)', '<a href="/pokerogue/biomes/?from=town&to=fairy-cave">Plan Town → Fairy Cave →</a>'),
             ('Hunting Space / Wasteland', 'Abyss → Space (50%) or Wasteland (50%); Mountain → Wasteland (50%) or Space (33.3%)', '<a href="/pokerogue/biomes/?from=town&to=space">Plan Town → Space →</a>'),
         ], 'Popular biome loops')),
        ('rules', 'How the Map item works',
         '<ul><li><strong>Map rarity:</strong> Great-tier shop reward in Classic (not available in Endless). Once picked, it stays active for the entire run.</li><li><strong>Optional exits:</strong> A 33.3% or 50% exit may not appear on the Map menu even when you hold the Map—plan a backup route back into the loop.</li><li><strong>Wave 191–200:</strong> Classic always forces the transition into <strong>End</strong> at Wave 191 regardless of your current biome, leading to <a href="/pokerogue/rayquaza-rival/">Wave 195 Rival</a> and <a href="/pokerogue/eternatus/">Wave 200 Eternatus</a>.</li><li>For full time-of-day wild spawn tables per biome, see the ' + link('https://wiki.pokerogue.net/biomes:biomes', 'PokéRogue Biomes wiki') + '.</li></ul>'),
    ]
    faqs = [
        ('How do you get and use the Map item in PokeRogue?', 'The Map is a Great-tier shop reward in Classic and Challenge modes (never Endless). Once picked, it stays active for the whole run and lets you choose among rolled biome exits every 10 waves.'),
        ('How do you reach Space in PokeRogue?', 'Space has three optional entrances: Abyss (50%), Fairy Cave (50%) and Mountain (33.3%). With the Map, the shortest 6-transition path is Town → Plains → Lake → Swamp → Graveyard → Abyss → Space (first 5 exits are 100%, final Abyss → Space roll is 50%, with Cave 100% and Wasteland 50% as Abyss’s other exits).'),
        ('Can you get the Map item in Endless Mode?', 'No. The Map item is exclusive to Classic and Challenge runs; Endless switches biomes automatically every 1–4 waves.'),
        ('How do you reach Fairy Cave for Wave 200 counters?', 'Follow Town → Plains → Grass → Tall Grass → Forest → Meadow → Fairy Cave—every step in that chain is a 100% guaranteed Map exit.'),
    ]
    return render(
        'biomes',
        'PokeRogue Biome Map: All 35 Connections & Transition Odds',
        'Complete PokeRogue biome map for v1.12.2.8: all 35 biome exits, exact transition percentages, Map item rules and best loops for hunting types.',
        'PokeRogue Biome Map: all 35 connections',
        '<strong>Pick the Map item early to choose your next biome every 10 waves in Classic.</strong> Use the route finder below to compute the shortest v1.12.3.1 Map path between any two biomes, filter all 35 exact exit tables, or open dedicated spawn guides for Badlands, Meadow, Wasteland, Abyss and Slum.',
        parts, 'space_bg.png', 'Space biome arena background in PokeRogue', '',
        checked='2 January 2027', data_format='database', above_fold=tool_html, actions=actions, faqs=faqs, extra_head=tools_script_tag(),
    )


def mystery_encounters():
    rd = ref_data()
    encs = rd['mystery_encounters']
    tool_html = (
        '<div class="pr-tool" id="pr-enc-tool">'
        '<div class="pr-tool-head"><h2>Interactive Mystery Encounters Filter (All 31 Events)</h2><span>v1.12.3.1 verified wave windows &amp; tiers</span></div>'
        '<div class="pr-filter-row">'
        '<div class="pr-filter-field"><label for="pr-enc-search">Search Event or Reward</label><input id="pr-enc-search" type="search" placeholder="e.g. Clowning, Bug Net, Weird Dream..."></div>'
        '<div class="pr-filter-field"><label for="pr-enc-tier">Rarity Tier</label><select id="pr-enc-tier"><option value="all">All tiers</option><option value="Common">Common</option><option value="Great">Great</option><option value="Ultra">Ultra</option><option value="Rogue">Rogue</option></select></div>'
        '<div class="pr-filter-field"><label for="pr-enc-wave">Current Wave (10–180)</label><input id="pr-enc-wave" type="number" min="10" max="180" placeholder="e.g. 100"></div>'
        '</div>'
        '<div class="pr-tool-actions">'
        '<button type="button" id="pr-enc-copy" data-label="Copy Share Link">Copy Share Link</button>'
        '<button type="button" id="pr-enc-reset" class="secondary">Reset</button>'
        '</div>'
        '<p class="pr-tool-status" id="pr-enc-count" aria-live="polite">Showing 31 of 31 Mystery Encounters.</p>'
        '</div>'
    )
    actions = [
        ('/pokerogue/delibirdy/', 'Delibirdy Guide (Zero Battle)', 'Waves 10–180: Amulet Coin, Candy Jar, Berry Pouch & Healing Charm'),
        ('/pokerogue/clowning-around/', 'Clowning Around Guide', 'Waves 80–180: Boss Mr. Mime + Blacephalon & 13 abilities'),
        ('/pokerogue/dark-deal/', 'Dark Deal Guide', 'Waves 30–180: Random sacrifice vs 5 Rogue Balls'),
        ('/pokerogue/trash-to-treasure/', 'Trash to Treasure Guide', 'Waves 100–180: 2.5× shop penalty vs G-Max Garbodor'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Schedule', 'Encounters never replace fixed trainer/boss waves'),
    ]
    rows = []
    rattrs = []
    deep_links = {
        'dark-deal': '/pokerogue/dark-deal/',
        'trash-to-treasure': '/pokerogue/trash-to-treasure/',
        'clowning-around': '/pokerogue/clowning-around/',
        'delibirdy': '/pokerogue/delibirdy/',
    }
    for m in encs:
        slug = m['slug']
        title = m['title']
        if slug in deep_links:
            name_cell = f'<a href="{deep_links[slug]}"><strong>{escape(title)}</strong> (full guide →)</a>'
        else:
            name_cell = f'<strong>{escape(title)}</strong>'
        req_str = '; '.join(m.get('reqs', [])) or 'Standard Classic/Challenge'
        rows.append((name_cell, escape(m['waves']), escape(m['tier']), escape(req_str), escape(m.get('tip', ''))))
        rattrs.append({
            'data-slug': slug,
            'data-title': title,
            'data-tier': m['tier'],
            'data-wmin': m.get('wave_min', 10),
            'data-wmax': m.get('wave_max', 180),
            'data-wmod': m.get('wave_mod', ''),
        })
    parts = [
        ('list', f'All {len(rows)} Mystery Encounters, exact waves &amp; safe choices',
         '<p>Mystery Encounters appear only in <strong>Classic and Challenge modes</strong> (never in Daily or Endless runs). Use the filter above by current wave, tier or event name, or open the dedicated guides for the three highest-risk irreversible events:</p>'
         + entity_strip([
             ('dark_deal_scientist.png', 'Dark Deal (Waves 30–180)', 'Rogue tier · random party loss risk'),
             ('harlequin.png', 'Clowning Around (Waves 80–180)', 'Ultra tier · 13-ability swap or item/type shuffle'),
             ('569-gigantamax.png', 'Trash to Treasure (100–180)', 'Ultra tier · 2.5× shop penalty vs Garbodor'),
             ('delibirdy.png', 'Delibirdy (Waves 10–180)', 'Great tier · zero-battle item trade (up to 4×/run)'),
         ])
         + table(['Mystery Encounter', 'Exact waves', 'Tier', 'Requirements', 'Quick decision'], rows, 'All 31 PokeRogue Mystery Encounters', table_id='pr-enc-table', row_attrs=rattrs, empty_row=('pr-enc-empty', 'No Mystery Encounters matched your filter. Click Reset to view all 31 events.'))),
        ('high-stakes', 'High-stakes encounters to watch out for',
         table(['Encounter', 'Exact window &amp; main trap', 'Safe default decision'], [
             ('<a href="/pokerogue/delibirdy/">Delibirdy</a>', 'Waves 10–180 (Great, any biome, up to 4×/run): Pure trade (no battle). Money → Amulet Coin, Berry → Candy Jar, Reviver Seed → Berry Pouch, Held Item → Healing Charm.', 'Give Money early for Amulet Coins or spare Berries for Candy Jars; never trade your only Reviver Seed before Wave 195.'),
             ('<a href="/pokerogue/clowning-around/">Clowning Around</a>', 'Waves 80–180 (Ultra): Double Boss Mr. Mime + Blacephalon opens with Taunt; Option 2 rerolls Lucky Eggs/Soothe Bells.', 'Fight Option 1 if leads have strong attacks and the announced ability upgrades a teammate.'),
             ('<a href="/pokerogue/dark-deal/">Dark Deal</a>', 'Waves 30–180 (Rogue, Party ≥ 2): Removes a random party member before giving 5 Rogue Balls and a boss fight.', 'Refuse if losing your carry or wave 200 counter breaks the run.'),
             ('<a href="/pokerogue/trash-to-treasure/">Trash to Treasure</a>', 'Waves 100–180 (Ultra, Party ≥ 3): Digging applies a permanent 2.5× shop price penalty for the rest of the run.', 'Fight Gigantamax Garbodor if your team can survive Toxic + Stockpile.'),
             ('Weird Dream', 'Waves 30–140 (Rogue, Party ≥ 3): Replaces your entire party with randomized higher-BST Pokémon and new movesets.', 'Only accept if chasing unlocks/achievements and willing to sacrifice your Wave 200 plan.'),
             ('Bug-Type Superfan', 'Waves 30–180 (Great, Party ≥ 3, requires Bug-type member or eligible Bug item): Offers the Golden Bug Net or a trainer battle.', 'Bring Fire, Flying or Rock coverage for the battle if you want the Golden Bug Net safely.'),
             ('The Winstrate Challenge', 'Waves 100–180 (Rogue, Party ≥ 3): Back-to-back multi-trainer gauntlet in exchange for Macho Brace.', 'Accept when healthy—Macho Brace dramatically speeds up <a href="/pokerogue/candy-passives/">Classic 3× Candy farming</a>.'),
         ], 'High-stakes encounters')),
        ('rules', 'How Mystery Encounter spawning works',
         '<ul><li><strong>Wave window:</strong> Classic runs roll Mystery Encounters between Waves 10 and 180, never on fixed trainer/boss waves (Rival, Gym, Evil Team or Wave 182+ E4).</li><li><strong>Party &amp; Challenge checks:</strong> Several high-tier events enforce minimum party sizes (Party ≥ 2, ≥ 3 or ≥ 4) or disable themselves in Single-Type, Single-Generation or Hardcore Challenges.</li><li>For full dialogue trees and minor event outcomes, see the ' + link('https://wiki.pokerogue.net/gameplay:mysteryencounters', 'PokéRogue Mystery Encounters wiki') + '.</li></ul>'),
    ]
    faqs = [
        ('Do Mystery Encounters appear in Endless Mode?', 'No. Mystery Encounters are exclusive to Classic and Challenge runs between Waves 10 and 180.'),
        ('Which Mystery Encounters only appear at Wave 100 or later?', 'A Trainer’s Test (100–180), The Winstrate Challenge (100–180) and Trash to Treasure (100–180) all unlock at Wave 100, while Clowning Around unlocks at Wave 80.'),
        ('Which Mystery Encounter gives the Golden Bug Net?', 'Bug-Type Superfan (Great tier, Waves 30–180, requires at least 3 party members) offers the Golden Bug Net route.'),
    ]
    return render(
        'mystery-encounters',
        'PokeRogue Mystery Encounters Guide: All 31 Events & Wave Ranges',
        'Check all 31 PokeRogue Mystery Encounters from v1.12.2.8: eligible waves, rarity tiers, high-stakes traps like Dark Deal, Weird Dream and Trash to Treasure.',
        'PokeRogue Mystery Encounters: all 31 events',
        '<strong>Mystery Encounters trigger between waves 10 and 180 in Classic and Challenge runs.</strong> Filter all 31 events below by your exact current wave, tier or name before committing to irreversible traps like Clowning Around, Dark Deal or Trash to Treasure.',
        parts, 'delibirdy.png', 'Delibird sprite from PokeRogue', '',
        checked='2 January 2027', data_format='database', above_fold=tool_html, actions=actions, faqs=faqs, extra_head=tools_script_tag(),
    )


def forms():
    rd = ref_data()
    gmax = rd['gmax_species']
    megas = rd['mega_species']
    total_forms = len(gmax) + len(megas)
    tool_html = (
        '<div class="pr-tool" id="pr-form-tool">'
        f'<div class="pr-tool-head"><h2>Interactive Form Items Filter ({total_forms} Triggers)</h2><span>{len(gmax)} Gigantamax + {len(megas)} Mega / Primal · v1.12.3.1</span></div>'
        '<div class="pr-filter-row">'
        '<div class="pr-filter-field"><label for="pr-form-search">Search Pokémon or Form Item</label><input id="pr-form-search" type="search" placeholder="e.g. Kyogre, Rayquaza, Blue Orb, Gengar..."></div>'
        '<div class="pr-filter-field"><label for="pr-form-type">Category</label><select id="pr-form-type"><option value="all">All (131)</option><option value="gmax">Gigantamax / Max Mushrooms (33)</option><option value="mega">Mega Stones &amp; Primal Orbs (98)</option></select></div>'
        '</div>'
        '<div class="pr-tool-actions">'
        '<button type="button" id="pr-form-copy" data-label="Copy Share Link">Copy Share Link</button>'
        '<button type="button" id="pr-form-reset" class="secondary">Reset</button>'
        '</div>'
        f'<p class="pr-tool-status" id="pr-form-count" aria-live="polite">Showing {total_forms} of {total_forms} form-change triggers.</p>'
        '</div>'
    )
    actions = [
        ('/pokerogue/kyogre-build/', 'Primal Kyogre Build', 'Blue Orb trigger, Primordial Sea & Teravolt'),
        ('/pokerogue/rayquaza-rival/', 'Mega Rayquaza Guide', 'Rayquazite unlock & Wave 195 Delta Stream'),
        ('/pokerogue/shiny-luck-eggs/', 'Boost Rogue Shop Odds', 'Party Luck D–SSS rates for Mega Stones'),
        ('/pokerogue/dna-splicers/', 'Fusion + Form Rules', 'Only the 1st fused Pokémon can Mega/G-Max'),
        ('/pokerogue/gimmighoul/', 'Gimmighoul Evolution', 'Count 10 treasure points for Gholdengo'),
    ]
    all_rows = []
    all_attrs = []
    for sp in gmax:
        sp_slug = sp.lower().replace(' ', '-')
        slug = 'gmax-' + sp_slug
        all_rows.append((f'<strong>{escape(sp)}</strong>', 'Gigantamax', 'Dynamax Band', 'Max Mushrooms'))
        all_attrs.append({'data-slug': slug, 'data-species-slug': sp_slug, 'data-form-type': 'gmax', 'data-species': sp})
    for m in megas:
        sp, item = m['species'], m['item']
        sp_slug = sp.lower().replace(' ', '-')
        slug = 'mega-' + sp_slug + '-' + item.lower().replace(' ', '-').replace('(', '').replace(')', '')
        all_rows.append((f'<strong>{escape(sp)}</strong>', 'Mega / Primal', 'Mega Bracelet', escape(item)))
        all_attrs.append({'data-slug': slug, 'data-species-slug': sp_slug, 'data-form-type': 'mega', 'data-species': sp})

    parts = [
        ('database', f'Filter all {total_forms} Gigantamax, Mega &amp; Primal triggers',
         entity_strip([
             ('dynamax_band.png', 'Dynamax Band', 'Unlocks Max Mushrooms for 33 species'),
             ('max_mushrooms.png', 'Max Mushrooms', 'Permanent Gigantamax boost until toggled'),
             ('mega_bracelet.png', 'Mega Bracelet', 'Unlocks 98 Mega Stones & Primal Orbs'),
             ('blue_orb.png', 'Blue Orb (Primal)', 'Primal Kyogre · Red Orb for Primal Groudon'),
             ('382-primal.png', 'Primal Kyogre', '770 BST · Primordial Sea'),
             ('384-mega.png', 'Mega Rayquaza', '780 BST · requires Rayquazite'),
             ('383-primal.png', 'Primal Groudon', '770 BST · Desolate Land'),
             ('94-gigantamax.png', 'G-Max Gengar', 'Permanent HP/stat boost via Max Mushrooms'),
         ])
         + table(['Pokémon', 'Form Type', 'Prerequisite (Rogue)', 'Required Form Item'], all_rows, 'All 131 PokeRogue Gigantamax and Mega Stone triggers', table_id='pr-form-table', row_attrs=all_attrs, empty_row=('pr-form-empty', 'No Pokémon or form item matched your search. Click Reset to view all 131 triggers.'))),
        ('items', 'How Dynamax Band, Max Mushrooms &amp; Mega Bracelet work (v1.12.3.1)',
         media_grid([
             ('frames/wave-195-rival-gmax-battle.webp', 'Gigantamax Venusaur Lv 200 in Wave 195 Classic battle with Dynamax Band active in top item bar', 'Gigantamax forms stay active across waves (not 3 turns) and raise base stats permanently until deactivated in Check Team.'),
             ('6-mega-y.png', 'Mega Charizard Y sprite from PokeRogue', 'Species with X/Y stones (Charizard, Mewtwo, Raichu) or Z stones roll their matching stone once Mega Bracelet is held.'),
         ])
         + '<p><strong>What does Gigantamax / Max Mushrooms do in PokéRogue?</strong> Unlike mainline games, Max Mushrooms do not last only three turns. Once applied to an eligible species, the Gigantamax form stays active across waves and switches, raising its base stats (especially HP). You can toggle any Mega Stone or Max Mushrooms off and back on inside <strong>Check Team</strong>.</p>'
         + '<p><strong>Release v1.12.3.0–v1.12.3.1 form &amp; evolution item changes:</strong> Since v1.12.3.0, Evolution Items do not appear before Wave 11 in Classic and scale faster afterward—Great Tier rises by 2 every 10 waves (max 10) and Ultra Tier rises by 4 every 10 waves (max 40). Hotfix v1.12.3.1 fixed mode-adjusted wave scaling across all modes so Dynamax Band, Mega Bracelet, Form Change Items and Evolution Items scale properly everywhere, and Evolution Items no longer have 0 weight during the first 10 waves of a Daily Run. Mega Heatran uses Water Compaction, Mega Tatsugiri uses Special Order, and Gigantamax Kingler, Snorlax, Centiskorch, Hatterene, Grimmsnarl and Alcremie received stat adjustments.</p>'),
        ('activate', 'If the Band or Bracelet did nothing',
         '<ol><li>Search your party species in the 131-trigger table above. Picking the Band or Bracelet only unlocks future rewards for eligible Pokémon.</li><li>Watch later shop waves for Max Mushrooms or the specific Mega Stone. Higher <a href="/pokerogue/shiny-luck-eggs/">party Luck</a> increases Rogue-tier upgrades.</li><li>Remember <a href="/pokerogue/dna-splicers/">DNA Splicer order</a>: only the 1st (Base) Pokémon in a fusion can Mega Evolve or Gigantamax after splicing.</li><li>In <strong>Check Team</strong>, select the Pokémon to deactivate or reactivate its form item at any time.</li></ol>'),
        ('choose', 'Decide before spending a reroll',
         '<p>If your target is a Mega Evolution and you already have the Bracelet, skip the Dynamax Band unless another teammate needs Max Mushrooms. Facing the Trash to Treasure boss instead? See <a href="/pokerogue/trash-to-treasure/#battle">Garbodor’s opening moves and reward choices</a>. For detailed stat changes per form, check the ' + link('https://wiki.pokerogue.net/gameplay:forms', 'PokéRogue forms wiki') + '.</p>'),
    ]
    faqs = [
        ('How many Pokémon can Gigantamax in PokeRogue?', '33 species are listed for Max Mushrooms/Gigantamax forms in v1.12.3.1 (including Wave 200 boss Eternamax Eternatus).'),
        ('Does Gigantamax only last 3 turns in PokeRogue?', 'No. Once you apply Max Mushrooms, the Gigantamax form stays active permanently across waves until you toggle it off inside Check Team.'),
        ('Does Rayquaza Mega Evolve with Dragon Ascent in PokeRogue?', 'No. You need the Mega Bracelet first and then Rayquazite from Rogue-tier shop rewards.'),
    ]
    return render(
        'form-items',
        'PokeRogue Dynamax Band, Max Mushrooms and Mega Stones',
        'Match the Dynamax Band or Mega Bracelet to the next reward for Garbodor, Rayquaza or Magearna, then activate or reverse the form.',
        'How to use the Dynamax Band and Mega Bracelet',
        f'<strong>The Dynamax Band unlocks Max Mushrooms for {len(gmax)} eligible species; the Mega Bracelet unlocks {len(megas)} Mega Stone and Primal Orb triggers.</strong> Filter all {total_forms} form items below by species, stone name or category.',
        parts, '569-gigantamax.png', 'Animation frames of Gigantamax Garbodor', 'Gigantamax Garbodor animation frames.',
        data_format='database', above_fold=tool_html, actions=actions, faqs=faqs, extra_head=tools_script_tag(),
    )


# ================= UPGRADED CORE EXISTING GUIDES (PROTECTING ORIGINAL TDK!) =================

def eternatus():
    card = loadout_card(
        '890-eternamax.png',
        'Wave 200 Eternatus & Eternamax Counter Loadout',
        'Poison / Dragon · Weak to Ground, Psychic, Ice, Dragon · Immune to Destiny Bond & Perish Song',
        [
            ('959.png', 'Fairy / Steel Pivot', 'Tinkaton blocks Dragon + Poison; switch out on Flamethrower'),
            ('927.png', 'Fire + Dragon Wall', 'Dachsbun (Well-Baked Body) absorbs Flamethrower for +2 Def'),
            ('934.png', 'Phase 2 Boss Drain', 'Garganacl (Salt Cure) ignores Cosmic Power defense stacks'),
            ('530.png', 'Ground STAB Punish', 'Excadrill hits 2× Ground through Poison immunity'),
            ('x_speed.png', 'Wave 196–199 Prep', 'Buy X Sp. Def & X Speed; unequip Reviver Seeds before Phase 2'),
            ('dna_splicers.png', 'Best Fusion Wall', 'Tinkaton + Dachsbun = Fairy/Steel (BST 493) + Well-Baked Body (Dragon/Poison/Fire immune)'),
        ],
        [
            ('/pokerogue/dna-splicers/?preset=tinkaton-dachsbun', 'Test Tinkaton + Dachsbun in Fusion Calc →', False),
            ('/pokerogue/rayquaza-rival/', 'Wave 195 Mega Rayquaza First', True),
        ],
    )
    actions = [
        ('/pokerogue/dna-splicers/?preset=tinkaton-dachsbun', 'Eternatus Wall Fusion', 'Open Tinkaton + Dachsbun preset in Fusion Calc'),
        ('/pokerogue/biomes/?from=town&to=fairy-cave', 'Route to Fairy Cave', 'Farm Fairy counters before Wave 191'),
        ('/pokerogue/rayquaza-rival/', 'Wave 195 Mega Rayquaza', 'Clear Rival 6 right before Wave 200'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Schedule', 'Full E4 (182–188) & Champion (190) prep'),
        ('/pokerogue/endless-guide/', 'Unlock Endless Mode', 'Beat Wave 200 once to unlock Endless'),
    ]
    parts = [
        ('waves', 'Plan the last twenty waves',
         '<p>The Elite Four fight on waves <strong>182, 184, 186 and 188</strong>, followed by the Champion on <strong>190</strong>. Once you identify the first member, use that region to narrow down the remaining opponents. Heal before the next trainer if a key teammate is down.</p>'
         '<p>Keep a healthy counter ready for the rival’s Mega Rayquaza on <strong>195</strong> (see our dedicated <a href="/pokerogue/rayquaza-rival/">Wave 145 &amp; 195 Mega Rayquaza guide</a>). At wave <strong>200</strong> the battle changes to Eternatus. For the full 1–200 schedule, see the <a href="/pokerogue/classic-guide/">Classic Mode wave guide</a>.</p>'
         + media_grid([
             ('end_bg.png', 'End biome arena backdrop where Wave 195 Rival and Wave 200 Eternatus battles take place', 'Classic Mode forces every run into the End biome from Wave 191 through Wave 200.'),
             ('frames/wave-195-end-biome-stats.webp', 'End biome late-game Classic HUD with party stat screen and stacked items', 'Use Waves 196–199 to heal, transfer Reviver Seeds off leads, and buy X Sp. Def.'),
         ])),
        ('moveset', 'Eternatus moveset and weaknesses',
         '<p>Eternatus is <strong>Poison / Dragon</strong> in both phases. It takes <strong>2× damage from Ground, Psychic, Ice and Dragon</strong>, and resists Grass, Bug, Poison, Fighting, Water, Electric and Fire. Its moveset changes when it transforms into Eternamax at the start of Phase 2:</p>'
         + table(['Phase', 'Moveset (v1.12.3.1)', 'Key threat'], [
             ('Phase 1 · Eternatus (Single battle)', 'Eternabeam, Sludge Bomb, Flamethrower, Cosmic Power', 'Cosmic Power stacks Defense and Sp. Def; Eternabeam forces a recharge turn you can exploit.'),
             ('Phase 2 · Eternamax Eternatus (Double battle)', 'Dynamax Cannon, Cross Poison, Flamethrower, Recover (1 PP)', 'Mini Black Hole steals one held item per turn; Recover heals once before running out of PP.'),
         ], 'Eternatus wave 200 moveset')),
        ('counters', 'Counters and Destiny Bond rules',
         '<p><strong>Does Destiny Bond or Perish Song work on Eternatus? No.</strong> Boss Pokémon are immune to both Destiny Bond and Perish Song in release v1.12.3.1. Do not waste a team slot trying to trade KO it.</p>'
         + table(['Strategy', 'Reliable moves / roles', 'Why it works on Wave 200'], [
             ('Damage over time (Phase 2)', 'Leech Seed, Salt Cure, Ghost-type Curse, Soak + Toxic', 'Ignores Cosmic Power defense boosts and drains boss HP shields every turn. Apply or reapply after the Phase 2 transformation.'),
             ('Lower Sp. Atk or reset boosts', 'Snarl, Eerie Impulse, Mystical Fire, Haze, Clear Smog', 'Shuts down Flamethrower and Dynamax Cannon damage and wipes Phase 1 Cosmic Power boosts.'),
             ('Steel + Fairy pivot core', 'Tinkaton, Dachsbun (Well-Baked Body), Excadrill, Gardevoir', 'Fairy blocks Dragon moves while Steel blocks Poison moves; watch out for Flamethrower on Steel-types and Cross Poison on Fairies.'),
             ('Item protection', 'Move Reviver Seeds and Leftovers off frail leads', 'Phase 2 Mini Black Hole steals a held item each turn—giving Eternamax a Reviver Seed or Multi-Lens can stall your clear.'),
         ], 'Eternatus counters')),
        ('catch', 'Check whether a ball can work', table(['What you see', 'What to do'], [
            ('Other starters still locked', 'Play to defeat Eternatus. Even a Master Ball cannot bypass the starter requirement. Check your starter selection for missing species, including egg exclusives.'),
            ('Every other starter unlocked, ordinary Classic', 'A Master Ball can skip the shield check. For other balls, reach the final HP segment of the second form first. Leave it alive for the throw.'),
            ('An active challenge', 'A Master Ball does not skip the final boss shield check. Full Fresh Start blocks this capture entirely.'),
            ('Paradox Pokémon in the End before wave 200', 'In ordinary Classic you must already have that species registered as caught or hatched. Hatch the missing species first. If two opponents are on the field, reduce the battle to one target.'),
            ('Endless Eternatus or a trainer’s Pokémon', 'Keep your ball. These encounters block capture regardless of its strength.')], 'Eternatus capture rules')),
        ('fight', 'Prepare for the change to Eternamax',
         '<p>When Phase 1 reaches its final HP bar it transforms into Eternamax Eternatus and refills its health for a double battle. Bring a second battle-ready Pokémon so both slots contribute. Stat changes carry over, while volatile effects like Leech Seed are cleared on transformation—save or reapply your DoT move in Phase 2.</p>'
         '<p><strong>Release v1.12.3.0+ learnset note:</strong> Player-caught Eternatus learns Sludge Wave at Level 64, and Cosmic Power moved to Level 72 alongside Recover. Wave 200 capture rules and Destiny Bond / Perish Song immunity are unchanged.</p>'
         '<p>For official mode rules, see the ' + link('https://wiki.pokerogue.net/gameplay:modes:classic', 'Classic mode wiki') + '.</p>'),
    ]
    faqs = [
        ('Can you catch Eternatus in PokeRogue without unlocking every starter?', 'No. Ordinary Classic requires every other starter (including Paradox and egg exclusives) to be unlocked before any ball—even a Master Ball—can catch Wave 200 Eternatus.'),
        ('Does Destiny Bond or Perish Song work on Eternatus?', 'No. Boss Pokémon are immune to both Destiny Bond and Perish Song.'),
        ('What happens to Leech Seed or Salt Cure when Eternatus turns into Eternamax?', 'Stat changes carry over between phases, while volatile effects like Leech Seed clear on transformation—reapply your damage-over-time moves in Phase 2.'),
    ]
    return render(
        'eternatus',
        'PokeRogue Eternatus: Wave 200 Fight and Catch Requirements',
        'Prepare for the Elite Four, rival Rayquaza and Eternatus. Check your mode, starters and boss shields before using a ball.',
        'How to fight and catch Eternatus in PokeRogue',
        '<strong>At wave 200 of ordinary Classic, fight for the clear unless every other starter is unlocked.</strong> Eternatus is Poison/Dragon (weak to Ground, Psychic, Ice and Dragon) and is immune to Destiny Bond and Perish Song.',
        parts, '890.png', 'Eternatus in its first form', '',
        data_format='build', above_fold=card, actions=actions, faqs=faqs,
    )


def classic_guide():
    actions = [
        ('/pokerogue/rayquaza-rival/', 'Wave 145 & 195 Rayquaza', 'Full counter loadout & Delta Stream guide'),
        ('/pokerogue/eternatus/', 'Wave 200 Eternatus', 'Phase 1/2 movesets, DoT & capture checklist'),
        ('/pokerogue/kyogre-build/', 'Kyogre Carry Build', 'Classic 10-pt team & Blue Orb carry setup'),
        ('/pokerogue/biomes/?from=town&to=fairy-cave', 'Biome Route Finder', 'Plan guaranteed Map routes to Fairy Cave'),
        ('/pokerogue/mystery-encounters/?wave=80', 'Encounter Filter', 'Check all 31 Mystery Events by current wave'),
    ]
    waves = [
        ('Wave 5', 'Youngster / Lass', 'First trainer check in Town; quick level-up before Rival 1.'),
        ('Wave 8', 'Rival (Battle 1)', 'Starter + regional early route Pokémon; heal if your lead is low.'),
        ('Wave 20 or 30', 'Gym Leader 1', 'First Gym appears on 20 or 30, then every 30 waves (50/60, 80/90, 110/120, 140/150, 170).'),
        ('Wave 25', 'Rival (Battle 2)', 'Guaranteed Ultra + 2 Great shop rewards afterward.'),
        ('Wave 35', 'Evil Team Grunt 1', 'Locks in which Evil Team (Rocket, Magma, Aqua, Galactic, Plasma, Flare, Aether, Skull, Macro, Star) you face this run.'),
        ('Wave 55', 'Rival (Battle 3)', 'Adds a stronger team core; guaranteed 2 Ultra + 2 Great shop rewards.'),
        ('Waves 62, 64, 66', 'Evil Team Grunts & Admin 1', 'Three-wave gauntlet ending in an Admin fight on 66.'),
        ('Wave 95', 'Rival (Battle 4)', 'Mid-game power spike; bring coverage for your Rival’s starter and Flyer.'),
        ('Waves 112, 114, 115', 'Evil Team Grunt, Admin 2 & Boss 1', 'First Evil Team Boss fight on 115; prepare healing and X Items beforehand.'),
        ('Wave 145', 'Rival (Battle 5)', 'Rival brings Tier-2 Shiny Rayquaza (Lv 129, 3 bars)—see <a href="/pokerogue/rayquaza-rival/">Wave 145 &amp; 195 Rayquaza guide</a>.'),
        ('Waves 164, 165', 'Evil Team Admin 3 & Boss 2', 'Final Evil Team Boss fight with a full high-level team.'),
        ('Waves 182, 184, 186, 188', 'Elite Four', 'Four trainers from one region; identify the region on 182 to plan switches.'),
        ('Wave 190', 'Champion', 'Same region as the Elite Four; heal up before 195.'),
        ('Wave 195', 'Rival (Battle 6)', 'Features Mega Rayquaza (Lv 200, Delta Stream) plus a full 6-Pokémon team; stack X Speed / X Sp. Def on waves 191–194.'),
        ('Wave 200', 'Eternatus → Eternamax', 'Two-phase final boss; see the <a href="/pokerogue/eternatus/">Wave 200 Eternatus guide</a> for moveset and counters.'),
    ]
    frames = media_grid([
        ('frames/starter-select-shiny-luck.webp', 'PokeRogue starter selection UI displaying point budget, Candy totals, Egg Moves and Passive ability', 'Starter select: combine a primary carry, a cheap Pickup or Pokérus utility slot, and a Wave 195/200 counter within 10 points.'),
        ('frames/wave-195-mega-rayquaza-boss.webp', 'Classic Wave 195 Rival battle facing Tier-2 Shiny Mega Rayquaza Level 200', 'Wave 195 Rival Mega Rayquaza is the toughest trainer wall before Wave 200 Eternatus.'),
    ])
    parts = [
        ('schedule', 'Classic Mode 1–200 fixed battle schedule',
         '<p>Every Classic run shares the same fixed trainer and boss milestones (v1.12.3.1). Check the table below so you buy X Items and heal 2–4 waves before major spikes like <strong>145, 165, 195 and 200</strong>:</p>'
         + frames
         + table(['Wave', 'Opponent', 'How to prepare'], waves, 'Classic mode fixed battles')),
        ('team', 'How to build a reliable 10-point starter team',
         entity_strip([
             ('911.png', 'Skeledirge (Fuecoco, 4 pts)', 'Torch Song + Punk Rock budget carry'),
             ('382-primal.png', 'Kyogre (9→7 pts)', 'Top Legendary solo carry build'),
             ('959.png', 'Tinkaton (4 pts)', 'Wave 195 & 200 Fairy/Steel anchor'),
             ('934.png', 'Garganacl (4 pts)', 'Salt Cure drains multi-bar bosses'),
         ])
         + '<p>Classic gives you <strong>10 starter points</strong>. A balanced clear team does not need a 9-cost legendary—it needs three clear jobs:</p>'
         + table(['Slot role', 'Recommended picks', 'Job during the 200 waves'], [
             ('1. Primary Carry (3–9 pts)', 'Fuecoco (Skeledirge), Mudkip, Bulbasaur, Sprigatito, or <a href="/pokerogue/kyogre-build/">Kyogre</a> / <a href="/pokerogue/rayquaza-rival/#player-build">Rayquaza</a>', 'Sweeps waves 1–180 so you do not burn cash on healing every wave.'),
             ('2. Utility / Pickup / Pokérus (1–3 pts)', 'Zigzagoon (Pickup), Meowth, or any daily purple-border Pokérus starter', 'Pickup steals free berries and Lucky Eggs; Pokérus grants <strong>1.5× EXP</strong> and spreads to teammates.'),
             ('3. Wave 195 & 200 Answer (2–4 pts)', 'Nacli (Salt Cure), Tinkaton (Fairy/Steel), Excadrill, Dachsbun or Bulbasaur (Leech Seed)', 'Handles Rival Mega Rayquaza (195) and drains Eternamax Eternatus (200) through Cosmic Power boosts.'),
         ], 'Classic starter team roles')
         + '<p><strong>Daily Pokérus tip:</strong> Every day at midnight UTC, <strong>5 random starters</strong> get a purple border (Pokérus) on starter select. Bringing even one cheap 1–2 point Pokérus starter keeps your entire party at the level cap without buying Rare Candies.</p>'),
        ('tips', 'Shop, X Items and Biome routing priorities',
         '<ol><li><strong>Grab the Map early:</strong> The Map (Great tier) lets you steer into favorable <a href="/pokerogue/biomes/">Biomes</a> instead of getting stuck in loops that counter your carry.</li><li><strong>Stack X Items before 145, 195 and 200:</strong> X Speed, X Attack/Sp. Atk and X Sp. Def last 5 waves—buying them on waves 191–194 makes Rival 195 far safer than rerolling for rare items.</li><li><strong>Manage Mystery Encounters carefully:</strong> Events occur between waves 10 and 180; use the <a href="/pokerogue/mystery-encounters/">interactive 31 Mystery Encounters filter</a> before taking blind risks like <a href="/pokerogue/clowning-around/">Clowning Around</a> or <a href="/pokerogue/dark-deal/">Dark Deal</a>.</li><li><strong>After your first clear:</strong> Beating Wave 200 unlocks <a href="/pokerogue/endless-guide/">Endless Mode</a> and awards Egg Vouchers plus Classic Ribbons for every Pokémon on your winning team.</li></ol>'),
    ]
    return render(
        'classic-guide',
        'PokeRogue Classic Mode Guide: 1–200 Fixed Waves & Starter Teams',
        'Beat Classic Mode in PokeRogue with the complete 1–200 fixed battle wave table, 10-point starter team formula, Pokérus rules and X Item timing.',
        'PokeRogue Classic Mode guide: waves 1–200',
        '<strong>Plan around five major spikes: Rival 55, Evil Boss 115, Rival 145 (Rayquaza), Rival 195 (Mega Rayquaza) and Wave 200 (Eternatus).</strong> Spend your 10 starter points on one main carry, one Pickup or purple-border Pokérus utility slot, and a Fairy/Steel or DoT counter for wave 200.',
        parts, '384-mega.png', 'Mega Rayquaza sprite from PokeRogue', '',
        data_format='other', actions=actions,
    )


def endless_guide():
    actions = [
        ('/pokerogue/dna-splicers/?preset=blissey-garganacl', 'Metal Burst Fusion Calc', 'Load Blissey + Garganacl Sturdy preset'),
        ('/pokerogue/kyogre-build/', 'Kyogre Endless Carry', 'Best Phase 1 (Waves 1–2,500) carry guide'),
        ('/pokerogue/dna-splicers/?preset=archaludon-garganacl', 'Archaludon Fusion Calc', 'Steel/Rock Sturdy Metal Burst calculator'),
        ('/pokerogue/shiny-luck-eggs/', 'SSS Luck & Charms', 'Maximize 14-point Luck for Lock Capsule rolls'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Unlock', 'Beat Classic once to unlock Endless Mode'),
    ]
    frames = media_grid([
        ('frames/endless-sea-wave-103.webp', 'Endless mode Wave 103 in Sea biome showing enemy token icons and stacked charms', 'Endless Wave 103: stack Healing, Ability and Shiny Charms early while enemy Tokens remain low.'),
        ('frames/starter-select-shiny-luck.webp', 'Starter selection screen showing Tier-3 Red Shiny Luck 3 and Passive Sturdy', 'Bring high-Luck shinies (up to 14 points = SSS) so Rogue and Master-tier items like Lock Capsule and DNA Splicers roll faster.'),
    ])
    parts = [
        ('unlock', 'How to unlock Endless Mode and key differences',
         '<p><strong>Unlock requirement:</strong> Beat Wave 200 in <a href="/pokerogue/classic-guide/">Classic Mode</a> once. Endless removes trainers, Gym Leaders and Mystery Encounters so you can farm shiny encounters, Hidden Abilities, Legendary bosses and Egg Vouchers at high speed:</p>'
         + frames
         + table(['Feature', 'Classic Mode', 'Endless Mode'], [
             ('Trainers & Mystery Encounters', 'Yes (waves 5–195)', 'None (wild battles and bosses only)'),
             ('Fixed boss milestones', '182–190 E4/Champ, 195 Rival, 200 Eternatus', 'Every 50 waves: Paradox Boss · Every 250 waves: Eternatus / Eternamax (uncatchable)'),
             ('Biome length', '10 waves per biome', '1–4 waves per biome (no Map item)'),
             ('Candy friendship multiplier', '3× candy gain', '1× (farm candies in Classic instead)'),
             ('Enemy Token scaling', 'None', 'Enemies gain stacking Damage, Damage Reduction, Endure, Status and Recovery Tokens'),
         ], 'Classic vs Endless')),
        ('phases', 'Two-phase Endless strategy (Waves 1–5850)',
         entity_strip([
             ('382-primal.png', 'Primal Kyogre', 'Phase 1 Carry (Waves 1–2,500)'),
             ('888-crowned.png', 'Zacian Crowned', 'Phase 1 Physical Sweeper'),
             ('1018.png', 'Archaludon', 'Phase 2 Sturdy Metal Burst Core'),
             ('lock_capsule.png', 'Lock Capsule', 'Locks tier while rerolling Charms'),
         ])
         + '<p>Because enemy Damage Reduction and Damage Tokens stack endlessly, even a level-capped Legendary carry stops one-shotting bosses around waves <strong>2,000–3,000</strong>. Plan your run in two stages:</p>'
         + table(['Stage', 'Waves', 'Team setup', 'Goal'], [
             ('Phase 1 · Hyper Carry', '1 – 2,500', '1 high-BST Carry (<a href="/pokerogue/kyogre-build/">Primal Kyogre</a>, Zacian, Miraidon, Groudon, Reshiram) + Pickup + Honey Gather + Shinies for SSS Luck', 'Reach 4× Shiny Charms, 4× Ability Charms, Lock Capsule, Healing Charms and build your late-game fusion.'),
             ('Phase 2 · Late-Game Pivot', '2,500 – 5,850', 'Sturdy + Metal Burst (<a href="/pokerogue/dna-splicers/?preset=blissey-garganacl">Blissey + Garganacl</a> / <a href="/pokerogue/dna-splicers/?preset=archaludon-garganacl">Archaludon + Garganacl</a>) or DoT (Leech Seed + Salt Cure + Soak + Curse) + Run Away utility', 'Ignore enemy Defense/Damage Reduction tokens via fixed/percentage damage; use Run Away on non-shiny wild waves.'),
         ], 'Endless two-phase plan')),
        ('items', 'Must-pick Endless shop items',
         '<ol><li><strong>Lock Capsule (Rogue tier):</strong> Essential once you have high <a href="/pokerogue/shiny-luck-eggs/">party Luck</a>—locks reward rarity while rerolling for Shiny Charms and DNA Splicers.</li><li><strong>Shiny Charms (up to 4) &amp; Ability Charms (up to 4):</strong> Primary reason to play Endless; stack early while shop costs are low.</li><li><strong>Candy Jars + Rare Candies:</strong> Over-level your Phase 1 carry far past the wave cap to extend how long raw damage works.</li><li><strong>Grip Claws, Multi-Lens &amp; King’s Rocks:</strong> Steal berries/items and stack flinch checks during Phase 1; remove Multi-Lens before switching to Metal Burst.</li></ol>'),
    ]
    return render(
        'endless-guide',
        'PokeRogue Endless Mode Guide: Unlock, Tokens & Late-Game Strategy',
        'Unlock PokeRogue Endless Mode, understand 50/250 boss waves and enemy Tokens, and transition from a Phase 1 carry to Sturdy Metal Burst or DoT.',
        'PokeRogue Endless Mode guide',
        '<strong>Beat Classic Mode once to unlock Endless, use one over-leveled Legendary carry plus Shinies for waves 1–2,500, then transition to Sturdy + Metal Burst or DoT (Salt Cure / Leech Seed / Curse) once enemy Tokens outscale direct damage.</strong>',
        parts, '890-eternamax.png', 'Eternamax Eternatus sprite from PokeRogue', '',
        data_format='other', actions=actions,
    )


def shiny_luck_eggs():
    actions = [
        ('/pokerogue/candy-passives/', 'Classic 3× Candy Farm', 'Unlock Passives & 1/12 Same-Species Shiny Eggs'),
        ('/pokerogue/endless-guide/', 'Endless Shiny Farming', 'Stack 4× Shiny Charms + Lock Capsule'),
        ('/pokerogue/dna-splicers/', 'Compress Shiny Luck', 'Fuse two shinies into one slot up to SSS'),
        ('/pokerogue/form-items/', 'Rogue-Tier Form Items', 'Higher Luck boosts Mega Stones & Max Mushrooms'),
    ]
    luck_rows = []
    labels = ['D', 'C', 'C+', 'B-', 'B', 'B+', 'A-', 'A', 'A+', 'A++', 'S', 'S+', 'SS', 'SS+', 'SSS']
    for lv, lbl in enumerate(labels):
        odds = int(128 // ((lv + 4) / 4))
        pct = 4.0 / odds * 100.0
        luck_rows.append((lbl, str(lv), f'4 / {odds}', f'{pct:.2f}%'))
    parts = [
        ('gacha', 'Egg Gacha machine rates and best pick',
         entity_strip([
             ('shiny_charm.png', 'Shiny Charm (max 4)', 'Multiplies wild shiny encounters in Endless'),
             ('ability_charm.png', 'Ability Charm (max 4)', 'Boosts Hidden Ability spawns alongside Shiny farming'),
         ])
         + '<p><strong>New players: pull on Shiny UP! first</strong> to raise party Luck for better shop items, or switch to <strong>Legendary UP!</strong> only on days featuring a top carry you want (such as <a href="/pokerogue/kyogre-build/">Kyogre</a>, <a href="/pokerogue/rayquaza-rival/#player-build">Rayquaza</a>, Zacian or Miraidon). Exact v1.12.3.1 rates:</p>'
         + media_grid([
             ('frames/starter-select-shiny-luck.webp', 'Starter select screen showing Epic Tier-3 Red Shiny with Luck 3 and unlocked Egg Moves', 'Tier-3 Red Epic Shinies add +3 Luck each—stacking to 14 points reaches SSS shop upgrade odds (14.29% per roll).'),
             ('frames/endless-sea-wave-103.webp', 'Endless battle HUD showing stacked Ability and Shiny Charms in the top item bar', 'In Endless Mode, 4× Shiny Charms combine with SSS Luck to farm shiny starters and Egg Vouchers rapidly.'),
         ])
         + table(['Egg Gacha Machine', 'Shiny rate', 'Legendary Egg rate', 'Rare Egg Move rate (Common→Legend)'], [
             ('Move UP!', '1 / 128', '1 / 256 (0.39%)', '1/12, 1/8, 1/6, 1/4 (boosted)'),
             ('Legendary UP!', '1 / 128', '2 / 256 (0.78%)', '1/36, 1/24, 1/12, 1/6'),
             ('Shiny UP!', '1 / 64 (doubled)', '1 / 256 (0.39%)', '1/36, 1/24, 1/12, 1/6'),
         ], 'Egg Gacha comparison')),
        ('eggs', 'Egg tiers, hatch waves and pity thresholds',
         table(['Egg Tier', 'Base pull rate', 'Waves to hatch', 'Pity guarantee (pulls without tier)'], [
             ('Common', '204 / 256 (79.69%)', '10 waves', '—'),
             ('Rare', '44 / 256 (17.19%)', '25 waves', '9 pulls'),
             ('Epic', '7 / 256 (2.73%)', '50 waves', '59 pulls'),
             ('Manaphy', '~1 / 204 eggs', '50 waves (1/8 Manaphy, 7/8 Phione)', '—'),
             ('Legendary', '1 / 256 (2/256 on Legendary UP!)', '100 waves', '412 pulls'),
         ], 'Egg tiers and pity')
         + '<p><strong>Same-Species Candy Eggs:</strong> Buying a starter’s egg with <a href="/pokerogue/candy-passives/">Starter Candies</a> has a <strong>1/12 shiny rate</strong> (1/8 Hidden Ability), increases after 15 hatches, guarantees a shiny by hatch 21, and guarantees a missing shiny variant by the 11th shiny egg.</p>'),
        ('shinies', 'Shiny tiers and wild shiny odds',
         '<p>Wild base shiny rate is <strong>1 / 1024</strong> (64/65536), and shiny Pokémon have a <strong>2× catch rate multiplier</strong>. Whenever a shiny spawns or hatches, its variant tier rolls as:</p>'
         + table(['Shiny Tier', 'Star color', 'Share of shinies', 'Party Luck points'], [
             ('Tier 1 · Common Shiny', 'Yellow star', '60%', '+1 Luck'),
             ('Tier 2 · Rare Shiny', 'Blue star', '30%', '+2 Luck'),
             ('Tier 3 · Epic Shiny', 'Red star', '10%', '+3 Luck'),
         ], 'Shiny tiers and luck')),
        ('luck', 'Party Luck ranks (D to SSS) and shop upgrade odds',
         '<p>Your active party’s shiny Luck points add together up to a cap of <strong>14 (SSS)</strong> (fused Pokémon add both components’ Luck). Each shop item rolls to upgrade one tier at the rate below, and can chain multiple upgrades in a row:</p>'
         + table(['Luck Rank', 'Total Luck points', 'Upgrade roll', 'Per-step upgrade chance'], luck_rows, 'Luck ranks and shop upgrade rates')),
    ]
    return render(
        'shiny-luck-eggs',
        'PokeRogue Shiny, Luck & Egg Gacha Guide: Rates, Pity & Shop Upgrades',
        'Exact v1.12.2.8 PokeRogue Egg Gacha rates, hatch waves, pity counters (9/59/412), Shiny tiers (60%/30%/10%) and D–SSS party Luck shop upgrade odds.',
        'PokeRogue Shiny, Luck & Egg Gacha guide',
        '<strong>Pull Shiny UP! (1/64 shiny) first to build party Luck toward SSS (14 points, 14.29% shop upgrade rate), or switch to Legendary UP! (2/256) on featured carry days.</strong> Egg pity guarantees Rare at 9, Epic at 59 and Legendary at 412 pulls.',
        parts, 'shiny_charm.png', 'Shiny Charm item icon from PokeRogue', '',
        data_format='other', actions=actions,
    )


def candy_passives():
    actions = [
        ('/pokerogue/kyogre-build/', 'Kyogre Passive Priority', 'Mold Breaker → Teravolt + 9→7 pt cost cuts'),
        ('/pokerogue/rayquaza-rival/#player-build', 'Rayquaza Unnerve Build', 'Reduce 9-pt cost for Classic teams'),
        ('/pokerogue/shiny-luck-eggs/', '1/12 Candy Shiny Eggs', 'Same-species shiny pity after Passive unlock'),
        ('/pokerogue/mystery-encounters/?event=the-winstrate-challenge', 'Macho Brace Event', 'Winstrate Challenge (Waves 100–180)'),
    ]
    costs = [
        ('1 pt', '25', '40', '25', '60', '20'),
        ('2 pts', '50', '40', '25', '60', '20'),
        ('3 pts', '75', '35', '20', '50', '15'),
        ('4 pts', '100', '30', '15', '40', '12'),
        ('5 pts', '150', '25', '12', '35', '10'),
        ('6 pts', '200', '20', '10', '30', '8'),
        ('7 pts', '300', '15', '8', '20', '7'),
        ('8 pts', '450', '10', '5', '15', '6'),
        ('9 pts', '450', '10', '5', '15', '6'),
        ('10 pts', '600', '10', '5', '15', '5'),
    ]
    parts = [
        ('table', 'Friendship thresholds and Candy costs by starter cost (1–10)',
         '<p>Every time a starter fills its friendship bar, it earns <strong>1 Starter Candy</strong> and resets the bar. Cheaper starters need less friendship per candy, while expensive legendaries need fewer candies to unlock their Passive and Cost Reductions (v1.12.3.1):</p>'
         + entity_strip([
             ('soothe_bell.png', 'Soothe Bell', '+50% friendship per stack (up to 3×)'),
             ('rare_candy.png', 'Rare Candy', '+18 friendship in Classic (3× multiplier)'),
             ('382.png', '9-Pt Legendaries', 'Only 10 Candies for Passive, 5 for Cost Cut 1'),
             ('959.png', '4-Pt Staples', '30 Candies for Passive, 15 for Cost Cut 1'),
         ])
         + table(['Base starter cost', 'Friendship per Candy', 'Unlock Passive', 'Cost Reduction 1', 'Cost Reduction 2', 'Buy Same-Species Egg'], costs, 'Starter candy and friendship costs')),
        ('farm', 'Fastest way to farm Candies (Classic 3× multiplier)',
         '<p><strong>Farm Starter Candies in Classic Mode, not Endless.</strong> Release v1.12.3.1 applies a <strong>3× candy friendship multiplier in Classic</strong>:</p>'
         + table(['Action', 'Base friendship (Endless)', 'Classic Mode (3× candy gain)'], [
             ('Participate in a battle', '+3', '+9 per battle (18 in double battles with Lures)'),
             ('Feed a Rare Candy', '+6', '+18 per Rare Candy'),
             ('Fainting in battle', '−5', '−5 (avoid letting your candy target faint)'),
             ('Soothe Bell (held item)', '+50% per stack', 'Stacks up to 3× Soothe Bells for massive per-wave candy gains'),
         ], 'Friendship gain rates')
         + '<ol><li>Start a <a href="/pokerogue/classic-guide/">Classic run</a> with your target starter as the lead carry (or paired in double battles).</li><li>Pick <strong>Lures</strong> whenever offered so double battles grant double friendship per wave.</li><li>Stack <strong>Soothe Bells</strong> on the target Pokémon and feed it every Rare Candy you see.</li><li>Hatching or catching duplicates of that species also awards bonus candies directly (with extra candies for shinies and bosses).</li></ol>'),
        ('priority', 'What to unlock first with Starter Candies',
         '<ul><li><strong>1st priority — Passive Ability:</strong> Often transforms a starter’s viability (e.g., Mold Breaker/Teravolt on <a href="/pokerogue/kyogre-build/">Kyogre</a>, Steelworker on Tinkaton, or Sturdy on tanks).</li><li><strong>2nd priority — Cost Reduction 1:</strong> Lets you fit a carry plus utility/shinies into the 10-point Classic budget.</li><li><strong>3rd priority — Same-Species Eggs:</strong> Best way to hunt a specific starter’s Rare Egg Move and <a href="/pokerogue/shiny-luck-eggs/">1/12 shiny variants</a> once Passive and Cost Reduction are done.</li></ul>'
         '<p><strong>Release v1.12.3.0–v1.12.3.1 balance note:</strong> 20 starters received Egg Move adjustments and 24 species/forms had their Passives updated in v1.12.3.0; Hotfix v1.12.3.1 further corrected Snover and base Abomasnow’s Passive to <strong>Ice Body</strong> (Mega Abomasnow keeps Grassy Surge) and adjusted Egg Moves for Ho-Oh (Beak Blast → Drill Peck), Fletchling (Bulk Up / High Jump Kick → Swords Dance / Close Combat) and Nihilego (Giga Drain → Muddy Water). Verify your target starter’s current Passive in-game before spending candies; the candy and friendship thresholds above are unchanged.</p>'),
    ]
    return render(
        'candy-passives',
        'PokeRogue Candy & Friendship Guide: Passive Costs & Fast Farming',
        'Complete v1.12.2.8 PokeRogue Starter Candy & Friendship table: exact points per candy, Passive unlock and cost reduction prices, plus 3× Classic farming.',
        'PokeRogue Candies, Friendship & Passives guide',
        '<strong>Farm Starter Candies in Classic Mode (3× candy friendship multiplier) using Lures for double battles, Rare Candies (+18 in Classic) and Soothe Bells.</strong> Unlock the Passive Ability first before Cost Reductions or Same-Species Eggs.',
        parts, 'soothe_bell.png', 'Soothe Bell item icon from PokeRogue', '',
        data_format='other', actions=actions,
    )


def gimmighoul():
    actions = [
        ('/pokerogue/form-items/', 'All 131 Form Items', 'Filter Gigantamax & Mega Stone triggers'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Guide', 'Track economy rewards across 200 waves'),
        ('/pokerogue/dna-splicers/', 'DNA Splicers Calc', 'Test Gholdengo (Good as Gold) fusions'),
        ('/pokerogue/candy-passives/', 'Candy & Passives', 'Unlock Gholdengo’s Honey Gather passive'),
    ]
    parts = [
        ('count', 'Count the rewards you picked',
         entity_strip([
             ('999.png', 'Gimmighoul (Chest)', 'Keep in party while picking treasure rewards'),
             ('1000.png', 'Gholdengo (Steel/Ghost)', 'Good as Gold + Honey Gather passive'),
         ])
         + table(['Reward', 'Evolution points'], [
             ('Nugget', '1'), ('Big Nugget', '2'), ('Relic Gold', '3'), ('Golden Punch on Gimmighoul', '1'), ('Amulet Coin', '1'), ('Golden Poké Ball', '1')], 'Gimmighoul points')
         + '<p>Two Relic Gold rewards and two Big Nuggets give 3 + 3 + 2 + 2 = 10. One of each gives six points: 1 + 2 + 3. Cash earned from winning a battle does not turn into points just because your wallet grows.</p>'),
        ('check', 'If it still has not evolved', '<ol><li>Check when Gimmighoul joined. Nuggets collected before it entered your party did not add to its tracker.</li><li>Check the holder of Golden Punch. A teammate earning money with it does not give Gimmighoul that held-item point.</li><li>Read the number on the evolution tracker when available. It combines treasure reward progress and eligible persistent items. Let Gimmighoul gain a level after reaching ten.</li></ol>'),
        ('rules', 'Evolution reference', '<p>The ' + link('https://wiki.pokerogue.net/pokedex:1000', 'Gholdengo evolution entry') + ' lists values for both Chest and Roaming forms. The ' + link(RELEASE + 'modifier/modifier.ts', 'game’s treasure tracker') + ' updates the Pokémon present when a money reward is collected.</p>'),
    ]
    return render('gimmighoul', 'PokeRogue Gimmighoul Evolution: Count 10 Treasure Points', 'Calculate which rewards count toward Gholdengo, check the tracker and level up Gimmighoul after reaching ten points.', 'How to evolve Gimmighoul into Gholdengo', '<strong>Keep Gimmighoul in your party while collecting treasure, reach ten points, then level it up.</strong> Track the reward items themselves. You can spend your shop money normally.', parts, '999.png', 'Chest Form Gimmighoul', '', data_format='other', actions=actions)


def dark():
    actions = [
        ('/pokerogue/mystery-encounters/?event=dark-deal', 'Open in Encounter Filter', 'Compare Dark Deal against all 31 events'),
        ('/pokerogue/clowning-around/', 'Clowning Around Guide', 'Waves 80–180: Boss Mr. Mime + Blacephalon'),
        ('/pokerogue/trash-to-treasure/', 'Trash to Treasure Guide', 'Waves 100–180: 2.5× shop penalty vs Garbodor'),
        ('/pokerogue/eternatus/#catch', 'Boss Capture Rules', 'Master Ball & shield rules for bosses'),
    ]
    parts = [
        ('choose', 'Choose by what this run can afford to lose', table(['Your situation', 'Recommendation', 'Reason'], [
            ('You depend on one carry or a hard-to-replace support', 'Refuse if losing that member would end your plan.', 'You do not choose the donor. Keeping a weak bench member does not guarantee that it will be selected.'),
            ('Your goal is collecting starters and the remaining team can handle a boss', 'Consider accepting.', 'You gain a catch opportunity, but must handle the encounter with one fewer original team member.'),
            ('You mainly want five Rogue Balls', 'Do not treat this as a free ball pickup.', 'The team change happens before the fight. The balls are payment for a real risk.'),
            ('You have fainted party members', 'Do not assume they are protected or guaranteed donors.', 'The release code permits fainted members in the random selection, while protecting the last battle-able member.')])
         + '<p>Each Rogue Ball has a 3× catch multiplier against an eligible target, compared with 2× for an Ultra Ball. See the <a href="/pokerogue/eternatus/#catch">boss capture checklist</a> and the <a href="/pokerogue/mystery-encounters/">full 31 Mystery Encounters filter</a>.</p><p>Before accepting, identify the jobs your team needs for the next boss: damage, survival, status control or catching. If losing any one of those jobs breaks the plan, refusing preserves the team you already built.</p>'),
        ('sequence', 'What accepting actually does', '<ol><li>A random party member is removed. This is not a screen where you nominate a sacrifice.</li><li>You receive five Rogue Balls and a new boss encounter is generated.</li><li>The removed member’s non-form-changing held items are carried into the opponent configuration. A well-equipped donor can therefore leave you facing an equipped opponent.</li><li>Fight and attempt to catch the new Pokémon if that is your goal. A catchable encounter is not a guaranteed catch or a free replacement already added to your party.</li></ol><p>Do not plan on getting the original member back by refusing the battle afterward. Refusing the initial offer is the choice that leaves your team intact, with no reward or encounter EXP.</p>'),
        ('pool', 'Read the odds as cost bands, not catch chances', '<p>The checked release rolls <strong>35% for cost 6, 50% for cost 7, 10% for cost 8 and 5% for cost 9–10</strong>. Those are selection bands in the source, not the probability of catching the result or a guarantee of a particular species.</p><p>The selection tries to match the removed member’s typing. A Mono-Type Challenge supplies its required type instead. If the requested combination has no eligible result, the selection helper can fall back; do not promise yourself one legendary from a type alone. The exclusion list includes Mythicals, Ultra Beasts, Paradox Pokémon, Eternatus, certain special forms and—since <strong>Hotfix v1.12.3.1</strong>—the exact species you traded away (so Dark Deal no longer returns the same species, though another stage in the same evolution line remains eligible if it fits the cost band).</p>'),
        ('availability', 'When the encounter is eligible', '<p>Dark Deal starts at wave 30 within the Mystery Encounter window ending at 180, requires at least two party members, and is disabled for Hardcore and Mono-Generation Challenges in the checked release. Eligibility does not mean it must appear. Mystery Encounters belong to Classic and Challenge runs, not Daily or Endless. See ' + link('https://wiki.pokerogue.net/gameplay:mysteryencounters#dark_deal', 'PokéRogue Wiki · Dark Deal') + ' for dialogue details.</p>'),
    ]
    return render('dark-deal', 'PokeRogue Dark Deal: Accept or Refuse?', 'Decide whether to accept PokeRogue’s Dark Deal: random party loss, held items, boss capture and current cost bands explained before you commit.', 'PokeRogue Dark Deal: accept or refuse?', '<strong>Refuse if your run cannot survive losing an essential team member.</strong> Accepting removes a randomly selected Pokémon and opens a catchable boss fight. You get five Rogue Balls, not a guaranteed safe upgrade.', parts, 'dark_deal_scientist.png', 'The scientist sprite used by PokeRogue’s Dark Deal encounter', 'Original encounter sprite from the assets revision linked to v1.12.2.4; identification art, not a playthrough screenshot.', data_format='other', actions=actions)


def trash():
    actions = [
        ('/pokerogue/mystery-encounters/?event=trash-to-treasure', 'Open in Encounter Filter', 'View Trash to Treasure in the 31-event filter'),
        ('/pokerogue/form-items/?type=gmax&q=Garbodor', 'G-Max Garbodor Form', 'Check Max Mushrooms entry for Garbodor'),
        ('/pokerogue/clowning-around/', 'Clowning Around Guide', 'Compare Ultra-tier Waves 80–180 encounter'),
        ('/pokerogue/dark-deal/', 'Dark Deal Guide', 'Compare Rogue-tier random sacrifice risk'),
    ]
    parts = [
        ('choice', 'Compare the two costs',
         entity_strip([
             ('leftovers.png', 'Leftovers (max 4)', '1/16 max HP heal per turn when injured'),
             ('569-gigantamax.png', 'Boss G-Max Garbodor', 'Opens with Toxic + Stockpile + extra bar'),
         ])
         + table(['Choice', 'Immediate result', 'Cost to your run'], [
             ('Dig for Valuables', 'One Leftovers and one Shell Bell, subject to item application limits.', 'Black Sludge raises shop item and reroll costs to 2.5 times their normal price for the rest of the run.'),
             ('Investigate Further', 'A boss battle against Gigantamax Garbodor.', 'The fight starts with Toxic and Stockpile effects, and the boss has an extra health segment. You must survive before choosing a reward.')])
         + '<p><strong>Favor investigating when your team can handle the battle and still needs its money for later healing or rerolls.</strong> Favor digging only when avoiding that immediate fight is worth the permanent price penalty and the healing items materially help your plan. See also the <a href="/pokerogue/mystery-encounters/">all 31 Mystery Encounters filter</a>.</p>'),
        ('budget', 'Estimate the price penalty before digging', '<p>Use the prices currently shown in your run as a baseline. A future purchase that would cost 1,000 would cost about 2,500 under a 2.5× multiplier: 1,500 extra. For a planned set of purchases with normal total cost B, the extra burden is about 1.5 × B, before other price modifiers or rounding.</p><p>The penalty lasts for the remaining run. Do not take the healing items expecting a biome change to reset shop prices. Leftovers stacks up to four on one holder. Each copy restores about one sixteenth of its maximum HP at turn end while injured. If your intended holder already has four, another copy brings it no additional healing.</p>'),
        ('battle', 'Prepare for Garbodor’s opening', '<p>Investigating reveals Gigantamax Garbodor. In the checked release it opens with <strong>Toxic against your side and Stockpile on itself</strong> before normal move choices. Its move set is Gunk Shot, Stomping Tantrum, Hammer Arm and Payback; it has one additional boss health segment.</p><p>Before choosing, consider whether your available team can take that opening and finish a shielded fight. Do not judge the route only by Poison typing: its listed attacks also cover Ground, Fighting and Dark.</p><p>After victory, the reward selection includes Leftovers plus Rogue-, Ultra- and Great-tier options. <strong>These are choices on a reward screen, not four items automatically awarded together.</strong></p>'),
        ('recognize', 'Recognize this encounter and its limits', '<p>Trash to Treasure is eligible from wave 100 within the Mystery Encounter window ending at 180, needs at least three party members and appears at most once per run. The checked code exposes investigation and digging; it does not offer a standard free “leave” option. See ' + link('https://wiki.pokerogue.net/gameplay:mysteryencounters#trash_to_treasure', 'PokéRogue Wiki · Trash to Treasure') + ' for event notes.</p>'),
    ]
    return render('trash-to-treasure', 'PokeRogue Trash to Treasure: Dig or Investigate?', 'Compare PokeRogue Trash to Treasure choices: healing items with a lasting shop penalty, or a Garbodor fight with reward options. Plan the trade-off.', 'Trash to Treasure: dig or investigate?', '<strong>Digging avoids the fight but makes shop items and rerolls cost 2.5× for the rest of the run.</strong> Investigating risks a Garbodor boss battle and lets you choose a reward afterward. Decide which cost your current team can afford.', parts, '569-gigantamax.png', 'Original PokeRogue Gigantamax Garbodor animation sheet, showing the encounter Pokémon', 'Original game animation sheet, linked assets revision for v1.12.2.4. Game artwork remains with its respective owners.', data_format='other', actions=actions)


def mobile():
    actions = [
        ('/pokerogue/classic-guide/', 'Classic 1–200 Guide', 'Start your first Classic run after logging in'),
        ('/pokerogue/biomes/', 'Biome Route Finder', 'Keep this interactive map open in a second tab'),
        ('/pokerogue/dna-splicers/', 'DNA Splicers Calc', 'Plan fusions without leaving your browser'),
        ('/pokerogue/mystery-encounters/', 'Encounter Filter', 'Look up any Classic event by wave number'),
    ]
    parts = [
        ('version', 'Choose the version before installing anything', table(['Route', 'Use it for', 'Keep in mind'], [
            ('pokerogue.net in your browser', 'Starting with the original online game.', 'Opens a login/account screen; Megabonk.org does not operate accounts or host your run.'),
            ('Home-screen web app or shortcut', 'Opening that same site with less browser chrome on Android or iPhone.', 'Adding a shortcut does not create an offline copy of the game or remove its account requirements.'),
            ('Admiral Billy’s community app', 'A separate desktop or Android wrapper with an offline mode option.', 'Community project; there is no official iOS App Store release. Follow its own GitHub instructions rather than random APK mirrors.')])
         + '<p>Start with the browser route unless you specifically need offline play. Changing how a site opens is different from changing which game files and save system you use.</p>'),
        ('open', 'Open the original game', '<p>' + link('https://pokerogue.net/', 'Open PokéRogue on pokerogue.net') + '</p><ol><li>Check the address is <strong>pokerogue.net</strong>. Look-alike domains often host unrelated mini-games.</li><li>Let the initial game files load, then sign in or register an account. Returning players keep their cloud progress on pokerogue.net.</li><li>If you only want a full-screen icon on your phone, use your browser’s Add to Home Screen feature below.</li></ol>'),
        ('shortcut', 'Add a home-screen entry (Android &amp; iPhone)', '<ul><li><strong>Android / Chrome:</strong> open pokerogue.net, tap the three-dot menu and select <strong>Install app</strong> or <strong>Add to Home screen</strong>.</li><li><strong>iPhone / iPad (Safari):</strong> open pokerogue.net in Safari, tap the <strong>Share</strong> icon and choose <strong>Add to Home Screen</strong>. Because Apple restricts third-party APK-style wrappers, Safari + Home Screen is the standard iOS route.</li></ul>'),
        ('controls', 'How to open the menu and basic controls',
         table(['Action', 'Keyboard default', 'Mobile touch / controller'], [
             ('Open Menu (Settings, Egg Gacha, Save & Quit)', 'M or Esc', 'Tap the on-screen Menu button (or Start/Options on controller)'),
             ('Confirm / Advance', 'Z, Space or Enter', 'Tap A button'),
             ('Cancel / Go back', 'X or Backspace', 'Tap B button'),
             ('Move / Select options', 'Arrow keys or WASD', 'On-screen D-pad'),
             ('Cycle stats / speed toggle', 'C / V', 'Adjust Game Speed in Menu → Game Settings'),
         ], 'PokeRogue controls')
         + '<p>Full keybindings and remapping options are listed on the ' + link('https://wiki.pokerogue.net/gameplay:controls', 'PokéRogue Wiki controls page') + '.</p>'),
        ('offline', 'Keep offline progress separate', '<p>Admiral Billy’s community wrapper supports downloading game files for offline desktop and Android play. Data can transfer <strong>from online to offline, but not back from offline to online</strong>. Treat an offline run as a separate commitment and export a backup before updating or switching builds.</p>'),
        ('troubleshooting', 'Fix mobile browser crashes and lag',
         '<ol><li><strong>Turn off Move Animations:</strong> Open Menu → Game Settings and disable Move Animations and Battle Scene extras to cut mobile RAM usage dramatically.</li><li><strong>Enable “On-Demand BGM Loading” for memory crashes (v1.12.3.1):</strong> Open Menu → Audio Settings and toggle <strong>On-Demand BGM Loading</strong> On. Hotfix v1.12.3.1 defaults this setting to Off (reverting v1.12.3.0’s automatic music memory savings), so turning it On restores lower audio memory usage on supported browsers; the hotfix also fixed a progression freeze when streaming audio was disabled.</li><li><strong>Switch to landscape and close background tabs:</strong> iOS Safari and mobile Chrome reload heavy canvas tabs when memory runs low.</li><li><strong>Never clear site data without verifying your cloud login:</strong> Online progress lives on your pokerogue.net account, while offline/local settings are stored in browser storage.</li><li><strong>Check server status before reinstalling:</strong> If login hangs across devices, check the project Discord or try again later rather than installing an unofficial APK.</li></ol>'),
    ]
    return render('mobile', 'PokeRogue Mobile: Browser, Home Screen or App?', 'Choose the original PokeRogue mobile browser game, a home-screen shortcut or a community app. Check account and offline-save boundaries before switching.', 'PokeRogue on mobile: choose the right version', '<strong>Start at pokerogue.net in your browser.</strong> Use Add to Home Screen on Android or iPhone Safari for full-screen play, press M/Esc (or the on-screen Menu button) to open settings, and disable move animations if mobile Safari crashes.', parts, 'original-menu.png', 'PokeRogue original client account screen in Chinese, with username, password and external sign-in choices', 'Original-site account screen captured 6 November 2026; interface inspection only.', data_format='other', actions=actions)


def manifest():
    m = json.loads((ROOT / 'data/pokerogue-pages.json').read_text(encoding='utf8'))
    m['by'] = {p['slug']: p for p in m['pages']}
    return m


HOME = {
    'title': 'PokeRogue: Play Online & Encounter Guides',
    'description': 'Load the original PokeRogue browser game, sign in to start a run, and find guides for mobile versions, Dark Deal and Trash to Treasure encounter choices.',
    'image': 'frames/wave-195-mega-rayquaza-boss.webp',
}
CHEAT = [
    ('Endless Fusion Preset', 'Blissey (1st) + Garganacl (2nd) = 178 avg HP + Sturdy Metal Burst. <a href="/pokerogue/dna-splicers/?preset=blissey-garganacl">Open in Fusion Calc →</a>'),
    ('Wave 200 Wall Preset', 'Tinkaton (1st) + Dachsbun (2nd) = Fairy/Steel (BST 493) with Dragon, Poison &amp; Fire immunity vs Eternatus. <a href="/pokerogue/dna-splicers/?preset=tinkaton-dachsbun">Open in Fusion Calc →</a>'),
    ('Fastest Space Route', 'Town → Plains → Lake → Swamp → Graveyard → Abyss → Space (6 transitions; final Abyss exit rolls 50%). <a href="/pokerogue/biomes/?from=town&to=space">Open in Biome Planner →</a>'),
    ('Wave 195 Mega Rayquaza', 'Delta Stream removes Flying weaknesses (Ice hits 2×, not 4×). Stack X Items on 191–194. <a href="/pokerogue/rayquaza-rival/">Full boss guide →</a>'),
    ('Clowning Around (80–180)', 'Double Boss Mr. Mime + Blacephalon opens with Taunt; Option 2 rerolls Lucky Eggs. <a href="/pokerogue/clowning-around/">Check all 3 choices →</a>'),
    ('Dark Deal &amp; Trash', 'Dark Deal sacrifices a random member for 5 Rogue Balls; Digging adds a 2.5× shop penalty. <a href="/pokerogue/mystery-encounters/">Filter all 31 events →</a>'),
]


def homepage():
    from hub_components import Hub
    m = manifest()
    h = Hub(m, BASE, 'pr', '/assets/pokerogue', thumb_dir='')
    bg = ''
    hero = h.hero(
        kicker='Turn-based Pokémon roguelite · Interactive tools & guides', title='PokeRogue ', sub='play online &amp; encounter guides',
        deck='Build a team, plan 35-biome routes, test DNA Splicer fusions with shareable preset links, and clear Wave 195 Mega Rayquaza and Wave 200 Eternatus.',
        status=['Browser game · Account required', 'Release v1.12.3.1 verified', 'Updated 2 Jan 2027', f'4 interactive tools · {len(ALL_GUIDE_SLUGS)} guides'],
        actions=[('Play on pokerogue.net ↓', '#play', False), ('Open Fusion Calculator', '/pokerogue/dna-splicers/', True)], bg_attr=bg)
    # Inject 4 signature entity pills inside hero (Calamity benchmark)
    pills = [
        ('/pokerogue/rayquaza-rival/', '384-mega.png', 'Wave 195 Rayquaza', 'Delta Stream & Build'),
        ('/pokerogue/kyogre-build/', '382-primal.png', 'Primal Kyogre Build', 'Blue Orb · Teravolt'),
        ('/pokerogue/dna-splicers/?preset=blissey-garganacl', 'dna_splicers.png', 'DNA Splicer Calc', '33 species · ?preset='),
        ('/pokerogue/biomes/?from=town&to=space', 'map.png', '35-Biome Planner', 'Shortest Map routes'),
    ]
    pills_html = '<div class="pr-hero-entities" data-hub-entries>' + ''.join(
        f'<a class="pr-hero-pill" href="{escape(href, quote=True)}">{img_tag(im, "", eager=True)}<span><strong>{escape(t)}</strong><small>{escape(s)}</small></span></a>'
        for href, im, t, s in pills
    ) + '</div>'
    if '</header>' not in hero:
        raise RuntimeError('PokeRogue homepage hero missing </header> anchor for entity pills')
    hero = hero.replace('</header>', pills_html + '</header>', 1)

    cards = h.cards(heading='Pick the job you have right now', bg_attr=bg)
    cards = cards.replace('<section class="pr-tasks"', '<section class="pr-tasks" data-hub-entries', 1)
    cards = cards.replace('href="dna-splicers/"', 'href="/pokerogue/dna-splicers/"').replace('href="biomes/"', 'href="/pokerogue/biomes/"').replace('href="rayquaza-rival/"', 'href="/pokerogue/rayquaza-rival/"').replace('href="kyogre-build/"', 'href="/pokerogue/kyogre-build/"').replace('href="mystery-encounters/"', 'href="/pokerogue/mystery-encounters/"').replace('href="clowning-around/"', 'href="/pokerogue/clowning-around/"').replace('href="classic-guide/"', 'href="/pokerogue/classic-guide/"').replace('href="mobile/"', 'href="/pokerogue/mobile/"')
    cheat = h.cheat(m['preview']['title'], m['preview']['intro'], CHEAT, bg_attr=bg)
    play = (
        '<section class="pr-band pr-start" id="play"><div class="pr-start-grid"><div><h2>Play on pokerogue.net</h2>'
        '<p>Open the original game in its own tab to sign in, register and continue your run.</p>'
        '<p><a class="button" href="https://pokerogue.net/" target="_blank" rel="noopener noreferrer">Play on pokerogue.net ↗</a></p>'
        '<p class="pr-entry-note">Sign-in, registration and saves are managed by the original game. Keep this guide open in a separate tab.</p></div>'
        '<figure class="game-image"><img src="/assets/pokerogue/original-menu.png" width="1280" height="720" alt="Original PokeRogue account screen" loading="lazy"></figure></div></section>'
    )
    start = (
        '<section class="pr-band" id="start"><h2>Start with the original game</h2><ol><li>Choose Play on pokerogue.net above. The original game opens in a new tab.</li>'
        '<li>Use your PokeRogue account or choose the original game’s registration option. This is an account-based game, not a guest-play demo.</li>'
        '<li>Follow the original game’s menus to begin or continue your run. Keep this guide tab open to check encounter choices, wave milestones and biome exits.</li></ol>'
        '<p>On a small screen, use touch controls and landscape view. For browser shortcuts, controls, crash fixes and community offline-app differences, use the '
        '<a href="/pokerogue/mobile/">mobile guide</a>. Do not assume a community app shares the web game’s account or saves.</p></section>'
    )
    about = (
        '<section class="pr-band" id="about-game"><h2>About this game entry</h2><p>PokéRogue is a fan-made, turn-based Pokémon roguelite by the Pagefault Games project. '
        'This independent page links to the original game at <strong>pokerogue.net</strong>; Megabonk.org does not operate the game, accounts or saves. '
        'It is a different game from <strong>Pokémon Emerald Rogue</strong> (a GBA ROM hack) and from <strong>PokeBonk</strong> (a real-time survivors-like fan game).</p>'
        '<p>Guide facts match release v1.12.3.1 from the open-source Pagefault Games repository. Pokémon names and artwork belong to their respective owners.</p></section>'
    )
    first_run = (
        '<section class="pr-band" id="first-run"><h2>Choose your first run</h2>'
        '<p><strong>Classic (200 waves):</strong> Pick one main carry (like Fuecoco or <a href="/pokerogue/kyogre-build/">Kyogre</a>), add a Pickup or daily purple-border Pokérus starter, and bring a Fairy/Steel or DoT counter for <a href="/pokerogue/rayquaza-rival/">Wave 195 Rayquaza</a> and <a href="/pokerogue/eternatus/">Wave 200 Eternatus</a>. See the full <a href="/pokerogue/classic-guide/">Classic Mode 1–200 guide</a>.</p>'
        '<p><strong>Daily Run (50 waves):</strong> Everyone starts with the same seeded team across five biomes. The seed resets at midnight UTC, and a run saved before rollover can still be finished.</p>'
        '<p><strong>Biomes, Fusions &amp; Endless:</strong> Use our <a href="/pokerogue/biomes/">35-biome Map route finder</a> in Classic, calculate <a href="/pokerogue/dna-splicers/">DNA Splicer fusions</a> live, and beat Wave 200 once to unlock <a href="/pokerogue/endless-guide/">Endless Mode</a>.</p>'
        '<p><strong>Menu &amp; Eggs:</strong> Press M or Esc to open the menu, or X/Backspace to cancel. Spend vouchers in Egg Gacha—see exact pull rates, pity and D–SSS Luck in the <a href="/pokerogue/shiny-luck-eggs/">Shiny, Luck &amp; Eggs guide</a>.</p></section>'
    )
    resources = (
        '<section class="pr-band" id="community"><h2>Updates and community help</h2><p>For game changes, check the '
        + link('https://github.com/pagefaultgames/pokerogue/releases', 'project release notes')
        + '. Check the ' + link('https://discord.gg/pokerogue', 'project Discord')
        + ' for announcements and account support.</p></section>'
    )
    body = hero + cards + cheat + play + start + first_run + h.updates(bg_attr=bg) + h.groups(bg_attr=bg) + about + resources + h.faq(bg_attr=bg)
    return f'<main class="wrap" id="main">{body}</main>', h.faq_questions()


def ads(html):
    return html.replace('</head>', AD + '</head>', 1)


from pokerogue_biomes import EXTRA_BUILDERS

BIOME_CTX = {
    'loadout_card': loadout_card,
    'entity_strip': entity_strip,
    'media_grid': media_grid,
    'table': table,
    'render': render,
    'ref_data': ref_data,
}

GUIDE_BUILDERS = [
    ('mobile', mobile),
    ('dark-deal', dark),
    ('trash-to-treasure', trash),
    ('eternatus', eternatus),
    ('gimmighoul', gimmighoul),
    ('form-items', forms),
    ('classic-guide', classic_guide),
    ('endless-guide', endless_guide),
    ('biomes', biomes),
    ('mystery-encounters', mystery_encounters),
    ('shiny-luck-eggs', shiny_luck_eggs),
    ('dna-splicers', dna_splicers),
    ('candy-passives', candy_passives),
    ('rayquaza-rival', rayquaza_rival),
    ('kyogre-build', kyogre_build),
    ('clowning-around', clowning_around),
] + [(slug, (lambda f=fn: f(BIOME_CTX))) for slug, fn in EXTRA_BUILDERS]

ALL_GUIDE_SLUGS = [slug for slug, _ in GUIDE_BUILDERS]


def build():
    import game_seo
    PAGE_FAQS.clear()
    main, questions = homepage()
    register_seo(questions)
    game_seo.settings.cache_clear()
    hv = lf_hash8('/assets/pokerogue/hub.css')
    html = ads(shell(BASE, HOME, 'pr-hub', f'<link rel="stylesheet" href="/assets/pokerogue/hub.css?v={hv}">', main, 'website', data_format='hub'))
    write_html(ROOT / 'pokerogue/index.html', html, encoding='utf8')
    rendered = [(slug, ads(fn())) for slug, fn in GUIDE_BUILDERS]
    register_seo(questions)
    game_seo.settings.cache_clear()
    for slug, doc in rendered:
        p = ROOT / 'pokerogue' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, doc, encoding='utf8')
    from pokerogue_trust import build as build_trust
    build_trust(shell)
    privacy()
    # 导航、面包屑、相关任务、页脚与登记来自 data/pokerogue-pages.json（02 §2.6、§5.2）
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'pokerogue'], check=True, stdout=subprocess.DEVNULL)
    game_seo.settings.cache_clear()
    for fp in (ROOT / 'pokerogue').rglob('index.html'):
        t0 = fp.read_text(encoding='utf8')
        n0 = game_seo.edit(fp, t0)
        if n0 != t0:
            fp.write_text(n0, encoding='utf8', newline='\n')
    print(f'Built PokeRogue home, {len(GUIDE_BUILDERS)} guides and About/Contact')


def register_seo(questions):
    """首页与内页 FAQ 登记到 data/game-seo.json（可见问答与 FAQPage 同源），新页补进 pages_list.txt（保原换行原位追加）。"""
    f = ROOT / 'data/game-seo.json'
    raw_bytes = f.read_bytes()
    eol = '\r\n' if b'\r\n' in raw_bytes else '\n'
    d = json.loads(raw_bytes.decode('utf8'))
    d['pages']['pokerogue/index.html'] = {
        'questions': list(questions),
        'faq_review': 'Hub FAQ from data/pokerogue-pages.json (v3.142 F9); visible answers and FAQPage share one source (2026-12-31).',
        'language_review': 'No equivalent language page identified; do not map unrelated topics.',
        'reviewed_candidates': list(questions),
    }
    for key, qs in sorted(PAGE_FAQS.items()):
        if qs:
            d['pages'][key] = {
                'questions': list(qs),
                'faq_review': 'Guide FAQ from build_pokerogue.py (v3.142); visible <section id="faq"> and FAQPage share one source (2026-12-31).',
                'language_review': 'No equivalent language page identified; do not map unrelated topics.',
                'reviewed_candidates': list(qs),
            }
        elif key in d['pages'] and not d['pages'][key].get('reviewed_candidates'):
            d['pages'][key]['questions'] = []
            d['pages'][key]['reviewed_candidates'] = []
    new = (json.dumps(d, ensure_ascii=False, indent=2) + '\n').replace('\n', eol).encode('utf8')
    if raw_bytes != new:
        f.write_bytes(new)

    pl = ROOT / 'pages_list.txt'
    pl_raw = pl.read_bytes()
    pl_eol = '\r\n' if b'\r\n' in pl_raw else '\n'
    text = pl_raw.decode('utf8')
    all_slugs = ('about', 'contact') + tuple(ALL_GUIDE_SLUGS)
    add = ''.join(f'https://megabonk.org{BASE}{s}/{pl_eol}' for s in all_slugs if f'{BASE}{s}/' not in text)
    if add:
        if text and not text.endswith(('\n', '\r\n')):
            add = pl_eol + add
        pl.write_bytes((text + add).encode('utf8'))


def privacy():
    """站级隐私页为本专区保留一节（02 §5.1），已有则不重复。"""
    f = ROOT / 'privacy-policy.html'
    s = open(f, encoding='utf8', newline='').read()
    if 'id="pokerogue"' in s:
        return
    section_html = (
        '<h2 id="pokerogue">PokeRogue guides</h2><p>Reviewed 31 December 2026. These pages host no game client, account or save and embed no third-party game window. '
        'The Play button and the source links open pokerogue.net, GitHub or the community wiki in a new tab only when you click them, and that site then applies its own privacy practices; '
        'sign-in and saves are handled entirely by the original game. Interactive calculators run locally in your browser with zero storage or external requests. Ordinary guide pages inherit this site’s existing ad loader and site-wide Umami analytics described here; '
        'About and Contact carry no advertising. Cloudflare hosting and possible performance measurement are described above.</p>'
    )
    marker = '<h2 id="midgard-survivors">'
    if marker not in s:
        raise SystemExit('privacy-policy.html: marker section not found')
    with open(f, 'w', encoding='utf8', newline='') as out:
        out.write(s.replace(marker, section_html + marker, 1))


if __name__ == '__main__':
    build()
