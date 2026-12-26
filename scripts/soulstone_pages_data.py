"""Soulstone Survivors 首页数据：任务卡文案、FAQ、更新、分组（页面清单见 data/soulstone-survivors-pages.json）。"""
P = '/soulstone-survivors/'
CARD_NAMES = {
    'builds': 'Builds',
    'tier-list': 'Tier List',
    'characters': 'Characters & Unlocks',
    'runes': 'Runes & Runic Power',
    'titan-hunt': 'Titan Hunt',
    'beginners-guide': 'Beginner Guide',
    'portals': 'Portals Guide',
    'co-op': 'Co-op',
    'builds/barbarian': 'Barbarian Build',
    'builds/necromancer': 'Necromancer Build',
    'builds/monkey-king': 'Monkey King Build',
    'artifact-power': 'Artifact Power',
    'bumble-crystal-order': 'Bumble Crystal Order',
    'mods': 'Mods',
    'ru/builds': 'Билды на русском',
}
HOME_DATE = '27 December 2026'
CHECKED = '27 December 2026'
UPDATES = [
    ('27 Dec 2026', 'Added a four-way code disambiguation guide confirming no in-game redeem, cheat, or build codes (separate from store activation keys and the PC Co-op Copy code button).', 'mods/#trainers', 'Codes & trainers status'),
    ('26 Dec 2026', 'Added 1.0 Tutorial Boss guide (Corrupted Arcane Weaver scripted prologue), 5-wave boss Major Soulstone colour order with Bumble secret skill unlocks, and crossplay/couch co-op notes.', 'bumble-crystal-order/', 'Boss colour order & Bumble'),
    ('24 Dec 2026', 'Official 2027 Roadmap announced: Early 2027 QoL & balance update plus Nintendo Switch 2 release, mid-2027 DLC (new character, mode & free progression overhaul), and official co-op multiplayer in H2 2027.', 'co-op/', 'Co-op & roadmap status'),
    ('22 Dec 2026', 'Soulstone Coop 1.12.0 adds online Mastery (Unholy Cathedral) & Crusade (Titan Hunt), in-game co-op settings, shared debuffs/Team XP, pause-on-upgrade, and 45 s reconnect.', 'co-op/', 'Co-op 1.12.0 setup'),
    ('4 Dec 2026', 'Added full 23-character Tier List, searchable Character Unlocks, 83 Runes database, and 72 Titan Hunt powers.', 'tier-list/', 'Open Tier List'),
    ('4 Dec 2026', 'Published 1.0+ Necromancer Chaos Beam and Monkey King Bomb/Poison loadouts alongside updated Barbarian builds.', 'builds/necromancer/', 'Necromancer build'),
    ('4 Dec 2026', 'Added Portals (Red vs Yellow) and Artifact Power unlock guides covering Relic Tier and Prestige 70.', 'portals/', 'Portals guide'),
    ('17 Jun 2025', 'Version 1.0 launch: 23 Void Hunters, Titan Hunt mode, Unholy Cathedral, and Relic Artifact Powers.', 'beginners-guide/', 'Start here'),
]
GROUPS = [
    ('Tier List & Characters', 'Rank all 23 Void Hunters and check every unlock condition.',
     [
         ('tier-list', 'Character Tier List', 'S to C tier for 1.0+'),
         ('characters', 'All 23 Characters', 'Searchable unlock table'),
         ('beginners-guide', 'Beginner Guide', 'First 30 minutes & Skill Tree'),
     ]),
    ('Builds & Loadouts', 'Ready-to-copy 1.0+ setups, Multicrit rules, and skill chains.',
     [
         ('builds', 'Builds Overview', 'Meta engines & Multicrit >100%'),
         ('builds/barbarian', 'Barbarian Build', 'Bleed & Holy Strike routes'),
         ('builds/necromancer', 'Necromancer Build', 'Chaos Beam & Summons'),
         ('builds/monkey-king', 'Monkey King Build', 'Bomb & Bleed-to-Poison'),
         ('ru/builds', 'Билды на русском', 'Связки навыков и термины'),
     ]),
    ('Runes, Weapons & Endgame', 'Multiplicative runes, Relic powers, portals, and Titan Hunt.',
     [
         ('runes', 'Runes & 10 Runic Power', 'All 83 runes searchable'),
         ('titan-hunt', 'Titan Hunt & 72 Powers', '5 Sigils, Void King & buffs'),
         ('portals', 'Portals (Red vs Yellow)', 'Overlord, Endless & secret portals'),
         ('artifact-power', 'Artifact Power', '4 weapons, Prestige 70 & Relic Tier'),
     ]),
    ('Co-op, Mods & Events', 'Windows fan co-op plugins, mod loaders, and the winter secret.',
     [
         ('co-op', 'Co-op Guide', 'Online & local fan mods'),
         ('mods', 'Mods & Loaders', 'BepInEx 6 vs MelonLoader'),
         ('bumble-crystal-order', 'Bumble Crystal Order', '5 Winter Sigils & Christmas Portal'),
     ]),
]
FAQ = [
    ('Who are the best characters in Soulstone Survivors 1.0+?', 'Arcane Weaver, Elementalist, Pyromancer, Spellblade, Death Knight, and Blacksmith sit at S-tier for High-Curse, Overlord, and Titan Hunt clears.', 'tier-list/', 'Full 23-character tier list'),
    ('How do you get all 10 Runic Power?', 'Unlock 5 Runic Power in the global Skill Tree and 5 more from achievements: Curse VI on Scorching Valley, Overlord Cycle 3, 600 Lords of the Void, 500,000 kills, and a sub-8-minute clear.', 'runes/', 'Runes & 10 Runic Power'),
    ('Should I take the Red Portal or Yellow Portal?', 'Enter the Red Portal (under 13 minutes) for Overlord Mode boss scaling and Chaoswalker/Runic Power unlocks, the Yellow Portal (under 15 minutes) for Endless enemy density and Legionnaire, or the Blue Portal to bank materials safely.', 'portals/', 'All 8 portals compared'),
    ('How do you unlock Artifact Power?', 'Craft all four base weapons for that character, reach Prestige Level 70, and upgrade the weapon to Relic Tier at the Blacksmith.', 'artifact-power/', 'Artifact Power guide'),
    ('Does Soulstone Survivors have multiplayer or co-op?', 'The current release is single-player, though Game Smithing announced on 24 December 2026 that official co-op multiplayer support is planned for the second half of 2027. Until then, Windows PC players can use fan mods for online (gskolber Soulstone Coop 1.12.0, supporting Survivors, Mastery, and Crusade) or same-PC local (robertojun22) co-op.', 'co-op/', 'Co-op & 2027 roadmap'),
    ('What is the boss color order for Bumble on Frozen Wastelands?', 'Kill one Lord of the Void per wave inside its matching Winter Sigil in Red (Corrupted) → Blue (Vile) → Yellow (Wicked) → Green (Hateful) → Purple (Rogue) order, then take the green Christmas Portal below Red to fight Bumble and unlock Surprise Gift, Summon Helper Elves, and Avalanche.', 'bumble-crystal-order/', 'Boss colour order & Bumble'),
    ('Can you beat the tutorial boss in Soulstone Survivors?', 'No. The 1.0 prologue fight against the Corrupted Arcane Weaver is a scripted defeat that unlocks the main hub and Void Fields; prologue skills do not carry over and there is no hidden achievement for surviving.', 'beginners-guide/#tutorial-boss', 'Tutorial boss & beginner guide'),
    ('Are there any Soulstone Survivors redeem or cheat codes?', 'No. Soulstone Survivors is a paid game with no in-game promo or redeem codes, built-in cheat codes, console commands, or shareable build codes — all 23 characters, weapons, and 83 runes unlock through gameplay and the Skill Tree. The only real codes are store purchase keys (Steam, PS5, or Xbox) and the Copy code lobby button inside the PC online co-op mod.', 'mods/#trainers', 'Codes, trainers & unlocks'),
    ('Is Soulstone Survivors on PS5, Xbox, or Nintendo Switch?', 'Steam lists Windows, macOS, and Linux, and the official website links PS5 and Xbox Series versions. On 24 December 2026, Game Smithing confirmed a Nintendo Switch 2 version is planned for Early 2027.', 'beginners-guide/', 'Beginner guide'),
]
FAQ_QUESTIONS = [q for q, _, _, _ in FAQ]
