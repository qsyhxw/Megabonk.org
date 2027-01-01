NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""Poké Arena 2D V1.12.0 full hub, interactive tools, guides and entity deep-dives."""
import json
from html import escape
from pathlib import Path

from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/pokearena-2d/'
GAME = 'https://www.pokearena2d.com/'
UPDATED_SHORT = '1 Jan 2027'
VERSION = 'V1.12.0'
SHOT_DATE = '1 Jan 2027'
TOOLS_JS = '<script defer src="/assets/pokearena-2d/tools.js?v=20270101"></script>'


def render_nav(manifest, active_href=''):
    parts = []
    for item in manifest['nav_extra']:
        href = item['href']
        aria = ' aria-current="page"' if href == active_href else ''
        parts.append(f'<a href="{escape(href)}"{aria}>{escape(item["label"])}</a>')
    return ''.join(parts)


def render_action_strip(items, aria_label='Quick next actions'):
    links = []
    for label, href, primary in items:
        cls = ' class="pa-act-primary"' if primary else ''
        links.append(f'<a href="{escape(href)}"{cls}>{escape(label)}</a>')
    return f'<div class="pa-action-strip" aria-label="{escape(aria_label)}">{"".join(links)}</div>'


def render_related(cards):
    items = []
    for title, desc, href in cards:
        items.append(f'<a class="pa-card" href="{escape(href)}"><strong>{escape(title)}</strong><span>{escape(desc)}</span></a>')
    return f'<section class="pa-related"><h2>Continue reading</h2><div class="pa-cards">{"".join(items)}</div></section>'


def render_faq(items):
    blocks = []
    for idx, (q, a) in enumerate(items):
        op = ' open' if idx == 0 else ''
        blocks.append(f'<details{op}><summary>{escape(q)}</summary><p>{a}</p></details>')
    return f'<section id="faq"><h2>Frequently asked questions</h2><div class="pa-faq">{"".join(blocks)}</div></section>'


def hero_shot(stem, alt, eager=True):
    load_attr = '' if eager else ' loading="lazy"'
    return (
        f'<figure class="menu-shot">'
        f'<img src="/assets/pokearena-2d/{stem}-1280.webp" '
        f'srcset="/assets/pokearena-2d/{stem}-800.webp 800w, /assets/pokearena-2d/{stem}-1280.webp 1280w" '
        f'sizes="(max-width:900px) calc(100vw - 36px), 650px" '
        f'width="1280" height="800"{load_attr} alt="{escape(alt)}">'
        f'</figure>'
    )


def inline_shot(stem, alt):
    return (
        f'<figure class="game-image">'
        f'<a href="/assets/pokearena-2d/{stem}-1280.webp" target="_blank" rel="noopener" aria-label="Open full screenshot">'
        f'<img src="/assets/pokearena-2d/{stem}-800.webp" '
        f'srcset="/assets/pokearena-2d/{stem}-800.webp 800w, /assets/pokearena-2d/{stem}-1280.webp 1280w" '
        f'sizes="(max-width: 800px) calc(100vw - 36px), 720px" '
        f'width="1280" height="800" loading="lazy" alt="{escape(alt)}">'
        f'</a></figure>'
    )


def shell(title, description, route, og_image, og_desc, nav_html, main_html, body_format='guide', extra_head=''):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<link rel="canonical" href="https://megabonk.org{route}"><meta property="og:type" content="website"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(og_desc)}"><meta property="og:url" content="https://megabonk.org{route}"><meta property="og:image" content="https://megabonk.org{og_image}">
<link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/pokearena-2d/theme.css"><link rel="stylesheet" href="/assets/pokearena-2d/hub.css">
{NITRO_ADS}{extra_head}</head>
<body data-v320="1" data-format="{escape(body_format)}" class="guide-layout pa-guide"><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="/"><span>Megabonk.org<small>Game guides</small></span></a><nav class="desktop-nav" aria-label="Main navigation">{nav_html}</nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav_html}</nav></details></div></header>
<main id="main">{main_html}</main><footer class="footer"><div class="wrap footer-grid"><div><strong>Megabonk.org</strong><p>Independent fan guide by Megabonk.org. Poké Arena 2D is operated by pokearena2d.com and is unaffiliated with Nintendo, GAME FREAK, or The Pokémon Company.</p><a href="/#more-games">More games &amp; guides →</a></div><nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy-policy#pokearena-2d">Privacy</a></nav></div></footer></body></html>'''


def fmt_move_rows(moves_dict):
    order = [('lmb', 'LMB'), ('rmb', 'RMB'), ('esp', 'Space'), ('q', 'Q'), ('e', 'E (Ult)')]
    rows = []
    for k, key_lbl in order:
        mv = moves_dict.get(k)
        if not mv:
            continue
        dmg = mv.get('dmg')
        hits = mv.get('hits') or 1
        dmg_txt = f'{dmg} × {hits}' if dmg is not None and hits > 1 else (str(dmg) if dmg is not None else 'Utility / Buff')
        cd_txt = f'{mv["cd"]}s' if mv.get('cd') is not None else '—'
        cost_txt = str(mv['cost']) if mv.get('cost') is not None else '0'
        rows.append(
            f'<tr><td><kbd>{key_lbl}</kbd></td><td><strong>{escape(mv["name"])}</strong></td>'
            f'<td>{escape(mv.get("type") or "—")}</td><td>{escape(dmg_txt)}</td><td>{escape(cost_txt)}</td><td>{escape(cd_txt)}</td></tr>'
        )
    return ''.join(rows)


def build_home(manifest, data):
    nav = render_nav(manifest, active_href=ROUTE)
    starters = ', '.join(data['starters'])
    total = data['roster_count']
    megas = [p for p in data['roster'] if p['mega']]

    action_strip = render_action_strip([
        ('Team Builder & 1v1 Compare →', '/pokearena-2d/team-builder/?preset=triple-mega', True),
        (f'All {total} Pokémon Filter', '/pokearena-2d/pokemon-list/', False),
        ('Tier List (V1.12.0)', '/pokearena-2d/tier-list/', False),
        (f'All {len(megas)} Mega Forms', '/pokearena-2d/mega-evolution/', False),
        ('Gift Codes & Free Tickets', '/pokearena-2d/codes/', False),
        ('Bosses, Raids & Tower', '/pokearena-2d/boss-challenges/', False),
    ], aria_label='Poké Arena 2D quick tools and guides')

    faq_html = render_faq([
        (
            'How do you Mega Evolve in Poké Arena 2D?',
            f'Fill your evolution EXP bar during a match by dealing damage (1 EXP per damage), taking damage (0.5 EXP), and passive EXP gain (1/sec). Once your fighter reaches its final stage and fills the bar again, press <strong>F</strong> on keyboard (or <strong>Y / △</strong> on gamepad) to trigger Mega Evolution or special form on any of the {len(megas)} eligible Pokémon. See all {len(megas)} transformations on our <a href="/pokearena-2d/mega-evolution/">Mega Evolution guide</a>.'
        ),
        (
            'Is there an official Poké Arena 2D APK or mobile app download?',
            'No. pokearena2d.com does not distribute an Android APK or App Store package. To install it on your phone, open pokearena2d.com in your mobile browser and tap <strong>Get the app</strong> on Android, or use <strong>Share → Add to Home Screen</strong> on iPhone.'
        ),
        (
            'How do you redeem gift codes in Poké Arena 2D?',
            'Sign in to an online account, click the top-right <strong>Gift</strong> box icon on the title menu, type the code into the <em>GOT A GIFT CODE?</em> box, and click <strong>REDEEM</strong>. Check our <a href="/pokearena-2d/codes/">Gift Codes &amp; Free Rewards page</a> for all 8 in-game reward channels.'
        ),
        (
            f'How many Pokémon are in Poké Arena 2D ({VERSION}) and is Jirachi back?',
            f'{VERSION} features <strong>{total} playable Pokémon lines</strong>—adding 13 new lines since V1.3.0 (Dragonite, Annihilape, Mamoswine, Tinkaton, Mimikyu, Chandelure, Krookodile, Ninetales, Perrserker, Sirfetch\'d, Vikavolt, Castform, Kecleon) plus <strong>Jirachi’s return</strong> to Cerulean Cave.'
        ),
        (
            'How do Gigantamax Raids and Infinite Tower V2 work?',
            'Four weekly rotating Gigantamax Raid bosses (Lapras, Snorlax, Alcremie, and Grimmsnarl) each feature a mechanic gauge that triggers a 5-second <strong>2× damage</strong> burst window, while Infinite Tower V2 lets you equip and fuse up to 3 of 15 held items. Full breakdowns live on the <a href="/pokearena-2d/boss-challenges/">Boss Challenges, Raids &amp; Tower guide</a>.'
        ),
        (
            'Why can’t I embed or play Poké Arena 2D inside another website?',
            'The publisher sets strict <code>X-Frame-Options: DENY</code> and <code>frame-ancestors \'none\'</code> headers on pokearena2d.com, so it only runs directly on its own domain.'
        ),
    ])

    main_html = f'''<header class="pa-hero" id="guide"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="eyebrow">First match guide</p><h1>Poké Arena 2D</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} · {total} Pokémon · {len(megas)} Mega/Primal</p><p class="lead">Pick a starter, master real-time combos and mid-fight Mega Evolution, compare all {total} fighters, and clear League, Gigantamax Raids, and Infinite Tower.</p><ul class="pa-tags" aria-label="Game type"><li>Real-time duels</li><li>Browser &amp; PWA</li><li>{total} Pokémon</li></ul><div id="play"><a class="pa-launch" href="{GAME}" target="_blank" rel="noopener noreferrer">Play on pokearena2d.com ↗</a><a class="pa-secondary" href="#start">First match setup ↓</a></div><p class="pa-caption">Opens the original browser game in a new tab.</p></div>{hero_shot("menu-v112", "Poké Arena 2D V1.12.0 winter title screen with Play, Customize, Pokédex, Leaderboards, Tutorial, Settings, Winter event banner, Gift box and Get the app")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">
<section id="guides" class="pa-wide"><h2>Core tools &amp; guides ({VERSION})</h2>{action_strip}<div class="pa-cards">
<a class="pa-card" href="/pokearena-2d/team-builder/"><strong>Team Builder &amp; 1v1 Calculator</strong><span>Compare any 2 of {total} fighters with Mega/Surge scaling, test Draft 3v3 squads, and simulate 3-slot Infinite Tower items with shareable URLs.</span></a>
<a class="pa-card" href="/pokearena-2d/tier-list/"><strong>Tier List &amp; Best Pokémon</strong><span>Data-backed {VERSION} rankings split by 1v1 Ranked, Draft 3v3, and Co-op Boss / Infinite Tower with live role and Mega filters.</span></a>
<a class="pa-card" href="/pokearena-2d/pokemon-list/"><strong>All {total} Pokémon &amp; Unlocks</strong><span>Interactive filterable {VERSION} database (13 new lines plus Jirachi’s return) with stats, roles, and 7 League zone unlocks.</span></a>
<a class="pa-card" href="/pokearena-2d/mega-evolution/"><strong>Mega Evolution &amp; Evolve Guide</strong><span>Exact EXP thresholds, 30% heal rule, Mega shield math, branch evolutions, and all {len(megas)} Mega/Primal forms including Mega Darkrai.</span></a>
<a class="pa-card" href="/pokearena-2d/boss-challenges/"><strong>Boss Challenges, Raids &amp; Tower</strong><span>All 4 weekly Gigantamax Raid 2× break mechanics, 6 Co-op Boss unlocks, and all 15 Infinite Tower V2 items with stat caps.</span></a>
<a class="pa-card" href="/pokearena-2d/codes/"><strong>Gift Codes &amp; Free Tickets</strong><span>Verified code status, 3-step Gift Box redemption, starter Purple/Blue Gacha tickets, and Discord/Instagram reward channels.</span></a>
<a class="pa-card" href="/pokearena-2d/mobile-download/"><strong>Mobile, Android, iOS &amp; Steam Deck</strong><span>Install the official Get the app PWA with zero third-party APKs, configure touch controls, and distinguish Empress APK searches.</span></a>
</div></section>

<section id="featured-fighters" class="pa-wide"><h2>Top fighter &amp; boss deep-dive guides</h2><div class="pa-cards">
<a class="pa-card" href="/pokearena-2d/arceus/"><strong>Arceus Unlock, Boss &amp; Tower Build</strong><span>3★ Co-op Boss strategy, Golden/Dark skins, 24-hit Judgment + 30% Recover kit, and best Shell Bell + Big Root Tower setup.</span></a>
<a class="pa-card" href="/pokearena-2d/mewtwo/"><strong>Mewtwo &amp; Mega Mewtwo Y Build</strong><span>Cerulean Cave &amp; Hell League unlock, Psystrike 14-orb Mega burst, Barrier + Psywave spacing loops, and 1v1 matchup links.</span></a>
<a class="pa-card" href="/pokearena-2d/rayquaza/"><strong>Rayquaza &amp; Mega Rayquaza Guide</strong><span>3★ Co-op Boss unlock, Dragon Dance + Twister + Extreme Speed crit combo, and Mega Rayquaza (+0.14 ATK / +8 SPD) burst builds.</span></a>
</div></section>

<section id="start"><h2>Set up your first match ({VERSION})</h2><p>Every new save starts with <strong>4 unlocked Pokémon</strong> ({escape(starters)}). From the title menu, choose <strong>Play</strong> to enter <strong>League</strong> (7 League zones, Gyms, and Infinite Tower), <strong>Online</strong> (Ranked, Draft 3v3, and Co-op Boss rooms), <strong>Local</strong> (VS CPU, 2 players, Training, Draft 3 vs 3), or <strong>Arena</strong>.</p><ol class="steps"><li><strong>Open Practice first.</strong> Select <strong>Play → Local → Training</strong> (or run <strong>Tutorial</strong> on the main menu for the guided rookie fight).</li><li><strong>Pick your fighter and role.</strong> Choose one of your 4 starters, check whether it is <em>Physical</em> (starts at 60 energy, 1.3× energy gain), <em>Hybrid</em>, or <em>Ranged</em>, and pick an arena.</li><li><strong>Build match EXP and evolve mid-fight.</strong> Deal damage (1 EXP/dmg), take damage (0.5 EXP/dmg), and gain 1 passive EXP/sec; press <kbd>F</kbd> when full to evolve and restore 30% HP.</li><li><strong>Unlock all {total} lines across League &amp; Co-op Bosses.</strong> Clear all 7 League zones (through Cerulean Cave and Hell League) plus 6 Boss Challenges. Filter every unlock in the <a href="/pokearena-2d/pokemon-list/?zone=l1">interactive Pokémon list</a> or preview starter teams in the <a href="/pokearena-2d/team-builder/?preset=starter-league">Team Builder</a>.</li></ol></section>

<section id="controls"><h2>Battle controls</h2><p>Default controls in {VERSION} cover keyboard + mouse, local 2-player keyboard, and controllers (check <strong>Settings → Controls</strong> to rebind).</p><dl class="keymap"><div><dt>Move and aim</dt><dd><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> + mouse</dd></div><div><dt>Basic &amp; special attacks</dt><dd><kbd>LMB</kbd> <kbd>RMB</kbd> <kbd>Space</kbd> <kbd>Q</kbd> <kbd>E</kbd> (Ult)</dd></div><div><dt>Evolve / Mega Evolve</dt><dd><kbd>F</kbd> (Gamepad <kbd>Y</kbd>/<kbd>△</kbd> · P2 <kbd>Numpad+</kbd>)</dd></div><div><dt>Switch (Draft 3v3) &amp; Emote</dt><dd><kbd>R</kbd> switch · <kbd>G</kbd> emote</dd></div><div><dt>Pause</dt><dd><kbd>P</kbd></dd></div></dl><p>Dash grants <strong>0.25s invulnerability</strong> and reaching <strong>80+ energy triggers Surge (+30% damage)</strong>. On phones and tablets, rotate to landscape and customize touch buttons in <strong>Settings → Controls</strong>. See the <a href="/pokearena-2d/mobile-download/">Mobile &amp; App install guide</a> for Android, iOS, and Steam Deck.</p></section>

<section id="online"><h2>What is new in {VERSION}: 81 Pokémon, Raids &amp; Tower V2</h2><p>Between V1.3.0 and <strong>{VERSION}</strong>, Poké Arena 2D expanded into a multi-mode competitive arena:</p><ul><li><strong>{total} Playable Pokémon &amp; Jirachi’s Return:</strong> Added Vulpix (Ninetales), Galarian Meowth (Perrserker), Mankey (Annihilape), Farfetch’d (Sirfetch’d), Dratini (Dragonite), Swinub (Mamoswine), Castform, Kecleon, Sandile (Krookodile), Litwick (Chandelure), Grubbin (Vikavolt), Mimikyu, and Tinkatink (Tinkaton), while <strong>Jirachi returned</strong> to Cerulean Cave.</li><li><strong>{len(megas)} Mega, Primal &amp; Special Forms:</strong> Added <strong>Mega Darkrai</strong> alongside Mega Charizard X, Mega Mewtwo Y, Mega Rayquaza, Mega Lucario, Mega Gengar, Primal Kyogre, Primal Groudon, Shadow Lugia, and Giratina Origin. See exact move swaps on our <a href="/pokearena-2d/mega-evolution/">Mega Evolution guide</a>.</li><li><strong>4 Weekly Gigantamax Raid Bosses:</strong> Team up against Gigantamax Lapras, Snorlax, Alcremie, and Grimmsnarl—each with a dedicated objective bar that opens a 5-second <strong>2× damage</strong> burst phase (<a href="/pokearena-2d/boss-challenges/#raids">Raid mechanics table</a>).</li><li><strong>Infinite Tower V2 Held Items &amp; Gyms:</strong> Equip up to <strong>3 of 15 held items</strong> (Leftovers, Shell Bell, Focus Sash, Choice Band, Life Orb, Quick Claw, etc.) and fuse 3 copies to upgrade; test item caps directly in the <a href="/pokearena-2d/team-builder/?preset=arceus-tower">Tower Item Calculator</a>.</li><li><strong>Shared Account Ecosystem:</strong> Your pokearena2d.com online account now also works with the developer’s companion modes via <em>Switch game</em> on the title screen while keeping separate chats.</li></ul></section>

<section id="codes"><h2>Gift codes &amp; free reward channels</h2><p>Poké Arena 2D redeems event codes inside the top-right <strong>Gift</strong> box on an online account (guest sessions cannot claim gifts). Rather than relying only on short-lived promo drops, {VERSION} includes <strong>8 built-in reward channels</strong> (starter Purple/Blue Gacha tickets, Discord link/level/boost gifts, Instagram reward, Daily Missions, Season Pass, and seasonal Holiday gifts). Read the complete <a href="/pokearena-2d/codes/">Gift Codes &amp; Free Rewards guide</a>.</p></section>

<section id="save"><h2>Save progress &amp; accounts</h2><p>Local League unlocks and settings live in your browser’s local storage on the current device and profile. Signing in to a free online account (or linking Google / Discord) syncs your trainer profile, Ranked Elo, friends list, claimed gifts, and Winter/Raid event access. Online 1v1 duels use peer-to-peer WebRTC. For privacy and deletion rules, see the <a href="{GAME}privacy" target="_blank" rel="noopener noreferrer">pokearena2d.com privacy notice ↗</a>.</p></section>

<section id="which-game"><h2>Which Pokémon Arena 2D game is this?</h2><p>Several fan projects share near-identical names. Verify you are on the right game before installing anything:</p><dl class="domains"><div><dt>pokearena2d.com</dt><dd><strong>Poké Arena 2D ({VERSION})</strong> — the free real-time browser game covered here, with {total} Pokémon, Gigantamax Raids, Infinite Tower, and PWA mobile install. <a href="#play">Open above</a>.</dd></div><div><dt>pokemonarena2d.com</dt><dd><strong>Big Kid Nation’s Pokémon Arena 2D</strong> — a separate project by a different creator. <a href="https://www.pokemonarena2d.com/" target="_blank" rel="noopener noreferrer">Project site ↗</a></dd></div><div><dt>EMPRESS (itch.io)</dt><dd><strong>EMPRESS: Pokémon 2D Arena</strong> — a separate downloadable Windows/Android fan game on itch.io with Gen 1–9 custom teams and Connection Codes (source of most “Android APK” searches).</dd></div><div><dt>poke2darena.com</dt><dd><strong>Poke2D Arena</strong> — another independent browser project by a different team.</dd></div></dl></section>

{faq_html}
</article>
{recommendations('pokearena-2d')}
</div>'''

    # 00 §5A protection: keep exact existing title, description, H1, canonical
    html = shell(
        title='Poké Arena 2D: Original Game & First Match Guide',
        description='Open Poké Arena 2D on its original site, follow the Training setup, check controls and save limits, and find more browser games on Megabonk.org.',
        route=ROUTE,
        og_image='/assets/pokearena-2d/menu-v112-1280.webp',
        og_desc=f'Play Poké Arena 2D {VERSION} on its original site: all {total} Pokémon, {len(megas)} Mega/Primal forms, Gigantamax Raids, Team Builder, and gift rewards.',
        nav_html=nav,
        main_html=main_html,
        body_format='play',
    )
    target = ROOT / 'pokearena-2d/index.html'
    target.parent.mkdir(exist_ok=True)
    write_html(target, decorate(ROUTE, stylesheet(html)), encoding='utf-8')


def build_pokemon_list(manifest, data):
    route = '/pokearena-2d/pokemon-list/'
    nav = render_nav(manifest, active_href=route)
    roster = data['roster']
    megas = [p for p in roster if p['mega']]
    types_all = sorted({t for p in roster for t in p['types']})

    zone_opts = ['<option value="all">All unlocks (81)</option>', '<option value="starter">Starter (4)</option>']
    for lg in data['leagues']:
        zone_opts.append(f'<option value="{escape(lg["id"])}">League: {escape(lg["name"])}</option>')
    zone_opts.append('<option value="challenge">Boss Challenges</option>')

    type_opts = ['<option value="all">All types</option>'] + [f'<option value="{escape(t.lower())}">{escape(t)}</option>' for t in types_all]

    roster_rows = []
    for p in roster:
        role_cls = f'pa-role-{p["role"].lower()}'
        chain_txt = ' → '.join(p['chain'])
        if p['branches']:
            chain_txt += f' (Branches: {", ".join(p["branches"])})'
        if p['mega']:
            chain_txt += f' → {p["mega"]["name"]}'
        types_txt = ' / '.join(p['types'])
        types_attr = ','.join(t.lower() for t in p['types'])
        z_attr = 'challenge' if p['zone_id'].startswith('challenge') else p['zone_id']
        mega_attr = '1' if p['mega'] else '0'
        search_txt = f'{p["name"]} {" ".join(p["chain"])} {" ".join(p["branches"])} {p["mega"]["name"] if p["mega"] else ""} {types_txt} {p["role"]} {p["unlock"]}'.lower()
        name_cell = f'<a href="{escape(p["guide_url"])}"><strong>{escape(p["name"])}</strong></a>' if p.get('guide_url') else f'<strong>{escape(p["name"])}</strong>'
        final_hp_game = round(p['final_hp'] * 1.8)
        sim_href = f'/pokearena-2d/team-builder/?p1={p["id"]}&p2={"mewtwo" if p["id"] != "mewtwo" else "arceus"}&mega={mega_attr}'
        roster_rows.append(
            f'<tr data-row data-search="{escape(search_txt)}" data-role="{escape(p["role"].lower())}" '
            f'data-type="{escape(types_attr)}" data-mega="{mega_attr}" data-zone="{escape(z_attr)}" '
            f'data-dex="{escape(p["dex"])}" data-score="{p["power_score"]}" data-hp="{final_hp_game}" data-spd="{p["final_spd"]}" data-atk="{p["final_atk"]}">'
            f'<td>#{escape(p["dex"])}</td>'
            f'<td>{name_cell}</td>'
            f'<td><span class="pa-tier pa-tier-{p["tier"]}">{p["tier"]}</span></td>'
            f'<td><span class="pa-role {role_cls}">{escape(p["role"])}</span></td>'
            f'<td>{escape(types_txt)}</td>'
            f'<td>{final_hp_game} / {p["final_spd"]} / {p["final_atk"]} / {p["final_def"]}</td>'
            f'<td>{escape(chain_txt)}</td>'
            f'<td>{escape(p["unlock"])}</td>'
            f'<td><a class="pa-compare-link" href="{escape(sim_href)}">Compare →</a></td></tr>'
        )

    league_rows = [f'<tr><td><strong>Starter Roster</strong></td><td>4</td><td>{escape(", ".join(data["starters"]))}</td></tr>']
    id_to_name = {p['id']: p['name'] for p in roster}
    special_rivals = {
        'tinkatonjefe': 'Tinkaton (Boss)',
        'gyaradosshiny': 'Gyarados (Shiny)',
        'mewtwodorado': 'Mewtwo (Golden)',
        'rapidashshiny': 'Rapidash (Shiny)',
        'zapdosnegro': 'Zapdos (Dark)',
        'machampshiny': 'Machamp (Shiny)',
        'venusauroscuro': 'Venusaur (Dark)',
        'gengarpesadilla': 'Gengar (Nightmare)',
        'snorlaxpijama': 'Snorlax (Pajama)',
        'garchompdesierto': 'Garchomp (Desert)',
        'charizardmagma': 'Charizard (Magma)',
    }
    for lg in data['leagues']:
        names = [id_to_name.get(r, special_rivals.get(r, r.title())) for r in lg['rivals']]
        league_rows.append(f'<tr><td><strong>{escape(lg["name"])}</strong></td><td>{lg["count"]}</td><td>{escape(", ".join(names))}</td></tr>')

    action_strip = render_action_strip([
        ('Open Team Builder & 1v1 Compare →', '/pokearena-2d/team-builder/', True),
        (f'Filter {len(megas)} Mega/Primal Only', '/pokearena-2d/pokemon-list/?mega=1', False),
        ('Tier List (V1.12.0)', '/pokearena-2d/tier-list/', False),
        ('Mega Evolution Guide', '/pokearena-2d/mega-evolution/', False),
        ('Arceus Guide', '/pokearena-2d/arceus/', False),
        ('Mewtwo Guide', '/pokearena-2d/mewtwo/', False),
    ])

    faq_html = render_faq([
        (f'How many Pokémon are playable in Poké Arena 2D {VERSION}?', f'There are <strong>{len(roster)} playable Pokémon lines</strong> in {VERSION}, adding 13 new lines since V1.3.0 (Dragonite, Annihilape, Mamoswine, Tinkaton, Mimikyu, Chandelure, Krookodile, Ninetales, Perrserker, Sirfetch\'d, Vikavolt, Castform, Kecleon) plus Jirachi’s return in Cerulean Cave.'),
        ('Why do Pokédex HP numbers look higher than raw base HP?', 'Poké Arena 2D applies a global <code>1.8×</code> HP multiplier (<code>vidaGlobal</code>) in live matches and Pokédex readouts. The table above displays actual in-game final-stage HP so it matches what you see on screen.'),
        ('How do I unlock Hell League and Co-op Boss fighters?', 'Clear the 6 main League zones through Cerulean Cave to open Hell League (10 Shiny/Golden/Dark rival battles), and beat the 3★ Co-op Boss Challenges to unlock Arceus, Rayquaza, Hoopa, and Giratina plus their Golden and Dark skins.'),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / All {len(roster)} Pokémon</p><h1>All {len(roster)} Pokémon in Poké Arena 2D ({VERSION}): Filter, Stats &amp; Unlocks</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} client data · {len(roster)} fighters · {len(megas)} Mega/Primal</p><p class="lead">Filter all {len(roster)} playable Pokémon by role, type, Mega status, or League zone, check actual final-stage stats, and jump straight into 1v1 or Tower comparisons.</p></div>{hero_shot("pokedex-v112", "Poké Arena 2D V1.12.0 Pokédex showing all 81 playable Pokémon icons in a 9x9 grid alongside Bulbasaur moves and stats")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section id="roster" class="pa-wide" data-pa-filter-table><h2>Interactive {len(roster)} Pokémon Database ({VERSION})</h2>
{action_strip}
<p>Values show final-stage in-game stats (<code>HP / SPD / ATK / DEF</code>, with the game’s 1.8× HP scale applied). Click any fighter’s <strong>Compare →</strong> button to open it preloaded in the <a href="/pokearena-2d/team-builder/">Team Builder &amp; 1v1 Calculator</a>.</p>
<div class="pa-filter-box">
  <div class="pa-filter-bar">
    <div class="pa-field"><label for="pl-q">Search Pokémon / Evo / Type</label><input id="pl-q" type="search" placeholder="e.g. Arceus, Mewtwo, Jirachi, Dragon..." data-pa-search></div>
    <div class="pa-field"><label for="pl-role">Role</label><select id="pl-role" data-pa-select="role"><option value="all">All roles</option><option value="physical">Physical (60 start energy)</option><option value="hybrid">Hybrid</option><option value="ranged">Ranged</option></select></div>
    <div class="pa-field"><label for="pl-type">Type</label><select id="pl-type" data-pa-select="type">{''.join(type_opts)}</select></div>
    <div class="pa-field"><label for="pl-mega">Mega / Special Form</label><select id="pl-mega" data-pa-select="mega"><option value="all">All fighters</option><option value="1">Mega / Primal only ({len(megas)})</option><option value="0">Standard lines only</option></select></div>
    <div class="pa-field"><label for="pl-zone">Unlock Source</label><select id="pl-zone" data-pa-select="zone">{''.join(zone_opts)}</select></div>
    <div class="pa-field"><label for="pl-sort">Sort by</label><select id="pl-sort" data-pa-sort><option value="dex:asc">Pokédex # (Low → High)</option><option value="score:desc">Power Index (High → Low)</option><option value="hp:desc">Final HP (High → Low)</option><option value="atk:desc">Final ATK (High → Low)</option><option value="spd:desc">Final SPD (High → Low)</option></select></div>
  </div>
  <div class="pa-filter-meta">
    <span data-pa-count aria-live="polite">Showing {len(roster)} of {len(roster)} entries</span>
    <div class="pa-btn-row">
      <button type="button" class="pa-btn pa-btn-primary" data-pa-share>Copy Filter Link</button>
      <button type="button" class="pa-btn pa-btn-outline" data-pa-reset>Reset Filters</button>
      <span class="pa-copy-status" data-pa-status aria-live="polite"></span>
    </div>
  </div>
</div>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Dex</th><th>Pokémon</th><th>Tier</th><th>Role</th><th>Type</th><th>Final HP/SPD/ATK/DEF</th><th>Evolution &amp; Mega Line</th><th>Unlock</th><th>Compare</th></tr></thead><tbody>{''.join(roster_rows)}<tr data-empty-row hidden><td colspan="9">No Pokémon match your active filters. Click Reset Filters to view all {len(roster)} lines.</td></tr></tbody></table></div></section>

<section id="unlocks" class="pa-wide"><h2>All 7 League Zones &amp; Unlock Order ({VERSION})</h2>
<p>Open <strong>Play → League → League</strong> to progress through all 7 zones. <strong>Jirachi is back in Cerulean Cave</strong> (alongside Tinkaton Boss unlocking Tinkatink) in {VERSION}, while 13 new lines slot across Viridian Forest, Mt. Moon, Seafoam Islands, Cinnabar Volcano, and Cerulean Cave. For the 6 Co-op Boss Challenges and 4 Gigantamax Raids, see our <a href="/pokearena-2d/boss-challenges/">Boss Challenges &amp; Raids guide</a>.</p>
<div id="mega" class="pa-callout"><span id="mega-table"></span><strong>Looking for the {len(megas)} Mega, Primal &amp; special forms?</strong> Use the <em>Mega / Primal only ({len(megas)})</em> filter above or open our dedicated <a href="/pokearena-2d/mega-evolution/">Mega Evolution &amp; Evolve guide</a> for exact F-key EXP thresholds, shield math, and signature move swaps.</div>
{inline_shot("league-zones-v112", "Poké Arena 2D V1.12.0 League screen displaying 4/81 unlocked, all 7 League zones including Cerulean Cave with Jirachi, and Boss Challenges")}
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Zone</th><th>Rivals</th><th>Unlockable Pokémon / Bosses</th></tr></thead><tbody>{''.join(league_rows)}</tbody></table></div></section>

{faq_html}
{render_related([
    ('Team Builder & 1v1 Calculator', 'Compare any 2 fighters, simulate Mega Evolution, and calculate Infinite Tower 3-item stat caps.', '/pokearena-2d/team-builder/'),
    ('Tier List & Best Pokémon', 'See which of the 81 fighters dominate 1v1 Ranked, Draft 3v3, and Infinite Tower.', '/pokearena-2d/tier-list/'),
    ('All 14 Mega & Primal Forms', 'Exact EXP thresholds, F-key triggers, shield values, and every Mega move swap.', '/pokearena-2d/mega-evolution/'),
    ('Arceus, Mewtwo & Rayquaza Guides', 'Start with our 3★ Arceus Boss & Immortal Tower build breakdown.', '/pokearena-2d/arceus/'),
])}
</article></div>'''

    # 00 §5A exception 1 (outdated 67->81, V1.3.0->V1.12.0) + exception 3 (30.7k imp / 1.23% CTR)
    html = shell(
        title=f'Poké Arena 2D Pokémon List: All {len(roster)} Fighters, Filter & Unlocks ({VERSION})',
        description=f'Filter all {len(roster)} Poké Arena 2D {VERSION} Pokémon by role, type, Mega form ({len(megas)} total), and League zone unlock—including Jirachi’s return and 1v1 comparison links.',
        route=route,
        og_image='/assets/pokearena-2d/pokedex-v112-1280.webp',
        og_desc=f'Interactive {VERSION} database of all {len(roster)} Poké Arena 2D fighters with stats, {len(megas)} Mega/Primal forms, and 7 League zone unlocks.',
        nav_html=nav,
        main_html=main_html,
        body_format='database',
        extra_head=TOOLS_JS,
    )
    target = ROOT / 'pokearena-2d/pokemon-list/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_team_builder(manifest, data):
    route = '/pokearena-2d/team-builder/'
    nav = render_nav(manifest, active_href=route)
    roster = data['roster']
    items = data['tower_items']

    # Compact client JSON payload embedded inline (zero external fetch, zero storage)
    compact = {
        'version': data['version'],
        'tower_caps': data['tower_caps'],
        'type_chart': data['type_chart'],
        'tower_items': items,
        'roster': [{
            'id': r['id'], 'name': r['name'], 'role': r['role'], 'types': r['types'],
            'final_spd': r['final_spd'], 'stages': [r['stages'][0], r['stages'][-1]],
            'moves': r['moves'], 'final_moves': r['final_moves'], 'mega': r['mega'],
            'guide_url': r['guide_url'],
        } for r in roster],
    }
    json_blob = json.dumps(compact, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')

    def fighter_opts(default_id):
        out = []
        for r in roster:
            sel = ' selected' if r['id'] == default_id else ''
            tag = ' ★Mega' if r['mega'] else ''
            out.append(f'<option value="{escape(r["id"])}"{sel}>{escape(r["name"])} ({escape(r["role"])}{tag})</option>')
        return ''.join(out)

    def item_opts(default_id=''):
        out = ['<option value="">None (Standard PvP)</option>']
        for it in items:
            sel = ' selected' if it['id'] == default_id else ''
            out.append(f'<option value="{escape(it["id"])}"{sel}>{escape(it["name"])} [{escape(it["rarity"])}]</option>')
        return ''.join(out)

    presets = [
        ('arceus-tower', 'Arceus Immortal Tower Sustain'),
        ('mewtwo-mega', 'Mega Mewtwo Y Psystrike Burst'),
        ('rayquaza-mega', 'Mega Rayquaza Boss Breaker'),
        ('triple-mega', 'Draft 3v3 Balanced Triple Mega'),
        ('starter-league', 'Starter League Clear Core'),
        ('boss-burst', 'Max ATK 2× Raid Burst'),
        ('gengar-control', 'Mega Gengar / Darkrai Control'),
        ('primal-duo', 'Primal Groudon vs Primal Kyogre'),
    ]
    preset_html = ''.join(f'<button type="button" class="pa-preset-btn" data-preset="{k}" aria-pressed="false">{escape(lbl)}</button>' for k, lbl in presets)

    faq_html = render_faq([
        ('Does the Poké Arena 2D Team Builder save anything to my browser?', 'Our Team Builder script itself stores no cookies or local storage—every fighter, Mega toggle, and item selection encodes directly into the page URL (<code>?p1=&amp;p2=&amp;stage=&amp;mega=&amp;team=&amp;items=</code>). Site-wide NitroPay ad scripts and analytics follow our <a href="/privacy-policy#pokearena-2d">Privacy Policy</a>.'),
        ('How are Infinite Tower V2 stat caps enforced in the calculator?', 'The calculator models base-level item effects across the 3 starting Tower slots (a 4th slot opens at Floor 50 and items can fuse 3 copies in-game) and enforces the V1.12.0 <code>TOPES</code> caps: ATK 0.5×–2.2×, DEF 0.5×–2.5×, HP 0.5×–2.2×, SPD 0.6×–1.6×, cooldowns 0.5×–1.5×, lifesteal 15%, and HP regen 1.2%/sec.'),
        ('Does type effectiveness apply in every Poké Arena 2D match?', 'By default in V1.12.0 standard rules (<code>tablaTipos: false</code>), moves deal neutral damage. The summary panel displays the raw client type chart multiplier (2× / 0.5× / 0×) strictly as an optional reference; when type effectiveness is enabled in-game, the client scales super-effective hits to 1.35× and resisted hits to 0.8×.'),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Team Builder &amp; Calculator</p><h1>Poké Arena 2D Team Builder, 1v1 Fighter Compare &amp; Tower Calculator</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} client stats &amp; TOPES caps · URL-only tool state</p><p class="lead">Compare any 2 of all {len(roster)} Pokémon with Mega Evolution and 80+ Energy Surge (+30% ATK), validate Draft 3v3 role balance, and calculate 3-slot Infinite Tower V2 item builds with shareable URLs.</p></div>{hero_shot("pokedex-v112", "Poké Arena 2D V1.12.0 Pokédex fighter stats and move readout used to power the 1v1 comparison calculator")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide" data-pa-builder>
<script id="pa-roster-data" type="application/json">{json_blob}</script>

<section id="presets" class="pa-wide"><h2>One-click meta presets</h2>
<p>Load a verified V1.12.0 build preset below, or jump here from any guide page via <code>?p1=</code> / <code>?preset=</code> links:</p>
<div class="pa-preset-row" aria-label="Load build presets">{preset_html}</div>

<div class="pa-tool-shell">
  <div class="pa-panel">
    <h3>1v1 Matchup &amp; Evolution Simulator</h3>
    <div class="pa-filter-bar">
      <div class="pa-field"><label for="tb-p1">Fighter 1 (P1 · Receives Tower Items)</label><select id="tb-p1">{fighter_opts("arceus")}</select></div>
      <div class="pa-field"><label for="tb-p2">Fighter 2 (P2 · Opponent)</label><select id="tb-p2">{fighter_opts("mewtwo")}</select></div>
      <div class="pa-field"><label for="tb-stage">Evolution Stage</label><select id="tb-stage"><option value="final" selected>Final Stage / Power Up 2</option><option value="base">Base Stage (Match Start)</option></select></div>
    </div>
    <div class="pa-check-inline">
      <label><input type="checkbox" id="tb-mega" checked> Apply Mega / Primal Form (F key, when eligible)</label>
      <label><input type="checkbox" id="tb-surge"> Apply 80+ Energy Surge (+30% ATK)</label>
    </div>

    <h3>Infinite Tower V2 Held Items (Applied to Fighter 1 · 3 Slots)</h3>
    <div class="pa-filter-bar">
      <div class="pa-field"><label for="tb-i1">Item Slot 1</label><select id="tb-i1">{item_opts("shellbell")}</select></div>
      <div class="pa-field"><label for="tb-i2">Item Slot 2</label><select id="tb-i2">{item_opts("bigroot")}</select></div>
      <div class="pa-field"><label for="tb-i3">Item Slot 3</label><select id="tb-i3">{item_opts("focussash")}</select></div>
    </div>

    <h3>Draft 3 vs 3 Squad Role Validator</h3>
    <div class="pa-filter-bar">
      <div class="pa-field"><label for="tb-t1">Lead Fighter</label><select id="tb-t1">{fighter_opts("arceus")}</select></div>
      <div class="pa-field"><label for="tb-t2">Second Fighter</label><select id="tb-t2">{fighter_opts("mewtwo")}</select></div>
      <div class="pa-field"><label for="tb-t3">Anchor Fighter</label><select id="tb-t3">{fighter_opts("rayquaza")}</select></div>
    </div>

    <div id="tb-compare-out" style="margin-top:18px;"></div>
  </div>

  <aside class="pa-panel pa-sticky" aria-label="Live build ledger">
    <h3>Live Build &amp; Squad Summary</h3>
    <div id="tb-summary-out"></div>
    <div class="pa-btn-row" style="margin-top:14px;">
      <button type="button" class="pa-btn pa-btn-primary" id="tb-share">Copy Share Link</button>
      <button type="button" class="pa-btn pa-btn-secondary" id="tb-copy">Copy Summary</button>
      <button type="button" class="pa-btn pa-btn-outline" id="tb-reset">Reset</button>
    </div>
    <div class="pa-copy-status" id="tb-status" aria-live="polite" style="margin-top:8px;"></div>
  </aside>
</div></section>

<section id="formulas"><h2>Exact {VERSION} Combat &amp; Cap Formulas Used</h2>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Mechanic</th><th>Client Value ({VERSION})</th><th>Practical Impact</th></tr></thead><tbody>
<tr><td><strong>In-Game HP Scale</strong></td><td><code>1.8×</code> base/stage HP</td><td>An 83-HP base Arceus fights with 149 HP at Stage 1 and 180 HP at Power Up 2.</td></tr>
<tr><td><strong>Physical Role Energy</strong></td><td>60 start energy · 1.3× gain</td><td>Melee fighters hit Surge (80 energy) faster than Hybrid/Ranged fighters (30 start).</td></tr>
<tr><td><strong>Surge Burst</strong></td><td>80+ Energy → <code>1.3×</code> ATK</td><td>Holding energy above 80 before casting your Ult or RMB beam adds 30% damage.</td></tr>
<tr><td><strong>Dash Invulnerability</strong></td><td>0.25s i-frames</td><td>Spacebar dashes pass through projectiles; colliding mid-dash stuns for 0.3s.</td></tr>
<tr><td><strong>Tower Stat Caps</strong></td><td>ATK 2.2× · DEF 2.5× · CD 0.5× · Lifesteal 15%</td><td>Stacking beyond cap wastes a Tower slot; mix offense (Choice Band/Life Orb) with Focus Sash or Shell Bell.</td></tr>
</tbody></table></div></section>

{faq_html}
{render_related([
    ('Tier List & Best Pokémon', 'See top-ranked V1.12.0 picks across 1v1, Draft 3v3, and Infinite Tower.', '/pokearena-2d/tier-list/'),
    ('All 81 Pokémon Filter', 'Browse and filter every fighter by role, type, Mega form, and League unlock.', '/pokearena-2d/pokemon-list/'),
    ('Boss Challenges & Tower Items', 'Full breakdown of all 15 Infinite Tower items and 4 Gigantamax Raids.', '/pokearena-2d/boss-challenges/'),
    ('Arceus Immortal Tower Guide', 'Deep-dive build for Arceus with Shell Bell + Big Root + Focus Sash.', '/pokearena-2d/arceus/'),
])}
</article></div>'''

    html = shell(
        title=f'Poké Arena 2D Team Builder, 1v1 Fighter Compare & Tower Calculator ({VERSION})',
        description=f'Compare any 2 of {len(roster)} Poké Arena 2D fighters with Mega/Primal scaling, check Draft 3v3 role coverage, and simulate 3-slot Infinite Tower V2 items with shareable URLs.',
        route=route,
        og_image='/assets/pokearena-2d/pokedex-v112-1280.webp',
        og_desc=f'Interactive {VERSION} Team Builder, 1v1 stat & moveset comparator, and Infinite Tower item calculator for Poké Arena 2D.',
        nav_html=nav,
        main_html=main_html,
        body_format='database',
        extra_head=TOOLS_JS,
    )
    target = ROOT / 'pokearena-2d/team-builder/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_tier_list(manifest, data):
    route = '/pokearena-2d/tier-list/'
    nav = render_nav(manifest, active_href=route)
    roster = sorted(data['roster'], key=lambda x: (-x['power_score'], x['dex']))
    megas = [p for p in roster if p['mega']]

    rows = []
    for r in roster:
        role_cls = f'pa-role-{r["role"].lower()}'
        mega_name = r['mega']['name'] if r['mega'] else '—'
        mega_attr = '1' if r['mega'] else '0'
        final_hp = round(r['final_hp'] * 1.8)
        eff_atk = round(r['final_atk'] + (r['mega']['atk_bonus'] if r['mega'] else 0), 2)
        eff_def = round(r['final_def'] + (r['mega']['def_bonus'] if r['mega'] else 0), 2)
        eff_spd = r['final_spd'] + (r['mega']['spd_bonus'] if r['mega'] else 0)
        best_mode = 'Boss / Tower' if r['id'] in ('arceus', 'rayquaza', 'groudon', 'kyogre', 'jirachi', 'munchlax', 'onix') else ('1v1 Ranked' if r['mega'] or r['final_spd'] >= 136 else 'Draft 3v3')
        name_cell = f'<a href="{escape(r["guide_url"])}"><strong>{escape(r["name"])}</strong></a>' if r.get('guide_url') else f'<strong>{escape(r["name"])}</strong>'
        search_txt = f'{r["name"]} {mega_name} {r["role"]} {" ".join(r["types"])} {best_mode} {r["tier"]}'.lower()
        sim_href = f'/pokearena-2d/team-builder/?p1={r["id"]}&p2={"arceus" if r["id"] != "arceus" else "mewtwo"}&mega={mega_attr}'
        rows.append(
            f'<tr data-row data-search="{escape(search_txt)}" data-tier="{r["tier"].lower()}" '
            f'data-role="{r["role"].lower()}" data-mega="{mega_attr}" data-score="{r["power_score"]}" data-atk="{eff_atk}" data-hp="{final_hp}">'
            f'<td><span class="pa-tier pa-tier-{r["tier"]}">{r["tier"]}</span></td>'
            f'<td>{name_cell}<br><small>{" / ".join(r["types"])}</small></td>'
            f'<td><span class="pa-role {role_cls}">{escape(r["role"])}</span></td>'
            f'<td>{escape(mega_name)}</td>'
            f'<td>{final_hp} HP · {eff_atk}x ATK · {eff_def}x DEF · {eff_spd} SPD</td>'
            f'<td>{escape(best_mode)}</td>'
            f'<td><a class="pa-compare-link" href="{escape(sim_href)}">Compare →</a></td></tr>'
        )

    action_strip = render_action_strip([
        ('Compare Top Picks in Team Builder →', '/pokearena-2d/team-builder/?preset=triple-mega', True),
        ('Filter S-Tier Only', '/pokearena-2d/tier-list/?tier=s', False),
        ('Filter Mega Fighters Only', '/pokearena-2d/tier-list/?mega=1', False),
        ('Arceus Build', '/pokearena-2d/arceus/', False),
        ('Mewtwo Mega Y Build', '/pokearena-2d/mewtwo/', False),
        ('Rayquaza Mega Build', '/pokearena-2d/rayquaza/', False),
    ])

    faq_html = render_faq([
        ('How is this Poké Arena 2D V1.12.0 tier list ranked?', 'Every fighter is graded from V1.12.0 final-stage client stats (in-game HP, ATK, DEF, SPD), Mega/Primal stat and signature move upgrades, self-heal/control utility, and mode fit across 1v1 Ranked, Draft 3v3, and Infinite Tower.'),
        ('Who is the best starter Pokémon to unlock League fast?', '<strong>Charmander</strong> scales fastest into late game because Charizard unlocks <strong>Mega Charizard X</strong> (+0.15 ATK, +0.12 DEF, Dragon Dance + Flamethrower), while <strong>Bulbasaur</strong> offers the safest early sustain via Leech Seed and Growth healing.'),
        ('Which fighters are best for Infinite Tower V2 and Gigantamax Raids?', '<strong>Arceus</strong> (Recover + 24-hit Judgment + 2-charge Extreme Speed), <strong>Mega Rayquaza</strong> (Dragon Dance + Twister projectile clear), <strong>Mega Lucario</strong> (+0.34 ATK burst), and <strong>Primal Groudon</strong> top endurance and 2× Raid break windows.'),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Tier List</p><h1>Poké Arena 2D Tier List ({VERSION}): Best Pokémon for Ranked, 3v3 &amp; Tower</h1><p class="pa-updated">Updated {UPDATED_SHORT} · All {len(roster)} fighters · {len(megas)} Mega/Primal forms graded</p><p class="lead">Direct {VERSION} power rankings across 1v1 Ranked, Draft 3v3, and Co-op Boss / Infinite Tower—built from final-stage stats, Mega stat scaling, and kit utility.</p></div>{hero_shot("charizard-mega-v112", "Poké Arena 2D V1.12.0 Pokédex view of Mega Charizard X showing 1.32 Attack, 134 Speed, Dragon Claw, Flamethrower, Extreme Speed and Dragon Dance")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section id="mode-picks" class="pa-wide"><h2>Best Pokémon by mode ({VERSION})</h2>
{action_strip}
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Mode</th><th>Top S-Tier Picks</th><th>Why They Win in {VERSION}</th><th>Preset Link</th></tr></thead><tbody>
<tr><td><strong>1v1 Ranked</strong></td><td><strong>Mega Lucario</strong>, <a href="/pokearena-2d/mewtwo/"><strong>Mega Mewtwo Y</strong></a>, <strong>Mega Darkrai</strong>, <strong>Mega Lopunny</strong></td><td>Highest burst scaling (+0.34 ATK on Mega Lucario, 14-orb Psystrike on Mega Mewtwo Y) plus reliable mobility or lockdown to control Sudden Death.</td><td><a class="pa-compare-link" href="/pokearena-2d/team-builder/?preset=mewtwo-mega">Load 1v1 →</a></td></tr>
<tr><td><strong>Draft 3 vs 3</strong></td><td><strong>Mega Charizard X</strong>, <a href="/pokearena-2d/rayquaza/"><strong>Mega Rayquaza</strong></a>, <strong>Primal Groudon</strong>, <strong>Jirachi</strong></td><td>Covers Physical, Hybrid, and Ranged slots cleanly; Jirachi’s Make a Wish + Doom Desire punishes switch-ins while Mega Charizard X wipes projectiles.</td><td><a class="pa-compare-link" href="/pokearena-2d/team-builder/?preset=triple-mega">Load 3v3 →</a></td></tr>
<tr><td><strong>Infinite Tower V2</strong></td><td><a href="/pokearena-2d/arceus/"><strong>Arceus</strong></a>, <strong>Primal Kyogre</strong>, <strong>Mega Steelix</strong>, <strong>Snorlax</strong></td><td>High effective HP (180+ in-game HP) paired with Shell Bell, Big Root, and Focus Sash survives deep multi-boss floors without burning potions.</td><td><a class="pa-compare-link" href="/pokearena-2d/team-builder/?preset=arceus-tower">Load Tower →</a></td></tr>
<tr><td><strong>Gigantamax Raids &amp; Co-op Bosses</strong></td><td><a href="/pokearena-2d/rayquaza/"><strong>Mega Rayquaza</strong></a>, <strong>Mega Lucario</strong>, <strong>Primal Groudon</strong>, <a href="/pokearena-2d/arceus/"><strong>Arceus</strong></a></td><td>Double-charge dashes (Extreme Speed) finish Raid objectives (cookies, candles, stolen gifts) quickly, then dump Choice Band / Surge bursts into the 5-second 2× damage window.</td><td><a class="pa-compare-link" href="/pokearena-2d/team-builder/?preset=boss-burst">Load Raid →</a></td></tr>
</tbody></table></div></section>

<section id="full-tiers" class="pa-wide" data-pa-filter-table><h2>Complete {len(roster)} Pokémon Tier Table (Filterable)</h2>
<p>Peak stats reflect each fighter’s final stage plus Mega/Primal bonuses where available. Filter by tier, role, or Mega eligibility and share your view via <strong>Copy Filter Link</strong>.</p>
<div class="pa-filter-box">
  <div class="pa-filter-bar">
    <div class="pa-field"><label for="tl-q">Search Fighter / Type</label><input id="tl-q" type="search" placeholder="e.g. Lucario, Mewtwo, Rayquaza..." data-pa-search></div>
    <div class="pa-field"><label for="tl-tier">Tier</label><select id="tl-tier" data-pa-select="tier"><option value="all">All Tiers (S–C)</option><option value="s">S-Tier (Top Meta)</option><option value="a">A-Tier (Strong Meta)</option><option value="b">B-Tier (Viable)</option><option value="c">C-Tier (Situational)</option></select></div>
    <div class="pa-field"><label for="tl-role">Role</label><select id="tl-role" data-pa-select="role"><option value="all">All Roles</option><option value="physical">Physical</option><option value="hybrid">Hybrid</option><option value="ranged">Ranged</option></select></div>
    <div class="pa-field"><label for="tl-mega">Mega / Primal</label><select id="tl-mega" data-pa-select="mega"><option value="all">All</option><option value="1">Mega / Primal Only ({len(megas)})</option><option value="0">No Mega</option></select></div>
    <div class="pa-field"><label for="tl-sort">Sort by</label><select id="tl-sort" data-pa-sort><option value="score:desc">Power Index (High → Low)</option><option value="atk:desc">Peak ATK (High → Low)</option><option value="hp:desc">Final HP (High → Low)</option></select></div>
  </div>
  <div class="pa-filter-meta">
    <span data-pa-count aria-live="polite">Showing {len(roster)} of {len(roster)} entries</span>
    <div class="pa-btn-row">
      <button type="button" class="pa-btn pa-btn-primary" data-pa-share>Copy Filter Link</button>
      <button type="button" class="pa-btn pa-btn-outline" data-pa-reset>Reset</button>
      <span class="pa-copy-status" data-pa-status aria-live="polite"></span>
    </div>
  </div>
</div>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Tier</th><th>Fighter</th><th>Role</th><th>Mega / Special</th><th>Peak Final Stats</th><th>Best Mode</th><th>1v1 Tool</th></tr></thead><tbody>{''.join(rows)}<tr data-empty-row hidden><td colspan="7">No fighters match your filter. Click Reset to show all {len(roster)} Pokémon.</td></tr></tbody></table></div></section>

{faq_html}
{render_related([
    ('Team Builder & 1v1 Calculator', 'Test any tier-list matchup side-by-side with Mega, Surge, and Tower items.', '/pokearena-2d/team-builder/'),
    ('All 14 Mega & Primal Forms', 'See exact stat bonuses and move upgrades that lift fighters into S-Tier.', '/pokearena-2d/mega-evolution/'),
    ('Arceus Unlock & Tower Build', 'Full breakdown of Arceus’s Recover + Judgment loop.', '/pokearena-2d/arceus/'),
    ('Mewtwo & Mega Mewtwo Y Build', 'Full Psystrike combo and Cerulean Cave unlock guide.', '/pokearena-2d/mewtwo/'),
])}
</article></div>'''

    html = shell(
        title=f'Poké Arena 2D Tier List ({VERSION}): Best Pokémon for 1v1, 3v3 & Tower',
        description=f'Complete {VERSION} Poké Arena 2D tier list ranking all {len(roster)} Pokémon across 1v1 Ranked, Draft 3v3, and Infinite Tower—with live filters, peak Mega stats, and 1v1 comparison links.',
        route=route,
        og_image='/assets/pokearena-2d/charizard-mega-v112-1280.webp',
        og_desc=f'Data-backed {VERSION} Poké Arena 2D tier list covering all {len(roster)} fighters and {len(megas)} Mega/Primal forms.',
        nav_html=nav,
        main_html=main_html,
        body_format='tier',
        extra_head=TOOLS_JS,
    )
    target = ROOT / 'pokearena-2d/tier-list/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_mega_evolution(manifest, data):
    route = '/pokearena-2d/mega-evolution/'
    nav = render_nav(manifest, active_href=route)
    roster = data['roster']
    megas = [p for p in roster if p['mega']]
    branches = [p for p in roster if p['branches']]
    evo = data['evolution_rules']

    mega_rows = []
    for p in megas:
        m = p['mega']
        bonuses = f"+{m['atk_bonus']:.2g} ATK · {'+' if m['def_bonus'] >= 0 else ''}{m['def_bonus']:.2g} DEF · {'+' if m['spd_bonus'] >= 0 else ''}{m['spd_bonus']} SPD"
        sig = ', '.join(m['signature']) if m['signature'] else 'Upgraded base kit & Mega shield'
        types = ' / '.join(m['types'] or p['types'])
        name_html = f'<a href="{escape(p["guide_url"])}"><strong>{escape(m["name"])}</strong></a>' if p.get('guide_url') else f'<strong>{escape(m["name"])}</strong>'
        sim_href = f'/pokearena-2d/team-builder/?p1={p["id"]}&p2={"arceus" if p["id"] != "arceus" else "mewtwo"}&mega=1'
        mega_rows.append(
            f'<tr><td>{name_html}<br><small>From {escape(p["name"])}</small></td>'
            f'<td>{escape(types)}</td><td>{escape(bonuses)}</td><td>{escape(sig)}</td>'
            f'<td>{escape(p["unlock"])}</td>'
            f'<td><a class="pa-compare-link" href="{escape(sim_href)}">Sim Mega →</a></td></tr>'
        )

    branch_rows = []
    for p in branches:
        branch_rows.append(
            f'<tr><td><strong>{escape(p["name"])}</strong></td><td>{escape(" → ".join(p["chain"]))}</td>'
            f'<td>{escape(", ".join(p["branches"]))}</td><td>{escape(p["unlock"])}</td></tr>'
        )

    action_strip = render_action_strip([
        ('Simulate Mega Stats in Team Builder →', '/pokearena-2d/team-builder/?p1=mewtwo&p2=rayquaza&mega=1', True),
        (f'Filter All {len(megas)} Megas in Roster', '/pokearena-2d/pokemon-list/?mega=1', False),
        ('Mewtwo Mega Y Guide', '/pokearena-2d/mewtwo/', False),
        ('Rayquaza Mega Guide', '/pokearena-2d/rayquaza/', False),
        ('Tier List (Mega Filter)', '/pokearena-2d/tier-list/?mega=1', False),
    ])

    faq_html = render_faq([
        ('What key triggers evolution and Mega Evolution in Poké Arena 2D?', 'Press <strong>F</strong> on keyboard (<strong>Y / △</strong> on gamepad, <strong>Numpad+</strong> for Player 2) whenever your EXP bar is full. On mobile, tap the glowing Evolve/Mega touch button.'),
        ('How much EXP do I need to Mega Evolve?', f'Three-stage lines evolve at <strong>{evo["three_stage_exp"][0]} / {evo["three_stage_exp"][1]} EXP</strong> and standard lines at <strong>{evo["default_exp"][0]} / {evo["default_exp"][1]} EXP</strong>. Fill the bar one more time in your final stage to trigger Mega/Primal Evolution.'),
        ('Can you Mega Evolve faster in Infinite Tower?', 'Yes. Equipping a <strong>Lucky Egg</strong> in Infinite Tower V2 grants <strong>+50% EXP gain</strong>, letting Mega Charizard X, Mega Mewtwo Y, or Mega Rayquaza transform far earlier per floor.'),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Mega Evolution</p><h1>How to Evolve &amp; Mega Evolve in Poké Arena 2D (All {len(megas)} Forms · {VERSION})</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} exact EXP &amp; Mega shield rules</p><p class="lead">Build match EXP by fighting, press <kbd>F</kbd> at each threshold to evolve and heal 30% HP, then fill the bar once more in your final stage to trigger any of the {len(megas)} Mega, Primal, or special forms.</p></div>{hero_shot("charizard-mega-v112", "Poké Arena 2D V1.12.0 Mega Charizard X form tab displaying Dragon Claw, Flamethrower, Extreme Speed and Dragon Dance")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section id="how-to-evolve"><h2>How to Evolve &amp; Mega Evolve (Exact {VERSION} Formula)</h2>
{action_strip}
<div class="pa-callout"><strong>Direct answer:</strong> Deal damage (<strong>{evo["exp_per_damage_dealt"]} EXP/dmg</strong>), take damage (<strong>{evo["exp_per_damage_taken"]} EXP/dmg</strong>), and stay alive (<strong>{evo["exp_passive_per_sec"]} passive EXP/sec</strong>). When the EXP bar fills, press <kbd>F</kbd> (Gamepad <kbd>Y</kbd>/<kbd>△</kbd> · P2 <kbd>Numpad+</kbd>). Reach your final stage, fill the bar one more time, and press <kbd>F</kbd> again to Mega Evolve.</div>
<ol class="steps">
<li><strong>Hit your line’s stage EXP threshold.</strong> Three-stage lines (like Charmander, Gastly, Riolu) evolve at <strong>{evo["three_stage_exp"][0]}</strong> and <strong>{evo["three_stage_exp"][1]} EXP</strong>; two-stage and Legendary power-up lines use <strong>{evo["default_exp"][0]}</strong> and <strong>{evo["default_exp"][1]} EXP</strong>. Excess EXP carries over (<code>expArrastre: true</code>).</li>
<li><strong>Time evolution for the {evo["heal_on_evolve_pct"]}% HP heal.</strong> Every evolution immediately heals <strong>{evo["heal_on_evolve_pct"]}% HP</strong>—never spam <kbd>F</kbd> at 100% HP when you can trade a burst first and erase the chip damage.</li>
<li><strong>Trigger Mega / Primal for the 2.4s Mega Shield.</strong> Transforming grants a <strong>{evo["mega_shield_dur"]}s Mega shield</strong> ({evo["mega_shield_full_pct"]}% shield normally, jumping to <strong>{evo["mega_shield_low_pct"]}%</strong> when triggered below 20% HP), +{evo["mega_scale_bonus_pct"]}% sprite scale, permanent match stat bonuses, and signature upgraded moves.</li>
</ol></section>

<section id="mega-table" class="pa-wide"><h2>All {len(megas)} Mega, Primal &amp; Special Forms ({VERSION})</h2>
<p>{VERSION} includes 10 Mega Evolutions (including <strong>Mega Darkrai</strong>), 2 Primal Reversions (Primal Kyogre, Primal Groudon), Shadow Lugia, and Giratina Origin. Click <strong>Sim Mega →</strong> on any row to compare its exact post-Mega moveset in the Team Builder:</p>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Mega / Special Form</th><th>Type</th><th>Stat Bonus</th><th>Signature / Upgraded Moves</th><th>How to Unlock</th><th>Simulate</th></tr></thead><tbody>{''.join(mega_rows)}</tbody></table></div></section>

<section id="branches" class="pa-wide"><h2>Branch Evolutions ({len(branches)} Lines)</h2>
<p>These lines split into alternate forms when evolving (choose your branch during evolution or preview their moves in the Pokédex):</p>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Base Pokémon</th><th>Primary Line</th><th>Alternate Branches</th><th>Unlock Source</th></tr></thead><tbody>{''.join(branch_rows)}</tbody></table></div></section>

{faq_html}
{render_related([
    ('Mewtwo & Mega Mewtwo Y Guide', 'Deep dive into Mega Mewtwo Y’s Psystrike 14-orb burst and Psybeam Ult.', '/pokearena-2d/mewtwo/'),
    ('Rayquaza & Mega Rayquaza Guide', 'Dragon Dance + Twister + Mega Rayquaza combo breakdown.', '/pokearena-2d/rayquaza/'),
    ('Team Builder & Mega Simulator', 'Toggle Mega Evolution and 80+ Energy Surge side-by-side for any 2 fighters.', '/pokearena-2d/team-builder/?mega=1'),
    ('All 81 Pokémon Filter', 'Filter only the 14 Mega/Primal fighters or inspect all 81 lines.', '/pokearena-2d/pokemon-list/?mega=1'),
])}
</article></div>'''

    html = shell(
        title=f'How to Evolve & Mega Evolve in Poké Arena 2D: All {len(megas)} Forms ({VERSION})',
        description=f'Exact {VERSION} Poké Arena 2D evolution & Mega Evolution guide: F-key trigger, EXP thresholds, 30% heal, Mega shield math, branch evolutions, and all {len(megas)} Mega/Primal forms.',
        route=route,
        og_image='/assets/pokearena-2d/charizard-mega-v112-1280.webp',
        og_desc=f'How to evolve and Mega Evolve with F in Poké Arena 2D {VERSION}: all {len(megas)} Mega, Primal, and special forms with stat bonuses and simulator links.',
        nav_html=nav,
        main_html=main_html,
        body_format='guide',
    )
    target = ROOT / 'pokearena-2d/mega-evolution/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_codes(manifest, data):
    route = '/pokearena-2d/codes/'
    nav = render_nav(manifest, active_href=route)

    action_strip = render_action_strip([
        ('Play & Open Gift Box on pokearena2d.com ↗', GAME, True),
        ('All 81 Pokémon Unlocks', '/pokearena-2d/pokemon-list/', False),
        ('Tier List (Best Picks)', '/pokearena-2d/tier-list/', False),
        ('Boss Challenges & Skins', '/pokearena-2d/boss-challenges/', False),
        ('Team Builder', '/pokearena-2d/team-builder/', False),
    ])

    faq_html = render_faq([
        ('Are there any permanent active Poké Arena 2D gift codes right now?', f'As of <strong>{UPDATED_SHORT} ({VERSION})</strong>, no permanent public evergreen code list is published on pokearena2d.com. Promotional codes are time-limited event or creator drops posted on the official Discord server and redeemed inside the in-game Gift box.'),
        ('Why can’t I click the Gift box or redeem a code?', 'Gift redemption and event rewards require signing in to a free <strong>online account</strong> (standard login, Google, or Discord). Guest browser sessions cannot claim gifts or enter codes.'),
        ('How do I get free Gacha tickets and skins without a promo code?', 'Every new online account receives starter Purple and Blue Gacha tickets automatically, plus you can claim Discord link/level/boost gifts, Instagram follow rewards, Daily Mission tickets, Season Pass tiers, and Co-op Boss Challenge Golden/Dark skins.'),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Gift Codes &amp; Rewards</p><h1>Poké Arena 2D Gift Codes, Free Gacha Tickets &amp; Rewards ({VERSION})</h1><p class="pa-updated">Checked {UPDATED_SHORT} · {VERSION} client reward channels verified</p><p class="lead">No permanent evergreen public code list is published on pokearena2d.com—codes are short-lived Discord drops. Use the 3-step Gift Box guide and all 8 built-in free reward channels below to claim tickets and skins safely.</p></div>{hero_shot("winter-raid-v112", "Poké Arena 2D V1.12.0 Online account login screen supporting Trainer name, Google, and Discord sign-in required to claim Gift codes and event rewards")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section id="status"><h2>Active Gift Codes Status (Checked {UPDATED_SHORT})</h2>
{action_strip}
<div class="pa-callout"><strong>Current status ({VERSION}):</strong> <strong>No permanent public evergreen code list published as of {UPDATED_SHORT}.</strong> Official Poké Arena 2D codes are time-limited drops shared via the developer’s Discord announcements and creator patch events, capped at 24 characters, and cannot be shared in in-game chat.</div>
<p>Instead of chasing fake expired code lists, claim all <strong>8 guaranteed reward channels</strong> built directly into the {VERSION} client (<code>regalo.js</code>) below.</p></section>

<section id="redeem"><h2>How to redeem a Gift Code (3 steps)</h2>
<ol class="steps">
<li><strong>Sign in to an online account.</strong> Click any online feature or the top-right Gift icon on the title screen, then create an account or sign in with <strong>Google</strong> or <strong>Discord</strong>. Guest sessions cannot claim gifts.</li>
<li><strong>Open the Gift Box icon.</strong> Click the yellow/red wrapped gift icon in the top-right corner of the {VERSION} title menu (next to the mail envelope).</li>
<li><strong>Enter the code and press REDEEM.</strong> Type or paste the exact code into the <em>GOT A GIFT CODE?</em> input (up to 24 characters) and click <strong>REDEEM</strong>. Claimed skins, pieces, and Gacha tickets attach immediately to your online profile.</li>
</ol></section>

<section id="free-rewards" class="pa-wide"><h2>All 8 Built-In Free Reward Channels ({VERSION})</h2>
<p>Every reward category below is directly supported by the {VERSION} gift delivery system and works even when no public promo code is active:</p>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Reward Channel</th><th>How to Trigger</th><th>What You Receive</th></tr></thead><tbody>
<tr><td><strong>New Account Starter Tickets</strong></td><td>Sign in to a newly created online account</td><td>Automatic starter <strong>Purple Ticket</strong> and <strong>Blue Ticket</strong> for skin Gacha under <em>Customize → Skins</em>.</td></tr>
<tr><td><strong>Discord Account Link</strong></td><td>Link your Discord account from the Online Account menu</td><td><strong>Discord Reward</strong> gift delivered straight to your in-game Gift Box.</td></tr>
<tr><td><strong>Discord Level &amp; Boost</strong></td><td>Level up or boost on the official Poké Arena 2D Discord</td><td><strong>Discord Level Reward</strong> and <strong>Discord Boost Reward</strong> cosmetics/tickets.</td></tr>
<tr><td><strong>Instagram Follow</strong></td><td>Follow via the top-right Instagram icon on the title menu</td><td><strong>Instagram Reward</strong> gift unlocked on your online profile.</td></tr>
<tr><td><strong>Daily Missions &amp; Calendar</strong></td><td>Complete rotating matches under <em>Missions → Daily Rewards</em></td><td>Repeatable daily BP, cosmetics, and Gacha tickets.</td></tr>
<tr><td><strong>Season Pass</strong></td><td>Play Ranked, League, Raids, and Infinite Tower</td><td>Free track BP, skin pieces, and Gacha tickets.</td></tr>
<tr><td><strong>League &amp; Boss Challenges</strong></td><td>Clear 7 League zones &amp; 3★ Co-op Bosses</td><td>Playable legendaries (Arceus, Rayquaza, Hoopa, Giratina) plus <strong>Golden &amp; Dark skins</strong>.</td></tr>
<tr><td><strong>Seasonal Events (Winter Event)</strong></td><td>Play during limited banners (e.g. Winter Event)</td><td>Normal, Good, and Big wrapped event gifts containing skins, pieces, and cosmetics.</td></tr>
</tbody></table></div></section>

{faq_html}
{render_related([
    ('Boss Challenges & Golden/Dark Skins', 'Unlock Arceus, Rayquaza, Giratina, Hoopa, and their rare skins via 3★ Co-op Bosses.', '/pokearena-2d/boss-challenges/'),
    ('All 81 Pokémon Unlocks', 'Every fighter unlock path across League and Challenges without spending a dime.', '/pokearena-2d/pokemon-list/'),
    ('Mobile, Android & iOS Install', 'Install the official PWA web app cleanly—avoid fake "mod APK" code generators.', '/pokearena-2d/mobile-download/'),
    ('Poké Arena 2D Main Guide', 'Controls, modes, and V1.12.0 overview.', '/pokearena-2d/'),
])}
</article></div>'''

    html = shell(
        title=f'Poké Arena 2D Gift Codes ({VERSION}): Redemption Steps & 8 Free Ticket Rewards',
        description=f'Verified {VERSION} Poké Arena 2D gift codes status, 3-step Gift Box redemption guide, and all 8 built-in free reward channels (starter Purple/Blue tickets, Discord, Instagram, and Boss skins).',
        route=route,
        og_image='/assets/pokearena-2d/winter-raid-v112-1280.webp',
        og_desc=f'How to redeem Poké Arena 2D {VERSION} gift codes plus all 8 free Gacha ticket and skin reward channels.',
        nav_html=nav,
        main_html=main_html,
        body_format='codes',
    )
    target = ROOT / 'pokearena-2d/codes/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_boss_challenges(manifest, data):
    route = '/pokearena-2d/boss-challenges/'
    nav = render_nav(manifest, active_href=route)
    raids = data['raid_bosses']
    challenges = data['challenges']
    items = data['tower_items']
    caps = data['tower_caps']

    raid_cards = []
    for idx, rb in enumerate(raids, start=1):
        raid_cards.append(
            f'<div class="pa-raid-card"><h3>Week {idx}: {escape(rb["name"])}</h3>'
            f'<span class="pa-raid-cue">{escape(rb["barra"] if "barra" in rb else rb["meter"])} Gauge → {escape(rb["break_state"])}</span>'
            f'<p><strong>Objective cue:</strong> {escape(rb["cue"])}.</p>'
            f'<p>{escape(rb["mechanic"])}</p></div>'
        )

    guide_map = {'arceus': '/pokearena-2d/arceus/', 'rayquaza': '/pokearena-2d/rayquaza/'}
    chal_rows = []
    for ch in challenges:
        coop_txt = 'Solo or Online Co-op' if ch['coop'] else 'Solo'
        unlocks_txt = ', '.join(ch['unlocks']) if ch['unlocks'] else 'Challenge stars & leaderboard rank'
        name_html = f'<a href="{guide_map[ch["id"]]}"><strong>{escape(ch["name"])}</strong></a>' if ch['id'] in guide_map else f'<strong>{escape(ch["name"])}</strong>'
        chal_rows.append(
            f'<tr id="{escape(ch["id"])}"><td>{name_html}</td><td>{ch["stars"]} ★</td><td>{coop_txt}</td><td>{escape(unlocks_txt)}</td></tr>'
        )

    item_rows = []
    for it in items:
        rar_key = it['rarity'].lower().replace(' ', '-')
        search_txt = f'{it["name"]} {it["rarity"]} {it["text"]}'.lower()
        sim_href = f'/pokearena-2d/team-builder/?p1=arceus&p2=mewtwo&items={it["id"]},focussash'
        item_rows.append(
            f'<tr data-row data-search="{escape(search_txt)}" data-rarity="{escape(rar_key)}">'
            f'<td><strong>{escape(it["name"])}</strong></td>'
            f'<td><span class="pa-role pa-role-{"physical" if rar_key=="boss-drop" else ("hybrid" if rar_key=="rare" else "ranged")}">{escape(it["rarity"])}</span></td>'
            f'<td>{escape(it["text"])}</td>'
            f'<td><a class="pa-compare-link" href="{escape(sim_href)}">Test in Builder →</a></td></tr>'
        )

    action_strip = render_action_strip([
        ('Simulate 3-Item Tower Build →', '/pokearena-2d/team-builder/?preset=arceus-tower', True),
        ('Load Max ATK Raid Burst Preset', '/pokearena-2d/team-builder/?preset=boss-burst', False),
        ('Arceus 3★ Boss Guide', '/pokearena-2d/arceus/', False),
        ('Rayquaza 3★ Boss Guide', '/pokearena-2d/rayquaza/', False),
        ('Tier List (Boss & Tower)', '/pokearena-2d/tier-list/', False),
    ])

    faq_html = render_faq([
        ('How does the weekly Gigantamax Raid rotation work?', 'Four Gigantamax Raid bosses rotate weekly on a fixed 4-week cycle starting 21 Dec 2026: <strong>Lapras → Snorlax → Alcremie → Grimmsnarl</strong>. Each boss has a unique objective bar that stuns it for <strong>5 seconds</strong> and triggers <strong>2× damage</strong>.'),
        ('How many held items can you equip in Infinite Tower V2?', f'You start with <strong>{data["tower_slots"]} item slots</strong> (with an extra 4th slot unlocking at Floor 50) and can fuse <strong>{data["tower_fusion_copies"]} identical copies</strong> to upgrade items. Stat multipliers cap at 2.2× ATK, 2.5× DEF, 15% lifesteal, and 0.5× cooldowns.'),
        ('Can you beat 3★ Arceus, Rayquaza, Hoopa, and Giratina solo?', 'Yes—all five 3★ Boss Challenges support both Solo and Online Co-op. Running Co-op splits boss aggro and makes clearing Golden and Dark skin tiers much safer.'),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Bosses, Raids &amp; Tower</p><h1>Poké Arena 2D Boss Challenges, Gigantamax Raids &amp; Infinite Tower V2 ({VERSION})</h1><p class="pa-updated">Updated {UPDATED_SHORT} · 4 Weekly Raids · 6 Boss Challenges · 15 Tower Items</p><p class="lead">Break every weekly Gigantamax Raid boss for 5-second 2× damage windows, unlock Arceus, Rayquaza, Hoopa, and Giratina with Golden/Dark skins, and optimize all 15 Infinite Tower V2 held items.</p></div>{hero_shot("league-zones-v112", "Poké Arena 2D V1.12.0 League and Boss Challenges screen showing all 7 League zones and Challenges featuring Arceus, Rayquaza, Legendary Birds, and Giratina")}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section id="raids" class="pa-wide"><h2>4 Weekly Gigantamax Raid Bosses (2× Damage Break Mechanics)</h2>
{action_strip}
<p>Every Gigantamax Raid boss rewards objective play over mindless poking. Fill the boss’s special gauge to lock it down for <strong>5 full seconds at 2× damage</strong>, then hold 80+ Energy Surge and dump Ultimates:</p>
<div class="pa-raid-grid">{''.join(raid_cards)}</div></section>

<section id="challenges" class="pa-wide"><h2>All 6 Boss Challenges &amp; Skin Unlocks</h2>
<p>Clear 1★ to unlock the fighter, then clear higher star tiers in Solo or Online Co-op to earn <strong>Golden</strong> and <strong>Dark</strong> skins:</p>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Boss Challenge</th><th>Difficulty</th><th>Mode</th><th>Unlocks &amp; Skins</th></tr></thead><tbody>{''.join(chal_rows)}</tbody></table></div></section>

<section id="tower-items" class="pa-wide" data-pa-filter-table><h2>Infinite Tower V2: All {len(items)} Held Items &amp; Fusion Caps</h2>
<p>Infinite Tower V2 lets you equip <strong>{data["tower_slots"]} held items</strong> and fuse <strong>{data["tower_fusion_copies"]} copies</strong> of the same item. Respect the hard client caps (<code>ATK ≤ {caps.get("atk",[0.5,2.2])[1]}×</code>, <code>DEF ≤ {caps.get("def",[0.5,2.5])[1]}×</code>, <code>CD ≥ {caps.get("cd",[0.5,1.5])[0]}×</code>, <code>Lifesteal ≤ {round(caps.get("roba",0.15)*100)}%</code>, <code>Regen ≤ {round(caps.get("regen",0.012)*100,1)}%/s</code>) so you never waste a slot:</p>
<div class="pa-filter-box">
  <div class="pa-filter-bar">
    <div class="pa-field"><label for="ti-q">Search Tower Item / Effect</label><input id="ti-q" type="search" placeholder="e.g. Shell Bell, Focus Sash, heal, cooldown..." data-pa-search></div>
    <div class="pa-field"><label for="ti-rar">Rarity Tier</label><select id="ti-rar" data-pa-select="rarity"><option value="all">All Rarities (15)</option><option value="common">Common (4)</option><option value="rare">Rare (8)</option><option value="boss-drop">Boss Drop (3)</option></select></div>
  </div>
  <div class="pa-filter-meta">
    <span data-pa-count aria-live="polite">Showing {len(items)} of {len(items)} entries</span>
    <div class="pa-btn-row">
      <button type="button" class="pa-btn pa-btn-primary" data-pa-share>Copy Filter Link</button>
      <button type="button" class="pa-btn pa-btn-outline" data-pa-reset>Reset</button>
      <span class="pa-copy-status" data-pa-status aria-live="polite"></span>
    </div>
  </div>
</div>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Item</th><th>Rarity</th><th>In-Game Effect ({VERSION})</th><th>Build Calculator</th></tr></thead><tbody>{''.join(item_rows)}<tr data-empty-row hidden><td colspan="4">No Tower items match that filter. Click Reset to show all {len(items)} items.</td></tr></tbody></table></div></section>

{faq_html}
{render_related([
    ('Team Builder & Tower Item Calculator', 'Stack up to 3 Tower items on any of 81 fighters and verify exact cap math.', '/pokearena-2d/team-builder/?preset=arceus-tower'),
    ('Arceus 3★ Boss & Tower Build', 'Full strategy for beating Arceus and running it to deep Infinite Tower floors.', '/pokearena-2d/arceus/'),
    ('Rayquaza 3★ Boss & Mega Build', 'Unlock Rayquaza + Golden/Dark skins and abuse Twister + Dragon Dance.', '/pokearena-2d/rayquaza/'),
    ('Gift Codes & Free Tickets', 'Claim Boss Challenge rewards alongside starter Gacha tickets and Discord gifts.', '/pokearena-2d/codes/'),
])}
</article></div>'''

    html = shell(
        title=f'Poké Arena 2D Boss Challenges, Gigantamax Raids & Infinite Tower V2 Guide ({VERSION})',
        description=f'Master all 4 weekly Gigantamax Raid 2× break mechanics, clear all 6 Co-op Boss Challenges (Arceus, Rayquaza, Hoopa, Giratina), and filter all {len(items)} Infinite Tower V2 held items.',
        route=route,
        og_image='/assets/pokearena-2d/league-v112-1280.webp',
        og_desc=f'Complete {VERSION} Poké Arena 2D Boss Challenges, weekly Gigantamax Raids, and Infinite Tower V2 held items guide.',
        nav_html=nav,
        main_html=main_html,
        body_format='guide',
        extra_head=TOOLS_JS,
    )
    target = ROOT / 'pokearena-2d/boss-challenges/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_mobile_download(manifest, data):
    route = '/pokearena-2d/mobile-download/'
    nav = render_nav(manifest, active_href=route)
    total = data['roster_count']

    action_strip = render_action_strip([
        ('Open pokearena2d.com ↗', GAME, True),
        (f'All {total} Pokémon List', '/pokearena-2d/pokemon-list/', False),
        ('Team Builder & Calculator', '/pokearena-2d/team-builder/', False),
        ('Gift Codes & Free Rewards', '/pokearena-2d/codes/', False),
        ('Tier List', '/pokearena-2d/tier-list/', False),
    ])

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Mobile &amp; Download</p><h1>Poké Arena 2D Mobile, Android, iOS &amp; Steam Deck Guide</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} · Official PWA install (no APK)</p><p class="lead">There is no official APK or App Store file for pokearena2d.com. Play directly in your browser or install the official web app via <strong>Get the app</strong> on Android and Steam Deck, or <strong>Add to Home Screen</strong> on iPhone.</p><div id="play"><a class="pa-launch" href="{GAME}" target="_blank" rel="noopener noreferrer">Open pokearena2d.com ↗</a><a class="pa-secondary" href="#install">Install steps ↓</a></div></div>{hero_shot("getapp", "Poké Arena 2D Get the app prompt showing Android Get the app install and iPhone Share Add to Home Screen instructions")}</div></header>
<div class="wrap"><article class="pa-notes">

<section id="install"><h2>How to install Poké Arena 2D on every device</h2>
{action_strip}
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Platform</th><th>Official Method</th><th>Download Needed?</th></tr></thead><tbody>
<tr><td><strong>Android</strong></td><td>Open <strong>pokearena2d.com</strong> in Chrome/Edge, then tap <strong>Get the app</strong> in the bottom-right corner of the title menu to install the PWA icon.</td><td>No APK (web app only)</td></tr>
<tr><td><strong>iPhone / iPad (iOS)</strong></td><td>Open <strong>pokearena2d.com</strong> in Safari, tap the <strong>Share</strong> button, and select <strong>Add to Home Screen</strong>.</td><td>No App Store file</td></tr>
<tr><td><strong>PC / Mac / Chromebook</strong></td><td>Play straight in any modern browser at <strong>pokearena2d.com</strong> with keyboard + mouse or a USB/Bluetooth controller.</td><td>No installer</td></tr>
<tr><td><strong>Steam Deck</strong></td><td>Open <strong>pokearena2d.com</strong> in browser and use <strong>Get the app</strong> with full controller navigation, on-screen keyboard, and Steam artwork support.</td><td>Browser / Steam shortcut</td></tr>
</tbody></table></div></section>

<section id="apk-warning"><h2>Why do people search for “Pokemon Arena 2D APK”?</h2>
<div class="pa-callout"><strong>Avoid random MediaFire APK files for pokearena2d.com.</strong> This browser game has no official <code>.apk</code> package. Third-party APK links either belong to a different fan game or are unofficial wrappers.</div>
<p>Most Android APK and Windows download searches actually refer to <strong>EMPRESS: Pokémon 2D Arena</strong> on itch.io, which is a separate downloadable fan project with Gen 1–9 custom teams and Connection Codes. Meanwhile, <strong>Big Kid Nation’s Pokémon Arena 2D</strong> (<code>pokemonarena2d.com</code>) is a separate project by a different team.</p></section>

<section id="controls-mobile"><h2>Mobile controls, landscape mode &amp; performance tips</h2>
<ol class="steps">
<li><strong>Rotate to landscape first.</strong> The arena and touch buttons are laid out for horizontal play.</li>
<li><strong>Customize touch size and layout.</strong> Open <strong>Settings → Controls</strong> on the title menu to adjust touch button scale or pair a Bluetooth controller.</li>
<li><strong>Reduce lag on older phones.</strong> Open <strong>Settings → Graphics</strong> to lower effects during 6-player Free-For-All, Gigantamax Raids, or Boss Challenges.</li>
</ol></section>

<section id="offline-save"><h2>Offline play &amp; save transfer limits</h2>
<p>Local modes (League, VS CPU, Training, and Local 2-player) save progress inside your current browser’s local storage. Switching from Chrome to Safari, reinstalling your browser, or clearing site data deletes local League progress. To preserve your Ranked Elo, friends list, and Gift rewards across devices, sign in to an online account (or link Google / Discord) on the title menu.</p></section>

{render_related([
    ('Poké Arena 2D Main Guide', f'First match setup, full controls, and {VERSION} overview.', '/pokearena-2d/'),
    (f'All {total} Pokémon & Unlocks', 'Interactive filterable roster, stats, and League unlock table.', '/pokearena-2d/pokemon-list/'),
    ('Gift Codes & Free Tickets', 'Claim starter Gacha tickets and Discord/Instagram rewards on mobile.', '/pokearena-2d/codes/'),
    ('Team Builder & Calculator', 'Plan your 3v3 squad and Infinite Tower items on phone or desktop.', '/pokearena-2d/team-builder/'),
])}
</article></div>'''

    # 00 §5A protection: keep exact existing title, description, H1, canonical
    html = shell(
        title='Poké Arena 2D Mobile & Download Guide: Android, iOS, PC & Steam Deck',
        description='Play or install Poké Arena 2D on Android, iPhone, PC, and Steam Deck using the official Get the app web app—no unofficial APK needed. Includes touch controls and save tips.',
        route=route,
        og_image='/assets/pokearena-2d/getapp-1280.webp',
        og_desc='Install Poké Arena 2D on Android, iOS, and Steam Deck via Get the app without third-party APKs.',
        nav_html=nav,
        main_html=main_html,
        body_format='platform',
    )
    target = ROOT / 'pokearena-2d/mobile-download/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_entity_page(manifest, data, cfg):
    route = cfg['route']
    nav = render_nav(manifest, active_href='')
    p = next(r for r in data['roster'] if r['id'] == cfg['id'])
    stages = p['stages']

    stage_rows = []
    for st in stages:
        lbl = f'Power Up {st["stage"] - 1}' if st['stage'] > 1 and st['name'] == stages[0]['name'] else st['name']
        stage_rows.append(
            f'<tr><td><strong>Stage {st["stage"]}: {escape(lbl)}</strong></td>'
            f'<td>{round(st["hp"] * 1.8)} <small>(base {st["hp"]})</small></td>'
            f'<td>{st["spd"]}</td><td>{st["atk"]}×</td><td>{st["def"]}×</td></tr>'
        )
    if p['mega']:
        m = p['mega']
        fs = stages[-1]
        stage_rows.append(
            f'<tr><td><strong>{escape(m["name"])} (<kbd>F</kbd>)</strong></td>'
            f'<td>{round(fs["hp"] * 1.8)} + Mega Shield</td>'
            f'<td>{fs["spd"] + m["spd_bonus"]} <small>(+{m["spd_bonus"]})</small></td>'
            f'<td>{round(fs["atk"] + m["atk_bonus"], 2)}× <small>(+{m["atk_bonus"]})</small></td>'
            f'<td>{round(fs["def"] + m["def_bonus"], 2)}× <small>(+{m["def_bonus"]})</small></td></tr>'
        )

    loadout_slots = ''.join(
        f'<div class="pa-slot"><div class="pa-slot-k">{escape(k)}</div><div class="pa-slot-v">{escape(v)}</div><div class="pa-slot-n">{escape(n)}</div></div>'
        for k, v, n in cfg['slots']
    )

    action_strip = render_action_strip(cfg['actions'], aria_label=f'{p["name"]} quick actions')

    media_cards = ''.join(
        f'<div class="pa-media-card"><img src="/assets/pokearena-2d/{stem}-800.webp" srcset="/assets/pokearena-2d/{stem}-800.webp 800w, /assets/pokearena-2d/{stem}-1280.webp 1280w" sizes="(max-width:740px) calc(100vw - 56px), 520px" width="1280" height="800" loading="lazy" alt="{escape(alt)}"><h3>{escape(head)}</h3><p>{escape(desc)}</p></div>'
        for stem, alt, head, desc in cfg['media_cards']
    )

    rotation_html = ''.join(f'<li><strong>{escape(title)}:</strong> {body}</li>' for title, body in cfg['rotation'])
    alt_rows = ''.join(f'<tr><td><strong>{escape(a)}</strong></td><td>{escape(b)}</td><td>{escape(c)}</td></tr>' for a, b, c in cfg['alternatives'])
    mistakes_html = ''.join(f'<li>{m}</li>' for m in cfg['mistakes'])
    faq_html = render_faq(cfg['faq'])

    active_moves = p['mega']['moves'] if p['mega'] else p['final_moves']
    moves_heading = f'{p["mega"]["name"]} Final Moveset ({VERSION})' if p['mega'] else f'{p["name"]} Power Up 2 Moveset ({VERSION})'

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / <a href="/pokearena-2d/pokemon-list/">Pokémon</a> / {escape(p["name"])}</p><h1>{escape(cfg["h1"])}</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} · #{escape(p["dex"])} · {escape(p["role"])} · {" / ".join(p["types"])}</p><p class="lead">{escape(cfg["lead"])}</p></div>{hero_shot(cfg["hero_stem"], cfg["hero_alt"])}</div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section class="pa-loadout" aria-label="Recommended build loadout">
  <div class="pa-loadout-head">
    <span class="pa-loadout-title">{escape(cfg["loadout_title"])}</span>
    <span class="pa-pill">{escape(cfg["loadout_pill"])}</span>
  </div>
  <div class="pa-loadout-grid">{loadout_slots}</div>
  <p class="pa-loadout-summary">{cfg["loadout_summary"]} <a href="{escape(cfg["planner_href"])}"><strong>Open this exact build in the Team Builder →</strong></a></p>
  {action_strip}
</section>

<nav class="pa-toc" aria-label="On this page" style="margin-bottom:20px;">
  <a href="#unlock">How to Unlock</a>
  <a href="#stats">Stage Scaling &amp; Moveset</a>
  <a href="#showcase">In-Game Kit &amp; Forms</a>
  <a href="#rotation">Combat Rotation</a>
  <a href="#alternatives">Matchups &amp; Swaps</a>
  <a href="#mistakes">Mistakes</a>
  <a href="#faq">FAQ</a>
</nav>

<section id="unlock"><h2>How to unlock {escape(p["name"])} ({VERSION})</h2>
{cfg["unlock_html"]}</section>

<section id="stats" class="pa-wide"><h2>{escape(p["name"])} Stage Scaling &amp; {escape(moves_heading)}</h2>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Stage / Form</th><th>In-Game HP (1.8×)</th><th>Speed</th><th>Attack</th><th>Defense</th></tr></thead><tbody>{''.join(stage_rows)}</tbody></table></div>
<h3>{escape(moves_heading)}</h3>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Key</th><th>Move</th><th>Type</th><th>Base Damage</th><th>Energy Cost</th><th>Cooldown</th></tr></thead><tbody>{fmt_move_rows(active_moves)}</tbody></table></div></section>

<section id="showcase" class="pa-wide"><h2>In-game Pokédex &amp; form verification ({VERSION})</h2>
<div class="pa-media-grid">{media_cards}</div></section>

<section id="rotation"><h2>Stage-by-stage combat rotation</h2>
<ol class="steps">{rotation_html}</ol></section>

<section id="alternatives" class="pa-wide"><h2>Best Tower items, squad pairings &amp; alternatives</h2>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Scenario / Slot</th><th>Recommended Pick</th><th>Why It Works</th></tr></thead><tbody>{alt_rows}</tbody></table></div></section>

<section id="mistakes"><h2>Common {escape(p["name"])} mistakes to avoid</h2>
<ul>{mistakes_html}</ul></section>

{faq_html}
{render_related(cfg['related'])}
</article></div>'''

    html = shell(
        title=cfg['title'],
        description=cfg['description'],
        route=route,
        og_image=f'/assets/pokearena-2d/{cfg["hero_stem"]}-1280.webp',
        og_desc=cfg['description'],
        nav_html=nav,
        main_html=main_html,
        body_format='build',
    )
    target = ROOT / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_all_entities(manifest, data):
    entities = [
        {
            'id': 'arceus',
            'route': '/pokearena-2d/arceus/',
            'title': f'Arceus Guide in Poké Arena 2D ({VERSION}): Unlock, Co-op Boss & Best Tower Build',
            'h1': f'Arceus Guide in Poké Arena 2D: Boss Unlock, Moveset & Best Build',
            'description': f'How to unlock Arceus (plus Golden & Dark skins) in Poké Arena 2D {VERSION}: 3★ Co-op Boss strategy, 24-hit Judgment + 30% Recover stats, and Immortal Tower 3-item build.',
            'lead': 'Unlock Arceus in the 3★ Co-op Boss Challenge, master its 2-charge Extreme Speed and missing-HP Recover sustain, and run the strongest Immortal Tower build in V1.12.0.',
            'hero_stem': 'arceus-pokedex-v112',
            'hero_alt': 'Poké Arena 2D V1.12.0 Pokédex entry for Arceus showing Hybrid role, 149 HP, Dragon Claw, Dragon Pulse, Extreme Speed and Recover',
            'loadout_title': 'Arceus Immortal Tower & Co-op Carry (V1.12.0)',
            'loadout_pill': 'S-Tier Tower · Hybrid · 180 Peak HP',
            'slots': [
                ('Unlock Route', '3★ Arceus Boss Challenge', 'Solo or Online Co-op; unlocks Golden & Dark Arceus skins'),
                ('Core Sustain', 'Recover (Q) + Big Root', 'Heals 30% missing HP (40 energy, 12s CD), boosted +30% by Big Root'),
                ('Win Condition', 'Judgment (E) + 80 Surge', '24 homing strikes at Power Up 2 (7.2 dmg each) with 1.3× Surge'),
                ('Best 3 Tower Items', 'Shell Bell + Big Root + Focus Sash', '8% lifesteal + 30% heal boost + 1-HP K.O. safety net'),
            ],
            'loadout_summary': 'Arceus skips Mega Evolution in favor of raw 180 in-game HP, dual-charge Extreme Speed mobility, and an unkillable Recover loop that dominates deep Infinite Tower floors and Gigantamax Raids.',
            'planner_href': '/pokearena-2d/team-builder/?preset=arceus-tower',
            'actions': [
                ('Load Arceus Tower Build in Calculator →', '/pokearena-2d/team-builder/?preset=arceus-tower', True),
                ('Compare Arceus vs Mega Mewtwo Y', '/pokearena-2d/team-builder/?p1=arceus&p2=mewtwo&mega=1', False),
                ('Compare Arceus vs Mega Rayquaza', '/pokearena-2d/team-builder/?p1=arceus&p2=rayquaza&mega=1', False),
                ('All Boss Challenges & Raids', '/pokearena-2d/boss-challenges/#arceus', False),
                ('Filter Hybrid Fighters', '/pokearena-2d/pokemon-list/?role=hybrid', False),
                ('V1.12.0 Tier List', '/pokearena-2d/tier-list/', False),
            ],
            'unlock_html': '<p>Arceus is not in the standard 7 League zones. To unlock it, open <strong>Play → League → Challenges</strong> (or join an Online Co-op room) and defeat the <strong>3★ Arceus Boss Challenge</strong>:</p><ol class="steps"><li><strong>Clear 1★ to unlock base Arceus.</strong> Bring a high-mobility fighter with projectile wipe (Mega Charizard X, Mega Rayquaza, or Mega Lucario) so you can dodge Dragon Pulse beams and Judgment skyfalls.</li><li><strong>Save dashes for Judgment.</strong> Arceus’s Ultimate drops 20–24 tracking strikes across a wide radius—use 0.25s dash invulnerability laterally rather than running backward in a straight line.</li><li><strong>Farm 2★ and 3★ in Online Co-op for Golden &amp; Dark skins.</strong> Splitting boss aggro across teammates gives safe windows to punish Arceus right after its 12s Recover cooldown.</li></ol>',
            'media_cards': [
                ('arceus-pokedex-v112', 'Poké Arena 2D V1.12.0 Base Arceus Pokédex screen showing 149 HP, 131 Speed and four base moves', 'Base Stage & 2-Charge Extreme Speed', 'Even at Stage 1, Arceus starts with 149 in-game HP, projectile-cutting Dragon Claw (Combo x3), and two 4s Extreme Speed charges.'),
                ('arceus-powerup2-v112', 'Poké Arena 2D V1.12.0 Arceus Power Up 2 Pokédex screen showing 180 HP, 1.04 Attack and upgraded Dragon Claw and Dragon Pulse', 'Power Up 2 Scaling (180 HP / 24-Hit Ult)', 'Power Up 2 jumps Arceus to 180 HP, 1.04× ATK, 9-dmg Dragon Claw, 17-dmg Dragon Pulse, and 24-strike Judgment.'),
            ],
            'rotation': [
                ('Early Match (Base Stage)', 'Use Dragon Claw (0.55s CD, cuts enemy shots) to win mid-close trades and farm EXP fast. Save one Extreme Speed charge exclusively to dodge Ultimates.'),
                ('Power Up 1 → 2 Spike', 'Wait until you drop to 40–50% HP before pressing <kbd>F</kbd> so the 30% evolution heal plus a 30%-missing-HP Recover resets your bar to nearly full.'),
                ('80+ Energy Surge Judgment', 'Bank energy past 80 (1.3× Surge multiplier) before firing Dragon Pulse (17 base dmg + pushback) into Judgment (24 tracking strikes) to melt bosses or cornered Ranked opponents.'),
            ],
            'alternatives': [
                ('Tower Burst Swap', 'Choice Band + Shell Bell + Focus Sash', 'Trades Big Root healing for +30% ATK when speed-clearing lower floors or 2× Raid break windows.'),
                ('Missing Focus Sash', 'Sitrus Berry (30% heal under 35% HP)', 'Combos directly with Big Root (+30% healing) for a massive emergency burst heal.'),
                ('Draft 3v3 Teammates', 'Mega Mewtwo Y (Ranged) + Mega Lucario (Physical)', 'Gives full 3-role Draft coverage; Arceus absorbs tough matchups and anchors late rounds.'),
            ],
            'mistakes': [
                '<strong>Casting Recover at 80% HP:</strong> Recover scales off <em>missing</em> HP (30% of missing health) and costs 40 energy on a 12s cooldown—wait until below 45% HP.',
                '<strong>Spending both Extreme Speed charges to engage:</strong> Without a spare charge, you lose your instant escape against Mega Mewtwo Y Psybeam or Primal Groudon Earthquake.',
                '<strong>Over-stacking healing items past Tower caps:</strong> Keep regen ≤ 1.2%/s and lifesteal ≤ 15% (one Shell Bell + Big Root + Focus Sash hits the sweet spot without waste).',
            ],
            'faq': [
                ('Does Arceus have a Mega Evolution in Poké Arena 2D V1.12.0?', 'No. Arceus evolves through Power Up 1 and Power Up 2 (reaching 180 in-game HP, 1.04× ATK, and 24-hit Judgment) rather than using a Mega tab.'),
                ('How do you unlock Golden Arceus and Dark Arceus?', 'Beat the 3★ Arceus Boss Challenge tiers under <strong>Play → League → Challenges</strong> (Solo or Online Co-op) to unlock base Arceus, Golden Arceus, and Dark Arceus.'),
                ('Is Arceus good for 1v1 Ranked and Infinite Tower?', 'Yes—Arceus is S-Tier in Infinite Tower V2 and Gigantamax Raids thanks to Recover + 2-charge Extreme Speed, and A/S-Tier in Ranked as a high-HP Hybrid anchor.'),
            ],
            'related': [
                ('Mewtwo & Mega Mewtwo Y Guide', 'Compare Arceus’s sustain against Mega Mewtwo Y’s Psystrike ranged burst.', '/pokearena-2d/mewtwo/'),
                ('Rayquaza & Mega Rayquaza Guide', 'Another 3★ Co-op Boss carry with Dragon Dance + Twister combos.', '/pokearena-2d/rayquaza/'),
                ('Boss Challenges & Tower Items', 'All 15 Infinite Tower V2 held items and 4 weekly Gigantamax Raids.', '/pokearena-2d/boss-challenges/'),
                ('Team Builder & 1v1 Compare', 'Simulate Arceus vs any of the other 80 fighters with custom Tower items.', '/pokearena-2d/team-builder/?preset=arceus-tower'),
            ],
        },
        {
            'id': 'mewtwo',
            'route': '/pokearena-2d/mewtwo/',
            'title': f'Mewtwo & Mega Mewtwo Y Guide in Poké Arena 2D ({VERSION}): Unlock, Moves & Build',
            'h1': 'Mewtwo & Mega Mewtwo Y Guide in Poké Arena 2D: Unlock, Moveset & Best Build',
            'description': f'Complete Poké Arena 2D {VERSION} Mewtwo & Mega Mewtwo Y guide: Cerulean Cave & Hell League unlock, Psystrike 14-orb Mega upgrade, Barrier/Psywave combos, and 1v1 calculator presets.',
            'lead': 'Unlock Mewtwo in Cerulean Cave, trigger Mega Mewtwo Y with F for 14-orb Psystrike and +8 Speed, and dominate Ranked 1v1 with Barrier + Psywave spacing.',
            'hero_stem': 'mewtwo-mega-v112',
            'hero_alt': 'Poké Arena 2D V1.12.0 Pokédex screen showing Mega Mewtwo Y stats, Psystrike, Barrier and Psywave',
            'loadout_title': 'Mega Mewtwo Y Psystrike Zoning Carry (V1.12.0)',
            'loadout_pill': 'S-Tier 1v1 · Ranged · Mega Y (+0.10 ATK / +8 SPD)',
            'slots': [
                ('Unlock Route', 'Cerulean Cave (League Zone 6)', 'Beat Mewtwo in Cerulean Cave; Golden Mewtwo sits in Hell League'),
                ('Mega Upgrade (F)', 'Mega Mewtwo Y', '+0.10 ATK, +0.04 DEF, +8 SPD (136 total), replaces RMB with 14-orb Psystrike'),
                ('Signature Control', 'Barrier (Space) + Psywave (Q)', 'Barrier blocks every hit/shot & boosts speed; 3 Psywave rings root targets'),
                ('Best 3 Tower Items', 'Quick Claw + Metronome + Focus Sash', '-15% CDs + 30% faster 38.5-dmg Psybeam Ult + 1-HP safety net'),
            ],
            'loadout_summary': 'Mega Mewtwo Y pairs the safest defensive disengage in the game (Barrier blocks all hits and boosts movement speed) with a homing Psywave root that guarantees full 14-orb Psystrike and Psybeam Ultimate connections.',
            'planner_href': '/pokearena-2d/team-builder/?preset=mewtwo-mega',
            'actions': [
                ('Load Mega Mewtwo Y Build in Calculator →', '/pokearena-2d/team-builder/?preset=mewtwo-mega', True),
                ('Compare Mega Mewtwo Y vs Arceus', '/pokearena-2d/team-builder/?p1=mewtwo&p2=arceus&mega=1', False),
                ('Compare Mega Mewtwo Y vs Mega Darkrai', '/pokearena-2d/team-builder/?p1=mewtwo&p2=darkrai&mega=1', False),
                ('All 14 Mega & Primal Forms', '/pokearena-2d/mega-evolution/#mega-table', False),
                ('Filter Psychic Fighters', '/pokearena-2d/pokemon-list/?type=psychic', False),
                ('V1.12.0 Tier List', '/pokearena-2d/tier-list/', False),
            ],
            'unlock_html': '<p>Mewtwo unlocks through single-player <strong>League</strong> progression—no Co-op queue required:</p><ol class="steps"><li><strong>Reach Zone 6: Cerulean Cave.</strong> Clear Viridian Forest, Mt. Moon, Seafoam Islands, Cinnabar Volcano, and Hall of Legends to open Cerulean Cave (5 bosses: Mewtwo, Deoxys, Unown, returning Jirachi, and Tinkaton Boss).</li><li><strong>Defeat Mewtwo in Cerulean Cave.</strong> Stay outside melee Focus Punch range, bait out its 11s Barrier bubble, and punish immediately after the bubble pops.</li><li><strong>Challenge Hell League for Golden Mewtwo.</strong> Once Cerulean Cave is cleared, Zone 7 (Hell League) includes Golden Mewtwo among its 10 endgame variant bosses.</li></ol>',
            'media_cards': [
                ('mewtwo-pokedex-v112', 'Poké Arena 2D V1.12.0 Base Mewtwo Pokédex panel showing Confusion, Focus Punch, Barrier and Psywave', 'Base Kit: Confusion, Barrier & Psywave', 'Landing three Confusion orbs in a row confuses the opponent, while Psywave fires 5 homing rings that slow on 1–2 hits and root on 3.'),
                ('mewtwo-mega-v112', 'Poké Arena 2D V1.12.0 Mega Mewtwo Y Pokédex panel showing Psystrike and upgraded Psychic range', 'Mega Mewtwo Y: Psystrike 14-Orb Burst', 'Pressing F at maxed Power Up 2 upgrades Confusion to 240 range, swaps RMB to 14-orb Psystrike, and pushes Speed to 136.'),
            ],
            'rotation': [
                ('Poke & Confusion Stack (Base)', 'Maintain 180–215px distance so Ranged Confusion avoids close-range 0.78× point-blank falloff while stacking 3-hit confusion and building match EXP safely.'),
                ('Barrier Bait & Psywave Root', 'Pop Barrier (Space) when dive fighters like Mega Lucario dash in—do not attack prematurely so you keep the speed boost, reposition, then fire Psywave (Q) to lock them in place.'),
                ('Mega Mewtwo Y Finisher', 'Trigger Mega Mewtwo Y (<kbd>F</kbd>) for the 2.4s Mega shield and +8 SPD, root with Psywave, then fire <strong>Psystrike (14 × 6 base dmg)</strong> directly into your 38.5-dmg × 8 pulse Psybeam Ultimate.'),
            ],
            'alternatives': [
                ('Glass-Cannon Raid DPS', 'Choice Band + Metronome + Focus Sash', 'Maximizes Psystrike and Psybeam Ultimate output during 5-second 2× Gigantamax Raid break windows.'),
                ('Anti-Dive Survival', 'Shell Bell + Quick Claw + Focus Sash', 'Adds 8% lifesteal off multi-orb Psystrike hits so dive fighters cannot burst you down.'),
                ('Draft 3v3 Core', 'Mega Mewtwo Y + Mega Lucario + Primal Groudon', 'Covers Ranged, Hybrid, and Physical slots with three Mega/Primal win conditions.'),
            ],
            'mistakes': [
                '<strong>Attacking right after casting Barrier:</strong> Attacking immediately pops your psychic bubble—use the invulnerability and speed boost to escape corner pressure first.',
                '<strong>Fighting inside 60px point-blank range:</strong> Ranged projectiles take a 0.78× close-range penalty (<code>quemarropa</code>); always kite at mid-long range.',
                '<strong>Using Mega Mewtwo Y too early at full HP:</strong> Triggering Mega below 20% HP doubles the Mega shield from 20% to 40% for 2.4s, turning lost 1v1 rounds around.',
            ],
            'faq': [
                ('How do you unlock Mewtwo in Poké Arena 2D?', 'Defeat Mewtwo inside <strong>League Zone 6: Cerulean Cave</strong> under <em>Play → League → League</em>.'),
                ('What changes when Mewtwo transforms into Mega Mewtwo Y?', 'Mega Mewtwo Y gains <strong>+0.10 ATK, +0.04 DEF, +8 SPD</strong> (136 SPD total), longer Confusion range (240px), a 2.4s Mega shield, and replaces Focus Punch with <strong>Psystrike</strong> (14 psychic projectiles).'),
                ('Which Tower items work best on Mega Mewtwo Y?', '<strong>Quick Claw (-15% CDs)</strong>, <strong>Metronome (+30% Ult charge)</strong>, and <strong>Focus Sash</strong> maximize Psywave uptime and beam bursts while preventing one-shot K.O.s.'),
            ],
            'related': [
                ('Arceus Unlock & Tower Build', 'Compare Mewtwo’s burst against Arceus’s 180-HP Recover sustain.', '/pokearena-2d/arceus/'),
                ('Rayquaza & Mega Rayquaza Guide', 'Full Dragon Dance + Twister + Mega Rayquaza moveset and Boss unlock.', '/pokearena-2d/rayquaza/'),
                ('All 14 Mega & Primal Forms', 'See how Mega Mewtwo Y’s stat bonuses compare to all other 13 Megas.', '/pokearena-2d/mega-evolution/'),
                ('Team Builder & 1v1 Compare', 'Test Mega Mewtwo Y against any rival with 80+ Energy Surge.', '/pokearena-2d/team-builder/?preset=mewtwo-mega'),
            ],
        },
        {
            'id': 'rayquaza',
            'route': '/pokearena-2d/rayquaza/',
            'title': f'Rayquaza & Mega Rayquaza Guide in Poké Arena 2D ({VERSION}): Boss Unlock & Build',
            'h1': 'Rayquaza & Mega Rayquaza Guide in Poké Arena 2D: Boss Unlock, Combos & Build',
            'description': f'How to unlock Rayquaza & Golden/Dark skins in Poké Arena 2D {VERSION}: 3★ Co-op Boss guide, Dragon Dance + Twister + Extreme Speed crit combo, and Mega Rayquaza build.',
            'lead': 'Clear the 3★ Rayquaza Co-op Boss Challenge, master the hidden Twister + Extreme Speed critical dash synergy, and unleash Mega Rayquaza (+0.14 ATK / +8 SPD) in Ranked and Raids.',
            'hero_stem': 'rayquaza-mega-v112',
            'hero_alt': 'Poké Arena 2D V1.12.0 Pokédex screen for Mega Rayquaza showing Dragon/Flying stats, Twister, Extreme Speed and Dragon Dance',
            'loadout_title': 'Mega Rayquaza Dragon Dance Burst Carry (V1.12.0)',
            'loadout_pill': 'S-Tier Boss & 3v3 · Hybrid · Mega (+0.14 ATK / +8 SPD)',
            'slots': [
                ('Unlock Route', '3★ Rayquaza Boss Challenge', 'Solo or Online Co-op; unlocks Rayquaza + Golden & Dark skins'),
                ('Mega Upgrade (F)', 'Mega Rayquaza', '+0.14 ATK, +0.04 DEF, +8 SPD (144 total); swaps kit to Dragon Breath, Hurricane, Dragon Ascent & Dragon Tail'),
                ('Core Synergy', 'Dragon Dance → Twister → Dash', 'Dragon Dance upgrades Twister into twin tornadoes; dashing through gives a free charge & crit Claw'),
                ('Best 3 Tower Items', 'Choice Band + Shell Bell + Focus Sash', '+30% burst damage with 8% lifesteal and Focus Sash safety'),
            ],
            'loadout_summary': 'Rayquaza rewards mechanical mastery more than any other Hybrid fighter: stacking Dragon Dance upgrades Twister three times (faster → stronger → twin), and Extreme Speeding through your own Twister refunds a dash charge and empowers a critical Dragon Claw.',
            'planner_href': '/pokearena-2d/team-builder/?preset=rayquaza-mega',
            'actions': [
                ('Load Mega Rayquaza Build in Calculator →', '/pokearena-2d/team-builder/?preset=rayquaza-mega', True),
                ('Compare Mega Rayquaza vs Primal Groudon', '/pokearena-2d/team-builder/?p1=rayquaza&p2=groudon&mega=1', False),
                ('Compare Mega Rayquaza vs Arceus', '/pokearena-2d/team-builder/?p1=rayquaza&p2=arceus&mega=1', False),
                ('All Boss Challenges & Raids', '/pokearena-2d/boss-challenges/#rayquaza', False),
                ('All 14 Mega & Primal Forms', '/pokearena-2d/mega-evolution/', False),
                ('V1.12.0 Tier List', '/pokearena-2d/tier-list/', False),
            ],
            'unlock_html': '<p>Like Arceus, Rayquaza unlocks via <strong>Boss Challenges</strong> rather than standard League zones:</p><ol class="steps"><li><strong>Open Play → League → Challenges → Rayquaza (3★).</strong> Queue Solo or with teammates in Online Co-op.</li><li><strong>Respect its Twister zone.</strong> Rayquaza steers its draconic tornado to pull you in and wipe projectiles—dash perpendicular to the tornado rather than firing linear beams into it.</li><li><strong>Clear higher star tiers for Golden &amp; Dark Rayquaza.</strong> Completing all three stars unlocks base Rayquaza plus both prestige skins permanently.</li></ol>',
            'media_cards': [
                ('rayquaza-pokedex-v112', 'Poké Arena 2D V1.12.0 Rayquaza Pokédex readout showing Dragon Claw, Twister, Extreme Speed and Dragon Dance synergy text', 'Hidden Kit Synergy: Twister + Extreme Speed', 'Dashing through your own steered Twister grants a longer dash, refunds an Extreme Speed charge, and primes a critical Dragon Claw.'),
                ('rayquaza-mega-v112', 'Poké Arena 2D V1.12.0 Mega Rayquaza Pokédex panel showing 166 HP, 144 Speed, 1.3 Attack, Dragon Breath, Hurricane, Dragon Ascent and Dragon Tail', 'Mega Rayquaza: Hurricane & Dragon Ascent', 'Triggering Mega Rayquaza with F boosts speed to 144, Attack to 1.3×, and replaces its kit with 20-dmg Hurricane, diagonal-dive Dragon Ascent (Stun), and knockback Dragon Tail (Stun).'),
            ],
            'rotation': [
                ('Stack Dragon Dance Early (Q)', 'Weave Dragon Dance on cooldown during neutral spacing—each stack boosts basic attack speed, damage, and speed, while removing heat buildup at max stacks and upgrading Twister up to Twin Tornadoes.'),
                ('Steer Twister Into Crit Dash', 'Cast Twister (RMB, 30 energy, 7s CD) to erase enemy projectiles and pull your rival inward, then Extreme Speed (Space) <em>through</em> the tornado for the refunded dash charge and critical Dragon Claw hit.'),
                ('Mega Rayquaza Finish', 'Press <kbd>F</kbd> at maxed Power Up 2 to activate Mega Rayquaza’s shield and 144 Speed, stun with Dragon Ascent (Space) or Dragon Tail (Q), keep 80+ Energy Surge active, and finish with <strong>Hyper Beam (42 × 8 pulses)</strong> during a Raid 2× break or Ranked corner trap.'),
            ],
            'alternatives': [
                ('Co-op Raid Speedrun', 'Choice Band + Life Orb + Focus Sash', 'Maximum 2× Raid burst damage during Lapras, Snorlax, Alcremie, and Grimmsnarl break windows.'),
                ('High-Floor Tower Sustain', 'Shell Bell + Big Root + Focus Sash', 'Converts Twin Twister and crit Dragon Claw hits into steady healing on deep Tower floors.'),
                ('Weather Trio Draft 3v3', 'Mega Rayquaza + Primal Groudon + Primal Kyogre', 'Triple-legendary Mega/Primal squad covering Physical, Hybrid, and Ranged roles.'),
            ],
            'mistakes': [
                '<strong>Ignoring Dragon Dance stacks:</strong> Playing Rayquaza without stacking Q leaves Twister in its weak Stage 1 state and forfeits the no-heat overdrive bonus.',
                '<strong>Dashing around Twister instead of through it:</strong> Passing through your own tornado is what refunds an Extreme Speed charge and triggers the critical Dragon Claw.',
                '<strong>Forgetting Twister erases projectiles:</strong> Use Twister defensively against Mega Mewtwo Y Psystrike or Primal Kyogre beams before diving in.',
            ],
            'faq': [
                ('How do you unlock Rayquaza in Poké Arena 2D?', 'Defeat the <strong>3★ Rayquaza Boss Challenge</strong> under <em>Play → League → Challenges</em> (Solo or Online Co-op) to unlock Rayquaza plus Golden and Dark Rayquaza skins.'),
                ('How do you trigger Mega Rayquaza?', 'Reach Rayquaza’s Power Up 2 stage in a match, fill the evolution EXP bar one more time, and press <strong>F</strong> (Gamepad Y/△) to transform into Mega Rayquaza (+0.14 ATK, +0.04 DEF, +8 SPD).'),
                ('What is Rayquaza’s strongest combo in V1.12.0?', 'Stack <strong>Dragon Dance (Q)</strong> to upgrade Twister, steer <strong>Twister (RMB)</strong> onto the opponent, then <strong>Extreme Speed (Space)</strong> through your tornado to refund the dash and land a critical <strong>Dragon Claw (LMB)</strong>.'),
            ],
            'related': [
                ('Arceus 3★ Boss & Tower Build', 'Pair Rayquaza with Arceus for unstoppable Co-op Boss and Tower clears.', '/pokearena-2d/arceus/'),
                ('Mewtwo & Mega Mewtwo Y Guide', 'Ranged Psychic counterpart with Psystrike and Barrier spacing.', '/pokearena-2d/mewtwo/'),
                ('Boss Challenges & Gigantamax Raids', 'All 4 weekly Gigantamax 2× break mechanics and 15 Tower items.', '/pokearena-2d/boss-challenges/'),
                ('Team Builder & 1v1 Compare', 'Load the Weather Trio or Mega Rayquaza preset with shareable URLs.', '/pokearena-2d/team-builder/?preset=rayquaza-mega'),
            ],
        },
    ]
    for cfg in entities:
        build_entity_page(manifest, data, cfg)


def build():
    manifest = json.loads((ROOT / 'data/pokearena-2d-pages.json').read_text(encoding='utf-8'))
    data = json.loads((ROOT / 'data/pokearena-2d-roster.json').read_text(encoding='utf-8'))
    build_home(manifest, data)
    build_pokemon_list(manifest, data)
    build_team_builder(manifest, data)
    build_tier_list(manifest, data)
    build_mega_evolution(manifest, data)
    build_codes(manifest, data)
    build_boss_challenges(manifest, data)
    build_mobile_download(manifest, data)
    build_all_entities(manifest, data)

    target = ROOT / 'privacy-policy.html'
    html = target.read_text(encoding='utf-8')
    if 'id="pokearena-2d"' not in html:
        html = html.replace('</body>', '<h2 id="pokearena-2d">Poké Arena 2D external game links</h2><p>Updated 1 January 2027. The guide links to pokearena2d.com in a new tab. Its publisher prohibits remote embedding, so this page does not load its game client or provide an account or save service. Our interactive Team Builder and filter tools encode selections strictly in URL query parameters with zero browser storage. Opening an external link connects you to that destination and its own services and storage. Our screenshots are local files. The guide inherits this site\'s existing NitroPay and site-wide analytics integrations described above.</p></body>', 1)
        write_html(target, html, encoding='utf-8')
    print(f'Built Poké Arena 2D {VERSION} (11 pages: home, pokemon-list, team-builder, tier-list, mega-evolution, codes, boss-challenges, mobile-download, arceus, mewtwo, rayquaza).')


if __name__ == '__main__':
    build()
