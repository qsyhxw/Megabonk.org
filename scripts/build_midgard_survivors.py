"""Midgard Survivors guides, updated 2026-12-07 for Patch 0.3.4.1. No game client hosted."""
from pathlib import Path
from html import escape
from site_analytics import write_html
from midgard_design import adapt
from build_pokebonk import table
from live_versions import value, when

ROOT = Path(__file__).resolve().parents[1]
P = '/midgard-survivors/'
ITCH = 'https://nearq.itch.io/midgard-survivors'
OFFICIAL = 'https://midgardsurvivors.com/'
WEB_PLAY = 'https://midgardsurvivors.com/play/'
UPDATED = '7 December 2026'
PATCH = 'Patch 0.3.4.1'


def link(url, text):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{text} ↗</a>'


IMAGES = {
    'field': (1920, 1080, 'Midgard Survivors character fighting a horde in Niflheim with Basic Info and skill slots visible'),
    'tower': (1920, 1080, 'Midgard Survivors Lord Knight fighting in Clock Tower with equipped skills visible'),
    'knight': (1280, 720, 'Midgard Survivors Lord Knight in Clock Tower with Spiral Pierce, Bash and Bowling Bash on the damage meter'),
    'priest': (1280, 720, 'Midgard Survivors High Priest in Cursed Abbey casting Magnus Exorcismus with MVP timer and quest tracker'),
    'whitesmith': (1280, 720, 'Midgard Survivors Whitesmith in Niflheim using Mammonite, Cart Termination and Hammer Fall'),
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


TASKS = [
    ('', 'Download & start'),
    ('builds/', 'Builds & classes'),
    ('equipment/', 'Equipment'),
    ('endless-tower/', 'Endless Tower'),
    ('android/', 'Android'),
    ('co-op/', 'Co-op'),
]


def shell(route, title, description, body, home=False, trust=False, fmt='guide', og_stem='field'):
    """Page shell shared by task pages, hub and trust pages; nav and footer are refilled by register_page.py."""
    nav = ''.join(f'<a href="{P + s}">{label}</a>' for s, label in TASKS)
    css = (
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        '<link rel="stylesheet" href="/assets/midgard-survivors/theme.css">'
        + ('<link rel="stylesheet" href="/assets/midgard-survivors/hub.css">' if home else '')
    )
    og = '' if trust else (
        f'<meta property="og:title" content="{escape(title)}">'
        f'<meta property="og:description" content="{escape(description)}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org/assets/midgard-survivors/{og_stem}-800.webp">'
    )
    ad = '' if trust else '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8830315294299920" crossorigin="anonymous"></script>'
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
        f'{css}{ad}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{P}"><img src="/assets/midgard-survivors/logo.svg" width="38" height="38" alt="">'
        f'<span>Midgard <em>Survivors</em><small>Download &amp; player guides</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Midgard Survivors navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Midgard Survivors mobile navigation">{nav}</nav>'
        f'</details></div></header>'
        f'<main class="wrap" id="main">{body}</main>'
        f'<footer class="site-footer"></footer></body></html>'
    )


def render(slug, title, description, answer, sections, fmt='guide', og_stem='field'):
    route = P + slug
    toc = ''.join(f'<a href="#{key}">{heading}</a>' for key, heading, _ in sections)
    content = ''.join(f'<section id="{key}"><h2>{heading}</h2>{body}</section>' for key, heading, body in sections)
    related = ''.join(f'<li><a href="{P + s}">{label}</a></li>' for s, label in TASKS if s != slug)
    body = (
        f'<header class="article-head"><p>NEARQ · RAGNAROK FAN GAME</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED} · {PATCH}</p></header>'
        f'<div class="article-layout"><nav class="toc" aria-label="On this page">{toc}</nav>'
        f'<article class="prose">{content}'
        f'<section id="next"><h2>Next steps</h2><ul>{related}</ul></section>'
        f'</article></div>'
    )
    html = shell(route, title, description, body, home=not slug, fmt=fmt, og_stem=og_stem)
    target = ROOT / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, adapt(html, slug), encoding='utf8')


def build():
    # 1. HUB HOME (TDK/H1/canonical preserved)
    downloads = table(['Device', 'Recommended option', 'Update & setup notes'], [
        ['Windows (64-bit)', 'Windows ZIP (~610 MB)', 'Windows 10/11. Unzip and play with no installer; patches download automatically on launch.'],
        ['Android', 'Vulkan APK (or OpenGL APK)', 'Start with Vulkan. If it shows a black screen or closes on launch, install OpenGL over it to keep progress.'],
        ['iPhone / iPad / Web', 'Official browser version', 'Play directly in Safari or a modern browser at midgardsurvivors.com/play/ (runs C++ combat since v0.2.14).'],
        ['macOS', 'itch.io app or Mac ZIP (alpha)', 'Use the itch.io app to avoid Gatekeeper warnings. Apple Silicon supports OpenGL or Metal in Options > Renderer.'],
        ['Linux / Steam Deck', 'Linux ZIP (alpha)', 'Early alpha build; not sold on Steam. Add the unzipped executable as a non-Steam game on Steam Deck.'],
    ])
    identity_table = table(['Project name', 'Developer / platform', 'Covered here?'], [
        ['Midgard Survivors (formerly Ragnarok Survivors)', 'nearQ / Pawgres Studios (itch.io & midgardsurvivors.com)', 'Yes — renamed from Ragnarok Survivors in October 2026.'],
        ['RO Survivors', 'Common shorthand for nearQ’s old title', 'Same game — use our builds, sets and Endless Tower guides here.'],
        ['Midgard Survivors (Norse)', 'Tastygraph (separate Norse-themed title)', 'No — different developer and mechanics.'],
        ['Midgard Survival', 'RO Classic+ mode/project', 'No — separate project.'],
    ])
    render(
        '',
        'Midgard Survivors Download & Getting Started',
        'Find nearQ’s Midgard Survivors, choose a platform download, learn the controls and find Android, Mac, equipment and co-op help.',
        'Download nearQ’s free Ragnarok Online-inspired survivors-like from itch.io for Windows, Android, Mac or Linux, or play in Safari on iPhone and iPad. The Wild Hunt updates (v0.3.0–0.3.4.1) add the Druid → Karnos class, Horde Mode, MVP Rush, Hell 16, three new maps (Amatsu, Gonryun, Kiel), Plagiarism 2.0, 4-player co-op and v0.3.4 balance rules (60% attribute % cap, 3× HP barrier cap and Horde/Co-op upgrades).',
        [
            ('download', 'Choose your platform',
             f'<p>{link(ITCH, "Download on nearQ’s itch.io page")} · {link(WEB_PLAY, "Play in browser (iOS Safari / Web)")}</p>'
             f'{downloads}'
             f'<p>Current client version in the update manifest: <strong>{value("midgard-client")}</strong> (recorded {when("midgard-client")}). '
             f'Supported interface languages: English, Español, Português (BR), Русский, Deutsch, 繁體中文, Français, ไทย and 日本語 (switch in Options).</p>'
             f'<p>Major update &amp; seasonal note: Patches 0.3.0–0.3.4.1 (<em>The Wild Hunt</em>) added Druid → Karnos, Horde Mode, MVP Rush, Hell 16 (Eyes of Odin), ★5 Card awakening and Payon/Izlude towns alongside the Christmas Update (December 1 to January 6). Patch 0.3.4–0.3.4.1 added a 60% attribute % cap, 3× max HP barrier cap, High Wizard/Sniper/Kagerou survivability buffs, softer Horde Mode scaling, 70%/60% PC UI scale, draggable co-op party panels and a 12-hour online cutoff for outdated clients.</p>'
             + image('field', eager=True)),
            ('safe', 'Is Midgard Survivors safe? Antivirus & crash fixes',
             '<p><strong>Yes — Windows Defender, SmartScreen and Avast warnings are unsigned-executable false positives.</strong> '
             'Midgard Survivors is a free non-commercial Godot fan project without a paid code-signing certificate, so Windows flags new builds until reputation builds up.</p>'
             '<ul>'
             '<li><strong>Windows SmartScreen:</strong> click <em>More info</em> → <em>Run anyway</em> (only on files downloaded directly from nearQ’s itch.io or midgardsurvivors.com).</li>'
             '<li><strong>Avast / AVG quarantine or blocked updates:</strong> restore the file and add an exclusion for the game folder so automatic patches can download.</li>'
             '<li><strong>Windows crash on startup:</strong> if a corrupted shader cache closes the client on every renderer, run the bundled <code>Midgard Survivors (repair graphics cache)</code> launcher next to the executable; saves and settings stay intact.</li>'
             '</ul>'),
            ('start', 'Start a first run & core controls',
             '<ol>'
             '<li>Pick one of the 12 starting classes (Swordsman, Mage, Archer, Thief, Acolyte, Merchant, Ninja, Taekwon, Gunslinger, Doram, Super Novice or the new Druid) and enter Prontera Field.</li>'
             '<li>Move with <strong>WASD</strong>, arrow keys or click-to-move; attacks and skills fire automatically. Pick level-up upgrades with <strong>1, 2, 3</strong> or click.</li>'
             '<li>In town or on character select, press <strong>C</strong> for the unified Character menu (Sheet, Builds, Kafra Storage from anywhere, Profile, Album, Friends) and <strong>B</strong> for Build Manager. Inside a run, use <strong>Q</strong> for gear, <strong>I</strong> for inventory, <strong>Esc</strong> to pause, <strong>Right-click</strong> to pan the camera and <strong>F</strong> to toggle eligible skills.</li>'
             '<li>Reach <strong>Base Lv 20</strong> to choose your 2nd job path, survive until the MVP alert and portal, then open the <a href="/midgard-survivors/builds/">Builds &amp; classes guide</a> or <a href="/midgard-survivors/equipment/">Equipment &amp; sets guide</a> before your next run.</li>'
             '</ol>'),
            ('identity', 'Midgard Survivors vs RO Survivors & similar names',
             '<p>Players searching for <em>RO Survivors</em> or <em>Ragnarok Survivors</em> are usually looking for this exact game — nearQ renamed the project to Midgard Survivors in October 2026.</p>'
             + identity_table),
        ],
        fmt='other',
        og_stem='field',
    )

    # 2. BUILDS & CLASSES (TDK/H1/canonical preserved; content synced to v0.3.4.1)
    quick_picks = table(['Goal', 'Recommended class & path (v0.3.4.1)', 'Core skills & weapons', 'Why it works right now'], [
        ['Best all-round bruiser & bossing', 'Paladin (Crusader line)', 'Shield of Faith + Shield Boomerang EX + Shield Chain EX + Holy Cross EX + Royal Guard Shield', 'Shield of Faith class rule plus Holy Cross EX mark (×1.5 to all shield skills) and Pact of the Bastion barrier bursts make Paladin a premier tank-boss killer even under the v0.3.4 3× HP barrier cap.'],
        ['Fastest melee cleave & MVP melt', 'Lord Knight (Spear or 2H Sword)', 'Double Edge + Spear Spiral Pierce / Muramasa 2H + Parrying + Berserk', 'Double Edge class rule, Spear Mastery stacks and Muramasa parry-riposte lines shred both maps and MVP Rush arenas.'],
        ['New class burst & MVP scaling', 'Druid → Karnos (v0.3.0–0.3.4.1)', 'Wild Cycle synergy + Base Lv-scaling Druid/Karnos skills', 'Added in v0.3.0 and buffed in v0.3.2: Wild Cycle and Base Lv scaling push Karnos MVP damage up to ×230.'],
        ['Buffed caster & ranged carries (v0.3.4)', 'High Wizard, Sniper or Kagerou / Oboro', 'High Wizard: Wizardy Staff Tetra Vortex + Energy Coat · Sniper: Guardian Falcon · Kagerou/Oboro: Steady Shadows + Mirror Image EX', 'v0.3.4 buffed Energy Coat (20–30% monster DR, 25% EX shield) and Tetra Vortex (3 reactions / ×5 blast / 2 s CD), gave Sniper a 3 s hit-absorbing Falcon and doubled Mirror Image uptime with 6 EX shadows.'],
        ['Highest spell multicast & aura carries', 'Professor, Star Gladiator or Rebellion', 'Professor: Arcane Conclave + Earth Spike EX · Star Glad: Warmth of the Moon · Rebellion: Platinum Altar', 'Professor multicast and ground zones dominate Horde Mode, while v0.3.3 buffs keep Star Gladiator and Rebellion strong in both maps and Hell.'],
        ['Endless farming & +30 gear', 'Whitesmith (Merchant line)', 'Refine +30 class rule + Oridecon Research + Forge Break + Pushcart', 'Whitesmith’s v0.3.0 class rule raises in-run refining to +30 alongside Fortune and upgraded Pushcart clear.'],
    ])

    all_classes = table(['Base class', '2nd / Transcendent jobs', 'Primary scaling', 'Signature v0.3.4.1 build identity & Class Rule'], [
        ['Swordsman', 'Knight → Lord Knight · Crusader → Paladin', 'STR / HP / DEF', 'Lord Knight (Double Edge) splits into Spear skills or Muramasa 2H parry. Paladin (Shield of Faith) stacks DEF/HP for Shield Boomerang/Chain and Holy Cross EX.'],
        ['Mage', 'Wizard → High Wizard · Sage → Professor', 'INT / Recharge / Area', 'High Wizard (Limitless Magic) gained a much stronger Wizardy Staff Tetra Vortex (3 reactions in 10 s, ×5 strongest reaction, 2 s CD) and sturdier Energy Coat (20–30% monster DR, 25% EX shield) in v0.3.4. Professor (Arcane Conclave) dominates multicast and ground zones.'],
        ['Archer', 'Hunter → Sniper · Bard / Dancer → Clown / Gypsy', 'AGI / DEX / Skill', 'Sniper (Elite Marksman) gained Guardian Falcon in v0.3.4 (absorbs 1 monster blow/shot every 3 s) alongside Sharp Shooting + traps. Clown/Gypsy hit ×1.60 Metronome and wider Dissonance in v0.3.3.'],
        ['Thief', 'Assassin → Assassin Cross · Rogue → Stalker', 'Crit / STR+INT / Bow', 'Assassin Cross runs stronger Lethal Crits on high Oaths or Soul Destroyer EX. Stalker (Plagiarism rule) boosts copied attacks and runs Roguemaster’s Bow Double Strafe EX.'],
        ['Acolyte', 'Priest → High Priest · Monk → Champion', 'INT / DEX / Max HP', 'High Priest (Holy Wrath with Sacraments/Sanctified) scales Magnus Exorcismus and Sanctuary (boosted by Pact of the Terrain). Champion (Ashura Avatar) bursts MVPs with Asura Strike.'],
        ['Merchant', 'Blacksmith → Whitesmith · Alchemist → Creator', 'STR / Zeny / Summons', 'Whitesmith (Refine +30 + Fortune) auto-refines gear up to +30 and shreds bosses. Creator (Second Soul) scales Homunculus and plant summons (now tagged with Summon damage chips).'],
        ['Ninja', 'Kagerou / Oboro', 'HP+Barrier / Fire / Throw', 'Secret Technique gained Steady Shadows in v0.3.4 (Mirror Image returns twice as fast, EX spawns 6 shadows instead of 5) alongside Final Strike EX and optimized Throw Shuriken/Kunai rendering.'],
        ['Gunslinger', 'Rebellion', 'Gun skills / Area / Crit', 'Double Barrel class rule, Six-Shooter, bouncing extra shots and v0.3.3 Platinum Altar (+25% skill damage and kill heal on Crimson Marker targets).'],
        ['Taekwon', 'Star Gladiator · Soul Linker', 'DEX / Stance / HP', 'Star Gladiator (Constellation) runs Warmth of the Moon freeze/heal aura and Solar, Lunar and Stellar Miracle. Soul Linker (Union of Souls) scales spirits with DEX.'],
        ['Doram', 'Spirit Handler', 'STR or INT (higher)', 'Stampede class rule strengthens horde clear; animal skills scale off whichever of STR or INT is higher (Picky Peck, Scar of Tarou, Arclouse Dash and Lunatic Carrot Beat scale with Summon damage).'],
        ['Super Novice', 'No 2nd job (hybrid pool)', 'Flexible / Jack of All Trades', 'Jack of All Trades class rule with its own set in Build Manager; draws from a wide cross-class skill pool with the 2-multiplier Plagiarism limit.'],
        ['Druid (v0.3.0)', 'Karnos', 'Base Lv / Wild Cycle', 'Added in The Wild Hunt (v0.3.0) and overhauled in v0.3.2 with Wild Cycle synergy and Base Lv-scaling skills capable of huge MVP burst.'],
    ])

    render(
        'builds/',
        'Midgard Survivors Builds & Classes Guide (Patch 0.3.4.1)',
        'All 12 Midgard Survivors classes including Druid/Karnos, best v0.3.4.1 build setups, 60% attribute % cap, 3× barrier cap, Class Rules, Plagiarism 2.0 and Gray pacts.',
        'In Patch 0.3.4.1, Paladin, Lord Knight, Druid → Karnos, Professor, Star Gladiator and Rebellion remain top picks, while High Wizard (buffed Wizardy Staff Tetra Vortex & Energy Coat), Sniper (Guardian Falcon) and Kagerou/Oboro (Steady Shadows) are significantly sturdier. Patch 0.3.4 also caps total attribute % bonuses at +60%, caps barriers at 3× max HP and adds −15% damage taken to Pact of the Arsenal.',
        [
            ('choose-class', 'Best builds by goal (Patch 0.3.4.1)',
             '<p>Patches 0.3.0 through 0.3.4.1 (<em>The Wild Hunt</em>) added the Druid → Karnos class, unique Class Rules, Plagiarism 2.0, Buffs v2 and five Gray pacts, while v0.3.4 reinforced squishy ranged/caster jobs (High Wizard, Sniper, Kagerou/Oboro) and introduced the +60% attribute % cap and 3× max HP barrier cap. Start with the role that matches your current goal:</p>'
             + quick_picks
             + image('knight', eager=True)),
            ('classes', 'All 12 classes, 2nd jobs & Class Rules',
             '<p>Reach <strong>Base Lv 20</strong> in a run to advance to your 2nd job, then unlock Rebirth (now with no max cap, no per-run cap from Rebirth 10, ×2 EXP for classes that are behind, and a gold <em>★ Rebirth N ready!</em> notice in Basic Info). Each base class also leaves an <strong>Einherjar</strong> in the Hall of the Einherjar that grants an account-wide bonus to every hero.</p>'
             + all_classes),
            ('plagiarism', 'Plagiarism 2.0, Gray’s Pacts & v0.3.4 scaling caps',
             '<ul>'
             '<li><strong>Attribute % cap at +60% (v0.3.4):</strong> <code>+% all stats</code> and each individual attribute % (STR, AGI, VIT, INT, DEX, LUK) across gear, Star Potential, cards, sets, dishes, pets, pacts and Hall of the Einherjar add up and cap at <strong>+60% (×1.60)</strong>; any excess does not count.</li>'
             '<li><strong>Barrier cap at 3× max HP (v0.3.4):</strong> all hero shields and barriers (Energy Coat EX, Assumptio, Kyrie Eleison, Kaite, etc.) now cap at <strong>3× your max HP</strong>.</li>'
             '<li><strong>[+] vs [×] stacking marks &amp; formulas (v0.3.4):</strong> every signed percentage in tooltips and the Bonus summary shows <code>[+]</code> (additive within its group) or <code>[×]</code> (multiplicative). Skill damage multiplies in full up to +100% (×2) and at half rate past +100%.</li>'
             '<li><strong>Plagiarism 2.0 (v0.3.0–0.3.4):</strong> every class carries <strong>two Album copies</strong> (1 attack + 1 support) that receive all of your class’s bonuses; the Album now color-codes Attack (orange) vs Support (blue) and flags ineligible copies in red.</li>'
             '<li><strong>Gray Pacts (v0.3.2–0.3.4):</strong> <em>Pact of the Arsenal</em> now grants <strong>−15% damage taken</strong> (from blows and mechanics) on top of +30% skill damage and 15% faster cooldowns; the <em>Position</em> tab offers <em>Pact of the Terrain</em>, <em>Pact of the Horizon</em> and <em>Pact of the Brawl</em>, alongside <em>Pact of the Bastion</em>.</li>'
             '</ul>'),
            ('build-manager', 'Build Manager, Character (C) menu & Training Ground',
             '<ol>'
             '<li><strong>Open Character (C) or Build Manager (B):</strong> press <strong>C</strong> in Prontera or on character select to open the unified Character menu (Sheet, Builds, Kafra Storage from anywhere, Profile, Album, Friends), or press <strong>B</strong> to jump straight to Build Manager. PC UI scale now supports <strong>70% and 60%</strong> in Options.</li>'
             '<li><strong>Set Upgrade Priority &amp; Pacts per 2nd job:</strong> classes with two 2nd-job paths have separate tabs in <em>Upgrade priority</em> and <em>Banishes and favourites</em>, plus Gray’s <em>Arsenal</em> and <em>Position</em> pact tabs.</li>'
             '<li><strong>Benchmark in the Training Ground:</strong> use <em>+10</em> / <em>+100</em> levels and the <em>Lab</em> (skill levels, altars, Marks of Hel, Valkyrie Feathers) against the MVP dummy, and save up to 20 named DPS reports in <em>History</em>.</li>'
             '<li><strong>Share builds in all 9 languages:</strong> click <em>Export build</em> on the end screen or in <em>Album &gt; History</em> to generate a shareable link or PDF on midgardsurvivors.com/build/.</li>'
             '</ol>'
             + image('priest')),
            ('tier-note', 'Why there is no fixed S/A/B tier list yet',
             '<p>Because Patches 0.3.0 through 0.3.4.1 added Class Rules, Druid/Karnos, new Gray pacts, the +60% attribute cap and major High Wizard/Sniper/Kagerou buffs, static S/A/B lists go stale within days. Instead, compare live performance using the in-game <strong>weekly per-job rankings</strong> (Towers, Horde Mode and MVP Rush) and test candidate setups in the Training Ground DPS History.</p>'
             '<p>Next step: pair your class with the right map set in the <a href="/midgard-survivors/equipment/">Equipment &amp; legendary sets guide</a>, then take your saved Lv 80+ build into <a href="/midgard-survivors/endless-tower/">Endless Tower, Horde Mode or MVP Rush</a>.</p>'),
        ],
        fmt='entry',
        og_stem='knight',
    )

    # 3. EQUIPMENT & PROGRESSION (UPDATE, TDK/H1/canonical preserved)
    sets_table = table(['Legendary set', 'Maps where it drops (boss & elite chests)', 'Key synergy (v0.3.4.1)'], [
        ['Aegis of the Valkyries', 'Prontera Field, Cursed Abbey', 'Dodging/blocking charges a holy wave (10× basic attack + 3s Poise; ×2 with 4 pc).'],
        ['Diabolus: Venom', 'Prontera Culvert, Cursed Abbey', '+40% / +60% poison damage; spreads half poison stacks to 2–4 nearby enemies on death.'],
        ['Odin’s Grace', 'Payon Forest, Ice Cave', 'Defensive/grace scaling (tuned down slightly in v0.3.0 while the 5 weakest sets were buffed).'],
        ['Vampire Blood', 'Payon Cave, Nameless Island', 'Sustain and lifesteal-oriented survival set.'],
        ['Paracelsus’s Lab', 'Byalan Island, Bio Laboratory', 'Alchemist/Creator and utility-focused progression set.'],
        ['Diabolus: Arcane', 'Turtle Island, Niflheim', 'Caster and magic-damage progression set.'],
        ['Thor’s Wrath', 'Turtle Island, Mjolnir Dead Pit', 'Poise-break scaling; 4 pc drops Thor’s Storm bolts (+20% per bolt up to ×3) on stunned bosses.'],
        ['Flame Rings', 'Pyramid, Nameless Island', 'Separate proc-damage multiplier (×1.4 at 2 pc, ×1.8 at 4 pc) plus proc rate and attack speed.'],
        ['Treasures of the Gods', 'Ant Hell, Thor Volcano', '+20% damage/area plus +10% area per +100% pickup radius (pairs with Sleipnir & Greed).'],
        ['Valkyrie', 'Orc Village, Thanatos Tower', 'High-tier general combat set (Valkyrian Armor DEF 8, +30 at +10).'],
        ['Flames of Ifrit', 'Orc Dungeon, Thor Volcano', 'Every 10 Heat on a burning boss bursts for 3s (6s at 4 pc) of burn damage.'],
        ['Bloody Oath', 'Orc Dungeon, Glast Heim, Amatsu Dungeon', 'Bleed and aggressive melee-focused set (added to Amatsu in v0.3.0).'],
        ['Bradium', 'Mjolnir Dead Pit, Juperos, Kiel Hyre', 'Heavy physical / defensive set (added to Kiel Hyre in v0.3.0).'],
        ['Tears of Freya', 'Clock Tower, Rachel Sanctuary', 'Magic and caster utility set.'],
        ['Dream of Morpheus', 'Clock Tower, Toy Factory, Gonryun Dungeon', '+20% (+30% at 4 pc) damage, active on bosses/elites at ≥50% Poise bar (added to Gonryun in v0.3.0).'],
    ])

    altair_table = table(['System / NPC', 'Exact cost or rule (v0.3.4.1)', 'Best practice'], [
        ['Altair — Star Transfer', 'Zeny only: Rare 5M · Epic 15M · Legendary 40M (same slot)', 'Move a god-roll Star Potential (rank + lines) onto a newly dropped endgame base; the donor piece loses its Star Potential.'],
        ['Altair — +60% attribute % cap & Auto-reroll (v0.3.4)', 'Base Star Crumbs + 3 per locked line; red warning on lines pushing a class past +60% attribute %', 'Total +% all stats plus individual attribute % (STR/AGI/VIT/INT/DEX/LUK) across all sources cap at +60% (×1.60). Watch Altair’s red over-cap warning before locking more all-stats lines.'],
        ['Card Stars & ★5 Awakening (v0.3.0)', 'Spend spare Eternal Cards (from Horde Mode) + Zeny in the per-map Album', 'Farm Horde Mode (1 Eternal Card every 2,000 kills) to awaken key map and MVP cards up to ★5.'],
        ['Bonus Map (every 2h UTC)', '+25% Zeny · +25% drop chance · +0.2% legendaries (boss chest 0.75%→0.95%)', 'Rotates through all 23 maps (including Amatsu, Gonryun and Kiel) without repeating. Does not apply inside Endless Tower.'],
        ['Refining & Cross-Class Gear', 'One gear piece works for all classes; Whitesmith Refine +30 rule', 'Equip one god-roll piece across every hero — each class remembers its own Album, pet and dish. Use Whitesmith for +30 in-run snapshots.'],
    ])

    render(
        'equipment/',
        'Midgard Survivors Equipment & Between-Run Progression',
        'Follow the reported gear-selection route, distinguish in-run skills from retained equipment, and check refining before spending materials.',
        'Press C anywhere in town or character select to open the unified Character menu (including Kafra Storage and Build Manager). Since Patches 0.3.0–0.3.4.1, one piece of gear works across all classes, total attribute % bonuses cap at +60% with red over-cap warnings in Altair, Card Stars let you awaken cards to ★5 with Eternal Cards, and tooltips show [+] / [×] stacking marks.',
        [
            ('equip', 'How to equip gear & open Kafra Storage anywhere',
             '<p>Looking for class skill setups instead? Jump straight to the <a href="/midgard-survivors/builds/">Builds &amp; classes guide</a>.</p>'
             '<ol>'
             '<li>Finish a run and pick the items you want to keep on the end screen.</li>'
             '<li>Press <strong>C</strong> in Prontera (or on character select) to open the <strong>Character menu</strong>, or press <strong>B</strong> for <strong>Build Manager</strong>. Since v0.3.2, <em>Storage</em> gives you Kafra storage and starting gear from anywhere (refining, Star Potential, souls, Rebirth and Aruna still stay with their NPCs).</li>'
             '<li>Equip one strong piece across multiple heroes — since v0.3.0, one item works for all your classes, while each class independently remembers its own Album, pet and dish.</li>'
             '<li>Inside a run, press <strong>Q</strong> to inspect equipped gear or <strong>I</strong> for inventory.</li>'
             '</ol>'
             '<p>Storage tip: pieces with Star Potential, Eternal Cards or Abstract slots ask for confirmation before selling, and duplicate unrefined legendaries/uniques can be cleared in one click with <em>Sell all N</em>.</p>'
             + image('tower', eager=True)),
            ('sets', 'All 15 legendary sets & where each drops',
             '<p>Each map’s boss, elite and Satan Morroc chests drop its assigned sets (plus your class weapons and skill legendaries). Patch 0.3.0 added three new maps — <strong>Amatsu Dungeon</strong> (Bloody Oath), <strong>Gonryun Dungeon</strong> (Dream of Morpheus) and <strong>Kiel Hyre</strong> (Bradium) — along with 20 new cards (including Alice Armor −15% boss/MVP damage and Kiel D-01 Headgear +15% skill/basic damage, −12% cooldown). Finishing Endless at <strong>40:00</strong> guarantees one piece from that map’s sets, prioritizing missing pieces.</p>'
             + sets_table),
            ('retained', 'Altair Star Potential, ★5 Card Awakening & Bonus Map',
             '<p>Between runs, prioritize five upgrades without wasting Zeny or Star Crumbs: <strong>Kafra/Sage &amp; Aruna’s Temple</strong> (rebuilding Aruna’s Temple gives more control over altars), <strong>Altair Star Potential</strong>, <strong>★5 Card Awakening</strong> (via Horde Mode Eternal Cards), <strong>chef dishes &amp; MVP pets</strong>, and <strong>Refining</strong>.</p>'
             + altair_table),
            ('refining', 'Cards, autocast multipliers & refining rules',
             '<ul>'
             '<li><strong>Card chance boosts ALL cards (v0.3.0+):</strong> card-drop bonuses now apply to boss and MVP cards too, not only common cards.</li>'
             '<li><strong>Card Stars &amp; reworked slots (v0.3.0–0.3.2):</strong> cards display their star rank directly in the Album and tooltips; v0.3.0 moved several cards out of weapon/armor into shield, footgear and headgear and reworked weak crit/duplicate cards.</li>'
             '<li><strong>Autocast cards when you already own the skill:</strong> damage-skill cards multiply your own skill by <code>×(1 + 6 × card chance)</code> (for example, Valkyrie Reginleif 6% → ×1.36 Magnus Exorcismus), while utility cards (Mastering, Vitata, Solider, Banshee) still autocast normally.</li>'
             '<li><strong>Two-handed bonus &amp; slots:</strong> two-handed weapons (including Katars, Huumas and Infiltrator) gain +50% to their bonuses, refine and Star Potential lines. Sword Wings and Valkyrie Feathers are now tracked per class (v0.3.0).</li>'
             '<li><strong>Refining with Oridecon &amp; Elunium:</strong> refining can fail past safe limits, so check displayed odds before pushing expensive bases — or leverage Whitesmith’s v0.3.0 Refine +30 class rule for high-refine saved builds.</li>'
             '<li><strong>v0.3.4 Bonus summary &amp; ground-drop merging:</strong> tooltips and the Bonus summary now mark <code>[+]</code> (additive) vs <code>[×]</code> (multiplicative) bonuses and show capped attribute % totals; on the ground, ores merge past 15, cards past 12, branches past 8, and unopened chests cap at 6 (absorbing the oldest with no loot lost).</li>'
             '</ul>'),
        ],
        fmt='entry',
        og_stem='tower',
    )

    # 4. ENDLESS TOWER & ENDGAME (TDK/H1/canonical preserved; updated for v0.3.4–0.3.4.1)
    tower_compare = table(['Mode', 'How to enter', 'Save & record rules (v0.3.4.1)', 'Unique rewards & scaling'], [
        ['Endless Mode (40:00)', 'Select any of the 23 maps and survive to 40:00', 'Beating Satan Morroc I saves your build immediately; lives lost to Morroc II+ do not reduce saved lives.', 'Guaranteed missing piece from that map’s legendary set at 40:00; regular monsters cap at 95% of your speed (v0.3.4).'],
        ['Endless Tower', 'Meet the Hell unlock goal and click the Tower pin in Prontera; requires a saved Lv 80+ build', 'Mid-climb progress auto-saves per floor (resume via Saved game without spending another build). Event floors (every 5th) now keep Frenzy 2× speed (v0.3.4).', 'Exclusive Tower-only gear and Wings; floor count feeds your weekly job ranking.'],
        ['Tower of Hel', 'Endgame challenge tier with rotating Hel rules (Niflheim fog, ambushes, Marks of Hel)', 'Same mid-climb auto-save, 10-floor record protection and Frenzy on event floors. Each Hel floor counts as 100 + 5 × floor in weekly job rankings.', 'High-tier ranking prestige, Hel’s Requiem wings (missing Requiems auto-restored on login in v0.3.4) and Weekly Hel Champion (+5% drop).'],
        ['Horde Mode (v0.3.0–0.3.4.1)', 'Beat any MVP on Hell 10+ → talk to nearQ (solo only; saved build is never spent)', 'v0.3.4–0.3.4.1: monster HP ×0.8 (45 kills/s target), 10 s retune capped at ×3 up (never rises while not killing), and Fury pauses before 30:00 while killing ≥6 monsters/s.', '1 Eternal Card per 2,000 kills (★5 awakening); past 30:00 HP grows +12%/min and Fury always runs (Fury ×8 reaches 110% speed). Weekly #1 earns Horde Champion (+5% loot).'],
        ['MVP Rush (v0.3.0–0.3.4.1)', 'Beat any MVP on Hell 10+ → talk to nearQ (solo only, Hell 10 coliseum)', '8 weekly MVPs back-to-back with no loading screen (35 s Enrage → +15 s Judgement). On defeat choose «Rank it» (spends build & claims weekly rewards) or «No, go back» (keeps build).', 'Weekly best-attempt rewards (at Lv 100: 20M Zeny, 1,200 Oridecon/Elunium, ~8 Star Crumbs, 2 Tears of Hel, 6 MVP cards) + Rush Champion (+5% loot).'],
        ['World Boss & Festival', 'Enter with any saved Lv 80+ build (keep best ones in Locked; gear is lent like in Towers)', 'Builds enter with their saved pacts, dishes and pet. Community shares one live boss HP bar (requires current client within 12 h of an update).', 'Weekly chest scales past Lv 10 (×21) with community kills; World Boss Champion grants +10% drop chance.'],
    ])

    morroc_table = table(['Satan Morroc rematch', 'HP & damage scaling', 'Reward on clear', 'Danger & timer rule'], [
        ['Morroc I (40:00)', 'Base Danger + Oath scaling', '1 guaranteed piece from the map’s legendary sets + build saved', 'Standard fight; beating him opens the «Fight again?» prompt.'],
        ['Morroc II', '×1.5 HP · ×1.2 damage · mechanics +15% dmg / 4% faster', '10 Oridecon + 10 Elunium + 2 Star Crumbs + 5% Poring Coin', 'Short 8s omen, empty arena (no waves). After 90s he grows impatient (+5% dmg & +1% speed/s up to ×2).'],
        ['Morroc III+', 'Stacks ×1.5 HP & ×1.2 dmg per tier (mechanics speed up to 40% faster)', '5×N Oridecon + 5×N Elunium + N Star Crumbs + 5% Poring Coin', 'Falling to Morroc II+ still counts as a victory with all earlier rewards kept.'],
    ])

    render(
        'endless-tower/',
        'Midgard Survivors Endless Tower, Tower of Hel & Satan Morroc Guide',
        'How to unlock and enter Endless Tower in Midgard Survivors, save Lv 80+ builds, climb Tower of Hel, rematch Satan Morroc II–III and earn weekly champion drop bonuses.',
        'To enter Endless Tower, finish a normal run at Lv 80+ to save a build, meet the Hell unlock requirement and click the Tower pin in Prontera. In Patches 0.3.0–0.3.4.1, beating any MVP on Hell 10+ unlocks Horde Mode (rebalanced in v0.3.4–0.3.4.1 with softer HP scaling and Fury pause) and MVP Rush at nearQ, while v0.3.4 further softens Cursed Blood healing caps and caps regular monster speed at 95% of your speed.',
        [
            ('enter', 'How to unlock Endless Tower, Horde Mode & MVP Rush',
             '<ol>'
             '<li><strong>Save a Lv 80+ build:</strong> every normal run finished at <strong>Base Lv 80 or higher</strong> automatically saves its build (the end screen shows <em>Build saved</em>). Since v0.3.3, saved builds enter Horde Mode, Emperium Festival and MVP Rush with lent gear just like in the Towers.</li>'
             '<li><strong>Unlock Endless Tower:</strong> reaching the <strong>Hell difficulty</strong> unlock milestone opens the Endless Tower pin in Prontera.</li>'
             '<li><strong>Unlock Horde Mode &amp; MVP Rush (v0.3.0+):</strong> defeat any MVP on <strong>Hell 10 or higher</strong> on any map, then speak to <strong>nearQ</strong>. Horde Mode never consumes your saved build; MVP Rush only spends the build if you choose <em>Rank it</em> after falling.</li>'
             '<li><strong>Manage «To spend» vs «Locked» &amp; auto-saves:</strong> move your strongest builds into the <strong>Locked</strong> tab inside <em>Manage builds</em> so you never spend them accidentally. Mid-climb Tower runs auto-save per floor (resume via <em>Saved game</em> without spending another build).</li>'
             '</ol>'
             + image('whitesmith', eager=True)),
            ('modes', 'Endless Tower vs Tower of Hel vs Horde Mode vs MVP Rush',
             '<p>Endgame now spans four distinct pillars: run regular maps to farm <a href="/midgard-survivors/equipment/#sets">legendary sets</a> and save Lv 80+ builds, push <strong>Endless Tower / Tower of Hel</strong> for exclusive gear and floor rankings, farm <strong>Horde Mode</strong> for Eternal Cards (★5 awakening), and test boss DPS in weekly <strong>MVP Rush</strong> and World Boss.</p>'
             + tower_compare),
            ('morroc', 'End of Endless: Satan Morroc II, III & Endless continuation',
             '<p>Defeating the first Satan Morroc at 40:00 immediately snapshots your build (preserving the lives you had left). You then get three choices: challenge <strong>Morroc II</strong>, select <strong>Keep going in Endless</strong> (no time limit and no more Morroc; since v0.3.4 regular monsters never run faster than <strong>95% of your hero’s speed</strong> across all modes, except Horde Fury ×8 at 110%), or end the run.</p>'
             + morroc_table),
            ('oaths', 'Hell 16 (Eyes of Odin), Cursed Blood (v0.3.4) & weekly titles',
             '<ul>'
             '<li><strong>Hell 15–16 — Apocalypse &amp; Eyes of Odin (v0.3.0–0.3.4):</strong> Hell 16 spawns red Eyes of Odin circles (3.2 m radius with red beam and minimap indicator), and since v0.3.4 Hell 15’s <em>Mark of the Apocalypse</em> clears as soon as the run clock stops for an MVP fight.</li>'
             '<li><strong>Cursed Blood &amp; Open Wounds softened again in v0.3.4 (Hell 2+):</strong> Cursed Blood healing rose from ×0.65 to <strong>×0.75</strong> (−25% instead of −35%), with the per-second heal cap raised from 20% to <strong>25% of max HP</strong>. The <em>Open Wounds</em> oath cap also rose from 10%/8% to <strong>12% / 10%</strong> (rank 1 / 2).</li>'
             '<li><strong>Easier MVP &amp; Tower portals (v0.3.4):</strong> standing within <strong>1.8 m</strong> starts the 0.6 s portal ring (keeps filling within <strong>3 m</strong>), and the MVP arena exit now opens consistently at the north top unless the MVP died there.</li>'
             '<li><strong>Niflheim fog (Hell 14 &amp; Hel fog rule):</strong> stepping outside Yggdrasil’s light deals 5% max HP/s scaling by +2.5%/s up to 20%/s, reduces damage by 30% and halves healing. Stay inside the light circle during boss phases.</li>'
             '<li><strong>Weekly champion drop bonuses:</strong> every Monday, the #1 solo player per job earns a class champion title (+5% loot; Horde Champion and Rush Champion each grant +5% loot, not stacking with a class champion title), alongside <em>Weekly Hel Champion</em> (+5%) and <em>World Boss Champion</em> (+10%).</li>'
             '</ul>'
             '<p>Need a stronger climb build? Check the <a href="/midgard-survivors/builds/">Patch 0.3.4.1 class builds</a> or farm your missing set during the <a href="/midgard-survivors/equipment/#retained">2-hour Bonus Map</a>.</p>'),
        ],
        fmt='entry',
        og_stem='whitesmith',
    )

    # 5. ANDROID & IOS (UPDATE, TDK/H1/canonical preserved)
    android_symptoms = table(['What happens', 'Next action'], [
        ['The game launches normally', 'Keep the working renderer (Vulkan gives the best graphics and performance on most phones).'],
        ['Vulkan opens to a black screen or closes immediately', 'Install the OpenGL APK directly over the existing installation — your progress is kept.'],
        ['Android refuses to install the APK', 'Check free storage (~610 MB+), confirm the file came from nearQ’s itch.io page and enable install from unknown sources for your browser/file manager.'],
        ['Storage taps equip/sell by mistake or feel sticky', 'Update to Patch 0.3.4.1 — phone tap/scroll fixes, single-view Build Manager and a sideways-scrolling Character menu are included.'],
        ['Playing on iPhone or iPad', 'Do not search for an IPA/APK. Open midgardsurvivors.com/play/ in Safari — v0.3.0 reduced crashes/stutter and added sound in silent mode.'],
    ])
    render(
        'android/',
        'Midgard Survivors Android — Vulkan or OpenGL?',
        'Choose the Midgard Survivors Android APK and follow symptom-specific checks for a black screen, launch crash or installation failure.',
        'Install nearQ’s Vulkan APK first for the best performance. If your phone shows a black screen or closes immediately (common on some Xiaomi and Mali GPUs), install the OpenGL APK directly over it to keep your progress. On iPhone and iPad, play the official Safari web version instead.',
        [
            ('choose', 'Choose an Android build (or iOS Safari)',
             f'<p>{link(ITCH, "Download Android APKs from nearQ on itch.io")} · {link(WEB_PLAY, "Play on iPhone / iPad Safari")}</p>'
             '<p>Both Android APKs contain the same game, C++ combat engine (since v0.2.13) and save data. Pick by launch behavior:</p>'
             + android_symptoms
             + image('field', eager=True)),
            ('black-screen', 'Fix black screen or launch crash on Android',
             '<ol>'
             '<li>Confirm you downloaded <code>MidgardSurvivors_vulkan.apk</code> from nearQ’s itch.io listing and check the current client version (v0.3.4.1).</li>'
             '<li>Close the game completely without uninstalling it.</li>'
             '<li>Download <code>MidgardSurvivors_opengl.apk</code> and install it <strong>over</strong> the existing app so Android keeps your local save directory.</li>'
             '<li>Launch the game and check whether Prontera and the controls load cleanly.</li>'
             '</ol>'
             '<p>Mobile data &amp; controls: since v0.2.9 the Android client no longer re-downloads news every 3 minutes, saving mobile data, and the free joystick scales from <strong>80% to 220%</strong> in Options. Patches 0.2.15–0.3.2 added larger touch cells, single-view Build Manager / Training Ground screens and a sideways-scrolling top Character menu row on phones.</p>'),
            ('progress', 'Keep progress & avoid cloud-save version warnings',
             '<p>Installing OpenGL over Vulkan preserves local progress. Avoid uninstalling a working copy unless you have already signed into a <strong>Cloud Save account</strong> (see the <a href="/midgard-survivors/co-op/#save">Co-op &amp; cloud save guide</a> for backup recovery).</p>'
             '<p><strong>Important for older APKs (v0.3.4+):</strong> do not open a newer cloud save on an outdated 0.2.x Android install, and note that <strong>12 hours after any update reaches your platform</strong>, older versions stop uploading cloud saves, trading, joining World Boss or submitting rankings until you update to v0.3.4.1.</p>'),
            ('ios', 'iPhone and iPad browser version',
             f'<p>iOS users can play directly in Safari at {link(WEB_PLAY, "midgardsurvivors.com/play/")}. Patch 0.2.14 brought native C++ combat (2.3×–2.8× faster per hit), and Patch 0.3.0 further cut crashes and stutter while enabling sound even when your device is in silent mode.</p>'
             '<p>For unresolved mobile bugs, send your phone model, Android/iOS version, renderer (Vulkan/OpenGL/Safari) and client version through the in-game feedback menu (F8 on PC) or the Discord linked on itch.io.</p>'),
        ],
        fmt='platform',
        og_stem='field',
    )

    # 6. MAC (UPDATE, TDK/H1/canonical preserved)
    render(
        'mac/',
        'Midgard Survivors Mac — “App Is Damaged” Help',
        'Find the Mac alpha, compare itch.io app installation with the developer’s reported damaged-app workaround, and check how Mac updates work.',
        'Install the Mac build through the itch.io desktop app so it opens without Gatekeeper warnings. If you downloaded the ZIP in a browser and macOS says “Midgard Survivors is damaged,” move the app to Applications and run the xattr command below in Terminal.',
        [
            ('install', 'Start with the current Mac download',
             f'<p>Open {link(ITCH, "nearQ’s itch.io listing")} and choose the Mac build (still labelled alpha). Native C++ combat is bundled in patches from v0.2.13 onward.</p>'
             '<ol>'
             '<li><strong>Easiest route:</strong> install via the itch.io desktop app — it opens without the quarantine warning.</li>'
             '<li><strong>Browser ZIP route:</strong> unzip the archive and drag <code>Midgard Survivors.app</code> into your <code>/Applications</code> folder before launching.</li>'
             '<li><strong>Apple Silicon renderer (v0.2.13+):</strong> on M-series Macs, switch between <strong>OpenGL</strong> and <strong>Metal</strong> under <em>Options &gt; Renderer</em>. If Metal fails to start, the game automatically falls back to OpenGL.</li>'
             '</ol>'
             + image('field', eager=True)),
            ('damaged', 'Fix the “App Is Damaged” message in Terminal',
             '<p>macOS shows “is damaged” for browser-downloaded apps that are not notarized by Apple. The file is not broken — move it to <code>/Applications</code>, open Terminal and run:</p>'
             '<pre><code>xattr -cr "/Applications/Midgard Survivors.app"</code></pre>'
             '<p>This clears macOS quarantine extended attributes on that app bundle. Run it only on the official copy from nearQ’s itch.io page, make sure the path matches where you placed the app, then open Midgard Survivors again.</p>'),
            ('update', 'Mac updates and crash troubleshooting',
             '<p>Small client patches (such as 0.3.3 → 0.3.4.1) are published in the update manifest, while major base builds (such as jumping from 0.2.x to base 0.3.x) may require downloading the fresh Mac ZIP from itch.io or updating through the itch.io desktop app. Keep your existing save or turn on <a href="/midgard-survivors/co-op/#save">Cloud Save</a> before replacing the app bundle, and update within 12 hours of a release to keep online features active.</p>'
             '<p>If the game crashes after opening, include your macOS version, Intel vs Apple Silicon chip, selected renderer (OpenGL/Metal) and client version when reporting on the developer’s Discord.</p>'),
        ],
        fmt='fix',
        og_stem='field',
    )

    # 7. CO-OP & CLOUD SAVES (UPDATE, TDK/H1/canonical preserved)
    coop_table = table(['Feature', 'Current v0.3.4.1 behavior', 'Key detail to know'], [
        ['Online co-op party', 'Up to 4 players via room code, town right-click invite or Quick Party Search', 'Each player needs the same client version; since v0.3.4.1 the party panel can be dragged (middle click resets it).'],
        ['Co-op loot & dice (v0.3.4.1)', 'Solo-equivalent loot, 36% 4-player EXP; smaller top dice without screen dimming', 'Dice only pop up if you asked for the item, and «Always: Pass + uniques» is now available.'],
        ['Online towns & channels (v0.3.0)', 'Prontera, Payon and Izlude open (switch town from channel list; up to 18 players/channel)', 'Trading requires both players to be on the exact same patch version and an unblocked account.'],
        ['Chat rooms & Discord World chat (v0.3.2)', '2–18 seat Chat, Trade or LFG rooms; each World room links two-way with Discord #world-chat', 'Messages typed in Discord appear in-game as «name (Discord)»; Discord posting requires a language role and 24h+ on the server.'],
        ['Cloud Save & 12h version rule (v0.3.4)', 'Cloud sync + last 5 local backups + linkable recovery email', '12 hours after an update reaches your platform, outdated clients cannot upload cloud saves, trade, join World Boss or send rankings until updated.'],
    ])
    render(
        'co-op/',
        'Midgard Survivors Co-op — Rooms, Codes & Accounts',
        'Join friends in nearQ’s Midgard Survivors using Prontera parties or room codes, with account and cross-save limits explained.',
        'Midgard Survivors supports 4-player online co-op via room codes, town right-click invites (in Prontera, Payon or Izlude), Looking-for-party chat rooms or Quick Party Search. Patch 0.3.4–0.3.4.1 added smaller non-dimming top loot dice, «Always: Pass + uniques», a draggable party panel and a 12-hour online cutoff for outdated clients.',
        [
            ('join', 'Join friends & use town chat rooms',
             '<ol>'
             '<li>Confirm every player is on the same patch version (currently <strong>v0.3.4.1</strong>; restart the client if an update banner appears).</li>'
             '<li>To play with friends directly, open a room and share its <strong>room code</strong>, or right-click a player in Prontera, Payon or Izlude (switch towns from the channel list) to send a party invite.</li>'
             '<li>To find teammates, use <strong>Quick Party Search</strong> or click the chat’s <strong>Room</strong> button to open a 2–18 seat <em>Looking for party</em>, <em>Trade</em> or <em>Chat</em> room (hosts can invite everyone in an LFG room at once).</li>'
             '<li>Check the party member list (draggable in v0.3.4.1; middle click resets its position) and confirm everyone’s build/class before launching the map.</li>'
             '</ol>'
             + coop_table
             + image('field', eager=True)),
            ('account', 'Online towns, Discord World chat, trading & co-op loot',
             '<p>You can play locally without an account and rename your character at character selection, while a Cloud Save account unlocks cross-device sync, weekly rankings and trading.</p>'
             '<ul>'
             '<li><strong>Co-op rewards &amp; dice (v0.3.4.1):</strong> each hero in a party finds the same loot as solo, 4-player EXP is 36% per monster, loot dice appear smaller at the top without darkening the screen (only if you asked for the item), and <em>«Always: Pass + uniques»</em> lets you auto-pass while rolling on uniques.</li>'
             '<li><strong>World chat linked to Discord (v0.3.2):</strong> each World room connects two-way with its <code>#world-chat</code> channel on the official Discord (text only, 150-char limit from Discord).</li>'
             '<li><strong>Trading rules:</strong> only duplicate Gacha cosmetics (spares) and eligible items can be traded, both players must run the same game version, and blocked accounts cannot trade.</li>'
             '</ul>'),
            ('save', 'Cloud save, recovery email & connection checks',
             '<p><strong>Cloud Save, Recovery Email &amp; Backups:</strong> under <em>Account</em>, use <strong>Link email</strong> to attach a recovery address (changing it later requires your password). If you forget your password, select <em>I have a linked email</em> to receive a 6-digit code (valid 15 minutes, up to 5 per day), or recover via another device’s code, security questions or Discord. Whenever a cloud save overwrites local progress, the game automatically keeps your <strong>last 5 local backups</strong>.</p>'
             f'<p><strong>Connection &amp; 12-hour version cutoff (v0.3.4):</strong> 12 hours after a new patch reaches your platform, older clients stop uploading cloud saves, trading, joining World Boss or submitting Horde/MVP Rush rankings until updated. Verify both players are on <strong>v0.3.4.1</strong>, re-enter the room code without spaces and make sure antivirus software (such as Avast/Windows Defender) is not blocking the executable or update manifest. For live server status or account recovery, use the developer Discord linked from {link(ITCH, "nearQ’s itch.io page")}.</p>'),
        ],
        fmt='fix',
        og_stem='field',
    )


def finish():
    """Trust pages, then nav / breadcrumbs / related / footer / registries from the page manifest (02 §2.6)."""
    import subprocess
    import sys
    from midgard_trust import build as build_trust
    build_trust()
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'midgard-survivors'], check=True)
    from game_seo import edit as seo_edit  # keep the SEO editor idempotent after register_page adds head markup
    for fp in (ROOT / 'midgard-survivors').rglob('index.html'):
        t = fp.read_text(encoding='utf8')
        n = seo_edit(fp, t)
        if n != t:
            fp.write_text(n, encoding='utf8')


if __name__ == '__main__':
    build()
    finish()
