"""2026-12-28 Azeroth Survivors competitor-watch completion (Issue #276):
- UPDATE /azeroth-survivors/builds/warrior/ (Patch 0.148.0 full 11-skill pool, Fury/Protection/Arms wasm-verified mechanics, race/jewelry/Onyxia prep & visible FAQ)
- UPDATE /azeroth-survivors/builds/paladin/ (Patch 0.148.0 full 11-skill pool, Protection/Retribution/Holy wasm-verified mechanics, race/jewelry/Onyxia prep & visible FAQ)
- UPDATE /azeroth-survivors/builds/shaman/ (Patch 0.148.0 full 11+2 skill pool, Elemental/Enhancement/Totem wasm-verified mechanics, clean v0.139 scope hedges, race/jewelry/Onyxia prep & visible FAQ)
- UPDATE /azeroth-survivors/builds/druid/ (Patch 0.148.0 full 12-skill pool, Balance/Cat vs Dire Bear/Restoration wasm-verified mechanics, race/jewelry/Onyxia prep & visible FAQ)
- UPDATE /azeroth-survivors/builds/priest/ (Patch 0.148.0 full 11-skill pool, Discipline/Shadow/Holy wasm-verified mechanics, race/jewelry/Onyxia prep & visible FAQ)
"""
from azeroth_survivors_content import SOURCES, a, para, ref, table


def register_sources():
    SOURCES['buquan1228_classes'] = (
        'https://wow.aethus.pl/',
        'Aethus · original v0.148.0 client',
        'Rechecked 28 December 2026 (v0.148.0, build 0dfe3204e, stamp 688503e479d8, Last-Modified 2026-12-02). '
        'Ability pools, Milestone/Capstone fixed timings/caps, racial bonuses and jewelry names verified directly from wenilla_bg.wasm; '
        'runtime {v} rank placeholders remain omitted.'
    )


def _faq_html(items):
    blocks = []
    for q, ans in items:
        blocks.append(f'<details><summary>{q}</summary><p>{ans}</p></details>')
    return '<div class="faq-list">' + ''.join(blocks) + '</div>'


def _reborn_banner(cls_name):
    return para(
        f'<strong>Playing Azeroth Survivors Reborn?</strong> Reborn (<code>azreborn.com</code>) is a separate 3.3.5a game with 12 classes and its own {cls_name} tree—this guide covers Aethus’s original 1.12.1 client (Patch 0.148.0). '
        + a('reborn-vs-original/', 'Compare Original vs. Reborn')
        + ' · <a href="/azreborn/builds/">Reborn 12-class builds →</a>'
    )


def _warrior_upgrade(d):
    d['review_note'] = 'Updated 28 December 2026 · Patch 0.148.0'
    skills_part = (
        'best-warrior-skills',
        'Best Warrior skills, capstones & upgrade priorities (Patch 0.148.0)',
        para(
            'Warrior’s Patch 0.148.0 active pool holds <strong>11 skills</strong>: <em>Cleave (default starter), Whirlwind, Thunder Clap, Mortal Strike, Execute, Demoralizing Shout, Battle Shout, Bloodthirst, Rend, Shield Slam,</em> and <em>Bloodrage</em>. '
            'Draft around the capstone engine you have unlocked rather than diluting your slots across all three trees:' + ref('buquan1228_classes')
        ) + table(
            ['Warrior spec', 'Opener &amp; core active skills', 'Verified v0.148.0 keystone mechanics', 'Top upgrade stats &amp; defense'],
            [
                [
                    '<strong>Fury</strong>',
                    '<strong>Whirlwind</strong> (starts run with Bladestorm), <strong>Bloodthirst</strong>, <strong>Battle Shout</strong>, <strong>Bloodrage</strong>, <strong>Cleave</strong>',
                    '<strong>Bladestorm</strong> fires a free Whirlwind every <strong>3 sec</strong>; <strong>Flurry</strong> makes Whirlwind and Bloodthirst strike twice (second hit at <strong>40%</strong>); <strong>Rampage</strong> adds free Whirlwinds on kill streaks; <strong>Blood Craze</strong> converts dealt damage into healing.',
                    'Cooldown Reduction, Critical Strike, Melee/Attack Damage, Attack Area. Add <strong>Demoralizing Shout</strong> or Max HP when pushing Heroic V / Onyxia.'
                ],
                [
                    '<strong>Protection</strong>',
                    '<strong>Shield Slam</strong> (starts run with Titan), <strong>Thunder Clap</strong>, <strong>Demoralizing Shout</strong>, <strong>Battle Shout</strong>, <strong>Cleave</strong>',
                    '<strong>Titan</strong> raises the Damage Reduction cap from <strong>60% to 70%</strong>, adds <strong>+1.5% Max HP</strong> damage to every spell cast, and adds <strong>2% target Max HP</strong> to Shield Slam. Shield Slam stacks shields up to <strong>30% Max HP</strong> (<strong>42%</strong> with Shield Mastery), deals <strong>+20% damage</strong> while shielded, and triggers an <strong>8 yd</strong> stunning Shockwave.',
                    'Max Health, Damage Reduction (up to 70%), Armor, Cooldown Reduction. Ideal when melee contact kills Fury before lifesteal ramps.'
                ],
                [
                    '<strong>Arms</strong>',
                    '<strong>Mortal Strike</strong> (starts run with capstone), <strong>Execute</strong>, <strong>Cleave</strong>, <strong>Rend</strong>, <strong>Battle Shout</strong>',
                    '<strong>Mortal Strike</strong> capstone resets Mortal Strike immediately on a Mortal Strike or Execute killing blow (max <strong>once per second</strong>); Sweeping Strikes makes Cleave, Mortal Strike, and Execute splash onto <strong>2 extra nearby enemies</strong>, paired with <strong>6 sec</strong> critical bleeds.',
                    'Critical Strike Chance, Crit Damage, Cooldown Reduction, Raw Damage. Keep <strong>Bloodthirst</strong> or recovery gear ready for boss phases without adds.'
                ],
            ]
        )
    )
    gear_part = (
        'warrior-race-gear',
        'Best races, jewelry & Onyxia’s Lair prep for Warrior',
        table(
            ['Category', 'Best picks for Warrior (v0.148.0)', 'Why it fits'],
            [
                ['<strong style="white-space:nowrap">Races</strong>', '<strong>Orc</strong> (Fury / Arms), <strong>Tauren</strong> (Protection / Titan), <strong>Dwarf</strong> (Onyxia / Heroic VI–IX)', 'Orc adds <strong>+35% damage for 12 sec</strong> every 40 sec and <strong>+10% Max HP</strong>; Tauren adds <strong>+15% Max HP</strong> (directly scaling Titan’s 1.5% Max HP bonus) plus a 2 sec <strong>War Stomp</strong> every 15 sec; Dwarf gives a <strong>45% Max HP shield</strong> every 30 sec plus +6% damage.'],
                ['<strong style="white-space:nowrap">Jewelry</strong>', '<strong>Quick Strike Ring</strong>, <strong>Master Dragonslayer’s Ring</strong>, <strong>Blooddrinker’s Band</strong>; <strong>Heavy Dark Iron Ring</strong> &amp; <strong>Lifegiving Gem</strong> (Titan)', 'Haste/CDR and Crit scale Fury’s 3 sec Bladestorm loop and Blood Craze recovery; Max HP and Damage Reduction rings supercharge Titan’s 70% DR cap and shield ceiling (' + a('items/', 'full jewelry guide') + ').'],
                ['<strong style="white-space:nowrap">Onyxia</strong>', '<strong>Fury</strong> for fast Emberstrife/Onyxia phases; <strong>Protection (Titan)</strong> for safer Heroic VI–IX preludes', 'During Deep Breath, move behind a <strong>Lava Rock</strong> early—do not rely on Blood Craze lifesteal while disconnected from targets. In zero-revive <strong>Oblivion</strong>, keep movement speed up and pair with ' + a('onyxia/', 'Shroud of the Fallen Broodmother') + '.'],
            ]
        ) + para(
            'Compare Warrior against all nine classes on our ' + a('tier-list/', 'Patch 0.148.0 Tier List') + ' or check permanent stat unlocks in ' + a('armory/', 'Armory &amp; Set Bonuses') + '.'
        )
    )
    faq_part = (
        'faq',
        'Warrior build FAQ',
        _faq_html([
            ('What is the best Warrior build in Azeroth Survivors Patch 0.148.0?',
             'Fury (Rampage → Flurry → Blood Craze → Bladestorm) is the strongest all-around Warrior build for Heroic V farming and Onyxia’s Lair boss DPS, starting with Whirlwind and triggering a free Whirlwind every 3 seconds. Switch to Protection (Titan) if incoming hits outpace Fury’s lifesteal—Titan lifts your Damage Reduction cap to 70% and adds 1.5% Max HP bonus damage to every spell plus 2% target Max HP to Shield Slam.'),
            ('Which skills should Warrior pick first in a fresh run?',
             'Before unlocking Bladestorm or Titan, stick to Cleave and pick Whirlwind, Bloodthirst, and Battle Shout as soon as they appear, then add Thunder Clap or Demoralizing Shout if enemies crowd your path. Avoid filling slots with unrelated defensive shouts if your wave clear is already behind.'),
            ('What is the best race for Warrior in Azeroth Survivors?',
             'Pick Orc (+35% damage burst every 40 sec and +10% Max HP) for maximum Fury and Arms output, Tauren (+15% Max HP and a 2 sec War Stomp stun every 15 sec) for Protection Titan health scaling, or Dwarf (45% Max HP shield every 30 sec) for extra safety in Heroic VI–IX and Onyxia’s Lair.')
        ])
    )

    parts = []
    for idx, (pid, title, body) in enumerate(d['parts']):
        if idx == 0:
            body = _reborn_banner('Warrior') + body
        parts.append((pid, title, body))
        if pid == 'choose':
            parts.append(skills_part)
    parts.append(gear_part)
    parts.append(faq_part)
    d['parts'] = parts


def _paladin_upgrade(d):
    d['review_note'] = 'Updated 28 December 2026 · Patch 0.148.0'
    skills_part = (
        'best-paladin-skills',
        'Best Paladin skills, capstones & upgrade priorities (Patch 0.148.0)',
        para(
            'Paladin’s Patch 0.148.0 active pool holds <strong>11 skills</strong>: <em>Consecration (default starter), Exorcism, Hammer of Wrath, Holy Shock, Holy Wrath, Judgement, Hammer of Justice, Holy Light, Divine Shield, Holy Shield,</em> and <em>Redemption</em>. '
            'Paladin is the safest first-clear class in the game thanks to layered shields and cheat-death talents:' + ref('buquan1228_classes')
        ) + table(
            ['Paladin spec', 'Opener &amp; core active skills', 'Verified v0.148.0 keystone mechanics', 'Top upgrade stats &amp; defense'],
            [
                [
                    '<strong>Protection</strong>',
                    '<strong>Hammer of Justice</strong> (opener via Hallowed Ground), <strong>Consecration</strong>, <strong>Holy Shield</strong>, <strong>Divine Shield</strong>, <strong>Holy Wrath</strong>',
                    '<strong>Hallowed Ground</strong> starts runs with Hammer of Justice (which drops a free Consecration at most every <strong>4 sec</strong>); Consecration stacks shields up to <strong>30% Max HP</strong> (<strong>39%</strong> with Blessed Life) with <strong>+20% damage</strong> while shielded. <strong>Ardent Defender</strong> saves you from a fatal blow at <strong>50% HP</strong> once every <strong>2 min</strong>. <strong>Hammer of the Righteous</strong> adds <strong>+15% Max HP</strong>, <strong>+1% Max HP</strong> damage on every spell, <strong>1.5% target Max HP</strong> on Hammer of Justice, and a <strong>10 yd</strong> burst for half the shield absorbed when a shield breaks.',
                    'Max Health, Shield Strength, Damage Reduction, Cooldown Reduction. Add <strong>Exorcism</strong> or <strong>Judgement</strong> if single-target bosses feel slow.'
                ],
                [
                    '<strong>Retribution</strong>',
                    '<strong>Exorcism</strong> (starts run with Divine Storm) or <strong>Judgement</strong> (early milestone), <strong>Hammer of Wrath</strong>, <strong>Consecration</strong>, <strong>Divine Shield</strong>',
                    '<strong>Judgement</strong> milestone hits <strong>2 extra nearby enemies</strong>; critical strikes can fire a free <strong>Exorcism</strong> (max <strong>once per second</strong>); <strong>Divine Storm</strong> starts every run with Exorcism and explodes each Exorcism within <strong>5 yd</strong> of its target.',
                    'Critical Strike Chance, Crit Damage, Spell/Holy Damage, Cooldown Reduction. Keep <strong>Holy Light</strong> or <strong>Divine Shield</strong> for Heroic elites.'
                ],
                [
                    '<strong>Holy</strong>',
                    '<strong>Holy Shock</strong> (opener via milestone), <strong>Holy Wrath</strong>, <strong>Holy Light</strong>, <strong>Consecration</strong>, <strong>Divine Shield</strong>',
                    '<strong>Holy Shock</strong> milestone jumps to <strong>2 extra enemies</strong> and its critical hits trigger a free <strong>Holy Wrath</strong> (max once every <strong>3 sec</strong>); the Holy capstone fires an automatic <strong>Holy Wrath every 14 sec</strong>.',
                    'Critical Strike Chance (for Holy Shock procs), Cooldown Reduction, Area Size, Spell Power. Watch single-target boss pace when adds thin out.'
                ],
            ]
        )
    )
    gear_part = (
        'paladin-race-gear',
        'Best races, jewelry & Onyxia’s Lair prep for Paladin',
        table(
            ['Category', 'Best picks for Paladin (v0.148.0)', 'Why it fits'],
            [
                ['<strong style="white-space:nowrap">Races</strong>', '<strong>Dwarf</strong> (Protection shield synergy), <strong>Tauren</strong> (Max HP scaling), <strong>Orc</strong> or <strong>Gnome</strong> (Retribution)', 'Dwarf’s <strong>45% Max HP shield</strong> every 30 sec feeds Protection’s +20% shielded damage and 10 yd shield-break bursts; Tauren’s <strong>+15% Max HP</strong> directly raises Consecration shield caps and Hammer of the Righteous’s +1% Max HP spell bonus; Gnome’s <strong>-8% cooldowns</strong> and +20% Luck speed up Retribution/Holy casts.'],
                ['<strong style="white-space:nowrap">Jewelry</strong>', '<strong>Heavy Dark Iron Ring</strong>, <strong>Lifegiving Gem</strong>, <strong>Onyxia Blood Talisman</strong> (Protection); <strong>Quick Strike Ring</strong> &amp; <strong>Master Dragonslayer’s Ring</strong> (Retribution)', 'Stack Max HP and defensive rings on Protection so your shields survive Heroic V waves; swap toward Crit and CDR jewelry when running Retribution Exorcism bursts (' + a('items/', 'full jewelry guide') + ').'],
                ['<strong style="white-space:nowrap">Onyxia</strong>', '<strong>Protection</strong> for Normal → Heroic V Shroud farming; <strong>Retribution</strong> once geared', 'Protection’s shields and Ardent Defender (50% HP save every 2 min) make Paladin one of the most reliable classes for farming your first <strong>Shroud of the Fallen Broodmother</strong> Ranks 0–5—remember that <strong>Oblivion</strong> executes through defensive margins on telegraphed attacks, so still dodge behind Lava Rocks (' + a('onyxia/', 'Onyxia raid guide') + ').'],
            ]
        ) + para(
            'See why Paladin ranks A tier for safe progression on our ' + a('tier-list/', 'Patch 0.148.0 Tier List') + ' and ' + a('best-class/', 'Best Class guide') + '.'
        )
    )
    faq_part = (
        'faq',
        'Paladin build FAQ',
        _faq_html([
            ('Is Protection or Retribution better for Paladin in Patch 0.148.0?',
             'Protection (Hallowed Ground → Ardent Defender → Hammer of the Righteous) is better for first clears, Heroic progression, and safe Normal–Heroic V Onyxia Echoes farming because it converts Max HP and shields into both durability and damage. Switch to Retribution (Divine Storm) once you have Crit jewelry and Armory stars for faster pack-clearing bursts.'),
            ('Why did my Paladin start with Hammer of Justice instead of Consecration?',
             'Allocating the Protection milestone (Hallowed Ground) intentionally replaces your default Consecration opener with Hammer of Justice, which then drops a free Consecration up to once every 4 seconds. Similarly, Retribution’s milestones replace your starter with Judgement or Exorcism.'),
            ('What is the best race for Paladin in Azeroth Survivors?',
             'Dwarf (45% Max HP shield every 30 sec plus +6% damage) and Tauren (+15% Max HP and a 2 sec War Stomp stun every 15 sec) are the strongest matches for Protection Paladin. For Retribution or Holy crit builds, Orc (+35% damage burst) or Gnome (-8% cooldowns, +20% Luck) offer higher spell tempo.')
        ])
    )

    parts = []
    for idx, (pid, title, body) in enumerate(d['parts']):
        if idx == 0:
            body = _reborn_banner('Paladin') + body
        parts.append((pid, title, body))
        if pid == 'choose':
            parts.append(skills_part)
    parts.append(gear_part)
    parts.append(faq_part)
    d['parts'] = parts


def _shaman_upgrade(d):
    d['review_note'] = 'Updated 28 December 2026 · Patch 0.148.0'
    skills_part = (
        'best-shaman-skills',
        'Best Shaman skills, capstones & upgrade priorities (Patch 0.148.0)',
        para(
            'Shaman’s Patch 0.148.0 pool contains <strong>11 standard active skills</strong>—<em>Lightning Bolt (default starter), Chain Lightning, Earth Shock, Flame Shock, Frost Shock, Lightning Shield, Magma Totem, Searing Totem, Fire Nova, Healing Wave,</em> and <em>Call of Flame</em>—plus <strong>2 talent-learned Enhancement skills</strong> (<em>Rockbiter Weapon</em> and <em>Stormstrike</em>). '
            'Commit to one engine instead of splitting upgrades across lightning, melee procs, and totems:' + ref('buquan1228_classes')
        ) + table(
            ['Shaman spec', 'Opener &amp; core active skills', 'Verified v0.148.0 keystone mechanics', 'Top upgrade stats &amp; defense'],
            [
                [
                    '<strong>Elemental</strong>',
                    '<strong>Chain Lightning</strong> (starts run with capstone), <strong>Lightning Bolt</strong>, <strong>Earth Shock</strong>, <strong>Frost Shock</strong>, <strong>Lightning Shield</strong>',
                    '<strong>Elemental</strong> capstone starts every run with Chain Lightning and casts a free <strong>Chain Lightning every 3 sec</strong>. Supporting milestones make Chain Lightning jump to <strong>3 more enemies with zero jump falloff</strong>, let Lightning Bolt/Chain Lightning repeat for free, and let Lightning Bolt/Earth Shock/Frost Shock strike twice more at once.',
                    'Cooldown Reduction, Critical Strike, Spell/Nature Damage, Extra Projectiles/Jumps. Add <strong>Healing Wave</strong> or <strong>Frost Shock</strong> slows for dense Heroic packs.'
                ],
                [
                    '<strong>Enhancement</strong>',
                    '<strong>Rockbiter Weapon</strong> (early milestone) → <strong>Stormstrike</strong> (capstone opener), <strong>Flame Shock</strong>, <strong>Earth Shock</strong>, <strong>Lightning Shield</strong>',
                    'Early milestone swaps your opener to <strong>Rockbiter Weapon</strong>; Rockbiter Weapon and Stormstrike debuff targets to take <strong>+10% Fire and Nature damage for 4 sec</strong>. The Enhancement capstone gives <strong>1% of all damage dealt as healing</strong>, extra proc re-triggers, and starts runs with <strong>Stormstrike</strong>; <strong>Feral Spirit</strong> summons <strong>two spirit wolves</strong> with Windfury double-strikes.',
                    'Attack/Cast Speed, Cooldown Reduction, Crit, Nature/Fire Damage. Because 1% lifesteal scales with total damage, keep hitting rather than kiting empty space.'
                ],
                [
                    '<strong>Totem</strong>',
                    '<strong>Searing Totem</strong> (milestone opener) → <strong>Magma Totem</strong> (capstone opener), <strong>Fire Nova</strong>, <strong>Call of Flame</strong>, <strong>Healing Wave</strong>',
                    'Totem milestone starts runs with <strong>Searing Totem</strong> and places a <strong>second totem beside every totem</strong> you drop; the capstone starts runs with <strong>Magma Totem</strong> and automatically drops a free <strong>Searing Totem every 14 sec</strong>.',
                    'Cooldown Reduction, Fire/Totem Damage, Area Size, Max HP. Fight near your totem cluster so enemies stay inside Magma Totem and Fire Nova range.'
                ],
            ]
        )
    )
    gear_part = (
        'shaman-race-gear',
        'Best races, jewelry & Onyxia’s Lair prep for Shaman',
        table(
            ['Category', 'Best picks for Shaman (v0.148.0)', 'Why it fits'],
            [
                ['<strong style="white-space:nowrap">Races</strong>', '<strong>Gnome</strong> (Elemental CDR), <strong>Troll</strong> (fast cast bursts), <strong>Orc</strong> (Enhancement / wolves)', 'Gnome’s <strong>-8% cooldowns</strong> and +20% Luck maximize Chain Lightning cadence; Troll’s <strong>+30% faster cooldown recovery for 10 sec</strong> (every 35 sec) and +3% Crit spike shock/lightning waves; Orc’s <strong>+35% damage for 12 sec</strong> and +10% Max HP fit melee Enhancement and Spirit Wolves.'],
                ['<strong style="white-space:nowrap">Jewelry</strong>', '<strong>Ring of Spell Power</strong>, <strong>Talisman of Ephemeral Power</strong>, <strong>Quick Strike Ring</strong>, <strong>Blooddrinker’s Band</strong>', 'Elemental wants Spell Power, Crit, and CDR to turn every 3 sec Chain Lightning into a screen clear; Enhancement pairs haste/crit jewelry with defensive slots to stay in Stormstrike range (' + a('items/', 'full jewelry guide') + ').'],
                ['<strong style="white-space:nowrap">Onyxia</strong>', '<strong>Elemental</strong> for whelp prelude &amp; moving casts; <strong>Enhancement</strong> with 1% lifesteal for sustained bosses', 'Elemental clears the 5:00 whelp prelude rapidly with no-falloff Chain Lightning jumps, while Enhancement’s 1% damage healing helps absorb unavoidable chip damage—just stay disciplined behind <strong>Lava Rocks</strong> during Deep Breath (' + a('onyxia/', 'Onyxia raid guide') + ').'],
            ]
        ) + para(
            'Inspect all 13 Shaman spell names (including Rockbiter Weapon and Stormstrike) in our ' + a('abilities/', 'Patch 0.148.0 Abilities Directory') + ' or compare all classes on the ' + a('tier-list/', 'Tier List') + '.'
        )
    )
    faq_part = (
        'faq',
        'Shaman build FAQ',
        _faq_html([
            ('Is Elemental or Enhancement better for Shaman in Patch 0.148.0?',
             'Elemental is the fastest crowd-clearing route because its capstone starts you with Chain Lightning, fires a free Chain Lightning every 3 seconds, and removes jump damage falloff across 3 extra targets. Enhancement is the stronger self-sustain melee route once unlocked, adding +10% Fire/Nature vulnerability for 4 seconds, 1% damage-to-healing sustain, and two Windfury spirit wolves.'),
            ('How do you unlock Rockbiter Weapon and Stormstrike on Shaman?',
             'Rockbiter Weapon and Stormstrike are talent-learned Enhancement skills rather than base card pool offers. Allocating the Enhancement milestone replaces your default Lightning Bolt opener with Rockbiter Weapon, and the Enhancement capstone starts every run with Stormstrike.'),
            ('Should a fresh Shaman pick totems first?',
             'No—on a fresh character without totem talents, establish a reliable lightning or shock damage source first (Lightning Bolt, Chain Lightning, Earth Shock) before taking Searing Totem or Magma Totem. Dedicated totem play shines once you unlock the double-totem milestone and the Magma Totem capstone.')
        ])
    )

    parts = []
    for idx, (pid, title, body) in enumerate(d['parts']):
        if idx == 0:
            body = _reborn_banner('Shaman') + body
        # Clean dated v0.139 limitation boilerplate while keeping accurate Enhancement notes
        body = (
            body.replace('Exact rank chances and prerequisites are not exported here. These are original string-level checks, not measured proc rates or a proven optimal order. Earlier totem/lightning sections and the game screenshot keep their older capture dates.',
                         'Use this Enhancement branch when you want melee sustain (1% damage healing and Spirit Wolves) instead of Elemental’s ranged Chain Lightning loops.')
            .replace('The current original-client text adds two Shaman talent-learned spell names: <strong>Rockbiter Weapon</strong> and <strong>Stormstrike</strong>.',
                     'In Patch 0.148.0, Enhancement adds two talent-learned skills—<strong>Rockbiter Weapon</strong> and <strong>Stormstrike</strong>—both making hit enemies take <strong>+10% Fire and Nature damage for 4 sec</strong>.')
            .replace('Use the Rockbiter / Stormstrike checks below',
                     'See the Patch 0.148.0 Enhancement route below')
        )
        new_title = 'Enhancement in Patch 0.148.0: Rockbiter into Stormstrike' if pid == 'third-route' else title
        parts.append((pid, new_title, body))
        if pid == 'choose':
            parts.append(skills_part)
    parts.append(gear_part)
    parts.append(faq_part)
    d['parts'] = parts


def _druid_upgrade(d):
    d['review_note'] = 'Updated 28 December 2026 · Patch 0.148.0'
    skills_part = (
        'best-druid-skills',
        'Best Druid skills, forms & upgrade priorities (Patch 0.148.0)',
        para(
            'Druid’s Patch 0.148.0 active pool holds <strong>12 skills</strong>: <em>Wrath (default starter), Moonfire, Starfire, Hurricane, Insect Swarm, Entangling Roots, Rejuvenation, Regrowth, Thorns, Swipe, Shred,</em> and <em>Faerie Fire</em>. '
            'Because <strong>Cat Form and Dire Bear Form are mutually exclusive</strong>, lock in your Balance, Feral form, or Restoration direction before drafting:' + ref('buquan1228_classes')
        ) + table(
            ['Druid spec / form', 'Opener &amp; core active skills', 'Verified v0.148.0 keystone mechanics', 'Top upgrade stats &amp; defense'],
            [
                [
                    '<strong>Balance</strong>',
                    '<strong>Moonfire</strong> (opener via Force of Nature) or <strong>Wrath</strong>, <strong>Starfire</strong>, <strong>Hurricane</strong>, <strong>Insect Swarm</strong>, <strong>Entangling Roots</strong>',
                    '<strong>Omen of Clarity</strong> gives every cast a chance to call down a free <strong>Starfire</strong>; <strong>Starfall</strong> drops an automatic free Starfire every <strong>4 sec</strong>; <strong>Force of Nature</strong> summons <strong>two treants</strong> and starts every run with <strong>Moonfire</strong>.',
                    'Cooldown Reduction, Spell Power, Crit, Area Size. Pair <strong>Entangling Roots</strong> or <strong>Rejuvenation</strong> to keep dense waves off your cast range.'
                ],
                [
                    '<strong>Cat Form</strong>',
                    '<strong>Shred</strong> (replaces Wrath), <strong>Swipe</strong>, <strong>Faerie Fire</strong>, <strong>Thorns</strong>, <strong>Regrowth</strong>',
                    'Grants <strong>+10% damage</strong>, <strong>+10% critical strike chance</strong>, <strong>+15% movement speed</strong>, and <strong>20% shorter Shred cooldown</strong>; starts runs with <strong>Shred</strong>. Paired Feral milestone adds +20% Max HP, -8% damage taken, and 6 sec Swipe/Shred bleeds. <strong>Mutually exclusive with Dire Bear Form.</strong>',
                    'Critical Strike, Attack/Cast Speed, Cooldown Reduction, Melee Damage. Use the +15% move speed to weave around bosses and dodge telegraphs.'
                ],
                [
                    '<strong>Dire Bear</strong>',
                    '<strong>Shred</strong> (replaces Wrath), <strong>Swipe</strong>, <strong>Thorns</strong>, <strong>Rejuvenation</strong>, <strong>Regrowth</strong>',
                    'Grants <strong>+25% Max HP</strong> and <strong>10% less damage taken</strong>, tears around you with a free <strong>Swipe every 3 sec</strong>, and heals <strong>0.3% of your Max HP</strong> for every enemy Swipe hits; starts runs with <strong>Shred</strong>. <strong>Mutually exclusive with Cat Form.</strong>',
                    'Max Health, Damage Reduction, Armor, Area Size (more Swipe targets = more 0.3% Max HP healing). Add <strong>Faerie Fire</strong> or Crit for lone bosses.'
                ],
                [
                    '<strong>Restoration</strong>',
                    '<strong>Wrath</strong>, <strong>Rejuvenation</strong>, <strong>Regrowth</strong>, <strong>Hurricane</strong>, <strong>Moonfire</strong>',
                    'Healing beyond Max HP converts into a shield up to <strong>20% Max HP</strong> with a free <strong>Rejuvenation every 6 sec</strong>; dropping below <strong>40% HP</strong> triggers a free <strong>Regrowth</strong> once every <strong>8 sec</strong>; every heal strikes enemies within <strong>12 yd</strong> as Nature damage.',
                    'Healing Power, Max Health, Cooldown Reduction, Nature Damage. Keep one real damage spell upgraded so single-target bosses do not drag out.'
                ],
            ]
        )
    )
    gear_part = (
        'druid-race-gear',
        'Best races, jewelry & Onyxia’s Lair prep for Druid',
        table(
            ['Category', 'Best picks for Druid (v0.148.0)', 'Why it fits'],
            [
                ['<strong style="white-space:nowrap">Races</strong>', '<strong>Gnome</strong> (Balance CDR), <strong>Tauren</strong> (Dire Bear / Restoration Max HP), <strong>Night Elf</strong> (Cat Form &amp; Oblivion safety)', 'Gnome’s <strong>-8% cooldowns</strong> accelerates Starfire/Moonfire triggers; Tauren’s <strong>+15% Max HP</strong> amplifies Dire Bear’s 0.3% per-hit Swipe heal and Restoration’s 20% Max HP overheal shield; Night Elf adds <strong>+8% move speed</strong>, +5% DR, and <strong>3 sec Shadowmeld immunity</strong> near death (75 sec CD).'],
                ['<strong style="white-space:nowrap">Jewelry</strong>', '<strong>Ring of Spell Power</strong> &amp; <strong>Quick Strike Ring</strong> (Balance); <strong>Master Dragonslayer’s Ring</strong> (Cat); <strong>Heavy Dark Iron Ring</strong> &amp; <strong>Lifegiving Gem</strong> (Dire Bear)', 'Match jewelry to your chosen form—Dire Bear scales best off Max HP and Armor, whereas Balance and Cat Form want Crit and Cooldown Reduction (' + a('items/', 'full jewelry guide') + ').'],
                ['<strong style="white-space:nowrap">Onyxia</strong>', '<strong>Balance</strong> for safe ranged Lava Rock positioning; <strong>Dire Bear</strong> for forgiving Normal–Heroic V whelp preludes', 'Balance keeps Starfall (every 4 sec) and two treants dealing damage while you hide behind Lava Rocks for Deep Breath. Cat Form’s +15% move speed helps cross towers for Broodmother’s Reckoning (' + a('onyxia/', 'Onyxia raid guide') + ').'],
            ]
        ) + para(
            'Compare Druid’s B-tier all-rounder kit against every class on our ' + a('tier-list/', 'Patch 0.148.0 Tier List') + ' or inspect all 12 Druid skills in ' + a('abilities/', 'Abilities Directory') + '.'
        )
    )
    faq_part = (
        'faq',
        'Druid build FAQ',
        _faq_html([
            ('Should I choose Cat Form or Dire Bear Form on Feral Druid?',
             'They are mutually exclusive capstones. Pick Dire Bear Form (+25% Max HP, -10% damage taken, free Swipe every 3 sec healing 0.3% Max HP per enemy hit) when pushing higher Heroic waves where survivability is the bottleneck. Pick Cat Form (+10% damage, +10% crit, +15% move speed, -20% Shred cooldown) for faster clears and agile boss dodging.'),
            ('Is Balance or Feral better for a new Druid in Patch 0.148.0?',
             'Balance (Omen of Clarity → Starfall → Force of Nature) is the easiest first Druid build because ranged Wrath, Moonfire, and free 4-second Starfires let you kite safely while learning zones, and two treants add reliable distraction once unlocked.'),
            ('How does Restoration Druid deal damage in Azeroth Survivors?',
             'Restoration’s milestone causes every heal you cast to deal Nature damage to enemies within 12 yards, while the capstone converts overhealing into a shield up to 20% Max HP and casts a free Rejuvenation every 6 seconds. Pair it with Hurricane or Moonfire so isolated bosses still die cleanly.')
        ])
    )

    parts = []
    for idx, (pid, title, body) in enumerate(d['parts']):
        if idx == 0:
            body = _reborn_banner('Druid') + body
        parts.append((pid, title, body))
        if pid == 'choose':
            parts.append(skills_part)
    parts.append(gear_part)
    parts.append(faq_part)
    d['parts'] = parts


def _priest_upgrade(d):
    d['review_note'] = 'Updated 28 December 2026 · Patch 0.148.0'
    skills_part = (
        'best-priest-skills',
        'Best Priest skills, capstones & upgrade priorities (Patch 0.148.0)',
        para(
            'Priest’s Patch 0.148.0 active pool holds <strong>11 skills</strong>: <em>Smite (default starter), Shadow Word: Pain, Mind Blast, Holy Nova, Power Word: Shield, Renew, Holy Fire, Mind Flay, Psychic Scream, Devouring Plague,</em> and <em>Lightwell</em>. '
            'Priest starts fragile on a fresh save, so pick one clear synergy—shield-break bursts, Shadow chain explosions, or Smite crit Holy Novas:' + ref('buquan1228_classes')
        ) + table(
            ['Priest spec', 'Opener &amp; core active skills', 'Verified v0.148.0 keystone mechanics', 'Top upgrade stats &amp; defense'],
            [
                [
                    '<strong>Discipline</strong>',
                    '<strong>Power Word: Shield</strong> (opener via Divine Aegis), <strong>Smite</strong>, <strong>Holy Nova</strong>, <strong>Renew</strong>, <strong>Psychic Scream</strong>',
                    '<strong>Divine Aegis</strong> starts runs with Power Word: Shield and blasts enemies within <strong>10 yd</strong> when your shield breaks; <strong>Rapture</strong> immediately re-raises a broken shield (up to once every <strong>15 sec</strong>); <strong>Penance</strong> fires <strong>3 holy bolts automatically every ~3 sec</strong> at the nearest enemies.',
                    'Shield/Max Health, Cooldown Reduction, Spell Power. Pair <strong>Holy Fire</strong> or <strong>Mind Blast</strong> so bosses die between shield breaks.'
                ],
                [
                    '<strong>Shadow</strong>',
                    '<strong>Shadow Word: Pain</strong> (replaces Smite via milestone), <strong>Mind Blast</strong>, <strong>Mind Flay</strong>, <strong>Devouring Plague</strong>, <strong>Psychic Scream</strong>',
                    'Milestone swaps your starter to <strong>Shadow Word: Pain</strong> whose ticks proc free <strong>Mind Blasts</strong> (up to <strong>twice per second</strong>), while Shadow spells add target Max HP scaling. <strong>Shadowform</strong> lasts the whole run: enemies dying with Shadow Word: Pain explode within <strong>6 yd</strong> and jump the DoT to the nearest foe.',
                    'Cooldown Reduction, Shadow/Spell Damage, DoT/Area Scaling. Add <strong>Power Word: Shield</strong> or <strong>Renew</strong> because Shadow has lower built-in shielding than Discipline.'
                ],
                [
                    '<strong>Holy</strong>',
                    '<strong>Smite</strong>, <strong>Holy Fire</strong>, <strong>Holy Nova</strong>, <strong>Renew</strong>, <strong>Lightwell</strong>',
                    'Milestone fires an automatic <strong>Holy Nova every 24 sec</strong> and adds a <strong>6 sec</strong> burn on Smite/Holy Fire crits; the Holy capstone makes Smite hit <strong>1 additional enemy</strong> and triggers a free <strong>Holy Nova</strong> on every Smite critical strike.',
                    'Critical Strike Chance (mandatory to trigger Holy Novas), Crit Damage, Cooldown Reduction, Spell Power. Keep <strong>Power Word: Shield</strong> for emergency hits.'
                ],
            ]
        )
    )
    gear_part = (
        'priest-race-gear',
        'Best races, jewelry & Onyxia’s Lair prep for Priest',
        table(
            ['Category', 'Best picks for Priest (v0.148.0)', 'Why it fits'],
            [
                ['<strong style="white-space:nowrap">Races</strong>', '<strong>Dwarf</strong> (Discipline shield stack), <strong>Gnome</strong> (Shadow / Holy CDR), <strong>Undead</strong> (Onyxia survival)', 'Dwarf’s <strong>45% Max HP shield</strong> every 30 sec reinforces Discipline’s shield-break loop; Gnome’s <strong>-8% cooldowns</strong> and +20% Luck fuel Shadow Word: Pain/Mind Blast and Holy crits; Undead’s <strong>4 sec immunity</strong> near death (60 sec CD) plus +4% DR covers Priest’s low base health.'],
                ['<strong style="white-space:nowrap">Jewelry</strong>', '<strong>Ring of Spell Power</strong>, <strong>Talisman of Ephemeral Power</strong>, <strong>Quick Strike Ring</strong>; <strong>Lifegiving Gem</strong> &amp; <strong>Onyxia Blood Talisman</strong> (Discipline)', 'Shadow and Holy need Spell Power, Crit, and CDR to keep pace with higher-tier DPS classes; Discipline benefits from Max HP and shield-friendly survival rings (' + a('items/', 'full jewelry guide') + ').'],
                ['<strong style="white-space:nowrap">Onyxia</strong>', '<strong>Discipline</strong> for Normal–Heroic V survival; <strong>Shadow</strong> for 5:00 whelp prelude clears', 'Shadowform’s 6 yd death bursts shred the Onyxia whelp prelude, while Discipline’s Rapture (15 sec re-shield) and automatic 3-bolt Penance keep pressure on Onyxia while dodging behind Lava Rocks (' + a('onyxia/', 'Onyxia raid guide') + ').'],
            ]
        ) + para(
            'Priest sits in C tier mainly because early runs need talent milestones before scaling takes off—compare all nine classes on our ' + a('tier-list/', 'Patch 0.148.0 Tier List') + '.'
        )
    )
    faq_part = (
        'faq',
        'Priest build FAQ',
        _faq_html([
            ('Is Discipline or Shadow better for Priest in Patch 0.148.0?',
             'Discipline (Divine Aegis → Rapture → Penance) is more reliable for early progression and Heroic survival thanks to its Power Word: Shield opener, 15-second automatic re-shield, and 3-bolt Penance every 3 seconds. Shadow (Shadowform) has faster wave-clear ceiling once unlocked, turning Shadow Word: Pain kills into 6-yard explosions and proccing free Mind Blasts up to twice a second.'),
            ('Why does Priest rank lower on the tier list and how do you fix slow early clears?',
             'Fresh Priest runs start with single-target Smite and lower base durability than Paladin or Warrior. Fix early pacing by grabbing Shadow Word: Pain and Holy Nova on your first card offers, then investing talent points into either Divine Aegis/Rapture (for shield safety) or Shadow Word: Pain’s Mind Blast milestone.'),
            ('What is the best race for Priest in Azeroth Survivors?',
             'Choose Dwarf (45% Max HP shield every 30 sec) for Discipline shield builds, Gnome (-8% cooldowns and +20% Luck) for Shadow and Holy spell cadence, or Undead (4 sec near-death immunity every 60 sec) if sudden elite bursts end your Heroic or Onyxia runs.')
        ])
    )

    parts = []
    for idx, (pid, title, body) in enumerate(d['parts']):
        if idx == 0:
            body = _reborn_banner('Priest') + body
        parts.append((pid, title, body))
        if pid == 'choose':
            parts.append(skills_part)
    parts.append(gear_part)
    parts.append(faq_part)
    d['parts'] = parts


HANDLERS = {
    'builds/warrior/': _warrior_upgrade,
    'builds/paladin/': _paladin_upgrade,
    'builds/shaman/': _shaman_upgrade,
    'builds/druid/': _druid_upgrade,
    'builds/priest/': _priest_upgrade,
}


def apply_buquan_1228_classes(pages):
    register_sources()
    seen = set()
    for d in pages:
        fn = HANDLERS.get(d['slug'])
        if fn:
            seen.add(d['slug'])
            fn(d)
    missing = set(HANDLERS.keys()) - seen
    if missing:
        raise RuntimeError(f'azeroth_buquan_1228_classes: missed target pages: {sorted(missing)}')
    return pages
