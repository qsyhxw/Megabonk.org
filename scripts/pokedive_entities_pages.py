"""PokéDive single-entity deep guides (Arceus, Garchomp, Deoxys).

Imported by scripts/pokedive_theme.py. Single source of truth:
- data/pokedive-entities.json (official Wiki base stats & spawn floors, verified 2026-12-30)
- data/pokedive-endgame.json (Arceus 9 Plates, Deoxys 4 Formes, raid timers & rewards)
- data/pokedive-moves.json (mastery evolution chains, basic attacks & ultimates)
"""
from html import escape


def action_strip(links, aria_label='Next actions and interactive filters'):
    items = ''.join(f'<a href="{href}">{label}</a>' for href, label in links)
    return f'<nav class="pd-action-strip" aria-label="{escape(aria_label, quote=True)}">{items}</nav>'


def loadout_card(title, pill, slots, summary_html, strip_links):
    slot_html = ''.join(
        f'<div class="pd-slot">'
        f'<img class="{"px-art" if px else ""}" src="{img}" width="40" height="40" loading="eager" alt="{escape(alt, quote=True)}">'
        f'<div><div class="pd-slot-k">{escape(k)}</div>'
        f'<div class="pd-slot-v">{escape(v)}</div>'
        f'<div class="pd-slot-n">{escape(n)}</div></div></div>'
        for img, px, alt, k, v, n in slots
    )
    return (
        f'<section class="pd-loadout" aria-label="{escape(title, quote=True)}">'
        f'<div class="pd-loadout-head"><span class="pd-loadout-title">{escape(title)}</span>'
        f'<span class="pd-loadout-pill">{escape(pill)}</span></div>'
        f'<div class="pd-loadout-grid">{slot_html}</div>'
        f'<p class="pd-loadout-summary">{summary_html}</p>'
        f'{action_strip(strip_links, "Next build actions")}'
        f'</section>'
    )


def _move_row(moves_by_slug, slug, role_note, extra_type=False):
    m = moves_by_slug[slug]
    icon = f'<img src="/assets/pokedive/moves/{escape(slug)}.svg" width="32" height="32" loading="lazy" alt="{escape(m["name"])} move icon">'
    cell0 = f'<div class="pd-move-cell">{icon}<strong>{escape(m["name"])}</strong></div>'
    if extra_type:
        evo = f'{escape(m["type"])} · +{escape(m["plus_bonus"])} → <strong>{escape(m["mastered"])}</strong>'
        st = f'{escape(m["shape"])} · {escape(m["status"]) if m["status"] != "None" else escape(m["damage"])}'
        return [cell0, evo, st, role_note]
    evo = f'Special (Mastery → <strong>{escape(m["mastered"])}</strong>)'
    shape_cd = f'{escape(m["shape"])} · {escape(m["cooldown"])}'
    st = escape(m['status']) if m['status'] != 'None' else ('Stun-immune' if m['shape'] == 'Shield' else 'None')
    return [cell0, evo, shape_cd, st, role_note]


def build_arceus(ctx):
    table = ctx['table']
    ext = ctx['ext']
    page_shell = ctx['page_shell']
    BYLINE = ctx['BYLINE']
    ARCEUS_PLATES = ctx['ARCEUS_PLATES']
    MOVES_BY_SLUG = ctx['MOVES_BY_SLUG']
    GAME_URL = ctx['GAME_URL']
    DISCORD_URL = ctx['DISCORD_URL']

    title = 'PokeDive Arceus Raid, 9 Plates, Azure Flute & Build'
    desc = 'Unlock the 10-player PokéDive Arceus Raid with all 9 route Plates and Azure Flute: phase swaps, 120 stats, Judgment moves, Bottle Caps and shiny rerolls.'
    h1 = 'PokeDive Arceus raid, 9 Plates & best build'

    loadout = loadout_card(
        'Arceus Raid & Endgame Loadout (#493)',
        '1–10 Players · Lv 50 · 10 Min',
        [
            ('/assets/pokedive/pokemon/arceus-40.webp', True, 'Arceus sprite in PokéDive', 'Unlock Key', 'Azure Flute (9 Plates)', 'Clear Floor 25 on all 9 routes'),
            ('/assets/pokedive/moves/judgment-normal.svg', False, 'Judgment move icon in PokéDive', 'Core Special 1', 'Judgment', 'Aimed burst · Pairs with Swift'),
            ('/assets/pokedive/moves/hyper-voice.svg', False, 'Hyper Voice move icon in PokéDive', 'Core Special 2', 'Hyper Voice / Protect', 'AoE clear or stun-proof shield'),
            ('/assets/pokedive/biomes/ruins-160.webp', True, 'Forgotten Ruins Stone Plate biome tile', '65/35 Offense', '120.0 Blend · 120 Def', 'Awakens Lv 20 & Lv 40; Bottle Caps'),
        ],
        '<strong>Unlock summary:</strong> Beat each of the 9 route guardians once to collect all 9 Plates, craft the <strong>Azure Flute</strong>, and enter the Hall of Origin from your Town Pillar (no bag items, no Escape Rope). Once recruited, spend Coliseum or Raid <strong>Bottle Caps</strong> to push chosen IVs straight to 31. '
        '<a href="/pokedive/best-pokemon/?preset=arceus#calculator">Calculate Arceus 65/35 damage with Dojo &amp; buffs →</a>',
        [
            ('/pokedive/best-pokemon/?preset=arceus#calculator', 'Open Arceus 65/35 Calculator'),
            ('/pokedive/moves/?type=Normal', 'Filter Normal Mastery Moves'),
            ('/pokedive/best-pokemon/?type=Fighting', 'Fighting Counters for Arceus'),
            ('/pokedive/routes/#biomes', 'All 9 Route Plate Maps'),
            ('/pokedive/raids-multiplayer/#coliseum', 'Farm Coliseum Bottle Caps'),
            ('/pokedive/shinies/#odds', 'Shiny Reroll & Odds Math'),
        ],
    )

    plates_rows = [
        [
            f'<strong>{escape(p["route"])}</strong>',
            f'<strong>{escape(p["plate"])}</strong>',
            escape(p['type']),
            f'<a href="/pokedive/best-pokemon/?route={p["route"].replace(" ", "+")}#apex-roster">Filter {escape(p["route"])} Apex →</a>',
        ]
        for p in ARCEUS_PLATES
    ]

    move_rows = [
        [
            '<div class="pd-move-cell"><img src="/assets/pokedive/moves/swift.svg" width="32" height="32" loading="lazy" alt="Swift basic attack icon"><strong>Swift</strong></div>',
            'Basic (Auto-fire)', 'Shot · No wait', 'Paralyzed (Primer)',
            'Auto-tracks nearest foe and primes Paralyzed with zero cooldown.',
        ],
        [
            '<div class="pd-move-cell"><img src="/assets/pokedive/moves/judgment-normal.svg" width="32" height="32" loading="lazy" alt="Judgment special move icon"><strong>Judgment</strong></div>',
            'Special (Signature)', 'Explosion · Aimed', 'Type burst',
            'Primary aimed boss-melting burst; lock this into Slot 1 on every Arceus build.',
        ],
        _move_row(MOVES_BY_SLUG, 'hyper-voice', '360° crowd-clear wave; ideal Slot 2 for fast floor farming and swarm waves.'),
        _move_row(MOVES_BY_SLUG, 'body-slam', 'Secondary paralysis burst if your co-op team runs Electric/Ground finishers.'),
        _move_row(MOVES_BY_SLUG, 'protect', 'Best Slot 2 for deep Floor 75+ pushes and Master Coliseum One-Life survival.'),
        _move_row(MOVES_BY_SLUG, 'quick-attack', 'High-speed dash for Haunted Mansion speedruns and dodging Floor 100 beams.'),
    ]

    stats_table = table(
        ['Stat', 'Base Value', 'PokéDive Combat Meaning'],
        [
            ['<strong>HP</strong>', '120', 'Top-tier survivability; scales up to +32% from Makuhita Dojo (8 sessions).'],
            ['<strong>Attack / Sp. Atk</strong>', '120 / 120', '<strong>65/35 Damage Blend = 120.0</strong> (zero wasted split stats).'],
            ['<strong>Defense / Sp. Def</strong>', '120 / 120', '<strong>Avg Defense = 120.0</strong>; takes lower damage across every biome hazard.'],
            ['<strong>Speed</strong>', '120', 'Fast movement speed for kiting Deep Layer hazards and raid telegraphs.'],
            ['<strong>Ultimate</strong>', 'Total Giga Impact', 'Full-arena Normal wipe charged by sustained damage; no immunities block it.'],
            ['<strong>Weak / Resists</strong>', 'Weak: Fighting · Resists: Ghost', 'Only one weakness in base Normal form; Fighting hits hard in base phase.'],
        ],
        'Arceus exact base stats in PokéDive'
    )

    phase_table = table(
        ['Raid Stage', 'What Arceus Does', 'Party Counterplay (1–10 Players)'],
        [
            ['<strong>Lobby Prep</strong>', 'Fixed Lv 50 scaling · 10-minute Final Judgment clock · No bag items or Escape Rope', 'Bring mixed attacker types (Fighting for base Normal phase + Ground/Fire/Ice/Electric coverage for Plate swaps) and at least one shield or heal move.'],
            ['<strong>Opening Phase</strong>', 'Starts in Normal typing; wide aimed telegraphs and room sweeps', 'Open with Fighting carries (Infernape, Great Tusk, Annihilape) and stack <a href="/pokedive/moves/?status=Exposed">Exposed</a> or <a href="/pokedive/moves/?status=Paralyzed">Paralyzed</a> Primers.'],
            ['<strong>Plate Swaps (×3)</strong>', 'Swaps its Plate — and both its elemental type and Judgment type — three times before timeout', 'Read the new Plate color immediately; because <a href="/pokedive/best-pokemon/#no-immunities">PokéDive removes type immunities</a>, everyone keeps dealing damage while the newly super-effective teammates dump Ultimates.'],
            ['<strong>Final Judgment Sprint</strong>', 'Timer pressure escalates; fainted teammates cost DPS uptime', 'Prioritize reviving fallen allies immediately, save dash/dodge i-frames for Judgment bursts, and chain Ultimates inside the last 2 minutes.'],
        ],
        'Arceus 10-player Hall of Origin raid phase breakdown'
    )

    shiny_table = table(
        ['Post-Raid Upgrade', 'Exact Mechanic', 'Best Farming Loop'],
        [
            ['<strong>Recruitment</strong>', 'Arceus joins your haven after clearing Hall of Origin (cannot spawn lost, cannot hatch, not in Poké Balls)', 'Clear Hall of Origin once via Town Pillar after crafting the Azure Flute.'],
            ['<strong>Bottle Caps (IV → 31)</strong>', 'Raises any chosen IV of your Arceus directly to <strong>31</strong>', 'Clear <a href="/pokedive/raids-multiplayer/#coliseum">Gold Coliseum</a> (1 Cap/win) or Master Coliseum (2 Caps/win + 1 per Endless act), plus Raid drops.'],
            ['<strong>Shiny Reroll</strong>', '<strong>1% base chance + 5% pity step per roll</strong> using Raid Coins', 'Keeps all existing IVs and Makuhita Dojo training sessions intact — never wait to train before rerolling.'],
            ['<strong>Makuhita Dojo &amp; IV Forge</strong>', '+32% HP/Damage (8 sessions at Dojo Lv 3) + Standard/Deep IV Forge', 'Combine <a href="/pokedive/haven/#prep">Bond Feast</a> (Café Lv 3, 2× Forge Charge) with 120-charge runs to cap non-Bottle-Cap stats.'],
        ],
        'Arceus post-raid IV Bottle Caps and shiny reroll rules'
    )

    sections = [
        ('plates', 'All 9 Arceus Plates & Azure Flute unlock checklist',
         '<p>Arceus never spawns as a lost Pokémon, never hatches in Chansey Day Care, and never drops from Poké Balls. '
         'To unlock the Hall of Origin at your Town Pillar, defeat the Floor 25 route guardian on all 9 biomes once to collect all 9 Plates and craft the <strong>Azure Flute</strong>:</p>'
         + table(['Route (Floor 25+ Guardian)', 'Arceus Plate', 'Elemental Type', 'Best Counters'], plates_rows, 'All 9 Arceus Plates by route')
         + '<p class="notice"><strong>Fastest Plate route order:</strong> Start with Mossy Woods (Meadow Plate) using Fire, then take Swampert or Garchomp through Golden Canyon, Forgotten Ruins and Ember Crater so your haven Quarry unlocks Makuhita Dojo Lv 2–3 before you tackle Frost Grotto, Sunken Reef and Storm Plant.</p>'),

        ('raid-phases', 'Hall of Origin 10-player raid strategy (3 Plate swaps)',
         '<p>Every player enters at <strong>fixed Lv 50</strong> with a <strong>10-minute timer</strong>, zero bag items and no Escape Rope. Coordinate 5–10 players through the '
         f'{ext(DISCORD_URL, "official PokéDive Discord")} or share a 6-character party code from your haven:</p>'
         + phase_table),

        ('build-moves', 'Arceus base stats, Judgment moveset & best held items',
         '<p>Arceus does not evolve — instead it <strong>awakens automatically at Lv 20 and Lv 40</strong> inside every expedition, amplifying its 120-across-the-board stat line. Because all PokéDive attacks use the 65/35 Attack/Sp. Atk blend, Arceus’s 120/120 split produces an exact <strong>120.0 base damage blend</strong> alongside <strong>120.0 average defense</strong>:</p>'
         + stats_table
         + table(['Move', 'Slot & Evolution', 'Shape / Cooldown', 'Status', 'Role in Arceus Builds'], move_rows, 'Arceus complete moveset in PokéDive')
         + '<p><strong>Recommended expedition build:</strong> Run <strong>Judgment + Hyper Voice</strong> (farm/co-op) or <strong>Judgment + Protect</strong> (Floor 75+ Deep Layers &amp; Master Coliseum). Prioritize <strong>Protein</strong> (+15% damage), <strong>Focus Band</strong> (20% faster move recharge), <strong>Cell Battery</strong> (+20% special move damage, Unown Library Lv 2), <strong>Big Root</strong> (1% leech, Library Lv 1) and <strong>Safety Goggles</strong> (first hit per floor deals 0 damage, Library Lv 4). Compare combinations in the <a href="/pokedive/best-pokemon/?preset=arceus#calculator">65/35 Build Calculator</a> or browse all <a href="/pokedive/moves/?type=Normal">Normal mastery chains</a>.</p>'),

        ('shiny-reroll', 'Bottle Caps, Shiny Arceus rerolls & common mistakes',
         '<p>Once Arceus joins your haven, you do not need to re-farm the raid for a fresh copy with better IVs. Use Raid Coins and Coliseum Bottle Caps to perfect your single Arceus safely:</p>'
         + shiny_table
         + '<ul>'
         '<li><strong>Mistake 1 — Waiting to train before shiny rerolling:</strong> Raid shiny rerolls explicitly preserve your existing IVs and Makuhita Dojo sessions, so run all 8 Dojo sessions (+32% HP/Damage) right away.</li>'
         '<li><strong>Mistake 2 — Bringing mono-type parties to Hall of Origin:</strong> Because Arceus swaps its Plate three times mid-fight, a single-element lobby can get resisted right as the Final Judgment clock winds down.</li>'
         '<li><strong>Mistake 3 — Trying to breed Arceus at Chansey Day Care:</strong> Legendaries cannot breed in PokéDive; use Bottle Caps and IV Forge instead.</li>'
         '</ul>'),

        ('faq', 'Arceus Raid & build FAQ',
         '<details><summary>How do you unlock the Arceus Raid in PokéDive?</summary><p>Defeat the route guardian on all 9 biomes (Mossy Woods through Storm Plant) to collect all 9 Arceus Plates, craft the Azure Flute, and launch the 1–10 player Lv 50 Hall of Origin raid from your Town Pillar.</p></details>'
         '<details><summary>Does rerolling for Shiny Arceus reset its IVs or Dojo training?</summary><p>No. Arceus shiny rerolls (1% base + 5% pity step per roll using Raid Coins) keep all existing IVs, Bottle Cap upgrades and Makuhita Dojo training sessions.</p></details>'
         '<details><summary>What are the best special moves for Arceus in PokéDive?</summary><p>Lock Judgment into Slot 1 for aimed boss burst, then pair it with Hyper Voice (mastering into Boomburst) for fast swarm clearing or Protect (mastering into Endure) for Floor 75+ Deep Layers and Master Coliseum One-Life runs.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h in [
            ('plates', '9 Plates & Azure Flute'),
            ('raid-phases', 'Raid Phases (10p)'),
            ('build-moves', 'Stats, Moves & Items'),
            ('shiny-reroll', 'Bottle Caps & Shiny Reroll'),
            ('faq', 'FAQ'),
        ]
    ) + '</nav>'

    prose = '<article class="prose">' + loadout + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Arceus raid &amp; build</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉDIVE RAID BOSS &amp; BUILD GUIDE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Unlock Arceus in PokéDive by collecting all 9 route Plates, crafting the Azure Flute, and clearing the 1–10 player Lv 50 Hall of Origin raid within 10 minutes.</strong> '
        f'Arceus brings 120 in every base stat (120.0 65/35 attack blend), auto-fires Swift, pairs Judgment with Hyper Voice or Protect, and supports IV Bottle Caps plus 1% (+5% pity) shiny rerolls without losing training.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/arceus/', title, desc, '/assets/pokedive/pokemon/arceus-40.webp', 'build', main)


def build_garchomp(ctx):
    table = ctx['table']
    ext = ctx['ext']
    page_shell = ctx['page_shell']
    BYLINE = ctx['BYLINE']
    MOVES_BY_SLUG = ctx['MOVES_BY_SLUG']
    GAME_URL = ctx['GAME_URL']

    title = 'PokeDive Garchomp Guide: Floors, Best Moves & Build'
    desc = 'Find and build Garchomp in PokéDive: Gible Floor 9 to Garchomp Floor 94+ routes, 112.5 65/35 attack math, Dragon/Ground moves and top held items.'
    h1 = 'PokeDive Garchomp build, spawn floors & best moves'

    loadout = loadout_card(
        'Garchomp Deep-Layer Sweeper Loadout (#445)',
        'Apex · Dragon / Ground · 65/35 = 112.5',
        [
            ('/assets/pokedive/pokemon/garchomp-40.webp', True, 'Garchomp sprite in PokéDive', 'Fastest Unlock', 'Gible F9 → Garchomp F94+', '4 routes: Canyon, Marsh, Ruins, Crater'),
            ('/assets/pokedive/moves/dragon-pulse.svg', False, 'Dragon Pulse move icon in PokéDive', 'Special Slot 1', 'Dragon Pulse → Draco Meteor', 'Very high burst; double explosion (+)'),
            ('/assets/pokedive/moves/sand-tomb.svg', False, 'Sand Tomb move icon in PokéDive', 'Special Slot 2', 'Sand Tomb / Dragon Dance', 'Pull-zone Soaked or stun-proof shield'),
            ('/assets/pokedive/biomes/desert-160.webp', True, 'Golden Canyon biome tile for Garchomp', 'Best Held Relics', 'Protein + Focus Band + Big Root', 'Add Safety Goggles for Floor 75+'),
        ],
        '<strong>Best current setup:</strong> Rescue <strong>Gible from Floor 9</strong> (Golden Canyon or Gloom Marsh) to start training early, or rescue final-form <strong>Garchomp directly from Floor 94+</strong> for higher Floor-1 base stats. Pair <strong>Dragon Pulse (→ Draco Meteor)</strong> with <strong>Dragon Dance (→ Dragon Tail)</strong> for deep survival or <strong>Sand Tomb (→ Land’s Wrath)</strong> for crowd control. '
        '<a href="/pokedive/best-pokemon/?preset=garchomp#calculator">Customize Garchomp Dojo &amp; buffs in the 65/35 Calculator →</a>',
        [
            ('/pokedive/best-pokemon/?preset=garchomp#calculator', 'Open Garchomp 65/35 Calculator'),
            ('/pokedive/moves/?type=Dragon', 'Filter Dragon Mastery Chains'),
            ('/pokedive/moves/?type=Ground', 'Filter Ground Mastery Chains'),
            ('/pokedive/best-pokemon/?route=Golden+Canyon#apex-roster', 'Golden Canyon Apex Roster'),
            ('/pokedive/routes/#biomes', 'All 9 Route Hazards & Deep Items'),
            ('/pokedive/haven/#stats', 'Dojo Lv 3 & IV Forge Guide'),
        ],
    )

    biome_cards = '<ul class="pd-biome-grid">' + ''.join(
        f'<li class="pd-biome-card">'
        f'<img class="px-art" src="/assets/pokedive/biomes/{slug}-160.webp" width="96" height="96" loading="lazy" alt="{escape(name)} biome where Garchomp spawns in PokéDive">'
        f'<strong>{escape(name)}</strong><span>{escape(sub)}</span></li>'
        for slug, name, sub in [
            ('desert', 'Golden Canyon', 'Gible F9 · Gabite F26 · Garchomp F94+'),
            ('swamp', 'Gloom Marsh', 'Gible F9 (Occasional) · Garchomp F94+'),
            ('ruins', 'Forgotten Ruins', 'Materials route · Garchomp F94+'),
            ('lava', 'Ember Crater', 'Materials route · Garchomp F94+'),
        ]
    ) + '</ul>'

    spawn_table = table(
        ['Stage & Evolution', 'Routes (All 4 Match)', 'Exact Spawn Floors & Frequency', 'Why Farm This Stage'],
        [
            ['<strong>Gible (#443)</strong><br>Uncommon · Evolves Lv 24', 'Golden Canyon, Gloom Marsh, Forgotten Ruins, Ember Crater', '<strong>F9–25:</strong> Occasional in Gloom Marsh, Scarce in other 3<br><strong>F26–50:</strong> Occasional (Scarce in Ruins)<br><strong>F51–75:</strong> Occasional in Gloom Marsh, Scarce in other 3 · <strong>F76+:</strong> Very scarce', 'Earliest entry point. Start Gloom Marsh F9–25 rescues and extract with Floor 10/20 Escape Ropes.'],
            ['<strong>Gabite (#444)</strong><br>Rare · Evolves Lv 48', 'Golden Canyon, Gloom Marsh, Forgotten Ruins, Ember Crater', '<strong>F26–50:</strong> Frequent on all 4 Deep Layers<br><strong>F51–75:</strong> Occasional · <strong>F76+:</strong> Scarce', 'Best mid-game upgrade: starts stronger than Gible on Floor 1 and only needs 1 evolution (Lv 48) into Garchomp.'],
            ['<strong>Garchomp (#445)</strong><br>Apex · Final Form', 'Golden Canyon, Gloom Marsh, Forgotten Ruins, Ember Crater', '<strong>From Floor 94+:</strong> Frequent on all 4 Deep Layers', 'Highest Floor-1 stats (no mid-run wait to Lv 48) and immediate Lv 20 / Lv 40 Awakening boosts.'],
            ['<strong>Poké Balls &amp; Day Care</strong>', 'Haven (after unlocking line)', 'Standard/Great/Premier/Ultra Balls · Chansey Day Care (Dragon or Ground partner, or Ditto)', 'Once you own any stage, breed 4–5 IV eggs at <a href="/pokedive/shinies/#daycare">Chansey Day Care Lv 3–4</a> or pull Premier Balls (×2 shiny).'],
        ],
        'Gible, Gabite and Garchomp exact spawn floors in PokéDive'
    )

    stats_table = table(
        ['Stat', 'Base Value', 'PokéDive Combat Impact'],
        [
            ['<strong>HP</strong>', '108', 'High base health pool; jumps to 142.6 effective index at Makuhita Dojo Lv 3 (+32%).'],
            ['<strong>Attack / Sp. Atk</strong>', '130 / 80', '<strong>65/35 Damage Blend = 112.5</strong> (0.65×130 + 0.35×80) across all Dragon and Ground moves.'],
            ['<strong>Defense / Sp. Def</strong>', '95 / 85', '<strong>Avg Defense = 90.0</strong>; durable frontline bruiser across Deep Layer rooms.'],
            ['<strong>Speed</strong>', '102', 'Outruns sinkholes, lava tides and lightning clusters without needing Swift Wing stacks.'],
            ['<strong>Ultimate</strong>', 'Draconic Fury', 'Wide Dragon wipe; hits Fairy weakly rather than 0× under <a href="/pokedive/best-pokemon/#no-immunities">PokéDive no-immunity rules</a>.'],
            ['<strong>Strong / Weak</strong>', 'Best on 6 routes · Weak: Ice, Dragon, Fairy', 'Excels in Golden Canyon, Gloom Marsh, Forgotten Ruins, Ember Crater, Sunken Reef and Storm Plant. Avoid Frost Grotto without shield support.'],
        ],
        'Garchomp exact base stats in PokéDive'
    )

    moves_table = table(
        ['Move', 'Type & Evolution', 'Shape / Status', 'Best Use Case'],
        [
            ['<div class="pd-move-cell"><img src="/assets/pokedive/moves/dragon-breath.svg" width="32" height="32" loading="lazy" alt="Dragon Breath icon"><strong>Dragon Breath</strong></div>', 'Dragon · Basic (Auto)', 'Shot · Exposed (Primer)', 'Auto-applies Exposed on nearest foe so Dragon/Ground bursts hit harder.'],
            _move_row(MOVES_BY_SLUG, 'dragon-pulse', '<strong>Mandatory Slot 1:</strong> melts Alphas, Floor 25–100 Guardians and raid bosses.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'dragon-dance', '<strong>Best Slot 2 for Deep Layers (F50+):</strong> blocks burst and prevents chain stuns.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'sand-tomb', '<strong>Best Slot 2 for Farming &amp; Co-op:</strong> groups mobs into Draco Meteor and primes Soaked for Electric allies.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'bulldoze', 'Strong AoE clear for Storm Plant (hits both Electric and Steel super effectively).', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'dragon-rush', 'High-mobility dash build for speed clears when paired with Muscle Band.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'twister', 'Wide Exposed Primer if you want multi-target debuffing before teammates finish.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'mud-shot', 'Short-cooldown Ground beam for Ember Crater and Storm Plant corridors.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'spikes', 'Niche chokepoint trap for Coliseum waves; high burst on step-in but slower clear speed than Sand Tomb or Bulldoze.', extra_type=True),
        ],
        'Garchomp full 9-move pool and mastery evolutions in PokéDive'
    )

    items_table = table(
        ['Progression Stage', 'Held Items Priority', 'Café Dishes & Bag Prep'],
        [
            ['<strong>Early–Mid (F1–50)</strong>', 'Protein (+15% Dmg), Focus Band (20% faster recharge), Leftovers (1% HP/kill), Wide Lens (+8% AoE)', 'Spicy Curry (+12% Dmg) + Moomoo Milk (+25 HP); bring Escape Rope + Habitat Incense.'],
            ['<strong>Deep Layers (F50–100+)</strong>', 'Cell Battery (+20% special Dmg, Library Lv 2), Big Root (1% leech, Lv 1), Revive (40% auto-revive, Lv 3), Safety Goggles (first hit 0 Dmg, Lv 4)', '3 dishes at Café Lv 4: Spicy Curry + Bond Feast (2× Forge Charge) + Summit Tea (boss status immunity).'],
            ['<strong>Storm Plant / Ember Crater</strong>', 'Swap Wide Lens for <strong>Focus Band · Volcanic</strong> (Crater Deep Item) or <strong>Wide Lens · Sinkhole</strong> (Canyon Deep Item)', 'Carry Razz Berry (+20% legendary stay) on Floor 25/50/75/100 Guardian runs.'],
        ],
        'Garchomp best held items and expedition prep'
    )

    sections = [
        ('getting-garchomp', 'How to get Garchomp fast (Gible F9 → Gabite F26 → Garchomp F94+)',
         '<p>Garchomp spawns across the same four biomes at every evolutionary stage — <strong>Golden Canyon, Gloom Marsh, Forgotten Ruins and Ember Crater</strong> — with each stage unlocking at a deeper floor milestone. Remember that evolved Pokémon revert to their starting stage back in town, so rescuing a wild <strong>Garchomp at Floor 94+</strong> permanently gives you a Floor-1 Garchomp with Lv 20 &amp; Lv 40 Awakening boosts:</p>'
         + biome_cards
         + spawn_table
         + '<p class="notice"><strong>Everstone warning:</strong> Never equip an <strong>Everstone</strong> on Gible or Gabite — you want them to hit Lv 24 and Lv 48 mid-run so they become Garchomp during your push toward Floor 94. Once you rescue final-form Garchomp, it cannot evolve further and automatically triggers Lv 20/40 Awakening without needing an Everstone.</p>'),

        ('stats-moves', 'Garchomp stats (65/35 blend) & best 2-move combos',
         '<p>Garchomp’s 130 Attack and 80 Sp. Atk produce a <strong>112.5 base damage blend</strong> under PokéDive’s universal 65/35 rule, meaning both Dragon Pulse and Bulldoze scale identically off its highest stat. Filter the full <a href="/pokedive/moves/?type=Dragon">Dragon</a> and <a href="/pokedive/moves/?type=Ground">Ground</a> tables to check exact cooldown tiers:</p>'
         + stats_table
         + moves_table),

        ('items-routes', 'Best Held Items, Café dishes & 6 dominant routes',
         '<p>Garchomp’s Ground coverage hits Fire, Electric, Poison, Rock and Steel super effectively — letting one trained Garchomp farm all three Material routes (Golden Canyon, Forgotten Ruins, Ember Crater), Gloom Marsh, Sunken Reef and Storm Plant (Electric/Steel):</p>'
         + items_table
         + '<p>Before pushing past Floor 50, complete all 8 sessions at <a href="/pokedive/haven/#stats">Makuhita Dojo (+32% HP/Damage)</a> and use <strong>IV Forge</strong> (Dojo Lv 2 + Floor 25; Deep IV Forge at Dojo Lv 3 + Floor 50) with Bond Feast to raise Attack and HP IVs. Test exact multipliers in the <a href="/pokedive/best-pokemon/?preset=garchomp#calculator">PokéDive 65/35 Build Calculator</a>.</p>'),

        ('mistakes', 'Common Garchomp mistakes to avoid',
         '<ul>'
         '<li><strong>Taking Garchomp into Frost Grotto unprepared:</strong> Ice is Garchomp’s sharpest threat on slippery glacier floors — bring <a href="/pokedive/best-pokemon/?route=Frost+Grotto#apex-roster">Infernape or Metagross</a> for Frost Grotto instead.</li>'
         '<li><strong>Ignoring Sand Tomb + Electric co-op synergy:</strong> Sand Tomb applies <strong>Soaked</strong> while pulling enemies inward, letting Electric teammates trigger chained Thunderbolt Finisher bursts.</li>'
         '<li><strong>Over-investing IV Forge on a Floor-9 Gible before checking Gabite/Garchomp:</strong> If you plan to push to Floor 94+ soon, save heavy IV Forge charges for your final-form Garchomp rescue (or a high-IV Day Care hatch).</li>'
         '</ul>'),

        ('faq', 'Garchomp spawn & build FAQ',
         '<details><summary>What floor does Garchomp spawn on in PokéDive?</summary><p>Final-form Garchomp spawns frequently from Floor 94+ in Golden Canyon, Gloom Marsh, Forgotten Ruins and Ember Crater. Earlier in progression, rescue Gible starting at Floor 9 (best odds in Gloom Marsh F9–25) or Gabite starting at Floor 26.</p></details>'
         '<details><summary>What are the best moves for Garchomp in PokéDive?</summary><p>Pair Dragon Pulse (mastering into Draco Meteor) with Dragon Dance (mastering into Dragon Tail) for Floor 50+ Deep Layer survival, or swap Slot 2 to Sand Tomb (Land’s Wrath) or Bulldoze (Earthquake) for faster farming in Storm Plant and co-op lobbies.</p></details>'
         '<details><summary>Does Garchomp deal less damage with Dragon Pulse because it is special?</summary><p>No. PokéDive has no physical/special move split — every move scales off 65% of your higher attack stat plus 35% of the lower one, so Garchomp uses its full 112.5 blend on both Dragon Pulse and Bulldoze.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h in [
            ('getting-garchomp', 'Spawn Floors (F9 → F94+)'),
            ('stats-moves', 'Stats & Best Moves'),
            ('items-routes', 'Held Items & Routes'),
            ('mistakes', 'Common Mistakes'),
            ('faq', 'FAQ'),
        ]
    ) + '</nav>'

    prose = '<article class="prose">' + loadout + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Garchomp build &amp; floors</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉDIVE APEX CHARACTER &amp; BUILD GUIDE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Rescue Gible from Floor 9 (best in Gloom Marsh), Gabite from Floor 26, or final-form Garchomp from Floor 94+ across Golden Canyon, Gloom Marsh, Forgotten Ruins and Ember Crater.</strong> '
        f'Garchomp hits a 112.5 base 65/35 attack blend (130 Atk / 80 Sp. Atk), dominates 6 of 9 routes, and pairs Dragon Pulse (→ Draco Meteor) with Dragon Dance or Sand Tomb.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/garchomp/', title, desc, '/assets/pokedive/pokemon/garchomp-40.webp', 'build', main)


def build_deoxys(ctx):
    table = ctx['table']
    ext = ctx['ext']
    page_shell = ctx['page_shell']
    BYLINE = ctx['BYLINE']
    DEOXYS_FORMES = ctx['DEOXYS_FORMES']
    MOVES_BY_SLUG = ctx['MOVES_BY_SLUG']
    DISCORD_URL = ctx['DISCORD_URL']

    title = 'PokeDive Deoxys Raid, 4 Formes Stats & Best Build'
    desc = 'Beat the 10-player PokéDive Deoxys Orbital Raid and pick the best Forme: Normal, Speed, Defense and Attack stats, 4 phases, Town Meteorite and moves.'
    h1 = 'PokeDive Deoxys raid, 4 Formes & best build'

    loadout = loadout_card(
        'Deoxys 4-Forme Quick Selector (#386)',
        '1–10 Players · Lv 50 · 8 Min',
        [
            ('/assets/pokedive/pokemon/deoxys-40.webp', True, 'Deoxys sprite in PokéDive', 'Unlock & Swap', '5 Fragments + Town Meteorite', 'Calibrate Orbital Radar; free swaps'),
            ('/assets/pokedive/moves/psychic.svg', False, 'Psychic move icon in PokéDive', 'Raid DPS Forme', 'Attack Forme (180.0 Blend)', 'Psychic + Psybeam · Safety Goggles'),
            ('/assets/pokedive/moves/psybeam.svg', False, 'Psybeam move icon in PokéDive', 'Fast Farm Forme', 'Speed Forme (180 Speed)', 'Shorter cooldowns · Mansion/Routes'),
            ('/assets/pokedive/moves/magic-coat.svg', False, 'Magic Coat move icon in PokéDive', 'Coliseum Tank', 'Defense Forme (160 Avg Def)', 'Magic Coat + Psychic · One-Life safe'),
        ],
        '<strong>Best Forme verdict:</strong> Place the 2×2 <strong>Town Meteorite</strong> after beating Origin Island to switch Formes for free between runs — use <strong>Attack Forme</strong> (180.0 65/35 offense) inside timed 10-player raids, <strong>Speed Forme</strong> (180 Speed) for daily farming and Haunted Mansion, and <strong>Defense Forme</strong> (160 Def/Sp.D) for Master Coliseum One-Life waves. '
        '<a href="/pokedive/best-pokemon/?preset=deoxys-attack#calculator">Compare all 4 Deoxys Formes in the 65/35 Calculator →</a>',
        [
            ('/pokedive/best-pokemon/?preset=deoxys-attack#calculator', 'Attack Forme Calculator (180)'),
            ('/pokedive/best-pokemon/?preset=deoxys-speed#calculator', 'Speed Forme Calculator (180 Spe)'),
            ('/pokedive/best-pokemon/?preset=deoxys-defense#calculator', 'Defense Forme Calculator (160 Def)'),
            ('/pokedive/moves/?type=Psychic', 'Filter Psychic Mastery Moves'),
            ('/pokedive/best-pokemon/?type=Ghost', 'Ghost/Dark Counters for Raid'),
            ('/pokedive/arceus/', 'Compare with Arceus Raid'),
        ],
    )

    forme_rows = []
    preset_slugs = {
        'Normal Forme': 'deoxys-normal',
        'Speed Forme': 'deoxys-speed',
        'Defense Forme': 'deoxys-defense',
        'Attack Forme': 'deoxys-attack',
    }
    best_mode = {
        'Normal Forme': 'General routes & co-op before switching',
        'Speed Forme': 'Fast floor farming, Haunted Mansion & kiting',
        'Defense Forme': 'Master Coliseum (One Life) & Floor 75+ hazards',
        'Attack Forme': '10-player timed raids & Alpha burst melts',
    }
    for d in DEOXYS_FORMES:
        blend = round(0.65 * max(d['atk'], d['spa']) + 0.35 * min(d['atk'], d['spa']), 1)
        avg_def = round((d['def'] + d['spd']) / 2, 1)
        ps = preset_slugs[d['forme']]
        forme_rows.append([
            f'<strong>{escape(d["forme"])}</strong>',
            f'<strong>{blend}</strong> ({d["atk"]}/{d["spa"]})',
            f'<strong>{avg_def}</strong> ({d["def"]}/{d["spd"]})',
            f'{d["hp"]} HP · <strong>{d["spe"]} Spe</strong>',
            f'{escape(best_mode[d["forme"]])} · <a href="/pokedive/best-pokemon/?preset={ps}#calculator">Calc →</a>',
        ])

    raid_phases = table(
        ['Orbital Raid Phase', 'Boss Telegraph & Danger', 'Exact Survival & DPS Rule'],
        [
            ['<strong>1. Gravity</strong>', 'Central core pulls or pushes the arena while asteroids sweep across lanes', 'Walk steadily against the pull vector without burning dodge early; save your dash i-frame for intersecting asteroid paths.'],
            ['<strong>2. Zig-Zag</strong>', 'High-speed dashes across Origin Island leaving persistent laser walls', 'Step perpendicular to the dash line so laser corridors never box your party into a corner; ranged Ghost/Dark/Bug carries maintain full uptime.'],
            ['<strong>3. Triangle Shield</strong>', 'Deoxys projects a directional triangular barrier reducing frontal damage', 'Flank behind or focus-fire the shield immediately — breaking the Triangle Shield triggers a <strong>5-second full stun window</strong> for Ultimates.'],
            ['<strong>4. Psycho Boost</strong>', '3-second arena-wide charge telegraph that wipes exposed players', 'Sprint immediately into the <strong>rock shadows</strong> before detonation; wait for the flash to clear before stepping back out to finish the burst.'],
        ],
        'Orbital Raid Deoxys 4-phase mechanics breakdown'
    )

    moves_table = table(
        ['Move', 'Type & Evolution', 'Shape / Status', 'Which Forme Wants It'],
        [
            ['<div class="pd-move-cell"><img src="/assets/pokedive/moves/confusion.svg" width="32" height="32" loading="lazy" alt="Confusion basic attack icon"><strong>Confusion</strong></div>', 'Psychic · Basic (Auto)', 'Shot · Confused (Primer)', 'All 4 Formes auto-fire Confusion and prime Confused for Psychic/Fairy finishers.'],
            _move_row(MOVES_BY_SLUG, 'psychic', '<strong>Core Slot 1 on Attack, Normal &amp; Defense:</strong> aimed ranged strike (hits enemies in sight and within range) for high single-target DPS.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'psybeam', '<strong>Core Slot 2 on Attack &amp; Speed:</strong> double-fire line clear that sweeps dungeon hallways fast and primes Confused.', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'magic-coat', '<strong>Core Slot 2 on Defense Forme (and Attack safety):</strong> blocks next hit, counters in an AoE and heals on counter (+).', extra_type=True),
            _move_row(MOVES_BY_SLUG, 'future-sight', 'Strong on Speed Forme while kiting bosses or holding Coliseum spawn choke points.', extra_type=True),
        ],
        'Deoxys full moveset and mastery evolutions in PokéDive'
    )

    sections = [
        ('formes', 'All 4 Deoxys Formes: exact 65/35 attack, defense & best mode',
         '<p>Every Deoxys Forme shares <strong>50 base HP</strong>, auto-fires <strong>Confusion</strong> (Confused Primer), awakens at <strong>Lv 20 and Lv 40</strong>, and casts <strong>Absolute Mind</strong> as its ultimate. Once you place the <strong>2×2 Town Meteorite</strong> in your haven, swap Formes freely before any expedition or raid to match the mode:</p>'
         + table(['Forme', '65/35 Attack (Atk/Sp.A)', 'Avg Defense (Def/Sp.D)', 'HP & Speed', 'Best Mode & Calculator'], forme_rows, 'Deoxys 4 Formes combat comparison')
         + '<p class="notice"><strong>Why Attack Forme demands Safety Goggles:</strong> At 50 HP and 20 average Defense, Attack Forme deals the highest raw special burst in PokéDive (180.0 base blend) but collapses to stray floor hits. Unlock <strong>Safety Goggles</strong> (Unown Library Lv 4, first hit per floor = 0 damage) and <strong>Revive</strong> (Library Lv 3) before running Attack Forme past Floor 50.</p>'),

        ('orbital-raid', 'How to unlock & clear Orbital Raid (Origin Island, 8 min)',
         '<p>Collect <strong>5 Fragments</strong> and calibrate the <strong>Orbital Radar</strong> to launch the <strong>1–10 player Lv 50 Deoxys raid</strong> on Origin Island (8-minute timer, no bag items, no Escape Rope). Bring <strong>Bug, Ghost and Dark</strong> attackers — such as <a href="/pokedive/best-pokemon/?type=Ghost#apex-roster">Dragapult, Ceruledge, Flutter Mane or Annihilape</a> or <a href="/pokedive/best-pokemon/?type=Dark#apex-roster">Tyranitar and Hydreigon</a> — and follow the four phase rules below:</p>'
         + raid_phases
         + f'<p>Need a full 10-player squad for the 8-minute timer? Post your 6-character Party Code in the {ext(DISCORD_URL, "official PokéDive Discord")} raid channel.</p>'),

        ('moves-items', 'Deoxys moveset, Held Items & Town Meteorite workflow',
         '<p>Deoxys learns all four Psychic mastery chains plus its Confusion auto-attack. Filter the full <a href="/pokedive/moves/?type=Psychic">Psychic moves table</a> or <a href="/pokedive/moves/?status=Confused">Confused Primer/Finisher combos</a> to plan co-op synergies:</p>'
         + moves_table
         + '<ul>'
         '<li><strong>Attack Forme raid kit:</strong> Psychic + Psybeam (or Magic Coat for safety), <strong>Protein</strong>, <strong>Cell Battery</strong> (+20% special move damage), <strong>Focus Band</strong> and <strong>Safety Goggles</strong>.</li>'
         '<li><strong>Speed Forme farming kit:</strong> Psybeam + Future Sight, <strong>Quick Claw</strong>, <strong>Choice Scarf</strong> (frenzy on kill) and <strong>Wide Lens</strong> for rapid Floor 1–50 resource runs.</li>'
         '<li><strong>Defense Forme Master Coliseum kit:</strong> Magic Coat + Psychic, <strong>HP Up</strong> (+20 scaling HP to patch its 50 base HP), <strong>Big Root</strong> (1% leech) and <strong>Assault Vest</strong> (−10% damage taken).</li>'
         '</ul>'),

        ('shiny-reroll', 'Town Meteorite, Raid rewards & common mistakes',
         '<ul>'
         '<li><strong>Global &amp; personal rewards:</strong> Clearing Origin Island recruits Deoxys to your haven, awards the <strong>2×2 Town Meteorite</strong> for unlimited Forme swaps, drops Raid Coins, and tracks global milestone rewards (Cosmic DNA frame, Poké Balls and Shiny Deoxys upgrade).</li>'
         '<li><strong>Mistake 1 — Running Attack Forme in Master Coliseum (One Life):</strong> One unavoidable stray projectile can end a One-Life run at 20 Defense; switch to Defense Forme at the Town Meteorite first.</li>'
         '<li><strong>Mistake 2 — Ignoring Triangle Shield during the 8-minute raid:</strong> Failing to flank or break the Triangle Shield wastes the guaranteed 5-second stun window where 10-player Ultimates deal maximum damage.</li>'
         '<li><strong>Mistake 3 — Skipping HP Up &amp; Dojo sessions:</strong> All four Formes sit at 50 base HP, so 8 Makuhita Dojo sessions (+32% HP/Damage) and Moomoo Milk (+25 HP) make a huge percentage difference.</li>'
         '</ul>'),

        ('faq', 'Deoxys Raid & 4 Formes FAQ',
         '<details><summary>How do you unlock the Deoxys Raid in PokéDive?</summary><p>Collect 5 Fragments and calibrate the Orbital Radar to open the 1–10 player Lv 50 Orbital Raid on Origin Island (8-minute timer, no bag items or Escape Rope).</p></details>'
         '<details><summary>How do you change Deoxys Formes in PokéDive?</summary><p>After recruiting Deoxys from Origin Island, place the 2×2 Town Meteorite decoration in your haven to switch freely between Normal, Speed, Defense and Attack Formes before any run.</p></details>'
         '<details><summary>Which Deoxys Forme is best in PokéDive?</summary><p>Use Attack Forme (180 Atk/Sp.A) for timed 10-player raids, Speed Forme (180 Speed, shorter cooldowns) for fast dungeon farming and Haunted Mansion, and Defense Forme (160 Def/Sp.D) for Master Coliseum One-Life waves.</p></details>'),
    ]

    toc = '<nav class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{h}</a>' for i, h in [
            ('formes', '4 Formes Stats & Picks'),
            ('orbital-raid', 'Orbital Raid Phases'),
            ('moves-items', 'Moves & Held Items'),
            ('shiny-reroll', 'Meteorite & Mistakes'),
            ('faq', 'FAQ'),
        ]
    ) + '</nav>'

    prose = '<article class="prose">' + loadout + ''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>' for i, h, t in sections) + '</article>'

    main = (
        f'<main class="wrap" id="main">'
        f'<nav class="crumbs" data-reg aria-label="Breadcrumb"><a href="/pokedive/">PokeDive</a> <span aria-hidden="true">›</span> <span aria-current="page">Deoxys raid &amp; 4 Formes</span></nav>'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉDIVE RAID BOSS &amp; 4-FORME GUIDE</p>'
        f'<h1>{h1}</h1>'
        f'<div class="answer"><p><strong>Unlock Deoxys by collecting 5 Fragments to calibrate the Orbital Radar and clearing the 8-minute Origin Island 10-player raid, then place the 2×2 Town Meteorite to swap all 4 Formes freely.</strong> '
        f'Pick Attack Forme (180.0 offense) for raid burst, Speed Forme (180 Speed) for farming, or Defense Forme (160 Def/Sp.D) for Master Coliseum One-Life runs.</p></div>'
        f'<p class="byline">{BYLINE}</p></header>'
        f'<div class="article-layout">{toc}{prose}</div></main>'
    )
    return page_shell('/pokedive/deoxys/', title, desc, '/assets/pokedive/pokemon/deoxys-40.webp', 'build', main)
