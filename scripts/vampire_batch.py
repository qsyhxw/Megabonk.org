"""Vampire Survivors progression, DLC, Red Death, Secrets, and single-weapon guides (modernized with quick-action bars & multi-frame gameplay media)."""
from vampire_entities_20261230 import entity_shell, quick_bar, fig


def pages(shell, ext, table):
    result = []

    # 1. /vampire-survivors/sonic-whip/
    sonic_qbar = quick_bar(
        'Direct tool jumps for Sonic Whip',
        [
            ('/vampire-survivors/ode-to-castlevania-evolutions/?q=Sonic+Whip#all-recipes', 'Filter Sonic Whip Recipe →', 'Pre-filtered Castlevania evolutions table'),
            ('/vampire-survivors/ode-to-castlevania-codes/?q=Sonia#all-characters', 'Sonia Unlock & Code →', 'Pre-filtered Castlevania 96-character list'),
            ('/vampire-survivors/ode-to-castlevania-map/?q=Stallion#gates-relics', 'Stallion Gate Location →', 'Filter Giant Bat & gate route'),
            ('/vampire-survivors/evolutions/#chests', 'Chest Troubleshooting →', 'Fix blocked evolutions & seals'),
        ],
    )
    sonic_parts = [
        (
            'unlock',
            'Unlock Sonia first, then add Sonic Whip to the weapon pool',
            '<ol>'
            '<li><strong>Own and enable Ode to Castlevania</strong> in your commercial edition.</li>'
            '<li><strong>Defeat the Giant Bat inside the castle</strong> and walk over the <strong>Stallion Gate</strong> relic it drops (<a href="/vampire-survivors/ode-to-castlevania-map/?q=Stallion#gates-relics">check Stallion Gate route</a>).</li>'
            '<li><strong>Collect 7 Heart Refresh pickups</strong> after opening Stallion Gate, then buy Sonia in Character Selection.</li>'
            '<li><strong>Survive 8 minutes playing as Sonia</strong> with her starting Sonic Whip to unlock it for every other character\'s level-up pool.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/castlevania-roster-1280.webp',
                'Ode to Castlevania character showcase featuring Sonia Belmont and the blue Sonic Whip weapon',
                eager=True,
                width=1280,
                height=720,
            ),
        ),
        (
            'recipe',
            'Sonic Whip → Crissaegrim Tip evolution requirements',
            table(
                ['Component', 'Required state'],
                [
                    ('Sonic Whip', 'Level 8 (max)'),
                    ('Skull O\'Maniac', 'Owned (any level — does not need max level)'),
                    ('Treasure Chest', 'An evolution-capable chest reward after both pieces are ready'),
                ],
            )
            + '<p>Do not assume every DLC passive must be maxed: Sonic Whip evolves as soon as it reaches Level 8 and Skull O\'Maniac is in your passive bar. Compare all 60 Castlevania weapons in our <a href="/vampire-survivors/ode-to-castlevania-evolutions/?q=Sonic+Whip#all-recipes">filterable Ode to Castlevania evolutions table</a>.</p>'
            + fig(
                '/assets/vampire-survivors/frames/otc-evolutions-combat.webp',
                'Vampire Survivors Ode to Castlevania combat clearing waves to trigger an evolution chest',
            ),
        ),
        (
            'blocked',
            'Troubleshoot a blocked Sonic Whip evolution',
            table(
                ['What happens', 'Check next'],
                [
                    ('Sonic Whip stops leveling before 8', 'Open Collection and verify neither Sonic Whip nor its evolution is sealed, and check whether you banished it mid-run.'),
                    ('Sonic Whip is Level 8 but chests skip it', 'Confirm Skull O\'Maniac is in your passive inventory and open an evolution-eligible chest.'),
                    ('Crissaegrim Tip evolved, but Nathan Graves stays locked', 'Nathan\'s unlock belongs to the post-Black Disk phase—collect Black Disk first, then evolve Sonic Whip in an eligible run.'),
                ],
            ),
        ),
    ]
    sonic_faqs = [
        ('Does Skull O\'Maniac need to be max level for Sonic Whip?', 'No. Owning Skull O\'Maniac at Level 1 alongside a Level 8 Sonic Whip is enough to evolve into Crissaegrim Tip from an eligible chest.'),
        ('How do I unlock Sonic Whip for characters other than Sonia?', 'Unlock Sonia by collecting 7 Heart Refresh pickups after Stallion Gate, then survive 8 minutes in a run playing as Sonia.'),
        ('Why did evolving Sonic Whip not unlock Nathan Graves?', 'Nathan Graves requires owning the Black Disk relic first (from the Richter Throne Room confrontation) before the evolution unlocks him.'),
    ]
    result.append((
        '/vampire-survivors/sonic-whip/',
        entity_shell(
            route='/vampire-survivors/sonic-whip/',
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · ODE TO CASTLEVANIA WEAPON',
            title='Vampire Survivors Sonic Whip: Unlock & Evolution',
            desc='Unlock Sonia and Sonic Whip, evolve it with Skull O’Maniac, and check seals, banishes and the separate Nathan Graves requirement.',
            h1='Sonic Whip unlock and evolution',
            answer='<p><strong>Evolve Sonic Whip at level 8 with Skull O’Maniac at any level, then open an evolution-capable chest to get Crissaegrim Tip.</strong> Sonia starts with Sonic Whip; survive 8 minutes as Sonia to add it to the normal weapon pool. This is an Ode to Castlevania DLC weapon.</p>',
            lead_block=sonic_qbar,
            parts=sonic_parts,
            faq_items=sonic_faqs,
            og_img='/assets/vampire-survivors/castlevania-roster-1280.webp',
        ),
    ))

    # 2. /vampire-survivors/ode-to-castlevania/
    otc_qbar = quick_bar(
        'Direct tool jumps for Ode to Castlevania',
        [
            ('/vampire-survivors/ode-to-castlevania-map/', 'Castle Map & 11 Relics →', 'Filter all 6 Gate Keys & 9 biomes'),
            ('/vampire-survivors/ode-to-castlevania-evolutions/', 'All 60 OTC Evolutions →', 'Filter 40 evos, 18 unions & 2 Gifts'),
            ('/vampire-survivors/ode-to-castlevania-codes/', '113 OTC Codes & 96 Chars →', 'Copy spells & filter 1.14 secrets'),
            ('/vampire-survivors/ode-to-castlevania-map/?phase=Post-Black+Disk#gates-relics', 'Post-Black Disk Gates →', 'Filter Serpent & Beast Gate bosses'),
            ('/vampire-survivors/sonic-whip/', 'Sonic Whip Route →', 'Sonia & Crissaegrim Tip guide'),
        ],
    )
    otc_parts = [
        (
            'start',
            'Unlock and open Dracula\'s Castle',
            '<p>Reach <strong>Level 20 in Mad Forest</strong> to unlock Inlaid Library and Stage Selection, confirm Ode to Castlevania is installed on your storefront, then scroll to Ode to Castlevania in Stage Selection. Grab the base-game <strong>Milky Way Map</strong> in Dairy Plant first so the Castlevania Map displays on your pause screen.</p>'
            + fig(
                '/assets/vampire-survivors/castlevania-gate-1280.webp',
                'Shanoa standing before a glowing teleport gate inside Ode to Castlevania Dracula\'s Castle',
                eager=True,
                width=1280,
                height=720,
            ),
        ),
        (
            'gates',
            'Open all 6 castle gates in progression order',
            table(
                ['Checkpoint', 'Boss & Action', 'What It Opens'],
                [
                    ('Stallion Gate', 'Defeat Giant Bat and collect its relic', 'Upper-west castle wings, warp gate, and Heart Refresh pickups'),
                    ('Scorpion Gate', 'Defeat Puppet Master and collect its relic', 'Eastern wings and Karma Coin pickups'),
                    ('Capra Gate', 'Defeat Paranoia and collect its relic', 'Upper castle chambers and Mirrors of Truth'),
                    ('King\'s Gate', 'Defeat Abaddon and collect its relic', 'Clock Tower approach and Neutron Bomb pickups'),
                    ('Serpent Gate', 'Defeat Menace in the eastern Sewer (after Black Disk)', 'Ice Cave, Catacombs, and the 4 Clockwork weapons in Clock Tower'),
                    ('Beast Gate', 'Defeat Eligor in the Banquet Hall (after Serpent Gate)', 'Beelzebub\'s northwest chamber and Catacombs warp'),
                ],
            )
            + '<p>Always walk directly over the glowing Gate Key relic after a boss falls. Filter every gate, relic, coffin, and biome on our <a href="/vampire-survivors/ode-to-castlevania-map/">Ode to Castlevania map &amp; 11 relics guide</a>.</p>',
        ),
        (
            'richter',
            'Unlock Richter Belmont for the Throne Room showdown',
            '<p>Work down the main castle character chain: unlock Shanoa and Juste, clear a stage with each to unlock <strong>Maria Renard</strong>, then evolve Maria\'s <strong>Guardian\'s Targe</strong> to unlock <strong>Richter Belmont</strong>. Search every prerequisite or grab a spell shortcut in our <a href="/vampire-survivors/ode-to-castlevania-codes/?q=Richter#all-characters">Ode to Castlevania 96-character &amp; spell codes database</a>.</p>',
        ),
        (
            'showdown',
            'Normal-stage Throne Room showdown & Black Disk',
            '<p>Select <strong>Richter</strong> and climb to the Throne Room at the top of the eastern Clock Tower (other characters will not trigger the scripted encounter). Survive the projectile sequence after your weapons temporarily vanish to defeat Death and collect the <strong>Black Disk</strong> relic.</p>'
            + fig(
                '/assets/vampire-survivors/frames/otc-map-pickup.webp',
                'Navigating Dracula\'s Castle crossroads with directional HUD markers toward map relics and gates',
            ),
        ),
        (
            'after',
            'Post-Black Disk & Update 1.14 expansion content',
            '<p>Collecting Black Disk reveals 20 hidden characters and opens the Sewers for <strong>Serpent Gate</strong> and <strong>Beast Gate</strong>. With all six gates open, defeat Beelzebub (northwest) for <strong>Pile of Secrets</strong> (50 extra secret hints), Legion (southeast) for <strong>Ebony and Crimson Stones</strong> (four Megalo morphs), and Treant (southeast woods) for <strong>Wood Carving Score</strong> (Master Librarian merchant). Update 1.14 also added 16 secret characters and 15 crossover weapon unions—explore all of them in <a href="/vampire-survivors/ode-to-castlevania-evolutions/?group=Weapon+Union+(1.14)#all-recipes">Update 1.14 unions</a>.</p>',
        ),
    ]
    otc_faqs = [
        ('Why is Ode to Castlevania not showing in Stage Selection?', 'Reach Level 20 in Mad Forest first to unlock Inlaid Library and Stage Selection, and verify the DLC is installed on the same storefront as your base game.'),
        ('Who has to enter the Throne Room to unlock the Black Disk?', 'You must reach the Throne Room playing specifically as Richter Belmont to trigger the scripted Death showdown and earn Black Disk.'),
        ('Where can I find all Ode to Castlevania spell codes and evolutions?', 'Use our dedicated filterable Ode to Castlevania Codes (113 spells / 96 characters) and Ode to Castlevania Evolutions (60 recipes) databases linked in the action bar above.'),
    ]
    result.append((
        '/vampire-survivors/ode-to-castlevania/',
        entity_shell(
            route='/vampire-survivors/ode-to-castlevania/',
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · ODE TO CASTLEVANIA DLC',
            title='Vampire Survivors Castlevania: Progression & Gates',
            desc='Start Ode to Castlevania, identify gate and Richter prerequisites, and separate the normal stage’s Black Disk route from Adventure objectives.',
            h1='Ode to Castlevania progression checkpoints',
            answer='<p><strong>Own the DLC and unlock Inlaid Library (Mad Forest Lv20), then select Ode to Castlevania in Stage Selection.</strong> Open the four early Gate Keys, unlock Richter via Maria\'s evolved Guardian\'s Targe, and reach the Throne Room as Richter to trigger the Black Disk showdown.</p>',
            lead_block=otc_qbar,
            parts=otc_parts,
            faq_items=otc_faqs,
            og_img='/assets/vampire-survivors/castlevania-gate-1280.webp',
        ),
    ))

    # 3. /vampire-survivors/unlocks/
    unlocks_qbar = quick_bar(
        'Direct tool jumps for your next unlock run',
        [
            ('/vampire-survivors/stages/?type=Normal#all-stages', 'Filter 5 Normal Stages →', 'Lv20 -> 40 -> 60 -> 80 & Hyper rules'),
            ('/vampire-survivors/relics/#top-10', 'Top 10 Must-Have Relics →', 'Grimoire, Map, Randomazzo & Yellow Sign'),
            ('/vampire-survivors/biggus-discus/#checklist', '12 Biggus Discus Unlocks →', 'Filter Update 1.17 EXTRA checklist'),
            ('/vampire-survivors/queen-sigma/', 'Queen Sigma Roadmap →', 'Collection 1.0 & Victory Sword 100k'),
            ('/vampire-survivors/sammy/', 'Sammy Gold Farm →', 'Lake Foscari 6,000-kill unlock'),
        ],
    )
    unlocks_parts = [
        (
            'stages',
            'Early main-stage level checkpoints',
            table(
                ['Run in', 'Reach', 'Unlocks'],
                [
                    ('Mad Forest', 'Level 20', 'Inlaid Library'),
                    ('Inlaid Library', 'Level 40', 'Dairy Plant'),
                    ('Dairy Plant', 'Level 60', 'Gallo Tower'),
                    ('Gallo Tower', 'Level 80', 'Cappella Magna'),
                ],
            )
            + '<p>Check every Hyper Mode, Bonus, Challenge, and DLC unlock condition in our <a href="/vampire-survivors/stages/">searchable 35-stage database</a>.</p>'
            + fig(
                '/assets/vampire-survivors/stage-select-1280.webp',
                'Vampire Survivors Stage Selection showing Mad Forest, Inlaid Library, Dairy Plant, and mode toggles',
                eager=True,
                width=1280,
                height=800,
            ),
        ),
        (
            'systems',
            'Unlock core game systems in priority order',
            table(
                ['System you want', 'Next run target', 'Direct database jump'],
                [
                    ('See evolution recipes in pause/level-up', 'Collect Grim Grimoire (west in Inlaid Library)', '<a href="/vampire-survivors/relics/?q=Grim+Grimoire#all-relics">Filter Relic →</a>'),
                    ('See floor items & coffins on map', 'Collect Milky Way Map (south in Dairy Plant)', '<a href="/vampire-survivors/relics/?q=Milky+Way+Map#all-relics">Filter Relic →</a>'),
                    ('Use Arcanas (22 cards)', 'Collect Randomazzo (north in Gallo Tower)', '<a href="/vampire-survivors/arcanas/?deck=Arcana#all-cards">All 22 Arcanas →</a>'),
                    ('Use Darkanas (15 cards incl. 1.17)', 'Cast forbiddenbox → clear 1,665 foes in Room 1665', '<a href="/vampire-survivors/arcanas/?deck=Darkana#all-cards">All 15 Darkanas →</a>'),
                    ('Reveal rings & Metaglios for Red Death', '4 Hyper stages → Moongolow 14:00 → Holy Forbidden', '<a href="/vampire-survivors/yellow-sign/">Yellow Sign Guide →</a>'),
                    ('Open Secrets & Cast Spell permanently', 'Defeat Sketamari south in The Bone Zone', '<a href="/vampire-survivors/codes/">248 Spell Codes →</a>'),
                    ('Unlock Update 1.17 Biggus Discus', 'Collect 40 lifetime Gilded Clovers from torches', '<a href="/vampire-survivors/biggus-discus/">12 EXTRA Unlocks →</a>'),
                    ('Unlock Queen Sigma & Victory Sword', 'Complete Collection 1.0 → 100,000 kills in 1 run', '<a href="/vampire-survivors/queen-sigma/">Queen Sigma Guide →</a>'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/frames/relics-grim-grimoire.webp',
                'Grim Grimoire menu tracking discovered weapon evolutions and passives inside Vampire Survivors',
            ),
        ),
        (
            'plan',
            'Stack 2 overlapping objectives per run',
            '<ol>'
            '<li><strong>Pick one primary Unlocks target</strong> (a stage relic, character survival timer, or weapon evolution).</li>'
            '<li><strong>Pair a compatible secondary goal</strong> on the same stage (for example, leveling Runetracer to 7 for Spellbinder while unlocking Dairy Plant at Level 40 in Inlaid Library).</li>'
            '<li><strong>Return to Character Selection or Collection afterward:</strong> unlocking a character or weapon makes it purchasable or rollable—you still need to buy characters and acquire items in-run to fill <a href="/vampire-survivors/collection-1-0/">Collection 1.0</a>.</li>'
            '</ol>',
        ),
        (
            'dlc',
            'Keep DLC progression cleanly separated',
            '<p>When your Unlocks menu grows past 200 rows, tackle one expansion at a time so weapon pools stay clean. Compare every pack in our <a href="/vampire-survivors/dlc/">DLC comparison</a>, hunt <a href="/vampire-survivors/sammy/">Sammy in Tides of the Foscari</a>, or follow <a href="/vampire-survivors/ode-to-castlevania/">Ode to Castlevania gates</a>.</p>',
        ),
    ]
    unlocks_faqs = [
        ('What is the best order to unlock stages and systems in Vampire Survivors?', 'Unlock Inlaid Library (Mad Forest Lv20) → Grim Grimoire → Dairy Plant (Library Lv40) → Milky Way Map → Gallo Tower (Lv60) → Randomazzo → 4 Hyper stages → Moongolow & Yellow Sign → The Bone Zone & Forbidden Scrolls of Morbane.'),
        ('Why did an item unlock in Unlocks but not appear in Collection?', 'Unlocks only adds the item to the random pool or character shop. You must actually pick up or evolve the item during a run for it to register in Collection.'),
        ('How do I unlock the December 2026 Update 1.17 Biggus Discus content?', 'Collect 40 cumulative Gilded Clovers from broken light sources to open Biggus Discus, then follow its 12 EXTRA achievements and 3 new Darkanas.'),
    ]
    result.append((
        '/vampire-survivors/unlocks/',
        entity_shell(
            route='/vampire-survivors/unlocks/',
            fmt='entry',
            eyebrow='VAMPIRE SURVIVORS · PROGRESSION ROADMAP',
            title='Vampire Survivors Unlocks: Choose Your Next Run',
            desc='Follow the early stage thresholds, separate Unlocks from Collection and Secrets, and choose a practical next run without mixing DLC progression.',
            h1='Choose the next useful unlock',
            answer='<p><strong>Read one unmet goal in Unlocks, stack a compatible relic or evolution on the same stage, and verify Collection/Character Selection afterward.</strong> Follow Mad Forest Lv20 → Inlaid Library Lv40 → Dairy Plant Lv60 → Gallo Tower Lv80, then branch into Yellow Sign, Arcanas, Darkanas, and Update 1.17 Biggus Discus.</p>',
            lead_block=unlocks_qbar,
            parts=unlocks_parts,
            faq_items=unlocks_faqs,
            og_img='/assets/vampire-survivors/stage-select-1280.webp',
        ),
    ))

    # 4. /vampire-survivors/how-to-beat-death/
    death_qbar = quick_bar(
        'Direct tool jumps for beating Red Death',
        [
            ('/vampire-survivors/crimson-shroud/', 'Crimson Shroud 7/9/9 →', 'Laurel + Metaglio Left/Right build'),
            ('/vampire-survivors/infinite-corridor/', 'Infinite Corridor 7/9/9 →', 'Clock Lancet + Silver & Gold Ring'),
            ('/vampire-survivors/yellow-sign/', 'Yellow Sign Prerequisite →', 'Moongolow -> Holy Forbidden guide'),
            ('/vampire-survivors/arcanas/?q=Mad+Groove#all-cards', 'VIII — Mad Groove →', 'Pull all 4 stage items to spawn'),
            ('/vampire-survivors/evolutions/?type=Reaper+%2F+Max-Passive#chart', 'Filter Both Reaper Evos →', 'Infinite Corridor & Crimson Shroud'),
        ],
    )
    death_parts = [
        (
            'build',
            'Prepare both 7 / 9 / 9 Reaper evolutions',
            table(
                ['Evolution', 'Weapon (Max Lv)', 'Required Passives (Both Max Lv)', 'Role Against Red Death'],
                [
                    ('Infinite Corridor', 'Clock Lancet (Lv 7)', 'Silver Ring (Lv 9) + Gold Ring (Lv 9)', 'Halves Red Death\'s massive HP pool every screen pulse.'),
                    ('Crimson Shroud', 'Laurel (Lv 7)', 'Metaglio Left (Lv 9) + Metaglio Right (Lv 9)', 'Caps every incoming hit at 10 damage and fires retaliatory blasts scaled by Armor & Curse.'),
                ],
            )
            + '<p>Both Clock Lancet and Laurel stop at <strong>Level 7</strong> (not Level 8), while all four Yellow Sign passives must reach <strong>Level 9</strong> before an evolution chest will upgrade them. Follow our <a href="/vampire-survivors/yellow-sign/">Yellow Sign guide</a> if the rings and Metaglios are not on your map yet, or dive into full scaling formulas in our <a href="/vampire-survivors/crimson-shroud/">Crimson Shroud build guide</a> and <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor route</a>.</p>'
            + fig(
                '/assets/vampire-survivors/frames/red-death-kill-corridor.webp',
                'Inlaid Library run highlighting Laurel and Metaglio Left components needed to evolve Crimson Shroud for the 30-minute Reaper',
                eager=True,
            ),
        ),
        (
            'run',
            'Step-by-step Inlaid Library clear plan',
            '<ol>'
            '<li><strong>Pick Inlaid Library (Normal or Hyper, Endless OFF).</strong> Endless disables the 30:00 Reaper.</li>'
            '<li><strong>Take Clock Lancet, Laurel, and 2–3 strong wave-clear weapons</strong> (such as Holy Wand, Unholy Vespers, or La Borra) to survive while leveling four Curse-boosting passives.</li>'
            '<li><strong>Use VIII — Mad Groove (optional shortcut) or walk east/west for all four items.</strong> Fill your 6 normal passive slots first if you want extra passives, then pick up Silver Ring, Gold Ring, Metaglio Left, and Metaglio Right.</li>'
            '<li><strong>Max both 7/9/9 sets and open two eligible chests before 30:00.</strong></li>'
            '<li><strong>Stay near Red Death at 30:00 while Infinite Corridor halves its HP.</strong> Crimson Shroud keeps every hit capped at 10 damage and blasts back whenever your shield charges pop; Red Death usually falls within 30–60 seconds.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/corridor-rings-evolution.webp',
                'Pause map with red circles marking Silver Ring (north), Gold Ring (south), and Metaglio Left (west), alongside Metaglio Right to the east',
            ),
        ),
        (
            'result',
            'Unlocking Mask of the Red Death & the White Hand ending',
            '<p>Defeating Red Death drops <strong>5 Golden Eggs</strong> and permanently unlocks <strong>Mask of the Red Death</strong> in Character Selection. Immediately afterward, the <strong>White Hand</strong> descends with bells and a camera zoom to end the run. White Hand cannot be killed or outrun—dying to White Hand is scripted and does <em>not</em> cancel your Red Death unlock or Golden Eggs.</p>'
            + fig(
                '/assets/vampire-survivors/frames/crimson-shroud-chest.webp',
                'Evolution chest awarding Crimson Shroud, confirming its 10-damage cap and retaliation trigger against Red Death',
            ),
        ),
        (
            'checks',
            'If Red Death kills you or fails to spawn',
            table(
                ['Symptom', 'Likely Cause', 'Fix'],
                [
                    ('Rings and Metaglios missing from map', 'Yellow Sign not unlocked yet', 'Unlock Yellow Sign via <a href="/vampire-survivors/stages/?q=Moongolow#all-stages">Moongolow → Holy Forbidden</a>.'),
                    ('Died in one hit at 30:00', 'Only evolved Infinite Corridor without Crimson Shroud', 'Max Laurel Lv7 + both Metaglios Lv9 before 30:00 to cap damage at 10.'),
                    ('No Reaper arrived at 30:00', 'Endless Mode was turned on', 'Disable Endless Mode on Stage Selection before starting.'),
                    ('Fighting Death as Richter in Dracula\'s Castle', 'Separate Ode to Castlevania scripted boss', 'Follow our <a href="/vampire-survivors/ode-to-castlevania/#showdown">Castlevania Throne Room showdown route</a>.'),
                ],
            ),
        ),
    ]
    death_faqs = [
        ('What weapons do I need to beat Red Death at 30 minutes?', 'Evolve Clock Lancet (Lv7) + Silver Ring (Lv9) + Gold Ring (Lv9) into Infinite Corridor, and Laurel (Lv7) + Metaglio Left (Lv9) + Metaglio Right (Lv9) into Crimson Shroud.'),
        ('Can you beat the White Hand that appears after killing Red Death?', 'No. White Hand is a scripted run-ending sequence that triggers after killing Red Death with Infinite Corridor or Crimson Shroud. Your Mask of the Red Death unlock and 5 Golden Eggs are already saved.'),
        ('Why did Red Death not spawn at 30:00?', 'Check whether Endless Mode is enabled—Endless Mode disables the 30-minute Reaper and loops waves instead.'),
    ]
    result.append((
        '/vampire-survivors/how-to-beat-death/',
        entity_shell(
            route='/vampire-survivors/how-to-beat-death/',
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · 30-MINUTE REAPER GUIDE',
            title='Vampire Survivors: How to Beat Death at 30 Minutes',
            desc='Prepare Infinite Corridor and Crimson Shroud before the timer ends, check exact component levels, and distinguish Red Death from the White Hand event.',
            h1='How to beat the 30-minute Red Death',
            answer='<p><strong>Evolve both Infinite Corridor (Clock Lancet Lv7 + both Rings Lv9) and Crimson Shroud (Laurel Lv7 + both Metaglios Lv9) before 30:00, with Endless Mode OFF.</strong> Infinite Corridor repeatedly halves Red Death\'s HP while Crimson Shroud caps incoming hits at 10 damage, unlocking Mask of the Red Death and 5 Golden Eggs.</p>',
            lead_block=death_qbar,
            parts=death_parts,
            faq_items=death_faqs,
            og_img='/assets/vampire-survivors/frames/red-death-kill-corridor.webp',
            updated_label='1 January 2027',
        ),
    ))

    # 5. /vampire-survivors/secret-characters/
    secrets_qbar = quick_bar(
        'Direct tool jumps for secret characters',
        [
            ('/vampire-survivors/codes/?category=Characters#all-spells', 'Filter Character Spell Codes →', 'Search character spells via Cast Spell'),
            ('/vampire-survivors/baron-husker/', 'Baron Husker (1.17) →', 'Feed corn to the crows route'),
            ('/vampire-survivors/biggus-discus/#characters', 'Real Trio & 1.17 Chars →', '45s race shortcut & Chaos Jet'),
            ('/vampire-survivors/sammy/', 'Sammy (Foscari) →', 'Lake Foscari 6,000-kill room'),
            ('/vampire-survivors/ode-to-castlevania-codes/', 'Castlevania 96 Chars →', 'All DLC secrets & 1.14 codes'),
        ],
    )
    secrets_parts = [
        (
            'menu',
            'Unlock the Secrets menu (permanent or 7-click shortcut)',
            '<p>For permanent access, unlock The Bone Zone (3 Hyper normal stages), defeat the rolling bone ball <strong>Sketamari</strong> due south of spawn, and pick up the <strong>Forbidden Scrolls of Morbane</strong>. Want to open Secrets right now without beating Sketamari? Open Collection and click the 9th relic tile (pink Yellow Sign) <strong>seven times</strong>.</p>'
            + fig(
                '/assets/vampire-survivors/frames/baron-husker-secrets-hint.webp',
                'Vampire Survivors Secrets screen listing gameplay unlock hints alongside Cast Spell entry',
                eager=True,
            ),
        ),
        (
            'routes',
            'Spoiler-grouped gameplay unlock routes',
            '<details open><summary>Baron Husker — feed corn to the crows (Update 1.17)</summary><p>Turn off Magnet in PowerUps, enter The Coop with Ebony Wings (Exdash starts with it), walk straight west to the ring of six corn pickups, and let the crow eat all six without touching them yourself (500 Gold; spell <code>lostinthemaize</code>). Follow our <a href="/vampire-survivors/baron-husker/">full Baron Husker walkthrough</a>.</p></details>'
            '<details><summary>Real Trio — beat the Biggus Discus games (Update 1.17)</summary><p>Unlock Biggus Discus with 40 Gilded Clovers, defeat Sir Tristevere in Battle Area, then beat Cicova in the 45-second race beside Lucky Fountain (cutting across Danger Zone is valid; spell <code>thortretteste</code>). See <a href="/vampire-survivors/biggus-discus/#characters">Biggus Discus 1.17 unlocks</a>.</p></details>'
            '<details><summary>Leda — explore south below Gallo Tower</summary><p>Walk straight south in Gallo Tower until the screen darkens and the music slows, defeat Leda in the center of the dark zone, then buy her in Character Selection. Keep Hurry OFF so you have ample walking time.</p></details>'
            '<details><summary>Minnah Mannarah — the Dairy Plant cheese</summary><p>After Yellow Sign, collect the special Cheese (Floor Chicken icon) in Dairy Plant (Mad Groove pulls it to you) and defeat all seven large werewolves that spawn.</p></details>'
            '<details><summary>Peppino — heal plants in Il Molise</summary><p>Use Celestial Dusting (O\'Sole\'s starting weapon) to heal 100,000 cumulative HP on the plants in Il Molise without killing them with unrelated weapons.</p></details>'
            '<details><summary>Mask of the Red Death — defeat the 30:00 Reaper</summary><p>Prepare Infinite Corridor + Crimson Shroud via our <a href="/vampire-survivors/how-to-beat-death/">Red Death guide</a> and defeat the Reaper at 30:00.</p></details>'
            '<details><summary>Toastie &amp; Smith IV — keyboard prompt secrets</summary><p>Unlock Exdash first. For Toastie, defeat a non-red reaper (Stalker, Drowner, or Trickster) with an instant-kill weapon/pickup and press <strong>Down Arrow + Enter</strong> (or D-Pad Down + Confirm) while Toastie peeks in the bottom-right corner. On touch/controller platforms, use <a href="/vampire-survivors/codes/?q=Toastie#all-spells">the Cast Spell codes</a> (<code>tramezzini</code> / <code>maybeimastallion</code>).</p></details>'
            '<details><summary>Torino — witness the 17th Colossus in Mazerella</summary><p>Enter Mazerella, damage the sleeping Colossus below 90% HP to wake it, stay in the path it carves southward, and let it walk off the bottom edge (5,000 Gold).</p></details>'
            '<details><summary>Gazebo — survive 20 minutes in The Coop (Emerald Diorama)</summary><p>With the free Emerald Diorama DLC enabled, survive to 20:00 on The Coop (+50% Move Speed, +random stat per 30 overheal).</p></details>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-unlocks-menu.webp',
                'Vampire Survivors Patch 1.17 Unlocks menu displaying recent EXTRA character and relic completion tracks',
            ),
        ),
        (
            'missing',
            'When a secret character stays locked',
            '<p>Confirm three things: you met the prerequisite relic (such as Yellow Sign or Forbidden Scrolls), you ended the run cleanly so the unlock registered, and you scrolled down in Character Selection to buy the character with Gold. Prefer typing a code instead? Filter all 248 codes in <a href="/vampire-survivors/codes/">Vampire Survivors Spell Codes</a>.</p>',
        ),
    ]
    secrets_faqs = [
        ('Do I need Forbidden Scrolls of Morbane to unlock secret characters via gameplay?', 'No—you can trigger most secret character conditions before owning the Scrolls, though Forbidden Scrolls of Morbane permanently reveals the Secrets hints and Cast Spell screen.'),
        ('How do I unlock Baron Husker in Update 1.17?', 'Disable the Magnet PowerUp, enter The Coop with Ebony Wings equipped, walk straight west to the ring of 6 corn pickups, and let your crow eat all 6 without collecting them yourself (or cast lostinthemaize).'),
        ('Can I unlock Toastie and Smith IV on console or mobile without a keyboard?', 'Yes. Cast tramezzini for Toastie and maybeimastallion for Smith IV inside the Secrets menu\'s on-screen Cast Spell keyboard.'),
    ]
    result.append((
        '/vampire-survivors/secret-characters/',
        entity_shell(
            route='/vampire-survivors/secret-characters/',
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · SECRETS & CHARACTERS',
            title='Vampire Survivors Secret Characters: Gameplay Routes',
            desc='Open the Secrets menu and follow selected gameplay routes for Leda, Minnah, Peppino and Red Death, with prerequisites and completion checks.',
            h1='Secret characters through gameplay',
            answer='<p><strong>Match the Secrets hint to its exact stage, relic, and trigger—or jump straight to the filtered spell code when you want a shortcut.</strong> Below are clean spoiler-folded gameplay routes for Leda, Minnah, Peppino, Red Death, Toastie, Torino, Gazebo, and Update 1.17\'s Baron Husker and Real Trio.</p>',
            lead_block=secrets_qbar,
            parts=secrets_parts,
            faq_items=secrets_faqs,
            og_img='/assets/vampire-survivors/frames/baron-husker-secrets-hint.webp',
        ),
    ))

    # 6. /vampire-survivors/dlc/
    dlc_qbar = quick_bar(
        'Direct tool jumps by DLC expansion',
        [
            ('/vampire-survivors/ode-to-castlevania/', 'Ode to Castlevania →', 'Biggest pack: 96 chars & 60 evos'),
            ('/vampire-survivors/sammy/', 'Tides of the Foscari →', 'Unlock Sammy (#1 Gold farmer)'),
            ('/vampire-survivors/stages/?scope=DLC#all-stages', 'Filter All 10 DLC Stages →', 'Compare stage modifiers & unlocks'),
            ('/vampire-survivors/codes/#all-spells', 'Filter DLC Spell Codes →', 'Search by expansion pack'),
            ('/vampire-survivors/co-op/?p1=steam&p2=steam#check', 'Check DLC Co-op Rules →', 'Everyone must own shared DLC'),
        ],
    )
    dlc_parts = [
        (
            'compare',
            'All gameplay DLC packs compared by run goal',
            table(
                ['Pack', 'Pricing / Status', 'Theme & Best Reason to Pick It'],
                [
                    ('Ode to Castlevania', 'Paid DLC', 'Largest expansion: Belmonts, Dracula\'s Castle 9 biomes, 6 Gate Keys, 96 characters, and 60 weapons/unions.'),
                    ('Tides of the Foscari', 'Paid DLC', 'Fantasy forest & dungeon stages; home to <a href="/vampire-survivors/sammy/">Sammy</a>, the fastest Gold-farming character in the game.'),
                    ('Legacy of the Moonspell', 'Paid DLC', 'Japanese-folklore mountain stage, oni/yokai weapons, and classic early DLC pacing.'),
                    ('Emergency Meeting', 'Paid DLC', 'Among Us crossover with crewmate mini-passives and Polus Replica stage.'),
                    ('Operation Guns', 'Paid DLC', 'Contra crossover with rapid-fire firearms and weapon power-up pickup upgrades.'),
                    ('Legacy of the Bloodmoon', 'Paid DLC', 'Dark original Red Moon Manor setting and Bloodmoon cult roster.'),
                    ('Emerald Diorama', 'Free DLC (Steam)', 'SaGa crossover introducing the Glimmer weapon tech system and Gazebo.'),
                    ('Ante Chamber', 'Free DLC (Steam)', 'Balatro crossover adding Jokers and Survarot card mechanics.'),
                    ('Final Update (Feb 2027)', 'Upcoming Paid DLC', 'Terraria collaboration announced in poncle\'s 15 Dec 2026 Final Roadmap.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/castlevania-roster-1280.webp',
                'Ode to Castlevania expansion showcase featuring Castlevania characters and weapons inside Vampire Survivors',
                eager=True,
                width=1280,
                height=720,
            ),
        ),
        (
            'choose',
            'Which Vampire Survivors DLC should you buy first?',
            '<ul>'
            '<li><strong>Want the most total content per dollar?</strong> Pick <strong>Ode to Castlevania</strong> first and follow our <a href="/vampire-survivors/ode-to-castlevania/">progression checkpoints</a>, <a href="/vampire-survivors/ode-to-castlevania-map/">map</a>, and <a href="/vampire-survivors/ode-to-castlevania-evolutions/">60 evolutions</a>.</li>'
            '<li><strong>Want infinite Gold &amp; Golden Egg farming?</strong> Pick <strong>Tides of the Foscari</strong> and follow our <a href="/vampire-survivors/sammy/">Sammy unlock &amp; Gold Farm build</a>.</li>'
            '<li><strong>Want zero extra cost right now?</strong> Claim both free Steam expansions—<strong>Emerald Diorama</strong> and <strong>Ante Chamber</strong>—and play the free Update 1.17 <a href="/vampire-survivors/biggus-discus/">Biggus Discus</a> stage.</li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/sammy-lake-foscari-room.webp',
                'Tides of the Foscari DLC Lake Foscari gameplay inside the hidden Sammy clearing',
            ),
        ),
        (
            'ownership',
            'Storefront ownership, Netflix Edition & online co-op rule',
            '<ol>'
            '<li><strong>Buy DLC on the same storefront as your base game.</strong> DLC purchases do not transfer across Steam, Xbox, PlayStation, Switch, and mobile stores.</li>'
            '<li><strong>Online co-op requires every player to own the active DLC.</strong> Verify both players\' storefronts in our <a href="/vampire-survivors/co-op/?p1=ms&p2=xbox#check">Co-op Compatibility Checker</a> before starting a DLC lobby.</li>'
            '<li><strong>Cross-save limits (15 Dec 2026 notice):</strong> PlayStation 4/5 are joining cross-save alongside PC/Xbox/Switch/mobile, while <strong>Apple Arcade and Netflix Edition</strong> (which bundles poncle\'s own expansions) remain isolated without cross-save.</li>'
            '</ol>',
        ),
    ]
    dlc_faqs = [
        ('Which Vampire Survivors DLC has the most content?', 'Ode to Castlevania is the largest expansion by a wide margin, featuring Dracula\'s Castle (9 biomes, 6 Gate Keys), 96 characters, and 60 weapon evolutions and Update 1.14 unions.'),
        ('Which Vampire Survivors DLCs are free?', 'Emerald Diorama (SaGa crossover) and Ante Chamber (Balatro crossover) are free expansions on Steam, alongside free base updates like Update 1.17 Biggus Discus.'),
        ('Do all players need to own a DLC for online co-op?', 'Yes. Everyone in an online co-op room must own the expansion to play shared DLC stages or content.'),
    ]
    result.append((
        '/vampire-survivors/dlc/',
        entity_shell(
            route='/vampire-survivors/dlc/',
            fmt='entry',
            eyebrow='VAMPIRE SURVIVORS · EXPANSIONS & DLC',
            title='Vampire Survivors DLC: Packs & Where to Start',
            desc='Compare the current Steam gameplay DLC by theme, identify the free packs, and check edition ownership before choosing your next Vampire Survivors expansion.',
            h1='Vampire Survivors DLC by the run you want',
            answer='<p><strong>Start with Ode to Castlevania for maximum content (96 characters / 60 weapons), Tides of the Foscari for Sammy Gold farming, or claim the two free expansions (Emerald Diorama and Ante Chamber) immediately.</strong> Always buy DLC on the exact storefront where you own the base game.</p>',
            lead_block=dlc_qbar,
            parts=dlc_parts,
            faq_items=dlc_faqs,
            og_img='/assets/vampire-survivors/castlevania-roster-1280.webp',
        ),
    ))

    # 7. /vampire-survivors/cherry-bomb-evolution/
    cherry_qbar = quick_bar(
        'Direct tool jumps for Cherry Bomb & Cavallo',
        [
            ('/vampire-survivors/evolutions/?type=Gift+%2F+Morph#chart', 'Filter Morph Evolutions →', 'Cavallo, Real Trio & Queen Sigma'),
            ('/vampire-survivors/relics/?q=Chaos+Rosalia#all-relics', 'Chaos Rosalia Relic →', 'Astral Stair location & spell'),
            ('/vampire-survivors/stages/?q=Astral+Stair#all-stages', 'Unlock Astral Stair →', 'Inverse Inlaid Library Lv80 rule'),
            ('/vampire-survivors/codes/?q=Chaos+Rosalia#all-spells', 'Chaos Rosalia Spell →', 'Copy code if skipping Astral Stair'),
        ],
    )
    cherry_parts = [
        (
            'conditions',
            'Three exact requirements (no treasure chest needed)',
            table(
                ['Condition', 'Required state', 'Common mix-up'],
                [
                    ('Character', 'Yatta Cavallo selected', 'Another character carrying Cherry Bomb cannot trigger Cavallo\'s morph.'),
                    ('Permanent Relic', 'Chaos Rosalia collected and unsealed', 'It is a permanent relic from Astral Stair, not an in-run passive item.'),
                    ('Character Level', 'Cavallo reaches Level 80', 'This checks Cavallo\'s character level, not Cherry Bomb\'s Lv8 weapon cap.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/cavallo-1200.webp',
                'Yatta Cavallo throwing Cherry Bombs across an enemy wave prior to his Level 80 Chaos Rosalia morph',
                eager=True,
                width=1200,
                height=675,
            ),
        ),
        (
            'cavallo',
            'Unlock Yatta Cavallo',
            '<p>Defeat <strong>3,000 cumulative Lion Heads</strong> (abundant in Inlaid Library), then purchase Yatta Cavallo in Character Selection. Cavallo starts directly with Cherry Bomb.</p>',
        ),
        (
            'rosalia',
            'Collect Chaos Rosalia in Astral Stair',
            '<ol>'
            '<li><strong>Unlock Astral Stair</strong> by reaching <strong>Level 80 in Inverse Inlaid Library</strong> (requires Gracia\'s Mirror from Eudaimonia Machine—see <a href="/vampire-survivors/stages/?q=Astral+Stair#all-stages">Astral Stair unlock details</a>).</li>'
            '<li><strong>Enter Astral Stair and follow the green relic arrow</strong> through the connected room doors (grab the stage map pickup if needed) to collect <strong>Chaos Rosalia</strong>.</li>'
            '<li><strong>Start a run as Yatta Cavallo</strong> with Chaos Rosalia unsealed and push to character Level 80.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/arcanas-levelup-grimoire.webp',
                'Vampire Survivors level-up panel tracking character levels and Grimoire unlocks during a morph run',
            ),
        ),
        (
            'transform',
            'What changes at Level 80 (Yatta Daikarin)',
            '<p>The moment Cavallo hits Level 80 with Chaos Rosalia active, he automatically morphs into his giant cosmic form and <strong>Cherry Bomb upgrades into Yatta Daikarin</strong>, adding massive constellation explosions around your character without needing a treasure chest.</p>',
        ),
        (
            'blocked',
            'Troubleshoot why Cherry Bomb will not evolve',
            table(
                ['Your current state', 'Next check'],
                [
                    ('Cherry Bomb is Lv8 and chests give coins/food', 'Chests never trigger this morph—play as Cavallo with Chaos Rosalia and reach Character Level 80.'),
                    ('Reached Level 80 on another character', 'Restart as Yatta Cavallo.'),
                    ('Own Chaos Rosalia, Cavallo hit 80, nothing happened', 'Open Collection and check whether Chaos Rosalia was accidentally sealed.'),
                    ('Collected Chaos Malachite instead', 'Chaos Malachite morphs Mortaccio (Bone); Cavallo requires Chaos Rosalia from Astral Stair.'),
                ],
            )
            + '<p>Check every other character morph (including Update 1.17 Real Trio\'s Chaos Jet) in our <a href="/vampire-survivors/evolutions/?type=Gift+%2F+Morph#chart">filterable Evolutions &amp; Morphs chart</a>.</p>',
        ),
    ]
    cherry_faqs = [
        ('Does Cherry Bomb evolve with a passive item and a treasure chest?', 'No. Cherry Bomb evolves automatically into Yatta Daikarin when playing as Yatta Cavallo at Character Level 80 while owning the permanent Chaos Rosalia relic.'),
        ('Where do I find the Chaos Rosalia relic?', 'Unlock Astral Stair by reaching Level 80 in Inverse Inlaid Library, then follow the green relic arrow through Astral Stair\'s doors to pick up Chaos Rosalia.'),
        ('Why did Cavallo not morph at Level 80?', 'Verify you own Chaos Rosalia (not Chaos Malachite) and check Collection to ensure Chaos Rosalia is not sealed.'),
    ]
    result.append((
        '/vampire-survivors/cherry-bomb-evolution/',
        entity_shell(
            route='/vampire-survivors/cherry-bomb-evolution/',
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · CHARACTER MORPH EVOLUTION',
            title='Vampire Survivors Cherry Bomb Evolution: Cavallo Route',
            desc='Evolve Cherry Bomb into Yatta Daikarin with Chaos Rosalia and level 80 Yatta Cavallo. Check relic access, character choice and blocked transformations.',
            h1='Cherry Bomb evolution and the Cavallo level-80 route',
            answer='<p><strong>Collect the permanent Chaos Rosalia relic in Astral Stair, then reach Character Level 80 playing as Yatta Cavallo.</strong> His automatic morph upgrades Cherry Bomb into Yatta Daikarin without needing a passive item or treasure chest.</p>',
            lead_block=cherry_qbar,
            parts=cherry_parts,
            faq_items=cherry_faqs,
            og_img='/assets/vampire-survivors/cavallo-1200.webp',
        ),
    ))

    return result
