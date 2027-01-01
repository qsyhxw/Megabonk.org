"""Vampire Survivors 2027-01-01 high-intent single-entity guides (Yellow Sign & Crimson Shroud)."""
from vampire_entities_20261230 import entity_shell, quick_bar, fig

YELLOW_SIGN_SPELL = 'ihaveseenitihaveseenitihaveseenitihaveseenitihaveseenitihaveseenitihaveseenit'


def yellow_sign_page(table):
    route = '/vampire-survivors/yellow-sign/'
    answer = (
        '<p><strong>Unlock the Yellow Sign by opening Moongolow (4 normal stages in Hyper Mode), entering with one of the 20 standard base-game characters so the glowing blood moon triggers the 14:00 Lunar Eclipse boss (Trinacria), then running east through Holy Forbidden past the Rosary and through the false wall onto the invisible bridge.</strong> '
        'Yellow Sign permanently reveals <strong>Silver Ring, Gold Ring, Metaglio Left, and Metaglio Right</strong> on regular stages and turns evolution-capable chests silver. Need the shortcut? Copy the 78-character spell below.</p>'
    )
    cards = (
        '<div class="vs-entity-grid">'
        '<div class="vs-entity-card"><span>Prerequisite Stage</span><strong>Moongolow (4 Hyper Stages)</strong><small>Must enter with a standard non-secret character (blood moon icon)</small></div>'
        '<div class="vs-entity-card"><span>Hidden Stage &amp; Route</span><strong>Holy Forbidden → East</strong><small>Gear stripped · No pause · Grab Rosary → walk through false east wall</small></div>'
        '<div class="vs-entity-card"><span>Permanent Unlocks</span><strong>4 Stage Items + Silver Chests</strong><small>Reveals both Rings &amp; Metaglios on regular stages; unlocks secret events</small></div>'
        '<div class="vs-entity-card"><span>Spell Shortcut</span><strong>7× ihaveseenit (78 chars)</strong><small>Replay Holy Forbidden later via <code class="spell-code">iwanttoseeitagain</code></small></div>'
        '</div>'
    )
    qbar = quick_bar(
        'Direct tool jumps after Yellow Sign',
        [
            ('/vampire-survivors/crimson-shroud/', 'Crimson Shroud (Metaglios) →', 'Laurel Lv7 + Metaglio Left/Right Lv9'),
            ('/vampire-survivors/infinite-corridor/', 'Infinite Corridor (Rings) →', 'Clock Lancet Lv7 + Silver/Gold Ring Lv9'),
            ('/vampire-survivors/how-to-beat-death/', 'Beat 30:00 Red Death →', 'Full Reaper build & White Hand guide'),
            ('/vampire-survivors/stages/?q=Moongolow#all-stages', 'Moongolow Stage Card →', 'Check 4-Hyper unlock & modifiers'),
            ('/vampire-survivors/codes/?q=Yellow+Sign#all-spells', 'All Relic Spell Codes →', 'Filter Yellow Sign & Secrets codes'),
        ],
    )
    hero = fig(
        '/assets/vampire-survivors/frames/yellow-sign-moongolow-eclipse.webp',
        'Moongolow 14-minute Lunar Eclipse distortion with circling eyeballs and the Trinacria boss before entering Holy Forbidden',
        eager=True,
    )

    parts = [
        (
            'prerequisites',
            'Prerequisites: unlock Moongolow and pick an eligible character',
            cards
            + hero
            + '<p>The most common reason players clear Moongolow without ever seeing Holy Forbidden is entering with a secret or DLC character. Follow these two checks before launching:</p>'
            '<ol>'
            '<li><strong>Unlock Moongolow:</strong> Unlock <strong>Hyper Mode on 4 normal stages</strong> (defeat the 25:00 boss on Mad Forest, Inlaid Library, Dairy Plant, and Gallo Tower), or cast <code class="spell-code">honesty</code> in Secrets.</li>'
            '<li><strong>Select one of the 20 eligible standard base-game characters</strong> and confirm a <strong>glowing blood moon</strong> appears on Moongolow\'s stage card before pressing Start.</li>'
            '<li><strong>Survive to 14:00 and defeat the angel-like boss (Trinacria):</strong> At 12:00 enemy waves shift, and at 14:00 a fish-eye lens effect and swirling eyeballs surround the screen. Once Trinacria falls, wait roughly one minute as the screen distorts and freezes—you will automatically unlock and warp into <strong>Holy Forbidden</strong>.</li>'
            '</ol>'
            + table(
                ['Eligible Standard Characters (20 Total)', 'Best Picks for Easy Moongolow + Holy Forbidden Clears'],
                [
                    ('Antonio, Imelda, Pasqualina, Gennaro, Arca, Porta, Lama, Poe, Suor Clerici, Dommario', 'Poe (Garlic clears early bats in Holy Forbidden) · Gennaro (+1 Amount helps Trinacria DPS) · Krochi (high base Move Speed + Revival in Moongolow)'),
                    ('Krochi, Christine, Pugnala, Giovanna, Poppea, Concetta, Mortaccio, Yatta Cavallo, Bianca Ramba, O\'Sole Meeo', 'Pugnala (dual guns scale rapidly to melt Trinacria before 15:00) · Poppea (Song of Mana sweeps horizontal corridors safely)'),
                ],
            )
            + '<p><strong>Run-unlock note:</strong> Finishing Holy Forbidden only awards the Yellow Sign and Lunar Eclipse unlocks—any unrelated normal achievements met during that Moongolow run will not register until a separate regular run.</p>',
        ),
        (
            'holy-forbidden',
            'How to beat Holy Forbidden & find the false eastern wall',
            '<p>Holy Forbidden is a scripted 5-minute gauntlet designed to strip your build down to raw movement:</p>'
            + table(
                ['Holy Forbidden Rule', 'Exact Behavior', 'How to Play Around It'],
                [
                    ('Stripped Loadout', 'Removes Revivals, Armor, Move Speed, Growth, Arcanas, passives, and secondary weapons', 'Only your starting weapon remains, reverted to Level 1 base form (even if evolved in Moongolow).'),
                    ('No Pause & No Level-Ups', 'Pause menu is disabled, Hurry Mode has no effect, Hyper Mode is unavailable, and XP gems cannot level you', 'Ignore experience gems completely; break torches only for Floor Chicken or Nduja Fritta Tanto flamethrowers.'),
                    ('0:15 Sky Shift & Angels', 'UI disappears, sky turns red, bats transform into Bell Angels, and The Maddener orbits with strikers & bombers', 'Keep moving steadily right (east) along the stone corridor; weave vertically around incoming angel lines rather than stopping to fight.'),
                    ('Rosary & False Wall', 'One Rosary sits at the far east end of the hall; the stone wall directly right of it is fake', 'Touch the Rosary to banish the horde and drive off The Maddener, then walk straight right through the false wall onto the invisible sky bridge.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/frames/yellow-sign-holy-forbidden.webp',
                'Holy Forbidden red sky corridor with The Maddener overhead, Bell Angels, and the green directional arrow pointing east',
            )
            + '<ol>'
            '<li><strong>Do not stop to farm bats at 0:00.</strong> Follow the green directional arrow strictly east as soon as you spawn.</li>'
            '<li><strong>Grab Floor Chicken from candelabra only if low on HP.</strong> Every second spent backtracking increases the number of Bell Angel Bombers around 0:52.</li>'
            '<li><strong>Pick up the Rosary at the dead-end hallway, then keep walking east.</strong> Once the sky clears back to blue, walk right through the apparent stone end-wall—floating stained-glass windows mark the invisible bridge leading straight to the <strong>Yellow Sign</strong> relic.</li>'
            '<li><strong>Do not stall after grabbing the Rosary.</strong> Holy Forbidden automatically terminates 30 seconds after touching the Rosary (or immediately upon picking up Yellow Sign), returning you to a scrambled warning screen and permanently hiding the stage from Stage Selection.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/yellow-sign-false-wall.webp',
                'Holy Forbidden eastern dead end after the Rosary clears the sky, showing the false wall, floating stained-glass invisible bridge, and green arrow to Yellow Sign',
            ),
        ),
        (
            'after-yellow-sign',
            'Everything Yellow Sign unlocks (and the 7 stages without Rings)',
            '<p>The moment Yellow Sign enters your Collection, three permanent upgrades apply across your entire save file:</p>'
            '<ul>'
            '<li><strong>Four hidden passive pickups appear on regular stages:</strong> <strong>Silver Ring</strong> (north), <strong>Gold Ring</strong> (south), <strong>Metaglio Left</strong> (west), and <strong>Metaglio Right</strong> (east). These unlock <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor</a> and <a href="/vampire-survivors/crimson-shroud/">Crimson Shroud</a> so you can defeat <a href="/vampire-survivors/how-to-beat-death/">30:00 Red Death</a>.</li>'
            '<li><strong>Evolution-capable chests turn silver:</strong> Any treasure chest that can award a weapon evolution now displays a permanent silver shell, making chest planning effortless.</li>'
            '<li><strong>Unlocks hidden events &amp; secret characters:</strong> Required for hidden stage pickups like Minnah Mannarah\'s Dairy Plant Cheese and later secret progression chains.</li>'
            '</ul>'
            + table(
                ['Stage Group', 'Rings & Metaglios Spawn?', 'Notes'],
                [
                    ('Standard & Most Bonus/Challenge/DLC Stages', 'Yes — all 4 items spawn with Atlantean guardians', 'Use Arcana VIII — Mad Groove to pull all 4 items straight to spawn at 00:00.'),
                    ('7 Excluded Stages: Bat Country, Tiny Bridge, Astral Stair, Room 1665, Carlo Cart, The Coop, Eudaimonia Machine', 'No — hidden Rings & Metaglios do not spawn here', 'Switch to Inlaid Library, Mad Forest, Dairy Plant, or Gallo Tower when building Infinite Corridor or Crimson Shroud.'),
                ],
            )
            + '<p>Check every base-game and DLC relic in our <a href="/vampire-survivors/relics/?group=Base+Game+(1.0)#all-relics">searchable 52-relic database</a>, or follow our <a href="/vampire-survivors/unlocks/">progression order roadmap</a>.</p>',
        ),
        (
            'codes-and-fixes',
            'Yellow Sign spell code (one-click copy) & troubleshooting',
            '<p>Prefer skipping Holy Forbidden, or want to replay the stage later? Use the verified Cast Spell codes below in the Secrets menu (tip: clicking the 9th pink Yellow Sign relic tile in Collection <strong>7 times</strong> temporarily opens the Secrets menu even before defeating Sketamari):</p>'
            + table(
                ['Goal', 'Cast Spell Code', 'Quick Copy'],
                [
                    ('Unlock Yellow Sign immediately', f'<code class="spell-code">{YELLOW_SIGN_SPELL}</code>', f'<button type="button" class="copy-btn" data-copy="{YELLOW_SIGN_SPELL}">Copy</button>'),
                    ('Unlock Moongolow stage', '<code class="spell-code">honesty</code>', '<button type="button" class="copy-btn" data-copy="honesty">Copy</button>'),
                    ('Re-enter Holy Forbidden after clearing', '<code class="spell-code">iwanttoseeitagain</code>', '<button type="button" class="copy-btn" data-copy="iwanttoseeitagain">Copy</button>'),
                ],
            )
            + table(
                ['Problem / Symptom', 'Exact Cause', 'Fix'],
                [
                    ('No blood moon on Moongolow; 14:00 eclipse never triggers', 'Selected a secret, DLC, or non-standard character', 'Pick one of the 20 standard base characters listed above (such as Poe, Gennaro, or Pugnala).'),
                    ('Stage ended before I grabbed Yellow Sign', 'Waited >30 seconds after picking up the Rosary, or stopped at the false wall', 'Holy Forbidden is now unlocked directly in Stage Selection—re-enter it, run straight east, and walk through the wall right of the Rosary.'),
                    ('Rings and Metaglios are missing even with Yellow Sign owned', 'Playing one of the 7 excluded special/challenge stages', 'Enter Inlaid Library, Mad Forest, Dairy Plant, or Gallo Tower instead of Bat Country / The Coop / Astral Stair.'),
                    ('Want to unlock Secrets without beating Sketamari first', 'Missing Forbidden Scrolls of Morbane', 'Open Collection, click the 9th relic tile (Yellow Sign) 7 times, or browse all 248 codes on our <a href="/vampire-survivors/codes/">Spell Codes page</a>.'),
                ],
            ),
        ),
    ]

    faqs = [
        (
            'Why did the Moongolow eclipse not trigger when I tried to get Yellow Sign?',
            'You must enter Moongolow with one of the 20 standard base-game characters (Antonio through O\'Sole). Secret and DLC characters do not trigger the Lunar Eclipse Event—look for the glowing blood moon on Moongolow\'s stage card before starting.'
        ),
        (
            'How do I get past the wall at the end of Holy Forbidden?',
            'Pick up the Rosary at the eastern end of the corridor to banish the angels, then walk directly right through the stone wall. It is a false wall leading onto an invisible bridge flanked by floating stained-glass windows straight to the Yellow Sign.'
        ),
        (
            'What is the cheat code for Yellow Sign in Vampire Survivors?',
            'Enter ihaveseenit seven times in a row (78 characters: ihaveseenitihaveseenitihaveseenitihaveseenitihaveseenitihaveseenitihaveseenit) in the Secrets menu. Use the Copy button above to avoid typing errors.'
        ),
        (
            'Why are Silver Ring, Gold Ring, and Metaglios not spawning after I unlocked Yellow Sign?',
            'Seven stages do not spawn the four Yellow Sign passives: Bat Country, Tiny Bridge, Astral Stair, Room 1665, Carlo Cart, The Coop, and Eudaimonia Machine. Load Inlaid Library or another standard stage instead.'
        ),
        (
            'Can I replay Holy Forbidden after collecting the Yellow Sign?',
            'Holy Forbidden disappears from Stage Selection permanently once you collect Yellow Sign, but you can re-enter it anytime by casting the spell iwanttoseeitagain in the Secrets menu.'
        ),
    ]

    return (
        route,
        entity_shell(
            route=route,
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · RELIC & SECRET STAGE GUIDE',
            title='Vampire Survivors Yellow Sign: Unlock, Holy Forbidden & Code',
            desc='Unlock Yellow Sign via Moongolow (20 eligible characters) and Holy Forbidden\'s false eastern wall, check the 7 excluded stages, or copy the 78-char spell.',
            h1='Vampire Survivors Yellow Sign: Unlock Route, Holy Forbidden & Code',
            answer=answer,
            lead_block=qbar,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/yellow-sign-moongolow-eclipse.webp',
            with_tools=True,
            updated_label='1 January 2027',
        ),
    )


def crimson_shroud_page(table):
    route = '/vampire-survivors/crimson-shroud/'
    answer = (
        '<p><strong>Evolve Crimson Shroud by maxing Laurel to Level 7, Metaglio Left to Level 9, and Metaglio Right to Level 9, then opening an evolution-capable (silver) chest.</strong> '
        'Crimson Shroud caps every incoming hit at <strong>10 damage</strong>, triggers retaliatory shockwaves scaled by <strong>Might, Curse, and +10% per Armor</strong> (plus <strong>1% of Red Death\'s max HP</strong> per retaliation), and lets you kill otherwise intangible Stalkers, Drowners, and the 30:00 Reaper.</p>'
    )
    cards = (
        '<div class="vs-entity-grid">'
        '<div class="vs-entity-card"><span>Exact Recipe (7 / 9 / 9)</span><strong>Laurel Lv7 + Both Metaglios Lv9</strong><small>Requires Yellow Sign relic first + an evolution-capable chest</small></div>'
        '<div class="vs-entity-card"><span>Core Defense</span><strong>10 Max Damage Cap + 3 Charges</strong><small>Shield color: 1 Green · 2 Green/Orange · 3 Red (8.0s base Cooldown)</small></div>'
        '<div class="vs-entity-card"><span>Retaliation Scaling</span><strong>Might × Curse + 10% / Armor</strong><small>Pre-mitigation hit base (up to 100) + 1% Reaper Max HP bonus</small></div>'
        '<div class="vs-entity-card"><span>Best Synergy</span><strong>IX — Divine Bloodline + Corridor</strong><small>Retaliation kills grant +0.5 Max HP permanently; supports Limit Break</small></div>'
        '</div>'
    )
    qbar = quick_bar(
        'Direct tool jumps for Crimson Shroud',
        [
            ('/vampire-survivors/yellow-sign/', 'Unlock Yellow Sign First →', 'Reveal Metaglio Left & Right on maps'),
            ('/vampire-survivors/infinite-corridor/', 'Pair: Infinite Corridor →', 'Clock Lancet Lv7 + both Rings Lv9'),
            ('/vampire-survivors/how-to-beat-death/', '30:00 Red Death Build →', 'Full Inlaid Library clear plan'),
            ('/vampire-survivors/arcanas/?q=Divine+Bloodline#all-cards', 'IX — Divine Bloodline →', '+0.5 Max HP per retaliation kill'),
            ('/vampire-survivors/evolutions/?q=Crimson+Shroud#chart', 'Filter Core Evolutions →', 'Verify 7/9/9 passive cap rules'),
        ],
    )
    hero = fig(
        '/assets/vampire-survivors/frames/crimson-shroud-chest.webp',
        'Vampire Survivors evolution treasure chest awarding Crimson Shroud with its 10-damage cap, retaliation effect, and Metaglio Left and Right requirements',
        eager=True,
    )

    parts = [
        (
            'recipe',
            'Exact 7 / 9 / 9 evolution recipe & Metaglio guardian locations',
            cards
            + hero
            + '<p>Unlike the original 15 base weapon evolutions that only check Level 1 passives, Crimson Shroud requires <strong>all three pieces at their true maximum levels</strong>. Both Metaglios cannot appear in normal level-ups—you must pick them up from the stage map after unlocking <a href="/vampire-survivors/yellow-sign/">Yellow Sign</a>:</p>'
            + table(
                ['Component', 'Max Level', 'Where to Get It', 'Exact Max-Level Effect'],
                [
                    ('Laurel', 'Level 7 (not Lv8)', 'Normal level-up weapon pool (unlocked by default)', '3 shield charges, 8.0s base Cooldown; ignores all stats except Cooldown and does not use Limit Break before evolving.'),
                    ('Metaglio Left', 'Level 9 (max)', 'West of spawn on regular stages · guarded by City Atlantean', '+0.8 Recovery (additive, +0.1/lv from Lv2) & +47.7% Max Health (multiplicative ×1.05/lv from Lv2).'),
                    ('Metaglio Right', 'Level 9 (max)', 'East of spawn on regular stages · guarded by Volcano Atlantean', '+40% Curse (additive, +5%/lv from Lv2), raising enemy speed, health, quantity, and frequency.'),
                    ('Silver Treasure Chest', 'After 7 + 9 + 9', 'Drop from any evolution-eligible boss wave (10:00+ on most stages)', 'Upgrades Laurel into Crimson Shroud without consuming an extra weapon slot.'),
                ],
            )
            + '<p><strong>Fastest pickup route:</strong> Equip <a href="/vampire-survivors/arcanas/?q=Mad+Groove#all-cards">Arcana VIII — Mad Groove</a> at 00:00 to pull Metaglio Left, Metaglio Right, Silver Ring, and Gold Ring straight to your feet without walking across the map. If you want more than six passives, fill all six normal passive slots first, then walk over the pulled Metaglios.</p>'
            + fig(
                '/assets/vampire-survivors/frames/crimson-shroud-atlantean.webp',
                'Player carrying an active Laurel shield fighting a hooded Atlantean guardian with stage arrows pointing to Metaglio Left, Metaglio Right, and both Rings',
            ),
        ),
        (
            'mechanics',
            'Damage cap, retaliation formula & Stalker/Drowner kill tech',
            '<p>Crimson Shroud is not purely defensive—its retaliation shockwave turns high enemy damage and high Curse into screen-wide burst damage:</p>'
            + table(
                ['Mechanic', 'Verified Rule', 'Practical Impact'],
                [
                    ('10-Damage Hard Cap', 'All incoming hits are capped at 10 damage (even Red Death\'s 65,535+ hits)', 'Paired with Metaglio Left\'s +0.8 Recovery or Armor, you become practically unkillable in normal runs.'),
                    ('Shield Charge Colors', '1 charge = Green · 2 charges = Green/Orange · 3 charges = Red', 'Each broken charge grants brief invulnerability and fires the retaliatory blast; 8.0s base Cooldown scales with Cooldown reductions.'),
                    ('Retaliation Damage Formula', 'Base = pre-mitigation hit damage (capped at 100) × Might × Curse, plus +10% additive per point of Armor', 'Armor boosts retaliation damage instead of lowering it because Base reads the incoming damage before Armor or the 10-damage cap applies.'),
                    ('1% Reaper Max HP Bonus', 'Each retaliation shockwave deals an extra 1% of The Reaper\'s maximum HP', 'Allows Crimson Shroud to kill 30:00 Red Death solo—and finish in 30–60 seconds alongside <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor</a>.'),
                    ('Kill Intangible Enemies', 'Damages and kills Stalkers & Drowners before 30:00 in Dairy Plant, Gallo Tower, Cappella Magna & Bone Zone', 'Turns annoying unkillable hazard reapers into free Treasure Chest drops.'),
                    ('Limit Break Scaling', 'Unlike base Laurel, Crimson Shroud accepts Limit Break levels', 'Rolls +0.5% Might (base +0.5), +2.5% Area (up to +1,000%), and +1 Amount (up to 20); ignores Speed and Duration.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/frames/crimson-shroud-shield-active.webp',
                'Crimson Shroud equipped in the top-left weapon bar with an active green shield charge defending in Inlaid Library',
            ),
        ),
        (
            'build',
            'Best Crimson Shroud build (Armor, Curse & Divine Bloodline)',
            '<p>Because Crimson Shroud ignores Speed and Duration while scaling explosively with <strong>Armor, Cooldown, Might, Area, Amount, and Curse</strong>, build around these exact passives and Arcanas:</p>'
            + table(
                ['Build Slot', 'Best Picks', 'Why It Scales Crimson Shroud'],
                [
                    ('Core Passives', 'Armor · Empty Tome · Spinach · Candelabrador · Duplicator · Torrona\'s Box / Skull O\'Maniac', 'Armor cuts incoming chip damage toward 1 while adding +10% retaliation damage per point; Empty Tome refreshes shield charges rapidly; Curse multiplies retaliation.'),
                    ('Must-Pick Arcana #1', 'IX — Divine Bloodline', 'Every enemy killed by Crimson Shroud\'s retaliation grants +0.5 permanent Max Health, snowballing survivability and retaliation synergy.'),
                    ('Must-Pick Arcana #2', 'VIII — Mad Groove (or XX — Silent Old Sanctuary)', 'Mad Groove pulls both Metaglios and Rings to spawn at 00:00; Silent Old Sanctuary slashes Cooldown for near-constant shields in low-weapon runs.'),
                    ('Companion Weapon', 'Infinite Corridor (Clock Lancet Lv7 + Silver/Gold Ring Lv9)', 'Halves Red Death\'s HP every pulse while Crimson Shroud prevents one-shots—the gold standard for <a href="/vampire-survivors/how-to-beat-death/">beating 30:00 Red Death</a>.'),
                ],
            )
            + '<p><strong>Crimson Shroud solo vs. paired with Infinite Corridor:</strong> You <em>can</em> defeat Red Death with Crimson Shroud alone thanks to its 1% Reaper Max HP retaliation, though the fight takes longer and triggers extra 1-minute Reaper spawns; pairing it with <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor</a> finishes the first Red Death cleanly before extra Reapers crowd you, dropping <strong>5 Golden Eggs</strong> and unlocking <strong>Mask of the Red Death</strong> (followed by the scripted White Hand ending).</p>',
        ),
        (
            'not-evolving',
            'Why Crimson Shroud is not evolving (5-point fix table)',
            table(
                ['What You See', 'Exact Cause', 'Next Action'],
                [
                    ('Metaglio Left & Right do not exist on your map', 'Yellow Sign is not unlocked yet, or you are on one of the 7 excluded stages', 'Follow our <a href="/vampire-survivors/yellow-sign/">Yellow Sign &amp; Holy Forbidden guide</a> and play Inlaid Library or Mad Forest.'),
                    ('Laurel is Lv7 and Metaglios are Lv1–8; chests skip evolution', 'Both Metaglios must reach Level 9 (max), not Lv1 or Lv4', 'Keep leveling until your pause screen shows Laurel Lv7, Metaglio Left Lv9, and Metaglio Right Lv9.'),
                    ('All three items are maxed (7/9/9) but chest gives Gold or another weapon', 'Chest dropped before the stage\'s evolution wave, or another ready evolution rolled first', 'Open a silver evolution-capable chest spawned after the stage\'s evolution minute (10:00+ on standard stages).'),
                    ('Metaglio Left/Right never appear in level-ups after picking them up', 'Accidentally Banished during the run or Sealed in Collection', 'Check Collection Seals before your next run; avoid Banishing either Metaglio before Level 9.'),
                    ('Laurel stops offering upgrades at Level 7', 'Level 7 is Laurel\'s normal maximum level', 'Nothing is bugged—max both Metaglios to Level 9 and open the next silver chest.'),
                ],
            )
            + '<p>Check all 33 core base, union, EXTRA, and Update 1.17 recipes in our <a href="/vampire-survivors/evolutions/">filterable Weapon Evolutions chart</a>.</p>',
        ),
    ]

    faqs = [
        (
            'What levels do Laurel, Metaglio Left, and Metaglio Right need for Crimson Shroud?',
            'Laurel must be maxed at Level 7 (not Level 8), Metaglio Left must be maxed at Level 9, and Metaglio Right must be maxed at Level 9, followed by an evolution-capable silver treasure chest.'
        ),
        (
            'Does Armor reduce Crimson Shroud\'s retaliation damage?',
            'No—Armor actually increases Crimson Shroud\'s retaliation damage. The retaliation base uses the incoming hit damage before Armor or the 10-damage cap is applied (up to 100), and each point of Armor adds +10% additive retaliation damage on top.'
        ),
        (
            'Can Crimson Shroud kill Red Death without Infinite Corridor?',
            'Yes. Each Crimson Shroud retaliation shockwave deals an additional 1% of Red Death\'s max HP while capping Red Death\'s attacks at 10 damage. Pairing it with Infinite Corridor simply makes the kill much faster before additional Reapers spawn.'
        ),
        (
            'Which Arcana works best with Crimson Shroud?',
            'IX — Divine Bloodline is the strongest combat pairing because kills from Crimson Shroud\'s retaliation permanently add +0.5 Max Health. Use VIII — Mad Groove at 00:00 if you want to pull both Metaglios straight to spawn.'
        ),
        (
            'Does Crimson Shroud work with Limit Break?',
            'Yes. While base Laurel cannot benefit from Limit Break, evolved Crimson Shroud supports Limit Break upgrades for Might (+0.5%), Area (+2.5%), and Amount (+1).'
        ),
    ]

    return (
        route,
        entity_shell(
            route=route,
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · WEAPON EVOLUTION & BUILD GUIDE',
            title='Vampire Survivors Crimson Shroud: Evolution, Build & Scaling',
            desc='Evolve Crimson Shroud (Laurel Lv7 + Metaglio Left & Right Lv9), master its 10-damage cap and Armor/Curse retaliation formula, and fix blocked chests.',
            h1='Vampire Survivors Crimson Shroud: 7/9/9 Evolution, Build & Armor Scaling',
            answer=answer,
            lead_block=qbar,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/crimson-shroud-chest.webp',
            updated_label='1 January 2027',
        ),
    )


def pages(shell, ext, table):
    return [
        yellow_sign_page(table),
        crimson_shroud_page(table),
    ]
