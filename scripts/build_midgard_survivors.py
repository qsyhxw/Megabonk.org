"""Midgard Survivors guides, updated 2026-12-05 for Patch 0.2.15. No game client hosted."""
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
UPDATED = '5 December 2026'
PATCH = 'Patch 0.2.15'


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
        'Download nearQ’s free Ragnarok Online-inspired survivors-like from itch.io for Windows, Android, Mac or Linux, or play in Safari on iPhone and iPad. Client v0.2.15 features 11 classes, 20 maps, 24 MVPs, 160+ cards, Endless Tower and 4-player co-op.',
        [
            ('download', 'Choose your platform',
             f'<p>{link(ITCH, "Download on nearQ’s itch.io page")} · {link(WEB_PLAY, "Play in browser (iOS Safari / Web)")}</p>'
             f'{downloads}'
             f'<p>Current client version in the update manifest: <strong>{value("midgard-client")}</strong> (recorded {when("midgard-client")}). '
             f'Supported interface languages: English, Español, Português (BR), Русский, Deutsch, 繁體中文, Français and ไทย (switch in Options).</p>'
             f'<p>Seasonal note: the Christmas Update (December 1 to January 6) brings Christmas Prontera, Antonio spawning on every map for Treasure Boxes and his Candy Cane pet, the 39-item Christmas Gacha tab and the Wandering Kafra Sage upgrade.</p>'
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
             '<li>Pick one of the 11 starting classes (Swordsman, Mage, Archer, Thief, Acolyte, Merchant, Ninja, Taekwon, Gunslinger, Doram or Super Novice) and enter Prontera Field.</li>'
             '<li>Move with <strong>WASD</strong>, arrow keys or click-to-move; attacks and skills fire automatically. Pick level-up upgrades with <strong>1, 2, 3</strong> or click.</li>'
             '<li>Use <strong>Q</strong> for equipment, <strong>C</strong> for status, <strong>I</strong> for inventory, <strong>Esc</strong> to pause, <strong>Right-click</strong> to pan the camera and <strong>F</strong> to toggle eligible skills (such as Hammer Fall).</li>'
             '<li>Reach <strong>Base Lv 20</strong> to choose your 2nd job path, survive until the MVP alert and portal, then open the <a href="/midgard-survivors/builds/">Builds &amp; classes guide</a> or <a href="/midgard-survivors/equipment/">Equipment &amp; sets guide</a> before your next run.</li>'
             '</ol>'),
            ('identity', 'Midgard Survivors vs RO Survivors & similar names',
             '<p>Players searching for <em>RO Survivors</em> or <em>Ragnarok Survivors</em> are usually looking for this exact game — nearQ renamed the project to Midgard Survivors in October 2026.</p>'
             + identity_table),
        ],
        fmt='other',
        og_stem='field',
    )

    # 2. NEW: BUILDS & CLASSES (MGS-01 + MGS-09)
    quick_picks = table(['Goal', 'Recommended class & path (v0.2.15)', 'Core skills & weapons', 'Why it works right now'], [
        ['Best all-round bruiser & bossing', 'Paladin (Crusader line)', 'Shield Boomerang EX + Shield Chain EX + Holy Cross EX + Royal Guard Shield', 'v0.2.15 rework buffed Shield Boomerang/Chain and made Holy Cross EX mark boost all shield skills by ×1.5 while scaling off STR, Max HP and DEF.'],
        ['Fastest melee cleave & MVP melt', 'Lord Knight (Spear or 2H Sword)', 'Spear: Spiral Pierce + Gigantic Lance + Peco Peco Ride · Sword: Muramasa + Parrying + Berserk', 'Spear Mastery stacks + Peco Ride reach ×3.06 lance skill damage; Muramasa adds +32% damage, +10% parry and Riposte line cuts every 2 parries.'],
        ['Highest spell multicast clear', 'Professor (Sage line)', 'Double Casting + Hindsight + Earth Spike EX + Heaven’s Drive EX + Dragonology', 'Professor reaches quintuple casts (>300%), uncapped INT double-cast, Dragonology multiplier and doubled Earth Spike / Heaven’s Drive scaling.'],
        ['Single-target MVP & crit burst', 'Assassin Cross or Bow Stalker', 'SinX: EDP + Assassination crit / Soul Destroyer EX · Stalker: Roguemaster’s Bow + Double Strafe EX + Full Strip EX', 'SinX triggers ×3 Assassination crits with shadow leaps; Bow Stalker stacks up to 20 Loot (+30% Double Strafe each) while stripping bosses.'],
        ['Ranged screen clear & traps', 'Sniper or Rebellion', 'Sniper: Sharp Shooting + Falcon Assault EX (Prey) · Rebellion: Tracking/Desperado + Crimson Marker', 'Rebellion’s class multiplier jumped to ×2.5 in v0.2.13 with Crimson Marker blasts; Sniper’s Prey adds up to +120% damage to bosses.'],
        ['Endless farming & +20 gear', 'Whitesmith (Merchant line)', 'Oridecon Research + Forge Break (Hammer Fall EX) + Mammonite EX / Cart Termination', 'Oridecon Research auto-refines gear up to +20 during runs (kept in saved Tower builds) and doubles refine material drops at Lv 5.'],
    ])

    all_classes = table(['Base class', '2nd / Transcendent jobs', 'Primary scaling', 'Signature v0.2.15 build identity'], [
        ['Swordsman', 'Knight → Lord Knight · Crusader → Paladin', 'STR / HP / DEF', 'Lord Knight splits into Spear skills (Spiral Pierce, Spear Mastery) or 2H Sword basic/parry (Muramasa, Berserk, Ignition Break). Paladin stacks DEF/HP for Shield Boomerang/Chain, Holy Cross EX and Grand Cross.'],
        ['Mage', 'Wizard → High Wizard · Sage → Professor', 'INT / Recharge / Area', 'High Wizard pairs Recognized Spell (converts 60–80% recharge into skill damage) with elemental combos (×2.1 reactions). Professor dominates multicast with Dragonology, Hindsight and buffed Earth Spike/Heaven’s Drive.'],
        ['Archer', 'Hunter → Sniper · Bard / Dancer → Clown / Gypsy', 'AGI / DEX / Skill', 'Sniper builds Sharp Shooting (×2.5 strongest target) + Prey falcon stacks (+120%) + re-arming traps. Clown/Gypsy stack Musical Strike notes (+25% per note) and Encore Arrow Vulcan; whips allow off-hand shields.'],
        ['Thief', 'Assassin → Assassin Cross · Rogue → Stalker', 'Crit / STR+INT / Bow', 'Assassin Cross runs EDP lethal-crit Assassination or hybrid STR/INT Soul Destroyer EX. Stalker runs Roguemaster’s Bow Double Strafe EX + Full Strip or Intimidate melee Back Stab/Raid.'],
        ['Acolyte', 'Priest → High Priest · Monk → Champion', 'INT / DEX / Max HP', 'High Priest scales Magnus Exorcismus, Holy Light and Bible of the Fallen Bishop bursts (casts Heal at full HP). Champion scales Asura Strike EX heavily off Max HP + barrier.'],
        ['Merchant', 'Blacksmith → Whitesmith · Alchemist → Creator', 'STR / Zeny / Summons', 'Whitesmith breaks boss Poise longer with Forge Break and auto-refines up to +20 via Oridecon Research. Creator scales Homunculus and plant summons with leftover attack speed.'],
        ['Ninja', 'Kagerou / Oboro', 'HP+Barrier / Fire / Throw', 'Final Strike EX multiplies with Max HP + barrier; Mirror Image EX adds shadow damage to shuriken/kunai/Huuma without FPS loss; Exploding Dragon scales burn power.'],
        ['Gunslinger', 'Rebellion', 'Gun skills / Area / Crit', '×2.5 class multiplier, Crimson Marker detonations (200% per stack up to 5 on bosses), and gun skills aligned with autocast damage.'],
        ['Taekwon', 'Star Gladiator · Soul Linker', 'DEX / Stance / HP', 'Tornado Kick EX and Heel Drop double/triple-cast with fixed Kihop rolls; Union and Soul Linker spirits scale directly with DEX (x1 + 5% per DEX).'],
        ['Doram', 'Spirit Handler', 'STR or INT (higher)', 'Animal skills scale off whichever of STR or INT is higher; 4 class legendaries (Exquisite/Magic Yellow Foxtail, Basic Bunny Charm, Basic Leaf Talisman) enable Picky chains and Catnip Meteor storms.'],
        ['Super Novice', 'No 2nd job (hybrid pool)', 'Flexible / 2-multiplier cap', 'Draws from a broad cross-class skill pool; capped at 2 damage-multiplying skills (same rule as Plagiarism). Pair 2 multipliers with high-hit crit or autocast gear.'],
    ])

    render(
        'builds/',
        'Midgard Survivors Builds & Classes Guide (Patch 0.2.15)',
        'All 11 Midgard Survivors classes, best v0.2.15 build setups for Paladin, Lord Knight, Stalker, Professor, Ninja, Sniper and Super Novice, plus Build Manager and Plagiarism rules.',
        'Pick Paladin (Shield Boomerang/Chain), Lord Knight (Spear or Muramasa 2H), Professor (Hindsight multicast) or Bow Stalker for the smoothest Patch 0.2.15 clears. Use the new Build Manager in Prontera to save full loadouts, set per-2nd-job banishes and test DPS in the Training Ground before entering Hell or Endless Tower.',
        [
            ('choose-class', 'Best builds by goal (Patch 0.2.15)',
             '<p>Major balance reworks landed across patches 0.2.9–0.2.15 — including Paladin’s shield rework, Professor’s quintuple cast, Rebellion’s ×2.5 multiplier and Plagiarism’s 2-multiplier cap — so older guides are outdated. Start with the role that matches your current goal:</p>'
             + quick_picks
             + image('knight', eager=True)),
            ('classes', 'All 11 classes & 2nd job build paths',
             '<p>Reach <strong>Base Lv 20</strong> in a run to advance to your 2nd job, then unlock rebirth into transcendent classes. Every attack skill evolves when paired with its matching passive or trigger.</p>'
             + all_classes),
            ('plagiarism', 'Plagiarism, Super Novice & past-cap scaling rules',
             '<ul>'
             '<li><strong>2-multiplier cap (Plagiarism &amp; Super Novice):</strong> a hero can equip at most <strong>2 copied damage-multiplying skills</strong> from the group: <em>Meltdown, Signum Crucis, Enchant Deadly Poison (EDP), Blessing, Over Thrust, Aura Blade and Double Attack</em> (plus Provoke on Super Novice). Your own class’s native skills do not count against this limit. In the Album, restricted multipliers show an <code>×</code> tag.</li>'
             '<li><strong>Rogue / Stalker bonus:</strong> copied <em>attack</em> skills deal double damage on Rogue and Stalker, and Preserve also casts your every-class copied skill.</li>'
             '<li><strong>Levelling past skill caps (v0.2.13+):</strong> attack skills gain <strong>twice as much damage per level past their cap</strong> (for example +10% instead of +5%), while buffs, passives and debuffs grow slightly slower (+4.75%). Prioritize pushing your main damage skill past cap in long Endless runs.</li>'
             '<li><strong>Skill damage formula (v0.2.11+):</strong> skill damage counts 100% up to +100%, and 50% beyond +100% — making early skill-damage cards and gear far stronger than before.</li>'
             '</ul>'),
            ('build-manager', 'Build Manager, per-path Banishes & Training Ground',
             '<ol>'
             '<li><strong>Open Build Manager:</strong> click <em>Builds</em> in Prontera, on the character sheet or on the Preparation screen. Your saved builds sit at the top for one-click swapping; gear, Album cards, Klaws’s table, pet, Plagiarism, pacts, banishes and priority are managed in one window.</li>'
             '<li><strong>Set Upgrade Priority per 2nd job:</strong> classes with two 2nd-job paths now have separate tabs in <em>Upgrade priority</em> and <em>Banishes and favourites</em>. Use the 3-state banish toggle (off / blue = banish at cap / red = banish from start) and turn on <em>Auto job change</em> with <em>Pick at random</em> to switch jobs seamlessly at Base Lv 20.</li>'
             '<li><strong>Benchmark in the Training Ground:</strong> use <em>+10</em> / <em>+100</em> levels and the new <em>Lab</em> (skill levels, altars, Marks of Hel, Valkyrie Feathers) to test against the MVP dummy with Poise set to <em>breaks</em> or <em>infinite</em>. Save up to 20 named DPS reports in <em>History</em> to compare two weapons or sets objectively.</li>'
             '<li><strong>Share your build:</strong> click <em>Export build</em> on the end screen or in <em>Album &gt; History</em> to generate a shareable link or PDF on midgardsurvivors.com/build/.</li>'
             '</ol>'
             + image('priest')),
            ('tier-note', 'Why there is no fixed S/A/B tier list yet',
             '<p>Because Patches 0.2.8 through 0.2.15 reworked core formulas almost every week (Paladin, Lord Knight, Assassin Cross, Stalker, Professor, Rebellion, Whitesmith, Doram and elemental combos), fixed S/A/B rankings go stale within days. Instead, compare live clear performance by checking the in-game <strong>2nd-job rankings</strong> in Prontera (each of the 18 jobs has its own solo and Tower leaderboard) and testing candidate setups in the Training Ground DPS History.</p>'
             '<p>Next step: pair your class with the right map set in the <a href="/midgard-survivors/equipment/">Equipment &amp; legendary sets guide</a>, then take your saved Lv 80+ build into the <a href="/midgard-survivors/endless-tower/">Endless Tower</a>.</p>'),
        ],
        fmt='entry',
        og_stem='knight',
    )

    # 3. EQUIPMENT & PROGRESSION (UPDATE, TDK/H1/canonical preserved)
    sets_table = table(['Legendary set', 'Maps where it drops (boss & elite chests)', 'Key synergy (v0.2.15)'], [
        ['Aegis of the Valkyries', 'Prontera Field, Cursed Abbey', 'Dodging/blocking charges a holy wave (10× basic attack + 3s Poise; ×2 with 4 pc).'],
        ['Diabolus: Venom', 'Prontera Culvert, Cursed Abbey', '+40% / +60% poison damage; spreads half poison stacks to 2–4 nearby enemies on death.'],
        ['Odin’s Grace', 'Payon Forest, Ice Cave', 'Defensive/grace scaling for early-to-mid progression runs.'],
        ['Vampire Blood', 'Payon Cave, Nameless Island', 'Sustain and lifesteal-oriented survival set.'],
        ['Paracelsus’s Lab', 'Byalan Island, Bio Laboratory', 'Alchemist/Creator and utility-focused progression set.'],
        ['Diabolus: Arcane', 'Turtle Island, Niflheim', 'Caster and magic-damage progression set.'],
        ['Thor’s Wrath', 'Turtle Island, Mjolnir Dead Pit', 'Poise-break scaling; 4 pc drops Thor’s Storm bolts (+20% per bolt up to ×3) on stunned bosses.'],
        ['Flame Rings', 'Pyramid, Nameless Island', 'Separate proc-damage multiplier (×1.4 at 2 pc, ×1.8 at 4 pc) plus proc rate and attack speed.'],
        ['Treasures of the Gods', 'Ant Hell, Thor Volcano', '+20% damage/area plus +10% area per +100% pickup radius (pairs with Sleipnir & Greed).'],
        ['Valkyrie', 'Orc Village, Thanatos Tower', 'High-tier general combat set (Valkyrian Armor buffed to DEF 8, +30 at +10).'],
        ['Flames of Ifrit', 'Orc Dungeon, Thor Volcano', 'Every 10 Heat on a burning boss bursts for 3s (6s at 4 pc) of burn damage.'],
        ['Bloody Oath', 'Orc Dungeon, Glast Heim', 'Bleed and aggressive melee-focused set.'],
        ['Bradium', 'Mjolnir Dead Pit, Juperos', 'Heavy physical / defensive set.'],
        ['Tears of Freya', 'Clock Tower, Rachel Sanctuary', 'Magic and caster utility set.'],
        ['Dream of Morpheus', 'Clock Tower, Toy Factory', '+20% (+30% at 4 pc) damage, now also active on bosses/elites at ≥50% Poise bar.'],
    ])

    altair_table = table(['System / NPC', 'Exact cost or rule (v0.2.15)', 'Best practice'], [
        ['Altair — Star Transfer', 'Zeny only: Rare 5M · Epic 15M · Legendary 40M (same slot)', 'Move a god-roll Star Potential (rank + lines) from an outdated piece onto a newly dropped endgame base; the donor piece loses its Star Potential.'],
        ['Altair — Auto-reroll', 'Base Star Crumbs + 3 Star Crumbs per locked line', 'Use «Per line (optional)» to target specific stats in lines 1–3; leave Line 1 as «Any» on Legendary gear because it always rolls at piece quality.'],
        ['Altair — Doram Souls', '10 Legendary Coins per soul', 'Buy the 4 Doram legendary souls directly instead of waiting on random drops.'],
        ['Bonus Map (every 2h UTC)', '+25% Zeny · +25% drop chance · +0.2% legendaries (boss chest 0.75%→0.95%)', 'Rotates through all 23 maps without repeating; click the bottom-left sign on map select. Does not apply inside Endless Tower.'],
        ['Refining (Oridecon / Elunium)', 'Can fail past safe limits; Whitesmith Oridecon Research reaches +20 in-run', 'Use Whitesmith’s Oridecon Research to auto-refine gear up to +20 without breaking during runs (stays +20 in saved Tower builds; storage copy returns to +10).'],
    ])

    render(
        'equipment/',
        'Midgard Survivors Equipment & Between-Run Progression',
        'Follow the reported gear-selection route, distinguish in-run skills from retained equipment, and check refining before spending materials.',
        'Open the Builds button in Prontera (or Gear on character select) to equip kept items, cards, pets and dishes in one window. Farm specific legendary sets on their two assigned maps during the 2-hour Bonus Map window, then use Altair to transfer or auto-reroll Star Potential.',
        [
            ('equip', 'How to equip gear & use Build Manager',
             '<p>Looking for class skill setups instead? Jump straight to the <a href="/midgard-survivors/builds/">Builds &amp; classes guide</a>.</p>'
             '<ol>'
             '<li>Finish a run and pick the items you want to keep on the end screen.</li>'
             '<li>In Prontera, on the character sheet or on the Preparation screen, click <strong>Builds</strong> to open the <strong>Build Manager</strong> (or open <em>Gear</em> at the bottom of character selection).</li>'
             '<li>Click any slot around your hero on the left, then filter and click a storage item on the right to equip it. Slots, Trait, Refine, Grade and Star Potential tabs jump straight to the matching NPC.</li>'
             '<li>Inside a run, press <strong>Q</strong> to inspect equipped gear (and traits on phones) or <strong>I</strong> for inventory.</li>'
             '</ol>'
             '<p>Storage tip: pieces with Star Potential, Eternal Cards or Abstract slots ask for confirmation before selling, and duplicate unrefined legendaries/uniques can be cleared in one click with <em>Sell all N</em>.</p>'
             + image('tower', eager=True)),
            ('sets', 'All 15 legendary sets & where each drops',
             '<p>Each map’s boss, elite and Satan Morroc chests drop its 1–2 assigned sets (plus your class weapons and skill legendaries). Finishing Endless at <strong>40:00</strong> guarantees one piece from that map’s sets, prioritizing pieces missing from your storage. Endless Tower, Tower of Hel and Festival can drop any set.</p>'
             + sets_table),
            ('retained', 'Altair Star Potential, Bonus Map & between-run upgrades',
             '<p>Between runs in Prontera, separate four decisions so you never waste Zeny or Star Crumbs: <strong>Kafra/Sage permanent upgrades</strong> (including Wandering Kafra and Root of Life), <strong>Altair Star Potential</strong>, <strong>chef dishes &amp; pets</strong> (Immortal Stew for max HP scaling; Antonio pet for +20% Zeny and +15% card chance), and <strong>Refining</strong>.</p>'
             + altair_table),
            ('refining', 'Cards, autocast multipliers & refining rules',
             '<ul>'
             '<li><strong>Autocast cards when you already own the skill (v0.2.11+):</strong> damage-skill cards no longer cast a duplicate weak copy — they multiply your own skill by a fixed <code>×(1 + 6 × card chance)</code>. For example, Valkyrie Reginleif Card (6%) gives ×1.36 to Magnus Exorcismus, and Vagabond Wolf Card (10%) gives ×1.60 to Blitz Beat.</li>'
             '<li><strong>Utility cards still autocast:</strong> Mastering Card, Vitata Card (Heal), Solider Card (Kyrie Eleison) and Banshee Card (Stone Curse) continue casting even if you know the skill.</li>'
             '<li><strong>Key card slot &amp; stat changes (v0.2.9–0.2.13):</strong> Moonlight Flower Card moved to <strong>Shoes</strong> (+8% skill damage, +5% double cast, +10% move speed); Mistress Card (Head) gives +20% skill damage and −20% recharge; Orc Lord Card (Armor) adds −10% recharge.</li>'
             '<li><strong>Two-handed bonus &amp; slots:</strong> two-handed weapons (including Katars, Huumas and Infiltrator) gain +50% to their bonuses, refine and Star Potential lines. Taekwon Fists start with 2 card slots; Abstract opens additional slots (including on Sword Wings and equipped Souls).</li>'
             '<li><strong>Refining with Oridecon &amp; Elunium:</strong> refining can fail, so check the displayed risk before pushing expensive bases — or farm high-refine Tower snapshots with a Whitesmith’s Oridecon Research.</li>'
             '</ul>'),
        ],
        fmt='entry',
        og_stem='tower',
    )

    # 4. NEW: ENDLESS TOWER & ENDGAME (MGS-03)
    tower_compare = table(['Mode', 'How to enter', 'Save & record rules (v0.2.15)', 'Unique rewards & scaling'], [
        ['Endless Mode (40:00)', 'Select any of the 20 maps and survive to 40:00', 'Beating Satan Morroc I saves your build immediately; lives lost to Morroc II+ do not reduce your saved lives.', 'Guaranteed missing piece from that map’s legendary set at 40:00; Morroc II+ drops 5×N Oridecon/Elunium, N Star Crumbs and 5% Poring Coin.'],
        ['Endless Tower', 'Meet the Hell unlock goal and click the Tower pin in Prontera; requires a saved Lv 80+ build', 'Mid-climb progress auto-saves per floor (resume via Saved game without spending another build). Records save every 10 floors. Not saved mid-MVP or in co-op.', 'Exclusive Tower-only gear and Wings; floor count feeds your 2nd-job weekly ranking.'],
        ['Tower of Hel', 'Endgame challenge tier with rotating Hel rules (Niflheim fog, ambushes, Marks of Hel)', 'Same mid-climb auto-save & 10-floor record protection. Each Hel floor counts as 100 + 5 × floor in weekly job rankings.', 'High-tier ranking prestige and Weekly Hel Champion title (+5% drop chance).'],
        ['World Boss & Festival', 'Enter with any saved Lv 80+ build (keep your best ones in the Locked tab)', 'Builds enter with their own saved pacts, dishes and pet. Community shares one live boss HP bar.', 'Weekly chest scales past Lv 10 (×21) with every community kill; World Boss Champion grants +10% drop chance.'],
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
        'To enter Endless Tower, finish a normal run at Lv 80+ to save a build, meet the Hell difficulty unlock requirement and click the Tower pin in Prontera. Lock your best builds in the «Locked» tab so you do not spend your World Boss build by mistake, and rely on floor auto-saves to resume climbs after a break.',
        [
            ('enter', 'How to unlock and enter Endless Tower',
             '<ol>'
             '<li><strong>Save a Lv 80+ build:</strong> since Patch 0.2.9, every normal run finished at <strong>Base Lv 80 or higher</strong> automatically saves its build (the end screen shows <em>Build saved</em>), even before Endless Tower is open.</li>'
             '<li><strong>Unlock the Tower pin:</strong> reaching the <strong>Hell difficulty</strong> unlock milestone lets you press the Endless Tower pin to open the mode (simply owning saved builds no longer unlocks it on its own).</li>'
             '<li><strong>Manage «To spend» vs «Locked» builds:</strong> Endless Tower and Tower of Hel consume a saved build when you start a climb. Move your strongest World Boss or Festival builds into the <strong>Locked</strong> tab inside <em>Manage builds</em> so you never spend them accidentally.</li>'
             '<li><strong>Resume safely:</strong> if the game closes mid-climb, click <strong>Saved game</strong> to continue from the start of that floor with your exact gear, lives, Lucile’s blessings and Hel rules without spending another build (not available mid-MVP or in co-op).</li>'
             '</ol>'
             + image('whitesmith', eager=True)),
            ('modes', 'Endless Tower vs Tower of Hel vs World Boss',
             '<p>Endgame revolves around running regular maps to farm specific <a href="/midgard-survivors/equipment/#sets">legendary sets</a> and save strong Lv 80+ builds, then spending those builds in the Towers or competing in the weekly World Boss.</p>'
             + tower_compare),
            ('morroc', 'End of Endless: Satan Morroc II, III & Endless continuation',
             '<p>Defeating the first Satan Morroc at 40:00 immediately snapshots your build (preserving the lives you had left). You then get three choices: challenge <strong>Morroc II</strong>, select <strong>Keep going in Endless</strong> (no time limit and no more Morroc; your record locks at the moment you choose), or end the run.</p>'
             + morroc_table),
            ('oaths', 'Hell Oaths (40 points), Niflheim fog & weekly drop titles',
             '<ul>'
             '<li><strong>Oaths cap at 40 points:</strong> the <em>Open Wounds</em> oath (Rank I: 1 pt, −20% healing; Rank II: 3 pts, −35% healing) stacks with <em>Cursed Blood</em>, cutting total healing to 40% / 32.5%.</li>'
             '<li><strong>Niflheim fog (Hell 14 &amp; Hel fog rule):</strong> stepping outside Yggdrasil’s light deals 5% max HP/s scaling by +2.5%/s up to 20%/s, reduces your damage by 30% and halves healing. Stay inside the light circle during boss phases.</li>'
             '<li><strong>Weekly champion drop bonuses (stack up to +20%):</strong> every Monday at <strong>00:15 UTC</strong>, the #1 solo climber of each of the 18 second jobs (plus Super Novice) earns a job champion title (+5% drop chance total, does not stack across multiple job titles). Pair it with <em>Weekly Hel Champion</em> (+5%) and <em>World Boss Champion</em> (+10%) for up to <strong>+20% drop chance</strong>.</li>'
             '</ul>'
             '<p>Need a stronger climb build? Check the <a href="/midgard-survivors/builds/">Patch 0.2.15 class builds</a> or farm your missing set during the <a href="/midgard-survivors/equipment/#retained">2-hour Bonus Map</a>.</p>'),
        ],
        fmt='entry',
        og_stem='whitesmith',
    )

    # 5. ANDROID & IOS (UPDATE, TDK/H1/canonical preserved)
    android_symptoms = table(['What happens', 'Next action'], [
        ['The game launches normally', 'Keep the working renderer (Vulkan gives the best graphics and performance on most phones).'],
        ['Vulkan opens to a black screen or closes immediately', 'Install the OpenGL APK directly over the existing installation — your progress is kept.'],
        ['Android refuses to install the APK', 'Check free storage (~610 MB+), confirm the file came from nearQ’s itch.io page and enable install from unknown sources for your browser/file manager.'],
        ['Storage taps equip/sell by mistake or feel sticky', 'Update to Patch 0.2.15 — it fixed phone tap/scroll sensitivity and added a single-view mobile Build Manager.'],
        ['Playing on iPhone or iPad', 'Do not search for an IPA/APK. Open midgardsurvivors.com/play/ in Safari — the official browser version now runs C++ combat.'],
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
             '<li>Confirm you downloaded <code>MidgardSurvivors_vulkan.apk</code> from nearQ’s itch.io listing and check the current client version (v0.2.15).</li>'
             '<li>Close the game completely without uninstalling it.</li>'
             '<li>Download <code>MidgardSurvivors_opengl.apk</code> and install it <strong>over</strong> the existing app so Android keeps your local save directory.</li>'
             '<li>Launch the game and check whether Prontera and the controls load cleanly.</li>'
             '</ol>'
             '<p>Mobile data &amp; controls: since v0.2.9 the Android client no longer re-downloads news every 3 minutes, saving mobile data, and the free joystick scales from <strong>80% to 220%</strong> in Options. Patch 0.2.15 also added larger touch cells and single-view Build Manager / Training Ground screens on phones.</p>'),
            ('progress', 'Keep progress & avoid cloud-save version warnings',
             '<p>Installing OpenGL over Vulkan preserves local progress. Avoid uninstalling a working copy unless you have already signed into a <strong>Cloud Save account</strong> (see the <a href="/midgard-survivors/co-op/#save">Co-op &amp; cloud save guide</a> for backup recovery).</p>'
             '<p><strong>Important for older APKs:</strong> do not open a newer cloud save on an outdated 0.2.4 or 0.2.7 Android install — update to v0.2.15 first so your profile is not misread by older save checks.</p>'),
            ('ios', 'iPhone and iPad browser version',
             f'<p>iOS users can play directly in Safari at {link(WEB_PLAY, "midgardsurvivors.com/play/")}. Patch 0.2.14 brought native C++ combat to the iOS/iPad browser build (2.3×–2.8× faster per hit) and fixed login/run-start memory reloads, including Christmas Prontera.</p>'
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
             '<p>Small client patches (such as 0.2.11 → 0.2.15) are published in the update manifest, while major base builds require downloading the fresh Mac ZIP from itch.io (the itch.io listing notes that Mac does not always self-update across full base versions). Keep your existing save or turn on <a href="/midgard-survivors/co-op/#save">Cloud Save</a> before replacing the app bundle.</p>'
             '<p>If the game crashes after opening, include your macOS version, Intel vs Apple Silicon chip, selected renderer (OpenGL/Metal) and client version when reporting on the developer’s Discord.</p>'),
        ],
        fmt='fix',
        og_stem='field',
    )

    # 7. CO-OP & CLOUD SAVES (UPDATE, TDK/H1/canonical preserved)
    coop_table = table(['Feature', 'Current v0.2.15 behavior', 'Key detail to know'], [
        ['Online co-op party', 'Up to 4 players via room code, Prontera right-click invite or Quick Party Search', 'Each player needs the same client version.'],
        ['Co-op EXP & loot (v0.2.9+)', '4-player EXP increased from 10% to 36% per monster; fused monsters pay full Zeny/cards/ores/boxes to every player', 'Playing in a 4-player party no longer cripples late-game levels or loot compared to solo.'],
        ['Prontera Online channels', 'Up to 18 players per channel with chat, whispers, trading and /played command', 'Trading requires both players to be on the exact same patch version and an unblocked account.'],
        ['Prontera Chat Rooms (v0.2.13+)', 'Create Chat, Trade or Looking for party rooms (2–18 seats, optional password)', 'In Looking for party rooms, the host can invite everyone at once; moving or changing channels leaves the room.'],
        ['Cloud Save & Backups', 'Account cloud sync + last 5 local backups kept automatically before overwrite', 'Restore any of the last 5 backups outside a run; forgot-password supports device code, security questions or Discord.'],
    ])
    render(
        'co-op/',
        'Midgard Survivors Co-op — Rooms, Codes & Accounts',
        'Join friends in nearQ’s Midgard Survivors using Prontera parties or room codes, with account and cross-save limits explained.',
        'Midgard Survivors supports 4-player online co-op via room codes, Prontera right-click invites, Looking-for-party chat rooms or Quick Party Search. Since Patch 0.2.9–0.2.13, co-op EXP and loot scale far better for full parties, Prontera channels hold 18 players, and Cloud Save accounts include 5 automatic local backups.',
        [
            ('join', 'Join friends & use Prontera chat rooms',
             '<ol>'
             '<li>Confirm every player is on the same patch version (currently <strong>v0.2.15</strong>; restart the client if an update banner appears).</li>'
             '<li>To play with friends directly, open a room and share its <strong>room code</strong>, or right-click a player in Prontera Online to send a party invite.</li>'
             '<li>To find teammates, use <strong>Quick Party Search</strong> or click the chat’s <strong>Room</strong> button in Prontera to open a 2–18 seat <em>Looking for party</em>, <em>Trade</em> or <em>Chat</em> room (hosts can invite everyone in an LFG room at once).</li>'
             '<li>Check the party member list and confirm everyone’s build/class before launching the map.</li>'
             '</ol>'
             + coop_table
             + image('field', eager=True)),
            ('account', 'Prontera online, trading & co-op rewards',
             '<p>You can play locally without an account and rename your character at character selection, while a Cloud Save account unlocks cross-device sync, online rankings and trading.</p>'
             '<ul>'
             '<li><strong>Co-op rewards:</strong> fused monsters (the combined waves in heavy fights) drop full Zeny, boxes, cards, ores and coins for every hero as if playing solo; 4-player EXP is 36% per monster instead of the old 10%.</li>'
             '<li><strong>Trading rules:</strong> only duplicate Gacha cosmetics (spares) and eligible items can be traded, both players must run the same game version, and blocked accounts cannot trade.</li>'
             '<li><strong>MVP arena &amp; host fixes (v0.2.14):</strong> an AFK teammate standing on an arena exit no longer blocks the party, and host handovers no longer lock guest max HP.</li>'
             '</ul>'),
            ('save', 'Cloud save, backups & connection checks',
             '<p><strong>Cloud Save &amp; Backups:</strong> you can change your password or security questions from inside the client. Whenever a cloud save overwrites local progress, the game automatically keeps your <strong>last 5 local backups</strong> so you can roll back outside a run. If you lose access to your account, click <em>Forgot your password?</em> to recover via another device’s code, security questions or the official Discord.</p>'
             f'<p><strong>Connection troubleshooting:</strong> verify both players are on v0.2.15, re-enter the room code without spaces and make sure antivirus software (such as Avast/Windows Defender) is not blocking the executable or update manifest. For live server status or account recovery, use the developer Discord linked from {link(ITCH, "nearQ’s itch.io page")}.</p>'),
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
