NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""PokéLit section generator: hub + Moves/Evolutions + Legendaries/Rifts + Items/Shinies."""
from collections import defaultdict
import hashlib
import html as H
import json
from pathlib import Path
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]


def asset_hash(rel_path):
    return hashlib.sha256((ROOT / rel_path).read_bytes()).hexdigest()[:8]
CONTACT_EMAIL = json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']
DATA = json.loads((ROOT / 'data/pokelit-data.json').read_text(encoding='utf8'))
THEME_V = '20261205'
THEME_CSS_V = asset_hash('assets/pokelit/theme.css')
UPDATED = 'December 12, 2026'
DEX_COUNT = DATA["dex_count"]

TYPE_ABBR = ['Nor', 'Fir', 'Wat', 'Gra', 'Ele', 'Ice', 'Fig', 'Poi', 'Gro', 'Fly', 'Psy', 'Bug', 'Roc', 'Gho', 'Dra', 'Dar', 'Ste', 'Fai']
ALL_TYPES = ['Normal', 'Fire', 'Water', 'Grass', 'Electric', 'Ice', 'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy']

HOME_FAQ = [
    ('Where do I redeem PokéLit promo codes?', 'Sign in to your account, open Settings > Promo code, and enter an active code. Official codes are posted on the developer Discord server and in game announcements. PokéLit is free—avoid any site asking for payment for codes or tickets.'),
    ('Do I need to download an APK to play PokéLit?', 'No. Play directly in your browser at pokelit.0d4y.cc on PC, phone, or tablet. On mobile, you can install it as an app using your browser’s Add to Home Screen option.'),
    ('Can I play PokéLit on my phone?', 'Yes. Rotate to landscape orientation, drag anywhere on screen to move, and use the top-right button to pause. Open Settings > Controls > Place the buttons to reposition attacks, pause, and a fixed joystick.'),
    ('How does PokéLit multiplayer and PokéLit Plaza work?', 'Online co-op supports up to 4 players: add friends by nickname, invite them into a room, share experience, and revive fallen teammates by standing next to them. The Hub button opens PokéLit Plaza, a live social square with chat, emotes, trainer wardrobe, and direct run portals.'),
    ('How do cloud saves and account recovery work?', 'A free account (username and password, or Google sign-in) saves your progress in the cloud so you can continue on any device. If you created a username and password, link your Gmail in account settings so you can recover access with Google sign-in.'),
    ('What are the shiny odds in PokéLit?', 'Wild spawns have a 1 in 4096 shiny chance—defeat the sparkling Pokémon to add it to your collection. Gacha pulls have a 1 in 100 shiny chance, and duplicate shinies award triple PokéCoins.'),
    ('What is the only official PokéLit website?', 'The only official site is pokelit.0d4y.cc. It is unrelated to pokelit.com (card service), Acebeam Pokelit AA flashlights, PokeBonk, or PokéSurvivor.'),
]


def esc(s):
    return H.escape(str(s), quote=True)


def external(url, label):
    return f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)} ↗</a>'


def sprite_img(pid, name, cls='poke-icon', eager=False):
    loading = '' if eager else ' loading="lazy"'
    return f'<img class="{cls}" src="/assets/pokelit/sprites/{pid}.webp" width="64" height="64" alt="{esc(name)} sprite in PokéLit"{loading}>'


def type_pills(types):
    return ''.join(f'<span class="type-pill">{esc(t)}</span>' for t in types)


def render_page(*, rel_url, title, desc, h1, eyebrow, format_name, answer_html, sections, og_image='/assets/pokelit/title-1280.webp', extra_scripts=(), faq_items=(), updated=UPDATED):
    nav = (
        '<a href="/pokelit/">Overview</a>'
        '<a href="/pokelit/moves-evolutions/">Moves &amp; Evolutions</a>'
        '<a href="/pokelit/legendaries-rifts/">Legendaries &amp; Rifts</a>'
        '<a href="/pokelit/items-shinies/">Items &amp; Shinies</a>'
        '<a href="/#more-games">More games</a>'
    )
    canonical = f'https://megabonk.org{rel_url}'
    toc_html = ''
    if len(sections) >= 4:
        toc_html = '<nav class="toc" aria-label="On this page">' + ''.join(
            f'<a href="#{k}">{esc(hd)}</a>' for k, hd, _ in sections
        ) + '</nav>'
    scripts_html = ''.join(f'<script defer src="{s}"></script>' for s in extra_scripts)
    body_sections = ''.join(f'<section id="{k}"><h2>{esc(hd)}</h2>{b}</section>' for k, hd, b in sections)
    hub_css = f'<link rel="stylesheet" href="/assets/pokelit/hub.css?v={asset_hash("assets/pokelit/hub.css")}">' if rel_url == '/pokelit/' else ''
    body_cls = 'guide-layout vs-guide pokelit-theme pokelit-hub' if rel_url == '/pokelit/' else 'guide-layout vs-guide pokelit-theme pokelit-guide'
    if rel_url == '/pokelit/':
        hero_main = (
            f'<main id="main" class="wrap">'
            f'<section class="pl-rift-hero">'
            f'<div class="pl-wrap pl-rift-in">'
            f'<div>'
            f'<p class="pl-kicker"><span class="pl-kicker-tag">FREE BROWSER SURVIVOR</span><span>{esc(eyebrow)} · UPDATED {esc(updated).upper()}</span></p>'
            f'<h1>{esc(h1)}</h1>'
            f'<div class="pl-hero-lead">{answer_html}</div>'
            f'<div class="pl-status-row"><span>{DEX_COUNT} Pokémon · 9 Regions</span><span>3,507 Moves · 18 Type Rifts</span><span>4-Player Co-Op · Cloud Save</span></div>'
            f'<div class="pl-hero-actions">'
            f'<a class="pl-btn-play" href="https://pokelit.0d4y.cc/" target="_blank" rel="noopener noreferrer">Play PokéLit (pokelit.0d4y.cc) ↗</a>'
            f'<a class="pl-btn-sec" href="/pokelit/moves-evolutions/">3,507 Moves &amp; Evolutions</a>'
            f'</div></div>'
            f'<div class="pl-cover-card">'
            f'<div class="pl-cover-bar"><span>POKELIT.0D4Y.CC // BROWSER &amp; PWA</span><span>29 STARTERS</span></div>'
            f'<img src="/assets/pokelit/title-800.webp" srcset="/assets/pokelit/title-800.webp 800w, /assets/pokelit/title-1280.webp 1280w" sizes="(max-width:960px) 100vw, 430px" width="1360" height="900" loading="eager" alt="PokéLit browser survivor title screen featuring Meowth and Press to start">'
            f'</div></div></section>'
            f'<div class="pl-dock-wrap"><div class="pl-wrap"><section class="pl-dock-panel pl-cards" data-hub-entries aria-label="Core PokéLit guides">'
            f'<div class="pl-dock-grid">'
            f'<a class="pl-dock-card" href="/pokelit/moves-evolutions/">{sprite_img(6, "Charizard", eager=True)}<div><strong>Moves &amp; Evolutions</strong><span>Max moves, cooldowns &amp; 18-type chart.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/legendaries-rifts/">{sprite_img(150, "Mewtwo", eager=True)}<div><strong>Legendaries &amp; Rifts</strong><span>89 rift legendaries, Titan Rifts &amp; Bonds.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/items-shinies/">{sprite_img(25, "Pikachu", eager=True)}<div><strong>Items, Starters &amp; Shinies</strong><span>13 held items, 29 starters &amp; shiny odds.</span></div></a>'
            f'</div>'
            f'<div class="pl-quick-links">'
            f'<a href="#play">Official Site &amp; Login</a>'
            f'<a href="#start">First-Session Route</a>'
            f'<a href="#devices">PC, Mobile &amp; PWA Controls</a>'
            f'<a href="#identity">PokéLit vs PokéSurvivor</a>'
            f'<a href="/pokelit/items-shinies/#arsenal">Arsenal Tickets Guide</a>'
            f'<a href="/pokelit/legendaries-rifts/#titan-rifts">Titan Rifts &amp; Minute-30 Arceus</a>'
            f'</div>'
            f'</section></div></div>'
            f'<div class="pl-wrap">'
            f'{toc_html}'
            f'<div class="article-layout"><article class="prose">{body_sections}</article></div>'
            f'</div></main>'
        )
    else:
        hero_main = (
            f'<main id="main" class="wrap">'
            f'<header class="article-head"><p>{esc(eyebrow)}</p><h1>{esc(h1)}</h1>'
            f'<div class="answer">{answer_html}</div>'
            f'<p class="byline">PokéLit Guide · Updated {esc(updated)}</p></header>'
            f'{toc_html}'
            f'<div class="article-layout"><article class="prose">{body_sections}</article></div>'
            f'</main>'
        )
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{esc(title)}</title>'
        f'<meta name="description" content="{esc(desc)}">'
        f'<link rel="canonical" href="{canonical}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="https://megabonk.org{og_image}">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/pokelit/base.css?v=20261119">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/pokelit/theme.css?v={THEME_CSS_V}">'
        f'{hub_css}'
        f'{NITRO_ADS}'
        f'{scripts_html}'
        f'</head><body class="{body_cls}" data-format="{format_name}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/pokelit/"><span>PokéLit<small>Browser Guide &amp; Wiki</small></span></a>'
        f'<nav class="desktop-nav" aria-label="PokéLit navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="PokéLit mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'{hero_main}'
        f'<footer class="footer"><div class="wrap footer-grid">'
        f'<div><strong>Independent player guides</strong>'
        f'<p>Not affiliated with PokéLit, Nintendo, Creatures, GAME FREAK or The Pokémon Company. Sprites from PMD SpriteCollab (CC BY-NC 4.0).</p>'
        f'<a href="/#more-games">More games →</a></div>'
        f'<nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy-policy">Privacy</a></nav>'
        f'</div></footer>'
        f'</body></html>'
    )


def build_home():
    # Preserve exact title, meta description, H1, canonical for traffic protection (00 §5A)
    title = 'PokéLit Game: Original Site & PC/Mobile Start Guide'
    desc = 'Open the original PokéLit browser game, check its account requirement, learn PC and mobile controls, and distinguish it from similarly named games.'
    h1 = 'PokéLit game & starting guide'
    answer_html = (
        '<p>Play PokéLit free in your browser at <strong>pokelit.0d4y.cc</strong> on PC or mobile—no APK download needed. '
        f'Pick from {DEX_COUNT} playable Pokémon across 9 regions (including Shadow Mewtwo), compare 3,507 move entries, and join up to 4-player co-op rifts.</p>'
    )
    task_cards = (
        '<div class="task-grid">'
        f'<a class="task-card" href="/pokelit/moves-evolutions/">{sprite_img(6, "Charizard", eager=True)}<div><strong>Moves &amp; Evolutions</strong><span>Find Max moves, compare cooldowns and check the 18-type chart.</span></div></a>'
        f'<a class="task-card" href="/pokelit/legendaries-rifts/">{sprite_img(150, "Mewtwo", eager=True)}<div><strong>Legendaries &amp; Rifts</strong><span>All 89 rift legendaries, 18 type arenas, Titan Rifts, Bonds, and minute-30 Arceus.</span></div></a>'
        f'<a class="task-card" href="/pokelit/items-shinies/">{sprite_img(25, "Pikachu", eager=True)}<div><strong>Items, Starters &amp; Shinies</strong><span>All 13 held items compared, all 29 starters, and 1/4096 wild vs 1/100 gacha shiny odds.</span></div></a>'
        '</div>'
    )
    faq_html = '<div class="faq-list">' + ''.join(
        f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>' for q, a in HOME_FAQ
    ) + '</div>'

    sections = [
        ('play', 'Open the original PokéLit game', (
            f'<p>Use <strong>pokelit.0d4y.cc</strong>, the only official PokéLit website. Select <strong>Press to start</strong> to reach the account screen, then choose Log in, Sign up, or Sign in with Google. A free account is required to play and keeps your cloud saves synced across devices.</p>'
            f'<figure><a href="/assets/pokelit/title-original.png"><img src="/assets/pokelit/title-800.webp" srcset="/assets/pokelit/title-800.webp 800w, /assets/pokelit/title-1280.webp 1280w" sizes="(max-width:800px) calc(100vw - 40px),800px" width="1360" height="900" alt="PokéLit title screen with Meowth and the Press to start button"></a>'
            f'<figcaption>SpriteCollab · CC BY-NC 4.0. Pokémon © Nintendo/Creatures/GAME FREAK.</figcaption></figure>'
        )),
        ('start', 'First-session route and core systems', (
            '<ol>'
            '<li><strong>Finish sign-in and link recovery.</strong> Use the same account on every device for cloud saves. If you register with a username and password, link your Gmail in settings so Google sign-in recovers your account.</li>'
            '<li><strong>Pick one of 29 starters and steer in wide circles.</strong> Moves fire automatically (up to 4 active slots). Circle around hordes so enemies trail in a line while you stay out of filling ground telegraph markers.</li>'
            '<li><strong>Check your move before picking a passive.</strong> The current wiki lists Max Ember for Ember. If your game offers a different reward, follow the in-game preview. Compare the <a href="/pokelit/moves-evolutions/">move index and older card recipes</a>.</li>'
            '<li><strong>Enter rifts for Bonds and ×10 tickets.</strong> Rifts open at least every 2.5 minutes. Defeating a rift legendary awards a ×10 gacha ticket and a Bond that fuses up to 4 moves into a single slot—see <a href="/pokelit/legendaries-rifts/">legendaries, rifts &amp; Titan Rifts</a>.</li>'
            '<li><strong>Pick one held item per run and spend coins between runs.</strong> Chests and bosses drop 13 held items, and you can only carry one at a time. Compare all 13 effects and starter picks in <a href="/pokelit/items-shinies/">items, starters &amp; shinies</a>.</li>'
            '<li><strong>Save tickets for the right banner.</strong> The <a href="/pokelit/items-shinies/#arsenal">Arsenal</a> spends the same ×1 tickets as Pokémon pulls. Choose it for gear. For a new partner, stay on a Pokémon banner.</li>'
            '<li><strong>Join PokéLit Plaza, Bazaar rentals, or 4-player co-op.</strong> Use the Hub button to visit PokéLit Plaza (live chat, emotes, trainer wardrobe, friend requests, and group portals). Co-op rooms support up to 4 players with shared XP and stand-nearby revives. As of 9 December 2026, gacha banners include a <strong>Pull all</strong> button, the Bazaar supports Pokémon rentals by the hour (1–72h), by runs (1–50 runs, ≥1 min each, 14-day max), or by the day (1–14 days), and the 10-Beacon pool adds the <strong>IV Beacon</strong> (IV Hour: ×2 IV points, ×3 with Boost Pass Lv. 3).</li>'
            '</ol>'
        )),
        ('devices', 'PC, mobile controls and app install', (
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Device controls, horizontally scrollable"><table>'
            '<thead><tr><th>Device</th><th>Controls &amp; setup</th><th>Key setting</th></tr></thead><tbody>'
            '<tr><td>PC / Laptop</td><td>WASD or arrow keys to move; Esc to pause; M to Mega Evolve when gauge is full</td><td>Switch between English, Italian, and Spanish in Settings &gt; Graphics.</td></tr>'
            '<tr><td>Phone / Tablet</td><td>Landscape orientation; drag anywhere to move; top-right button to pause</td><td>Open Settings &gt; Controls &gt; Place the buttons to drag attacks, pause, and enable a fixed joystick.</td></tr>'
            '<tr><td>App install (PWA)</td><td>No APK required—open pokelit.0d4y.cc and use Add to Home Screen</td><td>Same cloud account and automatic updates as the browser version.</td></tr>'
            '</tbody></table></div>'
            '<p>In co-op, if the room host switches browser tabs, the run pauses for everyone until the host returns. Enable Auto-rift in settings if you want the game to pull you automatically into every rift, including Titan Rifts.</p>'
        )),
        ('identity', 'Distinguish PokéLit from similar names', (
            f'<p><strong>PokéLit</strong> (at pokelit.0d4y.cc) is a browser survival game built on PokéSurvivor by JPTER78, with its own accounts, {DEX_COUNT}-Pokémon roster, PokéLit Plaza, and 18 type rift arenas. It does not share saves with other survivor fan projects.</p>'
            '<ul>'
            '<li><a href="/poke-survivor/">PokéSurvivor</a> — separate project with its own progression and guides.</li>'
            '<li><a href="/pokebonk/">PokeBonk</a> — separate 3D browser survivor with its own partner kits and Lab upgrades.</li>'
            '<li><strong>Acebeam Pokelit AA / 2AA</strong> — an LED flashlight brand, unrelated to the game.</li>'
            '<li><strong>pokelit.com</strong> — a Pokémon card collection service, not the survival game.</li>'
            '</ul>'
        )),
        ('faq', 'Frequently asked questions', (
            f'{faq_html}'
            f'<p>For corrections to this PokéLit section, email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>'
        )),
    ]
    return render_page(
        rel_url='/pokelit/',
        title=title,
        desc=desc,
        h1=h1,
        eyebrow='POKÉLIT · BROWSER SURVIVAL',
        format_name='play',
        answer_html=answer_html,
        sections=sections,
        faq_items=HOME_FAQ,
    )


def build_moves():
    moves = DATA['moves']
    type_chart = DATA['type_chart']
    by_card = defaultdict(list)
    for m in moves:
        if m['upgrade_card']:
            by_card[m['upgrade_card']].append(m)

    card_order = ['Power', 'Reflexes', 'Sprint', 'Synthesis', 'Vigor', 'Armor', 'Magnet']
    card_icons = {'Power': 6, 'Reflexes': 25, 'Sprint': 150, 'Synthesis': 1, 'Vigor': 7, 'Armor': 94, 'Magnet': 133}
    card_blocks = []
    for c in card_order:
        ms = by_card[c]
        names = ', '.join(f"{m['name']} → {m['evolves_to']}" for m in ms[:6])
        more = f' (+{len(ms) - 6} more)' if len(ms) > 6 else ''
        card_blocks.append(
            f'<div class="up-card"><div style="display:flex;align-items:center;gap:10px;margin-bottom:6px">'
            f'{sprite_img(card_icons[c], c + " card icon", cls="poke-icon-sm", eager=True)}'
            f'<strong>{esc(c)} ({len(ms)} evolutions)</strong></div>'
            f'<p>{esc(names + more)}</p></div>'
        )

    kinds = sorted({m['kind'] for m in moves})
    move_rows = []
    for m in moves:
        ev_cell = (
            f"<strong>{esc(m['evolves_to'])}</strong> ({esc(m['upgrade_card'])}) — {esc(m['evolution_effect'])}"
            if m['evolves_to'] else '— (Buff / no evolution)'
        )
        search_str = f"{m['name']} {m['type']} {m['kind']} {m['effect']} {m['evolves_to']} {m['upgrade_card']}"
        move_rows.append(
            f'<tr data-filter-item data-type="{esc(m["type"])}" data-kind="{esc(m["kind"])}" '
            f'data-card="{esc(m["upgrade_card"] or "None")}" data-search="{esc(search_str)}">'
            f'<td><strong>{esc(m["name"])}</strong></td>'
            f'<td><span class="type-pill">{esc(m["type"])}</span></td>'
            f'<td>{esc(m["kind"])}</td>'
            f'<td>{esc(m["effect"])}</td>'
            f'<td>{ev_cell}</td></tr>'
        )

    # Type chart matrix
    th_cols = ''.join(f'<th>{a}</th>' for a in TYPE_ABBR)
    tc_rows = []
    for row in type_chart:
        cells = []
        for v in row['vals']:
            cls = 'm-super' if '1.6' in v else ('m-imm' if '0.3' in v else ('m-resist' if '0.6' in v else ''))
            cells.append(f'<td class="{cls}">{esc(v or "·")}</td>')
        tc_rows.append(f'<tr><th>{esc(row["attack"])}</th>{"".join(cells)}</tr>')

    answer_html = (
        '<p>Search <strong>3,507 move entries</strong> by name, type or Max form. The wiki flags 2,966 as shiny. Choose Standard to narrow the list to the other 541. Try Ember for a 0.7-second base cooldown or Bubble for 1.15 seconds.</p>'
        '<p>The <a href="https://pokelit.0d4y.cc/guide/" target="_blank" rel="noopener noreferrer">official guide ↗</a> pairs Ember with Fire Blast, while the <a href="https://pokelit.0d4y.cc/wiki/#moves" target="_blank" rel="noopener noreferrer">live wiki ↗</a> shows Max Ember. Check your level-up preview before spending a passive pick on an older recipe.</p>'

        f'{external("https://pokelit.0d4y.cc/", "Play PokéLit")}'
    )

    filter_ui = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<input type="search" data-filter-q placeholder="Search move, evolution, or effect…" aria-label="Search moves">'
        '<select data-filter-key="type" aria-label="Filter by type"><option value="">All 18 types</option>'
        + ''.join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES) +
        '</select>'
        '<select data-filter-key="card" aria-label="Filter by upgrade card"><option value="">All upgrade cards</option>'
        + ''.join(f'<option value="{c}">{c}</option>' for c in card_order) +
        '<option value="None">No evolution (Buffs)</option></select>'
        '<select data-filter-key="kind" aria-label="Filter by move kind"><option value="">All kinds</option>'
        + ''.join(f'<option value="{k}">{k}</option>' for k in kinds) +
        '</select>'
        '<span class="filter-count" data-filter-count>64 / 64</span>'
        '</div>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="All 64 PokéLit moves and evolutions">'
        '<table><thead><tr><th>Move</th><th>Type</th><th>Kind</th><th>Effect</th><th>Evolution (Lv.5 + Card)</th></tr></thead>'
        f'<tbody>{"".join(move_rows)}</tbody></table></div></div>'
    )

    sections = [
        ('move-index', 'Find a move and its Max form', (
            '<p>Each row shows the level-one interval. Sort by cooldown to compare how often moves fire. A shorter interval alone cannot tell you which move deals more damage per second.</p>'
            '<div id="wiki-moves"><div class="filter-bar"><input type="search" aria-label="Search wiki moves" placeholder="Move or Max form">'
            '<select aria-label="Wiki move type"><option value="">All types</option>' + ''.join(f'<option>{esc(t)}</option>' for t in ALL_TYPES) + '</select>'
            '<select aria-label="Move variant"><option value="">All variants</option><option>Standard</option><option>Shiny</option></select>'
            '<select aria-label="Order moves"><option>Name</option><option>Shortest cooldown</option></select></div>'
            '<p role="status">Loading the December 12 move index…</p><div class="table-wrap" tabindex="0" role="region" aria-label="Wiki move results"><table><thead><tr><th>Move</th><th>Type</th><th>Base cooldown</th><th>Variant</th><th>Evolution</th></tr></thead><tbody></tbody></table></div>'
            '<div class="filter-bar"><button type="button" disabled>Previous</button><button type="button" disabled>Next</button></div></div>'
        )),
        ('all-moves', 'Older reference: 64 moves and 59 card recipes', (
            '<p>Use this archived table only if the game shows a matching passive requirement. Its five buff entries lack recipes in the old list. The current wiki gives Swords Dance a Max form.</p>'
            f'{filter_ui}'
        )),
        ('upgrade-cards', 'Older recipes grouped by the 7 upgrade cards', (
            '<p>In the older table, Power appears in 24 recipes. Use these groups to identify a combination you remember from a previous run.</p>'
            f'<div class="card-grid">{"".join(card_blocks)}</div>'
        )),
        ('loadout-tips', 'Practical move-slot and Bond priorities', (
            '<ul>'
            '<li><strong>Mix ranged coverage over pure melee:</strong> Melee swings clear early waves fast, but late-game bosses and dense swarms punish close range—keep at least two Projectile, Beam, Burst, or Aura evolutions.</li>'
            '<li><strong>Compare the buff preview.</strong> Swords Dance grants attack charges and its Max form increases power by 30%.</li>'
            '<li><strong>Spread your types:</strong> Because PokéLit applies the type chart to every auto-fired hit, mixing two or three distinct attack types prevents you from stalling against resistant waves.</li>'
            '<li><strong>Combine Bonds with held items:</strong> Pair high-cooldown evolutions with Quick Claw (-20% cooldown) or Choice Scarf (-10% cooldown, +20% speed) from the <a href="/pokelit/items-shinies/">held items guide</a>.</li>'
            '<li><strong>Prismatic second moves (9 December 2026):</strong> Once you own a Pokémon’s Prismatic form, its Prismatic moves and Prismatic TMs can be selected as your second move—and can also be banned from the pool—alongside the 3,507 move entries in the official wiki data.</li>'
            '</ul>'
        )),
        ('type-chart', 'Softened 18-type chart and weather multipliers', (
            '<p>PokéLit softens mainline type multipliers because moves fire automatically and you cannot swap partners mid-run: super effective hits deal <strong>×1.6</strong>, resisted hits deal <strong>×0.6</strong>, and mainline immunities deal <strong>×0.3</strong>. Dual types multiply up to a <strong>×2.4</strong> cap, applying both to your attacks and enemy attacks.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="PokéLit 18-type effectiveness chart">'
            f'<table class="type-matrix"><thead><tr><th>Atk \\ Def</th>{th_cols}</tr></thead><tbody>{"".join(tc_rows)}</tbody></table></div>'
            '<ul>'
            '<li><strong>Rain:</strong> Boosts Water moves and weakens Fire moves.</li>'
            '<li><strong>Harsh sunlight:</strong> Boosts Fire moves and weakens Water moves.</li>'
            '<li><strong>Sandstorm:</strong> Boosts Rock, Ground, and Steel; other types suffer.</li>'
            '<li><strong>Snowfall:</strong> Boosts Ice; other types suffer and move slower.</li>'
            '<li><strong>Fog:</strong> Boosts Ghost, Fairy, and Psychic moves.</li>'
            '</ul>'
        )),
    ]

    return render_page(
        rel_url='/pokelit/moves-evolutions/', updated='December 12, 2026',
        title='PokéLit Moves & Evolutions: 3,507 Entries, Cooldowns & Type Chart',
        desc='Search PokéLit moves by type, shiny status, cooldown and Max form. Compare the 18-type chart and check older upgrade card recipes separately.',
        h1='PokéLit Moves, Evolutions & Type Chart',
        eyebrow='POKÉLIT · MOVES DATABASE',
        format_name='database',
        answer_html=answer_html,
        sections=sections,
        extra_scripts=('/assets/pokelit/filter.js?v=' + THEME_V, '/assets/pokelit/wiki-moves.js?v=20261212',),
    )


def build_legendaries():
    arenas = DATA['arenas']
    legendaries = DATA['legendaries']

    arena_rows = ''.join(
        f'<tr><td><span class="type-pill">{esc(a["type"])}</span></td><td><strong>{esc(a["arena"])}</strong></td></tr>'
        for a in arenas
    )

    leg_cards = []
    for idx, mon in enumerate(legendaries):
        t_attr = '|'.join(mon['types'])
        search_str = f"#{mon['id']} {mon['name']} {' '.join(mon['types'])}"
        leg_cards.append(
            f'<div class="mon-card" data-filter-item data-type="{esc(t_attr)}" data-search="{esc(search_str)}">'
            f'{sprite_img(mon["id"], mon["name"], eager=(idx < 6))}'
            f'<div class="mon-meta"><span class="mon-num">#{mon["id"]:03d}</span>'
            f'<strong class="mon-name">{esc(mon["name"])}</strong>'
            f'<div class="type-row">{type_pills(mon["types"])}</div></div></div>'
        )

    answer_html = (
        '<p>Rifts spawn at least every <strong>2.5 minutes</strong> and transport you (or your full co-op group) into one of <strong>18 type arenas</strong> to fight one of <strong>89 legendaries</strong>. '
        'Winning awards a <strong>×10 gacha ticket</strong> and a <strong>Bond</strong> that merges up to 4 moves into one slot. At minute 30, <strong>The Judgment of Arceus</strong> begins.</p>'
        f'{external("https://pokelit.0d4y.cc/", "Play PokéLit")}'
    )

    filter_ui = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<input type="search" data-filter-q placeholder="Search legendary by name or #ID…" aria-label="Search legendaries">'
        '<select data-filter-key="type" aria-label="Filter legendaries by type"><option value="">All 18 types</option>'
        + ''.join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES) +
        '</select>'
        '<span class="filter-count" data-filter-count>89 / 89</span>'
        '</div>'
        f'<div class="mon-grid">{"".join(leg_cards)}</div></div>'
    )

    sections = [
        ('all-legendaries', 'All 89 rift legendaries', (
            '<p>Missing legendaries are weighted to appear more often in rifts. Defeating a legendary grants a ×10 gacha ticket and unlocks its dedicated achievement medal. Losing returns you to the main map with no rift reward.</p>'
            f'{filter_ui}'
        )),
        ('shadow-mewtwo', 'Shadow Mewtwo and level 50 Awakenings', (
            '<p>For Shadow Mewtwo, open the Shadow banner instead of farming the regular Mewtwo rift. Its copies, levels and pity counter are separate. Check the counter in the banner before committing tickets. The advertised odds per summon are 1 in 1,000,000 for Shadow Mewtwo and 1 in 1,300,000 for its Umbral form. Lucky Tickets double these odds. You can also exchange 15 Obols for a copy.</p>'
            '<p>Keep targets inside the Event Horizon ring. After 350 defeats there, Singularity adds a black hole to each move for eight seconds. Use Void Collapse to bring scattered enemies together.</p>'
            '<p>For Shadows and Primordials, the HP and damage bonus from copies stops at +54% at level 10. Levels 11–50 unlock Awakenings. Check the Pokédex for the next milestone before spending on more copies.</p>'
        )),
        ('hall-of-origin', 'Choosing Hall of Origin portals', (
            '<p>Press P to show or hide the portal board. Choose with 1–4 or click a gate. The listed payout already includes the severity bonus (+15% for tier 2 or +35% for tier 3). Every tenth boss is a Warden. Dodge the line of blasts, then leave room for two shrinking rings at half HP. The portal and Hall XP both pay double. Auto level now follows your card list here even without a Judgment encounter.</p>'
        )),
        ('arenas', 'All 18 type rift arenas', (
            '<p>Each legendary fights in an arena matching its type (dual-type legendaries pick one of their two types at random). Arena terrain and weather actively affect the fight: lava burns, ice is slippery, and water slows movement.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 18 PokéLit rift arenas">'
            f'<table><thead><tr><th>Type</th><th>Rift Arena</th></tr></thead><tbody>{arena_rows}</tbody></table></div>'
        )),
        ('titan-rifts', 'Titan Rifts, Geodes and Resonance', (
            '<p><strong>Titan Rifts</strong> are regional endgame encounters across all 9 regions. Enable <strong>Auto-rift</strong> in settings if you want the game to pull you automatically into every rift that opens, including Titan Rifts.</p>'
            '<ul>'
            '<li><strong>Clone phase rule:</strong> When a Titan spawns clones, watch the ground—only the real Titan casts a shadow. Clearing the clones makes the Titan vulnerable again.</li>'
            '<li><strong>Geodes, Gems, and Resonance:</strong> Bosses, rift legendaries, Titans, and Judgment encounters drop sealed <strong>Geodes</strong>. Open them in <strong>Bag &gt; Gems</strong> to receive level-1 Gems (such as Crimson, Azure, and Verdant), then socket them to build <strong>Resonance</strong>.</li>'
            '<li><strong>Mega Evolution note:</strong> PokéLit reveals a new Mega Evolution weekly via the Mega banner. Once you own a partner’s Mega Stone (or Shiny Mega Stone), press <strong>M</strong> when the Mega gauge fills during a run.</li>'
            '</ul>'
        )),
        ('bonds', 'Bonds: fusing up to 4 moves into one slot', (
            '<p>Every rift legendary you defeat grants a <strong>Bond</strong>. Linking two moves lets both fire simultaneously from a single move slot, and each additional legendary lets you chain another move—up to <strong>4 bonded moves at once</strong>. '
            'Use freed slots to add complementary evolutions from the <a href="/pokelit/moves-evolutions/">moves &amp; evolutions database</a> without dropping your core damage.</p>'
        )),
        ('arceus', 'Minute 30: The Judgment of Arceus', (
            '<p>At <strong>minute 30</strong>, Arceus descends and warps your run to the <strong>Ruins of Judgment</strong>. Arceus is invincible and accelerates over time while a new legendary joins every <strong>5 seconds</strong> with double the HP and damage of the previous one. '
            'Bring defensive scaling such as <strong>Focus Sash</strong> or <strong>Assault Vest</strong> from the <a href="/pokelit/items-shinies/">held items list</a> if you are pushing leaderboard survival time and Judgment achievements.</p>'
        )),
    ]

    return render_page(
        rel_url='/pokelit/legendaries-rifts/',
        title='PokéLit Legendaries, 18 Rift Arenas, Titan Rifts & Arceus Guide',
        desc='Browse all 89 PokéLit rift legendaries, all 18 type arenas, Titan Rift clone & Geode Resonance mechanics, 4-move Bonds, and the minute-30 Judgment of Arceus.',
        h1='PokéLit Legendaries, Rift Arenas & Titan Rifts',
        eyebrow='POKÉLIT · ENDGAME & RIFTS',
        format_name='database',
        answer_html=answer_html,
        sections=sections,
        extra_scripts=('/assets/pokelit/filter.js?v=' + THEME_V,),
    )


def build_items_shinies():
    items = DATA['items']
    starters = DATA['starters']

    role_cards = [
        ('Best for raw DPS', 'Choice Band (+50% dmg, +20% cd) or Life Orb (+30% dmg, -0.5% HP/s)', 'Pair Life Orb with Leftovers-style healing moves or Shell Bell alternatives; pick Quick Claw (-20% cd) when your evolutions rely on fast procs.'),
        ('Best for survival & minute-30 pushes', 'Focus Sash (1 HP + 2.5s invuln / 45s) or Assault Vest (+10% DR, +15% HP, 90% def cap)', 'Leftovers (1%–3% HP/s) and Shell Bell (3% lifesteal, capped at 1.5% max HP/s) sustain long endless runs.'),
        ('Best for farming coins & XP', 'Amulet Coin (+50% PokéCoins) or Lucky Egg (+40% XP)', 'Use Lucky Egg to rush level-5 move evolutions early, or Amulet Coin when grinding permanent partner upgrades.'),
        ('Best for speed & kiting', 'Choice Scarf (+20% speed, -10% cd, 2× chest open) or Air Balloon (+10% speed, float over obstacles)', 'Choice Scarf speeds up locked chests and cooldowns at once; Air Balloon prevents getting cornered by trees and rocks.'),
    ]
    role_html = '<div class="item-grid">' + ''.join(
        f'<div class="item-card"><h3>{esc(h)}</h3><p><strong>{esc(pick)}</strong> — {esc(why)}</p></div>'
        for h, pick, why in role_cards
    ) + '</div>'

    item_rows = ''.join(
        f'<tr><td><strong>{esc(it["name"])}</strong></td><td>{esc(it["effect"])}</td></tr>'
        for it in items
    )

    starter_cards = []
    for idx, st in enumerate(starters):
        t_attr = '|'.join(st['types'])
        search_str = f"#{st['id']} {st['name']} {' '.join(st['types'])}"
        starter_cards.append(
            f'<div class="mon-card" data-filter-item data-type="{esc(t_attr)}" data-search="{esc(search_str)}">'
            f'{sprite_img(st["id"], st["name"], eager=(idx < 6))}'
            f'<div class="mon-meta"><span class="mon-num">#{st["id"]:03d}</span>'
            f'<strong class="mon-name">{esc(st["name"])}</strong>'
            f'<div class="type-row">{type_pills(st["types"])}</div></div></div>'
        )

    starter_filter = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<input type="search" data-filter-q placeholder="Search starter by name or #ID…" aria-label="Search starters">'
        '<select data-filter-key="type" aria-label="Filter starters by type"><option value="">All types</option>'
        + ''.join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES) +
        '</select>'
        '<span class="filter-count" data-filter-count>29 / 29</span>'
        '</div>'
        f'<div class="mon-grid">{"".join(starter_cards)}</div></div>'
    )

    answer_html = (
        '<p>You can hold only <strong>one of 13 held items</strong> per run—choose between DPS (<strong>Choice Band</strong>, <strong>Quick Claw</strong>), survival (<strong>Focus Sash</strong>, <strong>Leftovers</strong>, <strong>Assault Vest</strong>), or farming (<strong>Lucky Egg</strong>, <strong>Amulet Coin</strong>). '
        'Below are all 13 items, all <strong>29 playable starters</strong>, and exact shiny odds (<strong>1/4096 wild</strong>, <strong>1/100 gacha</strong>).</p>'
        f'{external("https://pokelit.0d4y.cc/", "Play PokéLit")}'
    )

    sections = [
        ('best-items', 'Which held item to keep', (
            '<p>Held items drop from chests and bosses and last for the rest of the run. Whenever a second item drops, you must choose which single item to keep.</p>'
            f'{role_html}'
        )),
        ('all-items', 'All 13 PokéLit held items', (
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 13 PokéLit held items">'
            f'<table><thead><tr><th>Held Item</th><th>Exact Effect</th></tr></thead><tbody>{item_rows}</tbody></table></div>'
        )),
        ('starters', 'All 29 starter Pokémon', (
            f'<p>PokéLit includes {DEX_COUNT} playable Pokémon across all 9 regions (Kanto to Paldea). You begin by choosing from these 29 starter partners—including all 27 regional starters plus Psyduck and Slowpoke—then collect more partners through regional banners with tickets earned from enemies, bosses, and <a href="/pokelit/legendaries-rifts/">rift legendaries</a>.</p>'
            f'{starter_filter}'
        )),
        ('arsenal', 'Arsenal banners, gear and dismantling', (
            '<ul>'
            '<li><strong>Arsenal gear.</strong> Open Bag → Weapons, select a weapon and tap Gear on its intended partner. You can also drag it there. Swapping is free. Each Pokémon can wear one weapon and each copy can serve one partner at a time.</li>'
            '<li><strong>Choose a weapon banner.</strong> Both draw from 540 weapons across 10 families and 18 types. Only the Shadow Mewtwo event pool adds Horizon Scythe (1 in 1,250,000) and Umbral Genesis (1 in 2,500,000). The 3★ / 4★ / 5★ split is 76% / 23% / 1%. Each pull costs one ×1 ticket, even in batches of 10 or 100. There is no pity counter. A pull can also award an Arsenal Core (1 in 150).</li>'
            '<li><strong>Before dismantling:</strong> Spend Fragments first if you are near 999,999. The Forge now allows dismantling at the cap and discards overflow. Since 11 December the confirmation appears above the Forge and the list extends beyond 140 entries. Filter by 3★ or 4★ to find lower ranks.</li>'
            '</ul>'
        )),
        ('shinies', 'Shiny odds and shiny hunting rules', (
            '<ul>'
            '<li><strong>Wild shiny rate — 1 in 4096:</strong> Every wild spawn rolls 1/4096. When a shiny spawns, it sparkles with an on-screen alert; defeat it to unlock it permanently.</li>'
            '<li><strong>Gacha shiny rate — 1 in 100:</strong> Every regional gacha pull rolls 1/100 for a shiny form. Pulling a duplicate shiny awards <strong>triple PokéCoins</strong>.</li>'
            '<li><strong>Toggling shiny appearance:</strong> Once you own a partner’s shiny form, switch between its normal and shiny sprite directly in your collection menu.</li>'
            f'<li><strong>All {DEX_COUNT} entries have shiny forms:</strong> The 9 December update added shiny forms, shiny moves, shiny TMs, and Prismatics for the remaining 17 species (Karrablast, Stunfisk, Aromatisse, Toucannon, Greedent, Barraskewda, Milcery, Glastrier, Oinkologne, Dolliv, Naclstack, Grafaiai, Iron Treads, Ting-Lu, Koraidon, Gouging Fire, and Raging Bolt).</li>'
            '<li><strong>Gacha Pull all, Beacons &amp; IV transfers (9 December 2026):</strong> Use the <strong>Pull all</strong> button to spend all tickets on a banner (biggest pulls first, saved immediately to History). Shimmer Beacon doubles shiny odds during Shimmer Hour, while the new <strong>IV Beacon</strong> (10th Beacon in the Unlit Beacon pool) activates IV Hour for 1 hour (×2 IV gem points, ×3 with Boost Pass level 3). Overflow IV transfer points can also route 1:1 into the matching “+” IV (Speed into Elemental Resistance).</li>'
            '<li><strong>Faster gacha tickets:</strong> Prioritize rift arenas and bosses—they drop <strong>×10 tickets</strong>, giving far faster shiny rolls than wild 1/4096 hunting alone.</li>'
            '</ul>'
        )),
    ]

    return render_page(
        rel_url='/pokelit/items-shinies/',
        title='PokéLit Held Items (All 13), 29 Starters & Shiny Odds Guide',
        desc='Compare all 13 PokéLit held items with exact numbers, browse all 29 starter Pokémon, and check shiny odds (1/4096 wild, 1/100 gacha) and farming tips.',
        h1='PokéLit Held Items, Starters & Shiny Odds',
        eyebrow='POKÉLIT · ITEMS, STARTERS & SHINIES',
        format_name='database',
        answer_html=answer_html,
        sections=sections,
        extra_scripts=('/assets/pokelit/filter.js?v=' + THEME_V,),
    )


def build():
    outputs = [
        (ROOT / 'pokelit/index.html', build_home()),
        (ROOT / 'pokelit/moves-evolutions/index.html', build_moves()),
        (ROOT / 'pokelit/legendaries-rifts/index.html', build_legendaries()),
        (ROOT / 'pokelit/items-shinies/index.html', build_items_shinies()),
    ]
    for target, html in outputs:
        target.parent.mkdir(parents=True, exist_ok=True)
        write_html(target, html, encoding='utf8')
    # Sync manifest-driven nav, breadcrumbs, related tasks & registries
    subprocess.run([sys.executable, str(ROOT / 'scripts/register_page.py'), str(ROOT), 'pokelit'], check=True)


if __name__ == '__main__':
    build()
