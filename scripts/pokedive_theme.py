"""PokeDive 8-page generator & theme builder (SOP v3.22–v3.106, LIGHT_CONTENT).

Generates and themes all 8 PokeDive pages idempotently from three single-source JSON files
(data/pokedive-apex.json, data/pokedive-moves.json, data/pokedive-endgame.json):
- /pokedive/ (hub — preserves existing title, description, H1, canonical; 8 task cards, 4-code table, 1–5p co-op & 10p raids)
- /pokedive/routes/ (9 routes, F25/50/75/100 guardians, Arceus 9 Plates, Route Seals, Deep Layers, Deep Items)
- /pokedive/haven/ (14 buildings Lv 1–4, 4 HMs, 22 Held Items, 14 Route Shop items, 11 Bag items incl. Everstone, 8 Café dishes, IV Forge, 4 Poké Balls, 65/35 stats)
- /pokedive/best-pokemon/ (all 63 official Apex Pokémon, 27 Gen 1–9 starter finals, 9-route counters & 18-type no-immunity chart)
- /pokedive/moves/ (NEW: filterable 72 move mastery chains (+/★), 18 basic attacks, 7 Primer/Finisher status combos & 18 type ultimates)
- /pokedive/raids-multiplayer/ (NEW: 4 ten-player raids — Arceus, Deoxys 4 Formes, Articuno, Three Regis — Coliseum 4 leagues, Haunted Mansion & 1–5p co-op)
- /pokedive/mobile/ (updated — preserves existing title, description, H1, canonical; browser→PWA save transfer code, 22 languages, HUD toggles, 60 FPS battery mode)
- /pokedive/shinies/ (updated — preserves existing title, description, H1, canonical; Premier Ball ×2 shiny pulls, 4 Poké Balls pity, Day Care compatibility & Raid shiny rerolls)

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
from pokedive_entities_pages import action_strip, build_arceus, build_garchomp, build_deoxys

AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
GAME_URL = 'https://pokedive.com/en/'
WIKI_URL = 'https://pokedive.com/en/wiki/'
WIKI_MOVES_URL = 'https://pokedive.com/en/wiki/moves/'
DISCORD_URL = 'https://pokedive.com/discord'
UPDATED = '31 December 2026'
BYLINE = f'By Megabonk.org · Updated {UPDATED} · Unofficial fan-game guide. Pokémon artwork and names belong to their respective owners.'

APEX_DATA = json.loads((ROOT / 'data' / 'pokedive-apex.json').read_text(encoding='utf-8'))
POKEDEX_TOTAL = APEX_DATA['pokedex_total']
APEX_LIST = APEX_DATA['apex_pokemon']
STARTERS_LIST = APEX_DATA['gen1_to_9_starters']
TYPE_CHART = APEX_DATA['type_chart']
APEX_STARTERS = [s for s in STARTERS_LIST if s['rarity'] == 'Apex']
EPIC_STARTERS = [s for s in STARTERS_LIST if s['rarity'] != 'Apex']

MOVES_DATA = json.loads((ROOT / 'data' / 'pokedive-moves.json').read_text(encoding='utf-8'))
BASIC_MOVES = MOVES_DATA['basic_attacks']
MASTERY_CHAINS = MOVES_DATA['mastery_chains']
ULTIMATES = MOVES_DATA['ultimates']
MOVE_SHAPES = MOVES_DATA['shapes']
STATUS_COMBOS = MOVES_DATA['statuses']
TOTAL_WIKI_MOVES = MOVES_DATA['total_wiki_entries']
SIG_MOVE_VARIANTS = MOVES_DATA['signature_variants']
SIG_DOWNGRADES = MOVES_DATA.get('signature_damage_downgrades_20261230', [])

ENDGAME_DATA = json.loads((ROOT / 'data' / 'pokedive-endgame.json').read_text(encoding='utf-8'))
RAIDS = ENDGAME_DATA['raids']
ARCEUS_PLATES = ENDGAME_DATA['arceus_plates']
DEOXYS_FORMES = ENDGAME_DATA['deoxys_formes']
COLISEUM_LEAGUES = ENDGAME_DATA['coliseum_leagues']
POKE_BALLS = ENDGAME_DATA['poke_balls']
IV_FORGE = ENDGAME_DATA['iv_forge']
PARTY_LIMITS = ENDGAME_DATA['party_limits']
MEGA_DATA = ENDGAME_DATA['mega_evolutions']
MEGA_RULES = MEGA_DATA['rules']
MEGA_ROSTER = MEGA_DATA['megas']
LEGENDARY_FORMS = MEGA_DATA['legendary_forms']
PLATE_BY_ROUTE = {p['route']: p['plate'] for p in ARCEUS_PLATES}

ICON = {
    'play': '<path d="M8 5v14l11-7z"/>',
    'map': '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2V6zm6-2v14m6-12v14"/>',
    'home': '<path d="M3 10.5L12 3l9 7.5V20a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1v-9.5z"/>',
    'star': '<path d="M12 3l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.8 6.2 20.9l1.1-6.5L2.6 9.8l6.5-.9L12 3z"/>',
    'bolt': '<path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z"/>',
    'shield': '<path d="M12 3l8 4v6c0 5-3.5 7.5-8 9-4.5-1.5-8-4-8-9V7l8-4z"/>',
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
    ('Escape Rope', 'Return to town with all loot from any non-Mansion floor (stand still 3s; moving or getting hit cancels). In a party, only you extract.'),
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


def page_shell(route, title, desc, og_image, format_kind, main_html, is_hub=False, extra_scripts=''):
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
        f'{extra_scripts}'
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
        f'<ul class="pd-chips"><li>Free in browser</li><li>1–{PARTY_LIMITS["expedition_max"]}p co-op &amp; {PARTY_LIMITS["raid_max"]}p raids</li><li>9 routes + {len(COLISEUM_LEAGUES)} Coliseum leagues</li></ul>'
        f'<div class="answer-text"><p><strong>Play PokéDive (also searched as Poke Dive or Pokemon Dive) free at pokedive.com/en/ — no access code required.</strong> '
        f'Dive solo or in parties of up to {PARTY_LIMITS["expedition_max"]}, join {PARTY_LIMITS["raid_max"]}-player raids (Arceus, Deoxys, Articuno, Three Regis) and The Coliseum, and build your haven between runs. '
        f'Town has a Mailbox Gift Code box for official drops, with no permanent public promo code currently listed.</p></div>'
        f'<div class="pd-hero-cta">'
        f'<a class="pd-btn" href="{GAME_URL}" target="_blank" rel="noopener noreferrer">Open pokedive.com ↗</a>'
        f'<a class="pd-btn ghost" href="/pokedive/raids-multiplayer/">Raids &amp; Co-op</a>'
        f'</div>'
        f'<div class="pd-quick-links">'
        f'<a href="/pokedive/best-pokemon/#calculator">65/35 Build Calc</a>'
        f'<a href="/pokedive/arceus/">Arceus Raid</a>'
        f'<a href="/pokedive/garchomp/">Garchomp Build</a>'
        f'<a href="/pokedive/deoxys/">Deoxys 4 Formes</a>'
        f'<a href="/pokedive/routes/">9 Routes &amp; Plates</a>'
        f'<a href="/pokedive/moves/">72 Moves Filter</a>'
        f'<a href="#codes">Codes &amp; Mailbox</a>'
        f'</div>'
        f'<p class="byline">{BYLINE}</p></div>{hero_fig}</div></section>'
    )

    status = (
        '<div class="pd-status"><div class="wrap">'
        f'<span><b>Co-op</b> · 1–{PARTY_LIMITS["expedition_max"]}p expeditions · {PARTY_LIMITS["raid_max"]}p raids</span>'
        f'<span><b>Moves</b> · {len(MASTERY_CHAINS)} mastery chains · {len(ULTIMATES)} ultimates</span>'
        f'<span><b>Roster</b> · {POKEDEX_TOTAL} Pokémon ({len(APEX_LIST)} Apex)</span>'
        '<span><b>Guides</b> · 11 pages updated 30 Dec 2026</span>'
        '</div></div>'
    )

    tasks_data = [
        ('map', '9 Routes, Plates & Bosses', 'All biomes, floor 25/50/75/100 guardians, Arceus Plates, Route Seals and Deep Items.', '/pokedive/routes/', 'Guide'),
        ('home', 'Haven, HMs & All Items', f'14 buildings Lv 1–4, 4 HMs, {len(HELD_ITEMS)} Held Items, Everstone, IV Forge & {len(POKE_BALLS)} Poké Balls.', '/pokedive/haven/', 'Guide'),
        ('star', 'Best Pokémon & Types', f'All {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starter finals, Garchomp floors & no-immunity chart.', '/pokedive/best-pokemon/', 'Guide'),
        ('bolt', 'Moves, Evolutions & Ultimates', f'Filter all {len(MASTERY_CHAINS)} move mastery chains (+/Mastered), {len(BASIC_MOVES)} basic attacks, 7 statuses & {len(ULTIMATES)} ultimates.', '/pokedive/moves/', 'New'),
        ('shield', 'Raids, Coliseum & Co-op', f'{len(RAIDS)} ten-player raids (Arceus, Deoxys, Articuno, Regis), {len(COLISEUM_LEAGUES)} Coliseum leagues & 5p co-op.', '/pokedive/raids-multiplayer/', 'New'),
        ('key', 'Codes, Mailbox & Poké Balls', 'Mailbox Gift Codes vs retired REDDIT, 6-char party codes & browser-to-PWA save codes.', '#codes', 'Answer'),
        ('phone', 'Mobile, PWA & Save Codes', 'Landscape play, 22 languages, HUD toggles, PWA save transfer codes & 60 FPS mode.', '/pokedive/mobile/', 'Guide'),
        ('spark', 'Shiny Odds & Day Care', 'v0.6 1/200 odds, Premier Ball ×2 shiny pulls, Gleam Incense & Day Care breeding.', '/pokedive/shinies/', 'Guide'),
    ]
    cards = ''.join(
        f'<li><a class="pd-task" href="{u}"><span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true">{ICON[i]}</svg></span>'
        f'<strong>{escape(t)}</strong><span class="d">{escape(d)}</span>'
        + (f'<span class="tag">{tag}</span>' if tag else '') + '</a></li>'
        for i, t, d, u, tag in tasks_data
    )
    tasks = (
        f'<section class="pd-section" id="tasks"><div class="wrap"><h2>Pick a task</h2>'
        f'<p class="pd-lede">Direct answers synced with the official PokéDive Wiki and live client ({UPDATED}).</p>'
        f'<ul class="pd-tasks" data-hub-entries>{cards}</ul></div></section>'
    )

    spotlights = (
        '<section class="pd-section" id="spotlights"><div class="wrap">'
        '<h2>Featured builds &amp; raid boss guides</h2>'
        '<p class="pd-lede">Deep single-entity loadouts linked directly to the 65/35 Build Calculator and 72-chain Moves filter.</p>'
        '<ul class="pd-spotlight-grid">'
        '<li class="pd-spotlight-card">'
        '<div class="pd-spotlight-top"><img src="/assets/pokedive/pokemon/arceus-40.webp" width="40" height="40" loading="lazy" alt="Arceus sprite in PokéDive">'
        '<div><strong>Arceus Raid &amp; Build (#493)</strong><span>Hall of Origin · 9 Plates · 120 All-Stats</span></div></div>'
        '<p>Craft the Azure Flute from all 9 route Plates, counter 3 mid-fight Plate swaps, lock Judgment + Hyper Voice/Protect and farm Bottle Caps.</p>'
        '<div class="pd-spotlight-actions"><a class="primary" href="/pokedive/arceus/">Arceus guide →</a><a class="secondary" href="/pokedive/best-pokemon/?preset=arceus#calculator">65/35 Calc</a></div>'
        '</li>'
        '<li class="pd-spotlight-card">'
        '<div class="pd-spotlight-top"><img src="/assets/pokedive/pokemon/garchomp-40.webp" width="40" height="40" loading="lazy" alt="Garchomp sprite in PokéDive">'
        '<div><strong>Garchomp Build &amp; Floors (#445)</strong><span>Apex Dragon/Ground · F9 Gible → F94+</span></div></div>'
        '<p>Exact Gible (F9), Gabite (F26) and Garchomp (F94+) rescue routes, 112.5 65/35 attack blend, Dragon Pulse → Draco Meteor and Deep Layer items.</p>'
        '<div class="pd-spotlight-actions"><a class="primary" href="/pokedive/garchomp/">Garchomp guide →</a><a class="secondary" href="/pokedive/best-pokemon/?preset=garchomp#calculator">65/35 Calc</a></div>'
        '</li>'
        '<li class="pd-spotlight-card">'
        '<div class="pd-spotlight-top"><img src="/assets/pokedive/pokemon/deoxys-40.webp" width="40" height="40" loading="lazy" alt="Deoxys sprite in PokéDive">'
        '<div><strong>Deoxys Raid &amp; 4 Formes (#386)</strong><span>Origin Island · Town Meteorite · 180 Atk/Spe</span></div></div>'
        '<p>Beat all 4 Orbital Raid phases (Gravity, Zig-Zag, Triangle Shield, Psycho Boost) and pick Attack, Speed or Defense Forme for every mode.</p>'
        '<div class="pd-spotlight-actions"><a class="primary" href="/pokedive/deoxys/">Deoxys guide →</a><a class="secondary" href="/pokedive/best-pokemon/?preset=deoxys-attack#calculator">65/35 Calc</a></div>'
        '</li>'
        '</ul></div></section>'
    )

    preview = (
        '<section class="pd-section" id="preview"><div class="wrap"><h2>Quick facts</h2><div class="pd-preview">'
        f'<div class="pd-card"><h3>Endgame Raids &amp; Coliseum</h3><div class="pd-odds">'
        f'<div><b>{len(RAIDS)} Raids</b><small>1–{PARTY_LIMITS["raid_max"]}p Lv 50: Arceus, Deoxys, Articuno &amp; Regis</small></div>'
        f'<div><b>{len(COLISEUM_LEAGUES)} Leagues</b><small>12 waves · Draft only · Gold/Master Bottle Caps</small></div></div>'
        '<p>Collect all 9 route Plates to craft the Azure Flute for Arceus, or calibrate the Orbital Radar with 5 Fragments for Deoxys. '
        '<a href="/pokedive/raids-multiplayer/">Full raids, Coliseum &amp; co-op guide →</a></p></div>'
        '<div class="pd-card pd-event"><h3>Shiny Odds &amp; Premier Ball</h3><div class="pd-odds">'
        '<div><b>1 / 200</b><small>v0.6 baseline · Premier Ball gives ×2 shiny odds</small></div>'
        '<div><b>+25%</b><small>Gleam Incense (15 floors, Kecleon Lv 4)</small></div></div>'
        '<div class="pd-pair"><img class="px-art" src="/assets/pokedive/grovyle-normal-40.webp" width="40" height="40" loading="lazy" alt="Normal Grovyle portrait, green with a red belly">'
        '<img class="px-art" src="/assets/pokedive/grovyle-shiny-40.webp" width="40" height="40" loading="lazy" alt="Shiny Grovyle portrait, blue variant">'
        '<span>Normal vs shiny Grovyle (40px native portraits)</span></div>'
        '<p>Chansey Day Care Lv 1–4 inherits 3–5 IVs; Raid bosses support shiny rerolls without losing IVs. <a href="/pokedive/shinies/">Full shiny &amp; breeding guide →</a></p></div>'
        '</div></div></section>'
    )

    updates_data = [
        ('2026-12-31', '31 Dec 2026', f'8 Legendary & Mythical Mega Evolutions added ({len(MEGA_ROSTER)} Megas total, {TOTAL_WIKI_MOVES} Wiki moves)', f'Expanded Mega Evolutions from 26 to {len(MEGA_ROSTER)} with 8 Legendary/Mythical Megas (Mega Mewtwo Y, Mega Latias, Mega Latios, Mega Rayquaza, Mega Darkrai, Mega Zygarde, Mega Diancie and Mega Zeraora), bringing Mega + Legendary Form kits to {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} total and official Wiki moves to {TOTAL_WIKI_MOVES} entries (+24).', '/pokedive/moves/#mega-moves'),
        ('2026-12-30', '30 Dec 2026', 'Mega Evolutions launch, 7 Legendary Form Changes, 3D Beta & Staircase Hordes synced', f'Added Mega Evolutions (Bond {MEGA_RULES["bond_level"]} / {MEGA_RULES["bond_floors"]} floors + Guardian clear, {MEGA_RULES["duration_sec"]}s, +{MEGA_RULES["damage_bonus_pct"]}% dmg, −{MEGA_RULES["damage_reduction_pct"]}% dmg taken), {len(LEGENDARY_FORMS)} Legendary Form Changes, 3-wave Staircase Hordes and the Try 3D (beta) graphics toggle.', '/pokedive/raids-multiplayer/#mega-forms'),
        ('2026-12-30', '30 Dec 2026', 'Arceus, Garchomp & Deoxys deep guides + interactive 65/35 Build Calculator', 'Published dedicated single-entity guides for Arceus (9 Plates/Azure Flute), Garchomp (Gible F9→Garchomp F94+) and Deoxys (4 Formes), plus a URL-shareable 65/35 Build Calculator and 63 Apex route filter.', '/pokedive/best-pokemon/#calculator'),
        ('2026-12-25', '25 Dec 2026', 'Moves database, 4 ten-player raids, Coliseum & Mailbox codes synced', f'Added the filterable {len(MASTERY_CHAINS)}-chain Moves & Ultimates database, the {len(RAIDS)}-raid & Coliseum co-op guide, Premier Ball ×2 shiny rules, IV Forge floors and PWA save-transfer codes.', '/pokedive/raids-multiplayer/'),
        ('2026-12-23', '23 Dec 2026', 'Everstone, 22 client languages, HUD toggles & Apex guide added', f'Added Everstone and all {len(HELD_ITEMS)} Held Items to Haven, synced 22 client languages and mobile HUD hide toggles, and published the {len(APEX_LIST)}-Pokémon Apex & no-immunity type guide.', '/pokedive/best-pokemon/'),
        ('2026-12-05', '5 Dec 2026', 'Official PokéDive Wiki & 9-Route Deep Layers synced', 'Added full 9-biome guardian tables, 14 haven buildings Lv 1–4, 4 HMs and 65/35 combat rules.', '/pokedive/routes/'),
    ]
    ups = ''.join(
        f'<li><time datetime="{iso}">{lab}</time><div><a href="{u}">{escape(t)}</a><span>{escape(d)}</span></div></li>'
        for iso, lab, t, d, u in updates_data
    )
    updates = f'<section class="pd-section" id="updates"><div class="wrap"><h2>Latest updates</h2><ul class="pd-updates">{ups}</ul></div></section>'

    codes_table = table(
        ['Code type in PokéDive', 'Where to enter it', 'Current status (31 Dec 2026)'],
        [
            ['<strong>Gift code</strong> (official drops)', 'Town → <strong>Mailbox</strong> → <em>Got a code? Type it here</em> → <strong>Redeem</strong>', 'Redemption box is live (4–24 chars; rewards arrive in Mailbox), but <strong>no permanent public promo code</strong> is currently active.'],
            ['<strong>Retired Beta code</strong> (<code>REDDIT</code>)', 'Old closed-Beta sign-up gate', '<strong>Obsolete</strong> since 28 Oct 2026 — guest and account play are open to everyone.'],
            ['<strong>Party code</strong> (co-op)', 'Expedition / Friends → <em>Got a code from a friend?</em>', f'<strong>{PARTY_LIMITS["party_code_length"]}-character</strong> live code generated by a party host (up to {PARTY_LIMITS["expedition_max"]} in dungeons, {PARTY_LIMITS["raid_max"]} in raids).'],
            ['<strong>Save transfer code</strong> (PWA)', 'Installed PWA entry → <em>Bring your save with a code</em>', 'One-time code generated in your browser to move a guest or active session into the PWA.'],
        ],
        'Four different code types in PokéDive'
    )

    sections = [
        ('start', 'Open the original game & finish your first rescue',
         f'<p><strong>Use <code>pokedive.com/en/</code> for the English client</strong> (the live client supports <strong>22 languages</strong>, while the official {ext(WIKI_URL, "PokéDive Wiki")} covers EN, ES, IT and PT-BR with live spawn floors for all {POKEDEX_TOTAL} Pokémon and {TOTAL_WIKI_MOVES} move entries). '
         f'Guest entry is open directly from <strong>No account? Play now!</strong> without an invite code.</p>'
         '<ol>'
         '<li>Open the original site, complete any Cloudflare human-verification prompt, and pick Guest or an account.</li>'
         '<li>Press <strong>Play</strong>, advance Arceus’s intro, choose an elemental flame and confirm your starter Pokémon. Check <a href="/pokedive/best-pokemon/#starters">the Apex vs Epic starter breakdown</a> before locking in.</li>'
         '<li>Enter your haven and start the first rescue in <strong>Mossy Woods</strong>. Basic attacks fire automatically; you aim two active special moves (which upgrade to <code>+</code> and master into stronger moves — see the <a href="/pokedive/moves/">Moves &amp; Ultimates database</a>), dodge with invulnerability frames, and charge an ultimate.</li>'
         '<li>Beat the alpha on floor 10 (or any multiple of 10) to spawn an <strong>Escape Rope</strong>. Take it whenever your HP is low: fainting as a party forfeits rescued Pokémon collected since your last guardian checkpoint.</li>'
         '<li>Back in town, build a <strong>Berry Patch</strong>, <strong>Quarry</strong> and <strong>Shard Grotto</strong> first so rescued Pokémon generate resources while you dive.</li>'
         '</ol>'
         '<p class="notice"><strong>Reload prompts:</strong> When the client shows <strong>New version · Reload</strong>, click its reload button to pull the latest build. PokéDive sets <code>frame-ancestors \'none\'</code>, so always launch it in its own tab rather than a third-party embed.</p>'),

        ('codes', 'PokeDive codes, Mailbox redemption & free Poké Balls',
         '<p><strong>No code is needed to play, and no permanent public gift code is currently active.</strong> The live client includes a <strong>Town → Mailbox</strong> gift-code redemption box for official event or compensation drops, plus separate codes for co-op parties and PWA save transfers. Never enter your password on third-party sites promising free currency codes:</p>'
         + codes_table
         + '<p>To earn more Poké Balls and permanent upgrades without waiting for a gift drop:</p>'
         '<ul>'
         '<li><strong>Poké Balls:</strong> Drop from alphas (every 5 floors), floor 25/50/75/100 guardians, <a href="/pokedive/raids-multiplayer/#coliseum">The Coliseum</a> acts and champions, achievements, dailies, the weekly challenge and the Route Notebook.</li>'
         '<li><strong>Heart Scales &amp; Bottle Caps:</strong> Guaranteed <strong>1 Heart Scale per alpha</strong> and <strong>3 per legendary guardian</strong> (kept even if you faint later), plus Gold/Master Coliseum and Arceus Raid <strong>Bottle Caps</strong> to push chosen IVs straight to 31.</li>'
         '<li><strong>Star Pieces &amp; Pokécoins:</strong> Farmed from expeditions, Dodrio Outpost passive missions, and the Gold Mine (max 1 in town).</li>'
         '</ul>'),

        ('which-game', 'PokeDive vs Pokemon Dive vs similar browser games',
         '<p>Players frequently search <strong>Poke Dive</strong> or <strong>Pokemon Dive</strong> when looking for this browser game, which mixes with the main-series Water move HM08 Dive and the Dive Ball item. Check the table below before following any guide:</p>'
         + table(
             ['Name / query', 'What it actually is', 'Where to go'],
             [
                 ['PokéDive · pokedive.com ("Poke Dive" / "Pokemon Dive game")', f'Real-time action dungeon crawler + haven builder (1–{PARTY_LIMITS["expedition_max"]}p co-op, {PARTY_LIMITS["raid_max"]}p raids)', 'Play directly at <code>pokedive.com/en/</code>; use these 11 guides for routes, moves, Mega Evolutions, raids, haven, Apex roster and shinies.'],
                 ['PokéDive Wiki · pokedive.com/en/wiki/', f'Official data-driven Pokédex ({POKEDEX_TOTAL} Pokémon), {TOTAL_WIKI_MOVES} move entries and no-immunity type chart', 'Use for exact per-species spawn floors; use our <a href="/pokedive/moves/">Moves filter</a> to compare all 72 mastery chains.'],
                 ['Main-series Pokémon Dive (HM08) / Dive Ball', 'Official Nintendo/Game Freak underwater field move (Gen 3+) and Poké Ball item', 'Separate from PokéDive — PokéDive has 4 haven HMs (Rock Smash, Flash, Defog, Surf) and no HM08 Dive.'],
                 ['<a href="/pokebonk/">PokeBonk</a>', '3D Pokémon horde-survival roguelike', 'Choose for 3D arena survival runs; separate accounts and progress.'],
                 ['<a href="/poke-survivor/">PokéSurvivor</a>', '2D top-down Pokémon survivor game', 'Choose for wave-survival runs rather than dungeon extraction and town management.'],
             ],
             'Comparison of PokéDive, Pokemon Dive queries and related sites'
         )),

        ('progression', 'Routes, moves, raids, haven items & combat rules',
         '<p>Every expedition feeds back into permanent haven progress. Levels and held items reset when you start from floor 1, unless you resume from a beaten guardian checkpoint (floors 26, 51, 76 or 101), which keeps the level and items you held at that milestone.</p>'
         '<ul>'
         '<li><strong>9 Routes, Plates &amp; Seals:</strong> Check <a href="/pokedive/routes/">all 9 biomes, guardians, Arceus Plates, Route Seals and Deep Items</a> before picking a route.</li>'
         f'<li><strong>Moves &amp; Ultimates:</strong> Filter all <a href="/pokedive/moves/">{len(MASTERY_CHAINS)} move mastery evolutions (+ and Mastered), {len(BASIC_MOVES)} basic attacks, 7 Primer/Finisher status combos and {len(ULTIMATES)} type ultimates</a>.</li>'
         f'<li><strong>Mega Evolutions &amp; Legendary Form Changes:</strong> Reach <strong>Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors together)</strong> and beat any floor 25/50/75+ guardian to permanently unlock a species’ Mega Stone ({len(MEGA_ROSTER)} Megas: {MEGA_RULES["duration_sec"]}s, +{MEGA_RULES["damage_bonus_pct"]}% damage, −{MEGA_RULES["damage_reduction_pct"]}% damage taken, fills ultimate) or form item ({len(LEGENDARY_FORMS)} Legendaries). See <a href="/pokedive/raids-multiplayer/#mega-forms">full Mega &amp; Legendary form rules</a> and <a href="/pokedive/moves/#mega-moves">all {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} exclusive Mega/form moves</a>.</li>'
         f'<li><strong>Raids, Coliseum &amp; Co-op:</strong> Read <a href="/pokedive/raids-multiplayer/">Arceus, Deoxys, Articuno &amp; Three Regis 10-player raid guides, Coliseum 4 leagues and Haunted Mansion rules</a>.</li>'
         f'<li><strong>Haven, HMs &amp; Items:</strong> Check <a href="/pokedive/haven/">all 14 haven buildings Lv 1–4, 4 HMs, {len(HELD_ITEMS)} Held Items, Everstone, IV Forge and {len(POKE_BALLS)} Poké Balls</a>.</li>'
         f'<li><strong>Best Pokémon, Starters &amp; Types:</strong> Check <a href="/pokedive/best-pokemon/">all {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starter finals and the no-immunity type chart</a>.</li>'
         '</ul>'),

        ('devices', 'Phone, PWA & save transfer codes',
         '<p>PokéDive runs in mobile browsers in landscape, supports <strong>22 client languages</strong> plus HUD visibility toggles and a 60 FPS battery preset, and installs as a Progressive Web App (PWA) with built-in <strong>browser-to-PWA save transfer codes</strong>. There is no official native APK/IPA package and no offline mode. Read the <a href="/pokedive/mobile/">mobile and PWA guide</a> for setup steps.</p>'),

        ('choices', 'Shinies, Premier Ball, Gleam Incense & Day Care',
         '<p>Baseline shiny odds are <strong>1 in 200</strong> (v0.6+), while <strong>Premier Ball</strong> (Floor 25) doubles pull shiny odds (<strong>×2</strong>) and <strong>Gleam Incense</strong> (Kecleon Shop Lv 4) adds <strong>+25% personal shiny chance</strong> on rescued Pokémon for 15 floors. Read the <a href="/pokedive/shinies/">shiny odds and Day Care guide</a> before releasing duplicates or spending resources on pulls.</p>'),

        ('save', 'Saves, accounts & checkpoints',
         '<p>Keep using the same browser profile until you link an account or copy a <strong>Save Transfer Code</strong> into your installed PWA. Inside runs, beating a floor 25/50/75/100 guardian locks in rescued Pokémon, wakes that route’s permanent <strong>Route Seal</strong> blessing, and unlocks a reusable starting checkpoint.</p>'),

        ('friends', f'Co-op parties (1–{PARTY_LIMITS["expedition_max"]}), 10-player raids & support',
         f'<p>Live PokéDive expeditions support <strong>solo play or parties of up to {PARTY_LIMITS["expedition_max"]} players</strong> (expanded from the early 4-player cap), while endgame raids scale to <strong>1–{PARTY_LIMITS["raid_max"]} players at fixed Lv 50</strong>. Share a {PARTY_LIMITS["party_code_length"]}-character party code or invite friends from the menu; read the <a href="/pokedive/raids-multiplayer/#coop">full co-op, Coliseum &amp; raid guide</a> for checkpoint and personal Escape Rope rules.</p>'
         f'<p>If the client blocks entry after human verification or hits a server disconnect, report your browser, region and timestamp on the {ext(DISCORD_URL, "official PokéDive Discord")} rather than clearing browser storage.</p>'),

        ('next', 'Next guides',
         '<ul>'
         '<li><a href="/pokedive/arceus/">Arceus Raid, 9 Plates &amp; Build</a> — Azure Flute unlock, 3 Plate swaps, Judgment moves and Bottle Caps.</li>'
         '<li><a href="/pokedive/garchomp/">Garchomp Build &amp; Spawn Floors</a> — Gible F9 to Garchomp F94+ routes, 112.5 65/35 blend and best moves.</li>'
         '<li><a href="/pokedive/deoxys/">Deoxys Orbital Raid &amp; 4 Formes</a> — Origin Island phases, Town Meteorite swaps and Normal/Speed/Defense/Attack builds.</li>'
         '<li><a href="/pokedive/routes/">Routes, bosses &amp; legendaries</a> — all 9 biomes, guardians, Arceus Plates and Deep Items.</li>'
         f'<li><a href="/pokedive/moves/">Moves, evolutions &amp; ultimates</a> — searchable {len(MASTERY_CHAINS)} mastery chains, 7 status combos and {len(ULTIMATES)} type ultimates.</li>'
         f'<li><a href="/pokedive/raids-multiplayer/">Raids, Coliseum &amp; co-op</a> — Arceus, Deoxys, Articuno, Three Regis, 4 Coliseum leagues and Haunted Mansion.</li>'
         f'<li><a href="/pokedive/haven/">Haven buildings, HMs &amp; items</a> — Rock Smash, {len(HELD_ITEMS)} Held Items, Everstone, IV Forge and 65/35 stats.</li>'
         f'<li><a href="/pokedive/best-pokemon/">Best Pokémon, starters &amp; 65/35 Calculator</a> — {len(APEX_LIST)} filterable Apex Pokémon, {len(APEX_STARTERS)} Apex starters and no-immunity counters.</li>'
         '<li><a href="/pokedive/mobile/">Mobile, PWA &amp; save transfer codes</a> — landscape setup, 22 languages and HUD toggles.</li>'
         '<li><a href="/pokedive/shinies/">Shiny odds &amp; Day Care</a> — 1/200 odds, Premier Ball ×2, Gleam Incense and breeding rules.</li>'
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
         'No. The old REDDIT code was a closed-Beta access key retired in October 2026. Town now has a Mailbox Gift Code box for official event drops, with no permanent public promo code currently active; earn Poké Balls from alphas, guardians, The Coliseum and dailies.',
         '#codes', 'Code types & Mailbox'),
        ('How do you unlock the Arceus raid in PokéDive?',
         'Defeat the route guardians across all 9 biomes to collect all 9 Plates (Meadow through Zap Plate), craft the Azure Flute, and enter the Hall of Origin from your town Pillar with 1–10 players at fixed Lv 50.',
         '/pokedive/raids-multiplayer/#arceus', 'Arceus 9-Plate guide'),
        ('How do Mega Evolutions and Legendary form changes work in PokéDive?',
         f'Reach Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors together) with an eligible Pokémon or its pre-evolution and defeat a floor 25, 50 or 75+ route guardian with it to permanently unlock its Mega Stone ({len(MEGA_ROSTER)} Megas) or form item ({len(LEGENDARY_FORMS)} Legendaries). Once per route floor, triggering it lasts {MEGA_RULES["duration_sec"]} seconds, fills your ultimate and swaps in exclusive moves; Megas also gain +{MEGA_RULES["damage_bonus_pct"]}% damage and −{MEGA_RULES["damage_reduction_pct"]}% damage taken.',
         '/pokedive/raids-multiplayer/#mega-forms', 'Mega & Legendary form guide'),
        ('How do moves evolve in PokéDive?',
         'Using an active special move repeatedly first upgrades it to a “+” version with an added effect, and mastering it transforms it into a stronger Mastered move (for example, Incinerate → Incinerate + → Fire Blast).',
         '/pokedive/moves/', 'All 72 mastery chains'),
        ('Where is the official PokeDive Wiki?',
         f'The official wiki lives at pokedive.com/en/wiki/ and pulls directly from game data for all {POKEDEX_TOTAL} Pokémon, {TOTAL_WIKI_MOVES} move entries, 9 routes, haven buildings and items.',
         '/pokedive/routes/', 'Routes & guardians'),
        ('How do you get Rock Smash and other HMs in PokeDive?',
         'Build Smeargle’s Studio in your haven. Level 1 teaches MO01 Rock Smash (breaks cracked rocks for secret rooms and shortcuts) and MO02 Flash; Level 2 unlocks MO03 Defog; Level 3 unlocks MO04 Surf. Taught HMs stay permanently.',
         '/pokedive/haven/#hms', 'HM unlock table'),
        ('Can I play PokeDive on a phone or offline?',
         'Play in your mobile browser in landscape (22 client languages plus HUD hide toggles) or install it as a home-screen PWA using a browser Save Transfer Code. No native APK/IPA or offline mode exists because runs require live servers.',
         '/pokedive/mobile/', 'Mobile & PWA guide'),
        ('What are the PokeDive shiny odds?',
         'Patch v0.6 set the baseline shiny rate to 1 in 200. Premier Balls (unlocked at Floor 25) double pull shiny odds (×2), and Gleam Incense from Kecleon Shop Lv 4 adds +25% personal shiny chance on rescues for 15 floors.',
         '/pokedive/shinies/', 'Shiny & Day Care guide'),
    ]
    faq = '<section class="pd-faq" id="faq"><h2>Quick answers</h2>' + ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)} <a href="{u}">{escape(l)} →</a></p></details>'
        for q, a, u, l in faq_items
    ) + '</section>'

    recs = recommendations('pokedive')
    main = (
        f'<main id="main">{hero}{status}{tasks}{spotlights}{preview}{updates}'
        f'<div class="wrap pd-guide-wrap"><h2 class="pd-guide-title" id="full-guide">The full starting guide</h2>'
        f'<div class="article-layout">{toc}{prose}</div>{faq}{recs}</div></main>'
    )
    return page_shell('/pokedive/', title, desc, '/assets/pokedive/original-entry-1280.webp', 'hub', main, is_hub=True)


def build_routes():
    title = 'PokeDive Routes, Bosses & Legendaries: 9 Biomes'
    desc = 'Complete PokéDive route table: all 9 biomes, resources, Arceus Plates, Route Seals, floor 25/50/75/100 legendary guardians, Deep Layers and Deep Items.'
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
        f'<strong>{escape(name)}</strong><span>{escape(res)} · {escape(PLATE_BY_ROUTE[name])}</span></li>'
        for idx, (slug, name, res, *_rest) in enumerate(biomes)
    ) + '</ul>'

    route_rows = [
        [
            f'<strong>{escape(name)}</strong>',
            escape(res),
            f'<a href="/pokedive/arceus/#plates">{escape(PLATE_BY_ROUTE[name])}</a>',
            escape(types),
            escape(haz),
            f'<strong>{escape(deep)}</strong>: {escape(dmech)} · <a href="/pokedive/best-pokemon/?route={name.replace(" ", "+")}#apex-roster">Filter Apex →</a>',
        ]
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
            ['Staircase Horde', '3-wave ambush around the floor stairs', 'When a horde blocks the stairs, hold out through all 3 waves to unlock the exit and advance.'],
            ['Every 5 floors', 'Alpha mini-boss', 'Stairs stay locked until the alpha falls. Drops 1 Heart Scale (kept even if you faint later).'],
            ['Every 10 floors', 'Escape Rope after the alpha', 'Takes you back to town with all loot and rescued Pokémon. In co-op, using a rope extracts only you while teammates continue.'],
            ['Floor 25', 'Route Guardian (Legendary) + pre-room Escape Rope', 'Drops 3 Heart Scales, locks in rescued Pokémon, unlocks Floor 26 checkpoint, wakes that route’s Route Seal blessing and awards its Arceus Plate.'],
            ['Floor 26+', 'Deep Layer begins', 'Adds a stronger route hazard, an extra Pokémon type, a unique Deep Alpha and exclusive Deep Items.'],
            ['Floors 50, 75, 100', 'Guardians of the Deep', 'Different legendaries at each stop; after floor 100 the route continues endlessly.'],
        ],
        'Expedition floor cadence'
    )

    sections = [
        ('biomes', 'All 9 PokéDive routes, resources & Arceus Plates',
         '<p>Pick your route based on the resource your haven needs next: <strong>Berries</strong> (Mossy Woods, Gloom Marsh), <strong>Materials</strong> (Golden Canyon, Forgotten Ruins, Ember Crater), or <strong>Shards</strong> (Fungal Grove, Frost Grotto, Sunken Reef, Storm Plant). '
         'Each route also drops one of the <strong>9 Arceus Plates</strong> needed to craft the Azure Flute for the <a href="/pokedive/raids-multiplayer/#arceus">10-player Arceus Raid</a>. Check <a href="/pokedive/best-pokemon/#route-counters">the 9-route type counter table</a> before starting a deep push.</p>'
         + biome_cards
         + table(['Route', 'Resource', 'Arceus Plate', 'Main Pokémon types', 'Surface hazard / landmark', 'Deep Layer (Floor 26+)'], route_rows, 'All 9 PokéDive routes')),

        ('guardians', 'Legendary guardians, Route Seals & Haunted Mansion',
         '<p>Legendaries are the route guardians. One of the Floor 25 pool guards that room; deeper milestones spawn the fixed Floor 50, 75 and 100 bosses. '
         'Your <strong>first victory over any guardian on a route awakens that route’s permanent Route Seal blessing</strong> — even if the legendary escapes without joining your haven.</p>'
         + table(['Route', 'Floor 25 (one of)', 'Floor 50', 'Floor 75', 'Floor 100'], guardian_rows, 'Legendary guardians by route')
         + '<p class="notice"><strong>Mega Stones &amp; Legendary form items:</strong> Beating any floor 25, 50 or 75+ guardian with an eligible Pokémon at <strong>Bond '
         + f'{MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors together)</strong> permanently awards its individual Mega Stone ({len(MEGA_ROSTER)} Megas) or form-change item ({len(LEGENDARY_FORMS)} Legendaries — Blue/Red Orb, Adamant Crystal, Lustrous Globe, Griseous Core, Rusted Sword/Shield). See <a href="/pokedive/raids-multiplayer/#mega-forms">all {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} forms and route rules</a>.</p>'
         + '<p class="notice"><strong>Recruiting legendaries &amp; special modes:</strong> Each escape raises your capture odds on the next clear; bring <strong>Razz Berry</strong> (+20% stay chance), <strong>Route Bait</strong> (pick Floor 25) or <strong>Abyss Bait</strong> (Floor 125+). '
         'Looking for the 10-floor <strong>Haunted Mansion</strong> (Spiritomb speedrun, no shop, no Escape Rope) or <strong>The Coliseum</strong>? See the <a href="/pokedive/raids-multiplayer/">Raids, Coliseum &amp; Haunted Mansion guide</a>.</p>'),

        ('cadence', 'Floor cadence, Escape Ropes & checkpoints',
         '<p>There is no final floor in PokéDive. Survival depends on knowing when to extract rather than pushing one floor too far:</p>'
         + cadence_table
         + '<p><strong>Three ways to get an Escape Rope:</strong> (1) defeat the alpha on floors 10, 20, 30…; (2) use the camp rope before or after a guardian; (3) buy a bag Escape Rope at Kecleon Shop in your haven and stand still for 3 seconds on any non-Mansion floor (moving or taking a hit cancels it; in a co-op party, only you extract while the rest keep diving).</p>'),

        ('deep-items', 'All 9 Deep Layer exclusive items',
         '<p>Each Deep Layer (Floor 26+) adds one upgraded held item tied to that biome’s terrain mechanic:</p>'
         + table(['Deep Layer (Route)', 'Exclusive Deep Item & effect'], deep_item_rows, 'Deep Layer exclusive items')
         + f'<p>Looking for regular dungeon relics or move synergies? See all <a href="/pokedive/haven/#held-items">{len(HELD_ITEMS)} Held Items &amp; {len(ROUTE_SHOP_ITEMS)} Route Shop consumables</a> and the <a href="/pokedive/moves/">Moves &amp; Ultimates database</a>.</p>'),

        ('faq', 'Quick questions on routes & checkpoints',
         '<details><summary>How do you get a legendary in PokéDive?</summary><p>Beat the route guardian on floor 25, 50, 75 or 100. If it gets away, the next clear has higher odds of keeping it, and carrying a Razz Berry from Kecleon Shop adds +20%. Your first win also awakens that route’s Route Seal blessing and drops its Arceus Plate.</p></details>'
         '<details><summary>What happens if your whole party faints?</summary><p>You keep only part of your collected loot and lose rescued Pokémon picked up since your last beaten guardian. Heart Scales from alphas and guardians are kept, and fainted Pokémon return tired until healed at Audino’s Pokémon Center.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    routes_strip = action_strip([
        ('/pokedive/arceus/#plates', 'Arceus 9-Plate Checklist'),
        ('/pokedive/garchomp/#getting-garchomp', 'Garchomp F9→F94+ Routes'),
        ('/pokedive/best-pokemon/?route=Golden+Canyon#apex-roster', 'Golden Canyon Counters'),
        ('/pokedive/best-pokemon/?route=Storm+Plant#apex-roster', 'Storm Plant Counters'),
        ('/pokedive/moves/?sort=damage', 'Highest-Damage Moves'),
    ], 'Route tools and build links')

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Routes, bosses &amp; legendaries</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>PokéDive has 9 endless routes with alphas every 5 floors, Escape Ropes every 10, legendary guardians on floors 25/50/75/100, permanent Route Seals, 9 Arceus Plates, and a Deep Layer starting on floor 26.</strong> '
        f'Farm Berries in Mossy Woods/Gloom Marsh, Materials in Golden Canyon/Forgotten Ruins/Ember Crater, and Shards in Fungal Grove/Frost Grotto/Sunken Reef/Storm Plant.</p></div>'
        f'{routes_strip}'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/routes/', title, desc, '/assets/pokedive/biomes/forest-160.webp', 'other', main)


def build_haven():
    title = 'PokeDive Haven Buildings, HMs, Items & Everstone'
    desc = f'PokéDive haven guide: 14 buildings Lv 1–4, 4 HMs, {len(HELD_ITEMS)} Held Items, {len(ROUTE_SHOP_ITEMS)} Route Shop items, Everstone, IV Forge, {len(POKE_BALLS)} Poké Balls & 65/35 stats.'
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
            f'<img class="px-art" src="/assets/pokedive/keepers/{slug}-40.webp" width="40" height="40" loading="lazy" alt="">'
            f'<div><strong>{escape(role)}</strong><br><small>Keeper: {escape(name)}</small></div></div>'
        )

    places_table = table(
        ['Building & keeper', 'Lv 1', 'Lv 2', 'Lv 3', 'Lv 4'],
        [
            [keeper_cell('spinda', 'Spinda', "Spinda’s Café"), 'Moomoo Milk & Spicy Curry', '+ Malasada & Sitrus Pie', '2 dishes/run + Gourmet Juices', '3 dishes/run + Summit Tea'],
            [keeper_cell('makuhita', 'Makuhita', 'Makuhita Dojo'), 'Up to 3 sessions (+12% HP/Dmg)', f'Up to 5 sessions (+20%) + IV Forge (F{IV_FORGE["standard_floor"]})', f'Up to 8 sessions (+32%) + Deep IV Forge (F{IV_FORGE["deep_floor"]})', '—'],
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

    balls_table = table(
        [f'Ball ({len(POKE_BALLS)} types)', 'Unlock floor', 'Cost per pull', 'Rarity & pity rules', 'Special bonus'],
        [[f'<strong>{escape(b["ball"])}</strong>', escape(b['unlock_floor']), escape(b['cost']), escape(b['rarity_and_pity']), escape(b['special_bonus'])] for b in POKE_BALLS],
        'All 4 Poké Ball pull types, costs and pity rules'
    )

    sections = [
        ('production', 'Production buildings, Houses & worker types',
         '<p>Build a <strong>Berry Patch</strong>, <strong>Quarry</strong>, <strong>Shard Grotto</strong> and enough <strong>Houses</strong> before rushing specialty shops. Normal and Flying types can work in any production building, but at 60% speed compared to matched types. Pokémon without a house bed stay in the shed and cannot work.</p>'
         + prod_table),

        ('places', 'All 9 keeper buildings (Lv 1–4 upgrades)',
         '<p>You can build one of each keeper building. Higher upgrade tiers require reaching deeper expedition floors.</p>'
         + places_table),

        ('hms', 'How to unlock Rock Smash & all 4 HMs',
         '<p><strong>Build Smeargle’s Studio to teach permanent HMs.</strong> Once taught, a Pokémon keeps its HM across every future expedition; you do not have to re-teach it after returning to town.</p>'
         + hms_table),

        ('prep', f"Spinda’s Café dishes, {len(BAG_ITEMS)} Bag items & {len(POKE_BALLS)} Poké Balls",
         '<p>Café dishes last the entire expedition (up to 3 dishes at Café Lv 4; Bond Feast doubles Forge Charge for Makuhita Dojo). Pair dishes with Kecleon bag items — including the <strong>Everstone</strong> for keeping an unevolved favorite while triggering Lv 20/40 awakening boosts:</p>'
         + dishes_table + bag_table
         + '<p><strong>Poké Ball craft &amp; pull tiers:</strong> Save berries and Heart Scales for <strong>Premier Balls (×2 shiny odds, Floor 25)</strong> or push to Floor 50 for <strong>Ultra Balls (10-pull guarantees Epic+)</strong>. See <a href="/pokedive/shinies/">the Shiny &amp; Day Care guide</a> for shiny math:</p>'
         + balls_table),

        ('held-items', f'All {len(HELD_ITEMS)} Held Items (Unown Library) & {len(ROUTE_SHOP_ITEMS)} Route Shop items',
         '<p>Held items drop inside expeditions and last for that run; duplicates stack up to a cap. Upgrade <strong>Unown Library Lv 1–4</strong> to add the 10 strongest late-game relics (such as <strong>Loaded Dice</strong>, <strong>Choice Scarf</strong>, <strong>Big Root</strong> and <strong>Safety Goggles</strong>) into your drop pool:</p>'
         + held_table
         + '<p><strong>Kecleon Shop on the route</strong> appears on random floors with three items for sale (prices scale with floor depth):</p>'
         + route_shop_table),

        ('stats', 'Combat stats, 65%/35% damage, IV Forge, mints & evolution',
         '<ul>'
         '<li><strong>No physical/special move split:</strong> Basic attacks, both specials and your ultimate all scale off <strong>65% of your higher attack stat + 35% of the lower one</strong>. Pair stats with <a href="/pokedive/moves/">mastered moves and Primer/Finisher status combos</a>.</li>'
         '<li><strong>Four haven bars:</strong> HP = survivability; Damage = 65/35 attack blend; Damage Taken = average of Defense and Sp. Def (lower is better); Speed = movement speed only (does not speed up attacks or cooldowns).</li>'
         '<li><strong>Natures vs Mints:</strong> Mints from Bellossom’s Herbalist change battle stats, but the Pokémon keeps its original nature name — and Chansey Day Care inherits the <em>original</em> nature, not the mint.</li>'
         f'<li><strong>Dojo Training &amp; IV Forge:</strong> Makuhita Dojo adds permanent HP and Damage up to +32% (8 sessions at Lv 3). Standard <strong>IV Forge unlocks at Dojo Lv {IV_FORGE["standard_dojo_lv"]} + Floor {IV_FORGE["standard_floor"]}</strong>, while <strong>Deep IV Forge requires Dojo Lv {IV_FORGE["deep_dojo_lv"]} + Floor {IV_FORGE["deep_floor"]}</strong>. Each forged point costs <strong>{IV_FORGE["charge_per_point"]} Forge Charge</strong> earned by running expeditions with that Pokémon (capped at <strong>{IV_FORGE["run_charge_cap"]} Charge per run</strong>; Bond Feast doubles gain). For instant 31 IVs on Arceus, earn <strong>Bottle Caps</strong> in <a href="/pokedive/raids-multiplayer/#coliseum">Gold/Master Coliseum or Raids</a>.</li>'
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

    haven_strip = action_strip([
        ('/pokedive/best-pokemon/?preset=garchomp#calculator', '65/35 Dojo Damage Calculator'),
        ('/pokedive/moves/?status=Burned', 'Filter Burned Status Combos'),
        ('/pokedive/garchomp/#items-routes', 'Garchomp Held Items'),
        ('/pokedive/arceus/#shiny-reroll', 'Arceus Bottle Caps & Dojo'),
        ('/pokedive/deoxys/#moves-items', 'Deoxys Safety Goggles Setup'),
    ], 'Haven build calculators and item links')

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Haven, HMs &amp; items</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Build production buildings and Houses first, unlock MO01 Rock Smash at Smeargle’s Studio Lv 1, open IV Forge at Dojo Lv {IV_FORGE["standard_dojo_lv"]} + Floor {IV_FORGE["standard_floor"]}, and upgrade Unown Library Lv 1–4 for late-game Held Items.</strong> '
        f'Every attack scales off 65% of the higher attack stat + 35% of the lower one, and carrying an Everstone triggers awakening instead of mid-run evolution.</p></div>'
        f'{haven_strip}'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/haven/', title, desc, '/assets/pokedive/keepers/smeargle-40.webp', 'other', main)


def build_best_pokemon():
    title = 'PokeDive Best Pokémon: Apex List, Starters & Types'
    desc = f'PokéDive best Pokémon & starters by official Pokédex rarity: all {len(APEX_LIST)} Apex Pokémon, {len(APEX_STARTERS)} Apex starter finals, Garchomp floors and the 18-type no-immunity chart.'
    h1 = 'PokeDive best Pokémon, starters & type counters'

    def mon_card(slug, name, sub, href=None):
        inner = (
            f'<img class="px-art" src="/assets/pokedive/pokemon/{slug}-40.webp" width="40" height="40" loading="eager" alt="{escape(name)} portrait in PokéDive">'
            f'<div><strong>{escape(name)}</strong><span>{escape(sub)}</span></div>'
        )
        if href:
            return f'<li><a class="pd-mon-card" href="{href}">{inner}</a></li>'
        return f'<li class="pd-mon-card">{inner}</li>'

    starter_cards = '<ul class="pd-mon-grid">' + ''.join([
        mon_card('charizard', 'Charizard (Charmander)', 'Apex · Fire / Flying · Calc', '/pokedive/best-pokemon/?preset=charizard#calculator'),
        mon_card('typhlosion', 'Typhlosion (Cyndaquil)', 'Apex · Fire · Moves', '/pokedive/moves/?type=Fire'),
        mon_card('swampert', 'Swampert (Mudkip)', 'Apex · Water / Ground · Calc', '/pokedive/best-pokemon/?preset=swampert#calculator'),
        mon_card('infernape', 'Infernape (Chimchar)', 'Apex · Fire / Fighting · Calc', '/pokedive/best-pokemon/?preset=infernape#calculator'),
        mon_card('delphox', 'Delphox (Fennekin)', 'Apex · Fire / Psychic · Moves', '/pokedive/moves/?type=Psychic'),
    ]) + '</ul>'

    apex_feature_cards = '<ul class="pd-mon-grid">' + ''.join([
        mon_card('garchomp', 'Garchomp (#445)', 'Full Build Guide · F94+', '/pokedive/garchomp/'),
        mon_card('arceus', 'Arceus (#493)', '9-Plate Raid & Build', '/pokedive/arceus/'),
        mon_card('deoxys', 'Deoxys (#386)', '4 Formes & Orbital Raid', '/pokedive/deoxys/'),
        mon_card('dragonite', 'Dragonite (#149)', 'Apex · Dragon / Flying · 5 routes', '/pokedive/moves/?type=Dragon'),
        mon_card('metagross', 'Metagross (#376)', 'Apex · Steel / Psychic · 7 routes', '/pokedive/moves/?type=Steel'),
        mon_card('tyranitar', 'Tyranitar (#248)', 'Apex · Rock / Dark · 6 routes', '/pokedive/moves/?type=Dark'),
    ]) + '</ul>'

    starter_rows = [
        [
            f'<strong>{escape(s["starter"])}</strong> → {escape(s["final"])}',
            f'<span class="pd-badge{" epic" if s["rarity"] != "Apex" else ""}">{escape(s["rarity"])}</span>',
            ' / '.join(f'<a href="/pokedive/moves/?type={escape(tp)}">{escape(tp)}</a>' for tp in s['types']),
            escape(', '.join(s['biomes'])),
        ]
        for s in STARTERS_LIST
    ]

    route_counter_rows = [
        ['<strong>Mossy Woods</strong> (Berries)', 'Grass, Bug, Normal, Flying, Fairy, Poison', '<a href="/pokedive/moves/?type=Fire"><strong>Fire</strong></a>, Ice, Flying, Steel · <a href="/pokedive/best-pokemon/?route=Mossy+Woods#apex-roster">Filter Apex →</a>', 'Grass, Fighting, Dark'],
        ['<strong>Golden Canyon</strong> (Materials)', 'Ground, Rock, Fighting, Steel, Normal, Dark', '<a href="/pokedive/moves/?type=Water"><strong>Water</strong></a>, Grass, Fighting, Ground · <a href="/pokedive/best-pokemon/?route=Golden+Canyon#apex-roster">Filter Apex →</a>', 'Fire, Electric, Poison'],
        ['<strong>Gloom Marsh</strong> (Berries)', 'Poison, Water, Grass, Bug, Ghost, Dark, Ground', '<a href="/pokedive/moves/?type=Ground"><strong>Ground</strong></a>, Psychic, Fire, Ice · <a href="/pokedive/best-pokemon/?route=Gloom+Marsh#apex-roster">Filter Apex →</a>', 'Fairy, Grass, Fighting'],
        ['<strong>Forgotten Ruins</strong> (Materials)', 'Rock, Ground, Psychic, Ghost, Steel, Fighting', '<a href="/pokedive/moves/?type=Ghost"><strong>Ghost</strong></a>, Water, Ground, Dark · <a href="/pokedive/best-pokemon/?route=Forgotten+Ruins#apex-roster">Filter Apex →</a>', 'Normal, Poison, Electric'],
        ['<strong>Ember Crater</strong> (Materials)', 'Fire, Rock, Ground, Dragon, Steel, Ghost, Dark', '<a href="/pokedive/moves/?type=Water"><strong>Water</strong></a>, Ground, Fighting · <a href="/pokedive/best-pokemon/?route=Ember+Crater#apex-roster">Filter Apex →</a>', 'Grass, Bug, Ice, Steel'],
        ['<strong>Fungal Grove</strong> (Shards)', 'Grass, Bug, Poison, Fairy, Psychic, Dark', '<a href="/pokedive/moves/?type=Fire"><strong>Fire</strong></a>, Flying, Steel, Poison · <a href="/pokedive/best-pokemon/?route=Fungal+Grove#apex-roster">Filter Apex →</a>', 'Fighting, Dragon, Water'],
        ['<strong>Frost Grotto</strong> (Shards)', 'Ice, Water, Steel, Psychic, Fairy, Normal', '<a href="/pokedive/moves/?type=Fighting"><strong>Fighting</strong></a>, Fire, Electric, Steel · <a href="/pokedive/best-pokemon/?route=Frost+Grotto#apex-roster">Filter Apex →</a>', 'Dragon, Grass, Flying'],
        ['<strong>Sunken Reef</strong> (Shards)', 'Water, Ice, Poison, Psychic, Flying', '<a href="/pokedive/moves/?type=Electric"><strong>Electric</strong></a>, Rock, Grass, Dark · <a href="/pokedive/best-pokemon/?route=Sunken+Reef#apex-roster">Filter Apex →</a>', 'Fire, Ground, Fighting'],
        ['<strong>Storm Plant</strong> (Shards)', 'Electric, Steel', '<a href="/pokedive/moves/?type=Ground"><strong>Ground</strong></a>, Fire, Fighting · <a href="/pokedive/best-pokemon/?route=Storm+Plant#apex-roster">Filter Apex →</a>', 'Water, Flying, Ice'],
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

    apex_routes = ['Mossy Woods', 'Golden Canyon', 'Gloom Marsh', 'Forgotten Ruins', 'Ember Crater', 'Fungal Grove', 'Frost Grotto', 'Sunken Reef', 'Storm Plant']
    apex_types = sorted({tp for p in APEX_LIST for tp in p['types']})
    route_opts = '<option value="">All 9 routes</option>' + ''.join(f'<option value="{escape(r)}">{escape(r)}</option>' for r in apex_routes)
    apex_type_opts = '<option value="">All 18 types</option>' + ''.join(f'<option value="{escape(t)}">{escape(t)}</option>' for t in apex_types)

    calc_html = (
        '<div class="pd-calc-box">'
        '<form id="pd-calc-form" class="pd-calc-grid" aria-label="PokéDive 65/35 Damage and Dojo Build Calculator">'
        '<div class="pd-filter-field"><label for="pd-calc-preset">Pokémon preset</label>'
        '<select id="pd-calc-preset">'
        '<option value="garchomp">Garchomp (Apex · 130/80)</option>'
        '<option value="arceus">Arceus (Legendary · 120/120)</option>'
        '<option value="deoxys-attack">Deoxys Attack (180/180)</option>'
        '<option value="deoxys-speed">Deoxys Speed (95/95 · 180 Spe)</option>'
        '<option value="deoxys-defense">Deoxys Defense (70/70 · 160 Def)</option>'
        '<option value="deoxys-normal">Deoxys Normal (150/150)</option>'
        '<option value="charizard">Charizard (Apex · 84/109)</option>'
        '<option value="swampert">Swampert (Apex · 110/85)</option>'
        '<option value="infernape">Infernape (Apex · 104/104)</option>'
        '</select></div>'
        '<div class="pd-filter-field"><label for="pd-calc-dojo">Makuhita Dojo (+4%/sess)</label>'
        '<select id="pd-calc-dojo">'
        '<option value="0">0 sessions (+0%)</option>'
        '<option value="3">Lv 1 max · 3 sessions (+12%)</option>'
        '<option value="5">Lv 2 max · 5 sessions (+20%)</option>'
        '<option value="8" selected>Lv 3 max · 8 sessions (+32%)</option>'
        '</select></div>'
        '<div class="pd-filter-field"><label for="pd-calc-nature">Nature / Mint</label>'
        '<select id="pd-calc-nature">'
        '<option value="1.1" selected>Offensive (+10%)</option>'
        '<option value="1.0">Neutral (0%)</option>'
        '<option value="0.9">Defensive (−10%)</option>'
        '</select></div>'
        '<div class="pd-filter-field"><label for="pd-calc-protein">Protein stacks (+15%)</label>'
        '<select id="pd-calc-protein">'
        '<option value="0">0 Protein (+0%)</option>'
        '<option value="1" selected>1 Protein (+15%)</option>'
        '<option value="2">2 Proteins (+30%)</option>'
        '<option value="3">3 Proteins (+45%)</option>'
        '</select></div>'
        '</form>'
        '<div class="pd-calc-checks">'
        '<label><input type="checkbox" id="pd-calc-curry" checked> Spinda’s Spicy Curry (+12% Damage)</label>'
        '<label><input type="checkbox" id="pd-calc-milk"> Spinda’s Moomoo Milk (+25 Max HP)</label>'
        '</div>'
        '<div class="pd-calc-stats" aria-live="polite">'
        '<div class="pd-calc-stat"><span>65/35 Base Blend</span><b id="pd-out-blend">112.5</b></div>'
        '<div class="pd-calc-stat"><span>Buffed Damage Index</span><b id="pd-out-dmg">210.4</b></div>'
        '<div class="pd-calc-stat"><span>Avg Defense (Def/Sp.D)</span><b id="pd-out-def">90.0</b></div>'
        '<div class="pd-calc-stat"><span>Effective HP Index</span><b id="pd-out-hp">142.6</b></div>'
        '</div>'
        '<p class="pd-calc-summary" id="pd-out-summary">Garchomp (Dragon / Ground): 65/35 base blend 112.5 (Atk 130 / Sp.A 80) → 210.4 with Dojo +32% (8/8), +10% nature, Protein ×1 + Spicy Curry.</p>'
        '<div class="pd-tool-bar">'
        '<div class="pd-calc-links" id="pd-out-links"><a href="/pokedive/garchomp/">Open Garchomp guide →</a><a href="/pokedive/moves/?type=Dragon">Filter Dragon mastery moves →</a></div>'
        '<div class="pd-share-wrap"><button type="button" class="pd-share-btn" id="pd-calc-share">Copy Share Link</button><span class="pd-share-note" id="pd-calc-share-note" aria-live="polite"></span></div>'
        '</div></div>'
    )

    apex_filter_bar = (
        '<form class="filter-bar pd-filters pd-apex-filters" id="pd-apex-filter" role="search" aria-label="Filter all 63 PokéDive Apex Pokémon">'
        '<div class="pd-filter-field"><label for="pd-apex-search">Search Apex Pokémon</label>'
        '<input id="pd-apex-search" type="search" maxlength="80" placeholder="e.g. Garchomp, Metagross, Dragon…" autocomplete="off"></div>'
        f'<div class="pd-filter-field"><label for="pd-apex-route">Route</label><select id="pd-apex-route">{route_opts}</select></div>'
        f'<div class="pd-filter-field"><label for="pd-apex-type">Type</label><select id="pd-apex-type">{apex_type_opts}</select></div>'
        '<button type="button" class="pd-filter-reset" id="pd-apex-reset">Reset</button>'
        '</form>'
        f'<p class="pd-filter-meta" id="pd-apex-count" aria-live="polite">Showing {len(APEX_LIST)} of {len(APEX_LIST)} official Apex Pokémon</p>'
    )

    apex_trs = []
    for p in APEX_LIST:
        biomes_attr = '|'.join(p['biomes'])
        types_attr = '|'.join(p['types'])
        search_attr = f'#{p["dex_no"]:04d} {p["name"]} {" ".join(p["types"])} {" ".join(p["biomes"])}'
        name_cell = f'<a href="/pokedive/garchomp/"><strong>{escape(p["name"])}</strong> (Full Guide →)</a>' if p['slug'] == 'garchomp' else f'<strong>{escape(p["name"])}</strong>'
        type_cell = ' / '.join(f'<a href="/pokedive/moves/?type={escape(tp)}">{escape(tp)}</a>' for tp in p['types'])
        apex_trs.append(
            f'<tr data-slug="{escape(p["slug"])}" data-biomes="{escape(biomes_attr, quote=True)}" data-types="{escape(types_attr, quote=True)}" data-search="{escape(search_attr, quote=True)}">'
            f'<td>#{p["dex_no"]:04d}</td><td>{name_cell}</td><td>{type_cell}</td><td>{escape(", ".join(p["biomes"]))}</td></tr>'
        )
    apex_trs.append('<tr id="pd-apex-empty" class="pd-empty-row" hidden><td colspan="4">No Apex Pokémon match that route and type filter. Click Reset to show all 63.</td></tr>')
    apex_table = (
        '<div class="table-wrap" role="region" aria-label="All 63 official Apex rarity Pokémon in PokéDive; scroll on small screens" tabindex="0">'
        '<table><thead><tr><th scope="col">Dex #</th><th scope="col">Apex Pokémon (63 total)</th><th scope="col">Types (Moves Link)</th><th scope="col">Routes where it spawns</th></tr></thead>'
        f'<tbody id="pd-apex-body">{"".join(apex_trs)}</tbody></table></div>'
    )

    sections = [
        ('calculator', '65/35 Build Calculator (Dojo, Nature, Protein & Café)',
         '<p>Because PokéDive scales every attack off <strong>65% of your higher attack stat + 35% of the lower one</strong>, use this zero-storage calculator to compare Apex carries and Raid mythicals with Makuhita Dojo (+32% max), Mints, Protein and Spinda’s Café dishes, then copy a shareable URL for your co-op squad:</p>'
         + calc_html),

        ('starters', f'Best starters: {len(APEX_STARTERS)} Apex finals vs {len(EPIC_STARTERS)} Epic finals',
         f'<p>Across the {len(STARTERS_LIST)} Gen 1–9 starter lines in the official PokéDive Pokédex, exactly <strong>{len(APEX_STARTERS)} final evolutions</strong> sit in the <strong>Apex</strong> rarity tier (one tier below Legendary, alongside pseudo-legendaries) while the remaining {len(EPIC_STARTERS)} sit in <strong>Epic</strong>. '
         f'Because <strong>Fire</strong> sweeps your opening Mossy Woods runs and <strong>Water/Ground</strong> dominates Golden Canyon, Forgotten Ruins and Ember Crater, <strong>Mudkip (Swampert)</strong>, <strong>Chimchar (Infernape)</strong> and <strong>Charmander (Charizard)</strong> are the cleanest early-to-late picks:</p>'
         + starter_cards
         + '<p class="notice"><strong>Progression tip:</strong> Rescuing a final evolution directly on a deep floor starts with higher Floor-1 stats than bringing a first-stage starter from Floor 1. Train your main at <a href="/pokedive/haven/#places">Makuhita Dojo (+32% HP/Damage + IV Forge)</a>, and pair it with <a href="/pokedive/moves/">mastered moves and status finishers</a>.</p>'
         + table(['Starter → Final form', 'Official rarity', 'Final types', 'Wild rescue routes (final form)'], starter_rows, 'All 27 Gen 1 to 9 starter final forms in PokéDive')),

        ('route-counters', 'Best types to bring on all 9 routes',
         '<p>Routes never change enemy types mid-expedition, so matching your Pokémon’s type to the route matters more than chasing a single universal carry. Use the direct links below to filter matching Apex carries or mastery moves alongside the <a href="/pokedive/routes/">9-route guardian guide</a> and <a href="/pokedive/raids-multiplayer/">10-player raid guide</a>:</p>'
         + table(['Route (resource)', 'Main enemy types', 'Best attacking types & Apex filter', 'Avoid bringing (weak on route)'], route_counter_rows, 'Best counter types for all 9 PokéDive routes')),

        ('no-immunities', f'PokéDive’s no-immunity rule & full {len(TYPE_CHART)}-type chart',
         '<p><strong>In PokéDive, nothing is immune to any type.</strong> Every matchup that deals zero damage in the main-series games deals reduced ("not very effective") damage here instead. That means Ground can still damage Flying enemies, Electric still damages Ground enemies, and you can never rely on a Ghost or Flying immunity to ignore hits:</p>'
         + table(['Matchup', 'Main-series Pokémon', 'PokéDive rule'], no_imm_rows, 'Main-series immunities changed to resistances in PokéDive')
         + table(['Type', 'Hits hard (Super effective)', 'Hits weakly (Not very effective)', 'Careful against (Weak to)', 'Holds up well (Resists)'], type_rows, 'Complete 18-type PokéDive matchup chart')),

        ('apex-roster', f'Filter all {len(APEX_LIST)} official Apex Pokémon by route & type',
         f'<p>The official {ext(WIKI_URL, "PokéDive Pokédex")} classifies its {POKEDEX_TOTAL} Pokémon into six rarity tiers: <strong>Legendary (88)</strong>, <strong>Apex ({len(APEX_LIST)})</strong>, <strong>Epic (158)</strong>, <strong>Rare (266)</strong>, <strong>Uncommon (205)</strong> and <strong>Common (191)</strong>. '
         f'Use our dedicated deep guides for <a href="/pokedive/garchomp/">Garchomp (Gible F9 → Garchomp F94+)</a>, <a href="/pokedive/arceus/">Arceus (9-Plate Raid)</a> and <a href="/pokedive/deoxys/">Deoxys (4 Formes)</a>, or filter all 63 Apex species below:</p>'
         + apex_feature_cards
         + apex_filter_bar
         + apex_table),

        ('faq', 'Quick questions on best Pokémon & types',
         '<details><summary>What are the best starters in PokéDive?</summary><p>Five Gen 1–9 starters reach the official Apex rarity tier at final evolution: Mudkip (Swampert), Chimchar (Infernape), Charmander (Charizard), Cyndaquil (Typhlosion) and Fennekin (Delphox). Charmander/Chimchar clear early Mossy Woods fastest, while Mudkip covers Golden Canyon, Forgotten Ruins and Ember Crater.</p></details>'
         '<details><summary>How do you get Garchomp in PokéDive?</summary><p>Garchomp is an Apex Dragon/Ground Pokémon that appears frequently as a lost rescue starting on Floor 94 in Golden Canyon, Gloom Marsh, Forgotten Ruins and Ember Crater. You can also hatch it via Chansey Day Care, pull it from Poké Balls, or evolve Gible mid-run (Lv 24 Gabite, Lv 48 Garchomp).</p></details>'
         '<details><summary>Are there type immunities in PokéDive?</summary><p>No. Official PokéDive type rules remove all immunities — matchups that have no effect in main-series Pokémon (such as Ground vs Flying or Electric vs Ground) simply hit weakly instead.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h in [
            ('calculator', '65/35 Build Calculator'),
            ('starters', 'Best Starters (27)'),
            ('route-counters', '9-Route Counters'),
            ('no-immunities', '18-Type Chart'),
            ('apex-roster', f'Filter {len(APEX_LIST)} Apex'),
            ('faq', 'FAQ'),
        ]
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    best_strip = action_strip([
        ('/pokedive/garchomp/', 'Garchomp Deep Build'),
        ('/pokedive/arceus/', 'Arceus 9-Plate Raid'),
        ('/pokedive/deoxys/', 'Deoxys 4 Formes'),
        ('#calculator', '65/35 Damage Calculator'),
        ('#apex-roster', 'Filter 63 Apex Pokémon'),
        ('/pokedive/moves/', 'Filter 72 Move Evolutions'),
    ], 'Best Pokémon tools and entity guides')

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Best Pokémon, starters &amp; types</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Five starter finals sit in PokéDive’s official Apex rarity tier — Charizard, Typhlosion, Swampert, Infernape and Delphox — alongside {len(APEX_LIST) - len(APEX_STARTERS)} other Apex powerhouses like Garchomp, Metagross and Dragonite.</strong> '
        f'Pick Fire for early Mossy Woods, Water/Ground for Canyon/Crater, and remember that PokéDive removes all type immunities.</p></div>'
        f'{best_strip}'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    extra_js = '<script defer src="/assets/pokedive/roster-planner.js"></script>'
    return page_shell('/pokedive/best-pokemon/', title, desc, '/assets/pokedive/pokemon/garchomp-40.webp', 'other', main, extra_scripts=extra_js)


def build_moves():
    title = 'PokeDive Moves: 72 Evolutions, Statuses & Ultimates'
    desc = f'Complete PokéDive moves database: filter and sort all {len(MASTERY_CHAINS)} move mastery evolutions (+ and Mastered), {len(BASIC_MOVES)} basic attacks, {len(STATUS_COMBOS)} status combos & {len(ULTIMATES)} ultimates.'
    h1 = 'PokeDive moves, evolutions & type ultimates'

    all_types = sorted({m['type'] for m in MASTERY_CHAINS})
    all_shapes = sorted({m['shape'] for m in MASTERY_CHAINS})
    all_statuses = sorted({m['status'] for m in MASTERY_CHAINS if m['status'] != 'None'}) + ['None']

    type_opts = '<option value="">All types</option>' + ''.join(f'<option value="{escape(t)}">{escape(t)}</option>' for t in all_types)
    shape_opts = '<option value="">All shapes</option>' + ''.join(f'<option value="{escape(s)}">{escape(s)}</option>' for s in all_shapes)
    status_opts = '<option value="">All statuses</option>' + ''.join(f'<option value="{escape(s)}">{escape(s)}</option>' for s in all_statuses)
    sort_opts = (
        '<option value="type">Type (A–Z)</option>'
        '<option value="name">Move name (A–Z)</option>'
        '<option value="damage">Damage (High–Low)</option>'
        '<option value="cooldown">Cooldown (Short–Long)</option>'
    )

    preset_bar = (
        '<div class="pd-preset-bar" aria-label="Quick filter presets">'
        '<strong>Quick filters:</strong>'
        '<a href="/pokedive/moves/?status=Burned" data-move-preset="status=Burned">Burned Combos</a>'
        '<a href="/pokedive/moves/?status=Soaked" data-move-preset="status=Soaked">Soaked Combos</a>'
        '<a href="/pokedive/moves/?status=Exposed" data-move-preset="status=Exposed">Exposed Combos</a>'
        '<a href="/pokedive/moves/?status=Paralyzed" data-move-preset="status=Paralyzed">Paralyzed Combos</a>'
        '<a href="/pokedive/moves/?shape=Line&amp;sort=damage" data-move-preset="shape=Line&sort=damage">High-Dmg Lines</a>'
        '<a href="/pokedive/moves/?sort=cooldown" data-move-preset="sort=cooldown">Fast Cooldown</a>'
        '</div>'
    )

    filter_bar = (
        '<form class="filter-bar pd-filters" id="pd-moves-filter" role="search" aria-label="Filter and sort PokéDive move mastery chains">'
        '<div class="pd-filter-field"><label for="pd-move-search">Search move or evolution</label>'
        '<input id="pd-move-search" type="search" maxlength="80" placeholder="e.g. Flamethrower, Blast Burn, Freeze…" autocomplete="off"></div>'
        f'<div class="pd-filter-field"><label for="pd-move-type">Type</label><select id="pd-move-type">{type_opts}</select></div>'
        f'<div class="pd-filter-field"><label for="pd-move-shape">Shape</label><select id="pd-move-shape">{shape_opts}</select></div>'
        f'<div class="pd-filter-field"><label for="pd-move-status">Status</label><select id="pd-move-status">{status_opts}</select></div>'
        f'<div class="pd-filter-field"><label for="pd-move-sort">Sort by</label><select id="pd-move-sort" data-sort="type">{sort_opts}</select></div>'
        '<button type="button" class="pd-filter-reset" id="pd-move-reset">Reset</button>'
        '</form>'
        + preset_bar
        + '<div class="pd-tool-bar">'
        f'<p class="pd-filter-meta" id="pd-moves-count" aria-live="polite">Showing {len(MASTERY_CHAINS)} of {len(MASTERY_CHAINS)} mastery evolution chains</p>'
        '<div class="pd-share-wrap"><button type="button" class="pd-share-btn" id="pd-move-share">Copy Share Link</button>'
        '<span class="pd-share-note" id="pd-move-share-note" aria-live="polite"></span></div>'
        '</div>'
    )

    mastery_trs = []
    for idx, m in enumerate(MASTERY_CHAINS):
        load_attr = 'eager' if idx < 8 else 'lazy'
        icon_html = f'<img src="/assets/pokedive/moves/{escape(m["slug"])}.svg" width="32" height="32" loading="{load_attr}" alt="">'
        cell0 = f'<div class="pd-move-cell">{icon_html}<div><strong>{escape(m["name"])}</strong><br><small>{escape(m["type"])} · {escape(m["shape"])}</small></div></div>'
        st_badge = f'<span class="pd-badge">{escape(m["status"])}</span>' if m['status'] != 'None' else '—'
        mastery_trs.append(
            f'<tr id="move-{escape(m["slug"])}" data-slug="{escape(m["slug"])}" data-name="{escape(m["name"])}" data-type="{escape(m["type"])}" data-shape="{escape(m["shape"])}" data-damage="{escape(m["damage"])}" data-cooldown="{escape(m["cooldown"])}" data-status="{escape(m["status"])}">'
            f'<td>{cell0}</td>'
            f'<td>{escape(m["plus_bonus"])}</td>'
            f'<td><strong>{escape(m["mastered"])}</strong></td>'
            f'<td>{escape(m["damage"])} / {escape(m["cooldown"])}</td>'
            f'<td>{st_badge}</td></tr>'
        )
    mastery_trs.append('<tr id="pd-moves-empty" class="pd-empty-row" hidden><td colspan="5">No move mastery chains match those filters. Click Reset to view all 72 chains.</td></tr>')

    mastery_table = (
        '<div class="table-wrap" role="region" aria-label="All 72 PokéDive move mastery evolution chains; scroll on small screens" tabindex="0">'
        '<table class="sortable"><thead><tr>'
        '<th scope="col">Base special move</th>'
        '<th scope="col">+ Upgrade effect</th>'
        '<th scope="col">Mastered evolution</th>'
        '<th scope="col">Damage / Cooldown</th>'
        '<th scope="col">Status</th>'
        '</tr></thead>'
        f'<tbody id="pd-mastery-body">{"".join(mastery_trs)}</tbody></table></div>'
    )

    basic_rows = [
        [
            f'<div class="pd-move-cell"><img src="/assets/pokedive/moves/{escape(b["slug"])}.svg" width="32" height="32" loading="lazy" alt=""><strong>{escape(b["name"])}</strong></div>',
            f'<strong>{escape(b["type"])}</strong>',
            escape(b['shape']),
            f'{escape(b["damage"])} / {escape(b["cooldown"])}',
            escape(b['status']),
        ]
        for b in BASIC_MOVES
    ]

    ult_rows = [
        [f'<strong>{escape(u["type"])}</strong>', f'<strong>{escape(u["name"])}</strong>', escape(u['status'])]
        for u in ULTIMATES
    ]

    status_rows = [
        [f'<strong>{escape(s["name"])}</strong>', escape(s['combo_note'])]
        for s in STATUS_COMBOS
    ]

    shape_rows = [
        [f'<strong>{escape(s["name"])}</strong>', str(s['count']), escape(s['desc'])]
        for s in MOVE_SHAPES
    ]

    mega_move_rows = []
    for e in MEGA_ROSTER:
        t_txt = f'{"/".join(e["base_types"])} → <strong>{"/".join(e["form_types"])}</strong>' if e['type_changed'] else '/'.join(e['base_types'])
        mega_move_rows.append([
            f'<strong>{escape(e["form"])}</strong> (#{escape(e["dex"])})',
            'Mega Stone',
            t_txt,
            f'<strong>{escape(e["sig_move"])}</strong>',
            f'<strong>{escape(e["ult_move"])}</strong>',
        ])
    for e in LEGENDARY_FORMS:
        t_txt = f'{"/".join(e["base_types"])} → <strong>{"/".join(e["form_types"])}</strong>' if e['type_changed'] else '/'.join(e['base_types'])
        mega_move_rows.append([
            f'<strong>{escape(e["form"])}</strong> (#{escape(e["dex"])})',
            escape(e['item']),
            t_txt,
            f'<strong>{escape(e["sig_move"])}</strong>',
            f'<strong>{escape(e["ult_move"])}</strong>',
        ])
    type_changers = [e['form'] for e in (MEGA_ROSTER + LEGENDARY_FORMS) if e['type_changed']]

    sections = [
        ('basic-attacks', f'All {len(BASIC_MOVES)} type basic attacks (auto-fire)',
         f'<p>Every Pokémon automatically fires its type’s basic attack at the nearest enemy with zero cooldown. Basic attacks do not upgrade with use, but many apply a free <strong>Primer status</strong> that powers up your special Finishers. Remember that all attacks use the <a href="/pokedive/haven/#stats">65%/35% Attack/Sp. Atk blend</a>:</p>'
         + table(['Basic attack', 'Type', 'Shape', 'Damage / Cooldown', 'Status inflicted'], basic_rows, 'All 18 basic auto-attacks in PokéDive')),

        ('ultimates', f'All {len(ULTIMATES)} type ultimates',
         f'<p>Your ultimate charges as you deal damage and clears enemies around you on cast. Across all {len(ULTIMATES)} types, <strong>{sum(1 for u in ULTIMATES if u["status"] != "None")} ultimates inflict a status effect</strong> while the remaining {sum(1 for u in ULTIMATES if u["status"] == "None")} deliver pure raw burst:</p>'
         + table(['Type', 'Ultimate name', 'Status inflicted'], ult_rows, 'All 18 type ultimates in PokéDive')),

        ('mega-moves', f'All {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} Mega & Legendary Form exclusive moves',
         f'<p><strong>Activating a Mega Evolution ({len(MEGA_ROSTER)} Megas) or Legendary Form Change ({len(LEGENDARY_FORMS)} Legendaries) on a route immediately fills your ultimate gauge and swaps in a dedicated signature special and form ultimate for {MEGA_RULES["duration_sec"]} seconds</strong> (once per floor; ends if fainted). '
         f'Six forms also gain a new type combination while transformed: <strong>{escape(", ".join(type_changers))}</strong>. Check <a href="/pokedive/raids-multiplayer/#mega-forms">Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors) unlock rules and damage modifiers →</a></p>'
         + table(['Transformed form', 'Unlock item', 'Type (change in bold)', 'Exclusive special', 'Form ultimate'], mega_move_rows, f'All {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} Mega Evolution and Legendary Form exclusive moves and ultimates in PokéDive')
         + f'<p class="notice"><strong>30–31 Dec 2026 expansion &amp; balance note:</strong> These {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} Mega and Legendary Form kits add {3 * (len(MEGA_ROSTER) + len(LEGENDARY_FORMS))} 3-tier move entries to the official Wiki (26 Megas + 7 Legendary Form Changes on 30 Dec, followed by 8 Legendary/Mythical Megas on 31 Dec). In the 30 Dec balance pass, {len(SIG_DOWNGRADES)} existing signature moves stepped down from <em>Very high</em> to <em>High</em> damage: {escape(", ".join(SIG_DOWNGRADES))}.</p>'),

        ('status-combos', f'Primer & Finisher status combos + {len(MOVE_SHAPES)} shapes',
         '<p>PokéDive rewards pairing a <strong>Primer move</strong> (marked with a solid dot in-game) that inflicts a status with a <strong>Finisher move</strong> (marked with a diamond) that consumes that status for heavy bonus damage (displayed as <em>Finisher!</em>). If a Finisher hits an enemy without its required status, it deals normal damage only:</p>'
         + table(['Status effect (7 total)', 'How to trigger & capitalize on it'], status_rows, 'All 7 status effects and combo synergies')
         + f'<p><strong>Official Wiki scale &amp; Exclusive moves:</strong> The full {ext(WIKI_MOVES_URL, "PokéDive Wiki Attacks index")} lists <strong>{TOTAL_WIKI_MOVES} entries</strong> — including <strong>{SIG_MOVE_VARIANTS} family-exclusive and Mega/form signature move variants</strong> that grant eligible Pokémon an extra dedicated button on their move bar. Across all entries, attacks fall into these shapes:</p>'
         + table(['Attack shape', 'Wiki entries', 'Targeting behavior'], shape_rows, 'Attack shapes across PokéDive')),

        ('faq', 'Quick questions on moves & mastery',
         '<details><summary>How do moves evolve in PokéDive?</summary><p>Every expedition you cast your two special moves repeatedly to level them up: first they unlock a “+” upgrade (such as a second blast, double cast or landing shockwave), and once mastered they evolve into a stronger Mastered move (for example, Flamethrower → Flamethrower + → Blast Burn).</p></details>'
         '<details><summary>What do Primer and Finisher move roles mean?</summary><p>Primer moves (solid-dot icon in-game) apply a status effect (Burned, Soaked, Paralyzed, Poisoned, Frozen, Exposed or Confused), while Finisher moves (diamond icon) consume that status for bonus burst damage or healing. Apply the Primer first, then cast your Finisher.</p></details>'
         '<details><summary>Do physical and special moves scale differently?</summary><p>No. PokéDive has no physical/special move split — every basic attack, special, exclusive move and ultimate scales off 65% of your Pokémon’s higher attack stat plus 35% of the lower one.</p></details>'
         f'<details><summary>Do Mega Evolutions and Legendary form changes add new moves?</summary><p>Yes. All {len(MEGA_ROSTER)} Mega Evolutions and {len(LEGENDARY_FORMS)} Legendary Form Changes replace your active kit for {MEGA_RULES["duration_sec"]} seconds with a unique form special move and form ultimate — and pressing the transform button immediately fills your ultimate bar.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h in [
            ('mastery-chains', f'All {len(MASTERY_CHAINS)} Mastery Chains'),
            ('basic-attacks', f'{len(BASIC_MOVES)} Basic Attacks'),
            ('ultimates', f'{len(ULTIMATES)} Type Ultimates'),
            ('mega-moves', f'{len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} Mega & Form Moves'),
            ('status-combos', '7 Status Combos & Shapes'),
            ('faq', 'Quick Questions'),
        ]
    ) + '</nav>'

    moves_strip = action_strip([
        ('/pokedive/garchomp/#stats-moves', 'Garchomp Dragon/Ground Kit'),
        ('/pokedive/arceus/#build-moves', 'Arceus Judgment Kit'),
        ('/pokedive/deoxys/#moves-items', 'Deoxys Psychic Kit'),
        ('/pokedive/best-pokemon/#calculator', '65/35 Build Calculator'),
        ('/pokedive/haven/#held-items', 'Cell Battery & Held Items'),
    ], 'Move build guides and calculators')

    prose = (
        '<article class="prose">'
        f'<div id="mastery-chains">{filter_bar}{mastery_table}{moves_strip}</div>'
        + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections)
        + '</article>'
    )

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Moves, evolutions &amp; ultimates</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Use special moves repeatedly during runs to unlock their “+” upgrade and evolve them into stronger Mastered attacks across all {len(MASTERY_CHAINS)} mastery chains.</strong> '
        f'Pair a status Primer with a Finisher for bonus burst, and filter every type’s mastery evolution, auto-fire basic attack and ultimate below.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    extra_js = '<script defer src="/assets/pokedive/moves-filter.js"></script>'
    return page_shell('/pokedive/moves/', title, desc, '/assets/pokedive/pokemon/charizard-40.webp', 'database', main, extra_scripts=extra_js)


def build_raids_multiplayer():
    title = 'PokeDive Raids, Arceus, Deoxys, Coliseum & Co-op Guide'
    desc = f'PokéDive multiplayer & endgame guide: Arceus {len(ARCEUS_PLATES)}-Plate raid, Deoxys {len(DEOXYS_FORMES)} Formes, Articuno & Regis raids, Coliseum {len(COLISEUM_LEAGUES)} leagues, Haunted Mansion & {PARTY_LIMITS["expedition_max"]}-player co-op.'
    h1 = 'PokeDive raids, Coliseum & multiplayer guide'

    boss_cards = '<ul class="pd-mon-grid">' + ''.join([
        f'<li class="pd-mon-card"><img class="px-art" src="/assets/pokedive/pokemon/{slug}-40.webp" width="40" height="40" loading="eager" alt=""><div><strong>{escape(name)}</strong><span>{escape(sub)}</span></div></li>'
        for slug, name, sub in [
            ('arceus', 'Arceus (#493)', 'Hall of Origin · 10p · 10 min'),
            ('deoxys', 'Deoxys (#386)', 'Origin Island · 10p · 8 min'),
            ('articuno', 'Shiny Articuno (#144)', 'Seafoam Islands · 10p · 7 min'),
            ('regirock', 'Regirock (#377)', 'Three Regis · Rock cover'),
            ('regice', 'Regice (#378)', 'Three Regis · Ice Beam'),
            ('registeel', 'Registeel (#379)', 'Three Regis · 3 floor plates'),
        ]
    ]) + '</ul>'

    spiritomb_card = (
        '<ul class="pd-mon-grid"><li class="pd-mon-card">'
        '<img class="px-art" src="/assets/pokedive/pokemon/spiritomb-40.webp" width="40" height="40" loading="lazy" alt="">'
        '<div><strong>Spiritomb (#442)</strong><span>Haunted Mansion · 10F speedrun boss</span></div></li></ul>'
    )

    raid_overview = table(
        [f'Raid ({len(RAIDS)} total)', 'Arena & entry', 'Scale & timer', 'Unlock requirement', 'Core mechanics & rewards'],
        [
            [
                f'<strong>{escape(r["name"])}</strong>',
                escape(r['location']),
                f'{escape(r["players"])} · Lv {r["level"]} · <strong>{r["timer_min"]} min</strong>',
                escape(r['unlock']),
                f'{escape(r["mechanics"])} <strong>Rewards:</strong> {escape(r["rewards"])}',
            ]
            for r in RAIDS
        ],
        'All 4 ten-player PokéDive raids overview'
    )

    plates_table = table(
        ['Route (Guardian drop)', 'Arceus Plate', 'Arceus & Judgment type'],
        [[f'<strong>{escape(p["route"])}</strong>', escape(p['plate']), escape(p['type'])] for p in ARCEUS_PLATES],
        'All 9 Arceus Plates by PokéDive route'
    )

    deoxys_table = table(
        [f'Deoxys Forme ({len(DEOXYS_FORMES)} total)', 'Role', 'HP', 'Atk', 'Def', 'Sp.A', 'Sp.D', 'Spe'],
        [
            [f'<strong>{escape(d["forme"])}</strong>', escape(d['role']), str(d['hp']), str(d['atk']), str(d['def']), str(d['spa']), str(d['spd']), str(d['spe'])]
            for d in DEOXYS_FORMES
        ],
        'Deoxys 4 Formes exact base stats in PokéDive'
    )

    coliseum_table = table(
        [f'League ({len(COLISEUM_LEAGUES)} tiers)', 'Special rule', 'Enemy scaling', 'Per-act reward', 'Champion & first-clear rewards'],
        [
            [
                f'<strong>{escape(c["league"])}</strong>',
                escape(c['rule']),
                escape(c['scaling']),
                escape(c['act_reward']),
                f'<strong>Win:</strong> {escape(c["champion_reward"])}<br><small>First clear: {escape(c["first_clear"])}</small>',
            ]
            for c in COLISEUM_LEAGUES
        ],
        'The Coliseum 4 leagues scaling and rewards'
    )

    mega_compare_table = table(
        ['Feature', f'Mega Evolutions ({len(MEGA_ROSTER)} Pokémon)', f'Legendary Form Changes ({len(LEGENDARY_FORMS)} Legendaries)'],
        [
            ['<strong>Unlock requirement</strong>', f'Reach <strong>Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors together)</strong> with the Pokémon (or its pre-evolution) and defeat any floor 25, 50 or 75+ route guardian.', f'Same unlock rule: <strong>Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors together)</strong> + beat a floor 25, 50 or 75+ guardian to permanently earn its signature item.'],
            ['<strong>Ownership</strong>', 'Permanent Mega Stone bound strictly to that individual Pokémon.', 'Permanent form item bound strictly to that individual Legendary.'],
            ['<strong>Where usable</strong>', '<strong>Routes only</strong> (cannot be triggered in Raids or The Coliseum).', '<strong>Routes only</strong> (cannot be triggered in Raids or The Coliseum).'],
            ['<strong>Duration &amp; cadence</strong>', f'<strong>{MEGA_RULES["duration_sec"]} seconds</strong> · once per floor (ends immediately if fainted).', f'<strong>{MEGA_RULES["duration_sec"]} seconds</strong> · once per floor (ends immediately if fainted).'],
            ['<strong>Combat modifiers</strong>', f'<strong>+{MEGA_RULES["damage_bonus_pct"]}% damage</strong>, <strong>−{MEGA_RULES["damage_reduction_pct"]}% damage taken</strong>, fills ultimate gauge immediately, swaps in exclusive Mega moves.', '<strong>No extra damage or damage-reduction boost</strong>; fills ultimate gauge immediately, swaps in exclusive form moves and changes types on Groudon, Zacian and Zamazenta.'],
        ],
        'Mega Evolutions versus Legendary Form Changes rules in PokéDive'
    )

    leg_form_table = table(
        [f'Legendary Form ({len(LEGENDARY_FORMS)} total)', 'Required item', 'Type change', 'Form special & ultimate'],
        [
            [
                f'<strong>{escape(e["form"])}</strong>',
                f'<strong>{escape(e["item"])}</strong>',
                f'{"/".join(e["base_types"])} → <strong>{"/".join(e["form_types"])}</strong>' if e['type_changed'] else f'Stays {"/".join(e["base_types"])}',
                f'{escape(e["sig_move"])} · {escape(e["ult_move"])}',
            ]
            for e in LEGENDARY_FORMS
        ],
        'All 7 Legendary Form Changes and items in PokéDive'
    )

    mega_names_list = ', '.join(e['form'].replace('Mega ', '') for e in MEGA_ROSTER)

    sections = [
        ('arceus', f'Arceus Raid: all {len(ARCEUS_PLATES)} Plates, Azure Flute & Bottle Caps',
         f'<p><strong>Arceus is a 1–{PARTY_LIMITS["raid_max"]} player Lv 50 raid in the Hall of Origin (10-minute timer, no bag items, no Escape Rope).</strong> '
         f'Read our dedicated <a href="/pokedive/arceus/"><strong>Arceus Raid, 9-Plate &amp; Judgment Build Guide →</strong></a> for exact 120-all-stats math, Held Items and Bottle Cap priorities. '
         f'Before you can enter from the Pillar in your haven, defeat the route guardians across all 9 biomes to collect all <strong>{len(ARCEUS_PLATES)} Plates</strong> and craft the <strong>Azure Flute</strong>:</p>'
         + plates_table
         + '<ol>'
         '<li>Craft the <strong>Azure Flute</strong> once all 9 Plates are collected and launch or join a 1–10 player lobby from the Town Pillar.</li>'
         '<li>Prepare for <strong>three mid-fight Plate swaps</strong>: Arceus changes both its type and its Judgment attack type three times during the 10-minute Final Judgment countdown, so bring mixed party types (<a href="/pokedive/best-pokemon/?type=Fighting#apex-roster">filter Fighting counters →</a>; <a href="/pokedive/best-pokemon/#no-immunities">no type immunities apply</a>).</li>'
         '<li>After defeating Arceus, it joins your haven. Spend <strong>Bottle Caps</strong> to raise any chosen IV of your Arceus straight to <strong>31</strong>, or spend Raid Coins to <strong>reroll for Shiny Arceus</strong> (1% base + 5% pity per roll while preserving all IVs and Dojo training).</li>'
         '</ol>'),

        ('deoxys', f'Orbital Raid · Deoxys ({len(DEOXYS_FORMES)} Formes & Town Meteorite)',
         f'<p><strong>Collect 5 Fragments and calibrate the Orbital Radar</strong> to challenge Deoxys on Origin Island (1–{PARTY_LIMITS["raid_max"]} players, Lv 50, 8-minute timer, no items/Escape Rope). '
         'See our dedicated <a href="/pokedive/deoxys/"><strong>Deoxys 4-Forme Build &amp; Orbital Raid Guide →</strong></a> for exact per-mode Forme loadouts, Psychic mastery moves and Safety Goggles thresholds. '
         'During the fight Deoxys rotates through four distinct phases: <strong>Gravity</strong> (pull/push core + asteroids), <strong>Zig-Zag</strong> (high-speed dashes leaving laser walls), <strong>Triangle Shield</strong> (flank or shatter the shield for a 5-second stun window), and <strong>Psycho Boost</strong> (take cover in rock shadows before the 3-second telegraph detonates).</p>'
         '<p>Once recruited, place the 2×2 <strong>Town Meteorite</strong> decor in your haven to switch between all four Formes for free (<a href="/pokedive/best-pokemon/?preset=deoxys-attack#calculator">compare all 4 Formes in the 65/35 Calculator →</a>):</p>'
         + deoxys_table),

        ('seasonal-raids', 'Articuno (Seafoam Islands) & Three Regis (Sealed Chamber)',
         '<p>Both seasonal 10-player raids unlock by opening a day on <strong>Delibird’s Calendar</strong> when the event window is open, and share fixed Lv 50 scaling with no items or Escape Rope:</p>'
         '<ul>'
         '<li><strong>Articuno Raid (7 minutes):</strong> Three phases against <strong>Shiny Articuno</strong> featuring gale winds, falling icicles and cracking ice sheets. Move beside arena <strong>bonfires</strong> to clear chill buildup before it slows or freezes your team.</li>'
         '<li><strong>Three Regis Raid (8 minutes):</strong> Three phases against <strong>Regirock, Regice and Registeel</strong> plus a final seal. Hide behind Regirock’s boulders whenever Regice sweeps its rotating Ice Beam, and coordinate teammates onto all <strong>three floor plates</strong> simultaneously to shatter Registeel’s Iron Defense.</li>'
         '</ul>'),

        ('coliseum', f'The Coliseum: all {len(COLISEUM_LEAGUES)} leagues, Draft & Endless Mode',
         '<p><strong>The Coliseum costs zero town meals, zero bag items and causes zero Pokémon fatigue.</strong> Instead, you build your run inside the arena through <strong>Draft cards</strong> and <strong>Kecleon’s stall</strong> across 12 waves (4 acts) with surprise biome Metamorphoses. Beat Wave 12’s Champion to unlock the next league and <strong>Endless Mode</strong> (cashing out keeps 100% of Endless act rewards; wiping keeps 50%):</p>'
         + coliseum_table
         + '<p class="notice"><strong>Master League warning:</strong> Master League enforces <strong>One Life</strong> (fainted players cannot be revived mid-match, though you keep rewards from cleared acts) plus a <strong>Double Boss in Act III</strong>. It is also the fastest recurring source of <strong>Bottle Caps</strong> (2 per Champion win + 1 per Endless act).</p>'),

        ('mega-forms', f'Mega Evolutions ({len(MEGA_ROSTER)}) & Legendary Form Changes ({len(LEGENDARY_FORMS)})',
         f'<p><strong>Mega Evolutions and Legendary Form Changes are route-only power spikes unlocked per Pokémon once you hit Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors together) and clear any floor 25, 50 or 75+ guardian.</strong> '
         'Check any Pokémon’s <strong>History</strong> tab in your haven to track remaining floors (Spinda’s Café <em>Bond Feast</em> doubles Bond progress per run):</p>'
         + mega_compare_table
         + f'<p><strong>All {len(MEGA_ROSTER)} eligible Mega lines:</strong> {escape(mega_names_list)} (pre-evolutions count toward Bond and stone unlocks; Charizard X shifts to Fire/Dragon, Altaria to Dragon/Fairy, and Lopunny to Normal/Fighting). '
         f'See <a href="/pokedive/moves/#mega-moves">all {len(MEGA_ROSTER) + len(LEGENDARY_FORMS)} exclusive Mega and Legendary Form moves &amp; ultimates →</a></p>'
         + leg_form_table
         + '<p class="notice"><strong>Raid &amp; Coliseum boundary:</strong> Mega buttons and Legendary form buttons only appear on standard route expeditions — plan 10-player Raid and Coliseum squads around base types, held items, Dojo training and <a href="/pokedive/moves/">72 standard mastery chains</a>.</p>'),

        ('coop', f'Co-op multiplayer (1–{PARTY_LIMITS["expedition_max"]} players), Weekly Challenge & Haunted Mansion',
         f'<p>Standard route expeditions now support <strong>1 to {PARTY_LIMITS["expedition_max"]} players</strong> (expanded from the original 4-player cap), while raids allow up to <strong>{PARTY_LIMITS["raid_max"]}</strong>:</p>'
         '<ul>'
         f'<li><strong>Joining friends:</strong> Add friends by username or share a live <strong>{PARTY_LIMITS["party_code_length"]}-character Party Code</strong> under <em>Got a code from a friend?</em>. Make sure everyone plays on the same server region (NA, SA or Asia).</li>'
         '<li><strong>Checkpoints &amp; extraction:</strong> Starting from a saved guardian checkpoint (Floor 26, 51, 76 or 101) requires <strong>every player in the party</strong> to have that checkpoint unlocked on that route. Using an Escape Rope in co-op extracts <em>only you</em> with the party’s loot collected so far while teammates keep diving.</li>'
         '<li><strong>Shared pot &amp; revives:</strong> Route Kecleon purchases draw from the shared Party Pot while the action stays live; if a teammate faints, allies can revive them before the whole party wipes (except in Master Coliseum).</li>'
         '<li><strong>Weekly Challenge &amp; Weekly Cup:</strong> Every player faces the exact same seeded route/floors (or 12-wave Coliseum Cup) each week for leaderboard rankings; Clans also compete across Bronze, Silver, Gold and Master tiers.</li>'
         '<li><strong>Haunted Mansion (Night of Ghosts event):</strong> A 10-floor dark speedrun event (lanterns, gravestones and Pacts) with <strong>no Kecleon shop, no camps and no Escape Rope</strong>. Every party member must meet the unlock floor, and solo vs group clear times to defeat <strong>Spiritomb</strong> are ranked separately for Candies and Costumes.</li>'
         '</ul>'
         + spiritomb_card
         + f'<p>Looking for active raid lobbies or party codes? Join the {ext(DISCORD_URL, "official PokéDive Discord")} to coordinate 10-player groups.</p>'),

        ('faq', 'Quick questions on raids, Coliseum & co-op',
         '<details><summary>How many players can play PokéDive together?</summary><p>Standard route expeditions support 1 to 5 players via friend invites or 6-character party codes, and endgame raids (Arceus, Deoxys, Articuno and Three Regis) support 1 to 10 players at fixed Lv 50.</p></details>'
         '<details><summary>How do you get Bottle Caps in PokéDive?</summary><p>Earn Bottle Caps by defeating the Champion in Gold League (1 Cap) or Master League (2 Caps, plus 1 Cap per Endless act) inside The Coliseum, or through Raid rewards. Each Bottle Cap raises one chosen IV of your Arceus straight to 31.</p></details>'
         '<details><summary>Can you use an Escape Rope inside raids or the Haunted Mansion?</summary><p>No. All four 10-player raids disallow bag items and Escape Ropes, and the Haunted Mansion event also disables shops, camps and Escape Ropes until Spiritomb falls.</p></details>'
         f'<details><summary>Can you use Mega Evolution inside PokéDive raids or The Coliseum?</summary><p>No. Both Mega Evolutions ({len(MEGA_ROSTER)} Pokémon) and Legendary Form Changes ({len(LEGENDARY_FORMS)} Legendaries) work on standard routes only — once per floor for {MEGA_RULES["duration_sec"]} seconds after unlocking that individual Pokémon’s Mega Stone or form item at Bond {MEGA_RULES["bond_level"]} ({MEGA_RULES["bond_floors"]} floors) plus a floor 25/50/75+ guardian clear.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = (
        '<article class="prose">'
        f'<div id="raids-overview">{raid_overview}{boss_cards}</div>'
        + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections)
        + '</article>'
    )

    raids_strip = action_strip([
        ('/pokedive/arceus/', 'Arceus 9-Plate Deep Guide'),
        ('/pokedive/deoxys/', 'Deoxys 4-Forme Deep Guide'),
        ('/pokedive/best-pokemon/?type=Fighting#apex-roster', 'Fighting Counters (Arceus)'),
        ('/pokedive/best-pokemon/?type=Ghost#apex-roster', 'Ghost Counters (Deoxys)'),
        ('/pokedive/best-pokemon/?preset=deoxys-attack#calculator', 'Raid 65/35 Damage Calc'),
    ], 'Raid boss guides and counter filters')

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Raids, Coliseum &amp; co-op</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>PokéDive features {len(RAIDS)} ten-player Lv 50 raids (Arceus, Deoxys, Articuno and Three Regis), a 4-league Coliseum arena with zero town-resource cost, and 1–{PARTY_LIMITS["expedition_max"]} player co-op expeditions.</strong> '
        f'Collect all 9 route Plates for the Azure Flute (Arceus) or 5 Fragments for the Orbital Radar (Deoxys), and clear Gold/Master Coliseum for Bottle Caps.</p></div>'
        f'{raids_strip}'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/raids-multiplayer/', title, desc, '/assets/pokedive/pokemon/arceus-40.webp', 'other', main)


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
            ['Move browser save into PWA', 'Use <strong>Bring your save with a code</strong> inside the installed PWA', 'Generate a one-time transfer code in your browser first; pasting it replaces the PWA session.'],
            ['Play offline', 'Keep an active internet connection', 'Server-side processes prevent fully offline play even when installed as a PWA.'],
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

        ('install', 'PWA vs APK / IPA & browser-to-PWA save transfer code',
         '<p>PokéDive offers a <strong>Progressive Web App (PWA)</strong> install option via your browser’s <em>Add to Home Screen / Install app</em> action or in-game Settings. Installing the PWA removes browser toolbars and adds a home-screen icon while still loading the live web client.</p>'
         '<p><strong>Already playing in your mobile browser?</strong> You do not have to lose a guest save when installing the PWA: create a <strong>Save Transfer Code</strong> in your browser session, open the installed PWA, tap <em>Already playing in the browser? Bring your save with a code</em>, and paste the code to carry on with your town. (If the code expires, generate a fresh one in the browser.)</p>'
         '<p>There is <strong>no official Android APK or iOS IPA</strong> distributed through third-party download sites. Avoid unofficial APK mirrors — they cannot give you offline play and risk your account credentials.</p>'),

        ('offline', 'Online server requirement & save safety',
         '<p><strong>PokéDive requires an active internet connection.</strong> Even with a PWA icon on your home screen, core game logic, 5-player co-op and 10-player raids run through live servers (North America, South America and Asia regions).</p>'
         '<p>If your connection drops mid-dungeon, avoid wiping browser storage or reinstalling the PWA without linking an account or creating a transfer code first.</p>'),

        ('touch', 'Fixing cramped UI, HUD clutter, battery heat & lag',
         '<ul>'
         '<li><strong>Cramped phone screen:</strong> Open in-game HUD settings to adjust HUD size and toggle <strong>Hide minimap</strong> (floor objectives stay visible), <strong>Hide player card</strong> or <strong>Hide quick messages</strong> to free up dungeon space.</li>'
         '<li><strong>Phone overheating or fast battery drain:</strong> Cap frame rate to <strong>Up to 60 FPS</strong> in Graphics settings instead of uncapped screen refresh — it runs smoothly while keeping mobile devices cooler.</li>'
         '<li><strong>3D (beta) mode toggle:</strong> Graphics settings include an optional <strong>Try 3D (beta)</strong> switch covering the title screen, haven town, routes, and Arceus, Articuno and Regi raids (other modes stay 2D, and unsupported mobile GPUs fall back to 2D automatically). Turn it off on older phones if frame pacing dips.</li>'
         '<li><strong>High ping or rubber-banding:</strong> Switch to the closest server region (NA, SA or Asia) in settings and stay on stable Wi-Fi or 5G.</li>'
         '<li><strong>Awkward town building placement:</strong> Rotate strictly to landscape and keep browser text scaling at 100% so touch targets align cleanly.</li>'
         f'<li><strong>Persistent crashes or login loops:</strong> Note your device model, browser version and timestamp, then report it on the {ext(DISCORD_URL, "official PokéDive Discord")} instead of clearing guest data.</li>'
         '</ul>'),

        ('faq', 'Quick questions on mobile & offline play',
         '<details><summary>Can you count on offline play?</summary><p>No — PokéDive requires an active internet connection. Even when installed as a home-screen PWA, expeditions and saves run through live NA, SA and Asia servers.</p></details>'
         '<details><summary>Is there an official PokeDive APK or App Store download?</summary><p>No official Android APK or iOS App Store binary exists. Play directly at pokedive.com/en/ in landscape or install the browser PWA and transfer your session with a Save Transfer Code.</p></details>'),

        ('next', 'Continue with the right guide',
         '<p>Ready to dive? Check <a href="/pokedive/routes/">all 9 routes and legendary guardians</a>, filter the <a href="/pokedive/moves/">72 move mastery chains</a>, join <a href="/pokedive/raids-multiplayer/">10-player raids and 5-player co-op</a>, or plan your <a href="/pokedive/haven/">haven buildings and Held Items</a>.</p>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose"><div id="choose">' + quick_table + '</div>' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    mobile_strip = action_strip([
        ('/pokedive/best-pokemon/#calculator', '65/35 Build Calculator'),
        ('/pokedive/moves/', 'Filter 72 Move Evolutions'),
        ('/pokedive/garchomp/', 'Garchomp Build & Floors'),
        ('/pokedive/arceus/', 'Arceus 9-Plate Raid'),
        ('/pokedive/deoxys/', 'Deoxys 4 Formes'),
    ], 'Quick links after mobile setup')

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Mobile, PWA &amp; offline limits</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Play PokéDive on mobile in landscape via pokedive.com/en/ (22 client languages), or install it as a home-screen PWA and import your session with a Save Transfer Code.</strong> '
        f'There is no official APK/IPA download and no offline mode — use the HUD hide toggles and 60 FPS cap on phones.</p></div>'
        f'{mobile_strip}'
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
            ['<strong>Premier Ball</strong> (Floor 25 pull)', '<strong>Double shiny odds (×2)</strong>', 'Costs 1 Poké Ball + 350 Berries + 25 Heart Scales (30-pull pity; 10-pull guarantees Rare+).'],
            ['<strong>Gleam Incense</strong> (Kecleon Shop Lv 4)', '<strong>+25% personal shiny chance</strong>', 'Applies to rescued Pokémon for 15 floors. Buy at Kecleon Shop Lv 4 before a deep rescue run.'],
            ['<strong>Raid Shiny Reroll</strong> (Arceus / Deoxys)', '<strong>1% base (+5% pity/roll)</strong>', 'Reroll raid mythicals without losing their IVs or Makuhita Dojo training.'],
            ['Egg with a shiny parent (Beta note)', '5% (1 in 20)', 'Applies when at least one parent in Chansey Day Care is shiny; check current in-game Day Care notes after patches.'],
            ['Early Beta baseline (historical)', '2.5% (1 in 40)', 'Earlier Beta figure; kept here so you know why older guides cite 1 in 40.'],
            ['<strong>Fauna Shake</strong> (Spinda’s Café Lv 3)', '<strong>No shiny boost</strong>', 'Improves species rarity on rescues only — do not buy it expecting extra shinies.'],
        ],
        'PokéDive shiny rates and boosts'
    )

    balls_table = table(
        [f'Ball ({len(POKE_BALLS)} types)', 'Unlock floor', 'Cost per pull', 'Rarity & pity', 'Shiny / IV note'],
        [[f'<strong>{escape(b["ball"])}</strong>', escape(b['unlock_floor']), escape(b['cost']), escape(b['rarity_and_pity']), escape(b['special_bonus'])] for b in POKE_BALLS],
        'Poké Ball types and shiny multipliers'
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
        ('odds', 'Current shiny odds, Premier Ball (×2) & Gleam Incense',
         '<p>Patch v0.6 set PokéDive’s baseline shiny rate to <strong>1 in 200 (0.5%)</strong>, replacing the earlier Beta rate of <strong>2.5% (1 in 40)</strong>. '
         'You now have three distinct ways to push shiny odds higher: pull with <strong>Premier Balls</strong> (unlocked at Floor 25 for <strong>×2 shiny odds</strong>), carry <strong>Gleam Incense</strong> from Kecleon Shop Lv 4 (+25% personal shiny chance on rescues for 15 floors), or use <strong>Raid Shiny Rerolls</strong> on Arceus and Deoxys (<a href="/pokedive/raids-multiplayer/">see Raid guide</a>).</p>'
         + odds_table
         + '<p class="notice"><strong>Common trap:</strong> Spinda’s Café <strong>Fauna Shake</strong> (Lv 3) explicitly raises rescue <em>rarity</em> with <strong>no shiny boost</strong>. Use Premier Balls and Gleam Incense for shiny hunting, and Habitat Incense for unowned species.</p>'
         + balls_table),

        ('identify', 'How to identify a shiny before releasing',
         shiny_fig
         + '<p><img class="px-art" src="/assets/pokedive/grovyle-normal-40.webp" width="40" height="40" loading="lazy" alt="Normal Grovyle portrait from PokeDive: green head and red belly"> '
         'Normal Grovyle (green) vs shiny Grovyle (blue above), shown at native 40×40 pixel size.</p>'
         '<ol>'
         '<li>Do not judge shiny status solely from a tiny dungeon sprite — early builds had a dungeon-color display bug where shinies only showed correctly back in town.</li>'
         '<li>Extract with an Escape Rope and inspect the Pokémon’s details panel and shiny marker inside your haven before releasing duplicates for Heart Scales.</li>'
         '<li>Verify both the portrait color and the status badge if a species has a subtle shiny palette.</li>'
         '</ol>'),

        ('daycare', 'Breeding shinies, compatibility rules & IVs at Chansey Day Care',
         '<p><strong>Breeding compatibility rule:</strong> Two Pokémon can breed in Chansey Day Care if they are the <strong>same species</strong>, one of them is <strong>Ditto</strong> (two Dittos cannot breed), or they <strong>share at least one elemental type</strong>. <strong>Legendaries and Baby Pokémon cannot breed.</strong></p>'
         '<p>Upgrade <strong>Chansey Day Care</strong> to speed up egg timers and pass down up to 5 IVs plus an original nature. Remember that Bellossom’s Herbalist mints change battle stats only — offspring always inherit the parent’s <em>original</em> nature.</p>'
         + daycare_table),

        ('keep', 'Keeping, breeding or replacing a shiny',
         '<ul>'
         '<li><strong>For collection:</strong> Keep any suspected shiny until you verify its details panel back in town.</li>'
         '<li><strong>For egg hunting:</strong> Keep a shiny parent in Chansey Day Care (Lv 3–4 lets you run 2–3 pairs per hour while passing 4–5 IVs).</li>'
         '<li><strong>For deep runs:</strong> Judge combat strength by official rarity (<a href="/pokedive/best-pokemon/">Apex &amp; Legendary roster</a>), IVs (enhanced via <a href="/pokedive/haven/#stats">Dojo IV Forge</a> or Coliseum Bottle Caps), nature/mint, and <a href="/pokedive/moves/">mastered moves</a> — shiny color alone does not boost damage.</li>'
         '</ul>'),

        ('chance', 'Why long dry streaks are normal',
         '<p>Independent rescue rolls have no guaranteed pity floor at the denominator. At <strong>1 in 200 (0.5%)</strong>, running 200 rolls still leaves a <strong>36.7% chance</strong> of seeing zero shinies (0.995<sup>200</sup>). Even at <strong>Premier Ball’s ×2 rate (1%)</strong>, 100 pulls still leave a 36.6% dry-streak chance.</p>'
         f'<p>Stacking <strong>Gleam Incense</strong> on 15-floor rescue pushes, spending extra berries/Heart Scales on <strong>Premier Balls</strong>, and running 3 pairs at <strong>Chansey Day Care Lv 4</strong> are the most reliable ways to raise your total shiny rolls per hour. Check the {ext(WIKI_URL, "official PokéDive Wiki")} for per-species spawn floors.</p>'),

        ('faq', 'Quick questions on shinies & breeding',
         '<details><summary>Keep, breed or replace?</summary><p>Keep any suspected shiny until verified in town, place shiny parents in Chansey Day Care Lv 3–4 to hatch 4–5 IV eggs faster (same species, Ditto or shared type; no Legendaries or Babies), and judge deep-run mains by IVs, nature and Makuhita Dojo training rather than shiny color.</p></details>'
         '<details><summary>Does Fauna Shake increase shiny odds in PokéDive?</summary><p>No. Spinda’s Café Fauna Shake improves species rarity on personal rescues with no shiny boost — use Premier Balls (×2 pull odds) or buy Gleam Incense at Kecleon Shop Lv 4 for +25% rescue shiny chance over 15 floors.</p></details>'),

        ('next', 'Next guides',
         '<p>Plan where to hunt with <a href="/pokedive/routes/">all 9 routes and Deep Layers</a>, check <a href="/pokedive/arceus/#shiny-reroll">Arceus shiny rerolls &amp; Bottle Caps</a>, <a href="/pokedive/deoxys/#shiny-reroll">Deoxys global shiny milestones</a>, <a href="/pokedive/garchomp/#getting-garchomp">Garchomp rescue floors</a>, or open the <a href="/pokedive/best-pokemon/#calculator">65/35 Build Calculator &amp; 63 Apex filter</a>.</p>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h, _ in sections
    ) + '</nav>'
    prose = '<article class="prose">' + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    shinies_strip = action_strip([
        ('/pokedive/arceus/#shiny-reroll', 'Arceus Shiny Reroll Math'),
        ('/pokedive/deoxys/#shiny-reroll', 'Deoxys Shiny Milestone'),
        ('/pokedive/garchomp/#getting-garchomp', 'Garchomp Day Care & Floors'),
        ('/pokedive/best-pokemon/#apex-roster', 'Filter 63 Apex Targets'),
        ('/pokedive/haven/#prep', 'Premier Ball & Gleam Incense'),
    ], 'Shiny hunting target guides')

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Shiny odds &amp; identification</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">INDEPENDENT PLAYER GUIDE · POKÉDIVE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>PokéDive’s baseline shiny rate is 1 in 200 (v0.6+), Premier Balls (Floor 25) double pull shiny odds (×2), and Gleam Incense at Kecleon Shop Lv 4 adds +25% shiny chance on rescues for 15 floors.</strong> '
        f'Always confirm shiny status back in your haven before releasing duplicates, and pair compatible species at Chansey Day Care Lv 3–4.</p></div>'
        f'{shinies_strip}'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/shinies/', title, desc, '/assets/pokedive/grovyle-shiny-40.webp', 'other', main)


def _entity_ctx():
    return {
        'table': table,
        'ext': ext,
        'page_shell': page_shell,
        'BYLINE': BYLINE,
        'ARCEUS_PLATES': ARCEUS_PLATES,
        'DEOXYS_FORMES': DEOXYS_FORMES,
        'MOVES_BY_SLUG': {m['slug']: m for m in MASTERY_CHAINS},
        'GAME_URL': GAME_URL,
        'DISCORD_URL': DISCORD_URL,
    }


BUILDERS = {
    '/pokedive/': build_hub,
    '/pokedive/routes/': build_routes,
    '/pokedive/haven/': build_haven,
    '/pokedive/best-pokemon/': build_best_pokemon,
    '/pokedive/moves/': build_moves,
    '/pokedive/raids-multiplayer/': build_raids_multiplayer,
    '/pokedive/mobile/': build_mobile,
    '/pokedive/shinies/': build_shinies,
    '/pokedive/arceus/': lambda: build_arceus(_entity_ctx()),
    '/pokedive/garchomp/': lambda: build_garchomp(_entity_ctx()),
    '/pokedive/deoxys/': lambda: build_deoxys(_entity_ctx()),
}


def build_all():
    import subprocess
    for route, fn in BUILDERS.items():
        path = ROOT / route.strip('/') / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        html = fn()
        path.write_text(html, encoding='utf-8', newline='')
        print('built', route)
    reg = ROOT / 'scripts' / 'register_page.py'
    if reg.exists():
        subprocess.run([sys.executable, str(reg), str(ROOT), 'pokedive'], check=True)
    for route in BUILDERS:
        path = ROOT / route.strip('/') / 'index.html'
        html = path.read_text(encoding='utf-8')
        html = edit_seo(path, html)
        path.write_text(html, encoding='utf-8', newline='')


if __name__ == '__main__':
    build_all()
