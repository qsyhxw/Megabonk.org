"""Single-entity Delibirdy encounter and 5 high-demand PokeRogue biome guides (v1.12.3.1 source-verified, 2027-01-02)."""
from html import escape


def _format_tod_line(tier_map: dict) -> str:
    """Format a biome pool tier dict {ALL, DAWN, DAY, DUSK, NIGHT} into concise readable text."""
    parts = []
    if tier_map.get('ALL'):
        parts.append(', '.join(tier_map['ALL']))
    day_dawn = []
    if tier_map.get('DAWN') and tier_map.get('DAY') and tier_map['DAWN'] == tier_map['DAY']:
        day_dawn.append(f"Dawn/Day: {', '.join(tier_map['DAY'])}")
    else:
        if tier_map.get('DAWN'):
            day_dawn.append(f"Dawn: {', '.join(tier_map['DAWN'])}")
        if tier_map.get('DAY'):
            day_dawn.append(f"Day: {', '.join(tier_map['DAY'])}")
    parts.extend(day_dawn)
    if tier_map.get('DUSK') and tier_map.get('NIGHT') and tier_map['DUSK'] == tier_map['NIGHT']:
        parts.append(f"Dusk/Night: {', '.join(tier_map['NIGHT'])}")
    else:
        if tier_map.get('DUSK'):
            parts.append(f"Dusk: {', '.join(tier_map['DUSK'])}")
        if tier_map.get('NIGHT'):
            parts.append(f"Night: {', '.join(tier_map['NIGHT'])}")
    return ' · '.join(parts) if parts else 'None'


def _spawn_rows(pools: dict) -> list:
    labels = [
        ('COMMON', 'Common (Wild)'),
        ('UNCOMMON', 'Uncommon (Wild)'),
        ('RARE', 'Rare (Wild)'),
        ('SUPER_RARE', 'Super Rare (Wild)'),
        ('ULTRA_RARE', 'Ultra Rare (Wild)'),
        ('BOSS', 'Boss (Wave 10 / Endless)'),
        ('BOSS_RARE', 'Boss Rare'),
        ('BOSS_SUPER_RARE', 'Boss Super Rare'),
        ('BOSS_ULTRA_RARE', 'Boss Ultra Rare'),
    ]
    rows = []
    for key, label in labels:
        if key in pools:
            rows.append((f'<strong>{label}</strong>', escape(_format_tod_line(pools[key]))))
    return rows


def _route_str(route: list) -> str:
    segs = []
    for idx, (name, _slug, chance) in enumerate(route):
        if idx == 0:
            segs.append(name)
        else:
            c_txt = f'{int(chance)}%' if float(chance).is_integer() else f'{chance:.1f}%'
            segs.append(f'{name} ({c_txt})')
    return ' → '.join(segs)


def _weather_str(weather: list) -> str:
    if not weather:
        return 'None'
    total = sum(w for _, w in weather)
    if len(weather) == 1 and weather[0][0] == 'None':
        return 'Always Clear (no natural weather)'
    return ', '.join(f'{name} ({val}/{total})' for name, val in weather)


def _incoming_str(incoming: list) -> str:
    out = []
    for name, _slug, chance in incoming:
        c_txt = f'{int(chance)}%' if float(chance).is_integer() else f'{chance:.1f}%'
        out.append(f'{name} ({c_txt})')
    return ', '.join(out)


def delibirdy(ctx):
    """Dedicated Delibirdy Mystery Encounter guide verified from v1.12.3.1 delibirdy-encounter.ts."""
    loadout_card = ctx['loadout_card']
    entity_strip = ctx['entity_strip']
    table = ctx['table']
    render = ctx['render']

    card = loadout_card(
        'delibirdy.png',
        'Delibirdy Decision Card (Waves 10–180 · Great Tier · Zero Battle)',
        'Verified against delibirdy-encounter.ts & modifier.ts (v1.12.3.1) · Any biome · Up to 4× per run',
        [
            ('amulet_coin.png', 'Option 1: Give Money', 'Pay 2× base wave cost → Amulet Coin (max 5)'),
            ('candy_jar.png', 'Option 2: Give Berry', 'Trade 1 Berry → Candy Jar (max 99)'),
            ('berry_pouch.png', 'Option 2: Reviver Seed', 'Trade 1 Reviver Seed → Berry Pouch (max 3)'),
            ('healing_charm.png', 'Option 3: Held Item', 'Trade 1 transferable item → Healing Charm (max 5)'),
            ('shell_bell.png', 'Max-Stack Fallback', 'Already maxed? Gives 1st party slot a Shell Bell'),
            ('shiny_charm.png', 'Timed Event Bonus', 'Active holiday buff adds a Charm or Egg Voucher'),
        ],
        [
            ('/pokerogue/mystery-encounters/?event=delibirdy', 'View in 31-Event Filter →', False),
            ('/pokerogue/candy-passives/', 'Classic 3× Candy Farming', True),
        ],
    )
    actions = [
        ('/pokerogue/mystery-encounters/?event=delibirdy', 'All 31 Mystery Encounters', 'Filter Delibirdy & Wave 10–180 events'),
        ('/pokerogue/clowning-around/', 'Clowning Around Guide', 'Waves 80–180: Boss Mr. Mime + Blacephalon'),
        ('/pokerogue/dark-deal/', 'Dark Deal Guide', 'Waves 30–180: Random sacrifice vs 5 Rogue Balls'),
        ('/pokerogue/trash-to-treasure/', 'Trash to Treasure Guide', 'Waves 100–180: 2.5× shop penalty vs Garbodor'),
        ('/pokerogue/classic-guide/', 'Classic 1–200 Schedule', 'Plan economy before Waves 145, 195 & 200'),
    ]
    parts = [
        ('choices', 'All 3 Delibirdy choices and exact item rewards (v1.12.3.1)',
         '<p><strong>Delibirdy (shown in-game as “Delibir-dy”) never forces a battle.</strong> All three options complete a direct trade and exit cleanly (verified in <code>delibirdy-encounter.ts</code>). It is a <strong>Great-tier Mystery Encounter</strong> eligible in <strong>any biome</strong> between <strong>Waves 10 and 180</strong> in Classic and Challenge runs, and can trigger up to <strong>4 times per run</strong>.</p>'
         + entity_strip([
             ('amulet_coin.png', 'Amulet Coin (Max 5)', 'Option 1 · Give Money (+20% cash each)'),
             ('sitrus_berry.png', 'Trade Any Berry', 'Option 2 cost → yields Candy Jar'),
             ('candy_jar.png', 'Candy Jar (Max 99)', 'Option 2 · Give Berry (+1 Lv per Rare Candy)'),
             ('reviver_seed.png', 'Trade Reviver Seed', 'Option 2 cost → yields Berry Pouch'),
             ('berry_pouch.png', 'Berry Pouch (Max 3)', 'Option 2 · Give Reviver Seed (30% keep chance)'),
             ('healing_charm.png', 'Healing Charm (Max 5)', 'Option 3 · Give Held Item (+10% healing each)'),
             ('shell_bell.png', 'Shell Bell Fallback', 'Awarded to Slot 1 if the target reward is maxed'),
         ])
         + table(['In-Game Option', 'Exact Cost', 'Guaranteed Reward', 'Max Stack → Fallback'], [
             ('Option 1 · Give Money', '2× current wave base money cost', '<strong>Amulet Coin</strong>', 'Max 5 → <strong>Shell Bell</strong> on Slot 1'),
             ('Option 2 · Give Food (Berry)', '1 transferable Berry from any party member', '<strong>Candy Jar</strong>', 'Max 99 → <strong>Shell Bell</strong> on Slot 1'),
             ('Option 2 · Give Food (Reviver Seed)', '1 transferable Reviver Seed from any party member', '<strong>Berry Pouch</strong>', 'Max 3 → <strong>Shell Bell</strong> on Slot 1'),
             ('Option 3 · Give an Item', '1 transferable Held Item (excludes Berries, Reviver Seeds, Tera Shards &amp; Vitamins)', '<strong>Healing Charm</strong>', 'Max 5 → <strong>Shell Bell</strong> on Slot 1'),
         ], 'Delibirdy options and exact rewards')),
        ('priority', 'Optimal Delibirdy trade priority',
         '<p>Because Delibirdy can appear up to four times in a Classic run, match your trade to your current wave and item inventory:</p>'
         + table(['Run Situation', 'Best Choice', 'Why it wins the run'], [
             ('Early Classic (Waves 10–70) &amp; Amulet Coin &lt; 5', '<strong>Option 1 · Give Money</strong>', 'Turns a modest early fee into permanent +20% cash on every trainer and shop wave, funding late-game X Items and healing.'),
             ('Party holds spare low-value Berries (Cheri, Pecha, Oran)', '<strong>Option 2 · Give Food (Berry)</strong>', 'Free Candy Jar lets every future Rare Candy add extra levels—useful for keeping pace with Wave 145/195 level caps.'),
             ('Party holds spare clutter (Silk Scarf, unused type boosters, extra Grip Claw)', '<strong>Option 3 · Give an Item</strong>', 'Healing Charm stacks up to 5 (+10% per stack) and permanently amplifies Leftovers, Shell Bell, Recover and healing Berries.'),
             ('Holding a spare Reviver Seed (2+ or Pickup) &amp; Berry Pouch &lt; 3', '<strong>Option 2 · Give Food (Reviver Seed)</strong>', 'Berry Pouch preserves healing and stat Berries across tough boss waves—but <strong>never trade your only Reviver Seed</strong> right before Wave 145 or 195.'),
             ('Already maxed Amulet Coin (5), Berry Pouch (3) or Healing Charm (5)', '<strong>Repeat the maxed option</strong>', 'Delibirdy converts maxed rewards into a direct <strong>Shell Bell</strong> placed onto your 1st party Pokémon—great free sustain for your lead carry.'),
         ], 'Delibirdy optimal decision priority')),
        ('requirements', 'Spawn requirements, disallowed items &amp; timed event bonus',
         '<ul><li><strong>Spawn check:</strong> Delibirdy only spawns if you can afford Option 1 (<code>2×</code> base wave money) <strong>and</strong> at least one party Pokémon holds a valid item for either Option 2 or Option 3.</li><li><strong>Items excluded from Option 3:</strong> Berries, Reviver Seeds, Tera Shards (<code>TerastallizeModifier</code>), Vitamins (<code>PokemonBaseStatModifier</code>) and full-stat boosters cannot be offered under “Give an Item”. Form-change items and DNA Splicers are not transferable held items either.</li><li><strong>Shell Bell recipient note:</strong> When Option 1 or Option 2 falls back to Shell Bell at max stacks, it goes to your active lead (<code>getPlayerPokemon()</code>); when Option 3 falls back at max Healing Charms, it goes to party slot 1 (<code>getPlayerParty()[0]</code>). Put your main carry first if you plan to farm a Shell Bell.</li><li><strong>Timed Holiday / Event Buff:</strong> During official timed events that enable a Delibirdy buff, completing any trade grants an extra unmaxed event Charm—or an <strong>Egg Voucher</strong> if you already hold max stacks of every candidate charm.</li></ul>'),
    ]
    faqs = [
        ('Do you have to fight Delibird in the Delibirdy Mystery Encounter?', 'No. All three options in Delibirdy (Give Money, Give Food, Give an Item) complete a trade and exit without battle.'),
        ('What does giving a Berry vs a Reviver Seed do in Delibirdy?', 'Giving a transferable Berry rewards a Candy Jar (max 99), whereas giving a Reviver Seed rewards a Berry Pouch (max 3).'),
        ('What happens if you already have max Amulet Coins or Healing Charms?', 'If the reward item is already at its stack limit (5 Amulet Coins, 99 Candy Jars, 3 Berry Pouches or 5 Healing Charms), Delibirdy gives your first party Pokémon a Shell Bell instead.'),
        ('How many times can Delibirdy appear in one Classic run?', 'Delibirdy can trigger up to 4 times per run across any biome between Waves 10 and 180, provided you have enough money plus at least one eligible Berry, Reviver Seed or transferable Held Item.'),
    ]
    return render(
        'delibirdy',
        'PokeRogue Delibirdy Guide: All 3 Choices & Item Rewards',
        'Exact v1.12.3.1 PokeRogue Delibirdy rewards: Give Money (Amulet Coin), Berry (Candy Jar), Reviver Seed (Berry Pouch), Held Item (Healing Charm) and Shell Bell.',
        'PokeRogue Delibirdy: best choice &amp; exact item rewards',
        '<strong>Delibirdy has zero battle risk and can trigger up to 4 times per Classic run (Waves 10–180).</strong> Give Money for an Amulet Coin, a spare Berry for a Candy Jar, a Reviver Seed for a Berry Pouch, or a spare Held Item for a Healing Charm—any maxed reward automatically converts into a Shell Bell.',
        parts, 'delibirdy.png', 'Delibird sprite from the PokeRogue Delibirdy Mystery Encounter', '',
        checked='2 January 2027', data_format='location', above_fold=card, actions=actions, faqs=faqs,
    )


def _render_biome_page(ctx, slug: str, cfg: dict):
    rd = ctx['ref_data']()
    b = rd['biome_guides'][slug]
    loadout_card = ctx['loadout_card']
    entity_strip = ctx['entity_strip']
    media_grid = ctx['media_grid']
    table = ctx['table']
    render = ctx['render']

    route_txt = _route_str(b['shortest_from_town'])
    exits_txt = ', '.join(b['exits'])
    in_txt = _incoming_str(b['incoming'])
    gyms_txt = ', '.join(b['gyms']) if b['gyms'] else 'None'
    weather_txt = _weather_str(b['weather'])

    card = loadout_card(
        cfg['hero_sprite'],
        f"{b['biome']} Biome Snapshot (v1.12.3.1)",
        f"Exits: {exits_txt} · Gyms: {gyms_txt} · Trainer chance: 1/{b['trainer_chance']}",
        [
            (cfg['slot_icons'][0], 'Ultra Rare / Bosses', cfg['top_bosses']),
            (cfg['slot_icons'][1], 'How to Enter', in_txt),
            ('map.png', 'Next Biome Exits', exits_txt),
            (cfg['slot_icons'][2], 'Gym Leaders', f"{gyms_txt} (1/{b['trainer_chance']} trainers)"),
            (cfg['slot_icons'][3], 'Weather & Time', cfg['weather_note']),
            (cfg['slot_icons'][4], 'Best Reason to Visit', cfg['best_reason']),
        ],
        [
            (f'/pokerogue/biomes/?from=town&to={slug}', f'Open Town → {b["biome"]} in Route Finder →', False),
            (f'/pokerogue/biomes/?biome={slug}', 'Inspect in 35-Biome Table', True),
        ],
    )

    parts = [
        ('spawns', f"{b['biome']} complete Pokémon &amp; Boss spawn table (v1.12.3.1)",
         f'<p>{cfg["spawns_intro"]}</p>'
         + entity_strip(cfg['entity_badges'])
         + table(['Rarity Tier', 'Verified v1.12.3.1 Species Pool (Time of Day Noted)'], _spawn_rows(b['pools']), f"{b['biome']} complete spawn table")),
        ('routing', cfg['routing_heading'],
         f'<p><strong>Shortest Map route from Town:</strong> {escape(route_txt)}. <strong>Direct entrances:</strong> {escape(in_txt)}. <strong>Exits:</strong> {escape(exits_txt)}. <strong>Weather weights:</strong> {escape(weather_txt)}.</p>'
         + media_grid(cfg['media'])
         + cfg['routing_body']),
        ('strategy', cfg['strategy_heading'], cfg['strategy_body']),
    ]

    return render(
        f'biomes/{slug}',
        cfg['title'],
        cfg['desc'],
        cfg['h1'],
        cfg['lead'],
        parts, cfg['bg_img'], cfg['bg_alt'], '',
        checked='2 January 2027', data_format='location', above_fold=card, actions=cfg['actions'], faqs=cfg['faqs'],
    )


def biome_badlands(ctx):
    table = ctx['table']
    comp = table(['Factor', 'Desert (100% Exit)', 'Mountain (100% Exit)'], [
        ('Ultra Rare / Boss Legendaries', 'Regirock, Tapu Bulu, Pheromosa (Super Rare: Gible, Lileep, Anorith)', '<strong>Ho-Oh</strong> (Boss Ultra Rare), Tornadus, Ting-Lu, Ogerpon'),
        ('Next Biome Loop', 'Ruins (100%) or Construction Site (50%)', 'Volcano (100%), <strong>Wasteland (50%)</strong>, <strong>Space (33.3%)</strong>'),
        ('Gym Leaders &amp; Trainers', 'Gordie (Rock) · 1/6 high trainer chance · Sandstorm 8/15', 'Falkner, Winona, Skyla (Flying) · 1/8 trainers · Clear weather'),
        ('When to Pick It', 'Pick Desert when hunting Rock/Ground fossils, Regirock, or routing toward Ruins/Construction Site.', '<strong>Best default</strong> to loop back into <a href="/pokerogue/biomes/wasteland/">Wasteland (50%)</a> for Dragons or roll <a href="/pokerogue/biomes/?from=mountain&to=space">Space (33.3%)</a>.'),
    ], 'Badlands exit choice: Desert vs Mountain')

    cfg = {
        'title': 'PokeRogue Badlands Biome: Spawns, Bosses & Map Routes',
        'desc': 'Complete v1.12.3.1 PokeRogue Badlands biome guide: Groudon, Landorus & Okidogi spawns, Dawn/Day vs Night pools, Clay & Grant gyms, and Desert vs Mountain exits.',
        'h1': 'PokeRogue Badlands biome: spawns, bosses &amp; routes',
        'lead': '<strong>Badlands is the Ground/Rock hub where Groudon, Landorus and Okidogi spawn—and the guaranteed exit from Wasteland that loops straight back into Mountain (100%) or Desert (100%).</strong> Bring Water or Grass coverage for Clay, Grant and Excadrill bosses.',
        'hero_sprite': '383.png',
        'bg_img': 'badlands_bg.png',
        'bg_alt': 'Badlands biome arena backdrop in PokeRogue',
        'slot_icons': ['383.png', '645.png', '530.png', '1014.png', '383-primal.png'],
        'top_bosses': 'Groudon (Boss Ultra Rare), Landorus, Okidogi, Excadrill',
        'weather_note': 'Sunny 5/15, Sandstorm 2/15, Clear 8/15 · Day Phanpy / Night Cubone',
        'best_reason': 'Farm Groudon/Landorus & run the Wasteland → Badlands → Mountain loop',
        'spawns_intro': 'Badlands concentrates Ground, Rock, Steel and Fire/Grass hybrid encounters from v1.12.3.1 <code>badlands.ts</code>. Note the Dawn/Day versus Night split: Phanpy, Sizzlipede, Capsakid (and Boss Donphan, Centiskorch, Scovillain) appear during Dawn/Day, while Cubone and Boss Marowak replace them at Night.',
        'entity_badges': [
            ('383.png', 'Groudon (Boss Ultra Rare)', 'Primal Groudon Red Orb carry target'),
            ('645.png', 'Landorus (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('1014.png', 'Okidogi (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('530.png', 'Excadrill (Boss)', 'Top Classic Steel/Ground Wave 195–200 counter'),
        ],
        'routing_heading': 'How to reach Badlands &amp; Desert vs Mountain exit choice',
        'media': [
            ('badlands_bg.png', 'Badlands sandy canyon arena background in PokeRogue', ''),
            ('wasteland_bg.png', 'Wasteland biome backdrop that exits 100 percent into Badlands', ''),
        ],
        'routing_body': '<p>With the <strong>Map</strong> item in Classic, Badlands is 100% reachable from both <strong>Cave (100%)</strong> and <a href="/pokerogue/biomes/wasteland/">Wasteland (100%)</a>. Because both of Badlands’ exits are also 100%, it is the anchor of the famous <strong>Wasteland → Badlands → Mountain → Wasteland (50%)</strong> Dragon-farming loop:</p>' + comp,
        'strategy_heading': 'Gym Leaders (Clay &amp; Grant) and team preparation',
        'strategy_body': '<ul><li><strong>Bring Water or Grass STAB:</strong> Almost every Common, Boss and Gym encounter (Clay’s Ground team and Grant’s Rock team) folds to Water or Grass moves. Watch for Sunny weather (5/15 weight during daytime), which weakens Water moves and boosts Sizzlipede/Centiskorch/Scovillain.</li><li><strong>Catch Excadrill / Drilbur for Wave 200:</strong> Drilbur is a Common spawn and Excadrill is a regular Boss—grabbing one gives you a Steel/Ground pivot for <a href="/pokerogue/rayquaza-rival/">Wave 195 Rayquaza</a> and <a href="/pokerogue/eternatus/">Wave 200 Eternatus</a>.</li><li><strong>Groudon Red Orb synergy:</strong> If you unlock Groudon here, pair it with Mega Bracelet + Red Orb (see the <a href="/pokerogue/form-items/?q=Groudon">Form Items filter</a>) for 770-BST Primal Groudon.</li></ul>',
        'actions': [
            ('/pokerogue/biomes/?from=town&to=badlands', 'Plan Town → Badlands', 'Open exact 5-hop 100% Map route'),
            ('/pokerogue/biomes/wasteland/', 'Wasteland Biome Guide', '100% feeds into Badlands for Dragon loops'),
            ('/pokerogue/biomes/abyss/', 'Abyss Biome Guide', '50% Wasteland & 50% Space alternative hub'),
            ('/pokerogue/form-items/?q=Groudon', 'Red Orb (Primal Groudon)', 'Verify Mega Bracelet + Red Orb trigger'),
            ('/pokerogue/biomes/', 'All 35 Biomes & Map', 'Return to full 35-biome route finder'),
        ],
        'faqs': [
            ('How do you get to Badlands in PokeRogue?', 'With the Map, follow the 100% guaranteed path Town → Plains → Grass → Tall Grass → Cave → Badlands (5 transitions), or enter automatically from Wasteland (100%).'),
            ('What Legendaries spawn in Badlands?', 'Groudon is the Boss Ultra Rare spawn in Badlands, while Landorus and Okidogi appear in both the Wild Ultra Rare and Boss Super Rare pools.'),
            ('Should you go to Desert or Mountain after Badlands?', 'Pick Mountain if you want Ho-Oh, Ting-Lu, a 50% loop back to Wasteland (Dragons), or a 33.3% shot at Space. Pick Desert if you want Regirock, fossil lines, or Ruins/Construction Site.'),
            ('Who are the Gym Leaders in Badlands?', 'Clay (Ground) and Grant (Rock) are the two Gym Leaders in Badlands, with a 1/8 trainer wave chance.'),
        ],
    }
    return _render_biome_page(ctx, 'badlands', cfg)


def biome_meadow(ctx):
    table = ctx['table']
    comp = table(['Decision Factor', 'Meadow (Forest → 100%)', 'Jungle (Forest → 100%)'], [
        ('Guaranteed Next Exit', '<strong>Fairy Cave (100%)</strong> or Plains (100%)', 'Temple (100%) only'),
        ('Ultra Rare / Boss Super Rare', '<strong>Shaymin, Meloetta, Enamorus</strong>', 'Tapu Lele, Buzzwole, Zarude, Munkidori'),
        ('Top Non-Legendary Picks', '<strong>Blissey</strong> (Endless Metal Burst), Sylveon, Gardevoir/Ralts, Sprigatito, Chansey, Hisuian Lilligant', 'Scizor/Kleavor, Breloom (Spore), Kangaskhan, Rillaboom, Serperior, Amoonguss'),
        ('Gym Leader &amp; Weather', 'Lenora (Normal), Milo (Grass) · Sunny (5/8)', 'Ramos (Grass) · Rain (6/15), Clear (8/15), Fog (1/15)'),
        ('Which Should You Pick?', '<strong>Pick Meadow</strong> when prepping Fairy counters for Wave 195/200 (via Fairy Cave), catching Blissey/Chansey, or hunting Shaymin/Meloetta/Enamorus.', 'Pick Jungle if you already have Wave 200 covered and want Rain synergy, Breloom/Scizor, or Tapu Lele/Zarude/Buzzwole.'),
    ], 'Jungle vs Meadow biome comparison')

    cfg = {
        'title': 'PokeRogue Meadow Biome: Spawns, Fairy Cave & Jungle',
        'desc': 'Complete v1.12.3.1 PokeRogue Meadow biome guide: Shaymin, Meloetta, Enamorus & Blissey spawns, 100% Fairy Cave Wave 200 route, and Jungle vs Meadow comparison.',
        'h1': 'PokeRogue Meadow biome: spawns, Fairy Cave &amp; Jungle',
        'lead': '<strong>Meadow is the only 100% entrance into Fairy Cave (the top biome for Wave 195 Rayquaza and Wave 200 Eternatus Fairy counters) and spawns Shaymin, Meloetta, Enamorus, Ralts and Boss Blissey.</strong> Enter from Forest (100%) and choose Meadow over Jungle whenever you need Fairy or Blissey support.',
        'hero_sprite': '492.png',
        'bg_img': 'meadow_bg.png',
        'bg_alt': 'Meadow biome arena backdrop in PokeRogue',
        'slot_icons': ['492.png', '242.png', '700.png', '648.png', '905.png'],
        'top_bosses': 'Shaymin, Meloetta, Enamorus, Blissey, Sylveon, Gardevoir',
        'weather_note': 'Sunny 5/8, Clear 3/8 · Dawn/Day Roselia, Cottonee, Hisuian Lilligant',
        'best_reason': '100% route to Fairy Cave + Blissey/Gardevoir/Sylveon catches',
        'spawns_intro': 'Meadow blends Fairy, Grass and Normal spawns from v1.12.3.1 <code>meadow.ts</code>. Daytime waves (Dawn/Day) add Roselia, Cottonee, Ponyta, Snubbull, Bouffalant, Smoliv and Boss Hisuian Lilligant, while Volbeat and Illumise appear at Dawn, Dusk and Night.',
        'entity_badges': [
            ('492.png', 'Shaymin (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('648.png', 'Meloetta (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('905.png', 'Enamorus (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('242.png', 'Blissey (Boss Rare)', '255 Base HP Endless Metal Burst base'),
            ('700.png', 'Sylveon (Super / Boss Rare)', 'Top Fairy special attacker for Wave 195'),
        ],
        'routing_heading': 'Jungle vs Meadow: Forest exit comparison',
        'media': [
            ('meadow_bg.png', 'Meadow sunny field arena background in PokeRogue', ''),
            ('fairy_cave_bg.png', 'Fairy Cave biome backdrop reached 100 percent from Meadow', ''),
        ],
        'routing_body': '<p>When leaving <strong>Forest</strong> with the Map, players frequently weigh <strong>Meadow (100%) vs Jungle (100%)</strong>. Both are guaranteed exits, so decide by your team’s endgame goal:</p>' + comp,
        'strategy_heading': 'Wave 200 Fairy Cave prep &amp; Gym Leaders (Lenora / Milo)',
        'strategy_body': '<ul><li><strong>Guaranteed Fairy Cave route:</strong> Follow <code>Town → Plains → Grass → Tall Grass → Forest → Meadow → Fairy Cave</code>. Every single transition is 100% with the Map, letting you farm Tinkaton, Dachsbun, Gardevoir and Sylveon before Wave 191.</li><li><strong>Catch Blissey/Chansey for Endless:</strong> Blissey is a Boss Rare here and pairs with Garganacl in our <a href="/pokerogue/dna-splicers/?preset=blissey-garganacl">DNA Splicers Fusion Calculator</a> for the highest-HP Sturdy Metal Burst core in Endless.</li><li><strong>Gym Leaders:</strong> Expect <strong>Lenora</strong> (Normal) or <strong>Milo</strong> (Grass). Fire or Fighting moves sweep both gyms cleanly—especially under Meadow’s frequent Sunny weather (5/8 daytime weight).</li></ul>',
        'actions': [
            ('/pokerogue/biomes/?from=town&to=fairy-cave', 'Town → Meadow → Fairy Cave', 'Load 100% guaranteed Map path'),
            ('/pokerogue/dna-splicers/?preset=blissey-garganacl', 'Blissey Fusion Calc', 'Test Meadow Blissey + Garganacl Sturdy'),
            ('/pokerogue/rayquaza-rival/', 'Wave 195 Mega Rayquaza', 'Use Fairy Cave catches to counter Rival 6'),
            ('/pokerogue/biomes/badlands/', 'Badlands Biome Guide', 'Compare Ground/Rock Groudon route'),
            ('/pokerogue/biomes/', 'All 35 Biomes & Map', 'Return to full 35-biome route finder'),
        ],
        'faqs': [
            ('Should I choose Jungle or Meadow in PokeRogue?', 'Choose Meadow if you want 100% access to Fairy Cave (for Wave 195/200 Fairy counters), Blissey/Chansey, Ralts/Sylveon or Shaymin/Meloetta/Enamorus. Choose Jungle if you want Temple, Rain weather, Breloom/Scizor or Tapu Lele/Zarude/Buzzwole.'),
            ('How do you reach Meadow in PokeRogue?', 'Enter Forest first, then select Meadow (100% exit). The shortest 100% Map chain from Town is Town → Plains → Grass → Tall Grass → Forest → Meadow.'),
            ('Does Meadow lead directly to Fairy Cave?', 'Yes. Meadow exits to Fairy Cave (100%) and Plains (100%), making it the most reliable gateway to Fairy-types in Classic.'),
            ('What Legendaries or Mythicals spawn in Meadow?', 'Shaymin, Meloetta and Enamorus all spawn in Meadow’s Wild Ultra Rare and Boss Super Rare pools.'),
        ],
    }
    return _render_biome_page(ctx, 'meadow', cfg)


def biome_wasteland(ctx):
    table = ctx['table']
    comp = table(['Decision Factor', 'Wasteland (Mountain 50% / Abyss 50%)', 'Volcano (Mountain 100% / Seabed 33.3%)'], [
        ('Boss Ultra Rare / Ultra Rare', '<strong>Dialga</strong> (Boss Ultra Rare), <strong>Regidrago</strong>', '<strong>Reshiram</strong> (Boss Ultra Rare), Moltres, Heatran, Volcanion, Chi-Yu'),
        ('Core Non-Legendary Pool', 'Almost every Dragon pseudo-legendary: Bagon, Gible, Dratini, Frigibax, Larvitar, Deino, Dreepy, Axew, Goomy, Jangmo-o + Fossil Dragons', 'Fire starters (Charmander–Scorbunny), Volcarona/Larvesta, Charcadet/Armarouge, Hisuian Growlithe'),
        ('Next Biome Loop', '<strong>Badlands (100%)</strong> → Mountain (100%) → repeat Wasteland (50%)', 'Beach (100%) or Ice Cave (33.3%)'),
        ('Gym Leaders &amp; Weather', 'Clair, Drayden, Raihan (Dragon) · Clear weather', 'Blaine, Flannery, Kabu (Fire) · Permanent Sunny weather'),
        ('When to Pick It', '<strong>Always grab Wasteland when it rolls (50%)</strong> if you are hunting Dragon carries, pseudo-legendaries, Dialga, or looping Badlands/Mountain.', 'Pick Volcano when Wasteland does not roll on Mountain, or when hunting Fire starters, Reshiram, Heatran or Chi-Yu.'),
    ], 'Volcano vs Wasteland biome comparison')

    cfg = {
        'title': 'PokeRogue Wasteland Biome: Dragon Spawns, Bosses & Map',
        'desc': 'Complete v1.12.3.1 PokeRogue Wasteland biome guide: Dialga, Regidrago & all Dragon pseudo-legendary Day/Night spawns, how to reach it, and Volcano vs Wasteland.',
        'h1': 'PokeRogue Wasteland biome: Dragon spawns &amp; routes',
        'lead': '<strong>Wasteland is PokeRogue’s premier Dragon and pseudo-legendary biome—home to Dialga, Regidrago, Bagon, Gible, Dratini, Frigibax, Deino, Dreepy and Larvitar.</strong> Reach it via a 50% Map exit from Abyss or Mountain, then loop out through Badlands (100%) back to Mountain.',
        'hero_sprite': '483.png',
        'bg_img': 'wasteland_bg.png',
        'bg_alt': 'Wasteland biome arena backdrop in PokeRogue',
        'slot_icons': ['483.png', '895.png', '445.png', '887.png', '998.png'],
        'top_bosses': 'Dialga (Boss Ultra Rare), Regidrago, Garchomp, Dragapult, Baxcalibur',
        'weather_note': 'Always Clear · Dawn/Day Bagon/Goodra/Jangmo-o · Dusk/Night Larvitar/Deino/Dreepy',
        'best_reason': 'Highest concentration of Dragon pseudo-legendaries & Dialga/Regidrago',
        'spawns_intro': 'Wasteland (v1.12.3.1 <code>wasteland.ts</code>) packs nearly every mainline pseudo-legendary line into one 10-wave stretch. Time of day strongly shifts which Dragons spawn: <strong>Dawn/Day</strong> adds Bagon, Jangmo-o and Goomy (specifically regular <strong>Goodra</strong> during Day so it avoids Hisuian evolution), while <strong>Dusk/Night</strong> unlocks Larvitar, Deino, Dreepy, Boss Tyranitar and Boss Dragapult.',
        'entity_badges': [
            ('483.png', 'Dialga (Boss Ultra Rare)', 'Steel/Dragon boss catch target'),
            ('895.png', 'Regidrago (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('445.png', 'Garchomp (Boss)', 'Gible is Common at all times of day'),
            ('887.png', 'Dragapult (Dusk/Night Boss)', 'Dreepy spawns Rare at Dusk & Night'),
            ('998.png', 'Baxcalibur (Boss)', 'Frigibax spawns Rare at all times'),
        ],
        'routing_heading': 'How to get to Wasteland &amp; Volcano vs Wasteland',
        'media': [
            ('wasteland_bg.png', 'Wasteland desolate canyon arena backdrop in PokeRogue', ''),
            ('abyss_bg.png', 'Abyss biome arena backdrop with 50 percent exit into Wasteland', ''),
        ],
        'routing_body': '<p>Wasteland has <strong>no 100% entrance</strong>—both <a href="/pokerogue/biomes/abyss/">Abyss (50%)</a> and <strong>Mountain (50%)</strong> roll Wasteland as an optional Map exit. The fastest route from Town is 6 transitions via Abyss (<code>Town → Plains → Lake → Swamp → Graveyard → Abyss → Wasteland</code>). Once inside, Wasteland exits 100% to <a href="/pokerogue/biomes/badlands/">Badlands</a>, which leads 100% to Mountain so you can loop back into Wasteland or pivot to Volcano:</p>' + comp,
        'strategy_heading': 'Surviving Clair, Drayden &amp; Raihan (Dragon Gym Leaders)',
        'strategy_body': '<ul><li><strong>Carry Fairy or Ice coverage before entering:</strong> Every Gym Leader here (Clair, Drayden, Raihan) and most Dragon Tamers punish teams without Fairy or Ice moves. Remember Raihan mixes Steel/Sand coverage alongside Dragons.</li><li><strong>Fossil Dragons in Super Rare:</strong> Aerodactyl, Tyrunt/Tyrantrum, Dracozolt and Dracovish all spawn in Wasteland’s Super Rare and Boss Rare tables—great for unlocking rare starters without waiting on Egg Gacha.</li><li><strong>Keep a Fairy/Steel pivot:</strong> A Tinkaton or Gardevoir caught earlier via <a href="/pokerogue/biomes/meadow/">Meadow → Fairy Cave</a> trivializes Wasteland’s high-BST Dragon bosses.</li></ul>',
        'actions': [
            ('/pokerogue/biomes/?from=town&to=wasteland', 'Plan Town → Wasteland', 'Shortest 6-hop route via Abyss (50%)'),
            ('/pokerogue/biomes/badlands/', 'Exit: Badlands Biome', '100% exit leading back to Mountain loop'),
            ('/pokerogue/biomes/abyss/', 'Entrance: Abyss Biome', '50% Wasteland & 50% Space hub'),
            ('/pokerogue/rayquaza-rival/', 'Dragon Counter Loadout', 'Fairy/Steel & Ice prep for Dragon bosses'),
            ('/pokerogue/biomes/', 'All 35 Biomes & Map', 'Return to full 35-biome route finder'),
        ],
        'faqs': [
            ('How do you get to Wasteland in PokeRogue?', 'Wasteland has two 50% Map entrances: Abyss (50%) and Mountain (50%). The shortest route from Town is Town → Plains → Lake → Swamp → Graveyard → Abyss → Wasteland (6 transitions).'),
            ('What Legendaries spawn in Wasteland?', 'Dialga is the Boss Ultra Rare spawn in Wasteland, and Regidrago appears in both Wild Ultra Rare and Boss Super Rare pools.'),
            ('Should you go to Volcano or Wasteland from Mountain?', 'Pick Wasteland whenever its 50% exit appears if you want Dragon pseudo-legendaries, Dialga, Regidrago, or the Badlands → Mountain loop. Pick Volcano when hunting Fire starters, Reshiram, Heatran or Chi-Yu.'),
            ('When do Dreepy, Deino and Larvitar spawn in Wasteland?', 'Larvitar (Common), Deino (Uncommon), Dreepy (Rare) and Boss Tyranitar/Dragapult only appear during Dusk and Night waves in Wasteland.'),
        ],
    }
    return _render_biome_page(ctx, 'wasteland', cfg)


def biome_abyss(ctx):
    table = ctx['table']
    exits_comp = table(['Abyss Exit', 'Map Chance', 'Key Legendaries &amp; Goal', 'When to Pick It'], [
        ('<a href="/pokerogue/biomes/?biome=space">Space</a>', '<strong>50%</strong>', 'Rayquaza, Deoxys, Jirachi, Ultra Necrozma, Eternatus prep / Cosmic types', '<strong>Top pick for Legendaries</strong>—Abyss and Fairy Cave share the highest 50% Space roll in the game.'),
        ('<a href="/pokerogue/biomes/wasteland/">Wasteland</a>', '<strong>50%</strong>', 'Dialga, Regidrago &amp; all Dragon pseudo-legendaries (loops via Badlands)', '<strong>Top pick for Dragons</strong>—enters the Wasteland → Badlands → Mountain farming loop.'),
        ('<a href="/pokerogue/biomes/?biome=cave">Cave</a>', '<strong>100%</strong>', 'Fallback into Badlands (100%), Lake (100%) or Laboratory chain', 'Always available when neither Space nor Wasteland appears on your Map roll.'),
    ], 'Abyss three-way exit choices')

    cfg = {
        'title': 'PokeRogue Abyss Biome: Spawns, Night Rule & Space Exit',
        'desc': 'Complete v1.12.3.1 PokeRogue Abyss biome guide: permanent Night rule (arena.ts), Palkia, Yveltal, Darkrai & Galarian Moltres spawns, and Space/Wasteland exits.',
        'h1': 'PokeRogue Abyss biome: spawns, Night rule &amp; Space route',
        'lead': '<strong>Abyss is the only biome permanently locked to Night in v1.12.3.1 (<code>arena.ts</code>) and serves as PokeRogue’s premier late-game junction—branching to Space (50%), Wasteland (50%) and Cave (100%) with Palkia, Yveltal, Darkrai and Galarian Moltres bosses.</strong>',
        'hero_sprite': '484.png',
        'bg_img': 'abyss_bg.png',
        'bg_alt': 'Abyss dark biome arena backdrop in PokeRogue',
        'slot_icons': ['484.png', '717.png', '491.png', '4146.png', '635.png'],
        'top_bosses': 'Palkia, Yveltal (Boss Ultra Rare), Darkrai, Galarian Moltres',
        'weather_note': 'Always Clear · PERMANENT NIGHT & Indoor (arena.ts)',
        'best_reason': 'Guaranteed Night evolutions + 50% Space & 50% Wasteland exits',
        'spawns_intro': 'Abyss (v1.12.3.1 <code>abyss.ts</code>) is packed with Dark, Ghost and late-game Dragon bosses—every encounter tier uses the All-time pool because Abyss locks the clock to Night permanently.',
        'entity_badges': [
            ('484.png', 'Palkia (Boss Ultra Rare)', 'Water/Dragon Endless & Classic boss'),
            ('717.png', 'Yveltal (Boss Ultra Rare)', 'Dark/Flying Oblivion Wing boss'),
            ('491.png', 'Darkrai (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('4146.png', 'Galarian Moltres (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('635.png', 'Hydreigon (Boss Rare)', 'Deino & Dreepy also spawn Super Rare'),
        ],
        'routing_heading': 'Permanent Night rule &amp; Abyss three-way exit strategy',
        'media': [
            ('abyss_bg.png', 'Abyss dark subterranean arena background in PokeRogue', ''),
            ('space_bg.png', 'Space biome arena background reached 50 percent from Abyss', ''),
        ],
        'routing_body': '<p><strong>Source-verified Night lock (<code>src/field/arena.ts</code>):</strong> Inside <code>getTimeOfDay()</code>, <code>BiomeId.ABYSS</code> immediately returns <code>TimeOfDay.NIGHT</code> regardless of the normal 40-wave day/night cycle, and <code>isOutside()</code> returns <code>false</code>. That makes Abyss a reliable biome for triggering <strong>Night-only evolutions</strong> (such as Eevee → Umbreon, Sneasel → Weavile or Gligar → Gliscor) without waiting up to 25 waves for Night.</p><p><strong>Three-way endgame hub:</strong> Entering from Graveyard (100%) gives you two high-value 50% rolls plus a 100% Cave fallback:</p>' + exits_comp,
        'strategy_heading': 'Marnie Gym Leader &amp; low trainer rate (1/16)',
        'strategy_body': '<ul><li><strong>Lowest trainer pressure:</strong> Abyss has a <strong>1/16 trainer chance</strong> (half as frequent as Badlands or Meadow), making it ideal for hunting wild shinies, Darkrai, Galarian Moltres or Boss Palkia/Yveltal without burning healing items on trainer waves.</li><li><strong>Gym Leader Marnie (Dark):</strong> Bring a Fairy or Fighting attacker (Tinkaton, Gardevoir, Lucario) to sweep both Marnie and Abyss’s Dark-heavy wild pool—watch out for Boss Gengar and Sableye/Spiritomb Ghost coverage.</li><li><strong>Shortest 100% route from Town:</strong> Follow <code>Town → Plains → Lake → Swamp → Graveyard → Abyss</code> (5 transitions, all 100% with Map). You can also branch into Swamp (50%) via <a href="/pokerogue/biomes/slum/">Slum</a> if you started down the Metropolis route.</li></ul>',
        'actions': [
            ('/pokerogue/biomes/?from=town&to=space', 'Plan Town → Abyss → Space', 'Shortest 6-hop route to Space Legendaries'),
            ('/pokerogue/biomes/wasteland/', 'Exit: Wasteland (50%)', 'Dragon pseudo-legendary & Dialga biome'),
            ('/pokerogue/biomes/slum/', 'Metropolis → Slum → Swamp', 'Alternate route feeding Graveyard → Abyss'),
            ('/pokerogue/rayquaza-rival/', 'Space Target: Rayquaza', 'Wave 195 Boss & player Rayquaza build'),
            ('/pokerogue/biomes/', 'All 35 Biomes & Map', 'Return to full 35-biome route finder'),
        ],
        'faqs': [
            ('Is Abyss always Night in PokeRogue?', 'Yes. In v1.12.3.1 src/field/arena.ts, Abyss is the only biome that unconditionally returns TimeOfDay.NIGHT, letting you trigger Night-only evolutions on any wave.'),
            ('What Legendaries spawn in Abyss?', 'Palkia and Yveltal are Boss Ultra Rare spawns, while Darkrai and Galarian Moltres appear in Wild Ultra Rare and Boss Super Rare pools.'),
            ('How do you reach Abyss in PokeRogue?', 'Abyss is entered 100% from Graveyard. The fastest guaranteed Map chain from Town is Town → Plains → Lake → Swamp → Graveyard → Abyss (5 transitions).'),
            ('What are all exits from Abyss?', 'Abyss exits to Cave (100%), Space (50%) and Wasteland (50%).'),
        ],
    }
    return _render_biome_page(ctx, 'abyss', cfg)


def biome_slum(ctx):
    table = ctx['table']
    exits_comp = table(['Slum Exit', 'Map Chance', 'Downstream Chain &amp; Targets', 'When to Pick It'], [
        ('<a href="/pokerogue/biomes/?from=slum&to=laboratory">Construction Site</a>', '<strong>100%</strong>', 'Construction Site → Power Plant → Factory → Laboratory (50%) · Steel, Electric, Fighting &amp; Mewtwo/Miraidon/Melmetal', '<strong>Pick Construction Site</strong> to stay on the urban/industrial Steel &amp; Electric chain toward Factory and Laboratory.'),
        ('<a href="/pokerogue/biomes/?from=slum&to=abyss">Swamp</a>', '<strong>50%</strong>', 'Swamp → Graveyard (100%) → <a href="/pokerogue/biomes/abyss/">Abyss (100%)</a> → Space (50%) / <a href="/pokerogue/biomes/wasteland/">Wasteland (50%)</a>', '<strong>Pick Swamp when it rolls (50%)</strong> to pivot off the Metropolis start straight into the Abyss → Space/Wasteland Legendary highway.'),
    ], 'Slum exit comparison: Construction Site vs Swamp')

    cfg = {
        'title': 'PokeRogue Slum Biome: Spawns, Guzzlord & Map Exits',
        'desc': 'Complete v1.12.3.1 PokeRogue Slum biome guide: Guzzlord, Weavile & Toxtricity spawns, Piers Gym, 1/6 trainer rate, and Construction Site vs Swamp exits.',
        'h1': 'PokeRogue Slum biome: spawns, bosses &amp; map exits',
        'lead': '<strong>Slum is just 3 guaranteed Map hops from Town (Town → Plains → Metropolis → Slum), spawns Guzzlord, Pawniard, Sneasel/Weavile and Galarian Weezing, and splits into Construction Site (100%) or Swamp (50%).</strong> Watch its high 1/6 trainer wave rate.',
        'hero_sprite': '799.png',
        'bg_img': 'slum_bg.png',
        'bg_alt': 'Slum alley biome arena backdrop in PokeRogue',
        'slot_icons': ['799.png', '461.png', '849.png', '966.png', '4110.png'],
        'top_bosses': 'Guzzlord (Ultra Rare), Weavile, Toxtricity, Revavroom, Galarian Weezing',
        'weather_note': 'Always Clear · Dusk/Night adds Shuppet to Common pool',
        'best_reason': 'Fast 3-hop Metropolis shortcut to Industrial/Laboratory or Swamp → Abyss',
        'spawns_intro': 'Slum (v1.12.3.1 <code>slum.ts</code>) is a Poison/Dark urban biome packed with strong mid-game Steel and Dark evolutions (Pawniard → Bisharp/Kingambit, Sneasel → Weavile, Varoom → Revavroom, Toxel → Toxtricity) plus Ultra Beast <strong>Guzzlord</strong>. During Dusk and Night waves, Shuppet joins the Common pool.',
        'entity_badges': [
            ('799.png', 'Guzzlord (Ultra Rare)', 'Wild Ultra Rare & Boss Super Rare'),
            ('461.png', 'Weavile (Boss Rare)', 'Fast Ice/Dark check for Wave 145/195 Rayquaza'),
            ('849.png', 'Toxtricity (Boss Rare)', 'Electric/Poison Punk Rock spread attacker'),
            ('966.png', 'Revavroom (Boss Rare)', 'Steel/Poison pivot · Varoom spawns Rare'),
            ('4110.png', 'Galarian Weezing (Boss Rare)', 'Poison/Fairy Neutralizing Gas utility'),
        ],
        'routing_heading': 'Construction Site (100%) vs Swamp (50%) exit choice',
        'media': [
            ('slum_bg.png', 'Slum urban alley arena background in PokeRogue', ''),
            ('abyss_bg.png', 'Abyss biome reached via Slum to Swamp to Graveyard chain', ''),
        ],
        'routing_body': '<p>Because Slum sits only 3 guaranteed transitions away from Town (<code>Town → Plains → Metropolis → Slum</code>), it is the fastest pivot point in early Classic. Choose between its two exits based on your carry’s needs:</p>' + exits_comp,
        'strategy_heading': 'High 1/6 trainer density &amp; Gym Leader Piers',
        'strategy_body': '<ul><li><strong>Prepare for 1/6 trainer waves:</strong> Slum shares one of the highest trainer rates in Classic (Bikers, Officers, Roughnecks, Hooligans, Bakers). That gives great early money and EXP—especially with an Amulet Coin from <a href="/pokerogue/delibirdy/">Delibirdy</a>—but keep potions ready so Poison/Dark status moves do not chip your lead down.</li><li><strong>Gym Leader Piers (Dark):</strong> Fighting and Fairy moves clean up Piers and most of Slum’s Dark roster, while Ground moves erase its Poison/Steel bosses (Muk, Weezing, Toxtricity, Revavroom).</li><li><strong>Catch Sneasel / Weavile or Galarian Weezing early:</strong> Weavile’s fast Ice STAB helps against <a href="/pokerogue/rayquaza-rival/">Wave 145 &amp; 195 Rayquaza</a>, while Galarian Weezing (Poison/Fairy) walls Dragon and Fighting threats cleanly.</li></ul>',
        'actions': [
            ('/pokerogue/biomes/?from=town&to=slum', 'Plan Town → Slum (3 Hops)', 'Fastest 100% route via Metropolis'),
            ('/pokerogue/biomes/?from=slum&to=laboratory', 'Slum → Laboratory Route', 'Industrial Steel/Electric chain'),
            ('/pokerogue/biomes/abyss/', 'Swamp → Abyss Branch', 'Pivot 50% Swamp into Space/Wasteland'),
            ('/pokerogue/delibirdy/', 'Delibirdy Economy Guide', 'Stack Amulet Coins for 1/6 trainer waves'),
            ('/pokerogue/biomes/', 'All 35 Biomes & Map', 'Return to full 35-biome route finder'),
        ],
        'faqs': [
            ('How do you get to Slum in PokeRogue?', 'Slum is 3 guaranteed transitions from Town with the Map: Town → Plains (100%) → Metropolis (100%) → Slum (100%).'),
            ('What Ultra Rare Pokémon spawns in Slum?', 'Guzzlord is the Wild Ultra Rare and Boss Super Rare encounter in Slum, while Weavile, Toxtricity, Revavroom and Galarian Weezing occupy the Boss Rare pool.'),
            ('Where does Slum lead next?', 'Slum exits to Construction Site (100%) and Swamp (50%). Construction Site continues toward Power Plant, Factory and Laboratory, while Swamp pivots toward Graveyard and Abyss.'),
            ('Who is the Gym Leader in Slum?', 'Piers (Dark-type) is the sole Gym Leader in Slum, and Slum has a high 1/6 regular trainer wave chance.'),
        ],
    }
    return _render_biome_page(ctx, 'slum', cfg)


EXTRA_BUILDERS = [
    ('delibirdy', delibirdy),
    ('biomes/badlands', biome_badlands),
    ('biomes/meadow', biome_meadow),
    ('biomes/wasteland', biome_wasteland),
    ('biomes/abyss', biome_abyss),
    ('biomes/slum', biome_slum),
]
