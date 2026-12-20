"""New PokéSurvivor guide pages added in the 2026-12-05 /buquan batch (SOP 05A / 08).

All game mechanics, move evolutions, held items, powers, shinies, run events, weather,
type multipliers, mastery milestones and upgrades are built from versioned JSON files in
data/ (sourced from pokesurvivor.com on 2026-12-05). Keep this module free of _private
dependencies so CI and scheduled rule sync rebuilds remain deterministic.
"""
from html import escape
import json
from pathlib import Path
from poke_survivor_rules import load as load_rules, fill, money
from poke_survivor_v320 import fig, tbl, ol, ul, a, GAME

ROOT = Path(__file__).resolve().parents[1]
ICONS = '/assets/poke-survivor/icons/'
UPDATED = 'December 5, 2026'


def _icon_label(icon, label):
    if not icon:
        return f'<strong>{escape(label)}</strong>'
    return (f'<span class="ps-item-cell"><img class="ps-inline-icon" src="{ICONS}{icon}" '
            f'width="24" height="24" decoding="async" alt="">{escape(label)}</span>')


def _moves_table_html():
    data = json.loads((ROOT / 'data/poke-survivor-moves.json').read_text(encoding='utf-8'))
    moves = data['moves']
    types = sorted({m['type'] for m in moves})
    cats = sorted({m['category'] for m in moves})
    type_opts = ''.join(f'<option value="{escape(t)}">{escape(t)}</option>' for t in types)
    cat_opts = ''.join(f'<option value="{escape(c)}">{escape(c)}</option>' for c in cats)
    rows = []
    for m in moves:
        evo = m['evolution']
        search = f"{m['name']} {m['type']} {m['category']} {m['pattern']} {m['desc']} {evo}".lower()
        rows.append(
            f'<tr data-type="{escape(m["type"], quote=True)}" data-cat="{escape(m["category"], quote=True)}" '
            f'data-evo="{"1" if evo else "0"}" data-search="{escape(search, quote=True)}">'
            f'<td><strong>{escape(m["name"])}</strong></td>'
            f'<td>{escape(m["type"])}</td>'
            f'<td>{escape(m["category"])}</td>'
            f'<td>{escape(m["pattern"])}</td>'
            f'<td>{escape(m["desc"])}</td>'
            f'<td>{escape(evo) if evo else "—"}</td></tr>'
        )
    controls = (
        '<div class="ps-filter-bar" role="search" aria-label="Filter PokéSurvivor moves">'
        '<input id="ps-move-q" type="search" placeholder="Search move, effect or stat card…" aria-label="Search moves">'
        f'<select id="ps-move-type" aria-label="Filter by type"><option value="">All 18 types</option>{type_opts}</select>'
        f'<select id="ps-move-cat" aria-label="Filter by category"><option value="">All categories</option>{cat_opts}</select>'
        '<label class="ps-check"><input id="ps-move-evo" type="checkbox"> Evolvable only (349)</label>'
        '</div>'
        f'<p class="ps-filter-count" id="ps-move-count">Showing {len(moves)} of {len(moves)} moves</p>'
    )
    table = (
        '<div class="table-wrap"><table id="ps-moves-table"><thead><tr>'
        '<th scope="col">Move</th><th scope="col">Type</th><th scope="col">Category</th>'
        '<th scope="col">Pattern</th><th scope="col">Effect</th><th scope="col">Evolution (Lv 5 + stat card)</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
    )
    return controls + table + '<script defer src="/assets/poke-survivor/moves.js"></script>'


def _items_tables():
    data = json.loads((ROOT / 'data/poke-survivor-items.json').read_text(encoding='utf-8'))
    held_rows = [[_icon_label(x['icon'], x['name']), escape(x['effect'])] for x in data['held']]
    single_rows = [[f'<strong>{escape(x["name"])}</strong>', escape(x['effect'])] for x in data['single_use']]
    orb_rows = [[f'<strong>{escape(x["name"])}</strong>', escape(x['effect'])] for x in data['orbs']]
    return (
        tbl(['Held item', 'Effect'], held_rows),
        tbl(['Single-use item', 'Effect'], single_rows),
        tbl(['Mystery Dungeon orb', 'Effect (keys 5–8)'], orb_rows),
    )


def _upgrades_full_table():
    r = load_rules()
    rows = []
    for name, info in r['upgrades'].items():
        price = money(info['first']) if info['first'] == info['last'] else f"{money(info['first'])} → {money(info['last'])}"
        rows.append([f'<strong>{escape(name)}</strong>', escape(info['effect']), str(info['max']), price, money(info['total'])])
    return tbl(['Upgrade', 'Effect per level', 'Max', 'Price per level', 'Total cost'], rows)


def extra_pages():
    r = load_rules()
    held_tbl, single_tbl, orb_tbl = _items_tables()
    pages = [
        # 1. Gift Codes & Advent Calendar (08 F1 codes)
        dict(
            slug='codes/',
            format='codes',
            updated='December 20, 2026',
            title='PokéSurvivor Codes (December 2026) – Active Gift Codes & How to Redeem',
            desc='Active PokéSurvivor gift codes for coins, gacha tickets and TMs, how to redeem them in Settings → Codes, December Advent calendar gifts and why codes expire.',
            h1='PokéSurvivor codes: gift codes and Advent calendar',
            answer=(
                'Redeem PokéSurvivor gift codes inside the game under Settings → Codes (online account required; each code works once per account), '
                'or open the Communities menu button (added 18 December 2026) to redeem weekly creator Codes of the week with one tap. '
                'Three public codes were listed in early December 2026 for coins, gacha tickets and TMs, and every Saturday (Spain time) Code Saturdays drops two new codes per 100 new YouTube subscribers — one on Discord and one on the in-game forum (10,000 coins and 20 ×10 tickets each).'
            ),
            lead='<h2>Active PokéSurvivor codes (December 2026)</h2>' + tbl(['Code', 'Listed reward', 'Status (5 Dec 2026)'], [
                ['<code class="ps-code">MORE-COINS</code>', '150,000 PokéCoins', 'Listed · claim limit may apply'],
                ['<code class="ps-code">ERLEV-MK4AY</code>', '150 tickets + 30 ×10 tickets', 'Listed · claim limit may apply'],
                ['<code class="ps-code">C7RJA-P327T</code>', '5 Hex, 5 Shadow Balls, 10 Empty TMs', 'Listed · claim limit may apply'],
            ]) + '<p>Since 4 December 2026, gift codes can grant random prizes such as a shiny Pokémon you do not yet own, and since 5 December 2026 they can also grant random TMs. Rewards go straight to your cloud save. Gifts sent directly by the team now open a reward window automatically, including any boxes. You do not need a code for those gifts.</p>',
            parts=[
                ('redeem', 'How to redeem a code in PokéSurvivor',
                 ol([
                     f'Open {GAME} in your browser and sign in to your account (guest accounts cannot redeem codes).',
                     'Press the <strong>Settings</strong> gear icon in the top-right corner.',
                     'Open the <strong>Codes</strong> tab.',
                     'Type or paste the code exactly with its hyphen and press <strong>Redeem</strong>.',
                 ]) + fig('account')),
                ('where', 'Where new codes come from (and why they expire)',
                 ul([
                     '<strong>Creator communities &amp; Codes of the week (added 18 December 2026):</strong> open the new <strong>Communities</strong> button in the main menu to join up to <strong>3</strong> creator communities by creator code or name search (up to 10 community joins per week, resetting Monday; leaving is free). Creators release a weekly gift code for their community that you can redeem directly from the same window with one tap. Staying active in communities also sends Monday mailbox rewards: coins for playing 1 hour each week (per community) and joining their tournaments, streak rare boxes, the red frame with your creator’s code and picture, community goal boxes and occasional −20% off your next skin. Creators themselves can tap “Go to your creator page” at the top of Communities to open their dashboard at <code>pokesurvivor.com/creators</code> with the same account. Note that since <strong>19 December 2026</strong>, Tier 3 Creator tournaments can also be locked with a separate join code given out on the creator’s stream—enter that code when joining the tournament inside Communities rather than in Settings → Codes.',
                     '<strong>Code Saturdays (rewards changed December 12):</strong> On Saturdays (Spain time), for every 100 new subscribers on the creator’s YouTube channel, one code is posted on Discord and another on the in-game forum — each giving <strong>10,000 PokéCoins and 20 ×10 tickets</strong> (milestones hit overnight are posted when the creator wakes up).',
                     '<strong>Mailbox in Settings (added December 13):</strong> Direct gifts from the game team (prizes, compensations and messages) now arrive in <strong>Settings → Mailbox</strong> rather than needing a manual code. A red dot appears on Settings whenever something is waiting; claim it whenever you want, and claimed items remain visible for 30 days.',
                     '<strong>Party Psyduck (20k subscribers):</strong> Since 15 December 2026, the 20,000-subscriber Psyduck skin is granted automatically when you enter the menu if you do not already own it (no manual claim or code needed). Check the Wardrobe skin collection to view all owned and missing skins and where each one comes from. The next skin milestone is 30,000.',
                     '<strong>Live streams (added 9 December 2026):</strong> when the creator is live, a sign appears under the red “LIVE” button noting that gift codes are given out on stream.',
                     '<strong>YouTube videos &amp; official Discord:</strong> outside Saturdays and streams, the creator drops codes in YouTube videos and in the Discord linked from the top bar of pokesurvivor.com.',
                     '<strong>Strict claim caps:</strong> many gift codes stop working after 350–500 global redemptions, so a code can fail even on the same day it was posted.',
                     '<strong>One claim per account:</strong> redeeming the same code twice returns an error; check your ticket or coin balance if you are unsure whether it went through.',
                 ])),
                ('advent', 'December Advent calendar (1–24 December)',
                 '<p>From 1 to 24 December, open your daily Delibird box with an online account (since 15 December 2026 it no longer pops up automatically on launch; since <strong>18 December 2026</strong>, the Advent calendar moved to the <strong>gift icon in the top bar next to What’s new</strong>, where it wiggles and shows a red dot when a box is ready, making room for Communities in the menu). Boxes reward tickets, coins, Ice-type Pokémon, the Glacial Frame (epic boxes) and six Christmas skins.</p>'
                 + tbl(['Date', 'Box tier', 'Key rule'], [
                     ['1–2 December', 'Standard / catch-up', 'Remain openable on any day if you started late'],
                     ['3–14, 16–20, 22–23 Dec', 'Daily box', 'Must be opened on its own date or it freezes'],
                     ['15, 21 &amp; 24 December', 'Legendary box', 'Guaranteed shiny Ice-type Pokémon and a Christmas skin (duplicate protection applies)'],
                 ]) + '<p>If the calendar only shows day numbers with missing boxes, reload pokesurvivor.com or pause ad-blocking extensions on the site. See ' + a('troubleshooting/', 'loading and calendar fixes') + '.</p>'),
                ('doofcraft', 'PokéSurvivor Doofcraft codes and wrong sites',
                 '<p>Settings → Codes only works on the official game at pokesurvivor.com. Other addresses such as pokesurvivor.doofcraft.com or third-party mirrors are separate sites and do not share accounts or official code redemptions. See ' + a('about/#which-game', 'how to tell the official game apart') + ' and ' + a('gacha/', 'all other ways to earn gacha tickets') + '.</p>'),
            ],
            sources=[],
            related=[('gacha/', 'Tickets and gacha pulls'), ('shinies/', 'Shinies odds and farming'), ('save-and-sync/', 'Account and save checks')],
            image='game/account.webp',
        ),

        # 2. Moves & Evolutions Database (08 F4 database)
        dict(
            slug='moves/',
            format='database',
            updated='December 13, 2026',
            title='PokéSurvivor Moves List: All 442 Moves & 349 Evolutions',
            desc='Searchable database of all 442 PokéSurvivor moves with type, damage or support category, attack pattern, effect and all 349 golden evolution recipes.',
            h1='PokéSurvivor moves: all 442 moves and evolutions',
            answer=(
                'PokéSurvivor has 442 moves across all 18 types, and 349 of them evolve into a stronger “+” version. '
                'To evolve a move, level it to 5 and pick its matching passive stat card (Power, Vigor, Reflexes, Sprint, Armor, Magnet, Synthesis or Learning) so the golden evolution card appears.'
            ),
            lead='<h2>Search all 442 moves and 349 evolutions</h2><p>Data: pokesurvivor.com moves list (442 moves, 349 evolvable, checked 15 December 2026). Filter by name, type, Physical, Special or Support category or evolvable status below.</p>' + _moves_table_html(),
            parts=[
                ('december-update', 'Card or TM?', '<p>Check how your partner learns the move. Level-up and egg moves appear on cards. For a tutor or TM move, check Kecleon’s catalog of 247 TMs.</p><p><strong>Missing from today’s stock?</strong> Buy any TM you want from the current selection first. For 50,000 coins, Kecleon replaces the selection with eight other TMs for your account only. Three swaps cost 150,000 coins and exhaust the daily limit. A swap does not guarantee the move you want. A dash in the evolution column means there is no golden recipe. Search “with Sprint” to see recipes that share a card.</p>'),
                ('rules', 'How move evolutions work',
                 ul([
                     '<strong>Step 1 – Match your partner’s strong side:</strong> physical partners deal 100% with Physical moves and reduced damage with Special moves (and vice versa). See ' + a('builds/', 'physical and special builds') + '.',
                     '<strong>Step 2 – Reach level 5:</strong> upgrade your main damaging move to level 5 before chasing extra utility buffs.',
                     '<strong>Step 3 – Pick the matching stat card:</strong> once the move is level 5 and you hold the required upgrade (such as Vigor, Power, Reflexes, Sprint or Armor), a golden evolution card enters the level-up pool.',
                     '<strong>Legendary signature moves:</strong> since 19 November 2026, signature moves such as Psystrike, Aeroblast, Sacred Fire, Judgment and Roar of Time also evolve with their “+” card.',
                 ]) + fig('levelup-physical')),
                ('slots', 'Best stat cards to pair with your moves',
                 tbl(['Stat card', 'What it evolves', 'When to take it'], [
                     ['Power', 'Body Slam, Hyper Beam, Slash', 'Core pick on physical partners'],
                     ['Reflexes', 'Hyper Voice, Judgment, Flamethrower', 'Core pick on special partners; also cuts cooldowns'],
                     ['Vigor', 'Tackle, Flare Blitz, Double-Edge', 'Great when you want extra HP plus 360° melee coverage'],
                     ['Magnet', 'Psychic, Hidden Power, Focus Blast', 'Check before spending a reroll on Power'],
                     ['Synthesis', 'Uproar', 'Look for this card when building around Uproar'],
                     ['Learning', 'Stored Power', 'Only Stored Power requires this card'],
                     ['Sprint', 'Quick Attack, Surf, Flame Charge, Extreme Speed', 'High value before Judgment of Arceus'],
                     ['Armor', 'Substitute, Dive, Counter', 'Take after your first two damage moves are set'],
                 ]) + '<p>Pair two evolved moves on your strong side with ' + a('rifts/', 'rift bonds') + ' so both fire from a single slot, then add ' + a('items/', 'held items') + ' that fit your attack pattern.</p>'
                    '<p><strong>December 13 balance &amp; damage tracking:</strong> <em>Wildbolt Storm</em> now fires up to 9 bolts (was 10), and <em>Thunderbolt</em> and <em>Hex</em> deal 15% less damage. The pause menu and end-of-run summary now show a <strong>“To Arceus”</strong> column with each move’s real damage dealt to Arceus (including broken moves), and F3 / pause totals exclude overkill.</p>'
                    '<p><strong>December 14 buff nerf:</strong> the damage buffs now add less. With full stacks, <em>Nasty Plot</em> and <em>Swords Dance</em> give ×1.42 at level 1 (was ×1.65), ×1.70 from level 3 (was ×2.09) and ×2.14 at max level (was ×2.78). <em>Dragon Dance</em> was cut by the same proportion (×1.35, ×1.59 and ×1.97; was ×1.55, ×1.92 and ×2.51) and still charges faster than Swords Dance. <em>Wildbolt Storm</em> had been dealing about 20 times a Thunder bolt (about 40 times evolved); each bolt now hits like Thunder with a slightly bigger radius, and the evolved move no longer adds bolts (9 at most).</p>'),
            ],
            sources=[],
            related=[('builds/', 'Physical, special and bond builds'), ('items/', 'All 24 held items and orbs'), ('rifts/', 'Rifts and bonds')],
            image='game/levelup-physical.webp',
        ),

        # 3. Held Items, Berries, Mochis & Orbs (08 F4 database)
        dict(
            slug='items/',
            format='database',
            updated='December 17, 2026',
            title='PokéSurvivor Items Guide: All 24 Held Items, Berries & Orbs',
            desc='Complete list of all 24 PokéSurvivor held items, 8 single-use berries and mochis, and 6 Mystery Dungeon orbs, plus the best items for damage, coins, shinies and Arceus.',
            h1='PokéSurvivor items: all 24 held items, berries and orbs',
            answer=(
                'PokéSurvivor has 24 held items, 8 single-use rewards and 6 Mystery Dungeon orbs. '
                'Calendar bosses and rift legendaries always drop a held item; you carry 1 by default, 2 with Second item ([[up:Second item]]) and 3 with Third item ([[up:Third item]]).'
            ),
            lead='<h2>Best held items by goal</h2>' + tbl(['Goal', 'Best held items to carry', 'Why'], [
                ['Maximum damage', _icon_label('choiceband.svg', 'Choice Band') + ' · ' + _icon_label('lifeorb.svg', 'Life Orb') + ' · ' + _icon_label('loadeddice.svg', 'Loaded Dice'), '+40% damage (locks active move), +30% damage, or +1 projectile on multi-hit moves'],
                ['Arceus survival', _icon_label('leftovers.svg', 'Leftovers') + ' · ' + _icon_label('choicescarf.svg', 'Choice Scarf') + ' · ' + _icon_label('superpads.svg', 'Super Pads'), '1.5% HP/s regen, +35% speed to outrun Arceus, −30% ground-warning damage (Focus Sash does not work on Arceus)'],
                ['Farming PokéCoins &amp; XP', _icon_label('amuletcoin.svg', 'Amulet Coin') + ' · ' + _icon_label('luckincense.svg', 'Luck Incense') + ' · ' + _icon_label('luckyegg.svg', 'Lucky Egg'), '+50% / +60% coins and +30% XP; coin and XP items still pay out even if Arceus breaks them'],
                ['Hunting wild shinies', _icon_label('rareincense.svg', 'Rare Incense') + ' · ' + _icon_label('radargoggles.svg', 'Radar Goggles'), 'Doubles wild shiny rate (host carries in co-op) and shows nearby shinies on the minimap'],
            ]),
            parts=[
                ('december-update', 'Shop quantities, healing scaling and Chase items', '<p>Choose up to 99 per purchase if your Bag has room. In Christmas Chase you can keep the same starting item across attempts; the December 12 fix returned starting items spent on retries and other items lost after finishing the chase. Since <strong>16 December 2026</strong>, <strong>Leftovers</strong> (along with the HP-regenerating abilities <strong>Regenerator</strong>, <strong>Natural Cure</strong> and <strong>Healer</strong>) scales with your <strong>current max HP</strong> — including max HP gained during the run from upgrades such as Vigor or Health Mochi — rather than staying fixed to starting HP. Picking up an Exp. Candy at the same time as a big chest now awards both levels.</p>'),
                ('held', 'All 24 held items',
                 '<p>Held items last for the whole run. With the <strong>Starting item</strong> upgrade ([[up:Starting item]]), you can begin a run with an item bought in the Kecleon Shop for 500 coins (experience items are excluded).</p>'
                 + held_tbl),
                ('single', 'Single-use items (berries, mochis and Exp. Candy)',
                 '<p>Single-use rewards take no held-item slot. Exp. Candy and Mochis apply immediately when picked up; you can hold one of each Berry and it triggers automatically when needed.</p>'
                 + single_tbl),
                ('orbs', 'Mystery Dungeon orbs (keys 5–8)',
                 '<p>Carry up to 4 orbs at once and activate them with keys 5–8 (or tap on mobile, X on a controller). Orbs last only for the current run.</p>'
                 + orb_tbl + fig('upgrades')),
                ('slots', 'Item slots and Arceus break rules',
                 ul([
                     '<strong>Swapping when full:</strong> picking up a new held item when your slots are full lets you choose which existing item to replace.',
                     '<strong>Arceus breaks items:</strong> during the ' + a('arceus-judgment/', 'Judgment of Arceus') + ', one held item breaks at [[brk]] minutes (and at 8 if you carry a fourth).',
                     '<strong>Economy items still count:</strong> Amulet Coin, Exp. Charm and Luck Incense still apply their end-of-run bonus even if Arceus breaks them.',
                     '<strong>Focus Sash limit:</strong> Focus Sash saves you every 60 seconds during the main run, but Arceus ignores Focus Sash, Protect and Sturdy.',
                 ])),
            ],
            sources=[],
            related=[('builds/', 'Builds: physical, special and bonds'), ('arceus-judgment/', 'Judgment of Arceus'), ('shinies/', 'Shinies odds and Rare Incense')],
            image='game/upgrades.webp',
        ),

        # 4. Powers & Pokémon Forms (Mega, Dynamax, Z-Ring, Terastal)
        dict(
            slug='powers/',
            format='other',
            updated='December 12, 2026',
            title='PokéSurvivor Powers: Mega Evolution, Dynamax, Z-Moves & Terastal',
            desc='How to unlock and choose Mega Evolution, Dynamax, Gigantamax, Z-Power Ring and Terastal after beating Eternatus at minute 20, plus all four Pokémon form types.',
            h1='PokéSurvivor powers: Mega Evolution, Dynamax, Z-Moves and Terastal',
            answer=(
                'Beat Eternamax Eternatus at minute [[et]] to pick one power for the rest of the run: Mega Evolution (or Fusion/Primal), Dynamax/Gigantamax, Z-Power Ring or Terastal. '
                'Activate it with F on keyboard, B/X on controller or the round button on mobile; it lasts 12–40 seconds and recharges automatically.'
            ),
            lead='<h2>All four powers compared</h2>' + tbl(['Power', 'Duration', 'Recharge', 'Best use'], [
                [_icon_label('pmega.svg', 'Mega Evolution / Fusion'), '40 s', '90 s', 'Longest uptime; grants Mega types, stats and ability (85 Pokémon have a Mega)'],
                [_icon_label('pdyna.svg', 'Dynamax / Gigantamax'), '12 s', '80 s', 'Emergency survival and burst: double HP and +40% damage while giant'],
                [_icon_label('pzring.svg', 'Z-Power Ring'), '15 s + Z-Move', '60 s', 'Shortest cooldown; rolling Z hits followed by a full-screen Z-Move nuke'],
                [_icon_label('ptera.svg', 'Terastal'), '30 s', '75 s', 'Pick any type to boost matching moves (or Stellar for ×1.3 on all moves)'],
            ]),
            parts=[
                ('december-update', 'Choosing a power in Christmas Chase', '<p>Use the earlier rifts to fuse moves. The last rift into the North Pole Workshop offers Mega, Z-Move, Terastal or Dynamax/Gigantamax before the three-phase Santa Snorlax fight. You do not need to wait for the normal run clock here.</p>'),
                ('unlock', 'How to get a power in a run',
                 ol([
                     'Survive to minute [[et]] and enter the Top of the Tower arena to fight <strong>Eternamax Eternatus</strong>.',
                     'Defeat Eternatus (falling against it grants no power; in co-op, teammates can revive each other and everyone picks their own power on a win).',
                     'Pick 1 of the 3 or 4 power cards offered: Mega Evolution (only if your partner has a Mega, Primal or Fusion form), Gigantamax (or Dynamax), Z-Power Ring and Terastal.',
                     'Watch the power bar under your HP: once it glows, press <strong>F</strong> (or tap the button on mobile) to trigger it.',
                 ]) + '<p>You keep one power per run; it cannot be swapped mid-run or carried into the next run.</p>' + fig('run-hud')),
                ('compare', 'Which power to pick before Judgment of Arceus',
                 ul([
                     '<strong>Pick Mega Evolution / Primal / Fusion</strong> if your partner has one and matches your build category: 40 seconds of upgraded stats and weather abilities (such as Mega Charizard Y sun, Primal Kyogre rain or Primal Groudon sun) carries hard into minute 30. Partners with two Megas (Charizard X/Y, Mewtwo X/Y) choose one when picking the card.',
                     '<strong>Pick Terastal</strong> when your partner has no Mega and all your bonded moves share one type, or choose <strong>Stellar</strong> for a flat ×1.3 boost to every move without changing your defensive typing.',
                     '<strong>Pick Z-Power Ring</strong> for frequent horde clears and rift/boss bursts thanks to its 60-second cooldown.',
                     '<strong>Pick Dynamax / Gigantamax</strong> when you need an emergency double-HP shield plus +40% damage during dangerous waves or early Arceus phases.',
                 ]) + '<p>Since 23 November 2026, having Terastal or Mega active no longer pulls off-type moves into your level-up or Move Deleter pool.</p>'),
                ('forms', 'The four types of Pokémon forms',
                 tbl(['Form category', 'Examples', 'How it works'], [
                     ['Regional forms (57)', 'Alolan Vulpix, Galarian Meowth, Hisuian Growlithe', 'Separate Pokémon pulled from the gacha with their own types and stats'],
                     ['Type &amp; stat changes', 'Deoxys, Rotom, Arceus, Shaymin, Hoopa, Oricorio', 'After the 3rd rift (minute 12), choose a form once for the rest of the run'],
                     ['Battle forms', 'Aegislash, Wishiwashi, Darmanitan, Mimikyu, Eiscue, Palafin', 'Switch automatically during combat based on battle conditions'],
                     ['Cosmetic forms', 'Unown letters, Vivillon patterns, Alcremie, female forms', 'Free in the Dressing Room; change appearance only'],
                 ]) + '<p>Plan your minute-20 power together with ' + a('arceus-judgment/', 'Judgment of Arceus survival rules') + ' and ' + a('builds/', 'physical/special builds') + '.</p>'),
            ],
            sources=[],
            related=[('arceus-judgment/', 'Judgment of Arceus'), ('builds/', 'Builds: physical, special and bonds'), ('items/', 'Held items and orbs')],
            image='game/run-hud.webp',
        ),

        # 5. Shinies Odds & Farming
        dict(
            slug='shinies/',
            format='other',
            updated='December 12, 2026',
            title='PokéSurvivor Shinies: Odds (1/4096 & 1/100) and How to Get Them',
            desc='Every way to get Shiny Pokémon in PokéSurvivor: 1/4096 wild spawns, Rare Incense double odds, 1/100 gacha pulls, duplicate triple coins, December Advent boxes and gift codes.',
            h1='PokéSurvivor shinies: odds and fastest ways to get them',
            answer=(
                'Almost all 1,025 playable Pokémon in PokéSurvivor have shiny sprites. '
                'Gacha pulls have the highest baseline rate at 1 in 100 (1%), while wild spawns are 1 in 4,096 (doubled to 1 in 2,048 with Rare Incense). '
                'Defeating a wild shiny unlocks it permanently; duplicate gacha shinies pay triple PokéCoins.'
            ),
            lead='<h2>Every way to get shiny Pokémon</h2>' + tbl(['Source', 'Shiny rate', 'Key rule'], [
                ['Gacha pulls', '1 in 100 (1%)', 'Fastest steady method; duplicate shinies give 3× PokéCoins'],
                ['Wild spawns (default)', '1 in 4,096', 'Sparkles with an alert; defeat it before it leaves to unlock it'],
                ['Wild spawns + ' + _icon_label('rareincense.svg', 'Rare Incense'), '1 in 2,048 (2×)', 'In co-op, the host must carry Rare Incense for the group'],
                ['Advent calendar (15, 21 &amp; 24 Dec)', 'Guaranteed Ice-type shiny', 'Online account required; open each legendary box on its date'],
                ['Gift codes (Settings → Codes)', 'Event / random drops', 'Since 4 December 2026, codes can grant an unowned shiny'],
            ]),
            parts=[
                ('december-update', 'Ice shiny hunting through January 6', '<p>Frozen Christmas triples shiny odds for its pool of 56 Ice Pokémon. This bonus applies to that banner. In normal runs the holiday increases Ice encounters. Dark Crystal Gardevoir and Crystal Gothitelle also gained shiny skin variants.</p>'),
                ('farming', 'Fastest shiny farming setup',
                 ol([
                     '<strong>Stack tickets first:</strong> run Hard (×1.5) or Nightmare (×2) when you can clear rifts cleanly, beat every calendar boss (1 in 3 drops a ×10 ticket) and finish the weekly challenge.',
                     '<strong>Pull in ×10 batches:</strong> every 100 tickets gives 100 rolls at 1% shiny odds plus Epic guarantees and progress toward the 70-pull regional Legendary pity. See ' + a('gacha/', 'gacha ticket costs and pity') + '.',
                     '<strong>Carry Rare Incense + Radar Goggles:</strong> if you farm wild spawns in long runs, buy Rare Incense as your starting item (500 coins in the Kecleon Shop with Starting item unlocked) and pair it with Radar Goggles so wild shinies appear on your minimap.',
                     '<strong>Claim December &amp; code drops:</strong> check ' + a('codes/', 'PokéSurvivor gift codes') + ' and open the 15, 21 and 24 December Advent calendar legendary boxes.',
                 ]) + fig('gacha')),
                ('equip', 'How to play with a shiny Pokémon',
                 ul([
                     'Once you unlock a Pokémon’s shiny form (from the wild, gacha, Advent calendar or a gift code), select that Pokémon in your collection and toggle its shiny look before starting a run.',
                     'Wild shinies only join your collection if you defeat them; if you lose the run right after killing one, log in with an account so your progress is saved.',
                     'In co-op, Rare Incense checks whether the <strong>host</strong> is carrying it, so let the player holding Rare Incense host the room. See ' + a('multiplayer/', 'co-op room rules') + '.',
                 ])),
            ],
            sources=[],
            related=[('gacha/', 'Tickets and gacha pulls'), ('codes/', 'Gift codes and Advent calendar'), ('items/', 'Held items (Rare Incense & Radar Goggles)')],
            image='game/gacha.webp',
        ),

        # 6. Run Events, Weather, Map Objects & Type Chart
        dict(
            slug='events/',
            format='other',
            updated='December 20, 2026',
            title='PokéSurvivor Events, Weather, Map Objects & Type Chart',
            desc='Every PokéSurvivor run event (every 4–5 minutes), Hungry Munchlax, Coin Thieves, Team Rocket Casino, all 5 weather multipliers, map objects and the softened type chart.',
            h1='PokéSurvivor run events, weather and type chart',
            answer=(
                'A run event triggers between minutes 4 and 5 and then every 4–5 minutes after the previous one ends, never repeating twice in a row. '
                'Weather rolls from minute 3 for 55–75 seconds, and PokéSurvivor uses a softened type chart: ×1.6 super effective, ×0.6 not very effective and ×0.3 for classic immunities (dual types cap at ×2.4).'
            ),
            lead='<h2>Run events at a glance</h2>' + tbl(['Run event', 'Timing &amp; goal', 'Reward'], [
                [_icon_label('flag.svg', 'Type horde'), '30 s · every enemy shares one type', 'Fast XP and kills if you carry a super-effective move'],
                [_icon_label('star.svg', 'Golden hour'), '30 s · enemies turn golden', 'Double experience and occasional PokéCoins'],
                ['Lost Pokémon', 'Touch and escort to the green mark within 2 min without hits', 'Heals 50% HP, +60 coins, +1 ticket, and 1 in 5 chance to join your collection'],
                [_icon_label('leftovers.svg', 'Hungry Munchlax'), 'Walk over bushes to bring 3 matching berries (2 bushes hide Combee)', 'A held item for every player plus an Exp. Candy'],
                [_icon_label('coin.svg', 'Coin thieves'), 'Up to 2 per run (first at 2–4 min); 15 s chase', 'Meowth drops 100 coins; 1 in 4 is Gholdengo with a ×10 ticket'],
                [_icon_label('dice.svg', 'Team Rocket Casino'), 'Solo only · 1 in 3 runs reaching Arceus (clock pauses; auto-exits after 3 min in Creator tournaments)', 'Slots jackpot unlocks the exclusive Team Rocket trail; keep winnings when leaving'],
            ]),
            parts=[
                ('december-update', 'Christmas Chase, Creator tournaments &amp; candy canes', '<p>Select Christmas Chase in the menu. Keep Santa Snorlax in sight but leave room to dodge his swipe and rolling gifts. Break his sack and follow him through each rift to fuse a move. Choose your power at the final rift. Your first win unlocks the Great Sleigh Frame and Sleigh Tracks. Endless continues with your remaining lives. Since <strong>16 December 2026</strong>, if a Chase run is cut off (logout, page reload or connection drop), any candy canes you earned are paid when you return to the menu, and Carbink shields or enemy heals no longer affect Santa Snorlax.</p><p><strong>Creator tournaments (added 18 December, updated 19 December 2026):</strong> open <strong>Communities</strong> in the main menu to see open tournaments and live creators (you must join a creator’s community first, and you can only join one tournament at a time; Tier 3 tournaments can also require a join code given out on the creator’s stream). In the waiting room you pick your Pokémon and see other entrants’ avatars and frames; when the creator starts, everyone enters the same map at once in a <strong>Normal, solo</strong> run (any active run you were already playing ends and is saved). Challenges track either <strong>survive the longest</strong> or <strong>deal the most damage</strong>. Other players appear as cosmetic ghosts with nicknames—and since <strong>19 December 2026</strong>, you also see each other inside <strong>rifts, against Eternatus and in Arceus’s Hall of Origin</strong> (their arenas sit in the same place for everyone in the tournament run). The bottom right tracks how many are still alive (the last survivor’s run ends automatically as the winner), and when you fall you stay in the match watching the survivors—pick who to watch with <strong>◀ ▶</strong> or from the player list, and open your summary whenever you like. To keep tournament runs moving, level-up cards auto-pick randomly after <strong>5 seconds</strong>, fusions, the Move Deleter, items, powers, evolutions and forms get <strong>10 seconds</strong> (if time runs out, one is picked for you; the Move Deleter changes nothing), pausing is capped at <strong>30 seconds</strong>, and Team Rocket’s Casino lets you go automatically after <strong>3 minutes</strong> (keeping what you won). Creators can play their own tournament, and if they cancel it mid-run everyone exits with their run saved and paid out normally.</p><p>Choose a partner whose Mastery or Prestige you want to advance. The chase now credits that Pokémon for time survived and enemies defeated. To hear the usual soundtrack during Christmas, set Settings → Sound → Event music to No.</p><p>In regular runs, race Sneasel to the six presents instead of attacking it. Three recoveries earn an item and six add an Exp. Candy. Each present also gives a cane and XP. Ice Pokémon drop more canes, and reaching Arceus adds 60. Old Halloween candy converts one for one. The December 16 patch also fixed Delibird’s banner counting extra ground gifts beyond the 3 required and stopped longer events from starting right before Eternatus with no time to claim their reward.</p><p>Open Kecleon → Christmas. Each of nine featured skins costs 200 canes. A Santa-hat starter costs 50 canes or 30,000 PokéCoins. Spend coins on hats if you are saving for a featured skin.</p><p><strong>Seeing a full-screen video prompt?</strong> The December 10 menu update shows a trailer alert on your next visit after a release. The watch button opens YouTube. To play the event, choose Christmas Chase in the game menu.</p>'),
                ('weather', 'All 5 weather effects (minute 3+, 55–75 s)',
                 '<p>Weather affects both your attacks and enemy attacks. Carry <strong>Safety Goggles</strong> if you want to ignore weather penalties while keeping its boosts.</p>'
                 + tbl(['Weather', 'Boosts', 'Weakens', 'Extra effect'], [
                     ['Harsh sun', 'Fire ×1.5', 'Water ×0.5', '—'],
                     ['Rain', 'Water ×1.5 · Electric ×1.2', 'Fire ×0.5', '—'],
                     ['Sandstorm', 'Rock, Ground, Steel ×1.3', '—', 'Chips all other types'],
                     ['Snow', 'Ice ×1.5', '—', 'Chips and slows non-Ice Pokémon'],
                     ['Fog', 'Ghost, Fairy, Psychic ×1.3', '—', 'Reduces visibility'],
                 ]) + fig('levelup-weather')),
                ('map', 'Map objects you should always use',
                 tbl(['Map object', 'How it works'], [
                     ['Power altar', 'Touch for a 25 s buff: ×2 damage, +45% speed, ×4 magnet or −40% cooldown (Mirror Herb doubles duration to 50 s)'],
                     ['Spring', 'Stand on it to heal 14% HP/s until it dries up; refills while you stay nearby'],
                     ['Locked chest', 'Stand beside it for 3.5 s for coins, tickets, orbs, held items and a full level of XP (picking up an Exp. Candy at the same time now grants both levels)'],
                     ['Traps', 'Poison, sticky or explosive traps trigger on enemies too — kite hordes across them'],
                 ])),
                ('types', 'Softened type chart rules',
                 ul([
                     '<strong>Super effective:</strong> ×1.6 damage (both ways).',
                     '<strong>Not very effective:</strong> ×0.6 damage.',
                     '<strong>Classic immunities (e.g., Normal vs Ghost, Electric vs Ground):</strong> softened to ×0.3 so a single active move never deals 0 damage.',
                     '<strong>Dual types:</strong> multipliers stack up to a <strong>×2.4 cap</strong> (for example, double weakness caps at ×2.4 instead of ×2.56).',
                     '<strong>Judgment of Arceus exception:</strong> Arceus’s attacks ignore type matchups; see ' + a('arceus-judgment/', 'Arceus Judgment rules') + '.',
                 ])),
            ],
            sources=[],
            related=[('rifts/', 'Rifts and 18 type arenas'), ('items/', 'Held items (Safety Goggles & Mirror Herb)'), ('builds/', 'Builds and move choices')],
            image='game/levelup-weather.webp',
        ),

        # 7. Mastery, All 19 Upgrades & 149 Achievements
        dict(
            slug='mastery/',
            format='other',
            updated='December 20, 2026',
            title='PokéSurvivor Mastery, All 19 Upgrades & 149 Achievements',
            desc='Complete PokéSurvivor progression guide: Mastery point formula and 10k–100k rewards, all 19 permanent upgrades with exact PokéCoin costs, 149 achievements and Forum ranks.',
            h1='PokéSurvivor mastery, upgrades and achievements',
            answer=(
                'Every Pokémon has its own Mastery track and its own 19 permanent upgrades (costing [[uptotal]] PokéCoins total to max one partner). '
                'You earn 1 Mastery point per 6 Pokémon defeated plus 25 points per minute survived (capped at 40 minutes per run, ~1,600 points for a full run), unlocking rewards at 10,000, 25,000, 50,000 and 100,000 points.'
            ),
            lead='<h2>Mastery milestones and rewards</h2>' + tbl(['Mastery points', 'Reward', 'Approx. full runs'], [
                ['10,000', 'Mastery photo (special portrait no longer sold in the Kecleon Shop)', '~6 full runs'],
                ['25,000', '“… Master” profile title', '~16 full runs'],
                ['50,000', 'Mastery golden frame with type gems and partner medallion', '~32 full runs'],
                ['100,000', 'Master golden aura and sparkles visible to your co-op group', '~63 full runs'],
            ]) + '<p>Mastery points always credit the partner you picked at the start (even if it evolves mid-run). Weekly challenges and tampered runs do not grant Mastery points.</p>',
            parts=[
                ('december-update', 'When should you Prestige?', '<p>Short on defeats? Take that Pokémon into Christmas Chase. Since December 12, defeats and time there count toward Mastery and Prestige just as in regular runs.</p><p><strong>December 13 Prestige rework:</strong> Prestige <strong>no longer costs PokéCoins</strong> and now grants <strong>+0.2% per level</strong> (was +0.1%, up to <strong>+20% at Prestige 100</strong>) across <em>every</em> stat: HP, attack, speed, cooldown, regeneration, defense, critical hit chance and damage, magnet, experience and coins (existing levels updated automatically). Instead of paying coins, each Prestige asks for 3 rotating challenges that scale up—some with that Pokémon (rift bosses, fainting at an exact minute, reaching a minute, bosses in one run, defeated Pokémon, shinies) and one with another random Pokémon you own; every 5 prestiges asks you to reach Arceus (three times with the random Pokémon at 100). Maxing a Pokémon’s upgrades also dropped to <strong>57,970 PokéCoins</strong> (Second item 1,500, Third item 3,000), making it much cheaper to rebuild after resetting upgrades to zero.</p>'),
                ('upgrades', 'All 19 permanent upgrades and exact costs',
                 '<p>Permanent upgrades are bought per Pokémon with PokéCoins and do not apply in the Weekly Challenge (where the partner is on loan). Maxing all 19 upgrades costs <strong>[[uptotal]] PokéCoins</strong> per Pokémon and raises overall power and durability by roughly ×1.3.</p>'
                 + _upgrades_full_table()
                 + '<p><strong>Best early buy order:</strong> Magnet → Vitality → Stride → Strength → Repertoire ([[up:Repertoire]]) → Starting move ([[up:Starting move]]) → Ban/Veto ([[up:Ban]]) → Second item ([[up:Second item]]).</p>'
                 + fig('upgrades')),
                ('achievements', 'All 149 achievements and community Forum rewards',
                 tbl(['Category', 'Count', 'What it tracks'], [
                     ['Legendaries', '100', 'Defeating and collecting legendary bosses across the 18 type arenas'],
                     ['Collection', '16', 'Pokédex milestones, regions and shinies'],
                     ['Survival', '13', 'Run time milestones, Eternatus clears and Arceus survival'],
                     ['Combat', '12', 'Damage, move evolutions and combat feats'],
                     ['Missions &amp; more', '5', 'Missions, Mastery and special milestones'],
                     ['Rifts', '3', 'Rift clears and bond milestones'],
                 ]) + '<p><strong>Rifts, community &amp; team roles (updated 19 December 2026):</strong> rifts lean toward arenas of types you have not beaten yet to make the <strong>“Rift traveler”</strong> achievement easier to complete. On profiles, rankings and the forum, artists and content creators (Tier 1–3) display their role next to their title, and since 19 December 2026 official team members also carry a role tag: <strong>Admin</strong>, <strong>Head Mod</strong>, <strong>Moderator</strong> or <strong>Tester</strong> (tag only).</p><p><strong>Community Forum ranks (added 20 November 2026):</strong> opening <strong>Forum</strong> in the main menu uses the same PokéSurvivor account. Participating in builds, suggestions and wiki posts earns Exploration Points; every Forum rank and medal awards in-game gacha tickets, and reaching <strong>Master</strong> rank unlocks the exclusive <strong>Xenomorph Deoxys</strong> skin (no longer sold in the Kecleon Shop).</p>'),
            ],
            sources=[],
            related=[('beginners-guide/', 'Beginner guide: your first run'), ('items/', 'Held items (Second & Third item)'), ('gacha/', 'Tickets and gacha pulls')],
            image='game/upgrades.webp',
        ),
    ]
    for p in pages:
        p['answer'] = fill(p['answer'], r)
        p['lead'] = fill(p['lead'], r)
        p['parts'] = [(i, fill(t, r), fill(b, r)) for i, t, b in p['parts']]
        p['desc'] = fill(p['desc'], r)
    return pages
