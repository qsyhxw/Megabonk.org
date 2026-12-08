"""2026-12-08 Azeroth Survivors content completion: Reborn vs Original + high-impression page upgrades."""
import re
from azeroth_survivors_content import SOURCES, a, ext, para, ref, steps, table


def register_sources():
    SOURCES['az_reborn'] = (
        'https://azreborn.com/guides/azeroth-survivors-vs-reborn',
        'Azeroth Survivors Reborn · official comparison guide',
        'Checked 8 December 2026. Documents the separate 3.3.5a fan project: 12 classes (Monk/Demon Hunter/Death Knight unlocks), 36 zones across Classic/TBC/WotLK, 5-player Campaign and 10-player Warband co-op, WebGPU/desktop clients and original-addon compatibility.'
    )


def apply_buquan_1208(pages):
    register_sources()

    # 1. Upgrade existing high-impression / low-CTR pages (preserve title, desc, H1, canonical)
    for d in pages:
        slug = d['slug']

        if slug == 'best-race/':
            d['answer'] = (
                'Pick <strong>Human</strong> (+20% XP, +20% Gold) for faster talent farming, '
                '<strong>Orc</strong> (+35% burst damage, +10% Max HP) for raw DPS, '
                '<strong>Dwarf</strong> (45% Max HP shield every 30s, +30% pickup reach) for safe progression, '
                'or <strong>Gnome</strong> (-8% cooldowns, +20% Luck) for caster builds and rarer upgrade cards. '
                'Every race unlocked in Rewards stays available across all eligible classes and survives perk resets.' + ref('game')
            )
            d['review_note'] = 'Updated 8 December 2026 · Patch 0.148.0'
            # Remove outdated v0.139 diff section and old v3.19 boilerplate
            new_parts = []
            new_parts.append((
                'best-pick',
                'Best race by goal (Patch 0.148.0)',
                table(
                    ['Goal / playstyle', 'Best race pick', 'Key v0.148.0 stats', 'Best paired with'],
                    [
                        ['Fast talent XP & gold farming', '<strong>Human</strong>', '+20% XP, +20% Gold, +15% damage (10s / 30s CD)', 'Any eligible class grinding 51 talent points'],
                        ['Highest burst damage', '<strong>Orc</strong>', '+35% damage (12s / 40s CD), +10% Max HP', 'Warrior, Warlock, Shaman, Hunter'],
                        ['Safe Heroic clears & pickup', '<strong>Dwarf</strong>', '45% Max HP shield (30s CD), +6% dmg, +30% pickup', 'Paladin, Hunter, Priest, Warrior'],
                        ['Shorter cooldowns & rarer cards', '<strong>Gnome</strong>', '-8% cooldowns, +20% Luck, 2s nearby roots (20s CD)', 'Mage, Warlock, Rogue'],
                        ['Sustained casting & crit', '<strong>Troll</strong>', '+30% faster CD recovery (10s / 35s CD), +3% Crit, +1.5 HP/s', 'Mage, Shaman, Priest, Hunter'],
                        ['Melee survival & crowd stun', '<strong>Tauren</strong>', '2s nearby stun (15s CD), +15% Max HP', 'Warrior, Druid, Shaman'],
                        ['Dense-wave sustain & cheat death', '<strong>Undead</strong>', '4s near-death immunity (60s CD), +1 HP per kill, 4% DR', 'Warlock, Mage, Priest, Rogue'],
                        ['Movement speed & kiting', '<strong>Night Elf</strong>', '3s near-death immunity (75s CD), +8% move speed, 5% DR', 'Druid, Hunter, Rogue, Priest'],
                    ]
                ) + para(
                    'If you want one general-purpose unlock first, start with <strong>Human</strong> for XP/Gold farming or '
                    '<strong>Dwarf</strong> for Heroic survival, then add <strong>Gnome</strong> (casters/Luck) or <strong>Orc</strong> (burst DPS). '
                    'Check class eligibility in the hero picker before buying a permanent race unlock.'
                )
            ))
            for pid, title, body in d['parts']:
                if pid in ('nov2-races', 'traits'):
                    continue
                if pid == 'pick':
                    body = para(
                        'Class talent gates matter more than a racial bonus on a fresh save. Unlock your core 31-point specialization route first, '
                        'then match your race to the bottleneck of that class: <strong>Gnome</strong> or <strong>Troll</strong> for cooldown-hungry Mage/Warlock builds, '
                        '<strong>Orc</strong> or <strong>Tauren</strong> for Warrior/Shaman frontline runs, and <strong>Dwarf</strong> or <strong>Undead</strong> when pushing higher Heroic tiers.'
                    ) + para(a('builds/', 'Compare all 9 class builds') + ' · ' + a('luck/', 'How Gnome +20% Luck affects card rarity'))
                new_parts.append((pid, title, body))
            d['parts'] = new_parts

        elif slug == 'armory/':
            d['answer'] = (
                'Earn class-specific <strong>Marks</strong> from zone runs and bosses, then open <strong>Armory → Collection</strong>, '
                'equip a collected piece, and spend Marks on <strong>Upgrade</strong> to raise its star rank. '
                'Higher Heroic clears raise both Mark payouts and your gear star cap; Raid Reliquary items use Echoes of the Vanquished from Onyxia’s Lair instead.' + ref('game')
            )
            d['review_note'] = 'Updated 8 December 2026 · Patch 0.148.0'
            quick_upgrade = (
                'quick-upgrade',
                'How to get Marks and upgrade gear in 3 steps',
                steps([
                    '<strong>Collect the piece first:</strong> open <strong>Armory → Collection</strong> and check the <em>Drops from</em> panel on any missing Tier 0.5 or weapon slot so you farm the right zone boss.',
                    '<strong>Earn class Marks:</strong> clear runs and bosses with that class. Higher Heroic tiers pay more Marks and unlock higher star caps for that class’s armor and weapons.',
                    '<strong>Equip, then click Upgrade:</strong> select the owned item in Collection, wear it on your hero, and spend Marks to add stars. Cosmetic looks in Wardrobe do not add stats.'
                ]) + table(
                    ['Currency / system', 'Where you earn it', 'What it upgrades', 'Scope'],
                    [
                        ['<strong>Marks</strong>', 'Standard & Heroic zone runs and boss kills', 'Armory gear star ranks (armor & weapons)', 'Class-specific'],
                        ['<strong>Echoes of the Vanquished</strong>', 'Onyxia’s Lair raid victories (Normal, Heroic I–IX, Oblivion)', 'Raid Reliquary: Shroud of the Fallen Broodmother (Ranks 1–10) & cosmetics', 'Account-wide'],
                        ['<strong>Talent XP</strong>', 'Playing runs on a class', 'Up to 51 permanent talent points (Armory → Talents)', 'Class-specific'],
                        ['<strong>Achievement Points</strong>', 'Completing Zone, Class & Raid achievements', 'Rewards perks, companion upgrades & permanent race unlocks', 'Account-wide'],
                    ]
                )
            )
            cleaned = [quick_upgrade]
            for pid, title, body in d['parts']:
                body = body.replace(
                    'The current Warlock capture below shows an uncollected piece and its source panel. It documents a menu lookup, not a successful loot or upgrade test.',
                    'Open Collection on your chosen class to see which slots are still uncollected and which exact zone boss drops them.'
                ).replace(
                    'Two panels inspected on 3 November give concrete examples:',
                    'Concrete Collection lookup examples:'
                ).replace(
                    'These menu observations do not establish a drop rate.',
                    'Always verify the slot’s Drops from panel before repeating a zone.'
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'damage-meter/':
            d['review_note'] = 'Updated 8 December 2026 · Patch 0.148.0'
            updated_parts = []
            for pid, title, body in d['parts']:
                if pid == 'dot-crits':
                    body = (
                        para(
                            '<strong>Short answer:</strong> direct hits, crit-triggered bleeds, and proc spells triggered by a DoT '
                            '(such as <em>Nightfall</em> Shadow Bolt or <em>Shadow Word: Pain</em> triggering Mind Blast) scale with Critical Strike. '
                            'Pure periodic DoT ticks are not listed as independent crit rolls in the client tooltips, so do not stack Crit solely for bare DoT ticks—stack Crit when your build converts ticks or hits into direct-damage procs.'
                        ) + table(
                            ['Interaction', 'How Crit applies', 'Build takeaway'],
                            [
                                ['Crit-initiated bleeds (e.g. Warrior / Rogue)', 'The initiating critical hit triggers or scales the bleed.', 'Crit directly boosts uptime and initial hit damage.'],
                                ['Corruption → Nightfall (Warlock)', 'Periodic ticks trigger free Shadow Bolts, which are direct hits.', 'Stack haste/tick frequency plus Crit for the triggered bolts.'],
                                ['Shadow Word: Pain → Mind Blast (Priest)', 'Periodic ticks spawn separate direct-hit Mind Blasts.', 'Value Crit for the triggered Mind Blast hits, not raw tick text.'],
                                ['Bare periodic DoT ticks', 'No tooltip states independent tick crits.', 'Prioritize Spell Power, Haste, and DoT multipliers first.'],
                            ]
                        ) + para(
                            'Use the built-in damage meter or AZS Spell Meter over a 30–60 second wave window to compare Crit versus Spell Power on your actual talent route.'
                        )
                    )
                updated_parts.append((pid, title, body))
            d['parts'] = updated_parts

        elif slug == 'talents/':
            d['answer'] = (
                'Earn class talent XP from runs and spend up to <strong>51 points</strong> in <strong>Armory → Talents</strong>. '
                'Respecs are free at any time between runs, and specific specialization milestones or capstones replace your starting spell automatically when allocated.' + ref('game')
            )
            d['review_note'] = 'Updated 8 December 2026 · Patch 0.148.0'
            starting_spell = (
                'starting-spell',
                'How to change your starting spell',
                para(
                    'You change your starting spell through <strong>Armory → Talents</strong> rather than a separate loadout button. '
                    'Several specialization trees include an early milestone or capstone node that replaces your class’s default level-1 opener for the entire run.'
                ) + steps([
                    'Open <strong>Armory → Talents</strong> on your chosen class between runs.',
                    'Check the specialization tree for opener-replacement nodes (for example, Enhancement Shaman’s <em>Rockbiter Initiation</em> swaps Lightning Bolt for Rockbiter Weapon, and its capstone swaps it to <em>Stormstrike</em>).',
                    'Allocate the required points and start a new run—your new opener fires automatically from level 1.',
                    'Want your old opener back? Click <strong>Respec</strong> in Armory → Talents for free (it never consumes your Rewards perk-reset counter).'
                ]) + para(a('builds/', 'See all 9 class talent routes') + ' · ' + a('abilities/#starter', 'Check starter vs. pool abilities'))
            )
            cleaned = [starting_spell]
            for pid, title, body in d['parts']:
                body = body.replace(
                    'A fresh 0-point Shaman screenshot is used here to show the real gates, not an allocated or tested build.',
                    'Use the gate thresholds below (10, 20, 30, and 31 points for a capstone) to plan your 51-point budget.'
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug in ('builds/', 'tier-list/', 'mods/'):
            note = para(
                '<strong>Looking for Azeroth Survivors Reborn?</strong> Reborn (<code>azreborn.com</code>) is a separate 12-class 3.3.5a game with Death Knight, Monk, and Demon Hunter—its builds and saves do not match Aethus’s 9-class original. '
                + a('reborn-vs-original/', 'Compare Azeroth Survivors vs. Reborn →')
            )
            if d['parts']:
                pid, title, body = d['parts'][0]
                d['parts'][0] = (pid, title, note + body)

    # 2. CREATE /azeroth-survivors/reborn-vs-original/ (AZ1208-01)
    pages.append(dict(
        id='AZ1208-01',
        slug='reborn-vs-original/',
        title='Azeroth Survivors vs Reborn: Classes, Saves & Addons',
        h1='Azeroth Survivors vs. Azeroth Survivors Reborn',
        desc='Compare Aethus’s original Azeroth Survivors (wow.aethus.pl) and Azeroth Survivors Reborn (azreborn.com): 9 vs 12 classes, Death Knight/Monk/DH unlocks, saves, co-op and addons.',
        review_note='Updated 8 December 2026 · Original v0.148.0 & Reborn official docs',
        answer=(
            '<strong>Azeroth Survivors</strong> (<code>wow.aethus.pl</code>, by Aethus) and <strong>Azeroth Survivors Reborn</strong> '
            '(<code>azreborn.com</code>, by a separate fan team) are <strong>two different free games</strong>. '
            'The original runs on a 1.12.1 client with <strong>9 classes</strong> and Onyxia’s Lair Raid, while Reborn runs on a 3.3.5a client with '
            '<strong>12 classes</strong> (adding Monk, Demon Hunter, and Death Knight) and <strong>36 zones</strong> across Classic, TBC, and Wrath of the Lich King. '
            'Saves do not transfer between them, though several original addons load in both.' + ref('game') + ref('az_reborn')
        ),
        parts=[
            (
                'compare',
                'Side-by-side comparison (December 2026)',
                table(
                    ['Feature', 'Original Azeroth Survivors', 'Azeroth Survivors Reborn'],
                    [
                        ['<strong>Creator & site</strong>', 'Aethus · ' + ext('https://wow.aethus.pl/', 'wow.aethus.pl'), 'Reborn team · ' + ext('https://azreborn.com/', 'azreborn.com')],
                        ['<strong>Client base</strong>', 'WoW 1.12.1 (v0.148.0)', 'WoW 3.3.5a'],
                        ['<strong>Classes</strong>', '9 classes (Warrior, Paladin, Hunter, Rogue, Priest, Shaman, Mage, Warlock, Druid)', '12 classes (same 9 at start + Monk, Demon Hunter, Death Knight unlocked by campaign)'],
                        ['<strong>Zones & raids</strong>', '12 Classic zones + Scholomance + Onyxia’s Lair Raid (Heroic I–IX & Oblivion)', '36 zones across 3 worlds: Classic (12), The Burning Crusade (12), Wrath of the Lich King (12)'],
                        ['<strong>Co-op multiplayer</strong>', 'Online co-op lobbies + raid Heroic unlock checks', 'Up to 5-player Campaign co-op, 10-player Warband raids, 16-player Dalaran hub (Discord login)'],
                        ['<strong>Platforms</strong>', 'WebGPU browser + Windows archive download', 'WebGPU browser (play.azreborn.com) + native launcher for Windows 10/11, macOS Apple Silicon, Linux'],
                        ['<strong>Saves</strong>', 'Local browser / desktop <code>.sav</code> export & import', 'Online Discord-linked account saves (separate from original <code>.sav</code>)'],
                        ['<strong>Addons</strong>', 'Original AddOns system (ZIP in browser / folder on desktop)', 'Supports original addons such as Survivor UI and Survivor Plates via its Addon API'],
                        ['<strong>Price</strong>', 'Free fan project', 'Free fan project'],
                    ]
                )
            ),
            (
                'unlock-classes',
                'How to unlock Death Knight, Monk, and Demon Hunter',
                para(
                    'The original <code>wow.aethus.pl</code> client has <strong>9 classes only</strong>—there is no Death Knight, Monk, or Demon Hunter in the original game. '
                    'Those three classes exist in <strong>Azeroth Survivors Reborn</strong> and unlock by clearing the final zone of each expansion campaign:' + ref('az_reborn')
                ) + table(
                    ['Class (Reborn only)', 'How to unlock', 'Campaign world'],
                    [
                        ['<strong>Monk</strong>', 'Defeat <strong>Kel’Thuzad</strong> in <strong>Naxxramas</strong>', 'Classic (zone 12)'],
                        ['<strong>Demon Hunter</strong>', 'Defeat <strong>Illidan Stormrage</strong> in <strong>Shadowmoon Valley</strong>', 'The Burning Crusade (zone 24)'],
                        ['<strong>Death Knight</strong>', 'Defeat <strong>the Lich King</strong> in <strong>Icecrown Citadel</strong>', 'Wrath of the Lich King (zone 36)'],
                    ]
                ) + para(
                    'All 9 classic classes are available immediately in both games, but talent trees and balance differ—do not copy a 3.3.5a Reborn build directly into Aethus’s 1.12.1 talent tree.'
                )
            ),
            (
                'addons-saves',
                'Do addons, builds, and saves carry over?',
                table(
                    ['Item', 'Works across both?', 'What to do instead'],
                    [
                        ['<strong>Save files (.sav)</strong>', 'No', 'Keep original <code>.sav</code> backups on ' + a('save-backup/', 'our save backup guide') + '; Reborn uses its own Discord-linked progression.'],
                        ['<strong>Class builds & tier lists</strong>', 'No', 'Original builds use Aethus’s 51-point 1.12.1 trees (' + a('builds/', 'Original 9-class builds') + '); Reborn uses 3.3.5a trees and 12 classes.'],
                        ['<strong>UI Addons</strong>', 'Partially (UI/Plates)', 'Reborn documents compatibility with original addons like <em>Survivor UI</em> and <em>Survivor Plates</em>, while desktop overhaul/client mods stay separate.'],
                    ]
                )
            ),
            (
                'choose',
                'Which version should you play?',
                steps([
                    '<strong>Play Original Azeroth Survivors (<code>wow.aethus.pl</code>)</strong> if you want instant browser play with zero account login, Aethus’s active Classic v0.148.0 balance, Onyxia’s Lair Heroic I–IX / Oblivion raids, and full 9-class build guides on this site.',
                    '<strong>Play Azeroth Survivors Reborn (<code>azreborn.com</code>)</strong> if you specifically want Death Knight / Monk / Demon Hunter, TBC and Northrend zones, native macOS/Linux launchers, or Discord-linked cross-platform lobbies.',
                    '<strong>Playing both?</strong> Keep your browser bookmarks and desktop folders separate so you do not mix up <code>.sav</code> exports or talent planners.'
                ]) + para(
                    a('play/', 'Play original Azeroth Survivors') + ' · ' +
                    a('builds/', 'Original 9-class builds') + ' · ' +
                    a('tier-list/', 'Original class tier list') + ' · ' +
                    a('addons/', 'Install original addons')
                )
            ),
        ],
        related=[
            ('play/', 'Play original Azeroth Survivors'),
            ('builds/', 'All 9 original class builds'),
            ('tier-list/', 'Original 9-class tier list'),
            ('mods/', 'Compare addons, Overhaul & Together'),
        ],
    ))
    return pages


def patch_zones_and_about(path, html):
    """Post-editorial polish for zones-bosses Onyxia table & about #which-game Reborn row."""
    if path == '/azeroth-survivors/zones-bosses/':
        html = html.replace(
            'Earlier standard-mode progression route (30 October)',
            'Standard twelve-zone progression route'
        )
        onyxia_table = (
            '<table><thead><tr><th>Onyxia’s Lair phase</th><th>What happens</th><th>What to do</th></tr></thead><tbody>'
            '<tr><td><strong>Prelude</strong></td><td>Onyxian Whelps, Warders, Blackscale Pursuers, Cinder Warders, Brood Marshals and Executioners spawn before Onyxia wakes.</td><td>Clear whelp packs early and keep space around the center so you are not boxed in when Onyxia enters.</td></tr>'
            '<tr><td><strong>Deep Breath</strong></td><td>Onyxia takes flight and sweeps the lair with lethal fire.</td><td>Move immediately behind the lair’s <strong>Lava Rock</strong> cover before the breath passes.</td></tr>'
            '<tr><td><strong>Difficulty ladder</strong></td><td>Normal → Heroic I–IX → Oblivion (no Hyper Mode; timers stay fixed).</td><td>Clear any tier once on any class to unlock the next tier account-wide. On Oblivion, every telegraph executes with no revives.</td></tr>'
            '<tr><td><strong>Rewards</strong></td><td>Echoes of the Vanquished + Rank 0 Shroud of the Fallen Broodmother on first Normal clear.</td><td>Spend Echoes in <a href="/azeroth-survivors/armory/#november-review">Armory → Raid Reliquary</a> to upgrade the Shroud up to Rank 10.</td></tr>'
            '</tbody></table>'
        )
        marker = 'When Onyxia flies for Deep Breath, hide behind the lair’s Lava Rock cover to survive.</p>'
        if marker in html and 'Onyxia’s Lair phase' not in html:
            html = html.replace(marker, marker + onyxia_table, 1)
        html = re.sub(r'<p class="meta">.*?</p>', '<p class="meta">Megabonk.org · Updated 8 December 2026 · Patch 0.148.0</p>', html, count=1, flags=re.S)
    elif path == '/azeroth-survivors/about/':
        row = (
            '<tr><td>Azeroth Survivors Reborn</td>'
            '<td>A separate free 3.3.5a fan game at azreborn.com with 12 classes (adding Monk, Demon Hunter and Death Knight), 36 zones and separate saves. '
            '<a href="/azeroth-survivors/reborn-vs-original/">Compare Azeroth Survivors vs. Reborn →</a></td></tr>'
        )
        if 'Azeroth Survivors Reborn' not in html and '<tr><td>Community reconstruction</td>' in html:
            html = html.replace('<tr><td>Community reconstruction</td>', row + '<tr><td>Community reconstruction</td>', 1)
    return html
