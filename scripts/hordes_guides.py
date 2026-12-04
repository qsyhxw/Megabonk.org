"""Five new v0.6.4 gameplay, database and configuration guides for Hordes of Azeroth."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/hordes-of-azeroth/'
REPO = 'https://github.com/jonhaldors/hordes-of-azeroth'
RELEASE = REPO + '/releases'


def _data():
    return json.loads((ROOT / 'data/hordes-of-azeroth-data.json').read_text(encoding='utf8'))


def _ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def _table(headers, rows):
    th = ''.join(f'<th>{h}</th>' for h in headers)
    body = ''.join(
        '<tr>' + ''.join(f'<td data-label="{escape(headers[i], quote=True)}">{cell}</td>' for i, cell in enumerate(row)) + '</tr>'
        for row in rows
    )
    return f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(headers[0], quote=True)}"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def _head(title, answer, toc, kicker):
    links = ''.join(f'<a href="#{ident}">{text}</a>' for ident, text in toc)
    return (
        f'<header class="article-head" id="guide">'
        f'<p>Hordes of Azeroth · {escape(kicker)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="meta">Megabonk.org · Updated 4 Dec 2026 · v0.6.4</p>'
        f'</header>'
        f'<div class="article-layout"><aside class="toc"><strong>On this page</strong>{links}</aside><article class="prose">'
    )


def classes_and_builds(shell):
    d = _data()
    answer = (
        'Pick <strong>Paladin</strong> (Consecration + Retribution Aura) or <strong>Warrior</strong> '
        '(Bloodthirst + Bleed) for the safest Normal and Heroic clears, <strong>Warlock</strong> '
        '(Hellfire + Demonology pets) for peak AoE scaling, or <strong>Hunter</strong> (Call Pet + Serpent Spread) '
        'for low-risk kiting. All 9 classes have 3 mastery trees and 30–39 base and evolved spells in v0.6.4.'
    )
    toc = [
        ('picks', 'Best class picks'),
        ('builds', 'Top v0.6.4 builds'),
        ('trees', 'All 9 classes & trees'),
        ('spells', 'All 315 spells & evolutions'),
        ('pets', 'Hunter pet families'),
    ]
    body = _head('Hordes of Azeroth Classes, Builds & Spell Evolutions', answer, toc, 'Classes & Builds')

    body += '<section id="picks"><h2>Best class by goal (v0.6.4)</h2>'
    body += _table(
        ['Goal', 'Recommended class', 'Core synergy', 'Why it works in v0.6.4'],
        [
            ['Safest first clears', '<strong>Paladin</strong>', 'Consecration + Blessed Ground + Retribution Aura', 'v0.6.4 buffed Consecration damage by +67%, added 0.25%–0.75% max HP/sec healing while standing in it, and doubled Retribution Aura damage on consecrated enemies.'],
            ['Melee cleave & boss burn', '<strong>Warrior</strong>', 'Bloodthirst + Rend / Deep Wounds + Execute', 'v0.6.4 raised Bloodthirst (+38%, +50% while Enraged), Execute (+43%), and Thunder Clap (+43%), while Rend now applies 4 Bleed stacks.'],
            ['Highest crowd AoE', '<strong>Warlock</strong>', 'Hellfire + Shadow Bolt + Voidwalker / Infernal', 'Hellfire gained +150% damage and 2 Burning stacks; Shadow Bolt scales with whichever of Decay or Burning is higher; Voidwalker and Infernal gained +50% damage.'],
            ['Safest ranged kiting', '<strong>Hunter</strong>', 'Call Pet + Serpent Spread + Explosive Trap', 'Pets hold aggro while Serpent Spread (+83% damage, 3 Poison) feeds Explosive Trap (+5% explosion damage per Poison stack).'],
            ['High-burst caster', '<strong>Mage</strong>', 'Arcane Missiles + Blizzard / Deep Freeze or Fireball', 'Arcane Missiles deals +50% to elites and bosses; Frozen targets in Deep Freeze take +30% Frost damage. Watch the Arcane Blink terrain bug in v0.6.4.'],
            ['DoT & self-sustain', '<strong>Priest</strong>', 'Mind Flay + Shadow Word: Pain + Halo', 'Mind Flay (+40% damage) heals 0.2% max HP on enemies with 10+ Decay; Halo and Divine Hymn gained +50% damage.'],
            ['Chain AoE / melee proc', '<strong>Shaman</strong>', 'Flame Shock + Earth Shock + Windfury / Stormstrike', 'Earth Shock (+50%), Flame Shock (+33%), and Windfury Weapon (+33%) scale strongly with Haste and Glyph of Windfury.'],
            ['Poison burst & mobility', '<strong>Rogue</strong>', 'Mutilate + Envenom + Fan of Knives', 'Envenom (+40%) and Fan of Knives (+50%) pair with Mutilate cutting 0.5 sec off Envenom cooldown on targets with 10+ Poison.'],
            ['Hybrid bleed / AoE', '<strong>Druid</strong>', 'Swipe + Thrash + Hurricane / Tranquility', 'Thrash (+75%) and Swipe (+30%, plus +10% per Bleed stack up to 100%) shred stacked elites; Tranquility deals double damage.'],
        ],
    )
    body += '</section>'

    body += '<section id="builds"><h2>Four ready-to-run v0.6.4 builds</h2>'
    body += (
        '<p>Pair every build below with movement speed early so you can outrun boss telegraphs, then pivot into '
        'Haste, Crit, and Area. For card and glyph pairings, see the <a href="' + P + 'darkmoon-cards-and-glyphs/">'
        'Darkmoon Cards &amp; Glyphs database</a>.</p>'
    )
    body += _table(
        ['Build', 'Class & tree', 'Core spells to draft', 'Priority cards & glyphs'],
        [
            ['<strong>Consecration Fortress</strong>', 'Paladin · Protection / Retribution', 'Consecration (stack 4–5 zones), Retribution Aura, Crusader Strike, Judgement', 'Lifegiving Gem, Force Reactive Disk, Glyph of Divine Shield, Glyph of Second Wind'],
            ['<strong>Enraged Bleed Cleave</strong>', 'Warrior · Fury / Arms', 'Bloodthirst, Rend, Deep Wounds, Execute, Thunder Clap, Revenge (for Shield)', 'Darkmoon Card: Heroism, Major Healthstone, Glyph of Bloodlust, Glyph of Vengeance'],
            ['<strong>Hellfire Demon Wall</strong>', 'Warlock · Demonology / Destruction', 'Hellfire, Shadow Bolt, Rain of Fire, Voidwalker, Summon Infernal', 'Soulstone, Lifegiving Gem, Glyph of Soul Harvest, Glyph of Windfury'],
            ['<strong>Poison Trap Kiter</strong>', 'Hunter · Survival / Beast Mastery', 'Serpent Spread, Viper Trap, Explosive Trap, Aimed Shot, Call Pet', 'Swiftness Potion, Glyph of Blinding Speed, Glyph of the Packrat'],
        ],
    )
    body += '</section>'

    body += '<section id="trees"><h2>All 9 classes &amp; 27 mastery trees</h2>'
    body += '<p>In v0.6.4, mastery, talents, presets, and Mythic bests are stored per character, and you can create up to 50 characters including multiple copies of the same class.</p>'
    tree_rows = []
    for c in d['classes']:
        slug = c['name'].lower()
        tree_rows.append([
            f'<a href="#class-{slug}"><strong>{escape(c["name"])}</strong></a>',
            escape(' · '.join(c['trees'])),
            f'{c["base_count"]} base / {c["evo_count"]} evolutions ({c["spell_count"]} total)',
        ])
    body += _table(['Class', 'Mastery trees', 'Spell pool (v0.6.4)'], tree_rows)
    body += '</section>'

    body += '<section id="spells"><h2>Complete v0.6.4 spell &amp; evolution list (315 entries)</h2>'
    body += '<p>Data: v0.6.4 server export (checked 4 Dec 2026). Jump directly to your class:</p><p>'
    body += ' · '.join(f'<a href="#class-{c["name"].lower()}">{escape(c["name"])}</a>' for c in d['classes'])
    body += '</p>'
    for idx, c in enumerate(d['classes']):
        slug = c['name'].lower()
        open_attr = ' open' if idx < 2 else ''
        rows = [[f'<strong>{escape(s["name"])}</strong>', escape(s['tier']), escape(s['desc'])] for s in c['spells']]
        body += (
            f'<details id="class-{slug}"{open_attr}><summary><strong>{escape(c["name"])}</strong> — '
            f'{escape(", ".join(c["trees"]))} ({c["spell_count"]} spells &amp; evolutions)</summary>'
            + _table(['Spell', 'Type', 'Effect (v0.6.4)'], rows)
            + '</details>'
        )
    body += '</section>'

    body += '<section id="pets"><h2>Hunter pet families (17 families)</h2>'
    body += '<p>Hunters can tailor their frontline pet family to add Bleed, Armor shred, Slow, or AoE taunt.</p>'
    pet_rows = [[f'<strong>{escape(pf["name"])}</strong>', escape(pf['desc'])] for pf in d['pet_families']]
    body += _table(['Pet family', 'Effect'], pet_rows)
    body += '<p>Next steps: <a href="' + P + 'darkmoon-cards-and-glyphs/">Check Darkmoon Cards &amp; Glyphs</a> · <a href="' + P + 'zones-and-transmog/">See all 32 zones &amp; Mythic progression</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'classes-and-builds/',
        'Hordes of Azeroth Classes, Best Builds & All 315 Spells (v0.6.4)',
        'Best Hordes of Azeroth classes and builds for v0.6.4, plus all 9 classes, 27 mastery trees, 315 spells and evolutions, and 17 Hunter pet families.',
        body,
        fmt='entry',
    )


def darkmoon_cards_and_glyphs(shell):
    d = _data()
    answer = (
        'Hordes of Azeroth v0.6.4 includes <strong>46 run cards &amp; Darkmoon Cards</strong>, '
        '<strong>32 boss Glyphs</strong>, <strong>18 passive upgrades</strong>, and <strong>15 combat keywords</strong>. '
        'Prioritize <strong>Glyph of Windfury</strong> (30% double cast), <strong>Glyph of Divine Shield</strong> '
        '(fatal-damage save), and <strong>Darkmoon Card: Blue Dragon</strong> (30% Haste, Unique limit 1).'
    )
    toc = [
        ('priority', 'Best picks & rules'),
        ('cards', 'All 46 cards'),
        ('glyphs', 'All 32 glyphs'),
        ('passives', 'All 18 passives'),
        ('keywords', 'All 15 keywords'),
    ]
    body = _head('Hordes of Azeroth Darkmoon Cards, Glyphs & Passives Database', answer, toc, 'Database')

    body += '<section id="priority"><h2>How cards, glyphs &amp; rerolls work in v0.6.4</h2><ul>'
    body += '<li><strong>Darkmoon Tickets &amp; Sayge:</strong> Darkmoon Tickets fly to you automatically inside Pickup Range. At Sayge in the Inn, unlock <strong>Rewritten Fate</strong> (2 ranks) to gain +1 Glyph reroll per run (press <code>R</code> on the Glyph choice screen, or use the controller reroll prompt).</li>'
    body += '<li><strong>Blue Dragon limit:</strong> Darkmoon Card: Blue Dragon grants 30% Haste and is Unique (limit 1).</li>'
    body += '<li><strong>Co-op Glyph drop note:</strong> Bosses drop Glyphs on the ground to pick up. In v0.6.4 co-op, a known bug prevents guest players from interacting with boss Glyph drops, so let the host pick them up until patched.</li>'
    body += '<li><strong>Survival safety nets:</strong> <strong>Soulstone</strong> (revive once at 40% HP) and <strong>Glyph of Divine Shield</strong> (fatal hit restores full HP once per run) are the top picks for high Mythic and Hardcore runs.</li>'
    body += '</ul></section>'

    body += '<section id="cards"><h2>All 46 Run Cards &amp; Darkmoon Cards</h2>'
    body += '<p>Data: v0.6.4 server export (checked 4 Dec 2026).</p>'
    card_rows = [[f'<strong>{escape(c["name"])}</strong>', escape(c['desc'])] for c in d['cards']]
    body += _table(['Card', 'Effect'], card_rows)
    body += '</section>'

    body += '<section id="glyphs"><h2>All 32 Glyphs</h2>'
    glyph_rows = [[f'<strong>{escape(g["name"])}</strong>', escape(g['desc'])] for g in d['glyphs']]
    body += _table(['Glyph', 'Effect'], glyph_rows)
    body += '</section>'

    body += '<section id="passives"><h2>All 18 In-Run Passives</h2>'
    pass_rows = [[f'<strong>{escape(p["name"])}</strong>', escape(p['desc'])] for p in d['passives']]
    body += _table(['Passive', 'Effect'], pass_rows)
    body += '</section>'

    body += '<section id="keywords"><h2>All 15 Combat Keywords (DoTs &amp; Debuffs)</h2>'
    body += '<p>Burning, Bleed, Poison, Decay, and Moonfire all refresh every existing stack to full duration whenever a new stack is applied—making fast-ticking multi-hit builds scale exponentially on bosses.</p>'
    kw_rows = [[f'<strong>{escape(k["name"])}</strong>', escape(k['desc'])] for k in d['keywords']]
    body += _table(['Keyword', 'Rule'], kw_rows)
    body += '<p>Next steps: <a href="' + P + 'classes-and-builds/">Match cards &amp; glyphs to your class build</a> · <a href="' + P + 'co-op-and-hardcore/">Read Hardcore &amp; Co-op rules</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'darkmoon-cards-and-glyphs/',
        'Hordes of Azeroth Darkmoon Cards, Glyphs & Keywords List (v0.6.4)',
        'Complete v0.6.4 database of all 46 Darkmoon Cards and run cards, 32 Glyphs, 18 in-run passives, and 15 combat keywords in Hordes of Azeroth.',
        body,
        fmt='entry',
    )


def addons_and_hd_packs(shell):
    answer = (
        'Install 1.12 addons in <code>benilla-config\\AddOns</code> (via launcher <strong>··· → Open AddOns folder</strong>), '
        'not <code>Interface\\AddOns</code>. Name HD packs <code>patch-4.MPQ</code>–<code>patch-Y.MPQ</code> in <code>Data\\</code>.'
    )
    toc = [
        ('addons', 'Install addons'),
        ('hd-packs', 'HD packs'),
        ('controller', 'Controller & Dash'),
        ('saves', 'Saves & sync'),
    ]
    body = _head('Addons, HD Model Packs & Save Sync', answer, toc, 'Addons & Setup')

    body += '<section id="addons"><h2>Where to put addons (and which ones clash)</h2>'
    body += '<ol>'
    body += '<li>Open <strong>HoALauncher</strong> and click the <strong>···</strong> button beside Play.</li>'
    body += '<li>Select <strong>Open AddOns folder</strong>. This opens <code>benilla-config\\AddOns</code> inside your dedicated game folder.</li>'
    body += '<li>Extract each 1.12 addon into its own subfolder there. Do <strong>not</strong> drop custom addons into <code>Interface\\AddOns</code>.</li>'
    body += '<li>Restart the game through the launcher.</li>'
    body += '</ol>'
    body += '<p class="notice"><strong>Compatibility boundary:</strong> Hordes of Azeroth runs on a custom <em>benilla</em> client, so not every classic 1.12 addon works. Addons that replace <strong>unit frames</strong> or <strong>action bars</strong> often clash with the built-in survivors HUD, level-up cards, and boss telegraphs—disable them first if your UI breaks.</p>'
    body += '</section>'

    body += '<section id="hd-packs"><h2>How to install HD model &amp; texture packs</h2>'
    body += '<p>MPQ graphics packs use the same <code>Data</code> directory as a standard 1.12.1 client, with one strict naming rule:</p>'
    body += _table(
        ['File name in Data\\', 'Status', 'What happens on launch'],
        [
            ['<code>patch-4.MPQ</code> to <code>patch-9.MPQ</code>', 'Allowed', 'Loaded before the game\'s own patch; safe for custom HD models or textures.'],
            ['<code>patch-A.MPQ</code> to <code>patch-Y.MPQ</code>', 'Allowed', 'Loaded in order before <code>patch-z.MPQ</code>.'],
            ['<code>patch-z.MPQ</code>', '<strong>Reserved</strong>', 'Owned by Hordes of Azeroth. Never overwrite it—the launcher rebuilds spell effects on top of your packs automatically the next time you press Play.'],
        ],
    )
    body += '<p>HD packs are officially untested, and packs built for heavily modified private-server clients may not render. Keep a backup of your clean <code>Data</code> folder before adding MPQ files.</p></section>'

    body += '<section id="controller"><h2>Controller support &amp; Dash keybinding</h2><ul>'
    body += '<li><strong>Automatic switching:</strong> Plug in an Xbox, PlayStation, or Steam Deck controller. Button prompts switch dynamically between controller and mouse/keyboard based on whichever input you used last.</li>'
    body += '<li><strong>Dash rebind:</strong> Dash gives brief invulnerability to dodge boss cones and rings. Rebind it under <strong>Key Bindings</strong>, and upgrade its range and cooldown at the Inn.</li>'
    body += '<li><strong>Menu shortcuts:</strong> Use <code>LB</code>/<code>RB</code> on controllers to flip Transmog pages, and use the controller Glyph reroll prompt when Sayge\'s Rewritten Fate is unlocked.</li>'
    body += '</ul></section>'

    body += '<section id="saves"><h2>Where saves live, backups &amp; multi-PC sync</h2>'
    body += '<p>All characters, gold, gear, mastery, and Mythic records live in the <strong>local database inside your Hordes game folder</strong>—nothing is stored on a central server.</p>'
    body += _table(
        ['Path', 'Purpose', 'Action'],
        [
            ['<code>HordesOfAzeroth\\backups</code>', 'Automatic pre-update backups (keeps the 3 newest)', 'Copy this folder before moving PCs or editing client files. Moving your game with a backup keeps your season climb.'],
            ['<code>%LOCALAPPDATA%\\HordesOfAzeroth</code>', 'Small font cache only', 'Safe to leave during normal updates; the only file outside the game folder when uninstalling.'],
            ['Launcher <strong>··· → Save logs to the desktop</strong>', 'Diagnostic ZIP for bug reports', 'Use when reporting crashes on ' + _ext(REPO + '/issues', 'GitHub Issues') + '.'],
        ],
    )
    body += '<p><strong>Syncing across two PCs:</strong> Close the game and launcher completely (including the system tray icon) before copying the game folder or syncing via cloud storage. Never sync while the local MariaDB server is running, or you risk corrupting the database. For Hardcore characters, note that restoring a dead character from backup marks the leaderboard entry as <strong>Revived (not ranked)</strong>.</p>'
    body += '<p>Next steps: <a href="' + P + 'install-troubleshooting/">Troubleshoot install or database errors</a> · <a href="' + P + 'co-op-and-hardcore/">Read Co-op &amp; Hardcore rules</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'addons-and-hd-packs/',
        'Hordes of Azeroth Addons, HD Model Packs & Save Sync (v0.6.4)',
        'Install 1.12 addons in benilla-config/AddOns, add HD model MPQ packs without breaking patch-z.MPQ, set up controllers, and back up or sync saves.',
        body,
        fmt='platform',
    )


def coop_and_hardcore(shell):
    answer = (
        'Regular characters support <strong>1–4 player self-hosted co-op</strong> (forward <strong>TCP 3725</strong> or use ZeroTier/Tailscale). '
        '<strong>Hardcore Mode</strong> (v0.6.4) is solo-only, one-life, with a 15-sec disconnect combat window.'
    )
    toc = [
        ('coop-setup', 'Host & join'),
        ('network', 'Port 3725 & VPN'),
        ('hardcore', 'Hardcore rules'),
        ('leaderboards', 'Leaderboards'),
    ]
    body = _head('Co-op, Hardcore Mode & Leaderboards', answer, toc, 'Modes & Co-op')

    body += '<section id="coop-setup"><h2>How 1–4 player co-op works</h2><ol>'
    body += '<li><strong>Confirm versions match:</strong> Every player needs the same launcher patch (v0.6.4) and a regular (non-Hardcore) character.</li>'
    body += '<li><strong>Host from Character Select:</strong> One player hosts directly on their PC. There is no central game server—the public lobby only lists rooms and relays join requests.</li>'
    body += '<li><strong>Join via browser or code:</strong> Friends join from the in-game browser or enter the host\'s join code. Your own character, gold, gear, and mastery come with you and return home when the run ends.</li>'
    body += '<li><strong>Shared run perks in v0.6.4:</strong> Loot bags roll rarity individually (each player sees their own beam colour), everyone rolls their own rare tabard drops, and party members can enchant at the host\'s Enchanter after a stage.</li>'
    body += '</ol>'
    body += '<p class="notice"><strong>Known v0.6.4 co-op bug:</strong> When a boss drops a Glyph, guest players can see the drop on the ground but cannot interact with it—only the host can pick it up. Plan around the host looting boss Glyphs until a patch fixes this.</p>'
    body += '</section>'

    body += '<section id="network"><h2>Fixing co-op connection issues (TCP 3725 &amp; VPN)</h2>'
    body += '<p>When you host, the launchers first attempt automatic router traversal. If friends still cannot reach your session, work through these steps in order:</p>'
    body += _table(
        ['Situation', 'What to do'],
        [
            ['Windows Firewall prompt', 'Allow access when hosting so the launcher can open <strong>TCP port 3725</strong>. Only players you accept can connect through it.'],
            ['Same local network (LAN)', 'Players on the same router can connect directly even if internet port forwarding fails.'],
            ['Router blocks direct join', 'Forward <strong>TCP 3725</strong> on your router to the host PC\'s local IP address.'],
            ['ISP uses CGNAT / cannot port forward', 'Install <strong>ZeroTier</strong> or <strong>Tailscale</strong> on all players\' PCs, join the same virtual network, and paste the host\'s virtual IP into the <strong>Public Address</strong> box when hosting.'],
        ],
    )
    body += '</section>'

    body += '<section id="hardcore"><h2>Hardcore Mode, Ironman &amp; the Graveyard</h2>'
    body += '<p>Tick the <strong>Hardcore Mode</strong> checkbox when creating a new character (up to 50 characters total per install). Key rules in v0.6.4:</p><ul>'
    body += '<li><strong>Separate economy:</strong> Hardcore characters share their own gold, mastery, and bank apart from regular characters. <strong>Hardcore Ironman</strong> characters keep everything strictly to themselves.</li>'
    body += '<li><strong>No co-op yet:</strong> Hardcore characters cannot host or join co-op runs in v0.6.4.</li>'
    body += '<li><strong>Anti-alt-F4 protection:</strong> Closing the game or losing connection mid-fight keeps your character in combat for <strong>15 seconds</strong>—dying during that window counts. Killing the local server mid-run via Task Manager or power loss also counts as a death.</li>'
    body += '<li><strong>When you die:</strong> The <em>You Have Fallen</em> screen shows your record. Choose <strong>Lay to Rest</strong> to archive the character in the Character Select <strong>Graveyard</strong> (with cause of death), or <strong>Keep Playing</strong> to convert them into a regular character with all gear and mastery intact.</li>'
    body += '</ul></section>'

    body += '<section id="leaderboards"><h2>Seasonal leaderboards &amp; anti-cheat rules</h2>'
    body += '<p>Hordes of Azeroth tracks separate <strong>Regular</strong> and <strong>Hardcore</strong> leaderboards across Solo, 2-player, 3-player, and 4-player tabs.</p>'
    body += _table(
        ['Rule or badge', 'What it means'],
        [
            ['<strong>Up to Mythic 40</strong>', 'Clears up to Mythic 40 always count toward the leaderboard.'],
            ['<strong>Above Mythic 40 (Season Climb)</strong>', 'Each level above 40 requires clearing the level directly below it in the current season. The Run Master warns you if a selected level skips the climb.'],
            ['<strong>Fell</strong> (Hardcore)', 'Character died after setting the record; the entry keeps its leaderboard spot.'],
            ['<strong>Revived / Unverified</strong>', 'Character was restored from a backup or is missing prior climb runs—shown for reference, <strong>not ranked</strong>.'],
            ['<strong>Gear &amp; Anti-Cheat check</strong>', 'Gear is verified at clear time (not run start). Using a Game Master character, legacy/over-level gear, or any trainer/cheat tool disqualifies clears until you restart the game.'],
        ],
    )
    body += '<p>Next steps: <a href="' + P + 'classes-and-builds/">Pick a safe Hardcore or Mythic class</a> · <a href="' + P + 'zones-and-transmog/">Check Mythic unlocks &amp; raids</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'co-op-and-hardcore/',
        'Hordes of Azeroth Co-op, Hardcore Mode & Leaderboards (v0.6.4)',
        'Host 1-4 player co-op with TCP 3725 or ZeroTier, understand v0.6.4 Hardcore and Ironman death rules, Graveyard options, and Mythic 40+ leaderboard rules.',
        body,
        fmt='entry',
    )


def zones_and_transmog(shell):
    d = _data()
    answer = (
        'Clear <strong>Normal 4</strong> for Heroic, then push uncapped <strong>Mythic</strong> (alts inherit up to Best − 10). '
        'Visit <strong>Esmeralda</strong> at the Inn for account-wide Transmog across 32 zones and 3 raid Challenges.'
    )
    toc = [
        ('progression', 'Mythic climb'),
        ('vault', 'Durgan & Vault'),
        ('transmog', 'Transmog & Tabards'),
        ('zones', 'All 32 zones'),
    ]
    body = _head('Zones, Mythic Progression & Transmog', answer, toc, 'Zones & Collectibles')

    body += '<section id="progression"><h2>Normal, Heroic, Mythic &amp; Raid Challenges</h2>'
    body += _table(
        ['Mode / Tier', 'Stages', 'Unlock & scaling rules (v0.6.4)'],
        [
            ['<strong>Normal</strong>', '1 stage', 'Wide-open starter zones. Clear <strong>Normal 4</strong> to unlock Heroic.'],
            ['<strong>Heroic</strong>', '2 stages', 'Rougher zones, tougher bosses, better loot and more Darkmoon Tickets.'],
            ['<strong>Mythic</strong>', '3 stages + Endless', 'Uncapped scaling; Normal and Heroic zones also open in Mythic. Epic/legendary drop chances increase at Mythic 11 and every 10 levels after.'],
            ['<strong>Alt Catch-Up</strong>', 'Up to Best − 10', 'Alts unlock Mythic levels up to 10 below your account\'s best clear (talent points included) and get a Summoning Stone on the final stage to spawn the boss. Ironman characters track progress separately.'],
            ['<strong>Challenge Raids</strong>', 'Raid maps', '<strong>Molten Core</strong>, <strong>Zul\'Gurub</strong>, and <strong>Ruins of Ahn\'Qiraj</strong> drop their own classic raid epic transmog looks.'],
        ],
    )
    body += '</section>'

    body += '<section id="vault"><h2>Durgan Ironbelly, Extraction Vault &amp; Hearthstone</h2><ul>'
    body += '<li><strong>Durgan Ironbelly (Inn):</strong> Sells and upgrades gear that scales up to match your best cleared level, plus sells the <strong>Blank Tabard</strong> under Accessories.</li>'
    body += '<li><strong>Extraction Vault:</strong> Holds 3–4 slots (widened in v0.6.4) to bring found run gear home to your mailbox. Vault compare shows your saved piece\'s item level alongside what you currently have equipped.</li>'
    body += '<li><strong>Hearthstone drop:</strong> Finding a Hearthstone mid-run lets you send one item directly to your mailbox—stand inside the ring until it fills or the Hearthstone fades.</li>'
    body += '<li><strong>Boss rework (v0.6.3+):</strong> Bosses cast one major telegraphed ability roughly every 16 sec and a minor ability every 6 sec (faster on Heroic/Mythic), and enemy hits are capped at a share of your max HP so you are not one-shot.</li>'
    body += '</ul></section>'

    body += '<section id="transmog"><h2>Transmog &amp; all 7 Tabard unlock locations</h2>'
    body += '<p>Talk to <strong>Esmeralda Glimmerstitch &lt;Transmogrifier&gt;</strong> at the Inn. Every piece of gear you equip, loot, or salvage is added to your account-wide collection (you can hide helm, shoulders, or cloak and save up to 5 outfits per character).</p>'
    body += _table(
        ['Tabard look', 'Exact source (v0.6.4)'],
        [
            ['<strong>Blank Tabard</strong> (base item)', 'Sold by <strong>Durgan Ironbelly</strong> at the Inn (Accessories tab).'],
            ['<strong>Darkmoon Tabard</strong>', 'Bought from <strong>Sayge</strong> for <strong>30 Darkmoon Tickets</strong>.'],
            ['<strong>Stormwind Tabard</strong>', 'Complete <em>For the King</em> — clear <strong>Heroic 5</strong>.'],
            ['<strong>Flame Tabard</strong>', 'Complete <em>Heart of the Mountain</em> — clear <strong>Molten Core</strong>.'],
            ['<strong>Frost Tabard</strong>', 'Complete <em>Winter\'s Edge</em> — clear <strong>Mythic 20</strong>.'],
            ['<strong>Scarlet Crusade Tabard</strong>', 'Rare boss drop in <strong>Western Plaguelands</strong>.'],
            ['<strong>Argent Dawn Tabard</strong>', 'Rare boss drop in <strong>Eastern Plaguelands</strong>.'],
            ['<strong>Arathor Tabard</strong>', 'Rare boss drop in <strong>Arathi Highlands</strong>.'],
        ],
    )
    body += '</section>'

    body += '<section id="zones"><h2>All 32 Zones &amp; Raid Challenges (v0.6.4)</h2>'
    body += '<p>Data: v0.6.4 server export (checked 4 Dec 2026). Includes the 12 zones added in v0.6.3 and all 3 raid Challenge maps.</p>'
    raid_names = {'Molten Core', "Zul'Gurub", "Ruins of Ahn'Qiraj"}
    map_rows = []
    for m in d['maps']:
        kind = 'Raid Challenge' if m['name'] in raid_names else 'Azeroth Zone'
        map_rows.append([f'<strong>{escape(m["name"])}</strong>', kind, escape(m['desc'])])
    body += _table(['Zone / Raid', 'Type', 'Enemies & Bosses'], map_rows)
    body += '<p>Next steps: <a href="' + P + 'classes-and-builds/">Choose a build for Mythic clears</a> · <a href="' + P + 'darkmoon-cards-and-glyphs/">Check Darkmoon Cards &amp; Glyphs</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'zones-and-transmog/',
        'Hordes of Azeroth Zones, Mythic Progression & Transmog (v0.6.4)',
        'All 32 Hordes of Azeroth zones and raids, Normal to Mythic alt-unlock rules, Durgan and Extraction Vault tips, plus Esmeralda Transmog and all 7 Tabard drops.',
        body,
        fmt='entry',
    )


def all_pages(shell):
    return [
        (P + 'classes-and-builds/', classes_and_builds(shell)),
        (P + 'darkmoon-cards-and-glyphs/', darkmoon_cards_and_glyphs(shell)),
        (P + 'addons-and-hd-packs/', addons_and_hd_packs(shell)),
        (P + 'co-op-and-hardcore/', coop_and_hardcore(shell)),
        (P + 'zones-and-transmog/', zones_and_transmog(shell)),
    ]
