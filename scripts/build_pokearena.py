NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""Original-host launch guide and companion reference pages for Poké Arena 2D."""
import json
from html import escape
from pathlib import Path

from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/pokearena-2d/'
GAME = 'https://www.pokearena2d.com/'
UPDATED_SHORT = '7 Dec 2026'
VERSION = 'V1.3.0'
SHOT_DATE = '4 Dec 2026'
SHOT_VERSION = 'V1.1.4'


def render_nav(manifest, active_href=''):
    parts = []
    for item in manifest['nav_extra']:
        href = item['href']
        aria = ' aria-current="page"' if href == active_href else ''
        parts.append(f'<a href="{escape(href)}"{aria}>{escape(item["label"])}</a>')
    return ''.join(parts)


def shell(title, description, route, og_image, og_desc, nav_html, main_html, body_format='guide'):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<link rel="canonical" href="https://megabonk.org{route}"><meta property="og:type" content="website"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(og_desc)}"><meta property="og:url" content="https://megabonk.org{route}"><meta property="og:image" content="https://megabonk.org{og_image}">
<link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/pokearena-2d/theme.css"><link rel="stylesheet" href="/assets/pokearena-2d/hub.css">
{NITRO_ADS}</head>
<body data-v320="1" data-format="{escape(body_format)}" class="guide-layout pa-guide"><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="/"><span>Megabonk.org<small>Game guides</small></span></a><nav class="desktop-nav" aria-label="Main navigation">{nav_html}</nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav_html}</nav></details></div></header>
<main id="main">{main_html}</main><footer class="footer"><div class="wrap footer-grid"><div><strong>Megabonk.org</strong><p>Independent fan guide by Megabonk.org. Poké Arena 2D is operated by pokearena2d.com and is unaffiliated with Nintendo, GAME FREAK, or The Pokémon Company.</p><a href="/#more-games">More games &amp; guides →</a></div><nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy-policy#pokearena-2d">Privacy</a></nav></div></footer></body></html>'''


def build_home(manifest, roster_data):
    nav = render_nav(manifest, active_href=ROUTE)
    starters = ', '.join(roster_data['starters'])
    total = roster_data['roster_count']
    megas = [p for p in roster_data['roster'] if p['mega']]
    mega_names = ', '.join(p['mega']['name'] for p in megas[:6])

    main_html = f'''<header class="pa-hero" id="guide"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="eyebrow">First match guide</p><h1>Poké Arena 2D</h1><p class="pa-updated">Updated {UPDATED_SHORT} · {VERSION} · {total} Pokémon lines</p><p class="lead">Pick a starter, learn real-time moves and mid-fight Mega Evolution, and jump into League, Local Training, or Online Ranked duels.</p><ul class="pa-tags" aria-label="Game type"><li>Real-time duels</li><li>Browser &amp; PWA</li><li>{total} Pokémon</li></ul><div id="play"><a class="pa-launch" href="{GAME}" target="_blank" rel="noopener noreferrer">Play on pokearena2d.com ↗</a><a class="pa-secondary" href="#start">First match setup ↓</a></div><p class="pa-caption">Opens the original browser game in a new tab.</p></div><figure class="menu-shot"><img src="/assets/pokearena-2d/menu-v114-1280.webp" srcset="/assets/pokearena-2d/menu-v114-800.webp 800w, /assets/pokearena-2d/menu-v114-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 650px" width="1280" height="800" alt="Poké Arena 2D V1.1.4 title screen with Play, Customize, Pokédex, Leaderboards, Tutorial, Settings and Get the app"><figcaption>Title menu <span>{SHOT_VERSION} · {SHOT_DATE}</span></figcaption></figure></div></header>
<div class="wrap"><article class="pa-notes">
<section id="guides"><h2>Quick links</h2><div class="pa-cards"><a class="pa-card" href="/pokearena-2d/pokemon-list/"><strong>All {total} Pokémon &amp; Mega Evolutions</strong><span>Full {VERSION} stats, all {len(megas)} Mega/Primal forms (F key), and every League &amp; Boss unlock.</span></a><a class="pa-card" href="/pokearena-2d/mobile-download/"><strong>Mobile, Android, iOS &amp; Steam Deck</strong><span>How to install via Get the app (no APK needed), landscape touch controls, and Empress APK distinction.</span></a><a class="pa-card" href="#controls"><strong>Battle Controls &amp; Mega Key</strong><span>Keyboard, mouse, local 2-player, and gamepad inputs including F (Evolve/Mega) and R (Switch).</span></a><a class="pa-card" href="#codes"><strong>Gift Codes &amp; Online Modes</strong><span>Where to redeem Gift Codes, new-account Gacha tickets, Ranked Season 4, and Co-op Boss Challenges.</span></a></div></section>

<section id="start"><h2>Set up your first match ({VERSION})</h2><p>Every new save starts with <strong>4 unlocked Pokémon</strong> ({escape(starters)}). From the title menu, choose <strong>Play</strong> to access four core entries: <strong>League</strong> (progression &amp; Infinite Tower), <strong>Online</strong> (Ranked &amp; rooms), <strong>Local</strong> (VS CPU, 2 players, Training, Draft 3 vs 3), and <strong>Arena</strong>.</p><ol class="steps"><li><strong>Open Practice first.</strong> Select <strong>Play → Local → Training</strong> (or run <strong>Tutorial</strong> on the main menu for the guided V1.1.3 rookie fight).</li><li><strong>Pick your fighter and arena.</strong> Choose one of your unlocked Pokémon for Player 1, filter by <em>Physical</em>, <em>Hybrid</em>, or <em>Ranged</em>, and pick Stadium, Neon, Crater, or Ruins.</li><li><strong>Test combos and evolution.</strong> Check the five moves on your fighter panel, build EXP by dealing damage, and press <kbd>F</kbd> when full to evolve mid-fight.</li><li><strong>Unlock the rest in League.</strong> Defeat opponents across Viridian Forest, Mt. Moon, Seafoam Islands, Cinnabar Volcano, Hall of Legends, Cerulean Cave, and Challenges to unlock all {total} lines. See the <a href="/pokearena-2d/pokemon-list/#unlocks">complete League unlock table</a>.</li></ol></section>

<section id="controls"><h2>Battle controls</h2><p>Default controls in {VERSION} cover keyboard + mouse, local 2-player keyboard, and controllers (check <strong>Settings → Controls</strong> in-game to rebind).</p><dl class="keymap"><div><dt>Move and aim</dt><dd><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> + mouse</dd></div><div><dt>Basic &amp; special attacks</dt><dd><kbd>LMB</kbd> <kbd>RMB</kbd> <kbd>Space</kbd> <kbd>Q</kbd> <kbd>E</kbd> (Ult)</dd></div><div><dt>Evolve / Mega Evolve</dt><dd><kbd>F</kbd> (Gamepad <kbd>Y</kbd>/<kbd>△</kbd> · P2 <kbd>Numpad+</kbd>)</dd></div><div><dt>Switch (Draft 3v3) &amp; Emote</dt><dd><kbd>R</kbd> switch · <kbd>G</kbd> emote</dd></div><div><dt>Pause</dt><dd><kbd>P</kbd></dd></div></dl><p>For phones and tablets, rotate to landscape and use on-screen touch buttons or connect a controller. In {VERSION}, open <strong>Settings → Gameplay</strong> to toggle optional mouse-aimed dashing. See our <a href="/pokearena-2d/mobile-download/">Mobile &amp; App install guide</a> for Android, iPhone, and Steam Deck setup.</p></section>

<section id="online"><h2>Online modes, Ranked &amp; Mega Evolution</h2><p>Since launching out of Alpha into <strong>1.0+ ({VERSION})</strong>, Poké Arena 2D includes far more than basic 1v1:</p><ul><li><strong>Ranked &amp; Draft 3 vs 3:</strong> Climb seasonal Elo ladders (Season 4 started 2 Dec 2026) and view global rankings under <strong>Leaderboards</strong> (Ranked, Challenges, Fishing, and Infinite Tower).</li><li><strong>Co-op Boss Challenges:</strong> Team up online to clear Arceus, Rayquaza, Legendary Birds, Hoopa, and Giratina for unlockable fighters and Golden/Dark skins.</li><li><strong>Infinite Tower, Skin Slots &amp; Gyarball:</strong> Infinite Tower now features a weekly <strong>Top 10</strong> prize ladder and additional bosses (added in v1.2.0), alongside multi-skin slots per Pokémon, Season Pass Gacha tickets under <strong>Customize → Skins</strong>, and local/online Gyarball rooms.</li><li><strong>Mega &amp; Primal Evolution mid-fight:</strong> {len(megas)} fighters—including {escape(mega_names)}, Primal Kyogre, and Primal Groudon—can Mega Evolve or shift form with <kbd>F</kbd> after maxing EXP in their final stage. See exact stat boosts and move changes on the <a href="/pokearena-2d/pokemon-list/#mega">Pokémon &amp; Mega Evolution page</a>.</li><li><strong>Recent roster additions (v1.2.0–v1.3.0):</strong> Sobble, Charcadet (branching into Armarouge or Ceruledge), Groudon, Kyogre, Wynaut, and Fletchling are all unlockable in League; Dive was reworked for Lugia and Kyogre in v1.3.0, while Groudon’s Golden and Dark skins left the Gacha pool (existing owners keep them).</li></ul></section>

<section id="codes"><h2>Gift codes &amp; welcome rewards</h2><p>Poké Arena 2D uses an in-game <strong>Gifts</strong> box rather than third-party promo pages, and there is no permanent public list of evergreen codes—official codes are time-limited drops shared via the game’s Discord and creator events.</p><ol class="steps"><li><strong>Create or sign in to an online account.</strong> Guest sessions cannot claim gifts or redeem codes.</li><li><strong>Click the Gift box icon</strong> in the top-right corner of the title screen.</li><li><strong>Enter your code</strong> in the <em>GOT A GIFT CODE?</em> field (up to 24 characters) and press <strong>REDEEM</strong>.</li></ol><p><strong>Free starter tickets:</strong> Starting in v1.1.3 (3 Dec 2026), every new online account automatically receives starter <strong>Gacha tickets</strong> (including a Purple Ticket and Blue Ticket) without needing a code, plus daily BP and tickets under <strong>Missions → Daily Rewards</strong>.</p></section>

<section id="save"><h2>Save progress &amp; accounts</h2><p>League progress, unlocked fighters, and local settings are stored in your browser’s local storage on the same device and browser profile. Clearing site data removes local saves. Creating a free online account saves your trainer name, Elo rating, friends list, wins/losses, and claimed gifts. Online 1v1 matches use peer-to-peer WebRTC. For account deletion or privacy details, see the <a href="{GAME}privacy" target="_blank" rel="noopener noreferrer">pokearena2d.com privacy notice ↗</a>.</p></section>

<section id="which-game"><h2>Which Pokémon Arena 2D game is this?</h2><p>Several fan projects share near-identical names. Use this table to make sure you are on the right version:</p><dl class="domains"><div><dt>pokearena2d.com</dt><dd><strong>Poké Arena 2D ({VERSION})</strong> — the free real-time browser game covered here, with {total} Pokémon, League, Infinite Tower, and PWA mobile install. <a href="#play">Open above</a>.</dd></div><div><dt>pokemonarena2d.com</dt><dd><strong>Big Kid Nation’s Pokémon Arena 2D</strong> — a separate project announced for a December 2026 beta. <a href="https://www.pokemonarena2d.com/" target="_blank" rel="noopener noreferrer">Project site ↗</a></dd></div><div><dt>EMPRESS (itch.io)</dt><dd><strong>EMPRESS: Pokémon 2D Arena</strong> — a separate downloadable Windows/Android fan game on itch.io with Gen 1–9 custom teams and Connection Codes (this is where most “Android APK” searches come from).</dd></div><div><dt>poke2darena.com</dt><dd><strong>Poke2D Arena</strong> — another independent browser project by a different team.</dd></div></dl></section>

<section id="faq"><h2>Frequently asked questions</h2><div class="pa-faq">
<details open><summary>How do you Mega Evolve in Poké Arena 2D?</summary><p>Fill your evolution EXP bar during a match by dealing damage (1 EXP per damage), taking damage (0.5 EXP), and passive EXP gain (1/sec). Once your fighter reaches its final stage and fills the bar again, press <strong>F</strong> on keyboard (or <strong>Y / △</strong> on gamepad) to trigger Mega Evolution or special form on any of the {len(megas)} eligible Pokémon.</p></details>
<details><summary>Is there an official Poké Arena 2D APK or mobile app download?</summary><p>No. pokearena2d.com does not distribute an Android APK or App Store package. To install it on your phone, open pokearena2d.com in your mobile browser and tap <strong>Get the app</strong> on Android, or use <strong>Share → Add to Home Screen</strong> on iPhone.</p></details>
<details><summary>How do you redeem gift codes in Poké Arena 2D?</summary><p>Sign in to an online account, click the top-right <strong>Gift</strong> icon on the title menu, type the code into the <em>GOT A GIFT CODE?</em> box, and click <strong>REDEEM</strong>. Codes are time-limited and cannot be shared in in-game chat.</p></details>
<details><summary>How many Pokémon are in Poké Arena 2D and how do you unlock them?</summary><p>{VERSION} features {total} playable Pokémon lines (with Jirachi temporarily resting since v1.0.4). You start with Charmander, Squirtle, Bulbasaur, and Pichu, and unlock the rest by clearing matches in the 7 League zones and Co-op Boss Challenges.</p></details>
<details><summary>Why can’t I embed or play Poké Arena 2D inside another website?</summary><p>The publisher sets strict <code>X-Frame-Options: DENY</code> and <code>frame-ancestors 'none'</code> headers on pokearena2d.com, so it only runs directly on its own domain.</p></details>
</div></section>
</article>
{recommendations('pokearena-2d')}
</div>'''

    # Keep exact existing title, description, H1, canonical (00 §5A protection)
    html = shell(
        title='Poké Arena 2D: Original Game & First Match Guide',
        description='Open Poké Arena 2D on its original site, follow the Training setup, check controls and save limits, and find more browser games on Megabonk.org.',
        route=ROUTE,
        og_image='/assets/pokearena-2d/menu-v114-1280.webp',
        og_desc=f'Play Poké Arena 2D {VERSION} on its original site, check controls, Mega & Primal Evolution, gift codes, and all {total} Pokémon unlocks.',
        nav_html=nav,
        main_html=main_html,
        body_format='play',
    )
    target = ROOT / 'pokearena-2d/index.html'
    target.parent.mkdir(exist_ok=True)
    write_html(target, decorate(ROUTE, stylesheet(html)), encoding='utf-8')


def build_pokemon_list(manifest, roster_data):
    route = '/pokearena-2d/pokemon-list/'
    nav = render_nav(manifest, active_href=route)
    roster = roster_data['roster']
    megas = [p for p in roster if p['mega']]
    evo = roster_data['evolution_rules']

    mega_rows = []
    for p in megas:
        m = p['mega']
        bonuses = f"+{m['atk_bonus']:.2g} ATK · {'+' if m['def_bonus'] >= 0 else ''}{m['def_bonus']:.2g} DEF · +{m['spd_bonus']} SPD"
        sig = ', '.join(m['signature']) if m['signature'] else 'Enhanced base kit & Mega shield'
        types = ' / '.join(m['types'] or p['types'])
        mega_rows.append(
            f'<tr><td><strong>{escape(m["name"])}</strong><br><small>From {escape(p["name"])}</small></td>'
            f'<td>{escape(types)}</td><td>{escape(bonuses)}</td><td>{escape(sig)}</td><td>{escape(p["unlock"])}</td></tr>'
        )

    league_rows = []
    league_rows.append(
        f'<tr><td><strong>Starter Roster</strong></td><td>4</td><td>{escape(", ".join(roster_data["starters"]))}</td></tr>'
    )
    id_to_name = {p['id']: p['name'] for p in roster}
    id_to_name['jirachi'] = 'Jirachi (temporarily unavailable v1.0.4)'
    for lg in roster_data['leagues']:
        names = [id_to_name.get(r, r.replace('shiny', ' (Shiny)').title()) for r in lg['rivals']]
        league_rows.append(
            f'<tr><td><strong>{escape(lg["name"])}</strong></td><td>{lg["count"]}</td><td>{escape(", ".join(names))}</td></tr>'
        )

    challenge_rows = []
    for ch in roster_data['challenges']:
        coop_txt = 'Solo or Co-op' if ch['coop'] else 'Solo'
        unlocks_txt = ', '.join(ch['unlocks']) if ch['unlocks'] else 'Challenge stars & leaderboard rank'
        challenge_rows.append(
            f'<tr><td><strong>{escape(ch["name"])}</strong></td><td>{ch["stars"]} ★</td><td>{coop_txt}</td><td>{escape(unlocks_txt)}</td></tr>'
        )

    roster_rows = []
    for p in roster:
        role_cls = f'pa-role-{p["role"].lower()}'
        chain_txt = ' → '.join(p['chain'])
        if p['branches']:
            chain_txt += f' (Branches: {", ".join(p["branches"])})'
        if p['mega']:
            chain_txt += f' → {p["mega"]["name"]}'
        types_txt = ' / '.join(p['types'])
        roster_rows.append(
            f'<tr><td>#{escape(p["dex"])}</td><td><strong>{escape(p["name"])}</strong></td>'
            f'<td><span class="pa-role {role_cls}">{escape(p["role"])}</span></td>'
            f'<td>{escape(types_txt)}</td>'
            f'<td>{p["hp"]} / {p["spd"]} / {p["atk"]} / {p["def"]}</td>'
            f'<td>{escape(chain_txt)}</td><td>{escape(p["unlock"])}</td></tr>'
        )

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Pokémon &amp; Megas</p><h1>All {roster_data["roster_count"]} Pokémon, Mega Evolutions &amp; Unlocks</h1><p class="pa-updated">Updated {UPDATED_SHORT} · Data from {VERSION} client</p><p class="lead">Start with Charmander, Squirtle, Bulbasaur, and Pichu, unlock {roster_data["roster_count"] - 4} more across 7 League zones and Boss Challenges, and press <kbd>F</kbd> to trigger all {len(megas)} Mega and special forms.</p><nav class="pa-toc" aria-label="On this page"><a href="#mega">How to Mega Evolve</a><a href="#mega-table">All {len(megas)} Mega Forms</a><a href="#unlocks">League &amp; Boss Unlocks</a><a href="#roster">Full {roster_data["roster_count"]} Roster Stats</a></nav></div><figure class="menu-shot"><img src="/assets/pokearena-2d/pokedex-1280.webp" srcset="/assets/pokearena-2d/pokedex-800.webp 800w, /assets/pokearena-2d/pokedex-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 650px" width="1280" height="800" alt="Poké Arena 2D V1.1.4 Pokédex showing all 61 playable Pokémon icons and Bulbasaur stats and moves"><figcaption>In-game Pokédex <span>61 Pokémon · {SHOT_VERSION}</span></figcaption></figure></div></header>
<div class="wrap"><article class="pa-notes pa-wide">

<section id="mega"><h2>How to Evolve &amp; Mega Evolve in Poké Arena 2D</h2>
<div class="pa-callout"><strong>Direct answer:</strong> Deal and take damage to fill your EXP bar during a match, then press <kbd>F</kbd> on keyboard (<strong>Y / △</strong> on gamepad, <kbd>Numpad+</kbd> for Player 2) to evolve. For the <strong>{len(megas)} Mega / special-form Pokémon</strong>, reach their final stage and fill the EXP bar one more time, then press <kbd>F</kbd> again.</div>
<ol class="steps">
<li><strong>Build match EXP fast.</strong> You earn <strong>{evo["exp_per_damage_dealt"]} EXP per point of damage dealt</strong>, <strong>{evo["exp_per_damage_taken"]} EXP per damage taken</strong>, and <strong>{evo["exp_passive_per_sec"]} passive EXP per second</strong>.</li>
<li><strong>Hit the stage threshold.</strong> Three-stage lines evolve at <strong>{evo["three_stage_exp"][0]} / {evo["three_stage_exp"][1]} EXP</strong>; standard lines use <strong>{evo["default_exp"][0]} / {evo["default_exp"][1]} EXP</strong>. Each evolution restores <strong>{evo["heal_on_evolve_pct"]}% HP</strong>.</li>
<li><strong>Trigger Mega or Primal Evolution with <kbd>F</kbd>.</strong> Once in final stage with a full bar, press <kbd>F</kbd> to activate Mega Evolution (or Shadow Lugia, Giratina Origin, Primal Kyogre, and Primal Groudon), gaining a Mega shield, +{evo["mega_scale_bonus_pct"]}% scale, permanent match stat bonuses, and upgraded signature attacks.</li>
</ol></section>

<section id="mega-table" class="pa-wide"><h2>All {len(megas)} Mega, Primal &amp; Special Forms ({VERSION})</h2>
<p>Only these {len(megas)} roster lines have a Mega, Primal, or special transformation in {VERSION} (9 Mega Evolutions plus Shadow Lugia, Giratina Origin, Primal Kyogre, and Primal Groudon, all triggered with <kbd>F</kbd>):</p>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Mega / Form</th><th>Type</th><th>Stat Bonus</th><th>Upgraded / New Moves</th><th>How to Unlock</th></tr></thead><tbody>{''.join(mega_rows)}</tbody></table></div></section>

<section id="unlocks" class="pa-wide"><h2>How to Unlock All {roster_data["roster_count"]} Pokémon</h2>
<p>Open <strong>Play → League</strong> to fight through seven zones, or clear <strong>Challenges</strong> solo or in online co-op. <em>Note: Jirachi is temporarily unavailable since patch v1.0.4 (30 Nov 2026); previous Jirachi progress remains saved.</em></p>
<figure class="game-image"><a href="/assets/pokearena-2d/league-1280.webp" target="_blank" rel="noopener" aria-label="Open full League screenshot"><img src="/assets/pokearena-2d/league-800.webp" srcset="/assets/pokearena-2d/league-800.webp 800w, /assets/pokearena-2d/league-1280.webp 1280w" sizes="(max-width: 800px) calc(100vw - 36px), 720px" width="1280" height="800" loading="lazy" alt="Poké Arena 2D V1.1.4 League screen showing 4 starting Pokémon and 7 League zones plus Challenges"></a></figure>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Zone</th><th>Count</th><th>Pokémon / Bosses</th></tr></thead><tbody>{''.join(league_rows)}</tbody></table></div>
<h3>Boss Challenges (Solo &amp; Co-op)</h3>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Challenge</th><th>Stars</th><th>Mode</th><th>Unlocks &amp; Skins</th></tr></thead><tbody>{''.join(challenge_rows)}</tbody></table></div></section>

<section id="roster" class="pa-wide"><h2>Complete {roster_data["roster_count"]} Pokémon Stats &amp; Evolution Table</h2>
<p>Base stage stats from the {VERSION} Pokédex data (<code>HP / SPD / ATK / DEF</code>). Roles divide fighters into <strong>Physical</strong> (melee, cuts projectiles, starts with 60 energy), <strong>Hybrid</strong> (balanced close and ranged), and <strong>Ranged</strong> (kiting and beams).</p>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Dex</th><th>Pokémon</th><th>Role</th><th>Type</th><th>HP / SPD / ATK / DEF</th><th>Evolution &amp; Mega Line</th><th>Unlock</th></tr></thead><tbody>{''.join(roster_rows)}</tbody></table></div></section>

<section class="pa-related"><h2>Continue reading</h2><div class="pa-cards"><a class="pa-card" href="/pokearena-2d/"><strong>Poké Arena 2D Main Guide</strong><span>Open the original game, check {VERSION} controls, gift codes, and online modes.</span></a><a class="pa-card" href="/pokearena-2d/mobile-download/"><strong>Mobile, Android, iOS &amp; Steam Deck</strong><span>Install the official web app without third-party APKs and configure touch or gamepad play.</span></a></div></section>
</article></div>'''

    html = shell(
        title=f'Poké Arena 2D Pokémon List: All {roster_data["roster_count"]} Fighters, Mega Evolutions & Unlocks',
        description=f'Complete Poké Arena 2D {VERSION} roster of all {roster_data["roster_count"]} Pokémon with base stats, how to Mega & Primal Evolve with F (all {len(megas)} forms), and every League & Boss unlock.',
        route=route,
        og_image='/assets/pokearena-2d/pokedex-1280.webp',
        og_desc=f'All {roster_data["roster_count"]} Poké Arena 2D fighters, base stats, Mega & Primal Evolution guide (F key), and League/Challenge unlocks.',
        nav_html=nav,
        main_html=main_html,
        body_format='database',
    )
    target = ROOT / 'pokearena-2d/pokemon-list/index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, html, encoding='utf-8')


def build_mobile_download(manifest, roster_data):
    route = '/pokearena-2d/mobile-download/'
    nav = render_nav(manifest, active_href=route)
    total = roster_data['roster_count']

    main_html = f'''<header class="pa-hero pa-subhero" id="top"><div class="wrap pa-hero-in"><div class="pa-copy"><p class="pa-crumb"><a href="/pokearena-2d/">Poké Arena 2D</a> / Mobile &amp; Download</p><h1>Poké Arena 2D Mobile, Android, iOS &amp; Steam Deck Guide</h1><p class="pa-updated">Updated {SHOT_DATE} · {SHOT_VERSION}</p><p class="lead">There is no official APK or App Store file for pokearena2d.com. Play directly in your browser or install the official web app via <strong>Get the app</strong> on Android and Steam Deck, or <strong>Add to Home Screen</strong> on iPhone.</p><div id="play"><a class="pa-launch" href="{GAME}" target="_blank" rel="noopener noreferrer">Open pokearena2d.com ↗</a><a class="pa-secondary" href="#install">Install steps ↓</a></div></div><figure class="menu-shot"><img src="/assets/pokearena-2d/getapp-1280.webp" srcset="/assets/pokearena-2d/getapp-800.webp 800w, /assets/pokearena-2d/getapp-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 650px" width="1280" height="800" alt="Poké Arena 2D V1.1.4 Get the app prompt showing Android Get the app install and iPhone Share Add to Home Screen instructions"><figcaption>In-game Get the app guide <span>{SHOT_VERSION} · {SHOT_DATE}</span></figcaption></figure></div></header>
<div class="wrap"><article class="pa-notes">

<section id="install"><h2>How to install Poké Arena 2D on every device</h2>
<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Platform</th><th>Official Method</th><th>Download Needed?</th></tr></thead><tbody>
<tr><td><strong>Android</strong></td><td>Open <strong>pokearena2d.com</strong> in Chrome/Edge, then tap <strong>Get the app</strong> in the bottom-right corner of the title menu to install the PWA icon.</td><td>No APK (web app only)</td></tr>
<tr><td><strong>iPhone / iPad (iOS)</strong></td><td>Open <strong>pokearena2d.com</strong> in Safari, tap the <strong>Share</strong> button, and select <strong>Add to Home Screen</strong>.</td><td>No App Store file</td></tr>
<tr><td><strong>PC / Mac / Chromebook</strong></td><td>Play straight in any modern browser at <strong>pokearena2d.com</strong> with keyboard + mouse or a USB/Bluetooth controller.</td><td>No installer</td></tr>
<tr><td><strong>Steam Deck</strong></td><td>Open <strong>pokearena2d.com</strong> in browser and use <strong>Get the app</strong>—added in v0.85.0 with full controller navigation, on-screen keyboard, and Steam artwork support.</td><td>Browser / Steam shortcut</td></tr>
</tbody></table></div></section>

<section id="apk-warning"><h2>Why do people search for “Pokemon Arena 2D APK”?</h2>
<div class="pa-callout"><strong>Avoid random MediaFire APK files for pokearena2d.com.</strong> This browser game has no official <code>.apk</code> package. Third-party APK links either belong to a different fan game or are unofficial wrappers.</div>
<p>Most Android APK and Windows download searches actually refer to <strong>EMPRESS: Pokémon 2D Arena</strong> on itch.io, which is a separate downloadable fan project with Gen 1–9 custom teams and Connection Codes. Meanwhile, <strong>Big Kid Nation’s Pokémon Arena 2D</strong> (<code>pokemonarena2d.com</code>) has no public download yet and targets a December 2026 beta.</p></section>

<section id="controls-mobile"><h2>Mobile controls, landscape mode &amp; performance tips</h2>
<ol class="steps">
<li><strong>Rotate to landscape first.</strong> The arena and touch buttons are laid out for horizontal play.</li>
<li><strong>Customize touch size and layout.</strong> Open <strong>Settings → Controls</strong> on the title menu to adjust touch button scale or pair a Bluetooth controller.</li>
<li><strong>Reduce lag on older phones.</strong> Open <strong>Settings → Graphics</strong> to lower effects if you see frame drops in 6-player Free-For-All or Boss Challenges.</li>
</ol></section>

<section id="offline-save"><h2>Offline play &amp; save transfer limits</h2>
<p>Local modes (League, VS CPU, Training, and Local 2-player) save progress inside your current browser’s local storage. Switching from Chrome to Safari, reinstalling your browser, or clearing site data deletes local League progress. To preserve your Ranked Elo, friends list, and Gift rewards across devices, sign in to an online account on the title menu.</p></section>

<section class="pa-related"><h2>Continue reading</h2><div class="pa-cards"><a class="pa-card" href="/pokearena-2d/"><strong>Poké Arena 2D Main Guide</strong><span>First match setup, full controls, gift codes, and online modes.</span></a><a class="pa-card" href="/pokearena-2d/pokemon-list/"><strong>All {total} Pokémon &amp; Mega Evolutions</strong><span>Base stats, F-key Mega &amp; Primal Evolution rules, and League/Boss unlock paths.</span></a></div></section>
</article></div>'''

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


def build():
    manifest = json.loads((ROOT / 'data/pokearena-2d-pages.json').read_text(encoding='utf-8'))
    roster_data = json.loads((ROOT / 'data/pokearena-2d-roster.json').read_text(encoding='utf-8'))
    build_home(manifest, roster_data)
    build_pokemon_list(manifest, roster_data)
    build_mobile_download(manifest, roster_data)
    target = ROOT / 'privacy-policy.html'
    html = target.read_text(encoding='utf-8')
    if 'id="pokearena-2d"' not in html:
        html = html.replace('</body>', '<h2 id="pokearena-2d">Poké Arena 2D external game links</h2><p>Updated 4 November 2026. The guide links to pokearena2d.com in a new tab. Its publisher prohibits remote embedding, so this page does not load its game client or provide an account or save service. Opening an external link connects you to that destination and its own services and storage. Our screenshots are local files. The guide inherits this site\'s existing AdSense and site-wide Umami integrations described above.</p></body>', 1)
        write_html(target, html, encoding='utf-8')
    print('Built Poké Arena 2D (3 pages: home, pokemon-list, mobile-download).')


if __name__ == '__main__':
    build()
