"""Editorial task content for existing Soulstone Survivors pages (original TDK/H1/URL preserved)."""
from soulstone_buquan_pages import chip, comp_card, icon_img

P = '/soulstone-survivors/'
S = {
    'store': ('https://store.steampowered.com/app/2066020/Soulstone_Survivors/', 'Steam · Game Smithing', 'Product facts.'),
    'official': ('https://soulstonesurvivors.com/', 'Game Smithing · Official game website', 'Official screenshots and platform links.'),
    'online': ('https://github.com/gskolber/soulstone-survivors-coop', 'GitHub · gskolber/Soulstone Coop', 'Online co-op mod.'),
    'local': ('https://github.com/robertojun22/Soulstone-Coop', 'GitHub · robertojun22/Soulstone-Coop', 'Local co-op mod.'),
    'better': ('https://www.nexusmods.com/soulstonesurvivors/mods/1', 'Nexus Mods · BetterSoulstone', 'HUD mod.'),
    'tweaks': ('https://github.com/Leyren/Soulstone-Survivors-Tweaks-And-Cheats', 'GitHub · Leyren/Soulstone Tweaks', 'Legacy tweaks mod.'),
}


def para(t):
    return '<p>' + t + '</p>'


def ul(xs):
    return '<ul>' + ''.join('<li>' + x + '</li>' for x in xs) + '</ul>'


def ol(xs):
    return '<ol>' + ''.join('<li>' + x + '</li>' for x in xs) + '</ol>'


def table(head, rows):
    return (
        '<div class="table-wrap" role="region" aria-label="Comparison table; scroll horizontally" tabindex="0">'
        '<table><thead><tr>' + ''.join('<th scope="col">' + x + '</th>' for x in head) + '</tr></thead><tbody>'
        + ''.join('<tr>' + ''.join('<td>' + x + '</td>' for x in row) + '</tr>' for row in rows)
        + '</tbody></table></div>'
    )


BARB_LOADOUT = (
    '<div class="loadout">'
    f'<div class="loadout-head">{icon_img("char-barbarian.webp", "The Barbarian", 64, "avatar")}<div>'
    '<h2>Bloodgod’s Legacy Bleed Barbarian (1.0+)</h2>'
    '<p class="loadout-sub">Weapon: <strong>Bloodgod’s Legacy</strong> · Role: Close-Range Bleed &amp; Sustain · Alternative: Holy Strike Route</p>'
    '</div></div>'
    '<div class="loadout-group"><span class="loadout-label">Bleed Route Skills (6 Slots)</span><div class="chip-row">'
    + chip('skill-bladestorm.webp', 'Bladestorm', 'AoE Bleed')
    + chip('skill-flurry.webp', 'Flurry', 'Fast Hits')
    + chip('skill-bloody-saw.webp', 'Bloody Saw', 'Bleed Payoff')
    + chip('skill-heavy-strike.webp', 'Heavy Strike', 'Single Target')
    + chip('skill-on-guard.webp', 'On Guard', 'Survivability')
    + chip('skill-ground-slam.webp', 'Ground Slam', 'Crowd Control')
    + '</div></div>'
    '<div class="loadout-group"><span class="loadout-label">Recommended Runes</span><div class="chip-row">'
    + chip('rune-executioner.webp', 'Executioner', '2 Power')
    + chip('rune-glass-cannon.webp', 'Glass Cannon', '3 Power')
    + chip('rune-decapitator.webp', 'Decapitator', '2 Power')
    + chip('rune-dash-mastery.webp', 'Dash Mastery', '2 Power')
    + chip('rune-weapon-expert.webp', 'Weapon Expert', '0 Power')
    + chip('rune-reroll-mastery.webp', 'Reroll Mastery', '0 Power')
    + '</div></div></div>'
)

BUILDS_OVERVIEW_CARDS = (
    '<div class="component-grid">'
    + comp_card('char-barbarian.webp', 'Barbarian — Bleed / Holy Strike', f'Bladestorm + Flurry + Bloody Saw + Heavy Strike, or Battle Shout + Beacon of Light. <a href="{P}builds/barbarian/">Open Barbarian build →</a>')
    + comp_card('char-necromancer.webp', 'Necromancer — Chaos Beam & Summons', f'Grimtalon’s Scourge with Arcane Beam, Magic Missiles, Murder of Crows and Chaos Golem. <a href="{P}builds/necromancer/">Open Necromancer build →</a>')
    + comp_card('char-monkey-king.webp', 'Monkey King — Bomb & Bleed-to-Poison', f'Trickster’s Boomstick with Gunpowder Strike, Bomb Barrage, Whirling Defense and Armor Shatter. <a href="{P}builds/monkey-king/">Open Monkey King build →</a>')
    + comp_card('char-elementalist.webp', 'Elementalist / Arcane Weaver — Beam Melter', f'Stack Arcane Beam, Light Beam and Lightning Beam with Cast Frequency and Multicast. <a href="{P}tier-list/">See full 23-character tier list →</a>')
    + '</div>'
)

BEGINNER_TOP_STEPS = '<ol class="compact-steps">' + ''.join('<li>' + x + '</li>' for x in [
    'Start with <strong>Barbarian</strong> and clear Void Fields to bank early Soulstones.',
    f'Upgrade Skill Tree health, cast frequency, and all 5 <strong>Runic Power</strong> nodes (<a href="{P}runes/">Runes</a>).',
    'Focus 1–2 matching skill types per run and banish unrelated status effects.',
    f'Craft all 4 weapons and hit Prestige 70 for <a href="{P}artifact-power/">Artifact Power</a>.',
    f'Use <strong>Blue</strong> to bank, <strong>Red</strong> (&lt;13m) for Overlord, or <strong>Yellow</strong> (&lt;15m) for Endless (<a href="{P}portals/">Portals</a>).',
]) + '</ol>'


PAGES = [
    dict(
        slug='co-op',
        id='SS05',
        format='platform',
        title='Soulstone Survivors Co-op: Online and Local Mods',
        h1='Choose online or local co-op',
        desc='Compare Soulstone Survivors single-player support, online and local fan mods, installation requirements, joining steps and known limits.',
        image='coop',
        answer='Soulstone Survivors is currently single-player in the base game, with <strong>official co-op multiplayer support</strong> announced on 24 December 2026 for the <strong>second half of 2027</strong>. Until the official mode launches, Windows PC players can use two separate fan mods for online co-op (gskolber) or same-PC local co-op (robertojun22)—pick the mod that fits your group and match your installed game version to that release.',
        sections=[
            ('choose', 'Which route fits your group?', table(
                ['Your Setup', 'Mod Project', 'Requirements & Version Notes'],
                [
                    ['Separate Windows PCs', 'Soulstone Coop (gskolber)', 'v1.12.0 (22 Dec 2026); BepInEx 6 IL2CPP; targets game 1.5.3.2. Everyone must run 1.12.0 (does not connect to 1.1.x).'],
                    ['One Windows PC', 'Soulstone-Coop (robertojun22)', 'BepInEx 6 IL2CPP; README tested on 1.5d2. Connect one controller per extra player.'],
                    ['PS5, Xbox, macOS, Linux (or waiting for official)', 'Single-player now · Official co-op planned H2 2027', 'Windows BepInEx loaders do not run on consoles or non-Windows builds. Game Smithing’s 24 Dec 2026 roadmap schedules official co-op multiplayer for the second half of 2027 (platform details TBD).'],
                ]
            ) + para('Soulstone Coop 1.12.0 supports up to 8 players (1 host + 7 guests) across <strong>Survivors</strong> (with Endless and Boss Rush), <strong>Mastery (Unholy Cathedral)</strong>, and <strong>Crusade (Titan Hunt)</strong>. It adds an in-game <strong>Settings</strong> button on the Co-op tab, shared debuffs and Team XP, chests/ore/map tasks and saved weapon materials for guests, upgrade choices that pause every player (up to 60 s per pick, or host <strong>F4</strong> to resume at once), and 45-second automatic reconnect plus mid-run rejoin via <strong>Fight</strong>. Keep backups of your save folder before installing either plugin.')),
            ('online', 'Online Co-op Installation & Joining (v1.12.0)', para('Download <code>SoulstoneCoop-1.12.0.zip</code> only from <a href="https://github.com/gskolber/soulstone-survivors-coop/releases" target="_blank" rel="noopener noreferrer">GitHub · gskolber Releases ↗</a> (author-published SHA-256: <code>0adb23f682f9bde10620784b803b2fe8d603322d5026ac2d47b2430f78f03fd4</code>, verifiable with <code>Get-FileHash .\\SoulstoneCoop-1.12.0.zip</code> in PowerShell) and follow these steps:') + ol([
                'Close the game, back up your saves, and confirm your Steam install is on game version 1.5.3.2 and everyone in your party uses Soulstone Coop 1.12.0.',
                'In Steam, open Manage → Browse local files. Extract the archive over any previous version so winhttp.dll and the BepInEx folder sit next to Soulstone Survivors.exe (not inside a subfolder).',
                'Launch through Steam and allow the first-time BepInEx initialization to finish (a few minutes on first launch). A Co-op tab with a Settings button confirms the plugin loaded.',
                'The host sends a Steam invite (or uses Copy code / direct IP on UDP 7777), picks Survivors, Mastery, or Crusade, and presses Fight. In Crusade, players vote for the next map.',
            ])),
            ('local', 'Same-PC Local Co-op Setup', para('Use <a href="https://github.com/robertojun22/Soulstone-Coop" target="_blank" rel="noopener noreferrer">GitHub · robertojun22 Soulstone-Coop ↗</a> for split-controller play on one Windows machine. Choose the full “completo” archive for a clean install, or the plugin-only archive if BepInEx 6 is already present. Never stack two full BepInEx bundles in the same folder. One keyboard/mouse counts as Player 1; each extra player needs a controller. First launch can pause for 1–3 minutes while libraries generate.')),
            ('limits', 'Known Limits & Clean Uninstall', ul([
                '<strong>Mid-run rejoin caveats:</strong> Dropped connections auto-reconnect for 45 s with your current build, and menu players can press Fight to rejoin (<code>[Coop] AllowRejoin</code> is on by default in 1.12.0). However, surrendering and rejoining—or reconnecting after the host changes stage—brings you back as a new character.',
                '<strong>Crusade (Titan Hunt) limits:</strong> Crusade lobby, map voting, map tasks, and boss rooms are shared in 1.12.0, but after a map boss dies, Titan Blood and exit portals remain host-only, Goblin Cave chests and the final boss are not shared yet, and Restart is not followed.',
                '<strong>Remaining guest visual &amp; upgrade limits:</strong> 1.12.0 renders partner heroes, skins, ascensions, beams, shields, and mini-game objects, but each player only sees their own channeling effect in the Mastery boss arena, guest “on dash dodge” upgrades do not trigger yet, and the Machinist’s rotating crystals do not show on partners.',
                '<strong>Crossplay &amp; couch co-op / Remote Play:</strong> There is no native crossplay today (official H2 2027 co-op platform details are still TBD), and gskolber’s online mod only connects Windows PC players. For couch co-op on one screen, use robertojun22’s local controller mod on Windows rather than relying on Steam Remote Play Together, because Soulstone Survivors has no native split-screen UI.',
                '<strong>Loader conflict &amp; clean rollback:</strong> Not compatible with MelonLoader mods (one mod loader at a time). To uninstall gskolber’s mod cleanly, delete <code>winhttp.dll</code>, <code>doorstop_config.ini</code>, <code>.doorstop_version</code>, the <code>dotnet</code> folder, and the <code>BepInEx</code> folder from the game directory. See the <a href="' + P + 'mods/">Mods &amp; Loaders guide</a> for loader details.',
            ])),
            ('faq', 'Multiplayer &amp; Co-op FAQ', (
                '<h3>Does Soulstone Survivors have official multiplayer or crossplay?</h3>'
                + para('The current release is single-player with no native crossplay. Game Smithing’s 24 December 2026 roadmap schedules official co-op multiplayer for the second half of 2027 (supported platforms and crossplay details TBD).')
                + '<h3>Can you play Soulstone Survivors couch co-op or split-screen?</h3>'
                + para('Not natively. On Windows PC, you can play same-PC local co-op with multiple controllers using robertojun22’s Soulstone-Coop BepInEx mod, which avoids native Steam Remote Play Together UI conflicts.')
                + '<h3>Which co-op mod works on the current Steam version?</h3>'
                + para('For online multiplayer across separate Windows PCs, use gskolber’s Soulstone Coop v1.12.0 (released 22 December 2026 for game 1.5.3.2), supporting up to 8 players in Survivors, Mastery, and Crusade.')
            )),
        ],
        updated_label='26 December 2026',
    ),
    dict(
        slug='builds',
        id='SS02',
        format='other',
        title='Soulstone Survivors Builds: Skill Chains and Choices',
        h1='Build around a trigger and a payoff',
        desc='Plan a Soulstone Survivors build around skill types, a damage source and supporting effects. Check prerequisites, missing skills and version limits.',
        image='skills',
        answer='Pick one core damage engine (such as Beams, Bleed-to-Poison Bombs, or Chaos Summons), stack Cast Frequency and Multicast to fire it nonstop, and banish unrelated status effects so level-ups concentrate on your core multipliers.',
        sections=[
            ('featured', 'Ready-to-Copy 1.0+ Builds', BUILDS_OVERVIEW_CARDS + para(f'Want to see which characters scale hardest before investing Prestige? Open the <a href="{P}tier-list/">all 23 characters tier list</a> or the <a href="{P}runes/">best runes guide</a>.')),
            ('order', 'How to Assemble Any High-Curse Build', ol([
                '<strong>Match your weapon’s starting skill type:</strong> Commit to 1–2 overlapping tags (e.g., Arcane + Chaos, or Bomb + Earth) so every passive buffs multiple slots.',
                '<strong>Pair fast triggers with heavy payoffs:</strong> Fast low-cooldown skills (like Magic Missiles or Flurry) stack status effects and proc chain powers for slower heavy hitters (like Arcane Beam or Earthquake).',
                '<strong>Prioritize Cast Frequency and Multicast early:</strong> Faster casts increase both DPS and safety via knockback, stuns, and faster Artifact Power stacks.',
                '<strong>Banish off-element passives:</strong> Remove status effects you are not scaling so Critical Chance, Area, and Multicast appear reliably.',
            ])),
            ('multicrit', 'Crit Chance Over 100% (Multicrit Mechanics)', para('Going above <strong>100% Critical Chance</strong> is not wasted in Soulstone Survivors. Every 100% guarantees a critical tier, and any excess percentage rolls for an additional <strong>Multicrit</strong> multiplier — for example, 140% Crit Chance guarantees a crit on every hit and gives a 40% chance to double-crit. Once your build reaches 100%+ Crit Chance, stack Critical Damage and Multicast alongside it for exponential boss damage.')),
            ('high-sigil', 'High-Sigil & Melee Survival Checklist', table(
                ['Problem in High Curse / Titan Hunt', 'Immediate Fix', 'Why It Works'],
                [
                    ['Dying to overlapping boss telegraphs', 'Equip Dash Mastery (2 Power) and take Movement Speed early.', 'Mobility beats raw HP in Curse VII and Sigil of the Void arenas.'],
                    ['Melee damage falls off in deep cycles', 'Shift into status conversion (Bleed-to-Poison, Brittle, or Doom).', 'Status stacks scale multiplicatively with Titanic Powers and Multicast.'],
                    ['Planned chain skill never appears', 'Keep one reliable wave-clear skill and use Reroll Mastery.', 'Never drop your working early attack before the replacement is locked in.'],
                    ['Missing survivability on melee heroes', 'Slot On Guard, Earth Shield, or Armor/Block passives.', 'Mitigates chip damage while you stay inside close-range attack distance.'],
                ]
            )),
        ],
    ),
    dict(
        slug='builds/barbarian',
        id='SS06',
        format='build',
        title='Soulstone Survivors Barbarian Build: Two Routes',
        h1='Choose a Barbarian route by your weapon',
        desc='Compare a reported Barbarian bleed build with a 2025 community weapon setup, including named skills, prerequisites, substitutions and version limits.',
        image='runes',
        answer='Equip <strong>Bloodgod’s Legacy</strong> with <strong>Bladestorm, Flurry, Bloody Saw, Heavy Strike, On Guard, and Ground Slam</strong> for a reliable Bleed and sustain route, or switch to the <strong>Holy Strike</strong> loadout (Battle Shout, Beacon of Light, Scent of Blood, Heartrending Strike, Double Strike, Armor Shatter) when you have Skill Affinity Holy unlocked.',
        lead_extra=BARB_LOADOUT,
        sections=[
            ('bleed', 'Route 1: Bloodgod’s Legacy Bleed Setup', '<div class="component-grid">' + ''.join([
                comp_card('skill-bladestorm.webp', 'Bladestorm', 'Core spinning AoE that continuously applies Bleed around you while moving.'),
                comp_card('skill-flurry.webp', 'Flurry', 'High attack-speed Swing trigger that stacks Bleed and procs on-hit passives rapidly.'),
                comp_card('skill-bloody-saw.webp', 'Bloody Saw', 'Heavy Bleed payoff that shreds elites and Lords of the Void.'),
                comp_card('skill-heavy-strike.webp', 'Heavy Strike', 'Hard-hitting frontal strike for single-target boss windows.'),
                comp_card('skill-on-guard.webp', 'On Guard', 'Defensive melee anchor that keeps you alive inside crowded Curse VII waves.'),
                comp_card('skill-ground-slam.webp', 'Ground Slam', 'Wide Slam stagger that creates breathing room when surrounded.'),
            ]) + '</div>' + para('Run <strong>Executioner</strong>, <strong>Glass Cannon</strong>, <strong>Decapitator</strong>, and <strong>Dash Mastery</strong> (or Pulse of Agony) alongside <strong>Weapon Expert</strong> and <strong>Reroll Mastery</strong>. Prioritize Cast Frequency, Multicast, Bleed damage, and Area.')),
            ('weapon', 'Route 2: Holy & Strike Setup', para('If you have <strong>Skill Affinity: Holy</strong> unlocked, pair <strong>Battle Shout, Beacon of Light, Scent of Blood, Heartrending Strike, Double Strike, and Armor Shatter</strong>. Use <strong>Endless Refill</strong>, <strong>Reroll Mastery</strong>, and <strong>Skill Affinity: Holy</strong> in Versatility, with <strong>Divine Legacy</strong>, <strong>Battle Prowess</strong>, <strong>Synergetic</strong>, and <strong>Multicast Mastery</strong> in Tenacity. This route scales rapidly on single targets and keeps high Armor Shatter uptime.')),
            ('choose', 'Which should you try first?', table(
                ['Situation', 'Best Adjustment', 'Avoid'],
                [
                    ['Missing Bloodgod’s Legacy', 'Use the starter weapon with Bladestorm, Ground Slam, and Armor Shatter.', 'Forcing random elemental spells that do not share Swing/Slam tags.'],
                    ['Dying early with Glass Cannon', 'Swap Glass Cannon for Dash Mastery or War Tank until Skill Tree HP is maxed.', 'Keeping Glass Cannon equipped before you know boss telegraphs.'],
                    ['Missing Skill Affinity: Holy', 'Stick to the Bloodgod’s Legacy Bleed route until Paladin Prestige unlocks Holy.', 'Wasting rerolls hunting Beacon of Light when Holy is not in your pool.'],
                ]
            ) + para(f'Also check the <a href="{P}builds/necromancer/">Necromancer build</a>, <a href="{P}builds/monkey-king/">Monkey King build</a>, and <a href="{P}runes/">all 83 runes</a>.')),
        ],
    ),
    dict(
        slug='beginners-guide',
        id='SS07',
        format='beginner',
        title='Soulstone Survivors Beginner Guide: Progression',
        h1='Turn your first runs into permanent progress',
        desc='Start Soulstone Survivors with a clear progression loop: permanent upgrades, focused skill choices, weapon checks and decisions after your first clear.',
        image='tree',
        answer='Expect to lose the scripted 1.0 tutorial boss fight against the <strong>Corrupted Arcane Weaver</strong> — then use your first 30 minutes to bank Minor Soulstones, buy global Skill Tree upgrades and Runic Power, and finish clean Void Fields clears with a focused 1–2 element build before pushing high Curses or Overlord cycles.',
        lead_extra=BEGINNER_TOP_STEPS,
        sections=[
            ('loop', 'Core Progression Loop', table(
                ['Stage', 'What to Do', 'Why It Matters'],
                [
                    ['Prologue Tutorial', 'Follow the Stronghold &amp; Primordial Portal prompts until the Corrupted Weaver defeat.', 'Unlocks the main hub and Void Fields; prologue picks do not carry over.'],
                    ['Before Fight', 'Check character weapons, equipped runes, and affordable Skill Tree nodes.', 'Permanent stats and Runic Power carry across every future run.'],
                    ['During a Run', 'Dodge red ground telegraphs, focus 1–2 skill types, and prioritize Cast Frequency.', 'Focused upgrades scale far faster than six unrelated skills.'],
                    ['After a Clear', 'Take Blue Portal to spend materials, Red (<13m) for Overlord, or Yellow (<15m) for Endless.', 'Banking early materials speeds up weapon crafting and character unlocks.'],
                ]
            )),
            ('tutorial-boss', 'Can You Beat the Tutorial Boss? (Corrupted Arcane Weaver)', para('<strong>No — the 1.0 opening fight against the Corrupted Arcane Weaver is a scripted, unwinnable defeat.</strong> At the end of the Void Hunters’ Stronghold prologue, the Weaver betrays the party beyond the Primordial Portal; midway through the duel she turns untargetable and covers the arena in unavoidable damage so the story transitions into the main game.') + table(
                ['Common Tutorial Question', 'Direct Answer'],
                [
                    ['Can you beat the tutorial boss?', 'No. Dying to the Corrupted Arcane Weaver is required to finish the prologue and enter the main menu.'],
                    ['Do prologue skills or gems carry over?', 'No. Rerolls are locked and every tutorial level-up resets once the real hub opens, so pick skills quickly and move forward.'],
                    ['Is there a hidden achievement for surviving?', 'No. Surviving longer gives no extra achievement, title, or unlock.'],
                    ['When do you fight her for real?', f'Progress through Void Fields into <a href="{P}titan-hunt/">Titan Hunt</a>, collect 4 Titan Blood, and enter the Primordial Portal to fight real Corrupted Void Hunters and the three-phase Void King.'],
                ]
            )),
            ('spend', 'What to Upgrade First in the Skill Tree', '<div class="component-grid">' + ''.join([
                comp_card('rune-reroll-mastery.webp', 'Runic Power & Rerolls', 'Unlock all 5 Skill Tree Runic Power nodes and Banish/Reroll upgrades so builds stay consistent.'),
                comp_card('ap-icon.webp', 'Weapons & Prestige', f'Craft all 4 weapons on your favorite character and push Prestige 70 for <a href="{P}artifact-power/">Artifact Power</a>.'),
                comp_card('char-barbarian.webp', 'Early Character Unlocks', f'Unlock Pyromancer, Hound Master, Spellblade, and Sentinel early via simple kill milestones (<a href="{P}characters/">all 23 unlocks</a>).'),
                comp_card('portal-red.webp', 'Portals & Titan Hunt', f'Use <a href="{P}portals/">Red and Yellow Portals</a> for cycle unlocks, then progress into <a href="{P}titan-hunt/">Titan Hunt</a>.'),
            ]) + '</div>'),
            ('mistakes', 'Common Beginner Mistakes', ul([
                '<strong>Ignoring red telegraph circles:</strong> Moving out of boss AoE zones is always worth pausing DPS for one second.',
                '<strong>Entering Red/Yellow Portals with a weak build:</strong> If you barely survived the Lords of the Void, take the Blue Portal to keep your materials and upgrade first.',
                '<strong>Splitting six unrelated elements:</strong> Pick one damage engine from the <a href="' + P + 'builds/">Builds guide</a> so every passive multiplies your whole kit.',
                '<strong>Chasing Bumble circles too early:</strong> The <a href="' + P + 'bumble-crystal-order/">Frozen Wastelands winter event</a> is an optional secret boss task, not required for normal progression.',
            ])),
        ],
        updated_label='26 December 2026',
    ),
    dict(
        slug='mods',
        id='SS11',
        format='platform',
        title='Soulstone Survivors Mods: Loaders and Compatibility',
        h1='Choose the mod before choosing the loader',
        desc='Separate Soulstone Survivors online co-op, same-PC co-op, HUD tools and older tweaks by author, loader requirements and documented game version.',
        image='coop',
        answer='Match the mod loader to the specific plugin you want: both co-op mods use <strong>BepInEx 6 IL2CPP</strong>, while HUD tools like <strong>BetterSoulstone</strong> use <strong>MelonLoader 0.7.x</strong>. Do not mix BepInEx and MelonLoader files in the same game folder.',
        sections=[
            ('choose', 'Mod & Loader Compatibility Table', table(
                ['Goal', 'Mod Project', 'Required Loader & Target Version', 'Next Step'],
                [
                    ['Online multiplayer (Windows)', 'Soulstone Coop (gskolber)', 'v1.12.0 · BepInEx 6 IL2CPP · targets 1.5.3.2 (not compatible with 1.1.x or MelonLoader)', f'Follow the <a href="{P}co-op/#online">online co-op setup</a>.'],
                    ['Same-PC local co-op', 'Soulstone-Coop (robertojun22)', 'BepInEx 6 IL2CPP · tested 1.5d2', f'Follow the <a href="{P}co-op/#local">local co-op setup</a>.'],
                    ['Live DPS meter & HUD stats', 'BetterSoulstone', 'MelonLoader 0.7.x', 'Place BetterSoulstone.dll inside the Mods folder after MelonLoader setup.'],
                    ['Legacy tweaks & cheats', 'Soulstone Tweaks (Leyren)', 'BepInEx 6 · Early Access 0.11.038a', 'Outdated for 1.0+; avoid on current Steam builds.'],
                ]
            )),
            ('install', 'Safe Mod Installation Steps', ol([
                'Back up your Soulstone Survivors save folder and note your current Steam game version.',
                'Install only one loader (BepInEx 6 IL2CPP or MelonLoader 0.7.x) according to the plugin author’s instructions.',
                'For BetterSoulstone, download from <a href="https://www.nexusmods.com/soulstonesurvivors/mods/1" target="_blank" rel="noopener noreferrer">Nexus Mods · BetterSoulstone ↗</a> and drop the DLL into the game’s Mods directory.',
                'Launch once and confirm the expected Co-op tab or HUD appears before adding any second plugin.',
            ])),
            ('rollback', 'Clean Rollback Without Breaking Saves', para('Keep a copy of your clean game directory list before extracting any archive. If a game patch breaks a plugin, remove the loader DLLs (such as winhttp.dll) and plugin folder, then verify game files in Steam to restore a vanilla installation cleanly.')),
            ('trainers', 'Cheat Codes, Trainers &amp; Save Editors', para('<strong>Soulstone Survivors has no in-game redeem codes, promo gift codes, built-in cheat codes, developer console commands, or shareable build codes.</strong> Every character, weapon, and rune unlocks through gameplay milestones and the Skill Tree:') + table(
                ['What Players Search', 'In Vanilla 1.0+?', 'Where to Go Instead'],
                [
                    ['In-game redeem / promo / gift codes', 'No', f'Skip sites advertising free currency codes. Unlock all 23 Void Hunters and 83 runes in-game with the <a href="{P}characters/">Characters &amp; Unlocks table</a> and <a href="{P}runes/">Runes guide</a>.'],
                    ['Built-in cheat codes, console, or build codes', 'No', f'There is no secret spell menu or loadout import code. Copy tested setups from the <a href="{P}builds/">1.0+ Builds guide</a>.'],
                    ['Co-op lobby code (Copy code)', 'Windows fan mod only', f'Only gskolber’s online plugin adds a <strong>Copy code</strong> invite button on the Co-op tab; see <a href="{P}co-op/#online">Online Co-op Setup (v1.12.0)</a>.'],
                    ['Steam / PS5 / Xbox product code (CD key)', 'Store purchase key only', 'Activates the paid game copy on your store account and does not grant bonus Soulstones or in-game unlocks.'],
                ]
            ) + para('Standalone PC trainers and memory editors (such as WeMod, PLITCH, or Cheat Engine tables) run outside BepInEx/MelonLoader and break frequently after patches. Always back up your local save files before testing any external memory tool, and stick to version-matched plugins when playing co-op.')),
        ],
        updated_label='27 December 2026',
    ),
    dict(
        slug='ru/builds',
        id='SS12',
        lang='ru',
        format='other',
        title='Soulstone Survivors: билды',
        h1='Собирайте билд вокруг связки навыков',
        desc='Навыки и цепочки, замены и ограничения старых билдов Soulstone Survivors.',
        image='skills',
        answer='Выберите один основной источник урона (например, лучи Arcane Beam, кровотечение или призыв), а остальные слоты и пассивки направьте на частоту применения (Cast Frequency), мульти-каст (Multi Cast) и выживаемость.',
        sections=[
            ('terms', 'Ключевые термины в описаниях навыков', table(
                ['Термин в игре', 'Что проверять', 'Зачем это нужно'],
                [
                    ['Skill type', 'Тип навыка (Swing, Arcane, Bomb, Chaos и др.)', 'Пассивки и цепочки работают только с совпадающими тегами.'],
                    ['Cast Frequency & Multi Cast', 'Скорость и повторное срабатывание навыков', 'Главные множители урона и наложения статусов в версии 1.0+.'],
                    ['Crit Chance > 100%', 'Мультикрит при шансе выше 100%', 'Избыток крит-шанса не пропадает, а дает шанс на двойной крит.'],
                    ['Runes (Versatility / Tenacity)', 'Руны до старта забега (до 10 Runic Power)', 'Работают мультипликативно; приоритет — Weapon Expert, Reroll Mastery, Dash Mastery.'],
                ]
            )),
            ('route', 'Порядок сборки сильного билда', ol([
                'Подберите оружие и 1–2 основных типа навыков под выбранного героя (например, Arcane/Chaos для Некроманта или Swing/Bleed для Варвара).',
                'В начале забега возьмите надежный навык для зачистки волн и заблокируйте (Banish) лишние стихии.',
                'Качайте Cast Frequency, Multi Cast и Area, чтобы навыки срабатывали максимально часто.',
                'Для высоких проклятий (Curse VII) и Titan Hunt обязательно оставьте мобильность (Dash Mastery) или защитный навык.',
            ])),
            ('replace', 'Готовые сборки на английском', para('Подробные готовые билды с иконками навыков и рун: <a href="' + P + 'builds/barbarian/" lang="en">Barbarian build</a>, <a href="' + P + 'builds/necromancer/" lang="en">Necromancer build</a>, <a href="' + P + 'builds/monkey-king/" lang="en">Monkey King build</a>, а также <a href="' + P + 'tier-list/" lang="en">полный Tier List всех 23 героев</a> и <a href="' + P + 'runes/" lang="en">база всех 83 рун</a>.')),
        ],
    ),
    dict(
        slug='bumble-crystal-order',
        id='SSX01',
        format='other',
        title='Soulstone Survivors Bumble: Crystal Order Guide',
        h1='Activate the Winter Sigils in crystal order',
        desc='Follow the Soulstone Survivors Bumble crystal order, position bosses inside Winter Sigils and check why a circle or Christmas Portal did not activate.',
        image='snow',
        answer='Follow the five-wave <strong>boss color order</strong> — <strong>Red (Corrupted) → Blue (Vile) → Yellow/Orange (Wicked) → Green (Hateful) → Purple (Rogue)</strong> — directly on <strong>The Frozen Wastelands</strong>. Kill at least one Lord of the Void from each wave <em>inside</em> its matching Winter Sigil so the major Soulstone drops on the ring; standing in the circle while the boss dies outside will not light it.',
        sections=[
            ('order', 'Boss Color Order, Major Soulstones & Map Locations', table(
                ['Boss Wave', 'Major Soulstone', 'Crystal Colour', 'Map Position on Frozen Wastelands'],
                [
                    ['1st Wave', f'<div class="icon-cell">{icon_img("soulstone-corrupted.webp", "Corrupted Soulstone (Red)", 40)}<strong>Corrupted Soulstone</strong></div>', 'Red', 'Bottom right'],
                    ['2nd Wave', f'<div class="icon-cell">{icon_img("soulstone-vile.webp", "Vile Soulstone (Blue)", 40)}<strong>Vile Soulstone</strong></div>', 'Blue', 'Centre left'],
                    ['3rd Wave', f'<div class="icon-cell">{icon_img("soulstone-wicked.webp", "Wicked Soulstone (Yellow)", 40)}<strong>Wicked Soulstone</strong></div>', 'Yellow (Orange)', 'Top right'],
                    ['4th Wave', f'<div class="icon-cell">{icon_img("soulstone-hateful.webp", "Hateful Soulstone (Green)", 40)}<strong>Hateful Soulstone</strong></div>', 'Green', 'Bottom centre'],
                    ['5th Wave', f'<div class="icon-cell">{icon_img("soulstone-rogue.webp", "Rogue Soulstone (Purple)", 40)}<strong>Rogue Soulstone</strong></div>', 'Purple', 'Top centre'],
                ]
            ) + para('Every regular Void Fields match spawns Lords of the Void across five fixed Soulstone waves in that exact colour sequence. On The Frozen Wastelands, killing just <strong>one</strong> boss from each wave inside its matching circle shifts the sigil’s lines from grey to glowing colour; minor Soulstones do not count.')),
            ('rewards', 'Bumble Rewards & Curse Thresholds', para('Defeating <strong>Bumble, the Abominable</strong> completes up to three hidden Winterfall achievements (Easy, Medium, and Hard) and unlocks three seasonal active skills. To unlock all three tiers in one run, start at <strong>Curse Intensity 34+</strong> (if your build cannot comfortably hold 34, Curse 25+ covers the rebalanced 1.0 thresholds while Curse 0 still unlocks Surprise Gift):') + '<div class="component-grid">' + ''.join([
                comp_card('skill-surprise-gift.webp', 'Surprise Gift (Any Curse)', 'CD 7.5s · Ice/Bomb trap: explodes for 600 damage and scatters 6 bombs (400 damage each) applying Paralysis.'),
                comp_card('skill-helper-elves.webp', 'Summon Helper Elves (24+ Curse)', 'CD 30s · Summons 3 elves (max 6 active) that throw candy canes for 380 damage and 10% Slow.'),
                comp_card('skill-avalanche.webp', 'Avalanche (25+ / 34+ Curse)', 'CD 5s · Fires 25 frontal snowballs over 3 seconds (80 damage each) applying 10% Slow.'),
            ]) + '</div>'),
            ('position', 'Step-by-Step Activation & Christmas Portal', ol([
                'Select <strong>The Frozen Wastelands</strong> directly from the map screen (do not arrive through an Endless or Overlord portal).',
                'Skip Golems and autonomous summons that can kill or body-block a boss outside the ring; stack Armor and Block so you can hold position inside each circle on high Curses.',
                'Move to the next sigil in the <strong>Red → Blue → Yellow → Green → Purple</strong> sequence before the current boss wave drops low, lure at least one Lord fully inside the ring for the killing blow, and confirm the grooves glow.',
                'Once all five sigils glow and the 5th boss wave ends, head <strong>south below the Red sigil</strong> to enter the green <strong>Christmas Portal</strong> and defeat Bumble, the Abominable.',
            ])),
            ('missed', 'Troubleshooting a Circle That Will Not Light', table(
                ['Symptom', 'How to Fix It'],
                [
                    ['Circle stays grey after boss kill', 'Confirm the boss died inside the ring during the matching wave (1st Red through 5th Purple) and dropped that Major Soulstone colour.'],
                    ['Bosses die before reaching the circle', 'Drop autonomous summons/Golems and avoid global off-screen damage upgrades while positioning, or lower Curse tier slightly for control.'],
                    ['No Winter Sigils appear on the map', 'Start a fresh run directly on The Frozen Wastelands rather than continuing through a Yellow/Red portal.'],
                    ['All 5 lit, no portal in the centre', 'Walk south below the Red (bottom-right) circle — the green Christmas Portal spawns there, not in the map centre.'],
                ]
            ) + para(f'See the <a href="{P}portals/">Portals guide</a> for all 8 standard and secret portals.')),
        ],
        updated_label='26 December 2026',
    ),
]
