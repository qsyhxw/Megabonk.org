"""December 2026 PokeBonk content completion (v0.11.11 Season 5, PokéDefense, Build Codes, Mew, Relics & Lab)."""
from html import escape as e
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATE = 'December 8, 2026'
VERSION = 'v0.11.11'


def _portrait_strip(items):
    """Render a compact horizontal strip of real 96x96 game portraits (no upscaling)."""
    cards = []
    for pid, name, note in items:
        cards.append(
            f'<div style="display:flex;align-items:center;gap:10px;padding:8px 12px;border:1px solid rgba(24,45,66,.16);border-radius:10px;background:#fff">'
            f'<img src="/assets/pokebonk/portraits/{pid:03d}.png" width="64" height="64" style="width:64px;height:64px;object-fit:contain;flex:0 0 64px" loading="lazy" alt="{e(name)}">'
            f'<div><strong>{e(name)}</strong><br><small>{e(note)}</small></div></div>'
        )
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:14px 0">' + ''.join(cards) + '</div>'


def _set_format(html, fmt):
    if 'data-format=' in html:
        return re.sub(r'data-format="[^"]*"', f'data-format="{fmt}"', html, count=1)
    return html.replace('<body ', f'<body data-format="{fmt}" ', 1)


def apply_buquan_dec(ctx):
    P, pages, article, table, section, ext = (
        ctx['P'], ctx['PAGES'], ctx['article'], ctx['table'], ctx['section'], ctx['ext']
    )
    old_date, old_ver = ctx['DATE'], ctx['VERSION']
    ctx['DATE'], ctx['VERSION'] = DATE, VERSION

    # Load extracted v0.11.11 Relics
    relics_data = json.loads((ROOT / 'data/pokebonk-relics.json').read_text(encoding='utf-8'))
    relics = relics_data['relics']

    # =========================================================================
    # 1. CREATE /pokebonk/pokedefense/
    # =========================================================================
    pd_summary = table(
        ['Feature', 'v0.11.9–v0.11.11 Rules'],
        [
            ('Event name', "Delibird's Christmas (Season 5 holiday event)"),
            ('Core mode', 'PokéDefense tower defense: 5 worlds, 35 levels, 18 evolving Pokémon towers along 3 paths'),
            ('Christmas Pass', '50 free levels earned with Jingle Bells (avatars, frames, backgrounds, plates, aura, trail, emotes, Frost look)'),
            ('League cosmetic', 'Christmas Hat unlocked for your whole League'),
            ('Endless leaderboard', 'The Great Blizzard (milestones at Wave 30 and Wave 60; prizes distributed when the event ends)'),
            ('Recent QOL (v0.11.10–14)', 'Copy towers in PokéDefense, Ultimates by Pokémon, wider map view, Garden bed memory, eased levels 1-6 & 3-7 (v0.11.13), reload indicator (v0.11.14), and readable dark-mode upgrades'),
        ]
    )
    pd_strip = _portrait_strip([
        (225, 'Delibird', "Host of Delibird's Christmas & Workshop"),
        (144, 'Articuno', 'Ice control archetype for winter waves'),
        (131, 'Lapras', 'Cold-weather bulk and slow utility'),
        (25, 'Pikachu', 'Fast electric coverage across lanes'),
    ])
    article(
        'pokedefense',
        "PokeBonk PokéDefense & Delibird's Christmas Guide: Pass, Towers & Blizzard",
        "PokeBonk PokéDefense & Delibird's Christmas",
        "Play PokeBonk's Delibird's Christmas tower defense mode: 5 worlds, 35 levels, 18 evolving towers, 50-level free Christmas Pass and The Great Blizzard waves.",
        "Open Delibird's Christmas from the original game menu to enter PokéDefense: place and evolve up to 18 Pokémon towers across 5 worlds and 35 levels, earn Jingle Bells to clear all 50 free Christmas Pass levels, and push The Great Blizzard endless leaderboard past Wave 30 and Wave 60.",
        [
            ('overview', 'Event overview and Christmas Pass rewards',
             pd_summary + pd_strip +
             '<p>The Frost Gang marches toward the presents under the tree. Every PokéDefense level cleared, new star earned, elite, boss, rescue, challenge and Great Blizzard wave awards Jingle Bells toward the <strong>50-level free Christmas Pass</strong>. Rewards include avatars, frames, backgrounds, plates, an aura, a trail, emotes, decorations for PokéDefense, the <strong>Frost look</strong>, and a Christmas Hat for your entire League.</p>'),
            ('towers', 'Towers, evolutions and v0.11.11 controls',
             '<p>PokéDefense uses <strong>18 Pokémon towers that evolve along three paths</strong>. Watch for camouflaged Frost Gang enemies and fast slash guardians that punish unguarded backlines.</p>'
             '<ol><li>Start by covering early bends with fast-firing towers before upgrading a single carry tower.</li><li>Use the v0.11.11 <strong>copy tower</strong> shortcut to replicate proven placements across lanes without reopening the full picker.</li><li>Check <strong>Ultimates by Pokémon</strong> in v0.11.11 so each evolved tower fires its Ultimate on boss and elite waves rather than empty lanes.</li><li>Take advantage of the expanded v0.11.11 map view to inspect both spawn lanes and exit paths before starting the next wave.</li></ol>'),
            ('blizzard', 'The Great Blizzard endless mode',
             '<p><strong>The Great Blizzard</strong> is the event leaderboard mode ranked by the highest wave reached while the event is active. Key achievement milestones sit at <strong>Wave 30</strong> and <strong>Wave 60</strong>, with leaderboard prizes handed out when the event closes.</p>'
             '<ul><li>Prioritize anti-camouflage coverage before Wave 30 so invisible enemies do not leak past your main DPS cluster.</li><li>Balance single-target boss killers with area slow/freeze towers for late-wave elites.</li><li>Claim your Christmas Pass tiers as you earn Jingle Bells; event progress is tied to your original game account at '
             + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') + '.</li></ul>'),
            ('garden', 'Garden memory and Season 5 side progress',
             '<p>Alongside PokéDefense, v0.11.10 updates the <strong>Garden</strong> so each bed remembers its previous planting, and v0.11.8 makes the <strong>Daily Reward</strong> claimable from any screen. If you are returning from the ended <a href="/pokebonk/great-expedition/">Great Expedition</a>, Delibird’s Christmas is the active seasonal event to farm first.</p>'),
        ],
        [],
        [('season-5/', 'Full Season 5 guide (Hoenn, Day Care & Versus)'), ('updates/', 'All Season 5 v0.11.x changes'), ('relics-rifts/', 'Rifts, Mythic Rifts & Relics'), ('lab/', 'Lab upgrades & Affinity')],
    )
    p_pd = pages[P + 'pokedefense/']
    p_pd['html'] = re.sub(r'<figure>.*?</figure>', '', p_pd['html'], count=1, flags=re.S)
    p_pd['html'] = p_pd['html'].replace('https://megabonk.org/assets/pokebonk/forest-1280.webp', 'https://megabonk.org/assets/pokebonk/portraits/225.png')
    p_pd['html'] = _set_format(p_pd['html'], 'other')

    # =========================================================================
    # 2. CREATE /pokebonk/build-codes/
    # =========================================================================
    codes_table = table(
        ['Type', 'Status (v0.11.11)', 'Where to use'],
        [
            ('Promo / Gift codes', 'None', 'No redeem box in game'),
            ('Build codes (PBB1…)', 'Active', 'Builds → Import code / Rental (v0.11.15 Strategist Path)'),
        ]
    )
    bc_strip = _portrait_strip([
        (137, 'Porygon', 'Build codes carry moves, items & Relics'),
        (63, 'Abra', 'Popular Psychic Rental & PBB1 target'),
        (251, 'Celebi', 'Top Season 3–5 S-tier build template'),
    ])
    article(
        'build-codes',
        'PokeBonk Codes & Build Codes: Are There Promo Codes + PBB1 Import Guide',
        'PokeBonk Codes & Build Codes (PBB1)',
        'Check if PokeBonk has promo or gift codes (v0.11.11), and learn how to import PBB1 build codes, copy Rental builds and carry up to 3 Relics in a shared plan.',
        'No promo or gift codes exist in v0.11.11. Use PBB1 Build Codes via Builds → Import code, or copy top setups in Builds → Rental.',
        [
            ('codes-check', 'Promo codes vs. PBB1 Build Codes',
             codes_table + bc_strip +
             '<p>If you searched for free Stardust or Pokémon redeem codes, there is no coupon or gift-code redemption menu in the v0.11.26 client. Progress comes from Classic runs, Daily Rewards, Season Pass, Clan Raids, <a href="/pokebonk/season-5/#treasures-rental-clans">Hoenn Treasures</a>, and active events like <a href="/pokebonk/pokedefense/">Delibird’s Christmas (PokéDefense)</a>. From <strong>v0.11.15</strong>, registered accounts can also publish builds in <strong>Builds → Rental</strong> (with goal, level and style tags) to earn weekly Stardust and unlock <strong>35 Strategist Path cosmetics</strong> whenever other trainers win with them.</p>'),
            ('how-to-import', 'How to import a PBB1 build code',
             '<ol><li>Copy a valid PokeBonk build code (starts with <code>PBB1</code>) from a friend or community build share.</li><li>Open ' + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') + ' and go to <strong>Builds → Import code</strong>.</li><li>Paste the <code>PBB1…</code> string and confirm. The imported setup is saved directly into that Pokémon’s Build Plan.</li><li>Inspect the warning icons before starting a run: locked moves, missing items, or archived entries are flagged automatically so you know what is not yet unlocked on your account.</li></ol>'
             '<p class="note">Links created by our web <a href="/pokebonk/build-planner/">Build Planner</a> save drafts on Megabonk.org only—they are not native <code>PBB1</code> codes and cannot be pasted into the game’s Import code box.</p>'),
            ('what-travels', 'What travels inside a shared Build Code',
             table(
                 ['Plan component', 'Included in PBB1 / Share?', 'In-run behavior'],
                 [
                     ('Attacks & Favorites (★)', 'Yes (up to 4 Favorites)', 'Favorites pull from your Lab Affinity slots (5% Common up to 15% Legendary of shared-kit cards)'),
                     ('Fusions & Joins', 'Yes', "Bill's Machine highlights your planned fusion or Join pair"),
                     ('Items & Vitamins', 'Yes', 'Marked "In your plan" in Poké Balls and Meowth’s shop'),
                     ('Relics (up to 3)', 'Yes (v0.11.x)', 'Highlighted when choosing a Relic after sealing a Rift'),
                     ('Plan-specific Item Archive & Type filters', 'Yes', 'Overrides your general Lab Archive for that Pokémon only without changing other plans'),
                 ]
             )),
            ('rental-builds', 'Using Rental builds instead of codes',
             '<p>If you do not have a <code>PBB1</code> string, open <strong>Builds → Rental</strong> (or click <strong>Rent</strong> inside any Pokémon’s Build Plan). Rental lists top leaderboard builds for each Pokémon along with creator, rank and anything you still need to unlock. Pair Rental copies with our <a href="/pokebonk/builds/">48 copyable builds</a> and <a href="/pokebonk/archive/">Archive checklist</a> so wanted items are never accidentally excluded.</p>'),
        ],
        [],
        [('builds/', '48 copyable S & A tier builds'), ('archive/', 'Check plan-specific Item Archive'), ('relics-rifts/', 'See all 62 Relics for your plan')],
    )
    p_bc = pages[P + 'build-codes/']
    p_bc['html'] = re.sub(r'<figure>.*?</figure>', '', p_bc['html'], count=1, flags=re.S)
    # Move codes_table before first H2 so F1 codes format gate passes cleanly
    p_bc['html'] = p_bc['html'].replace('<section id="codes-check">', codes_table + '<section id="codes-check">', 1)
    p_bc['html'] = p_bc['html'].replace('<h2>Promo codes vs. PBB1 Build Codes</h2>' + codes_table, '<h2>Promo codes vs. PBB1 Build Codes</h2>', 1)
    p_bc['html'] = p_bc['html'].replace('https://megabonk.org/assets/pokebonk/forest-1280.webp', 'https://megabonk.org/assets/pokebonk/portraits/137.png')
    p_bc['html'] = _set_format(p_bc['html'], 'codes')

    # =========================================================================
    # 3. CREATE /pokebonk/mew/
    # =========================================================================
    mew_strip = _portrait_strip([
        (151, 'Mew', 'Requires all 78 other Kanto League members'),
        (144, 'Articuno', 'Kanto bird #1 (45 League + Forest Hard)'),
        (145, 'Zapdos', 'Kanto bird #2 (50 League + Desert clear)'),
        (146, 'Moltres', 'Kanto bird #3 (55 League + Desert Hard)'),
        (150, 'Mewtwo', '60 League + all 3 birds + Desert Hard'),
    ])
    mew_stats = table(
        ['Field', 'Mew (League #151, v0.11.11)'],
        [
            ('Unlock requirement', 'Capture all 78 other Kanto League members (includes Articuno, Zapdos, Moltres and Mewtwo)'),
            ('League join rule', 'Joins your League immediately once weakened in its encounter; Poké Ball throw is only needed to keep its Shiny'),
            ('Four-move kit', 'Psychic · Aura Sphere · Ancient Power · Moonblast'),
            ('Ultimate', '30% HP Psychic bubble shield + copies the Ultimate of a random League member (with Maturity: 2, then 3 in a row)'),
            ('Shiny rule', 'Per-account legendary shiny chance increases with every attempt until guaranteed'),
            ('Dedicated challenge', 'Win with Mew on all four Kanto maps: Viridian Forest, Rocky Desert, Storm Coast and Celestial Glacier'),
        ]
    )
    article(
        'mew',
        'How to Get Mew in PokeBonk: Unlock Requirement, Kit & Ultimate',
        'How to get Mew in PokeBonk',
        'Unlock Mew (#151) in PokeBonk by completing all 78 other Kanto League members, speed up missing catches with Wanted Pokémon in the Lab, and learn Mew’s Ultimate.',
        'To unlock Mew in PokeBonk, capture all 78 other Kanto League members (including Articuno, Zapdos, Moltres and Mewtwo). Once all 78 are in your League, Mew becomes eligible to appear and joins your League as soon as you weaken it—you only need a Poké Ball throw if you want to keep its Shiny.',
        [
            ('unlock', 'Mew unlock checklist and prerequisites',
             mew_stats + mew_strip +
             '<p>Because Mew sits at the top of the Kanto League chain, you cannot shortcut past the other Kanto legendaries. Complete <a href="/pokebonk/articuno/">Articuno</a> (45 members + Viridian Forest Hard + 2,500 freezes in one run), <a href="/pokebonk/zapdos/">Zapdos</a> (50 members + Rocky Desert clear + 3,000 rain KOs), <strong>Moltres</strong> (55 members + defeat Moltres in Rocky Desert Hard + 8,000 burns), and <a href="/pokebonk/mewtwo/">Mewtwo</a> (60 members + all three birds + Rocky Desert Hard) along the way to 78/79.</p>'),
            ('wanted-shortcut', 'Use the Lab Wanted Pokémon upgrade for the last missing entries',
             '<p>In v0.11.x, finishing the last 5–10 missing Kanto families is much faster with the <strong>Wanted Pokémon</strong> Lab upgrade (3 levels: 1,020 / 2,040 / 3,400 Stardust):</p>'
             '<ol><li>Open <strong>League</strong> and filter for uncaptured Kanto partners whose challenge is already complete (or check every requirement in our <a href="/pokebonk/unlocks/">League Unlocks tracker</a>).</li><li>Mark one missing Pokémon as <strong>Wanted</strong>. Its evolutionary line spawns earlier on its native maps and its capture encounter takes priority over other encounters.</li><li>Buy higher Wanted levels in the <a href="/pokebonk/lab/#affinity-wanted-flute">Lab</a> if a rare spawn keeps getting crowded out by common encounters.</li></ol>'),
            ('kit-ultimate', 'Mew’s kit, Ultimate and Shiny pity',
             '<p>Mew’s listed kit spans four types—<strong>Psychic</strong>, <strong>Aura Sphere</strong> (Fighting), <strong>Ancient Power</strong> (Rock) and <strong>Moonblast</strong> (Fairy)—making it naturally flexible for multi-type items like Beauty Scale or <a href="/pokebonk/build-codes/">PBB1 Build Plans</a> with Affinity favorites.</p>'
             '<p>When you trigger Mew’s Ultimate, a <strong>30% shield psychic bubble</strong> surrounds you and Mew copies the Ultimate of another random League member. Upgrading Maturity chains two and then three copied Ultimates in a row. For shiny hunters, Mew shares the legendary per-account shiny pity counter with Articuno, Zapdos, Moltres and Mewtwo: every attempt raises your shiny chance until guaranteed, and if you already own Mew, it returns when its shiny is due.</p>'),
            ('maps-challenge', 'Clearing all four Kanto maps with Mew',
             '<p>After unlocking Mew, its signature challenge asks you to win on all four Kanto maps—<strong>Viridian Forest</strong>, <strong>Rocky Desert</strong>, <strong>Storm Coast</strong> and <strong>Celestial Glacier</strong>. Use our <a href="/pokebonk/maps/">Maps & Portals guide</a> to plan guardian timings and portal exits on each map.</p>'),
        ],
        [],
        [('mewtwo/', 'Mewtwo unlock & build guide'), ('unlocks/', 'All League unlock requirements'), ('lab/#affinity-wanted-flute', 'Wanted Pokémon Lab upgrade')],
    )
    p_mew = pages[P + 'mew/']
    p_mew['html'] = re.sub(r'<figure>.*?</figure>', '', p_mew['html'], count=1, flags=re.S)
    p_mew['html'] = p_mew['html'].replace('https://megabonk.org/assets/pokebonk/forest-1280.webp', 'https://megabonk.org/assets/pokebonk/portraits/151.png')
    p_mew['html'] = _set_format(p_mew['html'], 'other')

    # =========================================================================
    # 4. CREATE /pokebonk/relics-rifts/
    # =========================================================================
    relic_rows = [
        (r['name'], r['rarity_name'], r['effect'], r['desc'])
        for r in relics
    ]
    relic_table_html = (
        '<div class="reference-filter" data-reference="relics">'
        '<label for="filter-relics">Search 62 Relics by name, rarity or effect</label>'
        '<input id="filter-relics" type="search" placeholder="Legendary, weather, shield, crit…">'
        f'<p data-result aria-live="polite">{len(relics)} rows</p>'
        + table(['Relic', 'Rarity', 'Passive', 'v0.11.11 Effect'], relic_rows)
        + '</div>'
    )
    rift_table = table(
        ['Rift mechanic', 'Controls & v0.11.11 Rules'],
        [
            ('How to get Incense', 'Dropped by Totems, Summoners, Guardians, challenge altars and some Alphas (carry up to 3 at once)'),
            ('Open a Rift', 'Press C to burn Incense and open a Common, Rare, Epic or Legendary Rift on your current map'),
            ('Fused Rift', 'When carrying all 3 Incenses, press X to combine them into a stronger Fused Rift'),
            ('Mythic Rift (v0.11.2+)', 'Rare Rift tier where you pick what it becomes from 4 cards (Calm to Reckless — higher risk, stronger reward)'),
            ('Sealing & Relic cap', 'Defeat the Rift Alpha to seal it and pick 1 of 3 Relics (up to 3 equipped Relics; Co-op Team Rifts let every player pick)'),
            ('Build Plan Relics', 'Mark up to 3 planned Relics in your Build Plan (travels in PBB1 build codes and highlights them during Rift picks)'),
        ]
    )
    rr_strip = _portrait_strip([
        (249, 'Lugia', 'Top Rift & Survival carry across Johto/Hoenn'),
        (150, 'Mewtwo', 'High-burst boss killer for Rift Alphas'),
        (145, 'Zapdos', 'Pairs well with Typhoon Eye weather Relics'),
    ])
    article(
        'relics-rifts',
        'PokeBonk Relics & Rifts Guide: All 62 Relics, Incense & Mythic Rifts',
        'PokeBonk Relics & Rifts (All 62 Relics)',
        'Complete v0.11.11 PokeBonk Relics database (all 62 Common to Legendary Relics), plus how to get Incense, open Rifts with C, fuse 3 Incenses with X and handle Mythic Rifts.',
        'Collect Incense from Totems, Summoners, Guardians or Alphas (max 3), press C to open a Rift (or X with 3 Incenses for a Fused Rift), and defeat the Rift Alpha to pick 1 of 3 Relics. You can carry up to 3 Relics per run, and v0.11.2 adds rare Mythic Rifts where you choose one of four risk-reward cards.',
        [
            ('how-rifts-work', 'How Incense, Rifts and Mythic Rifts work',
             rift_table + rr_strip +
             '<p>In Solo <a href="/pokebonk/survival/">Survival</a>, overflowing Rifts also open automatically starting at minute 8—if you ignore them and they overflow, the entire horde grows stronger. In Co-op, Team Rifts reward every player in the room with a Relic pick once the Alpha falls. From v0.9.21 onward, Rifts are wave-based and pressing <code>E</code> calls the next wave early if your build can handle the pace.</p>'),
            ('all-relics', f'All {len(relics)} Relics in v0.11.11',
             '<p>Filter the complete v0.11.11 Relic roster below (15 Common, 14 Uncommon, 13 Rare, 11 Epic and 9 Legendary, including the 15 new Season 5 Relics such as Eye of the Typhoon, Sky Scale, Blank Grimoire and Origin Tablet). You can tag up to 3 Relics inside your <a href="/pokebonk/build-codes/">Build Plan</a> so they stand out when a Rift opens.</p>'
             + relic_table_html),
            ('choosing-relics', 'Picking Relics for your build',
             '<ul><li><strong>Boss & Rift Alpha clearing:</strong> <em>Alpha Crown</em> (Epic, ×1.25 vs Bosses/Alphas) and <em>Rift Heart</em> (Legendary, Rifts always open Rare+ with 4 choices) snowball late runs fastest.</li><li><strong>Weather kits:</strong> <em>Eye of the Typhoon</em> calls your best matching weather every 30 s for 12 s, pairing cleanly with Rain/Sun builds.</li><li><strong>Few-move / Fusion builds:</strong> <em>Blank Grimoire</em> rewards empty move slots left open after fusing or forgetting moves at Hypno.</li><li><strong>Survivability:</strong> <em>Broken Aegis</em> (12% HP shield every 12 s) and <em>Crimson Fang</em> (crit heal 1% HP up to 4×/s) stabilize Nightmare and Endless Night.</li></ul>'),
        ],
        [],
        [('builds/', 'Pair Relics with 48 S/A tier builds'), ('build-codes/', 'Tag up to 3 Relics in PBB1 codes'), ('survival/', 'Survival overflowing Rift timings')],
        script='reference.js',
    )
    p_rr = pages[P + 'relics-rifts/']
    p_rr['html'] = re.sub(r'<figure>.*?</figure>', '', p_rr['html'], count=1, flags=re.S)
    p_rr['html'] = p_rr['html'].replace('https://megabonk.org/assets/pokebonk/forest-1280.webp', 'https://megabonk.org/assets/pokebonk/portraits/249.png')
    p_rr['html'] = _set_format(p_rr['html'], 'other')

    # =========================================================================
    # 5. UPDATE EXISTING PAGES (preserve all original TDK / H1 / canonical!)
    # =========================================================================
    def prepend_section(slug, anchor, heading, body_html):
        page = pages[P + slug + '/']
        block = section(anchor, heading, body_html)
        if f'id="{anchor}"' in page['html']:
            return
        page['html'] = re.sub(r'(<article\b[^>]*>)', lambda m: m[1] + block, page['html'], count=1)
        page['html'] = page['html'].replace(
            '<strong>On this page</strong>',
            f'<strong>On this page</strong><a href="#{anchor}">{e(heading)}</a>',
            1
        )

    # U1: /pokebonk/lab/ — Affinity 18-level matrix, Wanted Pokémon, White Flute
    aff_rows = [
        ('Lv 0', 'Common, Common', '2 slots (5% each)', '0'),
        ('Lv 1–2', 'Uncommon ×2', '2 slots upgraded', '240 / 270'),
        ('Lv 3', 'Uncommon ×2, Common', '3rd slot unlocked', '305'),
        ('Lv 4–6', 'Rare ×2, Uncommon', '3 slots upgraded', '345 / 390 / 440'),
        ('Lv 7', 'Rare ×2, Uncommon, Common', '4th slot unlocked', '495'),
        ('Lv 8–11', 'Epic ×2, Rare, Uncommon', '4 slots upgraded', '560 – 715'),
        ('Lv 12–15', 'Legendary ×2, Epic, Rare', 'Top slots hit 15%', '810 – 1,165'),
        ('Lv 16–18', 'Legendary ×4', 'All 4 slots at 15%', '1,315 / 1,490 / 1,680 / 1,900'),
    ]
    prepend_section(
        'lab',
        'affinity-wanted-flute',
        'v0.11 Lab upgrades: Affinity, Wanted Pokémon & White Flute',
        '<p>Season 4–5 added three major Lab upgrades to the 27-upgrade roster (all English names and prices synced to v0.11.1 below):</p>'
        '<ul>'
        '<li><strong>Affinity (18 levels, 240–1,900 Stardust/level):</strong> Upgrades the slots for your <strong>Favorite moves (★)</strong> in each Pokémon’s Build Plan (moves from other kits or evolution lines). Slot rates scale from <strong>5% (Common)</strong> up to <strong>15% (Legendary)</strong> of shared-kit cards, filled in order so your first Favorite gets the strongest slot.</li>'
        '<li><strong>Wanted Pokémon (3 levels: 1,020 / 2,040 / 3,400 Stardust):</strong> Mark a missing Pokémon in your League so its evolutionary line spawns earlier on its native maps and its capture encounter arrives ahead of others—ideal for finishing the 78 Kanto members needed for <a href="/pokebonk/mew/">Mew</a>.</li>'
        '<li><strong>White Flute (5 levels: 255 / 385 / 575 / 860 / 1,290 Stardust):</strong> Moved from the item pool into the Lab as a toggleable upgrade giving <strong>+12% enemies, +10% XP and +5 Luck per level</strong>. Turn it off anytime when pushing high-difficulty bosses.</li>'
        '</ul>'
        + table(['Affinity level', 'Slot rarities', 'Key milestone', 'Stardust / level'], aff_rows)
        + '<p><em>Tip for Lab priority:</em> Unlock <strong>4th Move</strong> (1,275), <strong>Fourth Option</strong> (2,550) and <strong>Archive Lv 1</strong> (510) first, then invest in <strong>Affinity Lv 3–7</strong> once you start using <a href="/pokebonk/build-codes/">PBB1 Build Plans</a> with off-kit Favorites.</p>'
    )

    # U2: /pokebonk/updates/ — Season 5 v0.11.0–0.11.26 highlights
    prepend_section(
        'updates',
        'season-five',
        'Season 5 highlights (v0.11.0 – v0.11.26)',
        '<p>PokeBonk is currently on <strong>Season 5 (v0.11.26)</strong>. For the full walkthrough of Hoenn maps, Day Care, Mega vs Max and Versus, open the dedicated <a href="/pokebonk/season-5/">Season 5 guide →</a>. Major additions since Season 3:</p>'
        '<ul>'
        '<li><strong>Day Care &amp; Rental revamp (v0.11.15–v0.11.26):</strong> Offline Friendship growth by the clock, Poffins (+40% favorite flavor / +20% other for 6 h), Cook controls, Egg parents &amp; Nest, Pokédex guest sorting, pause-screen fusion plan, Survival boss-fight autosave, and revamped <strong>Builds → Rental</strong> with 35 Strategist Path cosmetics. <a href="/pokebonk/season-5/#day-care">Day Care &amp; Strategist guide →</a></li>'
        '<li><strong>Hoenn Treasures &amp; Sootopolis/Rayquaza tuning (v0.11.17–v0.11.21):</strong> Six new Hoenn Treasures wheels (3D frames, auras, 6 gems + 7th set gem), longer meteorite-crack window on Rayquaza, and wall/building collision fixes on Route 119, Whirl Grotto and Sootopolis City.</li>'
        '<li><strong>Delibird’s Christmas &amp; PokéDefense (v0.11.9–v0.11.14):</strong> 5-world, 35-level tower defense mode with 18 evolving towers, 50-level free Christmas Pass, The Great Blizzard leaderboard, plus v0.11.13–v0.11.14 balance fixes for levels 1-6 &amp; 3-7 and a reload indicator. <a href="/pokebonk/pokedefense/">Read the PokéDefense guide →</a></li>'
        '<li><strong>Hoenn 386, 4 new maps, 22 Megas &amp; Clan Raids (v0.11.0):</strong> Gen 3 Hoenn roster (386 total species), four new maps (all in Versus), 22 new Mega Evolutions + Primal Kyogre/Groudon, Tournament Lab and Clan Raids.</li>'
        '<li><strong>Mythic Rifts, 15 new Relics &amp; Lab QOL (v0.11.0–v0.11.11):</strong> Mythic Rifts (4 risk-reward cards), 62 total Relics (<a href="/pokebonk/relics-rifts/">Relics database →</a>), White Flute moved to Lab, Wanted Pokémon, Affinity (18 levels) and up to 3 Relics in <a href="/pokebonk/build-codes/">PBB1 Build Codes</a>.</li>'
        '</ul>'
    )

    # U3: /pokebonk/mewtwo/ — Mewtwo Build section
    prepend_section(
        'mewtwo',
        'mewtwo-build',
        'Best Mewtwo build setup (kit, stats & Relics)',
        '<p>Once Mewtwo joins your League, build around its four Special Psychic attacks—<strong>Psycho Cut</strong>, <strong>Psystrike</strong>, <strong>Prismatic Laser</strong> and <strong>Psycho Boost</strong>:</p>'
        '<ul>'
        '<li><strong>Core scaling:</strong> Stack <strong>Calcium</strong> (Special damage), Cooldown/Attack Speed, Crit and Area so Psystrike and Prismatic Laser delete elites before they close distance.</li>'
        '<li><strong>Build Plan & Affinity:</strong> If you add an off-kit utility or defensive move as a Favorite (★) in Mewtwo’s Build Plan, place it in your highest <a href="/pokebonk/lab/#affinity-wanted-flute">Affinity</a> slot so it appears early.</li>'
        '<li><strong>Recommended Relics:</strong> Pair Mewtwo with <em>Alpha Crown</em> (×1.25 boss/Alpha damage), <em>Crimson Fang</em> (crit sustain) or <em>Lookout’s Lens</em> (×1.2 damage past 9 m) from <a href="/pokebonk/relics-rifts/">Rifts</a>.</li>'
        '<li><strong>Next legendary:</strong> Mewtwo is one of the 78 Kanto League members required to unlock <a href="/pokebonk/mew/">Mew (#151)</a>.</li>'
        '</ul>'
    )

    # U4: /pokebonk/items-vitamins/ — How to use items & best picks
    prepend_section(
        'items-vitamins',
        'how-to-use-items',
        'How to use items in PokeBonk & best items by goal',
        '<p><strong>Items in PokeBonk are passive—you do not press a key to activate them.</strong> Once picked from a Poké Ball, boss drop or Meowth’s shop, an item applies automatically for the rest of the run and stacks up to its copy cap. Items you do not want can be excluded in the <a href="/pokebonk/archive/">Archive</a> (or per-Pokémon inside your <a href="/pokebonk/build-codes/">Build Plan</a>).</p>'
        '<p><strong>v0.11 note:</strong> <em>White Flute</em> was removed from the in-run item pool and moved to the <a href="/pokebonk/lab/#affinity-wanted-flute">Lab</a> as a 5-level toggleable upgrade (+12% enemies, +10% XP, +5 Luck per level).</p>'
        + table(
            ['Run goal', 'What to prioritize first', 'Why it works'],
            [
                ('Pure damage', 'Match Physical (Protein) or Special (Calcium) to your kit + Crit/Attack Speed items', 'Same-source bonuses add; different sources (items × vitamins × Relics) multiply'),
                ('Survival & Nightmare', 'Armor, Max HP/Shield items + lifesteal/regen before late waves', 'Prevents one-shots from Rift Alphas and Endless Night elites'),
                ('Multi-type & status kits', 'Type-matching items, Beauty Scale (varied types) and Status Chance', 'Triggers elemental reactions and unlocks status challenges faster'),
                ('Rift & late scaling', 'Luck items + up to 3 planned Relics from Rifts', 'Raises card, Poké Ball and Relic rarity from early waves (<a href="/pokebonk/relics-rifts/">Relics list →</a>)'),
            ]
        )
    )

    # U5: /pokebonk/mobile/ — Offline play & controller troubleshooting
    prepend_section(
        'mobile',
        'offline-controller',
        'Can you play PokeBonk offline? Plus controller support fixes',
        '<p><strong>No—PokeBonk cannot be played fully offline.</strong> Both the browser version and the desktop/Android apps load game sessions and save progress (including Guest sessions, Build Plans and leaderboards) through the live server. If you lose connection mid-run, keep the tab open and use <strong>Continue</strong> once your connection returns so your last autosave restores.</p>'
        '<p><strong>Controller support & fixes:</strong> PokeBonk supports gamepads on desktop and mobile browsers (with v0.9.23 making the controller <strong>Back</strong> button close open menus). If your controller stops responding:</p>'
        '<ol><li>Press a face button after the canvas loads so the browser registers the gamepad API.</li><li>Open <strong>Settings → Controls</strong> and confirm the input mode is not locked to touch-only or stale custom bindings.</li><li>On mobile or Steam Deck, avoid switching apps mid-wave; if the virtual stick or gamepad freezes after a notification, pause and refocus the game viewport before refreshing.</li></ol>'
    )

    # U6: /pokebonk/great-expedition/ — Ended event notice
    prepend_section(
        'great-expedition',
        'event-ended',
        'Event status: Great Expedition ended November 19, 2026',
        '<p><strong>The Great Expedition event window closed on November 19, 2026 (17:30 UTC)</strong>, followed by its 14-day reward claim period. The active seasonal event in v0.11.11 is now <a href="/pokebonk/pokedefense/">Delibird’s Christmas & PokéDefense</a> (50-level free Christmas Pass and tower defense mode). Keep the extraction and insurance rules below for reference if the Expedition returns in a future season.</p>'
    )

    # U7: /pokebonk/ko/beginners-guide/ — Korean Tier / Lab(연구소) / Season 5 quick hub
    prepend_section(
        'ko/beginners-guide',
        'ko-season-five',
        '시즌 5(v0.11.11) 핵심: 티어표·연구소(Lab)·크리스마스 이벤트·빌드 코드',
        '<p>2026년 12월 기준 원작은 <strong>시즌 5 (v0.11.11)</strong>입니다. 한국어 검색에서 가장 많이 찾는 핵심 가이드를 바로 확인하세요:</p>'
        '<ul>'
        '<li><strong>티어표 & 추천 빌드:</strong> 전체 138종 리그 파트너 티어는 <a href="/pokebonk/tier-list/">티어 리스트(영어)</a>, 바로 복사할 수 있는 S/A티어 48종 빌드는 <a href="/pokebonk/builds/">베스트 빌드(영어)</a>에서 확인하세요.</li>'
        '<li><strong>연구소(Lab) 업그레이드:</strong> 4번째 기술 슬롯(1,275), 4번째 선택지(2,550)를 우선 해금한 뒤, 시즌 5 신규 업그레이드인 <strong>Affinity(친밀도 18단계)</strong>·<strong>Wanted Pokémon(지명 수배 3단계)</strong>·<strong>White Flute(하얀 비드로 5단계)</strong>를 올리세요. <a href="/pokebonk/lab/">연구소 계산기 및 전체 비용표 →</a></li>'
        '<li><strong>프로모션 코드 / 빌드 코드:</strong> 무료 쿠폰(기프트 코드)은 없으며, 대신 <code>Builds → Import code</code>에서 <code>PBB1…</code> 빌드 코드를 불러오거나 Rental 빌드를 복사할 수 있습니다. <a href="/pokebonk/build-codes/">빌드 코드 사용법 →</a></li>'
        '<li><strong>진행 중인 이벤트:</strong> 대원정(Great Expedition)은 11월 19일 종료되었고, 현재는 <strong>딜리버드의 크리스마스 & 포케디펜스(PokéDefense)</strong> 타워 디펜스와 무료 50레벨 크리스마스 패스가 진행 중입니다. <a href="/pokebonk/pokedefense/">포케디펜스 공략 →</a></li>'
        '</ul>'
    )

    ctx['DATE'], ctx['VERSION'] = old_date, old_ver
