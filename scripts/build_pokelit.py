NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""PokéLit section generator: hub + Tier List/Pokédex + Moves/Evolutions + Legendaries/Rifts + Mega Evolutions + Items/Shinies."""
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
    raw = (ROOT / rel_path).read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


CONTACT_EMAIL = json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']
DATA = json.loads((ROOT / 'data/pokelit-data.json').read_text(encoding='utf8'))
THEME_V = '20261205'
THEME_CSS_V = asset_hash('assets/pokelit/theme.css')
UPDATED = 'December 26, 2026'
DEX_COUNT = DATA['dex_count']
MEGAS_COUNT = len(DATA['megas'])
BAG_MEGA_STONES_COUNT = MEGAS_COUNT + len(DATA['bag_only_megas'])

TYPE_ABBR = ['Nor', 'Fir', 'Wat', 'Gra', 'Ele', 'Ice', 'Fig', 'Poi', 'Gro', 'Fly', 'Psy', 'Bug', 'Roc', 'Gho', 'Dra', 'Dar', 'Ste', 'Fai']
ALL_TYPES = ['Normal', 'Fire', 'Water', 'Grass', 'Electric', 'Ice', 'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy']

HOME_FAQ = [
    ('Where do I redeem PokéLit promo codes?', 'Sign in to your account, open Settings > Promo code, and enter an active code. Official codes are posted on the developer Discord server and in game announcements. PokéLit is free—avoid any site asking for payment for codes or tickets.'),
    ('Do I need to download an APK to play PokéLit?', 'No. Play directly in your browser at pokelit.0d4y.cc on PC, phone, or tablet. On mobile, you can install it as an app using your browser’s Add to Home Screen option.'),
    ('Can I play PokéLit on my phone?', 'Yes. Rotate to landscape orientation, drag anywhere on screen to move, and use the top-right button to pause. Open Settings > Controls > Place the buttons to reposition attacks, pause, and a fixed joystick.'),
    ('Which Pokémon are best in PokéLit?', 'For endgame Hall of Origin runs, the six 6-star Primordial and Shadow Pokémon lead the official stats table—led by Shadow Mewtwo (1.78× ATK, 800 BST) and Abyssal Palkia (1.74× ATK, 780 BST). For faster early progress without 6-star pulls, 5-star legendaries such as Arceus, Mewtwo, and Rayquaza—or high-ATK 4-star epics like Kartana (1.70×) and Xurkitree (1.65×)—clear waves reliably.'),
    ('How do Mega Evolutions and Mega Stones work?', 'PokéLit lists 27 Mega Evolutions with full combat passives and signature Mega moves, plus 16 additional species Mega Stones in Bag data (43 named stones total). Pull Mega Stones on weekly Mega banners (1 in 400,000 base odds, 1 in 600,000 shiny, guaranteed at 50,000 pulls) or trade them on the Bazaar, then press M in a run once the Mega gauge fills.'),
    ('How does PokéLit multiplayer and PokéLit Plaza work?', 'Online co-op supports up to 4 players: add friends by nickname, invite them into a room, share experience, and revive fallen teammates by standing next to them. The Hub button opens PokéLit Plaza, a live social square with chat, emotes, trainer wardrobe, and direct run portals.'),
    ('How do cloud saves and account recovery work?', 'A free account (username and password, or Google sign-in) saves your progress in the cloud so you can continue on any device. If you created a username and password, link your Gmail in account settings so you can recover access with Google sign-in.'),
    ('What are the shiny odds in PokéLit?', 'Wild spawns have a 1 in 4096 shiny chance—defeat the sparkling Pokémon to add it to your collection. Gacha pulls have a 1 in 100 shiny chance, and duplicate shinies award triple PokéCoins.'),
    ('What is the only official PokéLit website?', 'The only official PokéLit (PokéLit Survivors) website is pokelit.0d4y.cc. Players sometimes spell it Pokelite or Pokelight, but PokéLit is unrelated to pokelite.app (a separate turn-based Pokémon roguelike), Pokelight (a 2.5D Poketibia fan MMORPG), pokelit.com (card service), Acebeam Pokelit AA flashlights, PokeBonk, or PokéSurvivor.'),
]

TIER_FAQ = [
    ('Which PokéLit starter should I pick first?', 'Bulbasaur (Nourishing Seed healing) and Squirtle/Mudkip give the safest early survival, while Froakie (high 115 speed), Torchic (1.17× ATK), and Sprigatito clear early Kanto waves fastest. Every starter can be upgraded with coins and replaced as soon as you pull stronger Epics or Legendaries.'),
    ('Can 4-star Epic Pokémon beat 5-star Legendaries in PokéLit?', 'In raw base Attack multiplier, yes: 4-star Epics Kartana (1.70×), Xurkitree (1.65×), Rampardos (1.61×), and Blacephalon (1.53×) outscore most 5-star Legendaries on pure Attack, though they carry lower base HP and depend more on defensive held items like Focus Sash or Assault Vest.'),
    ('How are the PokéLit tier rankings built?', 'Tiers rank partners using the official PokéLit wiki data.json values (base Attack multiplier, HP, Speed, BST, rarity tier, Mega access, and exact passive effects) across survival, Rift bossing, and Hall of Origin scaling.'),
]

MEGA_FAQ = [
    ('What are the Mega Stone odds and pity in PokéLit?', 'On Mega banners, a regular Mega Stone has 1 in 400,000 odds per summon and a Shiny Mega Stone has 1 in 600,000 odds, with a guaranteed Mega Stone every 50,000 pulls. Lighting a Mega Beacon (Mega Surge) doubles Mega Stone odds for 60 minutes and counts each pull as 2 toward pity.'),
    ('How do you trigger Mega Evolution during a run?', 'Once you own a Pokémon’s Mega Stone (or Shiny Mega Stone), charge the Mega gauge during a run and press M on PC (or tap the Mega button on mobile). Extra matching stones level a Mega up to level 10, and named stones can be traded on the Bazaar.'),
    ('Why are there 43 Mega Stones in Bag data but 27 full Megas listed?', 'The official PokéLit wiki data.json currently publishes full combat Mega entries (Mega typing, signature move, shiny Mega move, and passive) for 27 Pokémon, while the Bag Key Items table also registers 16 additional named Mega Stones whose combat passives are not yet published in the wiki dex.'),
]


def esc(s):
    return H.escape(str(s), quote=True)


def external(url, label):
    return f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)} ↗</a>'


def sprite_img(pid, name, cls='poke-icon', eager=False, decorative=False):
    loading = '' if eager else ' loading="lazy"'
    alt = '' if decorative else f'{esc(name)} sprite in PokéLit'
    return f'<img class="{cls}" src="/assets/pokelit/sprites/{pid}.webp" width="64" height="64" alt="{alt}"{loading}>'


def type_pills(types):
    return ''.join(f'<span class="type-pill">{esc(t)}</span>' for t in types)


def render_page(*, rel_url, title, desc, h1, eyebrow, format_name, answer_html, sections, pre_h2_html='', og_image='/assets/pokelit/title-1280.webp', extra_scripts=(), updated=UPDATED):
    nav = (
        '<a href="/pokelit/tier-list/">Tier List</a>'
        '<a href="/pokelit/moves-evolutions/">Moves</a>'
        '<a href="/pokelit/legendaries-rifts/">Legendaries &amp; Rifts</a>'
        '<a href="/pokelit/mega-evolutions/">Megas</a>'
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
            f'<div class="pl-status-row"><span>{DEX_COUNT} Pokémon · 9 Regions</span><span>{MEGAS_COUNT} Megas · 3,507 Moves</span><span>4-Player Co-Op · Cloud Save</span></div>'
            f'<div class="pl-hero-actions">'
            f'<a class="pl-btn-play" href="https://pokelit.0d4y.cc/" target="_blank" rel="noopener noreferrer">Play PokéLit (pokelit.0d4y.cc) ↗</a>'
            f'<a class="pl-btn-sec" href="/pokelit/tier-list/">Best Pokémon &amp; Tier List</a>'
            f'</div></div>'
            f'<div class="pl-cover-card">'
            f'<div class="pl-cover-bar"><span>POKELIT.0D4Y.CC // BROWSER &amp; PWA</span><span>29 STARTERS</span></div>'
            f'<img src="/assets/pokelit/title-800.webp" srcset="/assets/pokelit/title-800.webp 800w, /assets/pokelit/title-1280.webp 1280w" sizes="(max-width:960px) 100vw, 430px" width="1360" height="900" loading="eager" alt="PokéLit browser survivor title screen featuring Meowth and Press to start">'
            f'</div></div></section>'
            f'<div class="pl-dock-wrap"><div class="pl-wrap"><section class="pl-dock-panel pl-cards" data-hub-entries aria-label="Core PokéLit guides">'
            f'<div class="pl-dock-grid">'
            f'<a class="pl-dock-card" href="/pokelit/tier-list/">{sprite_img(384, "Rayquaza", eager=True, decorative=True)}<div><strong>Best Pokémon &amp; Tier List</strong><span>S+ Primordials, top starters &amp; meta picks.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/moves-evolutions/">{sprite_img(6, "Charizard", eager=True, decorative=True)}<div><strong>Moves &amp; Evolutions</strong><span>3,507 moves, cooldowns &amp; 18-type chart.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/legendaries-rifts/">{sprite_img(487, "Giratina", eager=True, decorative=True)}<div><strong>Legendaries &amp; Titan Rifts</strong><span>89 legendaries, 9 Titans &amp; 6 Primordials.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/mega-evolutions/">{sprite_img(94, "Gengar", eager=True, decorative=True)}<div><strong>Mega Evolutions ({MEGAS_COUNT})</strong><span>All {MEGAS_COUNT} Megas, passives &amp; 1/400k odds.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/items-shinies/">{sprite_img(25, "Pikachu", eager=True, decorative=True)}<div><strong>Items, Upgrades &amp; Beacons</strong><span>13 items, 14 upgrades, 10 Beacons &amp; shinies.</span></div></a>'
            f'<a class="pl-dock-card" href="/pokelit/tier-list/#pokedex">{sprite_img(133, "Eevee", eager=True, decorative=True)}<div><strong>{DEX_COUNT}-Pokémon Pokédex</strong><span>Filter all {DEX_COUNT} entries by ATK, HP &amp; type.</span></div></a>'
            f'</div>'
            f'<div class="pl-quick-links">'
            f'<a href="#play">Official Site &amp; Login</a>'
            f'<a href="#devices">PC, Mobile &amp; PWA Controls</a>'
            f'<a href="/pokelit/legendaries-rifts/#titan-rifts">9 Titan Rifts Phases</a>'
            f'<a href="/pokelit/items-shinies/#upgrades">14 Coin Upgrades &amp; Beacons</a>'
            f'<a href="/pokelit/items-shinies/#arsenal">Arsenal Tickets Guide</a>'
            f'<a href="#identity">PokéLit vs PokéSurvivor</a>'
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
            f'{pre_h2_html}'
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


def render_faq_block(items):
    return '<div class="faq-list">' + ''.join(
        f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>' for q, a in items
    ) + '</div>'


def build_home():
    # Preserve exact title, meta description, H1, canonical for traffic protection (00 §5A)
    title = 'PokéLit Game: Original Site & PC/Mobile Start Guide'
    desc = 'Open the original PokéLit browser game, check its account requirement, learn PC and mobile controls, and distinguish it from similarly named games.'
    h1 = 'PokéLit game & starting guide'
    answer_html = (
        '<p><strong>PokéLit</strong> is a free browser Pokémon survivor game playable directly at <strong>pokelit.0d4y.cc</strong> on PC or mobile—no APK download needed. '
        f'Pick from {DEX_COUNT} playable Pokémon across 9 regions plus Hall of Origin, compare {MEGAS_COUNT} Mega Evolutions and 3,507 moves, and join 4-player co-op rifts.</p>'
    )
    faq_html = render_faq_block(HOME_FAQ)

    sections = [
        ('play', 'Open the original PokéLit game', (
            f'<p>Use <strong>pokelit.0d4y.cc</strong>, the only official PokéLit website (also searched as <strong>PokéLit Survivors</strong>, or spelled <strong>Pokelite</strong> / <strong>Pokelight</strong>). Select <strong>Press to start</strong> to reach the account screen, then choose Log in, Sign up, or Sign in with Google. A free account is required to play and keeps your cloud saves synced across devices.</p>'
            f'<figure><a href="/assets/pokelit/title-original.png"><img src="/assets/pokelit/title-800.webp" srcset="/assets/pokelit/title-800.webp 800w, /assets/pokelit/title-1280.webp 1280w" sizes="(max-width:800px) calc(100vw - 40px),800px" width="1360" height="900" alt="PokéLit title screen with Meowth and the Press to start button"></a>'
            f'<figcaption>SpriteCollab · CC BY-NC 4.0. Pokémon © Nintendo/Creatures/GAME FREAK.</figcaption></figure>'
        )),
        ('start', 'First-session route and core systems', (
            '<ol>'
            '<li><strong>Finish sign-in and link recovery.</strong> Use the same account on every device for cloud saves. If you register with a username and password, link your Gmail in settings so Google sign-in recovers your account.</li>'
            '<li><strong>Pick one of 29 starters and steer in wide circles.</strong> Moves fire automatically (up to 4 active slots, or 5 with Fifth Slot). Check our <a href="/pokelit/tier-list/">PokéLit tier list &amp; best starters</a> to pick a partner with strong base stats and passive scaling.</li>'
            '<li><strong>Check your move before picking a passive.</strong> The current wiki lists Max Ember for Ember. If your game offers a different reward, follow the in-game preview. Compare the <a href="/pokelit/moves-evolutions/">move index and older card recipes</a>.</li>'
            '<li><strong>Enter rifts and regional Titan Rifts.</strong> Rifts open at least every 2.5 minutes. Defeating a rift legendary awards a ×10 gacha ticket and a Bond that fuses up to 4 moves into one slot—see <a href="/pokelit/legendaries-rifts/">legendaries, all 9 Titan Rifts &amp; Primordials</a>.</li>'
            '<li><strong>Unlock Mega Evolutions and held items.</strong> Press <strong>M</strong> to trigger Mega Evolution once you own a Mega Stone—browse all <a href="/pokelit/mega-evolutions/">27 Mega Evolutions and 1/400,000 stone odds</a>—and pick one of 13 held items per run alongside the 14 permanent coin upgrades and 10 Beacons in <a href="/pokelit/items-shinies/">items, upgrades &amp; shinies</a>.</li>'
            '<li><strong>Save tickets for the right banner.</strong> The <a href="/pokelit/items-shinies/#arsenal">Arsenal</a> spends the same ×1 tickets as Pokémon pulls. Choose it for gear. For a new partner, stay on a Pokémon banner (70-pull 5★ pity).</li>'
            '<li><strong>Join PokéLit Plaza, Bazaar rentals, or 4-player co-op.</strong> Use the Hub button to visit PokéLit Plaza (live chat, emotes, trainer wardrobe, friend requests, and group portals). Co-op rooms support up to 4 players with shared XP and stand-nearby revives. Gacha banners include a <strong>Pull all</strong> button, the Bazaar supports Pokémon rentals by the hour (1–72h), by runs (1–50 runs, ≥1 min each, 14-day max), or by the day (1–14 days), and the 10-Beacon pool includes the <strong>IV Beacon</strong> (IV Hour: ×2 IV points, ×3 with Boost Pass Lv. 3).</li>'
            '</ol>'
        )),
        ('devices', 'PC, mobile controls and app install', (
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Device controls, horizontally scrollable"><table>'
            '<thead><tr><th>Device</th><th>Controls &amp; setup</th><th>Key setting</th></tr></thead><tbody>'
            '<tr><td>PC / Laptop</td><td>WASD or arrow keys to move; Esc to pause; M to Mega Evolve; P for Hall of Origin portals</td><td>Switch between English, Italian, and Spanish in Settings &gt; Graphics.</td></tr>'
            '<tr><td>Phone / Tablet</td><td>Landscape orientation; drag anywhere to move; top-right button to pause</td><td>Open Settings &gt; Controls &gt; Place the buttons to drag attacks, pause, and enable a fixed joystick.</td></tr>'
            '<tr><td>App install (PWA)</td><td>No APK required—open pokelit.0d4y.cc and use Add to Home Screen</td><td>Same cloud account and automatic updates as the browser version.</td></tr>'
            '</tbody></table></div>'
            '<p>In co-op, if the room host switches browser tabs, the run pauses for everyone until the host returns. Enable Auto-rift in settings if you want the game to pull you automatically into every rift, including Titan Rifts.</p>'
        )),
        ('identity', 'Distinguish PokéLit from similar names', (
            f'<p><strong>PokéLit</strong> (also called <strong>PokéLit Survivors</strong>, and sometimes spelled <strong>Pokelite</strong> or <strong>Pokelight</strong>) at pokelit.0d4y.cc is a real-time browser horde-survival game built on PokéSurvivor by JPTER78, with its own accounts, {DEX_COUNT}-Pokémon roster, PokéLit Plaza, and 18 type rift arenas. It does not share saves with any other fan project.</p>'
            '<ul>'
            '<li><a href="/poke-survivor/">PokéSurvivor</a> — separate project with its own progression and guides.</li>'
            '<li><a href="/pokebonk/">PokeBonk</a> — separate 3D browser survivor with its own partner kits and Lab upgrades.</li>'
            '<li><strong>Pokelite (pokelite.app)</strong> — a separate browser turn-based Pokémon roguelike (Story runs, Nuzlocke, Battle Tower, and Soul Link), unrelated to PokéLit or the iOS PokeLite card scanner app.</li>'
            '<li><strong>Pokelight</strong> — a separate 2.5D Poketibia-style fan MMORPG server, not the PokéLit browser survivor game.</li>'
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
        updated=UPDATED,
    )


def build_tier_list():
    s_plus = DATA['tier_s_plus']
    tier_s = DATA['tier_s']
    tier_a = DATA['tier_a']
    starters = DATA['starter_stats']
    non_leg = DATA['top_non_leg_atk']

    def tier_chips(items):
        return ''.join(
            f'<a class="tier-chip" href="#mon-{m["id"]}">{sprite_img(m["sprite_id"], m["name"], cls="poke-icon-sm", eager=True, decorative=True)}<span>{esc(m["name"])}</span></a>'
            for m in items
        )

    tier_grid_html = (
        '<p class="tier-meta">Official Wiki Data (Dec 11, 2026) · Stat- &amp; Passive-Based Rankings for Survival, Rifts &amp; Hall of Origin</p>'
        '<div class="tier-grid" aria-label="PokéLit Tier List Grid">'
        f'<div class="tier-row tier-splus"><div class="tier-badge">S+</div><div class="tier-chips">{tier_chips(s_plus)}</div></div>'
        f'<div class="tier-row tier-s"><div class="tier-badge">S</div><div class="tier-chips">{tier_chips(tier_s)}</div></div>'
        f'<div class="tier-row tier-a"><div class="tier-badge">A</div><div class="tier-chips">{tier_chips(tier_a)}</div></div>'
        '</div>'
    )

    answer_html = (
        f'<p><strong>Shadow Mewtwo</strong> (1.78× ATK, 800 BST) and the five <strong>Abyssal Primordials</strong> (1.60×–1.74× ATK, Lv. 50 Awakenings) sit at the top of PokéLit’s {DEX_COUNT}-Pokémon roster. '
        'Without 6-star event pulls, prioritize <strong>Arceus</strong> (720 BST), <strong>Mewtwo</strong> (1.55× ATK + Mega Y), <strong>Rayquaza</strong> (1.52× ATK + Mega), or high-ATK 4-star Epics like <strong>Kartana</strong> (1.70×) and <strong>Xurkitree</strong> (1.65×).</p>'
        f'{external("https://pokelit.0d4y.cc/", "Play PokéLit")}'
    )

    goal_rows = [
        ('Hall of Origin & Endless Pushing', 'Shadow Mewtwo, Abyssal Dialga, Abyssal Palkia, Abyssal Giratina', '1.70×–1.78× ATK, 172–195 HP, time-stop/gravity/fatal-rewind passives + Lv. 50 Awakenings', '1/1,000,000 event banner odds (150,000 pity or 15 Obols); cannot trade or rent.'),
        ('Boss & Rift Melting (5★ / Mega)', 'Mewtwo (Mega Y), Rayquaza (Mega), Eternatus, Latios (Mega), Zacian', 'Mega Mewtwo Y gives +60% boss damage & 2.5× crits; Mega Latios gives +50% dmg + 25% vulnerability', 'Requires Mega Stone (1/400,000 or 50,000 pity) to unlock Mega form.'),
        ('Best Non-Legendary DPS (4★ Epics)', 'Kartana (1.70×), Xurkitree (1.65×), Rampardos (1.61×), Blacephalon (1.53×)', 'Higher raw base Attack multiplier than standard 5★ legendaries; easier 6.5% 4★ pull rate', 'Fragile 94–114 HP; pair with Focus Sash or Assault Vest in late rifts.'),
        ('Best Starting Partner (Day 1)', 'Bulbasaur, Torchic, Mudkip, Froakie, Sprigatito', 'Bulbasaur heals via Nourishing Seed; Froakie brings 115 speed; Torchic brings 1.17× early ATK', 'Low starter BST (308–320); swap to 4★/5★ pulls once tickets come in.'),
        ('Safest Sustain & Survivability', 'Abyssal Kyogre, Mega Diancie, Mega Gardevoir, Mega Gengar, Lunala', 'Damage reduction (45%–55% on Megas), hit shields (Lunala every 30 s), or kill/passive HP regen', 'Lower raw burst than pure glass cannons until paired with Choice Band.'),
    ]
    goal_table = (
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Best PokéLit Pokémon by goal">'
        '<table><thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win (Official Stats)</th><th>Trade-off</th></tr></thead><tbody>'
        + ''.join(
            f'<tr><td><strong>{esc(g)}</strong></td><td>{esc(p)}</td><td>{esc(w)}</td><td>{esc(t)}</td></tr>'
            for g, p, w, t in goal_rows
        ) + '</tbody></table></div>'
    )

    non_leg_rows = ''.join(
        f'<tr><td><strong>#{m["id"]} {esc(m["name"])}</strong></td><td>{type_pills(m["types"])}</td>'
        f'<td><strong>{m["at"]:.2f}×</strong></td><td>{m["hp"]} / {m["sp"]}</td><td>{m["bst"]}</td>'
        f'<td><strong>{esc(m["passive_name"])}:</strong> {esc(m["passive_desc"])}</td></tr>'
        for m in non_leg
    )

    # Sort starters by Attack desc for quick decision-making
    starters_sorted = sorted(starters, key=lambda r: (-r['at'], -r['sp'], r['id']))
    starter_rows = ''.join(
        f'<tr><td>{sprite_img(s["id"], s["name"], cls="poke-icon-sm", decorative=True)} <strong>{esc(s["name"])}</strong></td>'
        f'<td>{type_pills(s["types"])}</td><td><strong>{s["at"]:.2f}×</strong></td><td>{s["hp"]} / {s["sp"]}</td>'
        f'<td>{s["bst"]}</td><td><strong>{esc(s["passive_name"])}:</strong> {esc(s["passive_desc"])}</td></tr>'
        for s in starters_sorted
    )

    def breakdown_rows(items, label):
        out = []
        for m in items:
            mega_tag = f' · Has <a href="/pokelit/mega-evolutions/">Mega ({esc(m["mega_name"])})</a>' if m['has_mega'] else ''
            out.append(
                f'<tr id="mon-{m["id"]}">'
                f'<td>{sprite_img(m["sprite_id"], m["name"], cls="poke-icon-sm", decorative=True)} <strong>{esc(m["name"])}</strong><span class="dex-sub">{esc(label)} · {esc(m["rarity_name"])}</span></td>'
                f'<td>{type_pills(m["types"])}</td>'
                f'<td><strong>{m["at"]:.2f}×</strong></td><td>{m["hp"]} / {m["sp"]}</td><td>{m["bst"]}</td>'
                f'<td><strong>{esc(m["passive_name"])}:</strong> {esc(m["passive_desc"])}{mega_tag}</td></tr>'
            )
        return ''.join(out)

    all_breakdown = (
        '<div class="table-wrap" tabindex="0" role="region" aria-label="PokéLit Tier Breakdown">'
        '<table><thead><tr><th>Pokémon</th><th>Type</th><th>ATK</th><th>HP / Spd</th><th>BST</th><th>Passive &amp; Scaling</th></tr></thead><tbody>'
        + breakdown_rows(s_plus, 'S+ Tier')
        + breakdown_rows(tier_s, 'S Tier')
        + breakdown_rows(tier_a, 'A Tier')
        + '</tbody></table></div>'
    )

    regions_opts = ''.join(f'<option value="{esc(r["name"])}">{esc(r["name"])}</option>' for r in DATA['regions'] if r['gen'] > 0)
    pokedex_ui = (
        f'<p>Search and filter all <strong>{DEX_COUNT} playable Pokémon</strong> from the official wiki dataset (Dec 11, 2026). Default order sorts by base Attack multiplier descending, then BST.</p>'
        '<div id="wiki-pokedex">'
        '<div class="filter-bar">'
        '<input type="search" data-dex-q placeholder="Search Pokémon, #ID, passive, or Mega…" aria-label="Search Pokédex">'
        '<select data-dex-type aria-label="Filter by type"><option value="">All 18 types</option>'
        + ''.join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES) +
        '</select>'
        '<select data-dex-rarity aria-label="Filter by rarity"><option value="">All rarities</option>'
        '<option value="6">6★ Primordial / Shadow</option><option value="5">5★ Legendary</option>'
        '<option value="4">4★ Epic</option><option value="3">3★ Rare</option>'
        '<option value="2">2★ Uncommon</option><option value="1">1★ Common</option></select>'
        '<select data-dex-region aria-label="Filter by region"><option value="">All 9 regions</option>'
        + regions_opts +
        '</select>'
        '<select data-dex-flag aria-label="Filter by category"><option value="">All categories</option>'
        '<option value="primordial">Primordial / Shadow (6)</option><option value="mega">Has Mega (27)</option>'
        '<option value="legendary">Legendary (107)</option><option value="starter">Starters (29)</option></select>'
        '<select data-dex-sort aria-label="Sort Pokédex"><option value="at">Sort: Highest ATK</option>'
        '<option value="bst">Sort: Highest BST</option><option value="hp">Sort: Highest HP</option>'
        '<option value="sp">Sort: Highest Speed</option><option value="id">Sort: Pokédex #</option></select>'
        '<button type="button" data-dex-reset>Reset filters</button>'
        '</div>'
        f'<p role="status" aria-live="polite">Loading all {DEX_COUNT} PokéLit entries…</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Full 986-Pokémon Pokédex table">'
        '<table><thead><tr><th>Pokémon</th><th>Type</th><th>Rarity</th><th>ATK</th><th>HP / Spd</th><th>BST</th><th>Passive</th></tr></thead><tbody></tbody></table></div>'
        '<div class="filter-bar"><button type="button" data-dex-prev disabled>Previous</button><button type="button" data-dex-next disabled>Next</button></div>'
        '</div>'
    )

    sections = [
        ('best-by-goal', 'Best Pokémon by goal', goal_table),
        ('best-starters', 'Best starters compared (all 29)', (
            '<p>All 29 starting partners share 1★/2★ rarity and 305–320 BST, so early clears depend on <strong>Attack multiplier, movement speed, and passive utility</strong>. '
            'Pick <strong>Bulbasaur</strong> for self-healing, <strong>Torchic</strong> (1.17× ATK) or <strong>Froakie</strong> (115 Speed) for early pace, or <strong>Mudkip / Squirtle</strong> for steady bulk. '
            'Once you collect coins, buy <a href="/pokelit/items-shinies/#upgrades">Repertoire (1,500 coins)</a> to start every run with 2 moves.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 29 PokéLit starters ranked by Attack">'
            f'<table><thead><tr><th>Starter</th><th>Type</th><th>ATK</th><th>HP / Spd</th><th>BST</th><th>Starting Passive</th></tr></thead><tbody>{starter_rows}</tbody></table></div>'
        )),
        ('top-epics', 'Highest-ATK non-legendary Pokémon (4★ Epics)', (
            '<p>Because 4★ Epics pull at <strong>6.5%</strong> versus <strong>1.5%</strong> for 5★ Legendaries, these ten 4★ attackers are the fastest budget power spikes for clearing mid-to-late regional maps and <a href="/pokelit/legendaries-rifts/#titan-rifts">Titan Rifts</a>.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Top 10 highest Attack 4-star Pokémon">'
            f'<table><thead><tr><th>Pokémon</th><th>Type</th><th>ATK</th><th>HP / Spd</th><th>BST</th><th>Passive</th></tr></thead><tbody>{non_leg_rows}</tbody></table></div>'
        )),
        ('tier-breakdown', 'S+, S & A tier stat and passive breakdown', (
            '<p>Click any icon in the tier grid above to jump directly to its row below. Duplicate copies raise damage and HP further—and 6★ Primordials/Shadow continue unlocking 12 Awakenings up to level 50 (see <a href="/pokelit/legendaries-rifts/#shadow-mewtwo">Primordial &amp; Shadow Awakenings</a>).</p>'
            f'{all_breakdown}'
        )),
        ('pokedex', f'Full {DEX_COUNT}-Pokémon Pokédex database', pokedex_ui),
        ('faq', 'Frequently asked questions', render_faq_block(TIER_FAQ)),
    ]

    return render_page(
        rel_url='/pokelit/tier-list/',
        title='PokéLit Tier List, Best Pokémon & 986 Pokédex',
        desc='PokéLit tier list and best Pokémon ranked by official wiki stats and passives. Compare all 6 Primordials, top starters, and filter all 986 Pokédex entries.',
        h1='PokéLit Tier List, Best Pokémon & Pokédex',
        eyebrow='POKÉLIT · TIER LIST & POKÉDEX',
        format_name='tier',
        answer_html=answer_html,
        pre_h2_html=tier_grid_html,
        sections=sections,
        extra_scripts=('/assets/pokelit/pokedex.js?v=20261226',),
        updated=UPDATED,
    )


def build_mega_evolutions():
    megas = DATA['megas']
    bag_only = DATA['bag_only_megas']
    gacha = DATA['gacha']
    stone_odds = round(1 / gacha['odds']['stone'])
    stone_sh_odds = round(1 / gacha['odds']['stoneSh'])
    stone_pity = gacha['stonePity']

    answer_html = (
        f'<p>PokéLit’s official wiki publishes full combat data for <strong>{MEGAS_COUNT} Mega Evolutions</strong> (plus <strong>{len(bag_only)} additional species Mega Stones</strong> registered in Bag data, <strong>{BAG_MEGA_STONES_COUNT} named stones</strong> total). '
        f'Mega Stones drop on Mega banners at <strong>1 in {stone_odds:,}</strong> (<strong>1 in {stone_sh_odds:,}</strong> shiny) with a <strong>{stone_pity:,}-pull guarantee</strong>. Once owned, press <strong>M</strong> when your Mega gauge fills in a run.</p>'
        f'{external("https://pokelit.0d4y.cc/", "Play PokéLit")}'
    )

    # Top Megas cards using all 7 locally verified Mega sprites
    featured_megas = [
        (150, 'Best Boss Killer: Mega Mewtwo Y', '+60% damage to bosses, crits ×2.5, and stops foes within 240 px for 1.2 s every 4 s (Psystrike / Psycho Boost).'),
        (384, 'Best Speed & Clear: Mega Rayquaza', '+40% damage, +30% speed, and immune to slows—ideal for kiting Titan Rifts and Hall of Origin waves.'),
        (381, 'Best Team DPS Debuff: Mega Latios', '+50% damage and marks every hit target to take +25% damage for 4 s—scales the whole 4-player co-op room.'),
        (719, 'Best Tank & Cheat Death: Mega Diancie', 'Takes 55% less damage and survives a lethal hit at 50% HP with 1.5 s invulnerability once per Mega.'),
        (94, 'Best Crowd Control & Sustain: Mega Gengar', 'Deals damage and slows foes by 60% inside 190 px every 0.5 s while healing 2% max HP on every kill.'),
        (6, 'Best Burn Burst: Mega Charizard X', '+40% damage, burns every hit for 3 s, and triggers an 18-damage explosion within 90 px on each kill.'),
        (380, 'Best Defensive Support: Mega Latias', 'Takes 45% less damage and regenerates 1.5% max HP per second while Mist Orbit shields close range.'),
    ]
    featured_html = '<div class="item-grid">' + ''.join(
        f'<div class="item-card"><div style="display:flex;align-items:center;gap:10px;margin-bottom:6px">'
        f'{sprite_img(pid, title_txt, cls="poke-icon-sm", eager=True, decorative=True)}'
        f'<h3>{esc(title_txt)}</h3></div><p>{esc(desc_txt)}</p></div>'
        for pid, title_txt, desc_txt in featured_megas
    ) + '</div>'

    def classify_role(desc_text):
        low = desc_text.lower()
        roles = []
        if any(k in low for k in ('+40% damage', '+50% damage', '+60% damage', '+80% damage', 'doubled', 'crit', 'boss')):
            roles.append('DPS')
        if any(k in low for k in ('less damage', 'half damage', '50% of each hit', 'heal', 'regenerate', 'lethal')):
            roles.append('Survival')
        if any(k in low for k in ('slow', 'freeze', 'stopped', 'flee', 'speed')):
            roles.append('Control/Speed')
        return '|'.join(roles) or 'DPS'

    mega_rows = []
    for m in megas:
        role_attr = classify_role(m['passive_desc'])
        t_attr = '|'.join(m['mega_types'])
        search_str = f"#{m['id']} {m['base_name']} {m['mega_name']} {' '.join(m['mega_types'])} {m['mega_move']} {m['shiny_mega_move']} {m['passive_name']} {m['passive_desc']}"
        icon = sprite_img(m['id'], m['base_name'], cls='poke-icon-sm', decorative=True) + ' ' if m['has_sprite'] else ''
        mega_rows.append(
            f'<tr data-filter-item data-type="{esc(t_attr)}" data-role="{esc(role_attr)}" data-search="{esc(search_str)}">'
            f'<td>{icon}<strong>{esc(m["mega_name"])}</strong><span class="dex-sub">#{m["id"]:03d} {esc(m["base_name"])} ({m["at"]:.2f}× ATK · {m["bst"]} BST)</span></td>'
            f'<td>{type_pills(m["mega_types"])}</td>'
            f'<td><strong>{esc(m["mega_move"])}</strong><span class="dex-sub">Shiny: {esc(m["shiny_mega_move"])}</span></td>'
            f'<td><strong>{esc(m["passive_name"])}:</strong> {esc(m["passive_desc"])}</td></tr>'
        )

    mega_filter_ui = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<input type="search" data-filter-q placeholder="Search Mega, move, or passive…" aria-label="Search Mega Evolutions">'
        '<select data-filter-key="type" aria-label="Filter Megas by type"><option value="">All Mega types</option>'
        + ''.join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES) +
        '</select>'
        '<select data-filter-key="role" aria-label="Filter Megas by role"><option value="">All roles</option>'
        '<option value="DPS">DPS / Crit / Boss</option><option value="Survival">Survival / Sustain</option><option value="Control/Speed">Control / Speed</option></select>'
        f'<span class="filter-count" data-filter-count>{MEGAS_COUNT} / {MEGAS_COUNT}</span>'
        '</div>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="All 27 PokéLit Mega Evolutions">'
        f'<table><thead><tr><th>Mega Form &amp; Base Stats</th><th>Mega Type</th><th>Mega Move / Shiny Move</th><th>Mega Passive</th></tr></thead><tbody>{"".join(mega_rows)}</tbody></table></div></div>'
    )

    bag_rows = ''.join(
        f'<tr><td><strong>#{b["id"]:03d} {esc(b["base_name"])}</strong></td><td>{esc(b["stone_name"])}</td><td>{type_pills(b["types"])}</td>'
        f'<td>Bag key item registered (Lv. 1–10, Bazaar tradable); full combat passive not yet listed in wiki dex</td></tr>'
        for b in bag_only
    )

    sections = [
        ('all-megas', f'All {MEGAS_COUNT} combat Mega Evolutions', (
            '<p>Every Mega below replaces your base passive and adds a dedicated Mega move (or Shiny Mega move when using a Shiny Mega Stone) while active. '
            'Non-legendary standouts without local icon cards include <strong>Mega Mawile</strong> (Huge Power: double damage), <strong>Mega Medicham</strong> (+80% damage, +25% crit, ×2 crits), <strong>Mega Absol</strong> (+50% crit, ×2.5 crits, 25% dodge), and <strong>Mega Gardevoir</strong> (2% HP/s + 4% heal per kill).</p>'
            f'{mega_filter_ui}'
        )),
        ('top-megas', 'Best Mega Evolutions by role', (
            '<p>Match your Mega Stone chase to the content you are pushing—see how base stats compare across all 986 partners in our <a href="/pokelit/tier-list/">PokéLit tier list</a>.</p>'
            f'{featured_html}'
        )),
        ('mega-stones', 'Mega Stone odds, 50,000 pity, levels & Mega Surge', (
            '<ul>'
            f'<li><strong>Banner odds &amp; pity:</strong> Weekly Mega banners and Mega Convergence roll <strong>1 in {stone_odds:,}</strong> for a regular Mega Stone and <strong>1 in {stone_sh_odds:,}</strong> for a Shiny Mega Stone. A guaranteed Mega Stone triggers every <strong>{stone_pity:,} pulls</strong>.</li>'
            '<li><strong>Mega Beacon (Mega Surge):</strong> Lighting a <a href="/pokelit/items-shinies/#beacons">Mega Beacon</a> doubles Mega Stone odds server-wide for 60 minutes and makes every pull count as <strong>2 pulls</strong> toward the 50,000 guarantee.</li>'
            '<li><strong>Levels 1–10 &amp; Bazaar trading:</strong> Using an extra named Mega Stone raises that Mega by +1 level (up to level 10). Named Mega Stones can be sold or bought on the Bazaar; an unchosen generic <strong>Mega Stone</strong> key item lets you select any released regular Mega (not shiny).</li>'
            '<li><strong>In-run activation:</strong> Fill your Mega gauge during a run and press <strong>M</strong> on PC (or tap the Mega button on mobile) to transform. Pair high-crit Megas like Mega Alakazam or Mega Mewtwo Y with <a href="/pokelit/items-shinies/#all-items">Quick Claw or Choice Band</a>.</li>'
            '</ul>'
        )),
        ('bag-stones', f'Additional {len(bag_only)} Mega Stones in Bag data', (
            f'<p>In addition to the {MEGAS_COUNT} Megas above, PokéLit’s Bag Key Items table lists {len(bag_only)} more species Mega Stones (bringing the Bag total to {BAG_MEGA_STONES_COUNT} named stones). '
            'Their stone descriptions confirm level 1–10 upgrades and Bazaar trading, while their combat passives and Mega move tables are not yet published in the official wiki dex:</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Additional 16 Mega Stones in PokéLit Bag data">'
            f'<table><thead><tr><th>Base Pokémon</th><th>Bag Key Item</th><th>Base Type</th><th>Current Wiki Status</th></tr></thead><tbody>{bag_rows}</tbody></table></div>'
        )),
        ('faq', 'Frequently asked questions', render_faq_block(MEGA_FAQ)),
    ]

    return render_page(
        rel_url='/pokelit/mega-evolutions/',
        title='PokéLit Mega Evolutions: All 27 Megas & Stone Odds',
        desc='All 27 PokéLit Mega Evolutions with signature moves, shiny Mega moves, and exact passives—plus 1/400,000 Mega Stone odds, 50,000 pity, and all 43 Bag stones.',
        h1='PokéLit Mega Evolutions & Mega Stones Guide',
        eyebrow='POKÉLIT · MEGA EVOLUTIONS',
        format_name='database',
        answer_html=answer_html,
        sections=sections,
        extra_scripts=('/assets/pokelit/filter.js?v=' + THEME_V,),
        updated=UPDATED,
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
        '<p>The archived guide paired Ember with Fire Blast, while the <a href="https://pokelit.0d4y.cc/wiki/#moves" target="_blank" rel="noopener noreferrer">live wiki ↗</a> shows Max Ember. Check your level-up preview before spending a passive pick on an older recipe.</p>'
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
    titans = DATA['titans']
    primordials = DATA['primordials']
    regions = DATA['regions']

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

    prim_rows = ''.join(
        f'<tr><td>{sprite_img(p["sprite_id"], p["name"], cls="poke-icon-sm", decorative=True)} <strong>{esc(p["name"])}</strong>'
        f'<span class="dex-sub">{esc(p["category"])} · {esc(p["apex_name"])}</span></td>'
        f'<td>{type_pills(p["types"])}</td>'
        f'<td><strong>{p["at"]:.2f}×</strong> / {p["hp"]} HP / {p["sp"]} Spd ({p["bst"]})</td>'
        f'<td><strong>{esc(p["signature_move"])}</strong><span class="dex-sub">Shiny: {esc(p["shiny_move"])}</span></td>'
        f'<td><strong>{esc(p["passive_name"])}:</strong> {esc(p["passive_desc"])}</td></tr>'
        for p in primordials
    )

    titan_rows = ''.join(
        f'<tr><td>{sprite_img(t["id"], t["name"], cls="poke-icon-sm", decorative=True)} <strong>{esc(t["name"])}</strong>'
        f'<span class="dex-sub">{esc(t["title"])} · {esc(t["region"])} ({t["time_s"]} s)</span></td>'
        f'<td>{type_pills(t["types"])}</td>'
        f'<td><strong>{esc(t["phases"][0]["name"])}:</strong> {esc(t["phases"][0]["desc"])}</td>'
        f'<td><strong>{esc(t["phases"][1]["name"])}:</strong> {esc(t["phases"][1]["desc"])}</td>'
        f'<td><strong>{esc(t["phases"][2]["name"])}:</strong> {esc(t["phases"][2]["desc"])}</td></tr>'
        for t in titans
    )

    region_rows = ''.join(
        f'<tr><td><strong>{esc(r["name"])}</strong>{" (Endless)" if r["endless"] else ""}</td>'
        f'<td>×{r["strength_mul"]:,}</td><td>×{r["density_mul"]:g}</td><td>×{r["speed_mul"]:g}</td></tr>'
        for r in regions
    )

    answer_html = (
        '<p>Rifts spawn at least every <strong>2.5 minutes</strong> and transport you (or your full co-op group) into one of <strong>18 type arenas</strong> to fight one of <strong>89 legendaries</strong>. '
        'Winning awards a <strong>×10 gacha ticket</strong> and a <strong>Bond</strong> that merges up to 4 moves into one slot. Across all 9 regions, defeat <strong>9 three-phase Titan Rifts</strong> (360 s each), survive minute-30 <strong>Judgment of Arceus</strong>, and climb the <strong>Hall of Origin</strong>.</p>'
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
            '<p>Missing legendaries are weighted to appear more often in rifts. Defeating a legendary grants a ×10 gacha ticket and unlocks its dedicated achievement medal. Losing returns you to the main map with no rift reward. See where each legendary ranks in our <a href="/pokelit/tier-list/">PokéLit tier list</a>.</p>'
            f'{filter_ui}'
        )),
        ('titan-rifts', 'All 9 Titan Rifts (3-phase mechanics), Geodes & Resonance', (
            '<p><strong>Titan Rifts</strong> are 360-second regional endgame boss arenas across all 9 regions. Enable <strong>Auto-rift</strong> in settings if you want the game to pull you automatically into every rift, including Titan Rifts.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 9 PokéLit Titan Rifts and 3-phase mechanics">'
            f'<table><thead><tr><th>Titan &amp; Region</th><th>Type</th><th>Phase 1</th><th>Phase 2</th><th>Phase 3</th></tr></thead><tbody>{titan_rows}</tbody></table></div>'
            '<ul>'
            '<li><strong>Clone phase rule (Giratina &amp; clone Titans):</strong> Watch the ground—only the real Titan casts a shadow. Clearing clones makes the Titan vulnerable again.</li>'
            '<li><strong>Geodes, Gems, and Resonance:</strong> Bosses, rift legendaries, Titans, and Judgment encounters drop sealed <strong>Geodes</strong>. Open them in <strong>Bag &gt; Gems</strong> to receive level-1 Gems, then socket them to build <strong>Resonance</strong>.</li>'
            '<li><strong>Mega Evolution synergy:</strong> Bring high-boss-DPS Megas like Mega Mewtwo Y (+60% boss damage) or defensive Megas like Mega Diancie—see our <a href="/pokelit/mega-evolutions/">all 27 Mega Evolutions guide</a>.</li>'
            '</ul>'
        )),
        ('shadow-mewtwo', 'All 6 Primordials, Shadow Mewtwo & level 50 Awakenings', (
            '<p>Primordials and Shadow Pokémon are 6★ event-banner partners separate from standard legendaries (they cannot be traded, sold, or rented). '
            'Advertised odds per summon are <strong>1 in 1,000,000</strong> (<strong>1 in 1,300,000</strong> for shiny/Umbral forms; Lucky Tickets double both), with a <strong>150,000-summon pity</strong> (tracked separately on Shadow vs Primordial banners) or <strong>15 Obols</strong> per copy.</p>'
            '<p>Copies grant +6% HP and damage per level up to <strong>+54% at level 10</strong>. Levels <strong>11–50</strong> unlock <strong>12 Awakenings</strong>: Lv. 3/6/10 (Tier 1), Lv. 13/16/20 (Tier 2), Lv. 25 (Ascension), Lv. 30/35/40 (Tier 3), Lv. 45 (Dominion), and Lv. 50 (Apex final form).</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 6 Primordial and Shadow Pokémon in PokéLit">'
            f'<table><thead><tr><th>6★ Partner &amp; Lv. 50 Apex</th><th>Type</th><th>Base Stats (BST)</th><th>Signature / Shiny Move</th><th>Passive (Rank 0)</th></tr></thead><tbody>{prim_rows}</tbody></table></div>'
        )),
        ('hall-of-origin', 'Regions scaling & choosing Hall of Origin portals', (
            '<p>Each region multiplies enemy strength by <strong>×3</strong> over the previous region—from Kanto (×1) up to Paldea (×6,561) and endless <strong>Hall of Origin</strong> (×19,683).</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 10 PokéLit regions difficulty scaling">'
            f'<table><thead><tr><th>Region</th><th>Foe Strength</th><th>Horde Density</th><th>Foe Speed</th></tr></thead><tbody>{region_rows}</tbody></table></div>'
            '<p>Inside Hall of Origin, press <strong>P</strong> to show or hide the portal board and pick gates with <strong>1–4</strong> or by clicking. Listed payouts already include the severity bonus (+15% for tier 2, +35% for tier 3). Every tenth boss is a <strong>Warden</strong>: dodge its blast line, leave room for two shrinking rings at half HP, and collect double portal payout and double Hall XP. Auto level follows your card list here even without a Judgment encounter.</p>'
        )),
        ('arenas', 'All 18 type rift arenas', (
            '<p>Each legendary fights in an arena matching its type (dual-type legendaries pick one of their two types at random). Arena terrain and weather actively affect the fight: lava burns, ice is slippery, and water slows movement.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 18 PokéLit rift arenas">'
            f'<table><thead><tr><th>Type</th><th>Rift Arena</th></tr></thead><tbody>{arena_rows}</tbody></table></div>'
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
        updated=UPDATED,
    )


def build_items_shinies():
    items = DATA['items']
    starters = DATA['starters']
    upgrades = DATA['upgrades']
    beacons = DATA['beacons']
    gacha = DATA['gacha']
    iv_stats = DATA['iv_stats']

    role_cards = [
        ('Best for raw DPS', 'Choice Band (+50% dmg, +20% cd) or Life Orb (+30% dmg, -0.5% HP/s)', 'Pair Life Orb with healing moves or sustain passives; pick Quick Claw (-20% cd) when your evolutions rely on fast procs.'),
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

    total_upgrade_coins = sum(u['total_cost'] for u in upgrades)
    upgrade_rows = ''.join(
        f'<tr><td><strong>{esc(u["name"])}</strong></td><td>{esc(u["unit"])}</td><td>{u["max"]}</td>'
        f'<td>{u["first_cost"]:,}</td><td><strong>{u["total_cost"]:,}</strong></td></tr>'
        for u in upgrades
    )

    beacon_rows = ''.join(
        f'<tr><td><strong>{esc(b["name"])}</strong></td><td>{esc(b["hour"])}</td><td>{esc(b["effect"])}</td></tr>'
        for b in beacons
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

    rate_str = ', '.join(f'{r}★ {pct:g}%' for r, pct in gacha['rates'])
    lucky_str = ', '.join(f'{r}★ {pct:g}%' for r, pct in gacha['lucky']['rates'])

    answer_html = (
        '<p>You can hold only <strong>one of 13 held items</strong> per run—choose between DPS (<strong>Choice Band</strong>, <strong>Quick Claw</strong>), survival (<strong>Focus Sash</strong>, <strong>Leftovers</strong>, <strong>Assault Vest</strong>), or farming (<strong>Lucky Egg</strong>, <strong>Amulet Coin</strong>). '
        f'Below are all 13 held items, all <strong>14 permanent coin upgrades</strong> ({total_upgrade_coins:,} coins to max per partner), all <strong>10 global Beacons</strong>, <strong>29 starters</strong>, and exact shiny/gacha odds.</p>'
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
        ('upgrades', 'All 14 permanent coin upgrades (per Pokémon)', (
            f'<p>Permanent upgrades are bought with PokéCoins individually for each Pokémon (total <strong>{total_upgrade_coins:,} PokéCoins</strong> to max all 14, or <strong>{total_upgrade_coins - 300000:,}</strong> before Fifth Slot). '
            'Buy <strong>Repertoire (1,500)</strong> first so every run starts with 2 active moves, then prioritize <strong>Strength, Reflexes, Magnet, and Fortune</strong> before saving 300,000 for <strong>Fifth Slot</strong>.</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 14 PokéLit permanent coin upgrades">'
            f'<table><thead><tr><th>Upgrade</th><th>Per Level</th><th>Max Lv</th><th>Lv. 1 Cost</th><th>Total to Max</th></tr></thead><tbody>{upgrade_rows}</tbody></table></div>'
        )),
        ('beacons', 'All 10 global Beacons (60-minute server buffs)', (
            '<p>Lighting a Beacon activates a 60-minute bonus for every player in the game (cannot be traded, sold, or undone). An <strong>Unlit Beacon</strong> lets you permanently convert it into any one of the ten Beacons below:</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="All 10 PokéLit Beacons">'
            f'<table><thead><tr><th>Beacon</th><th>60-Minute Event</th><th>Server-Wide Effect</th></tr></thead><tbody>{beacon_rows}</tbody></table></div>'
        )),
        ('starters', 'All 29 starter Pokémon', (
            f'<p>PokéLit includes {DEX_COUNT} playable Pokémon across all 9 regions (Kanto to Paldea). You begin by choosing from these 29 starter partners—including all 27 regional starters plus Psyduck and Slowpoke—then collect more partners through regional banners. '
            'To compare exact starter stats, passives, and top endgame partners, open our <a href="/pokelit/tier-list/#best-starters">PokéLit Tier List &amp; Best Starters</a>.</p>'
            f'{starter_filter}'
        )),
        ('arsenal', 'Arsenal banners, gear and dismantling', (
            '<ul>'
            '<li><strong>Arsenal gear.</strong> Open Bag → Weapons, select a weapon and tap Gear on its intended partner. You can also drag it there. Swapping is free. Each Pokémon can wear one weapon and each copy can serve one partner at a time.</li>'
            '<li><strong>Choose a weapon banner.</strong> Both draw from 540 weapons across 10 families and 18 types. Only the Shadow Mewtwo event pool adds Horizon Scythe (1 in 1,250,000) and Umbral Genesis (1 in 2,500,000). The 3★ / 4★ / 5★ split is 76% / 23% / 1%. Each pull costs one ×1 ticket, even in batches of 10 or 100. There is no pity counter. A pull can also award an Arsenal Core (1 in 150).</li>'
            '<li><strong>Before dismantling:</strong> Spend Fragments first if you are near 999,999. The Forge now allows dismantling at the cap and discards overflow. Since 11 December the confirmation appears above the Forge and the list extends beyond 140 entries. Filter by 3★ or 4★ to find lower ranks.</li>'
            '</ul>'
        )),
        ('shinies', 'Gacha rates, shiny odds, Key Items & 14 IV stats', (
            '<ul>'
            f'<li><strong>Regional gacha rates &amp; {gacha["pity5"]}-pull pity:</strong> Standard pulls roll {esc(rate_str)} (Lucky Tickets: {esc(lucky_str)}), with a guaranteed 5★ Legendary every <strong>{gacha["pity5"]} pulls</strong>.</li>'
            '<li><strong>Wild shiny rate — 1 in 4096:</strong> Every wild spawn rolls 1/4096. When a shiny spawns, it sparkles with an on-screen alert; defeat it to unlock it permanently.</li>'
            f'<li><strong>Gacha shiny &amp; Prismatic rates:</strong> Regional gacha pulls roll <strong>1 in 100</strong> for a shiny (duplicate shinies award triple PokéCoins), and <strong>1 in {gacha["odds"]["prismOf"]}</strong> shiny pulls upgrades to Prismatic. Unique and Angel forms roll 1 in 10,000,000.</li>'
            f'<li><strong>All {DEX_COUNT} entries have shiny forms:</strong> Toggle normal/shiny appearance in your collection menu. Key items include <strong>Wish Ball</strong> (pick any regular non-shiny/non-Mega/non-demonic Pokédex entry, legendaries included), <strong>Prism Lens</strong> (turn a shiny into Prismatic in a region where you own every shiny), and <strong>Mega Stone</strong> (pick any released regular Mega—see <a href="/pokelit/mega-evolutions/">Mega Evolutions</a>).</li>'
            f'<li><strong>All {len(iv_stats)} IV stats &amp; overflow transfers:</strong> {esc(", ".join(iv_stats))}. Overflow IV transfer points route 1:1 into the matching “+” IV (Speed into Elemental Resistance). Use <strong>IV Beacon</strong> during IV Hour for ×2 IV points (×3 with Boost Pass Lv. 3).</li>'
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
        updated=UPDATED,
    )


def build():
    outputs = [
        (ROOT / 'pokelit/index.html', build_home()),
        (ROOT / 'pokelit/tier-list/index.html', build_tier_list()),
        (ROOT / 'pokelit/moves-evolutions/index.html', build_moves()),
        (ROOT / 'pokelit/legendaries-rifts/index.html', build_legendaries()),
        (ROOT / 'pokelit/mega-evolutions/index.html', build_mega_evolutions()),
        (ROOT / 'pokelit/items-shinies/index.html', build_items_shinies()),
    ]
    for target, html in outputs:
        target.parent.mkdir(parents=True, exist_ok=True)
        write_html(target, html, encoding='utf8')
    # Sync manifest-driven nav, breadcrumbs, related tasks & registries
    subprocess.run([sys.executable, str(ROOT / 'scripts/register_page.py'), str(ROOT), 'pokelit'], check=True)


if __name__ == '__main__':
    build()
