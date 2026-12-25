"""December 25, 2026 PokeBonk completion:
- CREATE /pokebonk/achievements/ (all 196 permanent + 7 hidden secret + 63 daily/weekly + Research Notebook)
- CREATE /pokebonk/controller/ (native Xbox/PS/Switch setup, bindings, dead zone, Orbs & browser fixes)
- CREATE /pokebonk/moltres/ (unlock gates, 3-phase Rocky Desert boss counterplay, kit & Shiny pity)
- CREATE /pokebonk/shiny/ (exact v0.11.48 client odds, 5 permanent Shiny Perks, Classic Shinies, Shiny Run & pity)
- UPDATE /updates/, /season-5/, /items-vitamins/, /lab/, /troubleshooting/, /build-codes/, /cheats/,
  /steam-deck/, /mobile/, /articuno/, /zapdos/, /wardrobe-mastery-looks/, /unlocks/ to v0.11.48.
"""
from html import escape as e
import re

DATE = 'December 25, 2026'
VERSION = 'v0.11.48'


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
    """Render a compact horizontal strip of local 96x96 game portraits (shown at 64x64, no upscaling)."""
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


def apply_buquan_dec25(ctx):
    P, pages, article, table, section, ext = (
        ctx['P'], ctx['PAGES'], ctx['article'], ctx['table'], ctx['section'], ctx['ext']
    )
    old_date, old_ver = ctx['DATE'], ctx['VERSION']
    ctx['DATE'], ctx['VERSION'] = DATE, VERSION

    # =========================================================================
    # 1. CREATE /pokebonk/achievements/
    # =========================================================================
    secret_table = table(
        ['Secret achievement', 'Exact unlock condition (v0.11.48)', 'Reward', 'Fastest way to trigger'],
        [
            ('Jackpot!', 'Hit three 7s on the Team Rocket Casino slot machine', '300', 'Farm Pokédollars in a Classic run and hold E (or gamepad Interact) at the slot machine to spin continuously until three 7s land'),
            ("Gengar's Curse", 'Suffer 15 Gengar curses in a single run', '300', 'Run a tanky or high-regen partner (Bulbasaur / Snorlax / defensive items) so you survive 15 curse hits inside one run instead of resetting'),
            ('Bonk!', 'Finish off a Guardian or Legendary with a Leek «Bonk!»', '300', 'Pick up Leek early, build around its proc and kite the Guardian or shrine Legendary at low HP so the Leek Bonk lands the killing blow'),
            ('Saw it coming', 'Fall to Alakazam', '200', 'Let an Alakazam enemy or boss knock you out; avoid auto-Revive items if you only want to tick this secret quickly'),
            ('Machine malfunction', "Create MissingNo. in Bill's Machine", '300', 'Bring two max-level moves to Bill’s Machine when a glitch/unrelated fusion outcome is offered to trigger the MissingNo. result'),
            ('A bite!', 'Fish up a Gyarados with the Old Rod', '300', 'Equip or use the Old Rod item/encounter until the rare Gyarados fish pull triggers'),
            ('Return to sender', "Send Mewtwo's own Shadow Ball back at it", '300', 'Fight Mewtwo in Classic and time a reflect/deflect interaction on its Shadow Ball projectile so it rebounds into Mewtwo'),
        ]
    )

    cat_table = table(
        ['Achievement category (v0.11.48)', 'Count', 'What it tracks'],
        [
            ('Collection', '42', 'Pokédex milestones (151 Kanto seen, Johto/Hoenn families), catching League partners and Shinies'),
            ('Adventure', '29', 'Classic map clears (Viridian through Hoenn), win streaks (1 to 1,000 wins) and regional map sweeps'),
            ('Combat', '29', 'KO totals, elemental reactions in one run or lifetime, status totals and damage milestones'),
            ('Boss', '26', 'Defeating Guardians, Kanto/Johto/Hoenn Legendaries and boss-specific encounter challenges'),
            ('Feat', '21', 'Single-run constraint challenges (few items, no vitamins, high-speed clears and special feats)'),
            ('Team', '16', 'Playing varied species across regions, co-op teamwork, revives and clan/team goals'),
            ('Difficulty', '10', 'Clearing maps on Hard and Nightmare tiers across regions'),
            ('Rift', '8', 'Opening Rifts with Incense, sealing Fused/Mythic Rifts and collecting Relics'),
            ('Secret (hidden)', '7', 'Hidden triggers listed above; shown as "Secret achievement: keep playing to discover it" until earned'),
            ('Fusion', '4', 'Combining max-level moves at Bill’s Machine and discovering fusion combos'),
            ('Endless', '4', 'Survival and late-minute endurance milestones'),
        ]
    )

    ach_strip = _portrait_strip([
        (83, "Farfetch'd", 'Leek «Bonk!» finishing blow unlocks Bonk!', "Farfetch'd icon for the Bonk! secret achievement"),
        (92, 'Gastly line', 'Survive 15 Gengar curses in one run', 'Gastly icon for Gengar Curse secret achievement'),
        (129, 'Magikarp line', 'Fish up Gyarados with Old Rod for A bite!', 'Magikarp icon for Old Rod Gyarados secret achievement'),
        (150, 'Mewtwo', 'Reflect Shadow Ball for Return to sender', 'Mewtwo icon for Return to sender secret achievement'),
    ])

    ach_faq = [
        (
            'How many Secret Achievements are in PokeBonk?',
            'PokeBonk v0.11.48 has 7 hidden Secret Achievements in the Secret category: Jackpot!, Gengar\'s Curse, Bonk!, Saw it coming, Machine malfunction (MissingNo.), A bite! (Old Rod Gyarados) and Return to sender (reflecting Mewtwo\'s Shadow Ball).',
        ),
        (
            'Why did a constraint or Mastery Looks achievement not unlock?',
            'Few-items and no-vitamins feats track everything you carried at any point during the run, not just what remained at the end. As clarified in v0.11.45, Looks achievements asking for a percentage of damage count only your moves\' damage, and Training Grounds or Unown Glyph runs do not count.',
        ),
        (
            'What is Research Progress in PokeBonk?',
            'Research Progress refers to the Research Notebook inside Pokédex+. Completing a Pokémon family\'s research unlocks any member of that line as a profile avatar, and finishing families of a type unlocks that type\'s profile frame.',
        ),
    ]
    ach_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in ach_faq)

    article(
        'achievements',
        'PokeBonk Achievements & Secret Achievements Guide (v0.11.48)',
        'PokeBonk Achievements & Secret Achievements',
        'All 7 hidden Secret Achievements in PokeBonk (v0.11.48), 196 permanent achievements across 11 categories, 63 daily/weekly tasks and Research Notebook unlocks.',
        'PokeBonk v0.11.48 includes 196 permanent achievements across 11 categories—highlighted by 7 hidden Secret Achievements—plus 63 rotating Daily (36) and Weekly (27) tasks for Stardust. Below are all 7 secret triggers directly from the v0.11.48 client, the full category breakdown, and how Research Notebook progress works.',
        [
            ('secret-achievements', 'All 7 hidden Secret Achievements (v0.11.48)',
             secret_table + ach_strip +
             '<p>Until unlocked, these seven entries display only <em>"Secret achievement: keep playing to discover it."</em> Six reward 300 and <strong>Saw it coming</strong> rewards 200. Unlike League partner unlocks, these live in the main <strong>Achievements</strong> menu rather than the League roster screen.</p>'),
            ('categories', 'All 196 permanent achievements by category',
             '<p>Besides the 7 hidden secrets, the v0.11.48 client tracks <strong>189 visible permanent achievements</strong> (196 total across 11 categories). Some achievements also grant profile titles, avatar frames or cosmetic unlocks.</p>'
             + cat_table +
             '<ul>'
             '<li><strong>Carry-history rule for constraint feats:</strong> Few-items and no-vitamins achievements check what you held at any point in the run, not just your final inventory—selling an item late does not reset the check.</li>'
             '<li><strong>Damage-share rule for Looks (v0.11.45):</strong> Mastery Looks challenges that require a percentage of total damage count <strong>only your moves\' damage</strong>.</li>'
             '<li><strong>Runs that do not count:</strong> <a href="/pokebonk/cheats/#training-grounds">Builds → Training Grounds</a>, runs flagged by Anticheat 2.0, and Free Classic runs with Unown Glyphs do not grant leaderboard medals or normal achievement progress.</li>'
             '</ul>'),
            ('daily-weekly', '63 Daily & Weekly tasks for fast Stardust',
             '<p>Alongside permanent achievements, v0.11.48 rotates <strong>36 Daily tasks</strong> and <strong>27 Weekly tasks</strong> covering KOs, runs played, Poké Balls opened, gold rocks smashed, minutes survived, Pokédollars earned, Daily Mutation, Karate Dojo trials, Ultimates cast and Rifts opened with Incense.</p>'
             '<p>Claiming your Daily Reward on consecutive days builds a streak multiplier up to <strong>×5 Stardust</strong>. Combine daily/weekly tasks with <a href="/pokebonk/lab/#stardust-farm">Lab Stardust farming</a> to unlock your 4th Move slot (1,275 Stardust) quickly.</p>'),
            ('research-notebook', 'Research Notebook progress & Mastery Looks',
             '<p>Searching for <strong>PokeBonk research progress</strong>? Open <strong>Pokédex+</strong> and select the <strong>Research Notebook</strong>. Research tracks each evolutionary family you play and master:</p>'
             '<ul>'
             '<li><strong>Avatars:</strong> Finishing a family unlocks any Pokémon in that evolutionary line as your trainer profile avatar.</li>'
             '<li><strong>Type frames:</strong> Completing families sharing a type unlocks that type\'s profile frame.</li>'
             '<li><strong>Cosmetic only:</strong> Research Notebook rewards are visual customizations, while gameplay combat bonuses come from the <a href="/pokebonk/lab/">Lab</a> and <a href="/pokebonk/shiny/#shiny-perks">permanent Shiny Perks</a>.</li>'
             '</ul>'
             '<p>For partner-specific skin unlocks (Magma, Game Boy, Galaxy, Holographic and Spectral), see <a href="/pokebonk/wardrobe-mastery-looks/">Wardrobe &amp; Mastery Looks →</a>. For character unlock conditions, check <a href="/pokebonk/unlocks/">League Unlocks →</a>.</p>'),
            ('megabonk-note', 'Looking for Steam Megabonk secret achievements?',
             '<p>PokeBonk is Charcher\'s free browser fan game at ' + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') +
             '. If you meant the separate Steam game <strong>Megabonk</strong> (vedinad), browse the <a href="/guides/">Megabonk Guides &amp; Secrets hub →</a> instead.</p>'),
            ('faq', 'PokeBonk Achievements FAQ', ach_faq_html),
        ],
        [],
        [
            ('unlocks/', 'All League unlock requirements'),
            ('wardrobe-mastery-looks/', 'Wardrobe & Mastery Looks checks'),
            ('shiny/', 'Exact Shiny odds & 5 Shiny Perks'),
            ('lab/#stardust-farm', 'Stardust farming & Lab priority'),
        ],
    )
    _finalize_new_page(pages[P + 'achievements/'], '/assets/pokebonk/portraits/083.png', 'other')

    # =========================================================================
    # 2. CREATE /pokebonk/controller/
    # =========================================================================
    pad_support_table = table(
        ['Platform / device', 'Controller support (v0.11.48)', 'Key setup step'],
        [
            ('Desktop browser (Chrome, Edge, Firefox, Safari)', 'Native Gamepad API (Xbox, PlayStation, Switch, generic)', 'Plug in or pair pad, click the game canvas and press any button; edit bindings in Settings → Controls'),
            ('Official desktop app (Windows, macOS, Linux)', 'Native controller support', 'Connect pad before or during menus; Linux recognition improved in v0.11.x'),
            ('Steam Deck', 'Native gamepad support in browser & Linux app', 'v0.11.x prevents trackpads from stealing gamepad focus (<a href="/pokebonk/steam-deck/">Steam Deck guide →</a>)'),
            ('Android & iPhone / iPad', 'Bluetooth gamepads supported in mobile browser & Android app', 'Pair controller first, then tap once inside the game; touch controls hide automatically when pad input activates (<a href="/pokebonk/mobile/">Mobile guide →</a>)'),
        ]
    )

    pad_bindings_table = table(
        ['Action', 'Default controller input (v0.11.48)', 'Notes & rebinding'],
        [
            ('Move / Menu navigation', 'Left Stick (and D-pad in menus)', 'Enable "D-pad moves the Pokémon" in Settings → Controls if you want D-pad walking during runs'),
            ('Camera / Big Map cursor', 'Right Stick', 'Moves camera in runs; moves the marker cursor when Big Map is open'),
            ('Jump / Confirm in menus', 'Bottom face button (A / Cross)', 'Menu Confirm can be rebound separately from Jump so jumping never picks an upgrade accidentally'),
            ('Dash / Back in menus', 'Right face button (B / Circle)', 'In mid-air performs ground dive; closes open windows in menus'),
            ('Interact / Slot machine / Rifts', 'Interact button (configurable in Keys)', 'Opens Rifts, talks/picks up, and spins Rocket Casino slot machine continuously when held'),
            ('Ultimate & Mega/Max Form', 'Dedicated Ultimate & Form buttons', 'Both fully rebindable in Settings → Controls'),
            ('Bag (Pending level-ups)', 'Bag button (rebindable; L3 in Expedition)', 'Tap to open pending level-up cards; hold to toggle saving/holding level-up windows (Free Classic only)'),
            ('Release / Orbs / Signal Wheel', 'Release button (L3 for Signal Wheel / Alpha)', 'v0.11.37: Orbs use the Release button; hold L3 for the co-op Signal Wheel; tap to ping'),
            ('Big Map & Pause', 'R3 (Big Map, or rebind to Select) · Start (Pause)', 'With Big Map open, Right Stick aims and your mark button drops or removes a pin'),
            ('Level-up Reroll / Skip / Banish', 'Dedicated contextual buttons', 'Hold-direction guard prevents cursor from sliding onto bottom buttons when the level-up screen opens'),
        ]
    )

    pad_fix_table = table(
        ['Symptom', 'Likely cause (v0.11.48)', 'Fix'],
        [
            ('Controller not detected at all', 'Browser requires a user button press after focus, or "Use controller" is turned off', 'Click inside the game window, press A/Start, then check Settings → Controls → Use controller is On'),
            ('Character or camera drifts while idle', 'Analog stick drift or another peripheral (steering wheel, drawing tablet, virtual pad) sending input', 'Raise Controller dead zone (default 0.15), pick your exact pad under Controller in use, or disable unused virtual controllers'),
            ('Camera turns the wrong axis on a handheld or generic pad', 'Non-standard right-stick axis mapping', 'Run Right stick calibration inside Settings → Controls ("push the right stick to the right")'),
            ('D-pad stopped moving your Pokémon after reload', 'Pre-v0.11.44 bug failed to save the toggle', 'Update to v0.11.44+ and re-enable "D-pad moves the Pokémon" once in Settings → Controls so it persists'),
            ('Orbs or Rifts do not trigger on gamepad', 'Older layout confusion between Interact and Release', 'Use Interact to open Rifts and Release to trigger Orbs (confirmed in v0.11.37 tray prompts)'),
            ('Double inputs or buttons doing wrong actions on PC', 'Steam Desktop Configuration or DS4Windows emulating keyboard keys on top of native gamepad', 'Close Steam desktop gamepad overlays / remappers so PokeBonk reads one clean controller signal'),
        ]
    )

    pad_strip = _portrait_strip([
        (25, 'Pikachu', 'Plug in Xbox, PS or Switch pad and press any button', 'Pikachu icon for quick controller plug-and-play setup'),
        (137, 'Porygon', 'Customize every action & dead zone in Settings → Controls', 'Porygon icon for Settings and Controls configuration'),
        (133, 'Eevee', 'Use Bag button to queue level-ups without breaking flow', 'Eevee icon for controller level-up and Bag controls'),
        (150, 'Mewtwo', 'Use Release for Orbs and Right Stick for Big Map marks', 'Mewtwo icon for advanced combat controller controls'),
    ])

    pad_faq = [
        (
            'Does PokeBonk have native controller support?',
            'Yes. PokeBonk natively supports Xbox, PlayStation, Nintendo Switch and standard USB or Bluetooth controllers in runs and every menu across desktop browsers, mobile browsers, the desktop apps and Steam Deck.',
        ),
        (
            'How do I fix PokeBonk controller not working in a browser?',
            'Click the game canvas and press any face button so the browser activates the Gamepad API, confirm Settings → Controls → Use controller is enabled, choose the right pad under Controller in use, and close Steam desktop remappers or virtual controllers that steal focus.',
        ),
        (
            'Can I rebind controller buttons and adjust stick dead zone in PokeBonk?',
            'Yes. With a controller connected, open Settings → Controls to rebind every combat and menu button (including separating Menu Confirm from Jump, moving Big Map from R3 to Select, calibrating the right stick and raising Controller dead zone).',
        ),
    ]
    pad_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in pad_faq)

    article(
        'controller',
        'PokeBonk Controller Support: Setup, Controls & Fixes',
        'PokeBonk Controller Support & Button Guide',
        'PokeBonk has native controller support for Xbox, PlayStation and Switch pads. See v0.11.48 button maps, dead zone settings, Orbs controls and browser fixes.',
        'Yes—PokeBonk has full native controller support for Xbox, PlayStation, Switch and standard USB/Bluetooth gamepads in runs and every menu. Connect your controller, open pokebonk.com, press any button to wake the browser Gamepad API, and customize bindings or dead zone under Settings → Controls.',
        [
            ('quick-setup', 'Supported platforms & quick setup (v0.11.48)',
             pad_support_table + pad_strip +
             '<p>Once you press a button on a connected controller at ' + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') +
             ', the game shows a confirmation notice (<em>"Controller detected"</em>) and unlocks the full controller panel inside <strong>Settings → Controls</strong>. You can navigate every menu, manage your Build Plan, archive moves and complete full runs without touching a keyboard.</p>'),
            ('button-layout', 'Default controller layout & v0.11.48 actions',
             '<p>PokeBonk separates combat and menu actions so jumping never picks an unwanted upgrade card when a level-up pops mid-fight:</p>'
             + pad_bindings_table),
            ('settings-controls', 'Essential options in Settings → Controls',
             '<ul>'
             '<li><strong>Use controller (On/Off):</strong> Turn Off if a racing wheel, drawing tablet or virtual gamepad moves your Pokémon on its own or steals focus.</li>'
             '<li><strong>Controller in use:</strong> Manually pick which connected controller PokeBonk reads when multiple USB/Bluetooth devices are plugged in.</li>'
             '<li><strong>Controller dead zone:</strong> Default is <code>0.15</code>. Raise this slider if your character or camera creeps while sticks are centered (v0.11.x also ignores a stick that reports already pushed on initial connection until you move it).</li>'
             '<li><strong>Right stick calibration:</strong> If the camera pans on the wrong axis on a handheld or third-party pad, run the quick right-stick prompt in Controls.</li>'
             '<li><strong>D-pad moves the Pokémon:</strong> Lets you steer with the D-pad instead of using it for zoom/bag shortcuts. Saved properly since <strong>v0.11.44</strong> (re-enable once if you had it on before v0.11.44).</li>'
             '<li><strong>Controller vibration:</strong> Toggle rumble independently in Settings.</li>'
             '</ul>'),
            ('not-working', 'Controller not working? Step-by-step fixes',
             pad_fix_table +
             '<p>Playing on a handheld or phone? Check our dedicated <a href="/pokebonk/steam-deck/">Steam Deck browser &amp; input guide</a>, <a href="/pokebonk/mobile/">Mobile controller &amp; touch guide</a>, or general <a href="/pokebonk/troubleshooting/">Troubleshooting page</a> if the browser itself is lagging or freezing.</p>'),
            ('faq', 'PokeBonk Controller Support FAQ', pad_faq_html),
        ],
        [],
        [
            ('steam-deck/', 'Steam Deck browser & input setup'),
            ('mobile/', 'Android & iPhone browser & Bluetooth pads'),
            ('troubleshooting/', 'Lag, Firefox & loading fixes'),
            ('beginners-guide/', 'Keyboard defaults & first run guide'),
        ],
    )
    _finalize_new_page(pages[P + 'controller/'], '/assets/pokebonk/portraits/025.png', 'other')

    # =========================================================================
    # 3. CREATE /pokebonk/moltres/
    # =========================================================================
    moltres_req_table = table(
        ['Requirement (v0.11.48)', 'Target', 'Fastest way to complete'],
        [
            ('League roster size', '55 League members', 'Use Lab Wanted Pokémon (Lv 1–3) to force missing Kanto/Johto species encounters early (<a href="/pokebonk/lab/#affinity-wanted-flute">Lab guide →</a>)'),
            ('Boss clear', 'Defeat Moltres in Rocky Desert on Hard', 'Clear Viridian Forest to open Rocky Desert, switch difficulty to Hard, and beat the 3-phase shrine boss below'),
            ('Single-run Burn goal', 'Burn 8,000 Pokémon in a single run', 'Pick a Fire-heavy partner (Charmander / Charizard / Vulpix line), stack Status Chance + Area + Attack Speed, and turn on Lab White Flute (+12% enemies/level) in a long Classic or Survival run'),
        ]
    )

    moltres_boss_table = table(
        ['Boss cue / move (Rocky Desert)', 'Phases', 'What happens (v0.11.48 client)', 'Best counterplay'],
        [
            ('Flamethrower', '1 · 2 · 3', '0.8 s ground cone telegraph (3–18 m) followed by a 1.4 s sweeping fire stream', 'Sidestep perpendicular out of the cone during the 0.8 s warning; never dash straight backward'),
            ('Heat Wave', '1 · 2 · 3', '3 staggered fans of fire projectiles (11 / 13 / 15 shots across Phases 1–3)', 'Stay at medium range (10–16 m) where projectile gaps widen enough to weave cleanly'),
            ('Air Slash', '1 · 2 · 3', 'Intersecting feather lines across your position (2 lines in P1–2, 3 lines in P3)', 'Step out of the center intersection immediately; do not stand still inside crossing telegraphs'),
            ('Sky Attack', '1 · 2 · 3', '1 s fiery line telegraph then a fast 0.5 s dive across the arena', 'Wait half a beat after the line locks, then dash sideways across the path'),
            ('Blazing Gust! (Heat Gust)', '1 · 2 · 3', '2.2 s roaring wind gust that pushes your movement around the arena', 'Keep away from lingering fire pools and arena edges while the gust active window runs'),
            ('Embers', '2 · 3', '5 + phase fire meteors drop around you and leave 4-second burning ground pools', 'Keep moving in a wide circle so fire pools cluster behind you instead of cutting off cover'),
            ('Wall of Fire!', '2 · 3', 'Advancing wall of flames with one safe gap; Phase 3 sends 2 consecutive walls with opposite-side gaps', 'Spot the gap immediately on the ground telegraph and pre-align for the opposite side in Phase 3'),
            ('Fire Spin', '2 · 3', '2 rings in Phase 2 (3 rings in Phase 3) lock onto your position every 0.9 s', 'Keep moving continuously so each ring spawns behind your previous spot'),
            ('Sacred Fire! (Boss Ultimate)', 'All (timer)', 'Moltres repositions, rains Embers and calls "Take cover behind something" before a massive blast', 'Immediately duck behind a Rocky Desert rock or pillar to break line-of-sight until the blast clears'),
        ]
    )

    moltres_kit_table = table(
        ['Slot', 'Name', 'Type / Class', 'Role & effect (v0.11.48)'],
        [
            ('Passive', 'Fiery Pressure', 'Legendary aura', '+10% Damage, +10% Max HP and +10% Move Speed; every 6 s a 6 m ring of flames burns nearby enemies'),
            ('Move 1', 'Incinerate', 'Fire · Special (Cone)', 'Front cone blast with 40% Burn chance; fusion-eligible'),
            ('Move 2', 'Fly', 'Flying · Physical (Dash)', 'Sweeping straight-line charge with 12% knockback; fusion-eligible'),
            ('Move 3', 'Searing Shot', 'Fire · Special (Orb)', 'Exploding fire orb (1.44 s base CD) with 50% Burn chance; fusion-eligible'),
            ('Move 4', 'Overheat', 'Fire · Special (Meteor)', 'High-burst meteor (54.9 base damage) with 60% Burn chance; fusion-eligible'),
            ('Ultimate', 'Reborn Phoenix', 'Fire · Special (Signature)', '16 fireballs rain down, magma cracks the ground and revives/heals you with 30% HP; Maturity summons 3 diving Moltres'),
        ]
    )

    moltres_strip = _portrait_strip([
        (146, 'Moltres', 'Fire/Flying · 125 SpA · Fiery Pressure & Reborn Phoenix', 'Moltres icon in PokeBonk'),
        (4, 'Charmander', 'Fastest starter line for the 8,000 single-run Burn goal', 'Charmander icon for farming 8,000 burns in one run'),
        (144, 'Articuno', 'Kanto bird #1 · Celestial Glacier (needed for Mewtwo)', 'Articuno icon for Kanto legendary bird trio'),
        (145, 'Zapdos', 'Kanto bird #2 · Storm Coast (needed for Mewtwo)', 'Zapdos icon for Kanto legendary bird trio'),
    ])

    moltres_faq = [
        (
            'How do you unlock Moltres in PokeBonk?',
            'You must meet three conditions: have 55 members in your League, defeat Moltres in Rocky Desert on Hard difficulty, and burn 8,000 Pokémon in a single run. Once eligible, weakening Moltres secures its League unlock automatically.',
        ),
        (
            'How do you survive Moltres\'s Sacred Fire Ultimate in Rocky Desert?',
            'When Moltres teleports, starts raining Embers and shows "Take cover behind something," run behind one of the arena\'s rocks or stone pillars to block the blast while dodging the falling fire pools.',
        ),
        (
            'Do you need Moltres to unlock Mewtwo in PokeBonk?',
            'Yes. Mewtwo requires 60 League members, all three Kanto legendary birds (Articuno, Zapdos and Moltres) in your League, and clearing Rocky Desert on Hard.',
        ),
    ]
    moltres_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in moltres_faq)

    article(
        'moltres',
        'PokeBonk Moltres Guide: How to Unlock, Boss Cues & Kit',
        'PokeBonk Moltres: Unlock, Boss Cues & Kit',
        'How to unlock Moltres in PokeBonk (55 League members, Hard Rocky Desert, 8,000 burns in one run), Rocky Desert 3-phase boss counterplay, kit and Shiny pity.',
        'To unlock Moltres in PokeBonk (v0.11.48), complete three League gates: own 55 League members, defeat Moltres in Rocky Desert on Hard, and burn 8,000 Pokémon in a single run. In the boss fight, weave Phase 2–3 Fire Walls through their open gaps and duck behind terrain rocks whenever Sacred Fire displays "Take cover behind something."',
        [
            ('unlock-requirements', 'How to unlock Moltres (3 gates + 8,000 Burn tips)',
             moltres_req_table + moltres_strip +
             '<p><strong>Capture rule:</strong> Once all three requirements are complete, weakening Moltres in Rocky Desert automatically adds it to your League—the Poké Ball throw is only needed to claim its Shiny if it spawns shiny. Having trouble tracking Burn progress? Remember Burn counts per afflicted enemy inside <em>one</em> run, so enabling Lab <strong>White Flute</strong> for denser hordes speeds it up dramatically.</p>'),
            ('boss-cues', 'Rocky Desert boss fight: 3 phases & counterplay',
             '<p>Moltres guards the shrine in <strong>Rocky Desert</strong> across three escalating phases (<strong>Fire bird</strong> → <strong>Sequía</strong> → <strong>Sacred Fire</strong>). Phase 1 uses five core moves; Phase 2 unlocks <strong>Embers</strong>, <strong>Wall of Fire</strong> and <strong>Fire Spin</strong>; Phase 3 doubles the Fire Walls and adds extra Air Slash lines and Fire Spin rings.</p>'
             + moltres_boss_table +
             '<p><strong>Build prep for Hard Rocky Desert:</strong> Prioritize Move Speed and at least one mid-range Special or AoE attack so you can damage Moltres while circling Embers pools and reaching cover for Sacred Fire.</p>'),
            ('moltres-kit', 'Playable Moltres: stats, passive & Reborn Phoenix',
             '<p>As a playable League partner, Moltres is a <strong>Fire / Flying</strong> Special carry (<strong>HP 90 · Atk 100 · Def 90 · SpA 125 · SpD 85 · Spe 90</strong>) with built-in survivability from its passive aura and revival Ultimate:</p>'
             + moltres_kit_table +
             '<p>Because three of its four moves are Special Fire attacks with 40%–60% Burn rates, stack <strong>Calcium</strong> (Special damage), Area, Cooldown and Fire/Burn synergies—or pair it with a status-reaction move using our <a href="/pokebonk/reactions/">Status Reactions guide</a> and <a href="/pokebonk/build-planner/">Build Planner</a>.</p>'),
            ('shiny-and-mewtwo', 'Shiny Moltres pity & Mewtwo unlock chain',
             '<p>Moltres is one of the five Kanto legendaries (alongside <a href="/pokebonk/articuno/">Articuno</a>, <a href="/pokebonk/zapdos/">Zapdos</a>, <a href="/pokebonk/mewtwo/">Mewtwo</a> and <a href="/pokebonk/mew/">Mew</a>) covered by PokeBonk\'s <strong>per-account Shiny pity system</strong> in solo non-Endless runs—each attempt increases your Shiny chance until guaranteed. See full probabilities in our <a href="/pokebonk/shiny/">PokeBonk Shiny Guide →</a>.</p>'
             '<p>Recruiting Moltres also completes the Kanto legendary bird trio needed for <a href="/pokebonk/mewtwo/">unlocking Mewtwo</a> (60 League members + Articuno, Zapdos &amp; Moltres + Rocky Desert Hard).</p>'),
            ('faq', 'PokeBonk Moltres FAQ', moltres_faq_html),
        ],
        [],
        [
            ('articuno/', 'Articuno boss cues & counterplay'),
            ('zapdos/', 'Zapdos boss cues & counterplay'),
            ('mewtwo/', 'Mewtwo unlock gates & build'),
            ('shiny/', 'Legendary Shiny pity & exact odds'),
        ],
    )
    _finalize_new_page(pages[P + 'moltres/'], '/assets/pokebonk/portraits/146.png', 'location')
    pages[P + 'moltres/']['html'] = _replace_once(
        pages[P + 'moltres/']['html'],
        '<article class="prose">',
        '<article class="prose"><div class="portrait-strip"><img src="/assets/pokebonk/portraits/146.png" width="64" height="64" alt="Moltres portrait in PokeBonk" loading="eager"></div>',
        'moltres-lead-portrait',
    )

    # =========================================================================
    # 4. CREATE /pokebonk/shiny/
    # =========================================================================
    shiny_odds_table = table(
        ['Shiny source (v0.11.48)', 'Exact client chance / rule', 'What boosts it', 'Flee timer / limit'],
        [
            ('Standard wild Shiny (per zone)', '8% base + min(8%, Luck / 1,000) per Classic zone', 'Luck (caps at +8% at 80 Luck), Shiny Charm (×1.5), Free Classic Shiny Unown route (×3)', '120 s base (150 s with Shiny Charm); not in Expedition'),
            ('Eclipse event Shiny', '20% base + min(8%, Luck / 1,000), capped at 90%', 'Luck + Shiny Charm (×1.5)', 'Classic runs only (v0.11.46 fixed Eclipse notice in Survival/Expedition)'),
            ('Classic Shiny (retro gold glow)', '2.5% base + min(2.5%, Luck / 3,000) per zone', 'Luck (caps at +2.5% at 75 Luck) + Shiny Charm (×1.5)', 'Max 2 Classic Shinies per run; unlocks classic look for whole line'),
            ('Shiny Run (all wild spawns shine)', '1 in 8,192 runs (exact deterministic roll per run seed)', 'Fixed 1/8,192 chance—cannot be forced by Luck', 'Every wild spawn shines for the entire run'),
            ('Shiny Stone (pre-run boost)', 'Guaranteed Shiny in Zone 1 (spawns between 40 s and 150 s)', 'Consumable boost item', 'Consumed once the guaranteed Shiny spawns'),
            ('Legendary Shiny (Articuno, Zapdos, Moltres, Mewtwo, Mew)', 'Per-account progressive pity (starts with a floor and rises every attempt until guaranteed)', 'Repeated solo attempts (already owning the shiny stops it from taking missing-League slots)', 'Solo runs only (not Endless, Tower or Co-op); 240 s flee on roaming encounters'),
        ]
    )

    shiny_perks_table = table(
        ['Shinies owned', 'Permanent perk name', 'Effect across all runs (v0.11.48)'],
        [
            ('2 Shinies', 'Sparkle', '+3 Luck in all runs'),
            ('4 Shinies', 'Bright Eye', '+4% XP gain in all runs'),
            ('6 Shinies', 'Shiny Charm', '+50% Shiny spawn frequency (×1.5 multiplier) and 150 s flee timer (up from 120 s)'),
            ('10 Shinies', 'Shiny Aura', '+3% Damage in all runs'),
            ('15 Shinies', 'Rainbow Bond', 'Your caught Shiny combat ally joins with Bond 2 (+20% damage)'),
        ]
    )

    shiny_shards_table = table(
        ['Capture type', 'Stardust', 'Shiny Shards earned / shop tiers'],
        [
            ('First Shiny of a species', '+120 Stardust', 'Unlocks species Shiny look permanently + counts toward the 5 Shiny Perks'),
            ('Duplicate regular Shiny', '+50 Stardust', '+1 Shiny Shard'),
            ('Duplicate Legendary / Mythical Shiny', '+50 Stardust', '+3 Shiny Shards'),
            ('Duplicate Classic Shiny', '+50 Stardust', '+30 Shiny Shards'),
            ('Spending Shiny Shards', '—', 'Unlock missing Shinies by catch-rate tier: 4 / 6 / 8 / 12 Shiny Shards'),
        ]
    )

    shiny_strip = _portrait_strip([
        (133, 'Eevee', 'Reach 6 Shinies fast to unlock the permanent ×1.5 Shiny Charm', 'Eevee icon for PokeBonk Shiny Charm milestone'),
        (151, 'Mew', 'Mew, Mewtwo and the 3 Kanto birds use per-account Shiny pity', 'Mew icon for PokeBonk legendary shiny pity'),
        (249, 'Lugia', 'Duplicate Legendaries award +3 Shiny Shards toward missing shinies', 'Lugia icon for Shiny Shards progression'),
        (251, 'Celebi', 'Day Care visitors and Free Classic ×3 Shiny routes boost hunting', 'Celebi icon for Season 5 Shiny hunting'),
    ])

    shiny_faq = [
        (
            'What are the exact Shiny odds in PokeBonk?',
            'In PokeBonk v0.11.48, each Classic zone has an 8% base Shiny chance plus up to +8% from Luck (Luck / 1,000), multiplied by 1.5× once you own 6 Shinies (Shiny Charm) and 3× on the Free Classic Shiny route. Eclipse events roll 20% base, Classic Shinies roll 2.5% base, and Shiny Runs happen 1 in every 8,192 runs.',
        ),
        (
            'How do you use or equip a Shiny Pokémon in PokeBonk?',
            'During the run where you catch it, the Shiny immediately joins as an active combat ally beside you (and lets you choose whether to keep or swap if you already have a Shiny ally). Outside the run, open League → Wardrobe to equip the unlocked Shiny or Classic Shiny appearance for your playable partner.',
        ),
        (
            'How does Shiny Mew or Shiny Legendary pity work in PokeBonk?',
            'Articuno, Zapdos, Moltres, Mewtwo and Mew each track an independent per-account Shiny chance in solo runs (excluding Endless, Lavender Tower and Co-op) that rises with every attempt until guaranteed. You only need to throw a Poké Ball when the Legendary spawns Shiny.',
        ),
    ]
    shiny_faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in shiny_faq)

    article(
        'shiny',
        'PokeBonk Shiny Guide: Odds, Shiny Charm & Classic Shinies',
        'PokeBonk Shiny Odds, Perks & How to Use Shinies',
        'Exact PokeBonk v0.11.48 shiny odds: 8% zone base + Luck, 20% Eclipse, 2.5% Classic Shiny, 1-in-8,192 Shiny Run, 5 permanent Shiny Perks and Legendary pity.',
        'Each Classic zone in PokeBonk (v0.11.48) rolls a wild Shiny at 8% base chance + up to +8% from Luck (Luck / 1,000), boosted ×1.5 by the Shiny Charm (unlocked automatically at 6 Shinies) and ×3 by the Free Classic Shiny route. Catching a Shiny gives an immediate in-run combat ally and unlocks its skin permanently in your League Wardrobe.',
        [
            ('shiny-odds', 'Exact Shiny odds & multipliers (v0.11.48)',
             shiny_odds_table + shiny_strip +
             '<p><strong>Fastest farming stack:</strong> Push early captures to <strong>6 total Shinies</strong> first so the <strong>Shiny Charm</strong> activates permanently (+50% spawn rate and 150 s before fleeing). Combine Luck upgrades (Lab <strong>White Flute</strong> + Luck items), Classic Eclipse events, Day Care visitor bonuses and Free Classic Shiny routes when hunting non-leaderboard Shinies.</p>'),
            ('shiny-perks', '5 permanent Shiny Perks (2 to 15 Shinies)',
             '<p>Collecting unique Shinies is not just cosmetic—PokeBonk automatically unlocks five permanent account-wide buffs as your Shiny count grows:</p>'
             + shiny_perks_table),
            ('legendary-pity-shards', 'Legendary Shiny pity & Shiny Shards',
             '<p>Duplicate Shinies never go to waste. First-time captures award <strong>+120 Stardust</strong>, while repeats pay <strong>+50 Stardust</strong> plus <strong>Shiny Shards</strong> you can spend on Shinies you still lack:</p>'
             + shiny_shards_table +
             '<p><strong>Legendary pity boundary:</strong> Articuno, Zapdos, <a href="/pokebonk/moltres/">Moltres</a>, <a href="/pokebonk/mewtwo/">Mewtwo</a> and <a href="/pokebonk/mew/">Mew</a> each carry an account-level rising pity counter in solo runs (not Endless, Lavender Tower or Co-op). Once you own a Legendary\'s Shiny, it stops recurring over missing League members.</p>'),
            ('how-to-use-shiny', 'How to use & equip Shinies (in-run ally vs. Wardrobe)',
             '<ol>'
             '<li><strong>In-run Shiny combat ally:</strong> The moment you catch a wild Shiny, it joins at your side for the rest of the run (at Bond 2 / +20% damage once you own 15 Shinies). Catching a second Shiny in the same run opens a swap prompt so you can keep your current ally or switch to the new one.</li>'
             '<li><strong>Playable Shiny &amp; Classic Shiny skins:</strong> Between runs, open your <strong>League</strong> menu, select the Pokémon and open <strong>Wardrobe</strong> to toggle its Shiny or Classic Shiny look (your Pokédex also opens on the Shiny once unlocked).</li>'
             '<li><strong>Don\'t miss the capture:</strong> Wild Shinies flee after <strong>120 s</strong> (or <strong>150 s</strong> with Shiny Charm)—weaken them and throw a Poké Ball (or use a Master Ball boost for a guaranteed catch). See step-by-step throw rules in <a href="/pokebonk/how-to-catch-pokemon/">How to Catch Pokémon →</a>.</li>'
             '</ol>'
             '<p>Looking for Mastery Looks (Magma, Game Boy, Galaxy, Holographic) or Spectral Looks instead of wild Shinies? Check <a href="/pokebonk/wardrobe-mastery-looks/">Wardrobe &amp; Mastery Looks →</a>.</p>'),
            ('faq', 'PokeBonk Shiny FAQ', shiny_faq_html),
        ],
        [],
        [
            ('wardrobe-mastery-looks/', 'Wardrobe, Mastery & Spectral Looks'),
            ('how-to-catch-pokemon/', 'How to catch League & Shiny Pokémon'),
            ('moltres/', 'Moltres unlock, boss & Shiny pity'),
            ('mew/', 'Mew unlock & Shiny pity checklist'),
        ],
    )
    _finalize_new_page(pages[P + 'shiny/'], '/assets/pokebonk/portraits/133.png', 'other')

    # =========================================================================
    # 5. UPDATE /pokebonk/updates/ — add v0.11.42–v0.11.48 changelog
    # =========================================================================
    _prepend_section(
        pages, P, section, 'updates', 'v1148-fixes',
        'Latest fixes (v0.11.42 – v0.11.48)',
        '<p>As of December 25, 2026, the live client is on <strong>v0.11.48</strong> (7 patches past v0.11.41). Key fixes across v0.11.42–v0.11.48:</p>'
        '<ul>'
        '<li><strong>v0.11.48 (v0.11.47 restored + Cinnabar &amp; Day Care):</strong> Restores all v0.11.47 fixes after v0.11.47 failed to start and was pulled; fixes the <strong>Cinnabar Island</strong> exit portal spawning on an unreachable sea rock, repairs <strong>42 cut-off Day Care icons</strong>, restarts audio when a <strong>music buzz</strong> occurs during SFX, and fixes stacked level-up windows repeating the final level number.</li>'
        '<li><strong>v0.11.47 (iPhone/iPad memory &amp; autosave):</strong> First autosave after continuing a run now fires at <strong>30 seconds</strong> so mobile reloads stop replaying the same segment; lower iPhone/iPad memory usage automatically steps down graphics quality for a week after a graphics crash; Slowpoke circle now shows seconds remaining.</li>'
        '<li><strong>v0.11.46 (Run stability &amp; Eclipse):</strong> Fixed a display error ending runs while HP remained, fixed mobile menu sizing, added expedition berry-order customization even with maxed buildings, and removed false Shiny Eclipse prompts in Survival/Expedition (<a href="/pokebonk/shiny/">Shiny guide →</a>).</li>'
        '<li><strong>v0.11.45 (Incense, Glyphs &amp; Looks):</strong> Level-ups interrupting solo Incense holds no longer waste or open a normal rift; Free Classic runs with Unown Glyphs clearly state no medal or time record; Looks damage-percentage achievements clarify only move damage counts (<a href="/pokebonk/achievements/">Achievements guide →</a>); lower mobile memory for League cards without auras/trails.</li>'
        '<li><strong>v0.11.44 (Relics portal &amp; Settings):</strong> Entering a portal immediately after beating a Guardian keeps your Relic choice window on the next map; <em>Do not disturb in-run</em> and <em>D-pad moves the Pokémon</em> now save properly (<a href="/pokebonk/controller/">Controller guide →</a>); Versus Ranked/Tournament no longer match same-device/home accounts.</li>'
        '<li><strong>v0.11.42 – v0.11.43 (Day Care &amp; Hypno vitamins):</strong> Day Care harvests, ovens and plant timers now display Lab research and Viridian collection bonuses accurately; forgetting a Vitamin evolution pair with Hypno properly removes the evolution (re-earnable); fixed sinking under frozen lakes when fainting and slow-loading overlays opening over active runs.</li>'
        '</ul>'
    )

    # =========================================================================
    # 6. UPDATE /pokebonk/season-5/ — sync Mid-Season section to v0.11.48
    # =========================================================================
    p_s5 = pages[P + 'season-5/']
    p_s5['html'] = _replace_once(
        p_s5['html'],
        'Mid-Season update (v0.11.30 – v0.11.41): Free Classic systems & Beyond the valley',
        'Mid-Season update (v0.11.30 – v0.11.48): Free Classic systems & Beyond the valley',
        'season-5-h2',
    )
    p_s5['html'] = _replace_once(
        p_s5['html'],
        'and follow-up fixes through <strong>v0.11.41</strong> expanded Season 5 in three major ways:',
        'and follow-up fixes through <strong>v0.11.48</strong> expanded Season 5 in three major ways (including v0.11.42–v0.11.48 fixes for Cinnabar Island\'s sea portal, 42 Day Care icons, Relic windows carrying across portals, iPhone/iPad memory and Free Classic Glyph summaries):',
        'season-5-intro',
    )
    p_s5['html'] = _replace_once(
        p_s5['html'],
        'where every wild spawn shines.</li>',
        'where every wild spawn shines (<a href="/pokebonk/shiny/">exact Shiny odds &amp; perks →</a>) and track all 196 permanent plus 7 secret achievements (<a href="/pokebonk/achievements/">Achievements guide →</a>).</li>',
        'season-5-links',
    )

    # =========================================================================
    # 7. UPDATE /pokebonk/items-vitamins/ — add Best Items to Unlock & Keep Active
    # =========================================================================
    p_iv = pages[P + 'items-vitamins/']
    best_items_block = (
        '<h3 id="best-items-unlock">Best items to unlock &amp; keep active (v0.11.48)</h3>'
        '<p>If you are deciding which items to prioritize in your runs—and which low-impact drops to exclude in the '
        '<a href="/pokebonk/archive/">Archive</a> once you unlock Archive slots—focus on three high-leverage buckets:</p>'
        '<ul>'
        '<li><strong>Core damage scalers:</strong> Match <strong>Choice Band</strong> / Physical boosters or <strong>Choice Specs</strong> / Special boosters to your partner\'s primary move class, paired with <strong>Scope Lens</strong> (Crit) and <strong>Choice Scarf</strong> / Attack Speed items.</li>'
        '<li><strong>Progression &amp; luck multipliers:</strong> Prioritize <strong>Lucky Egg</strong> / XP items early and <strong>Luck</strong> boosters (plus the toggleable Lab <a href="/pokebonk/lab/#affinity-wanted-flute">White Flute</a>—no longer in the in-run item pool) to raise Rare/Legendary upgrade cards and <a href="/pokebonk/shiny/">wild Shiny odds</a>.</li>'
        '<li><strong>Safety &amp; utility caps:</strong> Keep <strong>Leftovers</strong> / healing or <strong>Focus Sash</strong> / Revive safety picks for Hard and Nightmare clears, and use <a href="/pokebonk/archive/">Archive slots</a> to remove off-class damage items that dilute your level-up pool.</li>'
        '</ul>'
    )
    p_iv['html'] = _replace_once(
        p_iv['html'],
        '<p><strong>v0.11 note:</strong> <em>White Flute</em> was removed from the in-run item pool',
        best_items_block + '<p><strong>v0.11.48 note:</strong> <em>White Flute</em> was removed from the in-run item pool',
        'items-vitamins-best-unlock',
    )

    # =========================================================================
    # 8. UPDATE /pokebonk/lab/ — refresh Affinity/Wanted/Flute totals to v0.11.48
    # =========================================================================
    p_lab = pages[P + 'lab/']
    p_lab['html'] = _replace_once(
        p_lab['html'],
        'all English names and prices synced to v0.11.1 below',
        'all 27 Lab upgrades and Stardust prices synced to v0.11.48 below',
        'lab-version-sync',
    )
    p_lab['html'] = _replace_once(
        p_lab['html'],
        '<strong>Affinity (18 levels, 240–1,900 Stardust/level):</strong>',
        '<strong>Affinity (18 levels, 240–1,900 Stardust/level; 14,340 total; Lv 1–3 cost 240 / 270 / 305):</strong>',
        'lab-affinity-costs',
    )
    p_lab['html'] = _replace_once(
        p_lab['html'],
        '<strong>Wanted Pokémon (3 levels: 1,020 / 2,040 / 3,400 Stardust):</strong>',
        '<strong>Wanted Pokémon (3 levels: 1,020 / 2,040 / 3,400 Stardust; 6,460 total):</strong>',
        'lab-wanted-costs',
    )
    p_lab['html'] = _replace_once(
        p_lab['html'],
        '<strong>White Flute (5 levels: 255 / 385 / 575 / 860 / 1,290 Stardust):</strong>',
        '<strong>White Flute (5 levels: 255 / 385 / 575 / 860 / 1,290 Stardust; 3,365 total):</strong>',
        'lab-flute-costs',
    )

    # =========================================================================
    # 9. UPDATE /troubleshooting/, /build-codes/, /cheats/, /steam-deck/, /mobile/
    #    & contextual links on /articuno/, /zapdos/, /wardrobe-mastery-looks/, /unlocks/
    # =========================================================================
    p_tr = pages[P + 'troubleshooting/']
    p_tr['html'] = _replace_once(
        p_tr['html'],
        'For connection drops mid-run, v0.11.41 improves <strong>Continue run</strong>',
        '<strong>v0.11.42–v0.11.48 stability fixes:</strong> v0.11.47/v0.11.48 lowered iPhone and iPad memory usage (stepping down graphics quality for a week if graphics crash), moved the first Continue-run autosave to 30 seconds, fixed runs ending with HP left (v0.11.46), fixed music buzzing during SFX (v0.11.48) and saved <em>Do not disturb</em> and <em>D-pad</em> toggles properly (v0.11.44). Having gamepad issues? See our <a href="/pokebonk/controller/#not-working">Controller Setup &amp; Fixes guide →</a></p><p>For connection drops mid-run, v0.11.41+ also improves <strong>Continue run</strong>',
        'troubleshooting-v1148',
    )

    p_bc = pages[P + 'build-codes/']
    p_bc['html'] = _replace_once(p_bc['html'], 'No promo, gift or cheat codes exist in v0.11.41.', 'No promo, gift or cheat codes exist in v0.11.48.', 'build-codes-ver1')
    p_bc['html'] = _replace_once(p_bc['html'], 'Status (v0.11.41)', 'Status (v0.11.48)', 'build-codes-ver2')
    p_bc['html'] = _replace_once(p_bc['html'], 'in the v0.11.41 client', 'in the v0.11.48 client', 'build-codes-ver3')

    p_ch = pages[P + 'cheats/']
    p_ch['html'] = _replace_once(p_ch['html'], 'Cheat codes, trainers vs. official sandbox (v0.11.41)', 'Cheat codes, trainers vs. official sandbox (v0.11.48)', 'cheats-h2')
    p_ch['html'] = _replace_once(p_ch['html'], 'Status (v0.11.41)', 'Status (v0.11.48)', 'cheats-table-ver')
    p_ch['html'] = _replace_once(p_ch['html'], 'Built into v0.11.41', 'Built into v0.11.48', 'cheats-built-ver')
    p_ch['html'] = _replace_once(
        p_ch['html'],
        'count toward achievements or submit leaderboard scores.',
        'count toward achievements (<a href="/pokebonk/achievements/">all 196 achievements &amp; 7 secrets →</a>) or submit leaderboard scores.',
        'cheats-ach-link',
    )

    p_sd = pages[P + 'steam-deck/']
    p_sd['html'] = _replace_once(
        p_sd['html'],
        '<h2>Choose a reported browser route</h2>',
        '<h2>Choose a reported browser route</h2><p>Playing with an Xbox, PlayStation or Switch gamepad on a desktop browser or phone instead of Steam Deck? Use our <a href="/pokebonk/controller/">PokeBonk Controller Support &amp; Button Guide →</a> for full v0.11.48 bindings, dead zone and troubleshooting.</p>',
        'steam-deck-controller-link',
    )

    p_mob = pages[P + 'mobile/']
    p_mob['html'] = _replace_once(
        p_mob['html'],
        '<h2>Can you play PokeBonk offline? Plus controller support fixes</h2>',
        '<h2>Can you play PokeBonk offline? Plus controller support fixes</h2><p>For the full v0.11.48 Xbox, PlayStation and Switch button map, dead zone slider, Orbs Release key and browser fixes, see our <a href="/pokebonk/controller/">PokeBonk Controller Support Guide →</a>.</p>',
        'mobile-controller-link',
    )

    for bird_slug in ('articuno', 'zapdos'):
        p_bird = pages[P + bird_slug + '/']
        p_bird['html'] = _replace_once(
            p_bird['html'],
            '<h2>Check the region and the task</h2>',
            '<h2>Check the region and the task</h2><p>Completing the Kanto legendary bird trio for <a href="/pokebonk/mewtwo/">Mewtwo</a>? Check our <a href="/pokebonk/moltres/">Moltres Rocky Desert boss &amp; unlock guide →</a> and <a href="/pokebonk/shiny/">Legendary Shiny pity rules →</a>.</p>',
            f'{bird_slug}-moltres-link',
        )

    p_ward = pages[P + 'wardrobe-mastery-looks/']
    p_ward['html'] = _replace_once(
        p_ward['html'],
        '<h2>Which appearance are you trying to unlock?</h2>',
        '<h2>Which appearance are you trying to unlock?</h2><p>Looking for exact wild Shiny probabilities (8% zone base, 20% Eclipse, 1-in-8,192 Shiny Run), the 5 permanent Shiny Perks or Legendary Shiny pity? Read our dedicated <a href="/pokebonk/shiny/">PokeBonk Shiny Guide →</a>. For all 196 permanent achievements and 7 hidden secrets, see <a href="/pokebonk/achievements/">PokeBonk Achievements →</a>.</p>',
        'wardrobe-shiny-link',
    )

    p_unl = pages[P + 'unlocks/']
    p_unl['html'] = _replace_once(
        p_unl['html'],
        '<h2>Challenge first, capture second</h2>',
        '<h2>Challenge first, capture second</h2><p>Tracking the <strong>196 permanent achievements</strong>, <strong>7 hidden Secret Achievements</strong> or Pokédex+ <strong>Research Notebook</strong> instead of League partner unlocks? Open our <a href="/pokebonk/achievements/">PokeBonk Achievements &amp; Secrets Guide →</a>. For the third Kanto legendary bird, see <a href="/pokebonk/moltres/">How to Unlock Moltres →</a>.</p>',
        'unlocks-ach-moltres-link',
    )

    ctx['DATE'], ctx['VERSION'] = old_date, old_ver
