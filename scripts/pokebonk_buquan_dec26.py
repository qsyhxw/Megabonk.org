"""December 26, 2026 PokeBonk completion (PB-BUQUAN-1226, v0.11.50 / build my3fvmwl):
- CREATE /pokebonk/collapse/ (Survival 60:00 drain, Final Swarm 8-10m drain, Retreat Portal +50% Stardust & Expedition)
- CREATE /pokebonk/overtime/ (Post-sanctuary 6-24 rounds, exact multipliers, all 6 Challenge Seals, 6 Tide Boons & rewards)
- CREATE /pokebonk/legendaries/ (All 21 Kanto/Johto/Hoenn Legendaries & Mythicals unlock requirements, maps & capture rules)
- CREATE /pokebonk/bag/ (All 9 pre-run Bag consumables, daily Stardust shop scaling, Big Bag 4,000 Stardust & Everstone)
- UPDATE /maps/ (Spectral Mist 45s event & all 4 zone events), /move-fusions/ (Spectral Mist redirect),
  /abra-build/ (Magic Guard ground-hazard immunity & -30% projectile/AOE boundary),
  /troubleshooting/ (Retry error triage + v0.11.50 fixes), /cheats/ (PokeBonk Mods / Mod Menu / Mod APK policy),
  /pokemon/ (Season 5 386 Pokédex scope & links), /mobile/ (Official Windows/macOS/Linux/Android app install guide),
  /zh/beginners-guide/ (Chinese official website pokebonk.com & app downloads), /beginners-guide/ (pokebonk.com + App menu),
  /updates/ & /season-5/ (v0.11.49-v0.11.50 hotfixes), plus cross-links on /survival/, /how-to-win/, /unlocks/,
  /how-to-catch-pokemon/, /lab/.
"""
from html import escape as e
import re

DATE = 'December 26, 2026'
VERSION = 'v0.11.50'


def _replace_once(html, old, new, label):
    if old not in html:
        raise RuntimeError(f'Missing expected patch target [{label}]: {old[:120]!r}')
    return html.replace(old, new, 1)


def _sub_once(pattern, repl, html, label, flags=0):
    out, count = re.subn(pattern, repl, html, count=1, flags=flags)
    if count < 1:
        raise RuntimeError(f'Regex patch target not matched [{label}]: {pattern!r}')
    return out


def _portrait_strip(items):
    """Render a compact strip of local 96x96 portraits at 64x64 (zero upscaling)."""
    cards = []
    for pid, name, note, alt in items:
        cards.append(
            '<div style="display:flex;align-items:center;gap:10px;padding:8px 12px;border:1px solid rgba(24,45,66,.16);border-radius:10px;background:#fff">'
            f'<img src="/assets/pokebonk/portraits/{pid:03d}.png" width="64" height="64" style="width:64px;height:64px;object-fit:contain;flex:0 0 64px" loading="lazy" alt="{e(alt)}">'
            f'<div><strong>{e(name)}</strong><br><small>{e(note)}</small></div></div>'
        )
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:14px 0">' + ''.join(cards) + '</div>'


def _set_format(html, fmt):
    if 'data-format=' in html:
        return re.sub(r'data-format="[^"]*"', f'data-format="{fmt}"', html, count=1)
    return _replace_once(html, '<body ', f'<body data-format="{fmt}" ', f'set-format-{fmt}')


def _finalize_new_page(page, og_img_path, fmt):
    page['html'] = _sub_once(r'<figure>.*?</figure>', '', page['html'], f'strip-default-figure-{fmt}', flags=re.S)
    page['html'] = _replace_once(
        page['html'],
        'https://megabonk.org/assets/pokebonk/forest-1280.webp',
        f'https://megabonk.org{og_img_path}',
        f'og-image-{fmt}',
    )
    page['html'] = _set_format(page['html'], fmt)


def _prepend_section(pages, P, section, slug, anchor, heading, body_html):
    page = pages[P + slug + '/']
    if f'id="{anchor}"' in page['html']:
        return
    block = section(anchor, heading, body_html)
    page['html'] = _sub_once(r'(<article\b[^>]*>)', lambda m: m[1] + block, page['html'], f'prepend-{slug}-{anchor}')
    page['html'] = _replace_once(
        page['html'],
        '<strong>On this page</strong>',
        f'<strong>On this page</strong><a href="#{anchor}">{e(heading)}</a>',
        f'toc-{slug}-{anchor}',
    )


def apply_buquan_dec26(ctx):
    P, pages, article, table, section, ext = (
        ctx['P'], ctx['PAGES'], ctx['article'], ctx['table'], ctx['section'], ctx['ext']
    )
    old_date, old_ver = ctx['DATE'], ctx['VERSION']
    ctx['DATE'], ctx['VERSION'] = DATE, VERSION

    # =========================================================================
    # 1. CREATE /pokebonk/collapse/
    # =========================================================================
    collapse_modes_table = table(
        ['Mode / situation (v0.11.50)', 'When Collapse starts', 'HP drain formula', 'Healing penalty & exit rule'],
        [
            ('Survival (Endless)', '60:00 (3,600 s); accelerates sharply past 90:00 (5,400 s)', '0.05% max HP/s × 1.12^(min past 60) × 1.5^(min past 90)', 'Healing scales linearly from 100% at 60:00 down to 0% at 90:00. Take a Retreat Portal (opens from 40:00) for +50% Stardust'),
            ('Classic Final Swarm (Zones 1–2)', '8:00 (480 s) after Final Swarm begins', '0.15% max HP/s × 2.4^(min past trigger)', 'Healing drops toward a 50% floor over 240 s; cross the exit portal to stop the drain'),
            ('Classic Final Swarm (Zone 3)', '10:00 (600 s) after Final Swarm begins', '0.15% max HP/s × 2.4^(min past trigger)', 'Healing drops toward a 50% floor over 240 s; cross the portal into the Sanctuary instead of endless farming'),
            ('Great Expedition / Safari', '25:00 hard map collapse (after 20:00 Red Night / Stampede)', 'Instant run wipe for anyone still inside at 25:00', 'Extract via Pidgeot or Safari Car before 25:00; Escape Rope stops working once the Collapse hits'),
            ('Cave / Tin Tower / Boss collapse', 'Environmental or boss stagger event', 'Not a global HP drain—stalactite fall, cracking roof tiles (Ho-Oh Phase 3) or boss stagger window (Mewtwo / Flareon)', 'Step off glowing tiles or stalactite markers; punish staggered bosses during their vulnerability window'),
        ]
    )

    survival_drain_table = table(
        ['Survival clock', 'HP drain per second', 'Healing effectiveness', 'Recommended action'],
        [
            ('40:00 – 59:59', '0% HP/s (Apocalypse active)', '100% (Apocalypse modifiers apply)', 'Retreat Portal opens every 5 minutes for 45 s—use it whenever you want to bank +50% Stardust safely'),
            ('60:00 (Collapse starts)', '0.05% max HP/s', '100% → declining', 'Prepare your exit window; rescues are capped at 3 per run'),
            ('70:00 (+10 min)', '~0.16% max HP/s', '66.7%', 'Sustained healing still covers chip damage, but elites and Apocalypse scaling spike together'),
            ('80:00 (+20 min)', '~0.48% max HP/s', '33.3%', 'Take the next Retreat Portal unless you are explicitly pushing a leaderboard time record'),
            ('90:00 (+30 min)', '~1.50% max HP/s', '0% (all healing disabled)', 'Hard ceiling: drain multiplies by an extra ×1.5 per minute past 90:00 with zero healing'),
        ]
    )

    collapse_strip = _portrait_strip([
        (143, 'Snorlax', 'High HP and sustain extend Survival runs up to the 60:00 Collapse', 'Snorlax icon for PokeBonk Survival Collapse endurance'),
        (150, 'Mewtwo', 'Staggered boss "collapses" are damage windows, separate from the timer drain', 'Mewtwo icon for PokeBonk boss collapse vs timer Collapse'),
        (250, 'Ho-Oh', 'Phase 3 Tin Tower cracking roof tiles collapse if you stand on them', 'Ho-Oh icon for Tin Tower tile collapse cue'),
        (132, 'Ditto', 'Retreat Portals open from 40:00 every 5 minutes for 45 seconds (+50% Stardust)', 'Ditto icon for PokeBonk Retreat Portal timing'),
    ])

    collapse_faq = [
        (
            'What is Collapse in PokeBonk?',
            'Collapse is PokeBonk\'s anti-infinite-farming health drain mechanic. In Survival mode it triggers at 60:00, starting at 0.05% max HP/s, scaling ×1.12 per minute (and an extra ×1.5 per minute past 90:00) while reducing healing linearly to 0% by 90:00. In Classic Final Swarm it triggers after 8 minutes (Zones 1–2) or 10 minutes (Zone 3) at 0.15% max HP/s × 2.4 per minute.',
        ),
        (
            'How do you survive or escape Collapse in PokeBonk?',
            'You cannot out-heal Collapse indefinitely because healing drops to 0% at 90:00 in Survival and drain compounds exponentially. In Survival, step through the Retreat Portal (which opens for 45 seconds every 5 minutes starting at 40:00) to keep your leaderboard time and KOs plus +50% Stardust. In Classic Final Swarm, step through the exit portal as soon as Collapse starts.',
        ),
        (
            'Is Collapse a status reaction in PokeBonk?',
            'No. Collapse is a late-run timer drain (and a 25:00 map wipe in Great Expedition / Safari), not an elemental status reaction. For status combos like Melt, Vaporize or Overload, use our Status Reactions guide.',
        ),
    ]
    collapse_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in collapse_faq)

    article(
        'collapse',
        'PokeBonk Collapse Guide: Survival, Final Swarm & Retreat',
        'What Is Collapse in PokeBonk? Drain Formulas & Escape Rules',
        'Exact PokeBonk v0.11.50 Collapse drain formulas for Survival (60:00) and Final Swarm (8–10m), healing decay, Retreat Portal (+50% Stardust) and Expedition.',
        'Collapse in PokeBonk (v0.11.50) is an escalating max-HP drain that ends infinite farming. In Survival it starts at 60:00 (0.05% HP/s, ×1.12/min, healing fades to 0% by 90:00); in Classic Final Swarm it starts 8 minutes into Zones 1–2 or 10 minutes into Zone 3 (0.15% HP/s, ×2.4/min). Escape via the Survival Retreat Portal (+50% Stardust) or the Classic exit portal.',
        [
            ('all-collapse-types', 'Every Collapse trigger in PokeBonk (v0.11.50)',
             '<p>Players run into the word <strong>Collapse</strong> in four different places across PokeBonk. Use the table below to match the exact rule to the mode you are playing:</p>'
             + collapse_modes_table + collapse_strip),
            ('survival-collapse', 'Survival Collapse (60:00–90:00) & Retreat Portal math',
             '<p>Survival was reworked to cap infinite runs with three linked limits: <strong>3 rescues max per run</strong>, a <strong>Retreat Portal</strong> from minute 40, and the <strong>Collapse</strong> starting at minute 60 (3,600 s). Note that Collapse is a percentage drain on your maximum HP—stacking raw Max HP does not reduce the percentage lost per second.</p>'
             + survival_drain_table +
             '<ul>'
             '<li><strong>Retreat Portal schedule:</strong> First opens at <strong>40:00</strong> (2,400 s), then reopens every <strong>5 minutes</strong> (300 s) for <strong>45 seconds</strong>. Entering it counts as an <em>Honourable retreat</em>: your time and KOs still post to the leaderboard, and your Stardust payout is multiplied by <strong>×1.5 (+50% Stardust)</strong>.</li>'
             '<li><strong>Jump &amp; rescue limits:</strong> Jumps recharge on the ground (0.8 s standard / 0.5 s fast), and Survival caps revives/rescues at <strong>3 per run</strong>.</li>'
             '<li><strong>Planning your full Survival route:</strong> Pair this with the 8–40 minute milestones and Pacts in our <a href="/pokebonk/survival/">Survival Mode Guide →</a>.</li>'
             '</ul>'),
            ('final-swarm-collapse', 'Classic Final Swarm Collapse (why endless farming stops)',
             '<p>In Classic mode, staying inside the <strong>Final Swarm</strong> after the zone timer ends no longer lets you farm XP or KOs forever:</p>'
             '<ul>'
             '<li><strong>Trigger delay:</strong> <strong>8:00 (480 s)</strong> into the Final Swarm in Zone 1 and Zone 2, or <strong>10:00 (600 s)</strong> into the Final Swarm in Zone 3.</li>'
             '<li><strong>Fast exponential ramp:</strong> Starts at <strong>0.15% max HP/s</strong> and multiplies by <strong>×2.4 every minute</strong>—much steeper than Survival—while healing drops over 4 minutes (240 s) down to a <strong>50% floor</strong>.</li>'
             '<li><strong>What to do:</strong> Grab your final level-ups and step through the zone portal before the drain outpaces your recovery. If you want safe post-boss KO multiplier farming instead, finish the Sanctuary boss and enter <a href="/pokebonk/overtime/">Overtime →</a>.</li>'
             '</ul>'),
            ('other-collapses', 'Expedition collapse vs. Reactions & Boss staggers',
             '<p>Two common mix-ups explain why players search for Collapse in the wrong place:</p>'
             '<ul>'
             '<li><strong>Not an elemental reaction:</strong> PokeBonk has no status reaction named Collapse—for elemental combos (Melt, Vaporize, Superconduct, etc.), see <a href="/pokebonk/reactions/">Status Reactions →</a>.</li>'
             '<li><strong>Great Expedition / Safari (25:00):</strong> Red Night or Stampede starts at <strong>20:00</strong>, and at <strong>25:00</strong> the map collapses outright, knocking out anyone still inside (Escape Rope stops working during the collapse). See <a href="/pokebonk/great-expedition/">Great Expedition →</a>.</li>'
             '<li><strong>Boss "collapses" message:</strong> Messages like <em>"Without its pylons, Mewtwo collapses"</em> or <em>"Gyarados collapses on a sandbar"</em> mean the boss is staggered and taking bonus damage—push DPS immediately.</li>'
             '</ul>'),
            ('faq', 'PokeBonk Collapse FAQ', collapse_faq_html),
        ],
        [],
        [
            ('survival/', 'Survival milestones, Pacts & Apocalypse'),
            ('overtime/', 'Overtime post-sanctuary rounds & Seals'),
            ('how-to-win/', 'How to finish a Classic run & exit portal'),
            ('great-expedition/', 'Great Expedition extraction timing'),
        ],
    )
    _finalize_new_page(pages[P + 'collapse/'], '/assets/pokebonk/portraits/143.png', 'other')

    # =========================================================================
    # 2. CREATE /pokebonk/overtime/
    # =========================================================================
    ot_mult_table = table(
        ['Overtime round (30 s each)', 'Base KO multiplier', 'With 9 Challenge Seals (+0.9)', 'With 12 Seals max (+1.2) + High Tide (+0.5)', 'Arena pressure'],
        [
            ('Round 1 (0:00 – 0:30)', '×1.25', '×2.15', '×2.45 (×2.95 with High Tide)', 'Initial 30 s horde wave; exit portal stays open to cash out'),
            ('Round 2 (0:30 – 1:00)', '×1.50', '×2.40', '×2.70 (×3.20 with High Tide)', 'First Tide Boon choice offered every 2 rounds'),
            ('Round 3 (1:00 – 1:30)', '×2.00', '×2.90', '×3.20 (×3.70 with High Tide)', 'Arena ring begins closing at 90 s (1:30) toward 40% radius'),
            ('Round 4 (1:30 – 2:00)', '×2.50', '×3.40', '×3.70 (×4.20 with High Tide)', 'Tide HP drain starts at 120 s (2:00) and doubles in growth'),
            ('Round 5 (2:00 – 2:30)', '×3.00', '×3.90', '×4.20 (×4.70 with High Tide)', 'Elites scale up every 20 s; healing floor moves toward 50%'),
            ('Round 6 (2:30 – 3:00)', '×4.00', '×4.90', '×5.20 (×5.70 with High Tide)', 'Completing Round 6 awards +120 bonus Stardust & Overtime achievements'),
            ('Rounds 7 – 24 (endless push)', '+1.0 per round (×5.0 to ×22.0)', '+0.9 on every round', '+1.7 on every round', 'Hard cap at 24 rounds (12:00); extreme late scaling past 8:00 (480 s)'),
        ]
    )

    seals_table = table(
        ['Challenge Seal (v0.11.50)', 'Boss modifier', 'Where available', 'Reward if kept until boss falls'],
        [
            ('Fury Seal (Sello Furia)', 'Boss wakes already enraged: Fury attacks and escorts trigger faster from second one', 'Zone Guardians only (not Sanctuary Legendary)', '+1 Great Ball · +15 Stardust · +0.1 Overtime multiplier'),
            ('Swift Seal (Sello Agilidad)', 'Boss attacks 25% faster and its telegraph warnings last less time', 'Guardians & Sanctuary boss', '+1 Great Ball · +15 Stardust · +0.1 Overtime multiplier'),
            ('Heal-Block Seal (Sello Anticura)', 'While the boss lives, your healing is cut to one quarter (25%)', 'Guardians & Sanctuary boss', '+1 Great Ball · +15 Stardust · +0.1 Overtime multiplier'),
            ('Horde Seal (Sello Horda)', 'Waves of elite wild Pokémon spawn every few seconds during the fight', 'Guardians & Sanctuary boss', '+1 Great Ball · +15 Stardust · +0.1 Overtime multiplier'),
            ('Clock Seal (Sello Reloj)', 'Defeat the boss before the timer expires or you lose the rewards of all seals placed on it', 'Guardians & Sanctuary boss', '+1 Great Ball · +15 Stardust · +0.1 Overtime multiplier'),
            ('Double Team Seal (Sello Doble Equipo)', 'At 50% HP, two elite copies of the boss spawn', 'Guardians & Sanctuary boss', '+1 Great Ball · +15 Stardust · +0.1 Overtime multiplier'),
        ]
    )

    boons_table = table(
        ['Overtime Tide card (every 2 rounds)', 'Type', 'Exact effect (v0.11.50)'],
        [
            ('Dike (Dique)', 'Safety (Hold)', 'The Overtime tide drains 30% less HP (×0.7 drain)'),
            ('Spring (Manantial)', 'Safety (Hold)', 'Your healing counts double against the Overtime tide'),
            ('Breakwater (Rompeolas)', 'Safety (Hold)', 'The sanctuary ring only shrinks to 60% radius instead of 40%'),
            ('High Tide (Pleamar)', 'Risk / Score', '+0.5 KO multiplier from this round onward, but tide drain increases by +25%'),
            ('Golden Bait (Cebo dorado)', 'Risk / Score', 'Elite waves arrive twice as large (more KOs for the leaderboard, twice the pressure)'),
            ('Current (Corriente)', 'Risk / Score', 'Horde spawns with -25% HP (faster clears) but deals +50% damage'),
        ]
    )

    ot_strip = _portrait_strip([
        (150, 'Mewtwo', 'Beat the Sanctuary Legendary first—then touch the burning shrine to start Overtime', 'Mewtwo icon for PokeBonk Sanctuary boss before Overtime'),
        (146, 'Moltres', 'Place up to 3 Challenge Seals per boss (max 12 kept) for +1.2 Overtime multiplier', 'Moltres icon for PokeBonk Challenge Seals'),
        (145, 'Zapdos', 'Finish 6 rounds with 9+ Seals kept to unlock the 2,000 Stardust feat achievement', 'Zapdos icon for 9-Seal Overtime achievement'),
        (144, 'Articuno', 'Step through the exit portal anytime during Overtime to bank your bonus KOs', 'Articuno icon for cashing out Overtime via the exit portal'),
    ])

    ot_faq = [
        (
            'How do you start Overtime in PokeBonk?',
            'Beat the final Sanctuary boss in a standard Classic run (not Daily Mutation, Duel, Lavender Tower, Endless or Expedition). After throwing your Poké Ball at the Legendary (or letting it go), the central shrine reignites—interact with the burning shrine to start Overtime, or walk straight through the exit portal to finish without Overtime.',
        ),
        (
            'What happens if you die during Overtime in PokeBonk?',
            'You still keep your Classic map victory and clear credit, but you lose the Overtime KO multiplier bonus. To lock in your Overtime KOs safely, step into the exit portal before you fall.',
        ),
        (
            'How do Challenge Seals boost Overtime?',
            'Before waking each Guardian or Sanctuary boss, you can attach up to 3 Challenge Seals (capped at 12 kept seals per run). Every seal you keep without breaking the Clock Seal grants +1 Great Ball, +15 Stardust, and +0.1 added to every single round of Overtime.',
        ),
    ]
    ot_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in ot_faq)

    article(
        'overtime',
        'PokeBonk Overtime & Challenge Seals Guide (v0.11.50)',
        'PokeBonk Overtime & Challenge Seals: Multipliers, Boons & Cash-Out',
        'How PokeBonk Overtime works after the sanctuary boss: 6 to 24 rounds, exact KO multipliers (1.25×–4×+), all 6 Challenge Seals, 6 tide boons and rewards.',
        'Overtime in PokeBonk (v0.11.50) is an optional post-boss horde mode triggered by touching the reignited Sanctuary shrine after a Classic clear. Survive six 30-second rounds (up to 24 max) for escalating KO leaderboard multipliers (×1.25 to ×4.0+ base), +30 Stardust per round and +120 bonus Stardust at Round 6—plus +0.1 multiplier per kept Challenge Seal.',
        [
            ('how-overtime-works', 'How Overtime works & exact KO multipliers (v0.11.50)',
             '<p>Overtime is available after beating the Sanctuary Legendary in standard Classic runs (solo or co-op). First throw your Poké Ball at the weakened Legendary if eligible, then choose between leaving through the portal immediately or touching the burning shrine to launch <strong>Overtime</strong>. You can cash out through the portal at any moment—if you fall inside Overtime, your Classic victory still counts, but you forfeit the Overtime bonus.</p>'
             + ot_mult_table + ot_strip +
             '<p><strong>Stardust rewards:</strong> Each cleared 30-second round pays <strong>+30 Stardust</strong>, clearing all <strong>6 core rounds</strong> pays an extra <strong>+120 Stardust</strong> (never lost even if you fall in later rounds), and each kept Challenge Seal pays <strong>+15 Stardust</strong> plus <strong>+1 Great Ball</strong>.</p>'),
            ('challenge-seals', 'All 6 Challenge Seals (how to stack up to 12 seals)',
             '<p>Before waking a Zone Guardian or Sanctuary boss, the shrine offers 3 of the 6 Challenge Seals below. You can stack up to <strong>3 seals per boss</strong> (up to <strong>12 kept seals</strong> across a 4-boss Classic run for <strong>+1.2</strong> on every Overtime round):</p>'
             + seals_table +
             '<p><strong>Safest 9-seal strategy:</strong> Avoid pairing <em>Clock Seal</em> with <em>Heal-Block Seal</em> on high-HP Sanctuary bosses—if the Clock timer runs out, you lose the reward for every seal attached to that boss. Pick <strong>Horde</strong>, <strong>Double Team</strong> and <strong>Swift</strong> when your AoE clear is online.</p>'),
            ('tide-boons', 'All 6 Overtime Tide cards (offered every 2 rounds)',
             '<p>Starting from Round 2, Overtime offers a choice between defensive <strong>Hold</strong> cards and greedy <strong>Risk</strong> cards every 2 rounds. Pick defensive cards if your goal is surviving Round 6 for achievements, or Risk cards if you are pushing top KO leaderboards:</p>'
             + boons_table),
            ('achievements', 'Overtime achievements & when to cash out',
             '<ul>'
             '<li><strong>Overtime Hours (+500 Stardust):</strong> Survive 6 rounds of Overtime once.</li>'
             '<li><strong>Champion\'s Overtime (+1,500 Stardust):</strong> Survive 6 rounds of Overtime 10 times.</li>'
             '<li><strong>Fearless / Sin miedo a nada (+2,000 Stardust + title):</strong> Survive 6 rounds of Overtime with <strong>9 or more Challenge Seals</strong> kept in the same run.</li>'
             '<li><strong>Cash-out rule:</strong> At Round 3 (1:30) the sanctuary ring starts shrinking to 40% (or 60% with Breakwater), and at Round 4 (2:00) the Overtime tide HP drain turns on. If you only need the 6-round clear, hold until the Round 6 banner appears and exit through the portal immediately.</li>'
             '</ul>'
             '<p>See all 196 permanent milestones in our <a href="/pokebonk/achievements/">Achievements &amp; Secrets Guide →</a>, or compare Overtime drain with Survival\'s 60-minute drain in <a href="/pokebonk/collapse/">PokeBonk Collapse Guide →</a>.</p>'),
            ('faq', 'PokeBonk Overtime FAQ', ot_faq_html),
        ],
        [],
        [
            ('collapse/', 'Collapse drain formulas (Survival & Final Swarm)'),
            ('how-to-win/', 'Classic run route & Sanctuary clear'),
            ('achievements/', 'All 196 achievements & 7 hidden secrets'),
            ('builds/', 'Best builds for Hard & Nightmare clears'),
        ],
    )
    _finalize_new_page(pages[P + 'overtime/'], '/assets/pokebonk/portraits/150.png', 'other')

    # =========================================================================
    # 3. CREATE /pokebonk/legendaries/
    # =========================================================================
    kanto_leg_table = table(
        ['Kanto Legendary / Mythical', 'Sanctuary / spawn map', 'Exact unlock prerequisites (v0.11.50)', 'Dedicated guide'],
        [
            ('Articuno (#144)', 'Celestial Glacier Sanctuary', '45 League members · Win Viridian Forest on Hard · Freeze 2,500 Pokémon in one run', '<a href="/pokebonk/articuno/">Articuno boss guide →</a>'),
            ('Zapdos (#145)', 'Storm Coast Sanctuary', '50 League members · Win Rocky Desert · Defeat 3,000 Pokémon in the rain in one run', '<a href="/pokebonk/zapdos/">Zapdos boss guide →</a>'),
            ('Moltres (#146)', 'Rocky Desert Sanctuary', '55 League members · Defeat Moltres in Rocky Desert on Hard · Burn 8,000 Pokémon in one run', '<a href="/pokebonk/moltres/">Moltres boss guide →</a>'),
            ('Mewtwo (#150)', 'Cerulean Cave Sanctuary (35m/45m Survival boss is separate)', '60 League members · Capture Articuno, Zapdos & Moltres · Win Rocky Desert on Hard', '<a href="/pokebonk/mewtwo/">Mewtwo unlock guide →</a>'),
            ('Mew (#151)', 'Viridian Forest Sanctuary', 'Capture all other Kanto League members (78 Kanto League members)', '<a href="/pokebonk/mew/">Mew unlock guide →</a>'),
        ]
    )

    johto_leg_table = table(
        ['Johto Legendary / Mythical', 'Sanctuary / spawn map', 'Exact unlock prerequisites (v0.11.50)', 'Notes / guide'],
        [
            ('Raikou (#243)', 'Moomoo Farm Sanctuary (tracking in Ecruteak City)', '30 Johto League members · Fill Raikou\'s tracking gauge in Ecruteak City with Johto Pokémon · Paralyze 1,500 Pokémon in one run starting with a Johto Pokémon (Dunsparce paralyzes)', 'Attack roaming Raikou to fill trail to 100%'),
            ('Entei (#244)', 'Mt. Silver Sanctuary (tracking in Ecruteak City)', '32 Johto League members · Fill Entei\'s tracking gauge in Ecruteak City with Johto Pokémon · Burn 3,000 Pokémon in one run with Johto Pokémon', 'Take cover in shadows during Phase 2 Scorching Sun'),
            ('Suicune (#245)', 'Lake of Rage Sanctuary (tracking in Ecruteak City)', '34 Johto League members · Fill Suicune\'s tracking gauge in Ecruteak City with Johto Pokémon · Freeze 1,500 Pokémon in one run with Johto Pokémon', 'v0.11.49 fixed Lake of Rage sanctuary relay prompts'),
            ('Lugia (#249)', 'Whirl Grotto Sanctuary', '40 Johto League members · Capture Raikou, Entei & Suicune · Defeat Lugia in Whirl Grotto on Nightmare with Johto Pokémon (or Ecruteak Nightmare before Whirl Grotto)', '<a href="/pokebonk/lugia/">Lugia guide →</a>'),
            ('Ho-Oh (#250)', 'Ecruteak City / Tin Tower Summit', '40 Johto League members · Capture Raikou, Entei & Suicune · Defeat Ho-Oh atop Tin Tower on Hard with Johto Pokémon', 'v0.11.50: any attack reaching Ho-Oh\'s belfry bell now rings it'),
            ('Celebi (#251)', 'Ilex Forest Sanctuary', 'Capture all other Johto League members (51 Johto League members)', '<a href="/pokebonk/celebi/">Celebi guide →</a>'),
        ]
    )

    hoenn_leg_table = table(
        ['Hoenn Legendary / Mythical', 'Role & kit highlight', 'Exact unlock prerequisites (v0.11.50)', 'Region gate'],
        [
            ('Regirock (#377)', 'Rock colossus (Hammer Arm / Stone Edge / Superpower / Explosion)', '30 Hoenn League members · Smash 75 rocks with Rock Smash using Hoenn Pokémon', 'Required for Kyogre & Groudon'),
            ('Regice (#378)', 'Absolute zero (Ice Beam / Icy Wind / Amnesia / Blizzard)', '30 Hoenn League members · Freeze 1,500 Pokémon in one run with Hoenn Pokémon', 'Required for Kyogre & Groudon'),
            ('Registeel (#379)', 'Indestructible body (Flash Cannon / Iron Head / Iron Defense / Heavy Slam)', '30 Hoenn League members · Recover 30,000 HP with Hoenn Pokémon', 'Required for Kyogre & Groudon'),
            ('Latias (#380)', 'Eon guardian (Mist Ball / Heal Pulse / Tailwind / Healing Wish)', '38 Hoenn League members · Win Storm Coast on Hard with Hoenn Pokémon · Dodge 200 attacks with Hoenn Pokémon', 'Eon pair'),
            ('Latios (#381)', 'Eon reactor (Psycho Cut / Dragon Dance / Luster Purge / Draco Meteor)', '38 Hoenn League members · Win Cinnabar Island on Hard with Hoenn Pokémon · Get 12,000 KOs in one run with Hoenn Pokémon', 'Eon pair'),
            ('Kyogre (#382)', 'Lord of the seas (Surf / Thunder / Water Spout / Origin Pulse)', '45 Hoenn League members · Capture Regirock, Regice & Registeel · Defeat 3,000 Pokémon in the rain in one run with Hoenn Pokémon', 'Required for Rayquaza'),
            ('Groudon (#383)', 'Lord of the land (Fire Punch / Solar Beam / Eruption / Precipice Blades)', '45 Hoenn League members · Capture Regirock, Regice & Registeel · Burn 3,000 Pokémon in one run with Hoenn Pokémon', 'Required for Rayquaza'),
            ('Rayquaza (#384)', 'Lord of the sky (Sootopolis City Sanctuary · Dragon Ascent)', '55 Hoenn League members · Capture Kyogre & Groudon · Win Mt. Silver on Nightmare with Hoenn Pokémon', 'Required for Deoxys'),
            ('Deoxys (#386)', 'DNA Pokémon (Wrap / Teleport / Meteor Beam / Psycho Boost)', '60 Hoenn League members · Capture Rayquaza · Transform into Mega or Max 20 times with Hoenn Pokémon', 'Season 5 Mythical'),
            ('Jirachi (#385)', 'Wish Pokémon (Meteor Mash / Wish / Gravity / Doom Desire)', '65 Hoenn League members · Charge 25 comet shards in Survival with Hoenn Pokémon', 'Season 5 Mythical'),
        ]
    )

    leg_strip = _portrait_strip([
        (144, 'Kanto Trio & Mewtwo/Mew', '5 Kanto Legendaries—start with Articuno at 45 League members', 'Articuno icon for Kanto Legendaries'),
        (243, 'Johto Beasts', 'Track Raikou, Entei & Suicune in Ecruteak City with Johto partners', 'Raikou icon for Johto Legendary Beasts'),
        (249, 'Lugia & Ho-Oh', '40 Johto members + all 3 Beasts unlock Whirl Grotto & Tin Tower clears', 'Lugia icon for Johto Tower Legendaries'),
        (251, 'Celebi & Hoenn 10', 'Season 5 adds Regi trio, Latias/Latios, Weather Trio, Deoxys & Jirachi', 'Celebi icon for Mythical unlocks'),
    ])

    leg_faq = [
        (
            'How do you get Legendaries in PokeBonk?',
            'Every Legendary requires two steps: first finish all of its League prerequisites (open League and inspect the locked Legendary card to track exact counters), then encounter and weaken it in a valid Classic run. Once eligible, weakening a Sanctuary Legendary adds it to your League automatically—you only need to throw a Poké Ball if it spawns Shiny.',
        ),
        (
            'How many Legendaries and Mythicals are in PokeBonk v0.11.50?',
            'PokeBonk v0.11.50 has 21 unlockable Legendaries and Mythicals across three generations: 5 in Kanto (Articuno, Zapdos, Moltres, Mewtwo, Mew), 6 in Johto (Raikou, Entei, Suicune, Lugia, Ho-Oh, Celebi) and 10 in Hoenn (Regirock, Regice, Registeel, Latias, Latios, Kyogre, Groudon, Rayquaza, Jirachi, Deoxys).',
        ),
        (
            'Why did beating Mewtwo in Survival or using a Lure not unlock a Legendary?',
            'Survival bosses do not satisfy Classic Sanctuary unlock captures, and the Bag Lure item explicitly does not summon Legendaries. You must meet every regional prerequisite (including starting with a Johto or Hoenn partner when required) and clear the Legendary encounter in a normal Classic run.',
        ),
    ]
    leg_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in leg_faq)

    article(
        'legendaries',
        'How to Get All 21 Legendaries in PokeBonk (v0.11.50)',
        'How to Get All 21 Legendaries & Mythicals in PokeBonk',
        'Complete unlock requirements, sanctuary maps and capture rules for all 21 Kanto, Johto and Hoenn Legendaries and Mythicals in PokeBonk v0.11.50.',
        'To get any of the 21 Legendaries and Mythicals in PokeBonk (v0.11.50), first finish every prerequisite shown on its League card, then weaken its Sanctuary encounter in a valid Classic run. Eligible Legendaries join your League automatically once defeated—throwing a Poké Ball only matters if it spawns Shiny.',
        [
            ('how-legendary-unlocks-work', '4 rules before hunting Legendaries (v0.11.50)',
             '<ol>'
             '<li><strong>Finish all League prerequisites first:</strong> A Sanctuary boss will not join your League until every line on its League card is checked off (League count, map clear difficulty, and single-run status/kill counters).</li>'
             '<li><strong>Match the required generation:</strong> Johto Legendaries require playing with <strong>Johto Pokémon</strong>; Hoenn Legendaries require <strong>Hoenn Pokémon</strong>. Using a Kanto carry will not increment Johto or Hoenn counters.</li>'
             '<li><strong>Defeat = League join, Poké Ball = Shiny only:</strong> Once eligible, weakening the Legendary secures it for your League even if you skip the throw. Only throw a Poké Ball when it spawns Shiny (see <a href="/pokebonk/shiny/#legendary-pity-shards">Legendary Shiny pity →</a>).</li>'
             '<li><strong>Master Ball &amp; Lure limits:</strong> A Bag <strong>Lure</strong> never summons Legendaries; a <strong>Master Ball</strong> targets a non-legendary League Pokémon whose challenge is already complete. Use Lab <strong>Wanted Pokémon</strong> to speed up regular League counts to 30–65 members.</li>'
             '</ol>' + leg_strip),
            ('kanto-legendaries', 'Kanto Legendaries & Mythicals (5 total)',
             kanto_leg_table),
            ('johto-legendaries', 'Johto Legendaries & Mythicals (6 total)',
             '<p>Johto Legendaries unlock in a clear ladder: build 30–34 Johto League members and track the three roaming Beasts in <strong>Ecruteak City</strong>, then clear <strong>Tin Tower</strong> (Ho-Oh) and <strong>Whirl Grotto</strong> (Lugia), finishing with <strong>Celebi</strong> once all other Johto members join:</p>'
             + johto_leg_table),
            ('hoenn-legendaries', 'Hoenn Legendaries & Mythicals (10 total — Season 5)',
             '<p>Season 5 expanded the endgame ladder to 10 Hoenn Legendaries and Mythicals: start with the three Regis at 30 Hoenn members, unlock Kyogre and Groudon at 45, climb to Rayquaza at 55, and finish with Deoxys (60) and Jirachi (65):</p>'
             + hoenn_leg_table +
             '<p>Need regular partner unlocks to hit 30–78 League members faster? Check <a href="/pokebonk/unlocks/">All League Unlocks →</a> and <a href="/pokebonk/bag/">Bag Items (Master Ball &amp; Lure) →</a>.</p>'),
            ('faq', 'PokeBonk Legendaries FAQ', leg_faq_html),
        ],
        [],
        [
            ('unlocks/', 'Regular League unlock requirements'),
            ('how-to-catch-pokemon/', 'Step-by-step capture & throw rules'),
            ('shiny/', 'Legendary Shiny pity & exact Shiny odds'),
            ('season-5/', 'Season 5 Hoenn maps & Day Care guide'),
        ],
    )
    _finalize_new_page(pages[P + 'legendaries/'], '/assets/pokebonk/portraits/151.png', 'other')

    # =========================================================================
    # 4. CREATE /pokebonk/bag/
    # =========================================================================
    bag_items_table = table(
        ['Bag item (v0.11.50)', 'Exact effect when brought into a run', 'Daily shop base price', 'Daily buy cap', 'Best use case'],
        [
            ('Rare Candy', 'Start the run with +2 extra levels immediately', '150 Stardust', '4 / day', 'Fast early spikes on slow starters or Nightmare openers'),
            ('Lucky Egg', '+25% XP gain for the entire run', '250 Stardust', '4 / day', 'Level-200 feats (Abra line) and fast evolution curves'),
            ('Amulet Coin', '+50% PokéDollars for the entire run', '250 Stardust', '4 / day', 'Rocket Casino Jackpot! secret achievement & shop-heavy runs'),
            ('Clover Sweet', '+20 Luck for the entire run (higher rarities in Poké Balls, cards, Relics & loot)', '350 Stardust', '3 / day', 'Best all-round value for Rare/Legendary offers and Shiny hunting'),
            ('Everstone', 'Lets you decline evolution once per run while scaling through Maturity so you keep power', '400 Stardust', '2 / day', 'Required for no-evolution feats (Charmeleon, Dragonair, Magikarp 10m Survival)'),
            ('Honey', 'Attracts 1 extra Alpha Pokémon in every zone', '450 Stardust', '3 / day', 'Farming Alpha support slots and Alpha KO challenges'),
            ('Lure', 'Pick a generation or type: your first League encounter rolls randomly from matches (no guaranteed catch; no Legendaries)', '600 Stardust', '2 / day', 'Targeting missing Johto or Hoenn League members'),
            ('Shiny Stone', 'Guarantees a wild Shiny Pokémon spawns in Zone 1 (between 40 s and 150 s)', '900 Stardust', '2 / day', 'Reaching 6 Shinies fast to unlock the permanent Shiny Charm'),
            ('Master Ball', 'Pick any Pokémon whose League challenge is done: it becomes your first League encounter and catches guaranteed', '1,800 Stardust', '1 / day', 'Locking in rare low-spawn League unlocks with zero RNG'),
        ]
    )

    shop_scale_table = table(
        ['Purchase # of same item today', 'Price multiplier (1 + 0.5 × n)', 'Example: Clover Sweet (350 base)', 'Example: Shiny Stone (900 base)'],
        [
            ('1st purchase', '×1.0 (base price)', '350 Stardust', '900 Stardust'),
            ('2nd purchase', '×1.5 (+50%)', '525 Stardust', '1,350 Stardust'),
            ('3rd purchase', '×2.0 (+100%)', '700 Stardust', '— (capped at 2/day)'),
            ('4th purchase', '×2.5 (+150%)', '— (capped at 3/day)', '—'),
        ]
    )

    bag_strip = _portrait_strip([
        (52, 'Meowth', 'Amulet Coin (+50% PokéDollars) fuels shop runs & Casino spins', 'Meowth icon for Amulet Coin Bag item'),
        (133, 'Eevee', 'Shiny Stone guarantees a Zone 1 Shiny to rush 6-Shiny Shiny Charm', 'Eevee icon for Shiny Stone Bag item'),
        (113, 'Chansey', 'Lucky Egg (+25% XP) & Clover Sweet (+20 Luck) scale every run', 'Chansey icon for Lucky Egg and Clover Sweet Bag items'),
        (137, 'Porygon', 'Lab Big Bag (4,000 Stardust) expands your pre-run Bag from 2 to 3 slots', 'Porygon icon for PokeBonk Big Bag Lab upgrade'),
    ])

    bag_faq = [
        (
            'How does the Bag work in PokeBonk?',
            'Before starting a Classic or Survival run (solo or Co-op), click the Bag panel to equip up to 2 consumable boosts—or 3 once you buy Big Bag in the Lab for 4,000 Stardust. Equipped Bag items are consumed when the run begins.',
        ),
        (
            'How do you get more Bag items in PokeBonk?',
            'You earn Bag items from the 7-day Daily Reward streak (Rare Candy, Lucky Egg, Amulet Coin, Honey, Clover Sweet, Shiny Stone), weekly Clan milestones and the Clan Shop (using Blasons), plus the Daily Stardust Shop (where each repeat purchase of the same item on the same day increases its price by +50%).',
        ),
        (
            'Why is the Bag disabled in some modes or what is the I key Bag?',
            'Pre-run Bag items are disabled in Relay, Daily Mutation, Rush and Clan Raid rooms so every player starts on equal footing. Separately, pressing I inside Great Expedition opens your in-run loot backpack and insured safe pockets.',
        ),
    ]
    bag_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in bag_faq)

    article(
        'bag',
        'PokeBonk Bag Guide: All 9 Items, Shop Prices & Big Bag',
        'PokeBonk Bag Guide: All 9 Items, Big Bag & Daily Shop',
        'Every PokeBonk pre-run Bag item (Rare Candy to Master Ball), daily Stardust shop prices (+50% per buy), Big Bag (4,000 Stardust) and Everstone rules.',
        'The PokeBonk Bag (v0.11.50) lets you bring up to 2 consumable boosts into Classic or Survival runs—expanded to 3 slots by the Lab Big Bag upgrade (4,000 Stardust). Below are all 9 Bag items, their exact daily Stardust shop prices (+50% per repeat buy), how to farm them free, and where the Bag is disabled.',
        [
            ('all-bag-items', 'All 9 pre-run Bag items & daily shop prices (v0.11.50)',
             '<p>Select items from the <strong>Bag</strong> button on the pre-run screen (or inside a Classic/Survival Co-op room). Each item you equip is consumed as soon as the run launches:</p>'
             + bag_items_table + bag_strip),
            ('big-bag-and-shop', 'Big Bag upgrade (4,000 Stardust) & +50% daily shop scaling',
             '<p>In the <a href="/pokebonk/lab/">Lab</a>, <strong>Big Bag</strong> costs <strong>4,000 Stardust</strong> (1 level max) and raises your pre-run Bag capacity from <strong>2 items to 3 items</strong>. Wait to buy Big Bag until after your core combat slots (4th Move at 1,275 Stardust and key stats) are unlocked—3 slots only pay off once you have a steady stock of Bag consumables.</p>'
             '<p><strong>Daily Shop price scaling:</strong> Buying the same Bag item multiple times in one day multiplies its price by <code>base × (1 + 0.5 × purchases_today)</code>. Spread Stardust buys across different days to stay at ×1.0 base price:</p>'
             + shop_scale_table +
             '<p><strong>Free Bag item sources:</strong> Consecutive Daily Rewards drop Rare Candy (Day 2), Lucky Egg (Day 3), Amulet Coin (Day 4), Honey (Day 5), Clover Sweet (Day 6) and Shiny Stone (Day 7). Weekly Clan stars and the Clan Shop (Blasons) also award Bag items without spending Stardust.</p>'),
            ('everstone-and-limits', 'Everstone, mode restrictions & Expedition Bag (I key)',
             '<ul>'
             '<li><strong>How Everstone works:</strong> Bring an <strong>Everstone</strong> in your Bag for no-evolution feats (such as winning without evolving past Charmeleon/Dragonair or surviving 10 minutes as Magikarp). When evolution triggers, choose to stay unevolved—the Maturity system scales your stats so you do not fall behind.</li>'
             '<li><strong>Modes where the pre-run Bag is locked:</strong> Bag boosts work in Classic and Survival (solo and Co-op), but are automatically disabled in <strong>Daily Mutation</strong>, <strong>Relay</strong>, <strong>Rush</strong> and <strong>Raid</strong> rooms.</li>'
             '<li><strong>Pre-run Bag vs. Great Expedition Bag (I):</strong> Pressing <kbd>I</kbd> during Great Expedition opens your in-run loot backpack and insured slots—separate from the 9 pre-run consumables above. See <a href="/pokebonk/great-expedition/">Great Expedition →</a>.</li>'
             '</ul>'),
            ('faq', 'PokeBonk Bag FAQ', bag_faq_html),
        ],
        [],
        [
            ('lab/', 'Lab upgrade order & Big Bag (4,000 Stardust)'),
            ('shiny/', 'Using Shiny Stone for Zone 1 Shinies'),
            ('legendaries/', 'Why Lure & Master Ball do not summon Legendaries'),
            ('achievements/', 'No-evolution & Rocket Casino feats'),
        ],
    )
    _finalize_new_page(pages[P + 'bag/'], '/assets/pokebonk/portraits/113.png', 'other')

    # =========================================================================
    # 5. UPDATE /pokebonk/maps/ — Spectral Mist & all 4 Zone Events
    #    & UPDATE /pokebonk/move-fusions/ — Spectral Mist redirect note
    # =========================================================================
    zone_events_table = table(
        ['Zone event (v0.11.50)', 'Duration', 'Core effect & visibility', 'Special spawns / rewards'],
        [
            ('Spectral Mist (Niebla espectral)', '45 s', 'Heavy purple fog shrinks vision to 2–26 m and activates blind haze until it clears', 'Spawns up to 30 Ghost/Psychic enemies (Gastly/Zubat/Drowzee/Shuppet/Duskull lines by zone)—all gain Flying movement and drop 2× XP'),
            ('Electric Storm', '40 s', 'Lightning strikes hit yellow ground telegraphs—keep moving out of yellow markers', 'Spawns up to 30 Electric enemies (Voltorb/Magnemite/Pikachu/Electrike/Plusle/Minun/Electabuzz/Jolteon lines by zone)'),
            ('Eclipse', '40 s', 'Sky darkens with +12% elite spawn bonus', 'Spawns night Pokémon (Zubat/Gastly/Drowzee/Clefairy/Oddish/Lunatone/Solrock lines) and rolls a separate 20% base Shiny chance (+Luck, ×1.5 Shiny Charm) in Classic runs'),
            ('Golden Meowth', '25 s', 'Tracked by an on-screen marker until defeated or escaped', 'Drops PokéDollars on every hit—focus burst damage before it flees'),
        ]
    )
    _prepend_section(
        pages, P, section, 'maps', 'spectral-mist',
        'Spectral Mist & all 4 random Zone Events (v0.11.50)',
        '<p><strong>Spectral Mist</strong> is one of four timed random <strong>Zone Events</strong> in PokeBonk—not a move fusion or status reaction. When <em>"An icy mist covers everything... and something moves in it"</em> appears, visibility drops sharply for <strong>45 seconds</strong> while up to <strong>30 Ghost/Psychic enemies</strong> spawn with Flying movement and <strong>2× XP</strong>.</p>'
        + zone_events_table +
        '<ul>'
        '<li><strong>How to play Spectral Mist:</strong> Do not stand still waiting for the fog to clear. Keep kiting in tight loops with AoE or orbiting moves to harvest the <strong>2× XP</strong> bonus safely while avoiding surprise Flying flanks from the haze.</li>'
        '<li><strong>Eclipse Shiny bonus:</strong> Eclipse events only roll their 20% base Shiny bonus in Classic runs (see <a href="/pokebonk/shiny/">exact Shiny odds →</a>).</li>'
        '</ul>'
    )

    p_mf = pages[P + 'move-fusions/']
    p_mf['html'] = _replace_once(
        p_mf['html'],
        '<h2>Check your version first</h2>',
        '<h2>Check your version first</h2><p class="note"><strong>Looking for Spectral Mist?</strong> Spectral Mist is a 45-second random Zone Event (heavy fog + 30 Flying Ghost/Psychic spawns worth 2× XP), not a Bill\'s Machine move fusion. See <a href="/pokebonk/maps/#spectral-mist">Spectral Mist &amp; Zone Events →</a>.</p>',
        'move-fusions-spectral-mist-note',
    )

    # =========================================================================
    # 6. UPDATE /pokebonk/abra-build/ — Magic Guard ground-hazard immunity
    # =========================================================================
    mg_table = table(
        ['Damage source against Abra (v0.11.50)', 'Magic Guard effect', 'What that means in combat'],
        [
            ('Ground / arena hazards (lava, fire pools, volcanic fissures, cracks, spore clouds, ice holes, collapsing tiles, tomb bursts)', '100% immune (0 damage)', 'Abra is the only League partner with Magic Guard—you can kite straight across floor lava, poison/spore puddles and boss ground cracks'),
            ('Enemy projectiles & area attacks', '-30% damage taken (×0.7)', 'Reduces ranged barrages and AoE shockwaves, but does NOT make you immune'),
            ('Direct enemy contact / melee hits (including Ground-type enemies)', 'Normal damage (not immune)', 'Magic Guard is NOT mainline Levitate—touching wild Ground-type Pokémon or melee bosses still hurts Abra'),
            ('Special move damage output', '+10% Special damage', 'Pairs directly with Abra\'s Psychic/Special kit (Confusion, Psybeam, Psychic, Future Sight)'),
        ]
    )
    _prepend_section(
        pages, P, section, 'abra-build', 'magic-guard-ground',
        'Why Abra is immune to ground effects (Magic Guard rules)',
        '<p>Yes—<strong>Abra</strong> (and its evolutions Kadabra and Alakazam) is the <strong>only playable partner in PokeBonk v0.11.50 with the Magic Guard passive</strong>. Its exact client rule is: <em>"+10% special damage. Immune to damage from the ground (lava, fire pools, cracks, spore clouds). -30% damage from projectiles and area attacks."</em></p>'
        + mg_table +
        '<p><strong>Key takeaway:</strong> Use Magic Guard aggressively on hazard-heavy maps like Cinnabar Island, Rocky Desert and Entei\'s volcanic cracks—you can cut straight across lava and fire pools to stay ahead of the horde, while still dodging direct melee contact from fast elites.</p>'
    )

    # =========================================================================
    # 7. UPDATE /pokebonk/troubleshooting/ — Retry screen triage & v0.11.50
    # =========================================================================
    retry_table = table(
        ['Where "Retry" appears (v0.11.50)', 'Root cause', 'Fastest fix (keep your Guest data)'],
        [
            ('Game startup stuck on "Retry" / No connection', 'Initial connection to pokebonk.com failed after the client\'s automatic background retry', 'Click Retry once; if it repeats, switch network (disable VPN/ad-blocker or test mobile hotspot), check for a server banner, and do NOT clear browser site data if you play as Guest'),
            ('Co-op room: "No direct connection with [player]. Press Retry"', 'Strict NAT, mobile carrier CGNAT, VPN or school/office firewall blocking peer-to-peer WebRTC', 'Click Retry next to that teammate\'s slot; if it fails twice, the affected player should turn off VPN or switch off work/school Wi-Fi'),
            ('iPhone / iPad stuck on Retry (older iOS)', 'WebGL / Safari memory or iOS 15 compatibility limit', 'Update Safari/iOS; v0.11.47–v0.11.50 also reduced iPhone/iPad League memory usage and added automatic graphics step-down after crashes'),
            ('Trying to retry a failed or dropped run', 'Mid-run disconnect vs. Restart', 'Reopen pokebonk.com in the same browser profile to trigger Continue (first autosave fires at 30 s since v0.11.47); full restarts begin a fresh run'),
        ]
    )
    _prepend_section(
        pages, P, section, 'troubleshooting', 'retry-error',
        'Retry screen & No Connection fixes (v0.11.50)',
        '<p>In PokeBonk v0.11.50, the client automatically retries once on startup before showing the <strong>Retry</strong> prompt. Match which screen shows Retry before touching your browser settings:</p>'
        + retry_table +
        '<p><strong>Latest v0.11.49–v0.11.50 fixes:</strong> Desktop app music looping no longer gets stuck in an electric buzz; Lake of Rage and Whirl Grotto sanctuary prompts are visible again; Co-op rooms keep your chosen difficulty when changing maps; and iPhone/iPad League menus use less memory so the tab stops closing (<a href="/pokebonk/updates/">full v0.11.50 patch notes →</a>).</p>'
    )

    # =========================================================================
    # 8. UPDATE /pokebonk/cheats/ — PokeBonk Mods / Mod Menu / Mod APK policy
    # =========================================================================
    _prepend_section(
        pages, P, section, 'cheats', 'mods',
        'PokeBonk Mods, Mod Menus & Mod APKs (v0.11.50 policy)',
        '<p><strong>Does PokeBonk have mods, a mod menu or a mod APK? No.</strong> PokeBonk has no official mod loader or Steam Workshop, and any client modification, browser script, auto-play tool or unofficial "PokeBonk Mod APK" violates <strong>Anticheat 2.0</strong> and results in permanent account bans and leaderboard removal (over 146 accounts banned in public anti-cheat sweeps).</p>'
        '<ul>'
        '<li><strong>Safe sandbox alternative:</strong> Open <strong>Builds → Training Grounds</strong> inside the official client for invulnerability, maxed items, instant Ultimates and custom boss testing with zero ban risk.</li>'
        '<li><strong>Sharing custom loadouts:</strong> Use official <code>PBB1…</code> <a href="/pokebonk/build-codes/">Build Codes</a> and <strong>Builds → Rental</strong> instead of third-party scripts.</li>'
        '<li><strong>Looking for Steam Megabonk mods?</strong> If you meant mods for the separate Steam game <em>Megabonk</em> (like co-op mods MegabonkTogether or BonkWithFriends), visit our <a href="/mods/megabonk-together-vs-bonk-with-friends/">Megabonk Mods guide →</a>.</li>'
        '</ul>'
    )
    p_ch = pages[P + 'cheats/']
    p_ch['html'] = _replace_once(p_ch['html'], 'Cheat codes, trainers vs. official sandbox (v0.11.48)', 'Cheat codes, mods vs. official sandbox (v0.11.50)', 'cheats-v1150-h2')
    p_ch['html'] = _replace_once(p_ch['html'], 'Status (v0.11.48)', 'Status (v0.11.50)', 'cheats-v1150-tbl')
    p_ch['html'] = _replace_once(p_ch['html'], 'Built into v0.11.48', 'Built into v0.11.50', 'cheats-v1150-built')

    # =========================================================================
    # 9. UPDATE /pokebonk/pokemon/ — Season 5 386 Pokédex scope & links
    # =========================================================================
    _prepend_section(
        pages, P, section, 'pokemon', 'pokedex-scope',
        'PokeBonk Dex scope: 386 species across Kanto, Johto & Hoenn (v0.11.50)',
        '<p>The interactive partner finder below covers all <strong>79 Kanto League starter records</strong> (kits, passives, evolutions and capture gates). As of <strong>Season 5 (v0.11.50)</strong>, the in-game Pokédex spans <strong>386 species</strong> across Kanto, Johto and Hoenn—jump straight to the regional and endgame dex tables below:</p>'
        '<ul>'
        '<li><strong>All 21 Legendaries &amp; Mythicals (Kanto, Johto &amp; Hoenn):</strong> <a href="/pokebonk/legendaries/">Complete Legendary unlock &amp; capture table →</a></li>'
        '<li><strong>Johto League partners (59 lines):</strong> <a href="/pokebonk/johto-partners/">Johto partners &amp; ratings →</a></li>'
        '<li><strong>Hoenn 386 &amp; Season 5 systems:</strong> <a href="/pokebonk/season-5/">Season 5 Hoenn guide →</a></li>'
        '<li><strong>Pokédex+ Research Notebook avatars &amp; type frames:</strong> <a href="/pokebonk/achievements/#research-notebook">Research Notebook guide →</a></li>'
        '</ul>'
    )

    # =========================================================================
    # 10. UPDATE /pokebonk/mobile/ — Official App install guide (fixes outdated APK note)
    # =========================================================================
    install_table = table(
        ['Platform', 'Official PokeBonk install route (v0.11.50)', 'Important notes'],
        [
            ('Windows PC', 'Official Windows Installer (Desktop App 1.3.0+) via the "App" pill on pokebonk.com', 'Lets you choose install folder, creates a desktop shortcut, and unlocks Settings → Display (V-Sync, monitor, graphics backend)'),
            ('macOS', 'Official macOS desktop app via the "App" pill on pokebonk.com (or Chrome/Firefox/Safari 15+ browser)', 'Check WebGL 2.0 is enabled if playing in Safari'),
            ('Linux & Steam Deck', 'Official Linux desktop app via the "App" pill on pokebonk.com', 'Improved gamepad detection in v0.11.x; see <a href="/pokebonk/steam-deck/">Steam Deck guide →</a>'),
            ('Android (7.0+)', 'Official Android app via the "App" pill on pokebonk.com (or mobile Chrome browser)', 'Android asks permission to install apps from your browser; ignore third-party "Mod APK" reuploads'),
            ('iPhone / iPad (iOS)', 'Browser only (Safari / Chrome at pokebonk.com)—no App Store app', 'v0.11.47–v0.11.50 reduced iOS League memory usage; you can still add a Home Screen shortcut'),
        ]
    )
    _prepend_section(
        pages, P, section, 'mobile', 'install-apps',
        'How to install PokeBonk: official Windows, Mac, Linux & Android apps (v0.11.50)',
        '<p>You can play PokeBonk straight in any browser with zero download, or install the <strong>official free apps</strong> directly from the <strong>App</strong> pill inside the menu at '
        + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') +
        '. Only download installers from pokebonk.com—never use third-party APK sites.</p>'
        + install_table +
        '<p class="note"><strong>Version update:</strong> Earlier beta builds (v0.8.25) were browser-only. Since v0.11.x, Charcher distributes official Windows, macOS, Linux/Steam Deck and Android apps from the in-game App menu; iPhone and iPad remain browser-only. All versions still require an online connection to save progress.</p>'
    )

    # =========================================================================
    # 11. UPDATE /pokebonk/zh/beginners-guide/ — Chinese official website & downloads
    # =========================================================================
    _prepend_section(
        pages, P, section, 'zh/beginners-guide', 'official-site',
        'PokeBonk 官网入口与官方客户端下载（v0.11.50）',
        '<p><strong>PokeBonk 唯一官网地址是 ' + ext('https://pokebonk.com/?lang=zh', 'https://pokebonk.com/?lang=zh') + '</strong>（作者 Charcher，免费同人游戏；本站 Megabonk.org 是独立中文/英文攻略与数据站，并非游戏官网）。打开官网后无需注册即可点「游客」直接开玩，也可点击菜单中的 <strong>App</strong> 按钮下载官方客户端：</p>'
        '<ul>'
        '<li><strong>电脑端官方安装包：</strong>官网菜单提供 Windows（支持自选目录与快捷方式）、macOS 与 Linux / Steam Deck 官方桌面版。</li>'
        '<li><strong>手机端说明：</strong>Android 7.0+ 可在官网下载官方安卓安装包（需允许浏览器安装未知应用）；iPhone / iPad 无 App Store 客户端，请直接用 Safari 浏览器游玩（v0.11.50 已优化 iOS 联盟界面内存防闪退）。</li>'
        '<li><strong>防仿冒提醒：</strong>PokeBonk 完全免费且无官方 Mod APK 或礼包兑换码；遇到收费下载、第三方修改包或要求输入密码的仿冒站请立即关闭。</li>'
        '<li><strong>热门机制直达（英文源码数据页）：</strong><a href="/pokebonk/collapse/">Collapse 崩塌扣血公式</a> · <a href="/pokebonk/overtime/">Overtime 加时赛与封印</a> · <a href="/pokebonk/legendaries/">全三代 21 只神兽解锁表</a> · <a href="/pokebonk/bag/">Bag 背包全 9 道具</a>。</li>'
        '</ul>'
    )

    # =========================================================================
    # 12. MERGE pokebonk com into /pokebonk/beginners-guide/#entry
    # =========================================================================
    p_bg = pages[P + 'beginners-guide/']
    p_bg['html'] = _replace_once(
        p_bg['html'],
        'The entry screen offers <strong>Guest</strong>, <strong>Enter</strong> and <strong>Create account</strong>.',
        'The official domain is <strong>pokebonk.com</strong> (also offering official Windows, macOS, Linux and Android installers via the in-game <strong>App</strong> pill—see <a href="/pokebonk/mobile/#install-apps">official install guide →</a>). The entry screen offers <strong>Guest</strong>, <strong>Enter</strong> and <strong>Create account</strong>.',
        'beginners-guide-official-com',
    )

    # =========================================================================
    # 13. UPDATE /pokebonk/updates/ & /pokebonk/season-5/ to v0.11.50
    # =========================================================================
    _prepend_section(
        pages, P, section, 'updates', 'v1150-fixes',
        'Latest fixes (v0.11.49 – v0.11.50)',
        '<p>As of December 26, 2026, the live client is on <strong>v0.11.50</strong> (build <code>my3fvmwl</code>). Two stability patches landed right after v0.11.48:</p>'
        '<ul>'
        '<li><strong>v0.11.50 (Ho-Oh bell, PokéDefense &amp; iOS League memory):</strong> At the Tin Tower summit, the bell in Ho-Oh\'s belfry now rings from <em>any</em> attack that reaches it (previously many projectiles clipped the belfry instead); in PokéDefense, Delibird\'s and Snover\'s lobbed shots no longer sail over enemies held by a Mime Jr. wall; and opening <strong>The League</strong> on iPhone and iPad uses less memory so the browser stops closing.</li>'
        '<li><strong>v0.11.49 (Desktop audio, Lake of Rage &amp; Co-op difficulty):</strong> Fixed desktop app music getting stuck in an electric buzz when tracks looped; restored missing interaction prompts for relays, antennas and stages in <strong>Lake of Rage</strong> and <strong>Whirl Grotto</strong>; changing maps in a Co-op room now keeps your chosen difficulty if every teammate has it unlocked; and fixed off-center/clipped evolution sprites on Trainer Cards.</li>'
        '</ul>'
        '<p>New system deep dives synced to v0.11.50: <a href="/pokebonk/collapse/">Collapse drain &amp; Retreat Portal →</a>, <a href="/pokebonk/overtime/">Overtime &amp; Challenge Seals →</a>, <a href="/pokebonk/legendaries/">All 21 Legendaries →</a> and <a href="/pokebonk/bag/">Bag items &amp; Big Bag →</a>.</p>'
    )

    p_s5 = pages[P + 'season-5/']
    p_s5['html'] = _replace_once(
        p_s5['html'],
        'Mid-Season update (v0.11.30 – v0.11.48): Free Classic systems & Beyond the valley',
        'Mid-Season update (v0.11.30 – v0.11.50): Free Classic systems & Beyond the valley',
        'season-5-v1150-h2',
    )
    p_s5['html'] = _replace_once(
        p_s5['html'],
        'follow-up fixes through <strong>v0.11.48</strong>',
        'follow-up fixes through <strong>v0.11.50</strong> (including Ho-Oh bell hit detection, PokéDefense lobbed shots, desktop music loop fix, Co-op room difficulty retention and lower iOS League memory)',
        'season-5-v1150-intro',
    )

    # =========================================================================
    # 14. Contextual cross-links on /survival/, /how-to-win/, /unlocks/,
    #     /how-to-catch-pokemon/ & /lab/
    # =========================================================================
    p_surv = pages[P + 'survival/']
    p_surv['html'] = _replace_once(
        p_surv['html'],
        '<h2>Season 3 survival timing</h2>',
        '<h2>Season 3 survival timing</h2><p>Pushing past minute 40 in v0.11.50? Read our dedicated <a href="/pokebonk/collapse/">PokeBonk Collapse &amp; Retreat Portal Guide →</a> for exact 60:00–90:00 HP drain formulas, healing decay to 0%, 3-rescue cap and the +50% Stardust Retreat Portal schedule.</p>',
        'survival-collapse-link',
    )

    p_win = pages[P + 'how-to-win/']
    p_win['html'] = _replace_once(
        p_win['html'],
        '<h2>Set the right finishing condition</h2>',
        '<h2>Set the right finishing condition</h2><p>After defeating the Sanctuary boss in v0.11.50, you can touch the burning shrine to enter <a href="/pokebonk/overtime/">Overtime (6–24 rounds &amp; Challenge Seals) →</a> for multiplied leaderboard KOs and bonus Stardust—and avoid staying past 8–10 minutes in the Final Swarm when <a href="/pokebonk/collapse/#final-swarm-collapse">Final Swarm Collapse →</a> kicks in.</p>',
        'how-to-win-overtime-collapse-link',
    )

    p_unl = pages[P + 'unlocks/']
    p_unl['html'] = _replace_once(
        p_unl['html'],
        'For the third Kanto legendary bird, see <a href="/pokebonk/moltres/">How to Unlock Moltres →</a>.',
        'Looking for Legendaries across Kanto, Johto and Hoenn? See our complete <a href="/pokebonk/legendaries/">All 21 Legendaries &amp; Mythicals Unlock Guide →</a> (or jump straight to <a href="/pokebonk/moltres/">Moltres →</a>).',
        'unlocks-legendaries-link',
    )

    p_catch = pages[P + 'how-to-catch-pokemon/']
    p_catch['html'] = _replace_once(
        p_catch['html'],
        '<h2>Decide what you are trying to obtain</h2>',
        '<h2>Decide what you are trying to obtain</h2><p>Hunting Legendaries specifically? Use our <a href="/pokebonk/legendaries/">All 21 Legendaries Unlock Guide (Kanto, Johto &amp; Hoenn) →</a>, or check <a href="/pokebonk/bag/">Bag Master Ball &amp; Lure rules →</a> for targeting regular League encounters.</p>',
        'catch-legendaries-bag-link',
    )

    p_lab = pages[P + 'lab/']
    p_lab['html'] = _replace_once(
        p_lab['html'],
        'all 27 Lab upgrades and Stardust prices synced to v0.11.48 below',
        'all 27 Lab upgrades and Stardust prices synced to v0.11.50 below (planning around the 4,000-Stardust Big Bag slot? See our <a href="/pokebonk/bag/">Bag Items &amp; Daily Shop Guide →</a>)',
        'lab-bag-link',
    )

    ctx['DATE'], ctx['VERSION'] = old_date, old_ver
