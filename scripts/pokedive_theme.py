"""PokeDive 6-page generator & theme builder (SOP v3.22–v3.70, LIGHT_CONTENT).

Generates and themes all 6 PokeDive pages idempotently from data/pokedive-apex.json:
- /pokedive/ (hub — preserves existing title, description, H1, canonical)
- /pokedive/routes/ (9 routes, F25/50/75/100 guardians, Deep Layers, Deep Items)
- /pokedive/haven/ (14 buildings Lv 1–4, 4 HMs, 22 Held Items, 14 Route Shop items, 11 Bag items incl. Everstone, 8 Café dishes, 65/35 stats)
- /pokedive/best-pokemon/ (new: all 63 official Apex Pokémon, 27 Gen 1–9 starter finals, 9-route counters & 18-type no-immunity chart)
- /pokedive/mobile/ (updated — preserves existing title, description, H1, canonical; 22 languages, HUD toggles, visible #faq)
- /pokedive/shinies/ (updated — preserves existing title, description, H1, canonical; visible #faq)

Usage:
  python scripts/pokedive_theme.py
  python ../prompts/v3/模板/register_page.py . pokedive --sync-dates
"""
from html import escape
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from play_recommendations import recommendations, stylesheet
from site_analytics import _version_css, inject as inject_umami
from game_seo import edit as edit_seo

AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
GAME_URL = 'https://pokedive.com/en/'
WIKI_URL = 'https://pokedive.com/en/wiki/'
DISCORD_URL = 'https://pokedive.com/discord'
UPDATED = '23 December 2026'
BYLINE = f'By Megabonk.org · Updated {UPDATED} · Unofficial fan-game guide. Pokémon artwork and names belong to their respective owners.'

APEX_DATA = json.loads((ROOT / 'data' / 'pokedive-apex.json').read_text(encoding='utf-8'))
POKEDEX_TOTAL = APEX_DATA['pokedex_total']
APEX_LIST = APEX_DATA['apex_pokemon']
STARTERS_LIST = APEX_DATA['gen1_to_9_starters']
TYPE_CHART = APEX_DATA['type_chart']
APEX_STARTERS = [s for s in STARTERS_LIST if s['rarity'] == 'Apex']
EPIC_STARTERS = [s for s in STARTERS_LIST if s['rarity'] != 'Apex']

ICON = {
    'play': '<path d="M8 5v14l11-7z"/>',
    'map': '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2V6zm6-2v14m6-12v14"/>',
    'home': '<path d="M3 10.5L12 3l9 7.5V20a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1v-9.5z"/>',
    'star': '<path d="M12 3l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.8 6.2 20.9l1.1-6.5L2.6 9.8l6.5-.9L12 3z"/>',
    'key': '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/>',
    'phone': '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
    'spark': '<path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/>',
}

HELD_ITEMS = [
    ('Protein', 'Power', '+15% damage.', 'Default drop'),
    ('Quick Claw', 'Flurry', 'Auto attack fires 15% faster.', 'Default drop'),
    ('Focus Band', 'Focus', 'Moves recharge 20% faster.', 'Default drop'),
    ('HP Up', 'Vitality', '+20 max HP, scaling higher with your level.', 'Default drop'),
    ('Swift Wing', 'Agility', '+4% movement speed.', 'Default drop'),
    ('Sharp Beak', 'Pierce', 'Projectiles pierce 1 additional enemy.', 'Default drop'),
    ('Wide Lens', 'Expansion', '+8% move area and range.', 'Default drop'),
    ('Leftovers', 'Regeneration', 'Recover 1% HP when you defeat an enemy.', 'Default drop'),
    ('Scope Lens', 'Critical hit', '+5% critical chance (2× damage).', 'Default drop'),
    ('Magnet', 'Magnet', 'Pick up XP and Pokécoins from farther away.', 'Default drop'),
    ('Amulet Coin', 'Fortune', 'Enemies drop 15% more Pokécoins.', 'Default drop'),
    ('Assault Vest', 'Guard', 'Take 10% less damage.', 'Default drop'),
    ('Big Root', 'Leech', 'Heal 1% of the damage you deal.', 'Unown Library Lv 1'),
    ('Bright Powder', 'Reflexes', 'Dodge recharges 12% faster.', 'Unown Library Lv 1'),
    ('Rocky Helmet', 'Thorns', 'Close-range attackers take damage based on your power.', 'Unown Library Lv 1'),
    ('Muscle Band', 'Ram', 'Dodging through an enemy damages it.', 'Unown Library Lv 1'),
    ('Cell Battery', 'Overload', '+20% special move damage.', 'Unown Library Lv 2'),
    ('Choice Scarf', 'Frenzy', 'Defeating an enemy speeds up auto attack by 50% for a few seconds.', 'Unown Library Lv 2'),
    ('Loaded Dice', 'Split shot', 'Auto attack also hits another enemy at 70% damage.', 'Unown Library Lv 3'),
    ('Revive', 'Second wind', 'Auto-revive with 40% HP once per floor (recharges at campfires; stacks with Revive Seeds).', 'Unown Library Lv 3'),
    ('Nugget', 'Treasure hunter', '+25% Star Pieces, and chests drop them more often.', 'Unown Library Lv 4'),
    ('Safety Goggles', 'Deep shield', 'The first hit you take on each floor deals zero damage.', 'Unown Library Lv 4'),
]

ROUTE_SHOP_ITEMS = [
    ('Heal', 'Sitrus Berry', 'Whole party recovers 35% HP.'),
    ('Heal', 'Potion', 'Buyer recovers 50% HP.'),
    ('Heal', 'Lum Berry', 'Cures party status conditions and blocks status for 3 floors.'),
    ('Heal', 'Revive Seed', 'Auto-revive with 75% HP once per floor.'),
    ('Fight better', 'Elixir', 'Recharges party specials immediately and at each floor start, plus 40% faster cooldowns for 3 floors.'),
    ('Fight better', 'X Attack', 'Whole party deals 20% more damage for 3 floors.'),
    ('Fight better', 'X Defense', 'Whole party takes 30% less damage for 3 floors.'),
    ('Explore', 'Luminous Orb', 'Reveals the floor map including chests and lifts darkness.'),
    ('Explore', 'Strong Magnet', 'Buyer picks up XP and Pokécoins from farther away for the rest of the run.'),
    ('Explore', 'Master Key', 'Opens the floor’s sealed or guarded chest without fulfilling the seal.'),
    ('Grow', 'Scroll', 'Buyer immediately learns a new move.'),
    ('Grow', 'Rare Candy', 'Buyer gains 3 levels immediately.'),
    ('Grow', 'Lucky Egg', 'Whole party gains 30% more experience for 3 floors.'),
    ('Grow', 'Luck Incense', 'Pokécoins are worth 50% more for 3 floors.'),
]

BAG_ITEMS = [
    ('Revive Seed', 'Auto-revives you with 75% HP once per floor.'),
    ('Elixir', 'Moves recharge 25% faster on the first floor.'),
    ('Scroll', 'Immediately offers a new move for your Pokémon.'),
    ('Star Incense', '+50% Star Pieces for 5 floors starting from the first floor at 50 or deeper.'),
    ('Everstone', 'Prevents your Pokémon from evolving during the run and awakens its power instead. Consumed only when it blocks an evolution.'),
    ('Razz Berry', '+20% chance a defeated legendary guardian stays at your haven.'),
    ('Escape Rope', 'Return to town with all loot from any non-Mansion floor (stand still 3s; moving or getting hit cancels).'),
    ('Route Bait', 'Choose which legendary guardian appears on Floor 25 (or prioritize an unowned one).'),
    ('Habitat Incense', 'For 10 floors, duplicate rescues have a 30% chance to turn into unowned route species.'),
    ('Abyss Bait', 'Choose which legendary appears on Floors 125+ (or prioritize a fresh one on this run).'),
    ('Gleam Incense', '+25% personal shiny chance on rescued Pokémon for 15 floors (Kecleon Shop Lv 4).'),
]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def table(headers, rows, label='Data table; scroll on small screens'):
    th = ''.join(f'<th scope="col">{h}</th>' for h in headers)
    tb = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in row) + '</tr>' for row in rows)
    return f'<div class="table-wrap" role="region" aria-label="{escape(label, quote=True)}" tabindex="0"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'


def nav_html(current_route):
    items = [
        ('/pokedive/', 'Start here'),
        ('/pokedive/routes/', 'Routes &amp; bosses'),
        ('/pokedive/haven/', 'Haven &amp; items'),
        ('/pokedive/best-pokemon/', 'Best Pokémon'),
        ('/pokedive/mobile/', 'Mobile'),
        ('/pokedive/shinies/', 'Shinies'),
        ('/#more-games', 'More games'),
    ]
    out = []
    for href, label in items:
        cur = ' aria-current="page"' if href == current_route else ''
        out.append(f'<a href="{href}"{cur}>{label}</a>')
    return ''.join(out)


def page_shell(route, title, desc, og_image, format_kind, main_html, is_hub=False):
    nav = nav_html(route)
    hub_css = '<link rel="stylesheet" href="/assets/pokedive/hub.css">' if is_hub else ''
    body_cls = 'guide-layout pd-theme pd-guide pd-hub' if is_hub else 'guide-layout pd-theme pd-guide'
    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="preload" href="/assets/fonts/mplus-rounded-800-latin.woff2" as="font" type="font/woff2" crossorigin>'
        f'<link rel="stylesheet" href="/assets/pokedive/theme.css">{hub_css}'
        f'{AD}'
        f'<meta property="og:image" content="https://megabonk.org{og_image}">'
        f'</head><body data-v320="1" data-format="{format_kind}" class="{body_cls}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/pokedive/" aria-label="PokeDive guide home"><span>Poké<b>Dive</b><small>Unofficial guide</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'{main_html}'
        f'<footer class="footer"><div class="wrap footer-grid">'
        f'<div><strong>A guide for your next run.</strong>'
        f'<p>Independent editorial. Not affiliated with PokéDive, Nintendo, Creatures Inc., GAME FREAK or The Pokémon Company.</p>'
        f'<a href="/#more-games">More games &amp; guides →</a></div>'
        f'<nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy-policy#pokedive">Privacy</a></nav>'
        f'</div></footer></body></html>'
    )
    if is_hub:
        html = stylesheet(html)
    html = inject_umami(html)
    html = _version_css(html)
    return html


def build_hub():
    # Protected metadata (00 §5A): exact title, description, H1, canonical
    title = 'PokeDive: Original Game, Codes & Starting Checks'
    desc = 'Find the original PokeDive browser game, distinguish old Beta access codes from reward codes, and check mobile, shiny and guest-save limits.'
    h1 = 'PokeDive: original game & starting checks'

    hero_fig = (
        '<figure class="game-image" data-game-image="pd-entry">'
        '<a href="/assets/pokedive/original-entry-1280.webp" target="_blank" rel="noopener" aria-label="Open full image">'
        '<img src="/assets/pokedive/original-entry-800.webp" '
        'srcset="/assets/pokedive/original-entry-800.webp 800w, /assets/pokedive/original-entry-1280.webp 1280w" '
        'sizes="(max-width: 960px) calc(100vw - 28px), 560px" width="1280" height="800" loading="eager" fetchpriority="high" '
        'alt="Original PokeDive English entry with account options, guest entry and a human-verification check"></a></figure>'
    )
    hero = (
        f'<section class="pd-hero" id="guide"><div class="wrap pd-hero-in"><div class="pd-hero-copy">'
        f'<p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<ul class="pd-chips"><li>Free in browser</li><li>9 routes + 14 haven buildings</li><li>Solo or 4-player co-op</li></ul>'
        f'<div class="answer-text"><p><strong>Play PokéDive (also searched as Poke Dive or Pokemon Dive) free at pokedive.com/en/ — no access code required.</strong> '
        f'Pick a starter, run real-time dungeons solo or with up to three friends, extract with an Escape Rope every 10 floors, and build your haven between runs. '
        f'No active gift-code system exists; earn Poké Balls through alphas, guardians, dailies and the Route Notebook.</p></div>'
        f'<div class="pd-hero-cta">'
        f'<a class="pd-btn" href="{GAME_URL}" target="_blank" rel="noopener noreferrer">Open pokedive.com ↗</a>'
        f'<a class="pd-btn ghost" href="/pokedive/routes/">9 Routes &amp; Bosses</a>'
        f'</div>'
        f'<div class="pd-quick-links">'
        f'<a href="/pokedive/haven/">Haven &amp; Items</a>'
        f'<a href="/pokedive/best-pokemon/">Best Pokémon &amp; Types</a>'
        f'<a href="#codes">Codes &amp; Poké Balls</a>'
        f'<a href="/pokedive/mobile/">Mobile &amp; PWA</a>'
        f'<a href="/pokedive/shinies/">Shiny Odds</a>'
        f'<a href="#friends">Co-op &amp; Saves</a>'
        f'<a href="#which-game">Official Wiki</a>'
        f'</div>'
        f'<p class="byline">{BYLINE}</p></div>{hero_fig}</div></section>'
    )

    status = (
        '<div class="pd-status"><div class="wrap">'
        '<span><b>Client</b> · 22 languages (Wiki in 4)</span>'
        '<span><b>Routes</b> · 9 biomes + Deep Layers</span>'
        f'<span><b>Roster</b> · {POKEDEX_TOTAL} Pokémon ({len(APEX_LIST)} Apex)</span>'
        '<span><b>Guides</b> · 6 pages updated Dec 2026</span>'
        '</div></div>'
    )

    tasks_data = [
        ('map', '9 Routes & Legendaries', 'All biomes, floor 25/50/75/100 guardians, Deep Layers and Deep Items.', '/pokedive/routes/', 'Guide'),
        ('home', 'Haven, HMs & All Items', f'14 buildings Lv 1–4, 4 HMs, {len(HELD_ITEMS)} Held Items, {len(ROUTE_SHOP_ITEMS)} Route Shop items & Everstone.', '/pokedive/haven/', 'Guide'),
        ('star', 'Best Pokémon, Starters & Types', f'All {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starter finals, Garchomp floors and no-immunity counters.', '/pokedive/best-pokemon/', 'New'),
        ('key', 'Codes & Free Poké Balls', 'Why REDDIT is obsolete and where to earn Poké Balls and Heart Scales.', '#codes', 'Answer'),
        ('phone', 'Mobile, PWA & HUD Toggles', 'Landscape setup, 22 client languages, HUD hide toggles and offline limits.', '/pokedive/mobile/', 'Guide'),
        ('spark', 'Shiny Odds & Day Care', 'Beta 1/40 vs v0.6 1/200 odds, Gleam Incense (+25%) and egg IV inheritance.', '/pokedive/shinies/', 'Guide'),
    ]
    cards = ''.join(
        f'<li><a class="pd-task" href="{u}"><span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true">{ICON[i]}</svg></span>'
        f'<strong>{escape(t)}</strong><span class="d">{escape(d)}</span>'
        + (f'<span class="tag">{tag}</span>' if tag else '') + '</a></li>'
        for i, t, d, u, tag in tasks_data
    )
    tasks = (
        f'<section class="pd-section" id="tasks"><div class="wrap"><h2>Pick a task</h2>'
        f'<p class="pd-lede">Direct answers synced with the official PokéDive Wiki data (23 December 2026).</p>'
        f'<ul class="pd-tasks" data-hub-entries>{cards}</ul></div></section>'
    )

    preview = (
        '<section class="pd-section" id="preview"><div class="wrap"><h2>Quick facts</h2><div class="pd-preview">'
        '<div class="pd-card"><h3>Expedition &amp; Guardian Cadence</h3><div class="pd-odds">'
        '<div><b>Every 5F</b><small>Alpha mini-boss blocks stairs</small></div>'
        '<div><b>25 / 50 / 75 / 100</b><small>Legendary guardians &amp; checkpoints</small></div></div>'
        '<p>Beating an alpha on floors 10, 20, 30… spawns an Escape Rope. Floor 26 shifts every route into its Deep Layer with a new hazard and exclusive Deep Item. '
        '<a href="/pokedive/routes/">See all 9 routes &amp; guardians →</a></p></div>'
        '<div class="pd-card pd-event"><h3>Shiny Odds &amp; Gleam Incense</h3><div class="pd-odds">'
        '<div><b>1 / 200</b><small>v0.6 baseline (was 2.5% in Beta)</small></div>'
        '<div><b>+25%</b><small>Gleam Incense (15 floors, Kecleon Lv 4)</small></div></div>'
        '<div class="pd-pair"><img class="px-art" src="/assets/pokedive/grovyle-normal-40.webp" width="40" height="40" loading="lazy" alt="Normal Grovyle portrait, green with a red belly">'
        '<img class="px-art" src="/assets/pokedive/grovyle-shiny-40.webp" width="40" height="40" loading="lazy" alt="Shiny Grovyle portrait, blue variant">'
        '<span>Normal vs shiny Grovyle (40px native portraits)</span></div>'
        '<p>Chansey Day Care Lv 1–4 controls egg timers and 3–5 IV inheritance. <a href="/pokedive/shinies/">Full shiny &amp; breeding breakdown →</a></p></div>'
        '</div></div></section>'
    )

    updates_data = [
        ('2026-12-23', '23 Dec 2026', 'Everstone, 22 client languages, HUD toggles & Apex guide added', f'Added Everstone and all {len(HELD_ITEMS)} Held Items to Haven, synced 22 client languages and mobile HUD hide toggles, and published the {len(APEX_LIST)}-Pokémon Apex & no-immunity type guide.', '/pokedive/best-pokemon/'),
        ('2026-12-05', '5 Dec 2026', 'Official PokéDive Wiki & 9-Route Deep Layers synced', 'Added full 9-biome guardian tables, 14 haven buildings Lv 1–4, 4 HMs and 65/35 combat rules.', '/pokedive/routes/'),
        ('2026-11-15', 'v0.6+', 'Global servers & shiny rate update', 'NA, SA and Asia servers, Kecleon Shop Lv 4 and 1/200 baseline shiny odds.', '/pokedive/shinies/'),
        ('2026-10-28', '28 Oct 2026', 'Public guest access opened', 'No Beta invite code needed; old REDDIT access tag retired.', '#codes'),
    ]
    ups = ''.join(
        f'<li><time datetime="{iso}">{lab}</time><div><a href="{u}">{escape(t)}</a><span>{escape(d)}</span></div></li>'
        for iso, lab, t, d, u in updates_data
    )
    updates = f'<section class="pd-section" id="updates"><div class="wrap"><h2>Latest updates</h2><ul class="pd-updates">{ups}</ul></div></section>'

    sections = [
        ('start', 'Open the original game & finish your first rescue',
         f'<p><strong>Use <code>pokedive.com/en/</code> for the English client</strong> (the live client now supports <strong>22 languages</strong>, while the official {ext(WIKI_URL, "PokéDive Wiki")} covers EN, ES, IT and PT-BR with live spawn floors for all {POKEDEX_TOTAL} Pokémon). '
         f'Guest entry is open directly from <strong>No account? Play now!</strong> without an invite code.</p>'
         '<ol>'
         '<li>Open the original site, complete any Cloudflare human-verification prompt, and pick Guest or an account.</li>'
         '<li>Press <strong>Play</strong>, advance Arceus’s intro, choose an elemental flame and confirm your starter Pokémon. Check <a href="/pokedive/best-pokemon/#starters">the Apex vs Epic starter breakdown</a> before locking in.</li>'
         '<li>Enter your haven and start the first rescue in <strong>Mossy Woods</strong>. Basic attacks fire automatically at the nearest target; you aim two active special moves, dodge with invulnerability frames, and charge an ultimate.</li>'
         '<li>Beat the alpha on floor 10 (or any multiple of 10) to spawn an <strong>Escape Rope</strong>. Take it whenever your HP is low: fainting as a party forfeits rescued Pokémon collected since your last guardian checkpoint.</li>'
         '<li>Back in town, build a <strong>Berry Patch</strong>, <strong>Quarry</strong> and <strong>Shard Grotto</strong> first so rescued Pokémon generate resources while you dive.</li>'
         '</ol>'
         '<p class="notice"><strong>Reload prompts:</strong> When the client shows <strong>New version · Reload</strong>, click its reload button to pull the latest build. PokéDive sets <code>frame-ancestors \'none\'</code>, so always launch it in its own tab rather than a third-party embed.</p>'),

        ('codes', 'PokeDive codes & how to earn free Poké Balls',
         '<p><strong>No code is needed to play, and no active gift-code list exists.</strong> The old <code>REDDIT</code> tag was a closed-Beta entry key retired on 28 October 2026. Skip third-party sites promising item codes and never enter your PokéDive password outside <code>pokedive.com</code>.</p>'
         '<p>To unlock more Pokémon and upgrades without codes, focus on the game’s built-in reward loops:</p>'
         '<ul>'
         '<li><strong>Poké Balls:</strong> Drop from alphas (every 5 floors), floor 25/50/75/100 guardians, dungeon chests, occasional wild enemies, achievements, dailies, the weekly challenge and the Route Notebook.</li>'
         '<li><strong>Heart Scales:</strong> Guaranteed <strong>1 per alpha</strong> and <strong>3 per legendary guardian</strong> (kept even if you faint later), plus duplicates released from the arrival circle. Spend them at Makuhita Dojo for permanent HP and Damage boosts.</li>'
         '<li><strong>Star Pieces &amp; Pokécoins:</strong> Farmed from expeditions, Dodrio Outpost passive missions, and the Gold Mine (max 1 in town).</li>'
         '</ul>'),

        ('which-game', 'PokeDive vs Pokemon Dive vs similar browser games',
         '<p>Players frequently search <strong>Poke Dive</strong> or <strong>Pokemon Dive</strong> when looking for this browser game, which mixes with the main-series Water move HM08 Dive and the Dive Ball item. Check the table below before following any guide:</p>'
         + table(
             ['Name / query', 'What it actually is', 'Where to go'],
             [
                 ['PokéDive · pokedive.com ("Poke Dive" / "Pokemon Dive game")', 'Real-time action dungeon crawler + haven builder (1–4 co-op)', 'Play directly at <code>pokedive.com/en/</code>; use these 6 guides for routes, haven, Apex roster and shinies.'],
                 ['PokéDive Wiki · pokedive.com/en/wiki/', f'Official data-driven Pokédex ({POKEDEX_TOTAL} Pokémon), move evolutions and no-immunity type chart', 'Use for exact per-species spawn floors and move upgrade chains.'],
                 ['Main-series Pokémon Dive (HM08) / Dive Ball', 'Official Nintendo/Game Freak underwater field move (Gen 3+) and Poké Ball item', 'Separate from PokéDive — PokéDive has 4 haven HMs (Rock Smash, Flash, Defog, Surf) and no HM08 Dive.'],
                 ['<a href="/pokebonk/">PokeBonk</a>', '3D Pokémon horde-survival roguelike', 'Choose for 3D arena survival runs; separate accounts and progress.'],
                 ['<a href="/poke-survivor/">PokéSurvivor</a>', '2D top-down Pokémon survivor game', 'Choose for wave-survival runs rather than dungeon extraction and town management.'],
             ],
             'Comparison of PokéDive, Pokemon Dive queries and related sites'
         )),

        ('progression', 'Routes, haven items, Apex Pokémon & combat rules',
         '<p>Every expedition feeds back into permanent haven progress. Levels and held items reset when you start from floor 1, unless you resume from a beaten guardian checkpoint (floors 26, 51, 76 or 101), which keeps the level and items you held at that milestone.</p>'
         '<ul>'
         '<li><strong>9 Routes &amp; Legendaries:</strong> Check <a href="/pokedive/routes/">all 9 biomes, floor 25/50/75/100 guardians, Deep Layers and Deep Items</a> before picking a route.</li>'
         f'<li><strong>Haven, HMs &amp; Items:</strong> Check <a href="/pokedive/haven/">all 14 haven buildings Lv 1–4, Smeargle’s 4 HMs, {len(HELD_ITEMS)} Held Items, {len(ROUTE_SHOP_ITEMS)} Route Shop items, Everstone and the 65%/35% damage formula</a>.</li>'
         f'<li><strong>Best Pokémon, Starters &amp; Types:</strong> Check <a href="/pokedive/best-pokemon/">all {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starter finals and the no-immunity type chart</a> before building a deep-floor team.</li>'
         '<li><strong>Natures, Mints &amp; Everstone:</strong> Evolution happens mid-expedition and resets back in town (non-evolving Pokémon — or Pokémon holding an Everstone — awaken at Lv 20 and Lv 40). Bellossom’s mints change battle stats without changing the original nature passed down in breeding.</li>'
         '</ul>'),

        ('devices', 'Phone, PWA & offline rules',
         '<p>PokéDive runs in mobile browsers in landscape, supports <strong>22 client languages</strong> plus HUD visibility toggles for compact screens, and installs as a Progressive Web App (PWA). There is no official native APK/IPA package and no offline mode. Read the <a href="/pokedive/mobile/">mobile and PWA guide</a> for setup steps and regional server notes.</p>'),

        ('choices', 'Shinies, Gleam Incense & Day Care breeding',
         '<p>Baseline shiny odds were adjusted to <strong>1 in 200</strong> in v0.6 (down from the 2.5% Beta rate), while <strong>Gleam Incense</strong> from Kecleon Shop Lv 4 adds <strong>+25% personal shiny chance</strong> on rescued Pokémon for 15 floors. Read the <a href="/pokedive/shinies/">shiny odds and Day Care guide</a> before releasing a Pokémon or spending berries on Fauna Shake.</p>'),

        ('save', 'Saves, accounts & checkpoints',
         '<p>Keep using the same browser profile and host until you link an account. Switching browsers, clearing site data or reinstalling a PWA can orphan an unlinked guest session. Inside runs, beating a floor 25/50/75/100 guardian locks in both rescued Pokémon and a reusable starting checkpoint.</p>'),

        ('friends', 'Co-op parties (1–4 players) & support',
         f'<p>PokéDive supports <strong>solo play or parties of up to four players</strong>. Whoever creates the expedition can invite friends with a party code or leave the lobby open. If a teammate faints mid-floor, another player can revive them before the whole party wipes.</p>'
         f'<p>If the client blocks entry after human verification, or you hit a server disconnect, report your browser, region and timestamp on the {ext(DISCORD_URL, "official PokéDive Discord")} rather than clearing your browser storage.</p>'),

        ('next', 'Next guides',
         '<ul>'
         '<li><a href="/pokedive/routes/">Routes, bosses &amp; legendaries</a> — all 9 biomes, guardians and Deep Items.</li>'
         f'<li><a href="/pokedive/haven/">Haven buildings, HMs &amp; items</a> — Rock Smash, {len(HELD_ITEMS)} Held Items, Everstone and damage math.</li>'
         f'<li><a href="/pokedive/best-pokemon/">Best Pokémon, starters &amp; types</a> — {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starters and no-immunity counters.</li>'
         '<li><a href="/pokedive/mobile/">Mobile, PWA &amp; offline limits</a> — landscape setup, 22 languages and HUD toggles.</li>'
         '<li><a href="/pokedive/shinies/">Shiny odds &amp; Day Care</a> — 1/200 odds, Gleam Incense and 3–5 IV breeding.</li>'
         '<li><a href="/guides/pokemon-games-like-megabonk/">Compare PokeBonk and PokéSurvivor</a> if you want horde-survival runs instead.</li>'
         '</ul>'),
    ]

    toc_ids = ['start', 'codes', 'which-game', 'progression', 'devices', 'save', 'friends']
    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections if i in toc_ids
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    faq_items = [
        ('Is a PokeDive code needed to play?',
         'No. The old REDDIT code was a closed-Beta access key retired in October 2026, and no active gift-code redemption list exists. Earn Poké Balls from alphas, guardians, dailies and the Route Notebook instead.',
         '#codes', 'Code details'),
        ('Where is the official PokeDive Wiki?',
         f'The official wiki lives at pokedive.com/en/wiki/ and pulls directly from game data for all {POKEDEX_TOTAL} Pokémon, moves, 9 routes, haven buildings and items. Use our route, haven and Apex tables for quick side-by-side planning.',
         '/pokedive/routes/', 'Routes & guardians'),
        ('How do you get Rock Smash and other HMs in PokeDive?',
         'Build Smeargle’s Studio in your haven. Level 1 teaches MO01 Rock Smash (breaks cracked rocks for secret rooms and shortcuts) and MO02 Flash; Level 2 unlocks MO03 Defog; Level 3 unlocks MO04 Surf. Taught HMs stay on that Pokémon permanently.',
         '/pokedive/haven/#hms', 'HM unlock table'),
        ('Can I play PokeDive on a phone or offline?',
         'Play in your mobile browser in landscape (22 client languages plus HUD hide toggles) or install it as a home-screen PWA. No native APK/IPA or offline mode exists because runs depend on live servers.',
         '/pokedive/mobile/', 'Mobile & PWA guide'),
        ('What are the PokeDive shiny odds?',
         'Patch v0.6 set the baseline shiny rate to 1 in 200 (early Beta was 2.5% / 1 in 40, with 5% reported for shiny-parent eggs). At Kecleon Shop Lv 4, Gleam Incense adds +25% personal shiny chance on rescues for 15 floors.',
         '/pokedive/shinies/', 'Shiny & Day Care guide'),
        ('Why does my Pokémon return to level 1 and unevolve back in town?',
         'Levels and evolutions apply only during an expedition (non-evolving Pokémon — or Pokémon carrying an Everstone — awaken at Lv 20 and Lv 40). Starting from a beaten guardian checkpoint (floor 26, 51, 76 or 101) keeps the level and items you had there; Dojo training, HMs and buildings are permanent.',
         '/pokedive/haven/#stats', 'Stats & evolution'),
    ]
    faq = '<section class="pd-faq" id="faq"><h2>Quick answers</h2>' + ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)} <a href="{u}">{escape(l)} →</a></p></details>'
        for q, a, u, l in faq_items
    ) + '</section>'

    recs = recommendations('pokedive')
    main = (
        f'<main id="main">{hero}{status}{tasks}{preview}{updates}'
        f'<div class="wrap pd-guide-wrap"><h2 class="pd-guide-title" id="full-guide">The full starting guide</h2>'
        f'<div class="article-layout">{toc}{prose}</div>{faq}{recs}</div></main>'
    )
    return page_shell('/pokedive/', title, desc, '/assets/pokedive/original-entry-1280.webp', 'hub', main, is_hub=True)


def build_routes():
    title = 'PokeDive Routes, Bosses & Legendaries: 9 Biomes'
    desc = 'Complete PokéDive route table: all 9 biomes, resources, terrain hazards, floor 25/50/75/100 legendary guardians, Deep Layer mechanics and Deep Items.'
    h1 = 'PokeDive routes, bosses & legendaries'

    biomes = [
        ('forest', 'Mossy Woods', 'Berries', 'Grass, Bug, Normal, Flying, Fairy, Poison', 'Tall grass / Shrine', 'Ancient Roots', 'Roots sprout under anyone standing still (catches enemies too)', 'Big Root · Ancient (doubled on tall grass)', 'Celebi, Virizion, Xerneas, Mew', 'Ogerpon, Fezandipiti', 'Enamorus, Tornadus', 'Zacian'),
        ('desert', 'Golden Canyon', 'Materials', 'Ground, Rock, Fighting, Steel, Normal, Dark', 'Quicksand / Obelisk', 'Canyon Sinkholes', 'Drifting sinkholes pull inward and hurt at the center; hit Pit Alpha from the edge', 'Wide Lens · Sinkhole (zones over sinkholes pull enemies)', 'Groudon, Landorus, Terrakion, Zygarde', 'Silvally', 'Regidrago', 'Koraidon'),
        ('swamp', 'Gloom Marsh', 'Berries', 'Poison, Water, Grass, Bug, Ghost, Dark, Ground', 'Rain and mud / Totem', 'Drowned Mire', 'Rolling toxic fog poisons you but hides you from enemies', 'Scope Lens · Mist (hits from inside fog crit)', 'Darkrai, Yveltal, Giratina, Mesprit', 'Munkidori, Marshadow', 'Spectrier', 'Eternatus'),
        ('ruins', 'Forgotten Ruins', 'Materials', 'Rock, Ground, Psychic, Ghost, Steel, Fighting', 'Loose slabs / Monolith', 'Sealed Crypt', 'Rune slabs light up in patterns and burst; Sentinel Alpha takes full damage only on lit slabs', 'Cell Battery · Rune (stronger moves on rune slabs)', 'Regirock, Registeel, Regigigas, Cobalion', 'Urshifu', 'Zamazenta', 'Mewtwo'),
        ('lava', 'Ember Crater', 'Materials', 'Fire, Rock, Ground, Dragon, Steel, Ghost, Dark', 'Geysers / Volcano landmark', 'Magma Chamber', 'Lava tide floods in cycles after a warning; hit Slag Alpha when the tide falls', 'Focus Band · Volcanic (each rising tide recharges a move)', 'Entei, Moltres, Heatran, Ho-Oh', 'Chi-Yu', 'Dialga', 'Reshiram'),
        ('shroom', 'Fungal Grove', 'Shards', 'Grass, Bug, Poison, Fairy, Psychic, Dark', 'Puffballs / Fairy ring', 'Deep Mycelium', 'Mushrooms burst every few seconds, poisoning nearby enemies; glowing rings revive fallen teammates', 'Choice Scarf · Fungal (nearby mushroom burst triggers frenzy)', 'Shaymin, Tapu Bulu, Tapu Lele, Cresselia', 'Azelf', 'Necrozma', 'Lunala'),
        ('ice', 'Frost Grotto', 'Shards', 'Ice, Water, Steel, Psychic, Fairy, Normal', 'Icy puddles / Ice spire', 'Deep Glacier', 'Ice sheets make both you and enemies slide; make Glacier Alpha crash into a wall to stun it', 'Rocky Helmet · Glacial (spikes deal 2× damage on ice)', 'Articuno, Regice, Kyurem, Glastrier', 'Uxie', 'Tapu Fini', 'Solgaleo'),
        ('sea', 'Sunken Reef', 'Shards', 'Water, Ice, Poison, Psychic, Flying', 'Currents / Shipwreck', 'Abyssal Trench', 'Riptide currents reverse periodically after a warning pulse', 'Muscle Band · Current (ramming on a current deals 2× damage)', 'Kyogre, Lugia, Suicune, Manaphy', 'Latias', 'Latios', 'Palkia, Rayquaza'),
        ('storm', 'Storm Plant', 'Shards', 'Electric, Steel', 'Lightning / Tesla coil', 'Turbine Hall', 'Lightning strikes in rapid clusters (hurts enemies too); hit Storm Alpha between strikes', 'Bright Powder · Storm (near-miss bolt instantly recharges dodge)', 'Zapdos, Raikou, Thundurus, Regieleki', 'Tapu Koko', 'Zeraora', 'Zekrom'),
    ]

    biome_cards = '<ul class="pd-biome-grid">' + ''.join(
        f'<li class="pd-biome-card">'
        f'<img class="px-art" src="/assets/pokedive/biomes/{slug}-160.webp" width="96" height="96" loading="{"eager" if idx < 4 else "lazy"}" alt="{escape(name)} biome tile in PokéDive">'
        f'<strong>{escape(name)}</strong><span>{escape(res)} · {escape(deep)}</span></li>'
        for idx, (slug, name, res, _, _, deep, *_rest) in enumerate(biomes)
    ) + '</ul>'

    route_rows = [
        [f'<strong>{escape(name)}</strong>', escape(res), escape(types), escape(haz), f'<strong>{escape(deep)}</strong>: {escape(dmech)}']
        for _, name, res, types, haz, deep, dmech, *_ in biomes
    ]

    guardian_rows = [
        [f'<strong>{escape(name)}</strong>', escape(f25), escape(f50), escape(f75), escape(f100)]
        for _, name, _, _, _, _, _, _, f25, f50, f75, f100 in biomes
    ]

    deep_item_rows = [
        [f'<strong>{escape(deep)}</strong> ({escape(name)})', escape(ditem)]
        for _, name, _, _, _, deep, _, ditem, *_ in biomes
    ]

    cadence_table = table(
        ['Floor', 'What spawns', 'Practical rule'],
        [
            ['Every floor', 'Biome enemies, occasional lost Pokémon or Kecleon shop', 'Bring a type advantage against the route’s main types; routes never switch mid-run and PokéDive has no type immunities.'],
            ['Every 5 floors', 'Alpha mini-boss', 'Stairs stay locked until the alpha falls. Drops 1 Heart Scale (kept even if you faint later).'],
            ['Every 10 floors', 'Escape Rope after the alpha', 'Takes you back to town with all loot and rescued Pokémon. Take it whenever your HP is low.'],
            ['Floor 25', 'Route Guardian (Legendary) + pre-room Escape Rope', 'Beating it drops 3 Heart Scales, locks in rescued Pokémon, and unlocks a Floor 26 starting checkpoint.'],
            ['Floor 26+', 'Deep Layer begins', 'Adds a stronger route hazard, an extra Pokémon type, a unique Deep Alpha and exclusive Deep Items.'],
            ['Floors 50, 75, 100', 'Guardians of the Deep', 'Different legendaries at each stop; after floor 100 the route continues endlessly.'],
        ],
        'Expedition floor cadence'
    )

    sections = [
        ('biomes', 'All 9 PokéDive routes & resources',
         '<p>Pick your route based on the resource your haven needs next: <strong>Berries</strong> (Mossy Woods, Gloom Marsh), <strong>Materials</strong> (Golden Canyon, Forgotten Ruins, Ember Crater), or <strong>Shards</strong> (Fungal Grove, Frost Grotto, Sunken Reef, Storm Plant). '
         'Because PokéDive has <strong>no type immunities</strong>, check <a href="/pokedive/best-pokemon/#route-counters">the 9-route type counter table and Apex spawns</a> before starting a deep push.</p>'
         + biome_cards
         + table(['Route', 'Resource', 'Main Pokémon types', 'Surface hazard / landmark', 'Deep Layer (Floor 26+)'], route_rows, 'All 9 PokéDive routes')),

        ('guardians', 'Legendary guardians by route (Floors 25, 50, 75 & 100)',
         '<p>Legendaries are the route guardians. One of the Floor 25 pool guards that room; deeper milestones spawn the fixed Floor 50, 75 and 100 bosses.</p>'
         + table(['Route', 'Floor 25 (one of)', 'Floor 50', 'Floor 75', 'Floor 100'], guardian_rows, 'Legendary guardians by route')
         + '<p class="notice"><strong>How to recruit a legendary:</strong> Beating a guardian gives a chance it stays at your haven. Each time a guardian escapes, your odds increase on the next clear. Bring a <strong>Razz Berry</strong> (+20% stay chance), <strong>Route Bait</strong> (choose your Floor 25 guardian) or <strong>Abyss Bait</strong> (choose Floor 125+ legendaries) from Kecleon Shop.</p>'),

        ('cadence', 'Floor cadence, Escape Ropes & checkpoints',
         '<p>There is no final floor in PokéDive. Survival depends on knowing when to extract rather than pushing one floor too far:</p>'
         + cadence_table
         + '<p><strong>Three ways to get an Escape Rope:</strong> (1) defeat the alpha on floors 10, 20, 30…; (2) use the camp rope before or after a guardian; (3) buy a bag Escape Rope at Kecleon Shop in your haven and stand still for 3 seconds on any non-Mansion floor (moving or taking a hit cancels it).</p>'),

        ('deep-items', 'All 9 Deep Layer exclusive items',
         '<p>Each Deep Layer (Floor 26+) adds one upgraded held item tied to that biome’s terrain mechanic:</p>'
         + table(['Deep Layer (Route)', 'Exclusive Deep Item & effect'], deep_item_rows, 'Deep Layer exclusive items')
         + f'<p>Looking for regular dungeon relics? See all <a href="/pokedive/haven/#held-items">{len(HELD_ITEMS)} Held Items &amp; {len(ROUTE_SHOP_ITEMS)} Route Shop consumables</a> in the Haven &amp; Items guide.</p>'),

        ('faq', 'Quick questions on routes & checkpoints',
         '<details><summary>How do you get a legendary in PokéDive?</summary><p>Beat the route guardian on floor 25, 50, 75 or 100. If it gets away, the next clear has higher odds of keeping it, and carrying a Razz Berry from Kecleon Shop adds +20%.</p></details>'
         '<details><summary>What happens if your whole party faints?</summary><p>You keep only part of your collected loot and lose rescued Pokémon picked up since your last beaten guardian. Heart Scales from alphas and guardians are kept, and fainted Pokémon return tired until healed at Audino’s Pokémon Center.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Routes, bosses &amp; legendaries</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>PokéDive has 9 endless routes with alphas every 5 floors, Escape Ropes every 10, legendary guardians on floors 25/50/75/100, and a Deep Layer starting on floor 26.</strong> '
        f'Farm Berries in Mossy Woods/Gloom Marsh, Materials in Golden Canyon/Forgotten Ruins/Ember Crater, and Shards in Fungal Grove/Frost Grotto/Sunken Reef/Storm Plant.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/routes/', title, desc, '/assets/pokedive/biomes/forest-160.webp', 'other', main)


def build_haven():
    title = 'PokeDive Haven Buildings, HMs, Items & Everstone'
    desc = f'PokéDive haven guide: 14 buildings Lv 1–4, 4 HMs, {len(HELD_ITEMS)} Held Items, {len(ROUTE_SHOP_ITEMS)} Route Shop items, Everstone, Café dishes and 65/35 combat stats.'
    h1 = 'PokeDive haven buildings, HMs & items'

    prod_table = table(
        ['Building', 'Best worker types', 'Lv 1', 'Lv 2', 'Lv 3', 'Lv 4'],
        [
            ['<strong>Berry Patch</strong> (Berries)', 'Grass, Water, Bug, Ground', '2 slots; cap 30', '3 slots; cap 60', '4 slots; cap 120', '5 slots; cap 720 (~9h) + byproducts'],
            ['<strong>Quarry</strong> (Materials)', 'Rock, Ground, Fire, Fighting, Steel', '2 slots; cap 15', '3 slots; cap 30', '4 slots; cap 60', '5 slots; cap 360 (~9h) + byproducts'],
            ['<strong>Shard Grotto</strong> (Shards)', 'Electric, Psychic, Ice, Fairy, Ghost, Dragon', '2 slots; cap 30', '3 slots; cap 60', '4 slots; cap 120', '5 slots; cap 720 (~9h) + byproducts'],
            ['<strong>Gold Mine</strong> (Poké, max 1)', 'Dark, Steel, Rock, Ground, Dragon', '2 slots; cap 80 (~8h)', '3 slots; cap 120 (~8h)', '4 slots; cap 160 (~8h)', '5 slots; cap 225 (~9h)'],
            ['<strong>House</strong> (Beds)', 'Any rescued Pokémon', '2 beds', '3 beds', '4 beds', '6 beds'],
        ],
        'Production buildings and houses Lv 1 to 4'
    )

    def keeper_cell(slug, name, role):
        return (
            f'<div class="pd-keeper-cell">'
            f'<img class="px-art" src="/assets/pokedive/keepers/{slug}-40.webp" width="40" height="40" loading="lazy" alt="{escape(name)} keeper portrait">'
            f'<div><strong>{escape(role)}</strong><br><small>Keeper: {escape(name)}</small></div></div>'
        )

    places_table = table(
        ['Building & keeper', 'Lv 1', 'Lv 2', 'Lv 3', 'Lv 4'],
        [
            [keeper_cell('spinda', 'Spinda', "Spinda’s Café"), 'Moomoo Milk & Spicy Curry', '+ Malasada & Sitrus Pie', '2 dishes/run + Gourmet Juices', '3 dishes/run + Summit Tea'],
            [keeper_cell('makuhita', 'Makuhita', 'Makuhita Dojo'), 'Up to 3 sessions (+12% HP/Dmg)', 'Up to 5 sessions (+20%) + IV Forge', 'Up to 8 sessions (+32%) + full IV Forge', '—'],
            [keeper_cell('smeargle', 'Smeargle', "Smeargle’s Studio"), 'MO01 Rock Smash & MO02 Flash', 'MO03 Defog', 'MO04 Surf', '—'],
            [keeper_cell('unown', 'Unown', 'Unown Library'), 'Shelf 1: Reflexes, Leech, Thorns, Ram', 'Shelf 2: Overload, Frenzy', 'Shelf 3: Split Shot, Second Wind', 'Shelf 4: Treasure Hunter, Deep Shield'],
            [keeper_cell('kecleon', 'Kecleon', 'Kecleon Shop'), 'Revive Seed, Elixir, Razz Berry', '+ Scroll & Route Bait', '20% cheaper + Habitat Incense', '+ Star Incense, Abyss Bait, Gleam Incense'],
            [keeper_cell('audino', 'Audino', "Audino’s Center"), 'Heals fainted Pokémon (scales by depth)', 'Half cost & half tiredness duration', 'Cost −25% again', 'Free healing'],
            [keeper_cell('bellossom', 'Bellossom', "Bellossom’s Herbalist"), 'Mints for 10 leaves; trade 3→1', 'Trade 2 leaves→1', 'Trade 3 leaves→2', 'Trade 1 leaf→1'],
            [keeper_cell('chansey', 'Chansey', 'Chansey Day Care'), '1 pair; 1 egg / 2h; inherits 3 IVs', '1 egg / 90m; always inherits a nature', '2 pairs; 1 egg / 1h; inherits 4 IVs', '3 pairs; inherits 5 IVs'],
            [keeper_cell('dodrio', 'Dodrio', 'Dodrio Outpost'), '1 team of 3; Easy & Medium', '2 teams; unlocks Hard', '3 teams; unlocks Expert', '3 teams; +20% loot & Star Piece chance on Expert'],
        ],
        'Special keeper buildings Lv 1 to 4'
    )

    hms_table = table(
        ['HM', 'Unlock requirement', 'Dungeon effect'],
        [
            ['<strong>MO01 Rock Smash</strong>', "Smeargle’s Studio Lv 1", 'Breaks cracked dungeon rocks to open secret rooms and shortcuts.'],
            ['<strong>MO02 Flash</strong>', "Smeargle’s Studio Lv 1", 'Expands your light radius on dark floors.'],
            ['<strong>MO03 Defog</strong>', "Smeargle’s Studio Lv 2", 'Extends visibility on foggy floors.'],
            ['<strong>MO04 Surf</strong>', "Smeargle’s Studio Lv 3", 'Water terrain no longer slows your movement.'],
        ],
        'Smeargle Studio HMs'
    )

    dishes_table = table(
        ['Dish', 'Café Lv', 'Full-expedition buff'],
        [
            ['Moomoo Milk', 'Lv 1', '+25 max HP'],
            ['Spicy Curry', 'Lv 1', '+12% damage'],
            ['Malasada', 'Lv 2', 'Start with a random upgrade item'],
            ['Sitrus Pie', 'Lv 2', '+20% experience'],
            ['Explorer Juice', 'Lv 3', 'Reveals chests & stairs in first segment + 15% in-run item drops'],
            ['Fauna Shake', 'Lv 3', 'Improves rarity of personal rescues (no shiny boost)'],
            ['Bond Feast', 'Lv 3', '2× Bond and Forge Charge for the run'],
            ['Summit Tea', 'Lv 4', 'Immune to first status from each boss + 1 extra Kecleon offer'],
        ],
        'Spinda Café dishes'
    )

    bag_table = table(
        [f'Bag item ({len(BAG_ITEMS)} total)', 'Use before / during expedition'],
        [[f'<strong>{escape(k)}</strong>', escape(v)] for k, v in BAG_ITEMS],
        'Kecleon Shop bag items including Everstone'
    )

    held_table = table(
        [f'Held item ({len(HELD_ITEMS)} total)', 'Effect name', 'In-run bonus (stacks up to cap)', 'Unlock source'],
        [[f'<strong>{escape(n)}</strong>', escape(eff), escape(desc_t), escape(src)] for n, eff, desc_t, src in HELD_ITEMS],
        'All 22 PokéDive held items and Unown Library unlocks'
    )

    route_shop_table = table(
        ['Category', f'Route shop item ({len(ROUTE_SHOP_ITEMS)} total)', 'Effect inside the dungeon'],
        [[escape(cat), f'<strong>{escape(n)}</strong>', escape(d)] for cat, n, d in ROUTE_SHOP_ITEMS],
        'All 14 route Kecleon shop consumables'
    )

    sections = [
        ('production', 'Production buildings, Houses & worker types',
         '<p>Build a <strong>Berry Patch</strong>, <strong>Quarry</strong>, <strong>Shard Grotto</strong> and enough <strong>Houses</strong> before rushing specialty shops. Normal and Flying types can work in any production building, but at slower speed than matched types. Pokémon without a house bed stay in the shed and cannot work.</p>'
         + prod_table),

        ('places', 'All 9 keeper buildings (Lv 1–4 upgrades)',
         '<p>You can build one of each keeper building. Higher upgrade tiers require reaching deeper expedition floors.</p>'
         + places_table),

        ('hms', 'How to unlock Rock Smash & all 4 HMs',
         '<p><strong>Build Smeargle’s Studio to teach permanent HMs.</strong> Once taught, a Pokémon keeps its HM across every future expedition; you do not have to re-teach it after returning to town.</p>'
         + hms_table),

        ('prep', f"Spinda’s Café dishes & all {len(BAG_ITEMS)} Kecleon Bag items (incl. Everstone)",
         '<p>Café dishes last the entire expedition (up to 3 dishes at Café Lv 4). Pair dishes with Kecleon bag items — including the <strong>Everstone</strong> for keeping an unevolved favorite while triggering Lv 20/40 awakening boosts:</p>'
         + dishes_table + bag_table),

        ('held-items', f'All {len(HELD_ITEMS)} Held Items (Unown Library) & {len(ROUTE_SHOP_ITEMS)} Route Shop items',
         '<p>Held items drop inside expeditions and last for that run; duplicates stack up to a cap. Upgrade <strong>Unown Library Lv 1–4</strong> to add the 10 strongest late-game relics (such as <strong>Loaded Dice</strong>, <strong>Choice Scarf</strong>, <strong>Big Root</strong> and <strong>Safety Goggles</strong>) into your drop pool:</p>'
         + held_table
         + '<p><strong>Kecleon Shop on the route</strong> appears on random floors with three items for sale (prices scale with floor depth):</p>'
         + route_shop_table),

        ('stats', 'Combat stats, 65%/35% damage, mints & evolution',
         '<ul>'
         '<li><strong>No physical/special move split:</strong> Basic attacks, both specials and your ultimate all scale off <strong>65% of your higher attack stat + 35% of the lower one</strong>. Check the physical / special / mixed tag under the Damage bar.</li>'
         '<li><strong>Four haven bars:</strong> HP = survivability; Damage = 65/35 attack blend; Damage Taken = average of Defense and Sp. Def (lower is better); Speed = movement speed only (does not speed up attacks or cooldowns).</li>'
         '<li><strong>Natures vs Mints:</strong> Mints from Bellossom’s Herbalist change battle stats, but the Pokémon keeps its original nature name — and Chansey Day Care inherits the <em>original</em> nature, not the mint.</li>'
         '<li><strong>IVs &amp; Dojo:</strong> Every stat has a 0–31 IV (main attack IV weighs nearly 2× the off-stat). Makuhita Dojo adds permanent HP and Damage up to +32% (8 sessions at Lv 3) and unlocks IV Forge at Lv 2.</li>'
         '<li><strong>Expedition-only evolution &amp; Everstone:</strong> Pokémon evolve mid-run at their Pokédex level (up to 2 evolutions per run) and revert back in town. Non-evolving Pokémon — or Pokémon carrying an <strong>Everstone</strong> from Kecleon Shop — <strong>awaken at Lv 20 and Lv 40</strong> instead. Final forms start stronger on floor 1; see <a href="/pokedive/best-pokemon/">the Apex Pokémon &amp; no-immunity type guide</a> for team picks.</li>'
         '</ul>'),

        ('faq', 'Quick questions on haven, HMs & Everstone',
         '<details><summary>Do HMs like Rock Smash disappear after an expedition?</summary><p>No. HMs taught at Smeargle’s Studio stay on that Pokémon permanently across all future expeditions, alongside Makuhita Dojo training and building upgrades.</p></details>'
         '<details><summary>Does Attack or Sp. Atk matter for specific moves in PokéDive?</summary><p>No. There are no separate physical or special moves. Every attack uses 65% of your Pokémon’s higher attack stat and 35% of the other.</p></details>'
         '<details><summary>What does Everstone do in PokéDive?</summary><p>Buying an Everstone at Kecleon Shop stops your Pokémon from evolving during the expedition and triggers its power awakening instead. The Everstone is only consumed if it actually prevents an evolution.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Haven, HMs &amp; items</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Build production buildings and Houses first, unlock MO01 Rock Smash at Smeargle’s Studio Lv 1, and prioritize Unown Library Lv 1–4 to unlock late-game Held Items like Loaded Dice and Safety Goggles.</strong> '
        f'Every attack scales off 65% of the higher attack stat + 35% of the lower one, and carrying an Everstone triggers awakening instead of mid-run evolution.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/haven/', title, desc, '/assets/pokedive/keepers/smeargle-40.webp', 'other', main)


def build_best_pokemon():
    title = 'PokeDive Best Pokémon: Apex List, Starters & Types'
    desc = f'PokéDive best Pokémon & starters by official Pokédex rarity: all {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starter finals, Garchomp floors and the 18-type no-immunity chart.'
    h1 = 'PokeDive best Pokémon, starters & type counters'

    def mon_card(slug, name, sub, alt_txt):
        return (
            f'<li class="pd-mon-card">'
            f'<img class="px-art" src="/assets/pokedive/pokemon/{slug}-40.webp" width="40" height="40" loading="eager" alt="{escape(alt_txt)}">'
            f'<div><strong>{escape(name)}</strong><span>{escape(sub)}</span></div></li>'
        )

    starter_cards = '<ul class="pd-mon-grid">' + ''.join([
        mon_card('charizard', 'Charizard (Charmander)', 'Apex · Fire / Flying', 'Charizard 40px pixel portrait from PokeDive'),
        mon_card('typhlosion', 'Typhlosion (Cyndaquil)', 'Apex · Fire', 'Typhlosion 40px pixel portrait from PokeDive'),
        mon_card('swampert', 'Swampert (Mudkip)', 'Apex · Water / Ground', 'Swampert 40px pixel portrait from PokeDive'),
        mon_card('infernape', 'Infernape (Chimchar)', 'Apex · Fire / Fighting', 'Infernape 40px pixel portrait from PokeDive'),
        mon_card('delphox', 'Delphox (Fennekin)', 'Apex · Fire / Psychic', 'Delphox 40px pixel portrait from PokeDive'),
    ]) + '</ul>'

    apex_feature_cards = '<ul class="pd-mon-grid">' + ''.join([
        mon_card('garchomp', 'Garchomp (#445)', 'Apex · Dragon / Ground · F94+', 'Garchomp 40px pixel portrait from PokeDive'),
        mon_card('dragonite', 'Dragonite (#149)', 'Apex · Dragon / Flying · 5 routes', 'Dragonite 40px pixel portrait from PokeDive'),
        mon_card('metagross', 'Metagross (#376)', 'Apex · Steel / Psychic · 7 routes', 'Metagross 40px pixel portrait from PokeDive'),
        mon_card('tyranitar', 'Tyranitar (#248)', 'Apex · Rock / Dark · 6 routes', 'Tyranitar 40px pixel portrait from PokeDive'),
        mon_card('volcarona', 'Volcarona (#637)', 'Apex · Bug / Fire · 3 routes', 'Volcarona 40px pixel portrait from PokeDive'),
    ]) + '</ul>'

    starter_rows = [
        [
            f'<strong>{escape(s["starter"])}</strong> → {escape(s["final"])}',
            f'<span class="pd-badge{" epic" if s["rarity"] != "Apex" else ""}">{escape(s["rarity"])}</span>',
            escape(' / '.join(s['types'])),
            escape(', '.join(s['biomes'])),
        ]
        for s in STARTERS_LIST
    ]

    route_counter_rows = [
        ['<strong>Mossy Woods</strong> (Berries)', 'Grass, Bug, Normal, Flying, Fairy, Poison', '<strong>Fire, Ice, Flying, Steel</strong> (Fire sweeps Grass & Bug)', 'Grass, Fighting, Dark'],
        ['<strong>Golden Canyon</strong> (Materials)', 'Ground, Rock, Fighting, Steel, Normal, Dark', '<strong>Water, Grass, Fighting, Ground</strong> (Swampert & Infernape cover 4 of 6)', 'Fire, Electric, Poison'],
        ['<strong>Gloom Marsh</strong> (Berries)', 'Poison, Water, Grass, Bug, Ghost, Dark, Ground', '<strong>Ground, Psychic, Fire, Ice</strong> (Ground hits Poison hard with no immunities)', 'Fairy, Grass, Fighting'],
        ['<strong>Forgotten Ruins</strong> (Materials)', 'Rock, Ground, Psychic, Ghost, Steel, Fighting', '<strong>Water, Ground, Dark, Ghost</strong> (Watch Fighting & Psychic incoming hits)', 'Normal, Poison, Electric'],
        ['<strong>Ember Crater</strong> (Materials)', 'Fire, Rock, Ground, Dragon, Steel, Ghost, Dark', '<strong>Water, Ground, Fighting</strong> (Swampert & Garchomp shine here)', 'Grass, Bug, Ice, Steel'],
        ['<strong>Fungal Grove</strong> (Shards)', 'Grass, Bug, Poison, Fairy, Psychic, Dark', '<strong>Fire, Flying, Steel, Poison</strong> (Fire/Flying & Bug/Fire clear fast)', 'Fighting, Dragon, Water'],
        ['<strong>Frost Grotto</strong> (Shards)', 'Ice, Water, Steel, Psychic, Fairy, Normal', '<strong>Fighting, Fire, Electric, Steel</strong> (Infernape & Magnezone counter Ice/Steel)', 'Dragon, Grass, Flying'],
        ['<strong>Sunken Reef</strong> (Shards)', 'Water, Ice, Poison, Psychic, Flying', '<strong>Electric, Rock, Grass, Dark</strong> (Electric hits Water & Flying hard)', 'Fire, Ground, Fighting'],
        ['<strong>Storm Plant</strong> (Shards)', 'Electric, Steel', '<strong>Ground, Fire, Fighting</strong> (Ground hits both Electric & Steel super effectively)', 'Water, Flying, Ice'],
    ]

    no_imm_rows = [
        ['Normal → Ghost', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Fighting → Ghost', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Ghost → Normal', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Ground → Flying', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Electric → Ground', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Poison → Steel', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Psychic → Dark', 'No effect (0×)', 'Not very effective (hits weakly)'],
        ['Dragon → Fairy', 'No effect (0×)', 'Not very effective (hits weakly)'],
    ]

    type_rows = [
        [f'<strong>{escape(t["type"])}</strong>', escape(t['super_effective']), escape(t['not_very_effective']), escape(t['weak_to']), escape(t['resists'])]
        for t in TYPE_CHART
    ]

    apex_rows = [
        [f'#{p["dex_no"]:04d}', f'<strong>{escape(p["name"])}</strong>', escape(' / '.join(p['types'])), escape(', '.join(p['biomes']))]
        for p in APEX_LIST
    ]

    sections = [
        ('starters', f'Best starters: {len(APEX_STARTERS)} Apex finals vs {len(EPIC_STARTERS)} Epic finals',
         f'<p>Across the {len(STARTERS_LIST)} Gen 1–9 starter lines in the official PokéDive Pokédex, exactly <strong>{len(APEX_STARTERS)} final evolutions</strong> sit in the <strong>Apex</strong> rarity tier (one tier below Legendary, alongside pseudo-legendaries) while the remaining {len(EPIC_STARTERS)} sit in <strong>Epic</strong>. '
         f'Because <strong>Fire</strong> sweeps your opening Mossy Woods runs and <strong>Water/Ground</strong> dominates Golden Canyon, Forgotten Ruins and Ember Crater, <strong>Mudkip (Swampert)</strong>, <strong>Chimchar (Infernape)</strong> and <strong>Charmander (Charizard)</strong> are the cleanest early-to-late picks:</p>'
         + starter_cards
         + '<p class="notice"><strong>Progression tip:</strong> Rescuing a final evolution directly on a deep floor starts with higher Floor-1 stats than bringing a first-stage starter from Floor 1. Train your main at <a href="/pokedive/haven/#places">Makuhita Dojo (+32% HP/Damage)</a> and focus on its higher attack stat IV (weighted 65% in damage).</p>'
         + table(['Starter → Final form', 'Official rarity', 'Final types', 'Wild rescue routes (final form)'], starter_rows, 'All 27 Gen 1 to 9 starter final forms in PokéDive')),

        ('route-counters', 'Best types to bring on all 9 routes',
         '<p>Routes never change enemy types mid-expedition, so matching your Pokémon’s type to the route matters more than chasing a single universal carry. Use this matrix alongside the <a href="/pokedive/routes/">9-route guardian guide</a>:</p>'
         + table(['Route (resource)', 'Main enemy types', 'Best attacking types to bring', 'Avoid bringing (weak on route)'], route_counter_rows, 'Best counter types for all 9 PokéDive routes')),

        ('no-immunities', f'PokéDive’s no-immunity rule & full {len(TYPE_CHART)}-type chart',
         '<p><strong>In PokéDive, nothing is immune to any type.</strong> Every matchup that deals zero damage in the main-series games deals reduced ("not very effective") damage here instead. That means Ground can still damage Flying enemies, Electric still damages Ground enemies, and you can never rely on a Ghost or Flying immunity to ignore hits:</p>'
         + table(['Matchup', 'Main-series Pokémon', 'PokéDive rule'], no_imm_rows, 'Main-series immunities changed to resistances in PokéDive')
         + table(['Type', 'Hits hard (Super effective)', 'Hits weakly (Not very effective)', 'Careful against (Weak to)', 'Holds up well (Resists)'], type_rows, 'Complete 18-type PokéDive matchup chart')),

        ('apex-roster', f'All {len(APEX_LIST)} official Apex Pokémon & where to rescue them',
         f'<p>The official {ext(WIKI_URL, "PokéDive Pokédex")} classifies its {POKEDEX_TOTAL} Pokémon into six rarity tiers: <strong>Legendary (88)</strong>, <strong>Apex ({len(APEX_LIST)})</strong>, <strong>Epic (158)</strong>, <strong>Rare (266)</strong>, <strong>Uncommon (205)</strong> and <strong>Common (191)</strong>. '
         f'Apex Pokémon are the top non-legendary targets for deep runs (including pseudo-legendaries, Ultra Beasts and Paradox forms). For example, <strong>Garchomp (#0445)</strong> spawns as a <em>Frequent</em> rescue from <strong>Floor 94+</strong> in Golden Canyon, Gloom Marsh, Forgotten Ruins and Ember Crater — or you can rescue Gible earlier and evolve it mid-run (Gible Lv 24 → Gabite Lv 48 → Garchomp):</p>'
         + apex_feature_cards
         + table(['Dex #', f'Apex Pokémon ({len(APEX_LIST)} total)', 'Types', 'Routes where it spawns'], apex_rows, 'All 63 official Apex rarity Pokémon in PokéDive')),

        ('faq', 'Quick questions on best Pokémon & types',
         '<details><summary>What are the best starters in PokéDive?</summary><p>Five Gen 1–9 starters reach the official Apex rarity tier at final evolution: Mudkip (Swampert), Chimchar (Infernape), Charmander (Charizard), Cyndaquil (Typhlosion) and Fennekin (Delphox). Charmander/Chimchar clear early Mossy Woods fastest, while Mudkip covers Golden Canyon, Forgotten Ruins and Ember Crater.</p></details>'
         '<details><summary>How do you get Garchomp in PokéDive?</summary><p>Garchomp is an Apex Dragon/Ground Pokémon that appears frequently as a lost rescue starting on Floor 94 in Golden Canyon, Gloom Marsh, Forgotten Ruins and Ember Crater. You can also hatch it via Chansey Day Care, pull it from Poké Balls, or evolve Gible mid-run (Lv 24 Gabite, Lv 48 Garchomp).</p></details>'
         '<details><summary>Are there type immunities in PokéDive?</summary><p>No. Official PokéDive type rules remove all immunities — matchups that have no effect in main-series Pokémon (such as Ground vs Flying or Electric vs Ground) simply hit weakly instead.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Best Pokémon, starters &amp; types</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Five starter finals sit in PokéDive’s official Apex rarity tier — Charizard, Typhlosion, Swampert, Infernape and Delphox — alongside {len(APEX_LIST) - len(APEX_STARTERS)} other Apex powerhouses like Garchomp, Metagross and Dragonite.</strong> '
        f'Pick Fire for early Mossy Woods, Water/Ground for Canyon/Crater, and remember that PokéDive removes all type immunities.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/best-pokemon/', title, desc, '/assets/pokedive/pokemon/garchomp-40.webp', 'other', main)


def build_mobile():
    # Protected metadata (00 §5A): exact title, description, H1, canonical
    title = 'PokeDive Mobile: Browser, PWA & Offline Limits'
    desc = 'Choose the original PokeDive mobile browser route, understand PWA versus APK or IPA, and check landscape, connection and guest-save limitations.'
    h1 = 'PokeDive mobile: browser, PWA & offline limits'

    quick_table = table(
        ['Your goal', 'Recommended route', 'Important limit'],
        [
            ['Play on Android or iPhone', f'{ext(GAME_URL, "pokedive.com/en/")} in landscape mode', 'Official browser client supports 22 languages across NA, SA and Asia servers.'],
            ['Full-screen home-screen icon', 'Install as a Progressive Web App (PWA) from your browser or in-game Settings', 'A PWA launches the live website; it is not a native APK or IPA download.'],
            ['Play offline', 'Keep an active internet connection', 'Server-side processes prevent fully offline play even when installed as a PWA.'],
            ['Keep your save across devices', 'Register/link an account before switching browsers', 'Guest saves stay tied to the original browser profile; do not clear site data.'],
        ],
        'Mobile route comparison'
    )

    mob_fig = (
        '<figure class="game-image" data-game-image="pd-mobile">'
        '<a href="/assets/pokedive/mobile-landscape-960.webp" target="_blank" rel="noopener" aria-label="Open full image">'
        '<img src="/assets/pokedive/mobile-landscape-800.webp" '
        'srcset="/assets/pokedive/mobile-landscape-800.webp 800w, /assets/pokedive/mobile-landscape-960.webp 960w" '
        'sizes="(max-width: 800px) calc(100vw - 36px), 960px" width="960" height="540" loading="lazy" '
        'alt="PokeDive original English menu at a landscape touch viewport"></a></figure>'
    )

    sections = [
        ('landscape', 'Mobile startup checklist (landscape first)',
         mob_fig
         + '<ol>'
         f'<li>Open {ext(GAME_URL, "pokedive.com/en/")} in Chrome, Safari or your default mobile browser (or pick any of the 22 supported client languages from the entry bar).</li>'
         '<li>Rotate your phone to <strong>landscape</strong> before starting so buttons and dungeon panels fit comfortably.</li>'
         '<li>Complete the human-verification check, then choose guest play or sign in to an account.</li>'
         '<li>If a starter confirmation button sits below the fold on smaller screens, scroll inside the selection panel before tapping back.</li>'
         '</ol>'),

        ('install', 'PWA vs APK / IPA downloads',
         '<p>PokéDive offers a <strong>Progressive Web App (PWA)</strong> install option via your browser’s <em>Add to Home Screen / Install app</em> action or in-game Settings. Installing the PWA removes browser toolbars and adds a home-screen icon while still loading the live web client.</p>'
         '<p>There is <strong>no official Android APK or iOS IPA</strong> distributed through third-party download sites. Avoid unofficial APK mirrors — they cannot give you offline play and risk your account credentials.</p>'),

        ('offline', 'Online server requirement & save safety',
         '<p><strong>PokéDive requires an active internet connection.</strong> Even with a PWA icon on your home screen, core game logic and progression run through live servers (with North America, South America and Asia regions available to reduce latency).</p>'
         '<p>If your connection drops mid-dungeon, avoid wiping browser storage or reinstalling the PWA, as that can erase an unlinked guest session.</p>'),

        ('touch', 'Fixing cramped UI, HUD clutter & lag',
         '<ul>'
         '<li><strong>Cramped phone screen:</strong> Open in-game HUD settings to adjust HUD size and toggle <strong>Hide minimap</strong> (floor objectives stay visible), <strong>Hide player card</strong> or <strong>Hide quick messages</strong> to free up dungeon space.</li>'
         '<li><strong>High ping or rubber-banding:</strong> Switch to the closest server region (NA, SA or Asia) in settings and stay on stable Wi-Fi or 5G.</li>'
         '<li><strong>Awkward town building placement:</strong> Rotate strictly to landscape and keep browser text scaling at 100% so touch targets align cleanly.</li>'
         f'<li><strong>Persistent crashes or login loops:</strong> Note your device model, browser version and timestamp, then report it on the {ext(DISCORD_URL, "official PokéDive Discord")} instead of clearing guest data.</li>'
         '</ul>'),

        ('faq', 'Quick questions on mobile & offline play',
         '<details><summary>Can you count on offline play?</summary><p>No — PokéDive requires an active internet connection. Even when installed as a home-screen PWA, expeditions and saves run through live NA, SA and Asia servers.</p></details>'
         '<details><summary>Is there an official PokeDive APK or App Store download?</summary><p>No official Android APK or iOS App Store binary exists. Play directly at pokedive.com/en/ in landscape or install the browser PWA from Add to Home Screen.</p></details>'),

        ('next', 'Continue with the right guide',
         '<p>Ready to dive? Check <a href="/pokedive/routes/">all 9 routes and legendary guardians</a>, plan your <a href="/pokedive/haven/">haven buildings, Everstone and Held Items</a>, pick from the <a href="/pokedive/best-pokemon/">63 Apex Pokémon and type counters</a>, or check <a href="/pokedive/shinies/">shiny odds</a>.</p>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose"><div id="choose">' + quick_table + '</div>' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Mobile, PWA &amp; offline limits</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Play PokéDive on mobile in landscape via pokedive.com/en/ (22 client languages), or install it as a home-screen PWA.</strong> '
        f'There is no official APK/IPA download and no offline mode — use the HUD hide toggles on smaller screens and link an account before switching browsers.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/mobile/', title, desc, '/assets/pokedive/mobile-landscape-960.webp', 'platform', main)


def build_shinies():
    # Protected metadata (00 §5A): exact title, description, H1, canonical
    title = 'PokeDive Shinies: Reported Odds & Identification'
    desc = 'Understand PokeDive’s developer-reported shiny odds, the dated dungeon display issue, shiny-parent egg chances, and what to check before releasing.'
    h1 = 'PokeDive shinies: reported odds & identification'

    odds_table = table(
        ['Source / boost', 'Rate or modifier', 'Conditions & practical notes'],
        [
            ['Baseline shiny rate (v0.6+)', '<strong>1 in 200 (0.5%)</strong>', 'Updated from the early Beta rate in the v0.6 global-servers patch.'],
            ['Early Beta baseline (historical)', '2.5% (1 in 40)', 'Earlier Beta figure; kept here so you know why older guides cite 1 in 40.'],
            ['Egg with a shiny parent (Beta note)', '5% (1 in 20)', 'Applies when at least one parent in Chansey Day Care is shiny; check current in-game Day Care notes after patches.'],
            ['<strong>Gleam Incense</strong> (Kecleon Shop Lv 4)', '<strong>+25% personal shiny chance</strong>', 'Applies to rescued Pokémon for 15 floors. Buy at Kecleon Shop Lv 4 before a deep rescue run.'],
            ['<strong>Fauna Shake</strong> (Spinda’s Café Lv 3)', '<strong>No shiny boost</strong>', 'Improves species rarity on rescues only — do not buy it expecting extra shinies.'],
        ],
        'PokéDive shiny rates and boosts'
    )

    daycare_table = table(
        ['Chansey Day Care level', 'Active pairs', 'Egg timer', 'Inherited traits'],
        [
            ['Lv 1', '1 pair', 'Every 2 hours', 'Baby inherits 3 IVs'],
            ['Lv 2', '1 pair', 'Every 90 minutes', 'Always inherits a nature (original nature, not mint)'],
            ['Lv 3', '2 pairs', 'Every 1 hour', 'Baby inherits 4 IVs'],
            ['Lv 4', '3 pairs', 'Every 1 hour', 'Baby inherits 5 IVs'],
        ],
        'Chansey Day Care upgrade levels'
    )

    shiny_fig = (
        '<figure class="game-image" data-game-image="pd-shiny">'
        '<a href="/assets/pokedive/grovyle-shiny-40.webp" target="_blank" rel="noopener" aria-label="Open full image">'
        '<img class="px-art" src="/assets/pokedive/grovyle-shiny-40.webp" width="40" height="40" loading="lazy" '
        'alt="Original shiny Grovyle portrait in PokeDive, with a blue head and red belly"></a></figure>'
    )

    sections = [
        ('odds', 'Current shiny odds, Gleam Incense & Fauna Shake',
         '<p>Patch v0.6 adjusted PokéDive’s baseline shiny rate to <strong>1 in 200 (0.5%)</strong>, replacing the earlier Beta rate of <strong>2.5% (1 in 40)</strong>. To boost shiny rescues on long runs, upgrade <strong>Kecleon Shop to Lv 4</strong> and carry <strong>Gleam Incense</strong> (+25% personal shiny chance on rescued Pokémon for 15 floors).</p>'
         + odds_table
         + '<p class="notice"><strong>Common trap:</strong> Spinda’s Café <strong>Fauna Shake</strong> (Lv 3) explicitly raises rescue <em>rarity</em> with <strong>no shiny boost</strong>. Use Gleam Incense for shiny hunting, and Habitat Incense if you want unowned species.</p>'),

        ('identify', 'How to identify a shiny before releasing',
         shiny_fig
         + '<p><img class="px-art" src="/assets/pokedive/grovyle-normal-40.webp" width="40" height="40" loading="lazy" alt="Normal Grovyle portrait from PokeDive: green head and red belly"> '
         'Normal Grovyle (green) vs shiny Grovyle (blue above), shown at native 40×40 pixel size.</p>'
         '<ol>'
         '<li>Do not judge shiny status solely from a tiny dungeon sprite — early builds had a dungeon-color display bug where shinies only showed correctly back in town.</li>'
         '<li>Extract with an Escape Rope and inspect the Pokémon’s details panel and shiny marker inside your haven before releasing duplicates for Heart Scales.</li>'
         '<li>Verify both the portrait color and the status badge if a species has a subtle shiny palette.</li>'
         '</ol>'),

        ('daycare', 'Breeding shinies & IVs at Chansey Day Care',
         '<p>Upgrade <strong>Chansey Day Care</strong> to speed up egg timers and pass down up to 5 IVs plus an original nature. Remember that Bellossom’s Herbalist mints change battle stats only — offspring always inherit the parent’s <em>original</em> nature.</p>'
         + daycare_table),

        ('keep', 'Keeping, breeding or replacing a shiny',
         '<ul>'
         '<li><strong>For collection:</strong> Keep any suspected shiny until you verify its details panel back in town.</li>'
         '<li><strong>For egg hunting:</strong> Keep a shiny parent in Chansey Day Care (Lv 3–4 lets you run 2–3 pairs per hour while passing 4–5 IVs).</li>'
         '<li><strong>For deep runs:</strong> Judge combat strength by official rarity (<a href="/pokedive/best-pokemon/">Apex &amp; Legendary roster</a>), IVs (especially the higher of Attack / Sp. Atk, which weighs 65% of damage), original or minted nature, and Makuhita Dojo training — shiny color alone does not boost damage.</li>'
         '</ul>'),

        ('chance', 'Why long dry streaks are normal',
         '<p>Independent rolls have no guaranteed pity floor at the denominator. At <strong>1 in 200 (0.5%)</strong>, running 200 rolls still leaves a <strong>36.7% chance</strong> of seeing zero shinies (0.995<sup>200</sup>). Even at the older 1 in 40 (2.5%) rate, 40 rolls still had a 36.3% dry-streak chance.</p>'
         f'<p>Stacking <strong>Gleam Incense</strong> on 15-floor rescue pushes and running 3 pairs at <strong>Chansey Day Care Lv 4</strong> are the most reliable ways to raise your total shiny rolls per hour. Check the {ext(WIKI_URL, "official PokéDive Wiki")} for per-species spawn floors.</p>'),

        ('faq', 'Quick questions on shinies & breeding',
         '<details><summary>Keep, breed or replace?</summary><p>Keep any suspected shiny until verified in town, place shiny parents in Chansey Day Care Lv 3–4 to hatch 4–5 IV eggs faster, and judge deep-run mains by IVs, nature and Makuhita Dojo training rather than shiny color.</p></details>'
         '<details><summary>Does Fauna Shake increase shiny odds in PokéDive?</summary><p>No. Spinda’s Café Fauna Shake improves species rarity on personal rescues with no shiny boost — buy Gleam Incense at Kecleon Shop Lv 4 for +25% shiny chance over 15 floors.</p></details>'),

        ('next', 'Next guides',
         '<p>Plan where to hunt with <a href="/pokedive/routes/">all 9 routes and Deep Layers</a>, check <a href="/pokedive/best-pokemon/">all 63 Apex Pokémon and route counters</a>, review <a href="/pokedive/haven/">Kecleon Shop &amp; Day Care upgrades</a>, or return to the <a href="/pokedive/">PokéDive start guide</a>.</p>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Shiny odds &amp; identification</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>PokéDive’s baseline shiny rate was updated to 1 in 200 in v0.6 (down from 2.5% in early Beta), and Gleam Incense at Kecleon Shop Lv 4 adds +25% shiny chance on rescues for 15 floors.</strong> '
        f'Always confirm shiny status back in your haven before releasing duplicates, and use Chansey Day Care Lv 3–4 for multi-pair egg hatching.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/shinies/', title, desc, '/assets/pokedive/grovyle-shiny-40.webp', 'other', main)


BUILDERS = {
    '/pokedive/': build_hub,
    '/pokedive/routes/': build_routes,
    '/pokedive/haven/': build_haven,
    '/pokedive/best-pokemon/': build_best_pokemon,
    '/pokedive/mobile/': build_mobile,
    '/pokedive/shinies/': build_shinies,
}


def build_all():
    for route, fn in BUILDERS.items():
        path = ROOT / route.strip('/') / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        html = fn()
        html = edit_seo(path, html)
        path.write_text(html, encoding='utf-8', newline='')
        print('built', route)


if __name__ == '__main__':
    build_all()
