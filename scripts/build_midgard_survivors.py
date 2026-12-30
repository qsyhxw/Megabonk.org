"""Midgard Survivors guides, upgraded 2026-12-31 to benchmark depth (archived at Patch 0.3.7.3 after 2026-12-15 official closure). No game client hosted."""
import hashlib
import subprocess
import sys
from html import escape
from pathlib import Path
from site_analytics import write_html
from midgard_design import adapt
from build_pokebonk import table
from midgard_pages_extra import (
    load_tools_data,
    next_bar,
    frame_fig,
    media_grid,
    classes_filter_block,
    sets_filter_block,
    build_all as build_extra_pages,
)

ROOT = Path(__file__).resolve().parents[1]
P = '/midgard-survivors/'
ITCH = 'https://nearq.itch.io/midgard-survivors'
OFFICIAL = 'https://midgardsurvivors.com/'
UPDATED = '31 December 2026'
PATCH = 'Closed 15 Dec 2026 · Archived at Patch 0.3.7.3'


def link(url, text):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{text} ↗</a>'


CLOSURE_BANNER = (
    '<p class="closure-banner"><strong>Project closed (15 December 2026):</strong> '
    'Midgard Survivors was closed at the request of the copyright holder — development has ended and the game is no longer distributed '
    f'({link(OFFICIAL, "official closure notice")}). '
    'Any copy hosted on third-party websites is unofficial. This guide remains here as a Patch 0.3.7.3 reference archive.</p>'
)


IMAGES = {
    'field': (1920, 1080, 'Midgard Survivors Whitesmith fighting a horde in Niflheim with Basic Info, minimap and skill slots visible'),
    'tower': (1920, 1080, 'Midgard Survivors Lord Knight fighting in Clock Tower with Spiral Pierce and Bowling Bash on the damage meter'),
    'priest': (1280, 720, 'Midgard Survivors High Priest in Cursed Abbey casting Magnus Exorcismus with MVP timer and quest tracker'),
}


def image(stem='field', eager=False):
    w, h, alt = IMAGES[stem]
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        f'<figure class="game-image"><a href="/assets/midgard-survivors/{stem}-1280.webp">'
        f'<img src="/assets/midgard-survivors/{stem}-800.webp" '
        f'srcset="/assets/midgard-survivors/{stem}-480.webp 480w, /assets/midgard-survivors/{stem}-800.webp 800w, /assets/midgard-survivors/{stem}-1280.webp 1280w" '
        f'sizes="(max-width:800px) 90vw, 800px" width="{w}" height="{h}" {load} alt="{alt}"></a></figure>'
    )


def tools_js_hash8():
    p = ROOT / 'assets/midgard-survivors/tools.js'
    raw = p.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


TASKS = [
    ('', 'Download & start'),
    ('build-planner/', 'Build Planner'),
    ('builds/', 'Builds & classes'),
    ('equipment/', 'Equipment'),
    ('mvp-bosses/', 'MVP Bosses'),
    ('endless-tower/', 'Endless Tower'),
]


def shell(route, title, description, body, home=False, trust=False, fmt='guide', og_stem='field', load_tools=False, extra_ld=''):
    """Page shell shared by task pages, hub and trust pages; nav and footer are refilled by register_page.py."""
    nav = ''.join(f'<a href="{P + s}">{label}</a>' for s, label in TASKS)
    css = (
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        '<link rel="stylesheet" href="/assets/midgard-survivors/theme.css">'
        + ('<link rel="stylesheet" href="/assets/midgard-survivors/hub.css">' if home else '')
    )
    if og_stem.startswith('frames/'):
        og_img = f'https://megabonk.org/assets/midgard-survivors/{og_stem}.webp'
    else:
        og_img = f'https://megabonk.org/assets/midgard-survivors/{og_stem}-800.webp'
    og = '' if trust else (
        f'<meta property="og:title" content="{escape(title)}">'
        f'<meta property="og:description" content="{escape(description)}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="{og_img}">'
    )
    ad = '' if trust else '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
    tools_tag = f'<script defer src="/assets/midgard-survivors/tools.js?v={tools_js_hash8()}"></script>' if load_tools else ''
    fmt_attr = '' if trust else f' data-format="{fmt}"'
    cls = 'midgard-theme guide-layout midgard-guide' + (' mg-hub' if home else '')
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(description)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">{og}'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/midgard-survivors/favicon.svg">'
        f'{css}{tools_tag}{ad}{extra_ld}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{P}"><img src="/assets/midgard-survivors/logo.svg" width="38" height="38" alt="">'
        f'<span>Midgard <em>Survivors</em><small>Patch 0.3.7.3 Archive &amp; Planner</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Midgard Survivors navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Midgard Survivors mobile navigation">{nav}</nav>'
        f'</details></div></header>'
        f'<main class="wrap" id="main">{body}</main>'
        f'<footer class="site-footer"></footer></body></html>'
    )


def render(slug, title, description, answer, sections, fmt='guide', og_stem='field', load_tools=False, extra_ld='', faq_section_id=''):
    route = P + slug
    toc = ''.join(f'<a href="#{faq_section_id if (faq_section_id and key == "faq-wrap") else key}">{heading}</a>' for key, heading, _ in sections)
    sec_html = []
    for key, heading, body in sections:
        sec_id = faq_section_id if (faq_section_id and key == 'faq-wrap') else key
        sec_html.append(f'<section id="{sec_id}"><h2>{heading}</h2>{body}</section>')
    content = ''.join(sec_html)
    related = ''.join(f'<li><a href="{P + s}">{label}</a></li>' for s, label in TASKS if s != slug)
    banner = CLOSURE_BANNER if slug else ''
    body = (
        f'<header class="article-head"><p>NEARQ · RAGNAROK FAN GAME</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'{banner}'
        f'<p class="byline">Megabonk.org · Updated {UPDATED} · {PATCH}</p></header>'
        f'<div class="article-layout"><nav class="toc" aria-label="On this page">{toc}</nav>'
        f'<article class="prose">{content}'
        f'<section id="next"><h2>Next steps</h2><ul>{related}</ul></section>'
        f'</article></div>'
    )
    html = shell(route, title, description, body, home=not slug, fmt=fmt, og_stem=og_stem, load_tools=load_tools, extra_ld=extra_ld)
    target = ROOT / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, adapt(html, slug), encoding='utf8')


def build():
    data = load_tools_data()

    # 1. HUB HOME (TDK/H1/canonical preserved per 00 §5A)
    downloads = table(['Device', 'Pre-closure build (archived)', 'Status after 15 Dec 2026'], [
        ['Windows (64-bit)', 'Windows ZIP', 'Official distribution ended on 15 Dec 2026; do not download unofficial mirrors or re-uploads from third-party sites.'],
        ['Android', 'Vulkan APK / OpenGL APK', 'Official distribution ended on 15 Dec 2026; avoid third-party APK re-uploads. Existing installs can still use our archived renderer notes.'],
        ['iPhone / iPad / Web', 'midgardsurvivors.com/play/', 'Closed — midgardsurvivors.com/play/ now redirects to the official closure notice on midgardsurvivors.com.'],
        ['macOS', 'Mac ZIP / itch.io app (alpha)', 'Official distribution ended on 15 Dec 2026; do not run xattr workarounds on unofficial third-party copies.'],
        ['Linux / Steam Deck', 'Linux ZIP (alpha)', 'Official distribution ended on 15 Dec 2026; the game was never released on Steam.'],
    ])
    identity_table = table(['Project name', 'Developer / platform', 'Covered here?'], [
        ['Midgard Survivors (formerly Ragnarok Survivors)', 'nearQ / Pawgres Studios (itch.io & midgardsurvivors.com)', 'Yes — renamed from Ragnarok Survivors in October 2026; closed 15 December 2026 (archived at Patch 0.3.7.3).'],
        ['RO Survivors (original browser project)', 'Reven4nt (ro-survivors.com)', 'No — separate fan game launched in November 2026; closed permanently on 2 December 2026 at the copyright holder’s request (accounts and server data deleted).'],
        ['Third-party RO Survivors clones / private servers', 'Unofficial third-party hosts (regional browser forks)', 'No — both nearQ and the RO Survivors creator state that copies hosted on other websites are unofficial and unrelated to them.'],
        ['Midgard Survivors (Norse)', 'Tastygraph (separate Norse-themed title)', 'No — different developer and mechanics.'],
        ['Midgard Survival', 'RO Classic+ mode/project', 'No — separate project.'],
    ])
    render(
        '',
        'Midgard Survivors Download & Getting Started',
        'Official closure notice (15 December 2026) for nearQ’s Midgard Survivors, why downloads and browser play stopped, and archived Patch 0.3.7.3 guides.',
        'Midgard Survivors closed on 15 December 2026 at the request of the copyright holder — development has ended and the game is no longer distributed. The browser version (midgardsurvivors.com/play/) and patch notes now redirect to the official closure notice; our Patch 0.3.7.3 build planner, class guides, 24 MVP boss counters and equipment archive remain available below.',
        [
            ('download', 'Closure status & archived platform details',
             f'<div class="closure-banner"><strong>Official closure notice (15 December 2026):</strong> On {link(OFFICIAL, "midgardsurvivors.com")}, nearQ announced that Midgard Survivors closed on 15 December 2026 at the request of the copyright holder. Development has ended, the game is no longer distributed, and <code>/play/</code>, <code>/news/</code> and <code>/build/</code> all redirect to the closure statement (contact: <code>contact@midgardsurvivors.com</code>). The developer explicitly warns that <em>any copy of the game found on other websites is unofficial and has nothing to do with them</em>.</div>'
             f'{downloads}'
             '<p>Final public update manifest version recorded before closure: <strong>0.3.7.5</strong> (guides below are archived at <strong>Patch 0.3.7.3</strong>, reviewed 14 December 2026; automatic version syncing has been retired). '
             'Before closure, the client supported English, Español, Português (BR), Русский, Deutsch, 繁體中文, Français, ไทย and 日本語.</p>'
             '<p><strong>Archived final patch summary (Patches 0.3.7.2 &amp; 0.3.7.3, 13 Dec 2026):</strong> stopped “N s of your damage” legendaries from self-compounding in MVP Rush or double-counting boss frailties, turned Blessing, Increase AGI, Improve Concentration, Ninja Aura, Lullaby and Tarot Card of Fate into passives, upgraded Super Novice Clone Blade to cast equipped skills at full level, added A Poem of Bragi EX and Assassin Cross of Sunset EX, boosted Hell (+2%/level) and Oath (+1%/point) EXP, softened Horde orders/attacks to ×0.90 of original damage and raised mobile Horde FPS.</p>'
             '<p><strong>Earlier major updates (Patches 0.3.0–0.3.5, <em>The Wild Hunt</em>):</strong> added Druid → Karnos, Horde Mode, MVP Rush, Hell 16 (Eyes of Odin), 5-Star Card awakening, Payon/Izlude towns, native-code solo monster AI/loot, Dark Mode, Merchant Cart Decorations, 1,000-slot Kafra storage, Aruna’s Temple god exclusions, uncapped attributes for skills, +300% Punish and Pact of the Halo.</p>'
             + image('field', eager=True)),
            ('safe', 'Is Midgard Survivors safe? Unofficial copies & archived antivirus notes',
             '<p><strong>Avoid third-party download mirrors after the 15 December 2026 closure.</strong> '
             f'The official notice on {link(OFFICIAL, "midgardsurvivors.com")} states that the game is no longer distributed and warns that <em>any copy you find on other websites is unofficial</em>. Do not run executables or APKs uploaded by third-party mirror sites.</p>'
             '<p><strong>Archived note for existing official installs:</strong> while the project was active, Windows Defender, SmartScreen and Avast frequently flagged the free Godot client as an unsigned-executable false positive because it did not carry a paid code-signing certificate.</p>'
             '<ul>'
             '<li><strong>SmartScreen / Avast (existing official copies only):</strong> only ever trust files originally obtained directly from nearQ before closure — never bypass SmartScreen for third-party repacks.</li>'
             '<li><strong>Windows crash on startup:</strong> if an existing install has a corrupted shader cache that closes on every renderer, run the bundled <code>Midgard Survivors (repair graphics cache)</code> launcher next to the executable; local saves and settings stay intact.</li>'
             '</ul>'),
            ('start', 'Start a first run & core controls',
             '<ol>'
             '<li>Pick one of the 12 starting classes (Swordsman, Mage, Archer, Thief, Acolyte, Merchant, Ninja, Taekwon, Gunslinger, Doram, Super Novice or Druid) and enter Prontera Field.</li>'
             '<li>Move with <strong>WASD</strong>, arrow keys or click-to-move; attacks and skills fire automatically. Pick level-up upgrades with <strong>1, 2, 3</strong> or click.</li>'
             '<li>In town or on character select, press <strong>C</strong> for the unified Character menu (Sheet, Builds, Kafra Storage from anywhere, Profile, Album, Friends) and <strong>B</strong> for Build Manager. Inside a run, use <strong>Q</strong> for gear, <strong>I</strong> for inventory, <strong>Esc</strong> to pause, <strong>Right-click</strong> to pan the camera and <strong>F</strong> to toggle eligible skills.</li>'
             '<li>Reach <strong>Base Lv 20</strong> to choose your 2nd job path, survive until the MVP alert and portal, then plan your build in the <a href="/midgard-survivors/build-planner/">Build Planner</a>, read <a href="/midgard-survivors/high-wizard-build/">High Wizard</a> / <a href="/midgard-survivors/super-novice-build/">Super Novice</a> deep guides, or counter bosses in the <a href="/midgard-survivors/mvp-bosses/">24 MVP Bosses directory</a>.</li>'
             '</ol>'),
            ('identity', 'Midgard Survivors vs RO Survivors & similar names',
             '<p><em>RO Survivors</em> (Reven4nt’s browser project at <code>ro-survivors.com</code>) and <em>Midgard Survivors</em> (nearQ’s project, renamed from <em>Ragnarok Survivors</em> in October 2026) were two separate Ragnarok Online-inspired survivors fan games, and both closed in December 2026 at the copyright holder’s request. Use the table below to tell them apart.</p>'
             + identity_table),
        ],
        fmt='hub',
        og_stem='field',
    )

    # 2. BUILDS & CLASSES (URL/canonical preserved; synced cleanly to Patch 0.3.7.3 + 11 sprites + ?class= filter)
    quick_picks = table(['Goal', 'Recommended class & path (v0.3.7.3)', 'Core skills & weapons', 'Direct planner & guide links'], [
        ['Elemental boss scaling (200 stacks)', 'High Wizard (Mage line)', 'Meteor Storm EX + Storm Gust EX + Lord of Vermilion EX + Boundless Magic (+500% area)', f'<a href="{P}high-wizard-build/">Full High Wizard Guide -></a> · <a href="{P}build-planner/?preset=high-wizard-reaction">Planner -></a>'],
        ['Cross-class hybrid & Clone Blade', 'Super Novice (v0.3.7.3 rework)', 'Bash EX + Mirror Image EX + Clone Blade + passive Blessing/Increase AGI + Edge of Tyr', f'<a href="{P}super-novice-build/">Full Super Novice Guide -></a> · <a href="{P}build-planner/?preset=super-novice-clone">Planner -></a>'],
        ['Best all-round bruiser & bossing', 'Paladin (Crusader line)', 'Shield of Faith + Shield Boomerang EX + Shield Chain EX (+300% Punish) + Holy Cross EX + Imperial Guard', f'<a href="{P}build-planner/?preset=paladin-shield-punish">Load Paladin in Planner -></a> · <a href="{P}equipment/?set=aegis-of-the-valkyries">Aegis Set -></a>'],
        ['Fastest melee cleave & MVP melt', 'Lord Knight (Spear or 2H Sword)', 'Double Edge + Spear Spiral Pierce / Muramasa 2H + Parrying + Berserk + Lord Knight Seyren pet', f'<a href="{P}build-planner/?preset=lord-knight-spear">Load Lord Knight in Planner -></a> · <a href="{P}equipment/?set=bloody-oath">Bloody Oath -></a>'],
        ['Wild Cycle & Poise punish', 'Druid -> Karnos (v0.3.0–0.3.5)', 'Wild Cycle synergy + wind/earth/beast Punish (+300% / x5.2 on broken Poise) + Thor\'s Wrath', f'<a href="{P}build-planner/?preset=druid-karnos-punish">Load Druid in Planner -></a> · <a href="{P}equipment/?set=thors-wrath">Thor\'s Wrath -></a>'],
        ['Aura, song & Katar carries', 'Clown / Gypsy, Assassin Cross or Sniper', 'Clown: passive Lullaby/Tarot + Bragi EX/Sunset EX · SinX: Katar Mastery poison · Sniper: Blitz Beat EX + Metal Bow', f'<a href="{P}build-planner/?preset=clown-gypsy-spotlight">Clown Planner -></a> · <a href="{P}build-planner/?preset=assassin-cross-poison">SinX Planner -></a>'],
    ])

    render(
        'builds/',
        'Midgard Survivors Builds & Classes Guide (Patch 0.3.6.1)',
        'All 12 Midgard Survivors classes including Druid/Karnos, best v0.3.6.1 build setups, uncapped skill attributes, Star Potential +60% cap, +300% Punish, Pact of the Halo and Plagiarism 2.0.',
        'For High Wizard boss runs, trigger elemental reactions within 4 seconds (up to 200 boss stacks / +1,200%). For Super Novice, build around Patch 0.3.7.3 Clone Blade and passive buffs. For basic-attack carries, start with 2 pieces of Edge of Tyr — or open any class directly in our interactive Build Planner.',
        [
            ('choose-class', 'Best builds by goal (Patch 0.3.7.3)',
             next_bar([
                 (f'{P}build-planner/', 'Open Build Planner ->'),
                 (f'{P}high-wizard-build/', 'High Wizard Deep Guide ->'),
                 (f'{P}super-novice-build/', 'Super Novice Deep Guide ->'),
                 (f'{P}equipment/?set=edge-of-tyr', 'Edge of Tyr Set ->'),
                 (f'{P}mvp-bosses/', '24 MVP Counters ->'),
             ])
             + '<p><strong>Wizard and High Wizard.</strong> Each reaction adds 6% to later reactions on that enemy (gaps <=4 seconds). Common enemies cap at 20 stacks (+120%). Bosses and MVPs allow 200 (+1,200%). Pact of the Elements and Plagiarism copies cannot build stacks. Boundless Magic allows +500% area on High Wizard (<a href="/midgard-survivors/high-wizard-build/">full High Wizard guide</a>).</p>'
             '<p><strong>Summoner / Doram.</strong> Scar of Tarou and Picky Peck end after 20 seconds, converting extra duration directly into per-hit damage (30 seconds = 30 ÷ 20 = x1.50 damage per hit).</p>'
             + quick_picks
             + media_grid([
                 frame_fig('/assets/midgard-survivors/tower-800.webp', 800, 450,
                           'Midgard Survivors Lord Knight in Clock Tower with Spiral Pierce, Bash and Bowling Bash on the damage meter',
                           'Lord Knight clearing Clock Tower with Spiral Pierce, Bash and Bowling Bash tracked on the DPS meter.', eager=True),
                 frame_fig('/assets/midgard-survivors/frames/knight-skill-pick.webp', 880, 495,
                           'Midgard Survivors Knight skill selection dialog showing Charge Attack, Spear Boomerang, Peco Peco Ride and Auto Counter',
                           'Base Lv 20 job-skill selection panel showing Charge Attack, Spear Boomerang and core passives.'),
             ])),
            ('classes', 'All 12 classes, pixel sprites & interactive filter (?class=)',
             '<p>Reach <strong>Base Lv 20</strong> in a run to advance to your 2nd job (or direct transcendent job after initial Ymir Rebirth at Class Lv 30 + 4 Ymir Fragments). Filter all 12 classes below or launch any preset directly in the <a href="/midgard-survivors/build-planner/">Build Planner</a>:</p>'
             + classes_filter_block(data)),
            ('plagiarism', 'Plagiarism 2.0, Gray’s Pacts & Patch 0.3.7.3 scaling rules',
             '<ul>'
             '<li><strong>Uncapped attributes for skills (v0.3.5):</strong> your own skills’ hits take 100% of STR, INT, AGI, DEX, VIT and LUK past the attribute cap. Basic attacks, card procs/autocasts, uniques, class combos, poisons, burns, bleeds, ASPD and flee count half past the cap.</li>'
             '<li><strong>+60% attribute % cap limited to Star Potential (v0.3.5):</strong> only Star Potential <code>+% all stats</code> lines (and 5-Star card awakenings of that kind) cap at <strong>+60%</strong>. Hall of the Einherjar, gear’s own all-stats % (Pipe, Angel’s Kiss), single-attribute % and normal cards add on top with no cap.</li>'
             '<li><strong>Punish +300% &amp; boss burn crits (v0.3.5):</strong> Punish skills deal <strong>+300% (×4; ×5.2 with break’s +30%)</strong> on Poise-stunned bosses/MVPs, including Druid/Karnos wind/earth/beast skills, Shield Chain, Blitz Beat and Imperial Guard’s wave. Burns now use half your crit on elites, bosses and MVPs.</li>'
             '<li><strong>v0.3.7.3 passives, Bard/Dancer EX &amp; Super Novice Clone Blade:</strong> <em>Blessing</em>, <em>Increase AGI</em>, <em>Improve Concentration</em>, <em>Ninja Aura</em> (+ EX), <em>Lullaby</em> and <em>Tarot Card of Fate</em> are passives that take no active skill slot. <em>A Poem of Bragi EX</em> (+30% recharge &amp; skill damage) and <em>Assassin Cross of Sunset EX</em> (+35% ASPD &amp; basic damage) evolve with Music Lessons. Super Novice’s <em>Clone Blade</em> casts your equipped skills at your level (<a href="/midgard-survivors/super-novice-build/">Super Novice guide</a>).</li>'
             '<li><strong>Gray Pacts &amp; Pact of the Halo (v0.3.5):</strong> carry up to 3 pacts total across all tabs. <em>Pact of the Halo</em> (Danger 6) grants auras/songs +30% damage and +25% reach (up to ×1.6 charges). Test all 21 pacts in the <a href="/midgard-survivors/build-planner/">Build Planner</a>.</li>'
             '<li><strong>Plagiarism 2.0:</strong> every class carries two Album copies (1 attack + 1 support), signatures trigger at most every 2.5 s, and in co-op every Rogue/Stalker who damaged a boss/MVP copies its skill.</li>'
             '</ul>'),
            ('build-manager', 'Build Manager, Status at start & Training Ground',
             '<ol>'
             '<li><strong>Check «Status at start» before a run (v0.3.5):</strong> press <strong>C</strong> or <strong>B</strong> and inspect exact Lv 1 stats (move speed/cap, cooldown, area, duration) with gear, cards, dishes, pet and pacts applied.</li>'
             '<li><strong>Exclude unwanted gods at Aruna’s Temple (v0.3.5):</strong> from Temple Lv III, mark Eir, Skaði or Víðarr <strong>Out of the draw</strong> per class so Preferred/Favored altars repeat more often.</li>'
             '<li><strong>Set Upgrade Priority &amp; Pacts per 2nd job:</strong> use separate tabs per 2nd job path for <em>Upgrade priority</em>, <em>Banishes</em> and Gray’s pacts.</li>'
             '<li><strong>Training Ground &amp; archived build links:</strong> test locally in the Training Ground Lab (saving up to 20 DPS reports) on existing clients, or share setups via our local <a href="/midgard-survivors/build-planner/">URL-shareable Build Planner</a> since <code>midgardsurvivors.com/build/</code> closed on 15 December 2026.</li>'
             '</ol>'
             + image('priest')),
            ('tier-note', 'Goal-based picks vs static S/A/B tier lists',
             '<p>Because Patches 0.3.0 through 0.3.7.3 introduced Class Rules, Druid/Karnos, uncapped skill attributes, +300% Punish, Pact of the Halo and Clone Blade / Bard-Dancer reworks, matching your class to the mode (Endless 30:00 vs Tower of Hel vs Horde Mode vs MVP Rush) matters more than a single static S/A/B label.</p>'
             '<p>Next step: filter your drop map in the <a href="/midgard-survivors/equipment/">Equipment &amp; 16 legendary sets guide</a>, check boss warnings in <a href="/midgard-survivors/mvp-bosses/">Satan Morroc &amp; 24 MVPs</a>, or push <a href="/midgard-survivors/endless-tower/">Endless Tower</a>.</p>'),
        ],
        fmt='entry',
        og_stem='tower',
        load_tools=True,
    )

    # 3. EQUIPMENT & PROGRESSION (Winner page: preserve exact TDK/H1/canonical per 00 §5A)
    altair_table = table(['System / NPC', 'Exact cost or rule (v0.3.7.3)', 'Best practice'], [
        ['Altair — Star Transfer', 'Zeny only: Rare 5M · Epic 15M · Legendary 40M (same slot)', 'Move a god-roll Star Potential (rank + lines) onto a newly dropped endgame base; the donor piece loses its Star Potential.'],
        ['Altair — +60% Star Potential cap & Auto-reroll (v0.3.5)', 'Base Star Crumbs + 3 per locked line; red warning counts Star Potential +% all stats lines only', 'In v0.3.5, the +60% cap applies only to Star Potential +% all stats lines (and 5-Star awakenings of that kind). Check overflow in our Build Planner.'],
        ['Kafra Storage & Aruna’s Temple (v0.3.5)', 'Kafra max Lv 98 (1,000 slots; Lv 49–98 costs 140M zeny total); Aruna Lv III excludes gods', 'Expand storage up to 1,000 slots; from Aruna Temple Lv III, mark Eir, Skaði or Víðarr «Out of the draw» per class so Preferred altars repeat more often.'],
        ['Card Stars & 5-Star Awakening (v0.3.0–0.3.5)', 'Spend spare Eternal Cards (from Horde Mode) + Zeny in the per-map Album', 'Farm Horde Mode (1 Eternal Card every 2,000 kills) to awaken key map and MVP cards up to 5-Star.'],
        ['Bonus Map (every 2h UTC)', '+25% Zeny · +25% drop chance · +0.2% legendaries (boss chest 0.75%→0.95%)', 'Rotates through all 23 maps (including Amatsu, Gonryun and Kiel) without repeating. Does not apply inside Endless Tower.'],
        ['Refining, Uniques & MVP Pets (v0.3.5)', 'One gear piece works for all classes; Metal Bow, Imperial Guard & 6 MVP pets buffed', 'v0.3.5 tripled Metal Bow Kiel’s Bombardment (×3→×30), doubled Imperial Guard Bulwark wave (×440 + Punish) and buffed Gloom, Seyren, Eddga, Owl Baron, Ifrit and Randgris pets.'],
    ])

    render(
        'equipment/',
        'Midgard Survivors Equipment & Between-Run Progression',
        'Follow the reported gear-selection route, distinguish in-run skills from retained equipment, and check refining before spending materials.',
        'Press C in town or at character select to manage gear. For basic attacks, farm Payon or Orc Village for Edge of Tyr. After Patch 0.3.7.2, retest “N s of your damage” legendaries (Imperial Ring, Asprika, Bradium, Morpheus, Treasures of the Gods) because their self-compounding loop and double-frailty bug are fixed.',
        [
            ('equip', 'How to equip gear & open Kafra Storage anywhere',
             next_bar([
                 (f'{P}build-planner/?set=edge-of-tyr', 'Test Edge of Tyr in Planner ->'),
                 (f'{P}equipment/?set=diabolus-arcane', 'Filter Diabolus: Arcane ->'),
                 (f'{P}mvp-bosses/', 'Map MVP Boss Counters ->'),
                 (f'{P}high-wizard-build/', 'High Wizard Gear Guide ->'),
                 (f'{P}super-novice-build/', 'Super Novice Gear Guide ->'),
             ])
             + '<p>Looking for class skill setups instead? Jump straight to the <a href="/midgard-survivors/builds/">Builds &amp; classes guide</a> or calculate Star Potential caps in the <a href="/midgard-survivors/build-planner/">Build Planner</a>.</p>'
             '<ol>'
             '<li>Finish a run and pick the items you want to keep on the end screen.</li>'
             '<li>Press <strong>C</strong> in Prontera (or on character select) to open the <strong>Character menu</strong>, or press <strong>B</strong> for <strong>Build Manager</strong>. <em>Storage</em> gives you Kafra storage and starting gear from anywhere (refining, Star Potential, souls, Rebirth and Aruna stay with their NPCs).</li>'
             '<li>Equip one strong piece across multiple heroes — one item works for all your classes, while each class independently remembers its own Album, pet and dish.</li>'
             '<li>Inside a run, press <strong>Q</strong> to inspect equipped gear or <strong>I</strong> for inventory.</li>'
             '</ol>'
             '<p>Storage tip: pieces with Star Potential, Eternal Cards or Abstract slots ask for confirmation before selling, and duplicate unrefined legendaries/uniques can be cleared in one click with <em>Sell all N</em>.</p>'
             + frame_fig('/assets/midgard-survivors/frames/job-selection.webp', 794, 446,
                         'Midgard Survivors gear and Base Lv 20 job progression interface',
                         'Between-run equipment carries into every map alongside Base Lv 20 class paths; press Q mid-run to inspect equipped pieces.', eager=True)),
            ('sets', 'All 16 legendary sets — interactive map & role filter (?set= / ?map=)',
             '<p><strong>Patch 0.3.7.2 fix for “N s of your damage” legendaries (Imperial Ring, Mark of Asprika, Bradium, Morpheus’s Bracelet, Treasures of the Gods):</strong> these pieces hit for N seconds of your DPS from the damage meter and must exclude their own blows. Patch 0.3.7.2 fixed the v0.3.7 batching loop and double-frailty bug — base damage on those pieces is roughly 13× lower without runaway loops, and hits cannot crit, trigger lethal damage or charge Baculum Daemonicum / Windhawk R.</p>'
             '<p>Filter all 16 legendary sets by name, drop map or build role below. Finishing Endless at <strong>30:00</strong> guarantees one piece from that map’s sets, prioritizing missing pieces:</p>'
             + sets_filter_block(data)),
            ('retained', 'Altair Star Potential, 5-Star Card Awakening & Bonus Map',
             '<p>Between runs, prioritize five upgrades without wasting Zeny or Star Crumbs: <strong>Kafra/Sage &amp; Aruna’s Temple</strong>, <strong>Altair Star Potential</strong>, <strong>5-Star Card Awakening</strong> (via Horde Mode Eternal Cards), <strong>chef dishes &amp; MVP pets</strong>, and <strong>Refining</strong>.</p>'
             + altair_table),
            ('refining', 'Cards, autocast multipliers & refining rules',
             '<ul>'
             '<li><strong>Card chance boosts ALL cards (v0.3.0+):</strong> card-drop bonuses apply to boss and MVP cards too, not only common cards.</li>'
             '<li><strong>Autocast cards when you already own the skill:</strong> damage-skill cards multiply your own skill by <code>×(1 + 6 × card chance)</code> (for example, Valkyrie Reginleif 6% → ×1.36 Magnus Exorcismus; compute any % in our <a href="/midgard-survivors/build-planner/">Build Planner</a>), while utility cards (Mastering, Vitata, Solider, Banshee) autocast normally.</li>'
             '<li><strong>Two-handed bonus &amp; slots:</strong> two-handed weapons (including Katars, Huumas and Infiltrator) gain +50% to their bonuses, refine and Star Potential lines. Sword Wings and Valkyrie Feathers are tracked per class.</li>'
             '<li><strong>Refining with Oridecon &amp; Elunium:</strong> refining can fail past safe limits, so check displayed odds before pushing expensive bases — or leverage Whitesmith’s Refine +30 class rule for high-refine saved builds.</li>'
             '<li><strong>v0.3.5 [×] marks, Extra damage row &amp; ground-drop merging:</strong> unmarked <code>+X%</code> adds within its kind while <code>[×]</code> marks separate multipliers (Megingjard, Sleipnir, Tiger Footskin, Orc Hero Helm, Reaper’s Ledger). On the ground, ores merge past 15, cards past 12, branches past 8 and chests cap at 6.</li>'
             '</ul>'),
        ],
        fmt='entry',
        og_stem='frames/job-selection',
        load_tools=True,
    )

    # 4. ENDLESS TOWER & ENDGAME (TDK/H1/canonical preserved)
    tower_compare = table(['Mode', 'How to enter', 'Save & record rules (v0.3.7.3)', 'Unique rewards & scaling'], [
        ['Endless Mode (30:00)', 'Select any of the 23 maps and survive to 30:00', 'Beating Satan Morroc I saves your build immediately; lives lost to Morroc II+ do not reduce saved lives.', 'Guaranteed missing piece from that map’s legendary set at 30:00; regular monsters cap at 95% of your speed.'],
        ['Endless Tower', 'Meet the Hell unlock goal and click the Tower pin in Prontera; requires a saved Lv 80+ build', 'Mid-climb progress auto-saves per floor (resume via Saved game without spending another build). Event floors (every 5th) keep Frenzy 2× speed.', 'Exclusive Tower-only gear and Wings; floor 100 Naght Sieger boss encounter.'],
        ['Tower of Hel', 'Endgame challenge tier with rotating Hel rules (Niflheim fog, ambushes, Marks of Hel)', 'Same mid-climb auto-save, 10-floor record protection and Frenzy on event floors. Each Hel floor counts as 100 + 5 × floor in rankings.', 'High-tier ranking prestige, Hel’s Requiem wings and Weekly Hel Champion (+5% drop).'],
        ['Horde Mode (v0.3.5)', 'Beat any MVP on Hell 15+ → talk to nearQ (solo only; saved build is never spent)', 'Starts on a random Biosphere field (rotates every 5 min); does not consume your first-run +50% zeny bonus; Fury pauses at ≥6 kills/s before 30:00 and ≥9 kills/s past 30:00.', '1 Eternal Card per 2,000 kills (5-Star awakening), zeny ×0.5. Past 30:00 HP grows +12%/min.'],
        ['MVP Rush (v0.3.0–0.3.5)', 'Beat any MVP on Hell 10+ → talk to nearQ (solo only, Hell 10 coliseum)', '8 weekly MVPs back-to-back with no loading screen (35 s Enrage → +15 s Judgement). On defeat choose «Rank it» or «No, go back» (keeps build).', 'Weekly best-attempt rewards (at Lv 100: 20M Zeny, 1,200 Oridecon/Elunium, ~8 Star Crumbs, 2 Tears of Hel, 6 MVP cards).'],
        ['World Boss & Festival', 'Enter with any saved Lv 80+ build (keep best ones in Locked; gear is lent like in Towers)', 'Builds enter with their saved pacts, dishes and pet. Community shared one live boss HP bar before closure.', 'Weekly chest scaled past Lv 10 (×21); World Boss Champion granted +10% drop chance.'],
    ])

    morroc_table = table(['Satan Morroc rematch', 'HP & damage scaling', 'Reward on clear', 'Danger & timer rule'], [
        ['Morroc I (30:00)', 'Base Danger + Oath scaling', '1 guaranteed piece from the map’s legendary sets + build saved', 'Standard fight; beating him opens the «Fight again?» prompt.'],
        ['Morroc II', '×1.5 HP · ×1.2 damage · mechanics +15% dmg / 4% faster', '10 Oridecon + 10 Elunium + 2 Star Crumbs + 5% Poring Coin', 'Short 8s omen, empty arena (no waves). After 90s he grows impatient (+5% dmg & +1% speed/s up to ×2).'],
        ['Morroc III+', 'Stacks ×1.5 HP & ×1.2 dmg per tier (mechanics speed up to 40% faster)', '5×N Oridecon + 5×N Elunium + N Star Crumbs + 5% Poring Coin', 'Falling to Morroc II+ still counts as a victory with all earlier rewards kept.'],
    ])

    render(
        'endless-tower/',
        'Midgard Survivors Endless Tower, Tower of Hel & Satan Morroc Guide',
        'How to unlock and enter Endless Tower in Midgard Survivors, save Lv 80+ builds, climb Tower of Hel, rematch Satan Morroc II–III and earn weekly champion drop bonuses.',
        'A grey Retired entry in Manage builds means you need a new run. Finish a normal run at Base Lv 80 or higher, then use the Tower pin in Prontera once you meet its Hell requirement. A Tower climb or Horde save tied to an old build cannot resume.',
        [
            ('enter', 'How to unlock Endless Tower, Horde Mode & MVP Rush',
             next_bar([
                 (f'{P}mvp-bosses/?boss=satan-morroc', 'Satan Morroc Attack Counters ->'),
                 (f'{P}mvp-bosses/?boss=naght-sieger', 'Floor 100 Naght Sieger ->'),
                 (f'{P}build-planner/?mode=endless-tower', 'Plan Endless Tower Build ->'),
                 (f'{P}equipment/?set=valkyrie', 'Farm Valkyrie Tower Set ->'),
             ])
             + '<p>Patch 0.3.6 moved the Endless finale to 30:00. Watch for warnings at 25:00 and 29:00. The finale pays two Poring Coins per hero and multiplies your score by 1.5. Rankings reset and now use points. Runs from 0.3.5 and earlier no longer qualify.</p>'
             '<p><strong>Patches 0.3.7.2 &amp; 0.3.7.3 endgame updates:</strong> Horde Mode orders and map attacks hit <strong>10% softer</strong> (×0.90 of original values: Freeze!/Move! 9–16.2%, Get out! 49.5–72%, Tide! 45–63%, Marked! 13.5–20.7%, map attacks 7.2–11.7%), and during <em>Freeze!</em> map attacks and Hell hazards no longer break your streak.</p>'
             '<p>Endless Tower and Tower of Hel enemies have 10% of their former HP and deal half damage. MVP Rush starts at 10 billion HP with half MVP damage.</p>'
             '<ol>'
             '<li><strong>Save a Lv 80+ build:</strong> every normal run finished at <strong>Base Lv 80 or higher</strong> automatically saves its build (the end screen shows <em>Build saved</em>).</li>'
             '<li><strong>Unlock Endless Tower:</strong> reaching the <strong>Hell difficulty</strong> unlock milestone opens the Endless Tower pin in Prontera.</li>'
             '<li><strong>Unlock MVP Rush (Hell 10+) &amp; Horde Mode (Hell 15+ in v0.3.5):</strong> defeat any MVP on <strong>Hell 10+</strong> to unlock <strong>MVP Rush</strong> and on <strong>Hell 15+</strong> to unlock <strong>Horde Mode</strong> at <strong>nearQ</strong>.</li>'
             '<li><strong>Manage «To spend» vs «Locked» &amp; auto-saves:</strong> move your strongest builds into the <strong>Locked</strong> tab inside <em>Manage builds</em> so you never spend them accidentally. Mid-climb Tower runs auto-save per floor.</li>'
             '</ol>'
             + frame_fig('/assets/midgard-survivors/frames/dark-lord-mvp.webp', 794, 446,
                         'Midgard Survivors Dark Lord MVP Meteor Storm arena warning during endgame boss run',
                         'Endgame MVP arena warning: step inside safe zones like Sister\'s Pneuma because 65% of boss damage bypasses barriers.', eager=True)),
            ('modes', 'Endless Tower vs Tower of Hel vs Horde Mode vs MVP Rush',
             '<p>Endgame spans four pillars: run regular maps to farm <a href="/midgard-survivors/equipment/#sets">legendary sets</a> and save Lv 80+ builds, push <strong>Endless Tower / Tower of Hel</strong> for exclusive gear and floor 100 <a href="/midgard-survivors/mvp-bosses/?boss=naght-sieger">Naght Sieger</a>, farm <strong>Horde Mode</strong> for Eternal Cards (5-Star awakening), and test boss DPS in <strong>MVP Rush</strong>.</p>'
             + tower_compare),
            ('morroc', 'End of Endless: Satan Morroc II, III & Endless continuation',
             '<p>When <a href="/midgard-survivors/mvp-bosses/?boss=satan-morroc">Satan Morroc</a> rises into the air, switch targets to the four incarnations. Defeat all four within 18 seconds before attacking him again. Homing shots and summons no longer damage him in the air.</p>'
             '<p>Defeating the first Satan Morroc at 30:00 immediately snapshots your build (preserving the lives you had left). You then get three choices: challenge <strong>Morroc II</strong>, select <strong>Keep going in Endless</strong> (no time limit and no more Morroc; regular monsters never run faster than <strong>95% of your hero’s speed</strong> except Horde Fury ×8 at 110%), or end the run.</p>'
             + morroc_table),
            ('oaths', 'Hell 16 (Eyes of Odin), Cursed Blood (v0.3.4) & weekly titles',
             '<ul>'
             '<li><strong>Hell 15–16 — Apocalypse &amp; Eyes of Odin (v0.3.7.3):</strong> Hell 16 spawns red Eyes of Odin circles (3.2 m radius with red beam and minimap indicator); unbroken eyes stack <strong>1 → 2 → 3</strong>, each lasting <strong>50 s</strong> for +35% monster speed and +15% damage taken per stack (max 3).</li>'
             '<li><strong>Cursed Blood &amp; Open Wounds (Hell 2+):</strong> Cursed Blood healing is <strong>×0.75</strong> (−25%), with a per-second heal cap of <strong>25% of max HP</strong>. <em>Open Wounds</em> oath cap is <strong>12% / 10%</strong> (rank 1 / 2).</li>'
             '<li><strong>MVP &amp; Tower portals:</strong> standing within <strong>1.8 m</strong> starts the 0.6 s portal ring (keeps filling within <strong>3 m</strong>), and the MVP arena exit opens at the north top unless the MVP died there.</li>'
             '<li><strong>Niflheim fog (Hell 14 &amp; Hel fog rule):</strong> stepping outside Yggdrasil’s light deals 5% max HP/s scaling by +2.5%/s up to 20%/s, reduces damage by 30% and halves healing.</li>'
             '<li><strong>Weekly champion drop bonuses:</strong> #1 solo player per job earned +5% loot (Horde Champion / Rush Champion +5%, Weekly Hel Champion +5%, World Boss Champion +10%).</li>'
             '</ul>'
             '<p>Need a stronger climb build? Load a preset in the <a href="/midgard-survivors/build-planner/?mode=endless-tower">Build Planner</a> or check <a href="/midgard-survivors/mvp-bosses/">all 24 MVP boss counters</a>.</p>'),
        ],
        fmt='entry',
        og_stem='frames/dark-lord-mvp',
    )

    # 5. ANDROID & IOS (TDK/H1/canonical preserved; unique mobile touch screenshot!)
    android_symptoms = table(['What happens', 'Archived guidance (pre-closure installs)'], [
        ['Looking for a new Android APK or iOS play link', 'Official distribution and browser play ended on 15 Dec 2026 at the copyright holder’s request; midgardsurvivors.com/play/ now redirects to the closure notice. Avoid third-party APK/IPA mirrors.'],
        ['Existing install launches normally', 'Keep the working renderer (Vulkan gave the best performance on most phones).'],
        ['Vulkan opens to a black screen or closes immediately', 'Historically fixed by installing the official OpenGL APK over Vulkan to preserve local saves — do not install unverified third-party APK re-uploads.'],
        ['Playing on iPhone or iPad', 'No longer available — the official Safari web version at midgardsurvivors.com/play/ was closed on 15 Dec 2026 and redirects to the closure notice.'],
    ])
    render(
        'android/',
        'Midgard Survivors Android — Vulkan or OpenGL?',
        'Closure status for Midgard Survivors Android APKs and iOS Safari web play (ended 15 December 2026), plus archived Vulkan vs OpenGL troubleshooting.',
        'Midgard Survivors closed on 15 December 2026 at the copyright holder’s request: official APK distribution has ended and the iOS Safari browser version (midgardsurvivors.com/play/) now redirects to the closure notice. Do not download unofficial APKs or IPAs from third-party sites; the Vulkan vs OpenGL notes below are kept as an archive for existing installs.',
        [
            ('choose', 'Android & iOS status after closure (15 Dec 2026)',
             next_bar([
                 (f'{P}build-planner/', 'Open Build Planner ->'),
                 (f'{P}super-novice-build/', 'Super Novice Build ->'),
                 (f'{P}mvp-bosses/', '24 MVP Counters ->'),
                 (f'{P}co-op/#save', 'Local Save Backup Notes ->'),
             ])
             + f'<p>See the {link(OFFICIAL, "official closure notice on midgardsurvivors.com")} — both official distribution and the iOS/Web browser version ended on 15 December 2026. The table below summarizes the archived Android renderer notes for players who already had an official copy installed:</p>'
             + android_symptoms
             + frame_fig('/assets/midgard-survivors/frames/super-novice-baphomet.webp', 880, 495,
                         'Midgard Survivors mobile touch joystick HUD fighting MVP Baphomet in Hell 8',
                         'Mobile touch HUD layout showing virtual joysticks, skill bar, passive bar and live DPS meter during an MVP fight.', eager=True)),
            ('black-screen', 'Archived note: black screen or launch crash on Android',
             '<p>Before closure, nearQ shipped two Android builds (<code>MidgardSurvivors_vulkan.apk</code> and <code>MidgardSurvivors_opengl.apk</code>) with the same C++ combat engine and save format. On some Xiaomi and Mali GPUs where Vulkan opened to a black screen, installing the official OpenGL APK over the existing app kept the local save directory intact. Because official distribution has ended, do not attempt this with unofficial third-party APK downloads.</p>'
             '<p>Archived mobile features (through Patch 0.3.7.3): the free joystick scaled from <strong>80% to 220%</strong> in Options, Patch 0.3.5 added native-code performance, Dark Mode, wider phone scrollbars and tap-to-trade sliders, and Patch 0.3.7.3 capped mobile Horde Mode at <strong>60 solo / 75 party</strong> simultaneous bodies for smoother FPS.</p>'),
            ('progress', 'Local progress & cloud-save status',
             '<p>Avoid uninstalling a working offline copy if you want to keep your local save directory on your device, as official online services and cloud-save updates are no longer actively maintained after the 15 December 2026 closure (see the <a href="/midgard-survivors/co-op/#save">archived co-op &amp; cloud save notes</a>).</p>'),
            ('ios', 'iPhone and iPad browser version (closed)',
             f'<p>The official Safari browser version previously hosted at <code>midgardsurvivors.com/play/</code> closed on 15 December 2026 and now redirects to the {link(OFFICIAL, "closure notice on midgardsurvivors.com")}. There is no official App Store app or IPA release; avoid unofficial third-party sites claiming to host the game.</p>'),
        ],
        fmt='platform',
        og_stem='frames/super-novice-baphomet',
    )

    # 6. MAC (TDK/H1/canonical preserved; unique gameplay screenshot!)
    render(
        'mac/',
        'Midgard Survivors Mac — “App Is Damaged” Help',
        'Closure status for the Midgard Survivors Mac build (ended 15 December 2026), safety warning on unofficial copies, and archived Gatekeeper xattr notes.',
        'Midgard Survivors closed on 15 December 2026 at the request of the copyright holder and is no longer officially distributed. Never run Gatekeeper bypass commands (xattr -cr) on copies downloaded from third-party websites; the notes below are kept strictly as an archive for existing official Mac copies.',
        [
            ('install', 'Mac availability after 15 Dec 2026',
             next_bar([
                 (f'{P}build-planner/', 'Open Build Planner ->'),
                 (f'{P}builds/', 'All 12 Classes ->'),
                 (f'{P}equipment/', '16 Legendary Sets ->'),
                 (f'{P}android/', 'Android & iOS Status ->'),
             ])
             + f'<p>Per the {link(OFFICIAL, "official closure notice on midgardsurvivors.com")}, development ended on 15 December 2026 and the game is no longer distributed. Any Mac archive hosted on third-party sites is unofficial and should not be downloaded or trusted.</p>'
             '<p><strong>Archived notes for existing official Mac installs:</strong></p>'
             '<ol>'
             '<li><strong>Applications folder:</strong> keep <code>Midgard Survivors.app</code> inside <code>/Applications</code> rather than running from a temporary folder.</li>'
             '<li><strong>Apple Silicon renderer (v0.2.13+):</strong> on M-series Macs, switch between <strong>OpenGL</strong> and <strong>Metal</strong> under <em>Options &gt; Renderer</em>. If Metal fails to start, the client falls back to OpenGL automatically.</li>'
             '</ol>'
             + frame_fig('/assets/midgard-survivors/frames/wizard-aoe.webp', 960, 540,
                         'Midgard Survivors desktop gameplay showing High Wizard spells across Prontera Field',
                         'Desktop client gameplay on Prontera Field — Apple Silicon builds supported Metal with automatic OpenGL fallback.', eager=True)),
            ('damaged', 'Archived note: why macOS showed “App Is Damaged”',
             '<p>Because the free fan project was not notarized by Apple, macOS Gatekeeper previously showed “is damaged” for browser-downloaded ZIPs obtained directly from nearQ. For an already-verified official copy stored in <code>/Applications</code>, the developer’s workaround cleared the quarantine flag via:</p>'
             '<pre><code>xattr -cr "/Applications/Midgard Survivors.app"</code></pre>'
             '<p><strong>Important warning:</strong> do <em>not</em> run <code>xattr -cr</code> on files obtained from third-party websites or mirror links after the closure, as doing so bypasses macOS malware and notarization checks on untrusted binaries.</p>'),
            ('update', 'Mac updates & support status',
             '<p>Development and official updates ended on 15 December 2026 (final public manifest entry: 0.3.7.5). Do not expect further Mac patches or official launcher updates; keep local backups if you have an existing working copy.</p>'),
        ],
        fmt='fix',
        og_stem='frames/wizard-aoe',
    )

    # 7. CO-OP & CLOUD SAVES (TDK/H1/canonical preserved; genuine Co-op party room UI screenshot!)
    coop_table = table(['Feature', 'Archived v0.3.7.3 behavior', 'Key detail to know'], [
        ['Online co-op party', 'Up to 4 players via room code, town right-click invite or Quick Party Search', 'Each player needed the same client version; the party panel could be dragged (middle click reset it), Aruna god exclusions followed the party leader, and Merchant Cart Decorations showed in co-op.'],
        ['Co-op loot, Plagiarism & dice (v0.3.5)', 'Solo-equivalent loot, 36% 4-player EXP, smaller top dice & shared boss Plagiarism', 'v0.3.5 fixed co-op Plagiarism so every Rogue/Stalker who damaged a boss/MVP copied its skill (including guests). Dice supported «Always: Pass + uniques».'],
        ['Online towns & channels (v0.3.0–0.3.5)', 'Prontera, Payon and Izlude (up to 18 players/channel)', 'Trading required both players to be on the exact same patch version and an unblocked account.'],
        ['Chat rooms & Discord World chat (v0.3.2)', '2–18 seat Chat, Trade or LFG rooms linked two-way with Discord #world-chat', 'Messages typed in Discord appeared in-game as «name (Discord)».'],
        ['Cloud Save & local backups (v0.3.5)', 'Cloud sync + last 5 local backups + linkable recovery email', 'Whenever a cloud save overwrote local progress, the client automatically kept the last 5 local backups on disk.'],
    ])
    render(
        'co-op/',
        'Midgard Survivors Co-op — Rooms, Codes & Accounts',
        'Closure status for Midgard Survivors online co-op and cloud saves (project closed 15 December 2026), plus archived v0.3.7.3 multiplayer rules.',
        'Midgard Survivors closed on 15 December 2026 at the copyright holder’s request; development has ended and official online services are no longer maintained. The 4-player co-op, town channel, trading and cloud-save rules below are preserved as a Patch 0.3.7.3 reference archive.',
        [
            ('join', 'Online status & archived co-op rules',
             next_bar([
                 (f'{P}mvp-bosses/', 'Co-op MVP Seal & Rune Rules ->'),
                 (f'{P}build-planner/', 'Share Build URL with Friends ->'),
                 (f'{P}endless-tower/', 'Endless Tower & Horde ->'),
                 (f'{P}builds/', 'All 12 Classes ->'),
             ])
             + f'<p>Because nearQ closed the project on 15 December 2026 ({link(OFFICIAL, "official closure notice")}), official online multiplayer, towns, rankings and cloud-save services should be treated as discontinued. Historically, co-op worked as follows through Patch 0.3.7.3:</p>'
             '<ol>'
             '<li>All players had to match the exact same client patch version.</li>'
             '<li>Friends joined via a <strong>room code</strong> or by right-clicking another player in Prontera, Payon or Izlude (switching towns via the channel list).</li>'
             '<li>Public parties used <strong>Quick Party Search</strong> or 2–18 seat <em>Looking for party</em>, <em>Trade</em> and <em>Chat</em> rooms.</li>'
             '<li>Party members checked builds in the draggable party list before entering a map.</li>'
             '</ol>'
             + coop_table
             + frame_fig('/assets/midgard-survivors/frames/coop-party-room.webp', 880, 495,
                         'Midgard Survivors 4-player co-op party room window and Prontera town channel chat interface',
                         'In-game Co-op party room window with 4 slots, room code header and Prontera town channel switcher.', eager=True)),
            ('account', 'Archived rules: online towns, Discord World chat, trading & loot',
             '<p>Midgard Survivors allowed local offline play without an account, while a Cloud Save account unlocked cross-device sync, weekly rankings and trading while the servers were active.</p>'
             '<ul>'
             '<li><strong>Co-op rewards &amp; dice (v0.3.4.1):</strong> each hero in a party found the same loot as solo, 4-player EXP was 36% per monster, loot dice appeared compactly at the top, and <em>«Always: Pass + uniques»</em> auto-passed non-uniques.</li>'
             '<li><strong>Co-op MVP arena rules:</strong> in <a href="/midgard-survivors/mvp-bosses/">MVP boss fights</a>, every glowing seal requires a living player inside when the timer finishes, and wrong ordered runes hurt the player and reset the shared sequence while the timer keeps running.</li>'
             '<li><strong>Trading rules:</strong> only duplicate Gacha cosmetics (spares) and eligible items could be traded between players on the same version.</li>'
             '</ul>'),
            ('save', 'Local backups & developer contact after closure',
             '<p><strong>Local backups:</strong> on existing PC/Android installs, local saves remain on your device unless uninstalled, and the client kept the <strong>last 5 local backups</strong> whenever a cloud sync previously overwrote local progress.</p>'
             f'<p><strong>Discontinued online features:</strong> because the project closed on 15 December 2026, do not rely on cloud-save uploads, password-reset emails or online rankings continuing to operate. For direct inquiries to the creator, the {link(OFFICIAL, "official closure notice")} lists <code>contact@midgardsurvivors.com</code>.</p>'),
        ],
        fmt='fix',
        og_stem='frames/coop-party-room',
    )

    # 8–11. NEW DEEP PAGES (Build Planner, High Wizard Build, Super Novice Build, Satan Morroc & 24 MVP Bosses)
    build_extra_pages(render, CLOSURE_BANNER)


def sync_pages_list():
    """Ensure every Midgard Survivors URL exists in pages_list.txt (preserving original line endings)."""
    pl = ROOT / 'pages_list.txt'
    if not pl.exists():
        return
    raw = pl.read_text(encoding='utf8')
    eol = '\r\n' if '\r\n' in raw else '\n'
    lines = [ln for ln in raw.splitlines()]
    existing = set(lines)
    new_urls = [
        'https://megabonk.org/midgard-survivors/build-planner/',
        'https://megabonk.org/midgard-survivors/high-wizard-build/',
        'https://megabonk.org/midgard-survivors/super-novice-build/',
        'https://megabonk.org/midgard-survivors/mvp-bosses/',
    ]
    added = [u for u in new_urls if u not in existing]
    if added:
        text = eol.join(lines + added) + eol
        pl.write_bytes(text.encode('utf8'))


def finish():
    """Trust pages, then nav / breadcrumbs / related / footer / registries from the page manifest (02 §2.6)."""
    from midgard_trust import build as build_trust
    build_trust()
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'midgard-survivors', '--sync-dates'],
        check=True,
    )
    sync_pages_list()
    from game_seo import edit as seo_edit  # keep the SEO editor idempotent after register_page adds head markup
    for fp in (ROOT / 'midgard-survivors').rglob('index.html'):
        t = fp.read_text(encoding='utf8')
        n = seo_edit(fp, t)
        if n != t:
            fp.write_text(n, encoding='utf8', newline='\n')


if __name__ == '__main__':
    build()
    finish()
