"""PokéSurvivor guide pages rewritten to the v3.20 page formats (SOP 08, /xiufu 改写, 2026-11-16).

Facts follow the live game and the creator's own guides at pokesurvivor.com (read 16 Nov 2026:
/en/guide/, /en/upgrades/, /en/moves/, /en/bosses/, /en/legendaries/, /en/items/, /en/events/,
/en/news/ up to the 13-15 Nov updates) and screenshots captured from pokesurvivor.com the same day
(assets/poke-survivor/game/). Evidence and capture notes stay in FACT_CHECK.md / _private; pages show
answers only. apply(pages) replaces answer, parts and format of the matching rows built by
poke_survivor_content.make_pages(); URL, title and canonical stay (00 §5A), descriptions that promised
removed content are corrected and logged in ROADMAP PS-REWRITE.
"""
from html import escape
import json
from pathlib import Path
from poke_survivor_rules import load as load_rules, fill, long_date, clock

ROOT = Path(__file__).resolve().parents[1]
P = '/poke-survivor/'
G = '/assets/poke-survivor/game/'
SITE = 'https://pokesurvivor.com/en/'
RULES = load_rules()
UPDATED = long_date(max('2026-11-16', RULES['changed']))  # pages follow the last rule change
ORDINAL = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth']


def legendaries_by_arena_table():
    data = json.loads((ROOT / 'data/poke-survivor-pokedex.json').read_text(encoding='utf-8'))
    arenas = data['arenas']
    by_type = {t: [] for t in arenas}
    leg_total = 0
    for p in data['pokemon']:
        if not p['legendary']:
            continue
        leg_total += 1
        for t in p['types']:
            if t in by_type:
                by_type[t].append(p['name'])
    rows = [
        [escape(t), f'<strong>{escape(arena)}</strong>', str(len(by_type[t])), escape(', '.join(by_type[t]))]
        for t, arena in arenas.items()
    ]
    return leg_total, tbl(['Type', 'Arena', 'Count', 'Legendaries that can appear (dual-types listed under both)'], rows)


def rift_table():
    r = RULES
    events = [(m, 'Calendar boss') for m in r['calendar_boss_minutes']] + [(r['eternatus_minute'], 'Eternatus'), (r['arceus_minute'], 'Judgment of Arceus')]
    rows, rifts = [], r['rift_minutes']
    for i, m in enumerate(rifts):
        last = i == len(rifts) - 1
        what = 'Catch-up rift: a bond only if you missed one' if last else ORDINAL[i] + ' legendary' + ('; afterwards some forms can be chosen (Deoxys, Rotom, Oricorio…)' if i == 2 else '')
        nxt = [f'{n} at {clock(t)}' for t, n in events if t > m][:2 if last or i == len(rifts) - 2 else 1]
        rows.append([clock(m), what, ', '.join(nxt)])
    return tbl(['Run time', 'Rift', 'Next on the clock'], rows)

IMG = {  # name: (width, height, alt)
    'gacha-notes': (592, 336, 'Gacha notes in PokéSurvivor: the ×10 pull guarantees at least one Epic, 70 pulls without a Legendary make the next one Legendary, and bosses and rift legendaries give ×10 tickets'),
    'run-end': (782, 400, 'End-of-run screen after 1:20 at level 8: 43 PokéCoins and 2 gacha tickets earned, Embers dealing all 2,812 damage while Double Team and Harden dealt none'),
    'menu': (1280, 800, 'PokéSurvivor main menu with Play, Gacha, Friends, Upgrades and the partner card for Scorbunny marked “Guest mode: not saved”'),
    'gacha': (976, 656, 'PokéSurvivor Kanto gacha with the four pull buttons (×10 for 10 tickets or one ×10 ticket, ×100 for 100 tickets or ten ×10 tickets) and the odds panel'),
    'upgrades': (976, 710, 'PokéSurvivor Upgrades screen for Scorbunny listing Vitality, Strength, Stride, Reflexes, Armor, Synthesis, Magnet, Wisdom, Fortune, Repertoire and their coin prices'),
    'levelup-physical': (616, 518, 'Level 3 card choice: Embers upgrade, Body Slam and Flame Charge marked Physical, and Heat Wave marked Special with the note that Scorbunny hits harder with physical moves'),
    'levelup-buffs': (616, 518, 'Level 4 card choice: Harden and Agility marked “deals no damage”, the Move Deleter card and a Sitrus Berry that restores 45% HP'),
    'levelup-weather': (616, 518, 'Level 2 card choice: Embers +1 projectile, Explosion, Sunny Day (Fire ×1.5, Water ×0.5) and Quick Attack'),
    'run-hud': (1280, 800, 'A PokéSurvivor run at 0:52 in Shady Forest: Scorbunny at level 5 firing Embers, the HP bar top left and the two move slots at the bottom'),
    'controls': (636, 600, 'Settings → Controls on PC: two key boxes per action for Up, Down, Left, Right, Previous move (Q), Next move (E or Tab) and Move 1–4'),
    'friends-account': (926, 584, 'PokéSurvivor menu with the Friends tile and the message “Create an account to play with friends and appear on the leaderboard”'),
    'graphics': (636, 490, 'Settings → Graphics: Quality set to Auto with High, Medium and Low, Pokémon effects and Ground trails each set to All, Only my partner or None'),
    'graphics-language': (636, 490, 'Settings → Graphics with the Language row offering 简体中文 and 繁體中文, and the Quality options below'),
    'phone-rotate': (642, 374, 'PokéSurvivor on a phone held upright: the “Rotate your phone — PokéSurvivor is played in landscape” message'),
    'phone-landscape': (1100, 508, 'PokéSurvivor main menu on a phone in landscape, with Play, Gacha, Friends and the partner card'),
    'account': (636, 296, 'Settings → Account for a guest: “You’re playing as guest: your progress isn’t saved when you leave” with a Sign up or log in button'),
}


def fig(name, caption=''):
    w, h, alt = IMG[name]
    src = 'graphics' if name == 'graphics-language' else name
    cap = f'<figcaption>{caption}</figcaption>' if caption else ''
    return f'<figure class="game-shot"><img src="{G}{src}.webp" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{escape(alt, quote=True)}">{cap}</figure>'


def tbl(head, rows):
    h = ''.join(f'<th scope="col">{x}</th>' for x in head)
    b = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<div class="table-wrap"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def a(slug, text):
    return f'<a href="{P}{slug}">{text}</a>'


def ol(items):
    return '<ol class="steps">' + ''.join(f'<li>{x}</li>' for x in items) + '</ol>'


def ul(items):
    return '<ul>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>'


GAME = f'<a href="{SITE}" rel="noopener">pokesurvivor.com</a>'

RUN_TABLE = tbl(['Run time', 'What happens', 'What to do'], [
    ['[[cal_clock]]', 'A calendar boss appears, tougher each time; enraged at half HP', 'Beat it: it always drops a held item and gives a ×10 ticket 1 time in 3'],
    ['[[rift_main_clock]]', 'A rift opens to a legendary’s arena', 'Go in: a win gives a ×10 ticket and a bond'],
    ['[[et]]:00', 'Eternamax Eternatus at the Top of the Tower', 'Pick up loot first; a win gives a power, a ×10 ticket and [[coins]] PokéCoins'],
    ['[[rift_last]]:00', 'Last rift', 'Gives a bond only if you missed an earlier one'],
    ['[[ar]]:00', 'Judgment of Arceus in the Hall of Origin', 'Survive and deal damage as long as you can'],
])

PAGES = {}

# ---------------------------------------------------------------- beginner guide (08 F8)
PAGES['beginners-guide/'] = dict(
    format='beginner', h1='PokéSurvivor beginner guide: your first run',
    updated_iso='2027-01-01',
    answer=('Open pokesurvivor.com, pick a partner and keep moving: your active move fires on its own while you dodge. '
            'Take one card per level, decide on evolution at levels [[evo]], and spend PokéCoins on your main partner’s upgrades between runs. '
            'Sign up first if you want to keep your progress.'),
    lead=ol([
        f'Open {GAME} in a browser (turn a phone to landscape). Sign up or log in: guest progress is not saved when you leave.',
        'Answer the partner questions, then keep the suggested partner or press <strong>Change</strong>.',
        'Press <strong>Play</strong> on Normal. Move with WASD or the arrow keys; only the active move attacks.',
        'At every level, pick one of four cards: a new move, an upgrade for a move you have, or a boost.',
        'At levels [[evo]], choose to evolve your partner or keep its look; its stats rise either way.',
        'Beat the bosses at [[cal]] minutes and enter the rifts at [[rift_main]] minutes.',
        'After the run, buy Magnet, Vitality and Strength levels for the partner you will keep using.',
    ]),
    parts=[
        ('december-update', 'How to find a missing move &amp; December 31 horde rules', '<p>Level-up and egg moves can appear on cards. If your partner learns a move by TM or tutor, check Kecleon instead of rerolling cards. Swapping the shop selection costs 50,000 coins for eight other TMs, up to three times daily. Save your coins if you still need permanent upgrades—note that Second item (1,500) and Third item (3,000) dropped sharply on December 13, bringing a full upgrade set down to 57,970 PokéCoins. Open Pause → Run stats (F3 by default) to compare real damage (excluding overkill, plus a “To Arceus” column) before investing more levels.</p><p><strong>Hordes, anti-AFK &amp; leveling pace (31 December 2026):</strong> enemy density scales much faster—starting at 2× the old density and reaching <strong>5× on Normal, 8× on Hard and 10× on Nightmare</strong> by minute 20 (up to 12× later), with enemy HP and damage also climbing from minute 12. Defeating the larger hordes brings a normal run to around <strong>level 200 by minute 30</strong> (or <strong>250–300</strong> with XP items and Learning), while locked chests grant <strong>25% of a level</strong> in every mode (15% if crushed while Dynamaxed) and <strong>Exp. Candy</strong> gives half a level on pickup without taking a slot. <strong>Keep moving:</strong> standing in the same spot for 20 seconds triggers a warning, spawns triple the enemies and cuts your damage by <strong>85%</strong> until you move. Magnet drops from wild enemies are also capped at one every 90 seconds (bosses and chests unchanged).</p><p><strong>Communities, guilds &amp; tournaments (18–31 December 2026):</strong> join up to 3 creator communities in <strong>Communities</strong> for weekly and extra one-tap ' + a('codes/', 'gift codes') + ', Monday mailbox rewards and ' + a('events/#december-update', 'Creator tournaments') + ' (Normal solo runs with shared rift/Eternatus/Arceus arenas, spectating, 5-second prompt timers and a 30-second pause limit). You can also join or create a <strong>Guild</strong> (1,000,000 coins) for weekly missions, a shared weekly boss, extra run gold and guild chat (see ' + a('multiplayer/#guilds', 'Guilds &amp; co-op') + ').</p>'),
        ('controls', 'Controls on PC, phone and controller',
         tbl(['Action', 'Keyboard', 'Phone (landscape)', 'Controller'], [
             ['Move', 'WASD or arrow keys', 'Drag anywhere; the joystick appears where you touch', 'Left stick or D-pad'],
             ['Choose the active move', '1–4, or Q / E (Tab) to cycle', 'Tap the move', 'LB / RB'],
             ['Use a Mystery Dungeon orb', '5–8', 'Tap the orb', 'X'],
             ['Power (after beating Eternatus)', 'F', 'Its own button', 'B'],
             ['Pause', 'Esc', 'Top-right button', 'Start'],
         ]) + '<p>Every key can be changed in <strong>Settings → Controls</strong>, with two keys per action; if another action already uses a key, they swap.</p>'
         + fig('controls')),
        ('cards', 'Which level-up card to take',
         '<p>Each card shows whether a move is <strong>Physical</strong> or <strong>Special</strong> and how well it fits your partner, for example “With Scorbunny it deals 84%: it hits harder with physical moves”. Take moves on your partner’s strong side.</p>'
         + fig('levelup-physical')
         + ul(['<strong>Levels 2–6:</strong> get a second damaging move on your strong side, then upgrade your main move.',
               '<strong>Max a move to level 5</strong> and take the upgrade card it asks for (Power, Vigor, Reflexes, Sprint…): a golden evolution card appears, for example Tackle + with Vigor or Surf + with Sprint.',
               '<strong>Buffs deal no damage</strong> (Harden, Agility, Swords Dance, Nasty Plot): they work while they are the active move, so take them after your attacks are set. Effects that raise both Attack and Special Attack at once (such as Charge) show as <strong>“ATK+SP.ATK”</strong> in-run.',
               '<strong>Critical hit chance caps at 60%:</strong> once you reach the cap, Pause → Run stats marks it as capped and the <strong>Critical Eye</strong> card stops showing up (only a <strong>Focus Orb</strong> can push crit past 60%, up to 85% for 15 s).',
               '<strong>Card caps (updated 31 December 2026):</strong> <strong>Magnet</strong> appears at most 6 times; <strong>Learning</strong> appears at most 5 times at +24% each (triple the old per-card value); <strong>Brutal Blow</strong> appears at most 10 times at +15% each (works against Arceus and stops appearing once maxed); <strong>Armor</strong> stops appearing once you hit the 80% damage-reduction cap; and <strong>Sitrus Berry</strong> no longer appears at full HP.',
               '<strong>Sitrus Berry</strong> restores 45% of your HP at once when injured; <strong>Move Deleter</strong> swaps out a move you regret; <strong>Reroll</strong> (R) redraws the four cards.'])
         + '<p>The full move-by-move advice is in ' + a('builds/', 'the PokéSurvivor builds guide') + '.</p>'),
        ('run', 'What happens during a run',
         fig('run-hud') + RUN_TABLE
         + '<p>Before you travel to Eternatus or Arceus, collect the experience, coins and heals on the ground: they disappear when the boss arena loads. See '
         + a('rifts/', 'rifts and bonds') + ' and ' + a('arceus-judgment/', 'the Judgment of Arceus') + '.</p>'),
        ('upgrades', 'Your first permanent upgrades',
         '<p>Upgrades are bought with PokéCoins in the menu and belong to one Pokémon only, so put your coins into the partner you play most. Each level costs more than the last.</p>'
         + fig('upgrades')
         + tbl(['Buy', 'First level', 'Why'], [
             ['Magnet', '[[up:Magnet]]', '[[eff:Magnet]] range: more experience and coins every run'],
             ['Vitality', '[[up:Vitality]]', '[[eff:Vitality]] per level for early mistakes'],
             ['Stride', '[[up:Stride]]', '[[eff:Stride]] to outrun the horde'],
             ['Strength', '[[up:Strength]]', '[[eff:Strength]] on every move'],
             ['Repertoire', '[[up:Repertoire]]', 'Start every run with 2 moves'],
             ['Starting move', '[[up:Starting move]]', 'Choose which move you start with'],
         ])
         + '<p>The creator’s own tip: Repertoire and the move ban (Veto) change runs the most. Maxing every upgrade costs [[uptotal]] PokéCoins per Pokémon and makes it hit and endure about 1.3 times more, so good movement still matters most. See ' + a('mastery/#upgrades', 'all 19 permanent upgrades and costs') + ', ' + a('items/', 'all 24 held items') + ' and ' + a('codes/', 'active gift codes') + '.</p>'),
        ('save', 'Keep your progress',
         '<p>The partner card in the menu says <strong>Guest mode: not saved</strong> until you sign in. With an account your game is saved online and you can continue on another computer or phone; coins and tickets from a run arrive when the run ends. You can also change your nickname once for free in Settings → Account (the second change costs 1,000,000 coins) and adjust attack opacity under Settings → Accessibility. '
         + a('save-and-sync/', 'Save and sync checks') + ' covers moving between devices.</p>' + fig('menu')),
    ])

# ---------------------------------------------------------------- builds (mechanics + concrete setups)
PAGES['builds/'] = dict(
    format='other', h1='PokéSurvivor builds: physical, special and bonds',
    updated_iso='2027-01-01',
    desc='Build PokéSurvivor moves around your partner’s Attack or Special Attack, pick the matching buff, link moves with rift bonds and choose the upgrades and items that fit.',
    answer=('Build around your partner’s stronger attack stat: physical moves + Swords Dance, or special moves + Nasty Plot. '
            'Pair one self-buff with a debuff (Shadow Ball, Smack Down or Taunt) to multiply total damage.'),
    parts=[
        ('december-update', 'December 11–31 meta changes: real learnsets, physical buffs &amp; card caps', '<p>Three December updates reshaped every build: first, the <strong>December 11 442-move overhaul</strong> restricted every Pokémon to moves and TMs it legally learns in the main Pokémon games—so older November builds like Mew with Mist Ball or Xerneas with Nasty Plot no longer appear (keep a legacy attack only if it was already locked in Starting move). Second, after the <strong>December 14 buff trim</strong> (Nasty Plot / Swords Dance max ×2.14, Dragon Dance ×1.97), pair one self-buff with a <strong>vulnerability debuff</strong>: in the live client, <strong>Shadow Ball</strong> and <strong>Smack Down</strong> share a <code>shredUntil</code> ×1.25 (+25%) vulnerability timer (carrying both extends uptime rather than stacking twice), <strong>Taunt</strong> applies a separate +30% multiplier, and a single-stat self-buff stacks multiplicatively with a dual-stat <strong>ATK+SP.ATK</strong> buff (<strong>Growth / Charge</strong>).</p><p>Third, the <strong>31 December 2026 balance pass</strong> buffed <strong>160 physical moves</strong> so physical partners match special ones—many now also deal bonus damage to bosses, legendaries, Eternatus and Arceus—and fixed an error where <strong>Spacial Rend</strong>, <strong>Bubble</strong> and <strong>Bleakwind Storm</strong> dealt 3× to 5× normal move damage. <strong>Poison</strong> now drains a share of max HP (capped on bosses and working on Arceus up to a cap), while <strong>Steel, Dragon, Flying, Bug, Fire and Psychic</strong> deal higher damage and trigger their type effects more often. Level-up card clutter was also trimmed: <strong>Magnet</strong> caps at 6 picks, <strong>Learning</strong> at 5 (+24% each), <strong>Brutal Blow</strong> at 10 (+15% each, active against Arceus and removed once maxed), <strong>Armor</strong> stops at 80% damage reduction and <strong>Sitrus Berry</strong> is hidden at full HP. Avoid standing still for 20 seconds, which spawns 3× enemies and cuts damage by 85% until you move.</p><p>Before investing coins in a partner, see where it ranks in our ' + a('tier-list/', 'PokéSurvivor Tier List (Dec 2026)') + ', check its passive in the ' + a('abilities/', 'all 293 abilities database') + ' (Huge Power, Adaptability, Multiscale and Regenerator change run strength significantly) and compare live PA/SA multipliers in the ' + a('pokedex/', '1,082-form Pokédex') + '. Use F3 / Pause → Run stats to inspect real damage (excluding overkill), the <strong>“To Arceus”</strong> column and the <strong>60% critical hit chance cap</strong> (only a <strong>Focus Orb</strong> pushes crit past 60% to 85% for 15 s). Leftovers, Regenerator, Natural Cure and Healer scale with current max HP, and full per-Pokémon upgrades cost 57,970 coins (Second item 1,500, Third item 3,000).</p>'),
        ('stat', 'Physical or special: the one rule that decides a build',
         '<p>Physical moves hit with your Pokémon’s Attack and special moves with its Special Attack. Moves on the strong side hit at 100%; moves on the other side hit in proportion, so a Pokémon with 120 Attack and 60 Special Attack deals half damage with special moves. A move’s type (Fire, Psychic…) is separate from its physical or special category. Partners that start already evolved (Gallade, Lucario, Volcarona) fight with their first stage’s stats until level 40.</p>'
         + fig('levelup-physical')
         + tbl(['Your partner', 'Damaging moves', 'Buff to take', 'Skip'], [
             ['Physical (Attack higher)', 'Physical moves: Quick Attack, Body Slam, Flame Charge, Dragon Claw…', 'Swords Dance; Dragon Dance builds Attack faster', 'Nasty Plot and special moves'],
             ['Special (Special Attack higher)', 'Special moves: Confusion, Psybeam, Hyper Voice, Heat Wave, Dragon Breath…', 'Nasty Plot', 'Swords Dance, Dragon Dance and physical moves'],
             ['Either', '—', 'Agility (speed) or Harden (defence) when you need to survive', 'More than one buff before your attacks are set'],
         ]) + fig('run-end', 'The end-of-run table shows damage per move: two buffs picked too early dealt nothing.') + '<p>Since 3 December 2026, pause-menu and end-of-run Damage counts only the HP actually taken off enemies (excluding overkill), so lower totals than older screenshots do not mean your moves hit less hard.</p>'),
        ('partners', 'Builds for 20 popular partners (verified for Dec 2026 learnsets)',
         tbl(['Partner', 'Strong side', 'December 2026 build &amp; TM setup'], [
             ['Mewtwo', 'Special (1.55 SA)', 'Psystrike + and Confusion +, Shadow Ball (+25% debuff) and Nasty Plot; Mega Mewtwo X or Y at minute 20; ban physical moves'],
             ['Deoxys', 'Mixed (1.52 PA/SA)', 'Psychic + and Confusion +, Shadow Ball / Energy Ball and Nasty Plot; pick form after 3rd rift (minute 12)'],
             ['Mew', 'Balanced (1.25 PA/SA)', 'Special Damage: Psychic + Shadow Ball (+25% debuff) + Taunt (+30% debuff) + Charge (Mist Ball removed Dec 11; Nasty Plot is not in Mew’s Dec 25 TM pool). Survival 40+: Quick Attack + U-Turn + Aqua Ring + ~30 Synthesis cards'],
             ['Solgaleo', 'Mixed (1.45 PA / 1.32 SA)', 'Sunsteel Strike / Psychic + with Rock Slide or Hyper Voice; durable 132 HP makes reaching minute 30 reliable'],
             ['Dialga', 'Special (1.52 SA)', 'Roar of Time + and Flash Cannon + with Aura Sphere / Ice Beam; Reflexes + Quick Claw for uptime'],
             ['Palkia', 'Special (1.52 SA)', 'Spacial Rend + (normalised on Dec 31 after its 3–5× damage bug fix) with Surf + and Ice Beam / Hyper Voice'],
             ['Spectrier', 'Special (1.50 SA)', 'Shadow Ball (+25% debuff), Hex +, Psychic / Taunt and Nasty Plot; pair with Ghost Terastal'],
             ['Espeon (4★)', 'Special (1.42 SA)', 'Confusion +, Psychic +, Shadow Ball (+25% debuff) and Hyper Voice; compact 4★ hitbox rivals 5★ legendaries'],
             ['Tyranitar', 'Physical (1.44 PA)', 'Rock Slide +, Rock Throw +, Sucker Punch / Taunt and Swords Dance; Mega Tyranitar at minute 20'],
             ['Kartana (4★)', 'Physical (1.70 PA)', 'Meteor Mash + and physical Grass/Steel moves with Swords Dance; carry Quick Attack for map clear, swap off on Arceus'],
             ['Blacephalon (4★)', 'Special (1.53 SA)', 'Flamethrower +, Shadow Ball (+25% debuff), Psychic / Smack Down and Taunt; fragile 94 HP needs early Armor/healing'],
             ['Xurkitree (4★)', 'Special (1.65 SA)', 'Thunderbolt +, Energy Ball +, Charge (ATK+SP.ATK) and Hyper Beam; highest non-Mega Special Attack multiplier'],
             ['Keldeo', 'Special (1.41 SA)', 'Water Gun +, Aura Sphere +, Surf / Ice Beam and Taunt; small fast sprite makes minute-30 clears effortless'],
             ['Gengar (4★)', 'Special (1.42 SA)', 'Shadow Ball (+25% debuff), Hex +, Acid Spray / Energy Ball and Nasty Plot; Mega Gengar at minute 20'],
             ['Eternatus', 'Special (1.50 SA)', 'Dynamax Cannon / Sludge Bomb + Shadow Ball (+25% debuff) + Flash Cannon; Terastal or Z-Power Ring at minute 20'],
             ['Rayquaza', 'Mixed (1.52 PA/SA)', 'Dragon Ascent + with Rock Slide / Energy Ball / Surf and Swords Dance; Mega Rayquaza at minute 20'],
             ['Kyogre', 'Special (1.52 SA)', 'Water Gun + and Surf + with Ice Beam / Thunderbolt; Primal Kyogre brings automatic Rain (Water ×1.5)'],
             ['Arceus', 'Balanced (1.36 PA/SA)', 'Judgment + with Shadow Ball, Aura Sphere and Swords/Dragon Dance or Taunt; pick Plate around favorite STAB'],
             ['Xerneas', 'Mixed (1.42 PA/SA)', 'Draining Kiss +, Hyper Voice +, Flash Cannon / Psychic and Geomancy (lost Nasty Plot on Dec 11)'],
             ['Lucario / Dragonite / Zekrom / Metagross', 'Physical / Mixed', 'Lucario: Aura Sphere + Flash Cannon (Mega Lucario Z); Dragonite &amp; Zekrom: Dragon Dance + Rock Slide (Zekrom adds Charge); Metagross: Meteor Mash + Rock Slide + Shadow Ball'],
             ['Scorbunny (starter)', 'Physical (1.09→1.34 PA)', 'Embers early, then Flame Charge and Quick Attack into Cinderace; see all 29 starters in our ' + a('tier-list/#starters', 'starter tier list')],
         ])
         + '<p>Type matchups are softened to ×1.6 super effective, ×0.6 not very effective and ×0.3 for classic immunities (dual types cap at ×2.4). Older videos that pair Swords Dance with Mewtwo’s Psychic or Confusion come from before the physical/special split (18 October 2026); in the current game Swords Dance boosts physical moves while special moves scale with Nasty Plot or dual-stat ATK+SP.ATK buffs (Growth / Charge), and full S–C comparisons live on the ' + a('tier-list/', 'PokéSurvivor Tier List') + '.</p>'),
        ('bonds', 'Bonds: two moves from one slot',
         '<p>Every legendary you beat in a rift gives a bond: link two moves so they fire together from a single slot, up to four bonds. Rifts open at [[rift_main]] minutes; the minute-[[rift_last]] rift gives a bond only if you missed one, so the plan is to reach Eternatus with all [[rift_main_n]].</p>'
         + ul(['Bond your two strongest damaging moves of the same category first.',
               'Use the freed slots for a third and fourth attack before adding a buff.',
               'Win the rifts: losing sends you back to the map with no bond and no ticket. ' + a('rifts/', 'Rift arenas and rewards') + '.']))
        ,
        ('evolve', 'Evolve your main move',
         '<p>349 of the 442 moves can evolve (including legendary signature moves since 19 November 2026). Raise the move to level 5, then take the upgrade card it asks for and a golden evolution card appears. Browse every recipe in ' + a('moves/', 'all 442 moves and evolutions') + '.</p>'
         + tbl(['Move', 'Needs', 'Evolved effect'], [
             ['Tackle (physical)', 'Vigor', '×1.9 damage, more range, hits in 360°'],
             ['Quick Attack (physical)', 'Sprint', '×1.9 damage, longer dash, shorter cooldown'],
             ['Body Slam (physical)', 'Power', '×1.8 damage and a larger shockwave'],
             ['Hyper Voice (special)', 'Reflexes', '+6 projectiles, ×1.6 damage, +1 pierce'],
             ['Confusion (special)', 'Reflexes', '×1.8 damage, +2 projectiles, +2 pierce'],
             ['Substitute (physical)', 'Armor', '×1.8 damage, one more decoy, fires faster'],
         ]) + fig('levelup-weather', 'Weather cards such as Sunny Day change type damage for every move you use.')),
        ('upgrades', 'Upgrades and items that shape a build',
         ul(['<strong>Repertoire</strong> ([[up:Repertoire]] PokéCoins): start with 2 moves; then <strong>Starting move</strong> and <strong>Second starting move</strong> ([[up:Starting move]] each) pick them.',
             '<strong>Ban / Veto</strong> (from [[up:Ban]]): block up to five moves you never want, such as every off-side move.',
             '<strong>Card reroll</strong> (from [[up:Card reroll]]): one more reroll per run, per level bought.',
             '<strong>Held items &amp; powers:</strong> Choice Band gives +40% damage (locks active move), Quick Claw cuts cooldowns by 20% and Leftovers heals 1.5% of your current max HP/s (including max HP gained during the run, fixed 16 December). See ' + a('items/', 'all 24 held items') + ' and ' + a('powers/', 'Mega, Dynamax, Z-Ring and Terastal powers') + '. Second item ([[up:Second item]]) and Third item ([[up:Third item]]) let you hold more at once.',
             '<strong>Taught the wrong TM?</strong> A Blank TM from the Kecleon Shop erases it.'])
         + fig('levelup-buffs', 'Buff cards say “deals no damage”; Move Deleter swaps a move out mid-run.')),
    ])

# ---------------------------------------------------------------- gacha
PAGES['gacha/'] = dict(
    format='other', h1='PokéSurvivor gacha: tickets, pull costs and pity',
    updated_iso='2026-12-26',
    desc='How to get PokéSurvivor gacha tickets, what each pull button costs, the drop odds, the ×10 Epic guarantee and the 70-pull legendary pity per region.',
    answer=('A ten-pull costs 10 tickets or one ×10 ticket; a hundred-pull costs 100 tickets or ten ×10 tickets. Every ×10 pull guarantees at least one Epic, and after 70 pulls without a Legendary on a region’s banner the next one is Legendary. '
            'You earn tickets by playing: defeated Pokémon drop them now and then, and bosses, rift legendaries and the weekly challenge give ×10 tickets.'),
    parts=[
        ('december-update', 'Frozen Christmas banner', '<p>For an Ice shiny, select Frozen Christmas before spending tickets. Its 56 Ice Pokémon have triple shiny odds and a separate Legendary pity counter. Check that counter on the event banner before switching back.</p>'),
        ('costs', 'Pull buttons and costs',
         tbl(['Button', 'Pays with', 'Results'], [
             ['Pull ×10 · 10', '10 tickets', '10 Pokémon'],
             ['Pull ×10 · 1', '1 ×10 ticket', '10 Pokémon'],
             ['Pull ×100 · 100', '100 tickets', '100 Pokémon'],
             ['Pull ×100 · 10', '10 ×10 tickets', '100 Pokémon'],
         ]) + '<p>Tickets and ×10 tickets are two separate balances shown at the top of the screen: 9 tickets plus one ×10 ticket does not pay for the first button.</p>'
         + fig('gacha')),
        ('earn', 'How to get tickets',
         tbl(['Source', 'Reward'], [
             ['Defeated wild Pokémon', 'A ticket now and then'],
             ['Calendar bosses ([[cal_list]] min)', 'A ×10 ticket 1 time in 3, plus a held item'],
             ['Rift legendary win ([[rift_main_list]] min)', 'A ×10 ticket and a bond'],
             ['Eternamax Eternatus win ([[et]] min)', 'A ×10 ticket and [[coins]] PokéCoins'],
             ['Weekly challenge', 'A ×10 ticket if you last 3 minutes (one attempt a week)'],
             ['Coin thief event', 'A Gholdengo carries a ×10 ticket 1 time in 4'],
             ['Lost Pokémon event', 'One ticket'],
             ['Hard / Nightmare difficulty', '×1.5 / ×2 coins and tickets'],
             ['Advent calendar (1–24 Dec)', 'Gift icon in the top bar next to What’s new (online account required; wiggles with a red dot when a box is ready): tickets, coins, Ice-type Pokémon, Glacial Frame (epic) and 6 Christmas skins; legendary boxes on 15, 21 and 24 December (shiny Ice-type + guaranteed Christmas skin)'],
             ['Gift codes &amp; Creator communities', 'Redeem codes in Settings → Codes or claim weekly creator Codes of the week (and any extra creator code shown alongside them since 25 December) with one tap inside Communities (up to 3 communities) for tickets, coins, random TMs, Pokémon (including random unowned shinies) and skins; Code Saturdays also drops one Discord code and one forum code per 100 new YouTube subscribers (10,000 coins + 20 ×10 tickets each), and community play pays Monday Mailbox coins and reward boxes. See ' + a('codes/', 'active PokéSurvivor codes')],
             ['Community Forum ranks', 'Participation in the in-game Forum button earns Exploration Points; every rank and medal awards gacha tickets'],
         ]) + fig('run-end', 'Even a short run pays out: this 1:20 run earned 2 tickets.') + '<p>Tickets cannot be bought with real money. Tickets you pick up in a run are saved when the run ends; if the game closes halfway, you get them when you come back. For the December Advent calendar, open each day’s box on its own date or it freezes (boxes for 1 and 2 December stay openable anytime), and duplicate protection awards something you do not already own.</p>'),
        ('odds', 'Odds and guarantees',
         tbl(['Rarity', 'Chance (Kanto)'], [['Legendary', '1.5%'], ['Epic', '6.5%'], ['Rare', '17%'], ['Uncommon', '30%'], ['Common', '45%'], ['Shiny', '1%']])
         + ul(['Each ×10 pull guarantees at least one Epic.',
               'The legendary counter is per region: “Pulls without a legendary in Kanto: 0 / 70”. Switching regions does not carry it over.',
               'Duplicates turn into PokéCoins; shinies never repeat.',
               'Every 10 ×10 pulls on a region give an egg that hatches in the Bag.'])),
        ('plan', 'How to spend tickets',
         ul(['Choose the region whose legendary or Pokémon you want and stay on it until its 70-pull counter pays out.',
             'Save ×10 tickets and use the ×10 button so every ten results include the Epic guarantee.',
             'With an account, the gacha needs a connection; the 15 November update fixed balances that showed tickets you did not have.',
             'Spend duplicate PokéCoins on ' + a('mastery/#upgrades', 'all 19 permanent upgrades') + ', or plan shiny hunts in ' + a('shinies/', 'PokéSurvivor shinies & odds') + '.'])),
    ])

# ---------------------------------------------------------------- rifts
_LEG_COUNT, _LEG_ARENA_TBL = legendaries_by_arena_table()
PAGES['rifts/'] = dict(
    format='other', h1='PokéSurvivor rifts: times, arenas and bonds',
    updated_iso='2027-01-02',
    desc='When PokéSurvivor rifts open ([[rift_all]] minutes), the 18 legendary arenas, and what a win gives: a ×10 ticket, a bond and a held item.',
    answer=('Rifts open at [[rift_all]] minutes of a run. Step in to fight a legendary in an arena of its type: a win gives a ×10 ticket, a bond that links two moves into one slot, and a held item; '
            'a loss sends you back to the map with nothing. The minute-[[rift_last]] rift only gives a bond if you missed an earlier one.'),
    parts=[
        ('times', 'When rifts open',
         rift_table() + '<p>In co-op everyone enters together. Legendaries you are missing in your collection show up more often, and since 16 December 2026 rifts also lean toward arenas of types you have not beaten yet, making the <strong>“Rift traveler”</strong> achievement easier to finish. In ' + a('events/#december-update', 'Creator tournaments') + ' (updated 25 December 2026), rift arenas sit in the same spot for every player so you can see other entrants inside rifts too, and fusion, item and form choices carry a <strong>5-second</strong> timer (down from 10: if you do not choose in time, the fusion is lost, your form stays as it is, and an item is picked at random).</p>'),
        ('statues', '17 Legendary Plate statues on the map (added 31 December 2026)',
         '<p>Alongside timed rifts, the map now spawns <strong>Legendary statues</strong>—one for each of the <strong>17 Plates</strong>—with a directional arrow leading you toward the active statue:</p>'
         + ul([
             '<strong>Awakening &amp; stone colosseum:</strong> awakening a statue sends out a shockwave that knocks out nearby enemies and raises a type-themed stone ruin colosseum (gate, arches, two legendary statues and unbreakable blocks) right on the map without warping away. In co-op, teammates far away are pulled right next to whoever awakens the statue.',
             '<strong>Scaled legendary fight:</strong> the awakened legendary scales stronger the higher your level is when you trigger it.',
             '<strong>Choosing a Plate for Arceus:</strong> after beating the legendary, choose whether to keep its <strong>Plate</strong>. If you keep it, ' + a('arceus-judgment/', 'Arceus') + ' absorbs that Plate and stays that type for the entire Judgment fight (if you leave it behind, a different statue appears). In a co-op group, each player can carry their own Plate and Arceus cycles through all of them.',
             '<strong>Minute-30 cutoff (fixed 2 January 2027):</strong> if a statue is still unfinished when minute 30 arrives, it now crumbles automatically so Arceus appears on time, and you enter Judgment without that Plate.',
         ])),
        ('arenas', f'The 18 arenas and all {_LEG_COUNT} legendaries',
         '<p>Dual-type legendaries pick one of their types for the arena, so they appear in both matching rows below. Terrain matters: lava burns, ice is slippery and water slows you. Legendaries fight in three phases with five moving attacks per type and an ultimate. Filter all ' + str(_LEG_COUNT) + ' legendaries with their abilities in the ' + a('pokedex/?role=legendary', 'PokéSurvivor Pokédex (Legendaries)') + '.</p>' + _LEG_ARENA_TBL),
        ('win', 'How to win a rift',
         ul(['Bring a move that is super effective against the arena’s type; the weather in the arena also changes type damage.',
             'Keep moving in wide circles and step out of ground markers before they fill.',
             'Enter with full HP: take a Sitrus Berry card or heal before the 4- and 8-minute rifts if you can.',
             'Beat each legendary to collect all [[rift_main_n]] bonds before Eternatus; ' + a('builds/#bonds', 'which moves to bond') + '.'])),
        ('rewards', 'Rewards',
         tbl(['Result', 'You get'], [
             ['Win', 'A ×10 ticket, a bond, a held item; with an account, an egg that arrives when the run ends'],
             ['Lose', 'Back to the map with no reward; the run continues'],
         ]) + fig('gacha-notes') + '<p>Spend the ×10 tickets in ' + a('gacha/', 'the gacha') + '.</p>'),
    ])

# ---------------------------------------------------------------- Arceus
PAGES['arceus-judgment/'] = dict(
    format='other', h1='PokéSurvivor Judgment of Arceus: how to last longer',
    updated_iso='2027-01-02',
    desc='How the PokéSurvivor Judgment of Arceus works at minute [[ar]]: its attacks by time, the items it breaks, how fast it chases you and how to score more time and damage.',
    answer=('Beat Eternamax Eternatus at minute [[et]] for your power, then face invincible Arceus at minute [[ar]] for time and damage score. '
            'Arceus breaks held items at [[brk]] min, ignores Focus Sash/Protect, scales its speed to yours and one-shots on touch from minute 10.'),
    parts=[
        ('december-update', 'December 31 Arceus overhaul &amp; leaderboard reset', '<p><strong>31 December 2026 (Guilds, hordes and statues):</strong> every run leaderboard (survival times and damage to Arceus on every board) was <strong>reset from scratch</strong> because the new horde scaling, statue Plates and Arceus mechanics are not comparable with older runs (your collection, upgrades and Mastery remain intact, and you can retry the weekly challenge). Reaching Arceus is now much harder due to 5×/8×/10× minute-20 hordes, and Arceus itself gained <strong>Time and Space</strong> (Dialga &amp; Palkia portals from 3:00), <strong>15-second Plate/type swaps</strong> (or absorbing Plates you carry from the ' + a('rifts/#statues', '17 map Legendary statues') + '), <strong>max-HP wounds</strong> with reduced healing, burn/slow/poison vulnerability, a slower <strong>3.5-minute attack-speed ramp</strong> (up from 30 s) and diminishing returns on extreme burst damage.</p><p><strong>Prior December rules still active:</strong> reaching Arceus by January 6 awards 60 candy canes regardless of damage score; Pause → Run stats shows real damage in a <strong>“To Arceus”</strong> column; <strong>solo</strong> Judgment runs locally on your device (server validates elapsed time so slow-motion runs do not rank), while <strong>co-op</strong> Judgment runs on the server with 30-second auto-reconnect and no attack pileup during brief host pauses. In ' + a('events/#december-update', 'Creator tournaments') + ', Eternatus and Arceus arenas sit in the same place for every entrant with post-KO spectating.</p>'),
        ('eternatus', 'Eternamax Eternatus ([[et]]:00)',
         '<p>At minute [[et]]:00 you warp to the <strong>Top of the Tower</strong> (pick up all XP, coins and heals on the ground first—they vanish on warp). Eternamax Eternatus cannot be one-shot (each hit caps at 10% HP, phases cannot be skipped), its attacks deal percentage HP (at most 30% per hit; Protect, Sturdy and Focus Sash <em>do</em> work here), and after 5 minutes it goes fully enraged.</p>'
         + tbl(['Phase', 'Boss HP', 'Attacks &amp; counterplay'], [
             ['Awakening', '100% → 66%', 'Infinite Beam sweep, Sludge Bomb toxic puddles, Dynamax Energy orb rings and close-range Dragon Pulse — keep mid-range circular movement'],
             ['Dynamax Shield', '66% → 33%', '4 <strong>Dynamax Cores</strong> grant immunity; break all 4 (each drops a heal) while dodging alternating lasers and closing red clouds'],
             ['Enraged', '33% → 10%', 'Infinite Spiral, <strong>Dark Night</strong> (step into 1 of the 3 safe circles), double Infinite Beam and Vortex pull (run directly against the pull)'],
             ['Eternamax Beam', '10%', 'Charges for 8 s: destroy the <strong>Eternal Core</strong> to stun Eternatus for 6 s (+50% damage taken); otherwise step into 1 of the 2 safe circles'],
         ])
         + '<p><strong>Win rewards:</strong> +1 ×10 ticket, +[[coins]] PokéCoins, boss loot and your minute-20 ' + a('powers/', 'Mega / Dynamax / Z-Ring / Terastal power') + '. Beating Eternatus on Normal unlocks <strong>Hard</strong> (×1.5 rewards), and beating it on Hard unlocks <strong>Nightmare</strong> (×2 rewards). Falling solo ends the run; in co-op, teammates can revive each other.</p>'),
        ('before', 'Before minute [[ar]]:00',
         ul(['Beat Eternamax Eternatus at [[et]]:00 for a power: Mega Evolution (40 s uptime) or Stellar Terastal (×1.3 all moves) give the highest sustained damage, while Dynamax/Gigantamax gives an emergency double-HP window. See ' + a('powers/', 'all four powers compared') + ' and our ' + a('tier-list/#megas', 'Mega tier list') + '.',
             'Collect every bit of experience, coins and heals on the ground before [[ar]]:00: it disappears when you travel.',
             'Amulet Coin, Exp. Charm and Luck Incense still pay out at the end even if Arceus breaks them; see ' + a('items/', 'all 24 held items') + '.',
             'On Normal the Judgment is unchanged; only the earlier part of the run is easier.'])
         + fig('run-hud')),
        ('attacks', 'Arceus’s attacks by time',
         tbl(['From', 'Attack', 'What to do'], [
             ['0:00', 'Judgment: pillars of light on everyone', 'Step out of the circles'],
             ['0:00', 'Holy Cross: cross-shaped beams to the edge (8 from 0:30)', 'Stand between the arms'],
             ['0:00', 'Divine Wave around Arceus', 'Do not stay next to it'],
             ['0:30', 'Extreme Speed across a marked lane', 'Leave the lane when it is marked'],
             ['1:00', 'Future Sight explodes where you just were', 'Do not retrace your steps'],
             ['1:30', 'Gravity: 4 s at 60% speed, no dash; Arceus stays still while it lasts', 'Move away from it while it cannot chase you'],
             ['2:00', 'Hyper Beam: 16 beams sweep a quarter of the arena', 'Move to the open quarter'],
             ['2:30', 'Plate Judgment: bullets of every type', 'Weave through the gaps'],
             ['3:00', 'Time and Space (added 31 Dec): opens two portals summoning Dialga and Palkia', 'Focus them down—they stay until defeated (~8 s each with high DPS, ~16 s with lower damage)'],
             ['5:00 / 7:00 / 9:00', 'Golden Wheels race around a lane near the edge (5:00), a second lane further in (7:00), and a third lane right along the Hall edge (9:00)', 'Cross through the gaps; a hit takes 35% HP'],
         ])),
        ('rules', 'Rules that end most Judgments',
         tbl(['Rule', 'Detail'], [
             ['Speed', 'Matches your speed after 1 minute, faster than you at 3, 140% of your speed at 10'],
             ['Touch', 'Takes [[touch]]% of your HP; from 10 minutes it knocks you out'],
             ['Items', 'Breaks one held item at [[brk]] minutes (and at 8 if you hold a fourth)'],
             ['Damage', 'Ignores types; damage reduction from Armor, items and upgrades cuts its attacks by at most 30% (only with the 80% maximum); Protect, Sturdy and Focus Sash do not work'],
             ['Wound &amp; healing (31 Dec)', 'Arceus’s hits inflict a wound that also takes a percentage of max HP—unaffected by damage reduction and growing stronger over time—while healing is weaker during his fight'],
             ['Plates &amp; type cycle (31 Dec)', 'Switches Plate and type every 15 seconds unless you carry a Plate from a map Legendary statue (Arceus absorbs your Plate for the whole fight, or cycles through every carried Plate in co-op); fixed 2 Jan 2027: an unfinished statue at minute 30 now crumbles so Arceus arrives on time without that Plate'],
             ['Attack speed &amp; status (31 Dec)', 'Reaches top attack speed after 3.5 minutes (up from 30 s). Burns deal damage, slows cut his movement by 4%, and Poison deals capped max-HP damage; extreme burst damage faces diminishing returns'],
             ['Floor', 'Every 4 s a chunk cracks and falls, up to 30% of the floor; standing on it hurts'],
             ['Chasing &amp; invulnerable moves', 'Run far and it appears in front of you (three jumps in 45 s break the move you flee with); since Dec 13, using Dive, Phantom Force, Dig or Fly 10 times also makes Arceus stop and break that move'],
             ['Co-op', 'The first fall can be revived; a second fall means you are judged and out'],
         ])),
        ('score', '40:00+ survival &amp; damage tips',
         tbl(['Goal', 'Bring', 'Why it works'], [
             ['Survive to 40:00 (0–10 min)', 'Stack Synthesis cards (~18–30), Aqua Ring (4 stacks; take before your 2nd status move), Armor (up to 30% ground-attack cut) &amp; Leftovers (passive 1.5%/s regen)', 'Arceus deals percentage max-HP damage (so extra flat HP cards dilute flat Synthesis healing) and disables on-hit lifesteal including Shell Bell (Nov 13 patch); rely on Synthesis cards, Aqua Ring and passive Leftovers before item breaks at 2/4/6 min'],
             ['Survive past 40:00 (10 min+)', 'Multiple Dash moves (Quick Attack, U-Turn), skip extra Speed cards, stay within 3 tiles of Arceus and never trigger 3 teleports inside 45 s', 'From minute 10 one touch is an instant KO and Arceus scales to 140% of your walk speed (so Speed cards make Arceus faster too, whereas Dash hops are not copied). Past 9 tiles Arceus teleports every 5 s; 3 teleports in 45 s grab you and break a dash move'],
             ['Deal max Arceus damage', 'Top S/A-tier partners (Mewtwo, Deoxys, Solgaleo, Dialga, Spectrier, Palkia), evolved moves + Self-Buff + Debuff (Shadow Ball / Smack Down / Taunt), 60% Crit cap + Focus Orb (85% for 15 s)', 'The leaderboard records actual damage dealt to Arceus (with diminishing returns past very high DPS thresholds since Dec 31); critical hit chance caps at 60% unless boosted by Focus Orb, Brutal Blow caps at 10 cards (+15% each, active against Arceus), and on-hit lifesteal does not heal against Arceus'],
         ]) + '<p><strong>Dodging Hyper Beam &amp; Divine Wave:</strong> never run straight back toward the edge (crossing 9 tiles triggers 5-second teleports). Step sideways out of the orange Divine Wave circle toward arena center, and walk sideways with Hyper Beam’s sweep—or cut tightly behind Arceus’s back when close, where no beams fire.</p>'
            + '<p>By default Arceus cycles Plates every 15 seconds, unless you keep a Plate from one of the ' + a('rifts/#statues', '17 Legendary map statues') + ' to lock its type for the entire Judgment (or cycle through your group’s carried Plates in co-op). At Halloween the witch Gengar takes Arceus’s place. See top damage and survival picks in our ' + a('tier-list/', 'PokéSurvivor Tier List') + ' and ' + a('builds/', 'physical and special builds') + '.</p>'),
    ])

# ---------------------------------------------------------------- mobile (08 F7)
PAGES['mobile/'] = dict(
    updated_iso='2027-01-02',
    format='platform', h1='PokéSurvivor on mobile: Android, iPhone and app',
    desc='Play PokéSurvivor on Android or iPhone in the browser, held in landscape, with no APK: add it to your home screen, keep saves with an account and fix touch and battery settings.',
    answer=('Play in your phone’s browser at pokesurvivor.com, held in landscape; you do not need an APK. For an app icon use “Add to Home Screen”. '
            'Sign up to keep your progress: guest progress is not saved when you leave.'),
    lead=tbl(['Way to play', 'Where', 'Saves', 'Co-op and rankings'], [
        ['Phone browser (recommended)', GAME, 'Online with an account', 'Yes'],
        ['Home-screen app', 'Browser menu → Add to Home Screen', 'Same account as the browser', 'Yes'],
        ['Offline download', '<a href="https://jpter78.itch.io/pokesurvivor" rel="noopener">itch.io</a>: unzip and open index.html', 'Only in that browser', 'No, solo only'],
        ['Native ports (e.g. Poke Survivors by JayElDragon, v7.0+)', 'Third-party builds (separate rules)', 'Separate from pokesurvivor.com', 'Separate'],
    ]),
    parts=[
        ('december-update', 'Keep touch controls clear', '<p>In Settings → In-game interface, move or resize the health display, minimap, moves and orbs. Leave your thumb path clear, then pause to read Run stats without a keyboard.</p><p>Mobile music now uses stereo recordings to avoid crackling in crowded fights. For the regular soundtrack during Christmas, choose No under Settings → Sound → Event music. The December 16 patch also fixed the gradual phone FPS drop introduced on December 14, kept the landscape Prestige “Awesome!” button on screen, prevented notch overlap on the Santa Snorlax chase banner, and made the map redraw immediately if a phone resets its graphics mid-stage.</p><p><strong>New phone-landscape &amp; tablet menu (18 December 2026):</strong> on phones in landscape and on tablets, menu buttons sit closer together, your partner appears taller and larger alongside the latest video thumbnail plus big buttons for <strong>Communities</strong> and the <strong>Forum</strong>, and the game title always displays in full on phones (moving below the top bar at a smaller size if it does not fit beside it).</p>'),
        ('landscape', 'Hold the phone sideways',
         '<p>On an upright phone the game only shows a “Rotate your phone” message; turn it to landscape and the menu appears.</p>'
         + fig('phone-rotate') + fig('phone-landscape')),
        ('touch', 'Touch controls',
         ul(['Put a finger anywhere and drag to move; the joystick appears where you touch.',
             'Tap a move icon to make it the active move, or an orb to use it.',
             'Pause with the top-right button; after beating Eternatus your power has its own button.',
             'In <strong>Guilds</strong> (updated 2 January 2027), you can now walk around the guild hall with the joystick by dragging your finger—tapping where you want to go still works—and tap the Guild boss to check how much time is left and which guilds have already defeated it.',
             'Settings → Controls also lists controller buttons if you connect one.'])
         + '<p>Android and iPhone use the same browser game and the same account.</p>'),
        ('performance', 'Smoother play and less battery',
         fig('graphics')
         + ul(['Settings → Graphics → <strong>Quality: Low</strong> (or Auto, which lowers it when the game stutters).',
               '<strong>Pokémon effects</strong> and <strong>Ground trails</strong>: “Only my partner” or “None” in big fights.',
               '<strong>FPS limit</strong> 60 or 30: the game runs just as fast and the phone stays cooler.',
               'Close other tabs; if moves stop responding, see ' + a('troubleshooting/', 'freezes and lag') + '.'])),
        ('safe', 'Downloads to avoid',
         '<p>PokéSurvivor is free, with no ads or purchases, and the only official website is pokesurvivor.com; the game itself says that anyone asking you to pay is not the creator. An APK from another site is not the creator’s app, and its saves and rules can differ. Moving progress between devices: ' + a('save-and-sync/', 'save and sync checks') + '.</p>'),
    ])

# ---------------------------------------------------------------- save and sync (08 F6)
PAGES['save-and-sync/'] = dict(
    format='fix', h1='PokéSurvivor save and sync: keep your progress',
    updated_iso='2026-12-31',
    desc='Fix missing PokéSurvivor progress: why guest progress is lost, how account saves and runs sync between devices, and what to do when coins, tickets or eggs seem missing.',
    answer='Progress is only kept with an account. If the menu says “Guest mode: not saved”, sign up before you close the game; then log in with the same account on any other device.',
    lead=ol([
        'Look at the partner card in the menu: “Guest mode: not saved” means nothing is kept when you leave. Press <strong>Sign up or log in</strong> now.',
        'Finish the current run normally: coins and tickets from a run arrive when it ends.',
        'On the second device, open pokesurvivor.com and log in with the same name or Google account.',
        'Compare the Pokémon count (for example 1 / 1082) and coins before buying anything.',
        'Stay online while you buy upgrades, pull the gacha or hatch eggs: with an account these need a connection.',
    ]),
    parts=[
        ('symptoms', 'Missing progress: cause and fix',
         tbl(['What you see', 'Likely cause', 'Fix'], [
             ['Everything gone after closing the tab', 'You played as guest', 'Guest progress cannot be recovered; sign up before your next run'],
             ['Old collection on another device', 'Different account, not logged in, or the run was not finished', 'Log in with the same account and finish runs before switching'],
             ['Tickets from a run missing', 'The game closed mid-run', 'They arrive when you come back (since 14 November)'],
             ['Coins came back after buying', 'A purchase was still saving (fixed 15 November)', 'Reload once; purchases now stick'],
             ['Egg from a rift not in the Bag', 'Rift eggs arrive when the run ends', 'Finish the run, then open the Bag'],
             ['Offline download progress not online', 'The itch.io copy saves only in that browser', 'Play online at pokesurvivor.com to use an account'],
             ['Play-page progress not on pokesurvivor.com', 'Our ' + a('play/', 'Play page') + ' loads a third-party edition (pokesurvivor.pro)', 'Use one site for your main progress'],
             ['Cannot open Advent calendar or redeem a gift code', 'Playing as guest, missed that day’s date, or code already used', 'Log in to an online account first; open the Advent calendar from the gift icon in the top bar next to What’s new (boxes 1–24 Dec open on their own date except 1–2 Dec), redeem public codes in Settings → Codes (once per account), or claim weekly and extra creator codes in Communities'],
             ['Active run ended when a Creator tournament started or was cancelled', '18 December 2026 Creator tournament handoff', 'When a Creator tournament starts, any run you were already playing ends and is saved automatically; if a creator cancels a tournament even after it starts, your tournament run ends, is saved and pays out as usual'],
             ['Forgot account password or need to change it', 'Name-and-password account without Gmail recovery, or outdated password (updated 30 December 2026)', 'Open Settings › Account to change your password; if you do not know the current password, confirm with your linked Gmail to set a new one (if no Gmail was linked beforehand, there is no other recovery path)'],
         ]) + fig('account')),
        ('account', 'Protect your account',
         ul(['<strong>Password changes &amp; Gmail recovery (updated 30 December 2026):</strong> open <strong>Settings › Account</strong> to change your password. If you do not know your current password, confirm with your linked Gmail and set a new one. If you play with a name and password, link your Gmail in <strong>Settings › Account</strong> or from the <strong>mailbox</strong>—it is the only way to recover your account if you forget your password.',
             'The login panel also has a “Forgot your password?” link for accounts with Gmail recovery linked.',
             'Do not play the same account in two tabs while buying; the 14 November update fixed items lost that way.',
             'An online account is also required to claim Advent calendar daily gifts (from the top-bar gift icon next to What’s new, 1–24 Dec), redeem ' + a('codes/', 'gift codes in Settings → Codes or Communities') + ', join Creator communities (up to 3; Monday Mailbox rewards) and enter ' + a('events/#december-update', 'Creator tournaments') + '. Creators can tap <strong>“Go to your creator page”</strong> inside Communities to open their dashboard at pokesurvivor.com/creators with the same account.',
             '<strong>Nickname changes (added 4 December 2026):</strong> you can rename your account in Settings → Account — the first change is free, the second costs 1,000,000 PokéCoins, the third 5,000,000, and 10,000,000 each time after that. Since 16 December, if a rename cannot be completed, “Couldn’t change the nickname” also shows the specific reason.',
             '<strong>Official Terms of Service (added 17 December 2026):</strong> linked at the bottom of pokesurvivor.com next to the privacy policy (<a href="https://pokesurvivor.com/terminos/" rel="noopener">Terms of Service</a>). It outlines account and fair-play rules (no cheating, save modification, bots, bug exploits or multi-accounting for coins or leaderboards; in-game coins, tickets, skins and gift codes have no real-world value and cannot be sold) as well as creator-program rules (weekly auto-adjusted tiers and no fake views or sold community codes).',
             'Never share your password; the creator will not ask you to pay.'])
         + fig('menu')),
    ])

# ---------------------------------------------------------------- multiplayer (08 F7)
PAGES['multiplayer/'] = dict(
    format='platform', h1='PokéSurvivor multiplayer: co-op with friends',
    updated_iso='2027-01-02',
    desc='Play PokéSurvivor co-op with up to [[coop]] friends: account requirement, adding friends and rooms, co-op rules for rifts, bosses and Arceus, and fixing lag with the ping display.',
    answer=('Yes: PokéSurvivor has online co-op for up to [[coop]] players. Everyone needs an account on pokesurvivor.com; add friends in the Friends menu, '
            'invite them to a room and the host starts the run. A downed teammate can be revived.'),
    lead=tbl(['Mode', 'Players', 'Account', 'Notes'], [
        ['Co-op room', 'Up to 4', 'Required for everyone', 'Shared run; revive fallen teammates'],
        ['Guilds (added 31 Dec)', 'Guild members', 'Required (create for 1,000,000 coins or join one)', '5 unlockable floors, 4 weekly missions, shared weekly boss, 4-week seasons &amp; guild chat'],
        ['Creator tournament', 'Community members', 'Required (join community first; Tier 3 may require a stream code)', 'Same-map Normal solo run via Communities; ghosts visible on map, rifts, Eternatus &amp; Arceus, spectate survivors with ◀ ▶ after falling, 5 s timers (cards/items random; missed fusion/power lost; evo/form/Move Deleter unchanged) &amp; 30 s pause cap (' + a('events/#december-update', 'full rules') + ')'],
        ['Solo run', '1', 'Optional (guest not saved)', 'Team Rocket casino appears only solo'],
        ['Weekly challenge', '1', '—', 'Same map and Pokémon for everyone, one attempt a week'],
        ['Offline download', '1', '—', 'No co-op'],
    ]),
    parts=[
        ('guilds', 'Guilds: 5 floors, weekly boss, seasons &amp; chat (added 31 December 2026)',
         '<p>You can create a <strong>Guild</strong> for <strong>1,000,000 PokéCoins</strong> or join an existing one with an online account. Design a custom guild emblem—which displays on your profile and on leaderboards—and walk around your guild hall with your Pokémon as new floors unlock with guild level:</p>'
         + tbl(['Guild feature', 'How it works'], [
             ['5 unlockable floors', 'Entrance, Missions, Dormitories, Boss’s Cave and Trophy Garden open progressively as the guild levels up'],
             ['Weekly missions &amp; boss', '4 shared missions every week plus a weekly guild boss that accumulates damage from every member’s runs; tap the guild boss (added 2 Jan 2027) to see how much time is left to defeat it and which guilds have already done so'],
             ['Donations &amp; run gold', 'Members donate to level up the guild, boosting the gold earned in runs as guild level rises'],
             ['4-week seasons', 'Guilds compete across 4-week seasons with a ranking board and seasonal rewards'],
             ['Guild chat &amp; requests', 'Chat with guildmates, request PokéCoins or purple tickets, and send direct co-op play invites'],
             ['Mobile hall controls (2 Jan 2027)', 'On mobile you can now walk around the guild hall with the joystick by dragging your finger; tapping where you want to go still works'],
         ])),
        ('december-update', 'Christmas Chase with up to four players', '<p>Press Christmas Chase in the friends lobby. The group shares three lives and all cane pickups. Stand beside a fallen teammate to revive them sooner than the automatic 12 seconds. A wipe or an escape costs the group a life. Keep someone close to Santa while another player revives.</p>'),
        ('join', 'Start a co-op run',
         ol(['Each player signs up on pokesurvivor.com (guests see “Create an account to play with friends”).',
             'Invite by nickname from <strong>Friends</strong> or the lobby. You can invite someone outside your friends list.',
             'The host creates a room and invites; wait until everyone is in the room.',
             'The host starts the run. If you go down, you can watch a standing teammate (Q / E) while you wait to be revived; after the run, “Play again” keeps the room together.'])
         + fig('friends-account')),
        ('rules', 'How co-op changes a run',
         tbl(['Moment', 'In co-op'], [
             ['Rifts', 'Everyone enters together'],
             ['Legendary statues (31 Dec)', 'When anyone awakens a map Plate statue, far-away teammates are pulled beside them inside the stone colosseum; each player can carry a different Plate and Arceus cycles through them all (fixed 2 Jan 2027: an unfinished statue at minute 30 crumbles so Arceus arrives on time without that Plate)'],
             ['Eternatus (20:00)', 'You can revive each other; solo, a fall ends the run'],
             ['Judgment of Arceus', 'The first fall can be revived; a second fall means you are judged and out. In groups the server still runs Judgment (unlike solo, which returned to local device execution on 17 December 2026) so one player’s connection does not slow Arceus down for everyone else; since 25 December 2026, brief host connection drops that pause the game no longer let Arceus pile up attacks that land all at once on reconnect'],
             ['Munchlax event', 'Its gift appears at each player’s feet, one each'],
             ['Upgrades', 'Everyone brings their own Pokémon’s upgrades'],
             ['Wardrobe auras', 'Since 28 December 2026, each Pokémon’s aura setting in the Wardrobe (default, prestige only or mastery only) is also visible to your co-op group'],
         ])),
        ('lag', 'Fix lag and stuck rooms',
         fig('graphics')
         + ul(['Turn on <strong>Settings → Graphics → Show ping</strong>: green below 100 ms, yellow up to 200 ms, red above. The player with the best connection should host.',
               'Lower Quality and set Pokémon effects to “Only my partner” if everyone stutters in big fights.',
               'If the host switches tabs or stops responding, the others wait 30 seconds; after that the host passes to another player and the run goes on. Keep the game tab in front. If you yourself are away longer than the group waits (about one minute), your run ends with what you had; rewards earned while the game is hidden, locked or offline go to the group, not to you.',
               'A host leaving after everyone picked a card no longer freezes the run, and “X is choosing…” stuck screens were fixed on 14 November: reload once if you still see one. Since 18 November, co-op no longer shows “reconnecting…” forever after a host change. <strong>Group play host-transfer fix (9 December 2026):</strong> if the host leaves in the middle of a horde, the run no longer breaks for the player who takes over — it now carries on normally.',
               '<strong>Real damage &amp; laggy co-op fixes (3 &amp; 13 December 2026):</strong> non-host final summary “Damage” no longer spikes under lag, and since December 13 both F3 and pause totals count real damage (excluding overkill) while laggy co-op no longer lets the run clock go backwards or desync Arceus’s Judgment timer between players.',
               '<strong>Room fallback &amp; group stability fixes (16 &amp; 25 December 2026):</strong> if the main room server cannot be reached from your region (“Couldn’t create the room” / “Couldn’t join the room”), the game now tries the alternate address right away and states the reason if it still fails. Teammates who miss the Eternatus signal during a brief drop are still moved into the fight, downed players no longer gain phantom HP from Vigor, Health Mochi or evolving, and if the host falls in Arceus’s Judgment, off-server teammates are still attacked while off-server damage no longer counts for the leaderboard. Since <strong>25 December 2026</strong>, if the host’s connection drops briefly during a group Arceus fight and pauses the game, Arceus stops casting attacks while paused so they no longer all land at once when the connection comes back.',
               'More fixes: ' + a('troubleshooting/', 'loading, freezes and lag') + '.'])),
    ])

# ---------------------------------------------------------------- troubleshooting (08 F6)
PAGES['troubleshooting/'] = dict(
    format='fix', h1='PokéSurvivor not working: freezes, lag and loading',
    updated_iso='2027-01-02',
    desc='Fix PokéSurvivor not loading, freezing or lagging: graphics settings that cut stutter, phone orientation, co-op ping, and what to try when a run or room gets stuck.',
    answer='Most stutter and freezes go away with lower graphics settings. Reload pokesurvivor.com in its own tab, then set Quality to Low and Pokémon effects to “Only my partner”.',
    lead=ol([
        'Open pokesurvivor.com in its own browser tab and wait for the title screen.',
        'Settings → Graphics: set <strong>Quality</strong> to Low (or Auto), <strong>Pokémon effects</strong> and <strong>Ground trails</strong> to “Only my partner”.',
        'Turn on <strong>Show FPS</strong>; in co-op also <strong>Show ping</strong> to see whether it is your device or the connection.',
        'On a phone, hold it in landscape, close other tabs and set an FPS limit of 60 or 30.',
        'If a run is stuck on a choice screen, reload: progress from finished runs is saved with an account.',
    ]),
    parts=[
        ('december-update', 'Wrong starter move or stale Prestige progress?', '<p>Missing items after Christmas Chase? Check your Bag before buying them again. The December 12 fix restored lost items and stopped retries from consuming the starting item.</p><p>Reopen Upgrades after a run to refresh the defeat count. The December fix also restores your selected starting move. For controller conflicts select the active controller, then press the right stick or M to switch between automatic and manual aim.</p>'),
        ('symptoms', 'Symptom, cause and fix',
         tbl(['Symptom', 'Likely cause', 'Fix'], [
             ['Black or blank screen', 'Page still loading or blocked', 'Reload in its own tab; disable extensions that block scripts'],
             ['Only “Rotate your phone” shows', 'Phone held upright', 'Turn the phone to landscape'],
             ['Menu works but you cannot move', 'Changed key bindings or touch outside the game', 'Settings → Controls; drag inside the game area'],
             ['Stutter or visual clutter in big fights, bosses or Arceus', 'Too many overlapping attacks and particles', 'Quality Low, effects “Only my partner”, trails “None”, and lower attack opacity sliders under Settings → Accessibility (yours, teammates’ and enemies’)'],
             ['Solo Arceus run stutters, showed “Connecting to Arceus…” or did not count for the leaderboard', '17 December 2026 solo local Judgment &amp; server time check', 'Reload pokesurvivor.com: solo Arceus’s Judgment now runs locally on your device without network stutters while the server checks elapsed time; if low FPS makes the fight run in slow motion, lower Quality and effects so the run counts for the leaderboard (co-op Judgment remains server-run)'],
             ['Phone gets hot, battery drains', 'Uncapped frame rate', 'FPS limit 60 or 30'],
             ['Only co-op is slow', 'Host connection', 'Show ping; let the player with green ping host'],
             ['“Couldn’t create the room” or “Couldn’t join the room”', 'Primary room server unreachable from your region (fixed 16 December 2026)', 'Reload pokesurvivor.com so the game tries the alternate room server automatically; if it still fails, the error message now explains why'],
             ['Phone FPS gradually sinks until near-freeze, or map goes blank mid-stage', 'Mobile performance / graphics-context reset bug (fixed 16 December 2026)', 'Reload pokesurvivor.com; gradual FPS decay since 14 Dec is fixed and floors, Dynamax rubble and Team Rocket’s balloon now redraw immediately after a graphics reset'],
             ['Co-op paused for everyone', 'The host switched tabs or lost connection', 'Keep the game tab in front; after 30 seconds the host passes to another player'],
             ['Arceus attacks all land at once after a brief co-op host disconnect', 'Group Judgment pause bug (fixed 25 December 2026)', 'Reload pokesurvivor.com: while the game is paused during a brief host connection drop, Arceus no longer keeps casting attacks that pile up when the connection returns'],
             ['Finished enemies stay standing and soak hits in laggy co-op', 'Non-host lag desync (fixed 3 December 2026)', 'Reload pokesurvivor.com so defeated enemies drop immediately on your screen and attacks move to the next target; check Show ping if lag continues'],
             ['Damage numbers look lower than before (or spiked to millions in co-op)', '3 December 2026 real-damage counting', 'Pause and end-of-run Damage now counts only HP actually taken off enemies (no overkill), and the host counts hit-by-hit damage for every co-op player; reload if an older tab still shows inflated co-op totals'],
             ['Advent calendar shows only day numbers (missing gift boxes)', 'Ad blocker hiding calendar boxes (fixed 2 December 2026)', 'Reload pokesurvivor.com to load the 2 December fix (since 18 December the Advent calendar is the gift icon in the top bar next to What’s new); if boxes still fail to appear, pause ad-blocking extensions on pokesurvivor.com'],
             ['Run ended, choice skipped or picked itself, pause resumed or join asked for a code in a Creator tournament', '18–25 December 2026 Creator tournament rules', 'Tier 3 tournaments can require a stream join code; starting a tournament ends and saves any other active run; level-up cards and items pick one at random after 5 s; since 25 December, fusions, powers, evolutions, forms and the Move Deleter also get 5 s (down from 10) and give nothing if you do not choose (fusion and power are lost, evolution and form stay as they are, Move Deleter changes nothing), and pausing ends after 30 s; falling switches to spectating survivors (◀ ▶ or list, summary anytime); last survivor wins automatically, and creator-cancelled runs still save and pay out'],
             ['Creator’s extra code missing in the Communities window', 'Communities display bug (fixed 28 December 2026)', 'Reload pokesurvivor.com: a creator’s extra code now appears inside the game’s Communities window next to the weekly Code of the week'],
             ['Golden Mastery aura hides a Pokémon’s Prestige colours', 'Default combined aura display (selector added 28 December 2026)', 'Open the Wardrobe to choose which aura each Pokémon shows—default, prestige only or mastery only; your co-op group sees your choice too'],
             ['Forgot password or want to change an account password', 'Password &amp; Gmail recovery flow (added 30 December 2026)', 'Open Settings › Account to change your password, or confirm with your linked Gmail to set a new one; link Gmail in Settings › Account or from the mailbox if you use a name and password, as it is the only way to recover a forgotten password'],
             ['Arceus did not appear at minute 30 while a map statue was active', 'Unfinished Legendary statue delaying Judgment (fixed 2 January 2027)', 'Reload pokesurvivor.com: any statue still unfinished at minute 30 now crumbles automatically so Arceus arrives on time, without that Plate'],
             ['Pokédex shows nothing when “Shiny” and “Missing” filters are both on', 'Combined filter bug (fixed 2 January 2027)', 'Reload pokesurvivor.com: enabling both the “Shiny” and “Missing” filters in the Pokédex now lists the Pokémon you are still missing as shiny'],
             ['Enemies freeze at the screen edge', 'Very unusual window shape', 'Return the window to a normal size'],
         ]) + fig('graphics')),
        ('stuck', 'Stuck runs and rooms',
         ul(['“X is choosing…” forever in co-op: fixed 14 November; reload if it still happens.',
             'The host left mid-run (including mid-horde): the 9 December 2026 Group play fix resolved runs breaking for the player who takes over as host; the run now carries on normally.',
             'Tickets from a run that closed halfway arrive when you come back.',
             'Saves and missing progress: ' + a('save-and-sync/', 'save and sync checks') + '; co-op setup: ' + a('multiplayer/', 'friends and co-op') + '.'])
         + fig('run-hud')),
        ('report', 'Report a bug to the creator',
         '<p>Use the Support and Discord links inside the game menu at ' + GAME + '. Give your browser and device, the run time on the screen and what you pressed just before the problem.</p>'),
    ])

# ---------------------------------------------------------------- Spanish mobile
PAGES['es/mobile/'] = dict(
    updated_iso='2027-01-02',
    format='platform', h1='PokéSurvivor en móvil: jugar y descargar',
    answer=('Juega en el navegador del móvil en pokesurvivor.com, en horizontal; no necesitas APK. Para tener un icono usa «Añadir a pantalla de inicio». '
            'Crea una cuenta para guardar: el progreso de invitado no se guarda al salir.'),
    lead=tbl(['Forma de jugar', 'Dónde', 'Guardado', 'Cooperativo'], [
        ['Navegador del móvil (recomendado)', GAME, 'En línea con cuenta', 'Sí'],
        ['App en pantalla de inicio', 'Menú del navegador → Añadir a pantalla de inicio', 'La misma cuenta', 'Sí'],
        ['Descarga sin conexión', '<a href="https://jpter78.itch.io/pokesurvivor" rel="noopener">itch.io</a>: descomprime y abre index.html', 'Solo en ese navegador', 'No'],
        ['Ports nativos (p. ej. Poke Survivors de JayElDragon, v7.0+)', 'Versiones de terceros (reglas propias)', 'Aparte de pokesurvivor.com', 'Aparte'],
    ]),
    parts=[
        ('december-update', 'Deja espacio para los pulgares', '<p>En Ajustes, abre la interfaz de partida y cambia el tamaño o la posición del minimapa, la barra de vida y los movimientos. Para consultar el daño por segundo sin teclado, abre las estadísticas desde la pausa.</p><p>En el móvil, la música ahora se reproduce en estéreo a partir de grabaciones para evitar cortes. Si prefieres la banda sonora habitual en Navidad, desactiva la música de eventos en los ajustes de sonido. El parche del 16 de diciembre también corrigió la caída progresiva de FPS en móviles, ajustó en horizontal la pantalla de Prestigio y el aviso de Persecución en teléfonos con notch, y redibuja el mapa al instante si el móvil reinicia los gráficos a mitad de fase.</p><p><strong>Nuevo menú en móvil horizontal y tablet (18 de diciembre de 2026):</strong> los botones del menú van más juntos, tu compañero se muestra más alto y grande junto a la imagen del último vídeo y botones grandes para <strong>Communities</strong> y el <strong>Foro</strong>. En móviles, el título siempre aparece completo (si no cabe junto a la barra superior, pasa debajo en un tamaño más pequeño).</p>'),
        ('horizontal', 'Gira el móvil',
         '<p>Con el móvil en vertical solo aparece «Rotate your phone»; gíralo a horizontal y verás el menú.</p>' + fig('phone-rotate') + fig('phone-landscape')),
        ('controles', 'Controles táctiles',
         ul(['Pon el dedo en cualquier sitio y arrastra para moverte; el joystick aparece donde tocas.',
             'Toca un movimiento para activarlo o un orbe para usarlo.',
             'Pausa con el botón de arriba a la derecha.',
             'En los <strong>gremios (Guilds)</strong> (actualizado el 2 de enero de 2027), en móvil ya puedes caminar con el joystick arrastrando el dedo—tocar adónde quieres ir sigue funcionando—y tocar al jefe del gremio para ver cuánto tiempo queda para derrotarlo y qué gremios ya lo consiguieron.',
             'El juego también admite mando: revisa Ajustes → Controles.'])),
        ('rendimiento', 'Más fluido y menos batería',
         ul(['Ajustes → Gráficos → <strong>Calidad: Baja</strong> (o Auto).',
             '<strong>Efectos</strong> y <strong>rastros</strong>: «Solo mi compañero» o «Ninguno».',
             '<strong>Límite de FPS</strong> 60 o 30: el juego va igual de rápido y el móvil se calienta menos.'])
         + fig('graphics')),
        ('seguro', 'Descargas que evitar',
         '<p>PokéSurvivor es gratis, sin anuncios ni compras, y la única web oficial es pokesurvivor.com: si alguien te pide pagar, no es el creador. Un APK de otra web no es la app del creador y puede tener otro guardado y otras reglas. Consulta también los ' + a('es/codes/', 'códigos de regalo activos de PokéSurvivor') + ' y la guía en inglés: ' + a('mobile/', 'PokéSurvivor on mobile') + '.</p>'),
    ])

# ---------------------------------------------------------------- Chinese beginner guide
PAGES['zh/beginners-guide/'] = dict(
    updated_iso='2026-12-26',
    format='beginner', h1='PokéSurvivor 中文入门攻略',
    answer='打开 pokesurvivor.com，在设置里把语言改成简体或繁体中文，选好伙伴后只管移动躲避：当前招式会自动攻击。每次升级选一张卡，[[evo1]] 级和 [[evo2]] 级可选择是否进化；想保留进度先注册账号，访客进度离开就会丢失。',
    lead=ol([
        f'打开 {GAME}，手机请横屏。点“Sign up / Log in”注册或登录；访客（Guest）进度不保存。',
        '回答几个性格问题，接受推荐伙伴，或点 <strong>Change</strong> 换一只。',
        '设置（右上角齿轮）→ Graphics → Language 选 简体中文 或 繁體中文，游戏会重新载入。',
        '点 <strong>Play</strong>，选 Normal。WASD 或方向键移动，1–4 或 Q/E 切换当前招式，Esc 暂停。',
        '每次升级从四张卡里选一张：新招式、已有招式升级，或属性加成。',
        '[[evo1]] 级和 [[evo2]] 级会问是否进化，不进化也会涨属性。',
        '结束后用 PokéCoins 在 Upgrades 里给主力伙伴买 Magnet、Vitality、Strength。',
    ]),
    parts=[
        ('december-update', '想要的招式一直不出怎么办', '<p>升级招式和蛋招式可以从卡牌中获得。若伙伴靠招式学习器或教学才能学会该招式，先去变隐龙商店查找对应的学习器，商店的学习器图鉴共收录 247 种。当天没上架想要的学习器时，可以花 50,000 金币换一批，换出另外 8 种。每天最多换 3 次，只影响自己的商店。每过五分钟，敌人数量再增加 10%。暂停后查看本局统计（默认 F3），对比每秒伤害再决定强化哪一招。</p><p><strong>12 月 18–25 日创作者社区与锦标赛变动：</strong>主菜单新增 <strong>Communities</strong> 按钮，可加入最多 3 个创作者社区一键领取每周礼包码及创作者额外码（详见' + a('zh/codes/', '中文兑换码 / 兌換碼汇总') + '）并报名创作者锦标赛（Normal 单人同图开局，Tier 3 锦标赛可设直播口令；裂隙、无极汰那与阿尔宙斯大厅全员同场地可见，阵亡后可按 ◀ ▶ 或列表观战存活玩家；升级卡与物品 5 秒未选自动随机选取，12 月 25 日起融合/力量/进化/形态/忘招师同样缩短至 5 秒且超时不给选择——融合与力量直接丢失，进化与形态保持原样，忘招师不做改动；暂停限时 30 秒）；12 月倒数日历位于顶部栏 What’s new 旁的礼物图标。</p>'),
        ('language', '把游戏切换成中文',
         '<p>游戏自带 简体中文 和 繁體中文：设置 → Graphics 最上面的 Language 一栏，选好后游戏会重新载入，不需要第三方汉化。</p>' + fig('graphics-language')),
        ('controls', '操作',
         tbl(['操作', '键盘', '手机（横屏）', '手柄'], [
             ['移动', 'WASD 或方向键', '在任意位置拖动，摇杆出现在手指处', '左摇杆或十字键'],
             ['切换当前招式', '1–4，或 Q / E（Tab）', '点招式图标', 'LB / RB'],
             ['使用宝珠', '5–8', '点宝珠', 'X'],
             ['暂停', 'Esc', '右上角按钮', 'Start'],
         ]) + '<p>所有按键都能在 设置 → Controls 里改，每个动作可设两个键。</p>'),
        ('cards', '升级卡怎么选',
         '<p>卡片会标明招式是物理（Physical）还是特殊（Special），并提示与伙伴的契合度，例如“With Scorbunny it deals 84%: it hits harder with physical moves”。优先拿伙伴强项那一边的招式。</p>'
         + fig('levelup-physical')
         + ul(['前几级先拿第二个同侧伤害招式，再升级主力招式。',
               '招式升到 5 级并拿到它要求的属性卡（Power、Vigor、Reflexes、Sprint 等）后，会出现金色进化卡，例如 Tackle 配 Vigor，Surf 配 Sprint。',
               'Harden、Agility、Swords Dance、Nasty Plot 不造成伤害，只在作为当前招式时生效，等攻击招式成型后再拿。同时提升攻击与特攻的效果（如 Charge）在局内会显示为 <strong>“ATK+SP.ATK”</strong>。',
               '<strong>暴击率上限为 60%：</strong>达到上限后暂停统计会明确标出，且 <strong>Critical Eye</strong> 卡牌不再出现。',
               '物理伙伴配 Swords Dance，特殊伙伴（如超梦 Mewtwo）配 Nasty Plot。详细构筑见 ' + a('builds/', '英文构筑指南') + '。'])),
        ('run', '一局里会发生什么',
         tbl(['时间', '事件', '做什么'], [
             ['[[cal_zh]] 分钟', '日历 Boss', '击败必掉道具，1/3 概率给 ×10 抽卡券'],
             ['[[rift_main_zh]] 分钟', '裂隙（传说宝可梦）', '获胜得 ×10 抽卡券和一个羁绊（Bond）'],
             ['[[et]] 分钟', '无极巨化 无极汰那', '获胜选一种力量（超级进化、极巨化等）'],
             ['[[rift_last]] 分钟', '最后一个裂隙', '只有错过之前的裂隙才给羁绊'],
             ['[[ar]] 分钟', '阿尔宙斯的审判', '无法击败，按存活时间和伤害计分'],
         ]) + fig('run-hud')),
        ('save', '保存进度',
         '<p>菜单伙伴卡上写着 “Guest mode: not saved” 时，关闭页面进度就会丢失。注册账号后进度保存在云端，可在其他电脑或手机登录继续；一局获得的金币和抽卡券在这局结束时到账。换设备前请看 ' + a('save-and-sync/', '存档与同步（英文）') + '。</p>'
         + fig('upgrades', 'Upgrades 里的永久升级只对当前这只宝可梦生效。')),
    ])


def apply(pages):
    """Replace the old evidence-led bodies with the v3.20 pages above."""
    for page in pages:
        new = PAGES.get(page['slug'])
        if not new:
            continue
        page['answer'] = fill(new['answer'], RULES)
        page['lead'] = fill(new.get('lead', ''), RULES)
        page['parts'] = [(i, fill(t, RULES), fill(b, RULES)) for i, t, b in new['parts']]
        page['sources'] = []
        page['diagram'] = None
        page['format'] = new['format']
        page['h1'] = new['h1']
        page['updated'] = long_date(max(new.get('updated_iso', '2026-11-16'), RULES['changed']))
        if new.get('desc'):
            page['desc'] = fill(new['desc'], RULES)
        page['language'] = page.get('language', '')
        import re
        first = re.search(r'/assets/poke-survivor/(game/[^"]+\.webp)', new.get('lead', '') + ''.join(x[2] for x in new['parts']))
        if first:
            page['image'] = first[1]
    return pages
