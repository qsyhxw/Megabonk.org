"""Warhammer Survivors buquan batch (2026-12-08).

Creates 3 new guides:
- /warhammer-survivors/tier-list/      (weapon & champion tier list for 40K and AoS)
- /warhammer-survivors/items/          (all 22 passive items + key relics)
- /warhammer-survivors/enhancements/   (upgrade order + cross-universe Bonus Ranks)

Updates 4 existing pages (preserving existing title, description, H1, canonical):
- /warhammer-survivors/secrets/        (full 40K & AoS incantations + key riddles)
- /warhammer-survivors/followers/      (5-follower Lasgun trap + Bit Box first-pickup fix)
- /warhammer-survivors/maps/           ('Eavy Metal unlock + Hanniver Toll grid location)
- /warhammer-survivors/tips/           (single-weapon survival objective + 10-minute chest rule)
"""
from html import escape
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
A = '/assets/warhammer-survivors/'
UPDATED = '8 December 2026'
VERSION = 'Steam v2.1.9'

# ---------------------------------------------------------------------------
# Data: Tier List
# ---------------------------------------------------------------------------
WEAPONS_40K = [
    ('S', 'Shield of Faith', "Emperor's Wrath", "Bugman's Tankard",
     'Best defensive slot in 40K. Blocks early swarms and scales cleanly into late aura setups; buffed in damage and knockback in v2.1.8.'),
    ('S', 'Whirlwind Battery', 'Orbital Bombardment', 'Liquid Green Stuff',
     'Top screen-wide ranged clear for dense late-game waves once evolved.'),
    ('S', 'Lasgun', 'Meltagun', 'Gauntlet',
     'Strong boss-killing beam (buffed in v2.1.8) and recruits Trooper Bartosz Kozlowski toward follower objectives.'),
    ('S', 'Flamer', 'Heavy Flamer', 'Glue',
     'Highest early-game wave and elite melt; pair with knockback or range so fast enemies cannot close the gap.'),
    ('S', 'Crozius Arcanum', 'Benediction of Fury', 'Lightning Bolt',
     'Reliable melee-arc staple that fits almost any 40K loadout without demanding niche passives.'),
    ('S', 'Nuln Oil', 'Mordant Earth', 'Hourglass',
     'High-utility area damage and status control available in both universes.'),
    ('A', 'Chainsword', 'Eviscerator Chainsword', 'Tape Measure',
     'Easiest early evolution for new saves; Tape Measure unlocks after surviving 1 minute.'),
    ('A', 'Boltgun', 'Heavy Bolter', 'Dice Cube',
     'Aim-assist added in v2.1.8 smooths out early levels; Heavy Bolter carries ranged 40K clears.'),
    ('A', 'Ardent Blade', 'Weapon of the Matriarch', 'Tactical Rock (max)',
     'Strong melee evolution and mandatory Extremis counter for Great Unclean One.'),
    ('A', 'Power Fist', 'Gauntlets of Ultramar', 'Codex Astartes',
     'Heavy close-range burst and mandatory Extremis counter for Norn Emissary.'),
    ('D', 'Storm Eagle Rocket', 'Deathstrike Missile', 'White Dwarf',
     'Avoid for normal progression runs; its awkward firing pattern and XP pacing underperform compared with standard ranged picks.'),
    ('D', 'Mechanical Bite', 'Remote Detonation', 'Sabaton',
     'Too inconsistent for a primary slot outside dedicated follower or fun setups.'),
]

WEAPONS_AOS = [
    ('S', 'Grandblade', 'Celestial Greatsword', 'Tape Measure',
     'Premier AoS damage and coverage weapon; sweeps thick waves safely once evolved.'),
    ('S', 'Cyclone Sword', 'Voice of God-King', 'Magnet',
     'Huge area coverage paired with Magnet pickup convenience for fast leveling.'),
    ('S', 'Tempest Axes', 'Whirlwind Axes', 'Sabaton',
     'Massive output from your very first AoS runs; rewards active movement and kiting.'),
    ('S', 'Stormcharged Warhammer', 'Uskavar the Sunderer → Ghal Maraz', 'Tactical Rock (max) + Null Pendant (max)',
     'Multi-stage evolution powerhouse and mandatory counter for Skarbrand.'),
    ('S', 'Brace of Pistols', 'Duelling Pistols', 'Bandolier',
     'Fast rapid-fire coverage that shreds high-density AoS swarms.'),
    ('S', 'Poisoned Throwing Knives', 'Bladed Vortex', 'Gauntlet',
     'Consistent damage-over-time and multi-target clear when paired with Gauntlet.'),
    ('A', 'Boltstorm Pistol', 'Typhoon Crossbow', 'Dice Cube',
     'Reliable ranged AoS evolution once Dice Cube is unlocked by holding four weapons.'),
    ('A', 'Flintlock Pistols', 'Anti-Wizard Flintlock', 'Ardcoat',
     'Solid single-target burst and mandatory Extremis counter for Vizzik Skour.'),
    ('A', 'Fyrestorm Greataxe', 'Zangrom-Thaz', "Kragg Blackhammer's Master Rune",
     'Hard-hitting cleave and mandatory Extremis counter for Trugg the Troggoth King.'),
    ('D', 'Mystical Ward', 'Warding Lantern', 'Glue',
     'Avoid in standard builds; relying on taking damage to trigger effects slows clear speed.'),
]

CHAMPIONS_TIER = [
    ('40K', 'Sister Superior Amalia Novena', 'Best 40K starter (400 coins)',
     'Gains +10% Range every 10 levels and unlocks Shield of Faith; makes early Eviscerator Chainsword runs effortless.'),
    ('40K', 'Brother Luca Amasius', 'Best early ranged 40K (200 coins)',
     'Cheap unlock with Boltgun starting weapon; smooth path straight into Heavy Bolter after v2.1.8 aim-assist.'),
    ('40K', 'Canoness Aurora Veritas', 'Best fire / aggressive 40K',
     'Strong synergy with Flamer and high-output aggressive builds.'),
    ('40K', 'Technoarcheologist Daedalosus', 'Best late-game / farming 40K',
     'Excels in heavy-armor, high-corruption gold farming and late-stage survival setups.'),
    ('AoS', 'Celestant-Prime', 'Best all-round AoS champion',
     'Top overall stats and screen-wide wave clear across every Age of Sigmar stage.'),
    ('AoS', 'Neave Blacktalon', 'Best first-hour AoS starter (default)',
     'Starts unlocked with Tempest Axes, giving immediate access to Whirlwind Axes with Sabaton.'),
    ('AoS', 'Commander Bastian Carthalos / Yndrasta', 'Best AoS boss & scaling picks',
     'High durability and sustained damage for deep runs and Extremis boss clears.'),
    ('AoS', 'Lorai', 'Best multi-evolution / endless AoS',
     'Enables chaotic multi-evolution late-game runs once your passive pool is unlocked.'),
]

# ---------------------------------------------------------------------------
# Data: Passive Items & Relics
# ---------------------------------------------------------------------------
PASSIVES = [
    ('Tape Measure', 'Both', '+10% Range per rank (+50% max)', '40K: Survive 1 minute · AoS: Open 2 chests in one run', 'Chainsword → Eviscerator Chainsword (40K); Grandblade → Celestial Greatsword (AoS)'),
    ('Bandolier', 'Both', '-8% Reload time per rank (-40% max)', '40K: Boltgun to level 4 · AoS: Boltstorm Pistol to level 4', 'Frag Grenade → Ripper Pistol (40K); Brace of Pistols → Duelling Pistols (AoS)'),
    ('Hourglass', 'Both', '+10% Sustain / duration per rank (+50% max)', 'Survive 10 minutes with any character in one run', 'Nuln Oil → Mordant Earth (Both)'),
    ('Gauntlet', 'Both', '+10% Strength / damage per rank (+50% max)', 'Unlocked by default in both universes', 'Lasgun → Meltagun (40K); Poisoned Throwing Knives → Bladed Vortex (AoS)'),
    ('Dice Cube', 'Both', '+1 extra Attack / projectile per rank (+2 max)', '40K: D6 Dice to level 6 · AoS: Hold 4 weapons at once', 'Boltgun → Heavy Bolter (40K); Boltstorm Pistol → Typhoon Crossbow (AoS)'),
    ('Scatter Dice', 'Both', '+10% Chance per rank', '40K: Collect 5 Blast Templates · AoS: Collect 10 Endless Spells', 'D6 Dice → Sustained Fire Dice (Both)'),
    ('Sabaton', 'Both', '+10% Movement speed per rank', '40K: Collect 5 Onslaught pickups · AoS: Survive 1 minute', 'Mechanical Bite → Remote Detonation (40K); Tempest Axes → Whirlwind Axes (AoS)'),
    ("Bugman's Tankard", 'Both', '+0.2 Wounds/sec recovery (+1 HP/s max)', 'Have 2 Followers in your squad in one run', "Shield of Faith → Emperor's Wrath (40K); Nebulous Sea Fog → Aquatic Illusions (AoS)"),
    ('Figure Case', 'Both', '+1 Redeployment (revive with 50% Wounds)', 'Have 5 distinct Followers in your squad in one run', 'Battle Cannon → Side Sponsons (40K); Blade of the High Heavens → Thengavar (AoS)'),
    ('Glue', 'Both', '-1 incoming damage & retaliatory damage (+5 Save max)', 'Unlock via early Objectives in each universe', 'Flamer → Heavy Flamer (40K); Mystical Ward → Warding Lantern (AoS)'),
    ('Liquid Green Stuff', 'Both', '+20% Max Wounds per rank (+100% max)', 'Unlock via early survival Objectives', 'Whirlwind Battery → Orbital Bombardment (40K); Brazier Staff → Master of Runes (AoS)'),
    ('White Dwarf', 'Both', '+8% Experience per rank (+40% Veterancy max)', 'Unlock via leveling Objectives', 'Storm Eagle Rocket → Deathstrike Missile (40K); Rope & Grapnel → Ghost of Rhea (AoS)'),
    ('Lightning Bolt', 'Both', '+10% Projectile speed per rank', 'Unlock via early combat Objectives', 'Storm Bolter → Assault Cannon (40K); Crozius Arcanum → Benediction of Fury (40K)'),
    ('Magnet', 'Both', 'Increases XP gem and drop pickup radius', 'Unlock via early Objectives', 'Combat Shotgun → Executioner Shotgun (40K); Cyclone Sword → Voice of God-King (AoS)'),
    ('Golden Demon', 'Both', '+10% Coins earned per rank', 'Unlock via coin/run Objectives', 'Fidelis → Purgator Mirabilis (40K); Twin-Tailed Cat → Enchanted Glove (AoS)'),
    ('Chaos Sigil', 'Both', 'Increases enemy speed, HP, quantity and spawn rate', 'Unlock via high-difficulty Objectives', 'Spear of the Faithful → Thorn of the White Rose (40K)'),
    ('Ardcoat', 'Both', 'Extends post-hit invulnerability window', 'Stage drop / Objective (v2.1.9 fixed 40K Hobby Table drops)', 'Smite → Fury of the Ancients (40K); Flintlock Pistols → Anti-Wizard Flintlock (AoS)'),
    ('Tactical Rock', 'Both', 'Boosts Strength, Skill, Sustain & Range; attracts tougher enemies', '40K: Imperial Shipyard (with Auspex) · AoS: Bloodwind Spoil (with Arcanoscope)', 'Ardent Blade → Weapon of the Matriarch (40K); Stormcharged Warhammer → Uskavar the Sunderer (AoS)'),
    ('Codex Astartes', '40K', 'Boosts combat stats, adds projectiles and reduces Corruption', 'Hidden passive on Death World Invasion (reveal with Auspex)', 'Power Fist → Gauntlets of Ultramar (40K)'),
    ('Da Lucky Stikk', '40K', 'Boosts Chance and Bait (enemy spawn count)', '40K: Bring Auspex to Ork Stronghold and locate Makari on the map', 'Power Klaw → Bale Eye (40K)'),
    ('Amberbone', 'AoS', 'Age of Sigmar stage relic/passive boost', 'Found on Gnarlwood (AoS) / AoS milestone', 'Fusil-Cannon → Long-Fusil (AoS)'),
    ("Kragg Blackhammer's Master Rune", 'AoS', 'Grants +1 level to all other held passive items', 'Age of Sigmar hidden passive (reveal with Arcanoscope)', 'Fyrestorm Greataxe → Zangrom-Thaz (AoS)'),
    ('Null Pendant', 'AoS', 'Reduces damage from Manifestations and Endless Spells', 'AoS: Defeat Nagash on Necropolis (unlocks after beating all 3 AoS Extremis bosses)', 'Uskavar the Sunderer → Ghal Maraz (AoS)'),
]

RELICS = [
    ('Auspex', '40K', 'Desert Wasteland', 'Reveals hidden passives, collectibles and secrets on every 40K pause map. Grab this first before hunting Codex Astartes, Tactical Rock or The Book of Tzeentch.'),
    ('Arcanoscope', 'AoS', 'Gnarlwood / The Twin-Tailed City', 'Age of Sigmar equivalent of the Auspex; marks hidden passives and collectibles on every AoS map (check Gnarlwood first, or Twin-Tailed City depending on build).'),
    ('Signum Array', '40K', 'Ork Stronghold (bottom-right ?)', 'Adds rescue markers to every 40K map, including The Legend of Catachan on Imperial Bastion.'),
    ('The Book of Tzeentch', '40K', 'Death World Invasion (with Auspex)', 'Permanently unlocks the Warhammer 40,000 Secrets menu and Incantation Entry.'),
    ('Eye of Tzeentch', 'AoS', 'Gnarlwood (with Arcanoscope)', 'Permanently unlocks the Age of Sigmar Secrets menu and Incantation Entry.'),
    ('Astropathic Relays', '40K', 'Imperial Bastion, Gallowdark, Ork Stronghold, Imperial Shipyard, Death World Invasion, Hobby Table', 'Activating relays enables merchant Daedalosus on those stages and completes the 40K Teleportarium secret riddle.'),
]

# ---------------------------------------------------------------------------
# Data: Enhancements
# ---------------------------------------------------------------------------
ENHANCEMENTS = [
    ('S (Buy first)', 'Attacks', '2 (1 base + 1 bonus)', '5,000 coins (base)', '+1 projectile per rank (+2 max)',
     'Single biggest early DPS jump; doubling level-1 projectiles solves the 5-minute swarm wall.'),
    ('S (Buy first)', 'Save', '5 (4 base + 1 bonus)', '100 coins (base)', '-0.5 incoming damage per rank (-2.5 max)',
     'Cheap flat damage reduction that beats raw max health against early chip damage.'),
    ('S (Core)', 'Strength', '10 (9 base + 1 bonus)', '100 coins (base)', '+4% to +5% damage per rank (+40%–50% max; buffed in v2.1.8)',
     'Scales every weapon and pairs directly with Attacks for faster kills.'),
    ('S (Safety)', 'Redeployment', '2 (1 base + 1 bonus)', 'High tier', '+1 revive per rank',
     'Turns mistakes on 25-minute Extremis bosses into completed runs.'),
    ('S (Consistency)', 'Reroll', 'Multiple + 1 bonus', 'Mid tier', 'Extra level-up choice rerolls',
     'Prevents bricked runs when hunting a specific evolution companion passive.'),
    ('A (Economy)', 'Aura', '5 (4 base + 1 bonus)', '300 coins (base)', '+10% pickup radius per rank (+50% max)',
     'Vacuums XP gems faster in the first 10 minutes, outperforming raw XP boosts early.'),
    ('A (Economy)', 'Tithe', '10 (9 base + 1 bonus)', 'Mid/High tier', '+5% coin gain per rank (+50% max)',
     'Accelerates meta progression so expensive late upgrades take far fewer runs.'),
    ('A (Scaling)', 'Reload', 'Multiple + 1 bonus', 'Mid tier', 'Faster weapon firing rate (buffed in v2.1.8)',
     'High value for ballistic and rapid-fire builds like Heavy Bolter and Duelling Pistols.'),
    ('A (Scaling)', 'Veterancy', '10 (9 base + 1 bonus)', 'Mid/High tier', '+2% XP gain per rank (+20% max)',
     'Helps hit level 50–60 map unlock thresholds reliably before the 25-minute boss.'),
]

# ---------------------------------------------------------------------------
# Data: Secrets / Incantations (for /secrets/ UPDATE)
# ---------------------------------------------------------------------------
INCANTATIONS_40K_CHAMPS = [
    ('catachandevil', 'The Legend of Catachan'),
    ('blessedbetheomnissiah', 'Balphamus Vaulk'),
    ('defenderofthefaith', 'Canoness Aurora Veritas'),
    ('daemonbreaker', 'Celestian Sacresant Aveline Aboyé'),
    ('warriorpriest', "Chaplain Fo'Baran"),
    ('fortressofarrogance', 'Commissar Sebastian Yarrick'),
    ('r-vr', 'K9 Mastiff'),
    ('cadiastands', 'Knight-Commander Pask'),
    ('rubiconprimaris', 'Lieutenant Demetrian Titus'),
    ('armourofantilochus', 'Chapter Master Marneus Calgar'),
    ('soulshackle', 'Max Mahon'),
    ('lordofdeath', 'Chief Librarian Mephiston'),
    ('highlordofterra', 'High Abbess Morvenn Vahl'),
    ('faithandduty', 'Saint Celestine'),
    ('phalanx', 'Sergeant Furan'),
    ('handofdefiance', 'Captain Tor Garadon'),
    ('classicartwork', 'Black Templars Castellan'),
    ('blackstonefortress', 'Technoarcheologist Daedalosus'),
]

INCANTATIONS_40K_SYS = [
    ('wargear', 'All standard 40K weapons and passives (older lists also note arsenal)'),
    ('apocalypse', 'All 40K weapon evolutions'),
    ('crimsonking', 'The Book of Tzeentch relic'),
    ('ferrocrete', "Imperial Bastion + 'Eavy Metal mode"),
    ('spacehulk', "Gallowdark + 'Eavy Metal mode"),
    ('greenisdabest', "Ork Stronghold + 'Eavy Metal mode"),
    ('navisimperialis', "Imperial Shipyard + 'Eavy Metal mode"),
    ('articulomortis', "Death World Invasion + 'Eavy Metal mode"),
    ('shadowinthewarp', "Desert Wasteland + 'Eavy Metal mode"),
]

INCANTATIONS_40K_TAROT = [
    ('ignorama', '0: The Fool'),
    ('degalaxisprofundi', 'I: Galaxy'),
    ('gargantuaperditum', 'III: The Hulk'),
    ('clavargentis', 'IV: The Silver Key'),
    ('deimperator', 'VIII: The God-Emperor'),
    ('malevolus', 'IX: Daemon'),
    ('angelusmortis', 'X: Astartes'),
    ('debellicosanovitius', 'XIV: The Young Warrior'),
    ('undaeimmaterium', 'XV: The Tides of the Warp'),
    ('vitalitusasperium', 'XVI: The Tree of Life'),
]

INCANTATIONS_AOS = [
    ('thunderstrike', 'Champion: Sharynn Azurwrath'),
    ('saviourofcinderfall', 'Champion: Hanniver Toll'),
    ('zharrgrim', 'Champion: Ulgromthier'),
    ('clavismagna', 'Champion: Valius, the Keeper Aqshian'),
    ('kronuscounter', 'Relic: Arcanoscope'),
    ('discipleoftzeentch', 'Relic: Eye of Tzeentch'),
    ('beastmode', 'Relic/Passive: Amberbone'),
    ('aethergold', 'Relic: Atmospheric Anatomiser'),
    ('realmofshadow', 'Lore/Card: 0 – The Realm of Ulgu'),
    ('godbeast', 'Lore/Card: I – Dracothian'),
    ('sigmarabulus', 'Lore/Card: II – The Twin-Tailed Comet'),
    ('doomvarag', 'Lore/Card: VI – Glimmerlust'),
]

RIDDLES_40K = [
    ('With all relays are active, make an offering to the Tech-Priest of Mars.',
     'Purchase Balphamus Vaulk as a playable champion.'),
    ('With all heroes assembled, one more shall appear, ready to lead them in His name.',
     'Unlock all standard champions in the Warhammer 40,000 universe.'),
    ('With the teleportarium secured, ignite the beacons upon each world.',
     'Activate the Astropathic Relay relic on every 40K stage.'),
    ('Stay vigilant with a four-legged friend at your side.',
     'Complete a stage with Max Mahon and K9 Mastiff in your retinue to unlock alternate skins.'),
    ('Banish the Pale King into the Immaterium.',
     'Defeat Mortarion on Perils of the Warp to unlock the Standard of the Emperor Ascendant.'),
]

EXTRA_CSS = (
    '<style>'
    '.tier-badge{display:inline-block;font-family:var(--display);font-weight:700;font-size:12px;'
    'padding:2px 8px;border:1px solid;letter-spacing:.08em}'
    '.t-s{color:#ffe082;border-color:#c9a24a;background:#2b2310}'
    '.t-a{color:#9fd3e8;border-color:#2f6f8f;background:#13232c}'
    '.t-d{color:#e07a6a;border-color:#7b2b22;background:#2a1412}'
    '.u-tag{display:inline-block;font-size:10px;letter-spacing:.1em;padding:2px 6px;border:1px solid;margin-left:6px}'
    '.u40k{color:#e07a6a;border-color:#7b2b22}.uaos{color:#8ec5e0;border-color:#2c5a70}.uboth{color:#e8c874;border-color:#a88a45}'
    '</style>'
)


def utag(u):
    if u == '40K':
        return '<span class="u-tag u40k">40K</span>'
    if u == 'AoS':
        return '<span class="u-tag uaos">AoS</span>'
    return '<span class="u-tag uboth">Both</span>'


def tbadge(t):
    cls = 't-s' if t.startswith('S') else ('t-a' if t.startswith('A') else 't-d')
    return f'<span class="tier-badge {cls}">{escape(t)}</span>'


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


# ---------------------------------------------------------------------------
# New Page 1: /warhammer-survivors/tier-list/
# ---------------------------------------------------------------------------
def tier_list_body():
    rows_40k = ''.join(
        f'<tr><td>{tbadge(t)}</td><td><strong>{escape(w)}</strong></td><td>{escape(evo)}</td><td>{escape(p)}</td><td>{escape(why)}</td></tr>'
        for t, w, evo, p, why in WEAPONS_40K
    )
    rows_aos = ''.join(
        f'<tr><td>{tbadge(t)}</td><td><strong>{escape(w)}</strong></td><td>{escape(evo)}</td><td>{escape(p)}</td><td>{escape(why)}</td></tr>'
        for t, w, evo, p, why in WEAPONS_AOS
    )
    rows_ch = ''.join(
        f'<tr><td><strong>{escape(name)}</strong>{utag(u)}</td><td>{escape(role)}</td><td>{escape(why)}</td></tr>'
        for u, name, role, why in CHAMPIONS_TIER
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · TIER LIST</p>
<h1>Warhammer Survivors tier list: best weapons and champions</h1>
<div class="answer"><p><strong>In 40K, prioritize Shield of Faith, Whirlwind Battery, Lasgun (Meltagun) and Flamer; in Age of Sigmar, prioritize Grandblade, Cyclone Sword, Tempest Axes and Stormcharged Warhammer.</strong> For champions, start with <strong>Sister Superior Amalia Novena</strong> (40K) or <strong>Neave Blacktalon</strong> (AoS), then move to <strong>Celestant-Prime</strong> and <strong>Daedalosus</strong> for late-game clears.</p></div>
<p class="byline">Megabonk.org editors · Updated {UPDATED} · {VERSION}</p></header>
<nav class="toc" aria-label="On this page"><a href="#weapons-40k">40K weapon tiers</a><a href="#weapons-aos">AoS weapon tiers</a><a href="#champions">Best champions</a><a href="#avoid">Traps to avoid</a></nav>
<div class="article-layout"><article class="prose">
<section id="weapons-40k"><h2>Warhammer 40,000 weapon tier list</h2>
<p>Rankings weigh crowd clear, boss damage, passive accessibility and reliability across standard 25-minute stages. Note that Steam Hotfix v2.1.8 buffed <strong>Boltgun</strong> (aim-assist), <strong>Meltagun</strong> (damage and duration), <strong>Emperor’s Wrath</strong> (damage and knockback) and <strong>Assault Cannon</strong> (nearest-target rotation).</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="40K weapon tier list, scroll horizontally"><table><thead><tr><th>Tier</th><th>Base weapon</th><th>Evolution</th><th>Companion passive</th><th>Why it ranks here</th></tr></thead><tbody>{rows_40k}</tbody></table></div>
<figure><img src="{A}builds/eviscerator-chest.webp" width="650" height="731" alt="Chest evolving Chainsword into Eviscerator Chainsword in Warhammer Survivors" loading="lazy" decoding="async"></figure>
</section>
<section id="weapons-aos"><h2>Age of Sigmar weapon tier list</h2>
<p>Age of Sigmar favors sweeping melee arcs and high-density status weapons. Keep one passive slot open for your stage’s Extremis boss counter when pushing new maps.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Age of Sigmar weapon tier list, scroll horizontally"><table><thead><tr><th>Tier</th><th>Base weapon</th><th>Evolution</th><th>Companion passive</th><th>Why it ranks here</th></tr></thead><tbody>{rows_aos}</tbody></table></div>
</section>
<section id="champions"><h2>Best champions in 40K and Age of Sigmar</h2>
<p>Champions cannot cross between universes. Pick a cheap starter with reliable wave control while farming coins for <a href="/warhammer-survivors/enhancements/">Enhancements</a>, then transition into late-game scalers.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Best champions by universe, scroll horizontally"><table><thead><tr><th>Champion</th><th>Best role</th><th>Why pick them</th></tr></thead><tbody>{rows_ch}</tbody></table></div>
<figure><img src="{A}catachan/character-select.webp" width="975" height="485" alt="Warhammer Survivors champion selection screen showing stats and passive traits" loading="lazy" decoding="async"></figure>
<p>For full unlock conditions on all 40 champions, open the <a href="/warhammer-survivors/characters/">all champions &amp; unlocks guide</a>.</p>
</section>
<section id="avoid"><h2>Weapons and habits to avoid</h2>
<ul>
<li><strong>Do not fill passive slots before checking evolutions:</strong> Taking unlinked passives locks you out of late evolutions. Check the <a href="/warhammer-survivors/evolutions/">all 38 weapon evolutions</a> table before level 10.</li>
<li><strong>Skip damage-taken weapons like Mystical Ward:</strong> Building around getting hit slows your XP curve and increases risk near the 20-minute waves.</li>
<li><strong>Avoid Storm Eagle Rocket on progression runs:</strong> Its slow cadence and awkward targeting make early survival harder than Heavy Bolter or Meltagun.</li>
<li><strong>Always check the Extremis counter first:</strong> Even an S-tier weapon cannot damage a 25:00 Extremis boss without its required counter evolution—check <a href="/warhammer-survivors/bosses/">all 6 Extremis bosses</a> before launching a clear attempt.</li>
</ul>
<p>Ready to assemble a full run? See our <a href="/warhammer-survivors/best-builds/">5 best builds with upgrade order →</a></p>
</section>
<p><a href="#guide">Back to top ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# New Page 2: /warhammer-survivors/items/
# ---------------------------------------------------------------------------
def items_body():
    p_rows = ''.join(
        f'<tr id="{slugify(name)}"><td><strong>{escape(name)}</strong>{utag(u)}</td><td>{escape(eff)}</td><td>{escape(unl)}</td><td>{escape(evo)}</td></tr>'
        for name, u, eff, unl, evo in PASSIVES
    )
    r_rows = ''.join(
        f'<tr id="relic-{slugify(name)}"><td><strong>{escape(name)}</strong>{utag(u)}</td><td>{escape(loc)}</td><td>{escape(eff)}</td></tr>'
        for name, u, loc, eff in RELICS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · ITEMS &amp; RELICS</p>
<h1>Warhammer Survivors items &amp; relics: all passives, effects and unlocks</h1>
<div class="answer"><p><strong>Passive items boost in-run combat stats and trigger weapon evolutions, while Relics are permanent map collectibles that unlock scanners, merchants and Secrets menus.</strong> Grab the <strong>Auspex</strong> (Desert Wasteland, 40K) and <strong>Arcanoscope</strong> (Gnarlwood, AoS) first—they reveal every hidden passive and relic on your pause map.</p></div>
<p class="byline">Megabonk.org editors · Updated {UPDATED} · {VERSION}</p></header>
<nav class="toc" aria-label="On this page"><a href="#passives">All passive items</a><a href="#relics">Key relics &amp; locations</a><a href="#rules">Unlock &amp; Bit Box rules</a></nav>
<div class="article-layout"><article class="prose">
<section id="passives"><h2>All passive items, effects and unlocks</h2>
<p>Most passives only need <strong>level 1</strong> to trigger a weapon evolution. Four late-game evolutions require a <strong>max-level</strong> passive: Tactical Rock (Weapon of the Matriarch &amp; Uskavar the Sunderer), Da Lucky Stikk (Bale Eye) and Null Pendant (Ghal Maraz).</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="All passive items table, scroll horizontally"><table><thead><tr><th>Passive item</th><th>Stat effect</th><th>How to unlock</th><th>Evolves</th></tr></thead><tbody>{p_rows}</tbody></table></div>
<figure><img src="{A}evo/evolution-requirements.webp" width="1001" height="626" alt="Level-up panel showing Evolution Requirements pairing a weapon with its companion passive" loading="lazy" decoding="async"></figure>
</section>
<section id="relics"><h2>Key relics and where to find them</h2>
<p>Relics do not occupy passive slots. Once picked up on a stage (marked with a green <strong>?</strong> on the pause map), their effect applies permanently to that universe.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Key relics table, scroll horizontally"><table><thead><tr><th>Relic</th><th>Stage location</th><th>Permanent effect</th></tr></thead><tbody>{r_rows}</tbody></table></div>
<figure><img src="{A}book-tzeentch.webp" width="120" height="128" alt="The Book of Tzeentch relic icon in Warhammer Survivors" loading="lazy" decoding="async"></figure>
<p>Need stage unlock levels to reach Desert Wasteland or Gnarlwood? Check <a href="/warhammer-survivors/maps/">all maps &amp; stage unlocks</a>.</p>
</section>
<section id="rules"><h2>Item unlock and Bit Box rules</h2>
<ul>
<li><strong>Completed objective but missing in Bit Box:</strong> Finishing an Objective only adds the passive to the in-run drop pool. You must pick the item up once during a normal run before it registers in your Bit Box collection.</li>
<li><strong>Separate universe unlocks:</strong> Passives like Tape Measure, Bandolier, Dice Cube and Sabaton have separate Objectives in 40K and Age of Sigmar. Unlocking one side does not unlock the other.</li>
<li><strong>Stuck on Bugman’s Tankard or Figure Case?</strong> Follow the <a href="/warhammer-survivors/followers/">two and five followers guide</a> to avoid the Lasgun trap. For Dice Cube, check the <a href="/warhammer-survivors/dice-cube/">Dice Cube unlock page</a>.</li>
</ul>
</section>
<p><a href="#guide">Back to top ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# New Page 3: /warhammer-survivors/enhancements/
# ---------------------------------------------------------------------------
def enhancements_body():
    rows = ''.join(
        f'<tr><td>{tbadge(prio)}</td><td><strong>{escape(name)}</strong></td><td>{escape(ranks)}</td><td>{escape(cost)}</td><td>{escape(eff)}</td><td>{escape(why)}</td></tr>'
        for prio, name, ranks, cost, eff, why in ENHANCEMENTS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · ENHANCEMENTS</p>
<h1>Warhammer Survivors enhancements &amp; Bonus Ranks: best upgrade order</h1>
<div class="answer"><p><strong>Buy Attacks (+1 projectile) and Save (flat damage reduction) first, then invest in Strength, Aura (pickup radius) and Tithe (coin gain).</strong> Maxing an enhancement in one universe automatically grants a <strong>Bonus Rank</strong> to that same stat in the other universe—and you can click <strong>Refund All</strong> anytime for free.</p></div>
<p class="byline">Megabonk.org editors · Updated {UPDATED} · {VERSION}</p></header>
<nav class="toc" aria-label="On this page"><a href="#order">Best upgrade order</a><a href="#bonus-ranks">How Bonus Ranks work</a><a href="#table">All core enhancements</a></nav>
<div class="article-layout"><article class="prose">
<section id="order"><h2>Best enhancement upgrade order (3 phases)</h2>
<ol>
<li><strong>Phase 1 — Survive the first 10 minutes:</strong> Put your first coins into <strong>Save</strong> (cheap flat damage reduction) and save up for <strong>Attacks</strong> (+1 projectile). Going from 1 projectile to 2 doubles early weapon output and carries you past the 5-minute swarm wall.</li>
<li><strong>Phase 2 — Scale damage and coin income:</strong> Level <strong>Strength</strong> (buffed in Steam Hotfix v2.1.8), <strong>Aura</strong> (larger pickup radius levels you faster than early XP boosts) and <strong>Tithe</strong> (+5% coins per rank to fund late upgrades).</li>
<li><strong>Phase 3 — Boss consistency and late maps:</strong> Max <strong>Redeployment</strong> (extra revives for 25-minute Extremis bosses), <strong>Reroll</strong> (hit evolution passives reliably), <strong>Reload</strong> (buffed in v2.1.8) and <strong>Veterancy</strong> (hit level 50–60 map unlocks).</li>
</ol>
<figure style="max-width:573px;margin:20px auto"><img src="{A}enhancements.webp" width="573" height="540" alt="Warhammer Survivors Enhancements menu showing permanent upgrades and rank pips" loading="lazy" decoding="async"></figure>
</section>
<section id="bonus-ranks"><h2>How Bonus Ranks work across 40K and Age of Sigmar</h2>
<p>Each enhancement shows regular rank squares plus a final <strong>Bonus Rank</strong> (highlighted in a different color). Here is how it unlocks:</p>
<ul>
<li><strong>Cross-universe trigger:</strong> When you buy every regular rank of an enhancement in <strong>Warhammer 40,000</strong>, its Bonus Rank unlocks automatically in <strong>Age of Sigmar</strong>—and vice versa.</li>
<li><strong>Why alternate universes:</strong> If you only play 40K, you leave +1 Attacks, +1 Redeployment and the top rank of Strength and Tithe locked. Spending your Age of Sigmar coins on the same core stats pushes your 40K champions above the single-universe cap.</li>
<li><strong>Free respec trick:</strong> Because <strong>Refund All</strong> returns 100% of your coins, you can temporarily refund niche stats to finish maxing <em>Attacks</em> or <em>Strength</em> on the other side and immediately unlock the Bonus Rank.</li>
</ul>
</section>
<section id="table"><h2>Core enhancements, max ranks and effects</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Core enhancements table, scroll horizontally"><table><thead><tr><th>Priority</th><th>Enhancement</th><th>Total ranks</th><th>Base cost</th><th>Effect</th><th>Why upgrade it</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Pair your upgraded stats with an early carry build from our <a href="/warhammer-survivors/best-builds/">best builds guide</a> or compare weapon picks on the <a href="/warhammer-survivors/tier-list/">tier list</a>.</p>
</section>
<p><a href="#guide">Back to top ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# Updates to 4 existing pages (TDK / H1 / canonical preserved)
# ---------------------------------------------------------------------------
def update_secrets():
    path = ROOT / 'warhammer-survivors/secrets/index.html'
    html = path.read_text(encoding='utf8')

    c40 = ''.join(f'<tr><td><code>{code}</code></td><td>{escape(rew)}</td></tr>' for code, rew in INCANTATIONS_40K_CHAMPS)
    s40 = ''.join(f'<tr><td><code>{code}</code></td><td>{escape(rew)}</td></tr>' for code, rew in INCANTATIONS_40K_SYS)
    t40 = ''.join(f'<tr><td><code>{code}</code></td><td>{escape(rew)}</td></tr>' for code, rew in INCANTATIONS_40K_TAROT)
    aos = ''.join(f'<tr><td><code>{code}</code></td><td>{escape(rew)}</td></tr>' for code, rew in INCANTATIONS_AOS)
    rids = ''.join(f'<tr><td><em>{escape(q)}</em></td><td>{escape(ans)}</td></tr>' for q, ans in RIDDLES_40K)

    new_access = (
        '<section id="access"><h2>Unlock the Secrets menu in each universe</h2>'
        '<p>Warhammer 40,000 and Age of Sigmar have <strong>separate Secrets menus and separate incantations</strong>. '
        'Enter 40K codes only in the 40K menu and AoS codes only in the AoS menu (all lowercase, no spaces):</p>'
        '<ul>'
        '<li><strong>Warhammer 40,000 (The Book of Tzeentch):</strong> First pick up the <strong>Auspex</strong> relic on Desert Wasteland, then start a run on <strong>Death World Invasion</strong> to collect <strong>The Book of Tzeentch</strong>.</li>'
        '<li><strong>Age of Sigmar (Eye of Tzeentch):</strong> First pick up the <strong>Arcanoscope</strong> relic, then start a run in <strong>Gnarlwood</strong> to collect the <strong>Eye of Tzeentch</strong>.</li>'
        '</ul>'
        '<figure style="max-width:112px;margin:24px auto"><img src="/assets/warhammer-survivors/book-tzeentch.webp" alt="The Book of Tzeentch in-game relic icon" width="112" height="112" loading="lazy" style="max-width:100%;height:auto;image-rendering:pixelated"></figure>'
        '<p>Need the stage unlocks for Desert Wasteland or Gnarlwood? Check <a href="/warhammer-survivors/maps/">all maps &amp; stage unlocks</a> or <a href="/warhammer-survivors/items/#relics">relic locations</a>.</p>'
        '</section>'
    )
    new_entry = (
        '<section id="entry"><h2>Warhammer 40,000 incantation codes</h2>'
        '<p>Open <strong>Secrets → Incantation Entry</strong> in the 40K menu and type any code below in lowercase with no spaces. '
        '<strong>Achievement warning:</strong> unlocking a rescue character via incantation can occasionally skip its Steam/console rescue achievement trigger—play the normal rescue route if you want 100% achievement tracking.</p>'
        '<h3>40K champion incantations</h3>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="40K champion incantations"><table><thead><tr><th>Incantation</th><th>Unlocks</th></tr></thead><tbody>{c40}</tbody></table></div>'
        '<h3>40K weapons, evolutions and stage incantations</h3>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="40K system and stage incantations"><table><thead><tr><th>Incantation</th><th>Unlocks</th></tr></thead><tbody>{s40}</tbody></table></div>'
        '<h3>40K Tarot / Arcana incantations</h3>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="40K Tarot incantations"><table><thead><tr><th>Incantation</th><th>Unlocks</th></tr></thead><tbody>{t40}</tbody></table></div>'
        '</section>'
        '<section id="aos-codes"><h2>Age of Sigmar incantation codes</h2>'
        '<p>Switch your universe to <strong>Age of Sigmar</strong>, open Secrets via the Eye of Tzeentch, and enter these AoS-specific codes in lowercase:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Age of Sigmar incantations"><table><thead><tr><th>Incantation</th><th>Unlocks</th></tr></thead><tbody>{aos}</tbody></table></div>'
        '</section>'
        '<section id="riddles"><h2>Key 40K secret riddles and solutions</h2>'
        '<p>Riddles in the Secrets log can be completed through normal gameplay without entering codes:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="40K secret riddle solutions"><table><thead><tr><th>Riddle</th><th>How to solve</th></tr></thead><tbody>{rids}</tbody></table></div>'
        '</section>'
    )

    html = re.sub(r'<section id="access">.*?</section>', new_access, html, count=1, flags=re.S)
    html = re.sub(r'<section id="entry">.*?</section>', new_entry, html, count=1, flags=re.S)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#access">Unlock Secrets menu</a><a href="#entry">40K incantations</a><a href="#aos-codes">Age of Sigmar codes</a><a href="#riddles">Riddle solutions</a><a href="#normal-route">Normal unlocks</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_followers():
    path = ROOT / 'warhammer-survivors/followers/index.html'
    html = path.read_text(encoding='utf8')

    new_five = (
        '<section id="five"><h2>How to get 5 followers and unlock Figure Case</h2>'
        '<p><strong>Avoid the Lasgun trap:</strong> leveling a single Lasgun spawns extra Cadian Shocktroopers for combat, '
        'but those extra guardsmen do <em>not</em> count as five distinct followers for the <strong>Figure Case</strong> objective. '
        'You need <strong>five separate weapons that each show a character portrait icon</strong> on the level-up screen in one run.</p>'
        '<ol>'
        '<li><strong>Unlock at least five follower-linked weapons first</strong> (for example: Lasgun, Shield of Faith, Frag Grenade, Power Klaw and Mechanical Bite in 40K).</li>'
        '<li><strong>Start a 40K run with a champion who does not already carry those weapons</strong> (such as Malum Caedo or Brother Luca) so each pickup adds a new squad member.</li>'
        '<li><strong>Check for the character portrait badge on every level-up card.</strong> Shared weapons without a portrait icon do not recruit a follower.</li>'
        '<li><strong>Hold all five portrait weapons at once</strong> to check off the "Have 5 Followers" objective and unlock Figure Case.</li>'
        '</ol></section>'
        '<section id="troubleshoot"><h2>Figure Case or 5 Followers not unlocking?</h2>'
        '<ul>'
        '<li><strong>Objective checked off, but Figure Case is missing from your Bit Box:</strong> Completing the objective only adds Figure Case to the in-run drop pool. Start a new run and pick up Figure Case once from a level-up or chest to register it in your Bit Box.</li>'
        '<li><strong>Count stuck at 2 or 3 during a Lasgun run:</strong> Swap out extra Lasgun levels for distinct portrait weapons tied to different champions.</li>'
        '<li><strong>Wrong universe selected:</strong> 40K and Age of Sigmar track follower objectives separately—verify which universe’s Objective tab you are checking.</li>'
        '<li><strong>Profile sync lag:</strong> If the checkmark still does not register after a run, restart the game client or quit out of a quick throwaway run to refresh profile state.</li>'
        '</ul>'
        '<p>Check every passive item effect and unlock on the <a href="/warhammer-survivors/items/">all items &amp; relics page</a>.</p>'
        '</section>'
    )
    html = re.sub(r'<section id="five">.*?</section>', new_five, html, count=1, flags=re.S)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#prepare">Prepare two weapons</a><a href="#two">2 followers (Tankard)</a><a href="#five">5 followers (Figure Case)</a><a href="#troubleshoot">Not unlocking fixes</a><a href="#next">Next steps</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_maps():
    path = ROOT / 'warhammer-survivors/maps/index.html'
    html = path.read_text(encoding='utf8')

    extra_sections = (
        '<section id="eavy-metal"><h2>How to unlock \'Eavy Metal mode</h2>'
        '<p><strong>\'Eavy Metal</strong> is a harder stage modifier that raises enemy pressure and bonus rewards, and turning it on once unlocks the bonus stages <strong>Desert Wasteland</strong> (40K) and <strong>Gnarlwood</strong> (AoS).</p>'
        '<ul>'
        '<li><strong>Standard unlock:</strong> Defeat a stage’s designated boss milestone (for example, the Carnifex on Imperial Bastion or Typhus on Gallowdark) to unlock \'Eavy Metal for that map.</li>'
        '<li><strong>Incantation shortcut:</strong> In the 40K <a href="/warhammer-survivors/secrets/">Secrets menu</a>, stage codes such as <code>ferrocrete</code> (Imperial Bastion), <code>spacehulk</code> (Gallowdark), <code>greenisdabest</code> (Ork Stronghold), <code>navisimperialis</code> (Imperial Shipyard) and <code>articulomortis</code> (Death World Invasion) unlock the stage alongside its \'Eavy Metal modifier.</li>'
        '</ul></section>'
        '<section id="landmarks"><h2>High-demand map locations &amp; rescues</h2>'
        '<ul>'
        '<li><strong>Hanniver Toll (The Great Parch, AoS):</strong> From your spawn point, travel <strong>3 grid squares right and 5 grid squares up</strong> (or head straight up from the blue comet magnet area to the right of spawn). Clear the guards around him to rescue him.</li>'
        '<li><strong>Imperial Shipyard (40K):</strong> Unlocks at level 50 on Ork Stronghold. Bring the <strong>Auspex</strong> relic from Desert Wasteland to reveal the hidden <strong>Tactical Rock</strong> passive, plus Saint Celestine’s rescue marker and the Astropathic Relay.</li>'
        '<li><strong>Imperial Bastion (40K):</strong> Grab the <strong>Signum Array</strong> on Ork Stronghold first to place The Legend of Catachan’s <strong>?</strong> marker near the top-right (<a href="/warhammer-survivors/legend-of-catachan/">full Catachan route</a>).</li>'
        '<li><strong>All relics &amp; hidden passives:</strong> See exact effects for Auspex, Arcanoscope and all six Astropathic Relays on the <a href="/warhammer-survivors/items/#relics">items &amp; relics guide</a>.</li>'
        '</ul></section>'
    )
    html = html.replace('<p><a href="#guide">Back to top', extra_sections + '<p><a href="#guide">Back to top', 1)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#k40">40K stages</a><a href="#aos">Age of Sigmar stages</a><a href="#tips">Unlock tips</a><a href="#eavy-metal">\'Eavy Metal mode</a><a href="#landmarks">Key locations</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_tips():
    path = ROOT / 'warhammer-survivors/tips/index.html'
    html = path.read_text(encoding='utf8')

    tricky = (
        '<section id="tricky-objectives"><h2>Tricky Objectives &amp; Purity Seal tips</h2>'
        '<ul>'
        '<li><strong>Survive 5–25 minutes with a single weapon (Purity Seals):</strong> Keep strictly <strong>one weapon</strong> in your loadout for the full timer. Passive items are allowed, and evolving your single weapon into its evolved form is safe, but picking up any second weapon (including accidental ground drops or character traits that grant an extra weapon) voids the challenge. If you have unlocked the modifier that limits weapon slots to <strong>1</strong>, turn it on before starting.</li>'
        '<li><strong>The 10-minute chest rule:</strong> Elite/boss chests that dropped <em>before</em> the 10-minute mark do not trigger weapon evolutions unless you open a fresh chest spawned after 10:00 with your weapon already maxed. Save floor chests or wait for a post-10-minute boss chest when evolving.</li>'
        '<li><strong>Invest coins across both universes:</strong> Maxing an upgrade in <a href="/warhammer-survivors/enhancements/">Enhancements</a> unlocks a cross-universe <strong>Bonus Rank</strong> for the other setting.</li>'
        '<li><strong>Not sure which weapon or passive to pick?</strong> Check the <a href="/warhammer-survivors/tier-list/">weapon &amp; champion tier list</a> and <a href="/warhammer-survivors/items/">all passive items guide</a>.</li>'
        '</ul></section>'
    )
    html = html.replace('<section id="version">', tricky + '<section id="version">', 1)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#start">First hour</a><a href="#plan">Concrete goal</a><a href="#loadout">Check unlocks</a><a href="#tricky-objectives">Tricky Objectives</a><a href="#version">Platform fixes</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
NEW_PAGES = [
    ('tier-list',
     'Warhammer Survivors Tier List: Best Weapons & Champions',
     'Warhammer Survivors weapon and champion tier list for both 40K and Age of Sigmar: S-tier evolutions, best starter and late-game champions, and traps to avoid.',
     'database', tier_list_body),
    ('items',
     'Warhammer Survivors Items & Relics: All Passives & Unlocks',
     'Every Warhammer Survivors passive item and key relic across 40K and Age of Sigmar: stat effects, unlock conditions, Auspex and Arcanoscope locations, and evolutions.',
     'database', items_body),
    ('enhancements',
     'Warhammer Survivors Enhancements & Bonus Ranks: Best Order',
     'Best Warhammer Survivors Enhancements upgrade order (Attacks, Save, Strength, Aura, Tithe) and how cross-universe Bonus Ranks work between 40K and Age of Sigmar.',
     'other', enhancements_body),
]


def build():
    # Update existing 3 pages first (/secrets/ is now built from data/warhammer-codes.json by warhammer_secrets_codes.py)
    update_followers()
    update_maps()
    update_tips()

    # Build 3 new pages using tips/index.html shell (same pattern as warhammer_fill_v323.py)
    template = (ROOT / 'warhammer-survivors/tips/index.html').read_text(encoding='utf8')
    head0, rest = template.split('<main id="main"', 1)
    footer = '<footer' + rest.split('<footer', 1)[1]

    for slug, title, desc, fmt, body_fn in NEW_PAGES:
        route = f'/warhammer-survivors/{slug}/'
        head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', head0)
        head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + desc, head)
        for prop, val in (('title', title), ('description', desc), ('url', 'https://megabonk.org' + route)):
            head = re.sub(r'(<meta property="og:' + prop + r'" content=")[^"]*', lambda m: m[1] + val, head)
        head = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + 'https://megabonk.org' + route, head)
        head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', '', head, flags=re.S)
        head = re.sub(r'<script defer src="/assets/yt-embed\.js"></script>|<link rel="stylesheet" href="/assets/yt-embed\.css[^"]*">\n?', '', head)
        head = head.replace('</head>', EXTRA_CSS + '</head>', 1)
        head = re.sub(r'<body[^>]*>', f'<body data-v321="1" data-format="{fmt}" class="guide-layout wh-theme wh-guide">', head, count=1)
        path = ROOT / 'warhammer-survivors' / slug / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        out_html = head + '<main id="main" class="wrap">' + body_fn() + '</main>' + footer
        if slug == 'tier-list':
            path.write_text(out_html, encoding='utf8')
        else:
            write_html(path, out_html, encoding='utf8')


if __name__ == '__main__':
    build()
