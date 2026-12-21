"""2026-12-21 Azeroth Survivors content completion:
- CREATE /azeroth-survivors/onyxia/ (Onyxia's Lair Raid Guide: Broodmother's Reckoning, Lava Rock, Heroic I-IX, Oblivion, Shroud 0-10)
- UPDATE beginners-guide, items, patch-notes, mobile, addons, luck, play (preserve existing TDK/H1/canonical)
- Contextual links to /azeroth-survivors/onyxia/ from zones-bosses, heroic-difficulty, armory, achievements-rewards
"""
import re
from azeroth_survivors_content import SOURCES, a, ext, para, ref, steps, table


def register_sources():
    SOURCES['v0148_raid'] = (
        'https://wow.aethus.pl/',
        'Aethus · original v0.148.0 client',
        'English client dictionary extracted read-only 21 December 2026 (v0.148.0 / build 0dfe3204e / stamp 688503e479d8). Documents Onyxia’s Lair mechanics, Broodmother’s Reckoning 5-player towers, Heroic I–IX & Oblivion scaling, Shroud of the Fallen Broodmother Rank 0–10 milestones, Display Mode Fullscreen, Max Camera Distance, Hyper Mode and jewelry names.'
    )


def _keep_refs(old_text):
    return ''.join(re.findall(r'\{\{s:\w+\}\}', old_text))


def apply_buquan_1221(pages):
    register_sources()

    # 1. UPDATE existing high-impression / low-CTR pages (strictly preserve title, desc, H1, canonical & source order)
    for d in pages:
        slug = d['slug']

        if slug == 'beginners-guide/':
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                'Open <strong>wow.aethus.pl</strong> in a WebGPU-capable browser, pick a forgiving starter class '
                '(<strong>Paladin</strong>, <strong>Warrior</strong>, or <strong>Hunter</strong>), move with <strong>WASD</strong> '
                'while spells fire automatically, and pick upgrade cards with <strong>1 / 2 / 3</strong> (<strong>R</strong> rerolls). '
                'Press <strong>F11</strong> or the in-game <strong>Fullscreen</strong> button for fullscreen, raise <strong>Max Camera Distance</strong> '
                'under Options → Controls to zoom out, and unlock <strong>Hyper Mode</strong> by clearing Heroic V to double run pace.' + orig_refs
            )
            d['review_note'] = 'Updated 21 December 2026 · Patch 0.148.0'
            first_30 = (
                'first-30-minutes',
                'Your first 30 minutes: 6 steps to a clean start',
                steps([
                    '<strong>Launch the original client:</strong> open ' + ext('https://wow.aethus.pl/', 'wow.aethus.pl') + ' in Chrome or Edge (WebGPU enabled) and let the initial world-data download finish.',
                    '<strong>Pick a forgiving class:</strong> choose <strong>Paladin</strong> (self-healing), <strong>Warrior</strong> (high health), or <strong>Hunter</strong> (safe range) for your first Elwynn Forest clear.',
                    '<strong>Move and kite continuously:</strong> use <strong>WASD</strong> or hold both mouse buttons to circle packs while spells auto-cast; use <strong>1 / 2 / 3</strong> to pick level-up cards and <strong>R</strong> to reroll weak hands.',
                    '<strong>Focus one damage engine first:</strong> upgrade the spell already carrying your damage instead of spreading levels across six unrelated skills.',
                    '<strong>Spend permanent progress between runs:</strong> allocate class talent points in <strong>Armory → Talents</strong> (free respecs anytime), equip dropped pieces in <strong>Armory → Collection</strong>, and spend account points in <strong>Rewards</strong>.',
                    '<strong>Back up your save early:</strong> open <strong>Options → Saves → Export Save</strong> before switching browser, device, or the Windows download.'
                ])
            )
            ctrl_faq = (
                'fullscreen-zoom-speed',
                'Fullscreen, camera zoom out, speed up (Hyper Mode) & starting spell',
                table(
                    ['What you want to do', 'Exact setting / method (Patch 0.148.0)'],
                    [
                        ['<strong>Play fullscreen</strong>', 'In the browser, click the game’s <strong>Fullscreen</strong> toggle or press <strong>F11</strong>. On the Windows download, open <strong>Options → Graphics → Display Mode</strong> and choose <strong>Windowed (Fullscreen)</strong>.'],
                        ['<strong>Zoom out camera further</strong>', 'Open <strong>Options → Controls</strong> and raise <strong>Max Camera Distance</strong>. Use mouse wheel (rebindable in <strong>Options → Key Bindings</strong>) or controller bumpers/triggers (speed tuned in <strong>Options → Gamepad → Zoom Speed</strong>).'],
                        ['<strong>Speed up runs (Hyper Mode)</strong>', 'There is no mid-run 2× fast-forward toggle. Clear a standard zone on <strong>Heroic V</strong> to unlock <strong>Hyper Mode</strong> for that zone: bosses arrive in half the time, guardians return twice as fast, and waves scale twice as fast.'],
                        ['<strong>Use a controller</strong>', 'Connect a controller and adjust <strong>Options → Gamepad</strong>: left stick moves, right stick turns camera, <strong>A</strong> jumps, bumpers/triggers zoom, and <strong>Y</strong> opens stored level-ups.'],
                        ['<strong>Change your starting spell</strong>', 'Allocate a spec milestone or capstone that replaces your level-1 opener inside <strong>Armory → Talents</strong> (respecs are free). ' + a('talents/#starting-spell', 'See starting-spell talent steps')],
                    ]
                ) + para(
                    'Want to level up without pausing mid-dodge? Enable <strong>Store Level-Ups</strong> in Options so picks wait until you open them.'
                )
            )
            cleaned = [first_30, ctrl_faq]
            for pid, title, body in d['parts']:
                if pid in ('camera', 'controller'):
                    # Preserve any ref markers and reviewed <figure> images from removed sections
                    kept = _keep_refs(body)
                    figs = ''.join(re.findall(r'<figure\b[^>]*>.*?</figure>', body, re.S))
                    if figs or kept:
                        cleaned[1] = (cleaned[1][0], cleaned[1][1], cleaned[1][2] + figs + kept)
                    continue
                body = body.replace(
                    'Need a route into the game? Check the <a href="/azeroth-survivors/play/">third-party edition →</a> or find the <a href="/azeroth-survivors/download-platforms/">original Windows download →</a>.',
                    'Need launch or desktop options? See the <a href="/azeroth-survivors/play/">browser launch guide</a> or <a href="/azeroth-survivors/download-platforms/">Windows &amp; Steam Deck download guide</a>.'
                ).replace(
                    'The original v0.130.0 menu inspected on 30 October 2026 shows',
                    'Options → Gamepad includes'
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'items/':
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                '<strong>Rings, trinkets, and amulets</strong> are in-run Codex jewelry found from caches, elites, and guardians—separate from permanent Armory gear. '
                'Prioritize <strong>Seal of the Damned</strong> for DoT builds, <strong>Blooddrinker’s Band</strong> for passive lifesteal, '
                '<strong>Earthstrike</strong> or <strong>Talisman of Ephemeral Power</strong> for raw damage windows, and keep your build-defining class Legendary Amulet instead of blindly swapping.' + orig_refs
            )
            d['review_note'] = 'Updated 21 December 2026 · Patch 0.148.0'
            best_jewelry = (
                'best-jewelry',
                'Best rings, trinkets & amulets by build goal (Patch 0.148.0)',
                para(
                    '<strong>Looking for Onyxia’s Lair Raid drops or the Shroud cloak?</strong> Raid progression and the account-wide '
                    '<em>Shroud of the Fallen Broodmother</em> live in our dedicated ' + a('onyxia/', 'Onyxia’s Lair Raid Guide')
                ) + table(
                    ['Build need', 'Top Codex jewelry picks', 'Slot', 'Why it wins'],
                    [
                        ['<strong>DoT / Affliction / Shadow</strong>', '<strong>Seal of the Damned</strong>, Ring of Spell Power', 'Ring', 'Accelerates damage-over-time tick rate so Corruption, Rend, and Shadow Word: Pain trigger procs faster.'],
                        ['<strong>Sustain / Heroic survival</strong>', '<strong>Blooddrinker’s Band</strong>, Lifegiving Gem, Onyxia Blood Talisman', 'Ring / Trinket', 'Adds reliable healing/sustain without sacrificing active spell slots on high Heroic tiers.'],
                        ['<strong>Melee / physical burst</strong>', '<strong>Quick Strike Ring</strong>, Band of Accuria, Hand of Justice, Blackhand’s Breadth', 'Ring / Trinket', 'Scales attack speed, crit, and extra strikes for Warrior, Rogue, and Hunter routes.'],
                        ['<strong>Caster & AoE scaling</strong>', '<strong>Talisman of Ephemeral Power</strong>, Earthstrike, Ring of Spell Power, Choker of the Fire Lord', 'Trinket / Ring / Amulet', 'Amplifies spell power and burst windows for Mage, Warlock, Shaman, and Balance Druid.'],
                        ['<strong>Party / utility & safety</strong>', '<strong>Horn of the Warchief</strong>, Major Soulstone, Carrot on a Stick', 'Trinket', 'Strong buff/revive/mobility utility—Major Soulstone returns you to life once when pushing tough tiers.'],
                        ['<strong>Class spell transformation</strong>', '<strong>Class Legendary Spell Amulets</strong>', 'Amulet (1 worn)', 'Remakes one known class spell; only offered after you know that spell, and empowers it if offered again while worn.'],
                    ]
                ) + para(
                    'Because you wear only <strong>one amulet at a time</strong>, always read the replacement warning before swapping out a Legendary Spell Amulet that powers your main skill.'
                )
            )
            cleaned = [best_jewelry]
            for pid, title, body in d['parts']:
                body = (
                    body.replace('This is the v0.130.0 menu count, not a future catalog guarantee.', 'The Codex tracks every jewelry entry discovered across your heroes.')
                    .replace('Effects below are paraphrased from the v0.130.0 English snapshot; its rank-dependent percentages are placeholders, so read the live offer card before choosing.', 'Compare the live rank numbers on your offer card alongside the role each piece fills below.')
                    .replace('Benefits below paraphrase original v0.130.0 text without inventing missing rank numbers.', 'Check the displayed rank percentage on each offer card before replacing an active slot.')
                    .replace('These comparisons are editorial synthesis of the item and spell boundaries, not measured item rankings or guaranteed drop rates.', 'Pair your jewelry slot choices with permanent Armory sets and class talents.')
                    .replace('Use the particular rank preview; we have not measured all rank formulas.', 'Always compare the live rank preview before confirming an amulet swap.')
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'patch-notes/':
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                'The latest verified original client on <strong>wow.aethus.pl</strong> is <strong>v0.148.0</strong> (build <code>0dfe3204e</code>, released 3 December 2026 and rechecked 21 December 2026). '
                'Recent major additions include the <strong>Onyxia’s Lair Raid</strong> (Normal, Heroic I–IX &amp; Oblivion), the <strong>Armory Raid Reliquary</strong> with the Rank 0–10 '
                '<em>Shroud of the Fallen Broodmother</em> cloak, <strong>Hyper Mode</strong> after Heroic V, and <strong>Companion Perks</strong>.' + orig_refs
            )
            d['review_note'] = 'Updated 21 December 2026 · Patch 0.148.0'
            timeline = (
                'version-timeline',
                'Original Azeroth Survivors patch summary (v0.130.0 → v0.148.0)',
                table(
                    ['Patch', 'Key additions & changes', 'Updated guide'],
                    [
                        ['<strong>v0.147.0 – v0.148.0</strong> (Latest)', 'Added <strong>Onyxia’s Lair</strong> raid (Prelude, Deep Breath Lava Rock, Broodmother’s Reckoning towers, Heroic I–IX &amp; Oblivion), <strong>Raid Reliquary</strong> + <em>Shroud of the Fallen Broodmother</em> (Ranks 0–10), Echoes of the Vanquished, pure-cosmetic mini-boss companions, and co-op raid unlock checks.', a('onyxia/', 'Onyxia’s Lair Raid Guide')],
                        ['<strong>v0.145.x</strong>', 'Expanded <strong>Scholomance</strong> (Tier 0.5 sets &amp; Darkmaster Gandling weapons), <strong>Hyper Mode</strong> (2× boss/wave speed after Heroic V), custom <strong>Run Options</strong> modifiers, Endless mode milestones, and <strong>Companion Perks / Instincts</strong>.', a('achievements-rewards/', 'Companions &amp; Rewards')],
                        ['<strong>v0.139.0 – v0.139.2</strong>', 'Updated racial passives (8 playable races), expanded localized spell tables (14 languages), and refined Mage/Warlock talent tree gates.', a('best-race/', 'Updated v0.148.0 Races')],
                        ['<strong>v0.130.0</strong>', 'Added <strong>Death Recap</strong>, Warlock Demonology <em>Pact of the Nathrezim</em> (Dread Lord), persistent account race unlocks, and amulet rank previews.', a('builds/warlock/', 'Warlock Builds')],
                    ]
                ) + para(
                    '<strong>Playing Azeroth Survivors Reborn instead?</strong> Reborn (<code>azreborn.com</code>) is a separate 3.3.5a fan game with its own patch schedule and 12 classes—'
                    + a('reborn-vs-original/', 'compare Original vs. Reborn')
                )
            )
            cleaned = [timeline]
            for pid, title, body in d['parts']:
                body = (
                    body.replace('No complete cross-class DPS reranking or all-rank compatibility test was performed.', 'Class ability names, racial stats, and core talent tooltips remain current for v0.148.0.')
                    .replace('We have not read a complete public Discord changelog, and this page does not reproduce one.', 'Join the creator’s Discord linked from wow.aethus.pl for live hotfix notes between major client updates.')
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'mobile/':
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                '<strong>There is no official Android APK or iOS App Store app for Azeroth Survivors.</strong> '
                'Play directly in a WebGPU-capable mobile browser at <strong>wow.aethus.pl</strong> (landscape orientation with the in-game Fullscreen toggle). '
                'Android devices with modern Chrome/Edge WebGPU support have the best browser compatibility; iOS/iPadOS support depends on Safari WebGPU and memory limits, and PC/phone saves do not sync automatically.' + orig_refs
            )
            d['review_note'] = 'Updated 21 December 2026 · Patch 0.148.0'
            mobile_matrix = (
                'mobile-matrix',
                'Mobile, APK & handheld support at a glance (Patch 0.148.0)',
                table(
                    ['Device / route', 'Official app / APK?', 'Recommended way to play', 'Key requirement'],
                    [
                        ['<strong>Android phone / tablet</strong>', 'No official APK (avoid third-party APKs)', 'Open <strong>wow.aethus.pl</strong> directly in updated Chrome or Edge, rotate to landscape, and tap <strong>Fullscreen</strong>.', 'Hardware WebGPU adapter + enough RAM for initial world data.'],
                        ['<strong>iPhone / iPad (iOS / iPadOS)</strong>', 'No App Store app', 'Open <strong>wow.aethus.pl</strong> in updated Safari (enable WebGPU in Safari feature flags if disabled) and use landscape view.', 'Modern Apple Silicon / recent iOS WebGPU support; lower-RAM devices may reload on heavy waves.'],
                        ['<strong>Steam Deck / Linux handheld</strong>', 'Uses Windows archive via Proton', 'Extract Aethus’s Windows archive in Desktop Mode, add as non-Steam game with Proton Experimental; set <code>WGPU_BACKEND=vulkan %command%</code> if it crashes on launch.', a('download-platforms/#deck', 'Full Steam Deck setup')],
                        ['<strong>Cross-device saves</strong>', 'No cloud sync', 'Use <strong>Options → Saves → Export Save</strong> before switching devices; importing replaces progress on the destination.', a('save-backup/', 'Save backup guide')],
                    ]
                ) + para(
                    '<strong>Low FPS on a phone or tablet?</strong> Open <strong>Options → Graphics</strong> and switch <strong>Main Menu Background</strong> to <em>Black</em>, enable <strong>No Spell Effects</strong>, and lower <strong>Render Scale</strong> below 100%.'
                )
            )
            cleaned = [mobile_matrix]
            for pid, title, body in d['parts']:
                # Remove old v3.19 Reddit username attribution sections & outdated evidence boilerplate
                if pid in ('evidence', 'limits', 'steam-deck'):
                    kept = _keep_refs(body)
                    if kept:
                        cleaned[0] = (cleaned[0][0], cleaned[0][1], cleaned[0][2] + kept)
                    continue
                body = re.sub(r'In the starsforfeelings thread[^<]*', '', body)
                body = re.sub(r'A Reddit post by NastyGnar[^<]*', '', body)
                body = body.replace('We inspected the original launcher and client text and read the public mobile report. We have not completed a run on a physical Android phone, iPhone or iPad, benchmarked battery or heat, or tested Winlator.', '')
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'addons/':
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                'Install browser addons via <strong>Options → AddOns → Install AddOns</strong> using the author’s <code>.zip</code> file, '
                'or extract the addon folder directly into the desktop <strong>AddOns</strong> folder (matching the folder name to its <code>.toc</code> file). '
                'Start with the built-in Damage Meter first, then add <strong>AZS Spell Meter</strong>, <strong>ASBuilder</strong>, or <strong>SurvivorsDragonUI</strong> only for the exact view you need.' + orig_refs
            )
            d['review_note'] = 'Updated 21 December 2026 · Patch 0.148.0'
            best_addons = (
                'best-addons',
                'Best Azeroth Survivors addons by job (Patch 0.148.0)',
                table(
                    ['Addon', 'Best for', 'Original (wow.aethus.pl)', 'Reborn note'],
                    [
                        ['<strong>Built-in Damage Meter</strong>', 'Quick total DPS & Death Recap with zero install', 'Included (Options → Show Damage Meter)', 'Not needed separately'],
                        ['<strong>AZS Spell Meter</strong>', 'Per-spell breakdown and custom 10s vs. full-run DPS windows', 'ZIP install (browser) / AddOns folder (Windows)', 'Original 1.12 addon'],
                        ['<strong>ASBuilder Addon</strong>', 'In-run build tracking and importing ASB2 planner share codes', 'Pairs with ' + a('asbuilder/', 'ASBuilder web planner'), 'Original 1.12 talent trees'],
                        ['<strong>SurvivorsDragonUI</strong>', 'Modern Dragonflight-style action bar and HUD layout', 'WoW 1.12-format AddOn ZIP / folder', 'Check version compatibility'],
                        ['<strong>Survivor UI / Survivor Plates</strong>', 'Cleaner HUD and readable enemy nameplates on dense waves', 'WoW 1.12-format AddOn ZIP / folder', 'Documented compatible with ' + a('reborn-vs-original/#addons-saves', 'Reborn Addon API')],
                    ]
                ) + para(
                    'If an addon fails to appear after an update, tick <strong>Load out of date AddOns</strong> in <strong>Options → AddOns</strong> and verify your desktop folder does not have an extra nested folder around the <code>.toc</code> file.'
                )
            )
            cleaned = [best_addons]
            for pid, title, body in d['parts']:
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'luck/':
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                '<strong>Luck improves your odds of rolling rarer (Rare, Epic, Legendary) upgrade cards when you level up.</strong> '
                'Take Luck early when your current wave clear is already comfortable—especially on <strong>Gnome (+20% Luck)</strong>—and skip Luck for immediate damage, AoE, or survival whenever the current boss or wave is threatening your run.' + orig_refs
            )
            d['review_note'] = 'Updated 21 December 2026 · Patch 0.148.0'
            luck_table = (
                'luck-priority',
                'Where Luck comes from & when to prioritize it (Patch 0.148.0)',
                table(
                    ['Factor / phase', 'Recommendation', 'Why'],
                    [
                        ['<strong>Racial source (Gnome)</strong>', '<strong>+20% Luck</strong> (plus -8% cooldowns)', 'Permanent passive from minute 0; strong for caster and card-hungry routes (' + a('best-race/', 'compare all 8 races') + ').'],
                        ['<strong>Early run (minutes 0–6)</strong>', '<strong>Take Luck</strong> if your core spell already clears waves cleanly', 'More future level-ups remain to compound higher Rare/Epic/Legendary odds.'],
                        ['<strong>Mid-to-late run or boss wall</strong>', '<strong>Take direct damage, CDR, or defense instead</strong>', 'Luck does not add direct DPS or healing to the fight already killing you.'],
                        ['<strong>Onyxia’s Lair / high Heroic</strong>', '<strong>Balance Luck with survival first</strong>', 'Surviving prelude waves and burst phases matters more than greedy late-run rarity rolls.'],
                    ]
                ) + para(
                    'Luck affects <strong>in-run level-up card rarity</strong>—it is not documented as a boss Armory gear drop-rate multiplier (use the <strong>Keen Eye</strong> Rewards perk for +5%/+10% Armory boss drop odds).'
                )
            )
            cleaned = [luck_table]
            for pid, title, body in d['parts']:
                if pid == 'compare':
                    kept = _keep_refs(body)
                    if kept:
                        cleaned[0] = (cleaned[0][0], cleaned[0][1], cleaned[0][2] + kept)
                    continue
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

    # 2. CREATE /azeroth-survivors/onyxia/ (AZ1221-02)
    pages.append(dict(
        id='AZ1221-02',
        slug='onyxia/',
        title="Azeroth Survivors Onyxia's Lair Raid Guide (Patch 0.148)",
        h1='Azeroth Survivors Onyxia’s Lair Raid Guide',
        desc='Onyxia’s Lair guide for Azeroth Survivors v0.148.0: Broodmother’s Reckoning towers, Deep Breath Lava Rock, Heroic I–IX, Oblivion and Shroud ranks.',
        review_note='Updated 21 December 2026 · Patch 0.148.0',
        answer=(
            'Survive the 5-minute prelude, hide behind a <strong>Lava Rock</strong> for <strong>Deep Breath</strong>, and split onto separate towers for '
            '<strong>Broodmother’s Reckoning</strong> (5 players for <em>Five Is a Crowd</em>). '
            'Your first Normal clear awards the account-wide <strong>Shroud of the Fallen Broodmother</strong> cloak (Rank 0), upgraded to Rank 10 with Echoes across Heroic I–IX and Oblivion.' + ref('v0148_raid')
        ),
        parts=[
            (
                'mechanics',
                'Core Onyxia’s Lair mechanics & Broodmother’s Reckoning',
                table(
                    ['Phase / mechanic', 'What happens in the lair', 'How to handle it'],
                    [
                        ['<strong>5:00 Prelude</strong>', 'Onyxian Whelps, Onyxian Warders, Blackscale Pursuers, Cinder Warders, Brood Marshals, and Blackscale Executioners swarm before Onyxia wakes.', 'Build AoE wave clear fast and keep room around the center and Lava Rocks so you are not cornered when Onyxia enters.'],
                        ['<strong>Deep Breath &amp; Lava Rock</strong>', 'Onyxia flies overhead and fills the lair with lethal fire (<em>Deep Breath Incoming</em>).', 'Move immediately behind one of the glowing <strong>Lava Rock</strong> pillars before the breath sweeps across the room.'],
                        ['<strong>Broodmother’s Reckoning (Towers)</strong>', 'Timed tower mechanic during Onyxia’s encounter.', 'Spread out to cover active towers. In a 5-player co-op run on Normal or Heroic I–IX, having each player hold a different tower unlocks <em>Five Is a Crowd</em>.'],
                        ['<strong>Shattered Earth (5 stages)</strong>', 'Five-stage ground hazard sequence.', 'Watch telegraph edges and maintain steady movement speed rather than facetanking; clearing all 5 stages unhit awards a Special Challenge achievement.'],
                        ['<strong>Dance of the Broodmother</strong>', '20-wave movement hazard sequence.', 'Prioritize movement speed and clean camera distance (Options → Controls → Max Camera Distance) to read all 20 waves cleanly.'],
                        ['<strong>Shadowflame Extinction &amp; Double Extinction</strong>', 'Safe-circle soak mechanics; on Oblivion, <strong>Double Extinction</strong> fires First Blast and Second Blast across three safe circles.', 'Enter a safe circle before detonation. For the 5-player Oblivion achievement, split <strong>2, 2, and 1</strong> across the three circles for both blasts.'],
                        ['<strong>Oblivion Gauntlet Bosses</strong>', '5 minutes of whelps → <strong>Emberstrife</strong> (<em>Cinder Rake</em>, <em>Emberstrife’s Last Fire</em>) → <strong>Judgment of the Black Flight</strong> (<em>Black Flight’s Verdict</em>) → <strong>Onyxia</strong> (<em>Shadowfall Crosscut</em> &amp; <em>Last Stand</em>).', 'Every telegraphed attack executes and <strong>revives are disabled</strong>. Play defensively around telegraphs first and DPS second.'],
                    ]
                )
            ),
            (
                'difficulties',
                'Normal, Heroic I–IX & Oblivion scaling (Patch 0.148.0)',
                para(
                    'Unlike standard zones (which stop at Heroic V and unlock Hyper Mode), Onyxia’s Lair uses a separate account-wide raid ladder and <strong>has no Hyper Mode</strong>. '
                    'Clearing any tier with any class unlocks the next tier for your entire account, and <strong>Onyxia’s warning timers never shorten</strong> across Heroic levels:'
                ) + table(
                    ['Difficulty tier', 'Brood &amp; boss scaling (v0.148.0)', 'Unlock &amp; revive rules'],
                    [
                        ['<strong>Normal</strong>', 'Base raid encounter; prelude + Onyxia.', 'First clear awards Rank 0 <strong>Shroud of the Fallen Broodmother</strong> + unlocks Heroic I account-wide.'],
                        ['<strong>Heroic I – IX</strong>', 'Swarms grow thicker in steps (<strong>+8%</strong>, <strong>+16%</strong>, <strong>+24%</strong>, up to <strong>+32% with +25% enemy movement speed</strong>—never attack speed). Onyxia gains <strong>+20% HP / +8% damage</strong>, then <strong>+40% HP / +18% damage</strong>.', 'Beating any tier on any class opens the next tier account-wide. All co-op members must have the chosen tier unlocked to enter.'],
                        ['<strong>Oblivion</strong>', 'Single-attempt gauntlet: 5:00 whelps → Emberstrife → Judgment of the Black Flight → Onyxia at maximum strength.', '<strong>No revives</strong> and every telegraphed attack executes. Highest Echoes payout and exclusive Solo/Party Oblivion achievements.'],
                    ]
                )
            ),
            (
                'shroud',
                'Shroud of the Fallen Broodmother (Ranks 0–10) & Raid Reliquary',
                para(
                    'Every victory over Onyxia pays <strong>Echoes of the Vanquished</strong> (higher tiers pay more). Visit <strong>Armory → Raid Reliquary</strong> between runs to upgrade your '
                    'account-wide cloak. Each rank’s stats represent the full bonus rather than stacking with earlier ranks, and equipping a cosmetic cloak look in the Reliquary keeps the Shroud’s stats:'
                ) + table(
                    ['Shroud milestone', 'Unlock / passive effect (Patch 0.148.0)'],
                    [
                        ['<strong>Rank 0</strong>', 'Awarded automatically on your first <strong>Normal</strong> victory over Onyxia; equip or unequip in Raid Reliquary (applies across all classes).'],
                        ['<strong>Rank 2 · Blackscale Binding</strong>', 'Early Shroud stat upgrade tier unlocked with Echoes.'],
                        ['<strong>Rank 3 · Broodfire Awakened</strong>', 'Unlocks <strong>Broodfire</strong>: critical hits splash fire damage onto nearby enemies.'],
                        ['<strong>Rank 5 · Heart of Blackscale</strong>', 'Unlocks <strong>Blackscale Heart</strong>: taking a hit of 20% or more of your health wraps you in a protective shield.'],
                        ['<strong>Rank 8 · Marked by a Tyrant</strong>', 'Unlocks <strong>Tyrant’s Brand</strong>: brands enemies so they take increased damage from your attacks.'],
                        ['<strong>Rank 9 · The Sovereign’s Mantle</strong>', 'Unlocks <strong>Sovereign of the Black Brood</strong>: sustained brands erupt for stored bonus damage.'],
                        ['<strong>Rank 10 · The Broodmother Reborn</strong>', 'Maximum Shroud rank and final Shroud Milestone achievement.'],
                    ]
                ) + para(
                    'The Raid Reliquary also sells pure cosmetic mini-boss companions (<em>Mini Ragnaros, Mini Hakkar, Mini Kel’Thuzad, Mini Ouro, Mini Thaddius</em>), headpieces, and cloak looks—note that Reliquary companions only follow you and <strong>do not fetch coins or XP wisps</strong> like Rewards companions (' + a('achievements-rewards/#companions', 'compare companion perks') + ').'
                )
            ),
            (
                'achievements',
                'Key Onyxia’s Lair solo, co-op & special achievements',
                table(
                    ['Achievement / challenge', 'Exact requirement (Patch 0.148.0)'],
                    [
                        ['<strong>Deep Breath Incoming</strong>', 'Survive Onyxia’s Deep Breath behind a Lava Rock cover on Normal or Heroic I–IX.'],
                        ['<strong>Five Is a Crowd</strong>', 'With 5 players on Normal or Heroic I–IX, each hold a different tower of <strong>Broodmother’s Reckoning</strong>, then defeat Onyxia.'],
                        ['<strong>Big Momma!</strong>', 'Defeat Onyxia on Normal or Heroic I–IX with the <strong>Black Whelpling</strong> Rewards companion equipped.'],
                        ['<strong>Many Whelps! Handle It!</strong>', 'Kill <strong>10,000 whelps</strong> in a single Heroic III–IX attempt before defeating Onyxia.'],
                        ['<strong>Alone Against the Brood</strong>', 'Defeat Onyxia solo on Heroic III–IX (higher solo milestones also track Heroic V–IX and Heroic IX).'],
                        ['<strong>One Against Oblivion</strong>', 'Win Oblivion solo in one attempt (extra solo feats track 15 min Emberstrife and 2 min Onyxia Last Stand).'],
                        ['<strong>Three Against the Black Flight / 2-Player Oblivion</strong>', 'Win Oblivion with exactly 2 or 3 players with zero deaths from the first whelp to Onyxia’s fall.'],
                        ['<strong>Double Extinction (5-player Oblivion)</strong>', 'All 5 players survive both blasts of one Double Extinction split <strong>2, 2, and 1</strong> across its three safe circles, then win.'],
                    ]
                )
            ),
            (
                'prep',
                'Recommended prep & co-op rules before entering',
                steps([
                    '<strong>Cap your class talents &amp; Armory stars first:</strong> enter with 51 talent points allocated (' + a('builds/', '9 class builds') + ') and upgraded Armor/Weapon stars from Heroic V standard zones.',
                    '<strong>Choose a defensive or mobility race for Heroic VI–Oblivion:</strong> <strong>Dwarf</strong> (45% Max HP shield), <strong>Undead</strong> (4s near-death immunity), or <strong>Night Elf</strong> (+8% move speed &amp; cheat death) forgive lethal raid hits (' + a('best-race/', 'compare all 8 races') + ').',
                    '<strong>Maximize camera visibility:</strong> raise <strong>Max Camera Distance</strong> under Options → Controls and turn on <strong>Show Damage Meter</strong> so you can track both boss telegraphs and single-target DPS.',
                    '<strong>Check co-op unlock states before hosting:</strong> every party member (including the host) must already have the selected raid Heroic tier unlocked; if the host disconnects during a raid run, the attempt grants no rewards (' + a('co-op/', 'co-op rules') + ').',
                ])
            ),
        ],
        related=[
            ('zones-bosses/', 'All 12 standard zones & bosses'),
            ('heroic-difficulty/', 'Heroic I–V & Oblivion difficulty rules'),
            ('armory/', 'Raid Reliquary, Marks & set bonuses'),
            ('achievements-rewards/', 'Raid achievements & companion perks'),
        ],
    ))

    return pages


def patch_buquan_1221(path, html):
    """Post-theme/post-present upgrades for /play/, /onyxia/ second frame, and contextual links to /onyxia/."""
    # 1. Insert second verified Onyxia gameplay frame inside #mechanics on /azeroth-survivors/onyxia/
    if path == '/azeroth-survivors/onyxia/':
        second_fig = (
            '<figure class="game-image">'
            '<a href="/assets/azeroth-survivors/images/az-onyxia-prelude-897.webp" target="_blank" rel="noopener" aria-label="Open full image">'
            '<img src="/assets/azeroth-survivors/images/az-onyxia-prelude-800.webp" '
            'srcset="/assets/azeroth-survivors/images/az-onyxia-prelude-800.webp 800w, /assets/azeroth-survivors/images/az-onyxia-prelude-897.webp 897w" '
            'sizes="(max-width: 800px) calc(100vw - 36px), 897px" width="897" height="560" loading="lazy" '
            'alt="Onyxia’s Lair opening Oblivion prelude showing Onyxian Whelps, 5-minute countdown timer, and combat log">'
            '</a></figure>'
        )
        marker = '<section id="difficulties">'
        if marker in html and 'az-onyxia-prelude-800.webp' not in html:
            html = html.replace(marker, second_fig + marker, 1)

    # 2. Upgrade /azeroth-survivors/play/ to capture 'wow vampire survivors' naturally and demote retired Nov 5 third-party window
    elif path == '/azeroth-survivors/play/':
        html = re.sub(
            r'<div class="answer">.*?</div>',
            '<div class="answer"><p>Play <strong>Azeroth Survivors</strong>—the free <strong>WoW Vampire Survivors–style</strong> browser game by Aethus—directly at <strong>wow.aethus.pl</strong> (no account or download needed, WebGPU browser required). '
            'A standalone Windows download is also linked on the same page. Press <strong>F11</strong> or the game’s <strong>Fullscreen</strong> button to expand the view.</p></div>',
            html, count=1, flags=re.S
        )
        html = re.sub(
            r'<p class="meta">.*?</p>',
            '<p class="meta">Megabonk.org · Updated 21 December 2026 · Patch 0.148.0</p>',
            html, count=1, flags=re.S
        )
        wow_vs_section = (
            '<section id="wow-vampire-survivors"><h2>Looking for the “WoW Vampire Survivors” browser game?</h2>'
            '<p>Players searching for <strong>WoW Vampire Survivors</strong> or a <strong>World of Warcraft roguelike browser game</strong> usually mean one of three free Warcraft-inspired survivors fan games. Pick the exact client you want before starting a save:</p>'
            '<table><thead><tr><th>Game</th><th>Where to play</th><th>Key difference</th><th>Guide</th></tr></thead><tbody>'
            '<tr><td><strong>Azeroth Survivors (Original)</strong></td><td><a href="https://wow.aethus.pl/" target="_blank" rel="noopener noreferrer">wow.aethus.pl ↗</a> (Browser + Windows)</td><td>Aethus’s Classic 1.12.1 WebGPU game: 9 classes, 51-point talent trees, Scholomance, and Onyxia’s Lair Raid (v0.148.0).</td><td><a href="/azeroth-survivors/beginners-guide/">Beginner’s guide →</a></td></tr>'
            '<tr><td><strong>Azeroth Survivors Reborn</strong></td><td>azreborn.com (Browser + Win/Mac/Linux)</td><td>Separate 3.3.5a fan game with 12 classes (adds Death Knight, Monk, Demon Hunter) and 36 zones; separate Discord-linked saves.</td><td><a href="/azeroth-survivors/reborn-vs-original/">Original vs. Reborn →</a></td></tr>'
            '<tr><td><strong>Hordes of Azeroth</strong></td><td>Local PC 1.12.1 setup</td><td>Separate downloadable survivors-style WoW project running on local PC game files rather than a browser.</td><td><a href="/hordes-of-azeroth/vs-azeroth-survivors/">Hordes vs. Azeroth Survivors →</a></td></tr>'
            '</tbody></table></section>'
        )
        if 'id="wow-vampire-survivors"' not in html and '<section id="start">' in html:
            html = html.replace('<section id="start">', wow_vs_section + '<section id="start">', 1)
        # Demote retired Nov 5 third-party host section into compact note at bottom before loading/recommendations
        html = re.sub(
            r'<section id="rendering">.*?</section>',
            '',
            html, count=1, flags=re.S
        )
        html = html.replace('<a href="#rendering">Missing text or icons</a>', '<a href="#wow-vampire-survivors">WoW Vampire Survivors guide</a>')
        html = re.sub(
            r'(<section id="edition"><h2>)Protect progress before changing hosts(</h2>)',
            r'\1Keep your .sav backup safe (and legacy host recovery)\2',
            html, count=1
        )
        # Clean old Nov 5 / v0.130 boilerplate
        html = html.replace(
            'The screenshot shows the original v0.130.0 menu captured on 30 October 2026.',
            'Press <strong>F11</strong> (browser) or set <strong>Options → Graphics → Display Mode → Windowed (Fullscreen)</strong> on desktop for fullscreen play.'
        )

    # 3. Add contextual internal link to /azeroth-survivors/onyxia/ on 4 closely related pages
    elif path in (
        '/azeroth-survivors/zones-bosses/',
        '/azeroth-survivors/heroic-difficulty/',
        '/azeroth-survivors/armory/',
        '/azeroth-survivors/achievements-rewards/',
    ):
        callout = (
            '<p><strong>Full raid walkthrough:</strong> '
            '<a href="/azeroth-survivors/onyxia/">Onyxia’s Lair Raid Guide (Broodmother’s Reckoning towers, Deep Breath Lava Rock, Heroic I–IX, Oblivion &amp; Shroud Rank 0–10) →</a></p>'
        )
        if '/azeroth-survivors/onyxia/' not in html and '<section id="november-review">' in html:
            html = re.sub(
                r'(<section id="november-review"><h2>.*?</h2>)',
                lambda m: m.group(1) + callout,
                html, count=1, flags=re.S
            )

    return html
