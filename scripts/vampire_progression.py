"""Vampire Survivors core progression guides: Evolutions (filterable 32-row chart), Infinite Corridor, and Collection 1.0."""
from html import escape
import json
from pathlib import Path
from vampire_entities_20261230 import entity_shell, quick_bar, fig

ROOT = Path(__file__).resolve().parents[1]
BUQUAN_DATA = ROOT / 'data' / 'vampire-survivors-buquan-data.json'
WIKI = 'https://vampire.survivors.wiki/w/'


def load_buquan_data():
    return json.loads(BUQUAN_DATA.read_text(encoding='utf-8'))


def pages(shell, ext, table):
    bdata = load_buquan_data()
    evos = bdata['base_evolutions']
    evo_total = len(evos)
    types = ['Base Evolution', 'Union', 'Reaper / Max-Passive', 'EXTRA Update', 'Gift / Morph', 'Update 1.17']

    evo_rows = []
    for e in evos:
        badge = ' <span class="badge-114">1.17</span>' if e['update_117'] else ''
        evo_rows.append(
            f'<tr data-row data-order="{e["order"]}" data-name="{escape(e["result"], quote=True)}" '
            f'data-group="{escape(e["type"], quote=True)}" data-type="{escape(e["type"], quote=True)}" '
            f'data-patch="{"1.17" if e["update_117"] else "Earlier"}">'
            f'<td><strong>{escape(e["result"])}</strong>{badge}</td>'
            f'<td>{escape(e["weapon"])}</td>'
            f'<td>{escape(e["weapon_lv"])}</td>'
            f'<td>{escape(e["passive"])}</td>'
            f'<td>{escape(e["passive_rule"])}</td>'
            f'<td>{escape(e["type"])}</td>'
            f'<td>{escape(e["notes"])}</td>'
            f'</tr>'
        )

    evo_toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="vs-evos-table">'
        '<div class="filter-field"><label for="evo-search">Search weapon, passive or evolution</label>'
        '<input id="evo-search" type="search" data-search placeholder="e.g. Whip, Victory Sword, Garlic, Hammer-Dah"></div>'
        '<div class="filter-field"><label for="evo-type">Recipe type</label>'
        '<select id="evo-type" data-filter="type" data-param="type">'
        f'<option value="">All {evo_total} recipes</option>'
        + ''.join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in types)
        + '</select></div>'
        '<div class="filter-field"><label for="evo-patch">Patch filter</label>'
        '<select id="evo-patch" data-filter="patch" data-param="patch">'
        '<option value="">Base + EXTRA + 1.17</option>'
        '<option value="1.17">Update 1.17 Biggus Discus (3)</option>'
        '<option value="Earlier">Base 1.0 &amp; EXTRA (30)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="evo-sort">Sort order</label>'
        '<select id="evo-sort" data-sort>'
        '<option value="default">Progression order</option>'
        '<option value="name-asc">Evolution (A-Z)</option>'
        '<option value="group-asc">Recipe type</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {evo_total} of {evo_total} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    evo_table = (
        '<div class="table-wrap" role="region" aria-label="Filterable base game and Update 1.17 weapon evolution chart" tabindex="0">'
        '<table id="vs-evos-table"><thead><tr>'
        '<th scope="col">Evolution</th><th scope="col">Base Weapon</th><th scope="col">Weapon Lv</th>'
        '<th scope="col">Required Passive / Relic</th><th scope="col">Passive Rule</th>'
        '<th scope="col">Type</th><th scope="col">Effect &amp; Notes</th>'
        '</tr></thead><tbody>'
        + ''.join(evo_rows)
        + '<tr class="otc-empty" data-empty hidden><td colspan="7">No matching weapon evolution found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    evo_qbar = quick_bar(
        'Jump straight to filtered recipe & companion tools',
        [
            ('/vampire-survivors/evolutions/?type=Update+1.17#chart', 'Filter Update 1.17 (3) →', 'Hammer-Dah, Carnagon Heart & Real Trio'),
            ('/vampire-survivors/evolutions/?type=Union#chart', 'Filter Weapon Unions →', 'Vandalier, Phieraggi & Fuwalafuwaloo'),
            ('/vampire-survivors/ode-to-castlevania-evolutions/', 'Castlevania 60 Recipes →', 'Dedicated DLC evolutions & 1.14 unions'),
            ('/vampire-survivors/queen-sigma/#victory-sword', 'Victory Sword → Sole Solution →', 'Lv12 + Torrona\'s Box Lv9 Gift rule'),
            ('/vampire-survivors/codes/?q=everything#all-spells', 'Unlock All Base Items →', 'Copy spell code in Secrets menu'),
        ],
    )

    evo_parts = [
        (
            'chart',
            f'{evo_total} Core Base, Union, EXTRA & Update 1.17 weapon evolutions',
            f'<p>Use this curated {evo_total}-recipe table to check core base-game, Weapon Union, EXTRA update, and Update 1.17 Biggus Discus weapon level caps and passive rules (dedicated DLC charts such as <a href="/vampire-survivors/ode-to-castlevania-evolutions/">Ode to Castlevania\'s 60 recipes</a> live on their own pages). Share any filtered view directly with <strong>Copy filter link</strong>.</p>'
            + evo_toolbar
            + evo_table
            + fig(
                '/assets/vampire-survivors/evolution-chest-1280.webp',
                'Vampire Survivors treasure chest opening panel over a battlefield awarding an upgraded weapon',
                eager=True,
                width=1280,
                height=800,
            ),
        ),
        (
            'plan',
            'Plan passive slots and use the Patch 1.17 Grimoire button',
            '<ol>'
            '<li><strong>Pick 2–3 target pairs before filling your bar.</strong> Reserve the passive slot for each weapon you plan to finish (for example, Spellbinder for King Bible and Armor for Runetracer).</li>'
            '<li><strong>Use the Open Grimoire button during level-ups (Patch 1.17).</strong> You can inspect discovered evolution recipes straight from the upgrade panel without pausing or backing out.</li>'
            '<li><strong>Distinguish "Owned" from "Max Level" passives.</strong> The original 15 base evolutions only need the passive at Level 1, whereas Infinite Corridor, Crimson Shroud, Victory Sword, EXTRA weapons, and Update 1.17 evolutions require max-level passives.</li>'
            '<li><strong>Grab floor passives after filling 6 slots.</strong> Once your six passive slots are full, walking over stage pickups (such as Empty Tome in Inlaid Library) lets you carry extra evolution passives past the normal cap.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/beginner-evo-levelup.webp',
                'Vampire Survivors Patch 1.17 level-up screen displaying an evolution indicator icon beside Spinach and the Open Grimoire button',
            ),
        ),
        (
            'chests',
            'When a weapon will not evolve (5-point chest check)',
            '<ol>'
            '<li><strong>Check the weapon\'s true cap.</strong> Clock Lancet and Laurel cap at Level 7, Bracelet caps at Level 6, and Victory Sword caps at Level 12—not every weapon stops at 8.</li>'
            '<li><strong>Check the passive level requirement.</strong> Infinite Corridor needs Silver Ring Lv9 and Gold Ring Lv9; Victory Sword needs Torrona\'s Box Lv9; Update 1.17 Mart-Hello needs Parm Aegis Lv3.</li>'
            '<li><strong>Check the chest spawn wave.</strong> A chest dropped before a stage\'s evolution-eligible minute (often 10:00 in normal stages, though Dairy Plant and Mad Forest have exceptions) stays non-evolving even if you wait to open it.</li>'
            '<li><strong>Check Collection Seals and Banishes.</strong> An accidentally sealed evolution or banished passive blocks the recipe until unsealed in Collection.</li>'
            '<li><strong>Check whether the weapon is a character morph.</strong> Cherry Bomb (Cavallo Lv80 + Chaos Rosalia) and Vergamena (Real Trio Lv80 + Chaos Jet) morph automatically without needing a chest.</li>'
            '</ol>',
        ),
        (
            'spellbinder',
            'Spellbinder unlock & Limit Break evolution resets',
            '<p>To unlock <strong>Spellbinder</strong>, raise <strong>Runetracer to Level 7</strong> in a single run (Pasqualina starts with Runetracer for a direct route). For <strong>Unholy Vespers</strong>, King Bible Lv8 + Spellbinder Lv1 is enough; for DLC recipes like Moonspell\'s Boo Roo Boolle, Spellbinder must reach its Level 5 cap.</p>'
            '<p><strong>Evolve before spending Limit Break levels:</strong> When Limit Break (Great Gospel relic) is enabled, evolving a weapon resets any bonus Limit Break levels accumulated on the base weapon and starts the evolved form at Level 1.</p>',
        ),
        (
            'advanced',
            'Unions, character morphs & Update 1.17 Biggus Discus recipes',
            '<p><strong>Weapon Unions</strong> consume two maxed weapons into one slot: <strong>Peachone + Ebony Wings → Vandalier</strong>, <strong>Phiera Der Tuphello + Eight The Sparrow + Tirajisú → Phieraggi</strong>, and <strong>Vento Sacro + Bloody Tear → Fuwalafuwaloo</strong>.</p>'
            '<p><strong>Update 1.17.127 (Biggus Discus)</strong> adds <strong>Mart-Hello Lv8 + Parm Aegis Lv3 → Hammer-Dah</strong>, <strong>Garneton Lv8 + Spinach Lv5 → Carnagon Heart</strong> (unlocking Cannone Ladonna), and Real Trio\'s Lv80 Chaos Jet morph (<strong>Vergamena → One Disserting Angel</strong>). Follow our <a href="/vampire-survivors/biggus-discus/#weapons">Biggus Discus 1.17 guide</a> for exact unlock routes.</p>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-weapons-cannon.webp',
                'Patch 1.17 Biggus Discus combat showcasing Garneton and Mart-Hello weapon upgrades in action',
            )
            + '<p>Continue to dedicated deep-dives: <a href="/vampire-survivors/crimson-shroud/">Crimson Shroud build &amp; 7/9/9 evolution</a> · <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor route</a> · <a href="/vampire-survivors/yellow-sign/">Yellow Sign &amp; Holy Forbidden</a> · <a href="/vampire-survivors/how-to-beat-death/">Red Death 30:00 guide</a> · <a href="/vampire-survivors/queen-sigma/">Queen Sigma &amp; Sole Solution</a> · <a href="/vampire-survivors/cherry-bomb-evolution/">Cherry Bomb Cavallo morph</a> · <a href="/vampire-survivors/ode-to-castlevania-evolutions/">all 60 Castlevania DLC evolutions</a>.</p>',
        ),
    ]

    evo_faqs = [
        (
            'Do passive items need to be max level to evolve base weapons?',
            'No for the original 15 base weapon evolutions—owning the matching passive at Level 1 is enough. However, Infinite Corridor, Crimson Shroud, Victory Sword (Sole Solution), EXTRA update weapons, and Update 1.17 Biggus Discus evolutions require max-level passives.'
        ),
        (
            'Why did my Level 8 weapon not evolve when I opened a chest?',
            'Either the chest dropped before the stage\'s evolution-eligible wave, the required passive needs max level (or is missing), another eligible weapon evolved first, or the evolution is sealed in your Collection menu.'
        ),
        (
            'How do I unlock the Grimoire to see weapon evolutions in-game?',
            'Walk west from spawn in Inlaid Library and collect the Grim Grimoire relic. In Patch 1.17, you can also click Open Grimoire directly on the level-up menu.'
        ),
        (
            'Does evolving a weapon keep its Limit Break bonus levels?',
            'No. Evolving resets extra Limit Break levels added to the base weapon, so evolve your weapons first before stacking Limit Break stats.'
        ),
    ]

    evo = entity_shell(
        route='/vampire-survivors/evolutions/',
        fmt='entry',
        eyebrow='VAMPIRE SURVIVORS · WEAPON EVOLUTIONS',
        title='Vampire Survivors Evolutions: Combos & Chest Checks',
        desc='Match starting weapons to their evolution passives, unlock Spellbinder, and check levels, unions and chest conditions when a recipe will not evolve.',
        h1='Vampire Survivors evolutions and weapon combos',
        answer=f'<p><strong>Complete the weapon\'s levels, hold its required passive, then open an evolution-capable chest.</strong> Some recipes also require the passive at maximum level. Start with the searchable {evo_total}-recipe core chart below, then use the chest and passive checks if the evolution does not appear.</p>',
        lead_block=evo_qbar,
        parts=evo_parts,
        faq_items=evo_faqs,
        og_img='/assets/vampire-survivors/evolution-chest-1280.webp',
        with_tools=True,
    )

    corridor_qbar = quick_bar(
        'Direct tool jumps for Infinite Corridor',
        [
            ('/vampire-survivors/crimson-shroud/', 'Pair: Crimson Shroud →', 'Laurel Lv7 + both Metaglios Lv9'),
            ('/vampire-survivors/yellow-sign/', 'Yellow Sign Route →', 'Moongolow -> Holy Forbidden guide'),
            ('/vampire-survivors/how-to-beat-death/', 'Beat 30:00 Red Death →', 'Full Reaper build & White Hand'),
            ('/vampire-survivors/evolutions/?q=Infinite+Corridor#chart', 'Check 7/9/9 Recipe →', 'Filter Clock Lancet & Crimson Shroud'),
            ('/vampire-survivors/arcanas/?q=Mad+Groove#all-cards', 'VIII — Mad Groove →', 'Pull both rings straight to you'),
        ],
    )

    corridor_parts = [
        (
            'requirements',
            'The complete 7 / 9 / 9 recipe',
            table(
                ['Component', 'Required level', 'What to check'],
                [
                    ('Clock Lancet', '7 / maximum', 'Unlock by collecting an Orologion pickup, then select it as a weapon (caps at Lv7, not Lv8).'),
                    ('Silver Ring', '9 / maximum', 'Revealed on stage maps once you own the Yellow Sign relic.'),
                    ('Gold Ring', '9 / maximum', 'Adds Curse as it levels, raising enemy HP and speed—build wave-clear damage first.'),
                    ('Evolution-capable chest', 'After all three are maxed', 'Must be an eligible chest drop for your stage; chests dropped too early stay non-evolving.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/frames/corridor-rings-evolution.webp',
                'Vampire Survivors pause map with red circles marking Silver Ring (north), Gold Ring (south), and Metaglio Left (west), alongside Metaglio Right to the east',
                eager=True,
            ),
        ),
        (
            'yellow-sign',
            'Unlock Yellow Sign first if rings do not appear',
            '<p>Your first hard gate is the <strong>Yellow Sign</strong> relic. Without it, Silver Ring and Gold Ring will not appear on regular stage maps:</p>'
            '<ol>'
            '<li><strong>Unlock Hyper Mode on 4 normal stages</strong> (defeat the 25:00 boss on Mad Forest, Inlaid Library, Dairy Plant, and Gallo Tower) to unlock <a href="/vampire-survivors/stages/?q=Moongolow#all-stages">Moongolow</a>.</li>'
            '<li><strong>Enter Moongolow with a standard non-secret character</strong> (look for the glowing blood-moon indicator on Stage Selection) and survive the 14:00 eclipse event to enter <strong>Holy Forbidden</strong>.</li>'
            '<li><strong>Run straight east through Holy Forbidden</strong> past the false wall to collect Yellow Sign permanently (see our full <a href="/vampire-survivors/yellow-sign/">Yellow Sign &amp; Holy Forbidden walkthrough</a> for the 20 eligible characters and 78-character spell).</li>'
            '<li><strong>Use VIII — Mad Groove to skip the walk.</strong> Once Yellow Sign is unlocked, starting with <a href="/vampire-survivors/arcanas/?q=Mad+Groove#all-cards">Arcana VIII — Mad Groove</a> pulls both rings and both Metaglios directly to your feet at 00:00 and every 2 minutes afterward.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/yellow-sign-moongolow-eclipse.webp',
                'Moongolow 14-minute Lunar Eclipse distortion before teleporting into Holy Forbidden for Yellow Sign',
            ),
        ),
        (
            'run',
            'Step-by-step run order to evolve Clock Lancet',
            '<ol>'
            '<li><strong>Pick a clean horizontal stage like Inlaid Library.</strong> Pair Clock Lancet with 2–3 reliable damaging weapons because Clock Lancet freezes enemies without dealing direct damage.</li>'
            '<li><strong>Fill your 6 normal passive slots first</strong> if you want extra passives, then walk to Silver Ring and Gold Ring (or pull them with Mad Groove) so the rings exceed your 6-slot passive cap.</li>'
            '<li><strong>Defeat the Atlantean ring guardians carefully.</strong> Each ring spawns a tough cloaked guardian; keep moving in circles while your main weapons melt them.</li>'
            '<li><strong>Max Clock Lancet to 7, Silver Ring to 9, and Gold Ring to 9.</strong> Double-check all three icons on the pause screen.</li>'
            '<li><strong>Open an evolution-capable chest.</strong> Infinite Corridor halves the HP of every enemy on screen every pulse—combining it with <a href="/vampire-survivors/crimson-shroud/">Crimson Shroud</a> lets you defeat <a href="/vampire-survivors/how-to-beat-death/">Red Death at 30:00</a>.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/crimson-shroud-atlantean.webp',
                'Engaging a hooded Atlantean ring guardian with directional arrows pointing toward Silver Ring, Gold Ring, and both Metaglios',
            ),
        ),
        (
            'diagnose',
            'Troubleshoot a missing Infinite Corridor evolution',
            table(
                ['What you see', 'Likely gate', 'Next action'],
                [
                    ('Neither ring appears on the map', 'Missing Yellow Sign or non-ring stage', 'Unlock Yellow Sign via Moongolow → Holy Forbidden (or check <a href="/vampire-survivors/codes/?q=Yellow+Sign#all-spells">the spell code</a>).'),
                    ('Both rings owned, chest skips evolution', 'Incomplete levels', 'Confirm Clock Lancet Lv7, Silver Ring Lv9, and Gold Ring Lv9 separately.'),
                    ('All levels complete, chest gave another weapon', 'Another ready evolution took priority', 'Keep the maxed set and open the next eligible chest drop.'),
                    ('Searched for True Infinite Corridor', 'Separate Ode to Castlevania Adventure stage', 'The weapon and the Castlevania Adventure stage are separate entries.'),
                ],
            )
            + '<p>Check <a href="/vampire-survivors/evolutions/#chests">general evolution chest checks</a> or move straight to the <a href="/vampire-survivors/how-to-beat-death/">30-minute Red Death kill guide</a>.</p>',
        ),
    ]

    corridor_faqs = [
        (
            'What levels do Clock Lancet, Silver Ring, and Gold Ring need for Infinite Corridor?',
            'Clock Lancet must be Level 7 (max) and both Silver Ring and Gold Ring must be Level 9 (max), followed by an evolution-capable treasure chest.'
        ),
        (
            'Can I pull Silver Ring and Gold Ring without walking across the map?',
            'Yes. Equip Arcana VIII — Mad Groove to pull all stage pickups, including both rings and both Metaglios, directly to your character every two minutes.'
        ),
        (
            'Why are Silver Ring and Gold Ring not showing up on my map?',
            'You must first unlock the Yellow Sign relic by completing the 14:00 Moongolow event and running east through Holy Forbidden (or casting its spell in Secrets).'
        ),
        (
            'Does Infinite Corridor alone beat Red Death at 30:00?',
            'Infinite Corridor halves Red Death\'s HP repeatedly, but pairing it with Crimson Shroud (Laurel Lv7 + Metaglio Left/Right Lv9) caps incoming hits at 10 damage so Red Death cannot one-shot you.'
        ),
    ]

    corridor = entity_shell(
        route='/vampire-survivors/infinite-corridor/',
        fmt='location',
        eyebrow='VAMPIRE SURVIVORS · WEAPON EVOLUTION ROUTE',
        title='Vampire Survivors Infinite Corridor: Rings & Evolution',
        desc='Get Infinite Corridor with Clock Lancet and both rings at the right levels. Follow the Yellow Sign prerequisites and diagnose a missing evolution.',
        h1='Infinite Corridor unlock and evolution route',
        answer='<p><strong>Max Clock Lancet to level 7 and both Silver Ring and Gold Ring to level 9, then open an evolution-capable chest.</strong> Yellow Sign reveals the ring pickups on regular stages. If a ring is missing or the chest gives another reward, follow the matching check below.</p>',
        lead_block=corridor_qbar,
        parts=corridor_parts,
        faq_items=corridor_faqs,
        og_img='/assets/vampire-survivors/frames/corridor-rings-evolution.webp',
        updated_label='1 January 2027',
    )

    collection_qbar = quick_bar(
        'Direct tool jumps for Collection 1.0',
        [
            ('/vampire-survivors/queen-sigma/', 'Queen Sigma Full Build →', 'Stats, 5 Arcanas & Victory Sword Lv12'),
            ('/vampire-survivors/arcanas/?q=Gemini#all-cards', 'I — Gemini Arcana →', 'Fill missing twin-weapon slots'),
            ('/vampire-survivors/evolutions/?type=Union#chart', 'Filter Weapon Unions →', 'Vandalier, Phieraggi & Fuwalafuwaloo'),
            ('/vampire-survivors/relics/?group=Base+Game+(1.0)#all-relics', 'Filter 13 Base 1.0 Relics →', 'Check missing base-game relics'),
            ('/vampire-survivors/codes/?q=allatonce#all-spells', 'Queen Sigma Spell Code →', 'Copy allatonce in Secrets'),
        ],
    )

    collection_parts = [
        (
            'scope',
            'Filter Collection by Version 1.0 first',
            '<p>Open <strong>Collection</strong> from the main menu and switch the sort toggle to <strong>By Version</strong>, then inspect the <strong>Version 1.0</strong> block. Completing an entry in the Unlocks menu only makes an item <em>available</em>—it does not fill the Collection tile until you actually pick up or evolve that item during a run.</p>'
            '<p>DLC expansions and free EXTRA updates do not expand Queen Sigma\'s Version 1.0 requirement. Focus strictly on any grayed-out or question-mark tiles inside the Version 1.0 group.</p>'
            + fig(
                '/assets/vampire-survivors/collection-1280.webp',
                'Vampire Survivors Collection menu displaying discovered base weapons, evolutions, passives, and relics',
                eager=True,
                width=1280,
                height=800,
            ),
        ),
        (
            'checklist',
            'Most common missing Collection 1.0 slots & exact fixes',
            table(
                ['Missing entry or symptom', 'What to do next', 'Why it stays hidden'],
                [
                    ('Unlocked weapon still shows as "?"', 'Acquire the weapon during a run (and evolve it if the evolved tile is blank).', 'Unlocking availability and discovering the item in-run are tracked separately.'),
                    ('5 unfamiliar twin weapon slots', 'Start a run with Arcana I — Gemini and pick up Peachone, Ebony Wings, Phiera Der Tuphello, Eight The Sparrow, and Gatti Amari.', 'Gemini spawns invisible-pool counterpart weapons that never appear in normal level-ups.'),
                    ('Greatest Jubilee or Candybox missing', 'Unlock them via Eudaimonia Machine / Unlocks, then select them during an actual run.', 'Candybox and Greatest Jubilee have low rarity and are easy to leave uncollected after unlocking.'),
                    ('Missing Tirajisú, Torrona\'s Box, or Bracelets', 'Check Krochi (20m), 6 evolutions in one run (Torrona\'s Box), and Gyorunton (Bracelet → Bi-Bracelet → Tri-Bracelet).', 'All three Bracelet stages count as separate Collection 1.0 entries.'),
                    ('Every Version 1.0 tile filled, Sigma still locked', 'Verify the 5 exempt items below, then start any run and immediately quit to menu.', 'Entering and leaving one run forces the Queen Sigma unlock check to refresh.'),
                ],
            ),
        ),
        (
            'gemini',
            'Fill all Gemini counterpart slots in one run',
            '<ol>'
            '<li>Select a comfortable stage like Inlaid Library and choose <strong>I — Gemini</strong> as your starting Arcana (<a href="/vampire-survivors/arcanas/?q=Gemini#all-cards">view I — Gemini details</a>).</li>'
            '<li>Pick up <strong>Peachone, Ebony Wings, Phiera Der Tuphello, Eight The Sparrow, and Gatti Amari</strong> (either in one run or split across two quick runs using Pugnala or Giovanna).</li>'
            '<li>Quit cleanly via the pause menu and recheck Collection 1.0—each parent weapon registers its twin counterpart tile immediately upon pickup.</li>'
            '</ol>',
        ),
        (
            'exceptions',
            'Five items exempt from Queen Sigma\'s Collection 1.0 check',
            '<p>You do <strong>not</strong> need these five base-game entries to unlock Queen Sigma:</p>'
            '<ul>'
            '<li><strong>Super Candybox II Turbo</strong></li>'
            '<li><strong>Victory Sword</strong> (unlocked by 100,000 kills as Queen Sigma)</li>'
            '<li><strong>Sole Solution</strong> (Victory Sword Lv12 + Torrona\'s Box Lv9 Gift)</li>'
            '<li><strong>Flames of Misspell</strong></li>'
            '<li><strong>Ashes of Muspell</strong></li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/queen-sigma-100k-build.webp',
                'Queen Sigma clearing a high-level wave with Victory Sword after completing Collection 1.0',
            )
            + '<p>Once unlocked, Queen Sigma costs <strong>0 Gold</strong> in Character Selection. Continue straight to our <a href="/vampire-survivors/queen-sigma/">Queen Sigma stats, Victory Sword 100k unlock &amp; 5-Arcana build guide</a>.</p>',
        ),
        (
            'next',
            'Plan your final cleanup run',
            '<p>Write down your remaining Version 1.0 gaps and combine overlapping tasks into a single run: use our <a href="/vampire-survivors/evolutions/">filterable 33-recipe evolutions chart</a> for missing unions/evolutions, <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor</a> for both rings, and <a href="/vampire-survivors/relics/?group=Base+Game+(1.0)#all-relics">Base 1.0 Relics</a> for missing permanent relics.</p>',
        ),
    ]

    collection_faqs = [
        (
            'Do DLC items count toward Collection 1.0 for Queen Sigma?',
            'No. Only the base Version 1.0 entries count for Queen Sigma. Switch Collection to "By Version" and ignore DLC and EXTRA update sections.'
        ),
        (
            'Which items are excluded from Queen Sigma\'s Collection 1.0 requirement?',
            'Five items are exempt: Super Candybox II Turbo, Victory Sword, Sole Solution, Flames of Misspell, and Ashes of Muspell.'
        ),
        (
            'How do I unlock the missing counterpart weapons in Collection 1.0?',
            'Equip Arcana I — Gemini and pick up Peachone, Ebony Wings, Phiera Der Tuphello, Eight The Sparrow, and Gatti Amari during a run so their twin weapons register.'
        ),
        (
            'Why is Queen Sigma still locked even when Collection 1.0 looks complete?',
            'Start any stage run and quit back to the main menu to force the unlock check. If she still stays locked, double-check Bi-Bracelet, Tri-Bracelet, Candybox, Greatest Jubilee, and Gemini counterparts.'
        ),
    ]

    collection = entity_shell(
        route='/vampire-survivors/collection-1-0/',
        fmt='entry',
        eyebrow='VAMPIRE SURVIVORS · COLLECTION 1.0 CHECKLIST',
        title='Vampire Survivors Collection 1.0: Queen Sigma Checklist',
        desc='Complete Collection 1.0 for Queen Sigma. Check Gemini counterparts, acquired items and the exception list before planning your next unlock run.',
        h1='Collection 1.0 and missing Queen Sigma entries',
        answer='<p><strong>Queen Sigma needs the required Collection 1.0 entries acquired in-run, including Gemini counterpart weapons and all three Bracelet forms.</strong> Filter Collection by Version 1.0, check the five exempt items below, and enter/quit one run if she stays locked after the final tile fills.</p>',
        lead_block=collection_qbar,
        parts=collection_parts,
        faq_items=collection_faqs,
        og_img='/assets/vampire-survivors/collection-1280.webp',
    )

    return [
        ('/vampire-survivors/evolutions/', evo),
        ('/vampire-survivors/infinite-corridor/', corridor),
        ('/vampire-survivors/collection-1-0/', collection),
    ]
